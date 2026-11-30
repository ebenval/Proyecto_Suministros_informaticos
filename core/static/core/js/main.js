/**
 * JavaScript común a todas las páginas (se carga desde base.html).
 *
 * Sin JS en línea: la CSP (S-02) no permite <script> con código ni
 * atributos onclick=/onsubmit=, así que el comportamiento se engancha aquí.
 */

/**
 * Confirmación genérica: cualquier formulario con data-confirm="texto" pide
 * confirmación antes de enviarse; si el usuario cancela, no se envía.
 *
 *   <form method="post" action="..." data-confirm="¿Seguro que...?">
 *
 * Se escucha en el documento (delegación), así que vale también para
 * formularios añadidos después de cargar la página.
 */
document.addEventListener('submit', function (evento) {
    const formulario = evento.target.closest('form[data-confirm]');
    if (formulario && !window.confirm(formulario.dataset.confirm)) {
        evento.preventDefault();
    }
});
