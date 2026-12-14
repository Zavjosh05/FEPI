"""HU-1.1 · Recorridos Playwright de mejoras del registro (ME-01, ME-02, ME-03 y ME-04)."""
import re

import pytest
from playwright.sync_api import expect

from nucleo.models import Ejercicio, Municipio, Usuario
from recepcion import servicios
from recepcion.models import EstadoRevision

from ._pasos_registro import _perfil
from ..test_hu_1_1_continuidad import anterior  # noqa: F401
from ..test_hu_1_1_duplicados import guia  # noqa: F401

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]
PDF_MINIMO = b"%PDF-1.4\n%%EOF\n"


def _esperar_htmx(page, selector=None):
    if selector:
        page.wait_for_function(
            "sel => { const el = document.querySelector(sel);"
            " return !!(el && el['htmx-internal-data'] && el['htmx-internal-data'].initHash); }",
            arg=selector,
        )
    page.wait_for_function("() => !document.querySelector('.htmx-request, .htmx-swapping, .htmx-settling')")


def test_hu_1_1_recorrido_me01_refrendo_sin_registro_anterior(
    datos_e2e, anterior, page, context, live_server, entrar  # noqa: F811
):
    """ME-01: marcar refrendo sin registro anterior avisa en paso 1, bloquea promesa de acuse en paso 5 y enfoca el paso 1."""
    context.add_init_script("try { localStorage.setItem('probosque.registro-vista', 'pasos'); } catch (e) {}")
    exp, envio = anterior("CC")
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)

    entrar(envio.usuario)
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={cc.pk}")
    expect(page.locator("[data-prueba=pasos-registro]")).to_be_visible()
    _perfil(page, envio)

    _esperar_htmx(page, "#id_es_refrendo")
    with page.expect_response(re.compile(r"/recepcion/registrar/campos/")):
        page.check("#id_es_refrendo")
    _esperar_htmx(page)

    bloque = page.locator('[data-prueba="bloque-registro-anterior"]')
    expect(bloque).to_be_visible()
    expect(bloque.locator('[data-prueba="aviso-refrendo-pendiente"]')).to_be_visible()

    page.click("[data-ir-paso='5']")
    resumen = page.locator("#resumen-registro")
    expect(resumen).to_contain_text("Programa y registro anterior: falta 1 dato")
    expect(resumen).to_contain_text("Registro anterior")
    boton_registrar = page.locator('[data-prueba="boton-registrar-solicitud"]')
    expect(boton_registrar).to_have_text("Registrar solicitud")
    expect(boton_registrar).not_to_contain_text(re.compile(r"acuse", re.I))

    resumen.get_by_role("button", name=re.compile(r"Registro anterior")).click()
    expect(page.locator("[data-ir-paso='1']")).to_have_attribute("aria-current", "step")
    page.wait_for_function(
        "() => ['id_buscar_antecedente', 'id_folio_predio'].includes(document.activeElement && document.activeElement.id)"
    )

    page.fill("#id_buscar_antecedente", exp.folio)
    page.click('[data-prueba="buscar-antecedente"]')
    page.locator('[data-prueba="ver-antecedente"]').click()
    with page.expect_response(re.compile(r"/recepcion/registrar/campos/")):
        page.locator('[data-prueba="recuperar-antecedente"]').click()
    _esperar_htmx(page)
    expect(page.locator('[data-prueba="antecedente-recuperado"]')).to_be_visible()
    expect(page.locator('[data-prueba="aviso-refrendo-pendiente"]')).to_be_hidden()

    page.click("[data-ir-paso='5']")
    expect(resumen).not_to_contain_text("Registro anterior")

    page.click("[data-ir-paso='1']")
    _esperar_htmx(page, "#id_es_refrendo")
    with page.expect_response(re.compile(r"/recepcion/registrar/campos/")):
        page.uncheck("#id_es_refrendo")
    _esperar_htmx(page)
    expect(page.locator('[data-prueba="bloque-registro-anterior"]')).to_have_count(0)


