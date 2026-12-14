"""C-04 (W-51) · La guía de llenado de PEG se sigue con un solo folio, en modo piloto (D-146): registro, dictámenes,
Comité, contrato, firma, primer reporte mensual por el portal, su revisión y evaluación, la validación del CASPEG en una
sesión inmediata de seguimiento y el pago de la ministración 1. Usa los valores de ``datos_prueba_programas/PEG/``."""
import pytest
from playwright.sync_api import expect

from ejecucion import reportes
from nucleo.demo import cargar_demo
from nucleo.models import Expediente
from pruebas.e2e._guia import abrir_visible, archivo, guardar_version_y_relevar, paso
from pruebas.e2e._pasos_registro import registrar_por_pantalla
from pruebas.e2e.conftest import ir_a
from pruebas.e2e.test_guia_cc import _elegir_texto, _pagar, _solicitar
from pruebas.e2e.test_recorrido_sprint_2_completo import Recorrido
from pruebas.fixtures_m4 import _codigos

from ..ayudantes_comite import llenar_acta

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]
CLAVE = "PEG"
DELEG, DIREC = "del_amecameca", "dir_dpf"


def test_guia_peg_un_folio_hasta_la_ministracion_1_en_modo_piloto(datos_e2e, page, live_server, entrar, captura, tmp_path,
                                                                  settings):
    settings.PILOTO_SIN_FECHAS = True
    cargar_demo()
    exp = registrar_por_pantalla(CLAVE, page, entrar)
    folio = exp.folio
    deleg, direc = DELEG, DIREC
    r = Recorrido(page, live_server, entrar, captura, tmp_path)
    hasta_el_comprobante(r, folio)

    # Primer reporte mensual por el portal (modo piloto: no espera a que empiece el periodo)
    v = paso(CLAVE, "portal_reporte")
    exp = Expediente.objects.get(folio=folio)
    periodo = reportes.periodos(exp)[0]["clave"]
    acuse = exp.acuses.get(tipo="alta_portal")
    codigo_acceso, _ = _codigos(acuse)
    curp = exp.accesos_portal.first().cuenta.usuario.username
    page.click("button:has-text('Salir')")
    page.get_by_role("link", name="Portal de seguimiento").click()
    page.click("a:has-text('Primer acceso')")
    page.fill("#curp", curp)
    page.fill("#codigo", codigo_acceso)
    page.fill("#contrasena", v["contrasena"])
    page.fill("#confirmacion", v["contrasena"])
    page.click("button[type=submit]")
    page.click(f"a:has-text('{folio}')")
    page.click(f"[data-pendiente='reporte_mensual:{periodo}'] [data-prueba=adjuntar]")   # U22.b: su propio formulario
    expect(page.locator("#id_rep_periodo")).to_have_value(periodo)
    page.set_input_files("#id_rep_archivo", archivo(CLAVE, v["archivo"]))
    page.click("#form-reporte-periodico button[type=submit]")
    expect(page.locator(".alert-success")).to_contain_text("Reporte registrado")
    expect(page.locator("[data-prueba=lista-envios] li")).to_have_count(1)
    page.click("button:has-text('Salir')")

    # Revisión de la Delegación y evaluación de la Dirección de Protección Forestal
    def abrir_periodo():
        ir_a(page, "Evaluación de reportes")
        page.select_option("#periodo", periodo)
        page.locator("form:has(#periodo) button").click()
        expect(page.locator("[data-prueba=tabla-periodo]")).to_have_attribute("data-periodo", periodo)

    r.relevo(deleg)
    abrir_periodo()
    page.locator("[data-prueba=form-revision] select").first.select_option("revisado")
    page.locator("[data-prueba=form-revision] button").first.click()
    expect(page.locator(".alert-success")).to_contain_text("revisado")
    r.relevo(direc)
    abrir_periodo()
    fila = page.locator(f"tr[data-prueba=fila-guardabosque][data-folio='{folio}']")
    fila.locator("select").select_option("cumple")
    fila.locator("button:has-text('Guardar la evaluación')").click()
    expect(page.locator(".alert-success")).to_contain_text("cumple")
    page.locator("[data-prueba=enviar-al-caspeg] button").click()
    expect(page.locator(".alert-success")).to_contain_text("enviada al CASPEG")

    # El CASPEG valida en una sesión inmediata de seguimiento
    v = paso(CLAVE, "caspeg")
    r.relevo("comite")
    ir_a(page, "Sesiones del Comité")
    page.click("a:has-text('Nueva sesión de seguimiento')")
    _elegir_texto(page.locator("#id_ejercicio"), v["ejercicio"])
    page.check("#id_inmediata")
    page.fill("#id_lugar", v["lugar"])
    page.fill("#id_orden_del_dia", v["orden_del_dia"].replace("\\n", "\n"))
    page.click("button:has-text('Crear sesión')")
    form = page.locator("#form-acuerdo")
    _elegir_texto(form.locator("select[name=tipo]"), v["tipo"])
    form.locator("textarea[name=descripcion]").fill(v["descripcion"])
    _elegir_texto(form.locator("select[name=expedientes]"), folio)
    form.locator("input[name=periodo]").fill(periodo)
    form.locator("button:has-text('Registrar acuerdo')").click()
    expect(page.locator("#tabla-acuerdos")).to_contain_text(folio)

    # Ministración 1
    _solicitar(r, page, direc, folio, 1)
    _pagar(r, page, folio, 1, paso(CLAVE, "pago_m1"))


