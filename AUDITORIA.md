# Auditoría técnica — Sistema de Gestión de Suministros Informáticos

- **Fecha:** 2026-11-30
- **Rama:** `auditoria/2026-11` (commit auditado `593e5d9`; correcciones de la fase 2 en la misma rama, ver §0)
- **Entorno:** Windows 11, Python 3.14.0, Django 6.1.3, Pillow 13.0.0, python-dotenv 1.2.4
- **Alcance:** código de `core/` y `mysite/`, plantillas, `poblar_bd`, tests, `README.md` y `DOCUMENTACION.md`
- **Método:** lectura de todo el código, comandos de Django, cobertura, `pip-audit` y un script de sondeo
  que levanta una BD de test temporal y lanza peticiones reales con `django.test.Client` por cada rol.
  En esta fase no se ha modificado ningún fichero del proyecto salvo la creación de este informe.
  Lo único que se ha instalado en `.venv` es `coverage`. `pip-audit` se ejecutó en un venv aparte.

---

## 0. Estado final (fase 2, cerrada el 2026-11-30)

> Las secciones 1 a 9 describen el estado **anterior a las correcciones** (fase 1) y se conservan como registro. Esta sección resume lo que se hizo en la fase 2 y el estado de cada hallazgo.

### 0.1 Resumen de la fase 2

- **38 hallazgos** (los 37 de la fase 1 y B-14, añadido en PR-9): **38 corregidos**, 0 pendientes. Quedan riesgos residuales aceptados de forma explícita (§0.3).
- **46 commits** en `auditoria/2026-11` (incluido el de este estado final) (un commit por hallazgo con su test, más ajustes de documentación); 51 ficheros cambiados. **Sin merge a `main` ni push**: pendiente de revisión.
- **Tests:** de 38 a **240** (38 originales + 202 en `core/test_auditoria.py`), en unos 10 s (antes ~97 s). Cada test nuevo falló antes de su corrección y pasa después. Los 38 originales siguen pasando; solo se cambiaron los dos que validaban un bug (⚠️) y el helper `crear_usuario` (ver §0.3).
- **Cobertura:** del 67 % al **96 %** (`views.py` 61 % → 95 %, `auth.py` 0 % → 100 %, `poblar_bd` 0 % → 97 %).
- **`check --deploy`** con configuración de producción: de 7 avisos a **2** (W005 y W021, aceptados).
- **Dependencias:** versiones fijadas (`Django==6.1.3`, `Pillow==13.0.0`, `python-dotenv==1.2.4`) y una nueva, `django-axes==9.1.0`. `pip-audit`: sin vulnerabilidades conocidas.
- **Migraciones nuevas:** `0002`–`0007`. Las de datos (`0003` roles, `0005` IVA de las ventas) se probaron sobre una copia de la BD real: los 38 `total_con_iva` de las ventas existentes no cambian, y se revierten sin errores.
- **Comprobación en navegador real** (Edge con Playwright, `runserver` y CSP activa): 26 páginas × 3 roles con **0 violaciones de CSP y 0 errores de consola**; gráfica, compra, `data-confirm` y cierre de sesión funcionando. Para B-14, 36 capturas a página completa antes y después: 35 idénticas píxel a píxel (ver B-14).
- **Configuración:** `.env` local con una `SECRET_KEY` nueva (no versionado) y `.env.example` sin secretos.
- **Documentación:** README y DOCUMENTACION reescritos para reflejar el código; `TestDocumentacionReflejaElCodigo` los contrasta con el código (D-01…D-18).

### 0.2 Estado de cada hallazgo

| ID | Sev. | Estado | Commit(s) | Test de regresión |
|----|------|--------|-----------|-------------------|
| C-01 | Crítica | Corregido | `53a4890` | `TestC01MediaNoExponeElProyecto` |
| C-02 | Crítica | Corregido | `bfca321` | `TestC02CompraValidaStock` |
| A-01 | Alta | Corregido | `74134de` | `TestA01DetalleVenta` |
| A-02 | Alta | Corregido | `3f765c4` | `TestA02NumeroVentaUnico` |
| A-03 | Alta | Corregido | `ef6c983` | `TestA03SoloClientesCompran` |
| A-04 | Alta | Corregido | `554fd0b` | `TestA04ConfiguracionDesdeEntorno` |
| A-05 | Alta | Corregido (decisión 1) | `e8697a5`, `77e4e99` (confirmación) | `TestA05*`, `TestConfirmacionDataConfirm` |
| A-06 | Alta | Corregido | `30c9377`, `e3d7551` | `TestA06PoblarBdConservaRoles` |
| M-01 | Media | Corregido | `94fda10` | `TestM01DecoradorRequiereRol`, `TestM01MatrizDePermisos` |
| M-02 | Media | Corregido (decisión 2) | `eac9c97` | `TestM02FacturacionTotal` (y `tests.py:226` corregido) |
| M-03 | Media | Corregido | `c975d23` | `TestM03FichaProveedorMuestraFacturacion` |
| M-04 | Media | Corregido | `ab087b0` | `TestM04CriterioUnicoDeStockBajo` |
| M-05 | Media | Corregido | `7740bb6` | `TestM05DashboardSoloVentasCompletadas` |
| M-06 | Media | Corregido | `b591096` | `TestM06ReportesPorUnidadesEImporte` |
| M-07 | Media | Corregido (decisión 4) | `e3d7551` | `TestM07RolAutomatico` |
| M-08 | Media | Corregido (decisión 5) | `ef0bba5` | `TestM08PreciosNoNegativos`, `TestM08AvisoVentaPorDebajoDeCompra` |
| M-09 | Media | Corregido | `fd7d6cf` | `TestM09ImagenesDeProducto` |
| M-10 | Media | Corregido | `cf00c19`, `8b67fdc` | `TestM10DependenciasFijadas`, `TestM10DocumentacionDeVersiones` |
| M-11 | Media | Corregido | `b8f1a6f` | `TestM11LogoutPorPostYMenu` |
| S-01 | Media | Corregido (decisión 6) | `d5f4818` | `TestS01BloqueoPorIntentosFallidos`, `TestS01ConfiguracionAxes` |
| B-01 | Baja | Corregido (decisión 3) | `eca3cf0` | `TestB01IvaDelProductoGuardadoEnLaVenta`, `TestB01MigracionConservaLosTotales` |
| B-02 | Baja | Corregido | `bf35110` | `TestB02DatosDeLaGraficaConJsonScript` |
| B-03 | Baja | Corregido | `e0d9ef3` | `TestB03NumeroDeConsultas`, `TestB03Paginacion` |
| B-04 | Baja | Corregido | `210197f` | `TestB04ProductosInactivos` |
| B-05 | Baja | Corregido | `8e05857` | `TestB05SinCodigoMuertoPeligroso` |
| B-06 | Baja | Corregido | `623933b` | `TestB06SinCodigoSinUso` |
| B-07 | Baja | Corregido | `6b0b7fb` | `TestS05ContrasenasDemoCumplenPolitica` |
| B-08 | Baja | Corregido (adelantado a PR-5) | `5a9982a` | `TestB08MensajesVisiblesEnPantalla` |
| B-09 | Baja | Corregido | `25864b0` | `TestB09DashboardPorRol` |
| B-10 | Baja | Corregido | `0449ef2` | `TestB10CatalogoInterfaz` |
| B-11 | Baja | Corregido | `ac8075e`, `a3404ce` | `TestB11IdiomaYZonaHoraria` |
| B-12 | Baja | Corregido | `2ab17e7` | `TestB12VentanaDeDatosSembrados` |
| B-13 | Baja | Corregido | `4f0ad3c` | `TestB13HasherRapidoEnTests` |
| B-14 | Baja | Corregido | `0948cbb` | `TestB14SinEstilosEnLinea` |
| S-02 | Baja | Corregido (decisión 9) | `ec9ba7e`, `0948cbb` | `TestS02CspYSri`, `TestB14SinEstilosEnLinea` |
| S-03 | Baja | Corregido | `b6ba365` | `TestS03CookiesYHttpsEnProduccion` |
| S-04 | Baja | Corregido (decisión 7) | `b8b0806` | `TestS04EmailUnicoEnElRegistro` |
| S-05 | Baja | Corregido (decisión 8) | `6b0b7fb` | `TestS05ContrasenasDemoCumplenPolitica` |

Otros commits de la rama: `fce5999`, `0a0380c`, `5218716` (informe y plan), `35207ce` (favicon local para eliminar el 404 de la consola), `68b8157` (documentación, D-01…D-18).

**Discrepancias D-01…D-18 (§4):** todas resueltas, cada una con el commit de su hallazgo y la reescritura de README/DOCUMENTACION (`68b8157`). D-04 queda verificada: el remoto es `github.com/ebenval/Proyecto_Suministros_informaticos`. `TestDocumentacionReflejaElCodigo` comprueba repositorio, número de tests, estructura, `.env`, django-axes, credenciales, tabla de permisos (contra la matriz probada) y flujo de ventas.

**Cómo quedó B-14:** los 175 atributos `style=` pasaron a 92 clases de utilidad (`utilidades.css`, con `!important` para conservar la prioridad del estilo en línea); `style-src` ya no admite `'unsafe-inline'`. Capturas a página completa de 36 pantallas (anónimo y 3 roles, con errores de formulario, bloqueo y paginación) sobre la misma copia congelada de la BD: una pasada de control con el mismo código salió idéntica (36/36), y tras el cambio **35/36 son idénticas píxel a píxel**. La única diferencia está en el dashboard del admin: 4.193 píxeles que varían 1–2 niveles de 255 dentro del degradado de la tarjeta *Productos con Stock Bajo* (que no usa ninguna utilidad): ruido de render del navegador, invisible.

### 0.3 Riesgos aceptados y fuera de alcance