def test_hu_1_1_recorrido_me02_y_me03_peg_sin_mapa_y_criterios_separados(datos_e2e, page, live_server, entrar):
    """ME-02 y ME-03: PEG omite el mapa municipal sin perder la Delegación, separa criterios 8.1.2 de persona cobeneficiaria 8.1.6 h; los otros 5 programas conservan el mapa."""
    entrar("del_amecameca")
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={peg.pk}")

    expect(page.locator("#mapa-municipio-registro")).to_have_count(0)
    amecameca = Municipio.objects.get(nombre="Amecameca")
    _esperar_htmx(page, "#id_municipio")
    with page.expect_response(re.compile(r"/recepcion/registrar/delegacion/")):
        page.select_option("#id_municipio", str(amecameca.pk))
    expect(page.locator("#delegacion-municipio")).to_contain_text("Delegación Regional Forestal Amecameca")

    seccion = page.locator('[data-prueba="seccion-programa"]')
    expect(seccion).to_be_visible()
    grupos = seccion.locator('[data-prueba="grupo-campos"]')
    expect(grupos).to_have_count(2)

    criterios = grupos.nth(0)
    expect(criterios).to_contain_text("Criterios de priorización con puntaje")
    expect(criterios).not_to_contain_text("Persona cobeneficiaria")

    cobeneficiaria = grupos.nth(1)
    expect(cobeneficiaria).to_contain_text("Persona cobeneficiaria")
    expect(cobeneficiaria).to_contain_text("no suma puntos")
    expect(cobeneficiaria).not_to_contain_text("Criterio 8.1.2 h)")

    expect(seccion.get_by_label(re.compile(r"Criterio 8\.1\.2 h\)"))).to_be_visible()
    expect(seccion.get_by_label("Registrar una persona cobeneficiaria")).to_be_visible()
    expect(seccion).to_contain_text("ROP 8.1.6, inciso h")
    orden = seccion.evaluate(
        "s => {"
        " const c = s.querySelector('#din_peg_criterio_victima_genero');"
        " const g = s.querySelectorAll('[data-prueba=\"grupo-campos\"]')[1];"
        " const r = s.querySelector('#din_peg_registrar_cobeneficiaria');"
        " return Boolean(c && g && r"
        "  && (c.compareDocumentPosition(g) & Node.DOCUMENT_POSITION_FOLLOWING)"
        "  && (g.compareDocumentPosition(r) & Node.DOCUMENT_POSITION_FOLLOWING));"
        "}"
    )
    assert orden, "El criterio 8.1.2 h) debe quedar antes del separador de Persona cobeneficiaria y la casilla 8.1.6 h después"

    for clave in ("CC", "MFS", "PS", "RHF", "PSA"):
        ej = Ejercicio.objects.get(programa__clave=clave, anio=2026)
        page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={ej.pk}")
        expect(page.locator("#mapa-municipio-registro")).to_have_class(re.compile(r"\bleaflet-container\b"))


