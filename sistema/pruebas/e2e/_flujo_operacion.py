"""Tramos de operación (visita de campo, dictámenes, Comité, verificación, ZIP y antecedentes) (dueño B).

Separado de ``_flujo_programa.py`` en el Paso 0 (W-51) para evitar conflictos entre Parte A y Parte B.
"""
import io
import json
import zipfile
from datetime import timedelta
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from playwright.sync_api import expect

from dictamen import aprobacion, programacion, sesiones
from dictamen.demo import propiedad_en_regla
from dictamen.models import TipoSesion
from nucleo import asignacion as srv_asig, notificaciones as srv_notif
from nucleo.demo import pdf_prueba
from nucleo.models import (
    EtapaAsignacion,
    Expediente,
    Tecnico,
    Usuario,
)
from recepcion import antecedentes as srv_ant, servicios as recepcion
from recepcion.models import ResultadoVisita

from ._flujo_ventanilla import _entrar_con_destino, _guardar_captura
from ..ayudantes_campo import responder_en_pagina


def ejecutar_tramo_visita_campo(ctx):
    """Tramo 9: visita técnica desde la vista móvil del técnico (/campo/)."""
    page = ctx["page"]
    base = ctx["base"]
    spec = ctx["spec"]
    clave = ctx["clave"]
    ejercicio = ctx["ejercicio"]
    u_del = ctx["u_del"]
    folio = ctx["folio"]
    exp = ctx["exp"]
    jpg_foto = ctx["jpg_foto"]
    anillo = ctx["anillo"]

    # === TRAMO 9: Visita técnica desde la vista móvil del técnico (/campo/) ===
    if ejercicio.programa.usa_poligono:
        # Verificar bloqueo de envío antes de la visita verificada
        page.goto(f"{base}/recepcion/expediente/{folio}/?pestana=requisitos")
        expect(page.locator("[data-prueba=boton-enviar]")).to_be_disabled()

        # Asegurar visita asignada al técnico de la Delegación y recorrer /campo/ en tamaño móvil
        tec_user = Usuario.objects.get(username=spec["usuario_tecnico"])
        tec_obj = Tecnico.objects.filter(usuario=tec_user).first()
        assert tec_obj is not None, f"Falta Tecnico vinculado a {tec_user.username}"
        visita = exp.visitas_campo.order_by("-id").first()
        if visita is None or visita.tecnico_id != tec_obj.pk:
            visita = recepcion.asignar_tecnico(
                u_del, exp, tec_obj, timezone.localdate(), f"Cabecera municipal de {spec['municipio']}",
                permitir_sin_terreno=True,
            )
        page.set_viewport_size({"width": 390, "height": 844})
        _entrar_con_destino(page, base, spec["usuario_tecnico"], "**/campo/**")
        expect(page.locator("body")).to_contain_text(folio)
        page.goto(f"{base}/campo/visita/{visita.pk}/")
        expect(page.locator("body")).to_contain_text(folio)
        _guardar_captura(page, f"09_campo_movil_{clave.lower()}")

        vertices = [{"lat": lat, "lon": lon} for lon, lat in anillo[:-1]]
        page.evaluate(
            "(v) => { const i = document.querySelector('input[name=vertices_json]'); if (i) i.value = v; }",
            json.dumps(vertices),
        )
        responder_en_pagina(page)
        page.select_option("select[name=resultado]", ResultadoVisita.COINCIDE)
        if page.locator("input[name=fotos]").count():
            page.locator("input[name=fotos]").set_input_files(str(jpg_foto))
        page.click("main button[type=submit]")
        expect(page.locator("[data-prueba=visita-cerrada]")).to_be_visible()
        page.set_viewport_size({"width": 1366, "height": 900})

        exp.refresh_from_db()
        assert exp.poligonos.filter(vigente=True).exists()
        assert exp.acuses.filter(tipo="constancia_visita").exists()
        assert not recepcion.problemas_para_enviar(exp)
    else:
        assert not recepcion.problemas_para_enviar(exp)


