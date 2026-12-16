"""C-39: marcador interactivo para incluir o excluir arbustos, vegetación secundaria y pastizal
(zona INEGI Serie VII ampliada) en las cifras principales de la Calculadora.

- Por omisión el marcador arranca desactivado: conserva la vista de bosque con copa y no carga
  zona_ampliada.json al abrir.
- Al activarlo en «Comparar años» o «Un año», actualiza encabezado fijo, tarjetas de cifras clave,
  aviso, tarjeta de superficie forestal, evolución, balance y tabla de municipios, además de
  conservar el estado en la URL (?ampliada=1).
- Al desactivarlo vuelve exactamente a las cifras de bosque con copa.
- Funciona en municipios, en móvil (375×812 sin desborde horizontal) y en el archivo único.
"""
from __future__ import annotations

import json

import pytest

from conftest import RAIZ, esperar_lista, miles, pestana

UNICO = RAIZ / "docs" / "mapa_edomex.html"


def _za(indice):
    if not indice.get("zona_ampliada"):
        pytest.skip("El sitio no tiene la zona INEGI ampliada")
    return indice["zona_ampliada"]


def test_c39_por_omision_apagado_y_carga_diferida(abrir, servidor, indice):
    from playwright.sync_api import expect

    za = _za(indice)
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    toggle = page.locator("#toggle-ampliada")
    chk = page.locator("#incluir-otra-veg")
    expect(toggle).to_be_visible()
    expect(chk).not_to_be_checked()
    assert not any("zona_ampliada.json" in u for u in reg.peticiones), reg.peticiones
    copa = page.locator("#cifra-sup-copa")
    expect(copa).to_contain_text("Bosque con copa medido (2025)")
    assert int(copa.get_attribute("data-ha")) == int(page.locator("#superficie-propia").get_attribute("data-ha"))
    assert int(copa.get_attribute("data-ha")) < round(za["estado"]["bosque"][-1])
    assert copa.get_attribute("data-modo-ampliada") is None
    assert reg.errores == [], reg.errores


def test_c39_activar_y_desactivar_en_comparar_actualiza_cifras_y_pestanas(abrir, servidor, indice):
    from playwright.sync_api import expect

    za = _za(indice)
    par = za["pares"]["2024_2025"]
    tot25 = round(za["estado"]["bosque"][-1])
    arb25 = round(za["estado"]["arb"][-1])
    otra25 = round(za["estado"]["otra"][-1])

    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    propia25 = int(page.locator("#superficie-propia").get_attribute("data-ha"))
    cifra_inicial = page.locator("#cifra-sup-copa").get_attribute("data-ha")
    assert int(cifra_inicial) == propia25

    # Activar el marcador
    page.locator("#toggle-ampliada").click()
    page.wait_for_function("() => document.querySelector('#cifra-sup-copa')?.dataset.modoAmpliada === '1'")
    expect(page.locator("#incluir-otra-veg")).to_be_checked()
    assert "ampliada=1" in page.url

    # Encabezado fijo con total ampliado y desglose
    copa = page.locator("#cifra-sup-copa")
    assert int(copa.get_attribute("data-ha")) == tot25
    expect(copa).to_contain_text("Bosque + otra vegetación (2025)")
    expect(copa).to_contain_text(f"{miles(tot25)} ha")
    expect(copa).to_contain_text(f"{miles(arb25)} ha copa")
    expect(copa).to_contain_text(f"{miles(otra25)} ha arbustos")

    # Cifras clave y aviso explícito
    cifras = page.locator("#cifras")
    expect(cifras).to_contain_text(miles(par["base"]))
    expect(cifras).to_contain_text(miles(par["actual"]))
    expect(cifras).to_contain_text("Pérdida por incendio")
    expect(cifras).to_contain_text("solo zona arbolada")
    expect(cifras).to_contain_text("Pérdida total (zona ampliada)")
    expect(page.locator("#aviso-ampliada")).to_be_visible()
    expect(page.locator("#za-total-incluido")).to_contain_text(f"{miles(tot25)} ha")
    expect(page.locator("#balance-ampliada")).to_have_class("tarjeta mb-balance ampliada-incluida")

    # Evolución y tabla de municipios reflejan la zona ampliada
    pestana(page, "evolucion")
    ev = page.locator("#evolucion-ampliada")
    expect(ev).to_have_class("tarjeta mb-evol ampliada-incluida")
    expect(ev.locator(".insignia-ampliada")).to_be_visible()
    ev.locator("#za-tabla > summary").click()
    expect(ev.locator("#za-tabla th", has_text="Total ampliada (ha)")).to_be_visible()

    pestana(page, "municipios")
    expect(page.locator("#tabla-titulo")).to_contain_text("con arbustos y otra vegetación")
    expect(page.locator("#nota-tabla")).to_contain_text("zona INEGI Serie VII ampliada")

    # Desactivar vuelve exactamente a bosque con copa
    pestana(page, "resumen")
    page.locator("#toggle-ampliada").click()
    page.wait_for_function("() => !document.querySelector('#cifra-sup-copa')?.dataset.modoAmpliada")
    expect(page.locator("#incluir-otra-veg")).not_to_be_checked()
    assert "ampliada=1" not in page.url
    assert int(page.locator("#cifra-sup-copa").get_attribute("data-ha")) == propia25
    expect(page.locator("#cifra-sup-copa")).to_contain_text("Bosque con copa medido (2025)")
    expect(page.locator("#aviso-ampliada")).to_have_count(0)
    assert reg.errores == [], reg.errores


