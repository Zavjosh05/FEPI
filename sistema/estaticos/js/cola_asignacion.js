// B-05 (W-51): en «Ubicación», «Publicar en la cola de técnicos» no pide técnico; al elegir a una persona sí.
(function () {
  "use strict";
  function preparar(fs) {
    var form = fs.closest("form");
    if (!form || form.dataset.colaLista === "1") return;
    form.dataset.colaLista = "1";
    var boton = form.querySelector("button[data-texto-cola]");
    var textoAsignar = boton ? boton.textContent : "";
    function aplicar() {
      var marcado = form.querySelector("input[name=modo]:checked");
      var cola = marcado && marcado.value === "cola";
      if (boton) boton.textContent = cola ? boton.dataset.textoCola : textoAsignar;  // RU-19
      form.querySelectorAll("[data-solo-modo=tecnico]").forEach(function (bloque) {
        bloque.hidden = cola;
        bloque.querySelectorAll("select, input").forEach(function (campo) {
          campo.disabled = cola;
          if (cola) campo.removeAttribute("required"); else campo.setAttribute("required", "required");
        });
      });
    }
    form.querySelectorAll("input[name=modo]").forEach(function (r) { r.addEventListener("change", aplicar); });
    aplicar();
  }
  function iniciar() { document.querySelectorAll("[data-modo-visita]").forEach(preparar); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
  document.addEventListener("htmx:afterSettle", iniciar);
})();
