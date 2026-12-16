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
    # En el mismo ámbito del mapa para conservar su estado, las capas y los eventos de selección.
    final = insertar(final, "  leerEstadoURL();", "  leerEstadoURL();\n" + leer("vista.js"))
    final = insertar(final, "    sincronizarHistorico();", "    pintarMuestra();\n    sincronizarHistorico();")
    final = insertar(final, "    st.pestana = nombre;", "    st.pestana = nombre;\n    ubicarMapa(nombre);")
    datos = json.dumps(paquete, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    salida.write_text(inicio + '<script type="application/json" id="datos">' + datos + "</script>" + final,
                       encoding="utf8", newline="\n")


if __name__ == "__main__":
    generar(AQUI / "Calculadora.html")
