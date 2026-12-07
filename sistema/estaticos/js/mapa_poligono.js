// Mapa de la pestaña Ubicación (HU-1.3): municipio resaltado, polígono vigente, anteriores, vista previa y validación.
(function () {
  const div = document.getElementById("mapa");
  if (!div || !window.L) return;
  const mapa = L.map(div, { zoomControl: true });
  window.mapaPoligono = mapa;
  if (div.dataset.teselas) {
    L.tileLayer(div.dataset.teselas, {
      maxZoom: 19,
      attribution: "&copy; colaboradores de OpenStreetMap",
      referrerPolicy: "strict-origin-when-cross-origin",
    }).addTo(mapa);
  }
  mapa.setView([19.35, -99.6], 9);

  let capaMunicipio = null;
  let recuperado = null; // dibujo devuelto por un registro rechazado (P-48)

  fetch(div.dataset.url, { credentials: "same-origin" })
    .then((r) => r.json())
    .then((datos) => {
      capaMunicipio = L.geoJSON(datos.municipio, {
        style: { color: "#b45309", weight: 2.5, fill: true, fillColor: "#f59e0b", fillOpacity: 0.14 },
        pmIgnore: true,
        onEachFeature: (f, capa) => capa.bindTooltip("Municipio: " + f.properties.nombre, { sticky: true }),
      }).addTo(mapa);
      const anteriores = L.geoJSON(datos.poligonos, {
        filter: (f) => !f.properties.vigente,
        style: { color: "#888", weight: 2, dashArray: "6 4", fillOpacity: 0.05 }, pmIgnore: true,
      }).addTo(mapa);
      let declarado = null;
      if (datos.terreno_declarado) {
        declarado = L.geoJSON(datos.terreno_declarado, {
          style: { color: "#7c3aed", weight: 2.5, dashArray: "6 4", fillColor: "#8b5cf6", fillOpacity: 0.14 },
          pmIgnore: true,
          onEachFeature: (f, capa) => capa.bindTooltip("Terreno declarado: " + f.properties.superficie_ha.toFixed(2) + " ha"),
        }).addTo(mapa);
      }
      const vigente = L.geoJSON(datos.poligonos, {
        filter: (f) => f.properties.vigente,
        style: { color: "#1f5130", weight: 3, fillOpacity: 0.28 }, pmIgnore: true,
        onEachFeature: (f, capa) => capa.bindTooltip(f.properties.superficie_ha.toFixed(2) + " ha"),
      }).addTo(mapa);
      const limites = capaMunicipio.getBounds();
      if (vigente.getLayers().length) limites.extend(vigente.getBounds());
      if (declarado && declarado.getLayers().length) limites.extend(declarado.getBounds());
      if (anteriores.getLayers().length) limites.extend(anteriores.getBounds());
      mapa.fitBounds(vigente.getLayers().length ? vigente.getBounds().pad(0.4) : limites, { padding: [20, 20] });
      if (recuperado && recuperado.getLayers().length) mapa.fitBounds(recuperado.getBounds().pad(0.4));
      div.dataset.listo = "1";
    });

  // Autocompletar campos al elegir un técnico o prestador del catálogo
  const selTec = document.querySelector("#form-poligono select[name=tecnico]");
  if (selTec) {
    selTec.addEventListener("change", () => {
      const opt = selTec.options[selTec.selectedIndex];
      if (!opt || !opt.value) return;
      const txt = opt.text || "";
      const inpResp = document.querySelector("#form-poligono input[name=responsable]");
      const inpRfn = document.querySelector("#form-poligono input[name=prestador_rfn]");
      const selLev = document.querySelector("#form-poligono select[name=levantado_por]");
      const mRfn = txt.match(/^\[RFN\s+([^\]]+)\]\s*(.+)$/);
      if (mRfn) {
        if (selLev) selLev.value = "prestador";
        if (inpRfn) inpRfn.value = mRfn[1].trim();
        if (inpResp) inpResp.value = mRfn[2].trim();
      } else {
        const mDel = txt.match(/^\[Delegación\]\s*(.+?)(?:\s*\(.*\))?$/);
        if (selLev) selLev.value = "delegacion";
        if (inpResp && mDel) inpResp.value = mDel[1].trim();
        if (inpRfn) inpRfn.value = "";
      }
    });
  }

  if (div.dataset.editable !== "1" || !mapa.pm) return;
  mapa.pm.setLang("es");
  mapa.pm.addControls({
    position: "topleft", drawMarker: false, drawCircleMarker: false, drawPolyline: false, drawCircle: false,
    drawText: false, drawRectangle: true, drawPolygon: true, editMode: true, dragMode: false, cutPolygon: false,
    removalMode: true, rotateMode: false,
  });
  const campo = document.querySelector("#form-poligono input[name=dibujo]");
  function actualizar() {
    const capas = mapa.pm.getGeomanLayers().filter((c) => c.toGeoJSON && !c.options.pmIgnore);
    const elementos = capas.map((c) => c.toGeoJSON()).filter((f) => f.geometry && f.geometry.type.includes("Polygon"));
    campo.value = elementos.length ? JSON.stringify({ type: "FeatureCollection", features: elementos }) : "";
  }
  mapa.on("pm:create", (e) => {
    e.layer.on("pm:edit", actualizar);
    actualizar();
  });
  mapa.on("pm:remove", actualizar);

  // P-48: si el registro se rechazó, la página vuelve con el dibujo en el campo oculto: se pinta de nuevo (editable)
  // para no tener que trazarlo otra vez, y la página baja al aviso del formulario.
  if (campo && campo.value) {
    try {
      recuperado = L.geoJSON(JSON.parse(campo.value), {
        style: { color: "#3388ff", weight: 3, fillOpacity: 0.2 },
      }).addTo(mapa);
      recuperado.eachLayer((capa) => capa.on("pm:edit", actualizar));
      if (div.dataset.listo === "1" && recuperado.getLayers().length) mapa.fitBounds(recuperado.getBounds().pad(0.4));
    } catch (e) {
      campo.value = "";
    }
  }
  const errores = document.getElementById("errores-poligono");
  if (errores) errores.scrollIntoView({ block: "center" });

  // Vista previa del archivo elegido: el sistema lo valida contra el municipio, rango y traslapes.
  const entrada = document.querySelector("#form-poligono input[name=archivo]");
  const aviso = document.getElementById("vista-previa-poligono");
  let previa = null;
  function texto(clase, html) { aviso.className = "small mb-2 alert py-1 px-2 " + clase; aviso.innerHTML = html; }
  if (entrada && aviso && div.dataset.vistaPrevia) {
    entrada.addEventListener("change", () => {
      if (previa) { mapa.removeLayer(previa); previa = null; }
      if (!entrada.files.length) { aviso.className = "small mb-2"; aviso.textContent = ""; return; }
      const datos = new FormData();
      datos.append("archivo", entrada.files[0]);
      datos.append("csrfmiddlewaretoken", document.querySelector("#form-poligono input[name=csrfmiddlewaretoken]").value);
      texto("alert-secondary", "Leyendo y validando el archivo…");
      fetch(div.dataset.vistaPrevia, { method: "POST", body: datos, credentials: "same-origin" })
        .then((r) => r.json())
        .then((r) => {
          if (r.error) { texto("alert-danger", r.error); return; }
          const colorPrevia = r.ubicacion === "fuera" ? "#b02a37" : "#1d5fbf";
          previa = L.geoJSON(r.geometria, {
            style: { color: colorPrevia, weight: 3, dashArray: "8 5", fillOpacity: 0.18 }, pmIgnore: true,
          }).addTo(mapa);
          previa.bindTooltip("Archivo elegido: " + r.superficie_ha.toFixed(2) + " ha (sin registrar)");
          const bounds = previa.getBounds();
          if (r.ubicacion !== "dentro" && capaMunicipio) bounds.extend(capaMunicipio.getBounds());
          mapa.fitBounds(bounds, { padding: [30, 30], maxZoom: 15 });
          const ubicacion = { dentro: "dentro del municipio", parcial: "parte fuera del municipio", fuera: "FUERA del municipio" };
          let html = "<strong>Vista previa, aún sin registrar:</strong> " + r.superficie_ha.toFixed(2) + " ha, " +
            ubicacion[r.ubicacion] + ". " + r.tipo_cambio +
            (r.traslape_pct !== null ? " (cubre el " + r.traslape_pct.toFixed(1) + " % del polígono vigente)" : "") + ".";
          if (r.superficie_solicitada_ha) {
            html += "<div>Superficie solicitada: " + Number(r.superficie_solicitada_ha).toFixed(2) + " ha.</div>";
          }
          if (r.aviso) html += "<div class='fw-semibold'>" + r.aviso + "</div>";
          if (r.aviso_rango) html += "<div class='text-danger'>" + r.aviso_rango + "</div>";
          if (r.traslapes && r.traslapes.length) {
            html += "<div class='text-danger'>Traslape detectado con: " +
              r.traslapes.map((t) => t.folio + " (" + t.superficie_ha.toFixed(2) + " ha)").join(", ") + ".</div>";
          }
          if (r.bloqueado_fuera) {
            html += "<div><strong>No se podrá registrar:</strong> el polígono debe ubicarse dentro del municipio del predio.</div>";
          } else {
            html += "<div>Complete los datos" + (r.pide_motivo ? ", incluido el <strong>motivo del cambio</strong>," : "") +
              " y pulse «Registrar polígono».</div>";
          }
          const clase = r.ubicacion === "fuera" ? "alert-danger" : (r.ubicacion === "dentro" && !r.aviso_rango ? "alert-info" : "alert-warning");
          texto(clase, html);
          const motivo = document.querySelector("#form-poligono [name=motivo_cambio]");
          if (motivo) motivo.required = !!r.pide_motivo;
        })
        .catch(() => texto("alert-danger", "No se pudo leer el archivo. Intente de nuevo."));
    });
  }
})();
