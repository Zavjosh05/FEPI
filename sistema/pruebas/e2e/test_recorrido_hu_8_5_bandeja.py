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


def test_hu_8_5_titular_asigna_y_reasigna_en_bandeja(datos_e2e, nueva_solicitud, usuarios, page, entrar):
    primero = nueva_solicitud(nombre="Pinar Asignable")
    segundo = nueva_solicitud(nombre="Cedro Asignable")
    titular, personal = usuarios["tit_amecameca"], usuarios["del_amecameca"]
    page.set_viewport_size({"width": 390, "height": 844})
    entrar("tit_amecameca")
    tabla = page.locator("#tabla-bandeja")
    fila = tabla.locator("tbody tr").filter(has_text=primero.folio)
    otra = tabla.locator("tbody tr").filter(has_text=segundo.folio)
    expect(page.locator("#cuenta-sin-asignar")).to_have_text("2")
    asignar = fila.locator("summary:visible")
    expect(asignar).to_have_text("Asignar")
    asignar.click()
    selector = fila.get_by_role("combobox", name="Responsable")
    caja = selector.bounding_box()
    assert 0 <= caja["x"] and caja["x"] + caja["width"] <= 390
    selector.select_option(str(personal.pk))
    fila.get_by_role("button", name="Guardar").click()
    expect(page.locator("#cuenta-sin-asignar")).to_have_text("1")
    expect(fila).to_contain_text(personal.get_full_name() or personal.username)
    assert primero.asignaciones.get(vigente=True).responsable == personal

    page.set_viewport_size({"width": 1366, "height": 844})
    expect(asignar).to_have_text("Reasignar")
    asignar.click()
    selector.select_option(str(titular.pk))
    fila.get_by_role("textbox", name="Motivo").fill("Relevo de turno")
    fila.get_by_role("button", name="Guardar").click()
    expect(page.locator("#cuenta-mios")).to_have_text("1")
    assert primero.asignaciones.get(vigente=True).responsable == titular
    assert primero.asignaciones.get(vigente=False).motivo_reasignacion == "Relevo de turno"
    with page.expect_response(lambda r: "/bandeja/asignar/" in r.url and r.request.method == "POST") as envio:
        otra.get_by_role("button", name="Asignar automáticamente").click()
    assert envio.value.status == 302
    assert segundo.asignaciones.filter(vigente=True).count() == 1
    expect(page.locator("#cuenta-sin-asignar")).to_have_text("0")
    entrar("del_amecameca")
    expect(tabla.locator("form[action*='/asignar/']")).to_have_count(0)


def test_hu_8_5_lista_del_comite_en_movil(datos_e2e, nueva_solicitud, page, entrar):
    from nucleo.models import Estado, Expediente

    lista = nueva_solicitud(nombre="Predio en lista")
    otro = nueva_solicitud(nombre="Predio en análisis")
    Expediente.objects.filter(pk=lista.pk).update(estado=Estado.objects.get(clave="lista_espera"))
    Expediente.objects.filter(pk=otro.pk).update(estado=Estado.objects.get(clave="dictaminada"))
    page.set_viewport_size({"width": 390, "height": 844})
    entrar("del_amecameca")
    tabla = page.locator("#tabla-bandeja")
    page.locator("label[for=alcance-espera]").tap()
    boton = tabla.locator("[data-etapa-bandeja=lista_espera]")
    expect(boton).to_contain_text("Lista de espera del Comité · 1")
    expect(tabla).to_contain_text(otro.folio)
    boton.tap()
    expect(boton).to_have_attribute("aria-pressed", "true")
    expect(tabla).not_to_contain_text(otro.folio)
    fila = tabla.locator("tr").filter(has_text=lista.folio)
    expect(fila.locator(".celda-etapa")).to_contain_text("Pendiente de recurso")
    expect(fila.get_by_role("button", name="Tomar")).to_have_count(0)
    tabla.locator("[data-etapa-bandeja='2']").tap()
    expect(tabla).to_contain_text(otro.folio)
    expect(tabla).not_to_contain_text(lista.folio)
    page.locator("#filtro-estado").select_option("lista_espera")
    expect(tabla).to_contain_text(lista.folio)
    expect(tabla).not_to_contain_text(otro.folio)
