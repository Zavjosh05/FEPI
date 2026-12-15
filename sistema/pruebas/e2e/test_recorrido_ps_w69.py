"""W-69 · Parte 2 (Plantaciones Sustentables): recorridos reales en Chromium (Playwright).

1. ``test_hu_1_4_y_3_4_w69_ps_8_etapas_devolucion_salidas_parciales_bloqueo_y_cierre``:
   Un solo folio de PS Concepto I recorre las 8 etapas cubriendo lo que ``test_guia_ps.py`` no ejercita:
   registro sin polígono inicial, carga posterior del terreno en Ubicación, devolución con observaciones en
   ``/validar/``, notificación de faltantes, rechazo de la misma copia (U11) y sustitución, acuse ``alta_portal`` en
   la pestaña Contrato (PDF HTTP 200), fechas inválidas rechazadas en vivero, dos salidas parciales de la misma
   especie con saldo restante en pantalla, M2 bloqueada sin verificación, confirmación de «Revisado por la Delegación»
   en el portal, verificación, pago de M2 y cierre.
2. ``test_hu_3_4_y_5_1_w69_ps_vale_por_vencer_vencido_y_navidenas``:
   Vale por vencer en ``/contrato/vales/``, ``/contrato/vivero/`` y ``/contrato/vales/<folio>/``; vale vencido
   rechazado en vivero y sin reposición en Delegación (línea 5931); y Concepto III (Plantaciones Navideñas) sin
   ministraciones ni oficio de pago en pestaña Pagos ni en la bandeja de la Delegación.
"""
from datetime import timedelta

import pytest
from django.utils import timezone
from playwright.sync_api import expect

from contrato import planta
from contrato.models import Especie
from nucleo import dias_habiles, reloj
from nucleo.demo import pdf_prueba
from pruebas.e2e._guia import archivo, paso
from pruebas.e2e._pasos_registro import preparar_envio
from pruebas.e2e.test_guia_cc import _elegir_texto
from pruebas.e2e.tramite_guia import Tramite
from pruebas.fixtures_m2 import *  # noqa: F401,F403
from pruebas.fixtures_m3 import (  # noqa: F401
    SOLICITUDES_M3, aprobadas, catalogo_planta, contratadas, delegado_de, en_delegacion, modelo_validado, notificadas,
)
from pruebas.fixtures_m4 import _codigos

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]

REQ_DEVUELTO = "PS-REQ-10"
OBS_DEVOLUCION = "La escritura pública presenta páginas borrosas: no se distingue la superficie total."


def _momento_vale_por_vencer():
    """Momento pasado para emitir un vale de PS cuya vigencia quede dentro de la ventana de por vencer (preferentemente 3 días)."""
    hoy = timezone.localdate()
    ahora = timezone.now()
    for dias_atras in (27, 28, 29, 26):
        momento = ahora - timedelta(days=dias_atras)
        vence = dias_habiles.siguiente_habil(timezone.localtime(momento).date() + timedelta(days=30))
        restantes = (vence - hoy).days
        if 1 <= restantes <= planta.DIAS_POR_VENCER:
            return momento
    return ahora - timedelta(days=27)


