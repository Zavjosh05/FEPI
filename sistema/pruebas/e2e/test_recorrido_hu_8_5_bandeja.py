"""HU-8.5 · La cola se puede tomar con teclado o pantalla táctil sin perder filtros (RU-31)."""
import pytest
from playwright.sync_api import expect


@pytest.fixture
def browser_context_args(browser_context_args):
    return {**browser_context_args, "has_touch": True}


def test_hu_8_5_tomar_y_volver_a_la_lista(datos_e2e, nueva_solicitud, usuarios, page, entrar):
    primero = nueva_solicitud(nombre="Pinar Reservado Uno")
    segundo = nueva_solicitud(nombre="Pinar Reservado Dos")
    otro = nueva_solicitud(nombre="Otro predio")
    entrar("del_amecameca")
    tabla = page.locator("#tabla-bandeja")
    fila = tabla.locator("tbody tr").filter(has_text=primero.folio)
    boton = fila.get_by_role("button", name="Tomar", exact=True)
    for ancho in (1366, 1199, 1024, 768, 390):
        page.set_viewport_size({"width": ancho, "height": 844})
        expect(boton).to_be_visible()
        caja = boton.bounding_box()
        assert caja["x"] >= 0 and caja["x"] + caja["width"] <= ancho

    consultas = []
    page.on("request", lambda req: consultas.append(req.url))
    pestana = page.locator("label[for=programa-CC]")  # pestaña del programa (W-68), si hay más de uno
    if pestana.count():
        with page.expect_response(lambda r: r.url.endswith("/bandeja/") and r.request.method == "POST"):
            pestana.click()
    with page.expect_response(lambda r: r.url.endswith("/bandeja/") and r.request.method == "POST"):
        page.locator("#filtro-orden").select_option("antiguos")
    page.locator("#filtro-q").fill("Reservado")
    expect(tabla).not_to_contain_text(otro.folio)
    expect(tabla).to_contain_text(segundo.folio)
    boton.tap()
    expect(fila.get_by_role("button", name="Tomar", exact=True)).to_have_count(0)
    expect(page.locator("#cuenta-mios")).to_have_text("1")
    expect(page.locator("#filtro-q")).to_have_value("Reservado")
    if pestana.count():
        expect(page.locator("#programa-CC")).to_be_checked()
    expect(page.locator("#filtro-orden")).to_have_value("antiguos")
    expect(tabla).not_to_contain_text(otro.folio)

    page.set_viewport_size({"width": 1366, "height": 844})
    segundo_boton = tabla.locator("tbody tr").filter(has_text=segundo.folio).get_by_role("button", name="Tomar")
    segundo_boton.focus()
    page.keyboard.press("Enter")
    expect(page.locator("#cuenta-mios")).to_have_text("2")
    expect(page.locator("#filtro-q")).to_have_value("Reservado")
    expect(tabla).not_to_contain_text(otro.folio)
    assert all("Reservado" not in url and "q=" not in url for url in consultas)
    for exp in (primero, segundo):
        assert exp.asignaciones.get(vigente=True).responsable == usuarios["del_amecameca"]