| Tema | Decisión | Motivo |
|------|----------|--------|
| `check --deploy`: W005 (`SECURE_HSTS_INCLUDE_SUBDOMAINS`) y W021 (`SECURE_HSTS_PRELOAD`) | Aceptado | Activarlos sin conocer el dominio de producción es difícil de revertir. Se pueden activar con `DJANGO_HSTS_INCLUDE_SUBDOMAINS` y `DJANGO_HSTS_PRELOAD` |
| La `SECRET_KEY` antigua sigue en el historial de git (anterior a `554fd0b`) | Aceptado | La clave se rotó: la nueva solo está en `.env`. La antigua debe considerarse comprometida; reescribir el historial queda a decisión del responsable |
| Las ventas que siembra `poblar_bd` no descuentan stock | Aceptado | Son datos de demostración |
| Registrar o recibir una `CompraProveedor` no actualiza el stock | Fuera de alcance | Comportamiento original, no prometido por la documentación; anotado como evolutivo en DOCUMENTACION |
| Sin configuración de despliegue (servidor WSGI, `STATIC_ROOT`, PostgreSQL) | Fuera de alcance | La documentación ya no promete un despliegue listo |
| `bandit` (código final): 11 avisos de severidad baja | Aceptado | 9 × B311 (`random` para los datos de demo), 1 × B110 (`try/except/pass` al rebobinar el fichero en `core/imagenes.py`), 1 × B105 (clave fija solo para los tests). En la fase 1 eran 18 |
| `core/tests.py` conserva 2 imports sin uso | Aceptado | No se tocan los tests originales salvo lo imprescindible |
| Tests originales modificados | Justificado | `tests.py:226` (validaba el bug de facturación, decisión 2), `test_logout_cierra_sesion_y_redirige` (validaba el logout por GET, M-11) y el helper `crear_usuario` (usa `update_or_create` porque la señal de M-07 ya crea el rol) |

### 0.4 Salida final de los comandos

```text
$ python manage.py test core
Ran 240 tests in 9.7s
OK

$ coverage report   (sin migraciones ni tests)
core\views.py      240   11   95%
core\models.py     138    3   98%
core\auth.py        15    0  100%
core\poblar_bd.py  136    4   97%
TOTAL              757   32   96%

$ python manage.py check --deploy   (DJANGO_DEBUG=False)
?: (security.W005) You have not set the SECURE_HSTS_INCLUDE_SUBDOMAINS setting to True.
?: (security.W021) You have not set the SECURE_HSTS_PRELOAD setting to True.
System check identified 2 issues (0 silenced).

$ python manage.py makemigrations --check --dry-run
No changes detected

$ pip-audit -r requirements.txt
No known vulnerabilities found
```

---

## 1. Resumen ejecutivo

1. **Hay una vulnerabilidad crítica.** Como `MEDIA_URL`/`MEDIA_ROOT` no están definidos, `static()` en `mysite/urls.py` registra una ruta comodín. Con ella, **cualquier visitante anónimo** puede descargar los ficheros del proyecto, incluidos `mysite/settings.py` (con la `SECRET_KEY`), `.git/config` y `db.sqlite3`.
2. **La compra no funciona bien.** Cuando no hay stock suficiente, la venta se guarda igualmente y la respuesta es un error 500 sin descontar stock. Dos compras en el mismo segundo también dan 500. Admin y vendedor pueden comprar aunque la documentación dice que no.
3. **El detalle de venta siempre falla con un 500**: la plantilla usa el filtro `|sub`, que no existe. Ningún test cubre esta vista y tampoco hay enlaces a ella en la interfaz.
4. **El decorador `requiere_rol` no se usa en ninguna vista.** Su cobertura es del 0 %, aunque el commit `593e5d9`, la documentación y los nombres de 4 tests digan lo contrario. Varios cálculos de negocio son erróneos: la facturación del proveedor, los "más vendidos", el umbral de stock bajo y las ventas totales del dashboard, que incluyen las canceladas.
5. **Los tests pasan (38 OK) pero no protegen los flujos críticos.** `views.py` tiene un 61 % de cobertura. Un test fija como correcto el bug de facturación. Con un hasher rápido solo para tests, la suite pasa de ~97 s a ~2 s.

**Recuento:** 2 críticas · 6 altas · 11 medias · 13 bajas (32 hallazgos). Tras las pruebas de seguridad de §9 se añaden S-01…S-05: **37 hallazgos** en total (2 · 6 · 12 · 17).

---

## 2. Tabla de hallazgos (ordenada por severidad)

Leyenda de la columna **Test**: ✅ = hay un test que lo cubre; ❌ = no hay test; ⚠️ = hay un test, pero valida el comportamiento erróneo.
Todos los hallazgos están **verificados** (V) por ejecución o lectura directa, salvo los marcados como *sin verificar*.

### Críticas

