# Documentación - Sistema de Gestión de Suministros Informáticos

## Descripción General

Este proyecto es una **aplicación web de gestión de suministros informáticos** desarrollada con **Django** (Python) que permite a una empresa gestionar sus productos, proveedores, ventas y clientes desde una única plataforma web.

Funcionalidades principales:

1. **Gestión de Inventario** — Productos con stock, alertas automáticas al 90% del mínimo
2. **Administración de Proveedores** — Base de datos completa con facturación, descuentos e IVA
3. **Sistema de Ventas** — Flujo completo de compra para clientes con descuento de stock automático
4. **Control de Acceso** — Sistema de login con 3 roles diferenciados (Admin, Cliente, Vendedor)
5. **Reportes y Gráficas** — Evolución mensual de ventas y compras con Chart.js
6. **Tests Automatizados** — 38 tests unitarios que cubren modelos, vistas y formularios

---

## Requisitos Mínimos Cumplidos

| Requisito | Estado | Detalle |
|-----------|--------|---------|
| Base de datos | ✅ | SQLite con 5 modelos relacionales y migraciones |
| Programación orientada a objetos | ✅ | Herencia, encapsulación, decoradores, métodos de instancia |
| Framework Django | ✅ | ORM, Forms, Admin, Templates, Management Commands |
| Sistema de login y roles | ✅ | 3 roles con decorador reutilizable `requiere_rol` |
| Documentación | ✅ | Este documento + README + docstrings en todo el código |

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
| JavaScript | ES6+ | Interactividad en templates |

---

## Estructura del Proyecto

```
django_prueba/
├── core/                               # App principal
│   ├── models.py                       # Modelos de datos
│   ├── views.py                        # Vistas (lógica de negocio)
│   ├── forms.py                        # Formularios Django
│   ├── admin.py                        # Panel administrativo
│   ├── auth.py                         # Decorador requiere_rol y utilidades
│   ├── signals.py                      # Señal post_save: rol automático al crear usuarios
│   ├── tests.py                        # 38 tests automatizados
│   ├── management/
│   │   └── commands/
│   │       └── poblar_bd.py            # Command para datos de prueba
│   ├── templates/
│   │   └── core/
│   │       ├── base.html               # Template base con nav dinámica
│   │       ├── login.html              # Inicio de sesión
│   │       ├── register.html           # Registro de usuarios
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
│   │           ├── detalle.html        # Detalle de una venta con desglose de IVA
│   │           └── crear.html          # Formulario de compra para clientes
│   └── static/
│       └── core/
│           ├── css/style.css           # Estilos responsive
│           └── js/main.js              # JavaScript general
├── mysite/
│   ├── settings.py                     # Configuración del proyecto
│   ├── urls.py                         # Enrutamiento URL
│   ├── wsgi.py
│   └── asgi.py
├── manage.py
├── db.sqlite3                          # Base de datos SQLite
├── requirements.txt
├── README.md
└── DOCUMENTACION.md
```

---

## Modelo de Datos

### Diagrama ERD

```
User (Django Auth)
  ├── UserRole (1:1)  →  role: admin | cliente | vendedor
  └── Venta (1:N)     →  ventas realizadas por el usuario

Proveedor (1:N) ──────────────────────────────────────────────
  ├── Producto (1:N)  →  productos suministrados
  └── CompraProveedor (1:N)  →  facturas de compra

Producto
  ├── Venta (1:N)             →  ventas de este producto
  └── CompraProveedor (1:N)   →  reposiciones de stock
```

### Descripción de Modelos

#### TimeStampedModel (abstracto)
Clase base heredada por todos los modelos. Añade automáticamente `created_at` y `updated_at` a cada tabla sin crear tabla propia en la BD.

#### UserRole
| Campo | Tipo | Descripción |
|-------|------|-------------|
| user | OneToOneField(User) | Usuario Django asociado |
| role | CharField | admin / cliente / vendedor |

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
| descuento_porcentaje | DecimalField | % descuento negociado |
| iva | DecimalField | % IVA aplicado (default 21%) |
| activo | BooleanField | Estado del proveedor |

