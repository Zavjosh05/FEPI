"""C-33: transiciones de uso del suelo con MapBiomas (matriz a resolución nativa y capas de la página).

Las pruebas sintéticas no necesitan datos; las del estado usan los recortes de
`calculadora/datos/edomex/mapbiomas/` (ignorados por git) y las salidas versionadas de
`resultados/validacion_mapbiomas/uso_suelo/`, y se saltan si faltan.
"""
import csv
import io
import json

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from conftest import RAIZ

CARPETA = RAIZ / "calculadora" / "datos" / "edomex" / "mapbiomas"
VALIDACION = RAIZ / "calculadora" / "resultados" / "validacion_mapbiomas"
USO = VALIDACION / "uso_suelo"
ANIOS = range(2010, 2026)


@pytest.fixture
def tm(monkeypatch):
    monkeypatch.syspath_prepend(str(RAIZ / "calculadora" / "src"))
    import transiciones_mapbiomas
    return transiciones_mapbiomas


@pytest.fixture(scope="module")
def salida():
    ruta = USO / "transiciones_uso.json"
    if not ruta.exists():
        pytest.skip("falta transiciones_uso.json (python src/transiciones_mapbiomas.py)")
    return json.loads(ruta.read_text(encoding="utf-8"))


def _recortes():
    if not all((CARPETA / f"mapbiomas_{a}.tif").exists() for a in ANIOS):
        pytest.skip("faltan los recortes de MapBiomas (datos/edomex/mapbiomas)")


# ---------------------------------------------------------------- agrupación

def test_agrupacion_cubre_la_leyenda_sin_repetir(tm):
    import fuente_mapbiomas as fm
    vistos = [c for _, cod in tm.USOS.values() for c in cod]
    assert len(vistos) == len(set(vistos))
    assert set(fm.LEYENDA) == set(vistos)
    assert set(tm.USOS[1][1]) == set(fm.BOSQUE)  # el bosque es el mismo de la validación
    assert tm.agrupar_uso(0) == 0
    assert tm.agrupar_uso(200) == tm.SIN_DATO


def test_codigos_presentes_tienen_uso_y_la_capa_da_el_mismo_uso(tm, salida):
    """Cada código del recorte tiene uso (no cae en «Sin dato») y el valor de la capa PNG que le da
    `fuente_mapbiomas.capa_pagina` se lleva al mismo uso."""
    import fuente_mapbiomas as fm
    from PIL import Image
    codigos = np.array([salida["codigos_presentes"]], dtype=np.uint8)
    assert (tm.agrupar_uso(codigos) != tm.SIN_DATO).all()
    png = fm.capa_pagina(codigos, np.ones(codigos.shape, dtype=bool))
    valores = np.array(Image.open(io.BytesIO(png)))
    assert (tm.uso_de_capa(valores) == tm.agrupar_uso(codigos)).all()
    assert salida["capas"]["exacta"] is True
    assert not set(salida["codigos_presentes"]) & set(tm.CODIGOS_AMBIGUOS_CAPA)
    assert {int(k) for k in salida["capas"]["uso_de_valor"]} >= {int(k) for k in fm.VALORES_CAPA}


def test_capa_publicada_coincide_con_el_raster(tm):
    """La capa PNG de 2025 llevada a uso = el recorte llevado a la malla de 90 m y agrupado."""
    _recortes()
    import fuente_mapbiomas as fm
    from PIL import Image
    meta = json.loads((VALIDACION / "malla.json").read_text(encoding="utf-8"))
    malla = fm.a_malla(CARPETA / "mapbiomas_2025.tif", meta["malla"])
    capa = np.array(Image.open(VALIDACION / "capas" / "mapbiomas_2025.png"))
    # el borde donde el recorte no tiene dato pero sí hay municipio sale como «no observado» (10)
    borde = (capa > 0) & (malla == 0)
    assert (capa[borde] == 10).all() and borde.sum() < 1000
    dentro = (capa > 0) & (malla > 0)
    assert (tm.uso_de_capa(capa)[dentro] == tm.agrupar_uso(malla)[dentro]).all()


# ---------------------------------------------------------------- ráster sintético

def _tif(ruta, datos, transform):
    perfil = {"driver": "GTiff", "dtype": "uint8", "count": 1, "nodata": 0, "crs": "EPSG:4326",
              "transform": transform, "width": datos.shape[1], "height": datos.shape[0]}
    with rasterio.open(ruta, "w", **perfil) as dst:
        dst.write(datos, 1)


