#!/usr/bin/env python3
"""
Fuente rápida de la Calculadora forestal (C-23): mosaicos trimestrales de Sentinel-2, 2017-2025
================================================================================================

Para tener pronto la serie 2010-2025 del estado, en lugar de la mediana nov-dic de todas las
escenas de Sentinel-2 (1-2 h por año del estado, miles de lecturas por bloque) se usan los
mosaicos trimestrales sin nubes de Sentinel-2 de Copernicus, del espejo anónimo de Source
Cooperative (sin cuenta; licencia de datos Copernicus, libre):

    https://data.source.coop/tge-labs/sentinel-2-quarterly-cloudless-mosaics/{año}/Q4/{MGRS}_0_0/B04.tif

- COG int16, reflectancia × 0.0001, nodata −32768, 10008 × 10008 px de 10 m (100.08 km desde el
  origen de la tesela MGRS; las vecinas se traslapan 60-120 m), overviews 2/4/8/16/32.
- Q4 = octubre-diciembre; cada banda es el **primer cuartil** de las observaciones sin nube según
  la SCL, no la mediana nov-dic del motor. Su NDVI da otros valores, así que se armoniza (abajo).
- Hay 2017-2025 completos. El Estado de México cabe en 9 teselas (14QLF ... 14QNH).

Lectura: una sola vez por año, cada tesela completa (B04 y B08) en el overview elegido (20 m por
defecto, ``NIVEL_OVERVIEW = 0``), en paralelo (``HILOS``) y en memoria (~100 MB de NDVI float32 por
tesela a 20 m, ~0.9 GB el estado). Después cada bloque de la malla de 10 m del motor se sirve
desde memoria por **vecino más cercano** (aritmética sobre la malla absoluta, así que da lo mismo
por bloques o de una sola vez). Donde dos teselas se traslapan se promedia su NDVI.

Armonización: ``ndvi_s2 = 0.51 + pendiente × (ndvi_mosaico − umbral)``, como en Landsat; con ella
el motor aplica 0.51 y el margen 0.10 a toda la serie. Ver ``ARMONIZACION``.

En el motor: ``--fuentes rapidas`` registra esta fuente para 2017-2025 y Landsat para 2010-2016
(los compuestos van en otra carpeta, p. ej. ``datos/compuestos_rapidos``: su clave es otra).
"""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

URL = ("https://data.source.coop/tge-labs/sentinel-2-quarterly-cloudless-mosaics/"
       "{anio}/{trimestre}/{tesela}_0_0/{banda}.tif")
TRIMESTRE = "Q4"
ANIOS = range(2017, 2026)          # años completos del espejo (2026 Q4 aún no existe)
ESCALA = 1e-4
NODATA = -32768
RES_NATIVA = 10
LADO_NATIVO = 10008                # px de 10 m de cada tesela del mosaico
CRS_MOSAICO = "EPSG:32614"
# Origen (esquina superior izquierda, EPSG:32614) de las 9 teselas que cubren el Estado de México,
# leído de los COG de 2024 (todas en UTM 14N).
TESELAS = {
    "14QLF": (300000.0, 2100000.0), "14QLG": (300000.0, 2200020.0), "14QLH": (300000.0, 2300040.0),
    "14QMF": (399960.0, 2100000.0), "14QMG": (399960.0, 2200020.0), "14QMH": (399960.0, 2300040.0),
    "14QNF": (499980.0, 2100000.0), "14QNG": (499980.0, 2200020.0), "14QNH": (499980.0, 2300040.0),
}
NIVEL_OVERVIEW = 0                 # 0 = 20 m (31.8 s por banda y tesela), 1 = 40 m (3.9 s); None = 10 m
HILOS = 6
REINTENTOS = 3

