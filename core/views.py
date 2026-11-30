
"""
Vistas de la aplicación core.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.db import transaction
from django.core.paginator import Paginator
from django.db.models import DecimalField, ExpressionWrapper, F, Sum, Q
from django.db.models.functions import TruncMonth
from django.http import JsonResponse
from django.utils import timezone
from django.utils.formats import date_format
import datetime                      # NUEVO: para trabajar con fechas

from .auth import requiere_rol
from .models import UserRole, Proveedor, Producto, Venta, CompraProveedor
from .forms import (
    LoginForm, RegisterForm, ProveedorForm, ProductoForm,
    VentaForm, CompraProveedorForm, VentaClienteForm
)


ELEMENTOS_POR_PAGINA = 25  # B-03


def _paginar(request, queryset):
    """
    Página pedida en ?page=N (B-03). get_page() tolera valores no numéricos
    (página 1) o fuera de rango (última página). El queryset debe tener un
    orden total para que las páginas no se solapen.
    """
    return Paginator(queryset, ELEMENTOS_POR_PAGINA).get_page(request.GET.get('page'))


def index(request):
    """Vista de inicio."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return redirect('login')


def login_view(request):
    """Vista de login."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Bienvenido {user.username}')
            return redirect('dashboard')
        else:
            messages.error(request, 'Usuario o contraseña incorrectos')
    else:
        form = LoginForm()
    
    return render(request, 'core/login.html', {'form': form})


def register_view(request):
    """Vista de registro."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()  # la señal post_save le asigna el rol 'cliente' (M-07)
            messages.success(request, 'Cuenta creada exitosamente. Inicia sesión.')
            return redirect('login')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = RegisterForm()
    
    return render(request, 'core/register.html', {'form': form})


@require_POST
def logout_view(request):
    """
    Cierra la sesión. Solo por POST con CSRF (M-11): con GET, cualquier web
    podía desconectar al usuario con un simple <img src="/logout/">.
    """
    logout(request)
    messages.success(request, 'Sesión cerrada exitosamente')
    return redirect('login')


@login_required(login_url='login')
def dashboard(request):
    """
    Dashboard principal, distinto para cada rol (B-09).
    Sin rol: solo un aviso (M-07); el resto de secciones le están vedadas.
    """
    user_role = getattr(request.user, 'role', None)
    rol = user_role.role if user_role else None

    context = {'user_role': rol}

    if rol == 'admin':
        context.update({
            'total_productos': Producto.objects.count(),
            'total_proveedores': Proveedor.objects.count(),
            'productos_bajo_stock': Producto.objects.bajo_stock().count(),
            # M-05: solo unidades de ventas completadas (sin pendientes ni canceladas)
            'ventas_totales': Venta.objects.filter(estado='completada').aggregate(Sum('cantidad'))['cantidad__sum'] or 0,
            'compras_totales': CompraProveedor.objects.filter(estado='recibida').aggregate(Sum('cantidad'))['cantidad__sum'] or 0,
        })
    elif rol == 'vendedor':
        context.update({
            'total_productos': Producto.objects.filter(activo=True).count(),
            'total_proveedores': Proveedor.objects.filter(activo=True).count(),
            'productos_bajo_stock': Producto.objects.bajo_stock().count(),
            'ventas_pendientes': Venta.objects.filter(estado='pendiente').count(),
            'ultimas_ventas': Venta.objects.select_related('producto', 'cliente')[:5],
        })
    elif rol == 'cliente':
        context.update({
            'ultimas_compras': Venta.objects.filter(cliente=request.user).select_related('producto')[:5],
        })

    return render(request, 'core/dashboard.html', context)


# PRODUCTOS

