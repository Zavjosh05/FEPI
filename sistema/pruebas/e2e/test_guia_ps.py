"""C-04 (W-51) · La guía de llenado de PS se puede seguir de principio a fin con un solo folio, sin fallar.

Carga la demostración completa, registra la solicitud con los valores y archivos de ``datos_prueba_programas/PS/`` y
sigue por la interfaz cada paso de la sección ``operacion`` de su ``datos_captura.json``: lo mismo que CC hasta la firma
y, después, el Vale de Planta y su salida en el vivero, la ministración 1 (70 %), el aviso de término por el portal, la
verificación con superficie y sobrevivencia, la ministración 2 (30 %) y el cierre.
"""
import pytest
from django.utils import timezone
from playwright.sync_api import expect

from contrato import planta
from contrato.models import Especie
from nucleo.demo import CONTRASENA_DEMO, cargar_demo
from nucleo.models import Expediente, Tecnico
from pruebas.e2e._guia import abrir_visible, archivo, captura as datos_guia, guardar_version_y_relevar, paso
from pruebas.e2e._pasos_registro import preparar_envio, registrar_por_pantalla
from pruebas.e2e.conftest import ir_a
from pruebas.e2e.test_guia_cc import _elegir_texto, _fecha, _pagar, _solicitar
from pruebas.e2e.test_recorrido_sprint_2_completo import Recorrido
from pruebas.fixtures_m4 import _codigos

from ..ayudantes_campo import responder_en_pagina
from ..ayudantes_comite import llenar_acta

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def test_guia_ps_un_folio_del_registro_al_cierre(datos_e2e, page, live_server, entrar, captura, tmp_path):
    """Caso con el polígono del predio adjunto desde el registro."""
    recorrer_ps_rhf(page, live_server, entrar, captura, tmp_path, "PS", lambda nombre: paso("PS", nombre))


def test_hu_1_3_guia_ps_sin_poligono_inicial_hasta_el_cierre(datos_e2e, page, live_server, entrar, captura, tmp_path):
    """U43 · PS sin el adjunto opcional del polígono: la Delegación lo completa después de registrar y publica la visita en
    la cola. El folio sigue por visita, Jurídica, contrato, vale con surtido parcial y la verificación del personal
    verificador, que primero deja un compromiso sin cumplir: la ministración 2 no se puede solicitar hasta aclararlo."""
    envio = preparar_envio("PS")
    assert envio.archivos.pop("poligono_predio_archivo")

    def datos_paso(nombre):
        valores = paso("PS", nombre)
        if nombre == "visita_asignar":
            valores.update(en_cola=True, terreno="02_visita_tecnica/terreno_declarado_tlalmanalco.geojson")
        return valores

    exp = recorrer_ps_rhf(page, live_server, entrar, captura, tmp_path, "PS", datos_paso, envio=envio,
                          comprobar_relevos=True)
    visita = exp.visitas_campo.get()
    assert visita.documento_terreno.clave == "terreno_declarado" and visita.verificada
    verificacion = exp.verificaciones.get()
    assert verificacion.resultado == "cumple" and verificacion.sobrevivencia_pct == 85
    assert exp.vales.get().total_entregado == 4180
    assert list(exp.solicitudes_pago.order_by("ministracion").values_list("ministracion", "estado")) == [
        (1, "pagada"), (2, "pagada")]


