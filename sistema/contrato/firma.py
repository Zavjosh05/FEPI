"""HU-3.3 · Firma del contrato.

- ``registrar_firma``: la Delegación registra el contrato firmado (fecha y hora, quién firma, el archivo digitalizado y
  la **verificación de firmas y sello** por tipo de persona, que son datos en ``datos/contrato.json``). En MFS pide además
  el contrato de servicios técnicos con el RFN y la carta compromiso; en PEG, la credencial entregada (también datos).
  Deja acuse, el hito ``firma_contrato`` y el estado ``contratada``, y dice si la firma fue en la fecha programada.
- Dos fechas (R-03), ya configuradas por programa en ``nucleo.plazos``: ``firma_programada`` y ``firma_liberacion``. Una
  firma posterior a la programada pero anterior a la de liberación es válida y se marca «fuera de la fecha programada».
- ``revisar_firmas`` (lo corre ``manage.py revisar_plazos``): señala los contratos cuyo vencimiento para liberar el recurso
  ya pasó sin firma (estado ``sin_firma_en_plazo``, bitácora y aviso en la bandeja de la Dirección, decisión P-08).
  ``liberar_recurso`` **no es automático**: lo confirma una persona del área responsable con un motivo.
"""
import hashlib
from functools import lru_cache

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from dictamen.comun import exigir_acceso, exigir_programa, exigir_unidad
from dictamen.seguimiento import exigir_vigente
from nucleo import archivos, dias_habiles, extensiones, firma_electronica, plazos
from nucleo.acuses import emitir_acuse
from nucleo.catalogos import leer_json
from nucleo.models import Documento, Expediente, TipoDocumento, TipoUnidad, expedientes_visibles

from .models import Contrato, EstadoContrato, Firmante, TipoFirma
from nucleo.trazabilidad import registra_usuario

ESTADOS_SIN_FIRMA = ("publicada", "notificada", "contrato_elaborado", "contrato_en_delegacion")
EXTENSIONES = (".pdf", ".jpg", ".jpeg", ".png")


# ----------------------------------------------------------------------------- datos por programa
@lru_cache(maxsize=2)
def _datos(ruta):
    return leer_json(ruta)


def datos_contrato():
    return _datos(str(settings.DATOS_DIR / "contrato.json"))


def puntos_de_verificacion(expediente):
    """Puntos de verificación de firmas y sello según el tipo de persona (datos, no código)."""
    cfg = datos_contrato()["verificacion_firmas"]
    clave = expediente.tipo_persona.clave
    clave = cfg.get("equivalencias", {}).get(clave, clave)
    clave = cfg.get("por_programa", {}).get(expediente.programa.clave, clave)
    return list(cfg["por_tipo_persona"].get(clave) or cfg["por_tipo_persona"][cfg["por_omision"]])


def formalizacion_propia(expediente):
    """``{"fundamento", "elementos": [...]}`` que el programa y modalidad piden además del contrato (MFS ETF y PEG), o vacío (M-15)."""
    bloque = datos_contrato()["formalizacion_propia"].get(expediente.programa.clave) or {"fundamento": "", "elementos": []}
    clave_mod = expediente.modalidad.clave if expediente.modalidad_id else ""
    filtrados = []
    for e in bloque.get("elementos", []):
        mods = e.get("modalidades")
        prefs = e.get("modalidades_prefijo")
        if mods and clave_mod not in mods:
            continue
        if prefs and clave_mod and not any(clave_mod.startswith(p) for p in prefs):
            continue
        filtrados.append(e)
    return {"fundamento": bloque.get("fundamento", "") if filtrados else "", "elementos": filtrados}


def rfn_de_solicitud(expediente):
    """Reconstruye el RFN capturado en la solicitud (FO-PB-501-B) para prellenar y cotejar en firma de MFS (M-15)."""
    prog_extra = (expediente.datos_solicitud or {}).get("programa_extra") or {}
    if prog_extra.get("psf_rfn"):
        return str(prog_extra["psf_rfn"]).strip()
    partes = [
        str(prog_extra.get(k) or "").strip()
        for k in ("psf_rfn_libro", "psf_rfn_tipo", "psf_rfn_volumen", "psf_rfn_numero", "psf_rfn_anio")
    ]
    partes = [p for p in partes if p]
    return "-".join(partes) if partes else ""


