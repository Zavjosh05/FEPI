"""Compuestos anuales de NDVI guardados (C-23), sin red.

Una fuente inventada (escenas STAC sintéticas y un NDVI fijo en una malla de 10 m) sustituye a
Sentinel-2. Se prueba: la lectura por ventanas devuelve el arreglo original; parámetros, malla o
zona distintos dan error; un compuesto interrumpido se retoma por bloques; y `correr` da idéntico
sin caché, con el caché vacío (lo llena) y con el caché lleno, también leyendo una zona menor de
un compuesto más grande.
"""
from __future__ import annotations

import datetime as dt
import json
import sys

import numpy as np
import pandas as pd
import pytest
import rasterio

from conftest import RAIZ

SRC = RAIZ / "calculadora" / "src"
X0, Y0 = 450_000, 2_150_000   # esquina de la malla sintética (múltiplo de 10 m)
LADO = 1600                   # píxeles por lado de la malla sintética


@pytest.fixture()
def motor(monkeypatch):
    monkeypatch.syspath_prepend(str(SRC))
    import compuestos
    import prototipo_masa_forestal as pm
    monkeypatch.setattr(pm, "FUENTES", dict(pm.FUENTES))
    monkeypatch.setattr(pm, "ANIOS_FUENTE", {})
    return pm, compuestos


def _ndvi_sintetico(anio):
    rng = np.random.default_rng(anio)
    yy, xx = np.mgrid[0:LADO, 0:LADO]
    base = 0.35 + 0.45 * (np.sin(xx / 97.0) * np.cos(yy / 131.0) > -0.1) + rng.normal(0, 0.06, (LADO, LADO))
    if anio != 2023:
        cambia = rng.random((LADO, LADO)) < 0.08
        base = np.where(cambia, base + rng.normal(0, 0.2, (LADO, LADO)), base)
    base[rng.random((LADO, LADO)) < 0.01] = np.nan  # nubes en todas las escenas
    return base.astype("float32")


class FuenteInventada:
    """Fuente con la interfaz de FuenteSentinel2 que no lee nada de internet."""
    nombre = "prueba"
    calculo = "prueba/v1"

    def __init__(self, fallar_tras=None):
        self.ndvi = {a: _ndvi_sintetico(a) for a in (2023, 2024)}
        self.llamadas = 0
        self.fallar_tras = fallar_tras

    def escenas(self, geobox, anio, ventana, nubes_max, escenas_max):
        import geopandas as gpd
        import pystac
        from shapely.geometry import box, mapping
        items = []
        for i, (x, y) in enumerate([(X0, Y0), (X0 + 9_000, Y0 - 4_000)]):
            g = gpd.GeoSeries([box(x, y - 13_000, x + 13_000, y)], crs="EPSG:32614").to_crs(4326).iloc[0]
            it = pystac.Item(id=f"prueba_{anio}_{i}", geometry=mapping(g), bbox=list(g.bounds),
                             datetime=dt.datetime(anio, 11, 10 + i),
                             properties={"eo:cloud_cover": 5.0, "grid:code": f"MGRS-14QX{i}"})
            for b in ("red", "nir", "scl"):
                it.add_asset(b, pystac.Asset(href=f"https://ejemplo.invalid/{i}/{b}.tif",
                                             extra_fields={"proj:epsg": 32614, "proj:shape": [1300, 1300],
                                                           "proj:transform": [10, 0, x, 0, -10, y, 0, 0, 1]}))
            items.append(it)
        return items

    def compuesto(self, items, geobox, anio=None):
        self.llamadas += 1
        if self.fallar_tras is not None and self.llamadas > self.fallar_tras:
            raise ConnectionError("corte simulado")
        t = geobox.affine
        c0, r0 = int(round((t.c - X0) / 10)), int(round((Y0 - t.f) / 10))
        ny, nx = geobox.shape
        out = np.full((ny, nx), np.nan, dtype="float32")
        rr0, rr1, cc0, cc1 = max(r0, 0), min(r0 + ny, LADO), max(c0, 0), min(c0 + nx, LADO)
        if rr0 < rr1 and cc0 < cc1:
            out[rr0 - r0:rr1 - r0, cc0 - c0:cc1 - c0] = self.ndvi[anio][rr0:rr1, cc0:cc1]
        return out


