"""Revisión del 14-dic-2026 (observaciones 27 a 33): superficie que no es bosque, superficie estatal,
superficie común y ruido del histórico, tendencias con poca base y aclaraciones de la página."""
import json
from itertools import combinations

import numpy as np
import pytest
from playwright.sync_api import expect

from conftest import DATOS, RAIZ, SERIE, bosque_por_anio, esperar_lista, miles, pestana


def _leer(ruta):
    return json.loads((DATOS / ruta).read_text(encoding="utf-8"))


@pytest.fixture
def src(monkeypatch):
    monkeypatch.syspath_prepend(str(RAIZ / "calculadora" / "src"))


def test_hu_7_4_grupo_uso_separa_el_otro_uso(src):
    from mapa_interactivo import grupo_uso
    casos = {"BQ": 1, "VSA/SBC": 1, "MC": 1, "TA": 2, "RAS": 2, "HA": 2, "PI": 3, "AH": 4,
             "VSa/BQ": 5, "VSh/SBC": 5, "H2O": 6, "PH": 7, "VW": 7, "VT": 7, "DV": 8, "ADV": 8, "": 0, None: 0}
    assert {k: grupo_uso(k) for k in casos} == casos


def test_hu_7_4_contar_uso_parte_la_zona_por_copa_cada_anio(src):
    from mapa_interactivo import RESUMEN_USO, contar_uso
    claves = [c for c, *_ in RESUMEN_USO]
    grupo = np.array([1, 1, 1, 2, 5, 0, 6])
    unidad = np.array([1, 1, 2, 2, 1, 1, 0])
    bits = np.array([0b01, 0b10, 0b11, 0, 0, 0, 0], dtype=np.uint8)
    c = contar_uso(grupo, unidad, bits, 2, 2)
    assert c.shape == (3, 2, len(RESUMEN_USO))
    con, sin = claves.index("zona_con_copa"), claves.index("zona_sin_copa")
    assert c[1, 0, con] == 1 and c[1, 0, sin] == 1 and c[2, 0, con] == 1
    assert c[1, 1, con] == 1 and c[1, 1, sin] == 1
    assert c[1, 0, claves.index("veg_secundaria")] == 1 and c[1, 0, claves.index("sin_clave")] == 1
    assert c[0, 0, claves.index("agua")] == 1  # fuera de las unidades
    assert (c.sum(axis=2) == np.array([[1, 1], [4, 4], [2, 2]])).all()
    sin_serie = contar_uso(grupo, unidad, None, 2, 0)
    assert sin_serie.shape == (3, 1, len(RESUMEN_USO)) and sin_serie[1, 0, sin] == 2


def test_hu_7_4_desglose_no_bosque_cuadra_con_la_serie(indice):
    u = _leer("uso_suelo_serie_vii.json")
    k = u["claves"]
    serie = indice["serie"]
    assert u["anios"] == serie["anios"] and u["copa_por_anio"]
    for t, fila in enumerate(u["totales"]):
        # La copa es el bosque NDVI del año y la zona forestal, la de la serie, al centavo
        assert fila[k.index("zona_con_copa")] == pytest.approx(serie["tot"]["Todos"][t][1], abs=0.05)
        assert fila[k.index("zona_con_copa")] + fila[k.index("zona_sin_copa")] == pytest.approx(serie["zona_ha"], abs=0.05)
        assert sum(fila) == pytest.approx(u["superficie_ha"], abs=0.05)
        suma_mun = np.array([v[t] for v in u["por_mun"].values()]).sum(axis=0)
        np.testing.assert_allclose(suma_mun, fila, atol=0.6)
    # Lo que no es zona forestal no cambia entre años (es la Serie VII de 2021)
    fuera = [i for i, c in enumerate(u["capa"]) if c != 1]
    assert len({tuple(f[i] for i in fuera) for f in u["totales"]}) == 1
    # La vegetación secundaria es sobre todo bosque degradado de encino y selva baja
    origen = list(u["veg_secundaria_por_tipo"])
    assert origen[:2] == ["Encino", "Selva baja caducifolia"]
    assert sum(u["veg_secundaria_por_tipo"].values()) == pytest.approx(u["totales"][0][k.index("veg_secundaria")], rel=0.002)


def test_hu_7_4_superficie_estatal_oficial_y_de_la_malla(indice):
    sup = indice["superficie"]
    u = _leer("uso_suelo_serie_vii.json")
    assert sup["oficial_ha"] == pytest.approx(2_235_175, abs=2)  # INEGI: 22,351.8 km²
    assert sup["malla_ha"] == u["superficie_ha"] == pytest.approx(2_233_759.33, abs=0.05)
    assert sup["diferencia_pct"] == pytest.approx(-0.06, abs=0.005)
    assert sup["crs"] == "EPSG:32614"


