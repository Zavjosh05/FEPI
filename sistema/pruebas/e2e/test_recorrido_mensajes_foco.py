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

    # Enviar sin llenar campos obligatorios: debe mostrar SOLO aviso flotante (sin recuadro arriba) y enfocar el primer error
    page.click("[data-prueba='boton-registrar-solicitud']")
    aviso = page.locator("#mensajes [data-prueba='aviso-flotante-errores']")
    expect(aviso).to_be_visible()
    expect(aviso).to_contain_text("por corregir")
    assert aviso.get_attribute("role") == "alert"
    assert page.locator("[data-prueba='error-registro']").count() == 0

    # El elemento activo (foco) debe ser el primer campo en orden visual del formulario, con is-invalid, aria-invalid y aria-describedby
    estado_foco = page.evaluate("""() => {
        const el = document.activeElement;
        return {
            tag: el ? el.tagName : "",
            name: el ? el.name : "",
            isInvalid: el ? el.classList.contains("is-invalid") : false,
            resaltado: el ? el.classList.contains("campo-error-resaltado") : false,
            ariaInvalid: el ? el.getAttribute("aria-invalid") : null,
            ariaDescribedBy: el ? el.getAttribute("aria-describedby") : null,
        };
    }""")
    assert estado_foco["isInvalid"] is True
    assert estado_foco["resaltado"] is True
    assert estado_foco["ariaInvalid"] == "true"
    assert estado_foco["ariaDescribedBy"]

    # Los enlaces del aviso flotante están ordenados de arriba abajo en el DOM
    enlaces_orden = page.evaluate("""() => {
        const links = Array.from(document.querySelectorAll("#mensajes [data-prueba='aviso-flotante-errores'] a.alert-link"));
        const targets = links.map(a => document.getElementById((a.getAttribute("href") || "").slice(1))).filter(Boolean);
        for (let i = 1; i < targets.length; i++) {
            if (targets[i - 1] !== targets[i] && !(targets[i - 1].compareDocumentPosition(targets[i]) & Node.DOCUMENT_POSITION_FOLLOWING)) {
                return false;
            }
        }
        return targets.length >= 2;
    }""")
    assert enlaces_orden is True

    # El botón «Siguiente error» avanza en orden por los campos con error
    btn_sig = aviso.locator("[data-prueba='boton-siguiente-error']")
    expect(btn_sig).to_be_visible()
    primer_nombre = estado_foco["name"]
    btn_sig.click()
    segundo_nombre = page.evaluate("() => document.activeElement ? document.activeElement.name : ''")
    assert segundo_nombre and segundo_nombre != primer_nombre

    # Escenario explícito de 3 errores (CURP, superficie y archivo): foco en orden DOM y avance con «Siguiente error»
    page.evaluate("""() => {
        const form = document.getElementById("formulario-registro");
        window.ProbosqueAvisos.mostrarErroresFormulario(form, {
            field_errors: {
                doc_archivo_CC_REQ_06: ["Falta archivo"],
                superficie_solicitada_ha: ["Superficie fuera de rango"],
                curp: ["CURP no válida"],
                "doc_archivo_CC-REQ-06": ["Falta adjuntar identificación"],
            },
            non_field_errors: ["Error general de prueba"],
        });
    }""")
    # Orden DOM en registrar.html: curp (sección 2) -> superficie_solicitada_ha (sección 3) -> doc_archivo_CC-REQ-06 (sección 4)
    assert page.evaluate("() => document.activeElement ? document.activeElement.name : ''") == "curp"
    aviso = page.locator("#mensajes [data-prueba='aviso-flotante-errores']")
    aviso.locator("[data-prueba='boton-siguiente-error']").click()
    assert page.evaluate("() => document.activeElement ? document.activeElement.name : ''") == "superficie_solicitada_ha"
    aviso.locator("[data-prueba='boton-siguiente-error']").click()
    # El tercer campo es un input[type=file] (enfoca el input o su botón visible de elegir archivo)
    tercero_ok = page.evaluate("""() => {
        const el = document.activeElement;
        if (!el) return false;
        if (el.name === "doc_archivo_CC-REQ-06") return true;
        const fila = el.closest("tr[data-req-clave='CC-REQ-06']");
        return Boolean(fila);
    }""")
    assert tercero_ok is True

    # Al cerrar el aviso flotante no cambia document.documentElement.clientWidth (sin barra de desplazamiento transitoria)
    ancho_antes = page.evaluate("() => document.documentElement.clientWidth")
    aviso.locator(".btn-close").click()
    ancho_durante = page.evaluate("() => document.documentElement.clientWidth")
    expect(aviso).to_be_hidden()
    ancho_despues = page.evaluate("() => document.documentElement.clientWidth")
    assert ancho_antes == ancho_durante == ancho_despues
