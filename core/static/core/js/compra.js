/**
 * Formulario de compra: muestra precio, stock y total estimado del producto
 * elegido. Sin JS en línea (CSP, S-02): los datos llegan en el bloque JSON
 * <script id="productos-compra" type="application/json">, con el precio como
 * texto "1234.50" (sin formatos locales) y el stock como entero.
 * Los paneles se muestran u ocultan con el atributo hidden (B-14: sin estilos en línea).
 */
document.addEventListener('DOMContentLoaded', function () {
    const datos = document.getElementById('productos-compra');
    const selectProducto = document.getElementById('id_producto');
    const inputCantidad = document.querySelector('input[name="cantidad"]');
    if (!datos || !selectProducto || !inputCantidad) {
        return;
    }

    const productos = JSON.parse(datos.textContent);
    const infoPanel = document.getElementById('info-producto');
    const panelTotal = document.getElementById('panel-total');
    const infoPrecio = document.getElementById('info-precio');
    const infoStock = document.getElementById('info-stock');
    const totalEl = document.getElementById('total-estimado');

    function actualizarInfo() {
        const p = productos[selectProducto.value];
        const cantidad = parseInt(inputCantidad.value, 10) || 1;

        if (p) {
            const precio = parseFloat(p.precio);
            infoPrecio.textContent = precio.toFixed(2) + ' EUR';
            infoStock.textContent = p.stock + ' uds.';
            infoPanel.hidden = false;
            inputCantidad.max = p.stock;
            totalEl.textContent = (precio * cantidad).toFixed(2) + ' EUR';
            panelTotal.hidden = false;
        } else {
            infoPanel.hidden = true;
            panelTotal.hidden = true;
        }
    }

    selectProducto.addEventListener('change', actualizarInfo);
    inputCantidad.addEventListener('input', actualizarInfo);

    const productoParam = new URLSearchParams(window.location.search).get('producto');
    if (productoParam && productos[productoParam]) {
        selectProducto.value = productoParam;
    }
    actualizarInfo();
});
