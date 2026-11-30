"""
Tests de regresión de la auditoría 2026-11 (AUDITORIA.md).

Cada clase cubre un hallazgo concreto (su ID aparece en el nombre o en el docstring).
"""

import importlib
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import clear_url_caches
from django.utils import timezone

import mysite.urls


class _UrlsConDebugMixin:
    """
    mysite/urls.py solo añade las rutas de media cuando DEBUG=True, y lo
    decide al importarse. Los tests corren con DEBUG=False, así que hay que
    recargar el módulo con DEBUG=True y restaurarlo después.
    """

    def _get_con_debug(self, path, media_root=None):
        overrides = {'DEBUG': True}
        if media_root is not None:
            overrides['MEDIA_ROOT'] = media_root
        try:
            with self.settings(**overrides):
                importlib.reload(mysite.urls)
                clear_url_caches()
                return self.client.get(path)
        finally:
            importlib.reload(mysite.urls)
            clear_url_caches()


class TestB13HasherRapidoEnTests(SimpleTestCase):
    """B-13: la suite debe usar un hasher rápido para no tardar ~100 s."""

    def test_hasher_rapido_activo_durante_los_tests(self):
        self.assertEqual(
            settings.PASSWORD_HASHERS[0],
            'django.contrib.auth.hashers.MD5PasswordHasher',
        )


class TestC01MediaNoExponeElProyecto(_UrlsConDebugMixin, SimpleTestCase):
    """C-01: sin MEDIA_URL/MEDIA_ROOT, static() servía todo el directorio."""

    def test_media_configurado(self):
        self.assertEqual(settings.MEDIA_URL, '/media/')
        self.assertEqual(Path(settings.MEDIA_ROOT), settings.BASE_DIR / 'media')

    def test_imagenes_se_guardan_en_media(self):
        from core.models import Producto
        storage = Producto._meta.get_field('imagen').storage
        self.assertEqual(Path(storage.location), settings.BASE_DIR / 'media')

    def test_no_sirve_ficheros_del_proyecto_con_debug(self):
        for path in ('/mysite/settings.py', '/manage.py', '/.git/config', '/db.sqlite3'):
            with self.subTest(path=path):
                self.assertEqual(self._get_con_debug(path).status_code, 404)

    def test_sirve_ficheros_subidos_bajo_media_con_debug(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'prueba.txt').write_text('ok')
            response = self._get_con_debug('/media/prueba.txt', media_root=tmp)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b''.join(response.streaming_content), b'ok')


class _SettingsDesdeEntornoMixin:
    """
    Ejecuta mysite/settings.py como un módulo aparte con un entorno y un
    sys.argv controlados. No afecta a django.conf.settings (ya cargado).
    El .env real nunca se lee: se parchea dotenv.load_dotenv.
    """

    SETTINGS_PATH = Path(__file__).resolve().parent.parent / 'mysite' / 'settings.py'

    def cargar_settings(self, env, argv=('manage.py', 'runserver')):
        import importlib.util
        import sys
        from unittest import mock

        spec = importlib.util.spec_from_file_location('settings_bajo_prueba', self.SETTINGS_PATH)
        modulo = importlib.util.module_from_spec(spec)
        with mock.patch.dict('os.environ', env, clear=True), \
                mock.patch.object(sys, 'argv', list(argv)), \
                mock.patch('dotenv.load_dotenv', return_value=False):
            spec.loader.exec_module(modulo)
        return modulo


CLAVE_DE_PRUEBA = 'k' * 60


class TestA04ConfiguracionDesdeEntorno(_SettingsDesdeEntornoMixin, SimpleTestCase):
    """A-04: SECRET_KEY, DEBUG y ALLOWED_HOSTS no deben estar en el código."""

    def test_la_clave_antigua_no_esta_en_el_codigo(self):
        self.assertNotIn('django-insecure-y+&qd3fn84', self.SETTINGS_PATH.read_text(encoding='utf-8'))

    def test_secret_key_se_lee_del_entorno(self):
        s = self.cargar_settings({'DJANGO_SECRET_KEY': CLAVE_DE_PRUEBA})
        self.assertEqual(s.SECRET_KEY, CLAVE_DE_PRUEBA)

    def test_sin_secret_key_fuera_de_tests_no_arranca(self):
        from django.core.exceptions import ImproperlyConfigured
        with self.assertRaises(ImproperlyConfigured):
            self.cargar_settings({})

    def test_debug_desactivado_por_defecto(self):
        s = self.cargar_settings({'DJANGO_SECRET_KEY': CLAVE_DE_PRUEBA})
        self.assertFalse(s.DEBUG)

    def test_debug_se_activa_desde_el_entorno(self):
        s = self.cargar_settings({'DJANGO_SECRET_KEY': CLAVE_DE_PRUEBA, 'DJANGO_DEBUG': 'True'})
        self.assertTrue(s.DEBUG)

    def test_allowed_hosts_desde_el_entorno(self):
        s = self.cargar_settings({
            'DJANGO_SECRET_KEY': CLAVE_DE_PRUEBA,
            'DJANGO_ALLOWED_HOSTS': 'ejemplo.com, www.ejemplo.com',
        })
        self.assertEqual(s.ALLOWED_HOSTS, ['ejemplo.com', 'www.ejemplo.com'])

    def test_allowed_hosts_por_defecto_solo_local(self):
        s = self.cargar_settings({'DJANGO_SECRET_KEY': CLAVE_DE_PRUEBA})
        self.assertEqual(s.ALLOWED_HOSTS, ['localhost', '127.0.0.1'])

    def test_los_tests_arrancan_sin_env(self):
        s = self.cargar_settings({}, argv=('manage.py', 'test'))
        self.assertTrue(s.SECRET_KEY)


class TestS03CookiesYHttpsEnProduccion(_SettingsDesdeEntornoMixin, SimpleTestCase):
    """S-03: en producción (DEBUG=False) cookies seguras, HTTPS y HSTS; sesión corta."""

    def produccion(self, **extra):
        return self.cargar_settings({'DJANGO_SECRET_KEY': CLAVE_DE_PRUEBA, **extra})

    def test_cookies_seguras_en_produccion(self):
        s = self.produccion()
        self.assertTrue(s.SESSION_COOKIE_SECURE)
        self.assertTrue(s.CSRF_COOKIE_SECURE)

    def test_https_y_hsts_en_produccion(self):
        s = self.produccion()
        self.assertTrue(s.SECURE_SSL_REDIRECT)
        self.assertGreater(s.SECURE_HSTS_SECONDS, 0)

    def test_en_desarrollo_no_se_fuerza_https(self):
        s = self.produccion(DJANGO_DEBUG='True')
        self.assertFalse(s.SESSION_COOKIE_SECURE)
        self.assertFalse(s.SECURE_SSL_REDIRECT)
        self.assertEqual(s.SECURE_HSTS_SECONDS, 0)

    def test_https_desactivable_explicitamente(self):
        s = self.produccion(DJANGO_HTTPS='False')
        self.assertFalse(s.SECURE_SSL_REDIRECT)
        self.assertFalse(s.CSRF_COOKIE_SECURE)

    def test_sesion_caduca_en_8_horas(self):
        s = self.produccion()
        self.assertEqual(s.SESSION_COOKIE_AGE, 8 * 60 * 60)


# ===========================================================================
# PR-2 — Compra robusta
# ===========================================================================

from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from core.models import Producto, Venta
from core.tests import crear_producto, crear_proveedor, crear_usuario


class _CompraMixin:
    PASSWORD = 'cliente1234Test'

    def setUp(self):
        self.proveedor = crear_proveedor()
        self.producto = crear_producto(self.proveedor, stock_actual=5)
        self.cliente = crear_usuario('comprador', 'cliente', self.PASSWORD)

    def comprar(self, cantidad, producto=None, usuario='comprador'):
        self.client.login(username=usuario, password=self.PASSWORD)
        producto = producto or self.producto
        return self.client.post(reverse('crear_venta'), {'producto': producto.pk, 'cantidad': cantidad})

    def stock(self):
        return Producto.objects.get(pk=self.producto.pk).stock_actual


class TestC02CompraValidaStock(_CompraMixin, TestCase):
    """C-02: sin validar stock, la compra daba 500 y dejaba una venta huérfana."""

    def test_stock_insuficiente_es_error_de_formulario(self):
        response = self.comprar(6)
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context['form'], 'cantidad',
                             'Stock insuficiente: solo quedan 5 unidades.')
        self.assertEqual(Venta.objects.count(), 0)
        self.assertEqual(self.stock(), 5)

    def test_compra_valida_descuenta_stock(self):
        response = self.comprar(2)
        self.assertRedirects(response, reverse('lista_ventas'))
        self.assertEqual(self.stock(), 3)
        venta = Venta.objects.get()
        self.assertEqual((venta.cliente, venta.cantidad, venta.estado), (self.cliente, 2, 'pendiente'))
        self.assertEqual(venta.precio_unitario, self.producto.precio_venta)

    def test_se_puede_comprar_todo_el_stock(self):
        self.assertRedirects(self.comprar(5), reverse('lista_ventas'))
        self.assertEqual(self.stock(), 0)

    def test_producto_inactivo_es_error_de_formulario(self):
        Producto.objects.filter(pk=self.producto.pk).update(activo=False)
        response = self.comprar(1)
        self.assertEqual(response.status_code, 200)
        self.assertIn('producto', response.context['form'].errors)
        self.assertEqual(Venta.objects.count(), 0)

    def test_stock_agotado_entre_validacion_y_guardado(self):
        """Carrera: el formulario validó con stock suficiente, pero otro
        cliente compró antes de guardar. No debe quedar venta ni 500."""
        with mock.patch('core.forms.VentaClienteForm.clean', lambda form: form.cleaned_data):
            response = self.comprar(6)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors)
        self.assertEqual(Venta.objects.count(), 0)
        self.assertEqual(self.stock(), 5)


class TestA02NumeroVentaUnico(_CompraMixin, TestCase):
    """A-02: numero_venta tenía resolución de 1 s y chocaba con UNIQUE."""

    def test_dos_compras_en_el_mismo_segundo(self):
        import datetime
        from django.utils import timezone
        instante = timezone.make_aware(datetime.datetime(2026, 11, 30, 12, 0, 0))
        with mock.patch('django.utils.timezone.now', return_value=instante):
            self.assertRedirects(self.comprar(1), reverse('lista_ventas'))
            self.assertRedirects(self.comprar(1), reverse('lista_ventas'))
        numeros = list(Venta.objects.values_list('numero_venta', flat=True))
        self.assertEqual(len(set(numeros)), 2)
        self.assertEqual(self.stock(), 3)

    def test_formato_y_longitud(self):
        numero = Venta.generar_numero_venta()
        self.assertRegex(numero, r'^VEN-\d{8}-\d{6}-[0-9A-F]{6}$')
        self.assertLessEqual(len(numero), Venta._meta.get_field('numero_venta').max_length)


class TestA03SoloClientesCompran(_CompraMixin, TestCase):
    """A-03: crear_venta no comprobaba el rol; admin y vendedor podían comprar."""

    def setUp(self):
        super().setUp()
        crear_usuario('compra_admin', 'admin', self.PASSWORD)
        crear_usuario('compra_vendedor', 'vendedor', self.PASSWORD)
        sin_rol = User.objects.create_user('compra_sin_rol', password=self.PASSWORD)
        UserRole.objects.filter(user=sin_rol).delete()  # la señal de M-07 se lo habría creado

    def test_cliente_ve_el_formulario(self):
        self.client.login(username='comprador', password=self.PASSWORD)
        self.assertEqual(self.client.get(reverse('crear_venta')).status_code, 200)

    def test_otros_roles_no_pueden_comprar(self):
        for usuario in ('compra_admin', 'compra_vendedor', 'compra_sin_rol'):
            with self.subTest(usuario=usuario):
                self.client.login(username=usuario, password=self.PASSWORD)
                self.assertRedirects(self.client.get(reverse('crear_venta')), reverse('dashboard'),
                                     fetch_redirect_response=False)
                self.assertRedirects(self.comprar(1, usuario=usuario), reverse('dashboard'),
                                     fetch_redirect_response=False)
                self.assertEqual(Venta.objects.count(), 0)
                self.assertEqual(self.stock(), 5)

    def test_anonimo_va_al_login(self):
        response = self.client.get(reverse('crear_venta'))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse('login')))


# ===========================================================================
# PR-3 — Detalle de venta
# ===========================================================================

from decimal import Decimal

from django.utils.formats import number_format


class TestA01DetalleVenta(TestCase):
    """A-01: detalle.html usaba el filtro inexistente |sub → 500 siempre."""

    PASSWORD = 'detalle1234Test'

    def setUp(self):
        proveedor = crear_proveedor()  # IVA 21 %
        producto = crear_producto(proveedor)
        self.duenio = crear_usuario('duenio', 'cliente', self.PASSWORD)
        crear_usuario('otro_cliente', 'cliente', self.PASSWORD)
        crear_usuario('det_admin', 'admin', self.PASSWORD)
        crear_usuario('det_vendedor', 'vendedor', self.PASSWORD)
        self.venta = Venta.objects.create(
            numero_venta='VEN-DET-001', cliente=self.duenio, producto=producto,
            cantidad=2, precio_unitario=Decimal('80.00'),
        )
        self.url = reverse('detalle_venta', args=[self.venta.pk])

    def ver(self, usuario):
        self.client.login(username=usuario, password=self.PASSWORD)
        return self.client.get(self.url)

    def test_importe_iva(self):
        self.assertEqual(self.venta.importe_iva(), Decimal('33.60'))
        self.assertEqual(self.venta.total_neto() + self.venta.importe_iva(), self.venta.total_con_iva())

    def test_duenio_ve_su_venta_con_totales(self):
        response = self.ver('duenio')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'VEN-DET-001')
        self.assertContains(response, number_format(Decimal('33.60'), 2))   # IVA
        self.assertContains(response, number_format(Decimal('193.60'), 2))  # total

    def test_otro_cliente_recibe_404(self):
        self.assertEqual(self.ver('otro_cliente').status_code, 404)

    def test_admin_y_vendedor_ven_cualquier_venta(self):
        for usuario in ('det_admin', 'det_vendedor'):
            with self.subTest(usuario=usuario):
                self.assertEqual(self.ver(usuario).status_code, 200)

    def test_venta_de_cliente_borrado(self):
        """cliente es SET_NULL: el detalle no debe romperse."""
        self.duenio.delete()
        self.assertEqual(self.ver('det_admin').status_code, 200)

    def test_lista_enlaza_al_detalle(self):
        self.client.login(username='duenio', password=self.PASSWORD)
        self.assertContains(self.client.get(reverse('lista_ventas')), f'href="{self.url}"')


