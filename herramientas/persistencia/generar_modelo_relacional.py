"""Modelo relacional interactivo de la base de datos del Sistema de programas (una sola página HTML).

Lee las tablas, columnas y llaves foráneas de ``documentacion/2_diseno/persistencia/persistencia_datos.json`` (lo escribe
``extraer_persistencia.py`` desde los modelos de Django) y dibuja cada tabla con sus columnas dentro del recuadro de su
área (las ocho del diseño de persistencia). Cada llave foránea sale de la fila de su columna y llega a la llave primaria
de la tabla a la que apunta. ELK acomoda las tablas y traza las líneas en ángulo recto (``acomodo_elk.mjs``, con Node).

Uso, desde la raíz del repositorio::

    npm install elkjs@0.9.3 --prefix <carpeta>     # una vez; <carpeta> fuera del repositorio
    python herramientas/persistencia/generar_modelo_relacional.py --elk <carpeta>/node_modules/elkjs

Escribe ``documentacion/2_diseno/persistencia/Modelo_relacional.html``. La página funciona sin internet: no carga
bibliotecas ni tipografías externas.
"""
import argparse
import html
import json
import pathlib
import subprocess
import tempfile
from collections import Counter, defaultdict

RAIZ = pathlib.Path(__file__).resolve().parents[2]
DATOS = RAIZ / "documentacion" / "2_diseno" / "persistencia" / "persistencia_datos.json"
SALIDA = RAIZ / "documentacion" / "2_diseno" / "persistencia" / "Modelo_relacional.html"
ACOMODO = pathlib.Path(__file__).with_name("acomodo_elk.mjs")

# Colores de cada área: [fondo del recuadro, color de la línea y del encabezado de sus tablas].
AREAS = {
    1: ("#EEF2F8", "#3B5B8C"),
    2: ("#E9F4EE", "#1F6B4F"),
    3: ("#F7ECEC", "#8A3D3D"),
    4: ("#FAF2E3", "#8A5A12"),
    5: ("#E7F4F3", "#2B7A77"),
    6: ("#F2EEF8", "#6A4C93"),
    7: ("#EDF5EA", "#3D6B2E"),
    8: ("#F6EEF3", "#8C3B6B"),
    9: ("#EAF4F4", "#1C6B73"),
}
# Relaciones secundarias (se pueden ocultar): quién registró y el acuse que se generó.
SECUNDARIAS = {"nucleo_usuario": "#6E8FD0", "nucleo_acuse": "#B4874A"}
# Las tablas más referidas llevan su propio color; las demás, gris.
COLORES_DESTINO = ["#1F6B4F", "#8E44AD", "#0E8C8C", "#C2185B", "#795548", "#2E6FB5", "#B5651D"]
GRIS = "#59636E"

FILA, ENCABEZADO = 17, 24
ANCHO_CLAVE, ANCHO_NULO = 22, 14
FUENTE = "Arial, Helvetica, sans-serif"


def ancho_texto(texto, tam):
    """Ancho aproximado de un texto en Arial (no hay que medir fuentes: basta con no cortar)."""
    angostas, anchas = set("iljtfr.,:;'|!() []"), set("mwMW@%")
    total = 0.0
    for c in texto:
        if c in angostas:
            total += 0.30
        elif c in anchas:
            total += 0.85
        elif c.isupper():
            total += 0.68
        else:
            total += 0.56
    return total * tam


def nombre_corto(tabla):
    return tabla.split("_", 1)[1] if "_" in tabla else tabla


def cargar():
    datos = json.loads(DATOS.read_text(encoding="utf-8"))
    tablas = {t["tabla"]: t for t in datos["tablas"]}
    # Tablas intermedias de las relaciones muchos a muchos entre tablas propias (las de permisos de Django no).
    intermedias = {}
    for t in datos["tablas"]:
        for m in t["muchos_a_muchos"]:
            if m["tabla"] not in tablas:
                continue
            a, b = t["tabla"], m["tabla"]
            ca, cb = f"{t['modelo'].lower()}_id", f"{m['modelo'].lower()}_id"
            intermedias[m["tabla_intermedia"]] = {
                "app": t["app"], "modelo": m["tabla_intermedia"], "tabla": m["tabla_intermedia"], "area": t["area"],
                "sprint": t.get("sprint"), "doc": f"Relación muchos a muchos «{m['nombre']}» entre {a} y {b}.",
                "intermedia": True, "historial": False, "restricciones": [{"tipo": "único", "campos": [ca, cb]}],
                "columnas": [
                    {"columna": "id", "tipo_bd": "bigint", "pk": True, "nulo": False, "unico": False},
                    {"columna": ca, "tipo_bd": "bigint", "nulo": False, "fk": {"tabla": a}},
                    {"columna": cb, "tipo_bd": "bigint", "nulo": False, "fk": {"tabla": b}},
                ],
            }
    tablas.update(intermedias)
    return datos, tablas


