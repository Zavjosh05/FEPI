"""U45 · PSAHEM por pantalla, desde la ventanilla hasta la entrega de los dos cheques y el cierre.

Un solo folio de la guía de ``datos_prueba_programas/PSA/``: el tramo común hasta la firma es el de PS y RHF
(``hasta_la_firma``). Después la Delegación emite el oficio, la ministración no se puede solicitar sin la instrucción del
Comité Técnico (ROP PSAHEM 10.1 fr. VIII), la Secretaría Técnica la da en una sesión de seguimiento, Administración y
Finanzas acepta la solicitud, la Secretaría Técnica la remite a la Fiduciaria, que emite el cheque y lo envía a la
Delegación, y la Delegación lo entrega a la persona. La ministración 2 pide además el informe final y la minuta de
verificación de la Delegación (7.2 y 10.1 fr. XI): con la instrucción sola no se puede solicitar.
"""
import pytest
from django.utils import timezone
from playwright.sync_api import expect

from nucleo import montos
from nucleo.demo import cargar_demo
from nucleo.models import Ejercicio, Tecnico

from ._guia import abrir_visible, archivo, captura as datos_guia
from ._pasos_registro import registrar_por_pantalla
from .conftest import ir_a
from .test_guia_cc import _elegir_texto
from .test_guia_ps import _cerrar, hasta_la_firma
from .test_recorrido_sprint_2_completo import Recorrido

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]

CLAVE = "PSA"
DIREC = "dir_drff"
INFORME = "03_informe_final_revision_satelital_y_verif/informe_final_actividades_PSAHEM.pdf"
MINUTA = "03_informe_final_revision_satelital_y_verif/minuta_verificacion_campo_PSAHEM.pdf"


def test_hu_5_3_guia_psa_hasta_la_entrega_del_cheque_y_el_cierre(datos_e2e, page, live_server, entrar, captura, tmp_path):
    cargar_demo()
    datos = _datos()
    deleg = datos_guia(CLAVE)["usuario_ventanilla"]
    exp = registrar_por_pantalla(CLAVE, page, entrar)
    folio = exp.folio
    r = Recorrido(page, live_server, entrar, captura, tmp_path)
    hasta_la_firma(r, exp, CLAVE, datos.__getitem__, deleg, DIREC, comprobar_relevos=True)

    # La Delegación emite el oficio de solicitud. PSAHEM no pide comprobante bancario: paga con cheque.
    r.bandeja()
    page.click(f"[data-prueba=panel-oficios-por-emitir] a:has-text('{folio}')")
    page.click("[data-prueba=oficio-pago] button:has-text('Emitir el oficio')")
    expect(page.locator("[data-prueba=oficio-pago]")).to_contain_text(f"OFP-{CLAVE}-2026-")
    expect(page.locator("#form-comprobante")).to_have_count(0)

    # Instrucción ausente: con oficio, dictamen y contrato, la ministración 1 sigue sin poder solicitarse.
    r.relevo(DIREC)
    abrir_visible(r, folio, "pagos")
    instruccion = page.locator("[data-prueba=soportes-m1] tr[data-soporte=instruccion_comite]")
    expect(instruccion.locator(".badge")).to_have_text("Falta")
    expect(page.locator("[data-prueba=soportes-m1] tr[data-soporte=oficio_delegacion] .badge")).to_have_text("Completo")
    expect(page.locator("[data-prueba=form-envio-m1]")).to_have_count(0)

    # La Secretaría Técnica instruye el pago y sigue la cadena del cheque hasta la persona.
    _instruir_pago(r, page, exp, 1)
    r.relevo(DIREC)
    abrir_visible(r, folio, "pagos")
    expect(instruccion.locator(".badge")).to_have_text("Completo")
    _cadena_del_cheque(r, page, exp, 1, "CHQ-FIPASAHEM-0045", datos["firma"]["firmante_nombre"], deleg,
                       otra_delegacion="del_amecameca")

    # Ministración 2 · La Delegación entrega el informe final en ventanilla y registra la minuta de verificación.
    r.relevo(deleg)
    abrir_visible(r, folio, "ejecucion")
    entrega = page.locator("#form-entrega")
    entrega.locator("[name=tipo]").select_option("informe_final")
    entrega.locator("[name=fecha_hecho]").fill(timezone.localdate().isoformat())
    entrega.locator("[name=persona_entrega]").fill(datos["firma"]["firmante_nombre"])
    entrega.locator("[name=descripcion]").fill("Informe final de actividades con la comprobación de gastos.")
    archivo_entrega = entrega.locator("input[type=file]")
    if archivo_entrega.count():
        archivo_entrega.first.set_input_files(archivo(CLAVE, INFORME))
    with page.expect_navigation():
        entrega.locator("button[type=submit]").click()
    expect(page.locator("[data-prueba=comprobaciones]")).to_contain_text("Informe Final de Actividades")
    revisar = page.locator("[data-prueba=comprobaciones] button:has-text('Marcar como revisado')")
    if revisar.count():
        revisar.first.click()
        expect(page.locator(".alert-success")).to_contain_text("revisado")

    # Soporte válido aun con instrucción: con la instrucción de la ministración 2 pero sin verificación no se solicita.
    _instruir_pago(r, page, exp, 2)
    r.relevo(DIREC)
    abrir_visible(r, folio, "pagos")
    expect(page.locator("[data-prueba=soportes-m2] tr[data-soporte=instruccion_comite] .badge")).to_have_text("Completo")
    expect(page.locator("[data-prueba=soportes-m2] tr[data-soporte=verificacion_campo] .badge")).to_have_text("Falta")
    expect(page.locator("[data-prueba=form-envio-m2]")).to_have_count(0)

    r.relevo(deleg)
    abrir_visible(r, folio, "ejecucion")
    _elegir_texto(page.locator("#form-verificacion #id_tipo_documento"), "Minuta")
    page.set_input_files("#form-verificacion #id_archivo", archivo(CLAVE, MINUTA))
    page.fill("#form-verificacion #id_fecha_visita", timezone.localdate().isoformat())
    page.fill("#form-verificacion #id_superficie_verificada", "50")
    page.click("#form-verificacion button[type=submit]")
    expect(page.locator(".alert-success")).to_contain_text("Verificación registrada")

    r.relevo(DIREC)
    abrir_visible(r, folio, "pagos")
    _cadena_del_cheque(r, page, exp, 2, "CHQ-FIPASAHEM-0046", datos["firma"]["firmante_nombre"], deleg)

    # Cierre: las dos ministraciones se entregaron y la Dirección cierra el expediente.
    _cerrar(r, page, folio, exp, DIREC)
    pagos = exp.solicitudes_pago.order_by("ministracion")
    assert [(s.ministracion, s.estado, s.pago.numero_cheque) for s in pagos] == [
        (1, "pagada", "CHQ-FIPASAHEM-0045"), (2, "pagada", "CHQ-FIPASAHEM-0046")]
    assert sum(s.importe for s in pagos) == montos.monto_aprobado(exp).total