@login_required(login_url='login')
@requiere_rol('admin', 'vendedor', 'cliente')
def lista_productos(request):
    """Lista de productos. B-04: el admin puede incluir los inactivos (?inactivos=on)."""
    es_admin = request.user.role.role == 'admin'
    mostrar_inactivos = es_admin and bool(request.GET.get('inactivos'))
    productos = Producto.objects.all() if mostrar_inactivos else Producto.objects.filter(activo=True)
    
    busqueda = request.GET.get('q', '')
    if busqueda:
        productos = productos.filter(
            Q(nombre__icontains=busqueda) |
            Q(numero_referencia__icontains=busqueda)
        )
    
    categoria = request.GET.get('categoria', '')
    if categoria:
        productos = productos.filter(categoria=categoria)
    
    mostrar_bajo_stock = request.GET.get('bajo_stock', False)
    if mostrar_bajo_stock:
        productos = productos.bajo_stock()  # M-04: 90 % del mínimo
    
    productos = _paginar(request, productos.order_by('nombre', 'pk'))  # B-03

    context = {
        'productos': productos,
        'page_obj': productos,
        'busqueda': busqueda,
        'categoria': categoria,
        'categorias': Producto.CATEGORIAS,         # B-10: todas, incluida 'otros'
        'bajo_stock': bool(mostrar_bajo_stock),    # B-10: la casilla conserva su estado
        'es_admin': es_admin,
        'mostrar_inactivos': mostrar_inactivos,    # B-04
    }
    return render(request, 'core/productos/lista.html', context)


@login_required(login_url='login')
@requiere_rol('admin', 'vendedor', 'cliente')
def detalle_producto(request, pk):
    """
    Detalle de un producto. B-04: el admin ve también los inactivos (para
    revisarlos o reactivarlos); para vendedor y cliente un inactivo es 404.
    """
    productos = Producto.objects.select_related('proveedor')
    if request.user.role.role != 'admin':
        productos = productos.filter(activo=True)
    producto = get_object_or_404(productos, pk=pk)
    
    context = {
        'producto': producto,
        'margen_beneficio': producto.margen_beneficio(),
        'stock_bajo': producto.alertar_stock_bajo(),
    }
    return render(request, 'core/productos/detalle.html', context)


@login_required(login_url='login')
@requiere_rol('admin')
def crear_producto(request):
    """Crear nuevo producto (solo admin)."""
    if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES)
        if form.is_valid():
            producto = form.save()
            messages.success(request, 'Producto creado exitosamente')
            if producto.aviso_margen():
                messages.warning(request, producto.aviso_margen())  # M-08: avisa, no bloquea
            return redirect('lista_productos')
    else:
        form = ProductoForm()
    
    return render(request, 'core/productos/form.html', {'form': form, 'titulo': 'Crear Producto'})


@login_required(login_url='login')
@requiere_rol('admin')
def editar_producto(request, pk):
    """Editar producto (solo admin)."""
    producto = get_object_or_404(Producto, pk=pk)
    
    if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES, instance=producto)
        if form.is_valid():
            form.save()
            messages.success(request, 'Producto actualizado exitosamente')
            return redirect('detalle_producto', pk=producto.pk)
    else:
        form = ProductoForm(instance=producto)
    
    return render(request, 'core/productos/form.html', {'form': form, 'titulo': 'Editar Producto'})


# PROVEEDORES

@login_required(login_url='login')
@requiere_rol('admin', 'vendedor')
def lista_proveedores(request):
    """Lista de proveedores."""
    proveedores = Proveedor.objects.filter(activo=True)
    
    busqueda = request.GET.get('q', '')
    if busqueda:
        proveedores = proveedores.filter(
            Q(nombre_empresa__icontains=busqueda) |
            Q(email__icontains=busqueda)
        )
    
    proveedores = _paginar(request, proveedores.order_by('nombre_empresa', 'pk'))  # B-03

    context = {
        'proveedores': proveedores,
        'page_obj': proveedores,
        'busqueda': busqueda,
    }
    return render(request, 'core/proveedores/lista.html', context)


