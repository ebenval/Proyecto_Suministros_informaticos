# Documentación - Sistema de Gestión de Suministros Informáticos

## Descripción General

Este proyecto es una **aplicación web de gestión de suministros informáticos** desarrollada con **Django** (Python) que permite a una empresa gestionar sus productos, proveedores, ventas y clientes desde una única plataforma web.

Funcionalidades principales:

1. **Gestión de Inventario** — Productos con stock, IVA propio y alertas cuando el stock cae al 90 % del mínimo
2. **Administración de Proveedores** — Datos de contacto, descuento, IVA y facturación total de las compras recibidas
3. **Sistema de Ventas** — Compra para clientes con validación de stock; cada venta pasa de *pendiente* a *completada* o *cancelada*
4. **Control de Acceso** — Login con 3 roles (Admin, Vendedor, Cliente), bloqueo tras intentos fallidos y menú por rol
5. **Reportes y Gráficas** — Evolución mensual de ventas y compras con Chart.js, más vendidos y ventas por categoría
6. **Tests Automatizados** — 240 tests (38 originales y 202 de la auditoría) que cubren modelos, vistas, permisos, formularios, seguridad y rendimiento

---

## Requisitos Mínimos Cumplidos

| Requisito | Estado | Detalle |
|-----------|--------|---------|
| Base de datos | ✅ | SQLite con 5 modelos relacionales y 7 migraciones |
| Programación orientada a objetos | ✅ | Herencia (modelo abstracto), encapsulación, decoradores, métodos de instancia, QuerySet propio |
| Framework Django | ✅ | ORM, Forms, Admin, Templates, señales, Management Commands, CSP |
| Sistema de login y roles | ✅ | 3 roles con el decorador reutilizable `requiere_rol` en todas las vistas que dependen del rol |
| Documentación | ✅ | Este documento + README + AUDITORIA + docstrings en el código |

---

## Stack Tecnológico

| Tecnología | Versión | Uso |
|------------|---------|-----|
| Python | 3.12+ | Lenguaje principal (Django 6.1 lo exige; probado con 3.14) |
| Django | 6.1.3 | Framework web backend |
| SQLite | — | Base de datos (desarrollo) |
| Chart.js | 4.4.0 | Gráficas en reportes (CDN con SRI) |
| Pillow | 13.0.0 | Validación de imágenes de productos |
| python-dotenv | 1.2.4 | Lectura del fichero `.env` |
| django-axes | 9.1.0 | Bloqueo tras intentos de login fallidos |
| HTML5 / CSS3 | — | Frontend responsive |
| JavaScript | ES6+ | Interactividad (ficheros en `static/`, sin JS en línea) |

Las versiones de los paquetes están fijadas en `requirements.txt`.

---

## Estructura del Proyecto

```
Proyecto_Suministros_informaticos/
├── core/                               # App principal
│   ├── models.py                       # Modelos de datos y QuerySet de productos
│   ├── views.py                        # Vistas
│   ├── forms.py                        # Formularios Django
│   ├── admin.py                        # Panel administrativo
│   ├── apps.py                         # Configuración de la app (registra las señales)
│   ├── auth.py                         # Decorador requiere_rol
│   ├── signals.py                      # Señal post_save: rol automático al crear usuarios
│   ├── imagenes.py                     # Validación (formato, tamaño) y nombre aleatorio de imágenes
│   ├── tests.py                        # 38 tests originales
│   ├── test_auditoria.py               # 202 tests de regresión de la auditoría
│   ├── migrations/                     # 0001_initial … 0007_imagen_producto_validada
│   ├── management/
│   │   └── commands/
│   │       └── poblar_bd.py            # Command para datos de prueba
│   ├── templates/
│   │   └── core/
│   │       ├── base.html               # Plantilla base: menú por rol, mensajes, cerrar sesión
│   │       ├── _paginacion.html        # Paginación común de los listados
│   │       ├── login.html              # Inicio de sesión
│   │       ├── register.html           # Registro de usuarios
│   │       ├── bloqueado.html          # Aviso de bloqueo por intentos fallidos (django-axes)
│   │       ├── dashboard.html          # Panel principal por rol
│   │       ├── reportes.html           # Reportes con gráfica Chart.js
│   │       ├── productos/
│   │       │   ├── lista.html          # Catálogo con botón Comprar
│   │       │   ├── detalle.html        # Ficha completa del producto
│   │       │   └── form.html           # Formulario crear/editar
│   │       ├── proveedores/
│   │       │   ├── lista.html          # Listado de proveedores
│   │       │   ├── detalle.html        # Ficha con facturación total
│   │       │   └── form.html           # Formulario crear proveedor
│   │       └── ventas/
│   │           ├── lista.html          # Historial de ventas/compras
│   │           ├── detalle.html        # Detalle de una venta con desglose de IVA y cambio de estado
│   │           └── crear.html          # Formulario de compra para clientes
│   └── static/
│       └── core/
│           ├── css/style.css           # Estilos
│           ├── css/utilidades.css      # Clases de utilidad (sustituyen a los antiguos style=)
│           ├── js/main.js              # Confirmación data-confirm (todas las páginas)
│           ├── js/compra.js            # Precio y total estimado en la compra
│           ├── js/reportes.js          # Gráfica de reportes
│           ├── img/favicon.svg
│           └── img/sin-imagen.svg      # Imagen por defecto de los productos
├── mysite/
│   ├── settings.py                     # Configuración (lee .env)
│   ├── urls.py                         # Enrutamiento URL
│   ├── wsgi.py
│   └── asgi.py
├── manage.py
├── requirements.txt                    # Versiones fijadas
├── .env.example                        # Plantilla de configuración, sin secretos
├── README.md
├── DOCUMENTACION.md
└── AUDITORIA.md                        # Informe de auditoría y estado de cada hallazgo
```

