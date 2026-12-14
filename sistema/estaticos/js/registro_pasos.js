// Registro por pasos (U33, A6; piloto). El formulario es uno solo: aquí se muestra por partes y se puede volver a ver
// completo en una página. Cambiar de paso no borra datos ni archivos, y nada se envía ni se firma hasta el último botón.
// Sin JavaScript se ve completo.
(function () {
  "use strict";
  var CLAVE_VISTA = "probosque.registro-vista";
  var actual = 1;
  var apartados = {}; // archivos que dejaron de aplicar al cambiar de perfil, por si se regresa al anterior

  function formulario() { return document.getElementById("formulario-registro"); }

  function vista() {
    try { return localStorage.getItem(CLAVE_VISTA) === "completa" ? "completa" : "pasos"; } catch (e) { return "pasos"; }
  }

  function guardarVista(v) {
    try { localStorage.setItem(CLAVE_VISTA, v); } catch (e) { /* sin almacenamiento: vale para esta página */ }
  }

  function secciones(form, paso) {
    return Array.from(form.querySelectorAll("[data-paso" + (paso ? '="' + paso + '"' : "") + "]"));
  }

  function pasosDisponibles(form) {
    return Array.from(new Set(secciones(form).map(function (s) { return Number(s.dataset.paso); }))).sort();
  }

  function oculto(el, limite) {
    for (var n = el; n && n !== limite; n = n.parentElement) {
      if (n.hidden || (n.classList && n.classList.contains("d-none"))) return true;
    }
    return false;
  }

  function estadoRefrendo(raiz, limite) {
    var bloque = raiz && raiz.querySelector('[data-prueba="bloque-registro-anterior"]');
    if (!bloque) return null;
    var tope = limite || (bloque.parentElement && bloque.parentElement.closest("[data-paso]")) || raiz;
    if (oculto(bloque, tope)) return null;
    var inpFolio = bloque.querySelector('[name="folio_predio"]');
    var chkExt = bloque.querySelector('[name="folio_externo"]');
    var inpAnio = bloque.querySelector('[name="folio_externo_anio"]');
    var esExt = !!(chkExt && chkExt.checked);
    var faltaFolio = !inpFolio || !String(inpFolio.value || "").trim();
    var faltaAnio = esExt && (!inpAnio || !String(inpAnio.value || "").trim());
    return {
      bloque: bloque,
      inpFolio: inpFolio,
      inpAnio: inpAnio,
      esExt: esExt,
      faltaFolio: faltaFolio,
      faltaAnio: faltaAnio,
    };
  }

  function sincronizarAvisoRefrendo(form) {
    var est = estadoRefrendo(form);
    if (!est) return;
    var aviso = est.bloque.querySelector('[data-prueba="aviso-refrendo-pendiente"]');
    if (aviso) {
      aviso.classList.toggle("d-none", !(est.faltaFolio || est.faltaAnio));
    }
  }

  // Lo que falta en un paso: campos con asterisco vacíos y, en documentos, los obligatorios sin archivo.
  function faltantes(form, paso) {
    var lista = [];
    secciones(form, paso).forEach(function (sec) {
      sec.querySelectorAll("label[for]").forEach(function (lab) {
        if (lab.textContent.indexOf("*") === -1) return;
        var campo = document.getElementById(lab.getAttribute("for"));
        if (!campo || !sec.contains(campo) || campo.disabled || campo.closest("tr[data-req-clave]") || oculto(campo, sec)) return;
        if (campo.name === "f502_dom_colonia" && form.querySelector('[name="f502_dom_colonia_select"]')) return;
        if (campo.name === "folio_predio" || campo.name === "folio_externo_anio") return;
        var vacio = campo.type === "checkbox" ? !campo.checked : !String(campo.value || "").trim();
        if (vacio) {
          var texto = (lab.querySelector("strong") || lab).textContent;
          lista.push({ campo: campo, texto: texto.replace(/\s*\*\s*:?\s*/g, " ").replace(/\s+/g, " ").trim() });
        }
      });
      var ref = estadoRefrendo(sec, sec);
      if (ref) {
        if (ref.faltaFolio) {
          lista.push({
            campo: (!ref.esExt && ref.bloque.querySelector("#id_buscar_antecedente")) || ref.inpFolio,
            texto: ref.esExt
              ? "Folio anterior (no está en el sistema)"
              : "Registro anterior (elija uno en la búsqueda o capture el folio anterior)",
          });
        }
        if (ref.faltaAnio) {
          lista.push({ campo: ref.inpAnio, texto: "Año del folio anterior" });
        }
      }
      sec.querySelectorAll("tr[data-req-clave]").forEach(function (tr) {
        var estado = tr.querySelector('select[name^="doc_estado_"]');
        var archivo = tr.querySelector('input[type="file"]');
        var enArchivo = tr.querySelector('input[name^="doc_archivo_pb_"]');
        if (!estado || !archivo) return;
        var tieneArchivo = Boolean((archivo.files && archivo.files.length) || (enArchivo && enArchivo.checked));
        if (estado.value === "entregado" && !tieneArchivo) {
          lista.push({ campo: archivo, texto: tr.dataset.reqClave + " sin archivo" });
        } else if (tr.classList.contains("req-obligatorio") && !estado.value && !tieneArchivo) {
          lista.push({ campo: estado, texto: tr.dataset.reqClave + " sin estatus (elija Entregado o Faltante)" });
        }
      });
    });
    return lista;
  }

  function nombreDe(form, paso) {
    var b = form.querySelector('[data-ir-paso="' + paso + '"] [data-nombre]');
    return b ? b.textContent : "Paso " + paso;
  }

  function resumir(form) {
    var zona = form.querySelector("#resumen-registro");
    if (!zona) return;
    var abiertos = {};
    zona.querySelectorAll("[data-resumen-paso]").forEach(function (g) { abiertos[g.dataset.resumenPaso] = g.open; });
    zona.textContent = "";
    var pendientes = 0;
    pasosDisponibles(form).forEach(function (p) {
      var lista = faltantes(form, p);
      if (!lista.length) return;
      pendientes += lista.length;
      var grupo = document.createElement("details"); // cada paso se abre para ver e ir a sus datos
      grupo.dataset.resumenPaso = p;
      grupo.open = p in abiertos ? abiertos[p] : lista.length <= 5;
      grupo.className = "mb-1";
      var titulo = document.createElement("summary");
      titulo.textContent = nombreDe(form, p) + ": " + (lista.length === 1 ? "falta 1 dato" : "faltan " + lista.length + " datos");
      grupo.appendChild(titulo);
      var ul = document.createElement("ul");
      ul.className = "mb-1 ps-3";
      lista.forEach(function (f) {
        var li = document.createElement("li");
        var b = document.createElement("button");
        b.type = "button";
        b.className = "btn btn-link btn-sm p-0 text-start";
        b.textContent = f.texto;
        b.addEventListener("click", function () { mostrarCampo(f.campo); });
        li.appendChild(b);
        ul.appendChild(li);
      });
      grupo.appendChild(ul);
      zona.appendChild(grupo);
    });
    var marcados = Array.from(form.querySelectorAll('select[name^="doc_estado_"]:enabled')).filter(function (s) {
      return s.value === "faltante";
    });
    var boton = form.querySelector("[data-prueba='boton-registrar-solicitud']");
    if (!boton.disabled) {
      boton.textContent = pendientes ? "Registrar solicitud"
        : marcados.length ? "Registrar solicitud y generar aviso" : "Registrar solicitud y generar acuse";
    }
    var p = document.createElement("p");
    p.className = "mb-0 fw-semibold";
    p.dataset.prueba = "resultado-esperado";
    p.textContent = pendientes
      ? "Complete esos datos antes de registrar. Un documento que la persona no trae se marca «Faltante» en el paso 4."
      : marcados.length
        ? "Se registrará con folio y un aviso de documentación faltante (" + marcados.length + "). El acuse de recepción se emite al completar la entrega en plazo."
        : "Se registrará con folio y acuse de recepción.";
    zona.appendChild(p);
  }

  function pintar(form, enfocar) {
    var porPasos = vista() === "pasos";
    var pasos = pasosDisponibles(form);
    if (pasos.indexOf(actual) === -1) actual = pasos[0] || 1;
    var ultimo = pasos[pasos.length - 1];
    secciones(form).forEach(function (s) { s.hidden = porPasos && Number(s.dataset.paso) !== actual; });
    form.querySelector("#pasos-registro").hidden = false;
    form.querySelector("[data-lista-pasos]").hidden = !porPasos;
    form.querySelector("[data-cambiar-vista]").textContent = porPasos ? "Ver todo en una página" : "Ver por pasos";
    form.querySelectorAll("[data-ir-paso]").forEach(function (b) {
      var p = Number(b.dataset.irPaso), esActual = p === actual;
      b.classList.toggle("btn-primary", esActual);
      b.classList.toggle("btn-outline-secondary", !esActual);
      if (esActual) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
    });
    form.querySelector("[data-paso-anterior]").hidden = !porPasos || actual === pasos[0];
    form.querySelector("[data-paso-siguiente]").hidden = !porPasos || actual === ultimo;
    form.querySelector("[data-prueba='boton-registrar-solicitud']").hidden = porPasos && actual !== ultimo;
    if (!porPasos || actual === ultimo) resumir(form);
    window.dispatchEvent(new Event("resize")); // el mapa se acomoda al aparecer
    if (enfocar && porPasos) {
      var sec = secciones(form, actual)[0];
      var titulo = sec && sec.querySelector(".titulo-seccion");
      if (titulo) {
        titulo.tabIndex = -1;
        titulo.focus({ preventScroll: true });
        form.querySelector("#pasos-registro").scrollIntoView({ block: "start" });
      }
    }
  }

  function irAPaso(p) {
    var form = formulario();
    if (!form) return;
    actual = Number(p);
    pintar(form, true);
  }

  function mostrarCampo(campo) {
    var sec = campo && campo.closest("[data-paso]");
    if (sec && sec.hidden) {
      actual = Number(sec.dataset.paso);
      pintar(formulario(), false);
    }
    var destino = campo;
    if (campo.type === "file" && campo.classList.contains("d-none") && campo.parentElement) {
      destino = campo.parentElement.querySelector("button") || campo;
    }
    destino.focus();
    destino.scrollIntoView({ block: "center" });
  }

  function iniciar() {
    var form = formulario();
    if (!form) return;
    sincronizarAvisoRefrendo(form);
    if (!form.querySelector("#pasos-registro")) return;
    pintar(form, false);
  }

  document.addEventListener("click", function (evt) {
    var b = evt.target.closest && evt.target.closest("[data-ir-paso], [data-paso-anterior], [data-paso-siguiente], [data-cambiar-vista]");
    var form = formulario();
    if (!b || !form || !form.contains(b)) return;
    if (b.hasAttribute("data-cambiar-vista")) {
      guardarVista(vista() === "pasos" ? "completa" : "pasos");
      pintar(form, false);
      return;
    }
    var pasos = pasosDisponibles(form), i = pasos.indexOf(actual);
    if (b.hasAttribute("data-ir-paso")) irAPaso(b.dataset.irPaso);
    else irAPaso(pasos[i + (b.hasAttribute("data-paso-siguiente") ? 1 : -1)]);
  });

  // Enter en un campo avanza al paso siguiente; solo el último registra.
  document.addEventListener("keydown", function (evt) {
    var form = formulario(), el = evt.target;
    if (evt.key !== "Enter" || !form || !form.contains(el) || el.tagName !== "INPUT" || el.id === "id_buscar_antecedente") return;
    if (vista() !== "pasos" || /^(button|submit|file|checkbox|radio)$/.test(el.type)) return;
    var pasos = pasosDisponibles(form);
    if (actual === pasos[pasos.length - 1]) return;
    evt.preventDefault();
    irAPaso(pasos[pasos.indexOf(actual) + 1]);
  });

  // Un error puede estar en un paso oculto: los avisos lo piden antes de llevar el foco al campo.
  document.addEventListener("probosque:mostrar-campo", function (evt) {
    var sec = evt.target.closest && evt.target.closest("[data-paso]");
    if (!sec || !sec.hidden) return;
    actual = Number(sec.dataset.paso);
    pintar(formulario(), false);
  });

  // El resumen se actualiza un momento después y nunca con el botón del ratón oprimido: si cambiara de tamaño en medio de
  // un clic, movería la casilla o el botón que la persona está pulsando.
  var espera = null, oprimido = false;
  function programarResumen() {
    clearTimeout(espera);
    espera = setTimeout(function () {
      var form = formulario(), zona = form && form.querySelector("#resumen-registro");
      if (!zona || zona.closest("[hidden]")) return;
      if (oprimido) programarResumen(); else resumir(form);
    }, 400);
  }
  document.addEventListener("pointerdown", function () { oprimido = true; }, true);
  ["pointerup", "pointercancel"].forEach(function (t) {
    document.addEventListener(t, function () { oprimido = false; }, true);
  });
  document.addEventListener("change", function (evt) {
    var form = formulario();
    if (!form || !form.contains(evt.target)) return;
    sincronizarAvisoRefrendo(form);
    // En la vista completa se puede confirmar justo después de marcar un faltante.
    if (evt.target.matches('select[name^="doc_estado_"]') && vista() === "completa") resumir(form);
    else programarResumen();
  });
  document.addEventListener("input", function (evt) {
    var form = formulario();
    if (!form || !form.contains(evt.target)) return;
    sincronizarAvisoRefrendo(form);
    programarResumen();
  });
  document.addEventListener("probosque:archivo-actualizado", function (evt) {
    var form = formulario();
    if (!form || !form.contains(evt.target)) return;
    if (vista() === "completa") resumir(form);
    else programarResumen();
  });

  // Al cambiar de perfil se dice qué archivos ya no aplican. Si se regresa al perfil anterior, vuelven a su lugar.
  document.body.addEventListener("htmx:beforeSwap", function (evt) {
    var t = evt.detail && evt.detail.target;
    if (!t || t.id !== "formulario-registro") return;
    t.querySelectorAll('input[type="file"]').forEach(function (inp) {
      if (inp.name && inp.files && inp.files.length) apartados[inp.name] = Array.from(inp.files);
      else if (inp.name) delete apartados[inp.name];
    });
  });

  function revisarArchivos() {
    var form = formulario();
    if (!form || typeof DataTransfer === "undefined") return;
    var fuera = [];
    Object.keys(apartados).forEach(function (nombre) {
      var inp = form.querySelector('input[type="file"][name="' + CSS.escape(nombre) + '"]');
      if (!inp) {
        fuera.push((nombre.replace(/^doc_archivo_/, "")) + " (" + apartados[nombre][0].name + ")");
      } else if (!inp.files.length) {
        var dt = new DataTransfer();
        apartados[nombre].forEach(function (a) { dt.items.add(a); });
        inp.files = dt.files;
        inp.dispatchEvent(new Event("change", { bubbles: true }));
      }
    });
    var aviso = form.querySelector("#archivos-fuera");
    if (!aviso) return;
    aviso.hidden = !fuera.length;
    aviso.textContent = fuera.length
      ? "Con este perfil ya no aplican y no se enviarán: " + fuera.join(", ") + ". Si regresa al perfil anterior, vuelven a su lugar."
      : "";
  }

  document.addEventListener("DOMContentLoaded", iniciar);
  document.body.addEventListener("htmx:afterSettle", function (evt) {
    var t = evt.detail && evt.detail.target;
    var form = formulario();
    if (t && t.id !== "formulario-registro" && !(evt.detail.elt && evt.detail.elt.id === "formulario-registro")) {
      if (form && form.contains(t)) {
        sincronizarAvisoRefrendo(form);
        programarResumen();
      }
      return;
    }
    iniciar();
    setTimeout(revisarArchivos, 0); // después de que registro_formulario.js devuelve los que sí aplican
  });
})();