Método destacado: `facturacion_total()` — suma `total_con_iva()` de las compras en estado `recibida` (bruto − descuento del proveedor + IVA del proveedor), redondeado al céntimo. Las compras pendientes y canceladas no cuentan. Ejemplo: 5 uds × 50 € con 10 % de descuento y 21 % de IVA → 272,25 €.

#### Producto
| Campo | Tipo | Descripción |
|-------|------|-------------|
| nombre | CharField | Nombre del producto |
| numero_referencia | CharField (unique) | Código de referencia |
| descripcion | TextField | Descripción detallada |
| categoria | CharField | hardware/software/accesorios/cables/memorias/fuentes/otros |
| proveedor | FK(Proveedor) | Proveedor suministrador |
| precio_compra / precio_venta | DecimalField (≥ 0) | Precios (sin IVA). Si `precio_venta < precio_compra` se permite guardar, pero el admin ve un aviso de venta con pérdidas al guardar, en el formulario de edición y en el detalle del producto (vendedor y cliente no lo ven) |
| iva | DecimalField (0–100, por defecto 21) | % de IVA que se repercute al cliente al vender el producto. En el formulario, si se deja vacío se aplica el 21 % |
| stock_actual / stock_minimo | PositiveIntegerField | Control de inventario |
| ubicacion_almacen | CharField | Localización física |
| color / especificaciones | CharField/TextField | Características adicionales |
| imagen | ImageField | Foto del producto. Solo **JPG, PNG o WEBP** (se comprueba el contenido con Pillow, no la extensión) y como máximo **2 MB**. Se guarda en `media/productos/` con un nombre aleatorio (`<32 hex>.jpg/.png/.webp`), sin conservar el nombre original del fichero. Validado en el modelo, así que también aplica en `/admin/` (`core/imagenes.py`) |

Métodos destacados:
- `alertar_stock_bajo()` → `True` si `stock_actual <= stock_minimo * 0.9` (se calcula como `stock_actual * 10 <= stock_minimo * 9` para usar solo enteros)
- `Producto.objects.bajo_stock()` → productos **activos** con ese mismo criterio, filtrado en la BD
- `margen_beneficio()` → `((precio_venta - precio_compra) / precio_compra) * 100`

#### Venta
| Campo | Tipo | Descripción |
|-------|------|-------------|
| numero_venta | CharField(32, unique) | Generado automáticamente: `VEN-AAAAMMDD-HHMMSS-XXXXXX` (6 hex aleatorios, para que dos compras en el mismo segundo no choquen) |
| cliente | FK(User) | Cliente que realizó la compra |
| producto | FK(Producto) | Producto adquirido |
| cantidad | PositiveIntegerField | Unidades compradas |
| precio_unitario | DecimalField | Precio en el momento de la venta |
| descuento_aplicado | DecimalField | % descuento |
| iva_aplicado | DecimalField (0–100) | IVA del producto **en el momento de la venta**. Se guarda al comprar, así que cambiar después el IVA del producto o del proveedor no altera las ventas ya hechas |
| estado | CharField | pendiente / completada / cancelada (ver *Ciclo de vida de una venta*) |

Métodos de cálculo: `total_bruto()`, `total_descuento()`, `total_neto()`, `importe_iva()`, `total_con_iva()`

#### CompraProveedor
Igual que Venta pero orientado a compras a proveedores. Incluye `fecha_recepcion` para registrar cuándo llegó el pedido.

---

## Funcionalidades Implementadas

### 1. Autenticación y Control de Acceso