@login_required(login_url='login')
@requiere_rol('admin', 'vendedor')
def detalle_proveedor(request, pk):
    """Detalle de un proveedor."""
    proveedor = get_object_or_404(Proveedor, pk=pk, activo=True)
    productos = proveedor.productos.filter(activo=True)
    
    context = {
        'proveedor': proveedor,
        'productos': productos,
        'facturacion_total': proveedor.facturacion_total(),  # M-03
    }
    return render(request, 'core/proveedores/detalle.html', context)


@login_required(login_url='login')
@requiere_rol('admin')
def crear_proveedor(request):
    """Crear nuevo proveedor (solo admin)."""
    if request.method == 'POST':
        form = ProveedorForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Proveedor creado exitosamente')
            return redirect('lista_proveedores')
    else:
        form = ProveedorForm()
    
    return render(request, 'core/proveedores/form.html', {'form': form, 'titulo': 'Crear Proveedor'})


# VENTAS

@login_required(login_url='login')
@requiere_rol('admin', 'vendedor', 'cliente')
def lista_ventas(request):
    """Lista de ventas."""
    # El cliente solo ve sus compras; admin y vendedor, todas.
    if request.user.role.role == 'cliente':
        ventas = Venta.objects.filter(cliente=request.user)
    else:
        ventas = Venta.objects.all()
    
    estado = request.GET.get('estado', '')
    if estado:
        ventas = ventas.filter(estado=estado)

    # B-03: producto y cliente en la misma consulta (antes, 2 consultas por
    # fila) y 25 ventas por página.
    ventas = _paginar(request, ventas.select_related('producto', 'cliente').order_by('-fecha_venta', '-pk'))

    context = {
        'ventas': ventas,
        'page_obj': ventas,
        'estado': estado,
    }
    return render(request, 'core/ventas/lista.html', context)


# REPORTES Y ESTADÍSTICAS

def _obtener_datos_evolucion_mensual():
    """
    Unidades vendidas (ventas completadas) y compradas (compras recibidas) en
    los últimos 12 meses, incluido el actual, para la gráfica de reportes.

    B-03: una consulta por serie agrupada por mes con TruncMonth (antes, 2
    consultas por mes: 24). TruncMonth y localdate() usan la zona de Django
    (Europe/Madrid, B-11): una venta del día 1 a las 00:30 cuenta en ese mes.
    """
    hoy = timezone.localdate()
    meses = []  # [(año, mes), ...] del más antiguo al actual
    for i in range(11, -1, -1):
        mes, anio = hoy.month - i, hoy.year
        while mes <= 0:
            mes, anio = mes + 12, anio - 1
        meses.append((anio, mes))
    desde = timezone.make_aware(datetime.datetime(meses[0][0], meses[0][1], 1))

    def unidades_por_mes(queryset, campo_fecha):
        filas = (
            queryset.filter(**{f'{campo_fecha}__gte': desde})
            .annotate(mes=TruncMonth(campo_fecha))
            .values('mes')
            .annotate(total=Sum('cantidad'))
            .order_by()  # sin el ordering del modelo, que rompería la agrupación
        )
        return {(f['mes'].year, f['mes'].month): f['total'] for f in filas}

    ventas = unidades_por_mes(Venta.objects.filter(estado='completada'), 'fecha_venta')
    compras = unidades_por_mes(CompraProveedor.objects.filter(estado='recibida'), 'fecha_compra')

    # B-11: mes abreviado traducido por Django ("Ene 2025")
    etiquetas = [date_format(datetime.date(anio, mes, 1), 'M Y') for anio, mes in meses]
    datos_ventas = [int(ventas.get(m, 0)) for m in meses]
    datos_compras = [int(compras.get(m, 0)) for m in meses]
    return etiquetas, datos_ventas, datos_compras