| ID | Archivo:línea | Hallazgo | Evidencia | Impacto | Corrección propuesta | Test |
|----|---------------|----------|-----------|---------|----------------------|------|
| **C-01** | [mysite/urls.py:38-39](mysite/urls.py#L38-L39), [mysite/settings.py:118](mysite/settings.py#L118) | La ruta comodín de media sirve todo el directorio de trabajo | Sin `MEDIA_*`, Django 6.1 da `MEDIA_URL='/'` y `MEDIA_ROOT=''`, y `static()` genera `^(?P<path>.*)$`. Como anónimo: `GET /mysite/settings.py` → **200** (3296 B), `GET /.git/config` → **200**, `GET /.venv/pyvenv.cfg` → **200**, `GET /db.sqlite3` → **200** (en disco ocupa 0 B ahora mismo) | Fuga de la `SECRET_KEY` (permite falsificar sesiones y tokens), del código fuente y de la BD con hashes de contraseñas. Solo ocurre con `DEBUG=True`. El filtro de `ALLOWED_HOSTS` no lo frena, porque con `runserver 0.0.0.0` basta con que el atacante envíe `Host: localhost` | Definir `MEDIA_URL='/media/'` y `MEDIA_ROOT=BASE_DIR/'media'` | ❌ (en tests `DEBUG=False`, así que la línea 39 nunca se ejecuta: 88 % de cobertura en urls.py) |
| **C-02** | [core/views.py:374-403](core/views.py#L374-L403), [core/forms.py:143-154](core/forms.py#L143-L154) | `crear_venta` no valida el stock y no es atómica | Cliente con stock=4 que pide 999 → **500** `IntegrityError: CHECK constraint failed: stock_actual`, y la **Venta de 999 uds queda guardada** ("ventas huérfanas: 1") sin descontar stock | Ventas fantasma que aparecen en listados, dashboard y reportes; error 500 para el usuario. El único freno es el atributo HTML `max` en el JS ([ventas/crear.html:108](core/templates/core/ventas/crear.html#L108)), que se salta fácilmente | `clean()` en `VentaClienteForm` que compruebe el stock. Dentro de `transaction.atomic()`, usar `update(...)` condicionado con `filter(stock_actual__gte=cantidad)` y crear la venta solo si el `update` devolvió 1 | ❌ |

### Altas

| ID | Archivo:línea | Hallazgo | Evidencia | Impacto | Corrección propuesta | Test |
|----|---------------|----------|-----------|---------|----------------------|------|
| **A-01** | [core/templates/core/ventas/detalle.html:76](core/templates/core/ventas/detalle.html#L76) | `detalle_venta` siempre da 500 | `TemplateSyntaxError: Invalid filter: 'sub'`. No existe `core/templatetags/`. Admin, vendedor y el cliente dueño reciben 500 | La vista es inutilizable. Además, ninguna plantilla enlaza a `detalle_venta` | Calcular el importe de IVA en el modelo (`importe_iva()`) y quitar el `|sub`. Enlazar la vista desde `ventas/lista.html` | ❌ |
| **A-02** | [core/views.py:382](core/views.py#L382), [core/models.py:154](core/models.py#L154) | `numero_venta` con resolución de un segundo provoca colisiones | Dos POST en el mismo segundo → el primero da 302 y el segundo **500** `UNIQUE constraint failed: core_venta.numero_venta`. En el sondeo, la compra del admin seguida de la del vendedor ya chocó | Cualquier compra concurrente o hecha con doble clic falla | Generar el número a partir del `pk` (`VEN-AAAAMMDD-{pk:06d}`) tras crear la venta dentro de la transacción, o usar `uuid`/secuencia con reintento | ❌ |
| **A-03** | [core/views.py:363-364](core/views.py#L363-L364) | `crear_venta` no controla el rol | Admin hace POST → 302 y la venta se crea. Vendedor → GET 200. Superusuario sin `UserRole` → GET 200 | Contradice la tabla de permisos (solo los clientes compran) y descuenta stock con compras internas | `@requiere_rol('cliente')` | ❌ |
| **A-04** | [mysite/settings.py:23](mysite/settings.py#L23), [:26](mysite/settings.py#L26), [:28](mysite/settings.py#L28) | `SECRET_KEY` hardcodeada y versionada, `DEBUG=True`, `ALLOWED_HOSTS=[]`; python-dotenv instalado pero sin usar | `check --deploy`: W009, W018, W020. `grep dotenv` no encuentra nada. README:318 dice que un `.env` funciona, y es falso | La clave ya está en el historial de git, así que hay que rotarla. `DEBUG=True` es lo que activa C-01 | Leer `SECRET_KEY`, `DEBUG` y `ALLOWED_HOSTS` desde el entorno con `load_dotenv()`, generar una clave nueva, añadir `.env.example` y los ajustes `SECURE_*` según el entorno | ❌ |
| **A-05** | [core/views.py:401-403](core/views.py#L401-L403), [core/models.py:168](core/models.py#L168) | Las ventas nacen `pendiente` y no hay flujo a `completada` ni a `cancelada` | No existe ninguna vista que cambie el estado. La gráfica ([views.py:311](core/views.py#L311)) solo cuenta las `completada` | Las compras reales **nunca aparecen en la gráfica de reportes**: solo salen los datos sembrados. Si se cancela desde `/admin/`, el stock no se devuelve | Añadir una acción para admin/vendedor que complete o cancele la venta, con `transaction.atomic` y devolución de stock al cancelar. **Requiere una decisión de negocio** (ver §7) | ❌ |
| **A-06** | [core/management/commands/poblar_bd.py:85-97](core/management/commands/poblar_bd.py#L85-L97), [:181-197](core/management/commands/poblar_bd.py#L181-L197) | `poblar_bd --limpiar` deja al `admin` sin rol | Verificado: tras la 1ª ejecución, `admin.role` = admin. Tras `--limpiar`, `hasattr(admin,'role')` = **False**. Se borran todos los `UserRole`, pero se conserva el superusuario y `get_or_create` lo "omite" sin recrear su rol | Tras seguir el README, el admin pierde el acceso a crear productos, proveedores y reportes. En el dashboard aparece como "CLIENTE" | Recrear siempre el rol con `UserRole.objects.update_or_create(user=..., defaults={'role': rol})` | ❌ |

### Medias

| ID | Archivo:línea | Hallazgo | Evidencia | Impacto | Corrección propuesta | Test |
|----|---------------|----------|-----------|---------|----------------------|------|
| **M-01** | [core/views.py](core/views.py) (7 vistas: 151, 170, 193, 216, 233, 254-260, 329), [core/auth.py:9-34](core/auth.py#L9-L34) | `requiere_rol` no se usa en ninguna vista; la comprobación está duplicada | `views.py` no importa `auth`. `coverage`: **auth.py 0 %**. El commit `593e5d9` dice "aplicar decorador requiere_rol en vistas". DOCUMENTACION.md:25, :184 y :405 lo dan por hecho y la :406 habla de "8 vistas" (son 7, más 2 que usan `getattr`) | Si cambian los permisos habrá que tocar 7 sitios. La documentación y los tests dan una falsa sensación de garantía | Aplicar `@requiere_rol(...)` en las 7 vistas y en `crear_venta`. Añadir tests unitarios del decorador con `RequestFactory` | ⚠️ `TestDecoradorRequiereRol` (tests.py:411-448) prueba los `if` en línea, no el decorador |
| **M-02** | [core/models.py:73-79](core/models.py#L73-L79), [core/tests.py:226](core/tests.py#L226) | `Proveedor.facturacion_total` suma `precio_unitario` | Compra de 5 × 50 € → devuelve **50**. Lo correcto sería 250 (bruto) o 272,25 (con dto. 10 % + IVA 21 %). El test afirma `Decimal('50.00')`, aunque su propio docstring dice "250€" | La facturación mostrada es incorrecta | `Sum(F('cantidad') * F('precio_unitario'))`, y decidir si incluye descuento e IVA. Corregir el test | ⚠️ El test valida el bug |
| **M-03** | [core/views.py:223-226](core/views.py#L223-L226), [proveedores/detalle.html:86](core/templates/core/proveedores/detalle.html#L86) | La ficha del proveedor nunca muestra la facturación | `'facturacion_total' in response.context` → **False**. La plantilla usa una variable que la vista no le pasa | Siempre se ve "€" vacío | Añadir `'facturacion_total': proveedor.facturacion_total()` al contexto | ❌ |
| **M-04** | [core/views.py:93](core/views.py#L93), [:125](core/views.py#L125), [:343](core/views.py#L343) vs [models.py:123-126](core/models.py#L123-L126) | Hay dos criterios de "stock bajo" | Con stock 30 y mínimo 100: `alertar`=True pero el filtro `<=10` da False. Con stock 8 y mínimo 2: `alertar`=False pero `<=10` da True | El contador del dashboard, el filtro del catálogo y la tabla de reportes no coinciden con la alerta de las tarjetas ni con la documentación (90 % del mínimo) | Añadir un método de QuerySet `bajo_stock()` con `stock_actual__lte=F('stock_minimo')*0.9` y usarlo en los 3 sitios. Excluir los productos inactivos | ❌ |
| **M-05** | [core/views.py:94](core/views.py#L94) | "Total unidades vendidas" del dashboard incluye las ventas canceladas y las pendientes | Con 2 uds pendientes y 7 canceladas, `ventas_totales` = 9 | La métrica está inflada | Filtrar `estado='completada'` (o excluir las canceladas, según lo que se decida en A-05) | ❌ |
| **M-06** | [core/views.py:334-341](core/views.py#L334-L341), [reportes.html:53](core/templates/core/reportes.html#L53) | Reportes: `ingresos=Sum('cantidad')` y "Más vendidos" con `Count('venta')` | `ventas_por_categoria` → `{'total': 9, 'ingresos': 9}`. `Count` cuenta filas de venta, pero la columna se titula "Unidades Vendidas". Ninguno de los dos filtra por estado | Ranking y métricas incorrectos | `ingresos=Sum(F('cantidad')*F('precio_unitario'))` y `vendidas=Sum('venta__cantidad', filter=Q(venta__estado='completada'))` | ❌ |
| **M-07** | [core/views.py:83-86](core/views.py#L83-L86), [:254-260](core/views.py#L254-L260), [:430-438](core/views.py#L430-L438) | Usuarios sin `UserRole` (por ejemplo, creados con `createsuperuser`) con trato incoherente | Superusuario sin rol: el dashboard lo muestra como "cliente"; `/ventas/` lo redirige ("sin permisos"); `/ventas/crear/` devuelve 200 y puede comprar; `detalle_venta` sigue la rama de admin y ve **cualquier venta** (hoy da 500 por A-01) | Permisos impredecibles | Política única: sin rol → acceso denegado con mensaje (lo aplica `requiere_rol`), y crear el rol con una señal `post_save` o un comando. Documentarlo | ❌ |
| **M-08** | [core/forms.py:86-110](core/forms.py#L86-L110), [core/models.py:107-108](core/models.py#L107-L108) | `ProductoForm` acepta precios negativos y `precio_venta < precio_compra` | `precio_compra=100, precio_venta=10` → válido. `-5/-1` → válido. El stock negativo sí se rechaza (`PositiveIntegerField`) | Márgenes negativos y catálogo con precios absurdos | `MinValueValidator(0)` en los precios (requiere migración) y `clean()` que rechace o avise si venta < compra | ❌ (solo hay test de "precio requerido") |
| **M-09** | [core/models.py:117](core/models.py#L117), [core/forms.py:108](core/forms.py#L108) | Subida de imágenes sin límite de tamaño y guardada fuera de `media/` | Un PNG de 6 MB es válido. El almacenamiento apunta a `D:\Proyecto_Suministros_informaticos` (la raíz del proyecto), así que las imágenes van a `./productos/`, no a `media/productos/` como dice el README. El SVG con `<script>` sí se rechaza (Pillow) | Consumo de disco y ficheros subidos mezclados con el código | Validador de tamaño (≤ 2 MB) y de extensiones `jpg/png/webp`. El destino se arregla con C-01 | ❌ |
| **M-10** | [requirements.txt](requirements.txt), [mysite/settings.py:4](mysite/settings.py#L4) | Dependencias sin fijar | `Django>=4.2` instaló 6.1.3; el settings se generó con 5.2.8; la documentación dice 5.x y la README 4.2+. Django 6.x exige Python ≥ 3.12, pero la documentación promete 3.8+ | Instalaciones no reproducibles; en Python 3.8–3.11 se instalará otra versión mayor de Django | Fijar versiones (`Django==6.1.3`, etc.) o un rango `~=` y actualizar los requisitos de Python | ❌ |
| **M-11** | [core/views.py:73-77](core/views.py#L73-L77), [mysite/urls.py:15](mysite/urls.py#L15), [base.html:12-18](core/templates/core/base.html#L12-L18) | Logout por GET y sin enlace en la interfaz | `GET /logout/` → 302 y sesión cerrada (CSRF de logout: una `<img src="/logout/">` en cualquier web desconecta al usuario). `base.html` solo enlaza "Inicio" y "Admin"; no hay navegación por rol ni botón de salir | Logout forzado por terceros. El usuario no tiene forma de cerrar sesión desde la interfaz | `@require_POST` en logout y un formulario con `{% csrf_token %}` en una navegación real de `base.html`. Ajustar el test | ⚠️ `test_logout_cierra_sesion_y_redirige` usa GET |

### Bajas

| ID | Archivo:línea | Hallazgo | Evidencia / impacto | Corrección propuesta | Test |
|----|---------------|----------|---------------------|----------------------|------|
| **B-01** | [core/models.py:180-182](core/models.py#L180-L182) | `Venta.total_con_iva` usa el IVA **del proveedor** | El IVA repercutido al cliente depende del producto, no del IVA que factura el proveedor. Hoy todos los valores son 21 % y no se nota. *Decisión de negocio* | Campo `iva` en `Producto` (o un tipo general) y guardar el IVA en la venta | ✅ (valida la fórmula actual) |
| **B-02** | [reportes.html:98-100](core/templates/core/reportes.html#L98-L100) | `JSON.parse('{{ …\|safe }}')` | Hoy no se puede explotar: los datos los genera el servidor (meses y enteros). Pero es un patrón frágil: una comilla o `</script>` en el futuro rompería la página o abriría un XSS | `{{ datos\|json_script:"id" }}` + `JSON.parse(document.getElementById(...).textContent)` | ❌ |
| **B-03** | [core/views.py:275-323](core/views.py#L275-L323), [:252-270](core/views.py#L252-L270) | N+1 y falta de paginación | `/reportes/` = **31 consultas** (24 en el bucle mensual). `/ventas/` (admin) = **22 consultas con 6 ventas** (`producto`, `proveedor` y `cliente` por fila). No hay `Paginator` en ningún listado | `TruncMonth` + `values().annotate()` (2 consultas); `select_related('producto__proveedor','cliente')`; paginar de 25 en 25 | ❌ |
| **B-04** | [core/views.py:174](core/views.py#L174), [:181](core/views.py#L181), [:343](core/views.py#L343) | Productos inactivos: navegación rota | El admin puede editar un producto inactivo (200), pero al guardar redirige a `detalle_producto`, que da **404**. Los enlaces "Ver" de reportes también dan 404 con productos inactivos. No hay IDOR: un cliente que accede a un producto inactivo recibe 404 | Redirigir a `editar_producto` o a la lista si está inactivo; permitir al admin ver el detalle de inactivos; excluir inactivos de "stock bajo" | ❌ |
| **B-05** | [core/database.py:29](core/database.py#L29), [:32-36](core/database.py#L32-L36) | Código muerto peligroso | Importa `Profile`, que no existe (daría `ImportError`), y crearía el usuario `admin/admin`. Nadie lo llama (0 % de cobertura) | Eliminarlo | — |
| **B-06** | [core/app.py](core/app.py), [index.html](core/templates/core/index.html), [forms.py:113-140](core/forms.py#L113-L140), [views.py:10](core/views.py#L10), [:12](core/views.py#L12) | Más código sin uso | `app.py` duplica `apps.py`. `index.html` no se renderiza nunca. `VentaForm` y `CompraProveedorForm` no se usan. Los imports `JsonResponse` y `require_http_methods` sobran | Eliminarlos | — |
| **B-07** | [README.md:255](README.md#L255), [poblar_bd.py:121](core/management/commands/poblar_bd.py#L121) | Credenciales de demo publicadas | `admin/admin123` es **superusuario**. Es aceptable en una demo, pero hay que avisar de que no debe usarse fuera de desarrollo | Aviso explícito en el README; opción `--password` o variable de entorno | — |
| **B-08** | Plantillas `dashboard.html`, `productos/lista.html`, `base.html` | Los mensajes flash no se muestran en el dashboard | Todas las denegaciones redirigen a `/dashboard/`, pero esa página no pinta `messages`, así que el "No tienes permisos" no se ve (aparece más tarde en otra página) | Pintar `messages` en `base.html` y quitar los bucles duplicados de cada plantilla | ❌ |
| **B-09** | [dashboard.html](core/templates/core/dashboard.html) (rama `else`) | El dashboard del vendedor es el de un cliente | El vendedor ve "Tus Compras Recientes". La documentación (DOCUMENTACION.md:202) promete "acceso a inventario y proveedores" | Rama propia para el vendedor | ❌ |
| **B-10** | [productos/lista.html](core/templates/core/productos/lista.html) | Detalles de la interfaz | Botón "Ver Detalles" duplicado (l. 43-44); el filtro no ofrece la categoría `otros` (l. 12-20); la casilla `bajo_stock` no conserva su estado (l. 21); moneda `$` (l. 38 y dashboard) frente a `€` en el resto; la imagen por defecto apunta a `via.placeholder.com` (*sin verificar si el servicio sigue activo*) | Corregir la plantilla | — |
| **B-11** | [mysite/settings.py:106](mysite/settings.py#L106), [:108](mysite/settings.py#L108) | `LANGUAGE_CODE='en-us'`, `TIME_ZONE='UTC'` | La gráfica muestra "Dec 2025" (la documentación dice "Ene 2025"). `numero_venta` y los filtros por mes van en UTC, mientras que `date.today()` usa la hora local, lo que da desfases en los cambios de mes | `es-es` y `Europe/Madrid`; usar `timezone.localdate()` | ❌ |
| **B-12** | [poblar_bd.py:473](core/management/commands/poblar_bd.py#L473) | La ventana de datos sembrados no coincide con la gráfica | Se siembran ventas de nov-2025 a oct-2026 y la gráfica muestra dic-2025 a nov-2026: un mes se queda fuera y el mes actual sale vacío. Las ventas sembradas tampoco descuentan stock | `range(11, -1, -1)` | ❌ |
| **B-13** | [mysite/settings.py](mysite/settings.py) | Tests lentos (~97 s) | El coste está en PBKDF2 (`create_user` y `login` en cada `setUp`). Con `MD5PasswordHasher` solo para tests: **2 s** (medido) | `PASSWORD_HASHERS` rápido cuando se ejecutan los tests (`if 'test' in sys.argv` o `mysite/settings_test.py`) y `setUpTestData` | — |
| **B-14** | `core/templates/core/*` (7 plantillas) | Atributos `style="..."` en las plantillas obligan a `style-src 'unsafe-inline'` en la CSP | *Añadido en PR-9 al aplicar S-02.* Con `style-src 'self'` estricto, Edge registra **611 violaciones `style-src-attr`** en 26 páginas (395 en `/ventas/`); no hay bloques `<style>` y el admin de Django no genera ninguna. Los scripts sí están en estricto | Riesgo bajo: permite inyección de CSS si algún día se escapara mal un valor en un atributo | Pasar los `style=` a clases de `style.css` (ya hecho en el catálogo y el menú) y quitar `'unsafe-inline'` de `style-src` | ✅ `TestB14SinEstilosEnLinea` (corregido en `0948cbb`) |

**Hallazgos descartados o matizados**
- *IDOR en `detalle_venta`:* **no existe.** Un cliente que pide una venta ajena recibe 404 (filtra por `cliente=request.user`). El dueño recibe 500 por A-01.
- *IDOR en `editar_producto`:* no existe; solo accede el admin.
- *Subida de SVG con script:* la rechaza `ImageField` (Pillow).
- *`numero_venta` > 20 caracteres:* no ocurre (19 caracteres).
- *Avisos de deprecación con Python 3.14 / Django 6.1:* **ninguno** con `-W default` (ver §5.3).
- *`pip-audit`:* sin vulnerabilidades conocidas en las versiones instaladas.
- *Admin de Django:* el rol `admin` **no** da acceso a `/admin/`; hace falta `is_staff`. Solo el `admin` de `poblar_bd` lo tiene. El enlace "Panel Administrativo" del dashboard lleva a un login a cualquier admin creado de otra forma (documentado en §4).

---

## 3. Matriz de permisos

### 3.1 Matriz real rol × URL (GET, medida con `Client`)

`200` = acceso · `→dash` = redirige al dashboard (denegado) · `→login` = pide login · `404`/`500` = error.

| URL | Anónimo | Admin | Vendedor | Cliente | Superuser **sin** UserRole |
|-----|:-------:|:-----:|:--------:|:-------:|:--------------------------:|
| `/dashboard/` | →login | 200 | 200 *(vista de cliente)* | 200 | 200 *(como cliente)* |
| `/productos/` | →login | 200 | 200 | 200 | 200 |
| `/productos/<pk>/` | →login | 200 (inactivo: 404) | 200 | 200 (inactivo: 404) | 200 |
| `/productos/crear/` | →login | 200 | →dash | →dash | →dash |
| `/productos/<pk>/editar/` | →login | 200 (incluso inactivo) | →dash | →dash | →dash |
| `/proveedores/` | →login | 200 | 200 | →dash | →dash |
| `/proveedores/<pk>/` | →login | 200 | 200 | →dash | →dash |
| `/proveedores/crear/` | →login | 200 | →dash | →dash | →dash |
| `/ventas/` | →login | 200 (todas) | 200 (todas) | 200 (suyas) | **→dash** |
| `/ventas/crear/` | →login | **200 (y POST compra)** | **200 (y POST compra)** | 200 | **200** |
| `/ventas/<pk>/` | →login | **500** | **500** | propia: **500**; ajena: 404 | **500** |
| `/reportes/` | →login | 200 | →dash | →dash | →dash |
| `/admin/` | →login admin | →login admin *(sin is_staff)* | →login admin | →login admin | 200 |
| **Cualquier fichero del proyecto** (`/mysite/settings.py`, `/.git/config`…) | **200** | 200 | 200 | 200 | 200 |

### 3.2 Documentada (DOCUMENTACION.md:251-263) frente a la real

| Función | Doc A / C / V | Real A / C / V | ¿Coincide? |
|---------|:-------------:|:--------------:|:----------:|
| Ver catálogo | ✅ ✅ ✅ | ✅ ✅ ✅ | ✔ |
| **Comprar producto** | ❌ ✅ ❌ | **✅ ✅ ✅** | ✘ (A-03) |
| Crear producto | ✅ ❌ ❌ | ✅ ❌ ❌ | ✔ |
| Editar producto | ✅ ❌ ❌ | ✅ ❌ ❌ | ✔ |
| Ver detalle producto | ✅ ✅ ✅ | ✅ ✅ ✅ (inactivos: 404 para todos) | ✔ con matiz (B-04) |
| Ver proveedores | ✅ ❌ ✅ | ✅ ❌ ✅ | ✔ |
| Crear proveedor | ✅ ❌ ❌ | ✅ ❌ ❌ | ✔ |
| Ver reportes | ✅ ❌ ❌ | ✅ ❌ ❌ | ✔ |
| Ver todas las ventas | ✅ ❌ ✅ | Listado ✅ ❌ ✅; **detalle 500** | ✘ (A-01) |
| Ver sus propias compras | ✅ ✅ N/A | Listado: el cliente sí; **detalle 500** | ✘ (A-01) |
| Panel admin Django | ✅ ❌ ❌ | Depende de `is_staff`, no del rol | ✘ (§2, descartados) |
| *(no documentado)* Usuario sin rol | — | Mezcla de cliente y denegado; puede comprar | ✘ (M-07) |

---

## 4. Discrepancias documentación ↔ código

| # | Documento:línea | Afirmación | Realidad |
|---|-----------------|------------|----------|
| D-01 | DOC:25, :184-196, :405-406; commit `593e5d9` | Las vistas usan `@requiere_rol`; "se repetía en 8 vistas" | No se usa en ninguna. Son 7 vistas con `if` en línea y 2 con `getattr` (M-01) |
| D-02 | DOC:35; README:35; settings.py:4 | Django 5.x / 4.2+ | Se instala 6.1.3 (sin versión fijada) (M-10) |
| D-03 | DOC:34, :324; README:26 | Python 3.8+ | Django 6.x exige ≥ 3.12; el proyecto se ejecuta en 3.14 |
| D-04 | DOC:48, :331-332; README:74-75, :174-181, :331 | Repositorio y carpeta `django_prueba` | La carpeta local es `Proyecto_Suministros_informaticos` (*sin verificar* el nombre del repositorio remoto: no hay `git remote` que lo confirme) |
| D-05 | DOC:87, :403 | `db.sqlite3` forma parte de la estructura y "es portable" | Está en `.gitignore` (no se versiona) y en disco ocupa 0 B |
| D-06 | DOC:45-91; README:331-348 | Estructura del proyecto | Faltan `apps.py`, `app.py`, `database.py`, `migrations/`, `ventas/detalle.html`, `index.html`, `.github/`. README:347 lista `media/`, que nunca se usa (las imágenes van a `./productos/`) |
| D-07 | README:115-116, :285 | "Crea `media/productos`" para las imágenes | Sin `MEDIA_ROOT`, las imágenes se guardan en `<raíz>/productos/` (M-09, C-01) |
| D-08 | README:318-324; DOC:422 | Un `.env` con `SECRET_KEY`, `DEBUG` y `ALLOWED_HOSTS` "funciona"; DOC remite a una sección "Variables de Entorno" | `settings.py` no lee el entorno. Esa sección no existe en DOCUMENTACION.md (A-04) |
| D-09 | DOC:251-263 | Tabla de permisos | Ver §3.2 (comprar, detalle de venta, panel admin) |
| D-10 | DOC:223 | "validación de stock en tiempo real" | Solo hay un atributo `max` en el JS del cliente; el servidor no valida (C-02) |
| D-11 | DOC:138, :215 | "facturación total acumulada" en la ficha del proveedor | El cálculo es erróneo y además no llega a la plantilla (M-02, M-03) |
| D-12 | DOC:155, :245 | La alerta de stock al 90 % del mínimo "aparece en la sección de alertas del panel de reportes" | Reportes y dashboard usan `stock_actual <= 10` (M-04) |
| D-13 | DOC:61 | `base.html` "con nav dinámica" | Navegación fija ("Inicio", "Admin") con el título "mysite"; sin logout (M-11) |
| D-14 | DOC:202 | Dashboard del vendedor con "inventario y proveedores" | Ve la vista de cliente (B-09) |
| D-15 | DOC:221-226, :230-232 | "Flujo completo de compra"; la gráfica cuenta las ventas "completada" | Las ventas nunca llegan a `completada`, así que las compras reales no salen en la gráfica (A-05) |
| D-16 | DOC:263 | El admin accede al panel de Django | Solo si tiene `is_staff` |
| D-17 | DOC:316 | `TestDecoradorRequiereRol` cubre "requiere_rol con uno y varios roles" | `auth.py` tiene un 0 % de cobertura |
| D-18 | DOC:230 | Etiquetas "Ene 2025" | `LANGUAGE_CODE='en-us'`, así que se muestra "Dec 2025" (B-11) |

---

## 5. Resultados de los comandos (salida real)

### 5.1 `python manage.py check --deploy`
```
System check identified some issues:

WARNINGS:
?: (security.W004) You have not set a value for the SECURE_HSTS_SECONDS setting. If your entire site is served only over SSL, you may want to consider setting a value and enabling HTTP Strict Transport Security. Be sure to read the documentation first; enabling HSTS carelessly can cause serious, irreversible problems.
?: (security.W008) Your SECURE_SSL_REDIRECT setting is not set to True. Unless your site should be available over both SSL and non-SSL connections, you may want to either set this setting True or configure a load balancer or reverse-proxy server to redirect all connections to HTTPS.
?: (security.W009) Your SECRET_KEY has less than 50 characters, less than 5 unique characters, or it's prefixed with 'django-insecure-' indicating that it was generated automatically by Django. Please generate a long and random value, otherwise many of Django's security-critical features will be vulnerable to attack.
?: (security.W012) SESSION_COOKIE_SECURE is not set to True. Using a secure-only session cookie makes it more difficult for network traffic sniffers to hijack user sessions.
?: (security.W016) You have 'django.middleware.csrf.CsrfViewMiddleware' in your MIDDLEWARE, but you have not set CSRF_COOKIE_SECURE to True. Using a secure-only CSRF cookie makes it more difficult for network traffic sniffers to steal the CSRF token.
?: (security.W018) You should not have DEBUG set to True in deployment.
?: (security.W020) ALLOWED_HOSTS must not be empty in deployment.

System check identified 7 issues (0 silenced).
```

### 5.2 `python manage.py makemigrations --check --dry-run`
```
No changes detected
```

### 5.3 `python -W default manage.py test core -v 2`
Se ejecutó con `-W default` para cumplir a la vez el requisito de `-v 2` y la búsqueda de avisos de deprecación: **no apareció ningún `DeprecationWarning`/`RemovedInDjango*Warning`**. Las secuencias `\u2192` (flecha →) las escribe Python al redirigir la salida a un fichero en cp1252 (la codificación de la consola de Windows); no son un fallo de los tests.

<details><summary>Salida completa (38 tests, OK, 97,5 s)</summary>

```
Creating test database for alias 'default' ('file:memorydb_default?mode=memory&cache=shared')...
Found 38 test(s).
Operations to perform:
  Synchronize unmigrated apps: messages, staticfiles
  Apply all migrations: admin, auth, contenttypes, core, sessions
Synchronizing apps without migrations:
  Creating tables...
    Running deferred SQL...
Running migrations:
  Applying contenttypes.0001_initial... OK
  Applying auth.0001_initial... OK
  Applying admin.0001_initial... OK
  Applying admin.0002_logentry_remove_auto_add... OK
  Applying admin.0003_logentry_add_action_flag_choices... OK
  Applying contenttypes.0002_remove_content_type_name... OK
  Applying auth.0002_alter_permission_name_max_length... OK
  Applying auth.0003_alter_user_email_max_length... OK
  Applying auth.0004_alter_user_username_opts... OK
  Applying auth.0005_alter_user_last_login_null... OK
  Applying auth.0006_require_contenttypes_0002... OK
  Applying auth.0007_alter_validators_add_error_messages... OK
  Applying auth.0008_alter_user_username_max_length... OK
  Applying auth.0009_alter_user_last_name_max_length... OK
  Applying auth.0010_alter_group_name_max_length... OK
  Applying auth.0011_update_proxy_permissions... OK
  Applying auth.0012_alter_user_first_name_max_length... OK
  Applying core.0001_initial... OK
  Applying sessions.0001_initial...test_admin_puede_crear_proveedor (core.tests.TestDecoradorRequiereRol.test_admin_puede_crear_proveedor)
Admin tiene acceso a vistas protegidas con @requiere_rol('admin'). ... ok
test_cliente_no_puede_crear_proveedor (core.tests.TestDecoradorRequiereRol.test_cliente_no_puede_crear_proveedor)
Cliente bloqueado por @requiere_rol('admin'). ... ok
test_vendedor_no_puede_crear_proveedor (core.tests.TestDecoradorRequiereRol.test_vendedor_no_puede_crear_proveedor)
Vendedor bloqueado por @requiere_rol('admin'). ... ok
test_vendedor_puede_ver_lista_proveedores (core.tests.TestDecoradorRequiereRol.test_vendedor_puede_ver_lista_proveedores)
Vendedor sí puede acceder a @requiere_rol('admin', 'vendedor'). ... ok
test_producto_form_precio_venta_requerido (core.tests.TestFormularios.test_producto_form_precio_venta_requerido)
Sin precio de venta \u2192 formulario inválido. ... ok
test_producto_form_valido (core.tests.TestFormularios.test_producto_form_valido)
Formulario de producto con todos los campos requeridos \u2192 válido. ... ok
test_register_form_passwords_no_coinciden (core.tests.TestFormularios.test_register_form_passwords_no_coinciden)
Contraseñas distintas \u2192 formulario inválido. ... ok
test_register_form_username_vacio (core.tests.TestFormularios.test_register_form_username_vacio)
Username vacío \u2192 formulario inválido. ... ok
test_register_form_valido (core.tests.TestFormularios.test_register_form_valido)
Datos correctos \u2192 formulario válido. ... ok
test_alerta_stock_bajo_activa_al_90_porciento (core.tests.TestModeloProducto.test_alerta_stock_bajo_activa_al_90_porciento)
CASO: stock_actual <= 90% del stock_minimo \u2192 debe alertar. ... ok
test_alerta_stock_bajo_con_stock_cero (core.tests.TestModeloProducto.test_alerta_stock_bajo_con_stock_cero)
CASO: stock_actual=0 \u2192 siempre debe alertar. ... ok
test_alerta_stock_bajo_no_activa_con_stock_suficiente (core.tests.TestModeloProducto.test_alerta_stock_bajo_no_activa_con_stock_suficiente)
CASO: stock_actual > 90% del stock_minimo \u2192 NO debe alertar. ... ok
test_alerta_stock_caso_limite_exactamente_umbral (core.tests.TestModeloProducto.test_alerta_stock_caso_limite_exactamente_umbral)
CASO LÍMITE: stock_actual exactamente igual al umbral. ... ok
test_margen_beneficio_calculo_correcto (core.tests.TestModeloProducto.test_margen_beneficio_calculo_correcto)
Comprueba que margen_beneficio() calcula bien el porcentaje. ... ok
test_margen_beneficio_precio_compra_cero (core.tests.TestModeloProducto.test_margen_beneficio_precio_compra_cero)
CASO EXTREMO: precio_compra=0 \u2192 debe devolver 0, no dividir por cero. ... ok
test_str_devuelve_nombre_y_referencia (core.tests.TestModeloProducto.test_str_devuelve_nombre_y_referencia)
__str__() debe devolver "nombre (referencia)". ... ok
test_facturacion_total_con_compras (core.tests.TestModeloProveedor.test_facturacion_total_con_compras)
Con una compra recibida de 5 uds × 50€ = 250€, ... ok
test_facturacion_total_sin_compras (core.tests.TestModeloProveedor.test_facturacion_total_sin_compras)
Sin compras, la facturación debe ser 0. ... ok
test_str_devuelve_nombre_empresa (core.tests.TestModeloProveedor.test_str_devuelve_nombre_empresa) ... ok
test_total_bruto (core.tests.TestModeloVenta.test_total_bruto)
3 uds × 80€ = 240€ ... ok
test_total_con_iva (core.tests.TestModeloVenta.test_total_con_iva)
IVA del proveedor es 21%. ... ok
test_total_descuento (core.tests.TestModeloVenta.test_total_descuento)
10% de 240€ = 24€ ... ok
test_total_neto (core.tests.TestModeloVenta.test_total_neto)
240€ - 24€ = 216€ ... ok
test_crear_producto_solo_admin (core.tests.TestVistasProtegidas.test_crear_producto_solo_admin)
Solo el admin puede acceder a crear producto. ... ok
test_dashboard_accesible_para_admin (core.tests.TestVistasProtegidas.test_dashboard_accesible_para_admin)
Admin logueado puede acceder al dashboard. ... ok
test_dashboard_accesible_para_cliente (core.tests.TestVistasProtegidas.test_dashboard_accesible_para_cliente)
Cliente logueado puede acceder al dashboard. ... ok
test_dashboard_requiere_login (core.tests.TestVistasProtegidas.test_dashboard_requiere_login)
Sin sesión, /dashboard/ debe redirigir a /login/. ... ok
test_lista_productos_accesible_para_todos (core.tests.TestVistasProtegidas.test_lista_productos_accesible_para_todos)
Todos los roles pueden ver el catálogo. ... ok
test_logout_cierra_sesion_y_redirige (core.tests.TestVistasProtegidas.test_logout_cierra_sesion_y_redirige)
Logout debe cerrar la sesión y redirigir a login. ... ok
test_proveedores_accesibles_para_vendedor (core.tests.TestVistasProtegidas.test_proveedores_accesibles_para_vendedor)
Vendedor sí puede ver proveedores. ... ok
test_proveedores_no_accesibles_para_cliente (core.tests.TestVistasProtegidas.test_proveedores_no_accesibles_para_cliente)
Cliente no puede ver proveedores. ... ok
test_reportes_solo_admin (core.tests.TestVistasProtegidas.test_reportes_solo_admin)
Solo admin puede ver reportes. Cliente es redirigido. ... ok
test_index_redirige_a_login_si_no_autenticado (core.tests.TestVistasPublicas.test_index_redirige_a_login_si_no_autenticado)
GET / sin sesión \u2192 debe redirigir a /login/ ... ok
test_login_con_credenciales_correctas (core.tests.TestVistasPublicas.test_login_con_credenciales_correctas)
POST /login/ con datos válidos \u2192 debe redirigir al dashboard. ... ok
test_login_con_credenciales_incorrectas (core.tests.TestVistasPublicas.test_login_con_credenciales_incorrectas)
POST /login/ con contraseña incorrecta \u2192 debe quedarse en login (200). ... ok
test_login_page_carga_correctamente (core.tests.TestVistasPublicas.test_login_page_carga_correctamente)
GET /login/ \u2192 debe devolver código 200 (OK). ... ok
test_login_page_usa_template_correcto (core.tests.TestVistasPublicas.test_login_page_usa_template_correcto)
assertTemplateUsed comprueba qué template renderizó Django. ... ok
test_register_page_carga_correctamente (core.tests.TestVistasPublicas.test_register_page_carga_correctamente) ... ok

----------------------------------------------------------------------
Ran 38 tests in 97.468s

OK
Destroying test database for alias 'default' ('file:memorydb_default?mode=memory&cache=shared')...
 OK
System check identified no issues (0 silenced).
```
</details>

**Con hasher rápido** (settings temporal fuera del repositorio con `PASSWORD_HASHERS=[MD5PasswordHasher]`): `Ran 38 tests … OK`, **2 s** en total.

### 5.4 `coverage run manage.py test core && coverage report -m`
`coverage 7.18.0` se instaló en `.venv`. Se usó `--source=core,mysite` para excluir dependencias de terceros.
```
Creating test database for alias 'default'...
----------------------------------------------------------------------
Ran 38 tests in 107.421s
OK
Destroying test database for alias 'default'...
Found 38 test(s).
System check identified no issues (0 silenced).
Name                                    Stmts   Miss  Cover   Missing
---------------------------------------------------------------------
core\__init__.py                            0      0   100%
core\admin.py                              34      0   100%
core\app.py                                 5      5     0%   5-11
core\apps.py                                4      0   100%
core\auth.py                               14     14     0%   5-35
core\database.py                           15     15     0%   5-38
core\forms.py                              40      0   100%
core\management\__init__.py                 0      0   100%
core\management\commands\__init__.py        0      0   100%
core\management\commands\poblar_bd.py     132    132     0%   3-562
core\migrations\0001_initial.py             8      0   100%
core\migrations\__init__.py                 0      0   100%
core\models.py                            121      8    93%   36, 185, 215, 218, 221, 224-225, 228
core\tests.py                             188      0   100%
core\views.py                             200     78    61%   27, 34, 54, 57-66, 114, 121, 125, 138-145, 156-160, 170-185, 201, 216-227, 238-242, 254-270, 374-420, 430-441
mysite\__init__.py                          0      0   100%
mysite\asgi.py                              4      4     0%   10-16
mysite\settings.py                         18      0   100%
mysite\urls.py                              8      1    88%   39
mysite\wsgi.py                              4      4     0%   10-16
---------------------------------------------------------------------
TOTAL                                     795    261    67%
```

**Flujos sin ningún test** (líneas de `views.py` sin cubrir):

| Flujo | Líneas sin cubrir | Hallazgos relacionados |
|-------|-------------------|------------------------|
| `crear_venta` completa (GET y POST, stock, número, roles) | 374-420 | C-02, A-02, A-03 |
| `detalle_venta` (todas las ramas) | 430-441 | A-01, M-07 |
| `lista_ventas` (todas las ramas) | 254-270 | B-03 |
| `editar_producto` (todas las ramas) | 170-185 | B-04 |
| `detalle_producto`, `detalle_proveedor` | 138-145, 216-227 | M-03 |
| POST de `crear_producto` / `crear_proveedor` | 156-160, 238-242 | M-08, M-09 |
| Filtros de búsqueda, categoría y bajo stock | 114, 121, 125, 201 | M-04 |
| Registro (POST) | 57-66 | — |
| `reportes`: solo se comprueba el código 200, no los datos | (cubiertas, sin asserts) | M-06 |
| `core/auth.py` (decorador) | 0 % | M-01 |
| `poblar_bd` | 0 % | A-06, B-12 |

### 5.5 `pip-audit`
Se ejecutó en un venv aislado del scratchpad, sobre `pip freeze` del `.venv` (versiones exactas, `--no-deps --disable-pip`):
```
asgiref==3.13.0  Django==6.1.3  pillow==13.0.0  python-dotenv==1.2.4  sqlparse==0.6.1  tzdata==2026.6
No known vulnerabilities found
```
Nota: con `requirements.txt` sin fijar, este resultado solo vale para las versiones que hay instaladas hoy.

---

## 6. Plan de corrección (fase 2): PRs pequeños por severidad

Se trabajará en `auditoria/2026-11`, con **un commit por hallazgo** y un test que falla antes del cambio y pasa después. Los 38 tests existentes deben seguir en verde, salvo los 2 que hoy validan un bug (marcados con ⚠️), que se corregirán en el mismo commit que el bug.

| PR | Contenido (commits) | Tests que añadirá |
|----|---------------------|-------------------|
| **PR-0 Infraestructura de tests** | B-13 (hasher rápido para tests) | Medición del tiempo de la suite (sin test funcional) |
| **PR-1 Seguridad de configuración** (Crítica/Alta) | C-01 `MEDIA_URL`/`MEDIA_ROOT`; A-04 settings desde el entorno con dotenv, `.env.example`, `SECURE_*` según el entorno, rotar la `SECRET_KEY` | Con `override_settings(DEBUG=True)` y las URLs recargadas: `GET /mysite/settings.py` → 404 y `GET /media/...` → servido. Test de que `Producto.imagen.storage.location == BASE_DIR/'media'`. Test de que `SECRET_KEY` y `DEBUG` se leen del entorno |
| **PR-2 Compra robusta** (Crítica/Alta) | C-02 validación de stock + `transaction.atomic` + `update` condicionado; A-02 `numero_venta` único; A-03 `@requiere_rol('cliente')` | Stock insuficiente → error de formulario, 0 ventas y stock intacto. Compra válida → stock descontado y venta creada. Dos compras con `timezone.now` congelado → 2 ventas. Admin, vendedor y usuario sin rol → denegados. Producto inactivo → error de formulario |
| **PR-3 Detalle de venta** (Alta) | A-01 quitar `\|sub` y añadir `Venta.importe_iva()`; enlace desde la lista | Dueño → 200 con el total correcto; otro cliente → 404; admin/vendedor → 200; test unitario de `importe_iva()` |
| **PR-4 Datos de demo** (Alta) | A-06 `update_or_create` del rol; B-12 ventana de 12 meses; **S-05** contraseñas de demo que cumplan `AUTH_PASSWORD_VALIDATORS` + **B-07** aviso en README/DOCUMENTACION | `call_command('poblar_bd')` dos veces + `--limpiar` → el admin conserva el rol `admin`; meses sembrados = meses de la gráfica; cada contraseña de demo pasa `validate_password()` y permite iniciar sesión |
| **PR-5 Control de acceso y autenticación** (Media) | M-01 aplicar `requiere_rol` en las 7 vistas; M-07 política para usuarios sin rol; B-09 dashboard del vendedor; **S-01** `django-axes` (bloqueo de 15 min tras 5 fallos en `/login/` y `/admin/login/`) | Tests del decorador con `RequestFactory` (un rol, varios roles, sin rol); matriz rol × URL parametrizada con `subTest` que reproduzca §3.2; 5 fallos → bloqueo aunque la contraseña sea correcta, en `/login/` y en `/admin/login/`; pasados 15 min vuelve a permitir el acceso |
| **PR-6 Cálculos de negocio** (Media) | M-02 `facturacion_total` (corregir tests.py:226); M-03 pasarla al contexto; M-04 QuerySet `bajo_stock()` único; M-05 dashboard sin canceladas; M-06 ingresos y más vendidos por unidades completadas; B-01 `Producto.iva` y `Venta.iva_aplicado` (decisión 3) | 5×50 → 250 (o con dto. e IVA, según se decida); la ficha muestra el importe; casos 30/100 y 8/2 coherentes en dashboard, lista y reportes; las canceladas no suman; ranking por unidades |
| **PR-7 Estados de venta** (Alta, decisión 1 de §7) | A-05 acción completar/cancelar y devolución de stock | Completar → aparece en la gráfica; cancelar → stock restaurado; un cliente no puede cambiar el estado |
| **PR-8 Validación de formularios** (Media) | M-08 precios ≥ 0 y aviso si venta < compra; M-09 tamaño y tipo de imagen; **S-04** email único en `RegisterForm` (sin distinguir mayúsculas) | Precio negativo → inválido; venta < compra → aviso (solo admin) sin bloquear; imagen de 3 MB → inválida; PNG pequeño → válido; `Ana@X.com` con `ana@x.com` ya registrado → formulario inválido |
| **PR-9 Sesión y plantillas** (Media/Baja) | M-11 logout por POST + navegación por rol en `base.html`; ~~B-08 mensajes en la base~~ (adelantado a PR-5 tras el fallo de la prueba manual: el aviso de permisos no se veía); B-02 `json_script`; B-10 arreglos de la interfaz; B-11 idioma y zona horaria; S-02 CSP + SRI; confirmación genérica `data-confirm` en `static/core/js/main.js` (sin JS en línea) usada en completar/cancelar venta, comprobada con la CSP activa | `GET /logout/` → 405 y POST → 302; el dashboard muestra el mensaje de permiso denegado; reportes contiene `<script type="application/json">` |
| **PR-10 Rendimiento** (Baja) | B-03 `select_related`, `TruncMonth`, paginación; B-04 navegación de inactivos | `assertNumQueries` constante en `/ventas/` (con 5 y con 50 ventas) y en `/reportes/`; página 2 del listado |
| **PR-11 Limpieza y documentación** | B-05, B-06 código muerto; B-14 estilos en línea → clases CSS y `style-src` estricto; M-10 versiones fijadas; actualizar DOCUMENTACION.md y README.md (D-01…D-18) | Ninguno nuevo (la suite completa en verde y `check --deploy` sin avisos con la configuración de producción) |

---

**PRs añadidos tras las pruebas de §8 y §9:**

| PR | Contenido (commits) | Tests que añadirá |
|----|---------------------|-------------------|
| *(reubicados el 2026-11-30: S-01 → PR-5, S-04 → PR-8, S-05 y B-07 → PR-4; B-01 → PR-6 por la decisión 3 de §7. Se elimina el antiguo PR-12)* | | |
| *(S-02 dentro de PR-9; S-03 dentro de PR-1)* | S-02 CSP con el middleware nativo `django.middleware.csp` + SRI o Chart.js servido en local; S-03 cookies y sesión | La cabecera `Content-Security-Policy` está presente; `<script>` con `integrity`; flags de las cookies en producción |

## 7. Decisiones del responsable (recibidas el 2026-11-30)

1. **Ciclo de vida de la venta (A-05):** admin y vendedor pasan una venta de `pendiente` a `completada` o a `cancelada` desde `detalle_venta`. Solo se permiten esas dos transiciones. Al cancelar se devuelve el stock dentro de `transaction.atomic`.
2. **`facturacion_total` (M-02):** suma de `total_con_iva()` de las compras `recibida` (con el descuento del proveedor y el IVA). Se corrige `tests.py:226`.
3. **IVA de venta (B-01):** nuevo campo `Producto.iva` (por defecto 21) y `Venta.iva_aplicado`, que se guarda al crear la venta. Migración con valor por defecto para los datos existentes.
4. **Usuarios sin rol (M-07):** señal `post_save` en `User` que crea el `UserRole` (`admin` si `is_superuser`; si no, `cliente`), migración de datos para los usuarios existentes y arreglo de `poblar_bd --limpiar`.
5. **`precio_venta < precio_compra` (M-08):** aviso sin bloquear (warning en el formulario y en el detalle, visible solo para el admin).

Decisiones adicionales (2026-11-30, antes de PR-2):

6. **S-01:** `django-axes`, bloqueo de 15 min tras 5 intentos fallidos, en `/login/` y `/admin/`.
7. **S-04:** email único en `RegisterForm`, sin distinguir mayúsculas.
8. **S-05:** contraseñas de demo de `poblar_bd` que cumplan `AUTH_PASSWORD_VALIDATORS`; actualizar README y DOCUMENTACION.
9. **S-02:** CSP y SRI de Chart.js en el PR que encaje (PR-9).
10. `.env` local generado con una `SECRET_KEY` nueva (no versionado).

---

## 8. Pruebas funcionales (fase 1, sin modificar la app)

**Preparación:** se copió `db.sqlite3` (0 B) al scratchpad y se le aplicaron `migrate` y `poblar_bd --limpiar` con un settings temporal que apunta a la copia (6 usuarios, 4 proveedores, 10 productos, 45 ventas). Para la prueba de "BD vacía" se usó una segunda copia solo migrada. Para no escribir en el repositorio, ese settings temporal redirige también `MEDIA_ROOT` al scratchpad; `MEDIA_URL` se deja como está (`'/'`). La BD original no se ha tocado. Las peticiones se hicieron con `django.test.Client` desde un script externo; no se añadió ningún fichero de tests al proyecto. Las compras se hicieron con `timezone.now` desplazado 2 s entre una y otra para aislar los fallos de stock de la colisión de `numero_venta` (A-02).

### 8.1 Recorrido de `mysite/urls.py` (GET, BD poblada)

| URL | Anónimo | Admin | Vendedor | Cliente |
|-----|---------|-------|----------|---------|
| `/` | 302 → `/login/` | 302 → `/dashboard/` | 302 → `/dashboard/` | 302 → `/dashboard/` |
| `/login/` | 200 `core/login.html` | 302 → `/dashboard/` | 302 → `/dashboard/` | 302 → `/dashboard/` |
| `/register/` | 200 `core/register.html` | 302 → `/dashboard/` | 302 → `/dashboard/` | 302 → `/dashboard/` |
| `/logout/` | 302 → `/login/` | 302 → `/login/` | 302 → `/login/` | 302 → `/login/` |
| `/dashboard/` | 302 → login | 200 `dashboard.html` | 200 `dashboard.html` | 200 `dashboard.html` |
| `/productos/` | 302 → login | 200 `productos/lista.html` | 200 | 200 |
| `/productos/8/` | 302 → login | 200 `productos/detalle.html` | 200 | 200 |
| `/productos/crear/` | 302 → login | 200 `productos/form.html` | 302 → dash | 302 → dash |
| `/productos/8/editar/` | 302 → login | 200 `productos/form.html` | 302 → dash | 302 → dash |
| `/proveedores/` | 302 → login | 200 `proveedores/lista.html` | 200 | 302 → dash |
| `/proveedores/2/` | 302 → login | 200 `proveedores/detalle.html` | 200 | 302 → dash |
| `/proveedores/crear/` | 302 → login | 200 `proveedores/form.html` | 302 → dash | 302 → dash |
| `/ventas/` | 302 → login | 200 `ventas/lista.html` | 200 | 200 |
| `/ventas/crear/` | 302 → login | 200 `ventas/crear.html` | 200 | 200 |
| `/ventas/43/` (de cliente1) | 302 → login | **500** | **500** | **500** |
| `/reportes/` | 302 → login | 200 `reportes.html` | 302 → dash | 302 → dash |

### 8.2 Flujos de punta a punta y casos límite

| Flujo | Rol | Esperado (doc) | Real | OK/KO |
|---|---|---|---|---|
| Catálogo sin filtros | cliente | 10 activos | 10 | OK |
| Búsqueda q='Antivirus' | cliente | 1 | 1 | OK |
| Búsqueda por referencia | cliente | 1 | 1 | OK |
| Filtro categoría=memorias | cliente | 1 | 1 | OK |
| Filtro bajo_stock (doc: 90 % del mínimo) | cliente | pks [2, 4, 8] | pks [2, 4, 8] *(coincide con estos datos; con otros no, ver M-04)* | OK |
| Casilla bajo_stock conserva su estado | cliente | marcada | no | KO (B-10) |
| Crear producto con imagen | admin | 302 + creado + imagen | 302 → `/productos/`; imagen=`productos/a.png` | OK |
| URL de la imagen | admin | `/media/productos/…` | `/productos/a.png` | KO (C-01/M-09) |
| Editar producto con imagen nueva | admin | 302 a detalle + cambios | 302 → `/productos/11/`; cambios guardados | OK |
| Desactivar producto desde la edición | admin | 302 a una página válida | 302 → `/productos/11/` → **404** | KO (B-04) |
| Crear producto | vendedor | denegado | 302 → `/dashboard/` | OK |
| Crear proveedor | admin | 302 + creado | 302 → `/proveedores/`; creado | OK |
| Crear proveedor con dto. 150 % | admin | rechazado | 200 con error | OK |
| Crear proveedor | vendedor | denegado | 302 → `/dashboard/` | OK |
| Compra con stock suficiente (3 de 10) | cliente | 302, stock 7, 1 venta | 302, stock 7, +1 venta | OK |
| Compra con stock exacto (7 de 7) | cliente | 302, stock 0 | 302, stock 0, +1 venta | OK |
| Compra con stock insuficiente (1 de 0) | cliente | error de formulario, sin venta | **500, +1 venta huérfana** | KO (C-02) |
| Compra de producto inactivo | cliente | rechazada | 200 con error, sin venta | OK |
| Compra con cantidad 0 (POST manipulado) | cliente | rechazada | 200 con error, stock intacto | OK |
| Compra con cantidad −3 (POST manipulado) | cliente | rechazada | 200 con error, stock intacto | OK |
| Compra con `precio_unitario` manipulado (0.01) | cliente | precio de catálogo | 20.00 (se ignora) | OK |
| Compra (doc: no permitido) | admin | denegado | 302, +1 venta | KO (A-03) |
| Compra (doc: no permitido) | vendedor | denegado | 302, +1 venta | KO (A-03) |
| Historial, todos / pendiente | admin | 51 / 6 | 51 / 6 | OK |
| Historial, todos / pendiente | vendedor | 51 / 6 | 51 / 6 | OK |
| Historial, todos / pendiente (solo las suyas) | cliente | 19 / 4 | 19 / 4 | OK |
| El historial enlaza a `detalle_venta` | cliente | enlace presente | no | KO (A-01) |
| Detalle de una venta propia | cliente | 200 | **500** | KO (A-01) |
| Detalle de una venta ajena (IDOR) | cliente | 404 | 404 | OK |
| Reportes con datos | admin | 200 + gráfica con ventas | 200; 125 uds (solo las sembradas; las compras nuevas no aparecen) | OK *(ver A-05)* |
| La ficha del proveedor muestra la facturación | admin | importe | `None` | KO (M-03) |
| Dashboard tras las compras | admin | 200 | 200 | OK |
| Proveedor sin productos | admin | 200 | 200 | OK |
| Producto con `precio_compra=0` | admin | 200, margen 0 | 200, margen 0 | OK |
| Usuario sin `UserRole` | sin rol | comportamiento coherente | dashboard 200, catálogo 200, **ventas 302 (denegado), comprar 200** | KO (M-07) |
| BD vacía: dashboard / productos / proveedores / ventas / reportes | admin | 200 | 200 en los 5 | OK |
| BD vacía: crear_venta (GET y POST) | cliente | 200 sin productos / error de formulario | 200 / 200 | OK |

**Total: 45 casos · 35 OK · 10 KO.** Todos los KO corresponden a hallazgos ya registrados.

---

## 9. Seguridad adicional

### 9.1 Resultados

| Prueba | Resultado (medido) | Valoración |
|--------|--------------------|------------|
| Fuerza bruta en `/login/` | 30 intentos fallidos seguidos → 200 en todos; el intento 31 con la contraseña correcta → 302 `/dashboard/` | **Sin límite** (S-01) |
| Fuerza bruta en `/admin/login/` | Igual: 30 fallos y después acceso concedido | **Sin límite** (S-01) |
| Redirección abierta: `POST /login/?next=https://ejemplo.com` | 302 → `/dashboard/` (la vista ignora `next`) | No vulnerable. Efecto secundario: `@login_required` añade `?next=` y tras el login no se respeta |
| Redirección abierta en `/admin/login/` con `next` externo | 302 → `/accounts/profile/` (Django la descarta con `url_has_allowed_host_and_scheme`) | No vulnerable |
| Cookie `sessionid` | HttpOnly ✔, SameSite=Lax ✔, **Secure ✘**, caduca a los 14 días, no expira al cerrar el navegador | S-03 |
| Cookie `csrftoken` | SameSite=Lax, **Secure ✘**, HttpOnly ✘ (es lo normal en Django), 1 año | S-03 |
| Política de contraseñas en el registro | Los 4 validadores de Django están activos. Mínimo real: **8 caracteres**. Rechazadas: `1234567`, `12345678`, `password`, `abc12345`, `Abc12345` y una parecida al usuario. Aceptada: `Xk9#mQ2!` | Correcta para la app |
| Contraseñas de demo frente a esa política | `admin123` → **rechazada ("too common")**; `vendedor123` y `cliente123` → aceptadas. `poblar_bd` usa `set_password`, que no valida | S-05 (superusuario con una contraseña que la propia política considera común) |
| Email duplicado en el registro | Se acepta el email de `cliente1` | S-04 |
| `/admin/` por rol | admin (staff + superuser) → 200; vendedor y cliente → 302 al login del admin | Correcto. El acceso depende de `is_staff`, no del rol. La URL `/admin/` es la predeterminada |
| `X-Frame-Options` | `DENY` | ✔ |
| `X-Content-Type-Options` / `Referrer-Policy` / `COOP` | `nosniff` / `same-origin` / `same-origin` | ✔ |
| `Content-Security-Policy` | **ausente** (Django 6.x incluye `django.middleware.csp`, pero no está activado) | S-02 |
| `Strict-Transport-Security` | ausente (W004) | S-03 (solo para producción con HTTPS) |
| Chart.js desde CDN | `<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/...">` **sin `integrity`** | S-02 |

### 9.2 Nuevos hallazgos de seguridad

| ID | Sev. | Archivo:línea | Hallazgo | Corrección propuesta | Test |
|----|------|---------------|----------|----------------------|------|
| **S-01** | Media | [core/views.py:31-48](core/views.py#L31-L48), `/admin/login/` | Sin límite de intentos ni bloqueo: se pueden probar contraseñas sin restricción | `django-axes` (`AXES_FAILURE_LIMIT=5`, `AXES_COOLOFF_TIME=15 min`) en `/login/` y `/admin/login/` (decidido el 2026-11-30; PR-5) | ❌ |
| **S-02** | Baja | [reportes.html:95](core/templates/core/reportes.html#L95), [settings.py:43-51](mysite/settings.py#L43-L51) | Sin CSP y script de terceros sin SRI: si el CDN queda comprometido, se ejecuta su código en la página de reportes (que solo ve el admin) | Activar `ContentSecurityPolicyMiddleware` con `script-src 'self' cdn.jsdelivr.net` y nonces para los `<script>` en línea; añadir `integrity` + `crossorigin`, o servir Chart.js desde `static/` | ❌ |
| **S-03** | Baja | [mysite/settings.py](mysite/settings.py) | Cookies sin `Secure`, sesión de 14 días, sin HSTS ni redirección a SSL (W004/W008/W012/W016) | En producción (`DEBUG=False` desde el entorno): `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`; reducir `SESSION_COOKIE_AGE` (por ejemplo, 8 h) | ❌ |
| **S-04** | Baja | [core/forms.py:29-58](core/forms.py#L29-L58) | El registro admite emails duplicados (permite suplantar el contacto y complica una futura recuperación de contraseña) | `clean_email()` con `User.objects.filter(email__iexact=...)` (decidido el 2026-11-30; PR-8) | ❌ |
| **S-05** | Baja | [poblar_bd.py:121](core/management/commands/poblar_bd.py#L121) | El superusuario de demo usa `admin123`, que el propio `CommonPasswordValidator` rechaza. Se combina con S-01 | Contraseñas de demo que cumplan `AUTH_PASSWORD_VALIDATORS` y aviso en README/DOCUMENTACION (decidido el 2026-11-30; PR-4) | ❌ |

### 9.3 `bandit -r core mysite -x core/tests.py` (bandit 1.9.4, venv aislado)

18 avisos, todos de severidad **Low** (0 Medium, 0 High):

| Regla | Nº | Ubicación | Valoración |
|-------|----|-----------|------------|
| B105 `hardcoded_password_string` | 7 | `mysite/settings.py:23` (SECRET_KEY); `poblar_bd.py:121,131,140,149,158,167` | Verdadero positivo en settings (A-04). En `poblar_bd` son credenciales de demo (B-07/S-05) |
| B106 `hardcoded_password_funcarg` | 1 | `core/database.py:36` (`password='admin'`) | Verdadero positivo en código muerto (B-05) |
| B311 `random` | 10 | `poblar_bd.py:482-553` | Falso positivo: genera datos de prueba, no secretos |

### 9.4 Clasificación OWASP Top 10 2021

| Categoría OWASP 2021 | Hallazgos |
|----------------------|-----------|
| **A01 Broken Access Control** | A-03 (comprar sin el rol), M-01 (control de acceso disperso), M-07 (usuarios sin rol), M-11 (logout por GET = CSRF) |
| **A02 Cryptographic Failures** | A-04 (`SECRET_KEY` en el código y en el historial de git), S-03 (cookies sin `Secure`, sin HSTS) |
| **A03 Injection** | B-02 (`\|safe` dentro de `JSON.parse`; XSS potencial, hoy no explotable) |
| **A04 Insecure Design** | C-02 (sin validación de stock ni transacción), A-02 (identificador con colisiones), A-05 (ciclo de vida de la venta), M-08 (precios sin validar), M-09 (subida de ficheros sin límite) |
| **A05 Security Misconfiguration** | **C-01** (ruta comodín que expone el proyecto), A-04 (`DEBUG=True`, `ALLOWED_HOSTS`), S-02 (sin CSP), S-03 |
| **A06 Vulnerable and Outdated Components** | M-10 (dependencias sin fijar). `pip-audit`: sin CVE conocidas a día de hoy |
| **A07 Identification and Authentication Failures** | S-01 (sin límite de intentos), S-04 (email no único), S-05 / B-07 / B-05 (credenciales por defecto) |
| **A08 Software and Data Integrity Failures** | S-02 (script de CDN sin SRI) |
| **A09 Security Logging and Monitoring Failures** | No hay `LOGGING` configurado ni registro de logins fallidos o denegaciones. `django-axes` (S-01) lo cubre en parte. *Sin hallazgo propio: es una observación* |
| **A10 SSRF** | No aplica (la app no hace peticiones salientes) |

**Recuento actualizado:** 2 críticas · 6 altas · 12 medias · 17 bajas (**37 hallazgos**).
