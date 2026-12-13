"""Recorrido Playwright de U49 y U50 (HU-1.1): recuperar el registro anterior, registrar y repetir el envío."""
import re

import pytest
from playwright.sync_api import expect

from nucleo.models import Expediente

from ..test_hu_1_1_continuidad import anterior  # noqa: F401
from ..test_hu_1_1_duplicados import guia  # noqa: F401

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def _archivo(envio, nombre):
    nombre_archivo, contenido = envio.archivos[nombre]
    return {"name": nombre_archivo, "mimeType": "application/octet-stream", "buffer": contenido}


def _completar(page, envio, saltar=()):
    """Lo que no se recupera: documentos, fechas, declaratoria y avisos, con los valores de la guía."""
    for nombre in envio.archivos:
        if nombre not in saltar:
            campo = page.locator(f'input[type=file][name="{nombre}"]')
            if campo.count():
                campo.set_input_files(_archivo(envio, nombre))
    escrito = page.locator('input[type=file][name="doc_archivo_PEG-REQ-18"]')
    if escrito.count():  # lo único obligatorio al ratificar (8.1.2 k)
        escrito.set_input_files({"name": "ratificacion.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 prueba"})
    for nombre, valor in envio.datos.items():
        if nombre.startswith("doc_fecha_"):
            campo = page.locator(f'input[name="{nombre}"]')
            if campo.count() and campo.is_enabled():
                campo.fill(valor)
    for nombre in ("declaratoria_aceptada", "f502_aviso_privacidad"):
        if page.locator(f'input[name="{nombre}"]').count():
            page.check(f'input[name="{nombre}"]')


def test_hu_1_1_recorrido_recuperar_el_registro_anterior(datos_e2e, anterior, page, live_server, entrar):  # noqa: F811
    exp, envio = anterior("PEG")
    total = Expediente.objects.count()
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={_peg().pk}")
    # Un archivo elegido antes de recuperar los datos se conserva.
    primero = next(n for n in envio.archivos if n.startswith("doc_archivo_"))
    page.set_input_files(f'input[name="{primero}"]', _archivo(envio, primero))
    page.fill("#id_nombre_predio", "Nombre escrito antes")
    page.check("#id_es_refrendo")
    buscador = page.locator("#id_buscar_antecedente")
    expect(buscador).to_be_visible()

    # Si la consulta falla se puede reintentar; no se toma como «sin resultados».
    page.route("**/registrar/antecedentes/", lambda r: r.abort())
    buscador.fill(exp.predio.nombre)
    page.click("[data-prueba=buscar-antecedente]")
    expect(page.locator("[data-prueba=fallo-busqueda]")).to_contain_text("intentar de nuevo")
    page.unroute("**/registrar/antecedentes/")

    # Con el teclado: Enter busca y no envía el formulario.
    buscador.press("Enter")
    expect(page.locator("[data-prueba=antecedente]")).to_have_count(1)
    expect(page.locator("[data-prueba=antecedente]")).to_contain_text(exp.folio)
    assert "/registrar/" in page.url and exp.predio.nombre not in page.url
    page.locator("[data-prueba=ver-antecedente]").press("Enter")
    vista = page.locator("[data-prueba=vista-antecedente]")
    expect(vista).to_contain_text(exp.persona_beneficiaria.nombre)
    expect(vista).to_contain_text("31/05/2027")
    expect(vista.locator("[data-prueba=reemplaza]")).to_contain_text("Nombre escrito antes")
    expect(page.locator("#id_nombre_predio")).to_have_value("Nombre escrito antes")  # todavía no cambia
    page.locator("[data-prueba=recuperar-antecedente]").press("Enter")

    aviso = page.locator("[data-prueba=antecedente-recuperado]")
    expect(aviso).to_contain_text(exp.folio)
    expect(aviso).to_be_focused()
    expect(aviso).to_be_in_viewport()
    expect(page.locator("#id_nombre_predio")).to_have_value(exp.predio.nombre)
    expect(page.locator("#id_beneficiaria_curp")).to_have_value(exp.persona_beneficiaria.curp)
    expect(page.locator("#id_folio_predio")).to_have_value(exp.folio)
    expect(page.locator("#id_declaratoria")).not_to_be_checked()
    assert page.locator(f'input[name="{primero}"]').evaluate("e => e.files.length") == 1

    _completar(page, envio, saltar={primero})
    page.click("[data-prueba=boton-registrar-solicitud]")
    page.wait_for_url(re.compile(r"/recepcion/expediente/PEG-2026-"))
    nuevo = Expediente.objects.exclude(pk=exp.pk).get()
    assert Expediente.objects.count() == total + 1 and nuevo.es_refrendo
    expect(page.locator("main")).to_contain_text(exp.folio)  # el expediente nuevo enlaza al anterior


