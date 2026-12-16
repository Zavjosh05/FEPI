"""MapBiomas México (Colección 1.1, Landsat 30 m): cobertura y uso del suelo anual, 2010–2025.

Fuente independiente para contrastar la serie de bosque de la Calculadora y el histórico de
Impact Observatory (`historico.py`). Solo se guardan el recorte del estado (uint8 comprimido, un
GeoTIFF por año) y agregados en CSV.

Pasos:
- `descargar`: lee de cada GeoTIFF anual (archivo local, .zip o URL por `/vsicurl/`) solo la ventana
  del Estado de México, pone 0 fuera del límite estatal y lo guarda en `datos/edomex/mapbiomas/`.
- `agrupar`: lleva los códigos de la leyenda a las clases del histórico (mismos números que
  `historico.CLASES`) y aparte marca el bosque natural (formación boscosa).
- `resumen`: ha por municipio, año y clase en la malla de 90 m (UTM 14N), sobre la superficie
  común: celdas observadas en todos los años, como en `historico.py`.
- `transiciones`: matriz de clases entre dos años sobre la misma superficie común.
- `bosque_por_anio`: bosque del estado por año (todo el estado y dentro de la zona forestal INEGI
  que usa la Calculadora), para compararlo con su serie.

Uso (desde `calculadora/`):
    python src/fuente_mapbiomas.py descargar --origen "RUTA_O_URL_CON_{anio}.tif" [--anios 2010 2025]
    python src/fuente_mapbiomas.py resumen [--salida resultados/validacion_mapbiomas]
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from rasterio.windows import Window, from_bounds

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos" / "edomex"
CARPETA = DATOS / "mapbiomas"
LIMITE = DATOS / "estado_mexico.gpkg"
MUNICIPIOS = DATOS / "municipios_edomex.gpkg"
USV = DATOS / "usv_serie7_edomex.gpkg"
CLASES_FORESTALES = r"^(B|S|M|VSA/)"  # zona forestal de la Calculadora (desde 0.6.0)
ANIOS = range(2010, 2026)
CRS = "EPSG:32614"
TAM = 90  # m, la misma celda que el histórico de Impact Observatory

# Leyenda de la Colección 1 / 1.1 (pixel id → nombre). Los de nivel 1 (1, 10, 14, 22, 26) solo
# aparecen donde no se asignó un nivel 2.
LEYENDA = {
    1: "Bosque", 88: "Bosque templado", 89: "Bosque tropical seco", 3: "Bosque tropical húmedo",
    5: "Manglar", 10: "Vegetación herbácea y arbustiva", 66: "Matorral",
    45: "Sabana y pastizal natural", 11: "Inundable", 14: "Agropecuario",
    15: "Pastizal cultivado e inducido", 36: "Cultivo perenne", 19: "Cultivo anual",
    9: "Plantación forestal", 22: "No vegetado", 24: "Área urbana y construida",
    25: "Otras áreas no vegetadas", 26: "Cuerpo de agua", 33: "Río, lago y mar",
    34: "Hielo y nieve permanente", 27: "No observado",
}
NO_OBSERVADO = (0, 27)  # 0 = fuera del mapa o del límite estatal

# Clases del histórico (mismos números y nombres que historico.CLASES de Impact Observatory)
CLASES = {1: "Agua", 2: "Árboles", 4: "Vegetación inundada", 5: "Cultivos",
          7: "Zona construida", 8: "Suelo desnudo", 9: "Nieve y hielo", 11: "Pastizal y matorral"}
GRUPOS = {
    2: (1, 88, 89, 3, 5, 9),       # árboles: bosque natural y plantación forestal
    11: (10, 66, 45, 15),           # pastizal y matorral, incluido el pastizal cultivado
    4: (11,),                       # inundable
    5: (14, 19, 36),                # cultivos anuales y perennes
    7: (24,),                       # urbano
    8: (22, 25),                    # otras áreas no vegetadas
    1: (26, 33),                    # agua
    9: (34,),                       # hielo y nieve
}
BOSQUE = (1, 88, 89, 3, 5)  # «formación boscosa»: bosque natural, sin plantaciones
TIPOS_BOSQUE = {88: "Bosque templado", 89: "Bosque tropical seco", 3: "Bosque tropical húmedo",
                5: "Manglar", 1: "Bosque sin nivel 2"}

_TABLA = np.zeros(256, dtype=np.uint8)
for _g, _codigos in GRUPOS.items():
    _TABLA[list(_codigos)] = _g


def agrupar(codigos):
    """Códigos de la leyenda → clases del histórico (0 = no observado o código desconocido)."""
    return _TABLA[np.asarray(codigos, dtype=np.uint8)]


def es_bosque(codigos):
    return np.isin(codigos, BOSQUE)


def observado(codigos):
    return ~np.isin(codigos, NO_OBSERVADO) & (_TABLA[np.asarray(codigos, dtype=np.uint8)] > 0)


# ---------------------------------------------------------------- descarga y recorte

def _abrir(origen):
    """Ruta local, .zip (primer .tif) o URL; las URL se leen por rangos HTTP con /vsicurl/."""
    origen = str(origen)
    if origen.startswith(("http://", "https://")):
        return "/vsicurl/" + origen
    if origen.lower().endswith(".zip"):
        import zipfile
        with zipfile.ZipFile(origen) as z:
            tif = next(n for n in z.namelist() if n.lower().endswith((".tif", ".tiff")))
        return f"/vsizip/{Path(origen).resolve().as_posix()}/{tif}"
    return origen


def recortar(origen, salida, limite=LIMITE):
    """Lee solo la ventana del estado y guarda un GeoTIFF uint8 (DEFLATE) con 0 fuera del límite."""
    import geopandas as gpd
    entorno = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_TIMEOUT": "120",
               "GDAL_HTTP_MAX_RETRY": "4", "GDAL_HTTP_RETRY_DELAY": "5"}
    with rasterio.Env(**entorno), rasterio.open(_abrir(origen)) as src:
        estado = gpd.read_file(limite).to_crs(src.crs)
        ventana = from_bounds(*estado.total_bounds, transform=src.transform)
        c0, f0 = int(np.floor(ventana.col_off)), int(np.floor(ventana.row_off))
        c1 = int(np.ceil(ventana.col_off + ventana.width))
        f1 = int(np.ceil(ventana.row_off + ventana.height))
        ventana = Window(c0, f0, c1 - c0, f1 - f0).intersection(Window(0, 0, src.width, src.height))
        datos = src.read(1, window=ventana)
        transform = src.window_transform(ventana)
        dentro = rasterize(((g, 1) for g in estado.geometry), out_shape=datos.shape,
                           transform=transform, dtype="uint8", all_touched=False)
        datos = np.where(dentro == 1, datos, 0).astype(np.uint8)
        perfil = {"driver": "GTiff", "dtype": "uint8", "count": 1, "nodata": 0, "crs": src.crs,
                  "transform": transform, "width": datos.shape[1], "height": datos.shape[0],
                  "compress": "deflate", "predictor": 2, "zlevel": 9, "tiled": True,
                  "blockxsize": 256, "blockysize": 256}
    Path(salida).parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(salida, "w", **perfil) as dst:
        dst.write(datos, 1)
    return Path(salida)


def descargar(origen, anios=ANIOS, carpeta=CARPETA, limite=LIMITE, borrar_origen=False):
    """`origen` lleva `{anio}`. Si es un archivo local y `borrar_origen`, se borra tras recortarlo
    (para bajar un año a la vez sin llenar el disco)."""
    hechos = []
    for anio in anios:
        fuente = origen.format(anio=anio)
        hechos.append(recortar(fuente, Path(carpeta) / f"mapbiomas_{anio}.tif", limite))
        if borrar_origen and not fuente.startswith(("http://", "https://")):
            Path(fuente).unlink()
    (Path(carpeta) / "descarga.json").write_text(json.dumps(
        {"origen": origen, "anios": list(anios), "fecha": date.today().isoformat()},
        ensure_ascii=False, indent=2), encoding="utf-8")
    return hechos


# ---------------------------------------------------------------- estadísticas oficiales (API pública)

API = "https://prd.plataforma.mapbiomas.org/api/v1/mexico"
TENANT = "mapbiomas"  # parámetro público de la plataforma; sin cuenta
SUBTEMA = "coverage-copy-w8f1s6_coverage-6r9buk"  # Cobertura, colección 1.1
LEYENDA_API = "coverage-rzcej2"
ESTADO_ID = "37-2-15"
NIVEL_1 = (1, 10, 14, 22, 26)  # en las estadísticas son la suma de sus clases de nivel 2
CODIGOS = [c for c in LEYENDA if c != 27]
ESTADISTICAS = CARPETA / "estadisticas"


def _get(ruta, params):
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen
    url = f"{API}/{ruta}?" + urlencode({**params, "tenantId": TENANT}, doseq=True)
    with urlopen(Request(url, headers={"Accept": "application/json"}), timeout=180) as r:
        return json.loads(r.read()), url


def municipios_api():
    """Municipios del Estado de México en la plataforma: [(id, geocode, nombre)]."""
    datos, url = _get("territories", {"parentId": ESTADO_ID, "categoryId": 3, "pageSize": 200})
    return [(t["id"], t["geocode"], t["name"]) for t in datos["territories"]], url


def area_api(territorio, categoria, anios=ANIOS):
    """ha por año y código de la leyenda que publica la plataforma para un territorio."""
    datos, url = _get("statistics/area", {
        "territoryId": territorio, "spatialMethod": "union", "subthemeKey": SUBTEMA,
        "legendKey": LEYENDA_API, "year": list(anios), "pixelValue": CODIGOS,
        "territoryCategoryId": categoria})
    salida = {}
    for bloque in datos["statistic"]:
        valores = {int(i["pixelValue"]): float(i["value"]) for i in bloque["items"]}
        salida[int(bloque["year"][0])] = {"total": float(bloque["total"]), **valores}
    return salida, datos.get("territoryAreaHa"), url


def descargar_estadisticas(carpeta=ESTADISTICAS, anios=ANIOS, pausa=3.0):
    """Una petición por territorio (todos los años y códigos juntos), con `pausa` s entre peticiones.
    Escribe `area_por_municipio.csv` (ancho: una columna por código) y `consulta.json`."""
    import time
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    lista, url_lista = municipios_api()
    territorios = [(ESTADO_ID, "15", "Estado de México", 2)] + [(i, g, n, 3) for i, g, n in lista]
    filas, urls = [], {"municipios": url_lista}
    for k, (tid, geo, nombre, cat) in enumerate(territorios):
        time.sleep(pausa)
        area, sup, url = area_api(tid, cat, anios)
        urls.setdefault("ejemplo_area", url)
        for anio in sorted(area):
            v = area[anio]
            filas.append([nombre, geo, tid, anio, round(sup or 0, 2), round(v["total"], 2),
                          *[round(v.get(c, 0.0), 2) for c in CODIGOS]])
        print(f"{k + 1}/{len(territorios)} {nombre}", flush=True)
    _escribir(carpeta / "area_por_municipio.csv",
              ["unidad", "geocode", "territorio_id", "anio", "superficie_territorio_ha", "total_ha",
               *[f"ha_{c}" for c in CODIGOS]], filas)
    (carpeta / "consulta.json").write_text(json.dumps(
        {"fecha": date.today().isoformat(), "api": API, "subtema": SUBTEMA, "leyenda": LEYENDA_API,
         "coleccion": "1.1", "anios": list(anios), "territorios": len(territorios), "urls": urls,
         "nota": "Los códigos de nivel 1 (1, 10, 14, 22, 26) son la suma de sus clases de nivel 2."},
        ensure_ascii=False, indent=2), encoding="utf-8")
    return carpeta / "area_por_municipio.csv"


def leer_estadisticas(ruta=ESTADISTICAS / "area_por_municipio.csv"):
    """{(unidad, anio): {codigo: ha}} del CSV de la plataforma."""
    datos = {}
    with open(ruta, encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            datos[(fila["unidad"], int(fila["anio"]))] = {
                int(k[3:]): float(v) for k, v in fila.items() if k.startswith("ha_")}
    return datos


def vegetacion_desde_estadisticas(ha):
    """Clases naturales (nivel 2) y sumas acumuladas a partir de las ha de la plataforma. No se suman
    los códigos de nivel 1 porque ya agregan a sus hijos."""
    def suma(codigos):
        return round(sum(ha.get(c, 0.0) for c in codigos if c not in NIVEL_1), 2)
    fila = {k: suma(v) for k, v in VEGETACION_NATURAL.items() if not set(v) <= set(NIVEL_1)}
    fila.update({k: suma(v) for k, v in COMBINACIONES.items()})
    return fila


# ---------------------------------------------------------------- malla de 90 m

def malla(limite=LIMITE, tam=TAM):
    """Malla de `tam` m en UTM 14N que cubre el estado, con la esquina alineada a 10 m: es la misma
    malla de la página (`docs/calculadora/datos/indice.json`: izq 330090, arriba 2243380, 2357 × 2358)."""
    import geopandas as gpd
    x0, y0, x1, y1 = gpd.read_file(limite).to_crs(CRS).total_bounds
    izq, arriba = np.floor(x0 / 10) * 10, np.ceil(y1 / 10) * 10
    ancho, alto = int(np.ceil((x1 - izq) / tam)), int(np.ceil((arriba - y0) / tam))
    return {"crs": CRS, "izq": float(izq), "arriba": float(arriba), "tam": tam,
            "alto": alto, "ancho": ancho}


def _transform(m):
    return from_origin(m["izq"], m["arriba"], m["tam"], m["tam"])


def a_malla(ruta, m):
    """El píxel original más cercano al centro de cada celda (sin mezclar clases), como el
    histórico. Fuera del recorte queda 0."""
    salida = np.zeros((m["alto"], m["ancho"]), dtype=np.uint8)
    with rasterio.open(ruta) as src:
        reproject(rasterio.band(src, 1), salida, src_nodata=0, dst_nodata=0,
                  dst_transform=_transform(m), dst_crs=m["crs"], resampling=Resampling.nearest)
    return salida


def unidades(m, ruta=MUNICIPIOS, campo="NOM_MUN"):
    """Nombres y ráster de municipios (1..n; 0 fuera del estado)."""
    import geopandas as gpd
    gdf = gpd.read_file(ruta).to_crs(m["crs"])
    nombres = list(gdf[campo])
    raster = rasterize(((g, i + 1) for i, g in enumerate(gdf.geometry)),
                       out_shape=(m["alto"], m["ancho"]), transform=_transform(m), dtype="uint16")
    return nombres, raster


def zona_forestal(m, ruta=USV, campo="CLAVE", patron=CLASES_FORESTALES):
    """Zona forestal INEGI Serie VII de la Calculadora, en la malla."""
    import geopandas as gpd
    gdf = gpd.read_file(ruta).to_crs(m["crs"])
    gdf = gdf[gdf[campo].astype(str).str.match(patron)]
    return rasterize(((g, 1) for g in gdf.geometry), out_shape=(m["alto"], m["ancho"]),
                     transform=_transform(m), dtype="uint8").astype(bool)


# ---------------------------------------------------------------- agregados

def superficie_comun(mapas, municipio):
    """Celdas dentro del estado observadas en todos los años (misma idea que `historico.py`)."""
    comun = municipio > 0
    for codigos in mapas.values():
        comun &= observado(codigos)
    return comun


def resumen(mapas, municipio, nombres, comun, ha_celda=TAM * TAM / 10000):
    """Filas (unidad, anio, clase, ha). La primera unidad es el estado; «Bosque» y los tipos de
    bosque son subconjuntos de «Árboles»."""
    n = len(nombres)
    filas = []
    for anio in sorted(mapas):
        codigos = mapas[anio][comun]
        mun = municipio[comun]
        grupos = agrupar(codigos)
        capas = [(CLASES[k], grupos == k) for k in CLASES]
        capas.append(("Bosque", es_bosque(codigos)))
        capas += [(nombre, codigos == k) for k, nombre in TIPOS_BOSQUE.items()]
        for clase, sel in capas:
            c = np.bincount(mun[sel], minlength=n + 1).astype(float)
            c[0] = c[1:].sum()
            for i, celdas in enumerate(c):
                filas.append(("Estado de México" if i == 0 else nombres[i - 1], anio, clase,
                              round(celdas * ha_celda, 2)))
    return filas


def transiciones(inicio, fin, comun, ha_celda=TAM * TAM / 10000):
    """Matriz {(clase_inicio, clase_fin): ha} entre dos años, sobre la superficie común. «Bosque»
    sustituye a «Árboles» cuando el árbol es bosque natural; la plantación queda como «Plantación»."""
    def clase(codigos):
        g = agrupar(codigos).astype(np.int16)
        g[es_bosque(codigos)] = 100
        g[codigos == 9] = 101
        return g

    nombres = {**CLASES, 100: "Bosque", 101: "Plantación forestal"}
    a, b = clase(inicio[comun]), clase(fin[comun])
    pares, cuenta = np.unique(np.stack([a, b]), axis=1, return_counts=True)
    return {(nombres[int(x)], nombres[int(y)]): round(float(c) * ha_celda, 2)
            for (x, y), c in zip(pares.T, cuenta)}


def bosque_por_anio(mapas, comun, zona=None, ha_celda=TAM * TAM / 10000):
    """Bosque natural del estado por año: en la superficie común, y dentro de la zona forestal
    INEGI si se da `zona`."""
    filas = {}
    for anio in sorted(mapas):
        b = es_bosque(mapas[anio])
        fila = {"bosque_ha": round(float(np.count_nonzero(b & comun)) * ha_celda, 2),
                "arboles_ha": round(float(np.count_nonzero((agrupar(mapas[anio]) == 2) & comun))
                                    * ha_celda, 2)}
        if zona is not None:
            fila["bosque_zona_forestal_ha"] = round(
                float(np.count_nonzero(b & comun & zona)) * ha_celda, 2)
        filas[anio] = fila
    return filas


# Vegetación natural para acercarse a la superficie forestal de PROBOSQUE (~1.07 millones de ha):
# cada clase por separado y sumas acumuladas, de la más estricta a la más amplia.
VEGETACION_NATURAL = {
    "bosque_templado": (88,), "bosque_tropical_seco": (89,), "bosque_tropical_humedo": (3,),
    "manglar": (5,), "bosque_sin_nivel_2": (1,), "matorral": (66,),
    "vegetacion_herbacea_y_arbustiva": (10,), "sabana_y_pastizal_natural": (45,), "inundable": (11,),
    "plantacion_forestal": (9,),
}
COMBINACIONES = {
    "bosque": BOSQUE,
    "bosque_matorral": BOSQUE + (66,),
    "bosque_matorral_herbacea": BOSQUE + (66, 10),
    "bosque_matorral_herbacea_pastizal": BOSQUE + (66, 10, 45),
    "bosque_matorral_herbacea_pastizal_inundable": BOSQUE + (66, 10, 45, 11),
    "vegetacion_natural_y_plantacion": BOSQUE + (66, 10, 45, 11, 9),
}


def vegetacion_natural(mapas, dentro, ha_celda=TAM * TAM / 10000):
    """ha por clase de vegetación natural y por combinación, por año, en todo el estado (`dentro`),
    sin la máscara común: es la cifra que se compara con la superficie forestal oficial. Lleva
    también las ha no observadas de ese año."""
    filas = {}
    for anio in sorted(mapas):
        c = mapas[anio][dentro]
        fila = {k: round(float(np.count_nonzero(np.isin(c, v))) * ha_celda, 2)
                for k, v in {**VEGETACION_NATURAL, **COMBINACIONES}.items()}
        fila["no_observado"] = round(float(np.count_nonzero(~observado(c))) * ha_celda, 2)
        filas[anio] = fila
    return filas


def ruido(mapas, comun):
    """% de las celdas comunes que cambian de clase agrupada (y de bosque/no bosque) de un año al
    siguiente; se compara con el 6.2–8.3 % de Impact Observatory."""
    anios = sorted(mapas)
    total = max(int(np.count_nonzero(comun)), 1)
    filas = []
    for a, b in zip(anios[:-1], anios[1:]):
        ga, gb = agrupar(mapas[a]), agrupar(mapas[b])
        clase = np.count_nonzero(comun & (ga != gb))
        bosque = np.count_nonzero(comun & (es_bosque(mapas[a]) != es_bosque(mapas[b])))
        filas.append({"par": f"{a}_{b}", "cambia_clase_pct": round(100 * clase / total, 3),
                      "cambia_bosque_pct": round(100 * bosque / total, 3)})
    return filas


# ---------------------------------------------------------------- comparación con la Calculadora

def serie_calculadora(ruta):
    """Suma estatal de `bosque_ha` (fila tipo «Todos») por año de un `serie_*.csv`."""
    totales = {}
    with open(ruta, encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            if fila["tipo_bosque"] == "Todos" and fila["bosque_ha"]:
                totales[int(fila["anio"])] = totales.get(int(fila["anio"]), 0) + float(fila["bosque_ha"])
    return {a: round(v, 2) for a, v in sorted(totales.items())}


def _escribir(ruta, encabezado, filas):
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(encabezado)
        w.writerows(filas)


def generar(carpeta=CARPETA, salida=RAIZ / "resultados" / "validacion_mapbiomas", anios=ANIOS,
            series=None):
    """Lee los recortes, arma la malla de 90 m y escribe los CSV de la validación."""
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    m = malla()
    nombres, municipio = unidades(m)
    mapas = {a: a_malla(Path(carpeta) / f"mapbiomas_{a}.tif", m) for a in anios}
    comun = superficie_comun(mapas, municipio)
    zona = zona_forestal(m) & (municipio > 0)
    _escribir(salida / "resumen_municipios.csv", ["unidad", "anio", "clase", "ha"],
              resumen(mapas, municipio, nombres, comun))
    bosque = bosque_por_anio(mapas, comun, zona)
    series = series or {}
    calc = {nombre: serie_calculadora(r) for nombre, r in series.items()}
    filas = [[a, *bosque[a].values(), *[c.get(a, "") for c in calc.values()]] for a in sorted(bosque)]
    _escribir(salida / "bosque_por_anio_malla90.csv",
              ["anio", "bosque_ha", "arboles_ha", "bosque_zona_forestal_ha",
               *[f"calculadora_{n}_ha" for n in calc]], filas)
    veg = vegetacion_natural(mapas, municipio > 0)
    claves = list(next(iter(veg.values())))
    _escribir(salida / "vegetacion_natural_malla90.csv", ["anio", *[f"{k}_ha" for k in claves]],
              [[a, *veg[a].values()] for a in sorted(veg)])
    _escribir(salida / "ruido_anual.csv", ["par", "cambia_clase_pct", "cambia_bosque_pct"],
              [list(r.values()) for r in ruido(mapas, comun)])
    anios = sorted(mapas)
    pares = list(zip(anios[:-1], anios[1:])) + [(anios[0], anios[-1])]
    filas = [(f"{a}_{b}", x, y, ha) for a, b in pares
             for (x, y), ha in sorted(transiciones(mapas[a], mapas[b], comun).items())]
    _escribir(salida / "transiciones.csv", ["par", "clase_inicio", "clase_fin", "ha"], filas)
    meta = {"malla": m, "anios": anios, "superficie_comun_ha":
            round(float(np.count_nonzero(comun)) * TAM * TAM / 10000, 2),
            "estado_ha": round(float(np.count_nonzero(municipio > 0)) * TAM * TAM / 10000, 2),
            "zona_forestal_ha": round(float(np.count_nonzero(zona)) * TAM * TAM / 10000, 2)}
    capas = salida / "capas"
    capas.mkdir(exist_ok=True)
    for a in anios:
        (capas / f"mapbiomas_{a}.png").write_bytes(capa_pagina(mapas[a], municipio > 0))
    meta["capas"] = {"formato": "PNG gris de 8 bits en la malla de la página", "valores": VALORES_CAPA}
    if Path(ESTADISTICAS / "area_por_municipio.csv").exists():
        filas = cuadre_api(carpeta, mapas, municipio, nombres, anios)
        _escribir(salida / "cuadre_api.csv", ["unidad", "anio", "clase", "ha_api", "ha_nativo",
                                              "ha_malla90", "dif_nativo_pct", "dif_malla90_pct"], filas)
    (salida / "malla.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


# Valores de la capa de la página: clases del histórico, con el bosque natural por tipo aparte
VALORES_CAPA = {0: "fuera del estado", 10: "no observado", **{k: v for k, v in CLASES.items() if k != 2},
                2: "Plantación forestal", 12: "Bosque templado", 13: "Bosque tropical seco",
                14: "Bosque tropical húmedo", 15: "Manglar", 16: "Bosque sin nivel 2"}


def capa_pagina(codigos, dentro):
    """PNG de una banda (uint8) en la malla de 90 m con los valores de `VALORES_CAPA`."""
    from io import BytesIO
    from PIL import Image
    v = agrupar(codigos)
    v = np.where(observado(codigos), v, 10).astype(np.uint8)
    for valor, codigo in ((12, 88), (13, 89), (14, 3), (15, 5), (16, 1)):
        v[codigos == codigo] = valor
    v[~dentro] = 0
    salida = BytesIO()
    Image.fromarray(v).save(salida, format="PNG", optimize=True)
    return salida.getvalue()


def _area_pixel_4326(transform, alto):
    """ha de cada fila de píxeles de una malla en grados (esfera autálica de WGS84)."""
    r = 6371007.2
    lat = transform.f + transform.e * np.arange(alto + 1)
    fajas = np.abs(np.sin(np.radians(lat[:-1])) - np.sin(np.radians(lat[1:])))
    return r * r * np.radians(abs(transform.a)) * fajas / 10000


def cuadre_api(carpeta, mapas, municipio, nombres, anios):
    """Compara las ha por municipio y clase del ráster con las de la API: a resolución nativa (área
    de cada píxel en grados) y en la malla de 90 m (una muestra de cada 9 píxeles)."""
    import geopandas as gpd
    api = leer_estadisticas()
    clases = {**{CLASES[k]: [c for c in v if c not in NIVEL_1] for k, v in GRUPOS.items()},
              "Bosque": [c for c in BOSQUE if c not in NIVEL_1]}
    ha90 = TAM * TAM / 10000
    n = len(nombres)
    filas = []
    for anio in anios:
        with rasterio.open(Path(carpeta) / f"mapbiomas_{anio}.tif") as src:
            if anio == anios[0]:
                gdf = gpd.read_file(MUNICIPIOS).to_crs(src.crs)
                mun_nat = rasterize(((g, i + 1) for i, g in enumerate(gdf.geometry)),
                                    out_shape=src.shape, transform=src.transform, dtype="uint16")
                area = np.broadcast_to(_area_pixel_4326(src.transform, src.height)[:, None], src.shape)
            nativo = src.read(1)
        for clase, codigos in clases.items():
            sel = np.isin(nativo, codigos)
            nat = np.bincount(mun_nat[sel], weights=area[sel], minlength=n + 1)
            sel90 = np.isin(mapas[anio], codigos)
            m90 = np.bincount(municipio[sel90], minlength=n + 1) * ha90
            nat[0], m90[0] = nat[1:].sum(), m90[1:].sum()
            for i in range(n + 1):
                unidad = "Estado de México" if i == 0 else nombres[i - 1]
                ref = api.get((unidad, anio)) or api.get((_buscar(api, unidad), anio))
                if ref is None:
                    continue
                h = sum(ref.get(c, 0.0) for c in codigos)
                filas.append([unidad, anio, clase, round(h, 2), round(nat[i], 2), round(m90[i], 2),
                              round(100 * (nat[i] - h) / h, 3) if h else "",
                              round(100 * (m90[i] - h) / h, 3) if h else ""])
    return filas


def _buscar(api, unidad):
    """Nombre de la API para un municipio del gpkg (mayúsculas y acentos distintos)."""
    clave = _clave(unidad)
    if not hasattr(_buscar, "indice"):
        _buscar.indice = {_clave(u): u for u, _ in api}
    return _buscar.indice.get(clave)


def serie_calculadora_municipal(ruta):
    """{(unidad, anio): bosque_ha} de la fila «Todos» de un `serie_*.csv`."""
    with open(ruta, encoding="utf-8") as f:
        return {(r["unidad"], int(r["anio"])): float(r["bosque_ha"]) for r in csv.DictReader(f)
                if r["tipo_bosque"] == "Todos" and r["bosque_ha"]}


def _clave(nombre):
    from unicodedata import normalize
    return normalize("NFD", nombre).encode("ascii", "ignore").decode().lower().strip()


def comparar_estadisticas(salida=RAIZ / "resultados" / "validacion_mapbiomas",
                          ruta=ESTADISTICAS / "area_por_municipio.csv", series=None):
    """CSV de la validación a partir de las ha oficiales de la plataforma (sin ráster): bosque y
    vegetación natural del estado por año junto a la Calculadora, y bosque por municipio."""
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    ha = leer_estadisticas(ruta)
    # superficie del territorio según la plataforma (para el % del estado o del municipio en la página)
    with open(ruta, encoding="utf-8") as f:
        sup = {(r["unidad"], int(r["anio"])): round(float(r["superficie_territorio_ha"]), 2)
               for r in csv.DictReader(f) if r.get("superficie_territorio_ha")}
    series = series or {}
    calc = {n: serie_calculadora(r) for n, r in series.items()}
    anios = sorted(a for u, a in ha if u == "Estado de México")
    filas = []
    for a in anios:
        v = ha[("Estado de México", a)]
        filas.append([a, *[round(v.get(c, 0.0), 2) for c in (88, 89, 3, 5)],
                      vegetacion_desde_estadisticas(v)["bosque"],
                      round(v.get(1, 0.0) + v.get(9, 0.0), 2),
                      *[c.get(a, "") for c in calc.values()], sup.get(("Estado de México", a), "")])
    _escribir(salida / "bosque_por_anio.csv",
              ["anio", "bosque_templado_ha", "bosque_tropical_seco_ha", "bosque_tropical_humedo_ha",
               "manglar_ha", "bosque_ha", "arboles_con_plantacion_ha",
               *[f"calculadora_{n}_ha" for n in calc], "superficie_territorio_ha"], filas)
    veg = {a: vegetacion_desde_estadisticas(ha[("Estado de México", a)]) for a in anios}
    claves = list(veg[anios[0]])
    _escribir(salida / "vegetacion_natural_por_anio.csv", ["anio", *[f"{k}_ha" for k in claves]],
              [[a, *veg[a].values()] for a in anios])
    # bosque por municipio: MapBiomas contra la serie rápida de la Calculadora (nombres sin acentos)
    municipal = {}
    for n, r in series.items():
        municipal[n] = {(_clave(u), a): v for (u, a), v in serie_calculadora_municipal(r).items()}
    filas = []
    for (u, a), v in sorted(ha.items()):
        if u == "Estado de México":
            continue
        filas.append([u, a, vegetacion_desde_estadisticas(v)["bosque"],
                      *[m.get((_clave(u), a), "") for m in municipal.values()],
                      *[round(v.get(c, 0.0), 2) for c in (88, 89, 3, 5)], sup.get((u, a), "")])
    # Desglose por tipo y superficie del municipio al final (C-30: la página los muestra por municipio)
    _escribir(salida / "bosque_por_municipio.csv",
              ["unidad", "anio", "bosque_mapbiomas_ha", *[f"calculadora_{n}_ha" for n in municipal],
               "bosque_templado_ha", "bosque_tropical_seco_ha", "bosque_tropical_humedo_ha", "manglar_ha",
               "superficie_territorio_ha"], filas)
    return salida


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="orden", required=True)
    d = sub.add_parser("descargar", help="recorta cada año al Estado de México")
    d.add_argument("--origen", required=True, help="ruta, .zip o URL con {anio}")
    d.add_argument("--anios", type=int, nargs=2, default=(2010, 2025))
    d.add_argument("--borrar-origen", action="store_true")
    e = sub.add_parser("estadisticas", help="ha oficiales por municipio desde la API de la plataforma")
    e.add_argument("--anios", type=int, nargs=2, default=(2010, 2025))
    e.add_argument("--pausa", type=float, default=3.0)
    e.add_argument("--solo-comparar", action="store_true", help="usa el CSV ya bajado, sin red")
    r = sub.add_parser("resumen", help="CSV de la validación")
    r.add_argument("--anios", type=int, nargs=2, default=(2010, 2025))
    r.add_argument("--salida", default=str(RAIZ / "resultados" / "validacion_mapbiomas"))
    a = p.parse_args()
    anios = range(a.anios[0], a.anios[1] + 1)
    res = RAIZ / "resultados"
    series = {"rapida": res / "edomex_serie_2010_2025_rapida" / "serie_2010_2025.csv",
              "oficial": res / "edomex_serie_2023_2025" / "serie_2023_2025.csv"}
    if a.orden == "estadisticas":
        if not a.solo_comparar:
            print(descargar_estadisticas(anios=anios, pausa=a.pausa))
        print(comparar_estadisticas(series=series))
    elif a.orden == "descargar":
        for ruta in descargar(a.origen, anios, borrar_origen=a.borrar_origen):
            print(ruta, f"{ruta.stat().st_size / 1e6:.1f} MB")
    else:
        print(json.dumps(generar(salida=a.salida, anios=anios, series=series), indent=2))


if __name__ == "__main__":
    main()
