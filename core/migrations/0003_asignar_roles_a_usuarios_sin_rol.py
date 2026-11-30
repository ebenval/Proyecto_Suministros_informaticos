"""
M-07: asigna un UserRole a los usuarios que ya existían sin rol
('admin' si son superusuarios; 'cliente' en otro caso). Los nuevos
usuarios lo reciben con la señal core.signals.crear_rol_de_usuario.
"""

from django.db import migrations


def asignar_roles(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    UserRole = apps.get_model('core', 'UserRole')
    for user in User.objects.filter(role__isnull=True):
        UserRole.objects.create(user=user, role='admin' if user.is_superuser else 'cliente')


class Migration(migrations.Migration):

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('core', '0002_venta_numero_venta_32'),
    ]

    operations = [
        # Al revertir no se borra nada: no se distingue qué roles creó.
        migrations.RunPython(asignar_roles, migrations.RunPython.noop),
    ]
