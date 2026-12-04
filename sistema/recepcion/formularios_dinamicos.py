"""Motor dinámico de formularios, validaciones cruzadas y restricciones de archivos por programa.

Lee toda su configuración desde ``datos/formularios_programas.json`` (y ``reglas/<CLAVE>.json`` vía
``nucleo.reglas``), de modo que agregar un nuevo programa solo requiere declarar su bloque JSON
sin modificar el código de recepción.
"""
from datetime import date
from decimal import Decimal, InvalidOperation
import re
from pathlib import Path

from django.core.exceptions import ValidationError
from django.utils import timezone

from nucleo import reglas
from nucleo.catalogos import datos_formularios

RE_CURP = re.compile(
    r"^[A-Z][AEIOUX][A-Z]{2}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])[HM]"
    r"(AS|BC|BS|CC|CS|CH|CL|CM|DF|DG|GT|GR|HG|JC|MC|MN|MS|NT|NL|OC|PL|QT|QR|SP|SL|SR|TC|TS|TL|VZ|YN|ZS|NE)"
    r"[B-DF-HJ-NP-TV-Z]{3}[A-Z\d]\d$"
)
RE_RFC_FISICA = re.compile(r"^[A-ZÑ&]{4}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])[A-Z\d]{3}$")
RE_RFC_MORAL = re.compile(r"^[A-ZÑ&]{3}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])[A-Z\d]{3}$")
RE_CP = re.compile(r"^\d{5}$")


def catalogos_generales():
    return datos_formularios().get("catalogos_generales", {})


def clave_programa(ejercicio_o_clave):
    if isinstance(ejercicio_o_clave, str):
        return ejercicio_o_clave
    if hasattr(ejercicio_o_clave, "programa"):
        return ejercicio_o_clave.programa.clave
    if hasattr(ejercicio_o_clave, "clave"):
        return ejercicio_o_clave.clave
    return ""


def config_programa(ejercicio_o_clave):
    """Configuración efectiva del programa (por_omision + bloque específico en datos/formularios_programas.json)."""
    datos = datos_formularios()
    base = dict(datos.get("por_omision", {}))
    clave = clave_programa(ejercicio_o_clave)
    propio = datos.get("programas", {}).get(clave, {})
    base.update(propio)
    base["clave_programa"] = clave
    return base


def usa_rfn(ejercicio_o_clave):
    return bool(config_programa(ejercicio_o_clave).get("usa_rfn", False))


def permite_prestador_externo(ejercicio_o_clave):
    return bool(config_programa(ejercicio_o_clave).get("permite_prestador_externo", False))


def rfn_es_obligatorio(ejercicio_o_clave, modalidad=None):
    cfg = config_programa(ejercicio_o_clave)
    clave_mod = getattr(modalidad, "clave", modalidad) or ""
    return clave_mod in set(cfg.get("rfn_obligatorio_modalidades", []))


def extensiones_para_requisito(ejercicio, requisito):
    """Devuelve (lista_extensiones, descripcion, config_extra) permitidas para un requisito del programa."""
    cfg = config_programa(ejercicio)
    por_req = cfg.get("extensiones_por_requisito", {}).get(requisito.clave, {})
    exts = [e.lower() for e in (por_req.get("extensiones") or cfg.get("extensiones_permitidas") or [".pdf", ".jpg", ".jpeg", ".png"])]
    desc = por_req.get("descripcion") or ("Formatos permitidos: " + ", ".join(exts))
    return exts, desc, por_req


