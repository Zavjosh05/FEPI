"""Recorrido Playwright del Paso 15 (Punto 9): aviso flotante con resumen, enlaces y foco al primer error."""
import pytest
from playwright.sync_api import expect

from nucleo.models import Ejercicio

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def test_nucleo_recorrido_aviso_flotante_enfoca_primer_campo_con_error(datos_e2e, page, live_server, entrar):
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={cc.pk}")
    page.wait_for_selector("#formulario-registro")

    # Enviar sin llenar campos obligatorios: debe mostrar aviso flotante con resumen y enfocar el primer error
    page.click("[data-prueba='boton-registrar-solicitud']")
    aviso = page.locator("#mensajes [data-prueba='aviso-flotante-errores']")
    expect(aviso).to_be_visible()
    expect(aviso).to_contain_text("por corregir")
    assert aviso.get_attribute("role") == "alert"

    # El elemento activo (foco) debe ser un campo marcado con is-invalid, aria-invalid y aria-describedby
    estado_foco = page.evaluate("""() => {
        const el = document.activeElement;
        return {
            tag: el ? el.tagName : "",
            name: el ? el.name : "",
            isInvalid: el ? el.classList.contains("is-invalid") : false,
            ariaInvalid: el ? el.getAttribute("aria-invalid") : null,
            ariaDescribedBy: el ? el.getAttribute("aria-describedby") : null,
        };
    }""")
    assert estado_foco["isInvalid"] is True
    assert estado_foco["ariaInvalid"] == "true"
    assert estado_foco["ariaDescribedBy"]

    # Al hacer clic en un enlace distinto del aviso flotante, el foco salta a ese campo
    enlaces = aviso.locator("a.alert-link")
    assert enlaces.count() >= 2
    primer_nombre = estado_foco["name"]
    enlaces.nth(1).click()
    segundo_nombre = page.evaluate("() => document.activeElement ? document.activeElement.name : ''")
    assert segundo_nombre and segundo_nombre != primer_nombre
