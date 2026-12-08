"""Operaciones de venta transaccionales sobre MongoDB replica set."""
from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from modelos_nosql import Venta, Notificacion


class VentaInvalida(ValueError):
    pass


def confirmar_venta(db, usuario_id, clave, metodo_pago, despues_descuento=None):
    if not isinstance(clave, str) or not 16 <= len(clave) <= 128:
        raise VentaInvalida('Clave de compra inválida')
    if metodo_pago not in ('Efectivo', 'QR / Transferencia', 'Tarjeta'):
        raise VentaInvalida('Método de pago inválido')
    db.ventas.create_index([('usuario_id', 1), ('clave_compra', 1)], unique=True,
                           partialFilterExpression={'clave_compra': {'$type': 'string'}})

    def transaccion(sesion):
        previa = db.ventas.find_one({'usuario_id': usuario_id, 'clave_compra': clave}, session=sesion)
        if previa:
            return previa
        carrito = db.carritos.find_one({'usuario_id': usuario_id}, session=sesion)
        if not carrito or not carrito.get('items'):
            raise VentaInvalida('El carrito está vacío')
        items = carrito['items']
        vistos = set()
        for item in items:
            cantidad = item.get('cantidad')
            if isinstance(cantidad, bool) or not isinstance(cantidad, int) or cantidad <= 0:
                raise VentaInvalida('Cantidad inválida')
            try:
                producto_id = ObjectId(item['producto_id'])
            except (KeyError, InvalidId, TypeError):
                raise VentaInvalida('Producto inválido')
            if producto_id in vistos:
                raise VentaInvalida('Producto duplicado')
            vistos.add(producto_id)
            producto = db.productos.find_one_and_update(
                {'_id': producto_id, 'stock': {'$gte': cantidad}},
                {'$inc': {'stock': -cantidad}}, return_document=ReturnDocument.AFTER, session=sesion)
            if producto is None:
                raise VentaInvalida('Producto inexistente o stock insuficiente')
            if producto['stock'] <= 5:
                agotado = producto['stock'] == 0
                alerta = Notificacion(tipo_alerta='Producto agotado' if agotado else 'Stock bajo',
                    mensaje=f"{producto['nombre']}: {producto['stock']} unidades disponibles.",
                    producto_id=str(producto_id), nombre=producto['nombre'],
                    stock_actual=producto['stock'], nivel_prioridad='Crítica' if agotado else 'Preventiva')
                db.notificaciones.insert_one(alerta.toDBCollection(), session=sesion)
            if despues_descuento:
                despues_descuento()
        venta = Venta(items, metodo_pago).toDBCollection()
        venta.update(usuario_id=usuario_id, clave_compra=clave)
        venta['_id'] = db.ventas.insert_one(venta, session=sesion).inserted_id
        resultado = db.carritos.update_one({'_id': carrito['_id'], 'usuario_id': usuario_id},
            {'$set': {'items': [], 'total_general': 0.0}, '$inc': {'version': 1}}, session=sesion)
        if resultado.matched_count != 1:
            raise VentaInvalida('El carrito cambió durante la compra')
        return venta

    try:
        with db.client.start_session() as sesion:
            return sesion.with_transaction(transaccion)
    except DuplicateKeyError:
        previa = db.ventas.find_one({'usuario_id': usuario_id, 'clave_compra': clave})
        if previa is None:
            raise
        return previa