def columnas_unicas(t):
    unicas = {c["columna"] for c in t["columnas"] if c.get("unico") and not c.get("pk")}
    for r in t.get("restricciones") or []:
        if r.get("tipo", "").startswith("ú") and len(r.get("campos", [])) == 1:
            unicas.add(r["campos"][0])
    return unicas


def grafo_elk(tablas, areas):
    relaciones, medidas = [], {}
    hijos = defaultdict(list)
    for nombre, t in tablas.items():
        unicas = columnas_unicas(t)
        filas = []
        for c in t["columnas"]:
            clave = "PK" if c.get("pk") else "FK" if c.get("fk") else "UQ" if c["columna"] in unicas else ""
            filas.append((clave, c["columna"], c.get("tipo_bd") or "", bool(c.get("nulo"))))
        ancho_nombre = max([ancho_texto(f[1], 10) for f in filas] + [ancho_texto(nombre, 12) - ANCHO_CLAVE])
        ancho_tipo = max(ancho_texto(f[2], 9) for f in filas)
        ancho = round(ANCHO_CLAVE + ancho_nombre + 12 + ancho_tipo + 8 + ANCHO_NULO)
        alto = ENCABEZADO + FILA * len(filas) + 2
        medidas[nombre] = {"ancho": ancho, "alto": alto, "filas": filas, "x_tipo": ANCHO_CLAVE + ancho_nombre + 12}
        puertos = [{"id": f"{nombre}.entrada", "x": 0, "y": ENCABEZADO + FILA / 2, "width": 1, "height": 1,
                    "layoutOptions": {"port.side": "WEST"}}]
        for i, c in enumerate(t["columnas"]):
            if not c.get("fk") or c["fk"]["tabla"] not in tablas:
                continue
            destino = c["fk"]["tabla"]
            puerto = f"{nombre}.{c['columna']}"
            puertos.append({"id": puerto, "x": ancho - 1, "y": ENCABEZADO + FILA * i + FILA / 2, "width": 1,
                            "height": 1, "layoutOptions": {"port.side": "EAST"}})
            relaciones.append({"id": f"fk__{nombre}__{c['columna']}", "src": nombre, "dst": destino,
                               "col": c["columna"], "sec": destino in SECUNDARIAS,
                               "uno": bool(c.get("fk", {}).get("uno_a_uno")), "nulo": bool(c.get("nulo")),
                               "origen": puerto, "llegada": f"{destino}.entrada"})
        hijos[t["area"]].append({"id": nombre, "width": ancho, "height": alto, "ports": puertos,
                                 "layoutOptions": {"portConstraints": "FIXED_POS"}})
    grafo = {
        "id": "raiz",
        "layoutOptions": {
            "elk.algorithm": "layered", "elk.direction": "RIGHT", "elk.hierarchyHandling": "INCLUDE_CHILDREN",
            "elk.edgeRouting": "ORTHOGONAL", "elk.layered.spacing.nodeNodeBetweenLayers": "70",
            "elk.spacing.nodeNode": "34", "elk.layered.spacing.edgeNodeBetweenLayers": "18",
            "elk.spacing.edgeEdge": "6", "elk.layered.spacing.edgeEdgeBetweenLayers": "6",
            "elk.layered.nodePlacement.strategy": "NETWORK_SIMPLEX",
            "elk.layered.crossingMinimization.strategy": "LAYER_SWEEP",
            "elk.layered.considerModelOrder.strategy": "NODES_AND_EDGES",
            "elk.spacing.componentComponent": "60","elk.padding": "[top=20,left=20,bottom=20,right=20]",
        },
        "children": [
            {"id": f"area_{a['numero']}", "children": hijos[a["numero"]],
             "layoutOptions": {"elk.padding": "[top=44,left=22,bottom=22,right=22]"}}
            for a in areas if hijos[a["numero"]]
        ],
        # Las secundarias no entran al acomodo (se ocultan por omisión): se trazan aparte, por un tronco junto a su tabla.
        "edges": [{"id": r["id"], "sources": [r["origen"]], "targets": [r["llegada"]]} for r in relaciones
                  if not r["sec"]],
    }
    return grafo, relaciones, medidas


