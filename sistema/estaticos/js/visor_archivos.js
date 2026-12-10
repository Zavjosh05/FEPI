// Visor reutilizable de archivos en modal (Paso 14):
// - PDF en <iframe> (URL protegida nucleo:documento / acuse o URL.createObjectURL local)
// - Imágenes (JPG/PNG/WEBP/GIF) con controles de zoom y giro de 90°
// - Polígonos (.geojson/.json/.kml) en mapa Leaflet local (/static/vendor/leaflet/) + tabla de coordenadas
(function () {
  let blobUrlActual = null;
  let mapaVisor = null;
  let zoomImg = 1;
  let anguloImg = 0;

  function extDe(nombre) {
    const s = String(nombre || "").split("?")[0].toLowerCase();
    const i = s.lastIndexOf(".");
    return i > 0 ? s.slice(i) : "";
  }

  function tipoDe(nombre, mime) {
    const ext = extDe(nombre);
    const m = String(mime || "").toLowerCase();
    if (ext === ".pdf" || m.indexOf("pdf") !== -1) return "pdf";
    if ([".jpg", ".jpeg", ".png", ".webp", ".gif"].indexOf(ext) !== -1 || m.indexOf("image/") === 0) return "imagen";
    if ([".geojson", ".json", ".kml"].indexOf(ext) !== -1 || m.indexOf("geo+json") !== -1 || m.indexOf("kml") !== -1) return "poligono";
    return "otro";
  }

  function liberarRecursos() {
    if (blobUrlActual) {
      URL.revokeObjectURL(blobUrlActual);
      blobUrlActual = null;
    }
    if (mapaVisor) {
      mapaVisor.remove();
      mapaVisor = null;
    }
    const iframe = document.getElementById("visor-iframe-pdf");
    if (iframe) iframe.src = "about:blank";
  }

  function asegurarLeaflet() {
    if (window.L) return Promise.resolve(window.L);
    return new Promise(function (resolve, reject) {
      if (!document.querySelector('link[href*="/vendor/leaflet/leaflet.css"]')) {
        const link = document.createElement("link");
        link.rel = "stylesheet";
        link.href = "/static/vendor/leaflet/leaflet.css";
        document.head.appendChild(link);
      }
      const script = document.createElement("script");
      script.src = "/static/vendor/leaflet/leaflet.js";
      script.onload = function () { resolve(window.L); };
      script.onerror = function () { reject(new Error("No se pudo cargar Leaflet local.")); };
      document.head.appendChild(script);
    });
  }

  function parsearKmlAGeojson(texto) {
    const doc = new DOMParser().parseFromString(texto, "application/xml");
    const nodos = Array.from(doc.getElementsByTagName("coordinates"));
    const features = [];
    nodos.forEach(function (n) {
      const pares = (n.textContent || "").trim().split(/\s+/).map(function (p) {
        const partes = p.split(",").map(Number);
        return partes.length >= 2 && !Number.isNaN(partes[0]) && !Number.isNaN(partes[1]) ? [partes[0], partes[1]] : null;
      }).filter(Boolean);
      if (pares.length >= 3) {
        features.push({
          type: "Feature",
          properties: {},
          geometry: { type: "Polygon", coordinates: [pares] },
        });
      }
    });
    return { type: "FeatureCollection", features: features };
  }

  function extraerVertices(geojson) {
    const verts = [];
    function recorrer(coords) {
      if (!Array.isArray(coords) || !coords.length) return;
      if (typeof coords[0] === "number" && typeof coords[1] === "number") {
        verts.push([coords[1], coords[0]]); // [lat, lon]
        return;
      }
      coords.forEach(recorrer);
    }
    function visitarGeom(g) {
      if (!g) return;
      if (g.type === "FeatureCollection" && Array.isArray(g.features)) {
        g.features.forEach(visitarGeom);
      } else if (g.type === "Feature") {
        visitarGeom(g.geometry);
      } else if (g.type === "GeometryCollection" && Array.isArray(g.geometries)) {
        g.geometries.forEach(visitarGeom);
      } else if (g.coordinates) {
        recorrer(g.coordinates);
      }
    }
    visitarGeom(geojson);
    return verts;
  }

  function aplicarTransformImg() {
    const img = document.getElementById("visor-img");
    const estado = document.getElementById("visor-estado-img");
    if (img) img.style.transform = "scale(" + zoomImg.toFixed(2) + ") rotate(" + anguloImg + "deg)";
    if (estado) estado.textContent = Math.round(zoomImg * 100) + " % · " + (((anguloImg % 360) + 360) % 360) + "°";
  }

  function prepararModal(titulo, urlDescarga) {
    const modalEl = document.getElementById("modal-visor-archivos");
    if (!modalEl) return null;
    liberarRecursos();
    document.getElementById("visor-titulo").textContent = titulo || "Visor de archivo";
    const errEl = document.getElementById("visor-error");
    errEl.classList.add("d-none");
    errEl.textContent = "";
    ["visor-panel-pdf", "visor-panel-imagen", "visor-panel-poligono"].forEach(function (id) {
      document.getElementById(id).classList.add("d-none");
    });
    const desc = document.getElementById("visor-enlace-descarga");
    if (urlDescarga) {
      desc.href = urlDescarga;
      desc.classList.remove("d-none");
    } else {
      desc.classList.add("d-none");
    }
    if (!modalEl.dataset.visorEventos) {
      modalEl.dataset.visorEventos = "1";
      modalEl.addEventListener("hidden.bs.modal", liberarRecursos);
      document.getElementById("visor-zoom-mas").addEventListener("click", function () { zoomImg = Math.min(4, zoomImg + 0.25); aplicarTransformImg(); });
      document.getElementById("visor-zoom-menos").addEventListener("click", function () { zoomImg = Math.max(0.25, zoomImg - 0.25); aplicarTransformImg(); });
      document.getElementById("visor-zoom-reset").addEventListener("click", function () { zoomImg = 1; anguloImg = 0; aplicarTransformImg(); });
      document.getElementById("visor-girar-izq").addEventListener("click", function () { anguloImg -= 90; aplicarTransformImg(); });
      document.getElementById("visor-girar-der").addEventListener("click", function () { anguloImg += 90; aplicarTransformImg(); });
    }
    const inst = window.bootstrap ? window.bootstrap.Modal.getOrCreateInstance(modalEl) : null;
    if (inst) inst.show();
    return modalEl;
  }

  function mostrarError(msg) {
    const errEl = document.getElementById("visor-error");
    if (errEl) {
      errEl.textContent = msg;
      errEl.classList.remove("d-none");
    }
  }

  function renderPoligono(texto, ext) {
    const panel = document.getElementById("visor-panel-poligono");
    panel.classList.remove("d-none");
    let geo;
    try {
      geo = ext === ".kml" ? parsearKmlAGeojson(texto) : JSON.parse(texto);
    } catch (e) {
      mostrarError("No se pudo leer la geometría del archivo de polígono.");
      return;
    }
    const verts = extraerVertices(geo);
    const tbody = document.getElementById("visor-tbody-coordenadas");
    tbody.textContent = "";
    verts.slice(0, 500).forEach(function (v, idx) {
      const tr = document.createElement("tr");
      const td0 = document.createElement("td"); td0.textContent = String(idx + 1);
      const td1 = document.createElement("td"); td1.className = "dato-mono"; td1.textContent = v[0].toFixed(6);
      const td2 = document.createElement("td"); td2.className = "dato-mono"; td2.textContent = v[1].toFixed(6);
      tr.append(td0, td1, td2);
      tbody.appendChild(tr);
    });
    asegurarLeaflet().then(function (L) {
      const div = document.getElementById("visor-mapa-poligono");
      if (mapaVisor) mapaVisor.remove();
      mapaVisor = L.map(div, { zoomControl: true });
      const teselas = (document.body && document.body.dataset && document.body.dataset.mapaTeselas) || "";
      if (teselas) {
        L.tileLayer(teselas, {
          maxZoom: 19,
          attribution: "&copy; OpenStreetMap",
          referrerPolicy: "strict-origin-when-cross-origin",
        }).addTo(mapaVisor);
      }
      const capa = L.geoJSON(geo, {
        style: { color: "#1f5130", weight: 2.5, fillColor: "#2a6f4b", fillOpacity: 0.25 },
      }).addTo(mapaVisor);
      const bounds = capa.getBounds();
      if (bounds && bounds.isValid()) {
        mapaVisor.fitBounds(bounds, { padding: [20, 20] });
      } else {
        mapaVisor.setView([19.35, -99.6], 8);
      }
      setTimeout(function () { if (mapaVisor) mapaVisor.invalidateSize(); }, 250);
    }).catch(function (err) {
      mostrarError(err.message);
    });
  }

  function abrirArchivoLocal(file) {
    if (!file) return;
    const tipo = tipoDe(file.name, file.type);
    const modalEl = prepararModal(file.name, null);
    if (!modalEl) return;
    if (tipo === "pdf") {
      blobUrlActual = URL.createObjectURL(file);
      document.getElementById("visor-iframe-pdf").src = blobUrlActual;
      document.getElementById("visor-panel-pdf").classList.remove("d-none");
    } else if (tipo === "imagen") {
      blobUrlActual = URL.createObjectURL(file);
      zoomImg = 1; anguloImg = 0;
      const img = document.getElementById("visor-img");
      img.src = blobUrlActual;
      aplicarTransformImg();
      document.getElementById("visor-panel-imagen").classList.remove("d-none");
    } else if (tipo === "poligono") {
      file.text().then(function (txt) { renderPoligono(txt, extDe(file.name)); })
        .catch(function () { mostrarError("No se pudo leer el archivo local."); });
    } else {
      mostrarError("Este tipo de archivo no se puede previsualizar en el navegador.");
    }
  }

  function abrirUrl(opts) {
    const url = opts && opts.url;
    const nombre = (opts && opts.nombre) || url || "Archivo";
    if (!url) return;
    const tipo = (opts && opts.tipo) || tipoDe(nombre, "");
    const urlDesc = url + (url.indexOf("?") === -1 ? "?descargar=1" : "&descargar=1");
    const modalEl = prepararModal(nombre, urlDesc);
    if (!modalEl) return;
    if (tipo === "pdf") {
      document.getElementById("visor-iframe-pdf").src = url;
      document.getElementById("visor-panel-pdf").classList.remove("d-none");
    } else if (tipo === "imagen") {
      zoomImg = 1; anguloImg = 0;
      const img = document.getElementById("visor-img");
      img.src = url;
      aplicarTransformImg();
      document.getElementById("visor-panel-imagen").classList.remove("d-none");
    } else if (tipo === "poligono") {
      fetch(url, { credentials: "same-origin" })
        .then(function (r) {
          if (!r.ok) throw new Error("No se pudo cargar el archivo (HTTP " + r.status + ").");
          return r.text();
        })
        .then(function (txt) { renderPoligono(txt, extDe(nombre)); })
        .catch(function (err) { mostrarError(err.message); });
    } else {
      mostrarError("Este tipo de archivo no se puede previsualizar en el navegador. Use el botón «Descargar» para abrirlo.");
    }
  }

  document.addEventListener("click", function (evt) {
    const btn = evt.target && evt.target.closest && evt.target.closest("[data-visor-url]");
    if (!btn) return;
    evt.preventDefault();
    abrirUrl({
      url: btn.dataset.visorUrl,
      nombre: btn.dataset.visorNombre || btn.textContent.trim(),
      tipo: btn.dataset.visorTipo || "",
    });
  });

  window.ProbosqueVisor = {
    abrirArchivoLocal: abrirArchivoLocal,
    abrirUrl: abrirUrl,
    esPrevisualizable: function (nombre) {
      const ext = extDe(nombre);
      return [".pdf", ".jpg", ".jpeg", ".png", ".webp", ".gif", ".geojson", ".json", ".kml"].indexOf(ext) !== -1;
    },
  };
})();
