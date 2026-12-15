"""Fuente Landsat (C-23): escala, máscaras QA, bandas por sensor, mediana con huecos y malla.

Sin red, salvo la última prueba, que solo corre con CALCULADORA_RED=1.
"""
import os
import sys
import warnings
from types import SimpleNamespace

import numpy as np
import pytest

from conftest import RAIZ

sys.path.insert(0, str(RAIZ / "calculadora" / "src"))
import fuente_landsat as fl  # noqa: E402


def _gb(x0, y0, w, h, res=10):
    from affine import Affine
    from odc.geo.geobox import GeoBox
    return GeoBox((h, w), Affine(res, 0, x0, 0, -res, y0), "EPSG:32614")


def test_c23_reflectancia_con_escala_y_offset_de_c2():
    dn = np.array([0, 7272, 7273, 10000, 43636, 43637, 65535], dtype="uint16")
    r = fl.reflectancia(dn)
    assert r.dtype == np.float32
    assert np.isnan(r[[0, 1, 5, 6]]).all()                      # relleno y fuera del rango válido
    np.testing.assert_allclose(r[[2, 3, 4]], [7273 * 2.75e-5 - 0.2, 0.075, 43636 * 2.75e-5 - 0.2],
                               atol=1e-6)
    np.testing.assert_allclose(fl.reflectancia(np.array([20000]), 1e-4, 0.0), [2.0])  # otra escala


def test_c23_mascara_qa_pixel_y_radsat_con_bits_sinteticos():
    b = lambda *bits: sum(1 << x for x in bits)  # noqa: E731
    qa = np.array([b(6), b(6, 7), b(0), b(1), b(2), b(3), b(4), b(5), b(6, 8, 9)], dtype="uint16")
    cero = np.zeros_like(qa)
    ok = fl.mascara_valida(qa, cero, "OLI")
    #               claro agua  relleno dilat cirros nube sombra nieve claro+confianza
    assert ok.tolist() == [True, True, False, False, False, False, False, False, True]
    assert fl.mascara_valida(qa, cero, "OLI", nieve=False).tolist()[7] is True
    claro = np.full(5, b(6), dtype="uint16")
    rs = np.array([0, b(2), b(3), b(9), b(11)], dtype="uint16")
    # ETM+: B3 (rojo) y B4 (NIR) saturadas o píxel perdido invalidan; la oclusión es de OLI
    assert fl.mascara_valida(claro, rs, "ETM+").tolist() == [True, False, False, False, True]
    assert fl.mascara_valida(claro, rs, "TM").tolist() == [True, False, False, False, True]
    # OLI: B3 es el verde (no importa); B4 rojo, B5 NIR y la oclusión sí
    rs_oli = np.array([0, b(2), b(3), b(4), b(11)], dtype="uint16")
    assert fl.mascara_valida(claro, rs_oli, "OLI").tolist() == [True, True, False, False, False]


def test_c23_bandas_por_sensor():
    assert fl.sensor_de("landsat-5") == "TM"
    assert fl.sensor_de("landsat-7") == "ETM+"
    assert fl.sensor_de(SimpleNamespace(properties={"platform": "landsat-9"})) == "OLI"
    assert fl.bandas_de("TM") == {"red": ("B3", "red"), "nir": ("B4", "nir08")}
    assert fl.bandas_de("ETM+") == fl.bandas_de("TM")
    assert fl.bandas_de("OLI") == {"red": ("B4", "red"), "nir": ("B5", "nir08")}
    with pytest.raises(ValueError):
        fl.sensor_de("sentinel-2a")


def test_c23_ndvi_de_una_pasada_con_mascara_y_armonizacion():
    rojo = np.array([[10000, 10000], [0, 10000]], dtype="uint16")   # 0.075
    nir = np.array([[30000, 30000], [30000, 30000]], dtype="uint16")  # 0.625
    qa = np.array([[64, 1 << 3], [64, 64]], dtype="uint16")         # nube en (0, 1)
    nd = fl.ndvi_escena(rojo, nir, qa, np.zeros_like(qa), "OLI", armonizar=False)
    esperado = (0.625 - 0.075) / (0.625 + 0.075)
    np.testing.assert_allclose(nd[0, 0], esperado, rtol=1e-5)
    assert np.isnan(nd[0, 1]) and np.isnan(nd[1, 0])
    coef = {"OLI": {"pendiente": 2.0, "umbral": 0.5}}
    arm = fl.ndvi_escena(rojo, nir, qa, np.zeros_like(qa), "OLI", armonizar=True, coef=coef)
    np.testing.assert_allclose(arm[0, 0], fl.UMBRAL_S2 + 2.0 * (esperado - 0.5), rtol=1e-5)
    # El umbral armonizado de cada sensor cae en 0.51 de Sentinel-2
    for s, c in fl.ARMONIZACION.items():
        np.testing.assert_allclose(fl.a_escala_sentinel(np.float32(c["umbral"]), s), fl.UMBRAL_S2, atol=1e-6)


