"""Comparaciones independientes del NDVI local. Solo se publican agregados."""
from collections import Counter
from itertools import combinations
from io import BytesIO
from unicodedata import normalize
from urllib.request import urlopen

import numpy as np
import rasterio
from openpyxl import load_workbook
from PIL import Image
from rasterio import MemoryFile
from rasterio.features import rasterize
from rasterio.transform import from_origin


S3 = "https://io-10m-annual-lulc.s3.us-west-2.amazonaws.com/14Q_{}.tif"
SNIF = "https://idefor.cnf.gob.mx/documents/{}/download"
ANIOS = range(2017, 2025)
CLASES = {1: "Agua", 2: "Árboles", 4: "Vegetación inundada", 5: "Cultivos",
          7: "Zona construida", 8: "Suelo desnudo", 9: "Nieve y hielo", 11: "Pastizal y matorral"}
# Años de menor confianza (revisión del 14-dic-2026, observaciones 31 a 33): se publican marcados
BAJA_CONFIANZA = {
    2017: ("Primer año del producto, con menos imágenes Sentinel-2: el segundo satélite empezó a operar "
           "a mediados de 2017. De 2017 a 2018 cambia de clase más territorio que en cualquier otro par de "
           "años consecutivos, sobre todo árboles que pasan a pastizal y matorral."),
}


