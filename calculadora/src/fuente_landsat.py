#!/usr/bin/env python3
"""
Fuente Landsat de la Calculadora forestal (C-23): NDVI de noviembre-diciembre para 2010-2016
=============================================================================================

En Earth Search no hay Sentinel-2 L2A de noviembre-diciembre antes de 2017 sobre el Estado de
México (2017 y 2018 vienen de la colección vieja ``sentinel-2-l2a``; ``sentinel-2-c1-l2a`` empieza
en 2019). Para la serie 2010-2026 los años anteriores se miden con Landsat Collection 2 Level-2
(reflectancia de superficie, 30 m), leída sin cuenta desde el catálogo STAC de Microsoft
Planetary Computer (colección ``landsat-c2-l2``). Los archivos están en Azure y se leen con un
token SAS anónimo que da el propio Planetary Computer (no hace falta el paquete
``planetary-computer`` ni el bucket de USGS en AWS, que es de pago por el solicitante).

Compuesto (igual que el de Sentinel-2 del motor, ``prototipo_masa_forestal.compuesto_indice``):

- Escenas de la ventana del año (1-nov a 31-dic por defecto), con nubosidad de escena menor que
  ``nubes_max`` y solo de categoría T1 (geometría precisa; las T2 son pocas y suelen ser nubladas).
- Reflectancia = DN × 0.0000275 − 0.2 (escala y offset de C2, leídos de ``raster:bands`` si el
  catálogo los trae). Solo cuentan los DN del rango válido de USGS (7273-43636 = reflectancia 0-1).
- Máscara con QA_PIXEL: relleno (incluye los huecos del bandeo SLC-off de Landsat 7), nube
  dilatada, cirros, nube, sombra de nube y nieve. Con QA_RADSAT: saturación de las bandas roja o
  NIR, píxel perdido (ETM+) y oclusión del terreno (OLI).
- Bandas: TM y ETM+ rojo B3 y NIR B4; OLI/OLI-2 rojo B4 y NIR B5. En Planetary Computer las dos
  se llaman ``red`` y ``nir08`` en todos los sensores.
- NDVI por escena, armonizado a la escala de Sentinel-2 del motor (``ARMONIZACION``, por
  sensor), y mediana por píxel de todas las pasadas.

Malla: el compuesto se calcula en la malla nativa de Landsat (30 m, EPSG:32614, bordes en
múltiplos de 30 m + 15 m, la de todas las escenas del estado), así que no se remuestrea ninguna
escena. Luego se lleva a la malla pedida por **vecino más cercano** (cada píxel de 10 m toma el
valor del píxel de 30 m que contiene su centro). Se eligió en lugar de bilineal porque:
(1) Landsat no tiene información a 10 m; la bilineal inventa un gradiente y la orilla del bosque
dependería de la interpolación, no de lo observado; (2) cada píxel de 30 m pasa a 3 × 3 píxeles de
10 m, así que la superficie de bosque es la misma a 10 y a 30 m y el umbral armonizado a 30 m vale
igual a 10 m; (3) los huecos de nubes y SLC-off no se agrandan ni se rellenan con valores
mezclados; (4) el índice de cada píxel se calcula con aritmética exacta sobre la malla absoluta,
así que el resultado no depende de cómo se corte la zona en bloques. El costo es un borde en
escalones y un corrimiento de hasta 5 m, menor que el error de geolocalización de Landsat T1
(≤ 12 m).

Uso:
    from fuente_landsat import ndvi_landsat
    ndvi, meta = ndvi_landsat(2012, geobox)          # geobox de 10 m del motor
"""

from __future__ import annotations

import threading
import time
import warnings
from collections import Counter, defaultdict
from datetime import datetime, timezone

import numpy as np

