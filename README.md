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

## T-15: Historial de ventas y reporte analítico

Accede a **Historial de ventas** desde el inventario o abre `http://localhost:4000/sales`.

* Las tarjetas superiores muestran los ingresos totales, la cantidad de ventas y el medicamento más vendido.
* El historial presenta las ventas más recientes primero. Cada venta se despliega para ver los productos embebidos, sus precios al comprar, cantidades y subtotales.
* `reportes.py` ejecuta `aggregate()` sobre `ventas`: `$facet` separa el resumen del ranking, `$unwind` descompone los productos, `$group` suma las métricas y `$sort` ordena el ranking por unidades e ingresos. Los totales se agrupan sin descomponer los items para evitar contar una compra varias veces.
* El ranking agrupa por `producto_id`, conserva separados los productos con igual nombre y utiliza el nombre de la venta más reciente. No consulta el catálogo actual: el historial se conserva aunque un producto sea editado o eliminado.
* Sin ventas se muestran indicadores en cero y mensajes de estado vacío. El reporte se recalcula al abrir o actualizar la página.

**Integración:** utiliza los documentos de la clase `Venta` de `modelos_nosql.py` (`items`, `total_general`, `metodo_pago`, `fecha`). La confirmación y el registro de compras corresponden a T-12, cuyo flujo aún no está incluido en esta copia. T-15 consulta las ventas existentes y no agrega datos de demostración a la base real.

Para validar T-15 con MongoDB Server activo:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Las pruebas usan una base temporal `test_t15_<identificador>` que eliminan al terminar. Comprueban totales, ranking por identidad, desempates, orden del historial, detalles desplegables y estado vacío.

---

## Instalación y ejecución local

1. **Clonar o descargar el repositorio:**
   ```bash
   git clone <URL-DEL-REPOSITORIO-GRUPAL>
   cd proyecto-farmacia
   ```

2. **Crear el entorno e instalar las librerías necesarias (PowerShell):**
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. **Verificar el servicio de MongoDB:**
   Asegúrate de que el servicio **MongoDB Server** esté activo en `mongodb://127.0.0.1:27017/`. En MongoDB Compass, utiliza esa misma URI para ver la base **`BD_Farmacia`** y sus colecciones: `productos`, `carritos`, `ventas` y `notificaciones`. Compass es el visor; MongoDB Server debe estar ejecutándose.

   La conexión se verifica con un `ping` al iniciar. Opcionalmente puedes configurar las variables de entorno `MONGO_URI` y `MONGO_DB` antes de ejecutar la aplicación; los valores predeterminados son la URI local anterior y `BD_Farmacia`.

4. **Iniciar la aplicación:**
   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```

5. **Abrir en el navegador:**
   Ingresa a `http://localhost:4000` (redirige automáticamente a `http://localhost:4000/products`).


   VIDEO DEMOSTRATIVO: https://drive.google.com/drive/folders/1niamBwVeMOJFa2SXAakhIViyzgpr70jc?usp=sharing


## Acceso y compras transaccionales

La aplicación necesita el replica set `farmacia` en MongoDB y una clave de sesión
persistente. Ver [configuración de MongoDB](docs/mongodb-transacciones.md).
Para la instalación de esta computadora se utiliza:

```powershell
$env:MONGO_URI = 'mongodb://127.0.0.1:27017/?replicaSet=farmacia'
$env:SECRET_KEY = '<clave aleatoria larga y privada>'
.\.venv\Scripts\python.exe -m flask --app app crear-usuario administrador --rol admin
.\.venv\Scripts\python.exe -m flask --app app run --port 4000
```

El comando solicita la contraseña sin mostrarla (mínimo 12 caracteres). El mismo
comando permite crear cuentas con `--rol vendedor`. El administrador gestiona
productos, reportes y notificaciones; el vendedor consulta productos y usa su
propio carrito y checkout. La clave de sesión debe conservarse en secreto y ser
estable entre reinicios. Con HTTPS, configurar también `$env:COOKIE_SECURE='true'`.

Cada carrito pertenece al identificador del usuario. El antiguo documento
`carrito_activo` queda conservado y no se asigna automáticamente a nadie: revisarlo
en Compass y decidir manualmente su destino antes de cualquier migración.
El checkout utiliza una transacción MongoDB y una clave única por formulario;
las compras anteriores siguen disponibles en el reporte.

Las pruebas requieren un replica set local activo y crean bases temporales:

```powershell
$env:SECRET_KEY = 'clave-solo-para-pruebas'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