def test_c39_un_anio_y_restauracion_desde_url(abrir, servidor, indice):
    from playwright.sync_api import expect

    za = _za(indice)
    tot25 = round(za["estado"]["bosque"][-1])
    zona = round(za["zona_ha"])

    page, reg = abrir(servidor + "?modo=anio&anio=2025&ampliada=1")
    expect(page.locator("#incluir-otra-veg")).to_be_checked()
    expect(page.locator("#cifra-sup-copa")).to_have_attribute("data-ha", str(tot25))
    cifras = page.locator("#cifras")
    expect(cifras).to_contain_text(f"Bosque + otra veg. 2025")
    expect(cifras).to_contain_text(miles(tot25))
    expect(cifras).to_contain_text("Zona forestal ampliada")
    expect(cifras).to_contain_text(miles(zona))
    expect(cifras).to_contain_text("Desglose de la zona ampliada")
    expect(page.locator("#aviso-ampliada")).to_be_visible()
    assert reg.errores == [], reg.errores


def test_c39_municipio_con_marcador_activo(abrir, servidor, indice):
    from playwright.sync_api import expect

    za = _za(indice)
    zamun = json.loads((RAIZ / "docs" / "calculadora" / "datos" / "zona_ampliada.json").read_text(encoding="utf-8"))
    k20 = za["anios"].index(2020)
    ame = zamun["municipios"]["Amecameca"]
    tot_ame = round(ame["bosque"][k20])
    arb_ame = round(ame["arb"][k20])
    assert tot_ame > arb_ame

    page, reg = abrir(servidor + "?modo=comparar&desde=2017&hasta=2020&mun=Amecameca&ampliada=1")
    page.wait_for_function(
        f"() => document.querySelector('#cifra-sup-copa')?.dataset.ha === '{tot_ame}'"
    )
    expect(page.locator("#cifra-sup-copa")).to_contain_text(f"{miles(tot_ame)} ha")
    pestana(page, "mapa")
    det = page.locator("#detalle-ampliada")
    expect(det).to_be_visible()
    expect(det).to_contain_text(miles(tot_ame))
    assert reg.errores == [], reg.errores


