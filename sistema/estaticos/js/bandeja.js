// Bandeja por programa (W-68): los cuadros de etapa filtran la lista y cambiar de programa quita ese filtro.
(function () {
  "use strict";
  function formulario() { return document.getElementById("filtros-bandeja"); }

  // En captura, para que el campo quede limpio antes de que HTMX arme la consulta.
  document.addEventListener("change", function (evt) {
    var f = formulario();
    if (!f || !evt.target || !f.contains(evt.target)) return;
    var campo = f.querySelector("#filtro-etapa");
    if (evt.target.name === "programa" ||
        (evt.target.name === "alcance" && (campo.value === "lista_espera" || evt.target.value === "espera"))) {
      campo.value = "";
    }
    if (evt.target.name === "estado" && evt.target.value === "lista_espera") {
      // Por atender excluye las solicitudes resueltas en el acta.
      campo.value = "";
      f.querySelector("#alcance-espera").checked = true;
    }
  }, true);

  document.addEventListener("click", function (evt) {
    var b = evt.target.closest && evt.target.closest("[data-etapa-bandeja]");
    var f = formulario();
    if (!b || !f) return;
    var campo = f.querySelector("#filtro-etapa");
    campo.value = campo.value === b.dataset.etapaBandeja ? "" : b.dataset.etapaBandeja;
    if (f.requestSubmit) f.requestSubmit(); else f.submit();
  });
})();
