/**
 * Gráfica de evolución mensual de reportes (Chart.js).
 * Sin JS en línea (CSP, S-02): los datos llegan en el bloque JSON
 * <script id="datos-grafica" type="application/json"> (B-02).
 */
document.addEventListener('DOMContentLoaded', function () {
    // B-02: datos leídos del bloque JSON escapado por Django (json_script)
    const datosGrafica = JSON.parse(document.getElementById('datos-grafica').textContent);
    const etiquetas    = datosGrafica.etiquetas;
    const datosVentas  = datosGrafica.ventas;
    const datosCompras = datosGrafica.compras;

    const ctx = document.getElementById('graficaEvolucion').getContext('2d');

    new Chart(ctx, {
        type: 'line',
        data: {
            labels: etiquetas,
            datasets: [
                {
                    label: 'Ventas (unidades)',
                    data: datosVentas,
                    borderColor: '#7F77DD',
                    backgroundColor: 'rgba(127, 119, 221, 0.1)',
                    borderWidth: 2,
                    pointBackgroundColor: '#7F77DD',
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    tension: 0.3,
                    fill: true
                },
                {
                    label: 'Compras a proveedores (unidades)',
                    data: datosCompras,
                    borderColor: '#1D9E75',
                    backgroundColor: 'rgba(29, 158, 117, 0.1)',
                    borderWidth: 2,
                    pointBackgroundColor: '#1D9E75',
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    tension: 0.3,
                    fill: true
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'top',
                    labels: {
                        usePointStyle: true,
                        padding: 20,
                        font: { size: 13 }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.dataset.label + ': ' + context.parsed.y + ' uds.';
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { font: { size: 12 } }
                },
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1,
                        font: { size: 12 },
                        callback: function(value) {
                            return Number.isInteger(value) ? value : null;
                        }
                    },
                    grid: { color: 'rgba(0,0,0,0.05)' }
                }
            }
        }
    });
});
