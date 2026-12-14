// La Dirección puede devolver faltantes aunque todavía esté cotejando el folio anterior.
(() => {
  const form = document.getElementById("revision-direccion");
  const checks = [...form.querySelectorAll(".marca-faltante")];
  const aviso = form.querySelector("button[value=faltantes]");
  const validar = form.querySelector("button[value=validar]");
  const ir = document.getElementById("ir-observacion");
  const folio = document.getElementById("cotejo-resultado");
  let primero;

  function actualizar() {
    const total = checks.filter(c => c.checked).length;
    let pendientes = 0;
    primero = null;
    for (const c of checks) {
      const obs = document.getElementById(c.dataset.obs);
      const motivo = document.getElementById("acepta-" + c.value);
      obs.classList.toggle("d-none", !c.checked);
      obs.classList.toggle("border-warning", c.checked);
      form.querySelector('[data-sin-obs="' + c.value + '"]').classList.toggle("d-none", c.checked);
      // En las observaciones automáticas el servicio toma el motivo de las reglas.
      obs.required = c.checked && !c.hasAttribute("onclick");
      if (motivo) {
        motivo.disabled = c.checked;
        motivo.required = !c.checked;
      }
      const campo = c.checked ? obs : motivo;
      if (campo?.required && !campo.value.trim()) {
        pendientes++;
        primero ||= campo;
      }
    }
    document.getElementById("bloque-obs-generales").classList.toggle("d-none", !total);
    aviso.hidden = !total;
    validar.hidden = !!total;
    validar.disabled = !!folio || !!total;
    if (!total && folio) primero ||= folio;
    ir.hidden = !primero;
    document.getElementById("resumen-revision").textContent = [
      "Faltantes marcados · " + total,
      total ? "Emita el aviso antes de validar." : "",
      pendientes ? "Observaciones o motivos por completar · " + pendientes : "",
      !total && folio ? "Antes de validar, resuelva el folio anterior." : "",
      !total && !primero ? "Puede validar el expediente." : "",
    ].filter(Boolean).join("  ");
  }
  ir.addEventListener("click", () => primero?.focus());
  form.addEventListener("input", actualizar);
  form.addEventListener("submit", event => {
    actualizar();
    if (primero) {
      event.preventDefault();
      primero.focus();
    }
  });
  window.addEventListener("pageshow", actualizar);
  actualizar();
  document.getElementById("guia-revision").hidden = false;
})();