def _aoi(c0, r0, c1, r1):
    import geopandas as gpd
    from shapely.geometry import Polygon
    # Un polígono no rectangular: así hay píxeles del bloque fuera de la zona
    x0, x1, y0, y1 = X0 + c0 * 10 + 3, X0 + c1 * 10 - 3, Y0 - r0 * 10 - 3, Y0 - r1 * 10 + 3
    pol = Polygon([(x0, y0), (x1, y0), (x1, (y0 + y1) / 2), ((x0 + x1) / 2, y1), (x0, y1)])
    return gpd.GeoDataFrame({"NOMGEO": ["zona"]}, geometry=[pol], crs="EPSG:32614")


def _generar(pm, carpeta, aoi, fuente, **kw):
    kw.setdefault("tam_bloque", 256)
    items = fuente.escenas(None, 2024, ("11-01", "12-31"), 60, None)
    return pm.generar_compuesto(aoi, 2024, carpeta, fuente=fuente, items=items, log=lambda *_: None, **kw)


def test_hu_7_compuesto_lectura_por_ventana_es_el_arreglo_original(motor, tmp_path):
    pm, cp = motor
    fuente = FuenteInventada()
    aoi = _aoi(40, 30, 1100, 900)
    comp = _generar(pm, tmp_path, aoi, fuente)
    gb = pm.geobox_de(aoi)
    assert comp.datos["estado"] == "completo" and comp.datos["bloques"]["total"] > 4
    dentro = pm.CapasVector(aoi).dentro(gb)
    esperado = fuente.compuesto(None, gb, 2024)
    vals, cub = comp.leer(0, gb.shape[0], 0, gb.shape[1])
    assert np.array_equal(cub, dentro)  # el recorte es exactamente la zona de interés
    assert np.array_equal(vals[dentro].view("uint32"), esperado[dentro].view("uint32"))  # mismos bits
    assert np.isnan(vals[~dentro]).all()
    # Ventanas sueltas, también las que se salen de la malla
    for r0, r1, c0, c1 in [(5, 77, 300, 511), (-20, 40, -7, 30), (800, 900, 1000, 1200)]:
        v, c = comp.leer(r0, r1, c0, c1)
        rr = np.arange(r0, r1)[:, None]
        cc = np.arange(c0, c1)[None, :]
        ok = (rr >= 0) & (rr < gb.shape[0]) & (cc >= 0) & (cc < gb.shape[1])
        assert not c[~ok].any()
        sub = (slice(max(r0, 0), r1), slice(max(c0, 0), c1))
        assert np.array_equal(v[ok].reshape(dentro[sub].shape), vals[sub], equal_nan=True)
    # El JSON guarda lo que cambia el resultado, la malla y las escenas
    datos = json.loads(comp.ruta_json.read_text(encoding="utf-8"))
    assert datos["parametros"]["fuente"] == "prueba" and datos["parametros"]["formato"] == "float32"
    assert datos["malla"]["transform"][:6] == list(gb.affine)[:6] and datos["escenas"]["n"] == 2
    assert [it.id for it in comp.items] == ["prueba_2024_0", "prueba_2024_1"]
    with rasterio.open(comp.ruta) as src:
        assert src.profile["tiled"] and src.profile["blockxsize"] == 512
        assert src.compression.name.lower() == "zstd" and src.nodata == cp.FUERA_F32