def recorrer_ps_rhf(page, live_server, entrar, captura, tmp_path, clave, datos_paso, *, envio=None, con_vale=True,
                    comprobar_relevos=False):
    """Trámite compartido por PS y las dos modalidades de restauración integral de RHF.

    Con ``comprobar_relevos`` (U43) se revisa además que Jurídica encuentre el folio en «Por atender» y la verificación la
    hace el personal verificador desde su pantalla, con un compromiso sin cumplir que se aclara antes de la ministración 2.
    """
    if clave == "PS":
        cargar_demo()
    planta.cargar_catalogo()  # en la demostración lo carga contrato/demo.py (viveros y especies del Vale de Planta)
    guia = datos_guia(clave)
    deleg, direc = guia["usuario_ventanilla"], "dir_drff"
    exp = registrar_por_pantalla(clave, page, entrar, envio=envio)
    folio = exp.folio
    r = Recorrido(page, live_server, entrar, captura, tmp_path)
    hasta_la_firma(r, exp, clave, datos_paso, deleg, direc, comprobar_relevos=comprobar_relevos)

    if con_vale:
        _entregar_planta(r, page, folio, datos_paso)
    else:
        r.pestana("contrato")
        expect(page.locator("[data-prueba=sin-planta]")).to_contain_text("No se emite Vale de Planta")
        expect(page.get_by_role("link", name="Entregar el Vale de Planta")).to_have_count(0)
        expect(page.locator("[data-prueba=siguiente-paso]")).to_contain_text("Emitir el oficio")
        r.bandeja()
        expect(page.locator("[data-prueba=panel-vales-por-entregar] a", has_text=folio)).to_have_count(0)

    # Paso 17 · Oficio y comprobante de la cuenta
    v = datos_paso("oficio_cuenta")
    r.relevo(deleg)
    r.bandeja()
    page.click(f"[data-prueba=panel-oficios-por-emitir] a:has-text('{folio}')")
    page.click("[data-prueba=oficio-pago] button:has-text('Emitir el oficio')")
    expect(page.locator("[data-prueba=oficio-pago]")).to_contain_text(f"OFP-{clave}-2026-")
    page.set_input_files("#form-comprobante input[type=file]", archivo(clave, v["comprobante"]))
    page.click("#form-comprobante button[type=submit]")
    expect(page.locator("[data-prueba=comprobante-cuenta]")).to_contain_text("Recibido el")

    # Pasos 18 y 19 · Ministración 1 (70 %)
    _solicitar(r, page, direc, folio, 1)
    _pagar(r, page, folio, 1, datos_paso("pago_m1"))

    if clave == "RHF":
        # El núcleo sin CURP presenta el aviso de término en ventanilla.
        r.relevo(deleg)
        abrir_visible(r, folio, "ejecucion")
        entrega = page.locator("#form-entrega")
        entrega.locator("[name=tipo]").select_option("aviso_termino")
        entrega.locator("[name=fecha_hecho]").fill(timezone.localdate().isoformat())
        entrega.locator("[name=persona_entrega]").fill(datos_paso("firma")["firmante_nombre"])
        entrega.locator("[name=descripcion]").fill("Terminamos los trabajos de restauración.")
        with page.expect_navigation():
            entrega.locator("button[type=submit]").click()
        expect(page.locator("[data-prueba=comprobaciones]")).to_contain_text("Aviso")
    else:
        # Paso 20 · Portal: aviso de término de actividades
        v = datos_paso("portal")
        codigo_acceso, _ = _codigos(Expediente.objects.get(folio=folio).acuses.get(tipo="alta_portal"))
        page.click("button:has-text('Salir')")
        page.get_by_role("link", name="Portal de seguimiento").click()
        page.click("a:has-text('Primer acceso')")
        page.fill("#curp", v["curp"])
        page.fill("#codigo", codigo_acceso)
        page.fill("#contrasena", v["contrasena"])
        page.fill("#confirmacion", v["contrasena"])
        page.click("button[type=submit]")
        page.click(f"a:has-text('{folio}')")
        page.select_option("#form-envio-portal #id_tipo", label=v["aviso_termino"])
        page.fill("#form-envio-portal #id_fecha_hecho", timezone.localdate().isoformat())
        page.fill("#form-envio-portal #id_descripcion", "Concluimos la plantación del predio.")
        page.click("#form-envio-portal button[type=submit]")
        expect(page.locator(".alert-success")).to_contain_text("Envío registrado")
        expect(page.locator("[data-prueba=lista-envios] li")).to_have_count(1)
        page.click("button:has-text('Salir')")

    # Paso 21 · Delegación revisa el envío y registra la verificación con superficie y sobrevivencia
    v = datos_paso("verificacion")
    if comprobar_relevos:
        _verificar_con_aclaracion(r, page, folio, clave, direc, v)
        _solicitar(r, page, direc, folio, 2)
        _pagar(r, page, folio, 2, datos_paso("pago_m2"))
        return _cerrar(r, page, folio, exp, direc)
    r.relevo(deleg)
    abrir_visible(r, folio, "ejecucion")
    revisar = page.locator("[data-prueba=comprobaciones] button:has-text('Marcar como revisado')")
    if revisar.count():
        revisar.first.click()
        expect(page.locator(".alert-success")).to_contain_text("revisado")
    _elegir_texto(page.locator("#form-verificacion #id_tipo_documento"), v["tipo_documento"])
    page.set_input_files("#form-verificacion #id_archivo", archivo(clave, v["archivo"]))
    page.fill("#form-verificacion #id_fecha_visita", timezone.localdate().isoformat())
    page.fill("#form-verificacion #id_superficie_verificada", v["superficie_verificada"])
    page.fill("#form-verificacion #id_sobrevivencia", v["sobrevivencia"])
    page.click("#form-verificacion button[type=submit]")
    expect(page.locator(".alert-success")).to_contain_text("Verificación registrada")

    # Pasos 22 y 23 · Ministración 2 (30 %)
    _solicitar(r, page, direc, folio, 2)
    _pagar(r, page, folio, 2, datos_paso("pago_m2"))

    return _cerrar(r, page, folio, exp, direc)