def test_hu_7_2_tendencia_sin_porcentaje_con_poca_base(indice):
    tend = _leer("tendencias.json")["tendencias"]
    base = _leer(f"anios/{indice['anios'][0]}.json")["filas"]
    assert tend["Acolman"]["Todos"][1] is None and tend["Acolman"]["Todos"][0] is not None
    for unidad, tipos in tend.items():
        for tipo, (ha_anio, pct) in tipos.items():
            if unidad == "Total":
                assert pct is not None
                continue
            b0 = base[unidad][tipo][1]
            assert (pct is None) == (b0 is None or b0 < indice["tendencia_base_min_ha"]), (unidad, tipo, b0, pct)


def test_hu_7_2_historico_superficie_comun_ruido_y_baja_confianza():
    h = _leer("historico.json")
    nt = len(h["tipos"])
    # Cada año vale lo mismo en todos los pares
    for anio in h["anios"]:
        valores = {tuple(np.array(h["pares"][f"{a}_{b}"])[0, :, 0 if a == anio else 1].tolist())
                   for a, b in combinations(h["anios"], 2) if anio in (a, b)}
        assert len(valores) == 1, anio
    t = {a: i for i, a in enumerate(h["anios"])}
    for a, b in combinations(h["anios"], 2):
        estado = np.array(h["pares"][f"{a}_{b}"])[0]
        assert estado[nt:, 0].sum() == h["superficie_comun"]
        assert estado[nt:, 0].tolist() == h["anual"]["usos"][t[a]]
        assert estado[:nt, 1].tolist() == h["anual"]["tipos"][t[b]]
    r = h["ruido"]
    assert r["pares"] == [f"{a}_{a + 1}" for a in h["anios"][:-1]]
    assert all(len(f) == 126 for f in r["pct"])
    estatal = [f[0] for f in r["pct"]]
    assert all(5 < v < 10 for v in estatal) and max(estatal) == estatal[0]  # 2017 → 2018 es el par más ruidoso
    assert list(h["baja_confianza"]) == ["2017"]


def test_hu_7_2_panel_historico_resume_desde_los_datos_y_marca_ruido(abrir, indice):
    page, registro = abrir()
    ha_ = indice["historico_anios"]
    rango = f"{ha_['cobertura'][0]}–{ha_['cobertura'][-1]}"
    expect(page.locator("#historico-resumen")).to_have_text(
        f"Mapa actual · Cobertura {rango} · Incendios desde {min(ha_['incendios_estatal'])} · Descargar CSV")
    pestana(page, "incendios")  # C-29: la tabla histórica está en «Incendios y uso»
    page.locator("#historico summary").click()
    page.select_option("#hist-serie", "anual")
    expect(page.locator("#hist-serie option[value=anual]")).to_have_text(f"Cobertura anual · {rango}")
    page.select_option("#desde", "2017")
    page.select_option("#hasta", "2018")
    datos = page.locator("#hist-datos")
    expect(page.locator("#hist-baja-confianza")).to_contain_text("2017: menor confianza")
    expect(page.locator("#hist-ruido")).to_contain_text("Ruido anual de la clasificación")
    expect(datos).to_contain_text("no es la mancha urbana de INEGI")
    assert datos.locator("tr.en-ruido").count() > 0
    page.select_option("#desde", "2019")
    page.select_option("#hasta", "2022")
    expect(page.locator("#hist-baja-confianza")).to_have_count(0)
    assert not registro.errores


