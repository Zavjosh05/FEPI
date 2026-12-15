// El archivo se analiza en el servidor del sistema. La lectura previa no crea un comprobante.
(function () {
  const form = document.getElementById("form-comprobante");
  if (form) {
    const { archivo, numero_cuenta: numero, revisada, csrfmiddlewaretoken } = form.elements;
    const estado = document.getElementById("estado-cuenta");
    const guardar = form.querySelector("button[type=submit]");
    const inicial = estado.textContent;
    let lectura;

    function cancelar() {
      if (lectura) lectura.abort();
      lectura = null;
      guardar.disabled = false;
    }

    numero.addEventListener("input", function () {
      cancelar();
      revisada.value = "1";
      estado.textContent = "Compruebe el número con el original. No capture la CLABE.";
    });

    async function leer() {
      cancelar();
      numero.value = "";
      revisada.value = "1";
      const fichero = archivo.files[0];
      estado.textContent = inicial;
      if (!fichero) return;
      const manual = "No se identificó una cuenta única. Puede escribir el número o guardar solo el comprobante.";
      if (fichero.size > 10 * 1024 * 1024) {
        estado.textContent = manual;
        return;
      }
      const datos = new FormData();
      datos.append("archivo", fichero);
      datos.append("csrfmiddlewaretoken", csrfmiddlewaretoken.value);
      const actual = new AbortController();
      lectura = actual;
      guardar.disabled = true;
      estado.textContent = "Buscando el número de cuenta…";
      const tiempo = setTimeout(() => actual.abort(), 15000);
      try {
        const respuesta = await fetch(form.dataset.leer, { method: "POST", body: datos, signal: actual.signal });
        const dato = respuesta.ok ? (await respuesta.json()).numero : "";
        if (lectura === actual && archivo.files[0] === fichero) {
          numero.value = dato || "";
          estado.textContent = dato ? "Número detectado. Compárelo con el comprobante antes de guardar." : manual;
        }
      } catch {
        if (lectura === actual) estado.textContent = manual;
      } finally {
        clearTimeout(tiempo);
        if (lectura === actual) cancelar();
      }
    }
    archivo.addEventListener("change", leer);
    archivo.addEventListener("probosque:archivo-actualizado", leer);
  }

  document.querySelectorAll("form[data-ver-cuenta]").forEach(function (fila) {
    const texto = fila.querySelector("span");
    const oculto = texto.textContent;
    const boton = fila.querySelector("button");
    function ocultar() {
      texto.textContent = oculto;
      boton.textContent = "Mostrar número";
    }
    window.addEventListener("pagehide", ocultar);
    fila.addEventListener("submit", async function (evento) {
      evento.preventDefault();
      if (texto.textContent !== oculto) return ocultar();
      boton.disabled = true;
      try {
        const respuesta = await fetch(fila.action, { method: "POST", body: new FormData(fila) });
        const numero = respuesta.ok && (await respuesta.json()).numero;
        if (numero) {
          texto.textContent = numero;
          boton.textContent = "Ocultar número";
        } else {
          boton.textContent = "No se pudo consultar. Reintentar";
        }
      } catch {
        boton.textContent = "No se pudo consultar. Reintentar";
      } finally {
        boton.disabled = false;
      }
    });
  });
})();
