"""Reinicio de la cadena en los cambios de fuente (C-26). Sin red: datos sintéticos.

Al encadenar una serie larga (CF-DEV-08), un píxel solo cambia de clase si además su NDVI se mueve
0.10 o más. Con un sensor distinto, esa regla retiene el nivel de la fuente anterior. Con
`--reiniciar-cadena-en` el bosque de esos años es solo el umbral, las comparaciones que los cruzan
se marcan como no comparables y la tendencia no cuenta el salto entre tramos.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
import pytest
import rasterio

from conftest import RAIZ

sys.path.insert(0, str(RAIZ / "calculadora" / "src"))
import prototipo_masa_forestal as pm  # noqa: E402
from test_serie_16_anios import _malla_y_capas  # noqa: E402


def _ndvis_con_sesgo(anios, reinicio, n=16):
    """Media malla (filas de arriba) con NDVI 0.55 (bosque) hasta el año anterior al reinicio; desde
    ahí la nueva fuente lo mide 0.48: baja 0.07, menos que el margen, así que la cadena lo retiene
    como bosque aunque ya no pase el umbral. La otra mitad, sin bosque, sube a 0.53 (+0.08) y la
    cadena no la deja entrar."""
    ndvis = {}
    for a in anios:
        arr = np.full((n, n), 0.45, dtype="float32")
        arr[: n // 2] = 0.55 if a < reinicio else 0.48
        arr[n // 2:] = 0.45 if a < reinicio else 0.53
        ndvis[a] = arr
    return ndvis


def test_mascaras_serie_reinicia_en_el_anio_pedido():
    anios = [2015, 2016, 2017, 2018]
    nd = _ndvis_con_sesgo(anios, 2017)
    zona = np.ones((16, 16), dtype=bool)
    lista = [nd[a] for a in anios]

    sin = pm.mascaras_serie(lista, 0.51, 0.10, zona)
    con = pm.mascaras_serie(lista, 0.51, 0.10, zona, reinicios={2})

    # Sin reinicio, el nivel de 2015 se arrastra: la mitad de arriba sigue siendo bosque
    assert sin[2][:8].all() and not sin[2][8:].any()
    # Con reinicio, 2017 es solo el umbral (la nueva fuente) y 2018 se encadena desde ahí
    np.testing.assert_array_equal(con[2], pm.mascara_bosque(nd[2017], 0.51) & zona)
    np.testing.assert_array_equal(con[3], con[2])
    assert not con[2][:8].any() and con[2][8:].all()
    # Antes del reinicio, nada cambia
    for t in (0, 1):
        np.testing.assert_array_equal(con[t], sin[t])
    # Sin reinicios da exactamente lo de siempre
    for a, b in zip(sin, pm.mascaras_serie(lista, 0.51, 0.10, zona, reinicios=())):
        np.testing.assert_array_equal(a, b)


def test_tramos_cruces_y_pares_clave():
    anios = list(range(2010, 2026))
    assert pm.tramos_de(anios, [2013, 2017]) == [[2010, 2011, 2012], [2013, 2014, 2015, 2016],
                                                 list(range(2017, 2026))]
    assert pm.tramos_de([2023, 2024, 2025]) == [[2023, 2024, 2025]]
    assert pm.cruza_reinicio(2012, 2013, [2013, 2017]) == [2013]
    assert pm.cruza_reinicio(2010, 2025, [2013, 2017]) == [2013, 2017]
    assert pm.cruza_reinicio(2013, 2016, [2013, 2017]) == []   # empieza en el reinicio: misma fuente
    assert pm.cruza_reinicio(2017, 2025, [2013, 2017]) == []

    pares = {(anios[i], anios[j]) for i, j in pm.pares_clave(anios, [2013, 2017])}
    # Los de siempre, más el primer y el último año de cada tramo
    assert {(2010, 2012), (2013, 2016), (2017, 2025)} <= pares
    assert {(a, a + 1) for a in range(2010, 2025)} <= pares
    assert len(pares) == 22
    # Sin reinicios, igual que antes
    assert pm.pares_clave(anios) == pm.pares_clave(anios, ())


def test_pares_comparables_todo_par_del_mismo_tramo():
    """C-29: con `--pares comparables` se calcula todo par de años del mismo tramo de fuente (45 en 2010-2025),
    más los pares clave que cruzan un reinicio (no comparables). Sin reinicios, equivale a `todos`."""
    anios = list(range(2010, 2026))
    pares = {(anios[i], anios[j]) for i, j in pm.pares_comparables(anios, [2013, 2017])}
    mismos = {(a, b) for a, b in pares if not pm.cruza_reinicio(a, b, [2013, 2017])}
    assert len(mismos) == 3 + 6 + 36 == 45
    assert {(2011, 2012), (2014, 2016), (2018, 2023), (2019, 2025)} <= mismos
    cruzan = pares - mismos
    assert cruzan == {(2012, 2013), (2016, 2017), (2010, 2016), (2010, 2025)}
    assert set(pm.pares_clave(anios, [2013, 2017])) <= set(pm.pares_comparables(anios, [2013, 2017]))
    assert len(pares) == 49
    assert (2011, 2014) not in pares          # cruza un tramo y no es clave: no se calcula
    assert sorted(pm.pares_comparables(anios)) == sorted(pm._resolver_pares(anios, "todos"))   # sin reinicios
    assert pm._resolver_pares(anios, "comparables", [2013, 2017]) == pm.pares_comparables(anios, [2013, 2017])
    assert pm.pares_comparables([2023, 2024, 2025]) == [(0, 1), (0, 2), (1, 2)]


def test_tendencia_por_tramos_no_cuenta_el_salto():
    anios = [2010, 2011, 2012, 2013, 2014, 2015]
    valores = [100.0, 101.0, 102.0, 200.0, 201.0, 202.0]
    con, r2 = pm.tendencia(anios, valores, [0, 0, 0, 1, 1, 1])
    assert con == pytest.approx(1.0)
    assert r2 == pytest.approx(1.0)
    sin, _ = pm.tendencia(anios, valores)
    assert sin > 20  # una sola recta convierte el salto de fuente en tendencia
    # Con un solo tramo, la recta de siempre
    assert pm.tendencia(anios, valores, [0] * 6) == pm.tendencia(anios, valores)


def test_calcular_por_bloques_con_reinicio(tmp_path):
    anios = [2015, 2016, 2017, 2018]
    n = 16
    gb, capas, bloques, _, nombres, claves = _malla_y_capas(n)
    nd = _ndvis_con_sesgo(anios, 2017, n)

    def correr(reinicios, nombre):
        out = tmp_path / nombre
        out.mkdir()
        res = pm.calcular_por_bloques(
            gb, bloques, capas, leer_ndvi=lambda anio, b: (nd[anio][b.ventana], 1),
            leer_dnbr=lambda geom, fecha: None, incendios=[], nombres=nombres, anios=anios,
            umbral=0.51, margen=0.10, umbral_dnbr=pm.UMBRAL_DNBR, salida=out,
            firma={"test": nombre}, log=lambda *_: None, claves=claves, capas_serie=True,
            pares="clave", reinicios=reinicios)
        res.progreso.borrar()
        return res, out

    res, out = correr([2017], "con")
    sin_res, _ = correr([], "sin")
    assert res.reinicios == [2017] and sin_res.reinicios == []

    total = lambda r, col: float(r.balance[col].sum())  # noqa: E731
    # 2017 con reinicio = el bosque medido solo con el umbral ese año (igual al «sin encadenar»)
    tserie = pm.tabla_serie(res)
    todos = tserie[tserie["tipo_bosque"] == pm.TODOS].groupby("anio")[["bosque_ha", "bosque_sin_encadenar_ha",
                                                                        "cambio_neto_ha"]].sum(min_count=1)
    assert todos.loc[2017, "bosque_ha"] == pytest.approx(todos.loc[2017, "bosque_sin_encadenar_ha"])
    assert todos.loc[2017, "bosque_ha"] == pytest.approx(n * n / 2 * pm.HA_PIXEL)
    # Sin reinicio, la cadena arrastra el nivel de la fuente anterior
    assert total(sin_res.pares[(1, 2)], "bosque_actual_ha") == pytest.approx(n * n / 2 * pm.HA_PIXEL)
    assert total(sin_res.pares[(1, 2)], "cambio_neto_ha") == 0
    # El año de reinicio no tiene «cambio desde el año anterior»: junta dos fuentes
    assert pd.isna(todos.loc[2017, "cambio_neto_ha"])
    assert todos.loc[2018, "cambio_neto_ha"] == 0

    # Pares clave con el tramo 2017-2018 (que aquí coincide con su consecutivo)
    assert set(res.pares) == {(0, 1), (1, 2), (2, 3), (0, 3)}

    # anio_perdida.tif no registra como pérdida el cambio de fuente de 2017
    with rasterio.open(out / "anio_perdida.tif") as src:
        assert not (src.read(1) == 2017 - 2000).any()
    with rasterio.open(out / "bosque_por_anio.tif") as src:
        bits = src.read(1)
    esperado = pm.mascaras_serie([nd[a] for a in anios], 0.51, 0.10, np.ones((n, n), dtype=bool), {2})
    for t in range(len(anios)):
        np.testing.assert_array_equal(((bits >> np.uint8(t)) & np.uint8(1)).astype(bool), esperado[t])

    # Tendencia por tramos: 2015-2016 y 2017-2018 no cambian dentro de su tramo → pendiente 0
    ttend = pm.tabla_tendencia(tserie, [2017])
    tot = ttend[(ttend["unidad"] == "Total") & (ttend["tipo_bosque"] == pm.TODOS)].iloc[0]
    assert tot["tendencia_ha_anio"] == 0

    # Un año de reinicio fuera de la serie (o el primero) es un error
    for malo in ([2015], [2030]):
        with pytest.raises(ValueError):
            correr(malo, f"malo_{malo[0]}")


def test_union_oficial_gana_a_la_rapida():
    import mapa_interactivo as mi
    rapida = {"metodo": "rapida", "serie": True}
    oficial = {"metodo": "oficial", "serie": True}
    directa = {"metodo": "oficial", "serie": False}
    # En un mismo par, la oficial gana a la rápida, sin importar el orden de las carpetas
    assert mi.gana(oficial, rapida) and not mi.gana(rapida, oficial)
    # Entre iguales, la serie gana a la corrida directa (la regla anterior)
    assert mi.gana(oficial, directa) and not mi.gana(directa, oficial)
    # Una corrida directa a 10 m también gana a la serie rápida
    assert mi.gana(directa, rapida)

    assert mi.es_rapida({"fuentes": "rapidas"}) and not mi.es_rapida({"fuentes": "estandar"})
    assert not mi.es_rapida(None)
    # Fuentes por año: la oficial (o una directa) es Sentinel-2 a 10 m; la rápida, el mosaico Q4 a 20 m
    assert mi.fuentes_de(None, [2023])["2023"]["resolucion_m"] == 10
    rap = mi.fuentes_de({"fuentes": "rapidas", "anios": [2012, 2023]})
    assert rap["2023"]["sensor"] == "Sentinel-2 Q4" and rap["2012"]["grupo"] == "landsat"