No se versionan (`.gitignore`): `.env` (configuración con la clave secreta), `db.sqlite3` (la crea `migrate`) y `media/` (imágenes subidas).

---

## Modelo de Datos

### Diagrama ERD

```
User (Django Auth)
  ├── UserRole (1:1)  →  role: admin | cliente | vendedor
  └── Venta (1:N)     →  compras realizadas por el usuario (cliente)

Proveedor (1:N) ──────────────────────────────────────────────
  ├── Producto (1:N)  →  productos suministrados
  └── CompraProveedor (1:N)  →  facturas de compra

Producto
  ├── Venta (1:N)             →  ventas de este producto
  └── CompraProveedor (1:N)   →  reposiciones de stock
```

### Descripción de Modelos

#### TimeStampedModel (abstracto)
Clase base heredada por todos los modelos salvo `UserRole`. Añade `created_at` y `updated_at` sin crear tabla propia en la BD.

#### UserRole
| Campo | Tipo | Descripción |
|-------|------|-------------|
| user | OneToOneField(User) | Usuario Django asociado |
| role | CharField | admin / cliente / vendedor |

Se crea automáticamente al crear el usuario (ver *Autenticación y Control de Acceso*).

#### Proveedor
| Campo | Tipo | Descripción |
|-------|------|-------------|
| nombre_empresa | CharField | Nombre comercial |
| cif | CharField (unique) | Identificador fiscal |
| telefono | CharField | Teléfono de contacto |
| email | EmailField | Correo electrónico |
| direccion | TextField | Dirección completa |
| ciudad / codigo_postal / pais | CharField | Ubicación |
| persona_contacto | CharField | Interlocutor principal |
| descuento_porcentaje | DecimalField (0–100) | % descuento negociado (se aplica a las compras al proveedor) |
| iva | DecimalField (0–100) | % IVA de las compras al proveedor (por defecto 21 %) |
| activo | BooleanField | Estado del proveedor |

Método destacado: `facturacion_total()` — suma `total_con_iva()` de las compras en estado `recibida` (bruto − descuento del proveedor + IVA del proveedor), redondeado al céntimo. Las compras pendientes y canceladas no cuentan. Ejemplo: 5 uds × 50 € con 10 % de descuento y 21 % de IVA → 272,25 €.