# --------------------------------------------------------------------------
# Catálogo y parámetros
# --------------------------------------------------------------------------
STAC_PC = "https://planetarycomputer.microsoft.com/api/stac/v1"
COLECCION = "landsat-c2-l2"
URL_TOKEN = f"https://planetarycomputer.microsoft.com/api/sas/v1/token/{COLECCION}"
VENTANA = ("11-01", "12-31")   # misma ventana que VENTANA_COBERTURA del motor
NUBES_MAX = 60                 # % de nubes de la escena (eo:cloud_cover), como --nubes-max
CATEGORIAS = ("T1",)           # categoría de colección de USGS
ANIO_MIN_SENTINEL = 2017       # primer año con Sentinel-2 L2A de nov-dic en Earth Search

ESCALA_SR, OFFSET_SR = 2.75e-5, -0.2   # reflectancia de superficie, Collection 2 Level-2
DN_VALIDO = (7273, 43636)              # rango válido de USGS (reflectancia ~0 a 1)
RES_LANDSAT = 30
ANCLA_LANDSAT = 15                     # las mallas UTM de Landsat tienen bordes en 30·k + 15 m
CRS_LANDSAT = "EPSG:32614"             # todas las escenas que tocan el estado vienen en UTM 14N

SENSOR_DE_PLATAFORMA = {"landsat-4": "TM", "landsat-5": "TM", "landsat-7": "ETM+",
                        "landsat-8": "OLI", "landsat-9": "OLI"}
# Número de banda de cada sensor y nombre del asset en Planetary Computer
BANDAS_SENSOR = {"TM": {"red": "B3", "nir": "B4"},
                 "ETM+": {"red": "B3", "nir": "B4"},
                 "OLI": {"red": "B4", "nir": "B5"}}
ASSETS = {"red": "red", "nir": "nir08", "qa": "qa_pixel", "radsat": "qa_radsat"}

# QA_PIXEL (C2): bit 0 relleno, 1 nube dilatada, 2 cirros (solo OLI), 3 nube, 4 sombra, 5 nieve
QA_RELLENO, QA_NUBE_DILATADA, QA_CIRROS, QA_NUBE, QA_SOMBRA, QA_NIEVE = (1 << b for b in range(6))
# QA_RADSAT: saturación por banda (bit = banda - 1); 9 píxel perdido (TM/ETM+); 11 oclusión (OLI)
RADSAT_SENSOR = {"TM": (1 << 2) | (1 << 3) | (1 << 9),
                 "ETM+": (1 << 2) | (1 << 3) | (1 << 9),
                 "OLI": (1 << 3) | (1 << 4) | (1 << 11)}

# Roy et al. (2016, Remote Sensing of Environment 185:57-70, tabla 2, OLS de reflectancia de
# superficie): OLI = intercepto + pendiente × ETM+. Solo como referencia: la armonización que se
# usa es la de NDVI contra Sentinel-2 (abajo), medida en el piloto.
ROY_2016_ETM_A_OLI = {"red": (0.9047, 0.0061), "nir": (0.8462, 0.0412)}  # (pendiente, intercepto)

# Armonización con Sentinel-2 (piloto Amecameca-Tlalmanalco, zona forestal, compuestos nov-dic;
# ver resultados/verificacion/landsat_armonizacion/LEEME.md). Por sensor:
#   ndvi_s2 = UMBRAL_S2 + pendiente × (ndvi_landsat − umbral)
# «umbral» es el NDVI de Landsat que mejor reproduce la máscara de bosque de Sentinel-2 con 0.51
# y «pendiente» la de la regresión de eje mayor reducido (RMA) del NDVI de Sentinel-2 llevado a
# 30 m contra el de Landsat. Así el umbral 0.51 y el margen de cambio 0.10 del motor se aplican
# tal cual al NDVI armonizado. TM no coincide en el tiempo con Sentinel-2 ni con OLI; se le dan
# los valores de ETM+ (TM y ETM+ son casi idénticos en rojo y NIR) y se comprobó con 2010.
UMBRAL_S2 = 0.51
ARMONIZACION = {
    "OLI": {"pendiente": 1.0, "umbral": 0.51},
    "ETM+": {"pendiente": 1.0, "umbral": 0.51},
    "TM": {"pendiente": 1.0, "umbral": 0.51},
}


def usar_landsat(anio: int) -> bool:
    """True si el año se mide con Landsat (antes de que haya Sentinel-2 nov-dic en Earth Search)."""
    return anio < ANIO_MIN_SENTINEL


