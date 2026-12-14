// Campos de archivo en español con el estilo de Bootstrap (el texto del control nativo depende del idioma
// del navegador). Se aplica a la página y a lo que HTMX inserte después.
//
// Además, en los campos que declaran `accept` con extensiones (los requisitos del registro, entre ellos el
// polígono del terreno), revisa en cuanto se elige el archivo que su extensión sea una de las pedidas y que su
// contenido corresponda a ella (un PDF renombrado a .kml, un .zip sin .shp, etc.). Si no corresponde, quita el
// archivo y muestra un aviso con lo que se esperaba. El servidor vuelve a validar al enviar.
(function () {
  const NOMBRES = {
    ".pdf": "PDF (.pdf)", ".jpg": "imagen JPG (.jpg)", ".jpeg": "imagen JPG (.jpeg)", ".png": "imagen PNG (.png)",
    ".geojson": "GeoJSON (.geojson)", ".json": "GeoJSON (.json)", ".kml": "KML (.kml)", ".zip": "Shapefile o paquete comprimido (.zip)",
    ".cer": "certificado (.cer)", ".crt": "certificado (.crt)", ".pem": "certificado o llave (.pem)",
    ".key": "llave privada (.key)",
  };
  const TIPOS_GEOJSON = ["FeatureCollection", "Feature", "Polygon", "MultiPolygon", "GeometryCollection"];
  const LIMITE_LECTURA = 25 * 1024 * 1024; // más grande que esto solo se revisa la extensión

  function extension(nombre) {
    const i = nombre.lastIndexOf(".");
    return i > 0 ? nombre.slice(i).toLowerCase() : "";
  }

  function extensionesAceptadas(campo) {
    return (campo.getAttribute("accept") || "").split(",")
      .map(function (e) { return e.trim().toLowerCase(); })
      .filter(function (e) { return e.charAt(0) === "."; });
  }

  function describir(exts) {
    const vistos = [];
    exts.forEach(function (e) {
      const n = NOMBRES[e] || e;
      if (vistos.indexOf(n) === -1 && !(e === ".jpeg" && exts.indexOf(".jpg") !== -1)) vistos.push(n);
    });
    if (vistos.length <= 1) return vistos.join("");
    return vistos.slice(0, -1).join(", ") + " o " + vistos[vistos.length - 1];
  }

  function empiezaCon(bytes, firma) {
    if (bytes.length < firma.length) return false;
    for (let i = 0; i < firma.length; i++) if (bytes[i] !== firma[i]) return false;
    return true;
  }

  function contiene(bytes, texto) {
    const minuscula = function (b) { return b >= 65 && b <= 90 ? b + 32 : b; }; // sin distinguir mayúsculas
    const t = Array.from(texto.toLowerCase()).map(function (c) { return c.charCodeAt(0); });
    outer: for (let i = 0; i + t.length <= bytes.length; i++) {
      for (let j = 0; j < t.length; j++) {
        if (minuscula(bytes[i + j]) !== t[j]) continue outer;
      }
      return true;
    }
    return false;
  }

  // Devuelve "" si el contenido corresponde a la extensión, o el motivo por el que no corresponde.
  function revisarContenido(ext, bytes) {
    const texto = function () { return new TextDecoder("utf-8").decode(bytes).replace(/^﻿/, "").trim(); };
    switch (ext) {
      case ".pdf":
        return contiene(bytes.subarray(0, 1024), "%PDF-") ? "" : "su contenido no es un PDF";
      case ".jpg":
      case ".jpeg":
        return empiezaCon(bytes, [0xFF, 0xD8, 0xFF]) ? "" : "su contenido no es una imagen JPG";
      case ".png":
        return empiezaCon(bytes, [0x89, 0x50, 0x4E, 0x47]) ? "" : "su contenido no es una imagen PNG";
      case ".zip":
        return empiezaCon(bytes, [0x50, 0x4B]) ? "" : "su contenido no es un archivo .zip";
      case ".kml":
        return contiene(bytes.subarray(0, 4096), "<kml") ? "" : "su contenido no es un KML";
      case ".geojson":
      case ".json": {
        let datos;
        try { datos = JSON.parse(texto()); } catch (e) { return "su contenido no es un GeoJSON válido"; }
        return datos && TIPOS_GEOJSON.indexOf(datos.type) !== -1 ? "" : "no contiene un polígono GeoJSON";
      }
      default:
        return "";
    }
  }

  // Para campos que solo admiten archivos geográficos, el .zip debe traer un Shapefile (.shp).
  function revisarShapefile(campo, ext, bytes) {
    if (ext !== ".zip") return "";
    const exts = extensionesAceptadas(campo);
    const soloGeograficos = exts.every(function (e) { return [".zip", ".geojson", ".json", ".kml"].indexOf(e) !== -1; });
    if (!soloGeograficos || exts.indexOf(".geojson") === -1) return "";
    return contiene(bytes, ".shp") ? "" : "el .zip no contiene un Shapefile (.shp)";
  }

  function mostrarAviso(campo, grupo, mensaje) {
    let aviso = grupo.nextElementSibling;
    if (!aviso || !aviso.hasAttribute("data-aviso-archivo")) {
      aviso = document.createElement("div");
      aviso.className = "alert alert-warning small py-1 px-2 mt-1 mb-1";
      aviso.setAttribute("role", "alert");
      aviso.setAttribute("data-aviso-archivo", "");
      aviso.setAttribute("data-prueba", "aviso-archivo");
      grupo.parentNode.insertBefore(aviso, grupo.nextSibling);
    }
    aviso.textContent = mensaje;
  }

  function quitarAviso(grupo) {
    const aviso = grupo.nextElementSibling;
    if (aviso && aviso.hasAttribute("data-aviso-archivo")) aviso.remove();
  }

  async function validar(campo, grupo, actualizar) {
    const exts = extensionesAceptadas(campo);
    const archivos = Array.from(campo.files || []);
    if (!exts.length || !archivos.length) return;
    const turno = (campo._turnoValidacion || 0) + 1;
    campo._turnoValidacion = turno;
    for (const archivo of archivos) {
      const ext = extension(archivo.name);
      let motivo = "";
      if (exts.indexOf(ext) === -1) {
        motivo = ext ? "tiene extensión «" + ext + "»" : "no tiene extensión";
      } else if (archivo.size === 0) {
        motivo = "está vacío";
      } else if (archivo.size <= LIMITE_LECTURA && archivo.arrayBuffer) {
        try {
          const bytes = new Uint8Array(await archivo.arrayBuffer());
          motivo = revisarContenido(ext, bytes) || revisarShapefile(campo, ext, bytes);
        } catch (e) {
          motivo = "";
        }
      }
      if (campo._turnoValidacion !== turno) return; // se eligió otro archivo mientras se leía este
      if (motivo) {
        campo.value = "";
        actualizar();
        campo.dispatchEvent(new Event("probosque:archivo-actualizado", { bubbles: true }));
        mostrarAviso(campo, grupo,
          "El archivo «" + archivo.name + "» no corresponde a lo solicitado: " + motivo + ". " +
          "Se espera " + describir(exts) + ". Elija el archivo correcto.");
        return;
      }
    }
  }

  function mejorar(raiz) {
    raiz.querySelectorAll("input[type=file]:not([data-archivo])").forEach(function (campo) {
      campo.dataset.archivo = "1";
      const grupo = document.createElement("div");
      grupo.className = "input-group" + (campo.classList.contains("form-control-sm") ? " input-group-sm" : "");
      if (campo.style.maxWidth) grupo.style.maxWidth = campo.style.maxWidth;
      const boton = document.createElement("button");
      boton.type = "button";
      boton.className = "btn btn-outline-secondary";
      boton.textContent = "Elegir archivo";
      const nombre = document.createElement("span");
      nombre.className = "form-control text-truncate text-secondary";
      const ver = document.createElement("button");
      ver.type = "button";
      ver.className = "btn btn-outline-primary d-none";
      ver.textContent = "Ver";
      ver.title = "Ver vista previa del archivo";
      ver.setAttribute("data-prueba", "boton-ver-archivo");
      const quitar = document.createElement("button");
      quitar.type = "button";
      quitar.className = "btn btn-outline-secondary d-none";
      quitar.textContent = "×";
      quitar.title = "Quitar archivo";
      quitar.setAttribute("aria-label", "Quitar archivo");
      function actualizar() {
        const archivos = Array.from(campo.files || []);
        nombre.textContent = archivos.length ? archivos.map(function (a) { return a.name; }).join(", ") : "Ningún archivo seleccionado";
        nombre.classList.toggle("text-secondary", !archivos.length);
        const puedeVer = archivos.length > 0 && window.ProbosqueVisor && window.ProbosqueVisor.esPrevisualizable(archivos[0].name);
        ver.classList.toggle("d-none", !puedeVer);
        quitar.classList.toggle("d-none", !archivos.length);
      }
      campo.parentNode.insertBefore(grupo, campo);
      grupo.append(boton, nombre, ver, quitar, campo);
      campo.classList.add("d-none");
      boton.addEventListener("click", function () { campo.click(); });
      ver.addEventListener("click", function () {
        if (campo.files && campo.files[0] && window.ProbosqueVisor) {
          window.ProbosqueVisor.abrirArchivoLocal(campo.files[0]);
        }
      });
      quitar.addEventListener("click", function () {
        campo.value = "";
        campo.dispatchEvent(new Event("change", { bubbles: true }));
      });
      campo.addEventListener("change", function () {
        actualizar();
        quitarAviso(grupo);
        validar(campo, grupo, actualizar);
      });
      actualizar();
      if (campo.files && campo.files.length) {
        validar(campo, grupo, actualizar);
      }
    });
  }
  if (window.htmx) {
    htmx.onLoad(mejorar);
  } else {
    document.addEventListener("DOMContentLoaded", function () { mejorar(document); });
  }
})();
