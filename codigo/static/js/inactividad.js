/* ============================================================================
   Sistema Hermila — Control de inactividad de sesión (SEG-06 / RF-19)
   Cierra la sesión automáticamente tras 45 minutos consecutivos sin interacción,
   mostrando un aviso previo al usuario.
   ============================================================================ */

(function () {
  const INACTIVIDAD_MAX_MINUTOS = 45;
  const AVISO_ANTES_SEGUNDOS = 60; // muestra el aviso 1 minuto antes de cerrar

  let temporizador = null;
  let tiempoRestante = INACTIVIDAD_MAX_MINUTOS * 60;
  let avisoMostrado = false;

  const modalEl = document.getElementById('modal-inactividad');
  const contadorEl = document.getElementById('contador-inactividad');
  const btnMantener = document.getElementById('btn-mantener-sesion');
  const avisoEl = document.getElementById('aviso-inactividad');

  if (!modalEl) return; // no está en una pantalla autenticada

  const modal = new bootstrap.Modal(modalEl, { backdrop: 'static', keyboard: false });

  // Eventos que reinician el temporizador
  const eventos = ['mousedown', 'mousemove', 'keypress', 'scroll', 'touchstart', 'click'];

  function reiniciar() {
    tiempoRestante = INACTIVIDAD_MAX_MINUTOS * 60;
    avisoMostrado = false;
    if (avisoEl) avisoEl.style.display = 'none';
    if (modal) modal.hide();
    iniciarTemporizador();
  }

  function iniciarTemporizador() {
    if (temporizador) clearInterval(temporizador);
    temporizador = setInterval(() => {
      tiempoRestante--;

      // Mostrar aviso 1 minuto antes
      if (tiempoRestante <= AVISO_ANTES_SEGUNDOS && !avisoMostrado) {
        avisoMostrado = true;
        if (avisoEl) avisoEl.style.display = 'block';
        if (modal) modal.show();
        actualizarContador();
      }

      if (tiempoRestante <= 0) {
        clearInterval(temporizador);
        // Redirigir al cierre de sesión por inactividad
        window.location.href = '/accounts/logout/?inactividad=1';
      }
    }, 1000);
  }

  function actualizarContador() {
    if (!contadorEl) return;
    const min = Math.floor(tiempoRestante / 60);
    const seg = tiempoRestante % 60;
    contadorEl.textContent =
      min.toString().padStart(2, '0') + ':' + seg.toString().padStart(2, '0');
  }

  if (btnMantener) {
    btnMantener.addEventListener('click', () => {
      // Petición ligera al servidor para renovar actividad
      fetch('/sesion/actividad/', { method: 'POST', credentials: 'same-origin' })
        .then(() => reiniciar());
    });
  }

  eventos.forEach(ev => document.addEventListener(ev, reiniciar, true));

  // Arrancar al cargar
  reiniciar();
})();
