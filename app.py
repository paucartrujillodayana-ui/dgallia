"""
D'Gallia — Pastelería artesanal
Aplicación web en Flask con tienda pública interactiva y panel de administración.
Proyecto de Dayana.
"""
import os
from datetime import datetime, timedelta
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dgallia-clave-secreta-cambiala")

# Base de datos: usa la variable DATABASE_URL si existe (Render/PostgreSQL),
# de lo contrario usa SQLite local.
db_url = os.environ.get("DATABASE_URL", "")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

# Carpeta para la base SQLite (se crea si no existe, necesario en Render)
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
os.makedirs(INSTANCE_DIR, exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = db_url or f"sqlite:///{os.path.join(INSTANCE_DIR, 'dgallia.db')}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# Credenciales del panel (puedes cambiarlas con variables de entorno)
ADMIN_USER = os.environ.get("ADMIN_USER", "dayana")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "dgallia2026")


# ---------------------------------------------------------------------------
# Modelos
# ---------------------------------------------------------------------------
class Producto(db.Model):
    __tablename__ = "productos"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    descripcion = db.Column(db.Text, default="")
    categoria = db.Column(db.String(60), default="Tortas")
    precio = db.Column(db.Float, nullable=False, default=0.0)
    stock = db.Column(db.Integer, default=0)
    imagen = db.Column(db.String(255), default="")
    activo = db.Column(db.Boolean, default=True)
    creado = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "categoria": self.categoria,
            "precio": self.precio,
            "stock": self.stock,
            "imagen": self.imagen,
            "activo": self.activo,
        }


class Cliente(db.Model):
    __tablename__ = "clientes"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), default="")
    telefono = db.Column(db.String(40), default="")
    creado = db.Column(db.DateTime, default=datetime.utcnow)
    ventas = db.relationship("Venta", backref="cliente", lazy=True)


class Venta(db.Model):
    __tablename__ = "ventas"
    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id"), nullable=False)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    total = db.Column(db.Float, default=0.0)
    estado = db.Column(db.String(40), default="Pendiente")  # Pendiente / Entregado
    items = db.relationship("VentaItem", backref="venta", lazy=True,
                            cascade="all, delete-orphan")