- Login con `AuthenticationForm` personalizado
- Asignación automática de rol: la señal `post_save` de `core/signals.py` crea el `UserRole` de **todo usuario nuevo**, venga del registro, de `createsuperuser`, del admin de Django o del shell: `admin` si es superusuario y `cliente` en otro caso. Solo actúa al crear el usuario (editarlo después no cambia su rol). La migración `0003` asignó rol a los usuarios que ya existían sin él. Para hacer a alguien vendedor o admin, cambia su rol en `/admin/` → *User roles*
- Registro: el email es obligatorio y **único** sin distinguir mayúsculas (`Ana@X.com` y `ana@x.com` son el mismo); si ya existe, el formulario muestra *"Ya existe una cuenta con este email."*. Solo se comprueba al registrarse: no afecta a cuentas creadas desde `/admin/` o `createsuperuser`
- Menú superior en todas las páginas según el rol (Inicio, Catálogo, Proveedores, Ventas/Mis compras, Reportes y Admin solo si `is_staff`), con el usuario conectado y el botón **Cerrar sesión**
- Content-Security-Policy (middleware nativo de Django 6.1, `SECURE_CSP` en `settings.py`): scripts solo de `static/` y del fichero exacto de Chart.js en jsDelivr, cargado con SRI (`integrity` + `crossorigin`); ningún `<script>` con código ni manejadores `onclick=` en las plantillas (los datos que necesita el JavaScript van en bloques `json_script`); `object-src 'none'`, `frame-ancestors 'none'`, `form-action 'self'`. Los estilos también son solo de `static/` (`style-src 'self'`): las plantillas no tienen atributos `style=`; usan las clases de `style.css` y las utilidades `u-<propiedad>-<valor>` de `utilidades.css`
- Logout solo por `POST` con token CSRF (`GET /logout/` responde 405), para que otra web no pueda cerrar la sesión del usuario con un enlace o una imagen
- Límite de intentos con `django-axes` en `/login/` y `/admin/login/`: tras 5 fallos seguidos del mismo usuario desde la misma IP, ese usuario queda bloqueado 15 minutos en esa IP (HTTP 429 y la página `core/bloqueado.html`), aunque después acierte la contraseña. Un acierto antes del quinto fallo reinicia el contador. Se bloquea la combinación usuario + IP para que un atacante no pueda dejar sin acceso a otros usuarios ni a toda una oficina detrás de la misma IP. Desbloqueo: `python manage.py axes_reset` (ver README). En los tests está desactivado salvo en los de S-01
- `@login_required` en todas las vistas protegidas
- Decorador `requiere_rol(*roles)` en `auth.py` — aplicado en todas las vistas que dependen del rol (todas salvo login, registro, logout e inicio). Si el rol no está permitido, o el usuario no tiene rol, redirige al dashboard con el aviso *"No tienes permisos para acceder a esta sección."*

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

### 2. Dashboard diferenciado por rol

- **Admin**: estadísticas globales (productos, proveedores, stock bajo, unidades vendidas en ventas **completadas**) + acciones rápidas
- **Vendedor**: productos activos, proveedores activos, productos con stock bajo, ventas pendientes y las 5 últimas ventas (de todos los clientes) con enlace al detalle; menú con catálogo, proveedores y ventas
- **Cliente**: sus 5 últimas compras (con enlace al detalle) y menú con catálogo y *Mis Compras*
- **Sin rol**: solo un aviso para que contacte con un administrador, sin menú

### 3. Gestión de Productos

- Listado con búsqueda por nombre/referencia y filtro por categoría
- Alerta visual ⚠️ en tarjetas con stock bajo
- Vista detallada con margen de beneficio (solo admin)
- Crear/editar productos con subida de imagen (solo admin)
- Botón **Comprar** visible para clientes con stock disponible
- **Productos inactivos** (`activo` desmarcado): no aparecen en el catálogo ni se pueden comprar; vendedor y cliente reciben 404 en su detalle. El admin puede listarlos con la casilla *Incluir inactivos* del catálogo (llevan la etiqueta *Inactivo*), ver su detalle (con un aviso) y editarlos para reactivarlos

### 4. Gestión de Proveedores

- Listado con búsqueda por nombre/email
- Ficha de proveedor con datos de contacto, condiciones comerciales y facturación total acumulada
- Listado de productos suministrados con estado de stock
- Crear proveedor (solo admin)

### 5. Sistema de Ventas y Compras