def test_c39_movil_sin_desborde_y_archivo_unico(abrir, servidor, indice):
    from playwright.sync_api import expect

    za = _za(indice)
    tot25 = round(za["estado"]["bosque"][-1])

    # Móvil 375×812
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    page.set_viewport_size({"width": 375, "height": 812})
    expect(page.locator("#toggle-ampliada")).to_be_visible()
    page.locator("#toggle-ampliada").click()
    page.wait_for_function("() => document.querySelector('#cifra-sup-copa')?.dataset.modoAmpliada === '1'")
    desborde = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    assert desborde <= 1, f"Desborde horizontal en móvil: {desborde}px"
    assert reg.errores == [], reg.errores

    # Archivo único (docs/mapa_edomex.html)
    if UNICO.exists():
        page2, reg2 = abrir(UNICO.as_uri())
        expect(page2.locator("#toggle-ampliada")).to_be_visible()
        page2.locator("#toggle-ampliada").click()
        page2.wait_for_function(f"() => document.querySelector('#cifra-sup-copa')?.dataset.ha === '{tot25}'")
        assert reg2.errores == [], reg2.errores


def test_c39_mapa_cambia_en_vivo_con_cuadriculas_ampliadas(abrir, servidor, indice):
    from playwright.sync_api import expect

    _za(indice)
    assert "cuadriculas_ampliada/bosque_2025.png" in indice["archivos"]
    assert "cuadriculas_ampliada/cambio_2024_2025.png" in indice["archivos"]

    # 1. Comparar años -> Mapa -> Cobertura y cambio
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025&pestana=mapa")
    assert not any("cuadriculas_ampliada/" in u for u in reg.peticiones), reg.peticiones
    page.wait_for_function("() => document.querySelector('#mapa image.raster')?.getAttribute('data-capa') === 'cambio_2024_2025.png'")

    # Activar marcador: el mapa cambia a cuadriculas_ampliada/cambio_2024_2025.png
    page.locator("#toggle-ampliada").click()
    page.wait_for_function("() => document.querySelector('#mapa image.raster')?.getAttribute('data-capa') === 'cuadriculas_ampliada/cambio_2024_2025.png'")
    assert any("cuadriculas_ampliada/cambio_2024_2025.png" in u for u in reg.peticiones), reg.peticiones
    expect(page.locator("#leyenda-titulo")).to_contain_text("zona ampliada")

    # Antes y después por capas usa bosque_2024 + cambio_2024_2025 ampliados
    page.locator("#vistas button[data-vista='comparador']").click()
    page.wait_for_function("() => document.querySelector('#mapa image.raster')?.getAttribute('data-capa') === 'cuadriculas_ampliada/bosque_2024.png'")
    page.wait_for_function("() => document.querySelector('#mapa image.raster-despues')?.getAttribute('data-capa') === 'cuadriculas_ampliada/cambio_2024_2025.png'")
    expect(page.locator("#capas-quien")).to_contain_text("con arbustos y otra vegetación")

    # Cambio neto por municipio (coropleta) usa la zona ampliada
    page.locator("#vistas button[data-vista='neto']").click()
    expect(page.locator("#leyenda-titulo")).to_contain_text("zona ampliada")

    # Desactivar marcador en Cobertura vuelve al ráster arbolado
    page.locator("#vistas button[data-vista='cobertura']").click()
    page.locator("#toggle-ampliada").click()
    page.wait_for_function("() => document.querySelector('#mapa image.raster')?.getAttribute('data-capa') === 'cambio_2024_2025.png'")
    assert reg.errores == [], reg.errores

    # 2. Un año -> Mapa -> Bosque 2025 ampliado
    page2, reg2 = abrir(servidor + "?modo=anio&anio=2025&pestana=mapa&ampliada=1")
    page2.wait_for_function("() => document.querySelector('#mapa image.raster')?.getAttribute('data-capa') === 'cuadriculas_ampliada/bosque_2025.png'")
    expect(page2.locator("#leyenda-titulo")).to_contain_text("Bosque + otra vegetación 2025")
    assert reg2.errores == [], reg2.errores