# Armonización con el NDVI nov-dic de Sentinel-2 del motor (C-23, 15-dic-2026). Referencia: la
# máscara de bosque oficial a 10 m de resultados/edomex_serie_2023_2025 (bosque_por_anio.tif, umbral
# 0.51 encadenado) de 2023, 2024 y 2025, dentro de la zona forestal Serie VII ^(B|S|M|VSA/), con
# el mosaico Q4 a 20 m. umbral = NDVI del mosaico cuya máscara reproduce mejor la oficial (de los
# umbrales con kappa medio a menos de 0.01 del máximo, el de menor diferencia media absoluta de
# hectáreas); pendiente = regresión de eje mayor reducido (RMA) del NDVI del motor contra el del
# mosaico (solo pesa en el margen de cambio). Tablas y cifras en
# resultados/verificacion/c23_rapida/ (armonizar.py, armonizacion_umbrales.csv, armonizacion.json).
# Medido en todo el estado con una muestra regular de 1 de cada 7 × 7 píxeles de 10 m (1,046,137
# puntos de la zona forestal, ~0.5 ha cada uno), umbrales 0.300-0.800 cada 0.005:
#   umbral 0.565: kappa medio 0.776 (2023 0.829, 2024 0.753, 2025 0.745), acuerdo medio 96.5 %
#   (97.5 / 96.1 / 95.9 %), diferencia de hectáreas −0.8 % / −0.1 % / +0.3 %. (0.555 da kappa 0.778
#   pero ±0.6 % de ha.) Sin armonizar (0.51 sobre el mosaico) sobraría bosque: el primer cuartil de
#   oct-dic da NDVI más alto que la mediana nov-dic.
#   pendiente RMA: 1.12 en 2024 (663,108 puntos, r 0.958) y 1.02 en 2023 (43,613 puntos de un
#   compuesto aún parcial, r 0.963); se usa la media ponderada, 1.11.
UMBRAL_S2 = 0.51
ARMONIZACION = {"pendiente": 1.11, "umbral": 0.565}


def nivel_a_res(nivel) -> int:
    """Metros por píxel del overview (None = resolución nativa de 10 m)."""
    return RES_NATIVA if nivel is None else RES_NATIVA * 2 ** (int(nivel) + 1)


