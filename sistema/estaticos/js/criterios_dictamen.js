// HU-2.1. Los controles orientan la revisión. El servicio vuelve a evaluar cada criterio al recibirla.
(() => {
  const form = document.getElementById("form-dictamen-tecnico");
  if (!form) return;
  const filas = Array.from(form.querySelectorAll("[data-criterio]"));
  const conteo = form.querySelector("#conteo-criterios");
  const efecto = form.querySelector("#efecto-dictamen");
  const revisar = form.querySelector("#primera-revision");
  let destino;
  function actualizar() {
    let pendientes = 0, bloqueos = 0, prioridad = 0;
    destino = null;
    for (const fila of filas) {
      const tipo = fila.dataset.efecto;
      const resp = fila.dataset.automatico || fila.querySelector("input:checked")?.value;
      const puntos = fila.querySelector('input[type="number"]');
      const nota = fila.querySelector('input[name^="n-"]');
      const mensaje = fila.querySelector("[data-efecto-respuesta]");
      const impedimento = tipo === "elegibilidad" && resp === "no";
      const sinMotivo = !fila.dataset.automatico && tipo === "elegibilidad" && resp === "na" && !nota?.value.trim();
      const falta = tipo === "elegibilidad" && (!resp || sinMotivo);
      fila.classList.toggle("table-danger", impedimento);
      mensaje.classList.toggle("text-danger", impedimento);
      mensaje.classList.toggle("text-secondary", !impedimento);
      if (tipo !== "elegibilidad") {
        if (!resp && !puntos?.value) prioridad++;
        mensaje.textContent = tipo === "puntaje"
          ? "Aporta puntos al orden de atención."
          : (resp === "si" ? "Se suma una preferencia." : "Sin preferencia. No impide un dictamen factible.");
      } else if (impedimento) {
        bloqueos++;
        mensaje.textContent = "Impide el resultado factible.";
      } else if (falta) {
        pendientes++;
        destino ||= sinMotivo ? nota : fila.querySelector('input[type="radio"]');
        mensaje.textContent = sinMotivo ? "Indique por qué no aplica." : "Pendiente de revisión.";
      } else {
        mensaje.textContent = resp === "na" ? "Se excluye de la revisión." : "Cumple el requisito.";
      }
    }
    conteo.textContent = "Elegibilidad pendiente · " + pendientes + "   /   Impedimentos · " + bloqueos +
      "   /   Prioridad sin capturar · " + prioridad;
    revisar.hidden = !destino;
    efecto.classList.toggle("text-danger", bloqueos > 0);
    efecto.textContent = bloqueos ? "Hay impedimentos. El resultado no puede ser factible."
      : pendientes ? "Complete los requisitos de elegibilidad y los motivos pendientes."
      : "Requisitos de elegibilidad revisados. Elija el resultado y escriba el motivo.";
  }
  revisar.addEventListener("click", () => {
    destino?.scrollIntoView({block: "center"});
    destino?.focus({preventScroll: true});
  });
  form.addEventListener("input", actualizar);
  window.addEventListener("pageshow", actualizar);
  actualizar();
  conteo.parentElement.hidden = false;
})();
