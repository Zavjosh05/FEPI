  // Una sola instancia del mapa mantiene zoom, capas y selección entre Resumen y Mapa.
  const ver = id => document.getElementById(id);
  const mapaVivo = document.querySelector(".mapa-tarjeta");
  const panelMapa = document.querySelector("#panel-mapa .principal");
  const barraMapa = mapaVivo.querySelector(".barra");
  const leyendaViva = ver("leyenda").closest("section");
  const filtros = ver("controles");
  const mastil = document.querySelector(".bs-titulo");
  ver("titulo").textContent = "Calculadora forestal";
  mastil.querySelector(".etiqueta").textContent = "PROBOSQUE";
  mastil.insertAdjacentHTML("afterbegin", '<svg viewBox="0 0 40 40" width="40" height="40" aria-hidden="true"><rect width="40" height="40" fill="#15604d" rx="11"/><path d="M7 29 14 18h-3l5-8 4 6-4 7h3l-4 6zm11 0 6-10h-3l5-9 6 9h-3l6 10Z" fill="#dbf2cc"/><path d="M25 27v7" stroke="#dbf2cc" stroke-width="2"/></svg>');
  document.querySelector(".bs-fila").append(ver("pestanas"),ver("btn-tema"));
  document.querySelector(".barra-sup-int").append(filtros);
  filtros.prepend(filtros.querySelector(".buscar"));
  ver("cifras-superficie").removeAttribute("aria-live");
  ver("referencias").append(ver("cifras-superficie"),ver("tarjeta-superficie"),ver("balance-mapbiomas"),ver("balance-ampliada"));
  ver("analisis").append(ver("balance"));
  // Los atajos se conservan en un desplegable independiente.
  const ayudaConsulta = document.createElement("details");
  ayudaConsulta.className = "desplegable";
  ayudaConsulta.innerHTML = "<summary>Periodos rápidos y detalles de la medición</summary>";
  ayudaConsulta.append(ver("contexto"));
  ver("panel-resumen").append(ayudaConsulta);
  ver("cifras").hidden = true;
  ver("aviso").hidden = true;
  ver("aviso").removeAttribute("role");
  ayudaConsulta.append(ver("aviso"));
  ver("vistas").hidden = true;
  barraMapa.insertAdjacentHTML("afterbegin", '<select id="selector-vista" aria-label="Capa del mapa"></select>');
  barraMapa.insertAdjacentHTML("beforeend", '<button type="button" class="enlace" id="ampliar">Ampliar mapa ↗</button>');
  const interruptores = document.createElement("div");
  interruptores.id = "opciones-cobertura";
  interruptores.setAttribute("role","group");
  interruptores.setAttribute("aria-label","Polígono y vegetación");
  elToggleOficial.className = "toggle-ampliada";
  const rotuloOficial = elToggleOficial.querySelector("span");
  rotuloOficial.className = "toggle-texto";
  rotuloOficial.textContent = "Polígono oficial";
  rotuloOficial.before(elToggleAmpliada.querySelector(".toggle-pista").cloneNode());
  elToggleOficial.title = "Ver la superficie oficial de INEGI y la proporción cubierta en el territorio elegido";
  interruptores.append(elToggleOficial, elToggleAmpliada);
  elVerPoligonoOficial.addEventListener("change", pintarMuestra);
  ver("selector-vista").onchange = e => {
    const opcion = [...ver("vistas").children].find(b => b.dataset.vista === e.target.value);
    if (opcion) opcion.click();
  };
  ver("ampliar").onclick = () => mostrarPestana("mapa", {foco:true});
  document.querySelector(".bs-fila").insertAdjacentHTML("beforeend",
    '<button id="abrir-filtros" type="button" aria-expanded="false" aria-controls="controles">Filtros</button>' +
    '<select id="ir-seccion" aria-label="Sección"></select>');
  for (const b of botonesPestana) ver("ir-seccion").add(new Option(b.textContent,b.dataset.pestana));
  ver("ir-seccion").onchange = e => mostrarPestana(e.target.value);
  ver("abrir-filtros").onclick = () => {
    const abierto = filtros.classList.toggle("abierto");
    ver("abrir-filtros").setAttribute("aria-expanded", String(abierto));
    ver("abrir-filtros").textContent = abierto ? "Cerrar filtros" : "Filtros";
  };
  const compacto = matchMedia("(max-width:1040px)");
  function ubicarInterruptores() {
    // En móvil las opciones del mapa quedan visibles incluso con los filtros cerrados.
    const destino = compacto.matches && ["mapa","resumen"].includes(st.pestana) ? barraMapa : filtros;
    destino.append(interruptores);
  }
  compacto.addEventListener("change",ubicarInterruptores);
  function ubicarMapa(nombre) {
    ubicarInterruptores();
    ver("ir-seccion").value = nombre;
    if (nombre === "resumen") {
      ver("mini").append(mapaVivo, leyendaViva);
    } else {
      panelMapa.prepend(mapaVivo);
      panelMapa.querySelector(".lado").prepend(leyendaViva);
    }
    if (nombre === "resumen" || nombre === "mapa") {
      pintarEscala(d3.zoomTransform(svg.node()).k);
      if (enComparador()) actualizarClipComparador();
    }
  }

  function opcionesMapa() {
    const selector = ver("selector-vista");
    selector.replaceChildren();
    const grupos = [
      ["Cobertura",["bosque","cobertura","tipo_bosque","zona_oficial","inventario"]],
      ["Cambios",["comparador","neto","perdida","tendencia"]],
      ["Incendios y uso",["incendios","destino","uso_suelo"]],
      ["Otras fuentes",["mapbiomas"]]
    ];
    for (const [titulo, claves] of grupos) {
      const grupo = document.createElement("optgroup");
      grupo.label = titulo;
      for (const b of ver("vistas").children) {
        if (!claves.includes(b.dataset.vista)) continue;
        const opcion = new Option(b.textContent,b.dataset.vista);
        opcion.disabled = b.disabled;
        grupo.append(opcion);
      }
      if (grupo.children.length) selector.append(grupo);
    }
    selector.value = st.vista;
  }

  // Las tarjetas y la descarga usan la misma fila del municipio o el total solicitado.
  function medicionActual() {
    const b = st.desde, a = enAnio() ? st.anio : st.hasta;
    const par = enAnio() || faltaNdvi() ? null : P();
    const ampliada = usaAmpliada();
    const z = zaValores(st.sel, a);
    const r = {a, b, zona:z?.zona, ampliada, par, z};
    if (enAnio()) {
      r.fin = ampliada ? z?.bosque : bosquePropio(st.sel,a);
    } else if (ampliada) {
      const clave = b + "_" + a;
      const balance = ZA.pares[clave];
      r.inicio = zaValores(st.sel,b)?.bosque;
      r.fin = z?.bosque;
      if (balance?.comparable) {
        const filaZA = st.sel ? ZAMUN?.pares[clave]?.[st.sel] : [balance.perdida,balance.ganancia,balance.neto];
        if (filaZA) [r.perdida,r.ganancia,r.neto] = filaZA;
      } else r.distintas = !!balance || noComparable(par);
    } else if (par) {
      const fila = st.sel ? par.filas[st.sel] : par.tot;
      if (fila) {
        const valor = k => st.sel ? fila[I[k]] : fila[k];
        r.inicio = valor("base");
        r.fin = valor("actual");
        if (noComparable(par)) r.distintas = true;
        else {
          r.perdida = valor("otras") + (esSinDatos(par) ? 0 : valor("inc"));
          r.ganancia = valor("gan");
          r.neto = st.sel ? valor("neto") : r.fin - r.inicio;
        }
      }
    }
    return r;
  }

  const avisoIncendios = document.createElement("div");
  avisoIncendios.className = "desplegable";
  ver("panel-incendios").prepend(avisoIncendios);
  function explicarIncendios(par, incendio) {
    avisoIncendios.hidden = !!par && !incendio && !st.sel;
    avisoIncendios.replaceChildren();
    if (!par) {
      const boton = document.createElement("button");
      boton.className = "accion";
      boton.textContent = enAnio() ? "Comparar años" : "Modificar periodo";
      boton.onclick = () => {
        if (compacto.matches && !filtros.classList.contains("abierto")) ver("abrir-filtros").click();
        if (enAnio()) filtros.querySelector('[data-modo="comparar"]').click();
        ver("desde").focus();
      };
      avisoIncendios.append("Para consultar incendios, elige dos años con datos del periodo. ",boton);
    } else {
      avisoIncendios.textContent = [st.sel ? "El total de incendios corresponde al estado. El desglose por municipio está en la tabla." : "",
        incendio ? "Cobertura incompleta. " + incendio + "." : ""].filter(Boolean).join(" ");
    }
  }

  function pintarMuestra() {
    opcionesMapa();
    elBuscar.value = st.sel || "";
    actualizarBotonLimpiar();
    const r = medicionActual(), lugar = st.sel || D.titulo;
    const {a,b,ampliada,par,fin,inicio,neto,perdida,ganancia} = r;
    const cobertura = ampliada ? "Bosque y otra vegetación" : "Bosque con copa";
    const periodo = enAnio() ? String(a) : b + " – " + a;
    const disponible = Number.isFinite(neto);
    const pct = disponible && inicio > 0 ? pctTxt(neto * 100 / inicio) : "";
    const valor = n => n == null ? "Sin dato" : ha(n);
    const estado = r.distintas ? "Fuentes distintas" : par?.preliminar ? "Preliminar" : "";
    ver("lugar").textContent = lugar;
    ver("lectura").textContent = [cobertura,periodo,estado].filter(Boolean).join("   ·   ");
    const tarjeta = (titulo,numero,nota,clase = "") =>
      `<article class="dato ${clase}"><span>${titulo}</span><strong>${numero}</strong><small>${nota}</small></article>`;
    const cambio = disponible ? signo(neto) + " ha" : r.distintas ? "No comparable" : "Sin dato";
    const ref = r.zona ?? (st.sel ? ZAMUN?.municipios[st.sel]?.zona : ZA?.zona_ha);
    const porcentaje = Number.isFinite(fin) && ref > 0 ? 100 * fin / ref : null;
    const oficial = st.verPoligonoOficial;
    elToggleOficial.hidden = !CAPAS_USV?.zona_oficial;
    elToggleOficial.classList.toggle("activa", oficial);
    const ficha = ver("resumen-poligono");
    ficha.hidden = !oficial;
    if (oficial) {
      const proporcion = porcentaje == null ? "Sin dato" : nf1.format(porcentaje) + " %";
      ficha.innerHTML = `<div><span>Superficie oficial · INEGI</span><b>${valor(ref)}</b></div>
        <div class="proporcion"><div class="riel"><div style="width:${Math.min(100,porcentaje ?? 0)}%"></div></div></div>
        <div><span>Porcentaje cubierto en ${a}</span><b>${proporcion}</b></div>
        ${coropleta() ? "<small>Esta vista por municipio permite consultar el porcentaje. Para ver el polígono sobre el mapa, elige la capa de cobertura.</small>" : ""}`;
    }
    ver("indicadores").classList.toggle("anual",enAnio());
    ver("indicadores").innerHTML = enAnio()
      ? tarjeta(cobertura,valor(fin),"Cobertura detectada en " + a,"actual")
      : tarjeta("Cobertura en " + b, valor(inicio),"Inicio del periodo") +
        tarjeta("Cobertura en " + a,valor(fin),"Fin del periodo","actual") +
        tarjeta("Cambio neto",cambio,disponible ? (pct || "Sin base porcentual") : "Revisa las fuentes del periodo",
          disponible && neto ? (neto < 0 ? "baja" : "sube") : "");
    const max = Math.max(ganancia,perdida,1);
    const barra = (nombre,cantidad,color) =>
      `<div class="renglon"><span>${nombre}</span><b>${valor(cantidad)}</b></div><div class="riel"><div style="background:var(--c-${color});width:${100*cantidad/max}%"></div></div>`;
    const incendio = par && (esSinDatos(par) || esParcial(par)) ? sinCapaTxt(par) : "";
    explicarIncendios(par,incendio);
    const aviso = t => `<div class="nota-consulta">${esc(t)}</div>`;
    let informe = "";
    if (!enAnio()) {
      informe = disponible
        ? `<h3>Balance del periodo</h3>${barra("Pérdida",perdida,"otra")}${barra("Ganancia",ganancia,"ganancia")}
           <div class="resultado">${neto ? "La cobertura " + (neto < 0 ? "disminuyó " : "aumentó ") + ha(Math.abs(neto)) : "Sin cambio neto"} en ${esc(lugar)}.</div>`
        : aviso(r.distintas ? "Las fuentes son diferentes. No se puede atribuir la diferencia a un cambio en el terreno." : "No hay balance disponible para este periodo y cobertura.");
      if (incendio) informe += aviso("Incendios · Datos incompletos. " + incendio + ". No se puede determinar la pérdida total por fuego.");
      if (par?.preliminar) informe += aviso("Medición preliminar de otra temporada. Interpreta el cambio con cautela.");
    } else informe = "<h3>Lectura del año</h3><p>La cobertura indica cuántas hectáreas tenían vegetación detectable en el año seleccionado. El interruptor Polígono oficial permite comparar esta medición con la superficie de referencia de INEGI.</p>";
    if (ampliada) informe += '<div class="metodo">' + esc("La serie rápida cambia también la medición de copa. " +
      (r.z?.bosque != null ? ha(r.z.arb) + " de copa y " + ha(r.z.otra) + " de otra vegetación en " + a + "." : "Sin medición ampliada para " + a + ".")) + "</div>";

    ver("informe").innerHTML = informe;
    if (st.vista === "cobertura" && par) {
      const titulo = ver("leyenda-titulo");
      titulo.textContent = "Capas · " + (ampliada && hayCambioAmp(par) ? "zona ampliada" : "zona arbolada");
      // La leyenda original describe toda la capa estatal, incluso con un municipio seleccionado.
      if (st.sel) titulo.textContent += " · totales estatales";
      if (incendio) {
        const fuego = ver("leyenda").querySelector('[data-k="2"]')?.parentElement.querySelector(".cifra-ha");
        if (fuego) fuego.textContent = esSinDatos(par) ? "sin dato" : "datos parciales";
      }
    }
    if (st.vista === "bosque" && st.sel) {
      ver("nota-mapa").textContent = "Cobertura detectada en " + lugar + " en " + a + " · " + valor(fin);
    }
    ver("analisis").hidden = !disponible || ampliada;
    ver("exportar-consulta").onclick = () => descargarCSV("cobertura-" + a + ".csv",[
      ["Territorio","Cobertura","Año inicial","Año final","Inicio (ha)","Final (ha)","Cambio (ha)","Pérdida (ha)","Ganancia (ha)","Superficie oficial INEGI (ha)","Porcentaje cubierto (%)","Estado","Limitación de incendios"],
      [lugar,cobertura,enAnio() ? "" : b,a,inicio,fin,neto,perdida,ganancia,oficial ? ref : null,oficial && porcentaje != null ? porcentaje.toFixed(1) : null,estado,incendio]
    ]);
  }