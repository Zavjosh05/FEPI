/* Avisos y tareas de la bandeja: cada panel se pliega (<details>) y el navegador recuerda cuáles dejó abiertos la
   persona. La preferencia vive solo en este navegador; si no se puede leer, todos empiezan cerrados.
   Valor guardado: lista de claves (data-prueba de cada panel) o ["*"] para «todos abiertos». */
(function () {
  "use strict";
  var CLAVE = "probosque.avisos-abiertos";

  function leer() {
    try {
      var v = JSON.parse(window.localStorage.getItem(CLAVE) || "[]");
      return Array.isArray(v) ? v : [];
    } catch (e) {
      return [];
    }
  }

  function guardar(lista) {
    try {
      window.localStorage.setItem(CLAVE, JSON.stringify(lista));
    } catch (e) { /* sin almacenamiento: no se recuerda */ }
  }

  function iniciar() {
    var seccion = document.getElementById("avisos-bandeja");
    if (!seccion) return;
    var avisos = Array.prototype.slice.call(seccion.querySelectorAll("details.aviso-bandeja"));
    var boton = seccion.querySelector("[data-prueba=alternar-avisos]");
    var abiertos = leer();
    var todos = abiertos.indexOf("*") !== -1;

    avisos.forEach(function (d) {
      if (todos || abiertos.indexOf(d.dataset.prueba) !== -1) d.open = true;
    });

    function actualizarBoton() {
      if (!boton) return;
      var hayCerrados = avisos.some(function (d) { return !d.open; });
      boton.textContent = hayCerrados ? "Abrir todos" : "Cerrar todos";
      boton.setAttribute("aria-expanded", hayCerrados ? "false" : "true");
    }

    function recordar() {
      if (todos) return; // preferencia fija de «todos abiertos»
      guardar(avisos.filter(function (d) { return d.open; }).map(function (d) { return d.dataset.prueba; }));
    }

    avisos.forEach(function (d) {
      d.addEventListener("toggle", function () { recordar(); actualizarBoton(); });
    });

    if (boton) {
      boton.addEventListener("click", function () {
        var abrir = avisos.some(function (d) { return !d.open; });
        avisos.forEach(function (d) { d.open = abrir; });
      });
    }

    // El enlace de la tarjeta «Avisos y tareas» abre la lista si todo estaba cerrado.
    document.querySelectorAll("a[href='#avisos-bandeja']").forEach(function (a) {
      a.addEventListener("click", function () {
        if (avisos.length && avisos.every(function (d) { return !d.open; })) avisos[0].open = true;
      });
    });

    actualizarBoton();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