#### Producto
| Campo | Tipo | Descripción |
|-------|------|-------------|
| nombre | CharField | Nombre del producto |
| numero_referencia | CharField (unique) | Código de referencia |
| descripcion | TextField | Descripción detallada |
| categoria | CharField | hardware / software / accesorios / cables / memorias / fuentes / otros |
| proveedor | FK(Proveedor) | Proveedor suministrador |
| precio_compra / precio_venta | DecimalField (≥ 0) | Precios (sin IVA). Si `precio_venta < precio_compra` se permite guardar, pero el admin ve un aviso de venta con pérdidas al guardar, en el formulario de edición y en el detalle del producto (vendedor y cliente no lo ven) |
| iva | DecimalField (0–100, por defecto 21) | % de IVA que se repercute al cliente al vender el producto. En el formulario, si se deja vacío se aplica el 21 % |
| stock_actual / stock_minimo | PositiveIntegerField | Control de inventario |
| ubicacion_almacen | CharField | Localización física |
| color / especificaciones | CharField/TextField | Características adicionales |
| imagen | ImageField | Foto del producto. Solo **JPG, PNG o WEBP** (se comprueba el contenido con Pillow, no la extensión) y como máximo **2 MB**. Se guarda en `media/productos/` con un nombre aleatorio (`<32 hex>.jpg/.png/.webp`), sin conservar el nombre original del fichero. Validado en el modelo, así que también aplica en `/admin/` (`core/imagenes.py`) |
| activo | BooleanField | Si está desmarcado, el producto no aparece en el catálogo ni se puede comprar |

Métodos destacados:
- `alertar_stock_bajo()` → `True` si `stock_actual <= stock_minimo * 0.9` (se calcula como `stock_actual * 10 <= stock_minimo * 9` para usar solo enteros)
- `Producto.objects.bajo_stock()` → productos **activos** con ese mismo criterio, filtrado en la BD
- `margen_beneficio()` → `((precio_venta - precio_compra) / precio_compra) * 100`
- `aviso_margen()` → texto de aviso si el precio de venta es menor que el de compra

#### Venta
| Campo | Tipo | Descripción |
|-------|------|-------------|
| numero_venta | CharField(32, unique) | Generado automáticamente: `VEN-AAAAMMDD-HHMMSS-XXXXXX` (hora de Madrid y 6 hex aleatorios, para que dos compras en el mismo segundo no choquen) |
| cliente | FK(User, SET_NULL) | Cliente que realizó la compra (si se borra el usuario, la venta se conserva) |
| producto | FK(Producto) | Producto adquirido |
| cantidad | PositiveIntegerField | Unidades compradas |
| precio_unitario | DecimalField | Precio del catálogo en el momento de la venta |
| descuento_aplicado | DecimalField (0–100) | % descuento (las compras desde la web se crean con 0) |
| iva_aplicado | DecimalField (0–100) | IVA del producto **en el momento de la venta**. Se guarda al comprar, así que cambiar después el IVA del producto o del proveedor no altera las ventas ya hechas |
| estado | CharField | pendiente / completada / cancelada (ver *Ciclo de vida de una venta*) |
| fecha_venta | DateTimeField | Fecha de la compra (cuenta en la gráfica en ese mes) |

Métodos de cálculo: `total_bruto()`, `total_descuento()`, `total_neto()`, `importe_iva()`, `total_con_iva()`

#### CompraProveedor
Compra de un producto a un proveedor: `numero_factura`, cantidad, precio, estado (pendiente / recibida / cancelada), `fecha_compra` y `fecha_recepcion`. Sus totales usan el descuento y el IVA **del proveedor**. No tiene pantallas propias: se gestiona desde `/admin/`. Las compras recibidas cuentan en la facturación del proveedor y en la gráfica de reportes. Registrar una compra **no** modifica el stock del producto.

---

## Funcionalidades Implementadas

### 1. Autenticación y Control de Acceso

- Login con `AuthenticationForm` personalizado
- Registro: el email es obligatorio y **único** sin distinguir mayúsculas (`Ana@X.com` y `ana@x.com` son el mismo); si ya existe, el formulario muestra *"Ya existe una cuenta con este email."*. Solo se comprueba al registrarse: no afecta a cuentas creadas desde `/admin/` o `createsuperuser`. La contraseña debe cumplir `AUTH_PASSWORD_VALIDATORS` (longitud, no común, no solo números, no parecida al usuario)
- Asignación automática de rol: la señal `post_save` de `core/signals.py` crea el `UserRole` de **todo usuario nuevo**, venga del registro, de `createsuperuser`, del admin de Django o del shell: `admin` si es superusuario y `cliente` en otro caso. Solo actúa al crear el usuario (editarlo después no cambia su rol). La migración `0003` asignó rol a los usuarios que ya existían sin él. Para hacer a alguien vendedor o admin, cambia su rol en `/admin/` → *Roles de Usuarios*
- Menú superior en todas las páginas según el rol (Inicio, Catálogo, Proveedores, Ventas/Mis compras, Reportes y Admin solo si `is_staff`), con el usuario conectado y el botón **Cerrar sesión**
- Logout solo por `POST` con token CSRF (`GET /logout/` responde 405), para que otra web no pueda cerrar la sesión del usuario con un enlace o una imagen
- Límite de intentos con `django-axes` en `/login/` y `/admin/login/`: tras 5 fallos seguidos del mismo usuario desde la misma IP, ese usuario queda bloqueado 15 minutos en esa IP (HTTP 429 y la página `core/bloqueado.html`), aunque después acierte la contraseña. Un acierto antes del quinto fallo reinicia el contador. Se bloquea la combinación usuario + IP para que un atacante no pueda dejar sin acceso a otros usuarios ni a toda una oficina detrás de la misma IP. Desbloqueo: `python manage.py axes_reset` (ver README). En los tests está desactivado salvo en los de S-01
- `@login_required` en todas las vistas salvo inicio, login, registro y logout (este último solo acepta `POST`)
- Decorador `requiere_rol(*roles)` en `auth.py` — aplicado en todas las vistas que dependen del rol. Si el rol no está permitido, o el usuario no tiene rol, redirige al dashboard con el aviso *"No tienes permisos para acceder a esta sección."* (los mensajes se muestran en todas las páginas desde `base.html`)