def hasta_el_comprobante(r, folio, deleg=DELEG, direc=DIREC):
    """Tramo común de la guía (con y sin piloto): envío, validación, dictámenes, Comité, publicación, notificación, contrato,
    firma con la credencial y comprobante de la cuenta."""
    page = r.page
    r.relevo(deleg)
    abrir_visible(r, folio, "requisitos")
    page.click("[data-prueba=boton-enviar]")
    page.wait_for_url("**pestana=documentos")
    r.relevo(direc)
    abrir_visible(r, folio)
    page.click("a:has-text('Validar expediente')")
    page.wait_for_url("**/validar/")
    page.click("button:has-text('Validar expediente')")
    page.wait_for_url("**pestana=validacion")
    v = paso(CLAVE, "dictamen_tecnico")
    r.pestana("dictamenes")
    page.click("a:has-text('Elaborar dictamen técnico')")
    page.wait_for_url("**/dictamen/tecnico/**")
    for criterio in page.locator("#tabla-verificacion tr[data-criterio]").all():
        si = criterio.locator("label[for$='-si']")
        if si.count() and si.is_visible():
            si.click()
    page.check("input[name=resultado][value=factible]")
    page.fill("#id_motivo", v["motivo"])
    page.click("button:has-text('Registrar dictamen técnico')")
    page.wait_for_url("**pestana=dictamenes")
    expect(page.locator("[data-prueba=resumen-tecnico]")).to_contain_text("Factible")

    v = paso(CLAVE, "dictamen_juridico")
    r.relevo("juridica")
    abrir_visible(r, folio, "dictamenes")
    page.click("a:has-text('Elaborar dictamen jurídico')")
    page.wait_for_url("**/dictamen/juridico/**")
    for radio in page.locator("input[type=radio][name^=doc_][value=si]").all():
        radio.check(force=True)
    if page.locator("#id_titular_coincide_0").count():
        page.check("#id_titular_coincide_0")
    page.check("#id_resultado_0")
    page.fill("#id_motivo", v["motivo"])
    page.click("button:has-text('Registrar dictamen jurídico')")
    page.wait_for_url("**pestana=dictamenes")
    r.estado("Dictaminada")

    # Comité, publicación y notificación
    v = paso(CLAVE, "comite_sesion")
    r.relevo("comite")
    ir_a(page, "Sesiones del Comité")
    page.click("a:has-text('Nueva sesión de aprobación')")
    _elegir_texto(page.locator("#id_ejercicio"), v["ejercicio"])
    page.select_option("#id_caracter", label=v["caracter"])
    page.check("#id_inmediata")
    page.fill("#id_presupuesto", v["presupuesto"])
    page.fill("#id_lugar", v["lugar"])
    page.fill("#id_orden_del_dia", v["orden_del_dia"].replace("\\n", "\n"))
    page.click("button:has-text('Crear sesión')")
    expect(page.locator("[data-listado=beneficiaria]")).to_contain_text(folio)
    llenar_acta(page)
    page.check("#id_autoriza_publicacion")
    page.click("button:has-text('Registrar acta')")
    expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")

    r.relevo(direc)
    r.bandeja()
    page.locator("[data-prueba=panel-por-publicar] a").first.click()
    page.click("button:has-text('Publicar los listados')")
    expect(page.locator("[data-prueba=publicada]")).to_contain_text("AC-")

    v = paso(CLAVE, "notificacion")
    r.relevo(deleg)
    abrir_visible(r, folio)
    r.siguiente_paso("Notificar a la persona beneficiaria")
    fila = page.locator("tr[data-tipo=resultados]", has_text=folio)
    fila = fila if fila.count() else page.locator("tr[data-tipo=resultados]").first
    if fila.locator("summary").count():
        fila.locator("summary").click()
    _elegir_texto(fila.locator("select"), v["medio"])
    fila.locator("textarea").fill(v["observaciones"])
    fila.locator("button:has-text('Registrar notificación')").click()
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Notificación registrada")

    # Modelo de contrato, contrato, firma, oficio y comprobante
    v = paso(CLAVE, "modelo_contrato")
    r.relevo(direc)
    abrir_visible(r, folio)
    r.siguiente_paso("Elaborar el contrato")
    if page.locator("[data-prueba=sin-modelo-validado]").count():
        from contrato import contratos
        page.click("[data-prueba=sin-modelo-validado] a:has-text('Modelos de contrato')")
        fila = page.locator("[data-prueba=lista-modelos] tr[data-modelo]", has_text=v["programa"])
        if fila.count():
            fila.first.locator("a").click()
        else:
            _elegir_texto(page.locator("#base_ejercicio"), v["base_ejercicio"])
            page.click("button:has-text('Crear plantilla base')")
        texto = page.locator("#id_texto").input_value() or page.locator("[data-prueba=texto-modelo]").inner_text()
        page.fill("#id_texto", texto.replace(contratos.MARCA_BORRADOR, "").strip())
        guardar_version_y_relevar(page, r)
        page.check("#id_decision_0")
        page.fill("#id_observaciones", v["observaciones"])
        page.click("button:has-text('Registrar la revisión')")
        expect(page.locator("[data-prueba=estado-version]")).to_contain_text("Validada")
        r.relevo(direc)
        abrir_visible(r, folio)
        r.siguiente_paso("Elaborar el contrato")
    page.click("button:has-text('Elaborar el contrato')")
    page.click("button:has-text('Enviar a la Delegación')")
    expect(page.locator("[data-prueba=envio-contrato]")).to_contain_text("AC-")

    v = paso(CLAVE, "firma")
    r.relevo(deleg)
    abrir_visible(r, folio)
    r.siguiente_paso("Registrar la firma del contrato")
    page.fill("#id_firmante_nombre", v["firmante_nombre"])
    for caja in page.locator("#form-firma input[type=checkbox][id^=id_v_]").all():
        caja.check()
    page.set_input_files("#id_archivo", archivo(CLAVE, v["archivo"]))
    page.set_input_files("#id_e_credencial_guardabosque_archivo", archivo(CLAVE, v["credencial_archivo"]))
    page.fill("#id_e_credencial_guardabosque_dato", v["credencial_folio"])
    page.click("button:has-text('Registrar la firma')")
    expect(page.locator("[data-prueba=firma-contrato]")).to_contain_text("Contrato firmado")

    v = paso(CLAVE, "oficio_cuenta")
    abrir_visible(r, folio, "pagos")
    page.set_input_files("#form-comprobante input[type=file]", archivo(CLAVE, v["comprobante"]))
    page.click("#form-comprobante button[type=submit]")
    expect(page.locator("[data-prueba=comprobante-cuenta]")).to_contain_text("Recibido el")