def validar_archivo_requisito(ejercicio, requisito, archivo, municipio=None):
    """Valida extensión, tamaño y (cuando aplica) integridad JPG o polígono del archivo de un requisito."""
    if archivo is None or not getattr(archivo, "name", ""):
        raise ValidationError(f"{requisito.clave}: debe adjuntar un archivo.")
    exts, desc, extra = extensiones_para_requisito(ejercicio, requisito)
    ext = Path(archivo.name).suffix.lower()
    if ext not in exts:
        raise ValidationError(
            f"{requisito.clave}: el archivo «{archivo.name}» tiene extensión «{ext or 'sin extensión'}» no permitida "
            f"para {clave_programa(ejercicio)}. {desc}."
        )
    if getattr(archivo, "size", 1) == 0:
        raise ValidationError(f"{requisito.clave}: el archivo «{archivo.name}» está vacío.")
    if extra.get("validar_imagen_jpg"):
        archivo.seek(0)
        cabecera = archivo.read(3)
        archivo.seek(0)
        if cabecera != b"\xff\xd8\xff":
            raise ValidationError(
                f"{requisito.clave}: la fotografía del Guardabosque debe ser una imagen JPG válida (cabecera JPEG)."
            )
    if extra.get("validar_poligono"):
        from . import geometria
        geom, _ = geometria.leer_archivo(archivo)
        geometria.revisar_validez(geom)
        if municipio is not None:
            ubicacion, aviso = geometria.ubicacion_en_municipio(geom, municipio)
            if ubicacion == "fuera":
                raise ValidationError(f"{requisito.clave}: {aviso}")
        archivo.seek(0)


def es_requisito_obligatorio_en_registro(ejercicio, requisito, *, con_representante_legal=False, es_refrendo=False):
    """Indica si el requisito exige obligatoriamente entrega al dar de alta la solicitud."""
    cfg = config_programa(ejercicio)
    if con_representante_legal and requisito.clave in set(cfg.get("requisitos_representante_legal", [])):
        return True
    if es_refrendo and requisito.aplica_en_refrendo is False:
        return False  # puede cumplirse con documentación vigente en archivo de PROBOSQUE
    if requisito.es_condicional:
        return False
    return True


def campos_dinamicos_para(ejercicio, modalidad=None, es_refrendo=False):
    """Devuelve (campos_predio, secciones_programa) filtrados para la modalidad y refrendo actuales."""
    cfg = config_programa(ejercicio)
    clave_mod = getattr(modalidad, "clave", modalidad) or ""
    rfn_oblig = rfn_es_obligatorio(ejercicio, modalidad)

    def _aplica(campo):
        if campo.get("solo_refrendo") and not es_refrendo:
            return False
        mods = campo.get("modalidades")
        if mods and clave_mod and clave_mod not in mods:
            return False
        return True

    campos_predio = [dict(c) for c in cfg.get("campos_predio", []) if _aplica(c)]
    secciones = []
    for sec in cfg.get("secciones", []):
        campos = []
        for c in sec.get("campos", []):
            if not _aplica(c):
                continue
            item = dict(c)
            if item.get("obligatorio_si_rfn"):
                item["obligatorio"] = rfn_oblig
            campos.append(item)
        if campos:
            secciones.append({**sec, "campos": campos})
    return campos_predio, secciones


def _parse_fecha(valor):
    if isinstance(valor, date):
        return valor
    texto = (valor or "").strip()
    if not texto:
        return None
    try:
        return date.fromisoformat(texto)
    except ValueError:
        return None


def _parse_decimal(valor):
    if valor in (None, ""):
        return None
    try:
        return Decimal(str(valor).strip())
    except InvalidOperation:
        return None


