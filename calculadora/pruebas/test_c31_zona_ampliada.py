"""C-31: zona «superficie forestal INEGI ampliada», sin red.

- La expresión de la zona ampliada toma exactamente las claves acordadas de la Serie VII (distingue
  VSA/ arbórea de VSa/ arbustiva) y el complemento es lo que suma a la zona de siempre.
- Una corrida con los compuestos de la zona de siempre más un complemento (--compuestos-extra) da
  IDÉNTICO que sin compuestos; sin el complemento se detiene, y un complemento con otras escenas no
  se mezcla.
- La serie guardada en resultados/edomex_serie_2010_2025_zona_ampliada usa esa expresión y su zona
  es del orden de la de PROBOSQUE.
"""
from __future__ import annotations

import json
import re

import pytest

from conftest import RAIZ, esperar_lista
from test_compuestos import FuenteInventada, X0, Y0, _aoi, _correr, _iguales, motor  # noqa: F401

# Todas las claves de la Serie VII que hay en el Estado de México (usv_serie7_edomex.gpkg)
CLAVES_EDOMEX = [
    "ADV", "AH", "BA", "BB", "BC", "BG", "BJ", "BM", "BP", "BPQ", "BQ", "BQP", "DV", "H2O", "HA", "MC", "MDR",
    "PC", "PH", "PI", "RA", "RAP", "RAS", "RP", "RS", "RSP", "SBC", "TA", "TAP", "TAS", "TP", "TS", "TSP", "VHH",
    "VPI", "VSA/BA", "VSA/BB", "VSA/BJ", "VSA/BM", "VSA/BP", "VSA/BPQ", "VSA/BQ", "VSA/BQP", "VSA/SBC",
    "VSa/BA", "VSa/BB", "VSa/BJ", "VSa/BM", "VSa/BP", "VSa/BPQ", "VSa/BQ", "VSa/BQP", "VSa/MC", "VSa/SBC",
    "VSh/BQ", "VSh/SBC", "VT", "VW",
]
CARPETA = RAIZ / "calculadora" / "resultados" / "edomex_serie_2010_2025_zona_ampliada"


def _toma(expresion):
    return {c for c in CLAVES_EDOMEX if re.search(expresion, c)}


def test_c31_zona_ampliada_suma_las_claves_acordadas(motor):
    pm, _ = motor
    actual = _toma(pm.CLASES_FORESTALES)
    ampliada = _toma(pm.CLASES_FORESTALES_AMPLIADA)
    complemento = _toma(pm.CLASES_COMPLEMENTO_AMPLIADA)
    nuevas = {c for c in CLAVES_EDOMEX if c.startswith(("VSa/", "VSh/"))} | {"PH", "VW", "VT", "VHH", "PI", "PC"}
    assert ampliada == actual | nuevas
    assert complemento == nuevas and not (complemento & actual)  # el complemento no repite píxeles
    # Fuera: agricultura, asentamientos, agua, sin vegetación y el palmar inducido
    fuera = set(CLAVES_EDOMEX) - ampliada
    assert fuera == {"ADV", "AH", "DV", "H2O", "HA", "RA", "RAP", "RAS", "RP", "RS", "RSP", "TA", "TAP",
                     "TAS", "TP", "TS", "TSP", "VPI"}
    # Distingue mayúsculas: VSA/ es arbórea (ya estaba), VSa/ arbustiva y VSh/ herbácea (nuevas)
    assert "VSA/BQ" in actual and "VSa/BQ" not in actual and "VSa/BQ" in complemento
    assert not re.search(pm.CLASES_FORESTALES_AMPLIADA, "PIX") and not re.search(pm.CLASES_FORESTALES_AMPLIADA, "vsa/bq")


