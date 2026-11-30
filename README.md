# SuministrosIT — Sistema de Gestión de Suministros Informáticos

Aplicación web desarrollada con **Django (Python)** para la gestión integral de una empresa de suministros informáticos. Permite administrar productos, proveedores, ventas y clientes con control de acceso por roles.

---

## Funcionalidades principales

- Gestión de inventario con alertas automáticas de stock bajo (90% del mínimo)
- Catálogo de productos con búsqueda, filtros y compra para clientes
- Administración completa de proveedores con facturación e IVA
- Sistema de ventas con descuento de stock atómico
- Reportes con gráfica de evolución mensual (Chart.js)
- Control de acceso con 3 roles: Administrador, Vendedor y Cliente
- Panel de administración Django integrado
- 38 tests automatizados

---

## Requisitos previos

### Obligatorio instalar manualmente

| Requisito | Versión mínima | Descarga |
|-----------|---------------|---------|
| Python | 3.12+ | https://www.python.org/downloads/ (lo exige Django 6.1; probado con 3.14) |
| Git | cualquiera | https://git-scm.com/downloads |

> `pip` viene incluido con Python. No necesita instalación separada.

### Se instalan automáticamente con `pip install -r requirements.txt`

| Paquete | Versión | Para qué sirve |
|---------|---------|---------------|
| Django | 6.1.3 (fijada) | Framework web (ORM, Auth, Admin, Templates) |
| Pillow | 13.0.0 (fijada) | Procesamiento de imágenes de productos |
| python-dotenv | 1.2.4 (fijada) | Carga de variables de entorno desde .env |
| django-axes | 9.1.0 (fijada) | Bloqueo temporal tras intentos de login fallidos |

### No requiere instalación adicional

| Tecnología | Motivo |
|-----------|--------|
| SQLite | Incluido en Python — no necesita servidor de base de datos |
| Chart.js | Se carga desde CDN en el navegador al abrir reportes |

> Chart.js requiere **conexión a Internet** al abrir la página de reportes.

### Solo Windows

PowerShell está incluido en Windows 10 y 11. Si la activación del entorno virtual está bloqueada:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## Instalación — Opción A: descargando desde GitHub

> Usa esta opción si tienes Git instalado y cuenta en GitHub.

**Paso 1 — Verificar que Python está instalado correctamente**

```powershell
python --version
pip --version
```

Ambos deben devolver un número de versión. Si `python` no se reconoce, añade Python al PATH durante la instalación marcando la casilla "Add Python to PATH".

**Paso 2 — Clonar el repositorio**

```powershell
git clone https://github.com/ebenval/django_prueba.git
cd django_prueba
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

Sabrás que está activo porque el prompt cambia a `(.venv) PS C:\...`

Si da error de permisos:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Y vuelve a ejecutar el paso 4.

**Paso 5 — Instalar dependencias**

```powershell
pip install -r requirements.txt
```

Esto instala Django, Pillow y python-dotenv automáticamente. Puede tardar un par de minutos.

**Paso 6 — Configurar carpeta de imágenes**

Crea la carpeta donde se guardarán las imágenes de productos:

```powershell
mkdir media
mkdir media\productos
```

**Paso 7 — Aplicar migraciones**

Crea la base de datos SQLite con todas las tablas:

```powershell
python manage.py migrate
```

Debe terminar con `OK` en todas las líneas.

**Paso 8 — Poblar la base de datos con datos de prueba**

```powershell
python manage.py poblar_bd
```

Crea 6 usuarios, 4 proveedores, 10 productos, ventas históricas de los últimos 12 meses (incluido el actual, como la gráfica de reportes) y compras de los últimos 6. Para limpiar y recrear desde cero:

```powershell
python manage.py poblar_bd --limpiar
```

**Paso 9 — Verificar que los tests pasan**

```powershell
python manage.py test core --verbosity=2
```

Resultado esperado: `Ran 38 tests ... OK`

**Paso 10 — Arrancar el servidor**

```powershell
python manage.py runserver
```

Abre el navegador en `http://127.0.0.1:8000`

---

## Instalación — Opción B: descargando el ZIP (sin GitHub)

> Usa esta opción si no tienes Git o no quieres usar GitHub.

**Paso 1 — Verificar que Python está instalado**

```powershell
python --version
pip --version
```

Si no están instalados, descarga Python desde https://www.python.org/downloads/ marcando la casilla **"Add Python to PATH"** durante la instalación.

**Paso 2 — Descargar el proyecto como ZIP**

Entra en https://github.com/ebenval/django_prueba, pulsa el botón verde **"Code"** y selecciona **"Download ZIP"**. Extrae el contenido en una carpeta de tu equipo, por ejemplo `C:\Proyectos\django_prueba`.

**Paso 3 — Abrir PowerShell en la carpeta del proyecto**

Navega hasta la carpeta donde extrajiste el ZIP:

```powershell
cd C:\Proyectos\django_prueba
```

O más fácil: abre la carpeta en el Explorador de Windows, haz clic derecho en un espacio vacío y selecciona "Abrir en Terminal".

**Paso 4 — Crear el entorno virtual**

```powershell
python -m venv .venv
```

**Paso 5 — Activar el entorno virtual**

```powershell
.\.venv\Scripts\Activate.ps1
```

