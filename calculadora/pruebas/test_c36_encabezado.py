"""C-36: el encabezado fijo da la superficie forestal (zona INEGI ampliada, ~1.07 millones de ha) y el bosque
con copa medido del año elegido; con un municipio, cambia a las cifras del municipio.
La tarjeta «Superficie forestal» del Resumen lleva la INEGI ampliada como cifra principal."""
from __future__ import annotations

import json

from conftest import miles



def _za(indice):
    return indice["zona_ampliada"]


def test_c36_encabezado_estado_y_anio(abrir, servidor, indice):
    from playwright.sync_api import expect
    za = _za(indice)
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    sup = page.locator("#barra-sup #cifra-sup-forestal")
    copa = page.locator("#barra-sup #cifra-sup-copa")
    expect(sup).to_be_visible()
    expect(sup).to_contain_text("Superficie forestal")
    expect(sup).to_contain_text(f"{miles(za['zona_ha'])} ha")
    expect(sup).to_contain_text("INEGI Serie VII ampliada")
    expect(sup).to_contain_text(f"{miles(indice['superficie_forestal']['probosque']['ha'])} ha")
    assert miles(za["zona_ha"]) == "1,073,834" or "1,073,834" in sup.inner_text()
    expect(copa).to_be_visible()
    expect(copa).to_contain_text("Bosque con copa medido (2025)")
    expect(copa).to_contain_text("medida con satélite")
    ha25 = int(copa.get_attribute("data-ha"))
    assert ha25 == int(page.locator("#superficie-propia").get_attribute("data-ha"))
    # Cambia con el año «Hasta»
    page.select_option("#hasta", "2024")
    page.wait_for_function("() => document.querySelector('#cifra-sup-copa')?.dataset.anio === '2024'")
    ha24 = int(copa.get_attribute("data-ha"))
    assert ha24 != ha25
    expect(copa).to_contain_text(f"{miles(ha24)} ha")
    # Un año
    page.goto(servidor + "?modo=anio&anio=2013")
    esperar = page.wait_for_function("() => document.querySelector('#cifra-sup-copa')?.dataset.anio === '2013'")
    expect(page.locator("#cifra-sup-copa")).to_contain_text("(2013)")
    # El título no desaparece y el encabezado sigue visible al bajar
    page.evaluate("window.scrollTo(0, 800)")
    expect(page.locator("#cifra-sup-forestal")).to_be_in_viewport()
    assert reg.errores == [], reg.errores


def test_c36_encabezado_cambia_con_el_municipio(abrir, servidor, indice):
    from playwright.sync_api import expect
    za = _za(indice)
    page, reg = abrir(servidor + "?modo=comparar&desde=2017&hasta=2020&mun=Amecameca")
    sup = page.locator("#cifra-sup-forestal")
    page.wait_for_function("() => { const e = document.querySelector('#cifra-sup-forestal'); return e && e.dataset.ha && e.textContent.includes('Amecameca'); }")
    haz = int(sup.get_attribute("data-ha"))
    assert 0 < haz < za["zona_ha"] / 20
    expect(sup).to_contain_text(f"{miles(haz)} ha")
    expect(sup).to_contain_text("Amecameca")
    copa = page.locator("#cifra-sup-copa")
    expect(copa).to_contain_text("Bosque con copa medido (2020)")
    assert 0 < int(copa.get_attribute("data-ha")) < haz
    assert reg.errores == [], reg.errores


def test_c36_tarjeta_principal_es_la_ampliada(abrir, servidor, indice):
    from playwright.sync_api import expect
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    principal = page.locator("#tarjeta-superficie .sf-principal")
    expect(principal).to_have_count(1)
    expect(principal).to_have_attribute("data-fuente", "inegi_ampliada")
    expect(page.locator("#superficie-contraste")).not_to_have_class("sf-cifra sf-principal")
    expect(page.locator("#superficie-contraste")).to_contain_text("MapBiomas")
    expect(page.locator("#superficie-probosque")).to_contain_text("PROBOSQUE")
    assert reg.errores == [], reg.errores
