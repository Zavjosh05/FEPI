"""Recorrido de navegador de HU-8.1 · Filtro instantáneo y animado de documentos en la ficha (T-03, W-50)."""
import pytest


@pytest.mark.navegador
def test_recorrido_hu_8_1_filtro_documentos_instantaneo_sin_brinco(page, browser, live_server, catalogos):
    page.set_viewport_size({"width": 1366, "height": 900})
    page.goto(live_server.url + "/convocatorias/CC/")
    page.wait_for_selector('[data-prueba="selector-perfil-documentos"]')

    # Con JS activo el botón «Filtrar lista» se oculta y las casillas no aplicables (5, 6, 7 y 8) se ocultan
    assert not page.locator('[data-prueba="selector-perfil-documentos"] button[type="submit"]').is_visible()
    assert page.locator('[data-casilla="5"]').evaluate("el => el.classList.contains('casilla-oculta')")
    assert page.locator('[data-casilla="6"]').evaluate("el => el.classList.contains('casilla-oculta')")
    assert page.locator('[data-casilla="8"]').evaluate("el => el.classList.contains('casilla-oculta')")
    assert page.locator('[data-prueba="resumen-no-aplican"]').is_visible()

    # Desplazar la página hasta la sección de documentos y marcar el documento actual para detectar recargas
    page.locator("#documentos-entregar").scroll_into_view_if_needed()
    page.wait_for_timeout(100)
    page.evaluate("window.__sinRecarga = true")
    scroll_antes = page.evaluate("window.scrollY")
    assert scroll_antes > 0

    # Cambiar a «Núcleo agrario»: aparecen 5 y 6 al instante, sin recargar ni brincar
    page.select_option("#sel-perfil", "nucleo_agrario")
    page.wait_for_selector('[data-casilla="5"][data-activa="1"]:not(.casilla-oculta)')
    page.wait_for_selector('[data-casilla="6"][data-activa="1"]:not(.casilla-oculta)')
    assert page.evaluate("window.__sinRecarga") is True
    assert "perfil=nucleo_agrario" in page.url
    scroll_despues = page.evaluate("window.scrollY")
    assert abs(scroll_despues - scroll_antes) <= 4
    anuncio = page.locator('[data-prueba="anuncio-filtro-documentos"]').inner_text()
    assert "Se muestran" in anuncio and "Núcleo agrario" in anuncio

    # Marcar «Tengo representante legal»: aparece la casilla 8 sin recargar
    page.check("#chk-rep")
    page.wait_for_selector('[data-casilla="8"][data-activa="1"]:not(.casilla-oculta)')
    assert page.evaluate("window.__sinRecarga") is True
    assert "rep=1" in page.url

    # «Ver cuáles» muestra los documentos que no aplican en gris con su razón
    page.click('[data-prueba="toggle-no-aplican"]')
    assert not page.locator('[data-casilla="7"]').evaluate("el => el.classList.contains('casilla-oculta')")
    assert "No aplica:" in page.locator('[data-casilla="7"]').inner_text()

    # Recargar conserva el perfil y la casilla elegidos
    page.reload()
    page.wait_for_selector('[data-prueba="selector-perfil-documentos"]')
    assert page.locator("#sel-perfil").input_value() == "nucleo_agrario"
    assert page.locator("#chk-rep").is_checked()
    assert page.locator('[data-casilla="5"][data-activa="1"]').count() == 1
    assert page.locator('[data-casilla="8"][data-activa="1"]').count() == 1

    # Sin JavaScript, el botón «Filtrar lista» sigue funcionando
    ctx_sin_js = browser.new_context(java_script_enabled=False, viewport={"width": 1366, "height": 900})
    try:
        p_sin_js = ctx_sin_js.new_page()
        p_sin_js.goto(live_server.url + "/convocatorias/CC/")
        assert p_sin_js.locator('[data-prueba="selector-perfil-documentos"] button[type="submit"]').is_visible()
        p_sin_js.select_option("#sel-perfil", "nucleo_agrario")
        p_sin_js.check("#chk-rep")
        p_sin_js.click('[data-prueba="selector-perfil-documentos"] button[type="submit"]')
        p_sin_js.wait_for_selector('[data-casilla="5"][data-activa="1"]')
        assert p_sin_js.locator('[data-casilla="8"][data-activa="1"]').is_visible()
    finally:
        ctx_sin_js.close()