def fechas_de_firma(expediente):
    """(fecha programada de firma, vencimiento para liberar el recurso), cada uno ``Vencimiento`` o None."""
    return (plazos.vencimiento(expediente, "firma_programada"), plazos.vencimiento(expediente, "firma_liberacion"))


def dias_que_faltan(vencimiento, hoy=None):
    """Días hábiles que faltan para la fecha (negativo si ya pasó); None si no hay fecha."""
    if vencimiento is None or not vencimiento.tiene_fecha:
        return None
    hoy = hoy or timezone.localdate()
    if hoy > vencimiento.vencimiento:
        return -dias_habiles.dias_habiles_entre(vencimiento.vencimiento, hoy)
    return dias_habiles.dias_habiles_entre(hoy, vencimiento.vencimiento)


# ----------------------------------------------------------------------------- consultas
def por_firmar(usuario):
    return expedientes_visibles(usuario).filter(estado__clave="contrato_en_delegacion")


def firmados(usuario):
    return Contrato.objects.filter(
        expediente__in=expedientes_visibles(usuario), firmado_en__isnull=False,
    ).select_related(
        "expediente__predio__municipio", "expediente__ejercicio__programa", "expediente__solicitante", "acuse_firma",
    ).order_by("-firmado_en")


def sin_firma(usuario, liberados=False):
    qs = Contrato.objects.filter(
        expediente__in=expedientes_visibles(usuario), senalado_en__isnull=False,
    ).select_related(
        "expediente__predio__municipio", "expediente__ejercicio__programa", "expediente__solicitante",
    ).order_by("-senalado_en")
    if not liberados:   # la que el Comité ya dio de baja (HU-2.4) no queda por liberar
        return qs.filter(liberado_en__isnull=True).exclude(expediente__estado__clave="baja")
    return qs.filter(liberado_en__isnull=False)


# ----------------------------------------------------------------------------- firma
def _validar_archivo(archivo, nombre):
    if archivo is None or not getattr(archivo, "name", ""):
        raise ValidationError(f"Falta el archivo: {nombre}.")
    if not archivo.name.lower().endswith(EXTENSIONES):
        raise ValidationError(f"«{nombre}» debe ser PDF, JPG o PNG.")
    if getattr(archivo, "size", 1) == 0:
        raise ValidationError(f"«{nombre}» está vacío.")
    archivos.exigir_formato(archivo, EXTENSIONES, f"«{nombre}»")   # D-68: el contenido corresponde a la extensión


def _contenido(archivo):
    archivo.seek(0)
    datos = archivo.read()
    archivo.seek(0)
    return datos


def _nombre(archivo, base):
    extension = "." + archivo.name.rsplit(".", 1)[-1].lower() if "." in archivo.name else ""
    return f"{base}{extension}"


