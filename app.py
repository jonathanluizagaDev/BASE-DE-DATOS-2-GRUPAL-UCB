import os
import re
import uuid
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, abort, flash
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
import secrets
import hmac
import click
from checkout import confirmar_venta, VentaInvalida
from carrito_service import modificar_carrito, ConflictoCarrito
from werkzeug.utils import secure_filename
from bson.objectid import ObjectId
from database import dbConnection, obtenerColecciones
from productos import Producto
from modelos_nosql import ItemCarrito, Carrito
from reportes import obtener_reporte_ventas
from modelos_nosql import ItemCarrito, Carrito, Venta
from modelos_nosql import ItemCarrito, Carrito, Venta, Notificacion
app = Flask(__name__)
app.config.update(SECRET_KEY=os.getenv('SECRET_KEY'), SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE', '').lower() == 'true')
if not app.config['SECRET_KEY']:
    raise RuntimeError('Configure SECRET_KEY con una clave aleatoria persistente antes de iniciar')

# Configuración de carpeta para imágenes subidas
CARPETA_SUBIDAS = os.path.join('static', 'uploads')
os.makedirs(CARPETA_SUBIDAS, exist_ok=True)

# Generar imagen por defecto local si no existe
RUTA_IMAGEN_DEFECTO = os.path.join(CARPETA_SUBIDAS, 'default.svg')
if not os.path.exists(RUTA_IMAGEN_DEFECTO):
    with open(RUTA_IMAGEN_DEFECTO, 'w', encoding='utf-8') as f:
        f.write(
            '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="250" viewBox="0 0 400 250">'
            '<rect width="400" height="250" fill="#e9f5f2"/>'
            '<rect x="182" y="65" width="36" height="120" rx="6" fill="#198754"/>'
            '<rect x="140" y="107" width="120" height="36" rx="6" fill="#198754"/>'
            '</svg>'
        )

db = dbConnection()
colecciones = obtenerColecciones()
coleccion_productos = colecciones['productos']
coleccion_carritos = colecciones['carritos']
coleccion_ventas = colecciones['ventas']
coleccion_notificaciones = colecciones['notificaciones']

@app.cli.command('crear-usuario')
@click.argument('nombre')
@click.option('--rol', type=click.Choice(['admin', 'vendedor']), required=True)
@click.password_option(confirmation_prompt=True)
def crear_usuario(nombre, rol, password):
    """Crear un usuario local con contraseña introducida de forma oculta."""
    nombre = nombre.strip().lower()
    if not nombre or len(password) < 12:
        raise click.ClickException('Se requiere usuario y contraseña de al menos 12 caracteres')
    db.usuarios.create_index('nombre', unique=True)
    try:
        db.usuarios.insert_one({'nombre': nombre, 'rol': rol, 'password_hash': generate_password_hash(password)})
    except Exception as e:
        raise click.ClickException('No se pudo crear el usuario; compruebe que no exista') from e
    click.echo('Usuario creado')


def csrf_token():
    if 'csrf' not in session:
        session['csrf'] = secrets.token_urlsafe(32)
    return session['csrf']

app.jinja_env.globals['csrf_token'] = csrf_token

@app.before_request
def seguridad():
    if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
        token = request.form.get('csrf_token', '')
        if not session.get('csrf') or not hmac.compare_digest(session['csrf'], token):
            abort(400, 'Token CSRF inválido')
    if request.endpoint in ('static', 'login'):
        return
    usuario = session.get('usuario')
    if not usuario:
        return redirect(url_for('login'))
    admin = {'nuevo_producto', 'editar_producto', 'eliminar_producto', 'ver_notificaciones',
             'marcar_notificacion_leida', 'marcar_todas_notificaciones_leidas', 'historial_ventas'}
    if request.endpoint in admin and session.get('rol') != 'admin':
        abort(403)

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        usuario = db.usuarios.find_one({'nombre': request.form.get('nombre', '').strip().lower()})
        if usuario and check_password_hash(usuario['password_hash'], request.form.get('password', '')):
            session.clear()
            session['usuario'] = str(usuario['_id'])
            session['rol'] = usuario['rol']
            return redirect(url_for('listar_productos'))
        error = 'Usuario o contraseña incorrectos'
    return render_template('login.html', error=error)

@app.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))



@app.route('/sales')
def historial_ventas():
    resumen, ranking = obtener_reporte_ventas(coleccion_ventas)
    ventas = list(coleccion_ventas.find().sort([('fecha', -1), ('_id', -1)]))
    return render_template('ventas.html', ventas=ventas, resumen=resumen, ranking=ranking)

@app.context_processor
def inyectar_contadores_navbar():
    carrito = coleccion_carritos.find_one({'usuario_id': session.get('usuario')})
    total_items = 0
    if carrito and 'items' in carrito:
        total_items = sum(int(item.get('cantidad', 0)) for item in carrito['items'])

    no_leidas = coleccion_notificaciones.count_documents({'leida': False})

    return {
        'total_items_carrito': total_items,
        'total_notificaciones_no_leidas': no_leidas
    }