```python
@login_required(login_url='login')
@requiere_rol('admin')
def crear_producto(request):
    ...

@login_required(login_url='login')
@requiere_rol('admin', 'vendedor')
def lista_proveedores(request):
    ...
```

### 2. Seguridad de la configuración

- `SECRET_KEY`, `DEBUG` y `ALLOWED_HOSTS` se leen del fichero `.env` (plantilla: `.env.example`). Sin `DJANGO_SECRET_KEY` la aplicación no arranca; `DEBUG` es `False` si no se indica lo contrario. Los tests no leen `.env`
- Con `DEBUG=False` (producción): cookies de sesión y CSRF con `Secure`, redirección a HTTPS y HSTS (1 h por defecto); se puede desactivar con `DJANGO_HTTPS=False`. La sesión caduca a las 8 horas
- Content-Security-Policy (middleware nativo de Django 6.1, `SECURE_CSP` en `settings.py`): scripts solo de `static/` y del fichero exacto de Chart.js en jsDelivr, cargado con SRI (`integrity` + `crossorigin`); estilos solo de `static/`; `object-src 'none'`, `frame-ancestors 'none'`, `form-action 'self'`. Las plantillas no tienen `<script>` con código, manejadores `onclick=` ni atributos `style=`: los datos que necesita el JavaScript van en bloques `json_script` y los estilos son clases de `style.css` y las utilidades `u-<propiedad>-<valor>` de `utilidades.css`
- Imágenes subidas: solo JPG, PNG o WEBP verificados con Pillow, máximo 2 MB, nombre aleatorio en `media/productos/`
- Los datos de la gráfica van en `json_script` (escapado por Django), no incrustados en JavaScript

No hay configuración de despliegue en producción (servidor WSGI, `STATIC_ROOT`/`collectstatic`, base de datos distinta de SQLite): queda fuera del alcance del proyecto.

### 3. Dashboard diferenciado por rol

- **Admin**: productos, proveedores, productos con stock bajo y unidades vendidas en ventas **completadas**, más acciones rápidas (nuevo producto, nuevo proveedor, reportes)
- **Vendedor**: productos activos, proveedores activos, productos con stock bajo, ventas pendientes y las 5 últimas ventas (de todos los clientes) con enlace al detalle
- **Cliente**: sus 5 últimas compras con enlace al detalle
- **Sin rol**: solo un aviso para que contacte con un administrador, sin menú

### 4. Gestión de Productos

- Catálogo con búsqueda por nombre/referencia, filtro por categoría y por stock bajo, 25 productos por página
- Alerta visual ⚠️ en tarjetas con stock bajo
- Vista detallada; el admin ve además el precio de compra, el margen y el aviso de venta con pérdidas
- Crear/editar productos con imagen e IVA (solo admin). No hay borrado desde la web: para retirar un producto se desmarca *activo*
- Botón **Comprar** visible para clientes en productos con stock
- **Productos inactivos** (`activo` desmarcado): no aparecen en el catálogo ni se pueden comprar; vendedor y cliente reciben 404 en su detalle. El admin puede listarlos con la casilla *Incluir inactivos* del catálogo (llevan la etiqueta *Inactivo*), ver su detalle (con un aviso) y editarlos para reactivarlos