def _identidades_firmantes_contrato(expediente):
    """Identidades (RFC y CURP) autorizadas para firmar el contrato con e.firma (V-02, W-01, W-02):
    persona beneficiaria/solicitante, representante legal o integrantes del comisariado del núcleo agrario.
    La segunda persona beneficiaria solo puede firmar si ya fue sustituida como titular por acuerdo del Comité
    (HU-6.1), en cuyo caso figura en ``expediente.persona_beneficiaria``."""
    lista = []
    if expediente.solicitante_id:
        lista.append({
            "nombre": expediente.solicitante.nombre,
            "rfc": expediente.solicitante.rfc,
            "curp": expediente.solicitante.curp,
        })
    if expediente.persona_beneficiaria_id:
        lista.append({
            "nombre": expediente.persona_beneficiaria.nombre,
            "rfc": expediente.persona_beneficiaria.rfc,
            "curp": expediente.persona_beneficiaria.curp,
        })
    datos = expediente.datos_solicitud or {}
    com = datos.get("comisariado") or {}
    for cargo in ("presidente", "secretario", "tesorero"):
        curp_c = (com.get(f"{cargo}_curp") or "").strip()
        rfc_c = (com.get(f"{cargo}_rfc") or "").strip()
        if curp_c or rfc_c:
            nombre_c = " ".join(
                x for x in (com.get(f"{cargo}_nombre"), com.get(f"{cargo}_primer_apellido"),
                            com.get(f"{cargo}_segundo_apellido")) if x
            )
            etiqueta = f"{nombre_c}, {cargo} del comisariado" if nombre_c else f"{cargo} del comisariado"
            lista.append({"nombre": etiqueta, "rfc": rfc_c, "curp": curp_c})
    # W-01: leer representante_curp / representante_rfc guardados por formularios_dinamicos.extraer_datos_post
    rep_curp = (datos.get("representante_curp") or "").strip()
    rep_rfc = (datos.get("representante_rfc") or "").strip()
    rep_obj = datos.get("representante_legal")
    if isinstance(rep_obj, dict):
        rep_curp = rep_curp or (rep_obj.get("curp") or "").strip()
        rep_rfc = rep_rfc or (rep_obj.get("rfc") or "").strip()
    if rep_curp or rep_rfc:
        lista.append({"nombre": "representante legal", "rfc": rep_rfc, "curp": rep_curp})
    return lista


def firmantes_autorizados(expediente):
    """Nombre y RFC/CURP de quienes pueden firmar el contrato con e.firma, para mostrarlo en la pantalla de firma."""
    return firma_electronica.describir_firmantes(_identidades_firmantes_contrato(expediente))


def nombres_sugeridos(expediente):
    """Nombre que se propone según quién firma; se puede corregir y no cambia lo que se coteja (RU-18).

    Cuando hay una persona beneficiaria propia (Guardabosque en PEG) firma ella: quien representa a la persona solicitante
    es representante del núcleo agrario, no suyo, y no se propone."""
    representante = ""
    if not expediente.persona_beneficiaria_id:
        legal = (expediente.datos_solicitud or {}).get("representante_legal")
        representante = expediente.solicitante.representante or (legal.get("nombre", "") if isinstance(legal, dict) else "")
    return {Firmante.PERSONA.value: expediente.beneficiaria.nombre, Firmante.REPRESENTANTE.value: representante or ""}


