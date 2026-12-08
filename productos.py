import math


class DatosProductoInvalidos(ValueError):
    def __init__(self, errores):
        self.errores = errores
        super().__init__('; '.join(errores.values()))


def validar_producto(nombre, precio, stock):
    errores = {}
    nombre = str(nombre).strip()
    if not nombre:
        errores['nombre'] = 'El nombre del producto es obligatorio.'
    try:
        precio = float(precio)
        if not math.isfinite(precio) or precio < 0:
            raise ValueError
    except (ValueError, TypeError, OverflowError):
        errores['precio'] = 'El precio debe ser un número válido mayor o igual a cero.'
    try:
        stock_texto = str(stock).strip()
        stock = int(stock_texto)
        if stock < 0 or stock > 9223372036854775807:
            raise ValueError
    except (ValueError, TypeError, OverflowError):
        errores['stock'] = 'El stock debe ser un número entero mayor o igual a cero dentro del rango permitido.'
    if errores:
        raise DatosProductoInvalidos(errores)
    return nombre, precio, stock


class Producto:
    def __init__(self, nombre, descripcion, precio, stock, categoria, imagen):
        nombre, precio, stock = validar_producto(nombre, precio, stock)
        self.nombre = nombre
        self.descripcion = descripcion
        self.precio = float(precio)
        self.stock = int(stock)
        self.categoria = categoria
        self.imagen = imagen

    def toDBCollection(self):
        return {
            'nombre': self.nombre,
            'descripcion': self.descripcion,
            'precio': self.precio,
            'stock': self.stock,
            'categoria': self.categoria,
            'imagen': self.imagen
        }