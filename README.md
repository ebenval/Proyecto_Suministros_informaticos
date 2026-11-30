# SuministrosIT — Sistema de Gestión de Suministros Informáticos

Aplicación web desarrollada con **Django (Python)** para la gestión de una empresa de suministros informáticos: productos, proveedores, ventas y clientes, con control de acceso por roles.

---

## Funcionalidades principales

- Catálogo de productos con búsqueda, filtros (categoría, stock bajo) y paginación
- Alertas de stock bajo con un único criterio en toda la aplicación (stock ≤ 90 % del mínimo)
- Compra para clientes con validación de stock y descuento de stock atómico
- Ventas con estados: toda compra nace **pendiente** y el admin o el vendedor la **completa** o la **cancela** (al cancelar se devuelve el stock)
- IVA por producto, guardado en cada venta
- Proveedores con facturación total (descuento + IVA del proveedor)
- Reportes con gráfica de evolución mensual (Chart.js), más vendidos y ventas por categoría
- 3 roles (Administrador, Vendedor, Cliente) con menú y permisos propios
- Seguridad: configuración en `.env`, cookies seguras y HTTPS en producción, bloqueo tras 5 intentos de login fallidos (django-axes), Content-Security-Policy estricta, validación de imágenes
- Interfaz en español y hora de Madrid
- 240 tests automatizados

---

## Requisitos previos

### Obligatorio instalar manualmente

| Requisito | Versión mínima | Descarga |
|-----------|---------------|---------|
| Python | 3.12+ | https://www.python.org/downloads/ (lo exige Django 6.1; probado con 3.14) |
| Git | cualquiera | https://git-scm.com/downloads (solo para la opción A) |

> `pip` viene incluido con Python. No necesita instalación separada.

### Se instalan automáticamente con `pip install -r requirements.txt`

| Paquete | Versión | Para qué sirve |
|---------|---------|---------------|
| Django | 6.1.3 (fijada) | Framework web (ORM, Auth, Admin, Templates, CSP) |
| Pillow | 13.0.0 (fijada) | Validación de las imágenes de productos |
| python-dotenv | 1.2.4 (fijada) | Lectura del fichero `.env` |
| django-axes | 9.1.0 (fijada) | Bloqueo temporal tras intentos de login fallidos |

### No requiere instalación adicional

| Tecnología | Motivo |
|-----------|--------|
| SQLite | Incluido en Python: no necesita servidor de base de datos |
| Chart.js 4.4.0 | Lo descarga el navegador desde `cdn.jsdelivr.net` al abrir reportes (con comprobación de integridad SRI) |

> La página de reportes necesita **conexión a Internet** para cargar Chart.js. El resto funciona sin conexión.

### Solo Windows

PowerShell está incluido en Windows 10 y 11. Si la activación del entorno virtual está bloqueada:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## Instalación — Opción A: descargando desde GitHub

> Usa esta opción si tienes Git instalado.

**Paso 1 — Verificar que Python está instalado correctamente**

```powershell
python --version
pip --version
```

`python --version` debe mostrar 3.12 o superior. Si `python` no se reconoce, reinstala Python marcando la casilla "Add Python to PATH".

**Paso 2 — Clonar el repositorio**

```powershell
git clone https://github.com/ebenval/Proyecto_Suministros_informaticos.git
cd Proyecto_Suministros_informaticos
```

**Paso 3 — Crear el entorno virtual**

```powershell
python -m venv .venv
```

> Un entorno virtual es una carpeta aislada donde se instalan las dependencias del proyecto sin afectar al resto del sistema.

**Paso 4 — Activar el entorno virtual**

```powershell
.\.venv\Scripts\Activate.ps1
```

Sabrás que está activo porque el prompt cambia a `(.venv) PS C:\...`. Si da error de permisos, ejecuta el `Set-ExecutionPolicy` de arriba y vuelve a intentarlo.

**Paso 5 — Instalar dependencias**

```powershell
pip install -r requirements.txt
```

**Paso 6 — Crear el fichero `.env` (obligatorio)**

Sin él, la aplicación no arranca: la clave secreta no está en el código. Copia la plantilla y genera una clave nueva:

```powershell
copy .env.example .env
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

Abre `.env` con un editor y pega la clave generada en `DJANGO_SECRET_KEY=`. Para desarrollo local deja `DJANGO_DEBUG=True`. Ver [Variables de entorno](#variables-de-entorno-obligatorio).

**Paso 7 — Aplicar migraciones**

Crea la base de datos SQLite (`db.sqlite3`) con todas las tablas:

```powershell
python manage.py migrate
```

Debe terminar con `OK` en todas las líneas.

**Paso 8 — Poblar la base de datos con datos de prueba**

```powershell
python manage.py poblar_bd
```

Crea 6 usuarios, 4 proveedores, 10 productos, ventas completadas de los últimos 12 meses (incluido el actual, como la gráfica de reportes) y compras recibidas de los últimos 6. Para limpiar y recrear desde cero:

```powershell
python manage.py poblar_bd --limpiar
```

**Paso 9 — Verificar que los tests pasan**

```powershell
python manage.py test core
```

Resultado esperado: `Ran 240 tests ... OK` (unos 10 segundos). Los tests no leen `.env`.

**Paso 10 — Arrancar el servidor**

```powershell
python manage.py runserver
```

Abre el navegador en `http://127.0.0.1:8000`