@registra_usuario
def registrar_firma(usuario, expediente, firmado_en, firmante, firmante_nombre, archivo, verificacion,
                    elementos=None, observaciones="", momento=None, tipo_firma=TipoFirma.AUTOGRAFA,
                    certificado_efirma=None, llave_efirma=None, contrasena_efirma="",
                    autogenerar_pdf=False):
    """La Delegación registra el contrato firmado (firma autógrafa digitalizada o firma electrónica e.firma X.509).

    ``verificacion``: claves de los puntos verificados (deben ser todos). ``elementos``: ``{clave: {"archivo", "dato"}}``
    de la formalización propia del programa (MFS, PEG)."""
    exigir_unidad(usuario, TipoUnidad.DELEGACION)
    exigir_acceso(usuario, expediente)
    expediente.refresh_from_db()
    estado = expediente.estado.clave
    if estado == "sin_firma_en_plazo":
        raise ValidationError("El contrato ya está señalado como «sin firma en plazo»: la firma ya no se puede registrar. "
                              "El área responsable debe confirmar la liberación del recurso.")
    if estado == "recurso_liberado":
        raise ValidationError("El recurso de esta solicitud ya se liberó: la firma ya no se puede registrar.")
    exigir_vigente(expediente, "la firma del contrato ya no se puede registrar")
    if estado != "contrato_en_delegacion":
        raise ValidationError(f"El expediente está «{expediente.estado}»: solo se registra la firma de un contrato que "
                              "ya llegó a la Delegación.")
    contrato = getattr(expediente, "contrato", None)
    if contrato is None or not contrato.enviado:
        raise ValidationError("El contrato todavía no se envía a la Delegación.")
    ahora = momento or timezone.now()
    if momento is None and ahora < contrato.enviado_en:   # P-206: sin hora capturada, «ahora» nunca queda antes del paso anterior (el reloj del equipo puede atrasarse)
        ahora = contrato.enviado_en
    if firmado_en is None:
        firmado_en = ahora
    if firmado_en > ahora and not plazos.modo_atemporal_activo():
        raise ValidationError("La fecha y la hora de la firma no pueden ser futuras.")
    if firmado_en < contrato.enviado_en and not plazos.modo_atemporal_activo():
        raise ValidationError("La firma no puede ser anterior al envío del contrato a la Delegación "
                              f"({timezone.localtime(contrato.enviado_en):%d/%m/%Y %H:%M} h).")
    if firmante not in Firmante.values:
        raise ValidationError("Indique quién firma: la persona beneficiaria o su representante.")
    if not (firmante_nombre or "").strip():
        raise ValidationError("Indique el nombre de quien firma.")
    if tipo_firma not in TipoFirma.values:
        raise ValidationError("Tipo de firma no reconocido.")
    if archivo is not None or not autogenerar_pdf:
        _validar_archivo(archivo, "el contrato firmado digitalizado")
    sello_efirma = None
    if tipo_firma == TipoFirma.ELECTRONICA:
        sello_efirma = firma_electronica.firmar_registro(
            folio=contrato.folio,
            expediente_folio=expediente.folio,
            tipo="firma_contrato",
            fecha_hora=firmado_en,
            usuario=usuario,
            payload_datos={
                "contrato": contrato.folio, "expediente": expediente.folio,
                "firmante": firmante, "firmante_nombre": firmante_nombre.strip(),
                "registrado_por": usuario.username,
            },
            firmante_nombre=firmante_nombre.strip(),
            archivo_cer=certificado_efirma,
            archivo_key=llave_efirma,
            contrasena_efirma=contrasena_efirma,
            exigir_efirma=True,
            identidades_permitidas=_identidades_firmantes_contrato(expediente),
            rol_esperado="la persona beneficiaria, su representante legal o un integrante del comisariado del expediente",
        )
    # verificación de firmas y sello
    puntos = puntos_de_verificacion(expediente)
    marcados = set(verificacion or ())
    faltan = [p["texto"] for p in puntos if p["clave"] not in marcados]
    if faltan:
        raise ValidationError("Falta verificar: " + "; ".join(faltan) + ". El contrato no se recibe incompleto.")
    # formalización propia del programa y modalidad (M-15)
    pedidos = formalizacion_propia(expediente)["elementos"]
    recibidos = elementos or {}
    from nucleo.models import Tecnico, TipoTecnico
    rfn_esperado = rfn_de_solicitud(expediente)
    for e in pedidos:
        r = recibidos.get(e["clave"]) or {}
        _validar_archivo(r.get("archivo"), e["nombre"])
        if e.get("dato"):
            dato_val = (r.get("dato") or "").strip()
            if not dato_val:
                raise ValidationError(f"Falta el dato «{e['dato']['etiqueta']}» de {e['nombre']}.")
            if e["dato"].get("clave") == "rfn":
                tec_match = Tecnico.objects.filter(tipo=TipoTecnico.PRESTADOR, rfn__iexact=dato_val).first()
                if tec_match is not None and (not tec_match.activo or not tec_match.vigente):
                    raise ValidationError(
                        f"El prestador con RFN «{dato_val}» ({tec_match.nombre}) no se encuentra activo o vigente en el catálogo."
                    )
                if rfn_esperado and dato_val.upper() != rfn_esperado.upper():
                    # Si la solicitud capturó el RFN por partes o clave completa, comparar cuando coincida formato
                    tec_sol = Tecnico.objects.filter(tipo=TipoTecnico.PRESTADOR, rfn__iexact=rfn_esperado).first()
                    if tec_sol is not None or rfn_esperado.upper().startswith("RFN-"):
                        raise ValidationError(
                            f"El RFN capturado en el contrato ({dato_val}) no coincide con el RFN del prestador "
                            f"propuesto en la solicitud ({rfn_esperado})."
                        )
    # las dos fechas (R-03)
    programada, liberacion = fechas_de_firma(expediente)
    dia_firma = timezone.localtime(firmado_en).date()
    fuera_de_plazo = bool(liberacion is not None and liberacion.tiene_fecha and dia_firma > liberacion.vencimiento)
    if fuera_de_plazo and not plazos.vigencia_pruebas_activa():
        raise ValidationError(
            f"La firma es del {dia_firma:%d/%m/%Y} y el vencimiento para liberar el recurso fue el "
            f"{liberacion.vencimiento:%d/%m/%Y}: el contrato queda señalado como «sin firma en plazo».")
    en_programada = not fuera_de_plazo and not (
        programada is not None and programada.tiene_fecha and dia_firma > programada.vencimiento
    )
    if archivo is None:
        from . import contratos as mod_contratos

        efirma_bloque = None
        if sello_efirma:
            efirma_bloque = {
                "firmante_nombre": sello_efirma.get("firmante_nombre") or firmante_nombre.strip(),
                "firmante_rfc_curp": sello_efirma.get("firmante_rfc_curp", ""),
                "certificado_serie": sello_efirma.get("certificado_serie", ""),
                "certificado_emisor": sello_efirma.get("certificado_emisor", ""),
                "cadena_original": sello_efirma.get("cadena_original", ""),
                "sello_digital": sello_efirma.get("sello_digital", ""),
            }
        archivo = mod_contratos.generar_contrato_firmado_pdf(
            contrato,
            firmantes={"beneficiaria": firmante_nombre.strip(), "probosque": str(usuario)},
            fecha_firma=firmado_en,
            efirma_bloque=efirma_bloque,
        )
    contenido = _contenido(archivo)
    with transaction.atomic():
        contrato.estado = EstadoContrato.FIRMADO
        contrato.firmado_en = firmado_en
        contrato.firmante = firmante
        contrato.firmante_nombre = firmante_nombre.strip()
        contrato.firma_tipo = tipo_firma
        contrato.firma_cadena_original = sello_efirma["cadena_original"] if sello_efirma else ""
        contrato.firma_sello = sello_efirma["sello_digital"] if sello_efirma else ""
        contrato.firma_certificado_serie = sello_efirma["certificado_serie"] if sello_efirma else ""
        contrato.firma_certificado_pem = sello_efirma.get("certificado_pem", "") if sello_efirma else ""
        contrato.huella_firma = hashlib.sha256(contenido).hexdigest()
        contrato.verificacion_firma = [{"clave": p["clave"], "texto": p["texto"], "cumple": True} for p in puntos]
        contrato.fecha_programada = programada.vencimiento if programada is not None else None
        contrato.fecha_liberacion = liberacion.vencimiento if liberacion is not None else None
        contrato.en_fecha_programada = en_programada
        contrato.dentro_de_plazo = not fuera_de_plazo
        contrato.observaciones_firma = (observaciones or "").strip()
        contrato.firma_registrada_por = usuario
        contrato.firma_registrada_en = ahora
        contrato.archivo_firmado.save(_nombre(archivo, f"{contrato.folio}_firmado"), ContentFile(contenido), save=False)
        contrato._change_reason = "Firma del contrato registrada"
        contrato.save()
        for e in pedidos:
            r = recibidos[e["clave"]]
            contenido_el = _contenido(r["archivo"])
            el = Documento(
                expediente=expediente, tipo=TipoDocumento.FORMALIZACION, clave=e["clave"], nombre=e["nombre"],
                huella=hashlib.sha256(contenido_el).hexdigest(), fecha_entrega=ahora,
                registrado_por=usuario, unidad=usuario.unidad,
                datos={"dato_etiqueta": (e.get("dato") or {}).get("etiqueta", ""), "dato": (r.get("dato") or "").strip()},
            )
            el.archivo.save(_nombre(r["archivo"], e["clave"]), ContentFile(contenido_el), save=True)
        if fuera_de_plazo:
            situacion = "Fuera de plazo (vigencia de pruebas)"
        elif en_programada:
            situacion = "Dentro del plazo, en la fecha programada"
        else:
            situacion = "Dentro del plazo, fuera de la fecha programada"
        renglones = [
            ("Contrato", contrato.folio), ("Solicitud", expediente.folio),
            ("Persona beneficiaria", expediente.solicitante.nombre),
            ("Firma", f"{Firmante(firmante).label}: {contrato.firmante_nombre} ({contrato.get_firma_tipo_display()})"),
            *([("Certificado e.firma (serie X.509)", contrato.firma_certificado_serie),
               ("Autoridad Certificadora (AC) emisora", sello_efirma.get("certificado_emisor") or "AC de confianza"),
               ("Titular e.firma (RFC / CURP)", sello_efirma.get("firmante_rfc_curp") or contrato.firmante_nombre),
               ("Firma electrónica (RSA-SHA256)", contrato.firma_sello)]
              if contrato.firma_certificado_pem else (
                  [("Identificador de sello de integridad", contrato.firma_certificado_serie),
                   ("Sello de integridad del sistema (no es e.firma)", contrato.firma_sello)]
                  if contrato.firma_sello else []
              )),
            ("Fecha y hora de la firma", f"{timezone.localtime(firmado_en):%d/%m/%Y %H:%M:%S} h"),
            ("Fecha programada de firma",
             f"{contrato.fecha_programada:%d/%m/%Y}" if contrato.fecha_programada else "Sin fecha en las reglas"),
            ("Vencimiento para liberar el recurso",
             f"{contrato.fecha_liberacion:%d/%m/%Y}" if contrato.fecha_liberacion else "Sin fecha en las reglas"),
            ("Situación", situacion), ("Huella del archivo (SHA-256)", contrato.huella_firma),
            ("Verificación de firmas y sello", f"{len(puntos)} de {len(puntos)} puntos verificados"),
        ] + [(e["nombre"], (recibidos[e["clave"]].get("dato") or "").strip() or "recibido")
             for e in pedidos] + [("Registra", usuario.unidad.nombre)]
        detalle = [{"clave": p["clave"], "texto": p["texto"], "estado": "Verificado"} for p in puntos]
        contrato.acuse_firma = emitir_acuse(
            expediente, "firma_contrato", f"Firma del contrato {contrato.folio}", usuario, renglones,
            destinatario=expediente.solicitante.nombre, detalle=detalle,
            encabezado_detalle=["Punto", "Verificación", "Estado"])
        contrato.save(update_fields=["acuse_firma"])
        plazos.registrar_hito(expediente, "firma_contrato", usuario, firmado_en, referencia=contrato.folio,
                              datos={"firma": contrato.pk, "en_fecha_programada": en_programada})
        expediente.cambiar_estado(
            "contratada", usuario, tipo_evento="contrato_firmado", acuse=contrato.acuse_firma,
            descripcion=f"Contrato {contrato.folio} firmado el {timezone.localtime(firmado_en):%d/%m/%Y %H:%M} h "
                        f"({situacion.lower()})", datos={"firma": contrato.pk})
        for gancho in extensiones.AL_FIRMAR:
            gancho(contrato)
    return contrato


