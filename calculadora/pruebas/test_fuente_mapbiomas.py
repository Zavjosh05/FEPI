"""MapBiomas México: agrupación de la leyenda, recorte, superficie común, hectáreas y transiciones.

Sin red: un ráster sintético de 30 m en UTM 14N con bloques de 3 × 3 píxeles (una clase por celda
de 90 m) y dos municipios rectangulares.
"""
import csv

import geopandas as gpd
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box

from conftest import RAIZ

X0, Y0 = 90 * 4445, 90 * 23000  # esquina superior izquierda del estado, alineada a 90 m
FILAS, COLS = 4, 6              # celdas de 90 m del estado


@pytest.fixture
def fm(monkeypatch):
    monkeypatch.syspath_prepend(str(RAIZ / "calculadora" / "src"))
    import fuente_mapbiomas
    return fuente_mapbiomas


def _celdas_a_30m(celdas, margen=1):
    """Cada celda de 90 m → 3 × 3 píxeles; un margen de celdas con bosque fuera del estado."""
    grande = np.pad(celdas, margen, constant_values=88)
    return np.kron(grande, np.ones((3, 3), dtype=np.uint8)).astype(np.uint8)


def _escribir_tif(ruta, celdas, margen=1):
    datos = _celdas_a_30m(celdas, margen)
    perfil = {"driver": "GTiff", "dtype": "uint8", "count": 1, "crs": "EPSG:32614",
              "transform": from_origin(X0 - 90 * margen, Y0 + 90 * margen, 30, 30),
              "width": datos.shape[1], "height": datos.shape[0]}
    with rasterio.open(ruta, "w", **perfil) as dst:
        dst.write(datos, 1)
    return ruta


@pytest.fixture
def territorio(tmp_path):
    # el estado es el rectángulo sin la celda de la esquina inferior derecha
    estado = box(X0, Y0 - 90 * FILAS, X0 + 90 * COLS, Y0).difference(
        box(X0 + 90 * (COLS - 1), Y0 - 90 * FILAS, X0 + 90 * COLS, Y0 - 90 * (FILAS - 1)))
    gpd.GeoDataFrame({"NOMGEO": ["México"]}, geometry=[estado], crs="EPSG:32614").to_file(
        tmp_path / "estado.gpkg")
    mitad = X0 + 90 * 3
    gpd.GeoDataFrame({"NOM_MUN": ["Oeste", "Este"]},
                     geometry=[box(X0, Y0 - 90 * FILAS, mitad, Y0), box(mitad, Y0 - 90 * FILAS, X0 + 90 * COLS, Y0)],
                     crs="EPSG:32614").to_file(tmp_path / "municipios.gpkg")
    return tmp_path


def _anios():
    """Tres años; la celda (0, 0) no se observa en 2011 y sale de la superficie común."""
    a = np.array([[88, 88, 89, 15, 19, 24],
                  [88, 3, 5, 66, 45, 33],
                  [9, 9, 1, 11, 25, 34],
                  [88, 88, 88, 19, 19, 19]], dtype=np.uint8)
    b = a.copy()
    b[0, 0] = 27          # no observado
    b[1, 1] = 19          # bosque tropical húmedo → cultivo
    b[3, 3] = 88          # cultivo → bosque
    c = b.copy()
    c[0, 0] = 88
    c[2, 0] = 15          # plantación → pastizal
    return {2010: a, 2011: b, 2012: c}


def test_mapbiomas_agrupa_la_leyenda_en_las_clases_del_historico(fm):
    from historico import CLASES
    assert fm.CLASES == CLASES
    todos = [c for codigos in fm.GRUPOS.values() for c in codigos]
    assert len(todos) == len(set(todos)), "un código no puede ir en dos clases"
    assert set(todos) | {27} == set(fm.LEYENDA)
    assert fm.agrupar([88, 89, 3, 5, 1, 9]).tolist() == [2] * 6
    assert fm.agrupar([66, 45, 10, 15, 19, 36, 24, 25, 33, 34, 11, 27, 0]).tolist() == \
        [11, 11, 11, 11, 5, 5, 7, 8, 1, 9, 4, 0, 0]
    # bosque = formación boscosa natural; la plantación forestal es árbol pero no bosque
    assert fm.es_bosque([88, 89, 3, 5, 1, 9, 66]).tolist() == [True] * 5 + [False, False]
    assert fm.observado([27, 0, 88, 200]).tolist() == [False, False, True, False]