def test_c23_mediana_con_huecos_slc_off():
    pila = np.full((3, 4, 6), np.nan, dtype="float32")
    pila[0] = 0.6
    pila[1] = 0.8
    pila[2] = 0.7
    pila[0, :, 1] = np.nan          # franjas sin dato distintas en cada pasada (bandeo SLC-off)
    pila[1, :, 2] = np.nan
    pila[:, :, 5] = np.nan          # columna sin ninguna observación
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        med = fl.mediana(pila)
    assert med.dtype == np.float32
    np.testing.assert_allclose(med[:, 0], 0.7)
    np.testing.assert_allclose(med[:, 1], 0.75)    # solo 0.8 y 0.7
    np.testing.assert_allclose(med[:, 2], 0.65)    # solo 0.6 y 0.7
    assert np.isnan(med[:, 5]).all()


def test_c23_malla_de_30m_alineada_y_vecino_mas_cercano():
    gb = _gb(515180, 2130160, 31, 20)
    gb30, filas, cols = fl.malla_landsat(gb)
    a = gb30.affine
    assert (a.a, a.e) == (30, -30)
    assert (a.c - 15) % 30 == 0 and (a.f - 15) % 30 == 0            # malla nativa de Landsat
    assert a.c <= gb.affine.c and a.f >= gb.affine.f                 # cubre el geobox
    # El centro de cada píxel de 10 m cae dentro (o en el borde izquierdo/superior) de su píxel de 30 m
    xc = gb.affine.c + 10 * (np.arange(31) + 0.5)
    assert ((xc >= a.c + 30 * cols) & (xc <= a.c + 30 * (cols + 1))).all()
    # Cada píxel de 30 m interior se reparte en exactamente 3 columnas y 3 filas de 10 m
    _, n = np.unique(cols, return_counts=True)
    assert (n[1:-1] == 3).all()
    arr30 = np.arange(gb30.shape[0] * gb30.shape[1], dtype="float32").reshape(gb30.shape)
    out = fl.a_malla(arr30, filas, cols)
    assert out.shape == gb.shape
    # No depende del recorte: un sub-geobox desplazado da los mismos píxeles absolutos de 30 m
    sub = _gb(515180 + 70, 2130160 - 40, 20, 10)
    gbs, fs, cs = fl.malla_landsat(sub)
    dx = round((gbs.affine.c - a.c) / 30)
    dy = round((a.f - gbs.affine.f) / 30)
    np.testing.assert_array_equal(cs + dx, cols[7:27])
    np.testing.assert_array_equal(fs + dy, filas[4:14])
    with pytest.raises(ValueError):
        from affine import Affine
        from odc.geo.geobox import GeoBox
        fl.malla_landsat(GeoBox((5, 5), Affine(10, 0, 0, 0, -10, 0), "EPSG:4326"))


def test_c23_firma_solo_urls_de_azure(monkeypatch):
    monkeypatch.setattr(fl._TOKEN, "actual", lambda: "st=1&sig=abc")
    url = "https://landsateuwest.blob.core.windows.net/landsat-c2/x_SR_B4.TIF"
    assert fl.firmar_url(url) == url + "?st=1&sig=abc"
    assert fl.firmar_url(url + "?st=1&sig=abc") == url + "?st=1&sig=abc"
    otra = "https://e84-earth-search.s3.amazonaws.com/x.tif"
    assert fl.firmar_url(otra) == otra