def acomodar(grafo, carpeta_elk):
    with tempfile.TemporaryDirectory() as tmp:
        entrada, salida = pathlib.Path(tmp, "grafo.json"), pathlib.Path(tmp, "acomodo.json")
        entrada.write_text(json.dumps(grafo), encoding="utf-8")
        subprocess.run(["node", str(ACOMODO), str(pathlib.Path(carpeta_elk).resolve()), str(entrada), str(salida)],
                       check=True)
        return json.loads(salida.read_text(encoding="utf-8"))


def camino(puntos, radio=5):
    """Trayecto ortogonal con las esquinas redondeadas."""
    if len(puntos) < 2:
        return ""
    partes = [f"M{puntos[0][0]:.1f},{puntos[0][1]:.1f}"]
    for i in range(1, len(puntos) - 1):
        (x0, y0), (x1, y1), (x2, y2) = puntos[i - 1], puntos[i], puntos[i + 1]
        d1 = max(abs(x1 - x0), abs(y1 - y0))
        d2 = max(abs(x2 - x1), abs(y2 - y1))
        r = min(radio, d1 / 2, d2 / 2)
        if r <= 0.5:
            partes.append(f"L{x1:.1f},{y1:.1f}")
            continue
        ax = x1 - (x1 - x0) / d1 * r if d1 else x1
        ay = y1 - (y1 - y0) / d1 * r if d1 else y1
        bx = x1 + (x2 - x1) / d2 * r if d2 else x1
        by = y1 + (y2 - y1) / d2 * r if d2 else y1
        partes.append(f"L{ax:.1f},{ay:.1f}Q{x1:.1f},{y1:.1f} {bx:.1f},{by:.1f}")
    partes.append(f"L{puntos[-1][0]:.1f},{puntos[-1][1]:.1f}")
    return "".join(partes)


def esc(texto):
    return html.escape(str(texto), quote=True)


def dibujar(acomodo, tablas, areas, relaciones, medidas):
    pos, svg_areas, svg_tablas, svg_lineas = {}, [], [], []
    titulos = {a["numero"]: a for a in areas}
    for area in acomodo["children"]:
        numero = int(area["id"].split("_")[1])
        fondo, color = AREAS[numero]
        ax, ay = area["x"], area["y"]
        pos[area["id"]] = (ax, ay)
        a = titulos[numero]
        svg_areas.append(
            f'<g class="modulo" id="m_{numero}"><rect x="{ax:.1f}" y="{ay:.1f}" width="{area["width"]:.1f}" '
            f'height="{area["height"]:.1f}" rx="10" fill="{fondo}" stroke="{color}" stroke-opacity="0.45" '
            f'stroke-width="1.3"/><text x="{ax + 14:.1f}" y="{ay + 26:.1f}" font-family="{FUENTE}" font-size="16" '
            f'font-weight="bold" fill="{color}">{numero}. {esc(a["titulo"])}</text></g>')
        for nodo in area["children"]:
            x, y = ax + nodo["x"], ay + nodo["y"]
            pos[nodo["id"]] = (x, y)
            svg_tablas.append(tabla_svg(nodo["id"], x, y, medidas[nodo["id"]], color, fondo, tablas[nodo["id"]]))
    # Color por tabla de destino: las más referidas (sin las secundarias) llevan su propio color.
    cuenta = Counter(r["dst"] for r in relaciones if not r["sec"])
    colores = {t: COLORES_DESTINO[i] for i, (t, n) in enumerate(cuenta.most_common(len(COLORES_DESTINO))) if n >= 3}
    colores.update(SECUNDARIAS)
    rutas = {}
    for e in acomodo.get("edges", []):
        dx, dy = pos.get(e.get("container"), (0, 0)) if e.get("container") not in (None, "raiz") else (0, 0)
        puntos = []
        for s in e.get("sections", []):
            seccion = [s["startPoint"], *s.get("bendPoints", []), s["endPoint"]]
            for p in seccion:
                q = (p["x"] + dx, p["y"] + dy)
                if not puntos or q != puntos[-1]:
                    puntos.append(q)
        rutas[e["id"]] = puntos
    cajas = {n: (x, y, medidas[n]["ancho"], medidas[n]["alto"]) for n, (x, y) in pos.items() if n in medidas}
    for r in relaciones:
        if r["sec"]:
            rutas[r["id"]] = ruta_secundaria(r, cajas, medidas)
    for r in relaciones:
        puntos = rutas[r["id"]]
        d = camino(puntos)
        color = colores.get(r["dst"], GRIS)
        clases = f"edge fk{' sec' if r['sec'] else ''} src_{r['src']} dst_{r['dst']}"
        rayas = ' stroke-dasharray="6,3"' if r["sec"] else ""
        titulo = f"{r['src']} ({r['col']})  →  {r['dst']} (id)"
        x1, y1 = puntos[-1]
        lado = 1 if puntos[-2][0] < x1 else -1
        punta = (f'<path class="punta" d="M{x1 - 7 * lado:.1f},{y1 - 3.5:.1f}L{x1:.1f},{y1:.1f}L{x1 - 7 * lado:.1f},'
                 f'{y1 + 3.5:.1f}" fill="none" stroke="{color}" stroke-width="1.2"/>')
        svg_lineas.append(
            f'<g id="{esc(r["id"])}" class="{clases}"><title>{esc(titulo)}</title>'
            f'<path class="halo" d="{d}" fill="none" stroke="white" stroke-width="4.4" stroke-linejoin="round"/>'
            f'<path class="ln" d="{d}" fill="none" stroke="{color}" stroke-width="1.1"{rayas} stroke-linejoin="round"/>'
            f'{punta}<path class="hit" d="{d}" fill="none" stroke="transparent" stroke-width="9"/></g>')
    leyenda = [(t, c) for t, c in colores.items() if t not in SECUNDARIAS]
    return svg_areas, svg_tablas, svg_lineas, acomodo["width"], acomodo["height"], leyenda, colores