# ===========================================================================
# PR-4 — Datos de demo (poblar_bd)
# ===========================================================================

import io

from django.core.management import call_command

from core.models import UserRole


def poblar(*args):
    call_command('poblar_bd', *args, stdout=io.StringIO())


class TestA06PoblarBdConservaRoles(TestCase):
    """A-06: tras `poblar_bd --limpiar` el superusuario admin se quedaba sin rol."""

    def rol(self, username):
        return UserRole.objects.get(user__username=username).role

    def test_limpiar_conserva_el_rol_del_admin(self):
        poblar()
        poblar()
        poblar('--limpiar')
        self.assertEqual(self.rol('admin'), 'admin')
        self.assertEqual(self.rol('vendedor1'), 'vendedor')
        self.assertEqual(self.rol('cliente1'), 'cliente')

    def test_usuario_demo_existente_sin_rol_lo_recupera(self):
        poblar()
        UserRole.objects.filter(user__username='admin').delete()
        poblar()
        self.assertEqual(self.rol('admin'), 'admin')

    def test_es_idempotente(self):
        poblar()
        conteo = (User.objects.count(), Producto.objects.count(), UserRole.objects.count())
        poblar()
        self.assertEqual((User.objects.count(), Producto.objects.count(), UserRole.objects.count()), conteo)


class TestB12VentanaDeDatosSembrados(TestCase):
    """B-12: se sembraban los 12 meses ANTERIORES y la gráfica muestra los
    últimos 12 INCLUYENDO el actual: un mes quedaba fuera y el actual vacío."""

    @staticmethod
    def ultimos_meses(n):
        import datetime
        hoy = datetime.date.today()
        meses = []
        for i in range(n - 1, -1, -1):
            mes, anio = hoy.month - i, hoy.year
            while mes <= 0:
                mes, anio = mes + 12, anio - 1
            meses.append((anio, mes))
        return meses

    def setUp(self):
        poblar()

    def test_ventas_cubren_los_12_meses_de_la_grafica(self):
        # Mes en hora local (B-11): la BD devuelve UTC y el día 1 a las 00:00 en
        # Madrid es el día anterior en UTC.
        meses = {(f.year, f.month) for f in map(timezone.localtime, Venta.objects.values_list('fecha_venta', flat=True))}
        self.assertEqual(meses, set(self.ultimos_meses(12)))

    def test_compras_dentro_de_la_ventana_e_incluyen_el_mes_actual(self):
        from core.models import CompraProveedor
        # Mes en hora local (B-11): la BD devuelve UTC y el día 1 a las 00:00 en
        # Madrid es el día anterior en UTC.
        meses = {(f.year, f.month) for f in map(timezone.localtime, CompraProveedor.objects.values_list('fecha_compra', flat=True))}
        self.assertEqual(meses, set(self.ultimos_meses(6)))

    def test_dia_1_a_medianoche_cuenta_en_su_mes(self):
        """Con todas las fechas sembradas en el día 1 a las 00:00 (hora de Madrid)
        la ventana sigue cuadrando; antes de B-11 el test lo veía en el mes anterior."""
        Venta.objects.all().delete()
        CompraProveedor.objects.all().delete()
        with mock.patch('core.management.commands.poblar_bd.random.randint', side_effect=lambda a, b: a):
            poblar()
        meses = {(f.year, f.month) for f in map(timezone.localtime, Venta.objects.values_list('fecha_venta', flat=True))}
        self.assertEqual(meses, set(self.ultimos_meses(12)))

    def test_sin_fechas_futuras(self):
        from django.utils import timezone
        from core.models import CompraProveedor
        ahora = timezone.now()
        self.assertFalse(Venta.objects.filter(fecha_venta__gt=ahora).exists())
        self.assertFalse(CompraProveedor.objects.filter(fecha_compra__gt=ahora).exists())

    def test_la_grafica_no_tiene_meses_vacios(self):
        self.client.force_login(User.objects.get(username='admin'))
        response = self.client.get(reverse('reportes'))
        ventas = datos_grafica_html(response.content.decode())['ventas']
        self.assertEqual(len(ventas), 12)
        self.assertTrue(all(v > 0 for v in ventas), ventas)


class TestS05ContrasenasDemoCumplenPolitica(TestCase):
    """S-05: admin123 y compañía no pasaban AUTH_PASSWORD_VALIDATORS."""

    ANTIGUAS = ('admin123', 'vendedor123', 'cliente123')
    DEMO = ('admin', 'vendedor1', 'vendedor2', 'cliente1', 'cliente2', 'cliente3')

    def test_contrasenas_demo_validas_y_utilizables(self):
        from django.contrib.auth.password_validation import validate_password
        from core.management.commands.poblar_bd import CONTRASENAS_DEMO
        poblar()
        for username in self.DEMO:
            with self.subTest(username=username):
                user = User.objects.get(username=username)
                password = CONTRASENAS_DEMO[user.role.role]
                validate_password(password, user)  # lanza ValidationError si no cumple
                self.assertTrue(self.client.login(username=username, password=password))

    def test_admin_existente_deja_de_aceptar_admin123(self):
        User.objects.create_superuser('admin', 'admin@ejemplo.com', 'admin123')
        poblar()
        self.assertFalse(self.client.login(username='admin', password='admin123'))

    def test_contrasenas_antiguas_no_aparecen_en_codigo_ni_docs(self):
        raiz = settings.BASE_DIR
        for fichero in ('core/management/commands/poblar_bd.py', 'README.md', 'DOCUMENTACION.md'):
            texto = (raiz / fichero).read_text(encoding='utf-8')
            for antigua in self.ANTIGUAS:
                with self.subTest(fichero=fichero, antigua=antigua):
                    self.assertFalse(antigua in texto, f"{antigua} sigue en {fichero}")


# ===========================================================================
# PR-5 — Control de acceso y autenticación
# ===========================================================================

from django.contrib.auth.models import AnonymousUser
from django.contrib.messages import get_messages
from django.contrib.messages.storage.fallback import FallbackStorage
from django.http import HttpResponse
from django.test import RequestFactory

from core.auth import MENSAJE_SIN_PERMISO, requiere_rol


class TestM01DecoradorRequiereRol(TestCase):
    """M-01: requiere_rol existía pero ninguna vista lo usaba (auth.py al 0 %)."""

    def setUp(self):
        self.factory = RequestFactory()

        @requiere_rol('admin', 'vendedor')
        def vista(request):
            return HttpResponse('ok')
        self.vista = vista

    def peticion(self, user):
        request = self.factory.get('/x/')
        request.user = user
        request.session = {}
        request._messages = FallbackStorage(request)
        return request

    def test_rol_permitido(self):
        for rol in ('admin', 'vendedor'):
            with self.subTest(rol=rol):
                user = crear_usuario(f'dec_{rol}', rol)
                self.assertEqual(self.vista(self.peticion(user)).content, b'ok')

    def test_rol_no_permitido(self):
        request = self.peticion(crear_usuario('dec_cli', 'cliente'))
        response = self.vista(request)
        self.assertEqual((response.status_code, response.url), (302, reverse('dashboard')))
        self.assertEqual([str(m) for m in get_messages(request)], [MENSAJE_SIN_PERMISO])

    def test_sin_rol(self):
        user = User.objects.create_user('dec_sin_rol')
        UserRole.objects.filter(user=user).delete()
        user = User.objects.get(pk=user.pk)  # sin la relación cacheada
        self.assertEqual(self.vista(self.peticion(user)).status_code, 302)

    def test_anonimo(self):
        self.assertEqual(self.vista(self.peticion(AnonymousUser())).status_code, 302)

    def test_conserva_nombre_de_la_vista(self):
        self.assertEqual(self.vista.__name__, 'vista')


class TestM01MatrizDePermisos(TestCase):
    """
    M-01 / M-07: matriz rol × URL (GET) tras centralizar los permisos.
    200 = acceso; 'dash' = redirige al dashboard con MENSAJE_SIN_PERMISO;
    'login' = pide iniciar sesión. Un usuario sin rol solo ve el dashboard.
    """

    PASSWORD = 'matriz1234Test'
    ROLES = ('admin', 'vendedor', 'cliente', 'sin_rol')

    #                         admin    vendedor  cliente  sin_rol
    ESPERADO = {
        'dashboard':          (200,    200,      200,     200),
        'lista_productos':    (200,    200,      200,     'dash'),
        'detalle_producto':   (200,    200,      200,     'dash'),
        'crear_producto':     (200,    'dash',   'dash',  'dash'),
        'editar_producto':    (200,    'dash',   'dash',  'dash'),
        'lista_proveedores':  (200,    200,      'dash',  'dash'),
        'detalle_proveedor':  (200,    200,      'dash',  'dash'),
        'crear_proveedor':    (200,    'dash',   'dash',  'dash'),
        'lista_ventas':       (200,    200,      200,     'dash'),
        'crear_venta':        ('dash', 'dash',   200,     'dash'),
        'detalle_venta':      (200,    200,      200,     'dash'),
        'reportes':           (200,    'dash',   'dash',  'dash'),
    }

    def setUp(self):
        proveedor = crear_proveedor()
        producto = crear_producto(proveedor)
        for rol in ('admin', 'vendedor', 'cliente'):
            crear_usuario(f'm_{rol}', rol, self.PASSWORD)
        sin_rol = User.objects.create_user('m_sin_rol', password=self.PASSWORD)
        UserRole.objects.filter(user=sin_rol).delete()
        venta = Venta.objects.create(
            numero_venta='VEN-MATRIZ', cliente=User.objects.get(username='m_cliente'),
            producto=producto, cantidad=1, precio_unitario=producto.precio_venta,
        )
        self.args = {
            'detalle_producto': [producto.pk], 'editar_producto': [producto.pk],
            'detalle_proveedor': [proveedor.pk], 'detalle_venta': [venta.pk],
        }

    def url(self, nombre):
        return reverse(nombre, args=self.args.get(nombre, []))

    def test_matriz(self):
        for indice, rol in enumerate(self.ROLES):
            self.client.login(username=f'm_{rol}', password=self.PASSWORD)
            for nombre, esperados in self.ESPERADO.items():
                esperado = esperados[indice]
                with self.subTest(rol=rol, url=nombre):
                    response = self.client.get(self.url(nombre))
                    if esperado == 'dash':
                        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
                        mensajes = [str(m) for m in get_messages(response.wsgi_request)]
                        self.assertIn(MENSAJE_SIN_PERMISO, mensajes)
                    else:
                        self.assertEqual(response.status_code, esperado)
            self.client.logout()

    def test_anonimo_siempre_al_login(self):
        for nombre in self.ESPERADO:
            with self.subTest(url=nombre):
                response = self.client.get(self.url(nombre))
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith(reverse('login')), response.url)


class TestM07RolAutomatico(TestCase):
    """M-07: los usuarios creados fuera del registro (createsuperuser, admin
    de Django, shell) no tenían UserRole y recibían un trato incoherente."""

    def rol(self, username):
        return UserRole.objects.get(user__username=username).role

    def test_usuario_nuevo_es_cliente(self):
        User.objects.create_user('nuevo')
        self.assertEqual(self.rol('nuevo'), 'cliente')

    def test_superusuario_nuevo_es_admin(self):
        User.objects.create_superuser('jefe', 'jefe@ejemplo.com', 'x')
        self.assertEqual(self.rol('jefe'), 'admin')

    def test_createsuperuser(self):
        call_command('createsuperuser', interactive=False, username='jefa',
                     email='jefa@ejemplo.com', stdout=io.StringIO())
        self.assertEqual(self.rol('jefa'), 'admin')

    def test_guardar_un_usuario_existente_no_cambia_su_rol(self):
        user = crear_usuario('vend', 'vendedor')
        user.first_name = 'Otro'
        user.is_superuser = True
        user.save()
        self.assertEqual(self.rol('vend'), 'vendedor')
        self.assertEqual(UserRole.objects.filter(user=user).count(), 1)

    def test_registro_crea_un_unico_rol_cliente(self):
        response = self.client.post(reverse('register'), {
            'username': 'registrado', 'email': 'registrado@ejemplo.com',
            'first_name': 'Reg', 'last_name': 'Istrado',
            'password1': 'Clave-Larga-2026', 'password2': 'Clave-Larga-2026',
        })
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertEqual(self.rol('registrado'), 'cliente')

    def test_migracion_de_datos_asigna_rol_a_usuarios_existentes(self):
        from django.apps import apps as registro
        migracion = importlib.import_module('core.migrations.0003_asignar_roles_a_usuarios_sin_rol')
        User.objects.create_user('antiguo')
        User.objects.create_superuser('antiguo_admin', 'a@ejemplo.com', 'x')
        crear_usuario('antiguo_vend', 'vendedor')
        UserRole.objects.filter(user__username__in=['antiguo', 'antiguo_admin']).delete()

        migracion.asignar_roles(registro, None)

        self.assertEqual(self.rol('antiguo'), 'cliente')
        self.assertEqual(self.rol('antiguo_admin'), 'admin')
        self.assertEqual(self.rol('antiguo_vend'), 'vendedor')  # no se toca

    def test_limpiar_no_quita_el_rol_a_superusuarios_ajenos_a_la_demo(self):
        jefe = User.objects.create_superuser('jefe', 'jefe@ejemplo.com', 'x')
        poblar('--limpiar')
        self.assertTrue(User.objects.filter(pk=jefe.pk).exists())
        self.assertEqual(self.rol('jefe'), 'admin')


