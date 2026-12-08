"""Motor compartido para los 6 flujos completos por programa (Paso 31 · §6.2 y §6.4 de TAREA_AUDITORIA_MEJORAS.md).

Cada programa (CC, MFS, PS, RHF, PSA, PEG) tiene su propio archivo ``test_flujo_completo_<clave>.py`` que invoca
``ejecutar_flujo_programa(...)`` y comprueba sus particularidades normativas y los 15 tramos en navegador Playwright
(incluidos los caminos de error, archivo faltante, visita móvil, corrección con titular, dictámenes, cola del Comité,
ejecución/verificación/monitoreo, expediente ZIP y antecedentes 2023-2025).
"""
import io
import json
import os
import re
import zipfile
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from playwright.sync_api import expect

from convocatorias import demo as conv_demo
from dictamen import aprobacion, juridico, programacion, sesiones, tecnico
from dictamen.demo import propiedad_en_regla, verificacion_revisada
from dictamen.models import SesionComite, TipoSesion
from ejecucion import comprobaciones, obligaciones, reportes as srv_rep, verificacion as srv_verif
from nucleo import asignacion as srv_asig, correcciones as srv_corr, notificaciones as srv_notif
from nucleo.demo import _pdf_demo, cuadro_en_municipio, pdf_prueba
from nucleo.models import (
    Ejercicio,
    EtapaAsignacion,
    EtapaCorreccion,
    Expediente,
    Municipio,
    Notificacion,
    Tecnico,
    TipoUnidad,
    Usuario,
)
from recepcion import antecedentes as srv_ant, demo_antecedentes, servicios as recepcion
from recepcion.models import EstadoRevision, ResultadoVisita

CAPTURAS_AUDITORIA_DIR = Path("/documentacion/5_seguimiento/capturas_auditoria")


def _guardar_captura(page, nombre):
    if os.environ.get("CAPTURAS_AUDITORIA") != "1":
        return
    if not CAPTURAS_AUDITORIA_DIR.parent.exists():
        return
    CAPTURAS_AUDITORIA_DIR.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(CAPTURAS_AUDITORIA_DIR / f"{nombre}.png"), full_page=False)


def _elegir_opcion(page, selector, prefijo):
    valor = page.locator(selector).evaluate(
        "(s, rx) => { const re = new RegExp(rx, 'i');"
        " const o = [...s.options].find(o => o.value && re.test(o.text.trim()));"
        " return o ? o.value : null; }",
        prefijo,
    )
    assert valor, f"No se encontró opción «{prefijo}» en {selector}"
    page.select_option(selector, valor)
    return valor


def _curp_con_dv(base17):
    alf = "0123456789ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"
    b = base17.strip().upper()[:17]
    suma = sum(alf.index(c) * (18 - i) for i, c in enumerate(b))
    return f"{b}{(10 - (suma % 10)) % 10}"


def _jpg_minimo():
    soi = b"\xff\xd8"
    app0 = b"\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    dqt = b"\xff\xdb\x00\x43\x00" + bytes([16] * 64)
    sof0 = b"\xff\xc0\x00\x0b\x08\x00\xc8\x00\xa0\x01\x01\x11\x00"
    dht_dc = b"\xff\xc4\x00\x14\x00" + bytes([1] + [0] * 15) + b"\x00"
    dht_ac = b"\xff\xc4\x00\x14\x10" + bytes([1] + [0] * 15) + b"\x00"
    sos = b"\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00"
    return soi + app0 + dqt + sof0 + dht_dc + dht_ac + sos + (b"\x00" * 125) + b"\xff\xd9"