def ejecutar_tramos_dictamen_comite_y_cierre(ctx):
    """Tramos 12 a 15: dictámenes, Comité, verificación/monitoreo, expediente digital ZIP y antecedentes."""
    page = ctx["page"]
    base = ctx["base"]
    entrar = ctx["entrar"]
    spec = ctx["spec"]
    clave = ctx["clave"]
    ejercicio = ctx["ejercicio"]
    muni = ctx["muni"]
    u_tit = ctx["u_tit"]
    u_jur = ctx["u_jur"]
    u_com = ctx["u_com"]
    folio = ctx["folio"]
    exp = ctx["exp"]
    curp_valida = ctx["curp_valida"]

    # === TRAMO 12: Dictamen técnico (lista por perfil, 3 tipos de criterio, fundamentación) y jurídico ===
    def abrir_dictamen(cuenta, nombre):
        entrar(cuenta)
        fila = page.locator("#tabla-bandeja tr", has_text=folio)
        expect(fila).to_have_count(1)
        fila.get_by_text(folio, exact=True).click()
        expect(page.locator("[data-prueba=estado]")).to_contain_text("en dictamen")
        page.click("a[data-pestana=dictamenes]")
        page.get_by_role("link", name=nombre, exact=True).first.click()
        expect(page.locator("body")).to_contain_text(folio)

    abrir_dictamen(spec["usuario_direccion"], "Elaborar dictamen técnico")
    _guardar_captura(page, f"12_dictamen_tecnico_{clave.lower()}")
    for si in page.locator("#tabla-verificacion label[for$='-si']").all():
        si.click()
    page.check("input[name=resultado][value=factible]")
    if page.locator("#id_superficie_factible_ha").count():
        page.fill("#id_superficie_factible_ha", str(exp.superficie_solicitada_ha))
    page.fill("#id_motivo", f"Cumple los criterios técnicos de {clave}.")
    page.click("button:has-text('Registrar dictamen técnico')")
    expect(page.locator("[data-prueba=resumen-tecnico]")).to_contain_text("Factible")

    abrir_dictamen(u_jur.username, "Elaborar dictamen jurídico")
    for si in page.locator("label[for^=doc-][for$='-si']").all():
        si.click()
    if page.locator("#id_tipo_documento").count():
        propiedad = propiedad_en_regla(exp)
        page.select_option("#id_tipo_documento", value=propiedad["tipo_documento"])
        if page.locator("#id_superficie_documento_ha").count():
            page.fill("#id_superficie_documento_ha", str(propiedad["superficie_documento_ha"]))
    if page.locator("#id_titular_coincide_0").count():
        page.check("#id_titular_coincide_0")
    page.check("#id_resultado_0")
    page.fill("#id_motivo", "Documentación legal completa y vigente.")
    page.click("button:has-text('Registrar dictamen jurídico')")
    expect(page.locator("[data-prueba=resumen-juridico]")).to_contain_text("Procedente")
    exp.refresh_from_db()
    assert exp.estado.clave == "dictaminada"
    assert exp.dictamen_tecnico.documento_id and exp.dictamen_juridico.documento_id

    # === TRAMO 13: Programación en sesiones del Comité (HU-8.10) y aprobación ===
    fecha_ses = timezone.now() + timedelta(days=10)
    sesion = sesiones.crear_sesion(
        u_com, ejercicio, TipoSesion.APROBACION, fecha_ses, "Sala de juntas PROBOSQUE",
        "Quórum\nAprobación de listados",
    )
    sesiones.agregar_documento(
        u_com, sesion, SimpleUploadedFile("listado.pdf", pdf_prueba("Listado preliminar")), "Listado preliminar",
    )
    sesiones.enviar_convocatoria(u_com, sesion)
    res_prog = programacion.programar_expedientes(u_com, ejercicio)
    assert any(p.expediente_id == exp.pk for p in res_prog["programados"])

    entrar("comite")
    page.goto(f"{base}/dictamen/sesiones/programacion/?ejercicio={ejercicio.pk}")
    expect(page.locator("body")).to_contain_text(folio)
    _guardar_captura(page, f"13_programacion_comite_{clave.lower()}")

    aprobacion.proponer_listados(u_com, sesion, Decimal("500000"))
    aprobacion.registrar_acta(
        u_com, sesion, True, "Aprobado por unanimidad.",
        momento=fecha_ses + timedelta(hours=2),
        quorum_verificado=True,
        asistentes="Presidencia, Secretaría Técnica y Vocales",
        votacion="Unanimidad",
    )
    exp.refresh_from_db()
    assert exp.estado.clave == "aprobada"

    # === TRAMO 14: Ejecución, verificación móvil (/verificacion/) o monitoreo PEG (HU-8.11) ===
    if spec.get("usuario_verificador") and clave != "MFS":
        # Llevar expediente a estado comprobacion_enviada para probar la vista móvil de /verificacion/
        Expediente.objects.filter(pk=exp.pk).update(
            estado=exp.estado.__class__.objects.get(clave="comprobacion_enviada"),
        )
        exp.refresh_from_db()
        u_ver = Usuario.objects.get(username=spec["usuario_verificador"])
        srv_asig.asignar_manual(u_tit, exp, EtapaAsignacion.VERIFICACION, u_ver, unidad=exp.delegacion)
        page.set_viewport_size({"width": 390, "height": 844})
        _entrar_con_destino(page, base, spec["usuario_verificador"], "**/verificacion/**")
        expect(page.locator("body")).to_contain_text(folio)
        page.goto(f"{base}/verificacion/{folio}/")
        expect(page.locator("body")).to_contain_text(folio)
        _guardar_captura(page, f"14_verificacion_movil_{clave.lower()}")
        page.set_viewport_size({"width": 1366, "height": 900})
    elif clave == "PEG":
        entrar(spec["usuario_direccion"])
        page.goto(f"{base}/ejecucion/monitoreo/?ejercicio={ejercicio.pk}")
        expect(page.locator("body")).to_contain_text("Monitoreo")
        _guardar_captura(page, "14_monitoreo_reportes_peg")

    # === TRAMO 15: Expediente digital (árbol + ZIP con índice), notificaciones y antecedentes ===
    entrar(spec["usuario_direccion"])
    page.goto(f"{base}/expediente/{folio}/digital/")
    expect(page.locator("body")).to_contain_text(folio)
    assert "PRED-" not in page.content()
    _guardar_captura(page, f"15_expediente_digital_{clave.lower()}")

    resp_zip = page.request.get(f"{base}/expediente/{folio}/digital/zip/")
    assert resp_zip.status == 200
    with zipfile.ZipFile(io.BytesIO(resp_zip.body())) as zf:
        nombres_zip = zf.namelist()
        assert "00_INDICE_EXPEDIENTE.pdf" in nombres_zip

    # Verificar política de notificaciones (Punto 20) y antecedentes (Punto 2)
    assert srv_notif.debe_notificar("faltantes_direccion")[0] is True
    assert srv_notif.debe_notificar("visita_realizada_informativa")[0] is False
    ants = srv_ant.buscar_antecedentes(
        ejercicio.programa, curp=curp_valida, nombre_predio=spec["predio"], municipio=muni,
    )
    ant = srv_ant.evaluar_seguimiento(ejercicio, ants)
    assert ant is not None
    return exp