def test_par_sintetico(tm, tmp_path):
    """3 × 4 píxeles en grados: un píxel de bosque pasa a agrícola, otro de pastizal a bosque, otro
    de agrícola a urbano; el 0 queda fuera. Las ha salen del área de cada fila en el elipsoide."""
    tr = from_origin(-99.5, 19.5, 0.01, 0.01)
    a = np.array([[88, 88, 15, 0],
                  [89, 19, 19, 24],
                  [33, 25, 9, 45]], dtype=np.uint8)
    b = np.array([[88, 19, 88, 0],
                  [89, 24, 19, 24],
                  [33, 25, 11, 15]], dtype=np.uint8)
    _tif(tmp_path / "mapbiomas_2020.tif", a, tr)
    _tif(tmp_path / "mapbiomas_2021.tif", b, tr)
    datos = tm.generar(tmp_path, tmp_path / "salida", [2020, 2021], municipios=False, cuadre=False)
    fila = tm.area_fila_elipsoide(tr, 3)
    m = np.array(datos["transiciones"]["2020_2021"])
    u = {n: i for i, (n, _) in enumerate(tm.USOS.values())}
    assert m[u["Bosque"], u["Bosque"]] == pytest.approx(fila[0] + fila[1], abs=0.01)
    assert m[u["Bosque"], u["Agrícola"]] == pytest.approx(fila[0], abs=0.01)
    assert m[u["Pastizal"], u["Bosque"]] == pytest.approx(fila[0], abs=0.01)
    assert m[u["Agrícola"], u["Urbano e infraestructura"]] == pytest.approx(fila[1], abs=0.01)
    assert m[u["Matorral y otra vegetación"], u["Matorral y otra vegetación"]] == pytest.approx(fila[2], abs=0.01)
    assert m[u["Pastizal"], u["Pastizal"]] == pytest.approx(fila[2], abs=0.01)  # 45 → 15
    assert m.sum() == pytest.approx(3 * fila[0] + 4 * fila[1] + 4 * fila[2], abs=0.05)
    assert datos["total_ha"] == pytest.approx(m.sum(), abs=0.05)
    assert 100 < fila[0] < 130  # un píxel de 0.01° a 19.5° de latitud: ~1.05 km × 1.11 km


def test_area_elipsoide_cuadra_con_la_superficie_de_la_tierra(tm):
    """Toda la Tierra en una malla de 1° × 1°: 510,065,622 km² en WGS84."""
    fila = tm.area_fila_elipsoide(from_origin(-180, 90, 1, 1), 180)
    assert fila.sum() * 360 / 100 == pytest.approx(510065621.7, rel=1e-7)


# ---------------------------------------------------------------- matrices del estado

def test_filas_y_columnas_suman_el_area_de_cada_uso(salida):
    area = {int(a): np.array(v) for a, v in salida["area_ha"].items()}
    assert len(salida["transiciones"]) == 120
    for par, m in salida["transiciones"].items():
        i, j = map(int, par.split("_"))
        m = np.array(m)
        assert np.allclose(m.sum(axis=1), area[i], atol=0.1), par
        assert np.allclose(m.sum(axis=0), area[j], atol=0.1), par
        # diagonal + fuera de diagonal = área total, la misma en todos los pares
        assert np.trace(m) + (m.sum() - np.trace(m)) == pytest.approx(salida["total_ha"], abs=0.5)


def test_area_por_anio_cuadra_con_la_plataforma(salida):
    """El bosque de la matriz contra el de la plataforma (`bosque_por_anio.csv`): menos de 0.01 %."""
    with open(VALIDACION / "bosque_por_anio.csv", encoding="utf-8") as f:
        ref = {r["anio"]: float(r["bosque_ha"]) for r in csv.DictReader(f)}
    for anio, ha in salida["area_ha"].items():
        assert ha[0] == pytest.approx(ref[anio], rel=1e-4), anio
    with open(USO / "cuadre_areas.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if float(r["ha_plataforma"]) > 1000:
                assert abs(float(r["dif_pct"])) < 0.05, r


def test_transiciones_cuadran_con_la_malla_de_90m(tm, salida):
    """Los pares de `transiciones.csv` (malla de 90 m, superficie común) llevados a usos difieren de
    la matriz nativa menos de 5 % en las celdas de más de 2,000 ha."""
    m90 = tm.leer_transiciones_malla90(VALIDACION / "transiciones.csv")
    assert len(m90) == 16
    for par, m in m90.items():
        nat = np.array(salida["transiciones"][par])
        grandes = m > 2000
        assert (np.abs(nat[grandes] - m[grandes]) / m[grandes] < 0.05).all(), par
        assert m.sum() == pytest.approx(nat.sum(), rel=0.002)  # superficie común contra estado


def test_municipios_suman_el_estado(salida):
    ruta = USO / "transiciones_uso_municipios.json"
    if not ruta.exists():
        pytest.skip("sin desglose municipal")
    mun = json.loads(ruta.read_text(encoding="utf-8"))
    assert len(mun["municipios"]) == 125
    assert mun["pares"][-1] == "2010_2025" and len(mun["pares"]) == 16
    for par in mun["pares"]:
        suma = np.sum([v for v in mun["ha"][par].values()], axis=0).reshape(mun["K"], mun["K"])
        estado = np.array(salida["transiciones"][par])
        assert suma.sum() + mun["fuera_de_municipios_ha"] == pytest.approx(estado.sum(), abs=5)
        assert np.allclose(suma, estado, atol=0.002 * estado.sum())
