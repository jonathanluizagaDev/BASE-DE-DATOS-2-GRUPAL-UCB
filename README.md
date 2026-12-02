# Sistema de Gestión de Inventario de Farmacia (Flask + MongoDB)

Aplicación web desarrollada con **Python**, **Flask** y **MongoDB** para la gestión integral del inventario de una farmacia. Permite administrar medicamentos e insumos médicos mediante operaciones CRUD completas, manejo de imágenes (locales y externas), vistas independientes por acción y filtros combinados en tiempo real.

---

## Características principales

* **CRUD completo sobre MongoDB:** Creación, lectura, actualización (`$set`) y eliminación (`delete_one`) de productos farmacéuticos utilizando `ObjectId`.
* **Vistas independientes por operación:**
  * `/products` — Listado general del inventario en cuadrícula con tarjetas responsivas.
  * `/products/new` — Formulario independiente para registrar nuevos medicamentos o insumos.
  * `/products/<id>` — Ficha de detalle individual con información completa del producto.
  * `/products/<id>/edit` — Formulario precargado para editar cualquier atributo del registro.
  * `/products/<id>/delete` — Pantalla de confirmación previa para evitar eliminaciones accidentales.
* **Gestión flexible de imágenes:** Soporte para carga de archivos locales en `static/uploads/`, enlaces externos mediante URL y asignación automática de una imagen por defecto (`default.svg`).
* **Búsqueda y filtros combinados:** Consultas dinámicas en MongoDB por coincidencia parcial de nombre (`$regex`), categoría exacta y rango de precios (`$gte` / `$lte`).

---

## Estructura del proyecto

```text
proyecto-farmacia/
├── app.py                  # Servidor principal Flask, rutas CRUD y lógica de filtros
├── database.py             # Configuración de conexión local hacia MongoDB (BD_Farmacia)
├── productos.py            # Clase modelo Producto y serialización a diccionario BSON/JSON
├── README.md               # Documentación e instrucciones de despliegue
├── static/
│   └── uploads/            # Almacenamiento de imágenes subidas e imagen por defecto
└── templates/
    ├── productos.html          # Vista principal con listado y barra de filtros
    ├── nuevo_producto.html     # Vista de registro de productos
    ├── detalle_producto.html   # Vista de ficha individual
    ├── editar_producto.html    # Vista de edición de productos
    └── eliminar_producto.html  # Vista de confirmación de eliminación
```

---

## Requisitos previos

* **Python 3.10** o superior.
* **MongoDB Community Server** ejecutándose localmente en el puerto `27017` y **MongoDB Compass** (opcional para inspección visual).
* Dependencias de Python: `Flask`, `PyMongo` y `Werkzeug`.

---

## Instalación y ejecución local

1. **Clonar o descargar el repositorio:**
   ```bash
   git clone <URL-DEL-REPOSITORIO-GRUPAL>
   cd proyecto-farmacia
   ```

2. **Instalar las librerías necesarias:**
   ```bash
   py -m pip install flask pymongo
   ```

3. **Verificar el servicio de MongoDB:**
   Asegúrate de que el servicio **MongoDB Server** esté activo en `mongodb://localhost:27017/`. La aplicación creará automáticamente la base de datos **`BD_Farmacia`** y la colección **`productos`** al insertar el primer registro.

4. **Iniciar la aplicación:**
   ```bash
   py app.py
   ```

5. **Abrir en el navegador:**
   Ingresa a `http://localhost:4000` (redirige automáticamente a `http://localhost:4000/products`).


   VIDEO DEMOSTRATIVO: https://drive.google.com/drive/folders/1niamBwVeMOJFa2SXAakhIViyzgpr70jc?usp=sharing