def test_hu_7_compuesto_int16_redondea_a_cuatro_decimales(motor, tmp_path):
    pm, cp = motor
    fuente = FuenteInventada()
    aoi = _aoi(0, 0, 600, 500)
    comp = _generar(pm, tmp_path, aoi, fuente, formato="int16")
    gb = pm.geobox_de(aoi)
    vals, cub = comp.leer(0, gb.shape[0], 0, gb.shape[1])
    esperado = fuente.compuesto(None, gb, 2024)
    assert np.array_equal(np.isnan(vals[cub]), np.isnan(esperado[cub]))
    assert np.nanmax(np.abs(vals[cub] - esperado[cub])) <= 0.5e-4 + 1e-7


def test_hu_7_compuesto_con_otros_parametros_da_error(motor, tmp_path):
    pm, cp = motor
    fuente = FuenteInventada()
    pm.registrar_fuente(fuente, [2024])
    _generar(pm, tmp_path, _aoi(0, 0, 400, 300), fuente)
    bien = pm.parametros_compuesto(fuente, 2024, ("11-01", "12-31"), 60, None)
    assert cp.abrir(tmp_path, 2024, bien) is not None
    for cambio in ({"nubes_max": 40.0}, {"ventana": ["09-01", "10-20"]}, {"escenas_max": 3},
                   {"formato": "int16"}, {"calculo": "prueba/v2"}):
        with pytest.raises(cp.ErrorCompuesto, match="otros parámetros"):
            cp.abrir(tmp_path, 2024, {**bien, **cambio})
    with pytest.raises(cp.ErrorCompuesto, match="otros parámetros"):
        _generar(pm, tmp_path, _aoi(0, 0, 400, 300), fuente, nubes_max=40)
    # Malla desfasada (5 m) o de otra resolución
    malla = cp.leer_json(tmp_path, 2024)["malla"]
    otra = json.loads(json.dumps(malla))
    otra["transform"][2] += 5
    with pytest.raises(cp.ErrorCompuesto, match="desfasada"):
        cp.desfase(malla, otra)
    otra = json.loads(json.dumps(malla))
    otra["transform"][0] = 20
    with pytest.raises(cp.ErrorCompuesto, match="no coincide"):
        cp.desfase(malla, otra)
    otra = json.loads(json.dumps(malla))
    otra["transform"][2] += 30
    otra["transform"][5] -= 70
    assert cp.desfase(malla, otra) == (7, 3)


def test_hu_7_compuesto_interrumpido_se_retoma_por_bloques(motor, monkeypatch, tmp_path):
    pm, cp = motor
    aoi = _aoi(20, 10, 1000, 800)
    completo = _generar(pm, tmp_path / "sin_corte", aoi, FuenteInventada())
    total = completo.datos["bloques"]["total"]
    cortada = FuenteInventada(fallar_tras=3)
    monkeypatch.setattr(pm, "ESPERA_REINTENTO_S", 0)
    with pytest.raises(cp.ErrorCompuesto, match="no se pudo leer el bloque"):
        _generar(pm, tmp_path / "con_corte", aoi, cortada)
    assert cortada.llamadas == 3 + pm.REINTENTOS_COMPUESTO  # el bloque que falla se reintentó
    datos = cp.leer_json(tmp_path / "con_corte", 2024)
    assert datos["estado"] == "incompleto" and len(datos["bloques"]["hechos"]) == 3
    params = pm.parametros_compuesto(cortada, 2024, ("11-01", "12-31"), 60, None)
    assert cp.abrir(tmp_path / "con_corte", 2024, params) is None  # a medias no se usa
    # Otra zona no puede retomar el compuesto a medias
    with pytest.raises(cp.ErrorCompuesto, match="a medias"):
        _generar(pm, tmp_path / "con_corte", _aoi(0, 0, 500, 500), FuenteInventada())
    retomada = FuenteInventada()
    comp = _generar(pm, tmp_path / "con_corte", aoi, retomada)
    assert retomada.llamadas == total - 3
    gb = pm.geobox_de(aoi)
    a, ca = completo.leer(0, gb.shape[0], 0, gb.shape[1])
    b, cb = comp.leer(0, gb.shape[0], 0, gb.shape[1])
    assert np.array_equal(ca, cb) and np.array_equal(a, b, equal_nan=True)
    assert comp.datos["pixeles"] == completo.datos["pixeles"]
    assert sorted(comp.datos["bloques"]["hechos"]) == sorted(completo.datos["bloques"]["hechos"])


