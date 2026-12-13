"""HU-1.1 · U33 (A6, PX-04): registro por pasos con las siete guías, sin perder datos ni archivos al volver."""
import re

import pytest
from playwright.sync_api import expect

from nucleo.models import Expediente

from ..test_hu_1_1_duplicados import guia  # noqa: F401

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]
SIGUIENTE, ANTERIOR = "[data-prueba=paso-siguiente]", "[data-prueba=paso-anterior]"
REGISTRAR = "[data-prueba=boton-registrar-solicitud]"
PERFIL = ("tipo_persona", "modalidad", "con_representante_legal")


@pytest.fixture
def por_pasos(datos_e2e, guia, page, context, live_server, entrar):  # noqa: F811
    """``por_pasos("CC")`` deja abierto el registro en el paso 1 y devuelve ``(envío de la guía, datos guardados)``."""
    context.add_init_script("try { localStorage.setItem('probosque.registro-vista', 'pasos'); } catch (e) {}")

    def _abrir(clave):
        exp, envio = guia(clave)
        datos = exp.datos_solicitud
        Expediente.objects.filter(pk=exp.pk).delete()
        entrar(envio.usuario)
        page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={envio.datos['ejercicio']}")
        expect(page.locator("[data-prueba=pasos-registro]")).to_be_visible()
        return envio, datos
    return _abrir


def _perfil(page, envio):
    """Paso 1: cada cambio vuelve a pintar el formulario en el servidor."""
    for nombre in PERFIL:
        valor = envio.datos.get(nombre)
        campo = page.locator(f'[name="{nombre}"]')
        if not valor or not campo.count():
            continue
        es_casilla = campo.get_attribute("type") == "checkbox"
        if (campo.is_checked() if es_casilla else campo.input_value() == str(valor)):
            continue
        with page.expect_response(re.compile("/recepcion/registrar/campos/")):
            campo.check() if es_casilla else campo.select_option(str(valor))
        page.wait_for_function("() => !document.querySelector('.htmx-request, .htmx-swapping, .htmx-settling')")


def _llenar_paso(page, envio):
    """Llena, en el orden de la pantalla, lo que la guía captura y este paso muestra."""
    nombres = page.eval_on_selector_all(
        "[data-paso]:not([hidden]) [name]", "els => [...new Set(els.map(e => e.name))]")
    for nombre in nombres:
        campo = page.locator(f'[data-paso]:not([hidden]) [name="{nombre}"]').first
        if nombre in envio.archivos:
            archivo, contenido = envio.archivos[nombre]
            campo.set_input_files({"name": archivo, "mimeType": "application/octet-stream", "buffer": contenido})
            continue
        valor = envio.datos.get(nombre)
        if nombre in ("ejercicio", *PERFIL) or valor in (None, "") or campo.is_disabled():
            continue
        tipo = campo.evaluate("e => e.tagName === 'SELECT' ? 'select' : e.type")
        if nombre == "grupos_prioritarios":
            for v in valor if isinstance(valor, list) else [valor]:
                if not page.locator(f"#id_gp_{v}").is_checked():
                    page.click(f'label[for="id_gp_{v}"]')
        elif tipo == "select":
            if nombre == "f502_dom_colonia_select":  # la lista llega con el código postal
                page.wait_for_function("v => [...document.querySelector('[name=f502_dom_colonia_select]').options].some(o => o.value === v)", arg=str(valor))
            campo.select_option(str(valor))
        elif tipo == "checkbox":
            campo.check()
        elif campo.is_visible():
            campo.fill(str(valor))
            if nombre == "f502_dom_cp":
                campo.blur()


@pytest.mark.parametrize("clave", ["CC", "CC_PERSONA_MORAL", "MFS", "PS", "RHF", "PSA", "PEG"])
def test_hu_1_1_recorrido_por_pasos_con_cada_guia(por_pasos, page, clave):
    envio, esperados = por_pasos(clave)
    _perfil(page, envio)
    for paso in range(1, 6):
        assert page.eval_on_selector_all("[data-paso]:not([hidden])", "els => [...new Set(els.map(e => e.dataset.paso))]") == [str(paso)]
        _llenar_paso(page, envio)
        if paso < 5:
            expect(page.locator(REGISTRAR)).to_be_hidden()
            page.click(SIGUIENTE)
    expect(page.locator("[data-prueba=resultado-esperado]")).to_have_text("Se registrará con folio y acuse de recepción.")
    page.click(REGISTRAR)
    page.wait_for_url(re.compile(r"/recepcion/expediente/"))
    exp = Expediente.objects.get()
    assert exp.acuses.filter(tipo="recepcion").exists()
    # El navegador envía la opción que la lista trae elegida; el cliente de la guía la deja vacía.
    for clave_extra in ("prestador_ptrfi", "asesoria_tecnica"):
        if esperados["programa_extra"].get(clave_extra) == "":
            esperados["programa_extra"][clave_extra] = {"prestador_ptrfi": "no", "asesoria_tecnica": "por_definir"}[clave_extra]
    assert exp.datos_solicitud == esperados