def validar_curp(curp, *, fecha_nacimiento=None, sexo=None, exigir_mayor_edad=False, fecha_referencia=None):
    """Valida formato de CURP y consistencia con fecha de nacimiento, sexo y mayoría de edad."""
    errores = []
    limpia = (curp or "").strip().upper()
    if not limpia:
        return errores
    if not RE_CURP.match(limpia):
        errores.append(f"La CURP «{limpia}» no tiene el formato oficial de 18 caracteres.")
        return errores
    yy = int(limpia[4:6])
    mm = int(limpia[6:8])
    dd = int(limpia[8:10])
    sexo_curp = limpia[10]
    fn = _parse_fecha(fecha_nacimiento)
    if fn is not None:
        if (fn.year % 100) != yy or fn.month != mm or fn.day != dd:
            errores.append(
                f"La fecha de nacimiento ({fn:%d/%m/%Y}) no coincide con la fecha contenida en la CURP ({limpia[4:10]})."
            )
    if sexo and sexo.upper() in ("H", "M") and sexo.upper() != sexo_curp:
        errores.append(f"El sexo capturado ({sexo.upper()}) no coincide con el sexo en la CURP ({sexo_curp}).")
    if exigir_mayor_edad:
        hoy = fecha_referencia or timezone.localdate()
        if fn is None:
            siglo = 2000 if limpia[16].isalpha() else 1900
            try:
                fn = date(siglo + yy, mm, dd)
            except ValueError:
                fn = None
        if fn is not None:
            edad = hoy.year - fn.year - ((hoy.month, hoy.day) < (fn.month, fn.day))
            if edad < 18:
                errores.append(f"La persona Guardabosque debe ser mayor de edad (18 años o más; edad calculada: {edad} años).")
    return errores


def validar_rfc(rfc, *, curp="", es_fisica=True):
    """Valida formato de RFC y consistencia con los primeros 10 caracteres de la CURP en personas físicas."""
    errores = []
    limpio = (rfc or "").strip().upper()
    if not limpio:
        return errores
    patron = RE_RFC_FISICA if es_fisica else RE_RFC_MORAL
    if not patron.match(limpio):
        esperado = "13 caracteres (persona física)" if es_fisica else "12 caracteres (persona moral / núcleo agrario)"
        errores.append(f"El RFC «{limpio}» no tiene el formato oficial de {esperado}.")
        return errores
    curp_l = (curp or "").strip().upper()
    if es_fisica and len(curp_l) >= 10 and limpio[:10] != curp_l[:10]:
        errores.append(
            f"El RFC ({limpio[:10]}…) no coincide con los primeros 10 caracteres de la CURP ({curp_l[:10]}…)."
        )
    return errores