def test_c31_compuestos_con_complemento_dan_identico(motor, monkeypatch, tmp_path):
    import geopandas as gpd
    from shapely.geometry import box
    pm, cp = motor
    fuente = FuenteInventada()
    pm.registrar_fuente(fuente, [2023, 2024])
    monkeypatch.setattr(pm, "_configurar_lectura", lambda: None)
    aoi = _aoi(0, 0, 1200, 1100)
    usv = gpd.GeoDataFrame({"CLAVE": ["BQ", "VSa/BQ", "PI", "TA"]}, crs="EPSG:32614", geometry=[
        box(X0 + 1000, Y0 - 6000, X0 + 7000, Y0 - 500), box(X0 + 7000, Y0 - 9000, X0 + 11000, Y0 - 1000),
        box(X0 + 500, Y0 - 10500, X0 + 6000, Y0 - 6500), box(X0 + 6000, Y0 - 10500, X0 + 7000, Y0 - 9000)])
    ruta_usv = tmp_path / "usv.gpkg"
    usv.to_file(ruta_usv)
    base, extra = tmp_path / "comp_base", tmp_path / "comp_extra"
    zf = ["--zona-forestal", str(ruta_usv), "--no-clasificar-destino"]
    # Compuestos de la zona de siempre (solo BQ) y el complemento (VSa/ y PI) generado aparte
    _correr(pm, monkeypatch, tmp_path, "corrida_base", aoi, *zf, "--compuestos", str(base), "--recorte-compuesto", "zona")
    zona_c = pm.zona_forestal_de(ruta_usv, "CLAVE", pm.CLASES_COMPLEMENTO_AMPLIADA)
    assert sorted(zona_c["CLAVE"]) == ["PI", "VSa/BQ"]
    for anio in (2023, 2024):
        items = fuente.escenas(None, anio, ("11-01", "12-31"), 60, None)
        pm.generar_compuesto(aoi, anio, extra, fuente=fuente, items=items, zona=zona_c, tam_bloque=256,
                             recorte_extra={"clases_forestales": pm.CLASES_COMPLEMENTO_AMPLIADA}, log=lambda *_: None)
    amp = zf + ["--clases-forestales", pm.CLASES_FORESTALES_AMPLIADA]
    sin = _correr(pm, monkeypatch, tmp_path, "amp_sin", aoi, *amp)
    llamadas = fuente.llamadas
    con = _correr(pm, monkeypatch, tmp_path, "amp_con", aoi, *amp, "--compuestos", str(base),
                  "--compuestos-extra", str(extra))
    assert fuente.llamadas == llamadas  # no calcula nada: todo sale de los dos compuestos
    _iguales(pm, sin, con)
    corrida = json.loads((con / "corrida_2023_2024.json").read_text(encoding="utf-8"))
    assert corrida["compuestos"]["2024"]["complementos"] == [str(extra)]
    assert corrida["clases_forestales"] == pm.CLASES_FORESTALES_AMPLIADA
    # Sin el complemento, la zona ampliada no está cubierta: se detiene
    with pytest.raises(SystemExit, match="no cubre"):
        _correr(pm, monkeypatch, tmp_path, "amp_falta", aoi, *amp, "--compuestos", str(base))
    # Un complemento con otras escenas no se mezcla
    datos = cp.leer_json(extra, 2024)
    datos["escenas"]["ids"] = datos["escenas"]["ids"][:1]
    cp._escribir_json(cp.rutas(extra, 2024)[1], datos)
    with pytest.raises(SystemExit, match="no complementa"):
        _correr(pm, monkeypatch, tmp_path, "amp_otro", aoi, *amp, "--compuestos", str(base),
                "--compuestos-extra", str(extra))


@pytest.mark.skipif(not (CARPETA / "serie_2010_2025.json").exists(), reason="falta la serie de la zona ampliada")
def test_c31_serie_guardada_usa_la_zona_ampliada(motor):
    pm, _ = motor
    meta = json.loads((CARPETA / "serie_2010_2025.json").read_text(encoding="utf-8"))
    assert meta["clases_forestales"] == pm.CLASES_FORESTALES_AMPLIADA
    assert 1_060_000 < meta["zona_forestal_ha"] < 1_090_000  # del orden de PROBOSQUE (1,065,367 ha)
    assert meta["reinicios_cadena"] == [2013, 2017] and meta["fuentes"] == "rapidas"


# ---------------------------------------------------------------- página
def _za(indice):
    if not indice.get("zona_ampliada"):
        pytest.skip("El sitio no tiene la zona INEGI ampliada (falta su serie)")
    return indice["zona_ampliada"]


def _copa_csv(anio, unidad=None):
    """Copa de la zona ampliada en el año según serie_2010_2025.csv (suma de municipios o un municipio)."""
    import pandas as pd
    s = pd.read_csv(CARPETA / "serie_2010_2025.csv")
    s = s[(s["tipo_bosque"] == "Todos") & (s["anio"] == anio)]
    if unidad:
        s = s[s["unidad"] == unidad]
    return float(s["bosque_ha"].sum()), float(s["zona_forestal_ha"].sum())