def test_hu_1_1_recorrido_volver_conserva_datos_y_archivos(por_pasos, page):
    envio, _ = por_pasos("CC")
    _perfil(page, envio)
    page.click(SIGUIENTE)
    page.fill("#id_solicitante_nombre", "Nombre que no se pierde")
    page.press("#id_solicitante_nombre", "Enter")  # avanza, no registra
    expect(page.locator("[data-ir-paso='3']")).to_have_attribute("aria-current", "step")
    page.click("[data-ir-paso='4']")
    nombre = next(n for n in envio.archivos if n.startswith("doc_archivo_"))
    archivo, contenido = envio.archivos[nombre]
    page.set_input_files(f'[name="{nombre}"]', {"name": archivo, "mimeType": "application/pdf", "buffer": contenido})
    for _ in range(2):
        page.click(ANTERIOR)
    expect(page.locator("#id_solicitante_nombre")).to_have_value("Nombre que no se pierde")
    assert page.locator(f'[name="{nombre}"]').evaluate("e => e.files.length") == 1
    page.click("[data-prueba=cambiar-vista]")  # todo en una página
    expect(page.locator(REGISTRAR)).to_be_visible()
    expect(page.locator("#id_nombre_predio")).to_be_visible()
    expect(page.locator("#id_solicitante_nombre")).to_have_value("Nombre que no se pierde")
    assert not Expediente.objects.exists()


def test_hu_1_1_recorrido_un_error_abre_su_paso(por_pasos, page):
    envio, _ = por_pasos("CC")
    _perfil(page, envio)
    page.click("[data-ir-paso='5']")
    resumen = page.locator("[data-prueba=resumen-registro]")
    expect(resumen).to_contain_text(re.compile(r"Persona: faltan \d+ datos"))
    expect(resumen).to_contain_text("Nombre del predio")
    expect(resumen).to_contain_text("CC-REQ-06 sin archivo")
    page.click(REGISTRAR)
    expect(page.locator("[data-ir-paso='2']")).to_have_attribute("aria-current", "step")  # el primer error es de la persona
    expect(page.locator(".is-invalid:visible").first).to_be_visible()
    page.click("[data-ir-paso='5']")
    resumen.get_by_text(re.compile(r"^Predio: faltan")).click()
    resumen.get_by_role("button", name="Nombre del predio").click()
    expect(page.locator("#id_nombre_predio")).to_be_focused()


def test_hu_1_1_recorrido_distingue_aviso_de_acuse(por_pasos, page):
    envio, _ = por_pasos("CC")
    _perfil(page, envio)
    for _ in range(4):
        _llenar_paso(page, envio)
        page.click(SIGUIENTE)
    _llenar_paso(page, envio)
    expect(page.locator("[data-prueba=resultado-esperado]")).to_contain_text("acuse de recepción")
    page.click("[data-ir-paso='4']")
    page.select_option('[name="doc_estado_CC-REQ-13"]', "faltante")
    page.click(SIGUIENTE)
    expect(page.locator("[data-prueba=resultado-esperado]")).to_contain_text("aviso de documentación faltante (1)")


def test_hu_1_1_recorrido_avisa_los_archivos_que_dejan_de_aplicar(por_pasos, page):
    envio, _ = por_pasos("CC_PERSONA_MORAL")
    _perfil(page, envio)
    page.click("[data-ir-paso='4']")
    archivo = {"name": "acta_constitutiva.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 acta"}
    page.set_input_files('[name="doc_archivo_CC-REQ-18"]', archivo)
    page.click("[data-ir-paso='1']")

    def _tipo(etiqueta):
        with page.expect_response(re.compile("/recepcion/registrar/campos/")):
            page.select_option("#id_tipo_persona", value=page.evaluate(
                "t => [...document.querySelector('#id_tipo_persona').options].find(o => o.text.startsWith(t)).value", etiqueta))
    _tipo("Persona física")
    aviso = page.locator("[data-prueba=archivos-fuera]")
    expect(aviso).to_contain_text("CC-REQ-18 (acta_constitutiva.pdf)")
    _tipo("Persona jurídico colectiva")
    expect(aviso).to_be_hidden()
    assert page.locator('[name="doc_archivo_CC-REQ-18"]').evaluate("e => e.files[0].name") == "acta_constitutiva.pdf"