def ruta_secundaria(r, cajas, medidas):
    """Autoría y acuses: sale de la fila de la columna, corre hasta un tronco junto a la tabla de destino (del lado por
    el que llega) y entra a la altura de su llave primaria."""
    sx, sy, sw, _ = cajas[r["src"]]
    fila = [f[1] for f in medidas[r["src"]]["filas"]].index(r["col"])
    y0 = sy + ENCABEZADO + FILA * fila + FILA / 2
    tx, ty, tw, _ = cajas[r["dst"]]
    y1 = ty + ENCABEZADO + FILA / 2
    if sx + sw <= tx:  # el origen queda a la izquierda: entra por el oeste
        x0, tronco, x1 = sx + sw, tx - 22, tx
    elif sx >= tx + tw:  # a la derecha: entra por el este y sale por el oeste del origen
        x0, tronco, x1 = sx, tx + tw + 22, tx + tw
    else:  # encimadas en x: sale por el este y entra por el este
        x0, tronco, x1 = sx + sw, max(sx + sw, tx + tw) + 22, tx + tw
    return [(x0, y0), (tronco, y0), (tronco, y1), (x1, y1)]


def tabla_svg(nombre, x, y, m, color, fondo, t):
    ancho, alto = m["ancho"], m["alto"]
    partes = [f'<g id="t_{esc(nombre)}" class="node tabla" data-tabla="{esc(nombre)}"><title>{esc(nombre)}</title>',
              f'<rect class="caja" x="{x:.1f}" y="{y:.1f}" width="{ancho}" height="{alto}" rx="3" fill="white" '
              f'stroke="{color}" stroke-width="1.2"/>',
              f'<path d="M{x:.1f},{y + ENCABEZADO:.1f}V{y + 3:.1f}Q{x:.1f},{y:.1f} {x + 3:.1f},{y:.1f}H{x + ancho - 3:.1f}'
              f'Q{x + ancho:.1f},{y:.1f} {x + ancho:.1f},{y + 3:.1f}V{y + ENCABEZADO:.1f}Z" fill="{color}"/>',
              f'<text x="{x + ancho / 2:.1f}" y="{y + 16.5:.1f}" text-anchor="middle" font-family="{FUENTE}" '
              f'font-weight="bold" font-size="12" fill="white">{esc(nombre)}</text>']
    for i, (clave, col, tipo, nulo) in enumerate(m["filas"]):
        fy = y + ENCABEZADO + FILA * i
        if i % 2 == 0:
            partes.append(f'<rect x="{x + 1:.1f}" y="{fy:.1f}" width="{ancho - 2}" height="{FILA}" fill="{fondo}"/>')
        if clave:
            tinta = "#9a6b00" if clave == "PK" else "#1F6B4F" if clave == "FK" else "#6b6b6b"
            partes.append(f'<text x="{x + 4:.1f}" y="{fy + 12:.1f}" font-family="{FUENTE}" font-weight="bold" '
                          f'font-size="8" fill="{tinta}">{clave}</text>')
        peso = ' font-weight="bold"' if clave == "PK" else ""
        partes.append(f'<text x="{x + ANCHO_CLAVE:.1f}" y="{fy + 12.5:.1f}" font-family="{FUENTE}"{peso} '
                      f'font-size="10" fill="#1E2A26">{esc(col)}</text>')
        partes.append(f'<text x="{x + m["x_tipo"]:.1f}" y="{fy + 12.2:.1f}" font-family="{FUENTE}" font-size="9" '
                      f'fill="#6b6b6b">{esc(tipo)}</text>')
        if nulo:
            partes.append(f'<text x="{x + ancho - ANCHO_NULO + 3:.1f}" y="{fy + 12.2:.1f}" font-family="{FUENTE}" '
                          f'font-size="9" fill="#9AA5A0">∅</text>')
    partes.append("</g>")
    return "".join(partes)