def extraer_datos_post(post_data, ejercicio, modalidad=None, es_refrendo=False):
    """Extrae todos los campos dinámicos y de los formatos FO-PB-501-A/B, FO-PB-502 y PEG desde request.POST."""
    cfg = config_programa(ejercicio)
    campos_predio, secciones = campos_dinamicos_para(ejercicio, modalidad=modalidad, es_refrendo=es_refrendo)
    g = lambda k: (post_data.get(k) or "").strip()

    comisariado = {
        "presidente_nombre": g("com_presidente_nombre"),
        "presidente_primer_apellido": g("com_presidente_primer_apellido"),
        "presidente_segundo_apellido": g("com_presidente_segundo_apellido"),
        "secretario_nombre": g("com_secretario_nombre"),
        "secretario_primer_apellido": g("com_secretario_primer_apellido"),
        "secretario_segundo_apellido": g("com_secretario_segundo_apellido"),
        "tesorero_nombre": g("com_tesorero_nombre"),
        "tesorero_primer_apellido": g("com_tesorero_primer_apellido"),
        "tesorero_segundo_apellido": g("com_tesorero_segundo_apellido"),
    }
    segunda_beneficiaria = {
        "nombre": g("seg_ben_nombre"),
        "primer_apellido": g("seg_ben_primer_apellido"),
        "segundo_apellido": g("seg_ben_segundo_apellido"),
        "curp": g("seg_ben_curp").upper(),
    }
    fo_pb_502 = {
        "primer_apellido": g("f502_primer_apellido"),
        "segundo_apellido": g("f502_segundo_apellido"),
        "nombres": g("f502_nombres"),
        "fecha_nacimiento": g("f502_fecha_nacimiento"),
        "sexo": g("f502_sexo").upper(),
        "estado_civil": g("f502_estado_civil"),
        "grado_estudios": g("f502_grado_estudios"),
        "tipo_identificacion": g("f502_tipo_identificacion"),
        "folio_identificacion": g("f502_folio_identificacion"),
        "nacionalidad": g("f502_nacionalidad") or "Mexicana",
        "entidad_nacimiento": g("f502_entidad_nacimiento"),
        "telefono_fijo": g("f502_telefono_fijo"),
        "telefono_celular": g("f502_telefono_celular"),
        "red_social": g("f502_red_social"),
        "dom_calle": g("f502_dom_calle"),
        "dom_num_ext": g("f502_dom_num_ext"),
        "dom_num_int": g("f502_dom_num_int"),
        "dom_entre_calle": g("f502_dom_entre_calle"),
        "dom_y_calle": g("f502_dom_y_calle"),
        "dom_referencia": g("f502_dom_referencia"),
        "dom_colonia": g("f502_dom_colonia"),
        "dom_localidad": g("f502_dom_localidad"),
        "dom_municipio": g("f502_dom_municipio"),
        "dom_entidad": g("f502_dom_entidad") or "Estado de México",
        "dom_cp": g("f502_dom_cp"),
        "aviso_privacidad_aceptado": post_data.get("f502_aviso_privacidad") in ("on", "true", "1", True),
    }
    predio_extra = {}
    for c in campos_predio:
        k = f"din_{c['clave']}"
        predio_extra[c["clave"]] = (post_data.get(k) in ("on", "true", "1", True)) if c["tipo"] == "boolean" else g(k)

    programa_extra = {}
    for sec in secciones:
        for c in sec["campos"]:
            k = f"din_{c['clave']}"
            programa_extra[c["clave"]] = (post_data.get(k) in ("on", "true", "1", True)) if c["tipo"] == "boolean" else g(k)

    return {
        "formato": cfg.get("formato", "FO-PB-501-A"),
        "calidad_juridica": g("calidad_juridica"),
        "calidad_juridica_otro": g("calidad_juridica_otro"),
        "grupo_prioritario": g("grupo_prioritario") or "ninguno",
        "declaratoria_aceptada": post_data.get("declaratoria_aceptada") in ("on", "true", "1", True),
        "comisariado": comisariado,
        "segunda_beneficiaria": segunda_beneficiaria,
        "fo_pb_502": fo_pb_502,
        "predio_extra": predio_extra,
        "programa_extra": programa_extra,
    }


