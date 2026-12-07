from datetime import datetime


class ItemCarrito:
    def __init__(self, producto_id, nombre, precio_unitario, cantidad):
        self.producto_id = str(producto_id)
        self.nombre = nombre
        self.precio_unitario = float(precio_unitario)
        self.cantidad = int(cantidad)
        self.subtotal = round(self.precio_unitario * self.cantidad, 2)

    def toDBCollection(self):
        return {
            'producto_id': self.producto_id,
            'nombre': self.nombre,
            'precio_unitario': self.precio_unitario,
            'cantidad': self.cantidad,
            'subtotal': self.subtotal
        }


class Carrito:
    def __init__(self, usuario_id='carrito_activo', items=None, fecha=None):
        self.usuario_id = usuario_id
        self.items = [
            item.toDBCollection() if isinstance(item, ItemCarrito) else item
            for item in (items or [])
        ]
        self.total_general = round(
            sum(float(item.get('subtotal', 0)) for item in self.items), 2
        )
        self.fecha = fecha or datetime.now()

    def toDBCollection(self):
        return {
            'usuario_id': self.usuario_id,
            'items': self.items,
            'total_general': self.total_general,
            'fecha': self.fecha
        }


class Venta:
    def __init__(self, items, metodo_pago='Efectivo', fecha=None):
        self.items = [
            item.toDBCollection() if isinstance(item, ItemCarrito) else item
            for item in items
        ]
        self.total_general = round(
            sum(float(item.get('subtotal', 0)) for item in self.items), 2
        )
        self.metodo_pago = metodo_pago
        self.fecha = fecha or datetime.now()

    def toDBCollection(self):
        return {
            'items': self.items,
            'total_general': self.total_general,
            'metodo_pago': self.metodo_pago,
            'fecha': self.fecha
        }


class Notificacion:
    def __init__(self, tipo_alerta, mensaje, leida=False, fecha=None, **datos_extra):
        self.tipo_alerta = tipo_alerta
        self.mensaje = mensaje
        self.leida = bool(leida)
        self.fecha = fecha or datetime.now()
        self.datos_extra = datos_extra

    def toDBCollection(self):
        documento = {
            'tipo_alerta': self.tipo_alerta,
            'mensaje': self.mensaje,
            'leida': self.leida,
            'fecha': self.fecha
        }
        # Permite guardar campos adicionales dinámicos según el tipo de alerta
        documento.update(self.datos_extra)
        return documento