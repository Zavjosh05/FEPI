// Mapa interactivo del municipio en el registro de solicitud (HU-1.1): marca el municipio seleccionado
// y autocompleta los datos del Prestador de Servicios Forestales (RFN) al elegirlo en el selector.
(function () {
  function iniciarMapaRegistro() {
    const div = document.getElementById("mapa-municipio-registro");
    const sel = document.getElementById("id_municipio");
    if (!div || !sel || !window.L) return;
    if (div._mapaRegistro) {
      div._mapaRegistro.remove();
      div._mapaRegistro = null;
    }
    const mapa = L.map(div, { zoomControl: true });
    div._mapaRegistro = mapa;
    if (div.dataset.teselas) {
      L.tileLayer(div.dataset.teselas, {
        maxZoom: 19,
        attribution: "&copy; colaboradores de OpenStreetMap",
        referrerPolicy: "strict-origin-when-cross-origin",
      }).addTo(mapa);
    }
    mapa.setView([19.35, -99.6], 8);
    let capaMun = null;
    const info = document.getElementById("mapa-municipio-info");
    const plantillaUrl = div.dataset.urlTemplate;

    function dibujarMunicipio(pk) {
      if (capaMun) {
        mapa.removeLayer(capaMun);
        capaMun = null;
      }
      if (!pk) {
        if (info) info.textContent = "Elija un municipio para resaltarlo en el mapa.";
        return;
      }
      const url = plantillaUrl.replace("/0/", "/" + pk + "/");
      fetch(url, { credentials: "same-origin" })
        .then((r) => (r.ok ? r.json() : null))
        .then((feat) => {
          if (!feat) return;
          const ok = feat.properties.corresponde;
          const color = ok ? "#1f5130" : "#b02a37";
          const fill = ok ? "#f59e0b" : "#dc3545";
          capaMun = L.geoJSON(feat, {
            style: { color: color, weight: 2.5, fillColor: fill, fillOpacity: 0.24 },
          }).addTo(mapa);
          capaMun.bindTooltip(
            feat.properties.nombre + " (" + feat.properties.delegacion + ")",
            { permanent: true, direction: "center", className: "small fw-semibold" }
          );
          mapa.fitBounds(capaMun.getBounds(), { padding: [20, 20] });
          if (info) {
            info.className = "small mt-1 " + (ok ? "text-success fw-semibold" : "text-danger fw-semibold");
            info.textContent = ok
              ? "Municipio marcado: " + feat.properties.nombre + " — corresponde a " + feat.properties.delegacion + "."
              : "Atención: " + feat.properties.nombre + " corresponde a " + feat.properties.delegacion + " (no a su Delegación).";
          }
        })
        .catch(() => {});
    }

    sel.addEventListener("change", () => dibujarMunicipio(sel.value));
    if (sel.value) dibujarMunicipio(sel.value);
  }

  function iniciarSelectorPrestador() {
    const sel = document.querySelector("[data-selector-prestador]");
    const datosEl = document.getElementById("prestadores-rfn-datos");
    if (!sel || !datosEl) return;
    let lista = [];
    try {
      lista = JSON.parse(datosEl.textContent || "[]");
    } catch (e) {
      return;
    }
    const porId = {};
    lista.forEach((p) => { porId[String(p.pk)] = p; });
    sel.addEventListener("change", () => {
      const p = porId[sel.value];
      if (!p) return;
      const mapaCampos = {
        din_psf_nombre: p.nombre,
        din_psf_rfn: p.rfn || p.registro_conafor,
        din_psf_rfn_libro: p.rfn_libro,
        din_psf_rfn_tipo: p.rfn_tipo,
        din_psf_rfn_volumen: p.rfn_volumen,
        din_psf_rfn_numero: p.rfn_numero,
        din_psf_rfn_anio: p.rfn_anio,
        din_psf_domicilio: p.domicilio,
        din_psf_telefono: p.telefono,
        din_psf_correo: p.correo,
      };
      Object.entries(mapaCampos).forEach(([name, valor]) => {
        const input = document.querySelector(`[name="${name}"]`);
        if (input && valor !== undefined && valor !== null) input.value = valor;
      });
    });
  }

  function boot() {
    iniciarMapaRegistro();
    iniciarSelectorPrestador();
  }

  document.addEventListener("DOMContentLoaded", boot);
  document.body.addEventListener("htmx:afterSettle", function (e) {
    const t = e && e.detail && e.detail.target;
    if (t && t.id !== "mapa-municipio-registro" && !t.querySelector("#mapa-municipio-registro")) return;
    boot();
  });
})();