class TestB09DashboardPorRol(TestCase):
    """B-09: el vendedor veía el dashboard de un cliente ("Tus Compras Recientes")."""

    PASSWORD = 'dash1234Test'

    def setUp(self):
        self.producto = crear_producto(crear_proveedor())
        self.vendedor = crear_usuario('d_vendedor', 'vendedor', self.PASSWORD)
        self.cliente = crear_usuario('d_cliente', 'cliente', self.PASSWORD)
        self.otro = crear_usuario('d_otro', 'cliente', self.PASSWORD)
        for numero, cliente, estado in (('VEN-D1', self.cliente, 'pendiente'),
                                        ('VEN-D2', self.otro, 'pendiente'),
                                        ('VEN-D3', self.otro, 'completada')):
            Venta.objects.create(numero_venta=numero, cliente=cliente, producto=self.producto,
                                 cantidad=1, precio_unitario=self.producto.precio_venta, estado=estado)

    def dashboard(self, username):
        self.client.login(username=username, password=self.PASSWORD)
        return self.client.get(reverse('dashboard'))

    def test_vendedor_ve_inventario_y_ventas(self):
        response = self.dashboard('d_vendedor')
        self.assertEqual(response.context['user_role'], 'vendedor')
        self.assertEqual(response.context['total_productos'], 1)
        self.assertEqual(response.context['ventas_pendientes'], 2)
        self.assertEqual(len(response.context['ultimas_ventas']), 3)  # de todos los clientes
        self.assertNotContains(response, 'Tus Compras Recientes')
        self.assertContains(response, reverse('lista_proveedores'))
        self.assertNotContains(response, reverse('crear_producto'))

    def test_cliente_sigue_viendo_solo_sus_compras(self):
        response = self.dashboard('d_cliente')
        self.assertContains(response, 'Tus Compras Recientes')
        self.assertEqual([v.numero_venta for v in response.context['ultimas_compras']], ['VEN-D1'])
        self.assertNotContains(response, reverse('lista_proveedores'))

    def test_usuario_sin_rol_ve_aviso_y_ningun_enlace(self):
        UserRole.objects.filter(user=self.cliente).delete()
        response = self.dashboard('d_cliente')
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['user_role'])
        self.assertContains(response, 'Tu cuenta no tiene un rol asignado')
        self.assertNotContains(response, 'Tus Compras Recientes')
        for nombre in ('lista_productos', 'lista_ventas', 'lista_proveedores'):
            self.assertNotContains(response, reverse(nombre))


import contextlib
import datetime as _dt


@override_settings(AXES_ENABLED=True)
class TestS01BloqueoPorIntentosFallidos(TestCase):
    """
    S-01: sin límite de intentos se podían probar contraseñas sin fin.
    django-axes: 5 fallos (mismo usuario + misma IP) → bloqueo de 15 min.
    En el resto de la suite axes está desactivado (AXES_ENABLED=False en
    tests) y cada test parte de cero (los intentos viven en la BD del test).
    """

    PASSWORD = 'Correcta-Larga-2026'

    def setUp(self):
        crear_usuario('victima', 'cliente', self.PASSWORD)
        crear_usuario('vecino', 'cliente', self.PASSWORD)
        User.objects.create_superuser('jefe', 'jefe@ejemplo.com', self.PASSWORD)

    def intentar(self, username, password, url='login'):
        return self.client.post(reverse(url), {'username': username, 'password': password})

    def fallar(self, veces, username='victima', url='login'):
        for _ in range(veces):
            self.intentar(username, 'incorrecta', url)

    def autenticado(self):
        return '_auth_user_id' in self.client.session

    @contextlib.contextmanager
    def dentro_de(self, minutos):
        from django.utils import timezone
        futuro = timezone.now() + _dt.timedelta(minutes=minutos)
        with mock.patch('django.utils.timezone.now', return_value=futuro), \
                mock.patch('axes.attempts.now', return_value=futuro), \
                mock.patch('axes.handlers.proxy.now', return_value=futuro):
            yield

    def test_cuatro_fallos_no_bloquean(self):
        self.fallar(4)
        response = self.intentar('victima', self.PASSWORD)
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def test_cinco_fallos_bloquean_aunque_la_contrasena_sea_correcta(self):
        self.fallar(5)
        response = self.intentar('victima', self.PASSWORD)
        self.assertEqual(response.status_code, 429)
        self.assertContains(response, 'Demasiados intentos fallidos', status_code=429)
        self.assertFalse(self.autenticado())

    def test_el_bloqueo_es_por_usuario_e_ip(self):
        self.fallar(5)
        response = self.intentar('vecino', self.PASSWORD)
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def test_sigue_bloqueado_a_los_14_minutos(self):
        self.fallar(5)
        with self.dentro_de(14):
            self.assertEqual(self.intentar('victima', self.PASSWORD).status_code, 429)

    def test_se_desbloquea_pasados_15_minutos(self):
        self.fallar(5)
        with self.dentro_de(16):
            response = self.intentar('victima', self.PASSWORD)
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertTrue(self.autenticado())

    def test_un_acierto_reinicia_el_contador(self):
        self.fallar(4)
        self.intentar('victima', self.PASSWORD)
        self.client.logout()
        self.fallar(4)
        response = self.intentar('victima', self.PASSWORD)
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def test_admin_login_tambien_se_bloquea(self):
        self.fallar(5, username='jefe', url='admin:login')
        response = self.intentar('jefe', self.PASSWORD, url='admin:login')
        self.assertEqual(response.status_code, 429)
        self.assertFalse(self.autenticado())

    def test_axes_reset_desbloquea(self):
        self.fallar(5)
        call_command('axes_reset', stdout=io.StringIO())
        response = self.intentar('victima', self.PASSWORD)
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)


class TestS01ConfiguracionAxes(_SettingsDesdeEntornoMixin, SimpleTestCase):
    """S-01: axes activo fuera de los tests con 5 intentos y 15 minutos."""

    def test_activo_fuera_de_los_tests(self):
        s = self.cargar_settings({'DJANGO_SECRET_KEY': CLAVE_DE_PRUEBA})
        self.assertTrue(s.AXES_ENABLED)
        self.assertEqual(s.AXES_FAILURE_LIMIT, 5)
        self.assertEqual(s.AXES_COOLOFF_TIME, _dt.timedelta(minutes=15))
        self.assertIn('axes', s.INSTALLED_APPS)
        self.assertEqual(s.MIDDLEWARE[-1], 'axes.middleware.AxesMiddleware')
        self.assertEqual(s.AUTHENTICATION_BACKENDS[0], 'axes.backends.AxesStandaloneBackend')

    def test_desactivado_en_los_tests(self):
        s = self.cargar_settings({}, argv=('manage.py', 'test'))
        self.assertFalse(s.AXES_ENABLED)

    def test_version_fijada_en_requirements(self):
        requisitos = (settings.BASE_DIR / 'requirements.txt').read_text(encoding='utf-8').split()
        self.assertTrue(any(r.lower().startswith('django-axes==') for r in requisitos), requisitos)


class TestB08MensajesVisiblesEnPantalla(TestCase):
    """
    B-08 (fallo de la prueba manual de PR-5): un cliente que abre /proveedores/
    vuelve al dashboard SIN ningún aviso, porque ni base.html ni dashboard.html
    pintan los mensajes. El mensaje se queda en cola y aparece después, fuera
    de contexto, en la siguiente página que sí los pinta (/ventas/), junto al
    "Bienvenido" del login que tampoco se vio.

    La matriz de M-01 no lo detectaba porque comprobaba el almacén de mensajes
    (get_messages), no el HTML que ve el usuario. Estos tests miran el HTML.
    """

    PASSWORD = 'Raton-Verde-2026'
    AVISO_HTML = f'>{MENSAJE_SIN_PERMISO}<'

    def setUp(self):
        self.producto = crear_producto(crear_proveedor())
        crear_usuario('cliente1', 'cliente', self.PASSWORD)

    def entrar(self):
        return self.client.post(reverse('login'), {'username': 'cliente1', 'password': self.PASSWORD}, follow=True)

    def test_el_bienvenido_se_ve_en_el_dashboard(self):
        response = self.entrar()
        self.assertEqual(response.redirect_chain[-1][0], reverse('dashboard'))
        self.assertContains(response, 'Bienvenido cliente1', count=1)

    def test_cliente_abre_proveedores_y_ve_el_aviso_en_el_dashboard(self):
        self.entrar()
        response = self.client.get('/proveedores/', follow=True)
        self.assertEqual(response.redirect_chain, [(reverse('dashboard'), 302)])
        self.assertContains(response, self.AVISO_HTML, count=1, html=False)

    def test_el_aviso_no_reaparece_despues_fuera_de_contexto(self):
        self.entrar()
        self.client.get('/proveedores/', follow=True)
        response = self.client.get(reverse('lista_ventas'))
        self.assertNotContains(response, MENSAJE_SIN_PERMISO)
        self.assertNotContains(response, 'Bienvenido cliente1')

    def test_los_mensajes_no_salen_duplicados(self):
        """Las plantillas que ya pintaban mensajes no deben repetirlos."""
        self.entrar()
        response = self.client.post(reverse('crear_venta'),
                                    {'producto': self.producto.pk, 'cantidad': 1}, follow=True)
        self.assertEqual(response.redirect_chain[-1][0], reverse('lista_ventas'))
        self.assertContains(response, 'Compra realizada', count=1)

    def test_el_login_pinta_el_error_una_sola_vez(self):
        response = self.client.post(reverse('login'), {'username': 'cliente1', 'password': 'mal'})
        self.assertContains(response, 'Usuario o contraseña incorrectos', count=1)


class TestM10DependenciasFijadas(SimpleTestCase):
    """M-10 (parcial): requirements.txt con versiones exactas = las del .venv."""

    ESPERADAS = {
        'django': '6.1.3',
        'pillow': '13.0.0',
        'python-dotenv': '1.2.4',
        'django-axes': '9.1.0',
    }

    def requisitos(self):
        lineas = (settings.BASE_DIR / 'requirements.txt').read_text(encoding='utf-8').splitlines()
        return [l.strip() for l in lineas if l.strip() and not l.strip().startswith('#')]

    def test_todas_las_dependencias_con_version_exacta(self):
        for linea in self.requisitos():
            with self.subTest(linea=linea):
                self.assertRegex(linea, r'^[A-Za-z0-9_.\-]+==\d+(\.\d+)*$')

    def test_versiones_esperadas(self):
        fijadas = dict(l.lower().split('==') for l in self.requisitos())
        self.assertEqual(fijadas, self.ESPERADAS)

    def test_coinciden_con_las_instaladas(self):
        from importlib.metadata import version
        for paquete, esperada in self.ESPERADAS.items():
            with self.subTest(paquete=paquete):
                self.assertEqual(version(paquete), esperada)


# ===========================================================================
# PR-6 — Cálculos de negocio
# ===========================================================================

from core.models import CompraProveedor, Proveedor


class TestM02FacturacionTotal(TestCase):
    """M-02: facturacion_total sumaba precio_unitario (5 × 50 € → 50).
    Decisión 2: suma de total_con_iva() de las compras 'recibida'."""

    def setUp(self):
        self.proveedor = crear_proveedor()
        Proveedor.objects.filter(pk=self.proveedor.pk).update(descuento_porcentaje=Decimal('10'))
        self.proveedor.refresh_from_db()
        self.producto = crear_producto(self.proveedor)

    def compra(self, factura, cantidad, precio, estado='recibida'):
        return CompraProveedor.objects.create(
            numero_factura=factura, proveedor=self.proveedor, producto=self.producto,
            cantidad=cantidad, precio_unitario=Decimal(precio), estado=estado)

    def test_una_compra_con_descuento_e_iva(self):
        self.compra('F1', 5, '50.00')  # 250 − 10 % = 225 + 21 % = 272,25
        self.assertEqual(self.proveedor.facturacion_total(), Decimal('272.25'))

    def test_solo_cuentan_las_recibidas_y_se_redondea_al_centimo(self):
        self.compra('F1', 5, '50.00')
        self.compra('F2', 2, '10.10')             # 20,20 → 18,18 → 21,9978
        self.compra('F3', 100, '9.99', 'pendiente')
        self.compra('F4', 100, '9.99', 'cancelada')
        self.assertEqual(self.proveedor.facturacion_total(), Decimal('294.25'))

    def test_coincide_con_la_suma_de_total_con_iva(self):
        compras = [self.compra('F1', 3, '19.99'), self.compra('F2', 7, '3.33')]
        esperado = sum(c.total_con_iva() for c in compras).quantize(Decimal('0.01'))
        self.assertEqual(self.proveedor.facturacion_total(), esperado)

    def test_sin_compras_es_cero(self):
        self.assertEqual(self.proveedor.facturacion_total(), Decimal('0.00'))


class TestM03FichaProveedorMuestraFacturacion(TestCase):
    """M-03: la plantilla usaba facturacion_total pero la vista no la pasaba (se veía " €")."""

    def test_la_ficha_muestra_el_importe(self):
        proveedor = crear_proveedor()  # dto. 5 %, IVA 21 %
        producto = crear_producto(proveedor)
        CompraProveedor.objects.create(numero_factura='F1', proveedor=proveedor, producto=producto,
                                       cantidad=5, precio_unitario=Decimal('50.00'), estado='recibida')
        self.client.force_login(crear_usuario('m03_admin', 'admin'))
        response = self.client.get(reverse('detalle_proveedor', args=[proveedor.pk]))
        self.assertEqual(response.context['facturacion_total'], Decimal('287.38'))
        self.assertContains(response, f'{number_format(Decimal("287.38"), 2)} €')