def test_mapbiomas_recorta_al_estado_y_pasa_a_la_malla_de_90_m(fm, territorio):
    mapas = _anios()
    _escribir_tif(territorio / "fuente_2010.tif", mapas[2010])
    fm.descargar(str(territorio / "fuente_{anio}.tif"), [2010], territorio / "recorte",
                 territorio / "estado.gpkg", borrar_origen=True)
    assert not (territorio / "fuente_2010.tif").exists()
    recorte = territorio / "recorte" / "mapbiomas_2010.tif"
    with rasterio.open(recorte) as src:
        assert src.dtypes[0] == "uint8" and src.compression.name.lower() == "deflate"
        datos = src.read(1)
    # solo la ventana del estado; la celda fuera del límite queda en 0
    assert datos.shape == (3 * FILAS, 3 * COLS) and (datos == 0).sum() == 9
    assert (datos == 88).sum() == 9 * (mapas[2010] == 88).sum()
    m = fm.malla(territorio / "estado.gpkg")
    assert (m["alto"], m["ancho"], m["izq"], m["arriba"]) == (FILAS, COLS, X0, Y0)
    esperado = mapas[2010].copy()
    esperado[-1, -1] = 0
    assert np.array_equal(fm.a_malla(recorte, m), esperado)
    nombres, mun = fm.unidades(m, territorio / "municipios.gpkg")
    assert nombres == ["Oeste", "Este"]
    assert mun[:, :3].tolist() == [[1] * 3] * FILAS and mun[:, 3:].tolist() == [[2] * 3] * FILAS


def test_mapbiomas_superficie_comun_y_hectareas_cuadran(fm):
    mapas = _anios()
    municipio = np.repeat([[1, 1, 1, 2, 2, 2]], FILAS, axis=0).astype(np.uint16)
    comun = fm.superficie_comun(mapas, municipio)
    assert comun.sum() == FILAS * COLS - 1 and not comun[0, 0]
    filas = fm.resumen(mapas, municipio, ["Oeste", "Este"], comun)
    ha = {(u, a, c): v for u, a, c, v in filas}
    for anio in mapas:
        # las clases suman la superficie común en cada año (0.81 ha por celda)
        total = sum(ha[("Estado de México", anio, c)] for c in fm.CLASES.values())
        assert total == pytest.approx(23 * 0.81)
        for clase in [*fm.CLASES.values(), "Bosque"]:
            assert ha[("Estado de México", anio, clase)] == pytest.approx(
                ha[("Oeste", anio, clase)] + ha[("Este", anio, clase)])
        tipos = sum(ha[("Estado de México", anio, t)] for t in fm.TIPOS_BOSQUE.values())
        assert tipos == pytest.approx(ha[("Estado de México", anio, "Bosque")])
        assert ha[("Estado de México", anio, "Bosque")] <= ha[("Estado de México", anio, "Árboles")]
    # 2010 sin la celda (0, 0): 88 ×5 + 89 + 3 + 5 + 1 = 9 celdas de bosque y 2 de plantación
    assert ha[("Estado de México", 2010, "Bosque")] == pytest.approx(9 * 0.81)
    assert ha[("Estado de México", 2010, "Árboles")] == pytest.approx(11 * 0.81)
    bosque = fm.bosque_por_anio(mapas, comun, zona=np.zeros_like(comun))
    assert [bosque[a]["bosque_ha"] for a in mapas] == pytest.approx([7.29, 7.29, 7.29])
    assert bosque[2010]["bosque_zona_forestal_ha"] == 0


def test_mapbiomas_transiciones_y_ruido(fm):
    mapas = _anios()
    municipio = np.ones((FILAS, COLS), dtype=np.uint16)
    comun = fm.superficie_comun(mapas, municipio)
    t = fm.transiciones(mapas[2010], mapas[2011], comun)
    assert sum(t.values()) == pytest.approx(23 * 0.81)
    assert t[("Bosque", "Cultivos")] == pytest.approx(0.81)
    assert t[("Cultivos", "Bosque")] == pytest.approx(0.81)
    assert ("Plantación forestal", "Plantación forestal") in t
    t2 = fm.transiciones(mapas[2011], mapas[2012], comun)
    assert t2[("Plantación forestal", "Pastizal y matorral")] == pytest.approx(0.81)
    r = fm.ruido(mapas, comun)
    assert [x["par"] for x in r] == ["2010_2011", "2011_2012"]
    assert r[0]["cambia_clase_pct"] == pytest.approx(round(100 * 2 / 23, 3))
    assert r[0]["cambia_bosque_pct"] == pytest.approx(round(100 * 2 / 23, 3))
    # plantación → pastizal cambia de clase (árboles → pastizal) pero no de bosque
    assert r[1]["cambia_clase_pct"] == pytest.approx(round(100 / 23, 3))
    assert r[1]["cambia_bosque_pct"] == 0