@login_required(login_url='login')
@requiere_rol('admin')
def reportes(request):
    """Vista de reportes y estadísticas."""
    # --- Datos existentes ---
    # M-06: solo ventas completadas; unidades = Sum(cantidad) e ingresos =
    # importe neto (cantidad × precio − descuento de la venta, sin IVA).
    importe_neto = ExpressionWrapper(
        F('cantidad') * F('precio_unitario') * (100 - F('descuento_aplicado')) / 100,
        output_field=DecimalField(max_digits=14, decimal_places=2),
    )
    ventas_por_categoria = Venta.objects.filter(estado='completada').values(
        'producto__categoria'
    ).annotate(
        total=Sum('cantidad'),
        ingresos=Sum(importe_neto),
    ).order_by('-total', 'producto__categoria')

    productos_populares = Producto.objects.annotate(
        vendidas=Sum('venta__cantidad', filter=Q(venta__estado='completada'))
    ).filter(vendidas__gt=0).select_related('proveedor').order_by('-vendidas', 'nombre')[:10]
    
    productos_bajo_stock = Producto.objects.bajo_stock().select_related('proveedor')

    # --- NUEVO: datos para la gráfica de evolución mensual ---
    etiquetas, datos_ventas, datos_compras = _obtener_datos_evolucion_mensual()

    context = {
        'ventas_por_categoria': ventas_por_categoria,
        'productos_populares': productos_populares,
        'productos_bajo_stock': productos_bajo_stock,

        # B-02: la plantilla los incrusta con |json_script (JSON escapado
        # dentro de <script type="application/json">), no con JSON.parse('...|safe').
        'datos_grafica': {
            'etiquetas': etiquetas,
            'ventas': datos_ventas,
            'compras': datos_compras,
        },
    }
    return render(request, 'core/reportes.html', context)

def _productos_compra(form):
    """Datos para compra.js (S-02): precio como texto con punto decimal, sin formato local."""
    return {
        str(p.pk): {'precio': f'{p.precio_venta:.2f}', 'stock': p.stock_actual, 'nombre': p.nombre}
        for p in form.fields['producto'].queryset
    }


@login_required(login_url='login')
@requiere_rol('cliente')  # A-03: admin y vendedor no compran
def crear_venta(request):
    """
    Vista para que los clientes realicen una compra (solo rol 'cliente').
 
    Flujo completo:
    1. El cliente selecciona producto y cantidad (GET → muestra el formulario)
    2. El sistema valida stock, calcula precio y genera número de venta (POST)
    3. Se descuenta el stock del producto automáticamente
    4. Se redirige a la lista de ventas con mensaje de confirmación
    """
    form = VentaClienteForm(request.POST or None)
 
    if request.method == 'POST' and form.is_valid():
        producto = form.cleaned_data['producto']
        cantidad = form.cleaned_data['cantidad']
 
        numero_venta = Venta.generar_numero_venta()  # A-02: único aunque coincida el segundo

        # C-02: el descuento de stock y la venta van juntos o no van.
        # El UPDATE solo afecta a la fila si todavía queda stock suficiente
        # (otro cliente pudo comprar entre la validación y este punto);
        # si no la afecta, no se crea la venta y se informa en el formulario.
        with transaction.atomic():
            actualizados = Producto.objects.filter(
                pk=producto.pk, activo=True, stock_actual__gte=cantidad
            ).update(stock_actual=F('stock_actual') - cantidad)

            if actualizados:
                # El precio lo tomamos del producto — el cliente no lo elige
                venta = Venta.objects.create(
                    numero_venta=numero_venta,
                    cliente=request.user,       # usuario autenticado actual
                    producto=producto,
                    cantidad=cantidad,
                    precio_unitario=producto.precio_venta,  # precio oficial del catálogo
                    descuento_aplicado=0,       # sin descuento por defecto
                    iva_aplicado=producto.iva,  # B-01: IVA del producto, congelado
                    estado='pendiente',         # toda compra empieza como pendiente
                )

        if not actualizados:
            producto.refresh_from_db()
            if not producto.activo:
                form.add_error('producto', 'Este producto ya no está disponible.')
            else:
                form.add_error(
                    'cantidad',
                    f'Stock insuficiente: solo quedan {producto.stock_actual} unidades.'
                )
            return render(request, 'core/ventas/crear.html',
                          {'form': form, 'producto_id': None, 'productos_compra': _productos_compra(form)})

        messages.success(
            request,
            f'✓ Compra realizada. Nº pedido: {numero_venta}. '
            f'Total: {venta.total_con_iva():.2f} €'
        )
        return redirect('lista_ventas')
 
    # Pasamos al template el producto seleccionado si viene en GET
    # (útil cuando el cliente pulsa "Comprar" desde el detalle de producto)
    producto_preseleccionado = request.GET.get('producto')
 
    context = {
        'form': form,
        'producto_id': producto_preseleccionado,
        'productos_compra': _productos_compra(form),
    }
    return render(request, 'core/ventas/crear.html', context)
 
 
