"""C-04 (W-51) y U41 · CC desde la ventanilla hasta el cierre, con un solo folio y por pantalla.

* **La guía de llenado tal como está escrita**, con la demostración completa cargada y la comprobación por el portal.
* **Del faltante al cierre:** aviso de faltantes, cita antes de la entrega, un solo acuse al completar, un plano que la Dirección
  devuelve y se sustituye, y un acta móvil con un compromiso sin cumplir que no respalda el pago hasta que se aclara.
* **Persona moral** (guía ``CC_PERSONA_MORAL``) hasta el cierre e **institución educativa** y **dependencia pública** hasta el
  primer pago.
"""
from decimal import Decimal

import pytest
from django.utils import timezone
from playwright.sync_api import expect

from nucleo.demo import cargar_demo, pdf_prueba
from nucleo.models import Ejercicio
from pruebas.e2e._guia import archivo, paso
from pruebas.e2e._pasos_registro import preparar_envio
from pruebas.e2e.tramite_guia import Tramite
from pruebas.e2e.tramite_guia import elegir_texto as _elegir_texto
from pruebas.e2e.tramite_guia import fecha as _fecha  # noqa: F401  (las guías de PS, RHF, PSAHEM y PEG los toman de aquí)
from pruebas.e2e.tramite_guia import pagar as _pagar  # noqa: F401
from pruebas.e2e.tramite_guia import solicitar as _solicitar  # noqa: F401
from pruebas.fixtures_m4 import _codigos

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]
PLANO, FALTANTE = "CC-REQ-13", "CC-REQ-10"
OBSERVACION = "El plano no se lee: no se distingue la coordenada del vértice 3."
PENDIENTE = "Falta la brigada de vigilancia."


@pytest.fixture
def tramite(datos_e2e, page, live_server, entrar, captura, tmp_path):
    def _crear(guia="CC", **cambios):
        return Tramite(page, live_server, entrar, captura, tmp_path, guia,
                       lambda nombre: {**paso(guia, nombre), **cambios.get(nombre, {})})
    return _crear


def test_guia_cc_un_folio_del_registro_al_cierre(tramite, page):
    cargar_demo()
    t = tramite()
    t.registrar()
    t.del_registro_a_la_ministracion_1()
    _portal(t, page)

    # La Delegación revisa los dos envíos y registra la verificación
    v = t.datos("verificacion")
    t.abrir(t.deleg, "ejecucion")
    for _ in range(2):
        page.locator("[data-prueba=comprobaciones] button:has-text('Marcar como revisado')").first.click()
        expect(page.locator(".alert-success")).to_contain_text("revisado")
    _verificar_en_ventanilla(t, page, v)
    t.ministrar(2)
    t.cerrar()


