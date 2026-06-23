# 🎂 D'Gallia — Pastelería Artesanal

Página web de la pastelería **D'Gallia** (proyecto de Dayana), hecha con **Flask + Bootstrap 5**.
Incluye una tienda pública interactiva y un panel de administración completo.

---

## ✨ Qué incluye

**Tienda pública**
- Página de inicio elegante (hero, catálogo, historia, contacto)
- Filtro de productos por categoría
- Carrito de compras interactivo (agregar, sumar, restar, quitar)
- Al confirmar el pedido se registra el cliente y la compra en la base de datos

**Panel de administración** (`/admin`)
- **Dashboard** con tarjetas de resumen (productos, ingresos, pedidos, clientes) y gráficos
- **Productos**: agregar, editar y eliminar (CRUD completo con modales)
- **Movimientos**: ver las compras de cada cliente y marcarlas como entregadas

---

## 🚀 Cómo ejecutarlo en tu computadora (VS Code + Python)

1. Abre la carpeta del proyecto en **Visual Studio Code**.
2. Abre una terminal (`Ctrl + ñ`) y crea un entorno virtual:
   ```bash
   python -m venv venv
   venv\Scripts\activate        # En Windows
   # source venv/bin/activate   # En Mac/Linux
   ```
3. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
4. Ejecuta la aplicación:
   ```bash
   python app.py
   ```
5. Abre en el navegador 👉 **http://localhost:5000**

> La base de datos (con productos y pedidos de ejemplo) se crea sola la primera vez.

### 🔑 Acceso al panel
- Usuario: **dayana**
- Contraseña: **dgallia2026**

---

## ☁️ Subir a GitHub

1. Crea un repositorio nuevo en GitHub (por ejemplo `dgallia`).
2. En la terminal, dentro de la carpeta del proyecto:
   ```bash
   git init
   git add .
   git commit -m "Pastelería D'Gallia con Flask"
   git branch -M main
   git remote add origin https://github.com/TU-USUARIO/dgallia.git
   git push -u origin main
   ```

---

## 🌐 Desplegar en Render (que quede online)

1. Entra a **https://render.com** e inicia sesión con GitHub.
2. Clic en **New + → Web Service** y elige el repositorio `dgallia`.
3. Render detecta el archivo `render.yaml` automáticamente. Si pide los datos a mano:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
   - **Environment:** Python 3
4. Clic en **Create Web Service** y espera unos minutos.
5. ¡Listo! Tu página queda online en una URL como `https://dgallia.onrender.com`

> ⚠️ **Importante:** en el plan gratuito de Render el almacenamiento es temporal,
> así que la base SQLite se reinicia cada cierto tiempo (vuelve a cargar los datos
> de ejemplo). Para una base permanente puedes crear una base **PostgreSQL** gratis
> en Render y poner su URL en la variable de entorno `DATABASE_URL`. La app ya está
> preparada para usarla automáticamente.

---

## 📁 Estructura del proyecto

```
dgallia/
├── app.py                  # Backend Flask (rutas, modelos, base de datos)
├── requirements.txt        # Dependencias
├── Procfile                # Comando de arranque para Render
├── render.yaml             # Configuración de despliegue
├── static/
│   ├── css/style.css       # Diseño de la marca
│   └── js/storefront.js    # Carrito interactivo
└── templates/
    ├── base.html           # Plantilla de la tienda
    ├── index.html          # Página principal
    ├── login.html          # Acceso al panel
    └── admin/
        ├── base_admin.html # Plantilla del panel
        ├── dashboard.html  # Dashboard con gráficos
        ├── productos.html  # CRUD de productos
        └── movimientos.html# Compras de clientes
```

---
Hecho con 🤍 para D'Gallia · 2026
