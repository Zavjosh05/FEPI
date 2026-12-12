// U22 · Portal: el envío muestra «Periodo que reporta» solo para el reporte mensual y «Fecha del hecho» solo para lo
// que la pide, con la etiqueta de ese documento. Sin JavaScript se ven los dos campos y el servidor valida igual.
(function () {
  "use strict";
  var datos = document.getElementById("tipos-envio-portal");
  var form = document.getElementById("form-envio-portal");
  if (!datos || !form) return;
  var tipos = JSON.parse(datos.textContent);
  var selector = form.querySelector("[name=tipo]");
  var periodo = form.querySelector("[data-segun-tipo=periodo]");
  var fecha = form.querySelector("[data-segun-tipo=fecha_hecho]");
  var etiquetaFecha = fecha && fecha.querySelector("label");
  var textoOriginal = etiquetaFecha ? etiquetaFecha.textContent : "";

  function mostrar(bloque, visible) {
    if (!bloque) return;
    bloque.hidden = !visible;
    bloque.querySelectorAll("input, select").forEach(function (campo) { campo.disabled = !visible; });
  }

  function actualizar() {
    var t = tipos[selector.value] || {};
    mostrar(periodo, !!t.periodo);
    mostrar(fecha, !!t.fecha_hecho);
    if (etiquetaFecha) etiquetaFecha.textContent = t.fecha_hecho || textoOriginal;
  }

  selector.addEventListener("change", actualizar);
  actualizar();
})();
