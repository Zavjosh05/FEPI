"""C-40: capa de polígono oficial INEGI Serie VII ampliada (1,073,834 ha), selección interactiva
de capas de tipo de bosque / uso de suelo / polígono oficial dentro de cada municipio y limpieza
de textos (sin expresiones regulares ni notas internas de desarrollo)."""
from __future__ import annotations

import json

from conftest import RAIZ, esperar_lista, miles, pestana

DATOS = RAIZ / "docs" / "calculadora" / "datos"


def test_c40_poligono_oficial_vista_y_superposicion(abrir, servidor, indice):
    from playwright.sync_api import expect

    assert "zona_oficial" in indice["capas_usv"]
    zof = json.loads((DATOS / "zona_oficial_ampliada.json").read_text(encoding="utf-8"))
    assert abs(zof["total_ha"] - indice["zona_ampliada"]["zona_ha"]) < 1.0

    # Al abrir no pide zona_oficial_ampliada.png ni .json
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025&pestana=mapa")
    assert not any("zona_oficial_ampliada" in u for u in reg.peticiones), reg.peticiones

    # Superposición del polígono oficial sobre el mapa activo
    expect(page.locator("#toggle-oficial")).to_be_visible()
    page.locator("#ver-poligono-oficial").check()
    page.wait_for_function("() => { const im = document.querySelector('#mapa image.raster-oficial'); return im && im.getAttribute('href')?.startsWith('data:') && im.style.display !== 'none'; }")

    # Vista dedicada «Polígono oficial (INEGI)»
    page.locator("#vistas button[data-vista='zona_oficial']").click()
    esperar_lista(page, "zona_oficial_ampliada.png")
    expect(page.locator("#leyenda-titulo")).to_contain_text("Polígono oficial (INEGI)")
    assert page.locator("#leyenda input[type=checkbox]").count() == 5
    expect(page.locator("#zof-resumen")).to_contain_text(miles(zof["total_ha"]))

    # Botón «Solo» deja activa únicamente la clase 2 (Vegetación secundaria arbustiva)
    page.locator("#leyenda .btn-solo[data-solo='2']").click()
    assert page.locator("#leyenda input[data-id='2']").is_checked()
    assert not page.locator("#leyenda input[data-id='1']").is_checked()
    assert not page.locator("#leyenda input[data-id='5']").is_checked()

    # Botón «Todas» vuelve a activar las 5
    page.locator(".leyenda-acciones button[data-acc='todos']").click()
    assert all(page.locator("#leyenda input[type=checkbox]").nth(i).is_checked() for i in range(5))
    assert reg.errores == [], reg.errores


def test_c40_filtrar_capas_de_tipo_y_uso_dentro_de_municipio(abrir, servidor, indice):
    from playwright.sync_api import expect

    # En «Comparar años» también están Tipo de bosque y Uso de suelo, y al seleccionar un municipio
    # se pueden filtrar sus capas desde el panel de detalle y la leyenda, con máscara de enfoque.
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025&mun=Amecameca&pestana=mapa")

    # 1. Tipo de bosque dentro de Amecameca
    page.locator("#vistas button[data-vista='tipo_bosque']").click()
    esperar_lista(page, "tipo_bosque.png")
    expect(page.locator("#leyenda-titulo")).to_contain_text("Amecameca")
    # Máscara que aísla al municipio visible
    assert page.evaluate("() => document.querySelector('#mapa path.mascara-mun')?.style.display !== 'none'")
    # Desmarcar Coníferas (id=1) directamente desde el panel de detalle de Amecameca
    chk_det = page.locator("#detalle input.chk-usv-det[data-mapa='usvTipo'][data-id='1']")
    expect(chk_det).to_be_visible()
    expect(chk_det).to_be_checked()
    chk_det.uncheck()
    expect(page.locator("#leyenda input[data-id='1']")).not_to_be_checked()
    chk_det.check()
    expect(page.locator("#leyenda input[data-id='1']")).to_be_checked()

    # 2. Uso de suelo (Serie VII) dentro de Amecameca
    page.locator("#vistas button[data-vista='uso_suelo']").click()
    esperar_lista(page, "uso_suelo_serie_vii.png")
    expect(page.locator("#leyenda-titulo")).to_contain_text("Amecameca")
    chk_uso = page.locator("#detalle input.chk-usv-det[data-mapa='usvUso'][data-id='2']").first
    expect(chk_uso).to_be_visible()
    chk_uso.uncheck()
    expect(page.locator("#leyenda input[data-id='2']")).not_to_be_checked()
    chk_uso.check()
    expect(page.locator("#leyenda input[data-id='2']")).to_be_checked()
    assert reg.errores == [], reg.errores


def test_c40_sin_expresiones_regulares_ni_notas_de_desarrollador(abrir, servidor):
    from playwright.sync_api import expect

    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025&pestana=fuentes")
    alc = page.locator("#alcances")
    expect(alc).to_be_visible()
    txt = alc.inner_text()
    for prohibido in ("^(B|", "VSh/|(PH", "0.6.0", "Qué no puede afirmar todavía", "sin capas"):
        assert prohibido not in txt, f"Texto técnico no deseado en #alcances: {prohibido!r}"
    expect(alc).to_contain_text("Qué no cubre esta herramienta")
    assert reg.errores == [], reg.errores