def cobertura(anio, malla, alto, ancho):
    """Un píxel original de 10 m en el centro de cada celda, sin mezclar clases. Lee por HTTP solo
    las ventanas de la malla (unos 15 MB por año en lugar de los ~190 MB de la tesela completa)."""
    entorno = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_TIMEOUT": "120",
               "GDAL_HTTP_MAX_RETRY": "4", "GDAL_HTTP_RETRY_DELAY": "5"}
    with rasterio.Env(**entorno):
        with rasterio.open("/vsicurl/" + S3.format(anio)) as src:
            if src.crs != malla["crs"] or src.res != (10, 10) or malla["tam"] % 10:
                raise ValueError("La cuadrícula no es compatible con la tesela 14Q")
            paso = int(malla["tam"] // 10)
            x = np.floor((malla["izq"] + (np.arange(ancho) + .5) * malla["tam"] - src.bounds.left) / 10).astype(int)
            y = np.floor((src.bounds.top - malla["arriba"] + (np.arange(alto) + .5) * malla["tam"]) / 10).astype(int)
            if x[0] < 0 or y[0] < 0 or x[-1] >= src.width or y[-1] >= src.height:
                raise ValueError("La tesela 14Q no cubre la malla")
            # Leer en franjas a resolución nativa para evitar los niveles reducidos del TIFF.
            return np.concatenate([
                src.read(1, window=((b[0], b[-1] + 1), (x[0], x[-1] + 1)))[::paso, ::paso]
                for b in np.array_split(y, 10)])


def municipios(topo, malla, forma):
    """Reconstruye los arcos cuantizados del mismo TopoJSON que pinta el mapa."""
    t = topo["transform"]
    arcos = [np.cumsum(a, axis=0) * t["scale"] + t["translate"] for a in topo["arcs"]]

    def anillo(ids):
        return np.concatenate([arcos[i] if i >= 0 else arcos[~i][::-1] for i in ids]).tolist()

    nombres, formas = [], []
    for g in topo["objects"]["municipios"]["geometries"]:
        nombres.append(g["properties"]["nombre"])
        poligonos = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        for pol in poligonos:
            formas.append(({"type": "Polygon", "coordinates": [anillo(r) for r in pol]}, len(nombres)))
    transform = from_origin(malla["izq"], malla["arriba"], malla["tam"], malla["tam"])
    return nombres, rasterize(formas, out_shape=forma, transform=transform, dtype="uint16")


def filas_snif(documento):
    with urlopen(SNIF.format(documento), timeout=120) as r:
        libro = load_workbook(BytesIO(r.read()), read_only=True, data_only=True)
    try:
        yield from libro.worksheets[0].iter_rows(max_col=14, values_only=True)
    finally:
        libro.close()


def incendios(nombres):
    """Contrasta el conteo por clave con el total estatal antes de publicar ceros."""
    def normal(s):
        return normalize("NFD", s).encode("ascii", "ignore").decode().lower().strip()

    ids = {normal(n): i for i, n in enumerate(nombres)}
    totales = {a: int(n) for a, entidad, n, *_ in filas_snif(1060)
               if entidad == "México" and isinstance(a, int) and n is not None}
    eventos = {}
    for fila in filas_snif(3249):
        if str(fila[13]) != "15":
            continue
        llave = fila[0], fila[1]
        municipio = ids[normal(fila[12])]
        if not fila[1] or eventos.setdefault(llave, municipio) != municipio:
            raise ValueError(f"Clave de incendio ausente o inconsistente en {fila[0]}")
    por_anio = {}
    for (anio, _), municipio in eventos.items():
        por_anio.setdefault(anio, Counter())[municipio] += 1
    if not por_anio or any(sum(c.values()) != totales.get(a) for a, c in por_anio.items()):
        raise ValueError("Los recuentos municipales no coinciden con el concentrado de CONAFOR")
    return {a: [n] + ([por_anio[a][i] for i in range(len(nombres))] if a in por_anio else [])
            for a, n in sorted(totales.items())}


def comparar(inicio, fin, municipio, tipo, n_mun, n_tipos, comun=None):
    """Cuenta celdas iniciales, finales, ganadas y perdidas sobre observaciones comunes. Con `comun`
    (celdas clasificadas en todos los años) cada año vale lo mismo en todos los pares."""
    valido = np.isin(inicio, list(CLASES)) & np.isin(fin, list(CLASES))
    if comun is not None:
        valido &= comun
    a, b, m, t = (v[valido] for v in (inicio, fin, municipio, tipo))

    def contar(indice, n, mascara):
        c = np.bincount(indice[mascara], minlength=(n_mun + 1) * n).reshape(-1, n)
        c[0] = c[1:].sum(axis=0)
        return c

    def balance(x, y, n, antes, despues, cambio):
        ini, final = contar(x, n, antes), contar(y, n, despues)
        perdidas = contar(x, n, antes & cambio)
        return np.stack([ini, final, final - ini + perdidas, perdidas], axis=-1)

    # El índice cero del tipo es el arbolado fuera de los polígonos forestales.
    zona = m * n_tipos + t
    tipos = balance(zona, zona, n_tipos, a == 2, b == 2, a != b)
    usos = balance(m * 12 + a, m * 12 + b, 12, a > 0, b > 0, a != b)[:, list(CLASES)]
    return np.concatenate((tipos, usos), axis=1).tolist()


def ruido(mapas, municipio, comun, n_mun):
    """Porcentaje del territorio que cambia de clase de un año al siguiente (fila 0 el estado, luego
    cada municipio), sobre las celdas clasificadas en todos los años."""
    anios = sorted(mapas)
    total = np.bincount(municipio[comun], minlength=n_mun + 1)
    total[0] = total[1:].sum()
    pares, pct = [], []
    for a, b in zip(anios[:-1], anios[1:]):
        cambia = np.bincount(municipio[comun & (mapas[a] != mapas[b])], minlength=n_mun + 1)
        cambia[0] = cambia[1:].sum()
        pares.append(f"{a}_{b}")
        pct.append(np.round(100 * cambia / np.maximum(total, 1), 3).tolist())
    return {"pares": pares, "pct": pct}


def anual(mapas, tipo, comun, n_tipos):
    """Totales estatales de cada año (celdas) en la superficie común: árboles por zona y clases."""
    tipos, usos = [], []
    for a in sorted(mapas):
        c = mapas[a][comun]
        tipos.append(np.bincount(tipo[comun][c == 2], minlength=n_tipos).tolist())
        usos.append([int(np.count_nonzero(c == k)) for k in CLASES])
    return {"tipos": tipos, "usos": usos}


def capa_anual(clases, tipo, zona):
    """PNG de una banda. 0 exterior, 10 sin dato, 12 + zona INEGI para los árboles."""
    pixeles = np.zeros(zona.shape, dtype=np.uint8)
    ids = np.where(np.isin(clases, list(CLASES)), clases, 10)
    pixeles[zona] = np.where(clases == 2, 12 + tipo, ids)
    salida = BytesIO()
    Image.fromarray(pixeles).save(salida, format="PNG", optimize=True)
    return salida.getvalue()


def celdas_por_territorio(municipios_raster, n_mun):
    """Tamaño de la huella de cada territorio antes de excluir las celdas sin clase en algún año."""
    conteos = np.bincount(municipios_raster.ravel(), minlength=n_mun + 1)
    conteos[0] = conteos[1:].sum()
    return conteos.tolist()


def generar(archivos):
    idx = archivos["indice.json"]
    malla, forma = idx["malla"], (idx["alto"], idx["ancho"])
    if "cuadriculas/tipo_bosque.png" not in archivos:
        raise ValueError("El histórico requiere la capa de tipos de bosque de INEGI Serie VII")
    nombres, municipios_raster = municipios(archivos["municipios.topojson"], malla, forma)
    zona = municipios_raster > 0
    with MemoryFile(archivos["cuadriculas/tipo_bosque.png"]) as png, png.open() as src:
        tipo = src.read(1)[zona]
    tipos = ["Fuera de zona forestal"] + idx["tipos"]
    fuegos = incendios(nombres)
    mapas = {a: cobertura(a, malla, *forma)[zona] for a in ANIOS}
    for anio, clases in mapas.items():
        archivos[f"cuadriculas/historico_{anio}.png"] = capa_anual(clases, tipo, zona)
    mun = municipios_raster[zona]
    # Una sola superficie común: las celdas clasificadas (sin nubes ni sin dato) en todos los años
    comun = np.logical_and.reduce([np.isin(m, list(CLASES)) for m in mapas.values()])
    pares = {f"{a}_{b}": comparar(mapas[a], mapas[b], mun, tipo, len(nombres), len(tipos), comun)
             for a, b in combinations(ANIOS, 2)}
    return {"municipios": nombres, "tipos": tipos, "usos": list(CLASES.values()),
            "ha": malla["tam"] ** 2 / 10000, "anios": list(ANIOS), "pares": pares,
            "superficie_comun": int(np.count_nonzero(comun)),
            "anual": anual(mapas, tipo, comun, len(tipos)),
            "ruido": ruido(mapas, mun, comun, len(nombres)),
            "baja_confianza": {str(a): m for a, m in BAJA_CONFIANZA.items() if a in ANIOS},
            "incendios": fuegos, "celdas": celdas_por_territorio(municipios_raster, len(nombres))}
