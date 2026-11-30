"""
Modelos de la aplicación core - Gestión de Suministros Informáticos.
"""

import secrets
from decimal import Decimal, ROUND_HALF_UP

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

from .imagenes import RutaAleatoria, validar_imagen_producto


CENTIMO = Decimal('0.01')

# M-08 (decisión 5): aviso, sin bloquear, cuando el precio de venta es menor que el de compra.
AVISO_VENTA_CON_PERDIDAS = 'El precio de venta es inferior al precio de compra: este producto se vende con pérdidas.'


class TimeStampedModel(models.Model):
    """
    Modelo base con timestamps para otros modelos.
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class UserRole(models.Model):
    """
    Define roles de usuario en la aplicación.

    Se crea automáticamente al crear el User (señal en core/signals.py, M-07).
    """
    ROLES_CHOICES = [
        ('admin', 'Administrador'),
        ('cliente', 'Cliente'),
        ('vendedor', 'Vendedor'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='role')
    role = models.CharField(max_length=20, choices=ROLES_CHOICES, default='cliente')
    
    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"
    
    class Meta:
        verbose_name = "Rol de Usuario"
        verbose_name_plural = "Roles de Usuarios"


class Proveedor(TimeStampedModel):
    """
    Modelo para gestionar proveedores.
    """
    nombre_empresa = models.CharField(max_length=200)
    cif = models.CharField(max_length=20, unique=True)
    telefono = models.CharField(max_length=20)
    email = models.EmailField()
    direccion = models.TextField()
    ciudad = models.CharField(max_length=100)
    codigo_postal = models.CharField(max_length=10)
    pais = models.CharField(max_length=100)
    persona_contacto = models.CharField(max_length=200)
    descuento_porcentaje = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    iva = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=21,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    activo = models.BooleanField(default=True)
    
    def __str__(self):
        return self.nombre_empresa
    
    def facturacion_total(self):
        """
        Importe total facturado por el proveedor: suma de total_con_iva()
        (bruto − descuento del proveedor + IVA) de las compras 'recibida',
        redondeada al céntimo. Las pendientes y canceladas no cuentan (M-02).
        """
        total = sum(
            (compra.total_con_iva() for compra in self.compras.filter(estado='recibida')),
            Decimal('0'),
        )
        return total.quantize(CENTIMO, rounding=ROUND_HALF_UP)

    class Meta:
        verbose_name = "Proveedor"
        verbose_name_plural = "Proveedores"
        ordering = ['nombre_empresa']


class ProductoQuerySet(models.QuerySet):
    def bajo_stock(self):
        """
        Productos activos con stock al 90 % del mínimo o menos (M-04).
        Mismo criterio que Producto.alertar_stock_bajo(); se compara
        stock × 10 <= mínimo × 9 para hacerlo con enteros, sin decimales.
        """
        return self.filter(activo=True).alias(
            stock_x10=models.F('stock_actual') * 10,
            minimo_x9=models.F('stock_minimo') * 9,
        ).filter(stock_x10__lte=models.F('minimo_x9'))


class Producto(TimeStampedModel):
    """
    Modelo para gestionar productos.
    """
    CATEGORIAS = [
        ('hardware', 'Hardware'),
        ('software', 'Software'),
        ('accesorios', 'Accesorios'),
        ('cables', 'Cables'),
        ('memorias', 'Memorias'),
        ('fuentes', 'Fuentes de Alimentación'),
        ('otros', 'Otros'),
    ]
    
    nombre = models.CharField(max_length=200)
    numero_referencia = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField()
    categoria = models.CharField(max_length=50, choices=CATEGORIAS)
    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT, related_name='productos')
    
    # M-08: sin precios negativos (validan el formulario y el admin).
    precio_compra = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    precio_venta = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    # B-01: IVA que se repercute al cliente al vender este producto (%).
    iva = models.DecimalField(
        'IVA (%)',
        max_digits=5,
        decimal_places=2,
        default=21,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    stock_actual = models.PositiveIntegerField(default=0)
    stock_minimo = models.PositiveIntegerField(default=10)
    ubicacion_almacen = models.CharField(max_length=200, blank=True)
    
    color = models.CharField(max_length=50, blank=True)
    especificaciones = models.TextField(blank=True)
    
    # M-09: JPG/PNG/WEBP verificados con Pillow, máx. 2 MB, nombre aleatorio.
    imagen = models.ImageField(
        upload_to=RutaAleatoria('productos'),
        validators=[validar_imagen_producto],
        blank=True,
        null=True,
        help_text='JPG, PNG o WEBP; máximo 2 MB.',
    )
    activo = models.BooleanField(default=True)

    objects = ProductoQuerySet.as_manager()
    
    def __str__(self):
        return f"{self.nombre} ({self.numero_referencia})"
    
    def alertar_stock_bajo(self):
        """Devuelve True si el stock está al 90% o menos del stock mínimo.
        Mismo criterio que Producto.objects.bajo_stock() (M-04)."""
        return self.stock_actual * 10 <= self.stock_minimo * 9
    
    def aviso_margen(self):
        """M-08: texto de aviso si se vende por debajo del precio de compra; '' si no."""
        if self.precio_venta is not None and self.precio_compra is not None \
                and self.precio_venta < self.precio_compra:
            return AVISO_VENTA_CON_PERDIDAS
        return ''

    def margen_beneficio(self):
        """Calcula el margen de beneficio en porcentaje."""
        if self.precio_compra == 0:
            return 0
        return ((self.precio_venta - self.precio_compra) / self.precio_compra) * 100
    
    class Meta:
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        ordering = ['nombre']
        indexes = [
            models.Index(fields=['numero_referencia']),
            models.Index(fields=['categoria']),
        ]


class Venta(TimeStampedModel):
    """
    Modelo para registrar ventas.
    """
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('completada', 'Completada'),
        ('cancelada', 'Cancelada'),
    ]
    
    # A-02: VEN-AAAAMMDD-HHMMSS-XXXXXX (26 caracteres); ver generar_numero_venta().
    numero_venta = models.CharField(max_length=32, unique=True)
    cliente = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='ventas')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    
    cantidad = models.PositiveIntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    
    descuento_aplicado = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    
    # B-01: IVA del producto en el momento de la venta. Se congela para que
    # cambiar después el IVA del producto (o del proveedor) no altere ventas hechas.
    iva_aplicado = models.DecimalField(
        'IVA aplicado (%)',
        max_digits=5,
        decimal_places=2,
        default=21,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    fecha_venta = models.DateTimeField(auto_now_add=True)
    
    @staticmethod
    def generar_numero_venta():
        """
        A-02: fecha y hora + 6 caracteres hexadecimales aleatorios.
        Con solo la hora (resolución de 1 s), dos compras en el mismo
        segundo chocaban con la restricción UNIQUE.
        """
        # B-11: fecha y hora locales (Europe/Madrid), no UTC.
        return f"VEN-{timezone.localtime():%Y%m%d-%H%M%S}-{secrets.token_hex(3).upper()}"

    def total_bruto(self):
        return self.cantidad * self.precio_unitario
    
    def total_descuento(self):
        return (self.total_bruto() * self.descuento_aplicado) / 100
    
    def total_neto(self):
        return self.total_bruto() - self.total_descuento()
    
    def importe_iva(self):
        """Cuota de IVA de la venta (sobre el total neto), con el IVA guardado en la venta."""
        return (self.total_neto() * self.iva_aplicado) / 100

    def total_con_iva(self):
        return self.total_neto() + self.importe_iva()
    
    def __str__(self):
        return f"Venta {self.numero_venta} - {self.producto.nombre}"
    
    class Meta:
        verbose_name = "Venta"
        verbose_name_plural = "Ventas"
        ordering = ['-fecha_venta']


class CompraProveedor(TimeStampedModel):
    """
    Modelo para registrar compras a proveedores.
    """
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('recibida', 'Recibida'),
        ('cancelada', 'Cancelada'),
    ]
    
    numero_factura = models.CharField(max_length=50, unique=True)
    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT, related_name='compras')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    
    cantidad = models.PositiveIntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    fecha_compra = models.DateTimeField(auto_now_add=True)
    fecha_recepcion = models.DateTimeField(null=True, blank=True)
    
    def total_bruto(self):
        return self.cantidad * self.precio_unitario
    
    def total_descuento(self):
        return (self.total_bruto() * self.proveedor.descuento_porcentaje) / 100
    
    def total_neto(self):
        return self.total_bruto() - self.total_descuento()
    
    def total_con_iva(self):
        iva = (self.total_neto() * self.proveedor.iva) / 100
        return self.total_neto() + iva
    
    def __str__(self):
        return f"Compra {self.numero_factura} - {self.proveedor.nombre_empresa}"
    
    class Meta:
        verbose_name = "Compra a Proveedor"
        verbose_name_plural = "Compras a Proveedores"
        ordering = ['-fecha_compra']
