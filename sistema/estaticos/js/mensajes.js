// Avisos del sistema (mensajes de Django) como notificaciones flotantes (P-48) y componente único de
// errores de formulario con resumen, enlaces, aria-invalid/aria-describedby y foco al primer campo con error (Paso 15).
// Los avisos de éxito o información se ocultan solos a los 10 s; los errores y advertencias se quedan hasta cerrarlos.
(function () {
  "use strict";
  var ESPERA_MS = 10000;
  var seqId = 1;

  function cerrar(aviso) {
    var cont = aviso && aviso.parentNode;
    if (!cont) return;
    cont.classList.add("mensajes-cerrando");
    aviso.classList.add("mensaje-saliendo");
    setTimeout(function () {
      if (aviso.parentNode === cont) cont.removeChild(aviso);
      if (!cont.querySelector(".alert")) {
        cont.remove();
      } else {
        cont.classList.remove("mensajes-cerrando");
      }
    }, 200);
  }

  function obtenerContenedor() {
    var cont = document.getElementById("mensajes");
    if (!cont) {
      cont = document.createElement("div");
      cont.id = "mensajes";
      cont.setAttribute("aria-live", "polite");
      cont.setAttribute("data-prueba", "mensajes-flotantes");
      var main = document.querySelector("main") || document.body;
      main.prepend(cont);
    }
    return cont;
  }

  function preparar(aviso) {
    if (aviso.dataset.mensajeListo === "1") return;
    aviso.dataset.mensajeListo = "1";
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

  function abrirContenedoresOcultos(el) {
    if (!el) return;
    // Un formulario por pasos (registro) muestra primero la parte que contiene el campo.
    el.dispatchEvent(new CustomEvent("probosque:mostrar-campo", { bubbles: true }));
    var nodo = el.parentElement;
    while (nodo && nodo !== document.body) {
      if (nodo.tagName === "DETAILS" && !nodo.open) {
        nodo.open = true;
      }
      if (nodo.classList && nodo.classList.contains("collapse") && !nodo.classList.contains("show")) {
        nodo.classList.add("show");
      }
      if (nodo.classList && nodo.classList.contains("tab-pane") && !nodo.classList.contains("active")) {
        var tabBtn = nodo.id && document.querySelector('[data-bs-target="#' + nodo.id + '"], [href="#' + nodo.id + '"]');
        if (tabBtn && window.bootstrap && window.bootstrap.Tab) {
          window.bootstrap.Tab.getOrCreateInstance(tabBtn).show();
        } else {
          nodo.classList.add("show", "active");
        }
      }
      nodo = nodo.parentElement;
    }
  }

  function irACampo(el) {
    if (!el) return;
    abrirContenedoresOcultos(el);
    var destino = el;
    // Si es un input[type=file] oculto por archivos.js, enfocar su botón visible
    if (el.type === "file" && el.classList.contains("d-none") && el.parentElement) {
      var btn = el.parentElement.querySelector("button");
      if (btn) destino = btn;
    }
    document.querySelectorAll(".campo-error-resaltado").forEach(function (prev) {
      prev.classList.remove("campo-error-resaltado");
    });
    destino.classList.add("campo-error-resaltado");
    try {
      destino.scrollIntoView({ behavior: "smooth", block: "center" });
    } catch (e) {}
    try {
      destino.focus({ preventScroll: true });
    } catch (e) {
      try { destino.focus(); } catch (e2) {}
    }
  }

  function ordenarPorPosicionDom(items) {
    return items
      .map(function (it, idx) { return { it: it, idx: idx }; })
      .sort(function (a, b) {
        var ca = a.it.campo;
        var cb = b.it.campo;
        if (ca && cb && ca !== cb && typeof ca.compareDocumentPosition === "function") {
          var pos = ca.compareDocumentPosition(cb);
          if (pos & Node.DOCUMENT_POSITION_FOLLOWING) return -1;
          if (pos & Node.DOCUMENT_POSITION_PRECEDING) return 1;
        }
        if (ca && !cb) return -1;
        if (!ca && cb) return 1;
        return a.idx - b.idx;
      })
      .map(function (x) { return x.it; });
  }

  function escaparSelector(valor) {
    if (window.CSS && typeof window.CSS.escape === "function") return window.CSS.escape(valor);
    return String(valor).replace(/["\\]/g, "\\$&");
  }

  function etiquetaDe(form, campo, nombre, mapa) {
    if (mapa && mapa[nombre]) return mapa[nombre];
    if (campo && campo.id) {
      var lbl = form.querySelector('label[for="' + escaparSelector(campo.id) + '"]');
      if (lbl) return lbl.textContent.replace(/\s*\*\s*$/, "").trim();
    }
    return nombre || "Campo";
  }

  function limpiarErroresFormulario(form) {
    if (!form) return;
    form.querySelectorAll("[data-error-ajax='1']").forEach(function (el) { el.remove(); });
    form.querySelectorAll(".is-invalid").forEach(function (el) {
      el.classList.remove("is-invalid");
      el.removeAttribute("aria-invalid");
      if (el.dataset.ariaDescribedbyError) {
        el.removeAttribute("aria-describedby");
        delete el.dataset.ariaDescribedbyError;
      }
    });
    var prev = document.querySelector("#mensajes [data-prueba='aviso-flotante-errores']");
    if (prev) prev.remove();
  }

  function mostrarResumenFlotante(items, nota) {
    var cont = obtenerContenedor();
    var prev = cont.querySelector("[data-prueba='aviso-flotante-errores']");
    if (prev) prev.remove();
    if (!items.length) return null;

    var aviso = document.createElement("div");
    aviso.className = "alert alert-danger alert-dismissible fade show shadow";
    aviso.setAttribute("role", "alert");
    aviso.setAttribute("data-prueba", "aviso-flotante-errores");

    var titulo = document.createElement("div");
    titulo.className = "fw-semibold mb-1";
    titulo.textContent = items.length === 1
      ? "Hay 1 dato por corregir:"
      : "Hay " + items.length + " datos por corregir:";
    aviso.appendChild(titulo);

    var ordenados = ordenarPorPosicionDom(items);
    var camposUnicos = [];
    ordenados.forEach(function (it) {
      if (it.campo && camposUnicos.indexOf(it.campo) === -1) camposUnicos.push(it.campo);
    });
    var indiceActual = 0;

    var ul = document.createElement("ul");
    ul.className = "mb-0 ps-3 small";
    var contadorEl = null;

    function actualizarContador() {
      if (contadorEl && camposUnicos.length) {
        contadorEl.textContent = "Error " + (indiceActual + 1) + " de " + camposUnicos.length;
      }
    }

    ordenados.forEach(function (it) {
      var li = document.createElement("li");
      if (it.campo) {
        var a = document.createElement("a");
        a.href = "#" + (it.campo.id || "");
        a.className = "alert-link";
        a.textContent = it.texto;
        a.addEventListener("click", function (ev) {
          ev.preventDefault();
          var pos = camposUnicos.indexOf(it.campo);
          if (pos !== -1) indiceActual = pos;
          actualizarContador();
          irACampo(it.campo);
        });
        li.appendChild(a);
      } else {
        li.textContent = it.texto;
      }
      ul.appendChild(li);
    });
    aviso.appendChild(ul);

    if (camposUnicos.length >= 2) {
      var barra = document.createElement("div");
      barra.className = "d-flex justify-content-between align-items-center gap-2 mt-2";
      contadorEl = document.createElement("span");
      contadorEl.className = "small";
      contadorEl.setAttribute("data-prueba", "contador-errores");
      var btnSig = document.createElement("button");
      btnSig.type = "button";
      btnSig.className = "btn btn-sm btn-outline-danger py-0 px-2";
      btnSig.setAttribute("data-prueba", "boton-siguiente-error");
      btnSig.textContent = "Siguiente error";
      btnSig.addEventListener("click", function () {
        indiceActual = (indiceActual + 1) % camposUnicos.length;
        actualizarContador();
        irACampo(camposUnicos[indiceActual]);
      });
      actualizarContador();
      barra.appendChild(contadorEl);
      barra.appendChild(btnSig);
      aviso.appendChild(barra);
    }

    if (nota) {
      var pie = document.createElement("div");
      pie.className = "small mt-1 mb-0";
      pie.textContent = nota;
      aviso.appendChild(pie);
    }

    cont.prepend(aviso);
    preparar(aviso);
    return aviso;
  }

  function marcarCampo(campo, mensajes) {
    if (!campo) return;
    campo.classList.add("is-invalid");
    campo.setAttribute("aria-invalid", "true");
    var ids = [];
    var punto = campo.type === "file" && campo.parentElement && campo.parentElement.classList.contains("input-group")
      ? campo.parentElement
      : campo;
    mensajes.forEach(function (m) {
      var fb = document.createElement("div");
      fb.className = "invalid-feedback d-block";
      fb.dataset.errorAjax = "1";
      fb.setAttribute("role", "alert");
      var fbId = "err-" + (campo.name || "campo") + "-" + (seqId++);
      fb.id = fbId;
      if (campo.name) fb.dataset.prueba = "error-" + campo.name;
      fb.textContent = m;
      punto.insertAdjacentElement("afterend", fb);
      punto = fb;
      ids.push(fbId);
    });
    if (ids.length) {
      campo.setAttribute("aria-describedby", ids.join(" "));
      campo.dataset.ariaDescribedbyError = "1";
    }
  }

  function mostrarErroresFormulario(form, data) {
    limpiarErroresFormulario(form);
    var nonField = Array.isArray(data.non_field_errors) ? data.non_field_errors : [];
    var fieldErrors = data.field_errors && typeof data.field_errors === "object" ? data.field_errors : {};
    var fieldLabels = data.field_labels && typeof data.field_labels === "object" ? data.field_labels : {};

    var items = [];
    var primerCampo = null;

    Object.keys(fieldErrors).forEach(function (nombre) {
      var msgs = Array.isArray(fieldErrors[nombre]) ? fieldErrors[nombre] : [String(fieldErrors[nombre])];
      var campo = form.querySelector('[name="' + escaparSelector(nombre) + '"]');
      var etiqueta = etiquetaDe(form, campo, nombre, fieldLabels);
      if (campo) {
        marcarCampo(campo, msgs);
      }
      msgs.forEach(function (m) {
        items.push({ campo: campo, texto: campo ? etiqueta + ": " + m : m });
      });
    });

    nonField.forEach(function (m) {
      items.push({ campo: null, texto: String(m) });
    });

    items = ordenarPorPosicionDom(items);
    for (var i = 0; i < items.length; i++) {
      if (items[i].campo) {
        primerCampo = items[i].campo;
        break;
      }
    }

    mostrarResumenFlotante(items, data.nota || "");
    if (primerCampo) irACampo(primerCampo);
    return { items: items, primerCampo: primerCampo };
  }

  // Detecta errores renderizados por Django al cargar cualquier formulario del sistema o portal
  function enlazarErroresServidor() {
    var items = [];
    var primerCampo = null;
    document.querySelectorAll("form").forEach(function (form) {
      form.querySelectorAll(".is-invalid, [aria-invalid='true']").forEach(function (campo) {
        campo.classList.add("is-invalid");
        campo.setAttribute("aria-invalid", "true");
        if (!primerCampo) primerCampo = campo;
        var fb = campo.parentElement && campo.parentElement.querySelector(".invalid-feedback, .text-danger");
        var textoErr = fb ? fb.textContent.trim() : "Revise este dato.";
        if (fb && !fb.id) {
          fb.id = "err-srv-" + (seqId++);
          campo.setAttribute("aria-describedby", fb.id);
        }
        items.push({ campo: campo, texto: etiquetaDe(form, campo, campo.name) + ": " + textoErr });
      });
    });
    if (items.length) {
      items = ordenarPorPosicionDom(items);
      for (var j = 0; j < items.length; j++) {
        if (items[j].campo) {
          primerCampo = items[j].campo;
          break;
        }
      }
      if (!document.querySelector("#mensajes .alert-danger")) {
        mostrarResumenFlotante(items, "");
      }
      if (primerCampo) irACampo(primerCampo);
    }
  }

  // Validación en el navegador antes de enviar en formularios sin novalidate (distintos al registro AJAX)
  document.addEventListener("submit", function (evt) {
    var form = evt.target;
    if (!form || form.tagName !== "FORM" || form.noValidate || form.id === "formulario-registro") return;
    if (typeof form.checkValidity === "function" && !form.checkValidity()) {
      evt.preventDefault();
      var fieldErrors = {};
      Array.prototype.forEach.call(form.elements, function (el) {
        if (el.name && el.willValidate && !el.validity.valid) {
          fieldErrors[el.name] = [el.validationMessage || "Dato no válido."];
        }
      });
      mostrarErroresFormulario(form, { field_errors: fieldErrors, non_field_errors: [] });
    }
  }, true);

  // Paso 22 (Punto 23): mostrar y exigir campo de comentario solo en estados no aprobados.
  function sincronizarComentario(selectEl, limpiarSiOculto) {
    var estados = (selectEl.dataset.comentarioEstados || "")
      .split(",")
      .map(function (s) { return s.trim(); })
      .filter(Boolean);
    var selector = selectEl.dataset.comentarioObjetivo;
    var campo = selector ? document.querySelector(selector) : null;
    if (!campo) {
      var cont = selectEl.closest("form, tr, .border");
      if (cont) campo = cont.querySelector("[data-comentario-campo]");
    }
    if (!campo) return;
    var mostrar = estados.indexOf(selectEl.value) !== -1;
    campo.classList.toggle("d-none", !mostrar);
    campo.required = mostrar;
    if (!mostrar && limpiarSiOculto) {
      campo.value = "";
    }
  }

  function enlazarComentariosCondicionales(raiz) {
    var scope = raiz && raiz.querySelectorAll ? raiz : document;
    scope.querySelectorAll("select[data-comentario-estados]").forEach(function (sel) {
      if (sel.dataset.comentarioListo === "1") {
        sincronizarComentario(sel, false);
        return;
      }
      sel.dataset.comentarioListo = "1";
      sincronizarComentario(sel, false);
      sel.addEventListener("change", function () {
        sincronizarComentario(sel, true);
      });
    });
  }

  function sincronizarAvisoRequisito(form) {
    var sel = form.querySelector('select[name="estado"]');
    var inp = form.querySelector('input[type="file"][name="archivo"]');
    var enPb = form.querySelector('input[name="en_archivo_probosque"]');
    var aclara = form.querySelector('textarea[name="aclaracion"]');
    var aviso = form.querySelector("[data-aviso-sin-archivo]");
    if (!sel || !inp || !aviso) return;
    var tieneDoc = form.dataset.tieneDocumento === "1";
    var sinArchivo = sel.value === "entregado"
      && !(inp.files && inp.files.length)
      && !(enPb && enPb.checked)
      && !tieneDoc
      && !(aclara && String(aclara.value || "").trim());
    aviso.classList.toggle("d-none", !sinArchivo);
  }

  function enlazarAvisosRequisitos(raiz) {
    var scope = raiz && raiz.querySelectorAll ? raiz : document;
    var forms = Array.prototype.slice.call(scope.querySelectorAll('form[data-req-revisar="1"]'));
    if (scope.matches && scope.matches('form[data-req-revisar="1"]')) {
      forms.unshift(scope);
    }
    forms.forEach(function (form) {
      if (form.dataset.avisoReqListo === "1") {
        sincronizarAvisoRequisito(form);
        return;
      }
      form.dataset.avisoReqListo = "1";
      sincronizarAvisoRequisito(form);
      form.addEventListener("change", function (evt) {
        var el = evt.target;
        var sel = form.querySelector('select[name="estado"]');
        if (sel && sel.value === "" && el) {
          var subio = el.matches && el.matches('input[type="file"][name="archivo"]') && el.files && el.files.length;
          var marcoPb = el.matches && el.matches('input[name="en_archivo_probosque"]') && el.checked;
          if (subio || marcoPb) {
            sel.value = "entregado";
            sel.dispatchEvent(new Event("change", { bubbles: true }));
          }
        }
        sincronizarAvisoRequisito(form);
      });
      form.addEventListener("input", function () {
        sincronizarAvisoRequisito(form);
      });
      form.addEventListener("probosque:archivo-actualizado", function () {
        sincronizarAvisoRequisito(form);
      });
    });
  }

  function iniciar() {
    var cont = document.getElementById("mensajes");
    if (cont) {
      Array.prototype.forEach.call(cont.querySelectorAll(".alert"), preparar);
    }
    enlazarErroresServidor();
    enlazarComentariosCondicionales(document);
    enlazarAvisosRequisitos(document);
  }

  document.addEventListener("htmx:afterSwap", function (evt) {
    enlazarComentariosCondicionales(evt.target || document);
    enlazarAvisosRequisitos(evt.target || document);
  });
  document.addEventListener("htmx:afterSettle", function (evt) {
    enlazarComentariosCondicionales(evt.target || document);
    enlazarAvisosRequisitos(evt.target || document);
  });

  window.ProbosqueAvisos = {
    mostrarErroresFormulario: mostrarErroresFormulario,
    mostrarResumenFlotante: mostrarResumenFlotante,
    limpiarErroresFormulario: limpiarErroresFormulario,
    irACampo: irACampo,
    enlazarComentariosCondicionales: enlazarComentariosCondicionales,
    enlazarAvisosRequisitos: enlazarAvisosRequisitos,
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