def hasta_la_firma(r, exp, clave, datos_paso, deleg, direc, *, comprobar_relevos=False):
    """Pasos 2 a 14, comunes a PS, RHF y PSAHEM: visita, envío, validación, dictámenes, Comité, publicación, notificación,
    contrato y firma. El técnico de campo es el de la Delegación de la guía (``visita_campo["usuario_tecnico"]``)."""
    page, folio = r.page, exp.folio
    # Paso 2 · La Delegación recupera el terreno, si se entregó después, y programa la visita.
    v = datos_paso("visita_asignar")
    r.relevo(deleg)
    abrir_visible(r, folio, "ubicacion")
    if v.get("terreno"):
        expect(page.locator("[data-prueba=sin-terreno]")).to_contain_text("se puede programar")
        adjunto = page.locator("[data-prueba=form-subir-terreno]")
        adjunto.locator("input[type=file]").set_input_files(archivo(clave, v["terreno"]))
        with page.expect_navigation():
            adjunto.get_by_role("button", name="Adjuntar").click()
        expect(page.locator("[data-prueba=tarjeta-visita-campo]")).to_contain_text("Cargado en Documentos")
        expect(page.locator(".folio-titulo")).to_have_text(folio)

    en_cola = v.get("en_cola", False)
    form = page.locator("[data-prueba=form-asignar-visita]")
    if en_cola:
        form.locator("[data-prueba=modo-cola]").check()
    else:
        form.locator("label:has-text('Elegir a un técnico')").click()
        _elegir_texto(form.locator("select[name=tecnico]"), v["tecnico"])
    form.locator("input[name=fecha_programada]").fill(_fecha(v["fecha_programada"]).isoformat())
    form.locator("input[name=lugar_reunion]").fill(v["lugar_reunion"])
    with page.expect_navigation():
        form.locator("button[type=submit]").click()
    if en_cola:
        expect(page.locator("[data-prueba=visita-en-cola]")).to_be_visible()
        assert exp.visitas_campo.get().tecnico_id is None
    else:
        expect(page.locator("[data-prueba=estado-visita]")).to_contain_text(v["tecnico"].replace("Ing. ", ""))

    # Paso 3 · El técnico levanta el polígono en /campo/ y cierra la visita
    v = datos_paso("visita_campo")
    usuario_tecnico = v.get("usuario_tecnico", "tec_amecameca")
    tec = Tecnico.objects.get(usuario__username=usuario_tecnico)
    page.click("button:has-text('Salir')")
    page.fill("#id_username", usuario_tecnico)
    page.fill("#id_password", CONTRASENA_DEMO)
    page.click("button[type=submit]")
    page.wait_for_url("**/campo/**")
    if en_cola:
        tarjeta = page.locator("[data-prueba=visitas-disponibles] .card", has_text=folio)
        expect(tarjeta).to_have_count(1)  # U43: la cola publica la visita una sola vez
        tarjeta.get_by_role("button", name="Tomar visita").click()
    else:
        tarjeta = page.locator("[data-prueba=lista-visitas-campo] .card", has_text=folio)
        tarjeta.locator("a:has-text('Abrir visita y levantar polígono')").click()
    page.wait_for_selector("#mapa-campo[data-listo='1']")
    page.set_input_files("[data-prueba=input-importar-poligono]", archivo(clave, v["importar"]))
    expect(page.locator("[data-prueba='tabla-vertices-campo'] tbody tr")).to_have_count(4)
    responder_en_pagina(page)
    page.select_option("select[name=resultado]", label=v["resultado"])
    page.click("[data-prueba=btn-cerrar-visita]")
    expect(page.locator("[data-prueba=visita-cerrada]")).to_be_visible()
    visita = Expediente.objects.get(folio=folio).visitas_campo.get()
    assert visita.tecnico == tec and visita.verificada

    # Paso 4 · Delegación envía a la Dirección
    r.relevo(deleg)
    abrir_visible(r, folio, "requisitos")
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
    v = datos_paso("dictamen_tecnico")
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
    v = datos_paso("dictamen_juridico")
    r.relevo("juridica")
    if comprobar_relevos:
        _en_por_atender(r, folio, "Dictamen jurídico")
    abrir_visible(r, folio, "dictamenes")
    page.click("a:has-text('Elaborar dictamen jurídico')")
    page.wait_for_url("**/dictamen/juridico/**")
    expect(page.locator("[data-prueba=cotejo]")).to_contain_text("Sin coincidencias")
    for si in page.locator("label[for^=doc-][for$='-si']").all():
        si.click()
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

    # Pasos 8 y 9 · Comité: sesión inmediata y acta
    v = datos_paso("comite_sesion")
    r.relevo("comite")
    ir_a(page, "Sesiones del Comité")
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
    if page.locator("[data-prueba=lista-asistentes]").count():
        llenar_acta(page)
    else:  # PSAHEM: sin integrantes configurados, el acta pide los asistentes por escrito y el quórum verificado
        page.fill("[name=asistentes_texto]", "Presidencia, Secretaría Técnica y vocales del Comité Técnico")
        page.check("[name=quorum_verificado]")
        page.check("input[name=sentido][value=unanimidad]")
    page.check("#id_autoriza_publicacion")
    page.click("button:has-text('Registrar acta')")
    expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")
    assert Expediente.objects.get(folio=folio).estado.clave == "aprobada"

    # Paso 10 · Publicación
    r.relevo(direc)
    r.bandeja()
    page.locator("[data-prueba=panel-por-publicar] li", has_text=f"{clave} 2026").locator("a").click()
    page.wait_for_url("**/contrato/publicacion/**")
    page.click("button:has-text('Publicar los listados')")
    expect(page.locator("[data-prueba=publicada]")).to_contain_text("AC-")

    # Paso 11 · Notificación
    v = datos_paso("notificacion")
    r.relevo(deleg)
    abrir_visible(r, folio)
    r.siguiente_paso("Notificar a la persona beneficiaria")
    page.wait_for_url("**/contrato/notificaciones/**")
    fila = page.locator("tr[data-tipo=resultados]", has_text=folio)
    expect(fila).to_have_count(1)
    if fila.locator("summary").count():
        fila.locator("summary").click()
    _elegir_texto(fila.locator("select"), v["medio"])
    fila.locator("textarea").fill(v["observaciones"])
    fila.locator("button:has-text('Registrar notificación')").click()
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Notificación registrada")

    # Pasos 12 y 13 · Modelo de contrato (si hace falta) y contrato
    v = datos_paso("modelo_contrato")
    r.relevo(direc)
    abrir_visible(r, folio)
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
        guardar_version_y_relevar(page, r)
        page.check("#id_decision_0")
        page.fill("#id_observaciones", v["observaciones"])
        page.click("button:has-text('Registrar la revisión')")
        expect(page.locator("[data-prueba=estado-version]")).to_contain_text("Validada")
        r.relevo(direc)
        abrir_visible(r, folio)
        r.siguiente_paso("Elaborar el contrato")
    page.click("button:has-text('Elaborar el contrato')")
    expect(page.locator("[data-prueba=estado-contrato]")).to_contain_text("Elaborado")
    page.click("button:has-text('Enviar a la Delegación')")
    expect(page.locator("[data-prueba=envio-contrato]")).to_contain_text("AC-")

    # Paso 14 · Firma
    v = datos_paso("firma")
    r.relevo(deleg)
    abrir_visible(r, folio)
    r.siguiente_paso("Registrar la firma del contrato")
    page.fill("#id_firmante_nombre", v["firmante_nombre"])
    for caja in page.locator("#form-firma input[type=checkbox][id^=id_v_]").all():
        caja.check()
    page.set_input_files("#id_archivo", archivo(clave, v["archivo"]))
    page.click("button:has-text('Registrar la firma')")
    expect(page.locator("[data-prueba=firma-contrato]")).to_contain_text("Contrato firmado")
    r.pestana("documentos")
    expect(page.locator("body")).to_contain_text("Acceso al portal de personas beneficiarias")


