"""C-04 (W-51) · La guía de llenado de CC se puede seguir de principio a fin con un solo folio, sin fallar.

Carga la demostración completa (lo que ve la persona que prueba tras ``docker compose up --build``), registra la
solicitud con los valores y archivos de ``datos_prueba_programas/CC/`` y sigue por la interfaz cada paso de la sección
``operacion`` de su ``datos_captura.json``, con esos mismos valores, hasta cerrar el expediente.
"""
import re
from datetime import timedelta

import pytest
from django.utils import timezone
from playwright.sync_api import expect

from nucleo.demo import CONTRASENA_DEMO, cargar_demo
from nucleo.models import Expediente, Tecnico
from pruebas.e2e._guia import archivo, captura as datos_guia, paso, registrar
from pruebas.e2e.test_recorrido_sprint_2_completo import Recorrido
from pruebas.fixtures_m4 import _codigos

from ..ayudantes_campo import responder_en_pagina
from ..ayudantes_comite import llenar_acta

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]
CLAVE = "CC"


def _fecha(valor):
    hoy = timezone.localdate()
    return {"{hoy}": hoy, "{manana}": hoy + timedelta(days=1)}.get(valor, valor)


def test_guia_cc_un_folio_del_registro_al_cierre(datos_e2e, page, live_server, entrar, captura, tmp_path):
    cargar_demo()
    guia = datos_guia(CLAVE)
    deleg, direc = guia["usuario_ventanilla"], "dir_drff"
    exp = registrar(CLAVE)
    folio = exp.folio
    r = Recorrido(page, live_server, entrar, captura, tmp_path)

    # Paso 2 · Delegación asigna la visita al técnico de la cuenta de campo
    v = paso(CLAVE, "visita_asignar")
    r.relevo(deleg)
    page.goto(f"{r.base}/recepcion/expediente/{folio}/?pestana=ubicacion")
    form = page.locator("[data-prueba=form-asignar-visita]")
    form.locator("label:has-text('Elegir a un técnico')").click()
    _elegir_texto(form.locator("select[name=tecnico]"), v["tecnico"])
    form.locator("input[name=fecha_programada]").fill(_fecha(v["fecha_programada"]).isoformat())
    form.locator("input[name=lugar_reunion]").fill(v["lugar_reunion"])
    form.locator("button[type=submit]").click()
    expect(page.locator("[data-prueba=estado-visita]")).to_contain_text(v["tecnico"].replace("Ing. ", ""))

    # Paso 3 · El técnico levanta el polígono en /campo/ y cierra la visita
    v = paso(CLAVE, "visita_campo")
    tec = Tecnico.objects.get(usuario__username="tec_amecameca")
    page.click("button:has-text('Salir')")
    page.fill("#id_username", "tec_amecameca")
    page.fill("#id_password", CONTRASENA_DEMO)
    page.click("button[type=submit]")
    page.wait_for_url("**/campo/**")
    tarjeta = page.locator("[data-prueba=lista-visitas-campo] .card", has_text=folio)
    tarjeta.locator("a:has-text('Abrir visita y levantar polígono')").click()
    page.wait_for_selector("#mapa-campo[data-listo='1']")
    page.set_input_files("[data-prueba=input-importar-poligono]", archivo(CLAVE, v["importar"]))
    expect(page.locator("[data-prueba='tabla-vertices-campo'] tbody tr")).to_have_count(4)
    responder_en_pagina(page)
    page.select_option("select[name=resultado]", label=v["resultado"])
    page.click("[data-prueba=btn-cerrar-visita]")
    expect(page.locator("[data-prueba=visita-cerrada]")).to_be_visible()
    visita = Expediente.objects.get(folio=folio).visitas_campo.get()
    assert visita.tecnico == tec and visita.verificada

    # Paso 4 · Delegación envía a la Dirección
    r.relevo(deleg)
    page.goto(f"{r.base}/recepcion/expediente/{folio}/?pestana=requisitos")
    page.click("[data-prueba=boton-enviar]")
    page.wait_for_url("**pestana=documentos")
    r.estado("En revisión de la Dirección")

    # Paso 5 · Dirección valida
    r.relevo(direc)
    r.abrir(folio, "En revisión de la Dirección")
    page.click("a:has-text('Validar expediente')")
    page.wait_for_url("**/validar/")
    page.click("button:has-text('Validar expediente')")
    page.wait_for_url("**pestana=validacion")
    r.estado("Validado · en dictamen")

    # Paso 6 · Dictamen técnico
    v = paso(CLAVE, "dictamen_tecnico")
    r.pestana("dictamenes")
    page.click("a:has-text('Elaborar dictamen técnico')")
    page.wait_for_url("**/dictamen/tecnico/**")
    for criterio in page.locator("#tabla-verificacion tr[data-criterio]").all():
        si = criterio.locator("label[for$='-si']")
        if si.count() and si.is_visible():
            si.click()
    page.check("input[name=resultado][value=factible]")
    page.fill("#id_superficie_factible_ha", v["superficie_factible_ha"])
    page.fill("#id_motivo", v["motivo"])
    page.click("button:has-text('Registrar dictamen técnico')")
    page.wait_for_url("**pestana=dictamenes")
    expect(page.locator("[data-prueba=resumen-tecnico]")).to_contain_text("Factible")

    # Paso 7 · Dictamen jurídico
    v = paso(CLAVE, "dictamen_juridico")
    r.relevo("juridica")
    page.goto(f"{r.base}/recepcion/expediente/{folio}/?pestana=dictamenes")
    page.click("a:has-text('Elaborar dictamen jurídico')")
    page.wait_for_url("**/dictamen/juridico/**")
    expect(page.locator("[data-prueba=cotejo]")).to_contain_text("Sin coincidencias")
    for radio in page.locator("input[type=radio][name^=doc_][value=si]").all():
        radio.check(force=True)
    _elegir_texto(page.locator("#id_tipo_documento"), v["tipo_documento"])
    page.check("#id_titular_coincide_0")
    page.fill("#id_superficie_documento_ha", v["superficie_documento_ha"])
    expect(page.locator("#id_hay_conflicto")).not_to_be_checked()
    page.check("#id_resultado_0")
    page.fill("#id_motivo", v["motivo"])
    page.click("button:has-text('Registrar dictamen jurídico')")
    page.wait_for_url("**pestana=dictamenes")
    expect(page.locator("[data-prueba=resumen-juridico]")).to_contain_text("Procedente")
    r.estado("Dictaminada")

    # Paso 8 · Comité: sesión inmediata
    v = paso(CLAVE, "comite_sesion")
    r.relevo("comite")
    page.goto(f"{r.base}/dictamen/sesiones/")
    page.click("a:has-text('Nueva sesión de aprobación')")
    page.wait_for_url("**/sesiones/nueva/**")
    page.select_option("#id_ejercicio", label=v["ejercicio"])
    page.select_option("#id_caracter", label=v["caracter"])
    page.check("#id_inmediata")
    page.fill("#id_presupuesto", v["presupuesto"])
    page.fill("#id_lugar", v["lugar"])
    page.fill("#id_orden_del_dia", v["orden_del_dia"].replace("\\n", "\n"))
    page.click("button:has-text('Crear sesión')")
    expect(page.locator("body")).to_contain_text("Sesión demostrativa")
    expect(page.locator("[data-listado=beneficiaria]")).to_contain_text(folio)

    # Paso 9 · Acta
    llenar_acta(page)
    page.check("#id_autoriza_publicacion")
    page.click("button:has-text('Registrar acta')")
    expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")
    assert Expediente.objects.get(folio=folio).estado.clave == "aprobada"

    # Paso 10 · Publicación
    r.relevo(direc)
    page.goto(f"{r.base}/bandeja/")
    page.locator("[data-prueba=panel-por-publicar] a").first.click()
    page.wait_for_url("**/contrato/publicacion/**")
    page.click("button:has-text('Publicar los listados')")
    expect(page.locator("[data-prueba=publicada]")).to_contain_text("AC-")

    # Paso 11 · Notificación
    v = paso(CLAVE, "notificacion")
    r.relevo(deleg)
    page.goto(f"{r.base}/recepcion/expediente/{folio}/")
    r.siguiente_paso("Notificar a la persona beneficiaria")
    page.wait_for_url("**/contrato/notificaciones/**")
    fila = page.locator("tr[data-tipo=resultados]", has_text=folio) if page.locator(
        "tr[data-tipo=resultados]", has_text=folio).count() else page.locator("tr[data-tipo=resultados]").first
    if fila.locator("summary").count():
        fila.locator("summary").click()
    _elegir_texto(fila.locator("select"), v["medio"])
    fila.locator("textarea").fill(v["observaciones"])
    fila.locator("button:has-text('Registrar notificación')").click()
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Notificación registrada")

    # Paso 12 · Modelo de contrato (si hace falta) y contrato
    v = paso(CLAVE, "modelo_contrato")
    r.relevo(direc)
    page.goto(f"{r.base}/recepcion/expediente/{folio}/")
    r.siguiente_paso("Elaborar el contrato")
    if page.locator("[data-prueba=sin-modelo-validado]").count():
        from contrato import contratos
        page.click("[data-prueba=sin-modelo-validado] a:has-text('Modelos de contrato')")
        fila = page.locator("[data-prueba=lista-modelos] tr[data-modelo]", has_text=v["programa"])
        if not fila.count():
            page.select_option("#base_ejercicio", label=v["base_ejercicio"])
            page.click("button:has-text('Crear plantilla base')")
        else:
            fila.first.locator("a").click()
        texto = page.locator("#id_texto").input_value() or page.locator("[data-prueba=texto-modelo]").inner_text()
        page.fill("#id_texto", texto.replace(contratos.MARCA_BORRADOR, "").strip())
        page.click("button:has-text('Guardar versión nueva')")
        url_modelo = page.url
        r.relevo("juridica")
        page.goto(url_modelo)
        page.check("#id_decision_0")
        page.fill("#id_observaciones", v["observaciones"])
        page.click("button:has-text('Registrar la revisión')")
        expect(page.locator("[data-prueba=estado-version]")).to_contain_text("Validada")
        r.relevo(direc)
        page.goto(f"{r.base}/recepcion/expediente/{folio}/")
        r.siguiente_paso("Elaborar el contrato")
    page.click("button:has-text('Elaborar el contrato')")
    expect(page.locator("[data-prueba=estado-contrato]")).to_contain_text("Elaborado")
    page.click("button:has-text('Enviar a la Delegación')")
    expect(page.locator("[data-prueba=envio-contrato]")).to_contain_text("AC-")

    # Paso 14 · Firma
    v = paso(CLAVE, "firma")
    r.relevo(deleg)
    page.goto(f"{r.base}/recepcion/expediente/{folio}/")
    r.siguiente_paso("Registrar la firma del contrato")
    page.fill("#id_firmante_nombre", v["firmante_nombre"])
    for caja in page.locator("#form-firma input[type=checkbox][id^=id_v_]").all():
        caja.check()
    page.set_input_files("#id_archivo", archivo(CLAVE, v["archivo"]))
    page.click("button:has-text('Registrar la firma')")
    expect(page.locator("[data-prueba=firma-contrato]")).to_contain_text("Contrato firmado")
    r.pestana("documentos")
    expect(page.locator("body")).to_contain_text("Acceso al portal de personas beneficiarias")

    # Paso 15 · Oficio y comprobante de la cuenta
    v = paso(CLAVE, "oficio_cuenta")
    r.bandeja()
    page.click(f"[data-prueba=panel-oficios-por-emitir] a:has-text('{folio}')")
    page.click("[data-prueba=oficio-pago] button:has-text('Emitir el oficio')")
    expect(page.locator("[data-prueba=oficio-pago]")).to_contain_text("OFP-CC-2026-")
    page.set_input_files("#form-comprobante input[type=file]", archivo(CLAVE, v["comprobante"]))
    page.click("#form-comprobante button[type=submit]")
    expect(page.locator("[data-prueba=comprobante-cuenta]")).to_contain_text("Recibido el")

    # Pasos 16 y 17 · Ministración 1
    _solicitar(r, page, direc, folio, 1)
    _pagar(r, page, folio, 1, paso(CLAVE, "pago_m1"))

    # Paso 18 · Portal de la persona beneficiaria
    v = paso(CLAVE, "portal")
    codigo_acceso, _ = _codigos(Expediente.objects.get(folio=folio).acuses.get(tipo="alta_portal"))
    page.click("button:has-text('Salir')")
    page.goto(f"{r.base}/portal/entrar/")
    page.click("a:has-text('Primer acceso')")
    page.fill("#curp", v["curp"])
    page.fill("#codigo", codigo_acceso)
    page.fill("#contrasena", v["contrasena"])
    page.fill("#confirmacion", v["contrasena"])
    page.click("button[type=submit]")
    page.click(f"a:has-text('{folio}')")
    page.select_option("#form-envio-portal #id_tipo", label=v["aviso_termino"])
    page.fill("#form-envio-portal #id_fecha_hecho", timezone.localdate().isoformat())
    page.fill("#form-envio-portal #id_descripcion", "Concluimos la reforestación del predio.")
    page.click("#form-envio-portal button[type=submit]")
    expect(page.locator(".alert-success")).to_contain_text("Envío registrado")
    tipo_informe, ruta_informe = [x.strip() for x in v["informe_final"].split("·")]
    _elegir_texto(page.locator("#form-envio-portal #id_tipo"), tipo_informe)
    page.set_input_files("#form-envio-portal input[type=file]", archivo(CLAVE, ruta_informe))
    page.click("#form-envio-portal button[type=submit]")
    expect(page.locator("[data-prueba=lista-envios] li")).to_have_count(2)
    expect(page.locator("[data-prueba=estado-portal]")).to_contain_text("Comprobación enviada")
    page.click("button:has-text('Salir')")

    # Paso 19 · Delegación revisa y registra la verificación
    v = paso(CLAVE, "verificacion")
    r.relevo(deleg)
    page.goto(f"{r.base}/recepcion/expediente/{folio}/?pestana=ejecucion")
    for _ in range(2):
        page.locator("[data-prueba=comprobaciones] button:has-text('Marcar como revisado')").first.click()
        expect(page.locator(".alert-success")).to_contain_text("revisado")
    _elegir_texto(page.locator("#form-verificacion #id_tipo_documento"), v["tipo_documento"])
    page.set_input_files("#form-verificacion #id_archivo", archivo(CLAVE, v["archivo"]))
    page.fill("#form-verificacion #id_fecha_visita", timezone.localdate().isoformat())
    page.fill("#form-verificacion #id_superficie_verificada", v["superficie_verificada"])
    page.click("#form-verificacion button[type=submit]")
    expect(page.locator(".alert-success")).to_contain_text("Verificación registrada")

    # Pasos 20 y 21 · Ministración 2
    _solicitar(r, page, direc, folio, 2)
    _pagar(r, page, folio, 2, paso(CLAVE, "pago_m2"))

    # Paso 22 · Cierre del expediente
    r.relevo(direc)
    page.goto(f"{r.base}/recepcion/expediente/{folio}/?pestana=seguimiento")
    page.click("[data-prueba=cerrar-expediente]")
    expect(page.locator("[data-prueba=expediente-cerrado]")).to_be_visible()
    r.estado("Ejercicio cerrado")
    assert Expediente.objects.get(folio=folio).estado.clave == "ejercicio_cerrado"