class VentaItem(db.Model):
    __tablename__ = "venta_items"
    id = db.Column(db.Integer, primary_key=True)
    venta_id = db.Column(db.Integer, db.ForeignKey("ventas.id"), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"))
    nombre_producto = db.Column(db.String(120))
    cantidad = db.Column(db.Integer, default=1)
    precio_unitario = db.Column(db.Float, default=0.0)


# ---------------------------------------------------------------------------
# Decorador de autenticación
# ---------------------------------------------------------------------------
def login_requerido(f):
    @wraps(f)
    def envoltura(*args, **kwargs):
        if not session.get("admin"):
            flash("Inicia sesión para entrar al panel.", "warning")
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return envoltura


# ---------------------------------------------------------------------------
# Rutas públicas (la tienda)
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    categoria = request.args.get("categoria", "Todas")
    consulta = Producto.query.filter_by(activo=True)
    if categoria and categoria != "Todas":
        consulta = consulta.filter_by(categoria=categoria)
    productos = consulta.order_by(Producto.creado.desc()).all()

    categorias = [c[0] for c in db.session.query(Producto.categoria)
                  .filter_by(activo=True).distinct().all()]
    destacados = Producto.query.filter_by(activo=True).order_by(
        Producto.id.desc()).limit(3).all()
    return render_template("index.html",
                           productos=productos,
                           categorias=categorias,
                           categoria_activa=categoria,
                           destacados=destacados)


@app.route("/pedido", methods=["POST"])
def pedido():
    """Recibe un pedido del carrito (JSON) y registra la venta + el cliente."""
    datos = request.get_json(silent=True) or {}
    nombre = (datos.get("nombre") or "").strip()
    email = (datos.get("email") or "").strip()
    telefono = (datos.get("telefono") or "").strip()
    carrito = datos.get("items", [])

    if not nombre or not carrito:
        return jsonify({"ok": False, "msg": "Faltan datos del pedido."}), 400

    # Reutiliza el cliente si ya existe por email, si no lo crea
    cliente = None
    if email:
        cliente = Cliente.query.filter_by(email=email).first()
    if not cliente:
        cliente = Cliente(nombre=nombre, email=email, telefono=telefono)
        db.session.add(cliente)
        db.session.flush()

    venta = Venta(cliente_id=cliente.id, estado="Pendiente")
    db.session.add(venta)
    db.session.flush()

    total = 0.0
    for item in carrito:
        prod = Producto.query.get(item.get("id"))
        if not prod:
            continue
        cantidad = max(1, int(item.get("cantidad", 1)))
        total += prod.precio * cantidad
        db.session.add(VentaItem(
            venta_id=venta.id,
            producto_id=prod.id,
            nombre_producto=prod.nombre,
            cantidad=cantidad,
            precio_unitario=prod.precio,
        ))

    venta.total = round(total, 2)
    db.session.commit()
    return jsonify({"ok": True, "msg": "¡Pedido registrado!", "total": venta.total})


# ---------------------------------------------------------------------------
# Autenticación
# ---------------------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form.get("usuario", "")
        clave = request.form.get("clave", "")
        if usuario == ADMIN_USER and clave == ADMIN_PASSWORD:
            session["admin"] = usuario
            flash("¡Bienvenida, Dayana!", "success")
            destino = request.args.get("next") or url_for("dashboard")
            return redirect(destino)
        flash("Usuario o contraseña incorrectos.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("admin", None)
    flash("Sesión cerrada.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Panel de administración
# ---------------------------------------------------------------------------
@app.route("/admin")
@login_requerido
def dashboard():
    total_productos = Producto.query.count()
    total_clientes = Cliente.query.count()
    total_ventas = Venta.query.count()
    ingresos = db.session.query(db.func.sum(Venta.total)).scalar() or 0.0
    stock_total = db.session.query(db.func.sum(Producto.stock)).scalar() or 0

    # Ventas de los últimos 6 meses para el gráfico
    etiquetas, valores = [], []
    hoy = datetime.utcnow().replace(day=1)
    meses_es = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
                "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
    for i in range(5, -1, -1):
        mes = (hoy - timedelta(days=30 * i)).replace(day=1)
        siguiente = (mes + timedelta(days=32)).replace(day=1)
        suma = db.session.query(db.func.sum(Venta.total)).filter(
            Venta.fecha >= mes, Venta.fecha < siguiente).scalar() or 0.0
        etiquetas.append(meses_es[mes.month - 1])
        valores.append(round(suma, 2))

    # Productos más vendidos
    top = db.session.query(
        VentaItem.nombre_producto,
        db.func.sum(VentaItem.cantidad).label("vendidos")
    ).group_by(VentaItem.nombre_producto).order_by(db.desc("vendidos")).limit(5).all()
    top_nombres = [t[0] for t in top]
    top_valores = [int(t[1]) for t in top]

    ultimas_ventas = Venta.query.order_by(Venta.fecha.desc()).limit(5).all()

    return render_template(
        "admin/dashboard.html",
        total_productos=total_productos,
        total_clientes=total_clientes,
        total_ventas=total_ventas,
        ingresos=round(ingresos, 2),
        stock_total=stock_total,
        etiquetas=etiquetas, valores=valores,
        top_nombres=top_nombres, top_valores=top_valores,
        ultimas_ventas=ultimas_ventas,
    )


@app.route("/admin/productos")
@login_requerido
def admin_productos():
    productos = Producto.query.order_by(Producto.id.desc()).all()
    return render_template("admin/productos.html", productos=productos)


@app.route("/admin/productos/guardar", methods=["POST"])
@login_requerido
def guardar_producto():
    pid = request.form.get("id")
    if pid:
        prod = Producto.query.get_or_404(int(pid))
    else:
        prod = Producto()
        db.session.add(prod)

    prod.nombre = request.form.get("nombre", "").strip()
    prod.descripcion = request.form.get("descripcion", "").strip()
    prod.categoria = request.form.get("categoria", "Tortas").strip()
    prod.precio = float(request.form.get("precio") or 0)
    prod.stock = int(request.form.get("stock") or 0)
    prod.imagen = request.form.get("imagen", "").strip()
    prod.activo = bool(request.form.get("activo"))

    db.session.commit()
    flash("Producto guardado correctamente.", "success")
    return redirect(url_for("admin_productos"))


@app.route("/admin/productos/eliminar/<int:pid>", methods=["POST"])
@login_requerido
def eliminar_producto(pid):
    prod = Producto.query.get_or_404(pid)
    db.session.delete(prod)
    db.session.commit()
    flash("Producto eliminado.", "info")
    return redirect(url_for("admin_productos"))


@app.route("/admin/movimientos")
@login_requerido
def admin_movimientos():
    ventas = Venta.query.order_by(Venta.fecha.desc()).all()
    return render_template("admin/movimientos.html", ventas=ventas)


@app.route("/admin/movimientos/estado/<int:vid>", methods=["POST"])
@login_requerido
def cambiar_estado(vid):
    venta = Venta.query.get_or_404(vid)
    venta.estado = "Entregado" if venta.estado == "Pendiente" else "Pendiente"
    db.session.commit()
    return redirect(url_for("admin_movimientos"))


# ---------------------------------------------------------------------------
# Inicialización + datos de ejemplo
# ---------------------------------------------------------------------------
def sembrar_datos():
    """Crea las tablas y carga datos de ejemplo si la base está vacía."""
    db.create_all()
    if Producto.query.count() > 0:
        return

    productos = [
        ("Torta de Chocolate Belga", "Bizcocho húmedo de cacao con ganache de chocolate belga y fresas frescas.", "Tortas", 89.90, 12,
         "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=800&q=80"),
        ("Torta Tres Leches", "Clásica tres leches esponjosa con merengue italiano y canela.", "Tortas", 75.00, 8,
         "https://images.unsplash.com/photo-1565958011703-44f9829ba187?w=800&q=80"),
        ("Cheesecake de Frutos Rojos", "Base de galleta, crema de queso suave y coulis de frutos rojos.", "Tortas", 82.50, 10,
         "https://images.unsplash.com/photo-1533134242443-d4fd215305ad?w=800&q=80"),
        ("Red Velvet", "Terciopelo rojo con frosting de queso crema y un toque de vainilla.", "Tortas", 85.00, 6,
         "https://images.unsplash.com/photo-1586788224331-947f68671cf1?w=800&q=80"),
        ("Cupcakes Surtidos (x6)", "Media docena de cupcakes decorados a mano, sabores variados.", "Postres", 36.00, 20,
         "https://images.unsplash.com/photo-1426869981800-95ebf51ce900?w=800&q=80"),
        ("Macarons Franceses (x12)", "Caja de doce macarons artesanales en colores pastel.", "Postres", 48.00, 15,
         "https://images.unsplash.com/photo-1569864358642-9d1684040f43?w=800&q=80"),
        ("Alfajores de Maicena (x12)", "Rellenos de manjar blanco y bañados en coco rallado.", "Postres", 28.00, 30,
         "https://images.unsplash.com/photo-1558961363-fa8fdf82db35?w=800&q=80"),
        ("Torta Selva Negra", "Capas de chocolate, crema chantilly y cerezas al licor.", "Tortas", 92.00, 5,
         "https://images.unsplash.com/photo-1571115177098-24ec42ed204d?w=800&q=80"),
    ]
    for n, d, c, p, s, img in productos:
        db.session.add(Producto(nombre=n, descripcion=d, categoria=c,
                                precio=p, stock=s, imagen=img, activo=True))

    clientes = [
        ("María Fernández", "maria.f@gmail.com", "987654321"),
        ("José Quispe", "jose.quispe@gmail.com", "912345678"),
        ("Lucía Torres", "lucia.torres@hotmail.com", "998877665"),
    ]
    objs_clientes = []
    for n, e, t in clientes:
        cli = Cliente(nombre=n, email=e, telefono=t)
        db.session.add(cli)
        objs_clientes.append(cli)
    db.session.flush()

    # Ventas de ejemplo repartidas en meses anteriores
    import random
    db.session.flush()
    todos_prod = Producto.query.all()
    for i in range(14):
        cli = random.choice(objs_clientes)
        dias_atras = random.randint(0, 150)
        venta = Venta(cliente_id=cli.id,
                      fecha=datetime.utcnow() - timedelta(days=dias_atras),
                      estado=random.choice(["Pendiente", "Entregado", "Entregado"]))
        db.session.add(venta)
        db.session.flush()
        total = 0.0
        for prod in random.sample(todos_prod, random.randint(1, 3)):
            cant = random.randint(1, 3)
            total += prod.precio * cant
            db.session.add(VentaItem(venta_id=venta.id, producto_id=prod.id,
                                     nombre_producto=prod.nombre, cantidad=cant,
                                     precio_unitario=prod.precio))
        venta.total = round(total, 2)
    db.session.commit()


with app.app_context():
    sembrar_datos()


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
