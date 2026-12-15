"""Fuente rápida (C-23): mosaico trimestral Q4 de Sentinel-2 y Landsat leído una vez por año.

Sin red: las lecturas se sustituyen por arreglos sintéticos.
"""
import sys

import numpy as np
import pytest

from conftest import RAIZ

sys.path.insert(0, str(RAIZ / "calculadora" / "src"))
import fuente_landsat as fl  # noqa: E402
import fuente_mosaico as fm  # noqa: E402


def _gb(x0, y0, w, h, res=10):
    from affine import Affine
    from odc.geo.geobox import GeoBox
    return GeoBox((h, w), Affine(res, 0, x0, 0, -res, y0), "EPSG:32614")


def test_c23_mosaico_ndvi_con_nodata_y_escala():
    b04 = np.array([[1000, -32768, 500, 0]], dtype="int16")
    b08 = np.array([[3000, 3000, -32768, 2000]], dtype="int16")
    nd = fm.ndvi_bandas(b04, b08)
    assert nd.dtype == np.float32
    np.testing.assert_allclose(nd[0, 0], 0.5, rtol=1e-6)
    assert np.isnan(nd[0, 1:]).all()          # nodata en cualquiera de las bandas y rojo no positivo


def test_c23_mosaico_armonizacion_lleva_el_umbral_a_0_51():
    c = {"pendiente": 1.2, "umbral": 0.6}
    np.testing.assert_allclose(fm.a_escala_sentinel(np.float32(0.6), c), 0.51, rtol=1e-6)
    np.testing.assert_allclose(fm.a_escala_sentinel(np.float32(0.7), c), 0.51 + 0.12, rtol=1e-5)
    # Los coeficientes del módulo van en la clave de los compuestos
    f = fm.FuenteMosaico()
    assert fm._firma() in f.calculo and f"{f.res}m" in f.calculo
    assert fm.nivel_a_res(0) == 20 and fm.nivel_a_res(1) == 40 and fm.nivel_a_res(None) == 10


def test_c23_mosaico_vecino_mas_cercano_y_traslape():
    # Tesela de 20 m con origen (1000, 5000) y valores = número de píxel
    arr = np.arange(16, dtype="float32").reshape(4, 4)
    gb = _gb(1000, 5000, 8, 8)                      # 8x8 de 10 m = 4x4 de 20 m
    out = fm.muestrear({"A": (1000, 5000, arr)}, gb, 20)
    np.testing.assert_array_equal(out, np.repeat(np.repeat(arr, 2, 0), 2, 1))
    # Fuera de la tesela: NaN
    out = fm.muestrear({"A": (1000, 5000, arr)}, _gb(1060, 5000, 4, 2), 20)
    assert np.isnan(out[:, 2:]).all() and not np.isnan(out[:, :2]).any()
    # Traslape: promedio de las teselas con dato; NaN de una no cuenta
    b = np.full((4, 4), 10, "float32")
    b[0, 0] = np.nan
    out = fm.muestrear({"A": (1000, 5000, arr), "B": (1000, 5000, b)}, gb, 20)
    assert out[0, 0] == 0                           # solo A tiene dato
    assert out[2, 2] == pytest.approx((arr[1, 1] + 10) / 2)


def test_c23_mosaico_por_bloques_da_lo_mismo_que_de_una_vez():
    rng = np.random.default_rng(1)
    teselas = {"A": (1000.0, 5000.0, rng.random((30, 30), dtype="float32")),
               "B": (1500.0, 5040.0, rng.random((30, 30), dtype="float32"))}
    total = fm.muestrear(teselas, _gb(990, 5030, 120, 90), 20)
    for r0, c0, h, w in [(0, 0, 37, 51), (37, 0, 53, 51), (0, 51, 90, 69)]:
        bloque = fm.muestrear(teselas, _gb(990 + 10 * c0, 5030 - 10 * r0, w, h), 20)
        np.testing.assert_array_equal(bloque, total[r0:r0 + h, c0:c0 + w])


def test_c23_mosaico_teselas_e_items_para_el_motor():
    import prototipo_masa_forestal as pm
    estado = _gb(330090, 2243380, 21215, 21211)
    assert fm.teselas_en(estado) == sorted(fm.TESELAS)
    assert fm.teselas_en(_gb(510000, 2050000, 100, 100)) == ["14QNF"]
    it = fm.item_tesela(2024, "14QMG")
    assert pm._tesela(it) == "14QMG" and pm._origen_10m(it) == (399960.0, 2200020.0)
    assert it.assets["red"].href.endswith("/2024/Q4/14QMG_0_0/B04.tif")
    assert it.assets["nir"].href.endswith("/2024/Q4/14QMG_0_0/B08.tif")
    # Escenas del motor: la huella de la tesela decide qué bloques la usan
    esc = pm.Escenas([fm.item_tesela(2024, t) for t in ("14QMG", "14QNG")], "EPSG:32614")
    assert [i.id for i in esc.en(_gb(450000, 2150000, 100, 100))] == ["s2-mosaico-q4-2024-14QMG"]