# ----------------------------------------------------------------------------- sin firma en plazo
def senalar_sin_firma(expediente, hoy=None, momento=None):
    """Señala el contrato como sin firma en plazo (lo hace el sistema al vencer el plazo; idempotente)."""
    expediente.refresh_from_db()
    if expediente.estado.clave not in ESTADOS_SIN_FIRMA or Contrato.objects.filter(
            expediente=expediente, senalado_en__isnull=False).exists():
        return None
    liberacion = plazos.vencimiento(expediente, "firma_liberacion")
    if liberacion is None or not liberacion.tiene_fecha:
        return None
    hoy = hoy or timezone.localdate()
    if hoy <= liberacion.vencimiento:
        return None
    motivo = (f"Venció el {liberacion.vencimiento:%d/%m/%Y} el plazo para firmar el contrato "
              f"({liberacion.texto_plazo} desde {liberacion.nombre_evento}) sin que se registrara la firma.")
    ahora = momento or timezone.now()
    with transaction.atomic():
        contrato = Contrato.objects.filter(expediente=expediente).first()
        if contrato is None:
            contrato = Contrato.objects.create(
                expediente=expediente, estado=EstadoContrato.SIN_FIRMA,
                vencio_el=liberacion.vencimiento, motivo_sin_firma=motivo, senalado_en=ahora,
            )
        else:
            contrato.estado = EstadoContrato.SIN_FIRMA
            contrato.vencio_el = liberacion.vencimiento
            contrato.motivo_sin_firma = motivo
            contrato.senalado_en = ahora
            contrato._change_reason = "Señalado sin firma en plazo"
            contrato.save(update_fields=["estado", "vencio_el", "motivo_sin_firma", "senalado_en"])
        expediente.cambiar_estado(
            "sin_firma_en_plazo", None, motivo=motivo, tipo_evento="sin_firma_en_plazo", por_sistema=True,
            descripcion="Contrato sin firma al vencer el plazo: queda señalado para liberar el recurso (la Dirección "
                        "debe confirmar la liberación).", datos={"vencio_el": liberacion.vencimiento.isoformat()})
    return contrato


