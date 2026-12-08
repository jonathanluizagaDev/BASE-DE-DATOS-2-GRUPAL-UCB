import unittest
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from pymongo import MongoClient
from carrito_service import modificar_carrito

class CarritoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = MongoClient('mongodb://127.0.0.1:27017/?replicaSet=farmacia')
        cls.db = cls.client['test_carrito_' + uuid4().hex]
        cls.db.carritos.create_index('usuario_id', unique=True)
    @classmethod
    def tearDownClass(cls):
        cls.client.drop_database(cls.db.name)
        cls.client.close()
    def test_concurrencia_y_aislamiento(self):
        p = self.db.productos.insert_one({'nombre': 'Prueba', 'precio': 2.5, 'stock': 50}).inserted_id
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda _: modificar_carrito(self.db, 'uno', p, 'agregar'), range(20)))
        modificar_carrito(self.db, 'dos', p, 'agregar')
        uno = self.db.carritos.find_one({'usuario_id': 'uno'})
        dos = self.db.carritos.find_one({'usuario_id': 'dos'})
        self.assertEqual((uno['items'][0]['cantidad'], uno['total_general']), (20, 50.0))
        self.assertEqual((dos['items'][0]['cantidad'], dos['total_general']), (1, 2.5))