def pagina(datos, tablas, relaciones, svg, ancho, alto, leyenda, colores):
    svg_areas, svg_tablas, svg_lineas = svg
    n_tablas = len(tablas)
    n_cols = sum(len(t["columnas"]) for t in tablas.values())
    n_inter = sum(1 for t in tablas.values() if t.get("intermedia"))
    n_hist = sum(1 for t in tablas.values() if t.get("historial"))
    areas = {a["numero"]: a["titulo"] for a in datos["areas"]}
    info = {
        nombre: {"area": t["area"], "areaNombre": areas[t["area"]], "doc": t.get("doc") or "",
                 "modelo": t.get("modelo"), "sprint": t.get("sprint"), "columnas": len(t["columnas"]),
                 "historial": bool(t.get("historial")), "intermedia": bool(t.get("intermedia"))}
        for nombre, t in tablas.items()
    }
    fks = [{"id": r["id"], "src": r["src"], "dst": r["dst"], "col": r["col"], "sec": r["sec"], "nulo": r["nulo"],
            "uno": r["uno"]} for r in relaciones]
    margen = 30
    vista = f"{-margen} {-margen} {ancho + 2 * margen:.1f} {alto + 2 * margen:.1f}"
    chips = "".join(
        f'<button type="button" class="chip-area" data-area="{n}" style="--c:{AREAS[n][1]};--f:{AREAS[n][0]}">'
        f'<span class="punto"></span>{n}. {esc(t)}</button>' for n, t in areas.items())
    ley = "".join(f'<span class="ley"><i style="background:{c}"></i>{esc(nombre_corto(t))}</span>' for t, c in leyenda)
    ley += (f'<span class="ley"><i style="background:{GRIS}"></i>otras</span>'
            f'<span class="ley sec"><i class="raya" style="--c:{SECUNDARIAS["nucleo_usuario"]}"></i>usuario (quién registró)</span>'
            f'<span class="ley sec"><i class="raya" style="--c:{SECUNDARIAS["nucleo_acuse"]}"></i>acuse generado</span>')
    plantilla = (pathlib.Path(__file__).with_name("plantilla_modelo_relacional.html")).read_text(encoding="utf-8")
    return (plantilla
            .replace("{{RESUMEN}}", f"{n_tablas} tablas · {n_cols} columnas · {len(relaciones)} llaves foráneas · "
                                    f"PostgreSQL + PostGIS")
            .replace("{{NOTA}}", f"Incluye {n_inter} tablas intermedias de relaciones muchos a muchos. No se dibujan "
                                 f"las {n_hist} tablas de historial (misma estructura que su tabla, con fecha, usuario "
                                 f"y tipo de cambio) ni las propias de Django (sesiones, permisos y grupos).")
            .replace("{{VISTA}}", vista)
            .replace("{{AREAS}}", "\n".join(svg_areas))
            .replace("{{LINEAS}}", "\n".join(svg_lineas))
            .replace("{{TABLAS}}", "\n".join(svg_tablas))
            .replace("{{CHIPS}}", chips)
            .replace("{{LEYENDA}}", ley)
            .replace("{{FKS}}", json.dumps(fks, ensure_ascii=False))
            .replace("{{INFO}}", json.dumps(info, ensure_ascii=False)))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--elk", required=True, help="Carpeta del paquete elkjs (node_modules/elkjs).")
    p.add_argument("--salida", default=str(SALIDA))
    args = p.parse_args()
    datos, tablas = cargar()
    grafo, relaciones, medidas = grafo_elk(tablas, datos["areas"])
    acomodo = acomodar(grafo, args.elk)
    *svg, ancho, alto, leyenda, colores = dibujar(acomodo, tablas, datos["areas"], relaciones, medidas)
    pathlib.Path(args.salida).write_text(pagina(datos, tablas, relaciones, svg, ancho, alto, leyenda, colores),
                                         encoding="utf-8")
    print(f"{args.salida}: {len(tablas)} tablas, {len(relaciones)} llaves foráneas, {ancho:.0f}×{alto:.0f}")


if __name__ == "__main__":
    main()