### 5. Gestión de Proveedores

- Listado con búsqueda por nombre/email, 25 por página (admin y vendedor)
- Ficha de proveedor con datos de contacto, condiciones comerciales, facturación total y productos suministrados
- Crear proveedor (solo admin). La edición y las compras a proveedores se gestionan desde `/admin/`

### 6. Sistema de Ventas

- Compra, **solo para el rol cliente** (admin, vendedor y usuarios sin rol son redirigidos al dashboard con un aviso):
  1. El cliente pulsa **Comprar** en el catálogo; la página muestra el precio y el total estimado
  2. Al enviar, el formulario rechaza cantidades mayores que el stock ("Stock insuficiente: solo quedan N unidades") y productos inactivos
  3. Dentro de una transacción, el sistema descuenta el stock con un `UPDATE` condicionado (`stock_actual >= cantidad`) y crea la venta en estado `pendiente` con el precio y el IVA del producto. Si otro cliente agotó el stock entre la validación y el guardado, no se crea la venta y se muestra el mismo error
- Historial de ventas filtrable por estado, 25 por página; el número de venta enlaza a su **detalle** (desglose de bruto, descuento, neto, IVA y total). Admin y vendedor ven todas las ventas; el cliente solo las suyas (una ajena da 404)
- **Ciclo de vida de una venta**: toda compra nace `pendiente`. Desde el detalle de una venta pendiente, admin y vendedor ven dos botones:
  - **Marcar como completada** → `completada`: a partir de ese momento cuenta en el dashboard, en la gráfica mensual (en el mes de `fecha_venta`, es decir, el de la compra) y en los reportes.
  - **Cancelar venta** → `cancelada`: devuelve al stock las unidades de la venta.
  - Antes de enviar, el navegador pide confirmación (*"¿Cancelar la venta …? Se devolverán N unidades al stock…"*). Es un manejador genérico de `static/core/js/main.js` para cualquier `<form data-confirm="…">`, sin JavaScript en línea (compatible con la CSP)
  - Son las dos únicas transiciones; una venta completada o cancelada ya no se puede cambiar. La acción va siempre por `POST` con token CSRF a `/ventas/<pk>/estado/` (un `GET` responde 405). Un cliente que fuerce la petición recibe el aviso de falta de permisos.
  - El cambio de estado y la devolución de stock van en la misma transacción, y el `UPDATE` solo afecta a ventas que siguen pendientes: si llegan dos peticiones seguidas (doble clic, dos pestañas), solo la primera cambia la venta y devuelve el stock; la segunda muestra *"ya no está pendiente"*.

### 7. Reportes y Gráficas (solo admin)

- Idioma y hora: `LANGUAGE_CODE='es-es'` (textos de Django, decimales con coma y fechas `dd/mm/aaaa`) y `TIME_ZONE='Europe/Madrid'` (con horario de verano). La BD guarda en UTC; la gráfica, los filtros por mes, las fechas mostradas y el número de venta usan la hora de Madrid: una venta del 1 de diciembre a las 00:30 cuenta en diciembre
- Gráfica de evolución mensual (últimos 12 meses, incluido el actual; etiquetas como "Ene 2026") con Chart.js:
  - Línea morada: unidades vendidas (ventas completadas)
  - Línea verde: unidades compradas a proveedores (compras recibidas)
- Tabla de productos con stock bajo (`Producto.objects.bajo_stock()`) y acceso directo a su ficha
- Top 10 productos más vendidos, ordenados por **unidades** de ventas completadas, con enlace a su ficha
- Ventas agrupadas por categoría (solo completadas): unidades e ingresos netos sin IVA (`cantidad × precio_unitario − descuento de la venta`)

### 8. Rendimiento y paginación

- Los listados de productos, proveedores y ventas muestran **25 elementos por página**; los enlaces de paginación conservan los filtros (búsqueda, categoría, estado). Una página inexistente muestra la última y un valor no numérico, la primera.
- El número de consultas SQL de cada vista no depende del volumen de datos: `/ventas/` trae producto y cliente con `select_related` y la gráfica de reportes agrupa por mes con `TruncMonth` (2 consultas en vez de 24). `TestB03NumeroDeConsultas` fija el número de consultas de cada vista y rol, medido con 5 y con 50 elementos, para que no vuelva a crecer.

### 9. Alertas de Stock