def test_hu_7_4_desglose_no_bosque_en_la_pagina_sigue_el_anio(abrir, indice):
    u = _leer("uso_suelo_serie_vii.json")
    k = u["claves"]
    page, registro = abrir()
    page.get_by_role("radio", name="Un año", exact=True).click()
    pestana(page, "mapa")
    page.get_by_role("radio", name="Uso de suelo (Serie VII)", exact=True).click()
    esperar_lista(page, "uso_suelo_serie_vii.png")
    resumen = page.locator("#usv-resumen")
    for anio in (indice["anios"][-1], indice["anios"][0]):
        page.select_option("#anio", str(anio))
        expect(resumen.locator("h4")).to_contain_text(str(anio))
        fila = list(u["totales"][u["anios"].index(anio)])
        oficiales = (indice["serie"].get("oficial") or {}).get("anios") or []
        if anio in oficiales:  # C-26: en los años de la serie oficial la copa es su bosque
            zona = fila[k.index("zona_con_copa")] + fila[k.index("zona_sin_copa")]
            fila[k.index("zona_con_copa")] = min(bosque_por_anio(indice)[anio], zona)
            fila[k.index("zona_sin_copa")] = zona - fila[k.index("zona_con_copa")]
        con = resumen.locator("li[data-clase=zona_con_copa]")
        expect(con).to_contain_text(miles(fila[k.index("zona_con_copa")]) + " ha")
        pct = fila[k.index("zona_con_copa")] / sum(fila) * 100
        expect(con).to_contain_text(f"{pct:.1f} %")
        expect(resumen.locator("li[data-clase=zona_sin_copa]")).to_contain_text(miles(fila[k.index("zona_sin_copa")]) + " ha")
    expect(resumen.locator("li[data-clase=veg_secundaria]")).to_contain_text(miles(u["totales"][0][k.index("veg_secundaria")]) + " ha")
    expect(resumen).to_contain_text("bosque degradado de encino")
    expect(resumen).to_contain_text("Superficie oficial del estado: " + miles(indice["superficie"]["oficial_ha"]) + " ha")
    expect(resumen).to_contain_text(miles(indice["superficie"]["malla_ha"]) + " ha, un 0.06 % menos")
    # Un año sin bosque NDVI deja la zona forestal entera, sin inventar la copa
    sin_ndvi = next(a for a in range(indice["anios"][0] - 1, 2000, -1))
    if str(sin_ndvi) in [o.get_attribute("value") for o in page.locator("#anio option").all()]:
        page.select_option("#anio", str(sin_ndvi))
        expect(resumen.locator("li[data-clase=zona]")).to_contain_text(miles(u["totales"][0][0] + u["totales"][0][1]) + " ha")
    assert not registro.errores


def test_hu_7_2_alcances_explican_como_leer_las_cifras(abrir, indice):
    page, registro = abrir()
    ref = indice["referencias"]
    lectura = page.locator("#alcances-rejilla")
    expect(page.locator("#lectura-ndvi")).to_contain_text("verdor, no copa")
    if ref.get("io"):
        expect(page.locator("#lectura-ndvi")).to_contain_text(miles(ref["io"]["zona_ha"]) + " ha")
        expect(page.locator("#lectura-construido")).to_contain_text("no es la mancha urbana de INEGI")
    if ref.get("hansen"):
        expect(page.locator("#lectura-ndvi")).to_contain_text(miles(ref["hansen"]["zona_ha"]) + " ha")
    expect(page.locator("#lectura-sbc")).to_contain_text("probablemente es de temporada")
    pre = [c for c in indice["comparaciones"] if c["preliminar"] and c["base"] in indice["anios"]]
    if pre:
        expect(page.locator("#lectura-dos-cifras")).to_contain_text(miles(pre[0]["base_ha"]) + " ha")
    serie = indice.get("serie") or {}
    exact = {**(serie.get("exactitud") or {}), **((serie.get("oficial") or {}).get("exactitud") or {})}
    if any(v and v.get("global") is not None for v in exact.values()):
        expect(page.locator("#lectura-destino")).to_contain_text("kappa")
    else:
        expect(page.locator("#lectura-destino")).to_have_count(0)
    expect(lectura).to_contain_text("Superficie del estado")
    assert not registro.errores


def test_c26_dos_cifras_de_superficie_forestal(abrir, indice):
    """La superficie forestal de PROBOSQUE (1,065,367 ha, fuente secundaria) y la zona con árboles que
    mide la calculadora se ven juntas, cada una con su explicación, en «Cómo leer las cifras» y en «Dónde»."""
    page, registro = abrir()
    sf = indice["superficie_forestal"]
    assert sf["probosque"]["ha"] == 1_065_367 and sf["calculadora_ha"]
    for id_ in ("#lectura-superficie-forestal", "#alcances-superficie-forestal"):
        bloque = page.locator(id_)
        expect(bloque).to_contain_text("Superficie forestal del Estado según PROBOSQUE: 1,065,367 ha (47.1 % del territorio, 2021)")
        expect(bloque).to_contain_text("fuente secundaria")
        expect(bloque).to_contain_text("Quivera")
        expect(bloque).to_contain_text(f"Zona con cobertura arbórea que mide esta calculadora: {miles(sf['calculadora_ha'])} ha")
        expect(bloque).to_contain_text("vegetación secundaria arbustiva y herbácea (258,629 ha")
        expect(bloque.locator("a[href*='quivera.uaemex.mx']")).to_have_count(1)
    assert not registro.errores
