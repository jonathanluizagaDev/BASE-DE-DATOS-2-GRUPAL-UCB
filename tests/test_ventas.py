"""Pruebas de integración de T-15 contra una base temporal de MongoDB."""
import os
import unittest
from datetime import datetime
from uuid import uuid4

# Se establece antes de importar la aplicación para no tocar BD_Farmacia.
os.environ['MONGO_DB'] = 'test_t15_' + uuid4().hex
os.environ.setdefault('SECRET_KEY', 'prueba-unicamente')

from app import app, coleccion_ventas, db
from modelos_nosql import ItemCarrito, Venta
from reportes import obtener_reporte_ventas


class ReporteVentasTest(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        db.client.drop_database(db.name)

    def setUp(self):
        coleccion_ventas.delete_many({})
        app.config['TESTING'] = True
        self.client = app.test_client()
        with self.client.session_transaction() as sesion:
            sesion['usuario'] = 'test-admin'
            sesion['rol'] = 'admin'

    def insertar_ventas(self):
        ventas = [
            Venta([
                ItemCarrito('p1', 'Paracetamol', 2.5, 2),
                ItemCarrito('p2', 'Vitamina C', 10, 1),
            ], fecha=datetime(2026, 12, 1, 10)),
            Venta([
                ItemCarrito('p1', 'Paracetamol actualizado', 3, 3),
            ], metodo_pago='QR', fecha=datetime(2026, 12, 2, 11)),
            Venta([
                ItemCarrito('p3', 'Vitamina C', 1, 5),
            ], fecha=datetime(2026, 12, 3, 12)),
        ]
        return coleccion_ventas.insert_many([venta.toDBCollection() for venta in ventas]).inserted_ids

    def test_sin_ventas(self):
        resumen, ranking = obtener_reporte_ventas(coleccion_ventas)
        self.assertEqual(resumen, {'ingresos': 0, 'cantidad_ventas': 0})
        self.assertEqual(ranking, [])
        response = self.client.get('/sales')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Todavía no hay ventas registradas', response.get_data(as_text=True))

    def test_totales_y_ranking_por_identidad(self):
        self.insertar_ventas()
        resumen, ranking = obtener_reporte_ventas(coleccion_ventas)
        # 15 + 9 + 5, contando cada venta una vez aunque tenga varios items.
        self.assertEqual(resumen, {'ingresos': 29.0, 'cantidad_ventas': 3})
        self.assertEqual([p['_id'] for p in ranking], ['p1', 'p3', 'p2'])
        self.assertEqual([p['unidades'] for p in ranking], [5, 5, 1])
        self.assertEqual([p['ingresos'] for p in ranking], [14, 5, 10])
        self.assertEqual(ranking[0]['nombre'], 'Paracetamol actualizado')

    def test_historial_desplegable_y_datos_historicos(self):
        ids = self.insertar_ventas()
        html = self.client.get('/sales').get_data(as_text=True)
        self.assertEqual(html.count('<details '), 3)
        self.assertLess(html.index('Venta ' + str(ids[2])), html.index('Venta ' + str(ids[1])))
        self.assertLess(html.index('Venta ' + str(ids[1])), html.index('Venta ' + str(ids[0])))
        self.assertIn('Paracetamol</td>', html)
        self.assertIn('Paracetamol actualizado', html)
        self.assertIn('Bs. 29.00', html)
        self.assertIn('QR', html)
        self.assertIn('href="/sales"', self.client.get('/products').get_data(as_text=True))

    def test_textos_escapados_y_venta_sin_items(self):
        coleccion_ventas.insert_one(Venta([], metodo_pago='<script>alert(1)</script>').toDBCollection())
        html = self.client.get('/sales').get_data(as_text=True)
        self.assertIn('&lt;script&gt;', html)
        self.assertNotIn('<script>alert(1)</script>', html)
        self.assertIn('Esta venta no tiene productos detallados.', html)
        resumen, ranking = obtener_reporte_ventas(coleccion_ventas)
        self.assertEqual(resumen['cantidad_ventas'], 1)
        self.assertEqual(ranking, [])


if __name__ == '__main__':
    unittest.main()
