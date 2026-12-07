// Avisos del sistema (mensajes de Django) como notificaciones flotantes: se ven aunque la persona esté abajo en la
// página (P-48). Los de éxito o información se ocultan solos a los 10 s (no mientras el cursor o el foco están
// encima); los errores y advertencias se quedan hasta que se cierran. No depende de Bootstrap (el portal no lo carga).
(function () {
  "use strict";
  var ESPERA_MS = 10000;

  function cerrar(aviso) {
    if (!aviso.parentNode) return;
    aviso.classList.add("mensaje-saliendo");
    setTimeout(function () {
      var cont = aviso.parentNode;
      if (cont) cont.removeChild(aviso);
      if (cont && !cont.querySelector(".alert")) cont.remove();
    }, 200);
  }

  function preparar(aviso) {
    var boton = aviso.querySelector(".btn-close");
    if (!boton) {
      boton = document.createElement("button");
      boton.type = "button";
      boton.className = "btn-close";
      boton.setAttribute("aria-label", "Cerrar");
      aviso.classList.add("alert-dismissible");
      aviso.appendChild(boton);
    }
    boton.removeAttribute("data-bs-dismiss");
    boton.addEventListener("click", function () { cerrar(aviso); });
    var temporal = aviso.classList.contains("alert-success") || aviso.classList.contains("alert-info");
    if (!temporal) return;
    var reloj = null;
    function programar() { reloj = setTimeout(function () { cerrar(aviso); }, ESPERA_MS); }
    function pausar() { clearTimeout(reloj); }
    aviso.addEventListener("mouseenter", pausar);
    aviso.addEventListener("focusin", pausar);
    aviso.addEventListener("mouseleave", programar);
    aviso.addEventListener("focusout", programar);
    programar();
  }

  function iniciar() {
    var cont = document.getElementById("mensajes");
    if (!cont) return;
    Array.prototype.forEach.call(cont.querySelectorAll(".alert"), preparar);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