def _elegir_texto(select, texto):
    """Elige la opción cuyo texto contiene ``texto`` (la guía dice lo que se ve en la lista)."""
    valor = select.evaluate("(s, t) => { const o = [...s.options].find(o => o.text.includes(t)); return o ? o.value : null; }",
                            texto)
    assert valor is not None, f"No hay una opción con «{texto}»"
    select.select_option(valor)


def _solicitar(r, page, direc, folio, n):
    r.relevo(direc)
    page.goto(f"{r.base}/recepcion/expediente/{folio}/")
    r.siguiente_paso(f"Solicitar la ministración {n}")
    with page.expect_navigation():
        page.click(f"[data-prueba=form-envio-m{n}] button")
    expect(page.locator(f"[data-prueba=form-envio-m{n}], [data-prueba=envio-solicitud], [data-prueba=solicitud-m{n}]").first
           ).to_contain_text("Enviada")


def _pagar(r, page, folio, n, v):
    r.relevo("finanzas")
    page.goto(f"{r.base}/recepcion/expediente/{folio}/")
    r.siguiente_paso(f"Revisar la solicitud de pago de la ministración {n}")
    page.click(f"[data-prueba=form-revision-m{n}] button:has-text('Aceptar')")
    pago = page.locator(f"[data-prueba=form-pago-m{n}]")
    pago.locator("input[name=referencia]").fill(v["referencia"])
    pago.locator("input[name=fecha_pago]").fill(_fecha(v["fecha_pago"]).isoformat())
    pago.locator("button:has-text('Registrar el pago')").click()
    expect(page.locator(f"[data-prueba=pago-m{n}]")).to_contain_text("Pagada")
