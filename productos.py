class Producto:
    def __init__(self, nombre, descripcion, precio, stock, categoria, imagen):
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