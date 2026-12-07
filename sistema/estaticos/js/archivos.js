// Campos de archivo en español con el estilo de Bootstrap (el texto del control nativo depende del idioma
// del navegador). Se aplica a la página y a lo que HTMX inserte después.
(function () {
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
        quitar.classList.toggle("d-none", !archivos.length);
      }
      campo.parentNode.insertBefore(grupo, campo);
      grupo.append(boton, nombre, quitar, campo);
      campo.classList.add("d-none");
      boton.addEventListener("click", function () { campo.click(); });
      quitar.addEventListener("click", function () {
        campo.value = "";
        campo.dispatchEvent(new Event("change", { bubbles: true }));
      });
      campo.addEventListener("change", actualizar);
      actualizar();
    });
  }
  if (window.htmx) {
    htmx.onLoad(mejorar);
  } else {
    document.addEventListener("DOMContentLoaded", function () { mejorar(document); });
  }
})();