def test_hu_1_4_y_3_4_w69_ps_8_etapas_devolucion_salidas_parciales_bloqueo_y_cierre(
        datos_e2e, page, live_server, entrar, captura, tmp_path):
    """Recorrido completo en 8 etapas de un folio PS Concepto I con devolución, salidas parciales, bloqueo de M2 y cierre."""
    planta.cargar_catalogo()
    t = Tramite(page, live_server, entrar, captura, tmp_path, "PS", lambda nombre: paso("PS", nombre))

    # ------------------------------------------------------------------ 01–02 · Registro sin polígono, visita y devolución
    envio = preparar_envio("PS")
    assert envio.archivos.pop("poligono_predio_archivo")
    exp = t.registrar(envio)

    # Polígono entregado después en Ubicación y asignación de la visita
    t.abrir(t.deleg, "ubicacion")
    expect(page.locator("[data-prueba=sin-terreno]")).to_contain_text("se puede programar")
    adjunto = page.locator("[data-prueba=form-subir-terreno]")
    adjunto.locator("input[type=file]").set_input_files(archivo("PS", "02_visita_tecnica/terreno_declarado_tlalmanalco.geojson"))
    with page.expect_navigation():
        adjunto.get_by_role("button", name="Adjuntar").click()
    expect(page.locator("[data-prueba=tarjeta-visita-campo]")).to_contain_text("Cargado en Documentos")

    t.asignar_visita()
    t.levantar_poligono()
    t.enviar_a_direccion()

    # Dirección devuelve un documento con observaciones en /validar/
    t.abrir_validacion()
    fila_val = page.locator(f"#tabla-validacion tr[data-clave='{REQ_DEVUELTO}']")
    fila_val.locator("input.marca-faltante").check()
    fila_val.locator("input[type=text]").fill(OBS_DEVOLUCION)
    expect(page.locator("button:has-text('Validar expediente')")).to_be_hidden()
    with page.expect_navigation():
        page.click("button:has-text('Emitir aviso de faltantes')")
    t.etiqueta_estado("faltantes")

    # Delegación notifica el aviso de faltantes en ?pestana=validacion
    t.abrir(t.deleg, "validacion")
    aviso = page.locator("[data-prueba=aviso-faltantes]")
    expect(aviso).to_contain_text(OBS_DEVOLUCION)
    with page.expect_navigation():
        aviso.get_by_role("button", name="Registrar notificación a la persona solicitante").click()
    expect(page.locator("[data-prueba=aviso-faltantes]")).to_contain_text("Notificado a la persona solicitante")

    # Intento de subir la misma copia (rechazado por U11) y carga de copia corregida en ?pestana=requisitos
    revision = exp.revisiones.get(requisito__clave=REQ_DEVUELTO)
    devuelto = revision.documento
    t.r.pestana("requisitos")
    renglon = page.locator(f"tbody.req-fila[data-clave='{REQ_DEVUELTO}']")
    expect(renglon.locator("[data-prueba=observacion-direccion]")).to_contain_text(OBS_DEVOLUCION)
    misma = t.r.tmp / "misma_copia_ps.pdf"
    with devuelto.archivo.open("rb") as f:
        misma.write_bytes(f.read())
    t.revisar_requisito(REQ_DEVUELTO, "entregado", str(misma))
    expect(renglon.locator("[data-prueba=error-req]")).to_contain_text("mismo archivo")

    corregida = t.r.tmp / "escritura_corregida_ps.pdf"
    corregida.write_bytes(pdf_prueba("Escritura pública legible PS Concepto I"))
    t.revisar_requisito(REQ_DEVUELTO, "entregado", str(corregida), abierto=True)
    expect(renglon.locator("[data-prueba=respuesta-observacion]")).to_contain_text("documento nuevo")

    # Reenvío a Dirección y validación final
    t.enviar_a_direccion()
    t.abrir_validacion()
    expect(page.locator(f"#tabla-validacion tr[data-clave='{REQ_DEVUELTO}'] [data-prueba=respuesta-por-resolver]")).to_contain_text(
        OBS_DEVOLUCION
    )
    page.click("button:has-text('Validar expediente')")
    page.wait_for_url("**pestana=validacion")
    t.r.estado("Validado · en dictamen")

    # ------------------------------------------------------------------ 03–04 · Dictámenes, Comité, contrato, firma y acuse portal
    t.dictaminar()
    t.aprobar()
    t.publicar_y_notificar()
    t.contratar()
    t.firmar()

    # Pestaña Contrato muestra el acuse de acceso al portal y su PDF descarga con HTTP 200
    bloque_portal = page.locator("[data-prueba=acuse-acceso-portal]")
    expect(bloque_portal).to_be_visible()
    href_acuse = bloque_portal.locator("a").first.get_attribute("href")
    assert href_acuse
    resp_pdf = page.request.get(f"{live_server.url}{href_acuse}" if href_acuse.startswith("/") else href_acuse)
    assert resp_pdf.status == 200 and resp_pdf.body().startswith(b"%PDF")

    # ------------------------------------------------------------------ 05 · Vale de Planta, fechas inválidas y salidas parciales
    v_vale = paso("PS", "vale_planta")
    t.r.bandeja()
    page.click(f"[data-prueba=panel-vales-por-entregar] a:has-text('{t.folio}')")
    expect(page.locator("[data-prueba=propuesta-planta]")).to_contain_text(v_vale["propuesta"])
    page.select_option("#id_vivero", label=v_vale["vivero"])
    pino = Especie.objects.get(nombre="Pino patula")
    oyamel = Especie.objects.get(nombre="Oyamel")
    page.fill(f"#id_esp_{pino.pk}", v_vale["pino_patula"])
    page.fill(f"#id_esp_{oyamel.pk}", v_vale["oyamel"])
    page.click("button:has-text('Entregar el vale')")
    expect(page.locator("[data-prueba=vigencia]")).to_contain_text("hasta el")

    vale = t.exp.vales.get()
    folio_vale = vale.folio
    t.r.relevo("vivero")
    page.locator("[data-prueba=panel-vales-por-surtir] a:has-text('Abrir la salida de planta')").first.click()
    page.fill("#folio", folio_vale)
    page.click("button:has-text('Validar el vale')")
    expect(page.locator("#form-salida")).to_be_visible()

    # Fechas inválidas rechazadas en #form-salida: futura y anterior a la entrega del vale
    futura = (timezone.localtime(timezone.now()) + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
    page.select_option("#id_especie", label=str(pino))
    page.fill("#id_cantidad", "1000")
    page.fill("#id_fecha_hora", futura)
    page.click("button:has-text('Registrar la salida')")
    expect(page.locator("#mensajes .alert-danger")).to_contain_text("futuras")

    anterior = (timezone.localtime(vale.entregado_en) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M")
    page.select_option("#id_especie", label=str(pino))
    page.fill("#id_cantidad", "1000")
    page.fill("#id_fecha_hora", anterior)
    page.click("button:has-text('Registrar la salida')")
    expect(page.locator("#mensajes .alert-danger")).to_contain_text("anterior a la entrega")
    expect(page.locator("[data-prueba=salidas]")).to_contain_text("Todavía no hay salidas")

    # Dos salidas parciales de la misma especie (Pino patula: 1000 y luego 2000) comprobando el saldo en pantalla
    total_pino = int(v_vale["pino_patula"])
    resto_pino = total_pino - 1000
    page.select_option("#id_especie", label=str(pino))
    page.fill("#id_cantidad", "1000")
    page.fill("#id_fecha_hora", "")
    page.click("button:has-text('Registrar la salida')")
    expect(page.locator("[data-prueba=salidas]")).to_contain_text("1000")
    fila_pino = page.locator("tr[data-especie='Pino patula'] td")
    expect(fila_pino.nth(1)).to_have_text(str(total_pino))
    expect(fila_pino.nth(2)).to_have_text("1000")
    expect(fila_pino.nth(3)).to_have_text(str(resto_pino))
    assert t.exp.estado.clave == "vale_entregado"

    page.select_option("#id_especie", label=str(pino))
    page.fill("#id_cantidad", str(resto_pino))
    page.click("button:has-text('Registrar la salida')")
    expect(page.locator("[data-prueba=salidas]")).to_contain_text(str(resto_pino))
    expect(page.locator("tr[data-especie='Pino patula'] td").nth(2)).to_have_text(str(total_pino))
    expect(page.locator("tr[data-especie='Pino patula'] td").nth(3)).to_have_text("0")
    assert t.exp.estado.clave == "vale_entregado"

    # Salida de Oyamel hasta completar el vale
    page.select_option("#id_especie", label=str(oyamel))
    page.fill("#id_cantidad", v_vale["oyamel"])
    page.click("button:has-text('Registrar la salida')")
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Planta entregada")
    assert t.exp.estado.clave == "planta_entregada"

    # ------------------------------------------------------------------ 06 · Oficio, cuenta bancaria y M1 (70 %)
    t.entregar_cuenta()
    t.ministrar(1)

    # ------------------------------------------------------------------ 07–08 · Portal, M2 bloqueada, revisión, verificación, M2 y cierre
    v_portal = paso("PS", "portal")
    codigo_acceso, _ = _codigos(t.exp.acuses.get(tipo="alta_portal"))
    page.click("button:has-text('Salir')")
    page.get_by_role("link", name="Portal de seguimiento").click()
    page.click("a:has-text('Primer acceso')")
    page.fill("#curp", v_portal["curp"])
    page.fill("#codigo", codigo_acceso)
    page.fill("#contrasena", v_portal["contrasena"])
    page.fill("#confirmacion", v_portal["contrasena"])
    page.click("button[type=submit]")
    page.click(f"a:has-text('{t.folio}')")
    page.select_option("#form-envio-portal #id_tipo", label=v_portal["aviso_termino"])
    page.fill("#form-envio-portal #id_fecha_hecho", timezone.localdate().isoformat())
    page.fill("#form-envio-portal #id_descripcion", "Concluimos la plantación del predio.")
    page.click("#form-envio-portal button[type=submit]")
    expect(page.locator(".alert-success")).to_contain_text("Envío registrado")
    expect(page.locator("[data-prueba=lista-envios] li")).to_have_count(1)
    page.click("button:has-text('Salir')")

    # En ?pestana=pagos, M2 está bloqueada sin verificación
    t.abrir(t.direc, "pagos")
    m2 = page.locator("#ministracion-2")
    expect(m2).to_be_visible()
    expect(m2).to_contain_text("no se puede solicitar")
    expect(m2).to_contain_text("Todavía no se registra la verificación en campo")
    expect(page.locator("[data-prueba=form-envio-m2]")).to_have_count(0)

    # Delegación marca revisado el envío del portal
    t.abrir(t.deleg, "ejecucion")
    page.locator("[data-prueba=comprobaciones] button:has-text('Marcar como revisado')").first.click()
    expect(page.locator(".alert-success")).to_contain_text("revisado")

    # La persona beneficiaria verifica en el portal que aparece «Revisado por la Delegación»
    page.click("button:has-text('Salir')")
    page.get_by_role("link", name="Portal de seguimiento").click()
    page.fill("#curp", v_portal["curp"])
    page.fill("#contrasena", v_portal["contrasena"])
    page.click("button[type=submit]")
    page.click(f"a:has-text('{t.folio}')")
    expect(page.locator("[data-prueba=envio-revisado]")).to_contain_text("Revisado por la Delegación")
    page.click("button:has-text('Salir')")

    # Delegación registra la verificación con superficie y sobrevivencia
    v_verif = paso("PS", "verificacion")
    t.abrir(t.deleg, "ejecucion")
    _elegir_texto(page.locator("#form-verificacion #id_tipo_documento"), v_verif["tipo_documento"])
    page.set_input_files("#form-verificacion #id_archivo", archivo("PS", v_verif["archivo"]))
    page.fill("#form-verificacion #id_fecha_visita", timezone.localdate().isoformat())
    page.fill("#form-verificacion #id_superficie_verificada", v_verif["superficie_verificada"])
    page.fill("#form-verificacion #id_sobrevivencia", v_verif["sobrevivencia"])
    page.click("#form-verificacion button[type=submit]")
    expect(page.locator(".alert-success")).to_contain_text("Verificación registrada")

    # M2 desbloqueada y pagada, cierre del expediente
    t.ministrar(2)
    t.cerrar()
    assert t.exp.vales.get().salidas.count() == 3
    assert list(t.exp.solicitudes_pago.order_by("ministracion").values_list("ministracion", "estado")) == [
        (1, "pagada"), (2, "pagada"),
    ]


def test_hu_3_4_y_5_1_w69_ps_vale_por_vencer_vencido_y_navidenas(
        datos_e2e, contratadas, catalogo_planta, usuarios, page, live_server, entrar, monkeypatch):
    """PS en Chromium: vale por vencer, vale vencido sin reposición (línea 5931) y Concepto III Navideñas sin pagos."""
    vivero, especies = catalogo_planta
    pino = especies["Pino patula"]
    oyamel = especies["Oyamel"]

    # Tres folios PS en la misma Delegación (Amecameca) con una sola llamada a contratadas()
    monkeypatch.setitem(SOLICITUDES_M3, "PS", [
        ("del_amecameca", "Tlalmanalco", "Predio Por Vencer", "Abel Contreras Vega", "plantacion_forestal_comercial", 4),
        ("del_amecameca", "Atlautla", "Predio Vale Vencido", "Elena Morales Ríos", "plantacion_forestal_comercial", 4),
        ("del_amecameca", "Amecameca", "Vivero Los Abetos", "Carlos Mendoza Cruz", "mantenimiento_navidenas", 3),
    ])
    with reloj.en(timezone.now() - timedelta(days=45)):
        _, (exp_pv, exp_venc, exp_nav) = contratadas("PS", cuantas=3)

    deleg_pv = delegado_de(usuarios, exp_pv)
    deleg_venc = delegado_de(usuarios, exp_venc)
    deleg_nav = delegado_de(usuarios, exp_nav)

    # 1. Folio PS con vale por vencer (faltan ~3 días)
    with reloj.en(_momento_vale_por_vencer()):
        vale_pv = planta.emitir_vale(deleg_pv, exp_pv, vivero, [(pino, 4400)])
    assert planta.vale_por_vencer(vale_pv) is True

    # 2. Folio PS con vale vencido (emitido hace 40 días)
    with reloj.en(timezone.now() - timedelta(days=40)):
        vale_venc = planta.emitir_vale(deleg_venc, exp_venc, vivero, [(pino, 4400)])
    assert vale_venc.situacion() == "vencido"

    # 3. Folio PS Concepto III (Plantaciones Navideñas) con planta surtida
    vale_nav = planta.emitir_vale(deleg_nav, exp_nav, vivero, [(oyamel, 500)])
    planta.registrar_salida(usuarios["vivero"], vale_nav, oyamel, 500)
    exp_nav.refresh_from_db()
    assert exp_nav.estado.clave == "planta_entregada"

    # --- Verificación en Chromium: Delegación (vales por vencer, vale vencido sin reposición y Navideñas)
    entrar(deleg_pv.username)
    page.goto(f"{live_server.url}/contrato/vales/")
    expect(page.locator("[data-prueba=vales-por-vencer]")).to_be_visible()
    expect(page.locator("[data-prueba=vales-por-vencer]")).to_contain_text(vale_pv.folio)
    expect(page.locator("[data-prueba=vale-por-vencer]").first).to_be_visible()

    page.goto(f"{live_server.url}/contrato/vales/{vale_pv.folio}/")
    expect(page.locator("[data-prueba=vale-por-vencer]")).to_be_visible()

    # Vale vencido en Delegación: aviso sin reposición citando línea 5931 y sin enlace «Reponer el vale»
    page.goto(f"{live_server.url}/contrato/vales/{vale_venc.folio}/")
    expect(page.locator("[data-prueba=sin-reposicion]")).to_be_visible()
    expect(page.locator("[data-prueba=sin-reposicion]")).to_contain_text("5931")
    expect(page.get_by_role("link", name="Reponer el vale")).to_have_count(0)

    # Plantaciones Navideñas en pestaña Pagos y en bandeja de Delegación
    page.goto(f"{live_server.url}/recepcion/expediente/{exp_nav.folio}/?pestana=pagos")
    expect(page.locator("[data-prueba=sin-ministraciones]")).to_be_visible()
    expect(page.locator("button:has-text('Emitir el oficio')")).to_have_count(0)
    expect(page.locator("#form-comprobante")).to_have_count(0)

    page.goto(f"{live_server.url}/bandeja/")
    expect(page.locator(f"[data-prueba=panel-oficios-por-emitir] a:has-text('{exp_nav.folio}')")).to_have_count(0)

    # --- Verificación en Chromium: Vivero (vale por vencer visible y vale vencido rechazado)
    entrar("vivero")
    page.goto(f"{live_server.url}/contrato/vivero/")
    fila_pv_vivero = page.locator("[data-prueba=por-surtir] tbody tr", has_text=vale_pv.folio)
    expect(fila_pv_vivero).to_have_count(1)
    expect(fila_pv_vivero.locator("[data-prueba=vale-por-vencer]")).to_be_visible()

    page.goto(f"{live_server.url}/contrato/vivero/?folio={vale_venc.folio}")
    expect(page.locator("[data-prueba=vale-no-valido]")).to_be_visible()
    expect(page.locator("#form-salida")).to_have_count(0)