def validar_datos_solicitud(ejercicio, tipo_persona, modalidad, superficie_solicitada_ha, datos_solicitud, *,
                            es_refrendo=False, con_representante_legal=False, curp="", rfc="",
                            beneficiaria_curp="", fecha_referencia=None, estricto=True):
    """Valida todos los campos de los formatos A/B/502/PEG y las consistencias cruzadas entre datos.

    Devuelve lista de errores (vacía si todo es válido y consistente).
    """
    errores = []
    if not datos_solicitud:
        return errores
    cfg = config_programa(ejercicio)
    campos_predio, secciones = campos_dinamicos_para(ejercicio, modalidad=modalidad, es_refrendo=es_refrendo)
    tp_clave = getattr(tipo_persona, "clave", tipo_persona) or ""
    es_nucleo = tp_clave == "nucleo_agrario"
    es_fisica = tp_clave == "fisica"
    es_peg = clave_programa(ejercicio) == "PEG"

    # 1. Comisariado (Presidente, Secretario, Tesorero) en Núcleos Agrarios (FO-PB-501-A, FO-PB-501-B y PEG)
    com = datos_solicitud.get("comisariado") or {}
    if estricto and es_nucleo and cfg.get("requiere_comisariado_en_nucleo", True):
        for cargo, pref in [("Presidente(a)", "presidente"), ("Secretario(a)", "secretario"), ("Tesorero(a)", "tesorero")]:
            if not (com.get(f"{pref}_nombre") or "").strip() or not (com.get(f"{pref}_primer_apellido") or "").strip():
                errores.append(
                    f"Núcleo agrario: capture el nombre y primer apellido del {cargo} del Comisariado "
                    f"(apartado I.3 de {cfg.get('formato', 'Solicitud Única')})."
                )

    # 2. Segunda persona beneficiaria (FO-PB-501-A y FO-PB-501-B)
    seg = datos_solicitud.get("segunda_beneficiaria") or {}
    if estricto and cfg.get("requiere_segunda_beneficiaria") and not es_nucleo:
        if not (seg.get("nombre") or "").strip() or not (seg.get("primer_apellido") or "").strip():
            errores.append(
                f"Designe a la segunda persona beneficiaria (nombre y primer apellido, apartado I.3 de {cfg.get('formato')})."
            )
    if seg.get("curp"):
        errores.extend(validar_curp(seg["curp"]))

    # 3. FO-PB-502 y consistencia CURP / RFC / fecha de nacimiento / sexo
    f502 = datos_solicitud.get("fo_pb_502") or {}
    curp_objetivo = beneficiaria_curp if es_peg else curp
    if estricto and cfg.get("requiere_fo_pb_502"):
        for clave_f, etiqueta_f in [
            ("nombres", "Nombre(s) en FO-PB-502"),
            ("primer_apellido", "Primer apellido en FO-PB-502"),
            ("fecha_nacimiento", "Fecha de nacimiento en FO-PB-502"),
            ("sexo", "Sexo (H/M) en FO-PB-502"),
            ("tipo_identificacion", "Tipo de identificación oficial en FO-PB-502"),
            ("folio_identificacion", "Clave o folio de la identificación oficial en FO-PB-502"),
            ("dom_calle", "Calle del domicilio en FO-PB-502"),
            ("dom_colonia", "Colonia o localidad del domicilio en FO-PB-502"),
            ("dom_cp", "Código postal del domicilio en FO-PB-502"),
        ]:
            if not (f502.get(clave_f) or "").strip():
                errores.append(f"Falta completar: {etiqueta_f}.")
        if not f502.get("aviso_privacidad_aceptado"):
            errores.append("Debe confirmar la aceptación del Aviso de Privacidad del formato FO-PB-502.")
    if f502.get("dom_cp") and not RE_CP.match(f502["dom_cp"]):
        errores.append("El código postal en FO-PB-502 debe tener 5 dígitos.")
    if curp_objetivo:
        errores.extend(validar_curp(
            curp_objetivo,
            fecha_nacimiento=f502.get("fecha_nacimiento"),
            sexo=f502.get("sexo"),
            exigir_mayor_edad=es_peg,
            fecha_referencia=fecha_referencia,
        ))
    elif estricto and (es_fisica or es_peg):
        etiqueta = "del Guardabosque" if es_peg else "de la persona solicitante"
        errores.append(f"Capture la CURP actualizada {etiqueta}.")
    if rfc:
        errores.extend(validar_rfc(rfc, curp=curp if es_fisica else "", es_fisica=es_fisica))

    # 4. Declaratoria de no litigio ni condicionante
    if estricto and not datos_solicitud.get("declaratoria_aceptada"):
        errores.append(f"Debe confirmar la «{cfg.get('declaratoria_titulo', 'Declaratoria de no litigio')}».")

    # 5. Campos dinámicos del predio (Sección II) y vigencia del órgano en PEG
    predio_extra = datos_solicitud.get("predio_extra") or {}
    if estricto:
        for c in campos_predio:
            if c.get("obligatorio") and not str(predio_extra.get(c["clave"], "")).strip():
                errores.append(f"Falta completar en datos del predio: «{c['etiqueta']}».")
    if predio_extra.get("predio_certificado") == "si" and not (predio_extra.get("tipo_certificado") or "").strip():
        errores.append("Indicó que el predio está certificado: especifique el tipo de certificado.")
    if predio_extra.get("otro_programa_apoyo") == "si" and not (predio_extra.get("otro_programa_donde") or "").strip():
        errores.append("Indicó que recibe otro apoyo federal/estatal/municipal: especifique en qué programa o dependencia.")
    if cfg.get("requiere_vigencia_organo"):
        ini = _parse_fecha(predio_extra.get("vigencia_representacion_inicio"))
        fin = _parse_fecha(predio_extra.get("vigencia_representacion_fin"))
        if ini and fin and fin < ini:
            errores.append("La fecha de término de vigencia del Órgano de Representación no puede ser anterior al inicio.")

    # 6. Superficie solicitada contra rango del programa/modalidad y desglose por concepto
    prog_extra = datos_solicitud.get("programa_extra") or {}
    if cfg.get("usa_superficie"):
        sup = _parse_decimal(superficie_solicitada_ha)
        if estricto and (sup is None or sup <= 0):
            errores.append("Capture la superficie solicitada (ha) mayor a cero.")
        if sup is not None and sup > 0:
            rango = reglas.rango_superficie(ejercicio, modalidad)
            dentro = reglas.en_rango(rango, sup)
            if dentro is False:
                errores.append(
                    f"La superficie solicitada ({sup} ha) está fuera del rango permitido por las reglas del programa "
                    f"({rango['texto']}, {rango['numeral']})."
                )
            # Consistencia con desglose de superficie si se llenó alguno de los campos suma_superficie
            campos_suma = [c for sec in secciones for c in sec["campos"] if c.get("suma_superficie")]
            valores_suma = [_parse_decimal(prog_extra.get(c["clave"])) for c in campos_suma]
            capturados = [v for v in valores_suma if v is not None]
            if capturados:
                total_desglose = sum(capturados, Decimal("0"))
                if abs(total_desglose - sup) > Decimal("0.01"):
                    errores.append(
                        f"La suma del desglose de superficie ({total_desglose} ha) no coincide con la superficie total "
                        f"solicitada ({sup} ha)."
                    )

    # 7. Campos dinámicos de Sección III (incluyendo RFN obligatorio en MFS ETF)
    if estricto:
        for sec in secciones:
            for c in sec["campos"]:
                val = prog_extra.get(c["clave"], "")
                if c.get("obligatorio") and not str(val).strip():
                    errores.append(f"Falta completar: «{c['etiqueta']}».")
                if c["tipo"] == "integer" and str(val).strip():
                    try:
                        n = int(val)
                    except ValueError:
                        errores.append(f"«{c['etiqueta']}» debe ser un número entero.")
                    else:
                        if c.get("min") is not None and n < c["min"]:
                            errores.append(f"«{c['etiqueta']}» no puede ser menor a {c['min']}.")
                        if c.get("max") is not None and n > c["max"]:
                            errores.append(f"«{c['etiqueta']}» no puede ser mayor a {c['max']}.")

    # 8. Si PSAHEM indica fondos concurrentes, pedir año y superficie
    if prog_extra.get("psa_fondos_concurrentes") == "si":
        if not str(prog_extra.get("psa_anio_convenio", "")).strip():
            errores.append("Indicó fondos concurrentes PSA-CONAFOR: capture el año del convenio.")
        if not str(prog_extra.get("psa_superficie_conafor_ha", "")).strip():
            errores.append("Indicó fondos concurrentes PSA-CONAFOR: capture la superficie en convenio (ha).")

    return errores