def test_hu_1_2_guia_cc_del_faltante_al_cierre_con_devolucion_y_acta_movil(tramite, page):
    envio = preparar_envio("CC")
    envio.datos[f"doc_estado_{FALTANTE}"] = "faltante"
    envio.archivos.pop(f"doc_archivo_{FALTANTE}")
    t = tramite()
    exp = t.registrar(envio, faltantes=1)

    # La cita se da antes de que la persona complete: el acuse sale una sola vez, al entregar.
    t.asignar_visita()
    t.comprobar_acuses(recepcion=0)
    t.r.pestana("requisitos")
    t.revisar_requisito(FALTANTE, "entregado", archivo("CC", "01_registro/faltante/entrega_faltante_04_casilla_4_CC-REQ-10.pdf"))
    t.comprobar_acuses(recepcion=1, aviso_faltantes_ventanilla=1)
    t.levantar_poligono()
    t.enviar_a_direccion()

    # La Dirección devuelve el plano con su motivo.
    t.abrir_validacion()
    fila = page.locator(f"#tabla-validacion tr[data-clave='{PLANO}']")
    fila.locator("input.marca-faltante").check()
    fila.locator("input[type=text]").fill(OBSERVACION)
    expect(page.locator("button:has-text('Validar expediente')")).to_be_hidden()
    with page.expect_navigation():
        page.click("button:has-text('Emitir aviso de faltantes')")
    t.etiqueta_estado("faltantes")

    # La Delegación notifica el aviso a la persona antes de reenviar (W-77); la fecha viene propuesta.
    t.abrir(t.deleg, "validacion")
    aviso = page.locator("[data-prueba=form-notificar-aviso]")
    expect(aviso.locator("[name=fecha_hora]")).not_to_have_value("")
    with page.expect_navigation():
        aviso.get_by_role("button", name="Registrar notificación a la persona solicitante").click()

    # La misma copia no resuelve la observación; una nueva sí, y la devuelta se conserva.
    revision = exp.revisiones.get(requisito__clave=PLANO)
    devuelto = revision.documento
    t.abrir(t.deleg, "requisitos")
    renglon = page.locator(f"tbody.req-fila[data-clave='{PLANO}']")
    expect(renglon.locator("[data-prueba=observacion-direccion]")).to_contain_text(OBSERVACION)
    misma = t.r.tmp / "el_mismo_plano.pdf"
    with devuelto.archivo.open("rb") as f:
        misma.write_bytes(f.read())
    t.revisar_requisito(PLANO, "entregado", str(misma))
    expect(renglon.locator("[data-prueba=error-req]")).to_contain_text("mismo archivo")
    nuevo = t.r.tmp / "plano_legible.pdf"
    nuevo.write_bytes(pdf_prueba("Plano con coordenadas legibles"))
    t.revisar_requisito(PLANO, "entregado", str(nuevo), abierto=True)
    expect(renglon.locator("[data-prueba=respuesta-observacion]")).to_contain_text("documento nuevo")
    revision.refresh_from_db()
    assert revision.documento != devuelto and devuelto.archivo.storage.exists(devuelto.archivo.name)
    t.enviar_a_direccion()
    t.abrir_validacion()
    expect(fila.locator("[data-prueba=respuesta-por-resolver]")).to_contain_text(OBSERVACION)
    page.click("button:has-text('Validar expediente')")
    page.wait_for_url("**pestana=validacion")
    t.r.estado("Validado · en dictamen")
    t.comprobar_acuses(recepcion=1)

    t.dictaminar()
    t.del_comite_a_la_ministracion_1()
    _aviso_en_ventanilla(t, page)

    # Quien es titular de la Delegación reparte la verificación desde su bandeja.
    t.r.relevo("tit_amecameca")
    fila_titular = page.locator("#tabla-bandeja tr", has_text=t.folio)
    expect(fila_titular).to_have_count(1)
    with page.expect_navigation():
        fila_titular.get_by_role("button", name="Auto").click()

    # Acta móvil: con un compromiso sin cumplir no respalda la segunda ministración.
    t.entrar_en_campo("ver_amecameca", "verificacion")
    page.set_viewport_size({"width": 390, "height": 844})
    page.click(f"[data-prueba=abrir-verificacion-{t.folio}]")
    compromisos = page.locator("select[name^=comp_estado_]")
    expect(compromisos.first).to_have_attribute("data-comentario-listo", "1")
    for lista in compromisos.all():
        lista.select_option("cumplido")
    page.locator("[name=comp_estado_vigilancia]").select_option("no_cumplido")
    page.locator("[name=comp_nota_vigilancia]").fill(PENDIENTE)
    aprobada = page.locator("#id_superficie_verificada").input_value()
    page.locator("[name=fotos]").set_input_files(archivo("CC", "02_visita_tecnica/foto_evidencia_campo.jpg"))
    emitir = page.locator("[data-prueba=btn-emitir-acta-verificacion]")
    emitir.click()
    expect(page.locator("[data-prueba=acta-pendiente]")).to_contain_text(PENDIENTE)
    assert t.exp.estado.clave == "comprobacion_enviada" and not t.exp.verificaciones.exists()
    page.set_viewport_size({"width": 1366, "height": 900})
    t.abrir(t.direc, "pagos")
    expect(page.locator("[data-prueba=form-envio-m2]")).to_have_count(0)
    expect(page.locator("main")).to_contain_text("Se requiere aclarar la lista de campo antes del pago")

    t.entrar_en_campo("ver_amecameca", "verificacion")
    page.set_viewport_size({"width": 390, "height": 844})
    page.click(f"[data-prueba=abrir-verificacion-{t.folio}]")
    expect(page.locator("[name=comp_nota_vigilancia]")).to_have_value(PENDIENTE)
    page.locator("[name=comp_estado_vigilancia]").select_option("cumplido")
    page.fill("[name=observaciones]", "Se revisó la constancia de la brigada de vigilancia.")
    emitir.click()
    expect(page.locator("[data-prueba=verificacion-registrada]")).to_contain_text("Cumple")
    page.set_viewport_size({"width": 1366, "height": 900})
    verificacion = t.exp.verificaciones.get()
    assert verificacion.superficie_verificada_ha == Decimal(aprobada) and verificacion.resultado == "cumple"

    t.ministrar(2)
    t.cerrar()
    t.comprobar_pagos(_importes(t.exp))


def test_hu_1_1_guia_cc_persona_moral_del_registro_al_cierre(tramite, page):
    t = tramite("CC_PERSONA_MORAL")
    exp = t.registrar()
    assert exp.tipo_persona.clave == "juridica_colectiva" and exp.solicitante.nombre.startswith("Reforestadora")
    t.del_registro_a_la_ministracion_1()
    assert exp.contrato.firmante_nombre == t.datos("firma")["firmante_nombre"]   # firma quien la representa
    _aviso_en_ventanilla(t, page)
    t.abrir(t.deleg, "ejecucion")
    _verificar_en_ventanilla(t, page, t.datos("verificacion"))
    t.ministrar(2)
    t.cerrar()
    t.comprobar_pagos(_importes(t.exp))