def test_c23_fuente_mosaico_baja_una_vez_por_anio_y_sirve_bloques(monkeypatch):
    llamadas = []
    rng = np.random.default_rng(2)
    datos = {t: (x0, y0, rng.random((5004, 5004), dtype="float32")) for t, (x0, y0) in fm.TESELAS.items()
             if t in ("14QMG", "14QNG")}

    def falso(anio, teselas, nivel, hilos, armonizar=True, coef=None, log=print):
        llamadas.append((anio, tuple(teselas)))
        return {t: datos[t] for t in teselas}
    monkeypatch.setattr(fm, "cargar_anio", falso)
    f = fm.FuenteMosaico()
    zona = _gb(499000, 2150000, 300, 200)           # cruza la costura 14QMG | 14QNG
    items = f.escenas(zona, 2024, ("11-01", "12-31"), 60, None)
    assert [i.id[-5:] for i in items] == ["14QMG", "14QNG"]
    total = f.compuesto(items, zona, 2024)
    izq = f.compuesto(items[:1], _gb(499000, 2150000, 90, 200), 2024)
    np.testing.assert_array_equal(izq, total[:, :90])
    assert llamadas == [(2024, ("14QMG", "14QNG"))]   # una sola descarga por año
    with pytest.raises(SystemExit):
        f.escenas(zona, 2026, ("11-01", "12-31"), 60, None)


def test_c23_juego_rapido_se_elige_solo_con_la_opcion(monkeypatch):
    import prototipo_masa_forestal as pm
    monkeypatch.setattr(pm, "FUENTES", dict(pm.FUENTES))
    monkeypatch.setattr(pm, "ANIOS_FUENTE", {})
    pm._cargar_fuentes_extra()
    assert pm.fuente_para(2020).nombre == pm.FUENTE_PREDETERMINADA.nombre
    assert type(pm.fuente_para(2012)) is fl.FuenteLandsat
    monkeypatch.setattr(pm, "FUENTES", dict(pm.FUENTES))
    monkeypatch.setattr(pm, "ANIOS_FUENTE", {})
    pm._cargar_fuentes_extra(juego="rapidas")
    assert all(pm.fuente_para(a).nombre == fm.FuenteMosaico.nombre for a in range(2017, 2026))
    assert all(type(pm.fuente_para(a)) is fl.FuenteLandsatRapida for a in range(2010, 2017))
    assert pm.fuente_para(2026).nombre == pm.FUENTE_PREDETERMINADA.nombre
    # Claves distintas de las del juego estándar: nunca se mezclan los compuestos
    assert fl.FuenteLandsatRapida.calculo != fl.FuenteLandsat.calculo


def test_c23_landsat_rapida_lee_una_vez_y_sirve_bloques_igual(monkeypatch):
    llamadas = []
    rng = np.random.default_rng(3)

    def falso(anio, geobox, **kw):
        llamadas.append(anio)
        gb30, filas, cols = fl.malla_landsat(geobox)
        arr = rng.random(gb30.shape, dtype="float32")
        return fl.a_malla(arr, filas, cols), {"pasadas": 1, "ndvi_30m": arr, "malla_30m": gb30}
    monkeypatch.setattr(fl, "ndvi_landsat", falso)
    monkeypatch.setattr(fl, "buscar_landsat", lambda *a, **k: [object()])
    monkeypatch.setattr(fl, "sensor_de", lambda it: "OLI")
    f = fl.FuenteLandsatRapida()
    zona = _gb(515180, 2130160, 200, 150)
    items = f.escenas(zona, 2014, ("11-01", "12-31"), 60, None)
    total = f.compuesto(items, zona, 2014)
    assert not np.isnan(total).any()
    for r0, c0, h, w in [(0, 0, 61, 77), (61, 77, 89, 123), (17, 130, 40, 70)]:
        b = f.compuesto(items, _gb(515180 + 10 * c0, 2130160 - 10 * r0, w, h), 2014)
        np.testing.assert_array_equal(b, total[r0:r0 + h, c0:c0 + w])
    assert llamadas == [2014]
