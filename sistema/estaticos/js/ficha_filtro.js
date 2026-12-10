/* Filtro instantáneo y animado de documentos en la ficha de convocatoria (T-03, W-50).
 * Sin bibliotecas externas; los datos de cada combinación vienen calculados desde documentos_formato.py.
 */
(function () {
  "use strict";

  function iniciarFiltroFicha() {
    var form = document.querySelector('[data-prueba="selector-perfil-documentos"]');
    var lista = document.querySelector('[data-prueba="lista-casillas-formato"]');
    if (!form || !lista) return;

    var selPerfil = form.querySelector("#sel-perfil");
    var chkRep = form.querySelector("#chk-rep");
    if (!selPerfil || !chkRep) return;

    var submitWrap = form.querySelector("[data-filtro-submit-wrap]");
    var resumen = document.querySelector('[data-prueba="resumen-no-aplican"]');
    var textoNoAplican = resumen ? resumen.querySelector("[data-texto-no-aplican]") : null;
    var btnToggle = resumen ? resumen.querySelector('[data-prueba="toggle-no-aplican"]') : null;
    var anuncio = document.querySelector('[data-prueba="anuncio-filtro-documentos"]');
    var items = Array.prototype.slice.call(lista.querySelectorAll("li.casilla-doc"));
    if (!items.length) return;

    if (submitWrap) {
      submitWrap.classList.add("d-none");
    }
    form.setAttribute("data-filtro-js", "1");

    var mostrarNoAplican = false;

    function parseJsonAttr(li, attr) {
      var raw = li.getAttribute(attr) || "{}";
      try {
        return JSON.parse(raw);
      } catch (e) {
        return {};
      }
    }

    function actualizarUrl(perfil, repMarcado) {
      if (!window.history || typeof window.history.replaceState !== "function") return;
      try {
        var url = new URL(window.location.href);
        url.searchParams.set("perfil", perfil);
        if (repMarcado) {
          url.searchParams.set("rep", "1");
        } else {
          url.searchParams.delete("rep");
        }
        window.history.replaceState(null, "", url.pathname + url.search + url.hash);
      } catch (e) {
        /* Ignorar entornos con URL no estándar. */
      }
    }

    function aplicarFiltro(opciones) {
      var actualizarDireccion = !!(opciones && opciones.actualizarDireccion);
      var anunciar = !!(opciones && opciones.anunciar);
      var perfil = selPerfil.value || "fisica";
      var repMarcado = !!chkRep.checked;
      var combo = perfil + "-" + (repMarcado ? "1" : "0");

      var visibles = 0;
      var inactivos = 0;

      items.forEach(function (li) {
        var aplicaAttr = (li.getAttribute("data-aplica") || "").trim();
        var combos = aplicaAttr ? aplicaAttr.split(/\s+/) : [];
        var aplica = combos.indexOf(combo) !== -1;
        var badge = li.querySelector("[data-casilla-badge]");
        var opcional = li.querySelector("[data-casilla-opcional]");
        var detalleEl = li.querySelector("[data-casilla-detalle]");
        var razonEl = li.querySelector("[data-casilla-razon]");

        li.setAttribute("data-activa", aplica ? "1" : "0");

        if (aplica) {
          visibles += 1;
          li.classList.remove("casilla-oculta", "casilla-inactiva", "text-muted", "bg-light");
          li.removeAttribute("aria-hidden");
          if (badge) {
            badge.classList.remove("text-bg-secondary");
            badge.classList.add("text-bg-success");
          }
          if (opcional) opcional.classList.remove("d-none");
          if (detalleEl) {
            var detalles = parseJsonAttr(li, "data-detalles");
            var txtDet = detalles[perfil] || "";
            detalleEl.textContent = txtDet;
            detalleEl.classList.toggle("d-none", !txtDet);
          }
          if (razonEl) {
            razonEl.textContent = "";
            razonEl.classList.add("d-none");
          }
        } else {
          inactivos += 1;
          li.classList.add("casilla-inactiva", "text-muted", "bg-light");
          if (mostrarNoAplican) {
            li.classList.remove("casilla-oculta");
            li.removeAttribute("aria-hidden");
          } else {
            li.classList.add("casilla-oculta");
            li.setAttribute("aria-hidden", "true");
          }
          if (badge) {
            badge.classList.remove("text-bg-success");
            badge.classList.add("text-bg-secondary");
          }
          if (opcional) opcional.classList.add("d-none");
          if (detalleEl) detalleEl.classList.add("d-none");
          if (razonEl) {
            var razones = parseJsonAttr(li, "data-razones");
            var razon = razones[combo] || "";
            if (razon) {
              razonEl.textContent = "No aplica: " + razon;
              razonEl.classList.remove("d-none");
            } else {
              razonEl.textContent = "";
              razonEl.classList.add("d-none");
            }
          }
        }
      });

      if (resumen && textoNoAplican && btnToggle) {
        if (inactivos > 0) {
          resumen.classList.remove("d-none");
          textoNoAplican.textContent =
            inactivos === 1
              ? "1 documento no aplica a su perfil"
              : inactivos + " documentos no aplican a su perfil";
          btnToggle.textContent = mostrarNoAplican ? "Ocultar" : "Ver cuáles";
          btnToggle.setAttribute("aria-expanded", mostrarNoAplican ? "true" : "false");
        } else {
          resumen.classList.add("d-none");
        }
      }

      var btnPdf = document.querySelector('[data-prueba="btn-solicitud-unica-pdf"]');
      if (btnPdf && btnPdf.getAttribute("data-base-href")) {
        btnPdf.setAttribute("href", btnPdf.getAttribute("data-base-href") + "?perfil=" + encodeURIComponent(perfil));
      }

      if (actualizarDireccion) {
        actualizarUrl(perfil, repMarcado);
      }

      if (anunciar && anuncio) {
        var opcion = selPerfil.options[selPerfil.selectedIndex];
        var nombrePerfil = opcion ? opcion.text.trim() : perfil;
        var extraRep = repMarcado ? " con representante legal" : "";
        var plural = visibles === 1 ? "1 documento" : visibles + " documentos";
        anuncio.textContent = "Se muestran " + plural + " para " + nombrePerfil + extraRep + ".";
      }
    }

    selPerfil.addEventListener("change", function () {
      aplicarFiltro({ actualizarDireccion: true, anunciar: true });
    });

    chkRep.addEventListener("change", function () {
      aplicarFiltro({ actualizarDireccion: true, anunciar: true });
    });

    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      aplicarFiltro({ actualizarDireccion: true, anunciar: true });
    });

    if (btnToggle) {
      btnToggle.addEventListener("click", function () {
        mostrarNoAplican = !mostrarNoAplican;
        aplicarFiltro({ actualizarDireccion: false, anunciar: false });
      });
    }

    // Estado inicial con JS: ocultar las casillas que no aplican al perfil cargado sin animar al entrar.
    aplicarFiltro({ actualizarDireccion: false, anunciar: false });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciarFiltroFicha);
  } else {
    iniciarFiltroFicha();
  }
})();