def test_hu_1_1_recorrido_reintento_tras_perder_la_respuesta(datos_e2e, anterior, page, live_server, entrar):  # noqa: F811
    """El servidor registra, la respuesta no llega y la persona pulsa otra vez: el mismo folio."""
    exp, envio = anterior("PEG")
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={_peg().pk}")
    page.check("#id_es_refrendo")
    page.fill("#id_buscar_antecedente", exp.folio)
    page.click("[data-prueba=buscar-antecedente]")
    page.click("[data-prueba=ver-antecedente]")
    page.click("[data-prueba=recuperar-antecedente]")
    expect(page.locator("[data-prueba=antecedente-recuperado]")).to_be_visible()
    _completar(page, envio)

    perdidas = []

    def perder_la_primera(route):
        if route.request.method == "POST" and not perdidas:
            perdidas.append(route.fetch().status)
            route.abort()
        else:
            route.continue_()
    page.route(re.compile(r"/recepcion/registrar/(\?.*)?$"), perder_la_primera)
    boton = page.locator("[data-prueba=boton-registrar-solicitud]")
    boton.click()
    expect(page.locator("#mensajes, [data-prueba^=errores], .alert-danger").first).to_contain_text("comunicarse con el servidor")
    assert perdidas == [200] and Expediente.objects.exclude(pk=exp.pk).count() == 1
    nuevo = Expediente.objects.exclude(pk=exp.pk).get()
    boton.click()
    page.wait_for_url(f"**/recepcion/expediente/{nuevo.folio}/**")
    expect(page.locator("#mensajes")).to_contain_text(f"ya estaba registrada con el folio {nuevo.folio}")
    assert Expediente.objects.exclude(pk=exp.pk).count() == 1


def test_hu_1_1_recorrido_folio_que_el_sistema_no_tiene(datos_e2e, anterior, page, live_server, entrar):  # noqa: F811
    """U51: sin historial se captura folio y año; los datos se escriben a mano y el expediente dice «Por verificar»."""
    exp, envio = anterior("PEG")
    Expediente.objects.filter(pk=exp.pk).delete()
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={_peg().pk}")
    page.check("#id_es_refrendo")
    page.fill("#id_buscar_antecedente", "Ejido sin registro")
    page.press("#id_buscar_antecedente", "Enter")
    expect(page.locator("[data-prueba=sin-antecedentes]")).to_contain_text("no está en el sistema")
    page.focus("#id_folio_externo")
    page.keyboard.press("Space")
    expect(page.locator("[data-prueba=aviso-folio-externo]")).to_contain_text("Por verificar")
    page.get_by_label("Folio anterior, como aparece en el documento").fill("PBQ/0047/25")
    page.get_by_label("Año del folio anterior").fill("2026")
    for nombre, valor in envio.datos.items():
        campo = page.locator(f'#formulario-registro [name="{nombre}"]')
        if nombre.startswith(("doc_", "firma_")) or campo.count() != 1 or not campo.is_visible():
            continue
        tipo = campo.evaluate("e => e.tagName === 'SELECT' ? 'select' : e.type")
        if tipo == "select":
            if campo.input_value() != str(valor) and nombre != "ejercicio":
                campo.select_option(str(valor))
        elif tipo == "checkbox":
            campo.check()
        else:
            campo.fill(str(valor))
    _completar(page, envio)
    boton = page.locator("[data-prueba=boton-registrar-solicitud]")
    boton.click()
    expect(page.locator("#mensajes")).to_contain_text("anterior a 2026")
    assert page.locator("input[type=file]").evaluate_all(
        "es => es.filter(e => e.files.length).length") == len(envio.archivos) + 1  # con el escrito de ratificación
    page.get_by_label("Año del folio anterior").fill("2025")
    boton.click()
    page.wait_for_url(re.compile(r"/recepcion/expediente/PEG-2026-"))
    expect(page.locator("[data-prueba=registro-anterior]")).to_contain_text("PBQ/0047/25")
    expect(page.locator("[data-prueba=registro-anterior]")).to_contain_text("Por verificar")


def _peg():
    from nucleo.models import Ejercicio

    return Ejercicio.objects.get(programa__clave="PEG", anio=2026)
