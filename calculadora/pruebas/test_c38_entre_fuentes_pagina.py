"""C-38 (página): los pares que cruzan un cambio de fuente se ven con sus cifras y un aviso persistente.

La carpeta `resultados/edomex_serie_2010_2025_rapida_entre_fuentes/` (src/pares_entre_fuentes.py) solo llena los
pares que ninguna otra carpeta tiene. En esos pares (y en los cuatro de la serie que ya cruzaban un reinicio) la
página muestra el balance, el mapa y el detalle por municipio con la insignia «Fuentes distintas» y el texto de
cautela; la pérdida por incendio y el destino propio quedan «sin dato».

Capturas (solo con CAPTURAS=1) en documentacion/5_seguimiento/capturas_c38/.
"""
from __future__ import annotations

import json

import pytest
from playwright.sync_api import expect

from conftest import DATOS, RAIZ, RESULTADOS, captura, esperar_lista, miles, pestana

CAPTURAS_C38 = RAIZ / "documentacion" / "5_seguimiento" / "capturas_c38"
CARPETA = "edomex_serie_2010_2025_rapida_entre_fuentes"
AVISO = "parte de la pérdida o ganancia puede ser solo por el cambio de fuente; tómalo como referencia"


def _par(indice, base, actual):
    return next(c for c in indice["comparaciones"] if c["base"] == base and c["actual"] == actual and not c["preliminar"])


@pytest.fixture(scope="module")
def entre(indice):
    pares = [c for c in indice["comparaciones"] if c.get("carpeta") == CARPETA]
    if not pares:
        pytest.skip("la página no se generó con la carpeta de los pares entre fuentes")
    return pares


def _abrir_par(abrir, servidor, b, a, extra=""):
    page, reg = abrir(servidor + f"?modo=comparar&desde={b}&hasta={a}{extra}")
    page.wait_for_function("e => document.getElementById('balance-titulo')?.textContent.includes(e)",
                           arg=f"{b} → {a}", timeout=30_000)
    return page, reg


def test_c38_indice_llena_solo_los_pares_que_faltaban(indice, entre):
    lista = json.loads((RESULTADOS / CARPETA / "pares.json").read_text(encoding="utf-8"))["pares"]
    ids = {p["id"] for p in lista}
    assert {c["id"] for c in entre} == ids                     # los 71: ninguna otra carpeta los tenía
    for c in entre:
        assert c["comparable"] is False and c["entre_fuentes"] is True and c["metodo"] == "rapida"
        assert c["incendios_estado"] == "sin_datos" and c["destino_estado"] == "sin_datos"
        assert DATOS.joinpath("cuadriculas", f"cambio_{c['id']}.png").exists()
    # Con ellos están los 120 pares de 2010–2025; los de la serie siguen saliendo de la serie
    pares = {(c["base"], c["actual"]) for c in indice["comparaciones"] if not c["preliminar"]}
    assert len({(b, a) for b in range(2010, 2026) for a in range(b + 1, 2026)} - pares) == 0
    assert _par(indice, 2012, 2013)["carpeta"] == "edomex_serie_2010_2025_rapida"
    assert _par(indice, 2023, 2024)["metodo"] == "oficial"
    # Las fuentes de cada año son las de la serie rápida (no las de Sentinel-2 a 10 m)
    c = _par(indice, 2011, 2014)
    assert "Landsat" in c["fuentes"][0]["sensor"]