class TestM04CriterioUnicoDeStockBajo(TestCase):
    """M-04: dashboard, catálogo y reportes usaban `stock <= 10`; las tarjetas,
    el 90 % del mínimo. Ahora todo usa Producto.objects.bajo_stock()."""

    def setUp(self):
        proveedor = crear_proveedor()
        casos = {  # referencia: (stock_actual, stock_minimo, activo)
            'BAJO-30-100': (30, 100, True),   # antes: alerta sí, filtro no
            'OK-8-2': (8, 2, True),           # antes: alerta no, filtro sí
            'BAJO-9-10': (9, 10, True),       # justo en el 90 %
            'OK-10-10': (10, 10, True),
            'INACTIVO-0-10': (0, 10, False),  # los inactivos no cuentan
        }
        for ref, (stock, minimo, activo) in casos.items():
            p = crear_producto(proveedor, referencia=ref, stock_actual=stock, stock_minimo=minimo)
            if not activo:
                Producto.objects.filter(pk=p.pk).update(activo=False)
        self.esperado = {'BAJO-30-100', 'BAJO-9-10'}

    @staticmethod
    def refs(productos):
        return {p.numero_referencia for p in productos}

    def test_queryset_coincide_con_la_alerta_de_las_tarjetas(self):
        self.assertEqual(self.refs(Producto.objects.bajo_stock()), self.esperado)
        for p in Producto.objects.filter(activo=True):
            with self.subTest(ref=p.numero_referencia):
                self.assertEqual(p.numero_referencia in self.esperado, p.alertar_stock_bajo())

    def test_dashboards_cuentan_lo_mismo(self):
        for rol in ('admin', 'vendedor'):
            with self.subTest(rol=rol):
                self.client.force_login(crear_usuario(f'm04_{rol}', rol))
                response = self.client.get(reverse('dashboard'))
                self.assertEqual(response.context['productos_bajo_stock'], 2)

    def test_filtro_del_catalogo(self):
        self.client.force_login(crear_usuario('m04_cli', 'cliente'))
        response = self.client.get(reverse('lista_productos'), {'bajo_stock': 'on'})
        self.assertEqual(self.refs(response.context['productos']), self.esperado)

    def test_tabla_de_reportes(self):
        self.client.force_login(crear_usuario('m04_admin', 'admin'))
        response = self.client.get(reverse('reportes'))
        self.assertEqual(self.refs(response.context['productos_bajo_stock']), self.esperado)


class TestM05DashboardSoloVentasCompletadas(TestCase):
    """M-05: "Total unidades vendidas" sumaba también pendientes y canceladas."""

    def test_solo_cuentan_las_completadas(self):
        producto = crear_producto(crear_proveedor())
        cliente = crear_usuario('m05_cli', 'cliente')
        for numero, cantidad, estado in (('V1', 3, 'completada'), ('V2', 2, 'pendiente'), ('V3', 7, 'cancelada')):
            Venta.objects.create(numero_venta=numero, cliente=cliente, producto=producto,
                                 cantidad=cantidad, precio_unitario=producto.precio_venta, estado=estado)
        self.client.force_login(crear_usuario('m05_admin', 'admin'))
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['ventas_totales'], 3)
        self.assertContains(response, '<h3>3</h3>', html=True)
        self.assertContains(response, 'Unidades Vendidas (completadas)')


class TestM06ReportesPorUnidadesEImporte(TestCase):
    """M-06: "Más vendidos" contaba filas de venta (Count) e "ingresos" era
    Sum('cantidad'); ninguno filtraba por estado."""

    def setUp(self):
        proveedor = crear_proveedor()
        self.a = crear_producto(proveedor, referencia='A')        # hardware, 80 €
        self.b = crear_producto(proveedor, referencia='B')
        Producto.objects.filter(pk=self.b.pk).update(categoria='software', nombre='Producto B')
        self.c = crear_producto(proveedor, referencia='C')        # solo cancelada
        cliente = crear_usuario('m06_cli', 'cliente')
        n = iter(range(100))

        def venta(producto, cantidad, precio, estado='completada', dto='0'):
            Venta.objects.create(numero_venta=f'V{next(n)}', cliente=cliente, producto=producto,
                                 cantidad=cantidad, precio_unitario=Decimal(precio),
                                 descuento_aplicado=Decimal(dto), estado=estado)

        venta(self.a, 1, '80.00')
        venta(self.a, 1, '80.00')
        venta(self.a, 1, '80.00', dto='10')    # 72 €
        venta(self.a, 50, '80.00', 'cancelada')
        venta(self.a, 20, '80.00', 'pendiente')
        venta(self.b, 10, '10.00')            # 1 fila, 10 unidades
        venta(self.c, 99, '1.00', 'cancelada')
        self.client.force_login(crear_usuario('m06_admin', 'admin'))
        self.response = self.client.get(reverse('reportes'))

    def test_mas_vendidos_por_unidades_completadas(self):
        ranking = [(p.numero_referencia, p.vendidas) for p in self.response.context['productos_populares']]
        self.assertEqual(ranking, [('B', 10), ('A', 3)])

    def test_ventas_por_categoria_con_ingresos(self):
        filas = [(f['producto__categoria'], f['total'], Decimal(f['ingresos']).quantize(Decimal('0.01')))
                 for f in self.response.context['ventas_por_categoria']]
        self.assertEqual(filas, [('software', 10, Decimal('100.00')), ('hardware', 3, Decimal('232.00'))])

    def test_la_tabla_muestra_los_ingresos(self):
        self.assertContains(self.response, 'Ingresos (sin IVA)')
        self.assertContains(self.response, f'{number_format(Decimal("232.00"), 2)} €')


class TestB01IvaDelProductoGuardadoEnLaVenta(_CompraMixin, TestCase):
    """B-01 (decisión 3): el IVA de la venta salía del PROVEEDOR y se recalculaba
    siempre. Ahora es Producto.iva (21 por defecto) y se congela en
    Venta.iva_aplicado al crear la venta."""

    def test_iva_por_defecto_del_producto(self):
        self.assertEqual(self.producto.iva, Decimal('21'))

    def test_la_compra_guarda_el_iva_del_producto(self):
        Producto.objects.filter(pk=self.producto.pk).update(iva=Decimal('10'))
        self.comprar(2)                                       # 2 × 80 = 160
        venta = Venta.objects.get()
        self.assertEqual(venta.iva_aplicado, Decimal('10'))
        self.assertEqual(venta.importe_iva(), Decimal('16'))
        self.assertEqual(venta.total_con_iva(), Decimal('176'))

    def test_cambios_posteriores_no_alteran_ventas_ya_hechas(self):
        self.comprar(1)                                       # 80 + 21 % = 96,80
        Producto.objects.filter(pk=self.producto.pk).update(iva=Decimal('4'))
        Proveedor.objects.filter(pk=self.proveedor.pk).update(iva=Decimal('10'))
        venta = Venta.objects.get()
        self.assertEqual(venta.iva_aplicado, Decimal('21'))
        self.assertEqual(venta.total_con_iva(), Decimal('96.8'))

    def test_el_detalle_muestra_el_iva_aplicado(self):
        Producto.objects.filter(pk=self.producto.pk).update(iva=Decimal('10'))
        self.comprar(1)
        Proveedor.objects.filter(pk=self.proveedor.pk).update(iva=Decimal('21'))
        response = self.client.get(reverse('detalle_venta', args=[Venta.objects.get().pk]))
        self.assertContains(response, f'IVA ({number_format(Decimal("10"), 2)} %)')

    def test_formulario_de_producto(self):
        from core.forms import ProductoForm
        datos = {
            'nombre': 'P', 'numero_referencia': 'REF-IVA', 'descripcion': 'd', 'categoria': 'hardware',
            'proveedor': self.proveedor.pk, 'precio_compra': '1', 'precio_venta': '2',
            'stock_actual': '1', 'stock_minimo': '1', 'activo': 'on',
        }
        for iva, valido, guardado in (('10', True, Decimal('10')), ('', True, Decimal('21')),
                                      ('101', False, None), ('-1', False, None)):
            with self.subTest(iva=iva):
                form = ProductoForm(data={**datos, 'iva': iva})
                self.assertEqual(form.is_valid(), valido, form.errors)
                if valido:
                    self.assertEqual(form.cleaned_data['iva'], guardado)


class TestB01MigracionConservaLosTotales(TestCase):
    """B-01: la migración de datos copia en cada venta existente el IVA de su
    proveedor, que era el que usaba total_con_iva(); así el total no cambia
    aunque un proveedor no tuviera el 21 %."""

    def test_ventas_antiguas_conservan_su_total(self):
        from django.apps import apps as registro
        migracion = importlib.import_module('core.migrations.0005_copiar_iva_del_proveedor_a_ventas')
        proveedor = crear_proveedor()
        Proveedor.objects.filter(pk=proveedor.pk).update(iva=Decimal('10'))
        producto = crear_producto(proveedor)
        cliente = crear_usuario('b01_cli', 'cliente')
        venta = Venta.objects.create(numero_venta='V-ANTIGUA', cliente=cliente, producto=producto,
                                     cantidad=3, precio_unitario=Decimal('80'), descuento_aplicado=Decimal('10'))
        # Estado tras añadir la columna con su valor por defecto (21), antes de copiar:
        Venta.objects.filter(pk=venta.pk).update(iva_aplicado=Decimal('21'))
        total_con_la_formula_antigua = Decimal('216') * Decimal('1.10')   # IVA del proveedor (10 %)

        migracion.copiar_iva_del_proveedor(registro, None)

        venta.refresh_from_db()
        self.assertEqual(venta.iva_aplicado, Decimal('10'))
        self.assertEqual(venta.total_con_iva(), total_con_la_formula_antigua)


# ===========================================================================
# PR-7 — Estados de venta (A-05, decisión 1)
# ===========================================================================

import json
import re

from django.test import Client


class _EstadosVentaMixin(_CompraMixin):
    """Venta pendiente de 2 uds comprada por 'comprador' (stock 5 → 3)."""

    def setUp(self):
        super().setUp()
        crear_usuario('est_admin', 'admin', self.PASSWORD)
        crear_usuario('est_vendedor', 'vendedor', self.PASSWORD)
        self.comprar(2)
        self.client.logout()
        self.venta = Venta.objects.get()
        self.detalle = reverse('detalle_venta', args=[self.venta.pk])
        self.accion = reverse('cambiar_estado_venta', args=[self.venta.pk])

    def como(self, usuario):
        self.client.logout()
        self.client.login(username=usuario, password=self.PASSWORD)

    def cambiar(self, estado, usuario='est_vendedor'):
        self.como(usuario)
        return self.client.post(self.accion, {'estado': estado}, follow=True)

    def estado(self):
        return Venta.objects.get(pk=self.venta.pk).estado

    def mensajes_html(self, response):
        bloque = re.search(r'<div class="mensajes-flash".*?</div>\s*</div>', response.content.decode(), re.S)
        return bloque.group(0) if bloque else ''


class TestA05BotonesDeEstado(_EstadosVentaMixin, TestCase):
    """Botones visibles solo para admin/vendedor y solo en ventas pendientes."""

    def formulario(self, estado):
        return re.compile(rf'<form method="post" action="{re.escape(self.accion)}"[^>]*>'
                          rf'<input type="hidden" name="estado" value="{estado}">')

    def assertBotones(self, response, visibles):
        html = re.sub(r'\s+', ' ', response.content.decode())
        html = re.sub(r'<input type="hidden" name="csrfmiddlewaretoken" value="[^"]+">\s*', '', html)
        html = html.replace('> <', '><')
        for estado, texto in (('completada', 'Marcar como completada'), ('cancelada', 'Cancelar venta')):
            with self.subTest(estado=estado):
                self.assertEqual(bool(self.formulario(estado).search(html)), visibles)
                self.assertEqual(texto in html, visibles)

    def test_admin_y_vendedor_ven_los_botones_en_una_pendiente(self):
        for usuario in ('est_admin', 'est_vendedor'):
            with self.subTest(usuario=usuario):
                self.como(usuario)
                response = self.client.get(self.detalle)
                self.assertBotones(response, True)
                # Cada formulario de estado lleva su token CSRF (el menú añade otro para salir)
                formularios = re.findall(rf'<form method="post" action="{self.accion}"[^>]*>(.*?)</form>',
                                         response.content.decode(), re.S)
                self.assertEqual(len(formularios), 2)
                for formulario in formularios:
                    self.assertIn('name="csrfmiddlewaretoken"', formulario)

    def test_el_cliente_no_ve_los_botones(self):
        self.como('comprador')
        self.assertBotones(self.client.get(self.detalle), False)

    def test_sin_botones_si_ya_no_esta_pendiente(self):
        for estado in ('completada', 'cancelada'):
            with self.subTest(estado=estado):
                Venta.objects.filter(pk=self.venta.pk).update(estado=estado)
                self.como('est_admin')
                self.assertBotones(self.client.get(self.detalle), False)


