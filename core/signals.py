"""
Señales de la aplicación core.
"""

from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import UserRole


@receiver(post_save, sender=User, dispatch_uid='core_crear_rol_de_usuario')
def crear_rol_de_usuario(sender, instance, created, raw=False, **kwargs):
    """
    M-07: todo usuario nuevo recibe un UserRole, venga de donde venga
    (registro, createsuperuser, admin de Django, shell...):
    'admin' si es superusuario y 'cliente' en otro caso.

    Solo actúa al CREAR el usuario: guardar después un usuario existente
    nunca cambia su rol. Se omite al cargar fixtures (raw=True).
    """
    if created and not raw:
        rol = 'admin' if instance.is_superuser else 'cliente'
        UserRole.objects.get_or_create(user=instance, defaults={'role': rol})