def test_c31_tarjeta_muestra_la_zona_ampliada(abrir, servidor, indice):
    """Resumen al abrir (Hasta = 2025): zona ampliada ~1.07 millones de ha y la copa medida en 2025, junto a
    MapBiomas y PROBOSQUE, con la explicación de las tres cifras. Las comparaciones siguen en la zona arbolada."""
    from playwright.sync_api import expect
    from conftest import miles
    za = _za(indice)
    copa, zona_csv = _copa_csv(2025)
    meta = json.loads((CARPETA / "serie_2010_2025.json").read_text(encoding="utf-8"))
    assert round(za["zona_ha"]) == round(meta["zona_forestal_ha"]) and abs(zona_csv - za["zona_ha"]) < 5
    assert abs(za["estado"]["bosque"][-1] - copa) < 0.05
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    tarjeta = page.locator("#tarjeta-superficie")
    cifra = tarjeta.locator("#superficie-ampliada")
    expect(cifra).to_be_visible()
    expect(cifra).to_contain_text("INEGI ampliada")
    expect(cifra).to_contain_text(f"{miles(za['zona_ha'])} ha")
    expect(cifra).to_contain_text("bosque con copa")  # C-32: copa separada en dos renglones
    expect(cifra).to_have_attribute("data-anio", "2025")
    assert int(cifra.get_attribute("data-zona-ha")) == round(za["zona_ha"])
    tres = tarjeta.locator("#superficie-tres-cifras")
    for txt in ("MapBiomas", "INEGI ampliada", "PROBOSQUE", "hipótesis"):
        expect(tres).to_contain_text(txt)
    expect(tarjeta.locator("#superficie-propia")).to_contain_text("zona arbolada")
    # Las comparaciones y la cifra de la calculadora siguen en la zona arbolada (~512 mil ha)
    assert indice["superficie_forestal"]["calculadora_ha"] < 600_000
    assert (indice.get("serie") or {}).get("zona_ha", 0) < 600_000
    # Un año: el año elegido
    page.goto(servidor + "?modo=anio&anio=2013")
    esperar_lista(page)
    c13, _ = _copa_csv(2013)
    expect(page.locator("#superficie-ampliada")).to_contain_text("bosque con copa")
    assert abs(int(page.locator("#superficie-ampliada").get_attribute("data-ha")) + int(page.locator("#superficie-ampliada").get_attribute("data-otra-ha")) - c13) < 1.5
    assert reg.errores == [], reg.errores


def test_c31_evolucion_balance_y_fuentes(abrir, servidor, indice):
    from playwright.sync_api import expect
    from conftest import pestana
    za = _za(indice)
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    # Balance de la zona ampliada, aparte del de la zona arbolada
    bloque = page.locator("#balance-ampliada")
    expect(bloque).to_be_visible()
    assert int(bloque.locator("#balance-za-cifras").get_attribute("data-neto")) == round(za["pares"]["2024_2025"]["neto"])
    assert page.locator("#balance #balance-za-cifras").count() == 0
    page.goto(servidor + "?modo=comparar&desde=2016&hasta=2017")
    esperar_lista(page)
    expect(page.locator("#balance-za-resumen")).to_contain_text("no comparable")
    # Evolución: 16 barras desde cero con la superficie de la zona como referencia
    pestana(page, "evolucion")
    ev = page.locator("#evolucion-ampliada")
    expect(ev).to_be_visible()
    has = ev.locator(".ev-col").evaluate_all("cs => cs.map(c => Number(c.dataset.ha))")
    assert has == [round(v) for v in za["estado"]["arb"]]  # C-32: la barra de abajo es el bosque con copa
    assert ev.locator(".rejilla-y text").first.text_content() == "0"
    expect(ev.locator("#za-ref-zona")).to_contain_text("Zona ampliada")
    # Un municipio: se pide zona_ampliada.json y salen sus cifras
    page.goto(servidor + "?modo=comparar&desde=2017&hasta=2020&mun=Amecameca&pestana=evolucion")
    page.wait_for_function("() => document.querySelector('#superficie-ampliada')?.dataset.zonaHa")
    c20, z20 = _copa_csv(2020, "Amecameca")
    assert abs(int(page.locator("#superficie-ampliada").get_attribute("data-ha")) + int(page.locator("#superficie-ampliada").get_attribute("data-otra-ha")) - c20) < 1.5
    assert int(page.locator("#superficie-ampliada").get_attribute("data-zona-ha")) == round(z20)
    expect(page.locator("#evolucion-za-titulo")).to_contain_text("Amecameca")
    # Fuentes y método: claves sumadas e hipótesis
    pestana(page, "fuentes")
    li = page.locator("#lectura-zona-ampliada")
    for txt in ("VSa/", "VSh/", "Pastizal inducido", "Hipótesis", "VSA/ es arbórea"):
        expect(li).to_contain_text(txt)
    assert reg.errores == [], reg.errores