def evaluar_y_generar_alerta_stock(producto_id, nombre, stock_resultante):
    stock_int = int(stock_resultante)
    if stock_int == 0:
        alerta = Notificacion(
            tipo_alerta='Producto agotado',
            mensaje=f'Alerta crítica: {nombre} se ha quedado sin unidades en inventario (0 uds.).',
            leida=False,
            producto_id=str(producto_id),
            nombre=nombre,
            stock_actual=stock_int,
            nivel_prioridad='Crítica'
        )
        coleccion_notificaciones.insert_one(alerta.toDBCollection())
    elif stock_int <= 5:
        alerta = Notificacion(
            tipo_alerta='Stock bajo',
            mensaje=f'Alerta preventiva: {nombre} tiene stock bajo ({stock_int} uds. disponibles).',
            leida=False,
            producto_id=str(producto_id),
            nombre=nombre,
            stock_actual=stock_int,
            nivel_prioridad='Preventiva'
        )
        coleccion_notificaciones.insert_one(alerta.toDBCollection())

@app.route('/')
def inicio():
    return redirect(url_for('listar_productos'))
# Listar Productos
@app.route('/products')
def listar_productos():
    nombre = request.args.get('nombre', '').strip()
    categoria = request.args.get('categoria', '').strip()
    precio_min = request.args.get('precio_min', '').strip()
    precio_max = request.args.get('precio_max', '').strip()

    filtro = {}

    # Filtro por letras 
    if nombre:
        filtro['nombre'] = {'$regex': re.escape(nombre), '$options': 'i'}

    # Filtro exacto por categoría
    if categoria:
        filtro['categoria'] = categoria

    # Filtro por rango de precios 
    rango_precio = {}
    if precio_min:
        try:
            rango_precio['$gte'] = float(precio_min)
        except ValueError:
            pass
    if precio_max:
        try:
            rango_precio['$lte'] = float(precio_max)
        except ValueError:
            pass

    if rango_precio:
        filtro['precio'] = rango_precio

    productos = list(coleccion_productos.find(filtro))
    return render_template(
        'productos.html',
        productos=productos,
        nombre=nombre,
        categoria=categoria,
        precio_min=precio_min,
        precio_max=precio_max
    )
# Para nuevo producto
@app.route('/products/new', methods=['GET', 'POST'])
def nuevo_producto():
    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        categoria = request.form.get('categoria', '').strip()
        precio = request.form.get('precio', 0)
        stock = request.form.get('stock', 0)
        descripcion = request.form.get('descripcion', '').strip()

        archivo = request.files.get('imagen_archivo')
        url_imagen = request.form.get('imagen_url', '').strip()

        # Prioridad: 1) Archivo local -> 2) URL -> 3) Imagen por defecto
        if archivo and archivo.filename != '':
            nombre_seguro = secure_filename(archivo.filename)
            nombre_unico = f"{uuid.uuid4().hex}_{nombre_seguro}"
            ruta_guardado = os.path.join(CARPETA_SUBIDAS, nombre_unico)
            archivo.save(ruta_guardado)
            imagen_final = f"/static/uploads/{nombre_unico}"
        elif url_imagen:
            imagen_final = url_imagen
        else:
            imagen_final = "/static/uploads/default.svg"

        producto = Producto(nombre, descripcion, precio, stock, categoria, imagen_final)
        coleccion_productos.insert_one(producto.toDBCollection())

        return redirect(url_for('listar_productos'))

    return render_template('nuevo_producto.html')
# Para mostrar detalle del producto
@app.route('/products/<id>')
def detalle_producto(id):
    try:
        producto = coleccion_productos.find_one({'_id': ObjectId(id)})
    except Exception:
        return redirect(url_for('listar_productos'))

    if not producto:
        return redirect(url_for('listar_productos'))

    return render_template('detalle_producto.html', producto=producto)
@app.route('/products/<id>/edit', methods=['GET', 'POST'])
# Editar un producto
def editar_producto(id):
    try:
        producto = coleccion_productos.find_one({'_id': ObjectId(id)})
    except Exception:
        return redirect(url_for('listar_productos'))

    if not producto:
        return redirect(url_for('listar_productos'))

    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        categoria = request.form.get('categoria', '').strip()
        precio = request.form.get('precio', 0)
        stock = request.form.get('stock', 0)
        descripcion = request.form.get('descripcion', '').strip()

        archivo = request.files.get('imagen_archivo')
        url_imagen = request.form.get('imagen_url', '').strip()

        # Prioridad: 1) Nuevo archivo -> 2) Nueva URL -> 3) Mantener imagen actual
        if archivo and archivo.filename != '':
            nombre_seguro = secure_filename(archivo.filename)
            nombre_unico = f"{uuid.uuid4().hex}_{nombre_seguro}"
            ruta_guardado = os.path.join(CARPETA_SUBIDAS, nombre_unico)
            archivo.save(ruta_guardado)
            imagen_final = f"/static/uploads/{nombre_unico}"
        elif url_imagen:
            imagen_final = url_imagen
        else:
            imagen_final = producto.get('imagen', '/static/uploads/default.svg')

        producto_actualizado = Producto(nombre, descripcion, precio, stock, categoria, imagen_final)
        coleccion_productos.update_one(
            {'_id': ObjectId(id)},
            {'$set': producto_actualizado.toDBCollection()}
        )
        evaluar_y_generar_alerta_stock(id, nombre, stock)

        return redirect(url_for('listar_productos'))

    return render_template('editar_producto.html', producto=producto)
