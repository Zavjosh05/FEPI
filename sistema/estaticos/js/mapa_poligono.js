// Mapa de la pestaña Ubicación (HU-1.3): municipio resaltado, polígono vigente, terreno declarado y anteriores.
// B-03 (W-51): la pestaña es de consulta; el polígono solo lo levanta el técnico en /campo/. No se dibuja aquí.
// B-04: si el servidor de teselas falla (o no hay), los polígonos siguen visibles sobre fondo liso con un aviso.
(function () {
  const div = document.getElementById("mapa");
  if (!div || !window.L) return;
  const mapa = L.map(div, { zoomControl: true });
  window.mapaPoligono = mapa;
  const aviso = document.getElementById("aviso-mapa-base-ubicacion");
  const mostrarAviso = () => { if (aviso) aviso.hidden = false; };
  if (div.dataset.teselas) {
    let fallas = 0;
    L.tileLayer(div.dataset.teselas, {
      maxZoom: 19,
      attribution: "&copy; colaboradores de OpenStreetMap",
      referrerPolicy: "strict-origin-when-cross-origin",
    }).on("tileerror", () => { fallas += 1; if (fallas >= 2) mostrarAviso(); }).addTo(mapa);
  } else {
    mostrarAviso();
  }
  mapa.setView([19.35, -99.6], 9);

  fetch(div.dataset.url, { credentials: "same-origin" })
    .then((r) => r.json())
    .then((datos) => {
      const capaMunicipio = L.geoJSON(datos.municipio, {
        style: { color: "#b45309", weight: 2.5, fill: true, fillColor: "#f59e0b", fillOpacity: 0.14 },
        onEachFeature: (f, capa) => capa.bindTooltip("Municipio: " + f.properties.nombre, { sticky: true }),
      }).addTo(mapa);
      const anteriores = L.geoJSON(datos.poligonos, {
        filter: (f) => !f.properties.vigente,
        style: { color: "#888", weight: 2, dashArray: "6 4", fillOpacity: 0.05 },
      }).addTo(mapa);
      let declarado = null;
      if (datos.terreno_declarado) {
        declarado = L.geoJSON(datos.terreno_declarado, {
          style: { color: "#7c3aed", weight: 2.5, dashArray: "6 4", fillColor: "#8b5cf6", fillOpacity: 0.14 },
          onEachFeature: (f, capa) => capa.bindTooltip("Terreno declarado: " + f.properties.superficie_ha.toFixed(2) + " ha"),
        }).addTo(mapa);
      }
      const vigente = L.geoJSON(datos.poligonos, {
        filter: (f) => f.properties.vigente,
        style: { color: "#1f5130", weight: 3, fillOpacity: 0.28 },
        onEachFeature: (f, capa) => capa.bindTooltip(f.properties.superficie_ha.toFixed(2) + " ha"),
      }).addTo(mapa);
      const limites = capaMunicipio.getBounds();
      if (vigente.getLayers().length) limites.extend(vigente.getBounds());
      if (declarado && declarado.getLayers().length) limites.extend(declarado.getBounds());
      if (anteriores.getLayers().length) limites.extend(anteriores.getBounds());
      mapa.fitBounds(vigente.getLayers().length ? vigente.getBounds().pad(0.4) : limites, { padding: [20, 20] });
      div.dataset.listo = "1";
    })
    .catch(() => { div.dataset.listo = "1"; });
})();