# ==========================================================================
# 1. Funciones puras (numpy o xarray; se prueban sin red)
# ==========================================================================
def sensor_de(plataforma) -> str:
    """'TM', 'ETM+' u 'OLI' a partir de la plataforma ('landsat-7') o de un item STAC."""
    if hasattr(plataforma, "properties"):
        plataforma = plataforma.properties.get("platform", "")
    p = str(plataforma).lower().replace("_", "-")
    if p in SENSOR_DE_PLATAFORMA:
        return SENSOR_DE_PLATAFORMA[p]
    raise ValueError(f"Plataforma Landsat desconocida: {plataforma!r}")


def bandas_de(sensor: str) -> dict:
    """Bandas roja y NIR del sensor: {'red': ('B3', 'red'), 'nir': ('B4', 'nir08')}."""
    return {k: (num, ASSETS[k]) for k, num in BANDAS_SENSOR[sensor].items()}


def reflectancia(dn, escala=ESCALA_SR, offset=OFFSET_SR):
    """Reflectancia de superficie float32; NaN fuera del rango válido de DN (incluye el 0 de relleno)."""
    dn = np.asarray(dn) if not hasattr(dn, "where") else dn
    r = dn.astype("float32") * np.float32(escala) + np.float32(offset)
    ok = (dn >= DN_VALIDO[0]) & (dn <= DN_VALIDO[1])
    return r.where(ok) if hasattr(r, "where") else np.where(ok, r, np.float32(np.nan))


def bits_qa(nieve: bool = True) -> int:
    """Bits de QA_PIXEL que invalidan el píxel."""
    b = QA_RELLENO | QA_NUBE_DILATADA | QA_CIRROS | QA_NUBE | QA_SOMBRA
    return b | QA_NIEVE if nieve else b


def mascara_valida(qa_pixel, qa_radsat, sensor: str, nieve: bool = True):
    """True donde el píxel sirve: sin relleno, nube, sombra, cirros, nieve (opcional) ni saturación
    de rojo o NIR. Funciona con arreglos numpy o xarray de enteros."""
    ok = (qa_pixel & bits_qa(nieve)) == 0
    if qa_radsat is not None:
        ok = ok & ((qa_radsat & RADSAT_SENSOR[sensor]) == 0)
    return ok


def ndvi(rojo, nir):
    with np.errstate(divide="ignore", invalid="ignore"):
        return (nir - rojo) / (nir + rojo)


def a_escala_sentinel(nd, sensor: str, coef: dict | None = None):
    """NDVI de Landsat del sensor -> escala del NDVI de Sentinel-2 del motor (ARMONIZACION)."""
    c = (coef or ARMONIZACION)[sensor]
    return np.float32(UMBRAL_S2) + np.float32(c["pendiente"]) * (nd - np.float32(c["umbral"]))


def etm_a_oli(rojo, nir):
    """Reflectancias ETM+ (o TM) a OLI con los coeficientes de Roy et al. (2016). Referencia."""
    (pr, ir), (pn, inn) = ROY_2016_ETM_A_OLI["red"], ROY_2016_ETM_A_OLI["nir"]
    return rojo * np.float32(pr) + np.float32(ir), nir * np.float32(pn) + np.float32(inn)


def ndvi_escena(rojo_dn, nir_dn, qa_pixel, qa_radsat, sensor, escala=ESCALA_SR, offset=OFFSET_SR,
                armonizar=True, nieve=True, coef=None):
    """NDVI de una pasada con la máscara aplicada (NaN donde no sirve); armonizado si se pide."""
    r, n = reflectancia(rojo_dn, escala, offset), reflectancia(nir_dn, escala, offset)
    nd = ndvi(r, n)
    ok = mascara_valida(qa_pixel, qa_radsat, sensor, nieve)
    nd = nd.where(ok) if hasattr(nd, "where") else np.where(ok, nd, np.float32(np.nan)).astype("float32")
    return a_escala_sentinel(nd, sensor, coef) if armonizar else nd


