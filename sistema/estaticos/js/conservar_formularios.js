// Conserva lo capturado cuando un envío falla (D-68), en todo el sistema.
//
// Al enviar un formulario POST se guarda en este navegador (IndexedDB, solo hasta la siguiente página y a lo más
// 5 minutos) lo que la persona capturó: textos, opciones y archivos elegidos. Si la página que vuelve trae un error
// (aviso rojo, campo marcado o errores del formulario), se devuelve todo al mismo formulario para corregir solo lo
// indicado; si el envío salió bien, se borra. Nunca se guardan contraseñas, certificados (.cer), llaves privadas (.key)
// ni el token CSRF. Lo guardado lleva la cuenta que lo capturó (data-cuenta en <body>): otra cuenta no lo recupera, y se
// borra al pulsar «Salir» (U18).
// Los formularios con HTMX (filas de requisitos) se atienden en memoria: si la fila vuelve con error, se le
// regresan sus archivos. El registro de solicitudes tiene su propio envío en segundo plano (P-47) y no pasa por aquí.
(function () {
  "use strict";
  var BD = "probosque-formularios", ALMACEN = "envios", CLAVE = "ultimo", VIGENCIA_MS = 5 * 60 * 1000;
  var SELECTOR_ERROR = "#mensajes .alert-danger, .invalid-feedback, .is-invalid, .errorlist, " +
    "[data-prueba^='error'], [data-prueba^='errores']";

  function abrir() {
    return new Promise(function (ok, mal) {
      if (!window.indexedDB) { mal(new Error("sin IndexedDB")); return; }
      var r = window.indexedDB.open(BD, 1);
      r.onupgradeneeded = function () { r.result.createObjectStore(ALMACEN); };
      r.onsuccess = function () { ok(r.result); };
      r.onerror = function () { mal(r.error); };
    });
  }

  function guardar(valor) {
    return abrir().then(function (db) {
      return new Promise(function (ok, mal) {
        var tx = db.transaction(ALMACEN, "readwrite");
        tx.objectStore(ALMACEN).put(valor, CLAVE);
        tx.oncomplete = function () { db.close(); ok(); };
        tx.onerror = function () { db.close(); mal(tx.error); };
      });
    });
  }

  function cuenta() { return (document.body && document.body.dataset.cuenta) || ""; }

  function borrar() {
    return abrir().then(function (db) {
      return new Promise(function (ok) {
        var tx = db.transaction(ALMACEN, "readwrite");
        tx.objectStore(ALMACEN).clear();
        tx.oncomplete = tx.onerror = function () { db.close(); ok(); };
      });
    }).catch(function () {});
  }

  // Lee lo guardado y lo borra en la misma operación: sirve una sola vez.
  function tomar() {
    return abrir().then(function (db) {
      return new Promise(function (ok) {
        var tx = db.transaction(ALMACEN, "readwrite"), almacen = tx.objectStore(ALMACEN), lectura = almacen.get(CLAVE);
        lectura.onsuccess = function () { almacen.delete(CLAVE); };
        tx.oncomplete = function () { db.close(); ok(lectura.result || null); };
        tx.onerror = function () { db.close(); ok(null); };
      });
    }).catch(function () { return null; });
  }

  function ruta(url) {
    try { return new URL(url || window.location.href, window.location.href).pathname; } catch (e) { return ""; }
  }

  function accion(form) {
    return ruta(form.getAttribute("hx-post") || form.getAttribute("action") || window.location.href);
  }

  function sensible(el) {
    if (el.type === "password" || el.name === "csrfmiddlewaretoken") return true;
    if (el.type !== "file") return false;
    var acepta = (el.getAttribute("accept") || "").toLowerCase();
    return /\.(key|cer|crt)\b/.test(acepta) || /(^|_)(key|llave|cer|certificado)(_|$)/i.test(el.name);
  }

  function capturar(form) {
    var campos = [];
    Array.prototype.forEach.call(form.elements, function (el) {
      if (!el.name || el.disabled || sensible(el)) return;
      if (["submit", "button", "reset", "image"].indexOf(el.type) !== -1) return;
      if (el.type === "file") {
        var lista = Array.prototype.slice.call(el.files || []);
        if (lista.length) campos.push({ n: el.name, t: "archivo", v: lista });
      } else if (el.type === "checkbox" || el.type === "radio") {
        campos.push({ n: el.name, t: el.type, v: el.value, c: el.checked });
      } else if (el.tagName === "SELECT" && el.multiple) {
        campos.push({ n: el.name, t: "varios", v: Array.prototype.map.call(el.selectedOptions, function (o) { return o.value; }) });
      } else {
        campos.push({ n: el.name, t: el.type === "hidden" ? "oculto" : "valor", v: el.value });
      }
    });
    return campos;
  }

  function nombrar(form, nombre) {
    return Array.prototype.filter.call(form.elements, function (el) { return el.name === nombre; });
  }

  function restaurar(form, campos) {
    var archivosPuestos = [];
    campos.forEach(function (c) {
      var els = nombrar(form, c.n);
      if (!els.length) return;
      if (c.t === "archivo") {
        if (typeof DataTransfer === "undefined") return;
        var el = els[0], dt = new DataTransfer();
        if (el.files && el.files.length) return;   // ya trae algo: no se pisa
        c.v.forEach(function (f) { dt.items.add(f); });
        el.files = dt.files;
        archivosPuestos.push(el);
      } else if (c.t === "checkbox" || c.t === "radio") {
        els.forEach(function (el) { if (el.value === c.v) el.checked = c.c; });
      } else if (c.t === "varios") {
        Array.prototype.forEach.call(els[0].options, function (o) { o.selected = c.v.indexOf(o.value) !== -1; });
      } else if (c.t === "oculto") {
        if (!els[0].value) els[0].value = c.v;   // los ocultos que ya trae la página (estado del servidor) se respetan
      } else {
        els[0].value = c.v;
      }
    });
    // Para que el nombre del archivo y su revisión de formato (archivos.js) se actualicen.
    archivosPuestos.forEach(function (el) { el.dispatchEvent(new Event("change", { bubbles: true })); });
    return archivosPuestos.length;
  }

  function avisar(texto) {
    var cont = document.getElementById("mensajes");
    if (!cont) {
      cont = document.createElement("div");
      cont.id = "mensajes";
      cont.setAttribute("aria-live", "polite");
      cont.setAttribute("data-prueba", "mensajes-flotantes");
      (document.querySelector("main") || document.body).prepend(cont);
    }
    var aviso = document.createElement("div");
    aviso.className = "alert alert-info alert-dismissible";
    aviso.setAttribute("role", "status");
    aviso.setAttribute("data-prueba", "datos-conservados");
    aviso.textContent = texto;
    var boton = document.createElement("button");
    boton.type = "button";
    boton.className = "btn-close";
    boton.setAttribute("aria-label", "Cerrar");
    boton.addEventListener("click", function () { aviso.remove(); });
    aviso.appendChild(boton);
    cont.appendChild(aviso);
  }

  function elegible(form, envio) {
    if ((form.getAttribute("method") || "get").toLowerCase() !== "post") return false;
    if (form.hasAttribute("hx-post") || form.hasAttribute("hx-get") || form.hasAttribute("target")) return false;
    if (form.id === "formulario-registro" || form.hasAttribute("data-sin-conservar")) return false;
    if (envio && (envio.hasAttribute("formaction") || envio.hasAttribute("formtarget"))) return false;
    return true;
  }

  // Se escucha en window para correr después de los demás (confirmaciones, envíos propios): si alguno canceló el
  // envío, no se hace nada.
  window.addEventListener("submit", function (evt) {
    var form = evt.target;
    if (evt.defaultPrevented || !form || form.tagName !== "FORM") return;
    if (form.hasAttribute("data-borra-captura")) {
      // «Salir»: se borra lo que quedara en este equipo sin retrasar la salida. Si la página se cierra antes de terminar,
      // lo borra la pantalla de entrada al cargar (``tomar``).
      borrar();
      return;
    }
    if (!cuenta() || !elegible(form, evt.submitter)) return;   // sin sesión no se guarda nada en el equipo
    var mismos = Array.prototype.filter.call(document.querySelectorAll("form"), function (f) { return accion(f) === accion(form); });
    var registro = {
      t: Date.now(), cuenta: cuenta(), pagina: ruta(), accion: accion(form), indice: Math.max(0, mismos.indexOf(form)),
      campos: capturar(form),
    };
    if (!registro.campos.length) return;
    evt.preventDefault();
    var envio = evt.submitter;
    var enviar = function () {
      if (envio && envio.name) {   // el botón que se pulsó viaja con el formulario
        var oculto = document.createElement("input");
        oculto.type = "hidden"; oculto.name = envio.name; oculto.value = envio.value;
        form.appendChild(oculto);
      }
      HTMLFormElement.prototype.submit.call(form);
    };
    guardar(registro).then(enviar, enviar);
  });

  function hayError(raiz) {
    return !!(raiz || document).querySelector(SELECTOR_ERROR);
  }

  function alCargar() {
    tomar().then(function (d) {
      if (!d || Date.now() - d.t > VIGENCIA_MS || !d.cuenta || d.cuenta !== cuenta()) return;
      var aqui = ruta();
      if (aqui !== d.pagina && aqui !== d.accion) return;
      if (!hayError()) return;
      var forms = Array.prototype.filter.call(document.querySelectorAll("form"), function (f) { return accion(f) === d.accion; });
      var form = forms[d.indice] || forms[0];
      if (!form) return;
      var n = restaurar(form, d.campos);
      avisar("Se conservaron los datos" + (n ? " y los archivos" : "") + " que había capturado: corrija lo indicado y " +
        "vuelva a enviar." + (Array.prototype.some.call(form.elements, sensible) ?
        " Por seguridad, la contraseña, el certificado (.cer) y la llave privada (.key) se eligen de nuevo." : ""));
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", alCargar);
  else alCargar();

  // HTMX (filas de requisitos): si la respuesta vuelve con error, se regresan los archivos y textos a su formulario.
  var pendientes = {};
  document.addEventListener("htmx:beforeRequest", function (evt) {
    var form = evt.detail && evt.detail.elt;
    if (!form || form.tagName !== "FORM" || !form.hasAttribute("hx-post")) return;
    pendientes[accion(form)] = capturar(form);
  });
  document.addEventListener("htmx:afterSwap", function (evt) {
    var destino = evt.detail && evt.detail.target;
    if (!destino) return;
    Object.keys(pendientes).forEach(function (clave) {
      var form = null;
      var candidatos = [destino].concat(Array.prototype.slice.call(document.querySelectorAll("form[hx-post]")));
      candidatos.some(function (f) {
        if (f.tagName === "FORM" && f.hasAttribute("hx-post") && accion(f) === clave) { form = f; return true; }
        return false;
      });
      if (!form) return;
      var campos = pendientes[clave];
      delete pendientes[clave];
      var raiz = form.closest("[id]") || form.parentNode;
      if (hayError(raiz)) restaurar(form, campos);
    });
  });
})();
