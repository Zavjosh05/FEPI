"""Recorrido de navegador de HU-8.1 y HU-8.2 · Convocatorias, ficha e histórico en escritorio y teléfono."""
import pytest


@pytest.mark.navegador
def test_recorrido_hu_8_1_convocatorias_escritorio_y_movil(page, live_server, catalogos, captura):
    # Escritorio (1366×900): verificar /entrar/ sin etiqueta ROP en barra
    page.set_viewport_size({"width": 1366, "height": 900})
    page.goto(live_server.url + "/entrar/")
    page.wait_for_selector('[data-prueba="enlace-convocatorias"]')
    assert page.locator('[data-prueba="enlace-rop-barra"]').count() == 0
    overflow_entrar = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert overflow_entrar <= 16

    # Portada de convocatorias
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
    assert page.locator('[data-prueba="btn-solicitud-unica-pdf"]').is_visible()
    assert page.locator('[data-prueba="seccion-criterios-priorizacion"]').is_visible()
    page.wait_for_timeout(260)  # esperar a que termine la transición CSS de 200 ms antes de capturar
    captura("07_ficha_convocatoria_publica")

    # Histórico en escritorio (1366×900) y captura de control
    page.goto(live_server.url + "/historico/")
    page.wait_for_selector('[data-prueba="nota-proporcion-beneficiarias"]')
    assert page.locator("th", has_text="Solicitudes aprobadas").is_visible()
    assert page.locator("th", has_text="Personas beneficiarias").is_visible()
    overflow_hist = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert overflow_hist <= 16
    captura("08_historico_programas_publico")

    # Teléfono (375×812): /entrar/, /convocatorias/ y /historico/ sin desbordamiento horizontal excesivo
    page.set_viewport_size({"width": 375, "height": 812})
    for ruta, sel in (
        ("/entrar/", '[data-prueba="enlace-convocatorias"]'),
        ("/convocatorias/", '[data-prueba="tarjeta-convocatoria-PEG"]'),
        ("/historico/", '[data-prueba="nota-proporcion-beneficiarias"]'),
    ):
        page.goto(live_server.url + ruta)
        page.wait_for_selector(sel)
        overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert overflow <= 16, f"Desbordamiento horizontal en {ruta} (375 px): {overflow} px"