- Flujo completo de compra, **solo para el rol cliente** (admin, vendedor y usuarios sin rol son redirigidos al dashboard con un aviso):
  1. Cliente pulsa **Comprar** en el catálogo
  2. Selecciona cantidad. Al enviar, el formulario rechaza cantidades mayores que el stock ("Stock insuficiente: solo quedan N unidades") y productos inactivos
  3. Dentro de una transacción, el sistema descuenta el stock con un `UPDATE` condicionado (`stock_actual >= cantidad`) y crea la venta en estado `pendiente` con el precio del catálogo. Si otro cliente agotó el stock entre la validación y el guardado, no se crea la venta y se muestra el mismo error
- Historial de ventas filtrable por estado; el número de venta enlaza a su **detalle** (desglose de bruto, descuento, neto, IVA y total)
- **Ciclo de vida de una venta**: toda compra nace `pendiente`. Desde el detalle de una venta pendiente, admin y vendedor ven dos botones:
  - **Marcar como completada** → `completada`: a partir de ese momento cuenta en el dashboard, en la gráfica mensual (en el mes de `fecha_venta`, es decir, el de la compra) y en los reportes.
  - **Cancelar venta** → `cancelada`: devuelve al stock las unidades de la venta.
  - Antes de enviar, el navegador pide confirmación (*"¿Cancelar la venta …? Se devolverán N unidades al stock…"*). Es un manejador genérico de `static/core/js/main.js` para cualquier `<form data-confirm="…">`, sin JavaScript en línea (compatible con la CSP)
  - Son las dos únicas transiciones; una venta completada o cancelada ya no se puede cambiar. La acción va siempre por `POST` con token CSRF a `/ventas/<pk>/estado/` (un `GET` responde 405). Un cliente que fuerce la petición recibe el aviso de falta de permisos.
  - El cambio de estado y la devolución de stock van en la misma transacción, y el `UPDATE` solo afecta a ventas que siguen pendientes: si llegan dos peticiones seguidas (doble clic, dos pestañas), solo la primera cambia la venta y devuelve el stock; la segunda muestra *"ya no está pendiente"*.
- Admin y vendedor ven todas las ventas; cliente solo las suyas

### 6. Reportes y Gráficas

- Idioma y hora: `LANGUAGE_CODE='es-es'` (textos de Django, decimales con coma y fechas `dd/mm/aaaa`) y `TIME_ZONE='Europe/Madrid'` (con horario de verano). La BD guarda en UTC; la gráfica, los filtros por mes, las fechas mostradas y el número de venta usan la hora de Madrid: una venta del 1 de diciembre a las 00:30 cuenta en diciembre
- Gráfica de evolución mensual (últimos 12 meses) con Chart.js:
  - Línea morada: unidades vendidas (estado completada)
  - Línea verde: unidades compradas a proveedores (estado recibida)
- Tabla de productos con stock bajo (`Producto.objects.bajo_stock()`) y acceso directo a edición
- Top 10 productos más vendidos, ordenados por **unidades** de ventas completadas
- Ventas agrupadas por categoría (solo completadas): unidades e ingresos netos sin IVA (`cantidad × precio_unitario − descuento de la venta`)

### Rendimiento y paginación

- Los listados de productos, proveedores y ventas muestran **25 elementos por página**; los enlaces de paginación conservan los filtros (búsqueda, categoría, estado). Una página inexistente muestra la última y un valor no numérico, la primera.
- El número de consultas SQL de cada vista no depende del volumen de datos: `/ventas/` trae producto y cliente con `select_related` (antes, 2 consultas por fila: 104 con 50 ventas) y la gráfica de reportes agrupa por mes con `TruncMonth` (2 consultas en vez de 24). `TestB03NumeroDeConsultas` fija el número de consultas de cada vista y rol, medido con 5 y con 50 elementos, para que no vuelva a crecer.

### 7. Alertas de Stock

```python
# Un único criterio en toda la aplicación: stock <= 90 % del mínimo
def alertar_stock_bajo(self):                      # una instancia
    return self.stock_actual * 10 <= self.stock_minimo * 9

Producto.objects.bajo_stock()                      # consulta (solo activos)
```

