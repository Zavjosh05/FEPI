"""Recorrido Playwright de A-03 (HU-1.1, S-1): selector de colonia por código postal en PEG y FO-PB-502."""
import pytest
from playwright.sync_api import expect

from nucleo.models import Ejercicio

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def test_hu_1_1_recorrido_colonias_por_cp_en_peg_y_cc(datos_e2e, page, live_server, entrar):
    """CP 56900 carga colonias de Amecameca sin perder otros datos; CP inexistente deja solo «Otra (escribir)»."""
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={peg.pk}")
    page.wait_for_selector("#formulario-registro")

    page.fill("input[name=f502_dom_calle]", "Calle Pino 42")

    # 1. CP 56900 -> colonias de Amecameca
    with page.expect_response(lambda r: "/registrar/colonias/" in r.url and r.status == 200):
        page.fill("#id_f502_dom_cp", "56900")
    sel = page.locator("#id_f502_dom_colonia_select")
    opciones = sel.evaluate("s => [...s.options].map(o => o.textContent.trim())")
    assert "Amecameca Centro" in opciones
    assert "Sector Sacromonte" in opciones
    assert "Otra (escribir)" in opciones
    sel.select_option("Amecameca Centro")
    expect(page.locator("#id_f502_dom_colonia")).to_be_hidden()
    expect(page.locator("input[name=f502_dom_calle]")).to_have_value("Calle Pino 42")

    # 2. CP inexistente -> solo «Otra (escribir)» y campo de texto abierto
    with page.expect_response(lambda r: "/registrar/colonias/" in r.url and r.status == 200):
        page.fill("#id_f502_dom_cp", "57998")
    opciones_inex = sel.evaluate("s => [...s.options].map(o => o.textContent.trim())")
    assert opciones_inex == ["Otra (escribir)"]
    expect(page.locator("#id_f502_dom_colonia")).to_be_visible()
    page.fill("#id_f502_dom_colonia", "Paraje Nuevo")
    expect(page.locator("#id_f502_dom_colonia")).to_have_value("Paraje Nuevo")

    # 3. En CC (FO-PB-502), al enviar con errores de validación (AJAX), la colonia elegida se conserva (P-47)
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={cc.pk}")
    page.wait_for_selector("#formulario-registro")
    with page.expect_response(lambda r: "/registrar/colonias/" in r.url and r.status == 200):
        page.fill("#id_f502_dom_cp", "56900")
    page.locator("#id_f502_dom_colonia_select").select_option("Sector Sacromonte")
    with page.expect_response(lambda r: "/recepcion/registrar/" in r.url and r.status == 422):
        page.click("[data-prueba=boton-registrar-solicitud]")
    expect(page.locator("#id_f502_dom_colonia_select")).to_have_value("Sector Sacromonte")


def test_hu_1_1_el_codigo_postal_propone_el_municipio_sin_pisar_lo_escrito(datos_e2e, page, live_server, entrar):
    """RU-10 y RU-11: el municipio se llena por el CP si está vacío; lo escrito se respeta, también al cambiar de perfil."""
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={cc.pk}")
    page.wait_for_selector("#formulario-registro")
    cp, municipio = page.get_by_label("Código postal (50000-57999)"), page.locator("input[name=f502_dom_municipio]")

    def capturar_cp(valor):
        with page.expect_response(lambda r: "/registrar/colonias/" in r.url and r.status == 200):
            cp.fill(valor)

    capturar_cp("56900")
    expect(municipio).to_have_value("Amecameca")
    capturar_cp("57998")  # sin catálogo: no se deja el municipio del código anterior
    expect(municipio).to_have_value("")
    capturar_cp("56900")
    expect(municipio).to_have_value("Amecameca")

    # Al cambiar de perfil sigue siendo una propuesta: otro código postal la actualiza.
    def cambiar_tipo(clave):
        with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
            page.select_option("#id_tipo_persona", str(cc.tipos_persona.get(clave=clave).pk))
        page.wait_for_selector("[data-prueba=bloque-comisariado]", state="visible" if clave == "nucleo_agrario" else "detached")

    cambiar_tipo("nucleo_agrario")
    expect(municipio).to_have_value("Amecameca")
    capturar_cp("56800")
    expect(municipio).not_to_have_value("Amecameca")

    # Corregido a mano (la etiqueta lleva el foco al campo): otro código o perfil ya no lo cambia.
    page.locator("label[for=id_f502_dom_municipio]").click()
    expect(municipio).to_be_focused()
    page.keyboard.press("Control+A")
    page.keyboard.type("Toluca")
    capturar_cp("56900")
    expect(municipio).to_have_value("Toluca")
    cambiar_tipo("fisica")
    expect(municipio).to_have_value("Toluca")