def test_c23_pasadas_agrupan_filas_del_mismo_dia_y_sin_escenas_da_nan():
    def it(plat, path, fecha, i):
        return SimpleNamespace(id=i, properties={"platform": plat, "landsat:wrs_path": path,
                                                 "datetime": f"{fecha}T17:00:00Z"})
    items = [it("landsat-7", "026", "2012-11-01", "a"), it("landsat-7", "026", "2012-11-01", "b"),
             it("landsat-7", "027", "2012-11-08", "c"), it("landsat-8", "026", "2013-11-01", "d")]
    grupos = fl._pasadas(items)
    assert [[x.id for x in g] for g in grupos] == [["a", "b"], ["c"], ["d"]]
    nd, meta = fl.ndvi_landsat(2012, _gb(515180, 2130160, 9, 6), items=[])
    assert nd.shape == (6, 9) and np.isnan(nd).all()
    assert meta["pasadas"] == 0 and meta["pct_sin_dato"] == 100.0
    assert fl.usar_landsat(2016) and not fl.usar_landsat(2017)


@pytest.mark.skipif(os.environ.get("CALCULADORA_RED") != "1", reason="usa la red (CALCULADORA_RED=1)")
def test_c23_red_compuesto_2012_solo_landsat_7_en_el_piloto():
    gb = _gb(515180, 2130160, 300, 300)  # 3 × 3 km en Amecameca
    nd, meta = fl.ndvi_landsat(2012, gb)
    assert meta["sensores"] == {"ETM+": meta["pasadas"]} and meta["pasadas"] >= 2
    assert meta["pct_huecos_slc"] is not None
    assert np.isfinite(nd).mean() > 0.9 and -1 <= np.nanmin(nd) and np.nanmax(nd) <= 1.5


def _item(i, plat="landsat-7", path="026", row="047", nubes=10.0, fecha="2014-11-10"):
    return SimpleNamespace(id=i, properties={"platform": plat, "landsat:wrs_path": path, "landsat:wrs_row": row,
                                             "eo:cloud_cover": nubes, "datetime": f"{fecha}T17:00:00Z"})


def test_c23_escenas_max_por_cuadro_wrs():
    items = [_item("a", nubes=30), _item("b", nubes=5), _item("c", nubes=12),
             _item("d", row="046", nubes=50), _item("e", row="046", nubes=40)]
    assert [x.id for x in fl.limitar_por_escena_wrs(items, 2)] == ["b", "c", "d", "e"]
    assert [x.id for x in fl.limitar_por_escena_wrs(items, 1)] == ["b", "e"]   # conserva el orden
    assert fl.limitar_por_escena_wrs(items, None) is items


def test_c23_fuente_cumple_la_interfaz_del_motor_y_se_registra_para_2010_2016(monkeypatch):
    f = fl.FuenteLandsat()
    assert f.nombre == "landsat-c2-l2"
    # La clave de los compuestos guardados cambia si cambian los coeficientes de armonización
    for s, c in fl.ARMONIZACION.items():
        assert f"{s}:{c['pendiente']:.4f}:{c['umbral']:.4f}" in f.calculo
    registradas = {}
    fl.registrar(lambda fuente, anios: registradas.update({a: fuente.nombre for a in anios}))
    assert sorted(registradas) == list(range(2010, 2017))

    # El motor la carga sola (_cargar_fuentes_extra) y le da 2010-2016; 2017 sigue en Sentinel-2
    import prototipo_masa_forestal as pm
    monkeypatch.setattr(pm, "FUENTES", dict(pm.FUENTES))
    monkeypatch.setattr(pm, "ANIOS_FUENTE", {})
    pm._cargar_fuentes_extra()
    assert pm.fuente_para(2010).nombre == pm.fuente_para(2016).nombre == "landsat-c2-l2"
    assert pm.fuente_para(2017).nombre == pm.FUENTE_PREDETERMINADA.nombre
    p = pm.parametros_compuesto(pm.fuente_para(2014), 2014, ("11-01", "12-31"), 60, None)
    assert p["fuente"] == "landsat-c2-l2" and p["calculo"] == f.calculo

    # compuesto(items, geobox, anio): la fuente pasa las escenas tal cual y avisa de las lecturas fallidas
    visto = {}

    def falso(anio, geobox, **kw):
        visto.update(kw, anio=anio)
        return np.zeros(geobox.shape, "float32"), {"pasadas": 0}
    monkeypatch.setattr(fl, "ndvi_landsat", falso)
    gb = _gb(515180, 2130160, 9, 6)
    nd = f.compuesto(["x"], gb, 2014)
    assert nd.shape == (6, 9) and visto["items"] == ["x"] and visto["fallar_lectura"] is True
    assert visto["nieve"] is (not fl.NIEVE_ES_DATO) and f.ultimo_meta == {"pasadas": 0}