class TestA05CambiarEstado(_EstadosVentaMixin, TestCase):
    """Transiciones pendiente→completada y pendiente→cancelada (decisión 1)."""

    def test_completar(self):
        response = self.cambiar('completada')
        self.assertEqual(response.redirect_chain, [(self.detalle, 302)])
        self.assertEqual(self.estado(), 'completada')
        self.assertEqual(self.stock(), 3)
        self.assertIn('marcada como completada', self.mensajes_html(response))
        self.assertContains(response, '>Completada<')

    def test_cancelar_devuelve_el_stock(self):
        response = self.cambiar('cancelada', usuario='est_admin')
        self.assertEqual(self.estado(), 'cancelada')
        self.assertEqual(self.stock(), 5)
        self.assertIn('cancelada', self.mensajes_html(response))
        self.assertIn('2 unidades devueltas al stock', self.mensajes_html(response))
        self.assertContains(response, '>Cancelada<')

    def test_cancelar_dos_veces_no_devuelve_el_stock_dos_veces(self):
        self.cambiar('cancelada')
        response = self.cambiar('cancelada')
        self.assertEqual(self.stock(), 5)
        self.assertIn('ya no está pendiente', self.mensajes_html(response))

    def test_no_se_puede_cancelar_una_completada(self):
        self.cambiar('completada')
        response = self.cambiar('cancelada')
        self.assertEqual(self.estado(), 'completada')
        self.assertEqual(self.stock(), 3)
        self.assertIn('ya no está pendiente', self.mensajes_html(response))

    def test_estado_no_permitido(self):
        for estado in ('pendiente', 'enviada', ''):
            with self.subTest(estado=estado):
                response = self.cambiar(estado)
                self.assertEqual(self.estado(), 'pendiente')
                self.assertIn('Estado no válido', self.mensajes_html(response))

    def test_get_no_cambia_nada(self):
        self.como('est_admin')
        response = self.client.get(self.accion, {'estado': 'cancelada'})
        self.assertEqual(response.status_code, 405)
        self.assertEqual((self.estado(), self.stock()), ('pendiente', 3))

    def test_cliente_que_fuerza_el_post_recibe_el_aviso_de_permisos(self):
        response = self.cambiar('cancelada', usuario='comprador')
        self.assertEqual(response.redirect_chain, [(reverse('dashboard'), 302)])
        self.assertIn(MENSAJE_SIN_PERMISO, self.mensajes_html(response))
        self.assertEqual((self.estado(), self.stock()), ('pendiente', 3))

    def test_sin_token_csrf_se_rechaza(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.login(username='est_admin', password=self.PASSWORD)
        response = cliente.post(self.accion, {'estado': 'cancelada'})
        self.assertEqual(response.status_code, 403)
        self.assertEqual((self.estado(), self.stock()), ('pendiente', 3))

    def test_venta_inexistente(self):
        self.como('est_admin')
        response = self.client.post(reverse('cambiar_estado_venta', args=[9999]), {'estado': 'cancelada'})
        self.assertEqual(response.status_code, 404)

    def test_cancelacion_atomica(self):
        """Si falla la devolución del stock, la venta sigue pendiente."""
        self.como('est_admin')
        with mock.patch('core.views._devolver_stock', side_effect=RuntimeError('fallo simulado')):
            with self.assertRaises(RuntimeError):
                self.client.post(self.accion, {'estado': 'cancelada'})
        self.assertEqual((self.estado(), self.stock()), ('pendiente', 3))


class TestA05GraficaDeReportes(_EstadosVentaMixin, TestCase):
    """Una venta completada aparece en la gráfica del mes actual (HTML de reportes)."""

    def datos_grafica(self):
        self.como('est_admin')
        html = self.client.get(reverse('reportes')).content.decode()
        return datos_grafica_html(html)['ventas']

    def test_pendiente_no_cuenta_y_completada_si(self):
        self.assertEqual(self.datos_grafica()[-1], 0)
        self.cambiar('completada')
        datos = self.datos_grafica()
        self.assertEqual(len(datos), 12)
        self.assertEqual(datos[-1], 2)

    def test_cancelada_no_cuenta(self):
        self.cambiar('cancelada')
        self.assertEqual(self.datos_grafica()[-1], 0)


# ===========================================================================
# PR-8 — Validación de formularios
# ===========================================================================

from django.core.exceptions import ValidationError

from core.forms import ProductoForm
from core.models import AVISO_VENTA_CON_PERDIDAS


def datos_producto(proveedor, **extra):
    datos = {
        'nombre': 'Monitor', 'numero_referencia': 'REF-M08', 'descripcion': 'd', 'categoria': 'hardware',
        'proveedor': proveedor.pk, 'precio_compra': '100.00', 'precio_venta': '150.00', 'iva': '21',
        'stock_actual': '5', 'stock_minimo': '1', 'activo': 'on',
    }
    datos.update(extra)
    return datos


class TestM08PreciosNoNegativos(TestCase):
    """M-08: ProductoForm aceptaba precios negativos."""

    def setUp(self):
        self.proveedor = crear_proveedor()

    def test_precios_negativos_invalidos(self):
        for campo in ('precio_compra', 'precio_venta'):
            with self.subTest(campo=campo):
                form = ProductoForm(data=datos_producto(self.proveedor, **{campo: '-0.01'}))
                self.assertFalse(form.is_valid())
                self.assertIn(campo, form.errors)

    def test_precio_cero_valido(self):
        form = ProductoForm(data=datos_producto(self.proveedor, precio_compra='0', precio_venta='0'))
        self.assertTrue(form.is_valid(), form.errors)

    def test_el_modelo_tambien_lo_rechaza(self):
        """El admin de Django valida con full_clean(): los validadores van en el modelo."""
        producto = crear_producto(self.proveedor)
        producto.precio_venta = Decimal('-1')
        with self.assertRaises(ValidationError) as ctx:
            producto.full_clean()
        self.assertIn('precio_venta', ctx.exception.message_dict)

    def test_la_vista_muestra_el_error(self):
        self.client.force_login(crear_usuario('m08_admin', 'admin'))
        response = self.client.post(reverse('crear_producto'), datos_producto(self.proveedor, precio_venta='-5'))
        self.assertEqual(response.status_code, 200)
        from django.core.validators import MinValueValidator
        self.assertContains(response, str(MinValueValidator.message) % {'limit_value': 0})  # en el idioma activo
        self.assertFalse(Producto.objects.filter(numero_referencia='REF-M08').exists())


class TestM08AvisoVentaPorDebajoDeCompra(TestCase):
    """M-08 (decisión 5): venta < compra no bloquea, pero avisa al admin en el
    formulario y en el detalle. Vendedor y cliente no ven el aviso."""

    def setUp(self):
        self.proveedor = crear_proveedor()
        self.admin = crear_usuario('m08_admin', 'admin')
        self.client.force_login(self.admin)

    def test_se_guarda_y_avisa_tras_guardar(self):
        response = self.client.post(reverse('crear_producto'),
                                    datos_producto(self.proveedor, precio_compra='100', precio_venta='10'),
                                    follow=True)
        producto = Producto.objects.get(numero_referencia='REF-M08')
        self.assertEqual(producto.precio_venta, Decimal('10'))
        self.assertIn('class="alert alert-warning">' + AVISO_VENTA_CON_PERDIDAS, response.content.decode())

    def test_sin_aviso_si_venta_igual_o_mayor(self):
        for venta in ('100', '150'):
            with self.subTest(venta=venta):
                Producto.objects.filter(numero_referencia='REF-M08').delete()
                response = self.client.post(reverse('crear_producto'),
                                            datos_producto(self.proveedor, precio_compra='100', precio_venta=venta),
                                            follow=True)
                self.assertNotContains(response, AVISO_VENTA_CON_PERDIDAS)

    def test_el_formulario_de_edicion_avisa(self):
        producto = crear_producto(self.proveedor)
        Producto.objects.filter(pk=producto.pk).update(precio_venta=Decimal('10'))
        response = self.client.get(reverse('editar_producto', args=[producto.pk]))
        self.assertContains(response, AVISO_VENTA_CON_PERDIDAS, count=1)

    def test_el_formulario_avisa_al_volver_con_errores(self):
        """Si hay otro error, el aviso se ve junto a él antes de guardar."""
        response = self.client.post(reverse('crear_producto'),
                                    datos_producto(self.proveedor, precio_compra='100', precio_venta='10', nombre=''))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, AVISO_VENTA_CON_PERDIDAS, count=1)

    def test_detalle_solo_avisa_al_admin(self):
        producto = crear_producto(self.proveedor)
        Producto.objects.filter(pk=producto.pk).update(precio_venta=Decimal('10'))
        url = reverse('detalle_producto', args=[producto.pk])
        self.assertContains(self.client.get(url), AVISO_VENTA_CON_PERDIDAS, count=1)
        for rol in ('vendedor', 'cliente'):
            with self.subTest(rol=rol):
                self.client.force_login(crear_usuario(f'm08_{rol}', rol))
                self.assertNotContains(self.client.get(url), AVISO_VENTA_CON_PERDIDAS)


import os
import shutil

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image


def fichero_imagen(formato, nombre, tamano=(20, 20), ruido=False):
    """Imagen real generada con Pillow, como la subiría un navegador."""
    buffer = io.BytesIO()
    if ruido:
        imagen = Image.frombytes('RGB', tamano, os.urandom(tamano[0] * tamano[1] * 3))
    else:
        imagen = Image.new('RGB', tamano, (200, 30, 30))
    imagen.save(buffer, format=formato)
    return SimpleUploadedFile(nombre, buffer.getvalue(), content_type=f'image/{formato.lower()}')


class TestM09ImagenesDeProducto(TestCase):
    """M-09: se aceptaba cualquier imagen sin límite de tamaño y se guardaba con
    el nombre original. Ahora: solo JPG/PNG/WEBP verificados con Pillow, como
    máximo 2 MB y con un nombre aleatorio."""

    RUTA = re.compile(r'^productos/[0-9a-f]{32}\.(jpg|png|webp)$')

    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        ajuste = self.settings(MEDIA_ROOT=self.media)
        ajuste.enable()
        self.addCleanup(ajuste.disable)
        self.proveedor = crear_proveedor()
        self.client.force_login(crear_usuario('m09_admin', 'admin'))

    def subir(self, fichero, referencia='REF-IMG'):
        datos = datos_producto(self.proveedor, numero_referencia=referencia)
        datos['imagen'] = fichero
        return self.client.post(reverse('crear_producto'), datos)

    def guardado(self, referencia='REF-IMG'):
        return Producto.objects.filter(numero_referencia=referencia).first()

    def test_formatos_admitidos_con_nombre_aleatorio(self):
        for formato, nombre, extension in (('JPEG', 'Mi foto secreta.jpg', '.jpg'),
                                           ('PNG', 'Mi foto secreta.png', '.png'),
                                           ('WEBP', 'Mi foto secreta.webp', '.webp')):
            with self.subTest(formato=formato):
                referencia = f'REF-{formato}'
                response = self.subir(fichero_imagen(formato, nombre), referencia)
                self.assertRedirects(response, reverse('lista_productos'), fetch_redirect_response=False)
                ruta = self.guardado(referencia).imagen.name
                self.assertRegex(ruta, self.RUTA)
                self.assertTrue(ruta.endswith(extension))
                self.assertNotIn('secreta', ruta)
                self.assertTrue((Path(self.media) / ruta).is_file())

    def test_la_extension_sale_del_contenido_no_del_nombre(self):
        self.subir(fichero_imagen('PNG', 'engaño.jpg'))
        self.assertTrue(self.guardado().imagen.name.endswith('.png'))

    def test_otros_formatos_de_imagen_rechazados(self):
        for formato, nombre in (('GIF', 'animada.gif'), ('BMP', 'mapa.bmp'), ('GIF', 'disfrazada.png')):
            with self.subTest(formato=formato, nombre=nombre):
                response = self.subir(fichero_imagen(formato, nombre))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Formato de imagen no admitido')
                self.assertIsNone(self.guardado())

    def test_fichero_que_no_es_imagen(self):
        response = self.subir(SimpleUploadedFile('virus.png', b'<script>alert(1)</script>', content_type='image/png'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors.get('imagen'))
        self.assertIsNone(self.guardado())
        self.assertEqual(os.listdir(self.media), [])

    def test_mas_de_2_mb(self):
        grande = fichero_imagen('PNG', 'grande.png', tamano=(1000, 1000), ruido=True)
        self.assertGreater(grande.size, 2 * 1024 * 1024)
        response = self.subir(grande)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'el máximo es 2 MB')
        self.assertIsNone(self.guardado())

    def test_editar_sin_cambiar_la_imagen_la_conserva(self):
        self.subir(fichero_imagen('PNG', 'a.png'))
        producto = self.guardado()
        ruta = producto.imagen.name
        datos = datos_producto(self.proveedor, numero_referencia='REF-IMG', nombre='Renombrado')
        response = self.client.post(reverse('editar_producto', args=[producto.pk]), datos)
        self.assertRedirects(response, reverse('detalle_producto', args=[producto.pk]), fetch_redirect_response=False)
        producto.refresh_from_db()
        self.assertEqual((producto.nombre, producto.imagen.name), ('Renombrado', ruta))

    def test_el_modelo_valida_tambien_en_el_admin(self):
        producto = crear_producto(self.proveedor)
        producto.imagen = fichero_imagen('GIF', 'x.gif')
        with self.assertRaises(ValidationError) as ctx:
            producto.full_clean()
        self.assertIn('imagen', ctx.exception.message_dict)

    def test_el_input_solo_ofrece_formatos_admitidos(self):
        response = self.client.get(reverse('crear_producto'))
        self.assertContains(response, 'accept="image/jpeg,image/png,image/webp"')