```python
# Un único criterio en toda la aplicación: stock <= 90 % del mínimo
def alertar_stock_bajo(self):                      # una instancia
    return self.stock_actual * 10 <= self.stock_minimo * 9

Producto.objects.bajo_stock()                      # consulta (solo activos)
```

Cuando el stock cae al 90% del mínimo definido, el producto se marca visualmente en el catálogo (tarjeta), cuenta en el indicador *Productos con Stock Bajo* del dashboard (admin y vendedor), aparece con el filtro *Stock Bajo* del catálogo y en la tabla de alertas de reportes. Ejemplos: stock 30 con mínimo 100 → alerta; stock 8 con mínimo 2 → sin alerta; stock 9 con mínimo 10 → alerta.

---

## Roles y Permisos

Tabla comprobada por `TestM01MatrizDePermisos` (matriz rol × URL) y los tests de cada hallazgo en `core/test_auditoria.py`.

| Función | Admin | Vendedor | Cliente |
|---------|:-----:|:--------:|:-------:|
| Ver catálogo y detalle de productos activos | ✅ | ✅ | ✅ |
| Ver productos inactivos (catálogo y detalle) | ✅ | ❌ (404) | ❌ (404) |
| Crear / editar producto | ✅ | ❌ | ❌ |
| Ver proveedores y su ficha | ✅ | ✅ | ❌ |
| Crear proveedor | ✅ | ❌ | ❌ |
| Comprar producto | ❌ | ❌ | ✅ |
| Ver ventas | ✅ (todas) | ✅ (todas) | ✅ (solo las suyas) |
| Ver detalle de una venta | ✅ (todas) | ✅ (todas) | ✅ (solo las suyas; ajenas → 404) |
| Completar / cancelar una venta pendiente | ✅ | ✅ | ❌ |
| Ver reportes y gráficas | ✅ | ❌ | ❌ |
| Panel de administración de Django (`/admin/`) | Si tiene `is_staff` | Si tiene `is_staff` | Si tiene `is_staff` |

- **Panel de Django (`/admin/`)**: depende de `is_staff`/`is_superuser`, no del rol de la aplicación. El usuario demo `admin` es superusuario; los demás no.
- **Denegado (❌)** = redirección al dashboard con el aviso de falta de permisos. Sin sesión, cualquier URL protegida redirige al login.
- **Usuario sin rol** (solo es posible si se borra su `UserRole` a mano): puede entrar al dashboard, que le indica que contacte con un administrador; cualquier otra sección le redirige al dashboard con el aviso de falta de permisos.

---

## Lógica de Negocio — Cálculos

### Alerta de stock
```python
# Avisa cuando el stock cae al 90% del mínimo definido o por debajo
return self.stock_actual * 10 <= self.stock_minimo * 9
```

### Margen de beneficio
```python
return ((self.precio_venta - self.precio_compra) / self.precio_compra) * 100
```

### Facturación con descuentos e IVA
```python
total_bruto = cantidad * precio_unitario
descuento   = total_bruto * (descuento_porcentaje / 100)
total_neto  = total_bruto - descuento
iva         = total_neto * (iva_porcentaje / 100)
total_final = total_neto + iva
```

De dónde sale cada porcentaje:

| Cálculo | Descuento | IVA |
|---------|-----------|-----|
| `Venta` (al cliente) | `Venta.descuento_aplicado` | `Venta.iva_aplicado` (copiado de `Producto.iva` al comprar) |
| `CompraProveedor` (al proveedor) | `Proveedor.descuento_porcentaje` | `Proveedor.iva` |

Las ventas anteriores a este cambio recibieron como `iva_aplicado` el IVA de su proveedor (migración `0005`), que es el que se usaba antes, así que su total no cambió.

### Descuento de stock atómico al comprar
```python
with transaction.atomic():
    # Solo descuenta si sigue habiendo stock; devuelve 0 filas si no
    actualizados = Producto.objects.filter(
        pk=producto.pk, activo=True, stock_actual__gte=cantidad
    ).update(stock_actual=F('stock_actual') - cantidad)
    if actualizados:
        Venta.objects.create(...)
```

---

## Tests Automatizados

El proyecto incluye **240 tests** (unos 10 segundos; durante los tests se usa un hasher de contraseñas rápido):

```bash
python manage.py test core              # ejecutar todos
python manage.py test core --verbosity=2 # con detalle
```

### `core/tests.py` — 38 tests originales