def mediana(pila: np.ndarray) -> np.ndarray:
    """Mediana por píxel ignorando NaN (pila: pasadas × filas × columnas). NaN si no hay ninguna."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmedian(pila, axis=0).astype("float32")


def malla_landsat(geobox):
    """Malla de 30 m alineada a la nativa de Landsat que cubre el geobox (mismo CRS EPSG:32614),
    y los índices (filas, columnas) del píxel de 30 m que contiene el centro de cada píxel del
    geobox. Aritmética sobre la malla absoluta: el resultado no depende del recorte."""
    from affine import Affine
    from odc.geo.geobox import GeoBox

    a = geobox.affine
    if str(geobox.crs) != CRS_LANDSAT or a.b != 0 or a.d != 0 or a.e >= 0:
        raise ValueError("malla_landsat espera un geobox norte-arriba en EPSG:32614")
    h, w = geobox.shape
    res, top, left = a.a, a.f, a.c
    xc = left + res * (np.arange(w) + 0.5)
    yc = top - res * (np.arange(h) + 0.5)
    x0 = np.floor((left - ANCLA_LANDSAT) / RES_LANDSAT) * RES_LANDSAT + ANCLA_LANDSAT
    y0 = np.ceil((top - ANCLA_LANDSAT) / RES_LANDSAT) * RES_LANDSAT + ANCLA_LANDSAT
    cols = np.floor(np.round((xc - x0) / RES_LANDSAT, 6)).astype(np.int64)
    filas = np.floor(np.round((y0 - yc) / RES_LANDSAT, 6)).astype(np.int64)
    gb30 = GeoBox((int(filas[-1]) + 1, int(cols[-1]) + 1),
                  Affine(RES_LANDSAT, 0, x0, 0, -RES_LANDSAT, y0), CRS_LANDSAT)
    return gb30, filas, cols


def a_malla(arr30: np.ndarray, filas: np.ndarray, cols: np.ndarray) -> np.ndarray:
    """Vecino más cercano de la malla de 30 m a la pedida (índices de malla_landsat)."""
    return arr30[np.ix_(filas, cols)]


# ==========================================================================
# 2. Catálogo y token (Planetary Computer, sin cuenta)
# ==========================================================================
class _Token:
    """Token SAS anónimo de la colección; se renueva 10 min antes de vencer."""

    def __init__(self):
        self._token, self._vence, self._lock = None, 0.0, threading.Lock()

    def actual(self) -> str:
        with self._lock:
            if self._token is None or time.time() > self._vence - 600:
                import requests
                for intento in range(3):
                    try:
                        r = requests.get(URL_TOKEN, timeout=60)
                        r.raise_for_status()
                        break
                    except requests.RequestException:
                        if intento == 2:
                            raise
                        time.sleep(2 * (intento + 1))
                d = r.json()
                self._token = d["token"]
                vence = d.get("msft:expiry", "")
                try:
                    self._vence = datetime.fromisoformat(vence.replace("Z", "+00:00")).timestamp()
                except ValueError:
                    self._vence = time.time() + 1800
            return self._token


_TOKEN = _Token()


def firmar_url(url: str) -> str:
    """Agrega el token SAS a una URL de Azure Blob (las demás pasan igual)."""
    if ".blob.core.windows.net" not in url or "sig=" in url:
        return url
    return f"{url}{'&' if '?' in url else '?'}{_TOKEN.actual()}"


def _configurar_lectura():
    """Mismos ajustes de GDAL que el motor (se pueden llamar en cualquier orden)."""
    from odc.stac import configure_rio
    configure_rio(cloud_defaults=True, aws={"aws_unsigned": True},
                  CPL_VSIL_CURL_CACHE_SIZE=str(1024 * 2**20),
                  GDAL_HTTP_CONNECTTIMEOUT="30", GDAL_HTTP_LOW_SPEED_TIME="60",
                  GDAL_HTTP_LOW_SPEED_LIMIT="1")


def buscar_landsat(geobox, anio, ventana=VENTANA, nubes_max=NUBES_MAX, plataformas=None,
                   categorias=CATEGORIAS):
    """Escenas Landsat C2 L2 de la ventana del año que tocan el geobox."""
    from pystac_client import Client
    from pystac_client.exceptions import APIError
    bbox = list(geobox.geographic_extent.boundingbox)
    for intento in range(3):
        try:
            cat = Client.open(STAC_PC, timeout=120)
            items = list(cat.search(collections=[COLECCION], bbox=bbox,
                                    datetime=f"{anio}-{ventana[0]}/{anio}-{ventana[1]}",
                                    query={"eo:cloud_cover": {"lt": nubes_max}}).items())
            break
        except APIError:
            if intento == 2:
                raise
            time.sleep(2 * (intento + 1))
    plataformas = set(plataformas or SENSOR_DE_PLATAFORMA)
    items = [it for it in items if it.properties.get("platform") in plataformas
             and (not categorias or it.properties.get("landsat:collection_category") in categorias)]
    return sorted(items, key=lambda it: (str(it.properties.get("datetime")), it.id))


def _pasadas(items):
    """Agrupa las escenas por pasada (misma plataforma, órbita WRS y día): las filas contiguas de
    una pasada son la misma toma y se unen en un solo corte, como groupby='solar_day'."""
    grupos = defaultdict(list)
    for it in items:
        p = it.properties
        grupos[(p.get("platform"), p.get("landsat:wrs_path"), str(p.get("datetime"))[:10])].append(it)
    return [grupos[k] for k in sorted(grupos, key=lambda k: (k[2], k[0], str(k[1])))]


def _escala(item, asset):
    rb = (item.assets[asset].extra_fields.get("raster:bands") or [{}])[0] if asset in item.assets else {}
    escala, offset = rb.get("scale"), rb.get("offset")
    return float(ESCALA_SR if escala is None else escala), float(OFFSET_SR if offset is None else offset)


def _huella(items, gb30, margen_m=1000):
    """Píxeles de la malla de 30 m dentro de la huella de la pasada, recortada `margen_m` metros
    (para no contar la orilla de la escena como hueco SLC-off)."""
    import geopandas as gpd
    from rasterio.features import rasterize
    from shapely.geometry import shape
    g = gpd.GeoSeries([shape(it.geometry) for it in items], crs="EPSG:4326").to_crs(CRS_LANDSAT)
    geom = g.union_all().buffer(-margen_m)
    if geom.is_empty:
        return np.zeros(gb30.shape, bool)
    return rasterize([(geom, 1)], out_shape=gb30.shape, transform=gb30.affine, fill=0,
                     dtype="uint8").astype(bool)


# ==========================================================================
# 3. Compuesto anual
# ==========================================================================
def ndvi_landsat(anio, geobox, ventana=VENTANA, nubes_max=NUBES_MAX, *, plataformas=None,
                 categorias=CATEGORIAS, armonizar=True, nieve=True, items=None, dentro=None,
                 coef=None, devolver_30m=False):
    """NDVI mediano de noviembre-diciembre (o `ventana`) de Landsat C2 L2 sobre `geobox`.

    - `geobox`: malla del motor (10 m, EPSG:32614) o cualquiera en EPSG:32614 norte-arriba.
    - `armonizar`: NDVI llevado a la escala de Sentinel-2 del motor (ARMONIZACION), de modo que
      el umbral 0.51 y el margen 0.10 se usan igual. Con False, NDVI de Landsat tal cual.
    - `plataformas`: p. ej. ['landsat-8'] para un solo sensor (None = todas).
    - `items`: escenas ya buscadas (para no repetir la búsqueda en cada bloque).
    - `dentro`: máscara booleana del geobox donde se cuenta el % sin dato (None = todo).
    - `devolver_30m`: además regresa el compuesto en la malla de 30 m (meta['ndvi_30m'], meta['malla_30m']).

    Regresa (ndvi float32 con la forma del geobox y NaN sin dato, metadatos).
    """
    import dask
    import xarray as xr
    from odc.stac import load

    gb30, filas, cols = malla_landsat(geobox)
    if items is None:
        items = buscar_landsat(geobox, anio, ventana, nubes_max, plataformas, categorias)
    elif plataformas:
        items = [it for it in items if it.properties.get("platform") in set(plataformas)]
    meta = {"anio": anio, "ventana": list(ventana), "nubes_max": nubes_max,
            "categorias": list(categorias or []), "armonizado": bool(armonizar),
            "escenas": [{"id": it.id, "plataforma": it.properties.get("platform"),
                         "sensor": sensor_de(it), "fecha": str(it.properties.get("datetime"))[:10],
                         "nubes": it.properties.get("eo:cloud_cover"),
                         "categoria": it.properties.get("landsat:collection_category")} for it in items]}
    meta["sensores"] = dict(Counter(e["sensor"] for e in meta["escenas"]))
    meta["fechas"] = sorted({e["fecha"] for e in meta["escenas"]})
    if not items:
        meta.update(pasadas=0, pct_sin_dato=100.0, pct_huecos_slc=None, obs_validas_mediana=0)
        return np.full(geobox.shape, np.nan, dtype="float32"), meta

    usar_dask = max(gb30.shape) > 512
    ch = {"x": 1024, "y": 1024} if usar_dask else None
    cortes, huecos, info = [], [], []
    for its in _pasadas(items):
        sensor = sensor_de(its[0])
        escala, offset = _escala(its[0], ASSETS["red"])
        ds = load(its, bands=[ASSETS[k] for k in ("red", "nir", "qa", "radsat")], geobox=gb30,
                  groupby="solar_day", chunks=ch, resampling="nearest", fail_on_error=False,
                  patch_url=firmar_url)
        ds = ds.isel(time=0) if "time" in ds.dims else ds
        nd = ndvi_escena(ds[ASSETS["red"]], ds[ASSETS["nir"]], ds[ASSETS["qa"]], ds[ASSETS["radsat"]],
                         sensor, escala, offset, armonizar, nieve, coef)
        cortes.append(nd.astype("float32"))
        info.append({"sensor": sensor, "fecha": str(its[0].properties.get("datetime"))[:10],
                     "escenas": [it.id for it in its]})
        if sensor == "ETM+":
            hu = _huella(its, gb30)
            relleno = (ds[ASSETS["qa"]] & QA_RELLENO) != 0
            huecos.append((len(info) - 1, int(hu.sum()), relleno.where(xr.DataArray(hu, dims=("y", "x"))
                                                                       ).sum()))
    pila = xr.concat(cortes, dim="t")
    if usar_dask:
        pila = pila.chunk({"t": -1})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        med = pila.median("t", skipna=True)
        nobs = pila.notnull().sum("t")
        med, nobs, *sumas = dask.compute(med, nobs, *[s for *_, s in huecos])
    med30 = np.asarray(med.values if hasattr(med, "values") else med, dtype="float32")
    nobs30 = np.asarray(nobs.values if hasattr(nobs, "values") else nobs)

    out = a_malla(med30, filas, cols)
    sel = np.ones(geobox.shape, bool) if dentro is None else np.asarray(dentro, bool)
    n_sel = int(sel.sum())
    meta["pasadas"] = len(info)
    meta["pasadas_detalle"] = info
    meta["pct_sin_dato"] = round(100 * float(np.isnan(out[sel]).sum()) / n_sel, 3) if n_sel else None
    obs = a_malla(nobs30, filas, cols)[sel]
    meta["obs_validas_mediana"] = float(np.median(obs)) if obs.size else 0.0
    if huecos:
        detalle = []
        for (k, n_huella, _), s in zip(huecos, sumas):
            if n_huella:
                pct = 100 * float(np.asarray(s.values if hasattr(s, "values") else s)) / n_huella
                info[k]["pct_huecos_slc"] = round(pct, 2)
                detalle.append(pct)
        meta["pct_huecos_slc"] = round(float(np.mean(detalle)), 2) if detalle else None
    else:
        meta["pct_huecos_slc"] = None
    if devolver_30m:
        meta["ndvi_30m"], meta["malla_30m"] = med30, gb30
    return out, meta