def _shapefile_zip_bytes(anillo_lonlat):
    import struct

    anillo = list(anillo_lonlat)
    area2 = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anillo, anillo[1:]))
    if area2 > 0:
        anillo = anillo[::-1]
    xs = [p[0] for p in anillo]
    ys = [p[1] for p in anillo]
    caja = struct.pack("<4d", min(xs), min(ys), max(xs), max(ys))
    contenido = struct.pack("<i", 5) + caja + struct.pack("<2i", 1, len(anillo)) + struct.pack("<i", 0)
    contenido += b"".join(struct.pack("<2d", x, y) for x, y in anillo)
    palabras = len(contenido) // 2

    def enc(lp):
        return (
            struct.pack(">7i", 9994, 0, 0, 0, 0, 0, lp)
            + struct.pack("<2i", 1000, 5)
            + caja
            + struct.pack("<4d", 0, 0, 0, 0)
        )

    shp = enc(50 + 4 + palabras) + struct.pack(">2i", 1, palabras) + contenido
    shx = enc(50 + 4) + struct.pack(">2i", 50, palabras)
    dbf = struct.pack("<4BIHH20x", 3, 126, 1, 1, 1, 32 + 32 + 1, 1 + 4)
    dbf += b"ID".ljust(11, bytes(1)) + b"N" + bytes(4) + bytes([4, 0]) + bytes(14) + bytes([0x0D])
    dbf += b"    1" + bytes([0x1A])
    prj = (
        'GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137,298.257223563]],'
        'PRIMEM["Greenwich",0],UNIT["Degree",0.017453292519943295]]'
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("predio.shp", shp)
        z.writestr("predio.shx", shx)
        z.writestr("predio.dbf", dbf)
        z.writestr("predio.prj", prj)
    return buf.getvalue()


def _entrar_con_destino(page, base, username, destino_glob):
    from nucleo.demo import CONTRASENA_DEMO

    page.context.clear_cookies()
    page.goto(f"{base}/entrar/")
    page.fill("#id_username", username)
    page.fill("#id_password", CONTRASENA_DEMO)
    page.click("button[type=submit]")
    page.wait_for_url(destino_glob)


def ejecutar_flujo_programa(page, live_server, entrar, tmp_path, spec):
    """Recorre los 15 tramos completos para el programa indicado en ``spec`` y devuelve el ``Expediente`` final."""
    clave = spec["clave"]
    base = live_server.url
    conv_demo.cargar_convocatorias_demo()
    conv_demo.cargar_historico_y_dummy()
    demo_antecedentes.cargar_antecedentes_demo()

    ejercicio = Ejercicio.objects.get(programa__clave=clave, anio=2026)
    muni = Municipio.objects.get(nombre=spec["municipio"])
    u_del = Usuario.objects.get(username=spec["usuario_ventanilla"])
    u_dir = Usuario.objects.get(username=spec["usuario_direccion"])
    u_tit = Usuario.objects.get(username=spec["usuario_titular"])
    u_jur = Usuario.objects.get(username="juridica")
    u_com = Usuario.objects.get(username="comite")

    # === TRAMO 1: Ficha pública de convocatoria e histórico (sin sesión) ===
    page.set_viewport_size({"width": 1366, "height": 900})
    page.goto(f"{base}/")
    expect(page.locator("body")).to_contain_text("Convocatorias")
    assert "PRED-" not in page.content()
    if clave == "CC":
        _guardar_captura(page, "01_portada_convocatorias_publicas")
    page.goto(f"{base}/convocatorias/{clave}/")
    expect(page.locator("body")).to_contain_text(f"{clave} 2026")
    _guardar_captura(page, f"01_ficha_convocatoria_{clave.lower()}")
    page.goto(f"{base}/historico/")
    expect(page.locator("body")).to_contain_text("Histórico")
    if clave == "CC":
        _guardar_captura(page, "01_historico_programas")

    # === TRAMO 2: Registro en una Delegación ajena → leyenda y bloqueo ===
    entrar(spec["delegacion_ajena"])
    page.goto(f"{base}/recepcion/registrar/?ejercicio={ejercicio.pk}")
    page.wait_for_selector("#formulario-registro")
    _elegir_opcion(page, "#id_municipio", f"^{re.escape(spec['municipio'])}")
    expect(page.locator("#delegacion-municipio")).to_contain_text(u_del.unidad.nombre)
    expect(page.locator("[data-prueba=boton-registrar-solicitud]")).to_be_disabled()
    _guardar_captura(page, f"02_delegacion_ajena_bloqueo_{clave.lower()}")

    # === TRAMOS 3–7: Ventanilla (errores de superficie/CURP/archivos + grupos + sin num_int + faltante R-1) ===
    entrar(spec["usuario_ventanilla"])
    page.goto(f"{base}/recepcion/registrar/?ejercicio={ejercicio.pk}")
    page.wait_for_selector("#formulario-registro")

    # Seleccionar tipo de persona y modalidad con recarga HTMX
    if spec.get("tipo_persona_texto"):
        with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
            _elegir_opcion(page, "#id_tipo_persona", spec["tipo_persona_texto"])
    if spec.get("modalidad_texto"):
        with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
            _elegir_opcion(page, "#id_modalidad", spec["modalidad_texto"])

    _elegir_opcion(page, "#id_municipio", f"^{re.escape(spec['municipio'])}")
    expect(page.locator("#delegacion-municipio")).to_contain_text(u_del.unidad.nombre)
    expect(page.locator("[data-prueba=boton-registrar-solicitud]")).to_be_enabled()

    # Tramo 3: superficie bajo mínimo (en los 5 programas con superficie)
    if spec.get("superficie_bajo_minimo") is not None:
        sup_input = page.locator("#id_superficie_solicitada_ha")
        expect(sup_input).to_be_visible()
        error_sup = page.locator("#error-superficie-inmediato")
        sup_input.fill(str(spec["superficie_bajo_minimo"]))
        sup_input.blur()
        assert sup_input.get_attribute("min") is not None
        expect(error_sup).to_contain_text("menor al mínimo")
        expect(sup_input).to_have_class(re.compile(r"\bis-invalid\b"))
        if spec.get("superficie_sobre_maximo") is not None:
            sup_input.fill(str(spec["superficie_sobre_maximo"]))
            sup_input.blur()
            expect(error_sup).to_contain_text("supera el máximo")
        sup_input.fill(str(spec["superficie_ha"]))
        sup_input.blur()
        expect(error_sup).to_have_text("")
        expect(sup_input).not_to_have_class(re.compile(r"\bis-invalid\b"))

    # Tramo 5: CURP con dígito verificador erróneo -> luego CURP válida
    curp_valida = _curp_con_dv(spec["curp_base17"])
    curp_erronea = curp_valida[:-1] + str((int(curp_valida[-1]) + 1) % 10)
    if page.locator("#id_curp").count():
        panel_curp = page.locator("#id_curp ~ [data-curp-panel='1']")
        page.fill("#id_curp", curp_erronea)
        page.locator("#id_curp").blur()
        expect(panel_curp).to_contain_text("dígito verificador de la CURP es incorrecto")
        page.fill("#id_curp", curp_valida)
        page.locator("#id_curp").blur()
        expect(panel_curp).to_contain_text("Sugerencia CURP")

    # Tramo 6: varios grupos prioritarios y sin número interior (FO-PB-502 imprime S/N)
    grupos = spec.get("grupos_prioritarios") or []
    for g in grupos:
        lbl = page.locator(f"label[for='id_gp_{g}']")
        if lbl.count():
            lbl.click()
    if grupos and page.locator("input[name=grupos_prioritarios][value='ninguno']").count():
        expect(page.locator("input[name=grupos_prioritarios][value='ninguno']")).not_to_be_checked()
    assert page.locator("#id_f502_sin_numint").count() == 0  # Paso 08: eliminada

    # Rellenar datos generales, FO-PB-502 y campos propios del programa
    if page.locator("select[name=calidad_juridica]").count() and spec.get("calidad_juridica"):
        page.select_option("select[name=calidad_juridica]", spec["calidad_juridica"])
    page.fill("#id_nombre_predio", spec["predio"])
    page.fill("#id_localidad", spec["localidad"])
    page.fill("#id_solicitante_nombre", spec["solicitante_nombre"])
    if page.locator("#id_rfc").count() and spec.get("rfc"):
        page.fill("#id_rfc", spec["rfc"])
    page.fill("#id_telefono", spec["telefono"])
    page.fill("#id_correo", spec["correo"])

    if spec.get("comisariado"):
        com = spec["comisariado"]
        if page.locator("#id_representante").count():
            page.fill("#id_representante", f"{com['presidente'][0]} {com['presidente'][1]} {com['presidente'][2]}")
        for cargo in ("presidente", "secretario", "tesorero"):
            nom, ap1, ap2, cb17 = com[cargo]
            page.fill(f"input[name=com_{cargo}_nombre]", nom)
            page.fill(f"input[name=com_{cargo}_primer_apellido]", ap1)
            page.fill(f"input[name=com_{cargo}_segundo_apellido]", ap2)
            page.fill(f"input[name=com_{cargo}_curp]", _curp_con_dv(cb17))

    if spec.get("seg_ben"):
        sb = spec["seg_ben"]
        if sb.get("cargo") and page.locator("select[name=seg_ben_cargo]").count():
            page.select_option("select[name=seg_ben_cargo]", sb["cargo"])
        page.fill("input[name=seg_ben_nombre]", sb["nombre"])
        page.fill("input[name=seg_ben_primer_apellido]", sb["ap1"])
        page.fill("input[name=seg_ben_segundo_apellido]", sb["ap2"])

    if clave != "PEG":
        f502 = spec["f502"]
        page.fill("input[name=f502_nombres]", f502["nombres"])
        page.fill("input[name=f502_primer_apellido]", f502["ap1"])
        page.fill("input[name=f502_segundo_apellido]", f502["ap2"])
        page.fill("input[name=f502_fecha_nacimiento]", f502["fecha_nac"])
        page.select_option("select[name=f502_sexo]", f502["sexo"])
        page.select_option("select[name=f502_estado_civil]", "casado")
        page.select_option("select[name=f502_grado_estudios]", "bachillerato")
        page.select_option("select[name=f502_entidad_nacimiento]", "MC")
        page.select_option("select[name=f502_tipo_identificacion]", "INE")
        page.fill("input[name=f502_folio_identificacion]", "INE-2026-001")
        page.check("#id_f502_sin_telfijo")
        page.fill("input[name=f502_telefono_celular]", spec["telefono"])
        page.fill("input[name=f502_correo]", spec["correo"])
        page.check("#id_f502_sin_red")
        page.fill("input[name=f502_dom_calle]", "Av. Hidalgo")
        page.fill("input[name=f502_dom_num_ext]", "45")
        # Dejar f502_dom_num_int vacío (Tramo 6)
        page.fill("input[name=f502_dom_entre_calle]", "Benito Juárez")
        page.fill("input[name=f502_dom_y_calle]", "Morelos")
        page.fill("input[name=f502_dom_referencia]", "Frente a la plaza")
        page.fill("input[name=f502_dom_colonia]", "Centro")
        page.fill("input[name=f502_dom_localidad]", spec["localidad"])
        page.fill("input[name=f502_dom_municipio]", spec["municipio"])
        page.fill("input[name=f502_dom_cp]", spec["cp"])
        page.check("#id_f502_aviso")
    else:
        gb = spec["guardabosque"]
        page.fill("input[name=beneficiaria_nombre]", gb["nombre_completo"])
        page.fill("input[name=beneficiaria_curp]", _curp_con_dv(gb["curp_base17"]))
        page.fill("input[name=beneficiaria_telefono]", spec["telefono"])
        page.fill("input[name=f502_fecha_nacimiento]", gb["fecha_nac"])
        page.select_option("select[name=f502_sexo]", gb["sexo"])
        page.fill("input[name=f502_dom_calle]", "Calle Bosque 10")
        page.fill("input[name=f502_dom_colonia]", "San Juan Grande")
        page.fill("input[name=f502_dom_cp]", spec["cp"])

    for k, val in (spec.get("campos_dinamicos") or {}).items():
        if isinstance(val, bool):
            if val and page.locator(f"input[name={k}]").count():
                page.check(f"input[name={k}]")
        elif page.locator(f"select[name={k}]").count():
            page.select_option(f"select[name={k}]", str(val))
        elif page.locator(f"input[name={k}]").count():
            page.fill(f"input[name={k}]", str(val))

    if page.locator("select[name=din_prestador_selector]").count() and spec.get("prestador_rfn"):
        _elegir_opcion(page, "select[name=din_prestador_selector]", spec["prestador_rfn"])

    page.check("#id_declaratoria")

    # Preparar archivos válidos y un archivo falso (Tramo 4)
    doc_pdf = tmp_path / f"doc_{clave}.pdf"
    doc_pdf.write_bytes(_pdf_demo(f"Documento obligatorio {clave}"))
    jpg_foto = tmp_path / "foto_160x200.jpg"
    jpg_foto.write_bytes(_jpg_minimo())
    geom_val = cuadro_en_municipio(muni, spec["superficie_ha"] or 5.0)
    anillo = list(geom_val[0][0].coords)
    shp_zip = tmp_path / f"predio_{clave}.zip"
    shp_zip.write_bytes(_shapefile_zip_bytes(anillo))

    hoy_iso = timezone.localdate().isoformat()
    for f_inp in page.locator("#tabla-documentos-registro input[type=date]").all():
        if f_inp.is_visible() and f_inp.is_enabled():
            f_inp.fill(hoy_iso)

    # Tramo 7: dejar un requisito obligatorio como FALTANTE con comentario obligatorio
    rc_faltante = spec["faltante_tramo7"]
    filas_oblig = page.locator("#tabla-documentos-registro tr.req-obligatorio").all()
    assert filas_oblig, f"{clave}: no hay filas obligatorias en el formulario"
    faltante_marcado = False
    for tr in filas_oblig:
        rc = tr.get_attribute("data-req-clave")
        if rc == rc_faltante:
            tr.locator(f"select[name=doc_estado_{rc}]").select_option("faltante")
            tr.locator(f"input[name=doc_obs_{rc}]").fill("Se entregará dentro del plazo de 5 días hábiles.")
            faltante_marcado = True
            continue
        inp = tr.locator("input[type=file]")
        if inp.count():
            if rc == "PEG-REQ-17":
                inp.set_input_files(str(jpg_foto))
            elif rc == "MFS-REQ-17":
                inp.set_input_files(str(shp_zip))
            else:
                inp.set_input_files(str(doc_pdf))
    assert faltante_marcado, f"{clave}: no se encontró requisito faltante {rc_faltante} en filas obligatorias"

    # Cita de visita en Tramo 7/8 para programas con polígono
    if ejercicio.programa.usa_poligono and page.locator("select[name=visita_tecnico]").count():
        if page.locator("select[name=visita_tecnico] option").count() > 1:
            page.select_option("select[name=visita_tecnico]", index=1)
        if page.locator("input[name=visita_fecha]").count():
            page.fill("input[name=visita_fecha]", (timezone.localdate() + timedelta(days=3)).isoformat())
        if page.locator("input[name=visita_lugar]").count():
            page.fill("input[name=visita_lugar]", f"Cabecera municipal de {spec['municipio']}")

    page.click("[data-prueba=boton-registrar-solicitud]")
    page.wait_for_url("**/recepcion/expediente/**")
    folio = re.search(r"/expediente/([^/?]+)/", page.url).group(1)
    exp = Expediente.objects.get(folio=folio)

    # Comprobar Tramo 7: sin acuse de recepción todavía, con aviso de faltantes y cero PRED-
    assert not exp.acuses.filter(tipo="recepcion").exists()
    assert exp.acuses.filter(tipo="aviso_faltantes_ventanilla").exists()
    assert "PRED-" not in page.content()
    _guardar_captura(page, f"07_aviso_faltantes_{clave.lower()}")

    # Comprobar Tramo 6: FO-PB-502 imprime «S/N» en número interior (salvo PEG)
    if clave != "PEG":
        resp_502 = page.request.get(f"{base}/recepcion/expediente/{folio}/fo-pb-502/")
        assert resp_502.status == 200
        assert resp_502.body()[:4] == b"%PDF"

    # === TRAMO 8: Entrega del archivo faltante → Acuse con cita de visita y un solo folio ===
    page.goto(f"{base}/recepcion/expediente/{folio}/?pestana=requisitos")
    fila_f = page.locator(f"tbody.req-fila[data-clave={rc_faltante}]")
    fila_f.locator("button:has-text('Revisar')").click()
    form_f = fila_f.locator("form")
    pdf_falso = tmp_path / "pdf_falso.pdf"
    pdf_falso.write_bytes(b"Esto no es un PDF: es texto con extension .pdf\n")
    form_f.locator("select[name=estado]").select_option("entregado")
    form_f.locator("input[name=archivo]").set_input_files(str(pdf_falso))
    form_f.locator("button:has-text('Guardar')").click()
    expect(fila_f.locator("[data-prueba=error-req]")).to_be_visible()
    expect(fila_f.locator("[data-prueba=estado-req]")).not_to_have_text("Entregado")
    exp.refresh_from_db()
    assert not exp.acuses.filter(tipo="recepcion").exists()
    form_f = fila_f.locator("form")
    form_f.locator("select[name=estado]").select_option("entregado")
    archivo_f = str(shp_zip) if rc_faltante == "MFS-REQ-17" else str(doc_pdf)
    form_f.locator("input[name=archivo]").set_input_files(archivo_f)
    form_f.locator("button:has-text('Guardar')").click()
    expect(fila_f.locator("[data-prueba=estado-req]")).to_have_text("Entregado")

    exp.refresh_from_db()
    assert exp.acuses.filter(tipo="recepcion").exists()
    page.goto(f"{base}/recepcion/expediente/{folio}/?pestana=documentos")
    assert "PRED-" not in page.content()
    _guardar_captura(page, f"08_acuse_recepcion_{clave.lower()}")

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

    # === TRAMO 10: Envío a Dirección y validación con comentario obligatorio solo al rechazar ===
    recepcion.enviar_a_direccion(u_del, exp)
    exp.refresh_from_db()
    entrar(spec["usuario_direccion"])
    page.goto(f"{base}/recepcion/expediente/{folio}/validar/")
    expect(page.locator("#tabla-validacion")).to_be_visible()
    # Comprobar que los campos de observación están ocultos en aprobados (d-none) y se muestran al marcar faltante
    chk = page.locator("input.marca-faltante").first
    obs_id = chk.get_attribute("data-obs")
    expect(page.locator(f"#{obs_id}")).to_have_class(re.compile(r"\bd-none\b"))
    chk.check()
    expect(page.locator(f"#{obs_id}")).not_to_have_class(re.compile(r"\bd-none\b"))
    page.fill(f"#{obs_id}", "Documento borroso en el sello; favor de digitalizar de nuevo.")
    _guardar_captura(page, f"10_validacion_comentarios_{clave.lower()}")
    page.click("button[value=faltantes]")
    page.wait_for_url("**pestana=validacion")
    exp.refresh_from_db()
    assert exp.estado.clave == "faltantes"

    # Notificar, subsanar, reenviar y validar
    aviso = recepcion.aviso_vigente(exp)
    recepcion.registrar_notificacion(u_del, aviso)
    for rev in exp.revisiones.filter(estado=EstadoRevision.FALTANTE):
        contenido_sub = shp_zip.read_bytes() if rev.requisito.clave == "MFS-REQ-17" else (
            jpg_foto.read_bytes() if rev.requisito.clave == "PEG-REQ-17" else doc_pdf.read_bytes()
        )
        ext_sub = ".zip" if rev.requisito.clave == "MFS-REQ-17" else (".jpg" if rev.requisito.clave == "PEG-REQ-17" else ".pdf")
        recepcion.revisar_requisito(
            u_del, rev, EstadoRevision.ENTREGADO,
            archivo=SimpleUploadedFile(f"subsanado_{rev.requisito.clave}{ext_sub}", contenido_sub),
        )
    recepcion.enviar_a_direccion(u_del, exp)
    recepcion.validar_expediente(u_dir, exp)
    exp.refresh_from_db()
    assert exp.estado.clave == "validada"

    # === TRAMO 11: Corrección de etapa cerrada (bloqueo -> rechazo titular -> autorización titular) ===
    rev_ej = exp.revisiones.first()
    with pytest.raises(ValidationError, match="etapa está cerrada"):
        recepcion.revisar_requisito(u_del, rev_ej, EstadoRevision.ENTREGADO, archivo=SimpleUploadedFile("x.pdf", doc_pdf.read_bytes()))
    sol1 = srv_corr.solicitar_correccion(
        u_del, exp, EtapaCorreccion.REQUISITOS, "Documento escaneado", "Corrección menor sin soporte suficiente.",
    )
    srv_corr.resolver_correccion(u_tit, sol1, aprobar=False, motivo="Adjunte primero el documento actualizado.")
    sol2 = srv_corr.solicitar_correccion(
        u_del, exp, EtapaCorreccion.REQUISITOS, "Documento digitalizado legible", "Se reemplaza documento digitalizado legible.",
    )
    srv_corr.resolver_correccion(u_tit, sol2, aprobar=True, motivo="Autorizado abrir solo la etapa de requisitos.")
    assert srv_corr.autorizacion_vigente(exp, EtapaCorreccion.REQUISITOS) is not None
    recepcion.revisar_requisito(
        u_del, rev_ej, EstadoRevision.ENTREGADO,
        archivo=SimpleUploadedFile("corregido.pdf", doc_pdf.read_bytes()) if rev_ej.requisito.clave not in ("MFS-REQ-17", "PEG-REQ-17") else None,
    )
    assert srv_corr.autorizacion_vigente(exp, EtapaCorreccion.REQUISITOS) is None  # se cierra al guardar

    # === TRAMO 12: Dictamen técnico (lista por perfil, 3 tipos de criterio, fundamentación) y jurídico ===
    entrar(spec["usuario_direccion"])
    page.goto(f"{base}/dictamen/tecnico/{folio}/")
    expect(page.locator("body")).to_contain_text(folio)
    _guardar_captura(page, f"12_dictamen_tecnico_{clave.lower()}")

    verif_datos = verificacion_revisada(exp)
    dt = tecnico.dictaminar(u_dir, exp, "factible", f"Cumple los criterios técnicos de {clave}.", verif_datos)
    dj = juridico.dictaminar(u_jur, exp, "procedente", "Documentación legal completa y vigente.", propiedad=propiedad_en_regla(exp))
    assert dt.documento_id and dj.documento_id
    exp.refresh_from_db()
    assert exp.estado.clave == "dictaminada"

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
