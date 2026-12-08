"""Validación de creación y edición contra MongoDB temporal."""
import os
import unittest
from uuid import uuid4
os.environ['MONGO_DB'] = 'test_productos_' + uuid4().hex
from app import app, db


class ValidacionProductosTest(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        db.client.drop_database(db.name)

    def setUp(self):
        app.testing = True
        self.c = app.test_client()
        db.productos.delete_many({})
        db.notificaciones.delete_many({})
        self.datos = {'nombre': 'Prueba válida', 'precio': '10.50', 'stock': '7',
                      'categoria': 'Analgésicos', 'descripcion': 'Descripción conservada'}

    def test_creacion_rechaza_datos_invalidos(self):
        casos = [('nombre', ''), ('nombre', '   '), ('precio', '-1'), ('precio', 'abc'),
                 ('precio', 'nan'), ('precio', 'inf'), ('stock', '-1'), ('stock', 'abc'), ('stock', '1.5')]
        for campo, valor in casos:
            with self.subTest(campo=campo, valor=valor):
                respuesta = self.c.post('/products/new', data={**self.datos, campo: valor})
                self.assertEqual(respuesta.status_code, 400)
                self.assertIn('Revisa los datos', respuesta.get_data(as_text=True))
                self.assertEqual(db.productos.count_documents({}), 0)

    def test_edicion_invalida_no_modifica_producto_ni_alertas(self):
        self.c.post('/products/new', data=self.datos)
        original = db.productos.find_one()
        for campo, valor in [('nombre', ''), ('precio', '-1'), ('precio', 'abc'), ('stock', '-2')]:
            with self.subTest(campo=campo):
                respuesta = self.c.post('/products/'+str(original['_id'])+'/edit', data={**self.datos, campo: valor})
                self.assertEqual(respuesta.status_code, 400)
                self.assertEqual(db.productos.find_one(), original)
                self.assertEqual(db.notificaciones.count_documents({}), 0)

    def test_valores_validos_y_cero(self):
        self.assertEqual(self.c.post('/products/new', data=self.datos).status_code, 302)
        p = db.productos.find_one()
        self.assertEqual((p['precio'], p['stock']), (10.5, 7))
        respuesta = self.c.post('/products/'+str(p['_id'])+'/edit', data={**self.datos, 'precio':'0', 'stock':'0'})
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(db.productos.find_one()['stock'], 0)

    def test_formulario_conserva_datos_y_escapa_html(self):
        respuesta = self.c.post('/products/new', data={**self.datos, 'nombre':'<script>alert(1)</script>', 'stock':'-1'})
        html = respuesta.get_data(as_text=True)
        self.assertIn('Descripción conservada', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertNotIn('<script>alert(1)</script>', html)