def test_mapbiomas_vegetacion_natural_por_clase_y_combinacion(fm):
    mapas = _anios()
    dentro = np.ones((FILAS, COLS), dtype=bool)
    v = fm.vegetacion_natural(mapas, dentro)
    clases = [c for k in fm.VEGETACION_NATURAL.values() for c in k]
    assert len(clases) == len(set(clases))
    for anio, fila in v.items():
        partes = sum(fila[k] for k in fm.VEGETACION_NATURAL)
        assert fila["vegetacion_natural_y_plantacion"] == pytest.approx(partes)
        orden = [fila[k] for k in fm.COMBINACIONES]
        assert orden == sorted(orden), "cada combinación incluye a la anterior"
    # 2010: 10 celdas de bosque (sin máscara común), 1 matorral, 1 sabana, 1 inundable, 2 plantación,
    # 0 herbácea; 15 pastizal cultivado no es vegetación natural
    f = v[2010]
    assert f["bosque"] == pytest.approx(10 * 0.81)
    assert f["bosque_matorral_herbacea_pastizal_inundable"] == pytest.approx(13 * 0.81)
    assert f["vegetacion_natural_y_plantacion"] == pytest.approx(15 * 0.81)
    assert v[2011]["no_observado"] == pytest.approx(0.81)


def test_mapbiomas_lee_la_serie_de_la_calculadora(fm, tmp_path):
    ruta = tmp_path / "serie.csv"
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["unidad", "anio", "tipo_bosque", "bosque_ha"])
        w.writerows([["A", 2010, "Todos", 10.5], ["A", 2010, "Coníferas", 7], ["B", 2010, "Todos", 4.5],
                     ["A", 2011, "Todos", 3]])
    assert fm.serie_calculadora(ruta) == {2010: 15.0, 2011: 3.0}


def test_mapbiomas_estadisticas_de_la_plataforma_sin_doble_conteo(fm, tmp_path):
    """Las ha de la plataforma traen el nivel 1 como suma de sus hijos: no se suma dos veces."""
    ha = {c: 0.0 for c in fm.CODIGOS}
    ha.update({88: 600.0, 89: 300.0, 3: 10.0, 5: 0.0, 1: 910.0, 66: 5.0, 45: 2.0, 11: 3.0, 10: 10.0,
               9: 1.0, 15: 70.0, 19: 400.0, 14: 470.0})
    v = fm.vegetacion_desde_estadisticas(ha)
    assert "bosque_sin_nivel_2" not in v and "vegetacion_herbacea_y_arbustiva" not in v
    assert v["bosque"] == 910.0
    assert v["bosque_matorral_herbacea_pastizal_inundable"] == 920.0
    assert v["vegetacion_natural_y_plantacion"] == 921.0
    ruta = tmp_path / "area.csv"
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["unidad", "geocode", "territorio_id", "anio", "superficie_territorio_ha", "total_ha",
                    *[f"ha_{c}" for c in fm.CODIGOS]])
        for u in ("Estado de México", "Acolman"):
            w.writerow([u, "15", "x", 2016, 1, 1, *[ha[c] for c in fm.CODIGOS]])
    serie = tmp_path / "serie.csv"
    with open(serie, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["unidad", "anio", "tipo_bosque", "bosque_ha"])
        w.writerow(["Acolman", 2016, "Todos", 12.5])
    fm.comparar_estadisticas(tmp_path / "salida", ruta, {"rapida": serie})
    with open(tmp_path / "salida" / "bosque_por_anio.csv", encoding="utf-8") as f:
        fila = next(csv.DictReader(f))
    assert float(fila["bosque_ha"]) == 910.0 and float(fila["arboles_con_plantacion_ha"]) == 911.0
    assert float(fila["calculadora_rapida_ha"]) == 12.5
    with open(tmp_path / "salida" / "bosque_por_municipio.csv", encoding="utf-8") as f:
        assert next(csv.DictReader(f)) == {"unidad": "Acolman", "anio": "2016", "bosque_mapbiomas_ha": "910.0",
                                           "calculadora_rapida_ha": "12.5", "bosque_templado_ha": "600.0",
                                           "bosque_tropical_seco_ha": "300.0", "bosque_tropical_humedo_ha": "10.0",
                                           "manglar_ha": "0.0", "superficie_territorio_ha": "1.0"}


def test_mapbiomas_capa_de_la_pagina_y_area_del_pixel(fm):
    from io import BytesIO
    from PIL import Image
    codigos = np.array([[88, 89, 3, 5], [9, 27, 19, 66]], dtype=np.uint8)
    dentro = np.array([[True, True, True, True], [True, True, True, False]])
    capa = np.array(Image.open(BytesIO(fm.capa_pagina(codigos, dentro))))
    assert capa.tolist() == [[12, 13, 14, 15], [2, 10, 5, 0]]
    assert set(np.unique(capa)) <= set(fm.VALORES_CAPA)
    # un píxel de 1″ × 1″ cerca del ecuador mide ~0.0955 ha
    t = from_origin(-99.0, 1 / 3600, 1 / 3600, 1 / 3600)
    assert fm._area_pixel_4326(t, 1)[0] == pytest.approx(0.0955, rel=2e-3)
