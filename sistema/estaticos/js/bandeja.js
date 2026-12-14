// Bandeja por programa (W-68): los cuadros de etapa filtran la lista y cambiar de programa quita ese filtro.
(function () {
  "use strict";
  function formulario() { return document.getElementById("filtros-bandeja"); }

  // En captura, para que el campo quede limpio antes de que HTMX arme la consulta.
  document.addEventListener("change", function (evt) {
    var f = formulario();
    if (f && evt.target && evt.target.name === "programa" && f.contains(evt.target)) {
      f.querySelector("#filtro-etapa").value = "";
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