Cuando el stock cae al 90% del mínimo definido, el producto se marca visualmente en el catálogo (tarjeta), cuenta en el indicador *Productos con Stock Bajo* del dashboard (admin y vendedor), aparece con el filtro *Stock Bajo* del catálogo y en la tabla de alertas de reportes. Ejemplos: stock 30 con mínimo 100 → alerta; stock 8 con mínimo 2 → sin alerta; stock 9 con mínimo 10 → alerta.

---

## Roles y Permisos

| Función | Admin | Cliente | Vendedor |
|---------|:-----:|:-------:|:--------:|
| Ver catálogo | ✅ | ✅ | ✅ |
| Comprar producto | ❌ | ✅ | ❌ |
| Crear producto | ✅ | ❌ | ❌ |
| Editar producto | ✅ | ❌ | ❌ |
| Ver detalle producto | ✅ | ✅ | ✅ |
| Ver proveedores | ✅ | ❌ | ✅ |
| Crear proveedor | ✅ | ❌ | ❌ |
| Ver reportes y gráficas | ✅ | ❌ | ❌ |
| Ver todas las ventas | ✅ | ❌ | ✅ |
| Completar / cancelar una venta pendiente | ✅ | ❌ | ✅ |
| Ver sus propias compras | ✅ | ✅ | N/A |
| Ver detalle de una venta | ✅ (todas) | ✅ (solo las suyas; ajenas → 404) | ✅ (todas) |
| Panel administrativo Django | ✅ | ❌ | ❌ |

- **Panel de Django (`/admin/`)**: depende de `is_staff`/`is_superuser`, no del rol de la aplicación.
- **Denegado** = redirección al dashboard con el aviso de falta de permisos. Sin sesión, cualquier URL protegida redirige al login.
- La matriz completa rol × URL está cubierta por `TestM01MatrizDePermisos` en `core/test_auditoria.py`.
- **Usuario sin rol** (solo es posible si se borra su `UserRole` a mano): puede entrar al dashboard, que le indica que contacte con un administrador; cualquier otra sección le redirige al dashboard con el aviso de falta de permisos.

---

## Lógica de Negocio — Cálculos

### Alerta de stock (corregida)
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

Las ventas anteriores a este cambio recibieron como `iva_aplicado` el IVA de su proveedor (migración `0005`), que es el que se usaba antes, así que su total no cambia.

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

El proyecto incluye **38 tests** organizados en 4 bloques:

```bash
python manage.py test core              # ejecutar todos
python manage.py test core --verbosity=2 # con detalle
```

| Bloque | Tests | Qué cubre |
|--------|-------|-----------|
| TestModeloProducto | 7 | alertar_stock_bajo, margen_beneficio, __str__ |
| TestModeloVenta | 4 | total_bruto, total_descuento, total_neto, total_con_iva |
| TestModeloProveedor | 3 | facturacion_total, __str__ |
| TestVistasPublicas | 6 | login, registro, redirecciones |
| TestVistasProtegidas | 9 | acceso por rol, @login_required |
| TestDecoradorRequiereRol | 4 | requiere_rol con uno y varios roles |
| TestFormularios | 5 | validación de RegisterForm y ProductoForm |

---

## Manual de Instalación

### Requisitos previos
- Python 3.12 o superior
- Git

### Pasos

**1. Clonar el repositorio**
```powershell
git clone https://github.com/ebenval/django_prueba.git
cd django_prueba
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

**4. Aplicar migraciones**
```powershell
python manage.py migrate
```

**5. Poblar la base de datos con datos de prueba**
```powershell
python manage.py poblar_bd
```

Esto crea automáticamente:
- 6 usuarios (1 admin, 2 vendedores, 3 clientes)
- 4 proveedores
- 10 productos con stock variado
- Ventas históricas (completadas) de los últimos 12 meses, incluido el actual: la misma ventana que la gráfica de reportes
- Compras a proveedores (recibidas) de los últimos 6 meses, incluido el actual
- Nunca genera fechas futuras. Es idempotente: si se vuelve a ejecutar, no duplica datos y vuelve a asignar su rol a cada usuario demo

Para limpiar y recrear los datos:
```powershell
python manage.py poblar_bd --limpiar
```

**6. Ejecutar el servidor**
```powershell
python manage.py runserver
```

**7. Acceder a la aplicación**
- Aplicación: `http://127.0.0.1:8000`
- Panel admin: `http://127.0.0.1:8000/admin`

