"""Consultas del historial y reporte de ventas (T-15)."""


def obtener_reporte_ventas(coleccion_ventas):
    # Los totales se calculan antes de descomponer los items: así una venta
    # con varios productos se cuenta una sola vez y no duplica sus ingresos.
    resultado = next(coleccion_ventas.aggregate([
        {'$sort': {'fecha': -1, '_id': -1}},
        {'$facet': {
            'resumen': [
                {'$group': {
                    '_id': None,
                    'ingresos': {'$sum': '$total_general'},
                    'cantidad_ventas': {'$sum': 1},
                }},
                {'$project': {
                    '_id': 0,
                    'ingresos': {'$round': ['$ingresos', 2]},
                    'cantidad_ventas': 1,
                }},
            ],
            'ranking': [
                {'$unwind': '$items'},
                {'$group': {
                    '_id': '$items.producto_id',
                    'nombre': {'$first': '$items.nombre'},
                    'unidades': {'$sum': '$items.cantidad'},
                    'ingresos': {'$sum': '$items.subtotal'},
                }},
                {'$sort': {'unidades': -1, 'ingresos': -1, '_id': 1}},
                {'$project': {
                    'nombre': 1,
                    'unidades': 1,
                    'ingresos': {'$round': ['$ingresos', 2]},
                }},
            ],
        }},
    ]))
    resumen = next(iter(resultado['resumen']), {'ingresos': 0, 'cantidad_ventas': 0})
    return resumen, resultado['ranking']