@pytest.mark.parametrize("clave", ["CC", "MFS", "PS", "RHF", "PSA", "PEG"])
def test_hu_1_1_recorrido_me04_entregado_sin_archivo_por_programa(
    datos_e2e, page, context, live_server, entrar, clave
):
    """ME-04: las filas obligatorias inician vacías; elegir Entregado sin archivo avisa en la fila y en el resumen, y se limpia al adjuntar PDF (o marcar «Ya obra en PROBOSQUE» en PEG-REQ-02)."""
    context.add_init_script("try { localStorage.setItem('probosque.registro-vista', 'pasos'); } catch (e) {}")
    ej = Ejercicio.objects.get(programa__clave=clave, anio=2026)

    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={ej.pk}")
    expect(page.locator("[data-prueba=pasos-registro]")).to_be_visible()

    page.click("[data-ir-paso='4']")
    filas = page.locator("#tabla-documentos-registro tr.req-obligatorio")
    total = filas.count()
    assert total > 0, f"{clave}: no hay filas obligatorias en la tabla de documentos"

    fila = None
    req_clave = None
    for i in range(total):
        candidata = filas.nth(i)
        expect(candidata.locator('select[name^="doc_estado_"]')).to_have_value("")
        rc = candidata.get_attribute("data-req-clave")
        if fila is None and rc and rc not in ("PEG-REQ-17", "MFS-REQ-17"):
            fila = candidata
            req_clave = rc
    assert fila is not None and req_clave is not None, f"{clave}: no se encontró requisito obligatorio PDF"

    select_estado = fila.locator('select[name^="doc_estado_"]')
    expect(select_estado).to_have_value("")
    select_estado.select_option("entregado")

    aviso = fila.locator('[data-prueba="aviso-entregado-sin-archivo"]')
    expect(aviso).to_be_visible()
    expect(aviso).to_contain_text("Adjunte el archivo o márquelo como Faltante")

    page.click("[data-ir-paso='5']")
    resumen = page.locator("#resumen-registro")
    expect(resumen).to_contain_text(f"{req_clave} sin archivo")

    page.click("[data-ir-paso='4']")
    fila.locator('input[type="file"]').set_input_files(
        {"name": f"{req_clave}.pdf", "mimeType": "application/pdf", "buffer": PDF_MINIMO}
    )
    expect(aviso).to_be_hidden()

    page.click("[data-ir-paso='5']")
    expect(resumen).not_to_contain_text(f"{req_clave} sin archivo")

    if clave == "PEG":
        page.click("[data-ir-paso='4']")
        fila_pb = page.locator('#tabla-documentos-registro tr[data-req-clave="PEG-REQ-02"]')
        expect(fila_pb).to_be_visible()
        if req_clave == "PEG-REQ-02":
            fila_pb.locator('input[type="file"]').set_input_files([])
            fila_pb.locator('select[name="doc_estado_PEG-REQ-02"]').select_option("")
        fila_pb.locator('select[name="doc_estado_PEG-REQ-02"]').select_option("entregado")
        aviso_pb = fila_pb.locator('[data-prueba="aviso-entregado-sin-archivo"]')
        expect(aviso_pb).to_be_visible()
        fila_pb.locator("#pb_PEG-REQ-02").check()
        expect(aviso_pb).to_be_hidden()
        page.click("[data-ir-paso='5']")
        expect(resumen).not_to_contain_text("PEG-REQ-02 sin archivo")


def test_hu_1_1_recorrido_me04_pestana_requisitos_entregado_sin_archivo(datos_e2e, page, live_server, entrar):
    """ME-04 en la pestaña «Requisitos» del expediente: elegir Entregado sin archivo muestra el aviso y desaparece al adjuntar un PDF."""
    from convocatorias.documentos_formato import claves_generadas_sistema

    usuario = Usuario.objects.get(username="del_amecameca")
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    datos = servicios.DatosSolicitud(
        ejercicio=cc,
        municipio=Municipio.objects.get(nombre="Amecameca"),
        nombre_predio="Predio Aviso Requisitos",
        tipo_persona=cc.tipos_persona.get(clave="fisica"),
        modalidad=cc.modalidades.get(clave="reforestacion"),
        solicitante_nombre="Silvia Romero Ávila",
        solicitante_tipo="fisica",
    )
    exp = servicios.registrar_solicitud(usuario, datos)
    generados = claves_generadas_sistema("CC")
    rev = (
        exp.revisiones.select_related("requisito")
        .filter(requisito__requiere_documento=True, requisito__opcional=False)
        .exclude(requisito__clave__in=generados)
        .first()
    )
    assert rev is not None
    servicios.revisar_requisito(
        usuario, rev, EstadoRevision.FALTANTE, observaciones="Se entregará en ventanilla."
    )

    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=requisitos")
    fila = page.locator(f'tbody.req-fila[data-clave="{rev.requisito.clave}"]')
    expect(fila).to_be_visible()
    fila.locator("button:has-text('Revisar')").click()
    form = fila.locator("form")
    expect(form).to_be_visible()

    form.locator('select[name="estado"]').select_option("entregado")
    aviso = fila.locator('[data-prueba="aviso-entregado-sin-archivo"]')
    expect(aviso).to_be_visible()

    form.locator('input[name="archivo"]').set_input_files(
        {"name": f"{rev.requisito.clave}.pdf", "mimeType": "application/pdf", "buffer": PDF_MINIMO}
    )
    expect(aviso).to_be_hidden()
