  // C-44. Las diferencias anuales se telescopan: B + suma de cambios = B + C(año) − C(2021).
  // Trabajamos en centésimas para que las cifras estatales cuadren con los 125 municipios.
  const ANCLA = 2021, BASE_HA = 1073834;
  const centesimas = x => Math.round(x * 100);
  const ajustada = () => st.verPoligonoOficial;
  const concepto = () => usaAmpliada() ? "árboles y otra vegetación" : "copa de árboles";
  const avisoSensor = "Fuentes distintas. La diferencia puede deberse al cambio de sensor.";
  const seriePorZona = new Map();
  const mismoTramo = (a,b) => ZA.tramos.some(([desde,hasta]) => desde <= Math.min(a,b) && Math.max(a,b) <= hasta);
  let distribucion;
  function baseLocal(nombre) {
    if (!nombre) return BASE_HA;
    if (!distribucion) {
      const zonas = Object.entries(ZAMUN.municipios).map(([n,v]) => [n,centesimas(v.zona)]);
      // Los restos mayores de la distribución proporcional reciben las seis centésimas de redondeo.
      const total = zonas.reduce((s,[,v]) => s + v,0);
      const reparto = zonas.map(([n,v]) => {
        const exacto = v * centesimas(BASE_HA) / total;
        return {n,c: Math.floor(exacto), resto: exacto % 1};
      }).sort((a,b) => b.resto - a.resto || a.n.localeCompare(b.n,"es"));
      const extra = centesimas(BASE_HA) - reparto.reduce((s,d) => s+d.c,0);
      distribucion = new Map(reparto.map(({n,c},i) => [n,(c + (i < extra ? 1 : 0))/100]));
    }
    return distribucion.get(nombre);
  }

  function serieAjustada(nombre) {
    const campo = usaAmpliada() ? "bosque" : "arb";
    const clave = campo + "/" + (nombre || "");
    if (!seriePorZona.has(clave)) {
      const base = baseLocal(nombre);
      const datos = nombre ? ZAMUN.municipios[nombre] : ZA.estado;
      const referencia = datos?.[campo][ZA.anios.indexOf(ANCLA)];
      let anterior = null;
      const filas = ZA.anios.map((anio,i) => {
        const observada = datos?.[campo][i];
        const estimada = [observada,referencia,base].every(Number.isFinite)
          ? (centesimas(base) + centesimas(observada) - centesimas(referencia))/100 : null;
        const corte = i > 0 && !mismoTramo(anio, ZA.anios[i-1]);
        const cambio = corte || anterior == null || estimada == null ? null : (centesimas(estimada)-centesimas(anterior))/100;
        anterior = estimada;
        return {anio,base,observada,estimada,cambio,corte, comparable:mismoTramo(anio,ANCLA)};
      });
      seriePorZona.set(clave,filas);
    }
    return seriePorZona.get(clave);
  }

  function ajustarPeriodo(m,nombre) {
    const serie = serieAjustada(nombre);
    const inicio = serie.find(d => d.anio === m.b);
    const fin = serie.find(d => d.anio === m.a);
    m.zona = baseLocal(nombre);
    m.fin = fin?.estimada;
    m.observada = fin?.observada;
    m.referencia = fin && !fin.comparable;
    if (!enAnio()) {
      m.inicio = inicio?.estimada;
      m.distintas = !!(inicio && fin && !mismoTramo(m.b,m.a));
      m.referencia ||= inicio && !inicio.comparable;
      m.neto = !m.distintas && m.inicio != null && m.fin != null
        ? (centesimas(m.fin)-centesimas(m.inicio))/100 : null;
      if (m.neto == null) m.perdida = m.ganancia = null;
    }
    return m;
  }

  const evolucionBase = document.createElement("section");
  evolucionBase.id = "serie-base";
  evolucionBase.className = "desplegable";
  const originales = document.createElement("details");
  originales.className = "desplegable";
  originales.innerHTML = "<summary>Ver mediciones satelitales y otras fuentes sin ajuste</summary>";
  const evPanel = ver("panel-evolucion");
  const fuentes = [...evPanel.children];
  evPanel.prepend(evolucionBase);
  const explicacion = document.createElement("div");
  explicacion.className = "nota-base";
  ver("panel-fuentes").prepend(explicacion);
  const avisoMapa = document.createElement("div");
  avisoMapa.className = "nota-base";
  mapaVivo.append(avisoMapa);
  const otros = ["incendios","uso","especies"].map(id => {
    const nota = document.createElement("div");
    nota.className = "nota-base";
    ver("panel-"+id).prepend(nota);
    return nota;
  });

  function graficaAjustada(nombre,compacta=false) {
    const serie = serieAjustada(nombre);
    const base = baseLocal(nombre);
    const maximo = Math.max(1,...serie.map(d => d.estimada ?? 0));
    const tope = d3.scaleLinear().domain([0,maximo*1.08]).nice(5).domain()[1];
    const izq = compacta ? 6 : 86, paso = 50, suelo = 203;
    const ancho = izq + serie.length*paso + 8;
    const y = valor => suelo - valor/tope*186;
    const marcas = compacta ? "" : d3.ticks(0,tope,5).map(n =>
      `<path d="M${izq} ${y(n)}H${ancho-8}" stroke="var(--line)"/>
       <text x="${izq-10}" y="${y(n)+5}" text-anchor="end" fill="var(--ink-2)" font-size="13">${n0(n)}</text>`).join("");
    const barras = serie.map((d,i) => {
      const x = izq + paso*i + paso/2;
      const activo = d.anio === (enAnio() ? st.anio : st.hasta);
      const color = d.anio===ANCLA ? "#bd741b" : "var(--accent)";
      const valor = d.estimada == null ? "Sin dato" : ha(d.estimada);
      return `<g data-periodo="${d.anio}">
        <title>${d.anio} · ${valor}${d.anio===ANCLA ? " · Base" : ""}</title>
        ${d.estimada==null ? "" : `<rect x="${x-17}" y="${y(d.estimada)}" width="34" height="${suelo-y(d.estimada)}" rx="4" fill="${color}" opacity="${activo || d.anio===ANCLA ? 1 : d.comparable ? .76 : .46}"/>`}
        ${compacta && i%3 ? "" : `<text x="${x}" y="225" text-anchor="middle" fill="var(--ink)" font-size="${compacta?27:14}" font-weight="${activo || d.anio===ANCLA ? 600 : 400}">${d.anio}</text>`}</g>`;
    }).join("");
    return `<svg class="grafica-base" role="img" aria-label="Superficie ajustada en hectáreas, una barra por año. Base 2021 en ámbar." viewBox="0 0 ${ancho} 237">
      ${marcas}${barras}
      <path d="M${izq} ${y(base)}H${ancho-8}" stroke="var(--ink)" stroke-width="1.3" stroke-dasharray="5 5" pointer-events="none"/></svg>`;
  }

  function pintarSerieBase(m,lugar) {
    const activa = ajustada();
    evolucionBase.hidden = avisoMapa.hidden = explicacion.hidden = !activa;
    otros.forEach(n => n.hidden = !activa);
    if (!activa) {
      if (originales.isConnected) originales.replaceWith(...fuentes);
      return;
    }
    if (!originales.isConnected) { originales.append(...fuentes); evPanel.append(originales); }
    const base = m.zona;
    const texto = `Estimación de ${lugar} · Base 2021 de ${ha(base)} más la variación de ${concepto()}.`;
    explicacion.textContent = texto + " La superficie inicial se reparte según el área de cada municipio. Para años anteriores se resta la variación acumulada hasta 2021. El índice puede superar el 100 % porque compara con el año base. La estimación no delimita una nueva superficie física.";
    const resumen = `${lugar} · ${m.a} · ${m.fin == null ? "Sin estimación" : ha(m.fin) + " estimadas"}. `;
    avisoMapa.textContent = resumen + "El mapa localiza observaciones satelitales. El ajuste de 2021 es estadístico.";
    otros.forEach(n => n.textContent = resumen +
      "Los incendios, usos del suelo e inventarios conservan sus mediciones de origen.");
    const serie = serieAjustada(st.sel);
    const filas = serie.map(d => `<tr class="${d.anio === ANCLA ? "ancla" : ""}" data-anio="${d.anio}">
      <th scope="row">${d.anio}${d.anio === ANCLA ? " · Base" : !d.comparable ? " *" : ""}</th>
      <td>${d.estimada == null ? "—" : n0(d.estimada)}</td><td>${d.corte ? "Cambio de sensor" : d.cambio == null ? "—" : signo(d.cambio)}</td>
      <td>${d.estimada != null && base ? nf1.format(100*d.estimada/base) + " %" : "—"}</td><td>${d.observada == null ? "—" : n0(d.observada)}</td></tr>`).reverse().join("");
    evolucionBase.innerHTML = `<div class="consulta"><h2>Evolución ajustada · ${esc(lugar)}</h2>
      <button type="button" class="accion" id="csv-serie-base">Descargar CSV</button></div>
      <p>${esc(texto)} La barra ámbar y la línea punteada marcan la base de 2021.</p>
      <div class="serie-scroll">${graficaAjustada(st.sel)}</div>
      <p>* Las estimaciones anteriores a 2017 son orientativas. En 2013 y 2017 cambió el sensor y se omite la variación anual.</p>
      <div class="desliza"><table class="municipios"><thead><tr><th>Año</th><th>Estimación (ha)</th><th>Cambio anual (ha)</th><th>Respecto a 2021</th><th>Medición satelital (ha)</th></tr></thead><tbody>${filas}</tbody></table></div>`;
    ver("csv-serie-base").onclick = () => descargarCSV("evolucion-base-2021.csv",[
      ["Territorio","Serie","Año","Base 2021 (ha)","Estimación (ha)","Cambio anual (ha)","Respecto a 2021 (%)","Medición satelital (ha)","Nota"],
      ...serie.map(d => [lugar,concepto(),d.anio,base,d.estimada,d.cambio,d.estimada != null && base ? (100*d.estimada/base).toFixed(3) : null,
        d.observada,[d.comparable ? "" : "Fuente distinta a 2021",d.corte ? "Cambio de sensor" : ""].filter(Boolean).join(" · ")])
    ]);
  }
  function columnasActivas() {
    if (!ajustada()) return COLS[st.modo];
    const etiquetas = {base:"Inicio estimado", otras:"Pérdida total", actual:"Final estimado", bosque:"Estimación",
      zona:"Base 2021 (ha)", pzona:"Respecto a 2021"};
    return COLS[st.modo].map(col => ({...col,t:etiquetas[col.c] || col.t}));
  }
  function faltaTabla() {
    if (ajustada()) {
      const m = medicionActual(null);
      if (m.distintas) return avisoSensor;
      if (m.fin == null || (!enAnio() && m.neto == null)) return "Periodo fuera de la serie ajustada.";
    }
    return faltaNdvi();
  }
  function exportarTablaBase(filas) {
    if (!filas.length) return;
    descargarCSV("municipios-base-2021.csv",[
      ["Municipio","Serie","Base 2021 (ha)","Año inicial","Año final","Inicio (ha)","Final (ha)","Pérdida total (ha)","Ganancia (ha)","Cambio (ha)","Cambio (%)","Respecto a 2021 (%)","Nota"],
      ...filas.map(({nombre}) => {
        const m = medicionActual(nombre);
        return [nombre,concepto(),m.zona,enAnio() ? "" : m.b,m.a,m.inicio,m.fin,m.perdida,m.ganancia,m.neto,
          m.inicio > 0 ? (100*m.neto/m.inicio).toFixed(3) : null, m.zona ? (100*m.fin/m.zona).toFixed(3) : null,
          m.referencia ? "Fuente distinta a 2021" : ""];
      })
    ]);
  }
  // La muestra abre con la estimación de toda la vegetación. Ambas vistas directas siguen disponibles.
  st.verPoligonoOficial = true;
  st.incluirOtra = true;

  function tendenciaBase(nombre) {
    // Pendiente común con una media por sensor para excluir saltos instrumentales.
    const serie = serieAjustada(nombre);
    let xy=0, xx=0;
    for (const [a,b] of ZA.tramos) {
      const tramo = serie.filter(d => d.anio >= a && d.anio <= b && d.estimada != null);
      const x = d3.mean(tramo,d => d.anio), y = d3.mean(tramo,d => d.estimada);
      for (const d of tramo) {
        xy += (d.anio-x)*(d.estimada-y);
        xx += (d.anio-x)**2;
      }
    }
    const inicial = serie[0].estimada;
    const tasa = xx && inicial >= TEND_MIN ? 100 * xy / xx / inicial : null;
    return {tasa, clase:tasa == null ? "poco" : claseCortes(tasa,CORTES_TEND)};
  }
