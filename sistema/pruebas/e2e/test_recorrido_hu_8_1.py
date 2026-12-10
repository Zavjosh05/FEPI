"""Recorrido de navegador de HU-8.1 · Convocatorias públicas en escritorio y teléfono (Paso 05)."""
import pytest


@pytest.mark.navegador
def test_recorrido_hu_8_1_convocatorias_escritorio_y_movil(page, live_server, catalogos):
    # Escritorio
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(live_server.url + "/")
    page.wait_for_selector('[data-prueba="seccion-convocatorias-vigentes"]')
    assert page.locator('[data-prueba="tarjeta-convocatoria-CC"]').is_visible()
    assert page.locator('[data-prueba="enlace-entrar"]').is_visible()

    # Entrar a ficha de CC y filtrar por núcleo agrario (instantáneo con JS, sin clic en «Filtrar lista»)
    page.click('[data-prueba="ver-ficha-CC"]')
    page.wait_for_selector('[data-prueba="selector-perfil-documentos"][data-filtro-js="1"]')
    assert not page.locator('[data-prueba="selector-perfil-documentos"] button[type="submit"]').is_visible()
    page.select_option("#sel-perfil", "nucleo_agrario")
    page.check("#chk-rep")
    page.wait_for_selector('[data-casilla="5"][data-activa="1"]')
    assert page.locator('[data-casilla="8"][data-activa="1"]').is_visible()

    # Teléfono (375×812) sin desbordamiento horizontal excesivo
    page.set_viewport_size({"width": 375, "height": 812})
    page.goto(live_server.url + "/convocatorias/")
    page.wait_for_selector('[data-prueba="tarjeta-convocatoria-PEG"]')
    overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert overflow <= 16