---

## Instalación — Opción B: descargando el ZIP (sin Git)

**Paso 1 — Verificar que Python está instalado** (3.12 o superior)

```powershell
python --version
pip --version
```

Si no lo está, descarga Python desde https://www.python.org/downloads/ marcando la casilla **"Add Python to PATH"**.

**Paso 2 — Descargar el proyecto como ZIP**

Entra en https://github.com/ebenval/Proyecto_Suministros_informaticos, pulsa el botón verde **"Code"** y selecciona **"Download ZIP"**. Extrae el contenido en una carpeta de tu equipo, por ejemplo `C:\Proyectos\Proyecto_Suministros_informaticos`.

**Paso 3 — Abrir PowerShell en la carpeta del proyecto**

```powershell
cd C:\Proyectos\Proyecto_Suministros_informaticos
```

O abre la carpeta en el Explorador de Windows, haz clic derecho en un espacio vacío y selecciona "Abrir en Terminal".

**Pasos 4 a 11** — Igual que los pasos 3 a 10 de la opción A: crear y activar el entorno virtual, instalar dependencias, **crear el `.env`**, `migrate`, `poblar_bd`, tests y `runserver`.

---

## Credenciales de prueba

Las crea `python manage.py poblar_bd`:

| Usuario | Contraseña | Rol |
|---------|-----------|-----|
| `admin` | `Teclado-Rojo-2026` | Administrador (y superusuario de Django) |
| `vendedor1`, `vendedor2` | `Monitor-Azul-2026` | Vendedor |
| `cliente1`, `cliente2`, `cliente3` | `Raton-Verde-2026` | Cliente |

> ⚠️ **Solo para desarrollo local.** Estas contraseñas son públicas (están en este documento y en `core/management/commands/poblar_bd.py`). No uses `poblar_bd` en producción: allí crea el superusuario con `python manage.py createsuperuser` y una contraseña propia. Cada ejecución de `poblar_bd` restablece la contraseña y el rol de las cuentas demo (también de `admin`, que `--limpiar` conserva). Todas cumplen la política de contraseñas (`AUTH_PASSWORD_VALIDATORS`).

Los usuarios que se registran desde `/register/` son **clientes**. Para cambiar el rol de alguien: `/admin/` → *Roles de Usuarios*.

---

## URLs de la aplicación

| URL | Descripción | Quién |
|-----|-------------|-------|
| `/login/`, `/register/` | Iniciar sesión y registrarse | Cualquiera |
| `/dashboard/` | Panel principal (distinto para cada rol) | Con sesión |
| `/productos/` | Catálogo | Todos los roles |
| `/productos/crear/`, `/productos/<id>/editar/` | Alta y edición de productos | Admin |
| `/proveedores/` | Proveedores y su ficha | Admin y vendedor |
| `/proveedores/crear/` | Alta de proveedores | Admin |
| `/ventas/` | Ventas (el cliente ve solo las suyas) | Todos los roles |
| `/ventas/crear/` | Comprar | Cliente |
| `/reportes/` | Gráfica y estadísticas | Admin |
| `/admin/` | Panel de administración de Django | Usuarios con `is_staff` |

La edición de proveedores y la gestión de compras a proveedores se hacen desde `/admin/` (no tienen pantallas propias).

---

## Problemas frecuentes

**`ImproperlyConfigured: Falta DJANGO_SECRET_KEY` al arrancar**
No existe el fichero `.env` o le falta la clave. Sigue el paso 6 de la instalación.

**`python` no se reconoce como comando**
Python no está en el PATH. Reinstala Python marcando "Add Python to PATH" o añádelo manualmente en las variables de entorno de Windows.

**Error al instalar dependencias (`No matching distribution found for Django==6.1.3`)**
Tu Python es anterior a 3.12. Instala Python 3.12 o superior y vuelve a crear el entorno virtual.

**Error al activar el entorno virtual**
Ejecuta `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` y vuelve a intentarlo.

**`no such table` al arrancar o al iniciar sesión**
Faltan migraciones (también las de django-axes). Ejecuta `python manage.py migrate`.

**La web redirige a `https://` en local**
Tienes `DJANGO_DEBUG=False` en `.env`: en ese modo se fuerza HTTPS. Para desarrollo pon `DJANGO_DEBUG=True` (o `DJANGO_HTTPS=False` si quieres probar sin `DEBUG`).

**Las gráficas no aparecen en reportes**
Chart.js 4.4.0 se carga desde `cdn.jsdelivr.net` con comprobación de integridad (SRI) y la política de seguridad (CSP) solo permite ese fichero exacto. Verifica que tienes conexión a Internet y que tu red no bloquea `cdn.jsdelivr.net`. Si actualizas Chart.js, cambia a la vez la URL y el `integrity` de `core/templates/core/reportes.html` y `CHART_JS_URL` en `mysite/settings.py`; con un hash incorrecto el navegador no ejecuta el script (lo verás en la consola).