@login_required(login_url='login')
@requiere_rol('admin', 'vendedor', 'cliente')
def detalle_venta(request, pk):
    """
    Detalle de una venta individual.
    El cliente solo puede ver sus propias ventas.
    Admin y vendedor pueden ver cualquiera.
    """
    if request.user.role.role == 'cliente':
        # get_object_or_404 con cliente=request.user asegura que
        # un cliente no pueda ver ventas de otros usuarios
        # simplemente cambiando el pk en la URL.
        venta = get_object_or_404(Venta.objects.select_related('producto', 'cliente'), pk=pk, cliente=request.user)
    else:
        venta = get_object_or_404(Venta.objects.select_related('producto', 'cliente'), pk=pk)
 
    context = {
        'venta': venta,
        # A-05: botones de completar/cancelar (solo admin/vendedor y solo pendientes)
        'puede_cambiar_estado': (
            venta.estado == 'pendiente'
            and request.user.role.role in ('admin', 'vendedor')
        ),
    }
    return render(request, 'core/ventas/detalle.html', context)


# A-05 (decisión 1): transiciones permitidas desde 'pendiente'.
TRANSICIONES_VENTA = {
    'completada': 'Venta {numero} marcada como completada.',
    'cancelada': 'Venta {numero} cancelada: {cantidad} unidades devueltas al stock.',
}


def _devolver_stock(venta):
    """Suma al producto las unidades de una venta cancelada (en la BD, con F())."""
    Producto.objects.filter(pk=venta.producto_id).update(
        stock_actual=F('stock_actual') + venta.cantidad
    )


@login_required(login_url='login')
@requiere_rol('admin', 'vendedor')
@require_POST
def cambiar_estado_venta(request, pk):
    """
    Admin y vendedor pasan una venta pendiente a 'completada' o 'cancelada'
    (A-05). Solo por POST (con CSRF). Cancelar devuelve el stock.

    El UPDATE está condicionado a estado='pendiente' y va en la misma
    transacción que la devolución de stock: si llegan dos peticiones
    seguidas (doble clic, dos pestañas), solo la primera cambia la fila y
    devuelve el stock; la segunda no hace nada. Si la devolución falla, el
    cambio de estado se deshace.
    """
    venta = get_object_or_404(Venta, pk=pk)
    nuevo_estado = request.POST.get('estado', '')

    if nuevo_estado not in TRANSICIONES_VENTA:
        messages.error(request, 'Estado no válido. Solo se puede completar o cancelar una venta pendiente.')
        return redirect('detalle_venta', pk=venta.pk)

    with transaction.atomic():
        cambiadas = Venta.objects.filter(pk=venta.pk, estado='pendiente').update(estado=nuevo_estado)
        if cambiadas and nuevo_estado == 'cancelada':
            _devolver_stock(venta)

    if cambiadas:
        messages.success(request, TRANSICIONES_VENTA[nuevo_estado].format(
            numero=venta.numero_venta, cantidad=venta.cantidad))
    else:
        venta.refresh_from_db(fields=['estado'])
        messages.warning(
            request,
            f'La venta {venta.numero_venta} ya no está pendiente '
            f'(estado actual: {venta.get_estado_display().lower()}); no se ha modificado.'
        )
    return redirect('detalle_venta', pk=venta.pk)
