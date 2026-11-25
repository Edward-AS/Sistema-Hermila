/* ============================================================================
   Sistema Hermila — Validación dinámica de catálogos estandarizados (RF-13 / RN-28 / RN-46)
   - Campos de selección cerrada (no texto libre como selección principal).
   - "No especificado / Por determinar" es mutuamente excluyente en Tipo de violencia.
   - Campo "Información adicional" obligatorio cuando se selecciona opciones
     con contexto obligatorio (Otro, Familiar, Conocido, Otra relación, etc.).
   ============================================================================ */

(function () {
  const OPCIONES_CON_ADICIONAL_OBLIGATORIO = [
    'Otro',
    'Familiar',
    'Conocido',
    'Otra relación',
    'Conclusión del seguimiento',
    'Otra circunstancia',
    'La institución indicó alguna situación',
  ];

  const CAMPO_VIOLENCIA = 'tipo_violencia';
  const OPCION_NO_ESPECIFICADO = 'No especificado / Por determinar';

  // --- 1. Mostrar/ocultar campo de información adicional según selección ---
  function configurarCampoAdicional(selectId, adicionalId) {
    const select = document.getElementById(selectId);
    const adicional = document.getElementById(adicionalId);
    if (!select || !adicional) return;

    function evaluar() {
      const valor = select.value;
      const requiere = OPCIONES_CON_ADICIONAL_OBLIGATORIO.includes(valor);
      adicional.classList.toggle('mostrar', requiere);
      if (requiere) {
        adicional.setAttribute('required', 'required');
        adicional.placeholder = 'Especifique el contexto adicional (obligatorio para esta opción)';
      } else {
        adicional.removeAttribute('required');
      }
    }

    select.addEventListener('change', evaluar);
    // También para checkboxes múltiples (tipo de violencia, atención, canalización)
    if (select.type === 'checkbox-multiple' || select.multiple) {
      select.querySelectorAll('input').forEach(chk => chk.addEventListener('change', evaluar));
    }
    evaluar();
  }

  // Inicializar todos los pares select → adicional en el formulario
  document.querySelectorAll('[data-catalogo-adicional]').forEach(el => {
    const selectId = el.dataset.catalogoAdicional;
    const adicionalId = el.id + '_adicional';
    configurarCampoAdicional(selectId, adicionalId);
  });

  // --- 2. Exclusión mutua: "No especificado / Por determinar" en Tipo de violencia ---
  const violenciaCheckboxes = document.querySelectorAll('input[name="tipo_violencia"]');
  if (violenciaCheckboxes.length) {
    const chkNoEspecificado = document.querySelector('input[name="tipo_violencia"][value="' + OPCION_NO_ESPECIFICADO + '"]');
    const otrosChks = Array.from(violenciaCheckboxes).filter(c => c.value !== OPCION_NO_ESPECIFICADO);

    function desmarcarExcluyentes() {
      if (chkNoEspecificado.checked) {
        otrosChks.forEach(c => { c.checked = false; });
      }
    }

    function desmarcarNoEspecificado() {
      if (otrosChks.some(c => c.checked)) {
        chkNoEspecificado.checked = false;
      }
    }

    chkNoEspecificado.addEventListener('change', desmarcarExcluyentes);
    otrosChks.forEach(c => c.addEventListener('change', desmarcarNoEspecificado));
  }

  // --- 3. Evitar texto libre como selección principal (solo opciones del catálogo) ---
  document.querySelectorAll('select.catalogo-cerrado').forEach(select => {
    select.addEventListener('change', function () {
      if (!this.value) {
        this.classList.add('is-invalid');
      } else {
        this.classList.remove('is-invalid');
      }
    });
  });

})();
