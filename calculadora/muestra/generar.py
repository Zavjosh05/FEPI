"""Arma una muestra local con el mapa publicado y sus cuadrículas ampliadas."""
from base64 import b64encode
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DOCS = AQUI.parents[1] / "docs"


def generar(salida):
    html = (DOCS / "mapa_edomex.html").read_text(encoding="utf8")
    inicio, datos = html.split('<script type="application/json" id="datos">')
    datos, final = datos.split("</script>", 1)
    paquete = json.loads(datos)
    archivos = paquete["archivos"]
    raiz = DOCS / "calculadora" / "datos"
    for png in sorted((raiz / "cuadriculas_ampliada").glob("*.png")):
        clave = png.relative_to(raiz).as_posix()
        archivos[clave] = "data:image/png;base64," + b64encode(png.read_bytes()).decode("ascii")
        if clave not in archivos["indice.json"]["archivos"]:
            archivos["indice.json"]["archivos"].append(clave)

    # La página normal usa la serie de noviembre-diciembre para estos tres pares.
    for par in archivos["indice.json"]["comparaciones"]:
        if par["metodo"] == "oficial":
            archivo = "cambio_copa_" + par["clave"] + ".png"
            png = AQUI / "copa" / ("cambio_" + par["clave"] + ".png")
            clave = "cuadriculas/" + archivo
            archivos[clave] = "data:image/png;base64," + b64encode(png.read_bytes()).decode("ascii")
            archivos["indice.json"]["archivos"].append(clave)

    def insertar(texto, original, nuevo):
        if texto.count(original) != 1:
            raise ValueError(f"Revisar la integración con el mapa publicado en {original!r}")
        return texto.replace(original, nuevo, 1)

    def leer(nombre):
        return (AQUI / nombre).read_text(encoding="utf8")

    inicio = insertar(inicio, "</head>", "<style>\n" + leer("vista.css") + "\n</style></head>")
    inicio = insertar(inicio, '<section class="cifras" id="cifras"', leer("vista.html") + '\n<section class="cifras" id="cifras"')
    inicio = insertar(inicio, "Incendios y uso</button>", 'Incendios</button>\n'
                      '<button type="button" role="tab" id="tab-uso" data-pestana="uso" '
                      'aria-controls="panel-uso" aria-selected="false" tabindex="-1">Uso del suelo</button>')
    inicio = insertar(inicio, '<section class="tarjeta evolucion destino"', '</section>\n'
                      '<section class="panel" id="panel-uso" role="tabpanel" aria-labelledby="tab-uso" hidden>\n'
                      '<section class="tarjeta evolucion destino"')
    final = insertar(final, '"municipios", "incendios", "especies"', '"municipios", "incendios", "uso", "especies"')
    final = insertar(final, 'nombre === "incendios" && (document', 'nombre === "uso" && (document')
    final = insertar(final, 'st.pestana !== "incendios"', 'st.pestana !== "uso"')
    final = insertar(final, 'irA("incendios", historico)', 'irA("uso", historico)')
    # Un único cambio de estado vuelve a dibujar la cobertura y sus consumidores.
    final = insertar(final, "st.verPoligonoOficial = elVerPoligonoOficial.checked;\n      pintarRaster();",
                     "actualizar(e => { e.verPoligonoOficial = elVerPoligonoOficial.checked; });")
    final = insertar(final, "e.sel || e.incluirOtra", "e.sel || e.incluirOtra || e.verPoligonoOficial")
    final = insertar(final, "const nombre = oficial && archivosSet.has", "const nombre = !soloCopaINEGI() && oficial && archivosSet.has")
    final = final.replace('`cambio_${p.id}.png`', "cuadriculaCambio(p)")
    final = insertar(final, '\n      return { clave: `cambio_${P().id}.png`, src: urlCuadricula(`cambio_${P().id}.png`)',
                     "\n      return { clave: cuadriculaCambio(P()), src: urlCuadricula(cuadriculaCambio(P()))")
    final = insertar(final, '    const falta = faltaNdvi();\n    if (btnCsvMun)', '    const falta = faltaTabla();\n    if (btnCsvMun)')
    final = insertar(final, '      if (faltaNdvi() || !tablaActualLista.length) return;',
                     '      if (ajustada()) return exportarTablaBase(tablaActualLista);\n      if (faltaNdvi() || !tablaActualLista.length) return;')
    final = insertar(final, '    enc.innerHTML = COLS[st.modo].map(col =>', '    enc.innerHTML = columnasActivas().map(col =>')
    final = insertar(final, '    const txt = [notaAmp, notaBase]', '    const txt = [notaAmp, ajustada() ? "" : notaBase]')
    final = insertar(final, '(tablaAmp ? " · con arbustos y otra vegetación" : "")', '(ajustada() ? " · Estimación base 2021 · " + concepto() : tablaAmp ? " · con arbustos y otra vegetación" : "")')
    final = insertar(final, 'let lista, tablaAmp = false;\n    if (enAnio())',
                     'let lista, tablaAmp = false;\n    if (ajustada()) lista = tablaAjustada();\n    else if (enAnio())')
    final = insertar(final, 'const notaAmp = tablaAmp', 'const notaAmp = ajustada() ? "Estimación a partir de la superficie de 2021 y las variaciones anuales. Los incendios se consultan aparte." : tablaAmp')
    final = insertar(final, 'function haCapa(k, nombre) {', 'function haCapa(k, nombre) {\n    if (ajustada()) return superficieCopa(k, nombre);')
    final = insertar(final, 'globo.innerHTML = `<b>${esc(u.nombre)}</b>` + cuerpo;',
                     'if (ajustada() && ["bosque","cobertura","neto","tendencia"].includes(st.vista)) cuerpo = detalleCopa(u.nombre);\n    globo.innerHTML = `<b>${esc(u.nombre)}</b>` + cuerpo;')
    final = insertar(final, 'unidades.attr("class", u => "u " + (st.vista === "tendencia"',
                     'unidades.attr("class", u => "u " + (st.vista === "neto" && ajustada() ? claseCopa(u.nombre) : st.vista === "tendencia"')
    final = insertar(final, 'incTxt(x.v.inc, P())', 'ajustada() ? "—" : incTxt(x.v.inc, P())')
    final = insertar(final, 'const el = document.getElementById("detalle");\n    if (esHistorico())',
                     'const el = document.getElementById("detalle");\n    if (ajustada() && ["cobertura","bosque","neto","tendencia"].includes(st.vista)) { pintarDetalleCopa(el); return; }\n    if (esHistorico())')
    final = insertar(final, 'cuenta(n => amp ? zaClaseMun(n) : clase(fila(n)))',
                     'cuenta(n => ajustada() ? claseCopa(n) : amp ? zaClaseMun(n) : clase(fila(n)))')
    final = insertar(final, 'const claseTend = nombre => {', 'const claseTend = nombre => {\n    if (ajustada()) return tendenciaBase(nombre).clase;')
    final = insertar(final, '    const titulo = anual ? "Impact Observatory · Sentinel-2" : fuente === "mapa" ?',
                     '    const titulo = fuente === "mapa" && ajustada() ? "Estimación base 2021, " + concepto() : anual ? "Impact Observatory · Sentinel-2" : fuente === "mapa" ?')
    final = insertar(final, '    } else if (fuente === "mapa") {', """
    } else if (fuente === "mapa" && ajustada()) {
      const m = medicionActual(muni || null);
      html += m.neto == null ? sinDatos(m.distintas ? avisoSensor : "Sin estimación")
        : balance("Cobertura",[[titulo,[m.inicio,m.fin,m.ganancia,m.perdida]]]);
    } else if (fuente === "mapa") {""")
    # En el mismo ámbito del mapa para conservar su estado, las capas y los eventos de selección.
    final = insertar(final, "  leerEstadoURL();", "  leerEstadoURL();\n" + leer("vista.js") + "\n" + leer("base2021.js"))
    final = insertar(final, "    sincronizarHistorico();", "    pintarMuestra();\n    sincronizarHistorico();")
    final = insertar(final, "    st.pestana = nombre;", "    st.pestana = nombre;\n    ubicarMapa(nombre);")
    datos = json.dumps(paquete, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    salida.write_text(inicio + '<script type="application/json" id="datos">' + datos + "</script>" + final,
                       encoding="utf8", newline="\n")


if __name__ == "__main__":
    generar(AQUI / "Calculadora.html")