# ==========================================================================
# 1. Funciones puras (se prueban sin red)
# ==========================================================================
def ndvi_bandas(b04, b08):
    """NDVI float32 de las bandas int16 del mosaico; NaN con nodata o reflectancia no positiva."""
    r = np.asarray(b04).astype("float32") * np.float32(ESCALA)
    n = np.asarray(b08).astype("float32") * np.float32(ESCALA)
    ok = (np.asarray(b04) != NODATA) & (np.asarray(b08) != NODATA) & (r > 0) & (n > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        nd = (n - r) / (n + r)
    return np.where(ok, nd, np.float32(np.nan)).astype("float32")


def a_escala_sentinel(nd, coef: dict | None = None):
    """NDVI del mosaico -> escala del NDVI nov-dic de Sentinel-2 del motor."""
    c = coef or ARMONIZACION
    return (np.float32(UMBRAL_S2) + np.float32(c["pendiente"]) * (nd - np.float32(c["umbral"]))).astype("float32")


def indices_vecino(geobox, x0, y0, res):
    """Para la malla `geobox` (norte-arriba, EPSG:32614): filas y columnas del píxel de `res` m de
    una tesela con origen (x0, y0) que contiene el centro de cada píxel. Aritmética exacta sobre la
    malla absoluta: no depende del recorte ni del bloque."""
    a = geobox.affine
    if str(geobox.crs) != CRS_MOSAICO or a.b != 0 or a.d != 0 or a.e >= 0:
        raise ValueError("se espera un geobox norte-arriba en EPSG:32614")
    h, w = geobox.shape
    xc = a.c + a.a * (np.arange(w) + 0.5)
    yc = a.f + a.e * (np.arange(h) + 0.5)
    cols = np.floor(np.round((xc - x0) / res, 6)).astype(np.int64)
    filas = np.floor(np.round((y0 - yc) / res, 6)).astype(np.int64)
    return filas, cols


def muestrear(teselas: dict, geobox, res) -> np.ndarray:
    """NDVI del geobox desde teselas en memoria {nombre: (x0, y0, arreglo)} por vecino más cercano;
    donde se traslapan, promedio de las que tienen dato. NaN donde ninguna tiene dato."""
    suma = np.zeros(geobox.shape, "float64")
    n = np.zeros(geobox.shape, "uint8")
    for nombre in sorted(teselas):
        x0, y0, arr = teselas[nombre]
        filas, cols = indices_vecino(geobox, x0, y0, res)
        fok = (filas >= 0) & (filas < arr.shape[0])
        cok = (cols >= 0) & (cols < arr.shape[1])
        if not fok.any() or not cok.any():
            continue
        fi, ci = np.nonzero(fok)[0], np.nonzero(cok)[0]
        sub = arr[np.ix_(filas[fi], cols[ci])]
        ok = ~np.isnan(sub)
        vista_s = suma[fi[0]:fi[-1] + 1, ci[0]:ci[-1] + 1]
        vista_n = n[fi[0]:fi[-1] + 1, ci[0]:ci[-1] + 1]
        vista_s[ok] += sub[ok]
        vista_n[ok] += 1
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(n > 0, suma / np.maximum(n, 1), np.nan).astype("float32")


def teselas_en(geobox, teselas=TESELAS):
    """Nombres de las teselas cuya huella (100.08 km) se traslapa con el geobox."""
    minx, miny, maxx, maxy = geobox.extent.boundingbox
    lado = LADO_NATIVO * RES_NATIVA
    return [t for t, (x0, y0) in sorted(teselas.items())
            if x0 < maxx and x0 + lado > minx and y0 - lado < maxy and y0 > miny]


def item_tesela(anio, tesela, trimestre=TRIMESTRE):
    """Item STAC sintético de una tesela del mosaico (el motor lo usa para la huella, el origen de
    la malla y la clave de los compuestos). Assets 'red' (B04) y 'nir' (B08) con su proj."""
    import pystac
    from pyproj import Transformer
    x0, y0 = TESELAS[tesela]
    lado = LADO_NATIVO * RES_NATIVA
    tr = Transformer.from_crs(CRS_MOSAICO, "EPSG:4326", always_xy=True)
    esquinas = [tr.transform(x, y) for x, y in ((x0, y0), (x0 + lado, y0), (x0 + lado, y0 - lado),
                                                (x0, y0 - lado), (x0, y0))]
    lon, lat = zip(*esquinas)
    mes_ini = {"Q1": 1, "Q2": 4, "Q3": 7, "Q4": 10}[trimestre]
    from datetime import datetime, timezone
    ini = datetime(anio, mes_ini, 1, tzinfo=timezone.utc)
    fin = datetime(anio + (mes_ini == 10), 1 if mes_ini == 10 else mes_ini + 3, 1, tzinfo=timezone.utc)
    it = pystac.Item(id=f"s2-mosaico-{trimestre.lower()}-{anio}-{tesela}",
                     geometry={"type": "Polygon", "coordinates": [[list(p) for p in esquinas]]},
                     bbox=[min(lon), min(lat), max(lon), max(lat)], datetime=None,
                     properties={"start_datetime": ini.isoformat(), "end_datetime": fin.isoformat(),
                                 "grid:code": f"MGRS-{tesela}", "proj:epsg": 32614, "eo:cloud_cover": 0,
                                 "constellation": "sentinel-2", "mosaico": f"{trimestre} primer cuartil SCL"})
    for nombre, banda in (("red", "B04"), ("nir", "B08")):
        it.add_asset(nombre, pystac.Asset(
            href=URL.format(anio=anio, trimestre=trimestre, tesela=tesela, banda=banda),
            media_type="image/tiff; application=geotiff; profile=cloud-optimized", roles=["data"],
            extra_fields={"proj:epsg": 32614, "proj:shape": [LADO_NATIVO, LADO_NATIVO],
                          "proj:transform": [RES_NATIVA, 0.0, x0, 0.0, -RES_NATIVA, y0, 0.0, 0.0, 1.0],
                          "raster:bands": [{"data_type": "int16", "nodata": NODATA, "scale": ESCALA}]}))
    return it


# ==========================================================================
# 2. Lectura (red)
# ==========================================================================
def _entorno_gdal():
    import rasterio
    # Sin CPL_VSIL_CURL_CACHE_SIZE=0 ni HTTP/2: con ellos una banda de 40 m pasa de 3.6 s a más de
    # un minuto (medido el 15-dic-2026).
    return rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_CONNECTTIMEOUT="30",
                        GDAL_HTTP_LOW_SPEED_TIME="60", GDAL_HTTP_LOW_SPEED_LIMIT="1",
                        GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_RETRY_DELAY="2")


def leer_banda(url, nivel=NIVEL_OVERVIEW):
    """Banda completa de una tesela en el overview `nivel` (None = 10 m). int16."""
    import rasterio
    ultimo = None
    for k in range(REINTENTOS):
        try:
            with _entorno_gdal():
                kw = {} if nivel is None else {"overview_level": int(nivel)}
                with rasterio.open(url, **kw) as d:
                    return d.read(1)
        except Exception as e:  # noqa: BLE001 (red)
            ultimo = e
            time.sleep(5 * (k + 1))
    raise RuntimeError(f"no se pudo leer {url}: {type(ultimo).__name__}: {ultimo}") from ultimo


