import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from pymongo import MongoClient
from checkout import confirmar_venta, VentaInvalida


class CheckoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = MongoClient(os.getenv('MONGO_URI', 'mongodb://127.0.0.1:27017/?replicaSet=farmacia'))
        cls.db = cls.client['test_checkout_' + uuid4().hex]
        cls.db.carritos.create_index('usuario_id', unique=True)

    @classmethod
    def tearDownClass(cls):
        cls.client.drop_database(cls.db.name)
        cls.client.close()

    def setUp(self):
        for name in ('carritos', 'productos', 'ventas', 'notificaciones'):
            self.db[name].delete_many({})

    def preparar(self, usuario, stock=1, producto=None):
        producto = producto or self.db.productos.insert_one({'nombre': 'Prueba', 'stock': stock, 'precio': 5}).inserted_id
        self.db.carritos.insert_one({'usuario_id': usuario, 'version': 0, 'items': [
            {'producto_id': str(producto), 'nombre': 'Prueba', 'precio_unitario': 5.0, 'cantidad': 1, 'subtotal': 5.0}], 'total_general': 5.0})
        return producto

    def test_reintento_idempotente(self):
        producto = self.preparar('u')
        clave = uuid4().hex
        a = confirmar_venta(self.db, 'u', clave, 'Efectivo')
        b = confirmar_venta(self.db, 'u', clave, 'Efectivo')
        self.assertEqual(a['_id'], b['_id'])
        self.assertEqual(self.db.ventas.count_documents({}), 1)
        self.assertEqual(self.db.productos.find_one({'_id': producto})['stock'], 0)
        self.assertEqual(self.db.notificaciones.count_documents({}), 1)
        self.assertEqual(self.db.carritos.find_one({'usuario_id': 'u'})['items'], [])

    def test_rollback(self):
        producto = self.preparar('u')
        def fallar():
            raise RuntimeError('fallo simulado')
        with self.assertRaises(RuntimeError):
            confirmar_venta(self.db, 'u', uuid4().hex, 'Efectivo', fallar)
        self.assertEqual(self.db.productos.find_one({'_id': producto})['stock'], 1)
        self.assertEqual(self.db.ventas.count_documents({}), 0)
        self.assertEqual(self.db.notificaciones.count_documents({}), 0)
        self.assertEqual(len(self.db.carritos.find_one({'usuario_id': 'u'})['items']), 1)

    def test_compras_concurrentes(self):
        producto = self.preparar('a')
        self.preparar('b', producto=producto)
        def comprar(usuario):
            try:
                return confirmar_venta(self.db, usuario, uuid4().hex, 'Efectivo')
            except VentaInvalida:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            resultados = list(pool.map(comprar, ['a', 'b']))
        self.assertEqual(sum(x is not None for x in resultados), 1)
        self.assertEqual(self.db.productos.find_one({'_id': producto})['stock'], 0)
        self.assertEqual(self.db.ventas.count_documents({}), 1)

    def test_cantidad_invalida(self):
        self.preparar('u')
        self.db.carritos.update_one({'usuario_id': 'u'}, {'$set': {'items.0.cantidad': -1}})
        with self.assertRaises(VentaInvalida):
            confirmar_venta(self.db, 'u', uuid4().hex, 'Efectivo')
        self.assertEqual(self.db.ventas.count_documents({}), 0)


if __name__ == '__main__':
    unittest.main()
