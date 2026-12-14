"""Registro por pantalla a partir de los datos de una guía."""
import re
from types import SimpleNamespace

from playwright.sync_api import expect

from nucleo.models import Expediente
from . import _guia

PERFIL = ("tipo_persona", "modalidad", "con_representante_legal")


def _perfil(page, envio):
    """Paso 1: cada cambio vuelve a pintar el formulario en el servidor."""
    for nombre in ("ejercicio", *PERFIL):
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
                expect(campo).not_to_have_attribute("aria-busy", "true")
                expect(campo.locator(f'option[value="{valor}"]')).to_have_count(1)
            campo.select_option(str(valor))
        elif tipo == "checkbox":
            campo.check()
        elif nombre == "f502_dom_colonia" and page.locator("[name=f502_dom_colonia_select]").count():
            # La colonia de la guía ya se eligió en la lista. El campo libre se oculta al cargar las opciones.
            if envio.datos.get("f502_dom_colonia_select") == "__otra__":
                campo.fill(str(valor))
        elif campo.is_visible():
            campo.fill(str(valor))
            if nombre == "f502_dom_cp":
                campo.blur()


def preparar_envio(clave):
    """Copia de la guía que se puede adaptar antes de abrir el registro."""
    _, datos, archivos = _guia.preparar(clave)
    return SimpleNamespace(datos=datos, archivos={k: (v.name, v.read()) for k, v in archivos.items()})


def registrar_por_pantalla(clave, page, entrar, *, envio=None):
    """Las listas se consultan para traducir etiquetas. Solo el navegador registra la solicitud."""
    if envio is None:
        envio = preparar_envio(clave)
    entrar(_guia.captura(clave)["usuario_ventanilla"])
    with page.expect_navigation():
        capturar_por_pantalla(page, envio)
    folio = page.locator(".folio-titulo").inner_text()
    exp = Expediente.objects.get(folio=folio)
    assert exp.programa.clave == clave and exp.acuses.filter(tipo="recepcion").count() == 1
    return exp


def capturar_por_pantalla(page, envio):
    """Con la sesión de la ventanilla abierta: llena los cinco pasos y pulsa «Registrar solicitud», sin esperar el folio
    (U46: lo usan también los intentos que la recepción debe detener)."""
    page.get_by_role("link", name="+ Registrar solicitud").click()
    expect(page.locator("[data-prueba=pasos-registro]")).to_be_visible()
    if page.locator("[data-prueba=paso-siguiente]").is_hidden():
        page.click("[data-prueba=cambiar-vista]")
    expect(page.locator("[data-prueba=paso-siguiente]")).to_be_visible()
    _perfil(page, envio)
    for n in range(1, 6):
        _llenar_paso(page, envio)
        if n < 5:
            page.click("[data-prueba=paso-siguiente]")
    expect(page.locator("[data-prueba=resultado-esperado]")).to_contain_text("folio y acuse")
    page.click("[data-prueba=boton-registrar-solicitud]")
