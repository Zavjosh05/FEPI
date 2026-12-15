// B-10 (W-51): lista de asistentes del acta del Comité (agregar y quitar integrantes; el quórum se calcula con la
// lista) y votos de la aprobación por mayoría.
(function () {
  "use strict";
  var caja = document.querySelector("[data-prueba=lista-asistentes]");
  if (caja) {
    var select = caja.querySelector("#agregar-asistente");
    var minimo = parseInt(caja.dataset.minimo || "0", 10);
    var aviso = caja.querySelector("[data-quorum]");
    var textoBase = aviso ? aviso.textContent : "";
    var filas = caja.querySelectorAll("li.asistente");
    function pintar() {
      var votan = 0, presi = false, st = false;
      filas.forEach(function (li) {
        var marcado = li.querySelector("input").checked;
        li.hidden = !marcado;
        var opcion = select.querySelector("option[value='" + li.dataset.clave + "']");
        if (opcion) opcion.hidden = marcado;
        if (marcado && li.dataset.voto === "1") votan += 1;
        if (marcado && li.dataset.clave === "presidencia") presi = true;
        if (marcado && li.dataset.clave === "secretaria_tecnica") st = true;
      });
      if (aviso) {
        var hay = votan >= minimo && presi && (st || !caja.querySelector("li[data-clave=secretaria_tecnica]"));
        aviso.textContent = textoBase + " En la lista: " + votan + " con voto. " + (hay ? "Hay quórum." : "Aún no hay quórum.");
        aviso.classList.toggle("text-success", hay);
      }
    }
    function marcar(clave, valor) {
      var input = caja.querySelector("li[data-clave='" + clave + "'] input");
      if (input) input.checked = valor;
    }
    caja.addEventListener("click", function (ev) {
      var accion = ev.target.dataset.accion;
      if (accion === "agregar-asistente" && select.value) { marcar(select.value, true); select.value = ""; }
      else if (accion === "agregar-todos") { filas.forEach(function (li) { li.querySelector("input").checked = true; }); }
      else if (accion === "quitar-asistente") { ev.target.closest("li").querySelector("input").checked = false; }
      else return;
      pintar();
    });
    filas.forEach(function (li) { li.querySelector("input").classList.add("visually-hidden"); });
    pintar();
    caja.dataset.listo = "1";  // P-90: los botones ya responden (las pruebas esperan esta marca antes de hacer clic)
  }
  var votos = document.querySelector("[data-votos]");
  if (votos) {
    var radios = document.querySelectorAll("input[name=sentido]");
    function mostrar() {
      var elegido = document.querySelector("input[name=sentido]:checked");
      votos.hidden = !(elegido && elegido.value === "mayoria");
    }
    radios.forEach(function (r) { r.addEventListener("change", mostrar); });
    mostrar();
  }
})();
