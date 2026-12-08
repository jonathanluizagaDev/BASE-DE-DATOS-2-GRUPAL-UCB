import os
import re
import unittest
from uuid import uuid4
os.environ.setdefault('SECRET_KEY', 'test-secret-only')
os.environ['MONGO_DB'] = 'test_app_' + uuid4().hex
from app import app, db
from werkzeug.security import generate_password_hash

class SeguridadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ids = []
        for role in ('admin', 'vendedor'):
            name = 'test_' + uuid4().hex
            result = db.usuarios.insert_one({'nombre': name, 'rol': role, 'password_hash': generate_password_hash('passwordseguro123')})
            cls.ids.append(result.inserted_id)
            setattr(cls, role, name)
    @classmethod
    def tearDownClass(cls):
        db.usuarios.delete_many({'_id': {'$in': cls.ids}})
    def setUp(self):
        self.c = app.test_client()
    def token(self, response):
        match = re.search(r'name="csrf_token" value="([^"]+)"', response.get_data(as_text=True))
        self.assertIsNotNone(match)
        return match.group(1)
    def login(self, name):
        token = self.token(self.c.get('/login'))
        return self.c.post('/login', data={'csrf_token': token, 'nombre': name, 'password': 'passwordseguro123'})
    def test_acceso_y_csrf(self):
        self.assertEqual(self.c.get('/products').status_code, 302)
        self.assertEqual(self.c.post('/login').status_code, 400)
        self.assertEqual(self.login(self.vendedor).status_code, 302)
        self.assertEqual(self.c.get('/products').status_code, 200)
        self.assertEqual(self.c.get('/products/new').status_code, 403)
        self.assertEqual(self.c.get('/sales').status_code, 403)
        self.assertEqual(self.c.get('/cart/add/000000000000000000000000').status_code, 405)
        self.assertEqual(self.c.post('/cart/remove/000000000000000000000000').status_code, 400)
        token = self.token(self.c.get('/products'))
        self.assertEqual(self.c.post('/logout', data={'csrf_token': token}).status_code, 302)
        self.assertEqual(self.c.get('/products').status_code, 302)
    def test_compra_desde_formulario_y_reintento(self):
        from bson import ObjectId
        producto = db.productos.insert_one({'nombre': 'Temporal', 'descripcion': '', 'precio': 4.0, 'stock': 2, 'categoria': 'Prueba', 'imagen': '/static/uploads/default.svg'}).inserted_id
        try:
            self.login(self.vendedor)
            token = self.token(self.c.get('/products'))
            self.assertEqual(self.c.post('/cart/add/' + str(producto), data={'csrf_token': token}).status_code, 302)
            pagina = self.c.get('/cart')
            self.assertEqual(pagina.status_code, 200)
            html = pagina.get_data(as_text=True)
            clave = re.search(r'name="clave_compra" value="([^"]+)"', html).group(1)
            token = self.token(pagina)
            data = {'csrf_token': token, 'clave_compra': clave, 'metodo_pago': 'Efectivo'}
            self.assertEqual(self.c.post('/cart/checkout', data=data).status_code, 200)
            self.assertEqual(self.c.post('/cart/checkout', data=data).status_code, 200)
            self.assertEqual(db.productos.find_one({'_id': producto})['stock'], 1)
            self.assertEqual(db.ventas.count_documents({'clave_compra': clave}), 1)
        finally:
            db.productos.delete_one({'_id': producto})
            db.carritos.delete_many({'usuario_id': str(self.ids[1])})
            db.ventas.delete_many({'usuario_id': str(self.ids[1])})
            db.notificaciones.delete_many({'producto_id': str(producto)})

    def test_admin(self):
        self.assertEqual(self.login(self.admin).status_code, 302)
        self.assertEqual(self.c.get('/products/new').status_code, 200)
        self.assertEqual(self.c.get('/sales').status_code, 200)