**La imagen de un producto no se acepta**
Solo se admiten imágenes **JPG, PNG o WEBP** de **2 MB como máximo**. Se comprueba el contenido real del fichero, así que renombrar un GIF a `.png` no sirve: conviértelo antes. Las imágenes se guardan en `media/productos/` (la carpeta se crea sola) con un nombre aleatorio.

**"Demasiados intentos fallidos" al iniciar sesión (error 429)**
Tras **5 intentos fallidos seguidos** con el mismo usuario desde el mismo equipo, ese usuario queda bloqueado **15 minutos** en ese equipo (en `/login/` y en `/admin/login/`), aunque luego escribas bien la contraseña. Otros usuarios no se ven afectados. Puedes esperar o desbloquear a mano:

```powershell
# Desbloquear a todos los usuarios e IPs
python manage.py axes_reset

# Desbloquear solo un usuario
python manage.py axes_reset_username admin

# Desbloquear solo una IP
python manage.py axes_reset_ip 127.0.0.1
```

También puedes ver y borrar los intentos registrados en `/admin/` → *Axes* → *Access attempts*.

**`ModuleNotFoundError: No module named 'django'`**
El entorno virtual no está activo. Ejecuta `.\.venv\Scripts\Activate.ps1` antes de cualquier comando.

---

## Comandos útiles

```powershell
# Arrancar el servidor
python manage.py runserver

# Aplicar migraciones
python manage.py migrate

# Poblar base de datos / limpiar y repoblar
python manage.py poblar_bd
python manage.py poblar_bd --limpiar

# Ejecutar tests (con detalle: --verbosity=2)
python manage.py test core

# Crear superusuario manualmente (recibe el rol admin automáticamente)
python manage.py createsuperuser

# Desbloquear cuentas bloqueadas por intentos fallidos
python manage.py axes_reset
```

---

## Variables de entorno (obligatorio)

La configuración sensible se lee de un archivo `.env` en la raíz del proyecto, que **no se versiona** (está en `.gitignore`). La plantilla `.env.example` no contiene secretos. Sin `DJANGO_SECRET_KEY` la aplicación no arranca (los tests sí, con una clave propia y sin leer `.env`).

| Variable | Por defecto | Descripción |
|----------|-------------|-------------|
| `DJANGO_SECRET_KEY` | — (obligatoria) | Clave secreta; genera una nueva (paso 6) y no la compartas |
| `DJANGO_DEBUG` | `False` | `True` solo en desarrollo local |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Hosts permitidos, separados por comas |
| `DJANGO_HTTPS` | `True` si `DEBUG=False` | Cookies `Secure`, redirección a HTTPS y HSTS |
| `DJANGO_HSTS_SECONDS` | `3600` | Duración de HSTS cuando `DJANGO_HTTPS` está activo |
| `DJANGO_AXES_ENABLED` | `True` | Bloqueo tras 5 intentos de login fallidos (no lo desactives en producción) |

La sesión caduca a las **8 horas**.

---

## Estructura del proyecto

```
Proyecto_Suministros_informaticos/
├── core/                       # App principal
│   ├── models.py               # Modelos de datos (UserRole, Proveedor, Producto, Venta, CompraProveedor)
│   ├── views.py                # Vistas
│   ├── forms.py                # Formularios con validación
│   ├── auth.py                 # Decorador requiere_rol
│   ├── signals.py              # Señal post_save: rol automático al crear usuarios
│   ├── imagenes.py             # Validación y nombre aleatorio de las imágenes
│   ├── admin.py                # Panel de administración
│   ├── apps.py                 # Configuración de la app (registra las señales)
│   ├── tests.py                # 38 tests originales
│   ├── test_auditoria.py       # 202 tests de la auditoría
│   ├── migrations/             # 0001 a 0007
│   ├── management/commands/
│   │   └── poblar_bd.py        # Datos de prueba
│   ├── templates/core/         # Plantillas (base, login, dashboard, productos/, proveedores/, ventas/...)
│   └── static/core/
│       ├── css/                # style.css y utilidades.css
│       ├── js/                 # main.js, compra.js y reportes.js
│       └── img/                # favicon y imagen por defecto
├── mysite/
│   ├── settings.py             # Configuración (lee .env)
│   └── urls.py
├── media/                      # Imágenes subidas (se crea sola; no se versiona)
├── manage.py
├── requirements.txt
├── .env.example                # Plantilla de configuración (sin secretos)
├── README.md
├── DOCUMENTACION.md
└── AUDITORIA.md                # Informe de la auditoría y su estado
```

`db.sqlite3` y `.env` se crean en local (pasos 6 y 7) y no se versionan.

---

## Documentación completa

Consulta [DOCUMENTACION.md](DOCUMENTACION.md) para el modelo de datos, las funcionalidades, la tabla de permisos y las decisiones técnicas, y [AUDITORIA.md](AUDITORIA.md) para los hallazgos de la auditoría y cómo se corrigieron.

---

**Versión**: 3.0 | **Actualización**: noviembre de 2026
