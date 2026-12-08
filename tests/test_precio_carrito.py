"""El carrito conserva un precio coherente si cambia el catálogo."""
import os
import subprocess
import sys
import unittest
from uuid import uuid4


class PrecioCarritoTest(unittest.TestCase):
    def test_cambio_precio_agregar_y_confirmar(self):
        # Un proceso propio garantiza que app.py lea la base temporal antes de importar.
        codigo = r'''
from app import app, db
app.testing = True
c = app.test_client()
try:
    p = db.productos.insert_one({'nombre':'Prueba', 'precio':10.0, 'stock':10,
        'categoria':'Analgésicos', 'descripcion':'', 'imagen':'/static/uploads/default.svg'}).inserted_id
    c.post('/cart/add/' + str(p))
    db.productos.update_one({'_id':p}, {'$set':{'precio':20.0}})
    c.post('/cart/add/' + str(p))
    carrito = db.carritos.find_one({'usuario_id':'carrito_activo'})
    item = carrito['items'][0]
    assert (item['precio_unitario'], item['cantidad'], item['subtotal'], carrito['total_general']) == (10.0, 2, 20.0, 20.0)
    assert c.post('/cart/checkout', data={'metodo_pago':'Efectivo'}).status_code == 200
    venta = db.ventas.find_one()
    assert venta['total_general'] == 20.0
    assert venta['items'][0]['precio_unitario'] * venta['items'][0]['cantidad'] == venta['items'][0]['subtotal']
finally:
    db.client.drop_database(db.name)
'''
        entorno = os.environ.copy()
        entorno['MONGO_DB'] = 'test_precio_' + uuid4().hex
        resultado = subprocess.run([sys.executable, '-c', codigo], env=entorno, capture_output=True, text=True)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
