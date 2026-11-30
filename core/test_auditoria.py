"""
Tests de regresión de la auditoría 2026-11 (AUDITORIA.md).

Cada clase cubre un hallazgo concreto (su ID aparece en el nombre o en el docstring).
"""

from django.conf import settings
from django.test import SimpleTestCase


class TestB13HasherRapidoEnTests(SimpleTestCase):
    """B-13: la suite debe usar un hasher rápido para no tardar ~100 s."""

    def test_hasher_rapido_activo_durante_los_tests(self):
        self.assertEqual(
            settings.PASSWORD_HASHERS[0],
            'django.contrib.auth.hashers.MD5PasswordHasher',
        )