def test_c38_balance_mapa_y_detalle_con_aviso(abrir, servidor, indice, entre):
    c = _par(indice, 2011, 2014)
    tot = json.loads((DATOS / "comparaciones" / f"{c['id']}.json").read_text(encoding="utf-8"))["tot"]
    page, reg = _abrir_par(abrir, servidor, 2011, 2014)
    esperar_lista(page)
    # Cifras completas con la insignia y el aviso
    tarjeta = page.locator("#cifra-fuentes-distintas")
    expect(tarjeta).to_be_visible()
    expect(tarjeta).to_contain_text("Fuentes distintas")
    expect(tarjeta).to_contain_text(AVISO)
    expect(tarjeta).to_contain_text(c["fuentes"][0]["sensor"])
    cifras = page.locator("#cifras")
    expect(cifras).to_contain_text(miles(tot["base"]))
    expect(cifras).to_contain_text(miles(tot["actual"]))
    expect(cifras).to_contain_text(miles(tot["gan"]))
    expect(cifras).to_contain_text("sin dato")                 # pérdida por incendio
    expect(page.locator("#cifra-no-comparable")).to_have_count(0)
    expect(page.locator("#pista")).to_contain_text("Fuentes distintas")
    expect(page.locator("#aviso")).to_contain_text(AVISO)
    # Balance del periodo con su aviso
    bal = page.locator("#balance-fuentes-distintas")
    expect(bal).to_be_visible()
    expect(bal).to_contain_text(AVISO)
    expect(bal).to_contain_text("«sin dato»")
    expect(page.locator("#balance-resumen")).to_contain_text(miles(tot["base"]))
    # Mapa: el ráster de cambio del par y la insignia encima
    pestana(page, "mapa")
    expect(page.locator("image.raster").first).to_have_attribute("data-capa", f"cambio_{c['id']}.png")
    ins = page.locator("#mapa-fuentes-distintas")
    expect(ins).to_be_visible()
    expect(ins).to_contain_text("Fuentes distintas")
    # Detalle por municipio
    mun = next(iter(json.loads((DATOS / "comparaciones" / f"{c['id']}.json").read_text(encoding="utf-8"))["filas"]))
    page.goto(servidor + f"?modo=comparar&desde=2011&hasta=2014&mun={mun}&pestana=mapa")
    esperar_lista(page)
    det = page.locator("#detalle-fuentes-distintas")
    expect(det).to_be_visible()
    expect(det).to_contain_text(AVISO)
    expect(page.locator("#mapa-fuentes-distintas")).to_be_visible()
    assert reg.errores == [], reg.errores


def test_c38_par_de_la_serie_que_cruza_un_reinicio_tambien(abrir, servidor, indice):
    """Los pares de la serie que ya cruzaban un reinicio (2012 → 2013, 2010 → 2025) se ven igual."""
    page, reg = _abrir_par(abrir, servidor, 2010, 2025)
    expect(page.locator("#cifra-fuentes-distintas")).to_be_visible()
    expect(page.locator("#balance-fuentes-distintas")).to_be_visible()
    pestana(page, "mapa")
    expect(page.locator("#mapa-fuentes-distintas")).to_be_visible()
    assert reg.errores == [], reg.errores


def test_c38_par_de_una_sola_fuente_sin_insignia(abrir, servidor):
    page, reg = _abrir_par(abrir, servidor, 2018, 2023)
    esperar_lista(page)
    expect(page.locator("#cifra-fuentes-distintas")).to_have_count(0)
    expect(page.locator("#mapa-fuentes-distintas")).to_be_hidden()
    expect(page.locator("#balance-fuentes-distintas")).to_have_count(0)
    assert reg.errores == [], reg.errores


def test_c38_capturas_claro_y_oscuro(abrir, servidor, entre):
    CAPTURAS_C38.mkdir(parents=True, exist_ok=True)
    page, reg = _abrir_par(abrir, servidor, 2012, 2018)
    esperar_lista(page)
    captura(page, CAPTURAS_C38 / "c38_1_par_entre_fuentes_claro.jpg", type="jpeg", quality=85)
    pestana(page, "mapa")
    captura(page, CAPTURAS_C38 / "c38_2_mapa_claro.jpg", type="jpeg", quality=85)
    page.goto(servidor + "?modo=comparar&desde=2012&hasta=2018&mun=Luvianos&pestana=mapa")
    esperar_lista(page)
    page.evaluate("document.documentElement.dataset.theme = 'dark'")
    page.wait_for_timeout(400)
    captura(page, CAPTURAS_C38 / "c38_3_municipio_oscuro.jpg", type="jpeg", quality=85)
    pestana(page, "resumen")
    captura(page.locator("#balance"), CAPTURAS_C38 / "c38_4_balance_oscuro.jpg", type="jpeg", quality=85)
    assert reg.errores == [], reg.errores