def _cerrar(r, page, folio, exp, direc="dir_drff"):
    # Paso 24 · Cierre del expediente
    r.relevo(direc)
    abrir_visible(r, folio, "seguimiento")
    page.click("[data-prueba=cerrar-expediente]")
    expect(page.locator("[data-prueba=expediente-cerrado]")).to_be_visible()
    r.estado("Ejercicio cerrado")
    exp.refresh_from_db()
    assert exp.estado.clave == "ejercicio_cerrado"
    return exp


def _entregar_planta(r, page, folio, datos_paso):
    # Paso 15 · Delegación entrega el Vale de Planta
    v = datos_paso("vale_planta")
    r.bandeja()
    page.click(f"[data-prueba=panel-vales-por-entregar] a:has-text('{folio}')")
    expect(page.locator("[data-prueba=propuesta-planta]")).to_contain_text(v["propuesta"])
    page.select_option("#id_vivero", label=v["vivero"])
    page.fill(f"#id_esp_{Especie.objects.get(nombre='Pino patula').pk}", v["pino_patula"])
    page.fill(f"#id_esp_{Especie.objects.get(nombre='Oyamel').pk}", v["oyamel"])
    page.click("button:has-text('Entregar el vale')")
    expect(page.locator("[data-prueba=vigencia]")).to_contain_text("hasta el")
    assert str(Expediente.objects.get(folio=folio).estado).startswith("Vale de Planta entregado")

    # Paso 16 · El vivero valida el vale y registra la salida de cada especie
    v = datos_paso("salida_planta")
    folio_vale = Expediente.objects.get(folio=folio).vales.get().folio
    expect(page.locator("h1")).to_contain_text(folio_vale)
    r.relevo("vivero")
    page.locator("[data-prueba=panel-vales-por-surtir] a:has-text('Abrir la salida de planta')").first.click()
    page.fill("#folio", folio_vale)
    page.click("button:has-text('Validar el vale')")
    expect(page.locator("#form-salida")).to_be_visible()
    for clave_salida in ("salida_1", "salida_2"):
        especie, cantidad = [x.strip() for x in v[clave_salida].split("·")]
        page.select_option("#id_especie", label=str(Especie.objects.get(nombre=especie)))
        page.fill("#id_cantidad", cantidad)
        page.click("button:has-text('Registrar la salida')")
        expect(page.locator("[data-prueba=salidas]")).to_contain_text(cantidad)
        if clave_salida == "salida_1":
            parcial = Expediente.objects.get(folio=folio)
            assert parcial.estado.clave == "vale_entregado"
            assert planta.saldo_planta(parcial)["pendientes"] == int(v["salida_2"].split("·")[1])
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Planta entregada")
    assert Expediente.objects.get(folio=folio).estado.clave == "planta_entregada"