class FuenteEstricta(FuenteInventada):
    """Como Sentinel-2: con estricto=False una escena que no se lee se omite (deja huecos);
    con estricto=True la falla es error. Falla en las llamadas de `fallas` (1, 2, ...)."""

    def __init__(self, fallas=()):
        super().__init__()
        self.fallas, self.estrictas = set(fallas), []

    def compuesto(self, items, geobox, anio=None, estricto=False):
        self.estrictas.append(estricto)
        out = super().compuesto(items, geobox, anio)
        if self.llamadas in self.fallas:
            if estricto:
                raise OSError("CURL error: Could not resolve host (simulado)")
            out[: out.shape[0] // 2] = np.nan  # la escena que no se leyó deja un hueco
        return out


def test_hu_7_compuesto_no_se_guarda_con_fallas_de_lectura(motor, monkeypatch, tmp_path):
    """Una falla de red al escribir un compuesto se reintenta; si persiste, el bloque no se guarda
    (queda pendiente para retomarlo). Nunca se guarda con huecos."""
    pm, cp = motor
    monkeypatch.setattr(pm, "ESPERA_REINTENTO_S", 0)
    aoi = _aoi(20, 10, 1000, 800)
    completo = _generar(pm, tmp_path / "bien", aoi, FuenteEstricta())
    gb = pm.geobox_de(aoi)
    ref, cref = completo.leer(0, gb.shape[0], 0, gb.shape[1])
    # Falla pasajera (llamada 2): se reintenta y el compuesto sale igual que sin fallas
    pasajera = FuenteEstricta(fallas={2})
    comp = _generar(pm, tmp_path / "pasajera", aoi, pasajera)
    assert all(pasajera.estrictas)  # al escribir siempre se lee sin tolerar fallas
    assert pasajera.llamadas == completo.datos["bloques"]["total"] + 1
    v, c = comp.leer(0, gb.shape[0], 0, gb.shape[1])
    assert np.array_equal(c, cref) and np.array_equal(v, ref, equal_nan=True)
    # Falla persistente en el tercer bloque: error, sin escribirlo; se retoma después
    persistente = FuenteEstricta(fallas={3, 4, 5})
    with pytest.raises(cp.ErrorCompuesto, match="No se guardó con huecos"):
        _generar(pm, tmp_path / "persistente", aoi, persistente)
    datos = cp.leer_json(tmp_path / "persistente", 2024)
    assert datos["estado"] == "incompleto" and len(datos["bloques"]["hechos"]) == 2
    comp = _generar(pm, tmp_path / "persistente", aoi, FuenteEstricta())
    v, c = comp.leer(0, gb.shape[0], 0, gb.shape[1])
    assert np.array_equal(c, cref) and np.array_equal(v, ref, equal_nan=True)
    # Sin --compuestos nada cambia: la fuente de Sentinel-2 sigue tolerando fallas por defecto
    import inspect
    assert inspect.signature(pm.compuesto_indice).parameters["estricto"].default is False
    assert inspect.signature(pm.FuenteSentinel2.compuesto).parameters["estricto"].default is False


def _correr(pm, monkeypatch, tmp_path, nombre, aoi, *extra, umbral="0.55"):
    ruta_aoi = tmp_path / f"aoi_{nombre}.gpkg"
    aoi.to_file(ruta_aoi)
    salida = tmp_path / nombre
    monkeypatch.setattr(sys, "argv", ["prototipo_masa_forestal.py", "correr", "--aoi", str(ruta_aoi),
                                      "--anio-base", "2023", "--anio", "2024", "--umbral-ndvi", umbral,
                                      "--unidades", str(ruta_aoi), "--campo-unidad", "NOMGEO",
                                      "--salida", str(salida), *extra])
    pm.main()
    return salida


def _iguales(pm, a, b, periodo="2023_2024"):
    pd.testing.assert_frame_equal(pd.read_csv(a / f"balance_{periodo}.csv"), pd.read_csv(b / f"balance_{periodo}.csv"))
    with rasterio.open(a / f"cambio_{periodo}.tif") as x, rasterio.open(b / f"cambio_{periodo}.tif") as y:
        assert np.array_equal(x.read(1), y.read(1))


def test_hu_7_correr_con_compuestos_da_identico(motor, monkeypatch, tmp_path, capsys):
    pm, cp = motor
    fuente = FuenteInventada()
    pm.registrar_fuente(fuente, [2023, 2024])
    monkeypatch.setattr(pm, "_configurar_lectura", lambda: None)
    aoi = _aoi(30, 20, 1450, 1300)
    cache = tmp_path / "compuestos"
    for modo in ([], ["--bloques", "--tam-bloque", "1024"]):
        sin = _correr(pm, monkeypatch, tmp_path, f"sin{len(modo)}", aoi, *modo)
        llamadas = fuente.llamadas
        vacio = _correr(pm, monkeypatch, tmp_path, f"vacio{len(modo)}", aoi, *modo, "--compuestos", str(cache))
        assert fuente.llamadas > llamadas or len(modo)  # la primera vez lo calcula y lo guarda
        llamadas = fuente.llamadas
        lleno = _correr(pm, monkeypatch, tmp_path, f"lleno{len(modo)}", aoi, *modo, "--compuestos", str(cache))
        assert fuente.llamadas == llamadas  # con el caché lleno no se calcula nada
        _iguales(pm, sin, vacio)
        _iguales(pm, sin, lleno)
        corrida = json.loads((lleno / "corrida_2023_2024.json").read_text(encoding="utf-8"))
        assert set(corrida["compuestos"]) == {"2023", "2024"}
    # Umbral automático: también idéntico
    sin = _correr(pm, monkeypatch, tmp_path, "auto_sin", aoi, umbral="auto")
    con = _correr(pm, monkeypatch, tmp_path, "auto_con", aoi, "--compuestos", str(cache), umbral="auto")
    _iguales(pm, sin, con)

    # Una zona menor dentro del compuesto lee su ventana (otra malla alineada): idéntico
    menor = _aoi(400, 333, 1100, 1010)
    sin = _correr(pm, monkeypatch, tmp_path, "menor_sin", menor)
    llamadas = fuente.llamadas
    con = _correr(pm, monkeypatch, tmp_path, "menor_con", menor, "--compuestos", str(cache))
    assert fuente.llamadas == llamadas
    _iguales(pm, sin, con)

    # Una zona que se sale del compuesto: error claro, no se mezcla
    fuera = _aoi(1300, 1200, 1590, 1590)
    with pytest.raises(SystemExit, match="no cubre"):
        _correr(pm, monkeypatch, tmp_path, "fuera", fuera, "--compuestos", str(cache))
    # Otros parámetros con la misma carpeta: error claro
    with pytest.raises(SystemExit, match="otros parámetros"):
        _correr(pm, monkeypatch, tmp_path, "nubes", aoi, "--compuestos", str(cache), "--nubes-max", "30")


def test_hu_7_compuesto_recortado_a_la_zona_forestal(motor, monkeypatch, tmp_path):
    import geopandas as gpd
    from shapely.geometry import box
    pm, cp = motor
    fuente = FuenteInventada()
    pm.registrar_fuente(fuente, [2023, 2024])
    monkeypatch.setattr(pm, "_configurar_lectura", lambda: None)
    aoi = _aoi(0, 0, 1200, 1100)
    usv = gpd.GeoDataFrame({"CLAVE": ["BQ", "TA", "SBC"]}, crs="EPSG:32614", geometry=[
        box(X0 + 1000, Y0 - 6000, X0 + 7000, Y0 - 500), box(X0 + 7000, Y0 - 9000, X0 + 11000, Y0 - 1000),
        box(X0 + 500, Y0 - 10500, X0 + 6000, Y0 - 6500)])
    ruta_usv = tmp_path / "usv.gpkg"
    usv.to_file(ruta_usv)
    cache = tmp_path / "zona"
    zf = ["--zona-forestal", str(ruta_usv), "--no-clasificar-destino"]
    sin = _correr(pm, monkeypatch, tmp_path, "zf_sin", aoi, *zf)
    con = _correr(pm, monkeypatch, tmp_path, "zf_con", aoi, *zf, "--compuestos", str(cache),
                  "--recorte-compuesto", "zona")
    lleno = _correr(pm, monkeypatch, tmp_path, "zf_lleno", aoi, *zf, "--compuestos", str(cache))
    _iguales(pm, sin, con)
    _iguales(pm, sin, lleno)
    datos = cp.leer_json(cache, 2024)
    assert datos["recorte"]["tipo"] == "zona" and datos["recorte"]["clases_forestales"] == pm.CLASES_FORESTALES
    zona_px = datos["pixeles"]["cubiertos"]
    assert 0 < zona_px < pm.CapasVector(aoi).dentro(pm.geobox_de(aoi)).sum() / 2
    # El umbral automático necesita toda la zona de interés; una zona forestal más amplia no está guardada
    with pytest.raises(SystemExit, match="umbral"):
        _correr(pm, monkeypatch, tmp_path, "zf_auto", aoi, *zf, "--compuestos", str(cache), umbral="auto")
    with pytest.raises(SystemExit, match="no cubre"):
        _correr(pm, monkeypatch, tmp_path, "zf_mas", aoi, *zf, "--clases-forestales", "^(B|S|T)",
                "--compuestos", str(cache))


def test_hu_7_salida_en_la_carpeta_de_compuestos_no_los_pisa(motor, monkeypatch, tmp_path):
    """Defecto corregido: con --salida igual a --compuestos y los índices guardados (lo de siempre sin
    --bloques), ndvi_<año>.tif de los índices pisaba el compuesto y la corrida salía en ceros sin avisar."""
    import hashlib
    pm, cp = motor
    fuente = FuenteInventada()
    pm.registrar_fuente(fuente, [2023, 2024])
    monkeypatch.setattr(pm, "_configurar_lectura", lambda: None)
    aoi = _aoi(30, 20, 1450, 1300)
    cache = tmp_path / "compuestos"
    ref = _correr(pm, monkeypatch, tmp_path, "ref", aoi, "--bloques", "--tam-bloque", "1024",
                  "--compuestos", str(cache))
    huella = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(cache.iterdir()) if p.is_file()}
    assert any(n.startswith("ndvi_") and n.endswith(".tif") for n in huella)

    for modo in ([], ["--bloques", "--tam-bloque", "1024", "--guardar-indices"]):
        with pytest.raises(SystemExit, match="misma carpeta"):
            _correr(pm, monkeypatch, tmp_path, "compuestos", aoi, *modo, "--compuestos", str(cache))
        actual = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(cache.iterdir()) if p.is_file()}
        assert actual == huella  # los compuestos quedan intactos y no se escribe nada

    # Sin guardar índices no hay choque de nombres: se permite y da lo mismo
    misma = _correr(pm, monkeypatch, tmp_path, "compuestos", aoi, "--bloques", "--tam-bloque", "1024",
                    "--compuestos", str(cache))
    _iguales(pm, ref, misma)
    assert float(pd.read_csv(misma / "balance_2023_2024.csv")["bosque_base_ha"].sum()) > 0
