/* ============================================================================
   Sistema Hermila — Ventanas modales de confirmación explícita (RF-16)
   Toda actualización de expediente, cambio de estado, resolución de alerta
   o acción directiva debe presentar un resumen previo y requerir
   confirmación explícita antes de confirmar la transacción en BD.
   ============================================================================ */

(function () {
  const modalEl = document.getElementById('modal-confirmacion');
  if (!modalEl) return;

  const modal = new bootstrap.Modal(modalEl, { backdrop: 'static', keyboard: false });
  const listaCambios = document.getElementById('lista-cambios');
  const btnConfirmar = document.getElementById('btn-confirmar-cambio');
  const formulario = document.getElementById('formulario-confirmar');

  let accionPendiente = null; // función a ejecutar al confirmar

  // Abrir modal de confirmación con resumen de campos modificados
  window.abrirConfirmacion = function (campos, accion) {
    if (!listaCambios || !btnConfirmar) return;
    listaCambios.innerHTML = '';
    campos.forEach(c => {
      const li = document.createElement('li');
      li.className = 'list-group-item';
      li.innerHTML = '<strong>' + escapeHtml(c.campo) + '</strong>: ' +
        '<span class="text-muted">' + escapeHtml(c.antes || '—') + '</span>' +
        ' → <span class="text-dark fw-bold">' + escapeHtml(c.despues || '—') + '</span>';
      listaCambios.appendChild(li);
    });
    accionPendiente = accion;
    modal.show();
  };

  if (btnConfirmar) {
    btnConfirmar.addEventListener('click', function () {
      modal.hide();
      if (typeof accionPendiente === 'function') {
        accionPendiente();
      } else if (formulario) {
        formulario.submit();
      }
    });
  }

  function escapeHtml(texto) {
    if (!texto) return '';
    const div = document.createElement('div');
    div.textContent = texto;
    return div.innerHTML;
  }
})();