# Eliminar producto
@app.route('/products/<id>/delete', methods=['GET', 'POST'])
def eliminar_producto(id):
    try:
        producto = coleccion_productos.find_one({'_id': ObjectId(id)})
    except Exception:
        return redirect(url_for('listar_productos'))

    if not producto:
        return redirect(url_for('listar_productos'))

    if request.method == 'POST':
        coleccion_productos.delete_one({'_id': ObjectId(id)})
        return redirect(url_for('listar_productos'))

    return render_template('eliminar_producto.html', producto=producto)
## Carrito de compras
@app.route('/cart/add/<id>', methods=['POST'])
def agregar_al_carrito(id):
    try:
        modificar_carrito(db, session['usuario'], ObjectId(id), 'agregar')
    except (ValueError, ConflictoCarrito):
        flash('No se pudo agregar el producto', 'warning')
    return redirect(url_for('listar_productos'))


def recalcular_total_carrito():
    carrito = coleccion_carritos.find_one({'usuario_id': session.get('usuario')})
    if carrito:
        items = carrito.get('items', [])
        total = round(sum(float(i.get('subtotal', 0)) for i in items), 2)
        coleccion_carritos.update_one(
            {'usuario_id': session.get('usuario')},
            {'$set': {'total_general': total, 'fecha': datetime.now()}}
        )


@app.route('/cart')
def ver_carrito():
    carrito = coleccion_carritos.find_one({'usuario_id': session.get('usuario')})
    items_vista = []
    total_general = 0.0

    if carrito and carrito.get('items'):
        for item in carrito['items']:
            prod_id = item.get('producto_id')
            stock_disp = 0
            imagen = '/static/uploads/default.svg'
            try:
                prod_db = coleccion_productos.find_one({'_id': ObjectId(prod_id)})
                if prod_db:
                    stock_disp = int(prod_db.get('stock', 0))
                    imagen = prod_db.get('imagen', imagen)
            except Exception:
                pass

            items_vista.append({
                'producto_id': prod_id,
                'nombre': item.get('nombre'),
                'precio_unitario': float(item.get('precio_unitario', 0)),
                'cantidad': int(item.get('cantidad', 1)),
                'subtotal': float(item.get('subtotal', 0)),
                'stock_disponible': stock_disp,
                'imagen': imagen
            })
        total_general = round(sum(i['subtotal'] for i in items_vista), 2)

    return render_template('carrito.html', items=items_vista, total_general=total_general, clave_compra=secrets.token_urlsafe(32))


@app.route('/cart/update/<id>', methods=['POST'])
def actualizar_cantidad_carrito(id):
    try:
        modificar_carrito(db, session['usuario'], ObjectId(id), request.form.get('accion'))
    except (ValueError, ConflictoCarrito):
        flash('No se pudo modificar el carrito', 'warning')
    return redirect(url_for('ver_carrito'))

@app.route('/cart/remove/<id>', methods=['POST'])
def eliminar_del_carrito(id):
    try:
        modificar_carrito(db, session['usuario'], ObjectId(id), 'quitar')
    except (ValueError, ConflictoCarrito):
        flash('No se pudo modificar el carrito', 'warning')
    return redirect(url_for('ver_carrito'))

@app.route('/cart/checkout', methods=['POST'])
def procesar_checkout():
    try:
        venta = confirmar_venta(db, session['usuario'], request.form.get('clave_compra', ''),
                                request.form.get('metodo_pago', ''))
    except VentaInvalida as e:
        flash(str(e), 'warning')
        return redirect(url_for('ver_carrito'))
    return render_template('comprobante_venta.html', venta=venta, venta_id=venta['_id'])

@app.route('/notifications')
def ver_notificaciones():
    notificaciones = list(coleccion_notificaciones.find().sort('fecha', -1))
    return render_template('notificaciones.html', notificaciones=notificaciones)


@app.route('/notifications/<id>/read', methods=['POST'])
def marcar_notificacion_leida(id):
    try:
        coleccion_notificaciones.update_one(
            {'_id': ObjectId(id)},
            {'$set': {'leida': True}}
        )
    except Exception:
        pass
    return redirect(url_for('ver_notificaciones'))


@app.route('/notifications/read-all', methods=['POST'])
def marcar_todas_notificaciones_leidas():
    coleccion_notificaciones.update_many(
        {'leida': False},
        {'$set': {'leida': True}}
    )
    return redirect(url_for('ver_notificaciones'))
if __name__ == '__main__':
    app.run(debug=False, port=4000)