def _cadena_del_cheque(r, page, exp, n, numero, recibe, deleg, otra_delegacion=None):
    """Desde la pestaña Pagos del área responsable: solicitud, aceptación de Finanzas, remisión de la Secretaría Técnica,
    emisión y envío de la Fiduciaria y entrega en la Delegación del expediente, con sus fechas y acuses."""
    folio = exp.folio
    with page.expect_navigation():
        page.click(f"[data-prueba=form-envio-m{n}] button")
    expect(page.locator(f"[data-prueba=solicitud-m{n}] [data-prueba=envio-solicitud]")).to_contain_text("Enviada")

    r.relevo("finanzas")
    abrir_visible(r, folio)
    r.siguiente_paso(f"Revisar la solicitud de pago de la ministración {n}")
    with page.expect_navigation():  # el relevo espera a que la aceptación quede guardada (M-59)
        page.click(f"[data-prueba=form-revision-m{n}] button:has-text('Aceptar')")
    expect(page.locator(f"[data-prueba=revision-m{n}]")).to_contain_text("Administración y Finanzas")
    expect(page.locator(f"[data-prueba=form-pago-m{n}]")).to_have_count(0)  # en PSAHEM paga la Fiduciaria

    r.relevo("comite")
    r.bandeja()
    expect(page.locator("[data-prueba=panel-por-remitir]")).to_contain_text(folio)
    abrir_visible(r, folio, "pagos")
    remision = page.locator(f"[data-prueba=form-remision-m{n}]")
    remision.locator("[name=oficio]").fill(f"ST-FIPASAHEM/{44 + n:03d}/2026")
    remision.get_by_role("button", name="Solicitar el pago").click()
    expect(page.locator(f"[data-prueba=remision-m{n}]")).to_contain_text("en plazo")

    r.relevo("fiduciaria")
    r.bandeja()
    expect(page.locator("[data-prueba=panel-cheques-por-emitir]")).to_contain_text(folio)
    abrir_visible(r, folio, "pagos")
    emision = page.locator(f"[data-prueba=form-emision-m{n}]")
    emision.locator("[name=numero]").fill(numero)
    emision.locator("[name=fecha_emision]").fill(timezone.localdate().isoformat())
    emision.get_by_role("button", name="Emitir el cheque").click()
    seccion = page.locator(f"[data-prueba=solicitud-m{n}]")
    expect(seccion.locator(f"[data-prueba=cheque-m{n}]")).to_contain_text(numero)
    seccion.get_by_role("button", name="Enviar el cheque a la Delegación").click()
    expect(seccion.locator("[data-prueba=envio-cheque]")).to_contain_text("Enviado a")
    expect(page.locator(f"[data-prueba=form-entrega-m{n}]")).to_have_count(0)  # la entrega es de la Delegación

    if otra_delegacion:  # el cheque viaja a la Delegación del expediente: otra no encuentra el folio
        r.relevo(otra_delegacion)
        r.bandeja()
        with page.expect_response(lambda resp: resp.request.method == "POST" and "/bandeja/" in resp.url):
            page.click("label[for=alcance-todos]")
        page.wait_for_function("() => !document.querySelector('.htmx-request, .htmx-swapping, .htmx-settling')")
        with page.expect_response(lambda resp: resp.request.method == "POST" and "/bandeja/" in resp.url):
            page.fill("#filtro-q", folio)
        page.wait_for_function("() => !document.querySelector('.htmx-request, .htmx-swapping, .htmx-settling')")
        expect(page.locator("#tabla-bandeja").get_by_role("link", name=folio, exact=True)).to_have_count(0)

    r.relevo(deleg)
    r.bandeja()
    expect(page.locator("[data-prueba=panel-cheques-por-entregar]")).to_contain_text(folio)
    abrir_visible(r, folio, "pagos")
    entrega = page.locator(f"[data-prueba=form-entrega-m{n}]")
    entrega.locator("[name=recibe_nombre]").fill(recibe)
    entrega.get_by_role("button", name="Registrar la entrega").click()
    seccion = page.locator(f"[data-prueba=solicitud-m{n}]")
    expect(seccion.locator("[data-prueba=entrega-cheque]")).to_contain_text("Entregado el")
    expect(seccion.locator("[data-prueba=cobro-cheque]")).to_contain_text("Debe cobrarlo a más tardar")

    sol = exp.solicitudes_pago.get(ministracion=n)
    pago = sol.pago
    assert sol.estado == "pagada" and pago.numero_cheque == numero and pago.importe == sol.importe
    assert pago.acuse_emision and pago.acuse_envio and pago.acuse_entrega
    assert pago.cheque_registrado_en <= pago.enviado_en <= pago.entregado_en
    assert pago.recibe_nombre == recibe