def ndvi_tesela(anio, tesela, nivel=NIVEL_OVERVIEW, trimestre=TRIMESTRE, armonizar=True, coef=None):
    """NDVI (armonizado si se pide) de una tesela completa. Regresa (x0, y0, arreglo float32)."""
    b04 = leer_banda(URL.format(anio=anio, trimestre=trimestre, tesela=tesela, banda="B04"), nivel)
    b08 = leer_banda(URL.format(anio=anio, trimestre=trimestre, tesela=tesela, banda="B08"), nivel)
    nd = ndvi_bandas(b04, b08)
    del b04, b08
    x0, y0 = TESELAS[tesela]
    return x0, y0, (a_escala_sentinel(nd, coef) if armonizar else nd)


def cargar_anio(anio, teselas, nivel=NIVEL_OVERVIEW, hilos=HILOS, armonizar=True, coef=None, log=print):
    """{tesela: (x0, y0, ndvi)} de las teselas del año, leídas en paralelo (2 bandas por tesela)."""
    t0 = time.perf_counter()
    with ThreadPoolExecutor(hilos) as ex:
        res = dict(zip(teselas, ex.map(lambda t: ndvi_tesela(anio, t, nivel, armonizar=armonizar,
                                                             coef=coef), teselas)))
    log(f"  Mosaico {TRIMESTRE} {anio}: {len(teselas)} teselas a {nivel_a_res(nivel)} m leídas en "
        f"{time.perf_counter() - t0:.0f} s ({hilos} hilos)")
    return res


# ==========================================================================
# 3. Fuente del motor (interfaz de prototipo_masa_forestal.FuenteSentinel2)
# ==========================================================================
def _firma(coef=None):
    c = coef or ARMONIZACION
    return f"{c['pendiente']:.4f}:{c['umbral']:.4f}"


class FuenteMosaico:
    """NDVI anual del mosaico trimestral Q4 de Sentinel-2 ya en la escala del NDVI nov-dic del motor.

    La primera vez que se pide un bloque de un año se bajan todas las teselas del año (las que
    devolvió ``escenas``) en paralelo y se guardan en memoria; los bloques se sirven de ahí."""
    nombre = "s2-mosaico-trimestral"

    def __init__(self, nivel=NIVEL_OVERVIEW, hilos=HILOS, coef=None):
        self.nivel, self.hilos, self.coef = nivel, hilos, coef
        self.res = nivel_a_res(nivel)
        self.calculo = (f"{TRIMESTRE}-primer-cuartil/ndvi/{self.res}m-vecino/promedio-traslape/"
                        f"s2[{_firma(coef)}]/v1")
        self._cache, self._todas, self._lock = {}, {}, threading.Lock()

    def escenas(self, geobox, anio, ventana, nubes_max, escenas_max):
        import sys
        if int(anio) not in ANIOS:
            sys.exit(f"El mosaico {TRIMESTRE} no tiene {anio} (hay {ANIOS.start}-{ANIOS.stop - 1}).")
        teselas = teselas_en(geobox)
        self._todas[int(anio)] = teselas
        print(f"  {len(teselas)} teselas del mosaico {TRIMESTRE} {anio} a {self.res} m: {', '.join(teselas)}")
        return [item_tesela(int(anio), t) for t in teselas]

    def _teselas(self, anio, items):
        anio = int(anio)
        with self._lock:
            if anio not in self._cache:
                nombres = self._todas.get(anio) or sorted(it.id.rsplit("-", 1)[1] for it in items)
                self._cache.clear()          # un año a la vez en memoria
                self._cache[anio] = cargar_anio(anio, nombres, self.nivel, self.hilos, coef=self.coef)
            return self._cache[anio]

    def compuesto(self, items, geobox, anio=None):
        if anio is None:
            anio = int(items[0].id.split("-")[-2])
        todas = self._teselas(anio, items)
        usar = {it.id.rsplit("-", 1)[1] for it in items}
        return muestrear({t: v for t, v in todas.items() if t in usar}, geobox, self.res)


def registrar(registrar_fuente, **kw):
    """Deja el mosaico a cargo de 2017-2025 (lo llama el motor con --fuentes rapidas)."""
    registrar_fuente(FuenteMosaico(**kw), ANIOS)