def validar_consistencia_expediente(expediente):
    """Revisión integral de consistencia de los datos capturados de un expediente (para HU-1.4 y pestaña Solicitud).

    Devuelve lista de dicts ``{"clave", "ok", "mensaje"}``.
    """
    hallazgos = []
    cfg = config_programa(expediente.ejercicio)
    datos = expediente.datos_solicitud or {}

    # 1. Consistencia de datos del formulario (si fueron capturados)
    if datos:
        errores_datos = validar_datos_solicitud(
            expediente.ejercicio, expediente.tipo_persona, expediente.modalidad,
            expediente.superficie_solicitada_ha, datos,
            es_refrendo=expediente.es_refrendo,
            con_representante_legal=expediente.con_representante_legal,
            curp=expediente.solicitante.curp,
            rfc=expediente.solicitante.rfc,
            beneficiaria_curp=expediente.persona_beneficiaria.curp if expediente.persona_beneficiaria else "",
            fecha_referencia=timezone.localtime(expediente.fecha_recepcion).date(),
            estricto=False,
        )
        hallazgos.append({
            "clave": "datos_formato",
            "ok": not errores_datos,
            "mensaje": "Datos del formato consistentes (CURP, RFC, desgloses y campos del programa)."
            if not errores_datos else "; ".join(errores_datos),
        })
        if expediente.tipo_persona.clave == "nucleo_agrario":
            com = datos.get("comisariado") or {}
            completo = all(
                (com.get(f"{p}_nombre") or "").strip() and (com.get(f"{p}_primer_apellido") or "").strip()
                for p in ("presidente", "secretario", "tesorero")
            )
            hallazgos.append({
                "clave": "comisariado",
                "ok": completo,
                "mensaje": "Integrantes del Comisariado completos (Presidente, Secretario y Tesorero)."
                if completo else "Falta registrar Presidente(a), Secretario(a) o Tesorero(a) del Comisariado.",
            })

    # 2. Consistencia superficie solicitada vs rango y vs polígono vigente
    if cfg.get("usa_superficie") and expediente.superficie_solicitada_ha:
        rango = reglas.rango_superficie(expediente.ejercicio, expediente.modalidad)
        en_r = reglas.en_rango(rango, expediente.superficie_solicitada_ha)
        hallazgos.append({
            "clave": "superficie_rango",
            "ok": en_r is not False,
            "mensaje": f"Superficie solicitada ({expediente.superficie_solicitada_ha} ha) dentro de {rango['texto']}."
            if en_r is not False else f"Superficie solicitada ({expediente.superficie_solicitada_ha} ha) fuera de {rango['texto']}.",
        })

    if expediente.programa.usa_poligono:
        pol = expediente.poligonos.filter(vigente=True).first()
        if pol is not None:
            ok_mun = pol.ubicacion_municipio != "fuera"
            hallazgos.append({
                "clave": "poligono_municipio",
                "ok": ok_mun,
                "mensaje": f"Polígono vigente ({pol.superficie_ha} ha): {pol.get_ubicacion_municipio_display()}."
                if ok_mun else f"El polígono está fuera del municipio de {expediente.predio.municipio.nombre}.",
            })
            if expediente.superficie_solicitada_ha:
                dif = abs(Decimal(pol.superficie_ha) - Decimal(expediente.superficie_solicitada_ha))
                pct = (dif * 100 / max(Decimal(expediente.superficie_solicitada_ha), Decimal("0.0001")))
                coincide = pct <= Decimal("15")
                hallazgos.append({
                    "clave": "poligono_superficie",
                    "ok": coincide,
                    "mensaje": f"Superficie del polígono ({pol.superficie_ha} ha) acorde con la solicitada ({expediente.superficie_solicitada_ha} ha)."
                    if coincide else f"Diferencia de {pct:.1f} % entre superficie solicitada ({expediente.superficie_solicitada_ha} ha) y polígono ({pol.superficie_ha} ha).",
                })

    # 3. Extensiones de archivos entregados conformes al programa
    invalidos = []
    for rev in expediente.revisiones.select_related("requisito", "documento"):
        if rev.documento_id and rev.documento.archivo:
            exts, _, _ = extensiones_para_requisito(expediente.ejercicio, rev.requisito)
            ext = Path(rev.documento.archivo.name).suffix.lower()
            if ext not in exts:
                invalidos.append(f"{rev.requisito.clave} ({ext})")
    hallazgos.append({
        "clave": "extensiones_archivos",
        "ok": not invalidos,
        "mensaje": "Todos los archivos adjuntos cumplen los formatos permitidos para el programa."
        if not invalidos else "Archivos con extensión no permitida para el programa: " + ", ".join(invalidos),
    })
    return hallazgos