@pytest.mark.parametrize("tipo, documentos", [
    ("institucion_educativa_o_osc", ["CC-REQ-18", "CC-REQ-22"]), ("dependencia_publica", ["CC-REQ-27"])])
def test_hu_1_1_guia_cc_institucional_del_registro_al_primer_pago(tramite, tipo, documentos):
    envio = preparar_envio("CC")
    ejercicio = Ejercicio.objects.get(pk=envio.datos["ejercicio"])
    representante = envio.datos["solicitante_nombre"]
    envio.datos.update(
        tipo_persona=str(ejercicio.tipos_persona.get(clave=tipo).pk), solicitante_nombre="Institución de Prueba del Bosque",
        calidad_juridica="otro", calidad_juridica_otro="Titular", representante=representante,
        representante_curp=envio.datos["curp"], rfc="", curp="")
    for clave in documentos:
        envio.datos[f"doc_estado_{clave}"] = "entregado"
        envio.archivos[f"doc_archivo_{clave}"] = (f"{clave}.pdf", pdf_prueba(f"Documento {clave}"))
    t = tramite(firma={"firmante_nombre": representante})
    exp = t.registrar(envio)
    assert exp.tipo_persona.clave == tipo
    entregados = set(exp.revisiones.filter(documento__isnull=False).values_list("requisito__clave", flat=True))
    assert set(documentos) <= entregados
    t.del_registro_a_la_ministracion_1()
    assert t.exp.solicitudes_pago.get().pago.importe == _importes(t.exp)[0]


def _importes(exp):
    """Los porcentajes de CC sobre la superficie del dictamen (CC 7.2)."""
    from nucleo import montos

    return [m.importe for m in montos.monto_si_aprobado(exp).ministraciones]


def _portal(t, page):
    """La persona entra por primera vez, avisa el término y envía su Informe Final."""
    v = t.datos("portal")
    codigo, _ = _codigos(t.exp.acuses.get(tipo="alta_portal"))
    page.click("button:has-text('Salir')")
    page.get_by_role("link", name="Portal de seguimiento").click()
    page.click("a:has-text('Primer acceso')")
    page.fill("#curp", v["curp"])
    page.fill("#codigo", codigo)
    page.fill("#contrasena", v["contrasena"])
    page.fill("#confirmacion", v["contrasena"])
    page.click("button[type=submit]")
    page.click(f"a:has-text('{t.folio}')")
    page.select_option("#form-envio-portal #id_tipo", label=v["aviso_termino"])
    page.fill("#form-envio-portal #id_fecha_hecho", timezone.localdate().isoformat())
    page.fill("#form-envio-portal #id_descripcion", "Concluimos la reforestación del predio.")
    page.click("#form-envio-portal button[type=submit]")
    expect(page.locator(".alert-success")).to_contain_text("Envío registrado")
    tipo, ruta = [x.strip() for x in v["informe_final"].split("·")]
    _elegir_texto(page.locator("#form-envio-portal #id_tipo"), tipo)
    page.set_input_files("#form-envio-portal input[type=file]", t.archivo(ruta))
    page.click("#form-envio-portal button[type=submit]")
    expect(page.locator("[data-prueba=lista-envios] li")).to_have_count(2)
    expect(page.locator("[data-prueba=estado-portal]")).to_contain_text("Comprobación enviada")
    page.click("button:has-text('Salir')")


def _aviso_en_ventanilla(t, page):
    """La persona avisa el término en la Delegación, sin usar el portal."""
    t.abrir(t.deleg, "ejecucion")
    entrega = page.locator("#form-entrega")
    entrega.locator("[name=tipo]").select_option("aviso_termino")
    entrega.locator("[name=fecha_hecho]").fill(timezone.localdate().isoformat())
    entrega.locator("[name=persona_entrega]").fill(t.datos("firma")["firmante_nombre"])
    entrega.locator("[name=descripcion]").fill("Concluimos la reforestación del predio.")
    with page.expect_navigation():
        entrega.locator("button[type=submit]").click()
    expect(page.locator("[data-prueba=comprobaciones]")).to_contain_text("Aviso")


def _verificar_en_ventanilla(t, page, v):
    form = page.locator("#form-verificacion")
    _elegir_texto(form.locator("#id_tipo_documento"), v["tipo_documento"])
    form.locator("#id_archivo").set_input_files(t.archivo(v["archivo"]))
    form.locator("#id_fecha_visita").fill(timezone.localdate().isoformat())
    form.locator("#id_superficie_verificada").fill(v["superficie_verificada"])
    form.locator("button[type=submit]").click()
    expect(page.locator(".alert-success")).to_contain_text("Verificación registrada")