| Bloque | Tests | Qué cubre |
|--------|-------|-----------|
| TestModeloProducto | 7 | alertar_stock_bajo, margen_beneficio, __str__ |
| TestModeloVenta | 4 | total_bruto, total_descuento, total_neto, total_con_iva |
| TestModeloProveedor | 3 | facturacion_total, __str__ |
| TestVistasPublicas | 6 | login, registro, redirecciones |
| TestVistasProtegidas | 9 | acceso por rol, @login_required, logout por POST |
| TestDecoradorRequiereRol | 4 | redirección de las vistas protegidas por rol |
| TestFormularios | 5 | validación de RegisterForm y ProductoForm |

### `core/test_auditoria.py` — 202 tests de la auditoría

Una o varias clases por hallazgo de [AUDITORIA.md](AUDITORIA.md) (el ID va en el nombre: `TestC02…`, `TestM01…`, `TestS01…`). Cada una falló antes de su corrección y pasa después. Cubren, entre otros:

- Configuración: `.env`, cookies seguras y HTTPS, media fuera del código, versiones fijadas
- Compra: validación de stock, carreras, número de venta único, roles que pueden comprar
- Permisos: el decorador `requiere_rol` con `RequestFactory` y la matriz completa rol × URL
- Cálculos: facturación, stock bajo, reportes, IVA por producto y migración que conserva los totales
- Estados de venta: transiciones, devolución de stock idempotente, CSRF, gráfica del mes actual
- Seguridad: bloqueo y desbloqueo con django-axes, CSP y SRI, email único, contraseñas de demo, imágenes
- Interfaz: mensajes visibles, menú y logout en todas las páginas, catálogo, idioma y hora de Madrid
- Rendimiento: número fijo de consultas por vista y paginación
- Documentación: que README y DOCUMENTACION coinciden con el código (versiones, número de tests, estructura, credenciales)

---

## Manual de Instalación

El README tiene la guía paso a paso (con la opción de descargar el ZIP). Resumen:

### Requisitos previos
- Python 3.12 o superior
- Git

### Pasos

**1. Clonar el repositorio**
```powershell
git clone https://github.com/ebenval/Proyecto_Suministros_informaticos.git
cd Proyecto_Suministros_informaticos
```

**2. Crear y activar el entorno virtual**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la ejecución:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**3. Instalar dependencias**
```powershell
pip install -r requirements.txt
```

**4. Crear el fichero `.env` (obligatorio)**
```powershell
copy .env.example .env
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```
Pega la clave generada en `DJANGO_SECRET_KEY=` dentro de `.env` y deja `DJANGO_DEBUG=True` para desarrollo. El resto de variables están explicadas en el README.

**5. Aplicar migraciones**
```powershell
python manage.py migrate
```

**6. Poblar la base de datos con datos de prueba**
```powershell
python manage.py poblar_bd
```

Esto crea automáticamente:
- 6 usuarios (1 admin, 2 vendedores, 3 clientes)
- 4 proveedores
- 10 productos con stock variado
- Ventas históricas (completadas) de los últimos 12 meses, incluido el actual: la misma ventana que la gráfica de reportes
- Compras a proveedores (recibidas) de los últimos 6 meses, incluido el actual
- Nunca genera fechas futuras. Es idempotente: si se vuelve a ejecutar, no duplica datos y vuelve a asignar su rol y su contraseña a cada usuario demo. Las ventas sembradas no descuentan stock

Para limpiar y recrear los datos (conserva los superusuarios):
```powershell
python manage.py poblar_bd --limpiar
```

**7. Ejecutar el servidor**
```powershell
python manage.py runserver
```

**8. Acceder a la aplicación**
- Aplicación: `http://127.0.0.1:8000`
- Panel admin: `http://127.0.0.1:8000/admin`

### Credenciales de prueba

| Usuario | Contraseña | Rol |
|---------|-----------|-----|
| admin | Teclado-Rojo-2026 | Administrador (superusuario) |
| vendedor1, vendedor2 | Monitor-Azul-2026 | Vendedor |
| cliente1, cliente2, cliente3 | Raton-Verde-2026 | Cliente |

> ⚠️ **Solo para desarrollo local.** Estas contraseñas son públicas (están en este documento y en `core/management/commands/poblar_bd.py`). No uses `poblar_bd` en producción: allí crea el superusuario con `python manage.py createsuperuser` y una contraseña propia. Cada ejecución de `poblar_bd` restablece la contraseña y el rol de las cuentas demo (también de `admin`, que `--limpiar` conserva). Todas cumplen la política de contraseñas (`AUTH_PASSWORD_VALIDATORS`).