### Credenciales de prueba

| Usuario | Contraseña | Rol |
|---------|-----------|-----|
| admin | Teclado-Rojo-2026 | Administrador |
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
Django incluye ORM, sistema de autenticación, panel de administración y sistema de templates de serie. Permite desarrollar una aplicación completa con menos código que Flask o FastAPI, y tiene convenciones claras que facilitan el mantenimiento.

### ¿Por qué SQLite?
Para desarrollo y proyectos académicos es suficiente, no requiere instalación de servidor separado y el archivo `db.sqlite3` es portable. En producción se migraría a PostgreSQL cambiando únicamente la configuración en `settings.py`.

### ¿Por qué decorador `requiere_rol` en lugar de `if/else` en cada vista?
El bloque de comprobación de rol estaba repetido (con mensajes distintos) en 7 vistas y otras 2 usaban `getattr` con criterios propios. Ahora las 11 vistas que dependen del rol usan `@requiere_rol(...)`: si cambia la lógica de permisos, se modifica en un único lugar, y todas responden igual (incluido el usuario sin rol).

### ¿Por qué `F()` al descontar stock?
```python
Producto.objects.filter(pk=pk).update(stock_actual=F('stock_actual') - cantidad)
```
Si dos clientes compran el mismo producto simultáneamente, sin `F()` ambos leerían el mismo stock y lo restarían por separado, resultando en stock incorrecto. `F()` delega la operación a la BD, que la ejecuta de forma atómica. La condición `stock_actual__gte=cantidad` evita además que el stock baje de cero (antes la BD lanzaba un `IntegrityError` y quedaba una venta sin descontar), y `transaction.atomic()` garantiza que venta y descuento se guardan juntos o no se guarda ninguno.

---

## Evolutivos del Proyecto

Mejoras identificadas para futuras versiones:

1. **Segunda gráfica comparativa** — ingresos por ventas vs costes de compras en euros
2. **Gráfica para clientes** — evolución de sus compras por mes en el dashboard
3. **Securizar SECRET_KEY** — mover a `.env` con `python-dotenv` (instrucciones en sección Variables de Entorno)
4. **Exportación CSV** — botón para descargar ventas o productos en formato Excel/CSV
5. **Paginación** — en listas con muchos registros usando `Paginator` de Django
6. **Confirmación de borrado** — modal JavaScript antes de eliminar registros críticos
7. **Facturación PDF** — generar facturas descargables con `reportlab` o `weasyprint`
8. **Notificaciones por email** — alertas automáticas cuando el stock baje del umbral
9. **API REST** — endpoints con Django REST Framework para integración con apps móviles
10. **2FA** — autenticación de dos factores con `django-otp`

---

## Conclusiones

El proyecto implementa una aplicación web de gestión empresarial completa que cumple y supera los requisitos mínimos del enunciado. Los aspectos más destacados son:

- Arquitectura limpia con separación clara de responsabilidades (models/views/forms/templates)
- Sistema de control de acceso robusto con decorador reutilizable
- Tests automatizados que garantizan el correcto funcionamiento de la lógica de negocio
- Datos de prueba realistas generados automáticamente mediante management command
- Interfaz responsive y navegación dinámica adaptada al rol del usuario

El mayor aprendizaje del proyecto ha sido la importancia de los patrones de diseño en Django — la herencia de modelos, los decoradores de Python y las expresiones `F()` del ORM son herramientas que resuelven problemas reales de forma elegante y eficiente.

---

**Versión**: 2.0
**Última Actualización**: Abril 2026
