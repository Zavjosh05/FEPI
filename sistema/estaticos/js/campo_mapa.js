// Interfaz móvil del técnico de campo (HU-8.6 · Paso 19):
// - Mapa Leaflet con capa del municipio y polígono declarado
// - Agregar vértices tocando el mapa o con GPS (navigator.geolocation + precisión en metros)
// - Tabla editable de coordenadas en grados decimales (WGS84) y UTM zona 14N (cálculo local sin CDN)
// - Cálculo de superficie en vivo y comparación contra la superficie declarada (umbral configurable)
// - Compresión de fotos en el navegador antes de subir (almacenamiento limitado)
(function () {
  "use strict";

  // Conversión WGS84 (lat, lon) -> UTM zona 14N (EPSG:32614, meridiano central -99°)
  function wgs84AUtn14(latDeg, lonDeg) {
    var a = 6378137.0;
    var f = 1 / 298.257223563;
    var k0 = 0.9996;
    var e2 = f * (2 - f);
    var ep2 = e2 / (1 - e2);
    var lat = latDeg * Math.PI / 180;
    var lon = lonDeg * Math.PI / 180;
    var lon0 = -99 * Math.PI / 180;
    var N = a / Math.sqrt(1 - e2 * Math.sin(lat) * Math.sin(lat));
    var T = Math.tan(lat) * Math.tan(lat);
    var C = ep2 * Math.cos(lat) * Math.cos(lat);
    var A = Math.cos(lat) * (lon - lon0);
    var M = a * (
      (1 - e2 / 4 - 3 * e2 * e2 / 64 - 5 * Math.pow(e2, 3) / 256) * lat
      - (3 * e2 / 8 + 3 * e2 * e2 / 32 + 45 * Math.pow(e2, 3) / 1024) * Math.sin(2 * lat)
      + (15 * e2 * e2 / 256 + 45 * Math.pow(e2, 3) / 1024) * Math.sin(4 * lat)
      - (35 * Math.pow(e2, 3) / 3072) * Math.sin(6 * lat)
    );
    var este = 500000 + k0 * N * (
      A + (1 - T + C) * Math.pow(A, 3) / 6
      + (5 - 18 * T + T * T + 72 * C - 58 * ep2) * Math.pow(A, 5) / 120
    );
    var norte = k0 * (
      M + N * Math.tan(lat) * (
        A * A / 2
        + (5 - T + 9 * C + 4 * C * C) * Math.pow(A, 4) / 24
        + (61 - 58 * T + T * T + 600 * C - 330 * ep2) * Math.pow(A, 6) / 720
      )
    );
    return { este: este, norte: norte };
  }

  // Conversión inversa UTM zona 14N (EPSG:32614) -> WGS84 (lat, lon), para capturar coordenadas a mano (B-01)
  function utn14AWgs84(este, norte) {
    var a = 6378137.0;
    var f = 1 / 298.257223563;
    var k0 = 0.9996;
    var e2 = f * (2 - f);
    var ep2 = e2 / (1 - e2);
    var e1 = (1 - Math.sqrt(1 - e2)) / (1 + Math.sqrt(1 - e2));
    var x = este - 500000;
    var M = norte / k0;
    var mu = M / (a * (1 - e2 / 4 - 3 * e2 * e2 / 64 - 5 * Math.pow(e2, 3) / 256));
    var phi1 = mu
      + (3 * e1 / 2 - 27 * Math.pow(e1, 3) / 32) * Math.sin(2 * mu)
      + (21 * e1 * e1 / 16 - 55 * Math.pow(e1, 4) / 32) * Math.sin(4 * mu)
      + (151 * Math.pow(e1, 3) / 96) * Math.sin(6 * mu)
      + (1097 * Math.pow(e1, 4) / 512) * Math.sin(8 * mu);
    var N1 = a / Math.sqrt(1 - e2 * Math.sin(phi1) * Math.sin(phi1));
    var T1 = Math.tan(phi1) * Math.tan(phi1);
    var C1 = ep2 * Math.cos(phi1) * Math.cos(phi1);
    var R1 = a * (1 - e2) / Math.pow(1 - e2 * Math.sin(phi1) * Math.sin(phi1), 1.5);
    var D = x / (N1 * k0);
    var lat = phi1 - (N1 * Math.tan(phi1) / R1) * (
      D * D / 2
      - (5 + 3 * T1 + 10 * C1 - 4 * C1 * C1 - 9 * ep2) * Math.pow(D, 4) / 24
      + (61 + 90 * T1 + 298 * C1 + 45 * T1 * T1 - 252 * ep2 - 3 * C1 * C1) * Math.pow(D, 6) / 720
    );
    var lon = (D - (1 + 2 * T1 + C1) * Math.pow(D, 3) / 6
      + (5 - 2 * C1 + 28 * T1 - 3 * C1 * C1 + 8 * ep2 + 24 * T1 * T1) * Math.pow(D, 5) / 120) / Math.cos(phi1);
    return { lat: lat * 180 / Math.PI, lon: -99 + lon * 180 / Math.PI };
  }

  function leerNumero(texto) {
    var n = parseFloat(String(texto || "").replace(/\s/g, "").replace(",", "."));
    return Number.isNaN(n) ? null : n;
  }

  function calcularSuperficieHa(vertices) {
    if (vertices.length < 3) return 0;
    var pts = vertices.map(function (v) { return wgs84AUtn14(v.lat, v.lon); });
    var area = 0;
    for (var i = 0; i < pts.length; i++) {
      var j = (i + 1) % pts.length;
      area += pts[i].este * pts[j].norte - pts[j].este * pts[i].norte;
    }
    return Math.abs(area) / 2.0 / 10000.0;
  }

  function iniciarCampoMapa() {
    var div = document.getElementById("mapa-campo");
    if (!div || !window.L) return;

    var vertices = [];
    var marcadores = [];
    var capaPol = null;
    var mapa = L.map(div, { zoomControl: true }).setView([19.35, -99.6], 10);
    window.mapaCampo = mapa;

    // B-04: el mapa base es configurable (MAPA_TESELAS_URL). Si falla o no hay dirección, los polígonos siguen
    // visibles sobre fondo liso, con el aviso «Mapa base no disponible». No se descargan teselas en lote.
    var avisoBase = document.getElementById("aviso-mapa-base");
    function mostrarAvisoBase() { if (avisoBase) avisoBase.hidden = false; }
    if (div.dataset.teselas) {
      var fallasTeselas = 0;
      L.tileLayer(div.dataset.teselas, {
        maxZoom: 19,
        attribution: "&copy; colaboradores de OpenStreetMap",
      }).on("tileerror", function () {
        fallasTeselas += 1;
        if (fallasTeselas >= 2) mostrarAvisoBase();
      }).addTo(mapa);
    } else {
      mostrarAvisoBase();
    }

    var editable = div.dataset.editable !== "0";

    // Cargar municipio, terreno declarado y polígono levantado de la visita
    var urlGeo = div.dataset.geoUrl;
    if (urlGeo) {
      fetch(urlGeo, { credentials: "same-origin" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) {
          if (!d) { div.dataset.listo = "1"; return; }
          var bounds = null;
          if (d.municipio) {
            var cMun = L.geoJSON(d.municipio, {
              style: { color: "#b45309", weight: 2, fillColor: "#f59e0b", fillOpacity: 0.1 },
            }).addTo(mapa);
            bounds = cMun.getBounds();
          }
          if (d.terreno_declarado) {
            var cTer = L.geoJSON(d.terreno_declarado, {
              style: { color: "#7c3aed", weight: 2, dashArray: "5 4", fillOpacity: 0.15 },
            }).addTo(mapa);
            bounds = cTer.getBounds();
          }
          if (d.levantado) {
            var cLev = L.geoJSON(d.levantado, {
              style: { color: "#1f5130", weight: 2.5, fillColor: "#2a6f4b", fillOpacity: 0.3 },
            }).addTo(mapa);
            bounds = cLev.getBounds();
            div.dataset.levantado = "1";
          }
          if (bounds && bounds.isValid() && vertices.length < 3) mapa.fitBounds(bounds, { padding: [20, 20] });
          div.dataset.listo = "1";
        })
        .catch(function () { div.dataset.listo = "1"; });
    } else {
      div.dataset.listo = "1";
    }
    if (!editable) return;

    var tbody = document.getElementById("tbody-vertices-campo");
    var hiddenInput = document.getElementById("id_vertices_json");
    var erroresEl = document.getElementById("errores-campo");

    function mostrarErrores(lista) {
      if (!erroresEl) return;
      var ul = erroresEl.querySelector("ul") || erroresEl.appendChild(document.createElement("ul"));
      ul.textContent = "";
      (lista || []).forEach(function (m) {
        var li = document.createElement("li");
        li.textContent = m;
        ul.appendChild(li);
      });
      erroresEl.hidden = !(lista && lista.length);
    }

    // Los vértices capturados se conservan si el servidor devolvió el formulario con errores
    if (hiddenInput && hiddenInput.value) {
      try {
        var previos = JSON.parse(hiddenInput.value);
        if (Array.isArray(previos)) {
          previos.forEach(function (v) {
            var lat = leerNumero(v && v.lat), lon = leerNumero(v && v.lon);
            if (lat !== null && lon !== null) vertices.push({ lat: lat, lon: lon });
          });
        }
      } catch (e) { /* valor inicial vacío */ }
    }

    function encuadrarVertices() {
      if (vertices.length) {
        mapa.fitBounds(L.latLngBounds(vertices.map(function (v) { return [v.lat, v.lon]; })), { padding: [30, 30], maxZoom: 17 });
      }
    }

    function reemplazarVertices(lista, origen) {
      vertices = lista.map(function (v) { return { lat: Number(v.lat), lon: Number(v.lon) }; });
      sincronizar();
      encuadrarVertices();
      mostrarErrores([]);
      if (estadoGps) estadoGps.textContent = vertices.length + " vértices cargados desde " + origen + ". Ajústelos en campo si hace falta.";
    }
    var resumenEl = document.getElementById("resumen-superficie-campo");
    var supDeclarada = parseFloat(div.dataset.supDeclarada || "0") || 0;
    var umbralPct = parseFloat(div.dataset.umbralPct || "10") || 10;

    function sincronizar() {
      marcadores.forEach(function (m) { mapa.removeLayer(m); });
      marcadores = [];
      if (capaPol) { mapa.removeLayer(capaPol); capaPol = null; }

      vertices.forEach(function (v, idx) {
        var mk = L.circleMarker([v.lat, v.lon], {
          radius: 6, color: "#1f5130", fillColor: "#2a6f4b", fillOpacity: 0.9,
        }).addTo(mapa).bindTooltip("V" + (idx + 1), { permanent: true, direction: "top" });
        marcadores.push(mk);
      });

      if (vertices.length >= 3) {
        capaPol = L.polygon(vertices.map(function (v) { return [v.lat, v.lon]; }), {
          color: "#1f5130", weight: 2.5, fillColor: "#2a6f4b", fillOpacity: 0.25,
        }).addTo(mapa);
      }

      if (tbody) {
        tbody.textContent = "";
        vertices.forEach(function (v, idx) {
          var utm = wgs84AUtn14(v.lat, v.lon);
          var tr = document.createElement("tr");

          var tdIdx = document.createElement("td");
          tdIdx.textContent = "V" + (idx + 1);
          tdIdx.className = "fw-semibold";

          var tdLat = document.createElement("td");
          var inLat = document.createElement("input");
          inLat.type = "number"; inLat.step = "0.000001";
          inLat.className = "form-control form-control-sm dato-mono";
          inLat.value = v.lat.toFixed(6);
          inLat.addEventListener("change", function () {
            var n = parseFloat(inLat.value);
            if (!Number.isNaN(n)) { vertices[idx].lat = n; sincronizar(); }
          });
          tdLat.appendChild(inLat);

          var tdLon = document.createElement("td");
          var inLon = document.createElement("input");
          inLon.type = "number"; inLon.step = "0.000001";
          inLon.className = "form-control form-control-sm dato-mono";
          inLon.value = v.lon.toFixed(6);
          inLon.addEventListener("change", function () {
            var n = parseFloat(inLon.value);
            if (!Number.isNaN(n)) { vertices[idx].lon = n; sincronizar(); }
          });
          tdLon.appendChild(inLon);

          var tdUtm = document.createElement("td");
          tdUtm.className = "dato-mono small text-secondary text-nowrap";
          tdUtm.textContent = "E " + utm.este.toFixed(1) + " · N " + utm.norte.toFixed(1);

          var tdAct = document.createElement("td");
          var btnDel = document.createElement("button");
          btnDel.type = "button"; btnDel.className = "btn btn-outline-danger btn-sm py-0 px-1";
          btnDel.textContent = "×"; btnDel.title = "Eliminar vértice";
          btnDel.addEventListener("click", function () { vertices.splice(idx, 1); sincronizar(); });
          tdAct.appendChild(btnDel);

          tr.append(tdIdx, tdLat, tdLon, tdUtm, tdAct);
          tbody.appendChild(tr);
        });
      }

      if (hiddenInput) hiddenInput.value = JSON.stringify(vertices);

      if (resumenEl) {
        if (vertices.length < 3) {
          resumenEl.className = "alert alert-light border small py-2 mb-2";
          resumenEl.textContent = "Vértices capturados: " + vertices.length + " (se requieren al menos 3 para cerrar el polígono).";
        } else {
          var ha = calcularSuperficieHa(vertices);
          var txt = "Superficie calculada: " + ha.toFixed(4) + " ha (UTM 14N)";
          var alerta = false;
          if (supDeclarada > 0) {
            var diff = Math.abs(ha - supDeclarada) * 100 / supDeclarada;
            txt += " · Diferencia vs. solicitada (" + supDeclarada.toFixed(2) + " ha): " + diff.toFixed(1) + " %";
            if (diff > umbralPct) {
              txt += " (supera el umbral de " + umbralPct + " %)";
              alerta = true;
            }
          }
          resumenEl.className = "alert small py-2 mb-2 " + (alerta ? "alert-warning" : "alert-success");
          resumenEl.textContent = txt;
        }
      }
    }

    mapa.on("click", function (ev) {
      vertices.push({ lat: ev.latlng.lat, lon: ev.latlng.lng });
      sincronizar();
    });

    var btnGps = document.getElementById("btn-agregar-gps");
    var estadoGps = document.getElementById("estado-gps");
    if (btnGps) {
      btnGps.addEventListener("click", function () {
        if (!navigator.geolocation) {
          if (estadoGps) estadoGps.textContent = "Este navegador no soporta geolocalización.";
          return;
        }
        if (estadoGps) estadoGps.textContent = "Obteniendo ubicación GPS...";
        navigator.geolocation.getCurrentPosition(
          function (pos) {
            var lat = pos.coords.latitude;
            var lon = pos.coords.longitude;
            var acc = Math.round(pos.coords.accuracy || 0);
            vertices.push({ lat: lat, lon: lon });
            sincronizar();
            mapa.setView([lat, lon], Math.max(mapa.getZoom(), 15));
            if (estadoGps) estadoGps.textContent = "Punto agregado (precisión ±" + acc + " m).";
          },
          function (err) {
            if (estadoGps) estadoGps.textContent = "No se pudo obtener ubicación: " + (err.message || "permiso denegado");
          },
          { enableHighAccuracy: true, timeout: 10000 }
        );
      });
    }

    var btnLimpiar = document.getElementById("btn-limpiar-vertices");
    if (btnLimpiar) {
      btnLimpiar.addEventListener("click", function () { vertices = []; sincronizar(); mostrarErrores([]); });
    }

    function csrf() {
      var el = document.querySelector("#form-campo-visita [name=csrfmiddlewaretoken]");
      return el ? el.value : "";
    }

    // B-01 · «Usar el terreno declarado como base»
    var btnTerreno = document.getElementById("btn-usar-terreno");
    if (btnTerreno) {
      btnTerreno.addEventListener("click", function () {
        fetch(btnTerreno.dataset.url, { credentials: "same-origin" })
          .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
          .then(function (res) {
            if (!res.ok) { mostrarErrores([res.d.error || "No se pudo leer el terreno declarado."]); return; }
            reemplazarVertices(res.d.vertices || [], "el terreno declarado");
          })
          .catch(function () { mostrarErrores(["No se pudo leer el terreno declarado."]); });
      });
    }

    // B-01 · «Importar archivo» (GeoJSON, KML, SHP .zip o CSV de puntos)
    var inImportar = document.getElementById("id_archivo_importar");
    if (inImportar) {
      inImportar.addEventListener("change", function () {
        if (!inImportar.files || !inImportar.files.length) return;
        var datos = new FormData();
        datos.append("archivo", inImportar.files[0]);
        fetch(inImportar.dataset.url, {
          method: "POST", body: datos, credentials: "same-origin", headers: { "X-CSRFToken": csrf() },
        })
          .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
          .then(function (res) {
            if (!res.ok) { mostrarErrores([res.d.error || "No se pudo leer el archivo."]); return; }
            reemplazarVertices(res.d.vertices || [], "el archivo «" + (res.d.nombre || "") + "»");
          })
          .catch(function () { mostrarErrores(["No se pudo leer el archivo."]); })
          .then(function () { inImportar.value = ""; });
      });
    }

    // B-01 · «Agregar coordenada» en grados decimales o UTM 14N
    var selSistema = document.getElementById("id_sistema_coord");
    var inA = document.getElementById("id_coord_a");
    var inB = document.getElementById("id_coord_b");
    var etqA = document.getElementById("etq-coord-a");
    var etqB = document.getElementById("etq-coord-b");
    if (selSistema) {
      selSistema.addEventListener("change", function () {
        var utm = selSistema.value === "utm";
        if (etqA) etqA.textContent = utm ? "Este (m)" : "Latitud (°N)";
        if (etqB) etqB.textContent = utm ? "Norte (m)" : "Longitud (°O, negativa)";
        if (inA) inA.placeholder = utm ? "526817.8" : "19.120000";
        if (inB) inB.placeholder = utm ? "2116574.5" : "-98.745000";
      });
    }
    var btnCoord = document.getElementById("btn-agregar-coordenada");
    if (btnCoord) {
      btnCoord.addEventListener("click", function () {
        var a = leerNumero(inA && inA.value), b = leerNumero(inB && inB.value);
        if (a === null || b === null) {
          mostrarErrores(["Escriba las dos coordenadas del vértice como números."]);
          if (inA) inA.focus();
          return;
        }
        var punto;
        if (selSistema && selSistema.value === "utm") {
          if (a < 100000 || a > 900000 || b < 1000000 || b > 10000000) {
            mostrarErrores(["La coordenada UTM 14N no es válida: el este va de 100 000 a 900 000 m y el norte es de siete cifras."]);
            return;
          }
          punto = utn14AWgs84(a, b);
        } else {
          if (a < -90 || a > 90 || b < -180 || b > 180) {
            mostrarErrores(["La latitud va de -90 a 90 y la longitud de -180 a 180 grados."]);
            return;
          }
          punto = { lat: a, lon: b };
        }
        vertices.push({ lat: Math.round(punto.lat * 1e7) / 1e7, lon: Math.round(punto.lon * 1e7) / 1e7 });
        sincronizar();
        encuadrarVertices();
        mostrarErrores([]);
        if (inA) inA.value = "";
        if (inB) inB.value = "";
        if (inA) inA.focus();
      });
    }

    sincronizar();
    encuadrarVertices();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciarCampoMapa);
  else iniciarCampoMapa();
})();