def _en_por_atender(r, folio, accion):
    """U43 · El relevo llega a la cuenta que sigue: el folio está en «Por atender» con su tarea, sin buscarlo en «Todos»."""
    page = r.page
    r.bandeja()
    expect(page.locator("#alcance-bandeja")).to_be_checked()
    with page.expect_response(lambda resp: resp.request.method == "POST" and "/bandeja/" in resp.url):
        page.fill("#filtro-q", folio)
    page.wait_for_function("() => !document.querySelector('.htmx-request, .htmx-swapping, .htmx-settling')")
    fila = page.locator("#tabla-bandeja tr", has_text=folio)
    expect(fila).to_have_count(1)
    expect(fila).to_contain_text(accion)
    tomar = fila.get_by_role("button", name="Tomar", exact=True)
    if tomar.count():  # sin responsable todavía: quien recibe el relevo lo toma desde su lista
        tomar.click()
        expect(fila.get_by_role("button", name="Tomar", exact=True)).to_have_count(0)


def _verificar_con_aclaracion(r, page, folio, clave, direc, v):
    """U43 · El verificador toma el folio, deja un compromiso sin cumplir y lo aclara después de que la ministración 2
    queda detenida por ese soporte."""
    # El titular de la Delegación reparte la verificación desde «Falta asignar» (modo automático por turnos).
    r.relevo("tit_amecameca")
    r.bandeja()
    with page.expect_response(lambda resp: resp.request.method == "POST" and "/bandeja/" in resp.url):
        page.click("label[for=alcance-cola]")
    page.wait_for_function("() => !document.querySelector('.htmx-request, .htmx-swapping, .htmx-settling')")
    with page.expect_response(lambda resp: resp.request.method == "POST" and "/bandeja/" in resp.url):
        page.fill("#filtro-q", folio)
    page.wait_for_function("() => !document.querySelector('.htmx-request, .htmx-swapping, .htmx-settling')")
    fila = page.locator("#tabla-bandeja tr", has_text=folio)
    expect(fila).to_have_count(1)
    with page.expect_navigation():
        fila.get_by_role("button", name="Auto").click()
    expect(page.locator("#mensajes .alert-success")).to_contain_text(f"{folio} asignado automáticamente")

    _entrar_verificador(page, r.base)
    # Según asignacion.json la Delegación reparte la verificación (Amecameca: automática) o la publica en la cola.
    tomar = page.locator(f"[data-prueba=tomar-verificacion-{folio}]")
    abrir = page.locator(f"[data-prueba=abrir-verificacion-{folio}]")
    expect(tomar.or_(abrir)).to_have_count(1)
    (tomar if tomar.count() else abrir).click()
    page.wait_for_url(f"**/verificacion/{folio}/**")
    page.fill("#id_superficie_verificada", v["superficie_verificada"])
    page.fill("#id_sobrevivencia", v["sobrevivencia"])
    estado = page.locator("select[name^=comp_estado_]").first
    nota = page.locator(f"[name=comp_nota_{estado.get_attribute('name').removeprefix('comp_estado_')}]")
    expect(estado).to_have_attribute("data-comentario-listo", "1")
    estado.select_option("no_cumplido")
    motivo = "Faltan 300 plantas por reponer en la orilla del predio"
    nota.fill(motivo)
    page.locator("[name=fotos]").set_input_files(archivo(clave, "02_visita_tecnica/foto_evidencia_campo.jpg"))
    boton = page.locator("[data-prueba=btn-emitir-acta-verificacion]")
    boton.click()
    expect(page.locator("[data-prueba=acta-pendiente]")).to_contain_text(motivo, timeout=25000)

    # La Dirección no puede solicitar la ministración 2 con el acta pendiente: el soporte lo explica.
    r.relevo(direc)
    abrir_visible(r, folio, "pagos")
    soporte = page.locator("[data-prueba=soportes-m2] tr[data-soporte=verificacion_campo]")
    expect(soporte).to_contain_text("compromisos sin cumplir")
    expect(soporte.locator(".badge")).to_have_text("Falta")
    expect(page.locator("[data-prueba=form-envio-m2]")).to_have_count(0)

    # El verificador aclara la lista con una nueva revisión y el acta acredita el pago.
    _entrar_verificador(page, r.base)
    page.click(f"[data-prueba=abrir-verificacion-{folio}]")
    page.wait_for_url(f"**/verificacion/{folio}/**")
    expect(estado).to_have_value("no_cumplido")
    estado.select_option("cumplido")
    page.fill("[name=observaciones]", "Se repusieron las plantas y se revisó la orilla del predio.")
    boton.click()
    expect(page.locator("[data-prueba=verificacion-registrada]")).to_contain_text("Cumple", timeout=25000)


def _entrar_verificador(page, base):
    """El personal verificador entra directo a su lista de verificaciones, no a la bandeja."""
    if page.locator("button:has-text('Salir')").count():
        page.click("button:has-text('Salir')")
    page.goto(f"{base}/entrar/")  # la entrada del personal; el portal tiene la suya
    page.fill("#id_username", "ver_amecameca")
    page.fill("#id_password", CONTRASENA_DEMO)
    page.click("button[type=submit]")
    page.wait_for_url("**/verificacion/**")