def _instruir_pago(r, page, exp, ministracion):
    r.relevo("comite")
    ir_a(page, "Sesiones del Comité")
    page.click("a:has-text('Nueva sesión de seguimiento')")
    page.wait_for_url("**/sesiones/nueva/**")
    page.select_option("#id_ejercicio", label=f"{exp.ejercicio.programa.nombre} {exp.ejercicio.anio}")
    page.select_option("#id_caracter", label="Ordinaria")
    page.check("#id_inmediata")
    page.fill("#id_lugar", "Sala de juntas de PROBOSQUE, Metepec")
    page.fill("#id_orden_del_dia", "Lista de asistencia y quórum\nInstrucción de pago a la Fiduciaria")
    page.click("button:has-text('Crear sesión')")
    expect(page.locator("body")).to_contain_text("Sesión demostrativa")
    page.select_option("#id_tipo", "instruccion_pago")
    page.fill("#id_descripcion", f"Instruir a la Fiduciaria el pago de la ministración {ministracion}.")
    opcion = page.locator("#id_expedientes option", has_text=exp.folio)
    page.select_option("#id_expedientes", [opcion.get_attribute("value")])
    page.fill("#id_ministracion", str(ministracion))
    page.click("button:has-text('Registrar acuerdo')")
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Fiduciaria")
    expect(page.locator("#tabla-acuerdos")).to_contain_text(f"Ministración {ministracion}")


def _datos():
    registro = {c["name"]: c.get("enviar") for s in datos_guia(CLAVE)["registro"] for c in s["campos"]}
    ej = Ejercicio.objects.select_related("programa").get(programa__clave=CLAVE, anio=2026)
    ejercicio = f"{ej.programa.nombre} {ej.anio}"  # como lo rotulan la sesión y los modelos de contrato
    tecnico = Tecnico.objects.get(usuario__username="tec_valle")
    firmante = " ".join(registro[f"com_presidente_{c}"] for c in ("nombre", "primer_apellido", "segundo_apellido"))
    return {
        "visita_asignar": {"tecnico": tecnico.nombre, "fecha_programada": "{manana}",
                           "lugar_reunion": "Cabecera municipal de Valle de Bravo"},
        "visita_campo": {"usuario_tecnico": "tec_valle",
                         "importar": "02_visita_tecnica/puntos_visita_tecnica_valle_de_bravo.csv",
                         "resultado": "Verificado: coincide con el terreno declarado"},
        "dictamen_tecnico": {"superficie_factible_ha": "50", "motivo": "Predio con cobertura y servicios hidrológicos."},
        "dictamen_juridico": {"tipo_documento": "ADDATE o ADDATBC", "superficie_documento_ha": "50",
                              "motivo": "Titular y documentos del núcleo revisados."},
        "comite_sesion": {"ejercicio": ejercicio, "caracter": "Ordinaria", "presupuesto": "5000000",
                          "lugar": "Sala de juntas de PROBOSQUE, Metepec", "orden_del_dia": "Quórum y aprobación de listados"},
        "notificacion": {"medio": "En persona", "observaciones": "Recibió el comisariado en la Delegación."},
        "modelo_contrato": {"programa": "PSA 2026", "base_ejercicio": ejercicio, "observaciones": "Modelo revisado."},
        "firma": {"firmante_nombre": firmante, "archivo": "complementarios/contrato_firmado_PSAHEM.pdf"},
    }
