"""HU-8.5 y HU-8.7 · Relevos que deben verse en la bandeja y en el acta del verificador."""
from datetime import date

import pypdfium2 as pdfium
from django.urls import reverse
from playwright.sync_api import expect

from ejecucion import verificacion
from nucleo import asignacion, reloj
from nucleo.demo import completar_requisitos
from nucleo.models import EtapaAsignacion
from recepcion import servicios

from pruebas.fixtures_m2 import *  # noqa: F401,F403
from pruebas.fixtures_m3 import *  # noqa: F401,F403
from pruebas.fixtures_m4 import *  # noqa: F401,F403
from pruebas.fixtures_m5 import *  # noqa: F401,F403
from pruebas.test_hu_4_2 import _por_verificar
from pruebas.test_hu_8_7 import _png_evidencia


def test_hu_8_5_relevo_entre_delegacion_y_direccion(datos_e2e, nueva_solicitud, usuarios, page, entrar):
    """Se toman las dos etapas en pantalla. Los servicios preparan la visita y el envío entre ambas tomas."""
    exp = nueva_solicitud()
    entrar("del_amecameca")
    fila = page.locator(".tabla-bandeja tr").filter(has_text=exp.folio)
    tomar = fila.get_by_role("button", name="Tomar", exact=True)
    tomar.click()
    expect(page.locator("#cuenta-mios")).to_have_text("1")

    completar_requisitos(usuarios["del_amecameca"], exp)
    servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    page.reload()
    expect(page.locator("#cuenta-mios")).to_have_text("0")
    entrar("tit_drff")
    expect(page.locator("#cuenta-sin-asignar")).to_have_text("1")
    entrar("dir_drff")
    expect(tomar).to_be_visible()
    tomar.click()
    expect(page.locator("#cuenta-mios")).to_have_text("1")
    expect(tomar).to_have_count(0)
    assert set(exp.asignaciones.filter(vigente=True).values_list("etapa", "responsable_id")) == {
        (EtapaAsignacion.RECEPCION, usuarios["del_amecameca"].pk),
        (EtapaAsignacion.VALIDACION, usuarios["dir_drff"].pk),
    }


def test_hu_8_7_aclaracion_de_compromiso_y_acta_pdf(datos_e2e, pagada, usuarios, page, live_server, contrasena):
    """Se prepara CC hasta la asignación. Desde ahí se usa el formulario real y se lee el PDF generado."""
    exp = _por_verificar(pagada, usuarios, "CC", "2026-11-12 10:00", date(2026, 11, 11))
    ver = usuarios["ver_amecameca"]
    asignacion.asignar_manual(usuarios["tit_amecameca"], exp, EtapaAsignacion.VERIFICACION, ver)
    with reloj.en("2026-11-20 10:00"):
        page.goto(f"{live_server.url}/entrar/")
        page.fill("#id_username", ver.username)
        page.fill("#id_password", contrasena)
        page.click("button[type=submit]")
        page.wait_for_url("**/verificacion/**")
        page.goto(live_server.url + reverse("nucleo:verificacion_detalle", args=[exp.folio]))
        page.fill("#id_superficie_verificada", "6")
        page.fill("#id_fecha_visita", "2026-11-19")
        estado = page.locator("[name=comp_estado_vigilancia]")
        nota = page.locator("[name=comp_nota_vigilancia]")
        expect(estado).to_have_attribute("data-comentario-listo", "1")
        estado.select_option("no_cumplido")
        expect(nota).to_be_visible()
        motivo = "Falta la brigada de vigilancia"
        nota.fill(motivo)
        page.locator("[name=fotos]").set_input_files({
            "name": "prueba.png", "mimeType": "image/png", "buffer": _png_evidencia().read(),
        })
        boton = page.locator("[data-prueba=btn-emitir-acta-verificacion]")
        boton.click()
        expect(page.locator("[data-prueba=acta-pendiente]")).to_contain_text(motivo, timeout=25000)
        page.reload()
        expect(estado).to_have_value("no_cumplido")
        expect(nota).to_have_value(motivo)
        exp.refresh_from_db()
        assert not verificacion.fuente_verificacion(exp, 2)[0]

        acta = exp.acuses.get(tipo="verificacion_por_aclarar")
        with acta.archivo.open("rb") as archivo:
            documento = pdfium.PdfDocument(archivo.read())
            try:
                texto = " ".join(" ".join(p.get_textpage().get_text_bounded() for p in documento).split())
                assert motivo in texto and "no acredita el pago" in texto
            finally:
                documento.close()

        estado.select_option("cumplido")
        page.fill("[name=observaciones]", "Nueva visita y constancia de vigilancia revisada.")
        boton.click()
        expect(page.locator("[data-prueba=verificacion-registrada]")).to_contain_text("Cumple", timeout=25000)
        exp.refresh_from_db()
        assert verificacion.fuente_verificacion(exp, 2)[0]
        assert not verificacion.por_aclarar(exp)