El prompt cambia a `(.venv) PS C:\...` cuando está activo.

Si da error de permisos:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Y vuelve a ejecutar el paso 5.

**Paso 6 — Instalar dependencias**

```powershell
pip install -r requirements.txt
```

**Paso 7 — Configurar carpeta de imágenes**

```powershell
mkdir media
mkdir media\productos
```

**Paso 8 — Aplicar migraciones**

```powershell
python manage.py migrate
```

**Paso 9 — Poblar la base de datos con datos de prueba**

```powershell
python manage.py poblar_bd
```

**Paso 10 — Verificar que los tests pasan**

```powershell
python manage.py test core --verbosity=2
```

Resultado esperado: `Ran 38 tests ... OK`

**Paso 11 — Arrancar el servidor**

```powershell
python manage.py runserver
```

Abre el navegador en `http://127.0.0.1:8000`

---

## Credenciales de prueba

| Usuario | Contraseña | Rol |
|---------|-----------|-----|
| `admin` | `Teclado-Rojo-2026` | Administrador — acceso total |
| `vendedor1`, `vendedor2` | `Monitor-Azul-2026` | Vendedor — productos y proveedores |
| `cliente1`, `cliente2`, `cliente3` | `Raton-Verde-2026` | Cliente — catálogo y compras |

> ⚠️ **Solo para desarrollo local.** Estas contraseñas son públicas (están en este documento y en `core/management/commands/poblar_bd.py`). No uses `poblar_bd` en producción: allí crea el superusuario con `python manage.py createsuperuser` y una contraseña propia. Cada ejecución de `poblar_bd` restablece la contraseña y el rol de las cuentas demo (también de `admin`, que `--limpiar` conserva). Todas cumplen la política de contraseñas (`AUTH_PASSWORD_VALIDATORS`).

---

## URLs de la aplicación

| URL | Descripción |
|-----|-------------|
| `http://127.0.0.1:8000` | Aplicación principal |
| `http://127.0.0.1:8000/admin` | Panel de administración Django |

---

## Problemas frecuentes

**`python` no se reconoce como comando**
Python no está en el PATH. Reinstala Python marcando "Add Python to PATH" o añádelo manualmente en las variables de entorno de Windows.

**Error al activar el entorno virtual**
Ejecuta `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` y vuelve a intentarlo.

**`No such table` al arrancar**
No se han aplicado las migraciones. Ejecuta `python manage.py migrate`.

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

También puedes ver y borrar los intentos registrados en `/admin/` → *Axes* → *Access attempts*. Si acabas de actualizar el proyecto y falla con `no such table: axes_accessattempt`, ejecuta `python manage.py migrate`.

**`ModuleNotFoundError: No module named 'django'`**
El entorno virtual no está activo. Ejecuta `.\.venv\Scripts\Activate.ps1` antes de cualquier comando.

---

## Comandos útiles

```powershell
# Arrancar el servidor
python manage.py runserver

# Aplicar migraciones
python manage.py migrate

# Poblar base de datos
python manage.py poblar_bd

# Limpiar y repoblar
python manage.py poblar_bd --limpiar

# Ejecutar tests
python manage.py test core --verbosity=2

# Crear superusuario manualmente
python manage.py createsuperuser

# Desbloquear cuentas bloqueadas por intentos fallidos
python manage.py axes_reset
```

---

## Variables de entorno (obligatorio)

La configuración sensible se lee de un archivo `.env` en la raíz del proyecto, que **no se versiona**. Sin `DJANGO_SECRET_KEY` la aplicación no arranca (los tests sí, con una clave propia). Copia la plantilla y genera una clave nueva:

```powershell
copy .env.example .env
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

| Variable | Por defecto | Descripción |
|----------|-------------|-------------|
| `DJANGO_SECRET_KEY` | — (obligatoria) | Clave secreta; pega la generada arriba |
| `DJANGO_DEBUG` | `False` | `True` solo en desarrollo local |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Hosts permitidos, separados por comas |
| `DJANGO_HTTPS` | `True` si `DEBUG=False` | Cookies `Secure`, redirección a HTTPS y HSTS |
| `DJANGO_AXES_ENABLED` | `True` | Bloqueo tras 5 intentos de login fallidos (no lo desactives en producción) |

---

## Estructura del proyecto

```
django_prueba/
├── core/                   # App principal
│   ├── models.py           # 5 modelos de datos
│   ├── views.py            # Lógica de vistas
│   ├── forms.py            # Formularios con validación
│   ├── auth.py             # Decorador requiere_rol
│   ├── signals.py          # Señal post_save: rol automático al crear usuarios
│   ├── admin.py            # Panel administrativo
│   ├── tests.py            # 38 tests automatizados
│   ├── management/
│   │   └── commands/
│   │       └── poblar_bd.py
│   ├── templates/
│   └── static/
├── mysite/
│   ├── settings.py
│   └── urls.py
├── media/                  # Imágenes subidas (crear manualmente)
├── requirements.txt
├── README.md
└── DOCUMENTACION.md
```

---

## Documentación completa

Consulta `DOCUMENTACION.md` para información detallada sobre arquitectura, modelo de datos, requisitos funcionales y evolutivos.

---

**Versión**: 2.0 | **Actualización**: Abril 2026