def revisar_firmas(hoy):
    """``manage.py revisar_plazos``: señala los contratos sin firma cuyo vencimiento para liberar el recurso ya pasó."""
    if plazos.vigencia_pruebas_activa():
        return 0
    senalados = 0
    for exp in Expediente.objects.filter(estado__clave__in=ESTADOS_SIN_FIRMA).exclude(
            contrato__senalado_en__isnull=False).select_related("estado", "ejercicio__programa"):
        if senalar_sin_firma(exp, hoy) is not None:
            senalados += 1
    return senalados


@registra_usuario
def liberar_recurso(usuario, expediente, motivo, momento=None):
    """El área responsable confirma la liberación del recurso de un contrato sin firma en plazo (con un motivo)."""
    exigir_unidad(usuario, TipoUnidad.DIRECCION)
    exigir_programa(usuario, expediente)
    exigir_acceso(usuario, expediente)
    expediente.refresh_from_db()
    senal = Contrato.objects.filter(expediente=expediente, senalado_en__isnull=False).first()
    if expediente.estado.clave != "sin_firma_en_plazo" or senal is None:
        raise ValidationError("Solo se libera el recurso de un contrato señalado como «sin firma en plazo».")
    if not (motivo or "").strip():
        raise ValidationError("Indique el motivo de la liberación del recurso.")
    ahora = momento or timezone.now()
    with transaction.atomic():
        acuse = emitir_acuse(
            expediente, "liberacion_recurso", f"Liberación del recurso de {expediente.folio}", usuario,
            [("Solicitud", expediente.folio), ("Persona beneficiaria", expediente.solicitante.nombre),
             ("Vencimiento que pasó", f"{senal.vencio_el:%d/%m/%Y}" if senal.vencio_el else "—"),
             ("Motivo de la liberación", motivo.strip()),
             ("Fecha y hora", f"{timezone.localtime(ahora):%d/%m/%Y %H:%M:%S} h"), ("Confirma", usuario.unidad.nombre),
             ("Reasignación", "El recurso queda liberado para reasignarse a la lista de espera por acuerdo del Comité "
                              "(HU-2.4 y HU-6.1).")],
            destinatario=expediente.solicitante.nombre)
        senal.estado = EstadoContrato.LIBERADO
        senal.liberado_por, senal.liberado_en, senal.motivo_liberacion, senal.acuse_liberacion = (
            usuario, ahora, motivo.strip(), acuse)
        senal.save(update_fields=["estado", "liberado_por", "liberado_en", "motivo_liberacion", "acuse_liberacion"])
        expediente.cambiar_estado("recurso_liberado", usuario, motivo=motivo.strip(), tipo_evento="recurso_liberado",
                                  acuse=acuse, descripcion="Recurso liberado por falta de firma del contrato en plazo.")
        for gancho in extensiones.AL_LIBERAR_RECURSO:
            gancho(expediente, usuario)
    return senal
