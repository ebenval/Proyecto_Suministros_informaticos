"""
B-01: en las ventas que ya existían, iva_aplicado toma el IVA de su
proveedor, que es el que usaba total_con_iva() hasta ahora. Así el total
de las ventas antiguas no cambia aunque algún proveedor no tuviera el 21 %
(la migración 0004 deja 21, el valor por defecto, en todas).

Los productos existentes se quedan con Producto.iva = 21 (decisión 3).
"""

from django.db import migrations
from django.db.models import OuterRef, Subquery


def copiar_iva_del_proveedor(apps, schema_editor):
    Venta = apps.get_model('core', 'Venta')
    Producto = apps.get_model('core', 'Producto')
    iva_proveedor = Producto.objects.filter(pk=OuterRef('producto_id')).values('proveedor__iva')[:1]
    Venta.objects.update(iva_aplicado=Subquery(iva_proveedor))


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0004_producto_iva_venta_iva_aplicado'),
    ]

    operations = [
        # Al revertir no hay nada que deshacer: 0004 elimina la columna.
        migrations.RunPython(copiar_iva_del_proveedor, migrations.RunPython.noop),
    ]
