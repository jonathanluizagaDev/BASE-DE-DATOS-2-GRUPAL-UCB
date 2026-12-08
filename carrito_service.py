"""Actualizaciones coherentes del carrito mediante control de versión."""
from datetime import datetime
from pymongo.errors import DuplicateKeyError
from modelos_nosql import ItemCarrito


class ConflictoCarrito(Exception):
    pass


def modificar_carrito(db, usuario_id, producto_id, accion):
    if accion not in ('agregar', 'sumar', 'restar', 'quitar'):
        raise ValueError('Acción inválida')
    db.carritos.create_index('usuario_id', unique=True)
    try:
        db.carritos.update_one({'usuario_id': usuario_id}, {'$setOnInsert': {
            'items': [], 'total_general': 0.0, 'version': 0, 'fecha': datetime.now()}}, upsert=True)
    except DuplicateKeyError:
        pass
    for _ in range(30):
        carrito = db.carritos.find_one({'usuario_id': usuario_id})
        items = carrito.get('items', [])
        actual = next((i for i in items if i.get('producto_id') == str(producto_id)), None)
        if accion in ('agregar', 'sumar'):
            producto = db.productos.find_one({'_id': producto_id})
            cantidad = (actual['cantidad'] if actual else 0) + 1
            if not producto or cantidad > producto.get('stock', 0):
                raise ValueError('Producto inexistente o stock insuficiente')
            if actual:
                actual['cantidad'] = cantidad
                actual['subtotal'] = round(float(actual['precio_unitario']) * cantidad, 2)
            else:
                items.append(ItemCarrito(producto_id, producto['nombre'], producto['precio'], 1).toDBCollection())
        elif actual:
            if accion == 'quitar' or actual['cantidad'] <= 1:
                items.remove(actual)
            else:
                actual['cantidad'] -= 1
                actual['subtotal'] = round(float(actual['precio_unitario']) * actual['cantidad'], 2)
        version = carrito.get('version', 0)
        filtro = {'_id': carrito['_id'], 'version': version} if 'version' in carrito else {'_id': carrito['_id'], 'version': {'$exists': False}}
        resultado = db.carritos.update_one(filtro, {'$set': {'items': items,
            'total_general': round(sum(float(i['subtotal']) for i in items), 2), 'fecha': datetime.now(),
            'version': version + 1}})
        if resultado.modified_count:
            return
    raise ConflictoCarrito('El carrito cambió repetidamente; inténtelo de nuevo')
