"""
Tests de regresión de la auditoría 2026-11 (AUDITORIA.md).

Cada clase cubre un hallazgo concreto (su ID aparece en el nombre o en el docstring).
"""

import importlib
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches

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