class TestS04EmailUnicoEnElRegistro(TestCase):
    """S-04: el registro aceptaba un email ya usado por otra cuenta."""

    AVISO = 'Ya existe una cuenta con este email.'

    def setUp(self):
        User.objects.create_user('ana', 'ana@ejemplo.com', 'x')

    def datos(self, username, email):
        return {'username': username, 'email': email,
                'password1': 'Clave-Larga-2026', 'password2': 'Clave-Larga-2026'}

    def test_formulario_rechaza_email_repetido_sin_distinguir_mayusculas(self):
        from core.forms import RegisterForm
        for email in ('ana@ejemplo.com', 'Ana@Ejemplo.COM', '  ANA@ejemplo.com '):
            with self.subTest(email=email):
                form = RegisterForm(data=self.datos('otra', email))
                self.assertFalse(form.is_valid())
                self.assertEqual(form.errors['email'], [self.AVISO])

    def test_registro_muestra_el_aviso_y_no_crea_la_cuenta(self):
        response = self.client.post(reverse('register'), self.datos('otra', 'ANA@ejemplo.com'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.AVISO, count=1)
        self.assertFalse(User.objects.filter(username='otra').exists())

    def test_email_nuevo_se_registra(self):
        response = self.client.post(reverse('register'), self.datos('beatriz', 'beatriz@ejemplo.com'))
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertTrue(User.objects.filter(username='beatriz', email='beatriz@ejemplo.com').exists())


# ===========================================================================
# PR-9 — Sesión, plantillas, idioma y CSP
# ===========================================================================

class TestM11LogoutPorPostYMenu(TestCase):
    """M-11: logout por GET (una <img src="/logout/"> en otra web desconectaba
    al usuario) y sin menú ni botón de salir en la interfaz."""

    PASSWORD = 'menu1234Test'
    FORM_LOGOUT = re.compile(
        r'<form method="post" action="/logout/" class="nav-logout">\s*'
        r'<input type="hidden" name="csrfmiddlewaretoken" value="[^"]+">\s*'
        r'<button type="submit">Cerrar sesión</button>\s*</form>')

    def setUp(self):
        proveedor = crear_proveedor()
        self.producto = crear_producto(proveedor)
        self.proveedor = proveedor
        for rol in ('admin', 'vendedor', 'cliente'):
            crear_usuario(f'menu_{rol}', rol, self.PASSWORD)
        User.objects.filter(username='menu_admin').update(is_staff=True)
        self.venta = Venta.objects.create(
            numero_venta='VEN-MENU', cliente=User.objects.get(username='menu_cliente'),
            producto=self.producto, cantidad=1, precio_unitario=Decimal('80'))

    def entrar(self, rol):
        self.client.logout()
        self.client.login(username=f'menu_{rol}', password=self.PASSWORD)

    def paginas(self, rol):
        comunes = [reverse('dashboard'), reverse('lista_productos'),
                   reverse('detalle_producto', args=[self.producto.pk]),
                   reverse('lista_ventas'), reverse('detalle_venta', args=[self.venta.pk])]
        extra = {
            'admin': [reverse('crear_producto'), reverse('editar_producto', args=[self.producto.pk]),
                      reverse('lista_proveedores'), reverse('detalle_proveedor', args=[self.proveedor.pk]),
                      reverse('crear_proveedor'), reverse('reportes')],
            'vendedor': [reverse('lista_proveedores'), reverse('detalle_proveedor', args=[self.proveedor.pk])],
            'cliente': [reverse('crear_venta')],
        }
        return comunes + extra[rol]

    def menu(self, response):
        return re.search(r'<header>.*?</header>', response.content.decode(), re.S).group(0)

    def test_get_logout_no_cierra_la_sesion(self):
        self.entrar('cliente')
        response = self.client.get(reverse('logout'))
        self.assertEqual(response.status_code, 405)
        self.assertIn('_auth_user_id', self.client.session)

    def test_post_logout_cierra_la_sesion(self):
        self.entrar('cliente')
        response = self.client.post(reverse('logout'), follow=True)
        self.assertEqual(response.redirect_chain, [(reverse('login'), 302)])
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertContains(response, 'Sesión cerrada')

    def test_logout_sin_csrf_se_rechaza(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.login(username='menu_cliente', password=self.PASSWORD)
        self.assertEqual(cliente.post(reverse('logout')).status_code, 403)
        self.assertIn('_auth_user_id', cliente.session)

    def test_boton_de_salir_en_todas_las_paginas(self):
        for rol in ('admin', 'vendedor', 'cliente'):
            self.entrar(rol)
            for url in self.paginas(rol):
                with self.subTest(rol=rol, url=url):
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, 200)
                    self.assertRegex(self.menu(response), self.FORM_LOGOUT)

    def test_el_menu_depende_del_rol(self):
        #             catálogo  proveedores  reportes  admin   texto ventas
        esperado = {
            'admin':    (True,  True,  True,  True,  'Ventas'),
            'vendedor': (True,  True,  False, False, 'Ventas'),
            'cliente':  (True,  False, False, False, 'Mis compras'),
        }
        for rol, (catalogo, proveedores, reportes, admin, ventas) in esperado.items():
            with self.subTest(rol=rol):
                self.entrar(rol)
                menu = self.menu(self.client.get(reverse('dashboard')))
                self.assertEqual(f'href="{reverse("lista_productos")}"' in menu, catalogo)
                self.assertEqual(f'href="{reverse("lista_proveedores")}"' in menu, proveedores)
                self.assertEqual(f'href="{reverse("reportes")}"' in menu, reportes)
                self.assertEqual(f'href="{reverse("admin:index")}"' in menu, admin)
                self.assertIn(f'>{ventas}</a>', menu)
                self.assertIn(f'menu_{rol}', menu)

    def test_anonimo_ve_entrar_y_registrarse(self):
        menu = self.menu(self.client.get(reverse('login')))
        self.assertIn(f'href="{reverse("login")}"', menu)
        self.assertIn(f'href="{reverse("register")}"', menu)
        self.assertNotIn('nav-logout', menu)
        self.assertNotIn('href="/admin/"', menu)


def datos_grafica_html(html):
    """Datos de la gráfica tal como los recibe el navegador (bloque json_script)."""
    bloque = re.search(r'<script id="datos-grafica" type="application/json">(.*?)</script>', html, re.S)
    if bloque is None:
        raise AssertionError('No hay <script id="datos-grafica" type="application/json"> en la página')
    return json.loads(bloque.group(1))


class TestB02DatosDeLaGraficaConJsonScript(TestCase):
    """B-02: los datos se incrustaban con JSON.parse('{{ ...|safe }}'): una
    comilla o un </script> rompía la página o abría un XSS."""

    def setUp(self):
        self.client.force_login(crear_usuario('b02_admin', 'admin'))

    def test_datos_en_un_bloque_json_script(self):
        html = self.client.get(reverse('reportes')).content.decode()
        datos = datos_grafica_html(html)
        self.assertEqual(sorted(datos), ['compras', 'etiquetas', 'ventas'])
        self.assertEqual([len(v) for v in datos.values()], [12, 12, 12])
        self.assertNotIn("JSON.parse('", html)

    def test_etiquetas_peligrosas_no_rompen_la_pagina(self):
        etiquetas = ["</script><script>alert('xss')</script>", "O'Reilly \"2026\""] + ['x'] * 10
        with mock.patch('core.views._obtener_datos_evolucion_mensual',
                        return_value=(etiquetas, [1] * 12, [2] * 12)):
            html = self.client.get(reverse('reportes')).content.decode()
        self.assertNotIn("<script>alert('xss')</script>", html)
        self.assertEqual(datos_grafica_html(html)['etiquetas'], etiquetas)


class TestB10CatalogoInterfaz(TestCase):
    """B-10: botón 'Ver Detalles' duplicado, filtro sin 'Otros', casilla de stock
    bajo que no se conservaba, precio en $ e imagen de un servicio externo."""

    def setUp(self):
        proveedor = crear_proveedor()
        self.producto = crear_producto(proveedor, referencia='CAT-1')
        self.otros = crear_producto(proveedor, referencia='CAT-OTROS')
        Producto.objects.filter(pk=self.otros.pk).update(categoria='otros')
        self.client.force_login(crear_usuario('b10_cli', 'cliente'))

    def catalogo(self, **params):
        return self.client.get(reverse('lista_productos'), params)

    def test_un_solo_boton_de_detalle_por_producto(self):
        response = self.catalogo()
        self.assertContains(response, 'Ver Detalles', count=2)  # 2 productos

    def test_el_filtro_ofrece_todas_las_categorias(self):
        html = self.catalogo().content.decode()
        for valor, texto in Producto.CATEGORIAS:
            with self.subTest(categoria=valor):
                self.assertRegex(html, rf'<option value="{valor}"\s*>{re.escape(texto)}</option>')

    def test_filtrar_por_otros(self):
        response = self.catalogo(categoria='otros')
        self.assertEqual([p.numero_referencia for p in response.context['productos']], ['CAT-OTROS'])
        self.assertRegex(response.content.decode(), r'<option value="otros"\s+selected>Otros</option>')

    def test_la_casilla_de_stock_bajo_conserva_su_estado(self):
        self.assertRegex(self.catalogo(bajo_stock='on').content.decode(),
                         r'<input type="checkbox" name="bajo_stock"\s+checked>')
        self.assertNotRegex(self.catalogo().content.decode(),
                            r'<input type="checkbox" name="bajo_stock"\s+checked>')

    def test_precio_en_euros(self):
        html = self.catalogo().content.decode()
        self.assertIn(f'<p class="precio">{number_format(Decimal("80.00"), 2)} €</p>', html)
        self.assertNotIn('$', re.search(r'<div class="productos-grid">.*', html, re.S).group(0))

    def test_imagen_por_defecto_local(self):
        from django.contrib.staticfiles import finders
        from django.templatetags.static import static
        html = self.catalogo().content.decode()
        self.assertNotIn('placeholder.com', html)
        self.assertIn(f'<img src="{static("core/img/sin-imagen.svg")}" alt="Sin imagen">', html)
        self.assertIsNotNone(finders.find('core/img/sin-imagen.svg'))


import datetime as dt
from zoneinfo import ZoneInfo

UTC = dt.timezone.utc
MADRID = ZoneInfo('Europe/Madrid')


def instante_utc(*args):
    return dt.datetime(*args, tzinfo=UTC)


class TestB11IdiomaYZonaHoraria(TestCase):
    """B-11: LANGUAGE_CODE='en-us' y TIME_ZONE='UTC': la gráfica decía "Dec 2025"
    y las ventas de entre las 00:00 y la 01:00/02:00 (hora de Madrid) del día 1
    caían en el mes anterior."""

    def setUp(self):
        self.producto = crear_producto(crear_proveedor())
        self.cliente = crear_usuario('b11_cli', 'cliente')
        self.admin = crear_usuario('b11_admin', 'admin')
        self.client.force_login(self.admin)
        self.n = 0

    def venta(self, fecha, cantidad, estado='completada'):
        self.n += 1
        venta = Venta.objects.create(numero_venta=f'V-B11-{self.n}', cliente=self.cliente, producto=self.producto,
                                     cantidad=cantidad, precio_unitario=Decimal('80.00'), estado=estado)
        Venta.objects.filter(pk=venta.pk).update(fecha_venta=fecha)

    def grafica(self, ahora):
        with mock.patch('django.utils.timezone.now', return_value=ahora):
            self.client.force_login(self.admin)  # sesión creada "ahora" (si no, caducaría)
            response = self.client.get(reverse('reportes'))
        return datos_grafica_html(response.content.decode())

    def test_configuracion(self):
        self.assertEqual(settings.LANGUAGE_CODE, 'es-es')
        self.assertEqual(settings.TIME_ZONE, 'Europe/Madrid')
        self.assertTrue(settings.USE_TZ)

    def test_meses_de_la_grafica_en_espanol(self):
        etiquetas = self.grafica(instante_utc(2026, 1, 20, 12))['etiquetas']
        self.assertEqual(etiquetas[0], 'Feb 2025')
        self.assertEqual(etiquetas[-1], 'Ene 2026')
        self.assertIn('Dic 2025', etiquetas)

    def test_el_mes_actual_es_el_de_madrid(self):
        # 31-dic 23:30 UTC = 1-ene 00:30 en Madrid: el "mes actual" ya es enero
        etiquetas = self.grafica(instante_utc(2025, 12, 31, 23, 30))['etiquetas']
        self.assertEqual(etiquetas[-1], 'Ene 2026')

    def test_ventas_en_el_cambio_de_mes_cuadran_con_la_hora_de_madrid(self):
        self.venta(instante_utc(2026, 11, 30, 22, 59), 1)   # 23:59 del 30-nov en Madrid → noviembre
        self.venta(instante_utc(2026, 11, 30, 23, 30), 10)  # 00:30 del 1-dic en Madrid → diciembre
        self.venta(instante_utc(2026, 6, 30, 22, 30), 100)  # verano (UTC+2): 00:30 del 1-jul → julio
        datos = self.grafica(instante_utc(2026, 12, 15, 12))
        por_mes = dict(zip(datos['etiquetas'], datos['ventas']))
        self.assertEqual((por_mes['Nov 2026'], por_mes['Dic 2026']), (1, 10))
        self.assertEqual((por_mes['Jun 2026'], por_mes['Jul 2026']), (0, 100))

    def test_la_lista_de_ventas_muestra_la_hora_de_madrid(self):
        self.venta(instante_utc(2026, 11, 30, 23, 30), 1)
        self.client.force_login(self.cliente)
        self.assertContains(self.client.get(reverse('lista_ventas')), '01/12/2026 00:30')

    def test_numero_de_venta_con_la_fecha_de_madrid(self):
        with mock.patch('django.utils.timezone.now', return_value=instante_utc(2026, 11, 30, 23, 30, 5)):
            self.assertTrue(Venta.generar_numero_venta().startswith('VEN-20261201-003005-'))

    def test_los_decimales_con_coma_no_afectan_al_json_de_la_grafica(self):
        self.venta(instante_utc(2026, 11, 10, 12), 3)
        response = self.client.get(reverse('reportes'))
        html = response.content.decode()
        datos = datos_grafica_html(html)                    # JSON válido
        self.assertTrue(all(isinstance(v, int) for v in datos['ventas'] + datos['compras']))
        self.assertIn('240,00 €', html)                     # ingresos: formato español en la tabla

    def test_textos_de_django_en_espanol(self):
        self.client.logout()
        response = self.client.post(reverse('register'), {'username': '', 'email': 'x@ejemplo.com',
                                                          'password1': 'a', 'password2': 'a'})
        self.assertContains(response, 'Este campo es obligatorio.')


CHART_JS_URL = 'https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.js'
CHART_JS_SRI = 'sha384-FcQlsUOd0TJjROrBxhJdUhXTUgNJQxTMcxZe6nHbaEfFL1zjQ+bq/uRoBQxb0KMo'


class TestS02CspYSri(TestCase):
    """S-02: sin Content-Security-Policy y con Chart.js del CDN sin SRI."""

    PASSWORD = 'csp1234Test'

    def setUp(self):
        self.proveedor = crear_proveedor()
        self.producto = crear_producto(self.proveedor)
        for rol in ('admin', 'vendedor', 'cliente'):
            crear_usuario(f'csp_{rol}', rol, self.PASSWORD)
        User.objects.filter(username='csp_admin').update(is_staff=True, is_superuser=True)
        self.venta = Venta.objects.create(
            numero_venta='VEN-CSP', cliente=User.objects.get(username='csp_cliente'),
            producto=self.producto, cantidad=1, precio_unitario=Decimal('80'))

    def paginas(self):
        """(usuario o None, url) de todas las páginas de la aplicación."""
        p, v, pr = self.producto.pk, self.venta.pk, self.proveedor.pk
        comunes = [reverse('dashboard'), reverse('lista_productos'), reverse('detalle_producto', args=[p]),
                   reverse('lista_ventas'), reverse('detalle_venta', args=[v])]
        yield from ((None, url) for url in (reverse('login'), reverse('register')))
        yield from (('csp_admin', url) for url in comunes + [
            reverse('crear_producto'), reverse('editar_producto', args=[p]), reverse('lista_proveedores'),
            reverse('detalle_proveedor', args=[pr]), reverse('crear_proveedor'), reverse('reportes'),
            reverse('admin:index'), reverse('admin:core_producto_changelist'),
            reverse('admin:core_producto_change', args=[p])])
        yield from (('csp_vendedor', url) for url in comunes + [reverse('lista_proveedores')])
        yield from (('csp_cliente', url) for url in comunes + [reverse('crear_venta')])

    def recorrer(self):
        for usuario, url in self.paginas():
            self.client.logout()
            if usuario:
                self.client.login(username=usuario, password=self.PASSWORD)
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            yield usuario, url, response

    @staticmethod
    def directivas(response):
        cabecera = response.headers['Content-Security-Policy']
        return {d.split()[0]: d.split()[1:] for d in (x.strip() for x in cabecera.split(';')) if d}

    def test_cabecera_csp_en_todas_las_paginas(self):
        for usuario, url, response in self.recorrer():
            with self.subTest(usuario=usuario, url=url):
                csp = self.directivas(response)
                self.assertEqual(csp['default-src'], ["'self'"])
                self.assertEqual(csp['script-src'], ["'self'", CHART_JS_URL])
                self.assertEqual(csp['object-src'], ["'none'"])
                self.assertEqual(csp['base-uri'], ["'self'"])
                self.assertEqual(csp['form-action'], ["'self'"])
                self.assertEqual(csp['frame-ancestors'], ["'none'"])
                self.assertEqual(csp['img-src'], ["'self'", 'data:'])

    def test_ningun_script_en_linea_ni_manejadores(self):
        """Con script-src sin 'unsafe-inline', un <script> con código o un onclick= se bloquearía."""
        for usuario, url, response in self.recorrer():
            html = response.content.decode()
            with self.subTest(usuario=usuario, url=url):
                for etiqueta, cuerpo in re.findall(r'(<script\b[^>]*>)(.*?)</script>', html, re.S):
                    es_datos = 'type="application/json"' in etiqueta
                    self.assertTrue(es_datos or ('src=' in etiqueta and not cuerpo.strip()),
                                    f'script en línea: {etiqueta}{cuerpo[:60]}')
                self.assertNotRegex(html, r'\son[a-z]+\s*=\s*["\']', 'manejador de evento en línea')
                self.assertNotIn('javascript:', html)

    def test_chart_js_con_sri(self):
        self.client.login(username='csp_admin', password=self.PASSWORD)
        html = self.client.get(reverse('reportes')).content.decode()
        self.assertIn(f'<script src="{CHART_JS_URL}" integrity="{CHART_JS_SRI}" '
                      f'crossorigin="anonymous" referrerpolicy="no-referrer"></script>', html)
        self.assertNotIn('chart.umd.min.js', html)  # generado al vuelo por jsDelivr: no admite SRI

    def test_scripts_propios_en_static(self):
        from django.contrib.staticfiles import finders
        for fichero in ('core/js/main.js', 'core/js/reportes.js', 'core/js/compra.js'):
            with self.subTest(fichero=fichero):
                self.assertIsNotNone(finders.find(fichero))

    def test_datos_de_la_compra_en_json_script(self):
        """El JS de la compra lee precio y stock de un bloque JSON (sin formatos locales)."""
        Producto.objects.filter(pk=self.producto.pk).update(precio_venta=Decimal('1234.50'), stock_actual=1500)
        self.client.login(username='csp_cliente', password=self.PASSWORD)
        html = self.client.get(reverse('crear_venta')).content.decode()
        bloque = re.search(r'<script id="productos-compra" type="application/json">(.*?)</script>', html, re.S)
        datos = json.loads(bloque.group(1))
        self.assertEqual(datos[str(self.producto.pk)], {'precio': '1234.50', 'stock': 1500, 'nombre': 'Producto Test'})


class TestConfirmacionDataConfirm(_EstadosVentaMixin, TestCase):
    """Confirmación antes de completar o cancelar (A-05) sin JS en línea (CSP):
    formularios con data-confirm y un único manejador en static/core/js/main.js."""

    def test_los_formularios_de_estado_piden_confirmacion(self):
        self.como('est_vendedor')
        html = self.client.get(self.detalle).content.decode()
        for estado, texto in (('completada', '¿Marcar la venta'), ('cancelada', '¿Cancelar la venta')):
            with self.subTest(estado=estado):
                formulario = re.search(
                    rf'<form method="post" action="{self.accion}"([^>]*)>\s*'
                    rf'<input type="hidden" name="estado" value="{estado}">', html)
                self.assertIsNotNone(formulario)
                self.assertRegex(formulario.group(1), rf'data-confirm="{texto}[^"]*{self.venta.numero_venta}')
        self.assertNotRegex(html, r'\sonsubmit=|\sonclick=')

    def test_main_js_tiene_el_manejador_y_se_carga_en_todas_las_paginas(self):
        from django.contrib.staticfiles import finders
        js = Path(finders.find('core/js/main.js')).read_text(encoding='utf-8')
        self.assertIn("form[data-confirm]", js)
        self.assertIn('window.confirm(', js)
        self.assertIn('preventDefault()', js)
        self.assertNotIn('console.log', js)
        self.como('est_vendedor')
        self.assertContains(self.client.get(self.detalle), '/static/core/js/main.js')


# ===========================================================================
# PR-10 — Rendimiento
# ===========================================================================

def poblar_volumen(n, prefijo='vol'):
    """n productos, n ventas (de los 3 estados) y n compras recibidas,
    repartidos entre n/10 proveedores y n/10 clientes."""
    proveedores = [crear_proveedor(cif=f'{prefijo[:1].upper()}{n:03d}{i:05d}') for i in range(max(1, n // 10))]
    productos = [crear_producto(proveedores[i % len(proveedores)], referencia=f'{prefijo}-{n}-{i}',
                                stock_actual=5 + i % 20) for i in range(n)]
    clientes = [crear_usuario(f'{prefijo}_cli_{n}_{i}', 'cliente') for i in range(max(1, n // 10))]
    Venta.objects.bulk_create(
        Venta(numero_venta=f'{prefijo}-V-{n}-{i}', cliente=clientes[i % len(clientes)],
              producto=productos[i], cantidad=1 + i % 3, precio_unitario=Decimal('10'),
              estado=('completada', 'pendiente', 'cancelada')[i % 3])
        for i in range(n))
    CompraProveedor.objects.bulk_create(
        CompraProveedor(numero_factura=f'{prefijo}-F-{n}-{i}', proveedor=productos[i].proveedor,
                        producto=productos[i], cantidad=5, precio_unitario=Decimal('5'), estado='recibida')
        for i in range(n))
    return productos, proveedores, clientes


class TestB03NumeroDeConsultas(TestCase):
    """
    B-03: /ventas/ hacía 2 consultas por venta (producto y cliente de cada fila:
    104 con 50 ventas) y /reportes/ 24 en el bucle mensual (30 en total).
    Estos tests fijan cuántas consultas hace cada vista y comprueban que es el
    mismo número con 5 y con 50 elementos: si una vista vuelve a crecer con
    los datos, fallan.

    Las 3 primeras consultas de cada petición son siempre la sesión, el
    usuario y su rol (requiere_rol).
    """

    CONSULTAS = {
        ('admin', 'dashboard'): 8,
        ('admin', 'lista_productos'): 5,
        ('admin', 'detalle_producto'): 4,  # B-04: select_related('proveedor')
        ('admin', 'lista_proveedores'): 5,
        ('admin', 'detalle_proveedor'): 6,
        ('admin', 'lista_ventas'): 5,
        ('admin', 'detalle_venta'): 4,
        ('admin', 'reportes'): 8,
        ('vendedor', 'dashboard'): 8,
        ('vendedor', 'lista_ventas'): 5,
        ('vendedor', 'lista_proveedores'): 5,
        ('cliente', 'dashboard'): 4,
        ('cliente', 'lista_productos'): 5,
        ('cliente', 'lista_ventas'): 5,
        ('cliente', 'crear_venta'): 5,
    }

    def medir(self, n):
        productos, proveedores, clientes = poblar_volumen(n)
        usuarios = {'admin': crear_usuario(f'b03_admin_{n}', 'admin'),
                    'vendedor': crear_usuario(f'b03_vend_{n}', 'vendedor'),
                    'cliente': clientes[0]}
        args = {'detalle_producto': [productos[0].pk], 'detalle_proveedor': [proveedores[0].pk],
                'detalle_venta': [Venta.objects.filter(cliente=clientes[0]).first().pk]}
        medidas = {}
        for (rol, vista) in self.CONSULTAS:
            self.client.force_login(usuarios[rol])
            with CaptureQueriesContext(connection) as ctx:
                response = self.client.get(reverse(vista, args=args.get(vista, [])))
            self.assertEqual(response.status_code, 200, (rol, vista))
            medidas[(rol, vista)] = len(ctx.captured_queries)
        return medidas

    def test_consultas_fijas_e_independientes_del_volumen(self):
        con_5, con_50 = self.medir(5), self.medir(50)
        for clave, esperado in self.CONSULTAS.items():
            with self.subTest(vista=clave):
                self.assertEqual((con_5[clave], con_50[clave]), (esperado, esperado))


class TestB03Paginacion(TestCase):
    """B-03: los listados no tenían paginación (todas las filas en una página)."""

    def setUp(self):
        self.productos, self.proveedores, _ = poblar_volumen(60, prefijo='pag')
        self.client.force_login(crear_usuario('pag_admin', 'admin'))

    def filas(self, response, nombre):
        return len(list(response.context[nombre]))

    def test_listados_de_25_en_25(self):
        for vista, nombre, total in (('lista_ventas', 'ventas', 60), ('lista_productos', 'productos', 60)):
            with self.subTest(vista=vista):
                url = reverse(vista)
                self.assertEqual(self.filas(self.client.get(url), nombre), 25)
                self.assertEqual(self.filas(self.client.get(url, {'page': 2}), nombre), 25)
                ultima = self.client.get(url, {'page': 3})
                self.assertEqual(self.filas(ultima, nombre), total - 50)
                self.assertContains(ultima, 'Página 3 de 3')

    def test_pagina_fuera_de_rango_o_no_numerica(self):
        url = reverse('lista_ventas')
        self.assertContains(self.client.get(url, {'page': 999}), 'Página 3 de 3')
        self.assertContains(self.client.get(url, {'page': 'abc'}), 'Página 1 de 3')

    def test_los_enlaces_conservan_los_filtros(self):
        response = self.client.get(reverse('lista_ventas'), {'estado': 'completada'})  # 20 completadas
        self.assertEqual(self.filas(response, 'ventas'), 20)
        self.assertNotContains(response, 'Página 1 de')  # una sola página: sin paginador
        response = self.client.get(reverse('lista_productos'), {'categoria': 'hardware', 'page': 1})
        html = response.content.decode()
        self.assertIn('href="?categoria=hardware&amp;page=2"', html)

    def test_proveedores_tambien_paginados(self):
        poblar_volumen(300, prefijo='prov')  # 30 proveedores más (36 en total)
        response = self.client.get(reverse('lista_proveedores'), {'page': 2})
        self.assertEqual(self.filas(response, 'proveedores'), Proveedor.objects.filter(activo=True).count() - 25)


class TestB04ProductosInactivos(TestCase):
    """B-04: el admin podía editar un producto inactivo pero al guardar acababa
    en un 404 (el detalle solo mostraba activos), y los enlaces de reportes a
    productos inactivos también daban 404. Tampoco había forma de llegar a un
    producto inactivo desde el catálogo para reactivarlo."""

    def setUp(self):
        self.proveedor = crear_proveedor()
        self.inactivo = crear_producto(self.proveedor, referencia='INACTIVO')
        Producto.objects.filter(pk=self.inactivo.pk).update(activo=False)
        self.activo = crear_producto(self.proveedor, referencia='ACTIVO')
        self.admin = crear_usuario('b04_admin', 'admin')
        self.client.force_login(self.admin)
        self.detalle = reverse('detalle_producto', args=[self.inactivo.pk])

    def test_el_admin_ve_el_detalle_de_un_inactivo(self):
        response = self.client.get(self.detalle)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Producto inactivo', count=1)
        self.assertNotContains(self.client.get(reverse('detalle_producto', args=[self.activo.pk])), 'Producto inactivo')

    def test_vendedor_y_cliente_reciben_404(self):
        for rol in ('vendedor', 'cliente'):
            with self.subTest(rol=rol):
                self.client.force_login(crear_usuario(f'b04_{rol}', rol))
                self.assertEqual(self.client.get(self.detalle).status_code, 404)

    def test_guardar_un_inactivo_no_acaba_en_404(self):
        datos = datos_producto(self.proveedor, numero_referencia='INACTIVO', nombre='Renombrado')
        datos.pop('activo')  # casilla sin marcar: sigue inactivo
        response = self.client.post(reverse('editar_producto', args=[self.inactivo.pk]), datos, follow=True)
        self.assertEqual(response.redirect_chain, [(self.detalle, 302)])
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Renombrado')

    def test_enlace_de_reportes_a_un_inactivo(self):
        cliente = crear_usuario('b04_cli', 'cliente')
        Venta.objects.create(numero_venta='V-B04', cliente=cliente, producto=self.inactivo, cantidad=3,
                             precio_unitario=Decimal('80'), estado='completada')
        html = self.client.get(reverse('reportes')).content.decode()
        self.assertIn('INACTIVO', ' '.join(p.numero_referencia for p in Producto.objects.filter(venta__isnull=False)))
        enlaces = re.findall(r'href="(/productos/\d+/)"', html)
        self.assertIn(self.detalle, enlaces)
        for enlace in set(enlaces):
            with self.subTest(enlace=enlace):
                self.assertEqual(self.client.get(enlace).status_code, 200)

    def test_el_admin_puede_listar_los_inactivos(self):
        refs = lambda r: {p.numero_referencia for p in r.context['productos']}
        self.assertEqual(refs(self.client.get(reverse('lista_productos'))), {'ACTIVO'})
        response = self.client.get(reverse('lista_productos'), {'inactivos': 'on'})
        self.assertEqual(refs(response), {'ACTIVO', 'INACTIVO'})
        self.assertContains(response, 'name="inactivos"')
        self.assertContains(response, '<span class="etiqueta-inactivo">Inactivo</span>', count=1, html=True)

    def test_otros_roles_no_pueden_listar_inactivos(self):
        self.client.force_login(crear_usuario('b04_cli2', 'cliente'))
        response = self.client.get(reverse('lista_productos'), {'inactivos': 'on'})
        self.assertEqual({p.numero_referencia for p in response.context['productos']}, {'ACTIVO'})
        self.assertNotContains(response, 'name="inactivos"')


class TestFaviconLocal(TestCase):
    """Sin favicon, cada página provocaba un GET /favicon.ico → 404 en la consola."""

    def test_las_paginas_enlazan_el_favicon_local(self):
        from django.contrib.staticfiles import finders
        from django.templatetags.static import static
        self.assertIsNotNone(finders.find('core/img/favicon.svg'))
        response = self.client.get(reverse('login'))
        self.assertContains(response, f'<link rel="icon" href="{static("core/img/favicon.svg")}" type="image/svg+xml">')

    def test_favicon_ico_redirige_al_icono(self):
        """Para las páginas que no usan base.html (admin de Django) y los navegadores que lo piden directamente."""
        from django.templatetags.static import static
        response = self.client.get('/favicon.ico')
        self.assertRedirects(response, static('core/img/favicon.svg'), status_code=301, fetch_redirect_response=False)


# ===========================================================================
# PR-11 — Limpieza y documentación
# ===========================================================================

RAIZ = Path(__file__).resolve().parent.parent


class TestB05SinCodigoMuertoPeligroso(SimpleTestCase):
    """B-05: core/database.py importaba un modelo inexistente (Profile) y creaba
    un superusuario admin/admin. Nadie lo usaba."""

    def test_database_py_eliminado(self):
        self.assertFalse((RAIZ / 'core' / 'database.py').exists())
        with self.assertRaises(ImportError):
            importlib.import_module('core.database')



class TestB06SinCodigoSinUso(SimpleTestCase):
    """B-06: app.py duplicaba apps.py, index.html no se renderizaba,
    VentaForm y CompraProveedorForm no se usaban, e imports sobrantes."""

    def test_ficheros_eliminados(self):
        for ruta in ('core/app.py', 'core/templates/core/index.html'):
            with self.subTest(ruta=ruta):
                self.assertFalse((RAIZ / ruta).exists())

    def test_formularios_sin_uso_eliminados(self):
        import core.forms
        for nombre in ('VentaForm', 'CompraProveedorForm'):
            with self.subTest(nombre=nombre):
                self.assertFalse(hasattr(core.forms, nombre))

    def test_views_sin_imports_sobrantes(self):
        fuente = (RAIZ / 'core' / 'views.py').read_text(encoding='utf-8')
        for nombre in ('JsonResponse', 'require_http_methods', 'VentaForm', 'CompraProveedorForm'):
            with self.subTest(nombre=nombre):
                self.assertNotIn(nombre, fuente)

    def test_la_app_usa_apps_py(self):
        from django.apps import apps
        self.assertEqual(type(apps.get_app_config('core')).__module__, 'core.apps')


class TestB14SinEstilosEnLinea(TestS02CspYSri):
    """B-14: 175 atributos style="..." obligaban a style-src 'unsafe-inline'.
    Ahora son clases (core/static/core/css/utilidades.css) y la CSP es estricta."""

    def test_ninguna_plantilla_tiene_estilos_en_linea(self):
        for plantilla in sorted((RAIZ / 'core' / 'templates').rglob('*.html')):
            texto = plantilla.read_text(encoding='utf-8')
            with self.subTest(plantilla=plantilla.name):
                self.assertNotRegex(texto, r'\sstyle\s*=')
                self.assertNotIn('<style', texto)

    def test_ningun_estilo_en_linea_en_las_paginas(self):
        for usuario, url, response in self.recorrer():
            if url.startswith('/admin/'):
                continue  # plantillas del admin de Django (sin violaciones de CSP, comprobado en Edge)
            with self.subTest(usuario=usuario, url=url):
                html = response.content.decode()
                self.assertNotRegex(html, r'\sstyle\s*=')
                self.assertNotIn('<style', html)

    def test_style_src_estricto(self):
        self.client.login(username='csp_admin', password=self.PASSWORD)
        csp = self.directivas(self.client.get(reverse('dashboard')))
        self.assertEqual(csp['style-src'], ["'self'"])

    def test_hoja_de_utilidades_enlazada(self):
        from django.templatetags.static import static
        self.assertContains(self.client.get(reverse('login')),
                            f'<link rel="stylesheet" href="{static("core/css/utilidades.css")}">')

    def test_paneles_de_la_compra_ocultos_con_hidden(self):
        self.client.login(username='csp_cliente', password=self.PASSWORD)
        html = self.client.get(reverse('crear_venta')).content.decode()
        for panel in ('info-producto', 'panel-total'):
            with self.subTest(panel=panel):
                etiqueta = re.search(rf'<div[^>]*\sid="{panel}"[^>]*>', html).group(0)
                self.assertRegex(etiqueta, r'\shidden[\s>]')


class TestM10DocumentacionDeVersiones(SimpleTestCase):
    """M-10 (resto): la documentación prometía Python 3.8+ y Django 4.2+/5.x,
    pero Django 6.1.3 exige Python >= 3.12."""

    DOCUMENTOS = ('README.md', 'DOCUMENTACION.md')

    def test_python_minimo_coincide_con_el_que_exige_django(self):
        from importlib.metadata import metadata
        minimo = metadata('Django')['Requires-Python'].replace('>=', '').strip()
        self.assertEqual(minimo, '3.12')
        for doc in self.DOCUMENTOS:
            texto = (RAIZ / doc).read_text(encoding='utf-8')
            with self.subTest(doc=doc):
                self.assertIn(f'Python | {minimo}+', texto.replace('**', ''))
                self.assertNotRegex(texto, r'3\.8\+|3\.8 o superior|Python 3\.4')

    def test_versiones_de_la_documentacion_coinciden_con_requirements(self):
        requisitos = dict(l.split('==') for l in (RAIZ / 'requirements.txt').read_text(encoding='utf-8').split())
        for doc in self.DOCUMENTOS:
            texto = (RAIZ / doc).read_text(encoding='utf-8')
            for paquete, version in requisitos.items():
                with self.subTest(doc=doc, paquete=paquete):
                    self.assertRegex(texto, rf'(?i)\|\s*{re.escape(paquete)}\s*\|\s*{re.escape(version)}\b')
            with self.subTest(doc=doc, comprobacion='sin versiones antiguas'):
                self.assertNotRegex(texto, r'Django \| (4\.2\+|5\.x)|Pillow \| 10\.0\+')


class TestDocumentacionReflejaElCodigo(SimpleTestCase):
    """
    D-01…D-18 (AUDITORIA.md §4): README y DOCUMENTACION prometían cosas que el
    código no hacía. Estos tests comparan la documentación con el código para
    que no vuelvan a separarse.
    """

    @staticmethod
    def leer(doc):
        return (RAIZ / doc).read_text(encoding='utf-8')

    def test_repositorio_y_comandos_de_clonado(self):
        for doc in ('README.md', 'DOCUMENTACION.md'):
            texto = self.leer(doc)
            with self.subTest(doc=doc):
                self.assertIn('git clone https://github.com/ebenval/Proyecto_Suministros_informaticos.git', texto)
                self.assertIn('cd Proyecto_Suministros_informaticos', texto)
                self.assertNotIn('django_prueba', texto)

    def test_numero_real_de_tests(self):
        import unittest
        import core.tests
        import core.test_auditoria
        contar = lambda m: unittest.defaultTestLoader.loadTestsFromModule(m).countTestCases()
        originales, auditoria = contar(core.tests), contar(core.test_auditoria)
        total = originales + auditoria
        readme, doc = self.leer('README.md'), self.leer('DOCUMENTACION.md')
        self.assertIn(f'Ran {total} tests', readme)
        self.assertIn(f'- {total} tests automatizados', readme)
        self.assertIn(f'# {originales} tests originales', readme)
        self.assertIn(f'# {auditoria} tests de la auditoría', readme)
        self.assertIn(f'**{total} tests**', doc)
        self.assertIn(f'— {originales} tests originales', doc)
        self.assertIn(f'— {auditoria} tests de la auditoría', doc)
        self.assertNotRegex(readme + doc, r'\b38 tests (automatizados|\.\.\. OK)|Ran 38 tests')

    def test_estructura_de_carpetas_actual(self):
        doc, readme = self.leer('DOCUMENTACION.md'), self.leer('README.md')
        modulos = sorted(p.name for p in (RAIZ / 'core').glob('*.py') if p.name != '__init__.py')
        plantillas = sorted(p.name for p in (RAIZ / 'core' / 'templates' / 'core').rglob('*.html'))
        estaticos = sorted(p.name for p in (RAIZ / 'core' / 'static' / 'core').rglob('*.*'))
        for nombre in modulos + plantillas + estaticos:
            with self.subTest(fichero=nombre, doc='DOCUMENTACION.md'):
                self.assertIn(nombre, doc)
        for nombre in modulos:
            with self.subTest(fichero=nombre, doc='README.md'):
                self.assertIn(nombre, readme)
        ultima = sorted(p.stem for p in (RAIZ / 'core' / 'migrations').glob('0*.py'))[-1]
        self.assertIn(ultima, doc)
        for eliminado in ('app.py', 'database.py', 'index.html', 'mkdir media'):
            with self.subTest(eliminado=eliminado):
                self.assertNotIn(eliminado, doc + readme)

    def test_env_obligatorio_y_sin_secretos(self):
        for doc in ('README.md', 'DOCUMENTACION.md'):
            texto = self.leer(doc)
            with self.subTest(doc=doc):
                self.assertIn('copy .env.example .env', texto)
                self.assertIn('DJANGO_SECRET_KEY', texto)
        ejemplo = (RAIZ / '.env.example').read_text(encoding='utf-8')
        self.assertRegex(ejemplo, r'(?m)^DJANGO_SECRET_KEY=$')
        self.assertIn('.env', (RAIZ / '.gitignore').read_text(encoding='utf-8').split())
        self.assertNotIn('Securizar SECRET_KEY', self.leer('DOCUMENTACION.md'))

    def test_django_axes_documentado_como_esta_configurado(self):
        import datetime
        self.assertEqual((settings.AXES_FAILURE_LIMIT, settings.AXES_COOLOFF_TIME),
                         (5, datetime.timedelta(minutes=15)))
        readme = self.leer('README.md')
        for texto in ('5 intentos fallidos', '15 minutos', 'axes_reset', 'axes_reset_username', 'axes_reset_ip'):
            with self.subTest(texto=texto):
                self.assertIn(texto, readme)
        self.assertIn('django-axes', self.leer('DOCUMENTACION.md'))

    def test_credenciales_de_demo(self):
        from core.management.commands.poblar_bd import CONTRASENAS_DEMO
        for doc in ('README.md', 'DOCUMENTACION.md'):
            texto = self.leer(doc)
            for rol, clave in CONTRASENAS_DEMO.items():
                with self.subTest(doc=doc, rol=rol):
                    self.assertIn(clave, texto)

    def test_tabla_de_permisos_coincide_con_la_matriz_probada(self):
        """Cada fila de la tabla de DOCUMENTACION se contrasta con TestM01MatrizDePermisos."""
        tabla = {}
        for linea in self.leer('DOCUMENTACION.md').split('## Roles y Permisos')[1].split('\n'):
            celdas = [c.strip() for c in linea.strip().strip('|').split('|')]
            if len(celdas) == 4 and celdas[0] not in ('Función', '') and not celdas[0].startswith('-'):
                tabla[celdas[0]] = tuple(c.startswith('✅') for c in celdas[1:])
        matriz = TestM01MatrizDePermisos.ESPERADO  # (admin, vendedor, cliente, sin_rol)
        filas = {
            'Ver catálogo y detalle de productos activos': ('lista_productos', 'detalle_producto'),
            'Crear / editar producto': ('crear_producto', 'editar_producto'),
            'Ver proveedores y su ficha': ('lista_proveedores', 'detalle_proveedor'),
            'Crear proveedor': ('crear_proveedor',),
            'Comprar producto': ('crear_venta',),
            'Ver ventas': ('lista_ventas',),
            'Ver detalle de una venta': ('detalle_venta',),
            'Ver reportes y gráficas': ('reportes',),
        }
        for fila, vistas in filas.items():
            for vista in vistas:
                with self.subTest(fila=fila, vista=vista):
                    permitido = tuple(v == 200 for v in matriz[vista][:3])
                    self.assertEqual(tabla[fila], permitido)
        self.assertEqual(tabla['Completar / cancelar una venta pendiente'], (True, True, False))

    def test_flujo_de_ventas_con_estados(self):
        from core.models import Venta
        doc = self.leer('DOCUMENTACION.md')
        self.assertEqual([e for e, _ in Venta.ESTADOS], ['pendiente', 'completada', 'cancelada'])
        for texto in ('nace `pendiente`', '**Marcar como completada**', '**Cancelar venta**',
                      '`/ventas/<pk>/estado/`', 'devuelve al stock'):
            with self.subTest(texto=texto):
                self.assertIn(texto, doc)
        self.assertEqual(reverse('cambiar_estado_venta', args=[1]), '/ventas/1/estado/')
        self.assertIn('**pendiente**', self.leer('README.md'))