### Ejecutar tests
```powershell
python manage.py test core --verbosity=2
```

---

## Arquitectura — Decisiones Técnicas

### ¿Por qué Django?
Django incluye ORM, sistema de autenticación, panel de administración, protección CSRF, política de seguridad de contenidos (CSP) y sistema de templates de serie. Permite desarrollar una aplicación completa con menos código que Flask o FastAPI, y tiene convenciones claras que facilitan el mantenimiento.

### ¿Por qué SQLite?
Para desarrollo y proyectos académicos es suficiente y no requiere un servidor de base de datos. El fichero `db.sqlite3` es local (no se versiona): cada instalación lo crea con `migrate` y lo rellena con `poblar_bd`. En producción se usaría PostgreSQL cambiando `DATABASES` en `settings.py`.

### ¿Por qué el decorador `requiere_rol` en lugar de `if/else` en cada vista?
El bloque de comprobación de rol estaba repetido (con mensajes distintos) en 7 vistas y otras 2 usaban `getattr` con criterios propios. Ahora todas las vistas que dependen del rol usan `@requiere_rol(...)`: si cambia la lógica de permisos, se modifica en un único lugar, y todas responden igual (incluido el usuario sin rol).

### ¿Por qué `F()` y `transaction.atomic()` al descontar stock?
```python
Producto.objects.filter(pk=pk, stock_actual__gte=cantidad).update(stock_actual=F('stock_actual') - cantidad)
```
Si dos clientes compran el mismo producto simultáneamente, sin `F()` ambos leerían el mismo stock y lo restarían por separado, resultando en stock incorrecto. `F()` delega la operación a la BD, que la ejecuta de forma atómica. La condición `stock_actual__gte=cantidad` evita además que el stock baje de cero, y `transaction.atomic()` garantiza que venta y descuento se guardan juntos o no se guarda ninguno. La cancelación de ventas usa el mismo patrón para que el stock se devuelva una sola vez.

### ¿Por qué el IVA se guarda en cada venta?
El IVA que paga el cliente depende del producto, y puede cambiar. Guardarlo en `Venta.iva_aplicado` al comprar hace que una venta antigua siempre muestre el importe que se cobró.

---

## Evolutivos del Proyecto

Mejoras identificadas para futuras versiones (no implementadas):

1. **Segunda gráfica comparativa** — ingresos por ventas frente a costes de compras en euros
2. **Gráfica para clientes** — evolución de sus compras por mes en el dashboard
3. **Pantallas de compras a proveedores** — registrar y recibir compras desde la web (hoy solo desde `/admin/`), actualizando el stock al recibirlas
4. **Edición y baja de proveedores** desde la web
5. **Exportación CSV** — botón para descargar ventas o productos
6. **Facturación PDF** — generar facturas descargables con `reportlab` o `weasyprint`
7. **Notificaciones por email** — alertas cuando el stock baje del umbral
8. **API REST** — endpoints con Django REST Framework para integración con apps móviles
9. **2FA** — autenticación de dos factores con `django-otp`
10. **Despliegue** — servidor WSGI, `collectstatic`, PostgreSQL y HSTS ampliado a subdominios

---

## Conclusiones

El proyecto implementa una aplicación web de gestión empresarial que cumple los requisitos mínimos del enunciado. Tras la auditoría de noviembre de 2026 (ver [AUDITORIA.md](AUDITORIA.md)):

- El control de acceso está centralizado en un decorador y cubierto por una matriz de permisos automatizada
- Las operaciones de stock (comprar y cancelar) son atómicas y no dejan datos inconsistentes
- La configuración sensible está fuera del código y la aplicación aplica cabeceras de seguridad (CSP, HSTS, cookies seguras) y limita los intentos de login
- 240 tests automatizados protegen la lógica de negocio, la seguridad, la interfaz y el rendimiento
- La documentación describe el comportamiento real del código y hay tests que lo comprueban

El mayor aprendizaje del proyecto ha sido la importancia de los patrones de diseño en Django — la herencia de modelos, los decoradores de Python y las expresiones `F()` del ORM son herramientas que resuelven problemas reales de forma elegante y eficiente — y de comprobar con tests lo que ve el usuario, no solo el estado interno.

---

**Versión**: 3.0
**Última Actualización**: noviembre de 2026
