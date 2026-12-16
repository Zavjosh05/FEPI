"""Reglas del módulo M1. Las vistas y las pruebas usan estas funciones; nada de requisitos ni plazos
escritos aquí: todo sale del Ejercicio (cargado de reglas/<CLAVE>.json)."""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
import hashlib
import logging

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from convocatorias.documentos_formato import claves_diferidas_registro
from nucleo import archivos, correo, dias_habiles, notificaciones, plazos, reglas
from nucleo.acuses import emitir_acuse
from nucleo.catalogos import datos_sistema
from nucleo.trazabilidad import registra_usuario
from nucleo.models import (
    Documento, Ejercicio, Estado, Evento, Expediente, MedioNotificacion, Municipio, Notificacion, Persona, Predio,
    Tecnico, TipoDocumento, TipoNotificacion, TipoTecnico, TipoUnidad, puede_ver_expediente,
)

logger = logging.getLogger(__name__)

from . import continuidad, duplicados, formularios_dinamicos, geometria
from .models import (
    EstadoRevision, EstadoVisita, ObservacionValidacion, OrigenObservacion, OrigenPoligono, Poligono,
    ResolucionRespuesta, RespuestaObservacion, ResultadoValidacion, ResultadoVisita, RevisionRequisito, TipoCambio,
    TipoRespuesta, Validacion, VisitaCampo,
)

ESTADOS_EDITABLES_DELEGACION = {"recibida", "visita_programada", "visita_realizada", "faltantes"}
ESTADOS_POLIGONO = {"recibida", "visita_programada", "visita_realizada", "enviada_direccion", "faltantes", "validada"}
UMBRAL_CAMBIO_LUGAR_PCT = Decimal("50")  # traslape (intersección / unión) menor = cambio de lugar


def _clave_plazo(nombre):
    return datos_sistema()["plazos_del_sistema"][nombre]


def _exigir_unidad(usuario, tipo):
    if usuario.tipo_unidad != tipo:
        raise PermissionDenied(f"Esta acción le corresponde a: {TipoUnidad(tipo).label}.")


def _exigir_acceso(usuario, expediente):
    if not puede_ver_expediente(usuario, expediente):
        raise PermissionDenied("El expediente no pertenece a su unidad.")


def fmt_fecha_hora(valor):
    return timezone.localtime(valor).strftime("%d/%m/%Y %H:%M:%S h")


# ----------------------------------------------------------------------------- requisitos aplicables
def requisitos_aplicables(ejercicio, tipo_persona, modalidad=None):
    """Requisitos del programa-ejercicio para el tipo de persona y la modalidad (vacío = todos). Si la persona
    beneficiaria no es quien solicita (PEG: el Guardabosque), se suman los requisitos de su tipo (8.1.1.2 b)."""
    # MFS 10.1.1 l) y PEG 8.1.1.2 b) VIII. Los contratos de posesión del predio sí siguen en recepción.
    diferidos = claves_diferidas_registro(ejercicio.programa.clave)
    qs = ejercicio.requisitos.filter(vigente=True).exclude(clave__in=diferidos)
    filtro = Q(tipos_persona=tipo_persona) | Q(tipos_persona__isnull=True)
    beneficiaria = reglas.persona_beneficiaria_distinta(ejercicio)
    if beneficiaria:
        filtro |= Q(tipos_persona__clave=beneficiaria["tipo_persona"])
    qs = qs.filter(filtro)
    if modalidad is not None:
        qs = qs.filter(Q(modalidades=modalidad) | Q(modalidades__isnull=True))
    else:
        qs = qs.filter(modalidades__isnull=True)
    return qs.distinct().order_by("orden")


def revisiones_de_recepcion(expediente):
    """Conserva las revisiones históricas de contratos sin contarlas como entregas o faltantes iniciales."""
    diferidos = claves_diferidas_registro(expediente.programa.clave)
    return expediente.revisiones.exclude(requisito__clave__in=diferidos)


def delegacion_que_corresponde(municipio):
    return municipio.delegacion


# ----------------------------------------------------------------------------- HU-1.1 registro
@dataclass
class DatosSolicitud:
    ejercicio: object
    municipio: Municipio
    nombre_predio: str
    tipo_persona: object
    solicitante_nombre: str
    solicitante_tipo: str
    modalidad: object = None
    localidad: str = ""
    superficie_solicitada_ha: Decimal = None
    curp: str = ""
    rfc: str = ""
    telefono: str = ""
    correo: str = ""
    representante: str = ""
    con_representante_legal: bool = False
    es_refrendo: bool = False
    predio_existente: object = None
    observaciones: str = ""
    beneficiaria_nombre: str = ""  # PEG: el Guardabosque que designa la Asamblea del núcleo agrario
    beneficiaria_curp: str = ""
    beneficiaria_telefono: str = ""
    datos_solicitud: dict = field(default_factory=dict)
    documentos_registro: dict = field(default_factory=dict)
    exigir_documentos: bool = False
    validar_formato_estricto: bool = False
    datos_firma: dict = field(default_factory=dict)
    poligono_predio_archivo: object = None
    visita_tecnico: object = None
    visita_fecha: object = None
    visita_lugar: str = ""
    clave_envio: str = ""  # identidad del envío del formulario (``duplicados``); vacía en los registros por servicio
    huella_envio: str = ""
    folio_externo: str = ""  # folio anterior que el sistema no tiene (U51): queda por verificar y sin beneficios
    folio_externo_anio: int = None
    reingreso_acuerdo: str = ""  # PEG: acuerdo del CASPEG que permite otra solicitud en el mismo año (A10)
    reingreso_causa: str = ""
    coincidencia_motivo: str = ""  # en qué se distingue de otra solicitud de la misma persona o predio (A10)
    extra: dict = field(default_factory=dict)


def _domicilio_desde_502(datos_solicitud):
    f502 = (datos_solicitud or {}).get("fo_pb_502") or {}
    partes = [
        f"{f502.get('dom_calle', '')} {f502.get('dom_num_ext', '')}".strip(),
        f"Int. {f502['dom_num_int']}" if f502.get("dom_num_int") else "",
        f"Col. {f502['dom_colonia']}" if f502.get("dom_colonia") else "",
        f502.get("dom_localidad", ""),
        f502.get("dom_municipio", ""),
        f502.get("dom_entidad", ""),
        f"C.P. {f502['dom_cp']}" if f502.get("dom_cp") else "",
    ]
    return ", ".join(p for p in partes if p)[:300]


def _representante_desde_comisariado(datos_solicitud):
    com = (datos_solicitud or {}).get("comisariado") or {}
    partes = []
    for cargo, pref in [("Pres.", "presidente"), ("Sec.", "secretario"), ("Tes.", "tesorero")]:
        nom = " ".join(
            x for x in (com.get(f"{pref}_nombre"), com.get(f"{pref}_primer_apellido"), com.get(f"{pref}_segundo_apellido"))
            if x
        ).strip()
        if nom:
            partes.append(f"{cargo} {nom}")
    return "; ".join(partes)[:250]


def _fecha_minima_refrendo_para(ejercicio, fecha_recepcion):
    plazo = ejercicio.plazo(_clave_plazo("vigencia_refrendo"))
    if plazo is None or plazo.cantidad is None:
        return None
    meses = plazo.cantidad * (12 if plazo.unidad == "anios" else 1)
    return dias_habiles.sumar_meses(fecha_recepcion, -meses)


def _sin_plazo_ventanilla(venc):
    """PEG: las reglas no dan plazo para completar la documentación (8.1.1.2 b, fr. XII; R-18). El uso
    ``faltantes_ventanilla`` queda «sin plazo en las reglas» en ``datos/sistema.json``."""
    return venc is not None and not venc.tiene_fecha and venc.sin_plazo_en_reglas


def _limite_faltantes_ventanilla(expediente):
    """Devuelve ``(fecha_limite, vencimiento)`` para completar faltantes en ventanilla (5 días hábiles,
    sin exceder el cierre de la Convocatoria; R-1, decisión del 5-dic-2026). Sin plazo en las reglas (PEG) no hay
    fecha límite: ``(None, vencimiento)``."""
    venc = plazos.vencimiento(expediente, "faltantes_ventanilla")
    if venc is not None and venc.tiene_fecha:
        return venc.vencimiento, venc
    if _sin_plazo_ventanilla(venc):
        return None, venc
    fecha_rec = timezone.localtime(expediente.fecha_recepcion).date()
    limite = dias_habiles.sumar_dias_habiles(fecha_rec, 5)
    cierre = plazo_recepcion(expediente)
    if cierre is not None and limite > cierre:
        limite = cierre
    return limite, venc


def texto_plazo_faltantes_ventanilla(expediente):
    """Para los mensajes del registro: «plazo de 5 días hábiles» o, si las reglas no lo dan (PEG), «sin plazo en las
    reglas»."""
    limite, _ = _limite_faltantes_ventanilla(expediente)
    return "plazo de 5 días hábiles" if limite else plazos.SIN_PLAZO


def _enviar_aviso_faltantes_correo(expediente, aviso, docs_faltantes, limite, correo_destino):
    """Envía por correo electrónico el PDF «Aviso de documentación faltante» (R-1).

    Devuelve ``(enviado: bool, error: str)`` sin interrumpir el registro si falla el envío SMTP.
    """
    lista_txt = "\n".join(
        f"- {r.requisito.clave}: {r.requisito.titulo} — {r.observaciones or 'Pendiente de entrega'}"
        for r in docs_faltantes
    )
    limite_txt = f"{limite:%d/%m/%Y}" if limite else plazos.SIN_PLAZO
    cuerpo = (
        f"Protectora de Bosques del Estado de México (PROBOSQUE)\n"
        f"{expediente.delegacion.nombre}\n\n"
        f"AVISO DE DOCUMENTACIÓN FALTANTE (NO CONSTITUYE ACUSE DE RECEPCIÓN)\n\n"
        f"Folio asignado: {expediente.folio}\n"
        f"Programa: {expediente.ejercicio}\n"
        f"Persona solicitante: {expediente.solicitante.nombre}\n"
        f"Predio: {expediente.predio.nombre} ({expediente.predio.municipio.nombre})\n"
        f"Fecha límite para presentar faltantes: {limite_txt}\n\n"
        f"Requisitos pendientes de entrega:\n{lista_txt}\n\n"
        + ("Una vez entregados todos los documentos obligatorios dentro del plazo, la Delegación emitirá "
           "el acuse de recepción correspondiente. De no completarlos en tiempo, la solicitud se tendrá por desechada.\n"
           if limite else
           "Una vez entregados todos los documentos obligatorios, la Delegación emitirá el acuse de recepción "
           "correspondiente.\n")
    )
    return correo.enviar(f"PROBOSQUE · Aviso de documentación faltante · {expediente.folio}", cuerpo, correo_destino,
                         [(f"{aviso.folio}.pdf", aviso.archivo)] if aviso.archivo else ())


def _emitir_acuse_recepcion(expediente, usuario, *, datos_firma=None, con_detalle=False, por_complemento=False, visita_cita=None):
    """Emite el Acuse de recepción de la solicitud (al registrar completa o al completar faltantes en plazo).

    Se separa del documento de Solicitud del programa: el acuse certifica de forma clara la recepción y el
    cumplimiento documental en ventanilla (más la cita de visita si aplica), mientras que todos los datos
    capturados y el checklist detallado de documentos se consultan en el PDF de la solicitud."""
    cfg = formularios_dinamicos.config_programa(expediente.ejercicio)
    conf_beneficiaria = reglas.persona_beneficiaria_distinta(expediente.ejercicio)
    beneficiaria = expediente.persona_beneficiaria
    revisiones = revisiones_de_recepcion(expediente)
    docs_entregados = revisiones.filter(estado=EstadoRevision.ENTREGADO).count()
    total_aplicables = revisiones.exclude(estado=EstadoRevision.NO_APLICA).count()
    archivos_subidos = expediente.documentos.filter(
        tipo__in=[TipoDocumento.REQUISITO, TipoDocumento.POLIGONO]
    ).exclude(requisito__clave__in=claves_diferidas_registro(expediente.programa.clave)).count()
    visita_para_cita = visita_cita or visita_actual(expediente)
    venc = plazos.vencimiento(expediente, "faltantes_ventanilla")
    en_plazo = "" if _sin_plazo_ventanilla(venc) else " dentro del plazo de 5 días hábiles"
    if por_complemento:
        texto_cumplimiento = (
            f"Cumplió con todos los documentos obligatorios{en_plazo} "
            f"({docs_entregados} de {total_aplicables} requisitos aplicables acreditados; "
            f"{archivos_subidos} archivo(s) digitalizado(s))."
        )
    else:
        texto_cumplimiento = (
            f"Cumplió con todos los documentos obligatorios en ventanilla "
            f"({docs_entregados} de {total_aplicables} requisitos aplicables acreditados; "
            f"{archivos_subidos} archivo(s) digitalizado(s))."
        )
    renglones = [
        ("Delegación que recibe", expediente.delegacion.nombre),
        ("Fecha y hora de recepción", fmt_fecha_hora(expediente.fecha_recepcion)),
        ("Tipo de persona", expediente.tipo_persona.nombre),
        *([(conf_beneficiaria["etiqueta"],
            beneficiaria.nombre + (f" (CURP {beneficiaria.curp})" if beneficiaria.curp else ""))]
          if conf_beneficiaria and beneficiaria else []),
        ("Modalidad", expediente.modalidad.nombre if expediente.modalidad else "—"),
        # La persona se lleva en el acuse el estado de su folio anterior (U51): por verificar, sin beneficios del refrendo.
        *([("Refrendo", continuidad.texto_antecedente(expediente))]
          if expediente.es_refrendo or (expediente.datos_solicitud or {}).get("antecedente") else []),
        ("Cumplimiento documental", texto_cumplimiento),
        ("Documento de solicitud",
         f"{cfg.get('formato', 'Solicitud Única')} (documento separado con todos los datos capturados y el checklist de documentos del expediente {expediente.folio})."),
    ]
    if expediente.programa.usa_poligono:
        if visita_para_cita is not None:
            renglones.append((
                "Cita de visita técnica",
                f"{visita_para_cita.fecha_programada:%d/%m/%Y} · Lugar: {visita_para_cita.lugar_reunion} · "
                f"Técnico: {visita_para_cita.tecnico.nombre}",
            ))
        else:
            renglones.append((
                "Cita de visita técnica",
                "Fecha por confirmar (en cola de asignación de la Delegación)",
            ))
    limite = venc.vencimiento if venc and venc.tiene_fecha else None
    if por_complemento:
        nota = ("Se hace constar que la persona solicitante cumplió con la entrega de la documentación obligatoria "
                f"en ventanilla{en_plazo}. El detalle completo de los datos capturados y el "
                "checklist de documentos constan por separado en el documento de solicitud del programa. "
                "La recepción de la solicitud y su documentación anexa no implica compromiso para el otorgamiento "
                "del apoyo, sujeta a validación y dictamen técnico y jurídico.")
    else:
        nota = ("Se hace constar que la persona solicitante cumplió con la entrega completa de la documentación "
                "obligatoria verificada en ventanilla al momento del registro. El detalle completo de los datos "
                "capturados y el checklist de documentos constan por separado en el documento de solicitud del programa. "
                "La recepción de la solicitud y su documentación anexa no implica compromiso para el otorgamiento "
                "del apoyo, sujeta a validación y dictamen técnico y jurídico.")
    if limite:
        nota += (f" Plazo normativo para documentación complementaria: {venc.texto_plazo} a partir de la "
                 f"recepción (hasta el {limite:%d/%m/%Y}), sin exceder la fecha límite de la Convocatoria "
                 f"({venc.fundamento}).")
        if venc.evento_despues_del_tope:
            nota += (f" Aviso: la solicitud se recibió después de la fecha límite de recepción de la "
                     f"Convocatoria ({venc.tope:%d/%m/%Y}).")
    return emitir_acuse(
        expediente, "recepcion", "Acuse de recepción de la solicitud", usuario, renglones,
        destinatario=expediente.solicitante.nombre,
        detalle=None,
        nota=nota, datos_firma=datos_firma,
    )


@dataclass
class CapturaRevisada:
    """Lo que encontró ``revisar_captura``: errores con el campo en ``code`` y los documentos ya clasificados."""

    ahora: object
    hoy: date
    errores: list = field(default_factory=list)
    documentos: dict = field(default_factory=dict)
    poligono: object = None
    clave_poligono: str = ""
    terreno: tuple = None


def _revisar_terreno(datos):
    """Valida el polígono de la sección «Documentos» y devuelve ``(archivo, geometría, origen, superficie)``, o None."""
    # Paso 13 (DEC-4): validación del polígono subido en la sección «Documentos» (opcional en CC/PS/RHF/PSA,
    # obligatorio en MFS-ETF vía casilla 8). Valida formato, geometría, superficie mínima, municipio y Delegación.
    if datos.poligono_predio_archivo is None:
        return None
    if not datos.ejercicio.programa.usa_poligono:
        raise ValidationError("Este programa no utiliza polígono del predio.")
    from nucleo import archivos as nucleo_archivos

    arch_pol = datos.poligono_predio_archivo
    nucleo_archivos.exigir_formato(arch_pol, [".geojson", ".json", ".kml", ".zip"], "Polígono del predio")
    geom_doc, origen_doc = geometria.leer_archivo(arch_pol)
    geometria.revisar_validez(geom_doc)
    geometria.validar_ubicacion_delegacion(geom_doc, datos.municipio)
    sup_doc = geometria.superficie_ha(geom_doc)
    rango_doc = reglas.rango_superficie(
        datos.ejercicio, datos.modalidad,
        condiciones=reglas.condiciones_desde_datos(datos.ejercicio, datos.datos_solicitud or {}),
    )
    min_ha = rango_doc.get("minima_ha")
    excl = bool(rango_doc.get("minima_exclusiva"))
    if min_ha is not None and (sup_doc <= min_ha if excl else sup_doc < min_ha):
        num_txt = f" (ROP {rango_doc['numeral']})" if rango_doc.get("numeral") else ""
        op_txt = "mayor a" if excl else "de al menos"
        raise ValidationError(
            f"Polígono del predio: su superficie ({sup_doc} ha) es menor al mínimo permitido "
            f"({op_txt} {min_ha} ha{num_txt})."
        )
    arch_pol.seek(0)
    return arch_pol, geom_doc, origen_doc, sup_doc


def revisar_captura(datos):
    """Revisa juntos los datos de los formatos, los documentos y el terreno, sin guardar nada (U24, RU-05).

    La ventanilla también la usa cuando faltan datos básicos, para que un solo envío señale todo lo que se puede revisar."""
    ahora = timezone.now()
    hoy = timezone.localtime(ahora).date()
    errores = []
    # Determinar si PSA-REQ-17 (certificado FSC) viene entregado en esta solicitud (A-04)
    cert_fsc_entregado = True
    if datos.ejercicio.programa.clave == "PSA" and (datos.exigir_documentos or datos.documentos_registro):
        ent_17 = (datos.documentos_registro or {}).get("PSA-REQ-17") or {}
        cert_fsc_entregado = bool(
            ent_17.get("archivo") is not None
            or ent_17.get("en_archivo_probosque")
            or ent_17.get("estado") == EstadoRevision.ENTREGADO
        )

    # Validación de campos dinámicos y consistencia de formatos (FO-PB-501-A, FO-PB-501-B, FO-PB-502, PEG)
    if datos.datos_solicitud or datos.validar_formato_estricto:
        errores_formato = formularios_dinamicos.validar_datos_solicitud(
            datos.ejercicio, datos.tipo_persona, datos.modalidad, datos.superficie_solicitada_ha,
            datos.datos_solicitud or {},
            es_refrendo=datos.es_refrendo,
            con_representante_legal=datos.con_representante_legal,
            curp=datos.curp, rfc=datos.rfc, beneficiaria_curp=datos.beneficiaria_curp,
            solicitante_nombre=datos.solicitante_nombre, localidad=datos.localidad, telefono=datos.telefono,
            correo=datos.correo, fecha_referencia=hoy, estricto=datos.validar_formato_estricto,
            certificado_fsc_entregado=cert_fsc_entregado,
        )
        errores += [ValidationError(str(e), code=e.campo or None) for e in errores_formato]
    reqs = list(requisitos_aplicables(datos.ejercicio, datos.tipo_persona, datos.modalidad))
    procesados_docs = {}
    poligono_en_registro = None
    clave_poligono_registro = ""
    if datos.exigir_documentos or datos.documentos_registro:
        from convocatorias.documentos_formato import clasificar_requisitos_registro

        clas_docs = clasificar_requisitos_registro(
            datos.ejercicio.programa.clave,
            tipo_persona=datos.tipo_persona,
            con_representante_legal=datos.con_representante_legal,
            modalidad=datos.modalidad,
            es_refrendo=datos.es_refrendo or bool(datos.folio_externo),
        )
        errores_docs = []
        minima_refrendo = _fecha_minima_refrendo_para(datos.ejercicio, hoy) if datos.es_refrendo else None
        for req in reqs:
            entrada = (datos.documentos_registro or {}).get(req.clave) or {}
            estado_req = (entrada.get("estado") or "").strip()
            archivo = entrada.get("archivo")
            en_archivo = bool(entrada.get("en_archivo_probosque"))
            fecha_doc = entrada.get("fecha_documento")
            obs_req = (entrada.get("observaciones") or "").strip()

            # Casillas desactivadas para el perfil (Paso 12): no se piden ni se guardan aunque llegue un archivo.
            if req.clave in clas_docs["desactivados"]:
                procesados_docs[req.clave] = {
                    "estado": EstadoRevision.NO_APLICA, "archivo": None, "en_archivo_probosque": False,
                    "fecha_documento": None, "observaciones": "",
                }
                continue

            # Documentos que genera el sistema o condiciones sin archivo (Paso 12): se dan por cumplidos
            # automáticamente salvo que se marquen explícitamente como faltantes.
            es_auto_sistema = (
                req.clave in clas_docs["generados_sistema"]
                or req.clave in clas_docs["sin_archivo"]
                or not req.requiere_documento
            )
            if es_auto_sistema:
                if estado_req == EstadoRevision.FALTANTE:
                    procesados_docs[req.clave] = {
                        "estado": EstadoRevision.FALTANTE, "archivo": None, "en_archivo_probosque": False,
                        "fecha_documento": None,
                        "observaciones": obs_req or "Pendiente de complementar en ventanilla.",
                    }
                else:
                    procesados_docs[req.clave] = {
                        "estado": EstadoRevision.ENTREGADO, "archivo": archivo, "en_archivo_probosque": False,
                        "fecha_documento": None, "observaciones": "",
                    }
                continue

            obligatorio = formularios_dinamicos.es_requisito_obligatorio_en_registro(
                datos.ejercicio, req, con_representante_legal=datos.con_representante_legal,
                es_refrendo=datos.es_refrendo,
            )
            if req.clave in clas_docs["opcionales"]:
                obligatorio = False
            if estado_req == EstadoRevision.FALTANTE:
                procesados_docs[req.clave] = {
                    "estado": EstadoRevision.FALTANTE, "archivo": None, "en_archivo_probosque": False,
                    "fecha_documento": None,
                    "observaciones": obs_req or "Pendiente de complementar en ventanilla.",
                }
                continue
            if not estado_req:
                if archivo is not None or en_archivo:
                    estado_req = EstadoRevision.ENTREGADO
                elif not obligatorio:
                    estado_req = EstadoRevision.NO_APLICA
                else:
                    errores_docs.append(
                        f"{req.clave}: falta adjuntar el documento obligatorio ({req.titulo}) o marcarlo como «Faltante»."
                    )
                    continue
            if estado_req == EstadoRevision.NO_APLICA:
                if obligatorio:
                    errores_docs.append(f"{req.clave}: es obligatorio para este programa y no puede marcarse «No aplica».")
                    continue
                procesados_docs[req.clave] = {
                    "estado": EstadoRevision.NO_APLICA, "archivo": None, "en_archivo_probosque": False,
                    "fecha_documento": None, "observaciones": "",
                }
                continue
            if estado_req != EstadoRevision.ENTREGADO:
                errores_docs.append(f"{req.clave}: estado no válido al registrar ({estado_req}).")
                continue
            if req.requiere_documento:
                permite_siempre = formularios_dinamicos.permite_archivo_probosque_siempre(datos.ejercicio, req)
                if en_archivo:
                    if not (permite_siempre or (datos.es_refrendo and req.aplica_en_refrendo is False)):
                        errores_docs.append(f"{req.clave}: solo en refrendo vale documentación en archivo de PROBOSQUE.")
                        continue
                    if permite_siempre:
                        if not fecha_doc:
                            errores_docs.append(f"{req.clave}: indique la fecha de la documentación que obra en PROBOSQUE.")
                            continue
                        if fecha_doc > hoy and not plazos.modo_atemporal_activo():
                            errores_docs.append(f"{req.clave}: la fecha de la documentación que obra en PROBOSQUE no puede ser futura.")
                            continue
                    elif not fecha_doc or (not plazos.modo_atemporal_activo() and (
                            fecha_doc > hoy or (minima_refrendo and fecha_doc < minima_refrendo))):
                        errores_docs.append(f"{req.clave}: la documentación en archivo de PROBOSQUE no está vigente o falta su fecha.")
                        continue
                elif archivo is None:
                    errores_docs.append(
                        f"{req.clave}: falta adjuntar el archivo digitalizado ({req.titulo}); adjúntelo o márquelo como «Faltante»."
                    )
                    continue
                else:
                    if datos.validar_formato_estricto and formularios_dinamicos.requisito_tiene_vigencia(datos.ejercicio, req):
                        if not fecha_doc:
                            errores_docs.append(
                                f"{req.clave}: indique la fecha de expedición del documento para verificar su vigencia."
                            )
                            continue
                    try:
                        formularios_dinamicos.validar_archivo_requisito(
                            datos.ejercicio, req, archivo, municipio=datos.municipio,
                            fecha_documento=fecha_doc, fecha_referencia=hoy,
                        )
                    except ValidationError as err:
                        errores_docs.extend(err.messages)
                        continue
                    _, _, extra_req = formularios_dinamicos.extensiones_para_requisito(datos.ejercicio, req)
                    if extra_req.get("validar_poligono") and datos.ejercicio.programa.usa_poligono:
                        poligono_en_registro = archivo
                        clave_poligono_registro = req.clave
            procesados_docs[req.clave] = {
                "estado": EstadoRevision.ENTREGADO, "archivo": archivo, "en_archivo_probosque": en_archivo,
                "fecha_documento": fecha_doc, "observaciones": "",
            }
        errores += [ValidationError(e) for e in errores_docs]
    terreno = None
    try:
        terreno = _revisar_terreno(datos)
    except ValidationError as e:
        errores += [ValidationError(m, code="poligono_predio_archivo") for m in e.messages]
    return CapturaRevisada(ahora, hoy, errores, procesados_docs, poligono_en_registro, clave_poligono_registro, terreno)


@registra_usuario
def registrar_solicitud(usuario, datos: DatosSolicitud):
    """Registra la solicitud a nombre del predio en la Delegación del usuario.

    Con documentación completa emite el acuse de recepción. Si se marca algún requisito como «Faltante» (R-1),
    registra el folio sin acuse de recepción, genera el «Aviso de documentación faltante» con plazo de 5 días
    hábiles y lo envía por correo electrónico; el acuse de recepción se emite al completar los requisitos en plazo.

    Con ``clave_envio``, repetir el envío devuelve el expediente original (``_envio_repetido``) sin crear nada.
    """
    _exigir_unidad(usuario, TipoUnidad.DELEGACION)
    delegacion = usuario.unidad
    if not datos.ejercicio.tiene_reglas:
        raise ValidationError(f"{datos.ejercicio} aún no tiene reglas cargadas; no se pueden recibir solicitudes.")
    hoy = timezone.localdate()
    if datos.ejercicio.en_vigor(hoy) is False:
        cuando = "aún no empieza" if hoy < datos.ejercicio.fecha_inicio else "ya terminó"
        raise ValidationError(
            f"{datos.ejercicio.programa.nombre} {datos.ejercicio.anio} {cuando}: el programa va "
            f"{datos.ejercicio.periodo_texto} y hoy es {hoy:%d/%m/%Y}. No se reciben solicitudes fuera de ese periodo.")
    from convocatorias.servicios import motivo_sin_recepcion

    cerrada = motivo_sin_recepcion(datos.ejercicio, hoy)
    if cerrada:  # W-63: solo detiene solicitudes nuevas
        raise ValidationError(f"{datos.ejercicio.programa.nombre} {datos.ejercicio.anio} no recibe solicitudes nuevas: {cerrada}.")
    corresponde = delegacion_que_corresponde(datos.municipio)
    if corresponde != delegacion:
        destino = corresponde.nombre if corresponde else "ninguna Delegación (municipio sin asignar)"
        detalle_oficina = ""
        if corresponde:
            tel = corresponde.telefono or "S/N"
            dom = corresponde.domicilio or corresponde.sede or ""
            detalle_oficina = f" Dirección: {dom} Teléfono: {tel}." if dom else f" Teléfono: {tel}."
        raise ValidationError(
            f"El predio está en {datos.municipio.nombre}, municipio que atiende {destino}.{detalle_oficina} "
            f"La solicitud debe presentarse en esa Delegación, no en {delegacion.nombre} "
            "(ROP, numeral 8.1.3 Modalidades de registro)."
        )
    if datos.modalidad is not None and datos.modalidad.ejercicio_id != datos.ejercicio.pk:
        raise ValidationError("La modalidad no pertenece al programa elegido.")
    if datos.modalidad is not None and not datos.ejercicio.modalidades.filter(
            pk=datos.modalidad.pk, vigente=True, seleccionable=True).exists():
        raise ValidationError(f"«{datos.modalidad.nombre}» no se elige al registrar la solicitud "
                              "(es un régimen de pago, el refrendo u otro caso que el sistema maneja aparte).")
    if not reglas.tipos_persona_seleccionables(datos.ejercicio).filter(pk=datos.tipo_persona.pk).exists():
        raise ValidationError(f"«{datos.tipo_persona.nombre}» no presenta la solicitud en este programa.")
    cfg_prog = formularios_dinamicos.config_programa(datos.ejercicio)
    if datos.es_refrendo and not cfg_prog.get("permite_refrendo", True):
        raise ValidationError(f"El programa {datos.ejercicio.programa.nombre} no admite solicitudes de refrendo.")
    if datos.con_representante_legal and not cfg_prog.get("permite_representante_legal", True):
        raise ValidationError(
            f"El programa {datos.ejercicio.programa.nombre} no admite registro mediante representante legal."
        )
    conf_beneficiaria = reglas.persona_beneficiaria_distinta(datos.ejercicio)
    if conf_beneficiaria and conf_beneficiaria.get("obligatoria") and not datos.beneficiaria_nombre.strip():
        raise ValidationError(f"Falta la persona beneficiaria: {conf_beneficiaria['etiqueta']}.")

    # Se revisan juntos los datos, los documentos y el terreno, para señalar de una vez todo lo que falta (U24).
    revisado = revisar_captura(datos)
    errores_captura = revisado.errores
    ahora, hoy = revisado.ahora, revisado.hoy
    # Refrendo capturado en ventanilla: el folio es de un año anterior, de la misma persona y predio, y procede (U50)
    antecedente = None
    if datos.es_refrendo and datos.validar_formato_estricto:
        try:
            ant = continuidad.exigir_antecedente(usuario, datos)
        except ValidationError as e:
            errores_captura.extend(e.error_list)
        else:
            datos.predio_existente = ant["expediente"].predio
            antecedente = {"origen": "sistema", "folio": ant["folio"], "anio": ant["anio"]}
    elif datos.folio_externo:
        if datos.es_refrendo or not cfg_prog.get("permite_refrendo", True):
            raise ValidationError(f"El programa {datos.ejercicio.programa.nombre} no admite un folio anterior por verificar.")
        try:
            antecedente = continuidad.antecedente_externo(usuario, datos)
        except ValidationError as e:
            errores_captura.extend(e.error_list)
    if antecedente:
        datos.datos_solicitud = {**(datos.datos_solicitud or {}), "antecedente": antecedente}
    # Bloqueo de mismo concepto ya apoyado en MFS (ROP 8.1.1.3 c, Paso 07)
    if datos.ejercicio.programa.clave == "MFS" and datos.modalidad is not None:
        from . import antecedentes as srv_ant

        ants_mfs = srv_ant.buscar_antecedentes(
            datos.ejercicio.programa,
            predio=datos.predio_existente,
            curp=datos.curp,
            nombre_predio=datos.nombre_predio,
            municipio=datos.municipio,
            anio_actual=datos.ejercicio.anio,
        )
        if ants_mfs:
            ev_mfs = srv_ant.evaluar_seguimiento(
                datos.ejercicio, ants_mfs, modalidad=datos.modalidad,
                curp=datos.curp, nombre_solicitante=datos.solicitante_nombre,
            )
            if ev_mfs.get("bloquea_solicitud"):
                errores_captura.append(ValidationError(ev_mfs["motivo"], code="modalidad"))

    # Revisión documental integrada en ventanilla (R-1, decisión del 5-dic-2026):
    # - Si todos los requisitos obligatorios están completos: se registra con folio y se emite el acuse de recepción.
    # - Si alguno se marca «Faltante»: se registra la solicitud con folio y estado «Solicitud recibida» sin emitir
    #   acuse de recepción; se emite «Aviso de documentación faltante» con plazo de 5 días hábiles (topado al cierre
    #   de la Convocatoria) y se envía por correo electrónico; el acuse de recepción se emite al completar en plazo.
    reqs = list(requisitos_aplicables(datos.ejercicio, datos.tipo_persona, datos.modalidad))
    if datos.exigir_documentos and not any(r.requiere_documento for r in reqs):
        # U08: sin requisitos no hay nada que cotejar; no se emite un acuse que los dé por completos.
        raise ValidationError(
            f"{datos.ejercicio} no tiene documentos configurados para «{datos.tipo_persona.nombre}». No se registró la "
            "solicitud: pida a la persona administradora que revise las reglas del programa.", code="tipo_persona")
    if errores_captura:
        raise ValidationError(errores_captura)
    procesados_docs = revisado.documentos
    poligono_en_registro, clave_poligono_registro = revisado.poligono, revisado.clave_poligono
    poligono_doc_validado = revisado.terreno

    with transaction.atomic():
        # U49: dos envíos simultáneos se atienden uno tras otro; el segundo ya encuentra lo que dejó el primero.
        duplicados.bloquear_ejercicio(datos.ejercicio)
        repetido = duplicados.expediente_del_envio(usuario, datos.clave_envio, datos.huella_envio)
        if repetido is not None:
            repetido._envio_repetido = True
            return repetido
        reingreso = duplicados.exigir_persona_sin_otra_alta(
            usuario, datos.ejercicio, datos.beneficiaria_curp, acuerdo=datos.reingreso_acuerdo, causa=datos.reingreso_causa)
        # Con el reingreso ya autorizado no se vuelve a preguntar por el mismo núcleo.
        distinta = duplicados.revisar_coincidencias(usuario, datos) if datos.validar_formato_estricto and not reingreso else None
        datos_envio = (
            {"envio": {"clave": datos.clave_envio, "huella": datos.huella_envio}} if datos.clave_envio else {}
        )
        otras = {k: v for k, v in (("reingreso", reingreso), ("segunda_solicitud", distinta)) if v}
        if otras:
            datos_envio.update(otras)
            datos.datos_solicitud = {**(datos.datos_solicitud or {}), **otras}
        if antecedente:
            datos_envio["antecedente"] = antecedente
        if datos.predio_existente:
            predio = datos.predio_existente
            if predio.municipio_id != datos.municipio.pk:
                raise ValidationError("El predio ya registrado está en otro municipio.")
            solicitante = predio.titular
            # M-18: cotejar CURP del titular y actualizar datos de contacto con historial si coincide
            curp_nueva = (datos.curp or "").strip().upper()
            curp_titular = (solicitante.curp or "").strip().upper()
            if curp_nueva and curp_titular and curp_nueva != curp_titular:
                raise ValidationError(
                    f"La CURP capturada ({curp_nueva}) no coincide con la del titular registrado del predio "
                    f"«{predio.nombre}» ({curp_titular}). Para cambiar la titularidad debe acreditarla legalmente."
                )
            cambios = []
            if curp_nueva and not curp_titular:
                solicitante.curp = curp_nueva
                cambios.append("curp")
            if datos.rfc.strip() and not solicitante.rfc:
                solicitante.rfc = datos.rfc.strip().upper()
                cambios.append("rfc")
            if datos.telefono.strip() and datos.telefono.strip() != solicitante.telefono:
                solicitante.telefono = datos.telefono.strip()
                cambios.append("telefono")
            if datos.correo.strip() and datos.correo.strip() != solicitante.correo:
                solicitante.correo = datos.correo.strip()
                cambios.append("correo")
            dom_nuevo = _domicilio_desde_502(datos.datos_solicitud)
            if dom_nuevo and dom_nuevo != solicitante.domicilio:
                solicitante.domicilio = dom_nuevo
                cambios.append("domicilio")
            if cambios:
                solicitante._change_reason = f"Actualización de datos al registrar nueva solicitud ({predio.nombre})"
                solicitante.save(update_fields=cambios)
        else:
            domicilio = _domicilio_desde_502(datos.datos_solicitud)
            representante = datos.representante or _representante_desde_comisariado(datos.datos_solicitud)
            solicitante = Persona.objects.create(
                tipo=datos.solicitante_tipo, nombre=datos.solicitante_nombre, curp=datos.curp.strip().upper(),
                rfc=datos.rfc.strip().upper(), telefono=datos.telefono, correo=datos.correo,
                representante=representante, domicilio=domicilio,
            )
            predio = Predio.objects.create(
                nombre=datos.nombre_predio, municipio=datos.municipio, localidad=datos.localidad,
                titular=solicitante, superficie_declarada_ha=datos.superficie_solicitada_ha,
            )
        beneficiaria = None
        if conf_beneficiaria and datos.beneficiaria_nombre.strip():
            beneficiaria = Persona.objects.create(
                tipo=conf_beneficiaria.get("tipo_general", "fisica"), nombre=datos.beneficiaria_nombre.strip(),
                curp=duplicados.normalizar_curp(datos.beneficiaria_curp), telefono=datos.beneficiaria_telefono,
                domicilio=_domicilio_desde_502(datos.datos_solicitud),
            )
        expediente = Expediente.objects.create(
            ejercicio=datos.ejercicio, predio=predio, solicitante=solicitante, tipo_persona=datos.tipo_persona,
            persona_beneficiaria=beneficiaria,
            modalidad=datos.modalidad, es_refrendo=datos.es_refrendo,
            con_representante_legal=datos.con_representante_legal,
            superficie_solicitada_ha=datos.superficie_solicitada_ha, delegacion=delegacion,
            estado=Estado.objects.get(clave="recibida"), fecha_recepcion=ahora, registrado_por=usuario,
            observaciones=datos.observaciones, datos_solicitud=datos.datos_solicitud or {},
        )
        # U09 (RU-02): los documentos que genera el sistema con los datos del registro (Solicitud Única, FO-PB-502,
        # declaratoria) quedan entregados también cuando el registro no trae la sección de documentos (servicios,
        # demostración); un faltante explícito llega por ``procesados_docs`` y se respeta.
        from convocatorias.documentos_formato import claves_generadas_sistema

        generados_sistema = claves_generadas_sistema(datos.ejercicio.programa.clave)
        for req in reqs:
            rev = RevisionRequisito.objects.create(expediente=expediente, requisito=req)
            if req.clave not in procesados_docs and req.clave in generados_sistema:
                rev.estado = EstadoRevision.ENTREGADO
                rev.revisado_por = usuario
                rev.revisado_en = ahora
                rev.save()
            if req.clave in procesados_docs:
                info_doc = procesados_docs[req.clave]
                if info_doc["archivo"] is not None:
                    from nucleo.expediente_digital import etiqueta_requisito

                    etiqueta = etiqueta_requisito(expediente.programa.clave, req)
                    doc = Documento.objects.create(
                        expediente=expediente, tipo=TipoDocumento.REQUISITO, requisito=req,
                        nombre=f"{etiqueta}-{expediente.folio}", archivo=info_doc["archivo"],
                        registrado_por=usuario, unidad=usuario.unidad,
                    )
                    rev.documento = doc
                rev.estado = info_doc["estado"]
                rev.en_archivo_probosque = info_doc["en_archivo_probosque"]
                rev.fecha_documento = info_doc["fecha_documento"]
                rev.observaciones = info_doc["observaciones"]
                rev.revisado_por = usuario
                rev.revisado_en = ahora
                rev.save()
        if poligono_en_registro is not None:
            # U10 (RU-26, D-72, D-145): el archivo del predio que entrega la persona (MFS-REQ-17 en MFS-ETF) es la base
            # declarada de la primera visita; el levantamiento oficial lo fija la constancia del técnico. No se
            # registra como polígono vigente. Si el requisito no figura en ``requisitos_terreno`` se carga además como
            # terreno declarado para que la visita lo encuentre.
            claves_terreno = formularios_dinamicos.config_visita_campo(datos.ejercicio).get("requisitos_terreno") or []
            if clave_poligono_registro not in claves_terreno:
                poligono_en_registro.seek(0)
                subir_terreno_declarado(
                    usuario, expediente, poligono_en_registro,
                    descripcion=f"Archivo del requisito {clave_poligono_registro} entregado en el registro.",
                )
        if poligono_doc_validado is not None:
            arch_pol, _geom_doc, _origen_doc, _sup_doc = poligono_doc_validado
            arch_pol.seek(0)
            subir_terreno_declarado(
                usuario, expediente, arch_pol,
                descripcion="Polígono del predio adjuntado en la sección Documentos del registro.",
            )
        limite, venc = _limite_faltantes_ventanilla(expediente)
        docs_entregados = expediente.revisiones.filter(estado=EstadoRevision.ENTREGADO).count()
        docs_faltantes = list(expediente.revisiones.filter(estado=EstadoRevision.FALTANTE).select_related("requisito"))
        com_rep = _representante_desde_comisariado(datos.datos_solicitud)
        if docs_faltantes:
            # R-1 (decisión 5-dic-2026): con faltantes en ventanilla NO se emite acuse de recepción;
            # se expide «Aviso de documentación faltante» con plazo de 5 días hábiles y se envía por correo.
            renglones_aviso = [
                ("Solicitud (folio asignado)", expediente.folio),
                ("Delegación que recibe", delegacion.nombre),
                ("Fecha y hora de registro", fmt_fecha_hora(expediente.fecha_recepcion)),
                ("Persona solicitante", solicitante.nombre),
                ("Tipo de persona", datos.tipo_persona.nombre),
                ("Requisitos entregados / faltantes",
                 f"{docs_entregados} entregados, {len(docs_faltantes)} faltantes / {expediente.revisiones.count()} aplicables"),
                ("Requisitos faltantes", ", ".join(r.requisito.clave for r in docs_faltantes)),
                ("Plazo para complementar",
                 f"5 días hábiles — hasta el {limite:%d/%m/%Y}" if limite else venc.texto),
            ]
            if com_rep:
                renglones_aviso.append(("Comisariado (Pres./Sec./Tes.)", com_rep))
            detalle_faltantes = [
                {
                    "clave": r.requisito.clave,
                    "texto": r.requisito.titulo,
                    "estado": r.observaciones or "Documento obligatorio faltante en ventanilla.",
                }
                for r in docs_faltantes
            ]
            nota_aviso = (
                f"Este documento es un AVISO DE DOCUMENTACIÓN FALTANTE y NO constituye acuse de recepción. "
                f"La persona solicitante cuenta con 5 días hábiles para presentar los requisitos faltantes "
                f"(fecha límite: {limite:%d/%m/%Y}, sin exceder el cierre de la Convocatoria). "
                "Una vez entregada la documentación completa dentro del plazo, la Delegación emitirá el acuse de "
                "recepción correspondiente; de lo contrario, la solicitud se tendrá por desechada."
            ) if limite else (
                "Este documento es un AVISO DE DOCUMENTACIÓN FALTANTE y NO constituye acuse de recepción. "
                f"Las reglas del programa no fijan plazo para presentar los requisitos faltantes ({venc.texto}). "
                "Una vez entregada la documentación completa, la Delegación emitirá el acuse de recepción correspondiente."
            )
            if venc and venc.evento_despues_del_tope and venc.tope:
                nota_aviso += f" Aviso: la solicitud se registró después del cierre de la Convocatoria ({venc.tope:%d/%m/%Y})."
            aviso = emitir_acuse(
                expediente, "aviso_faltantes_ventanilla", "Aviso de documentación faltante", usuario, renglones_aviso,
                destinatario=solicitante.nombre, detalle=detalle_faltantes,
                encabezado_detalle=["Clave", "Requisito faltante", "Motivo / observación"],
                nota=nota_aviso, datos_firma=datos.datos_firma or None,
            )
            correo_destino = (
                ((datos.datos_solicitud or {}).get("fo_pb_502") or {}).get("correo", "").strip()
                or (datos.correo or "").strip()
                or (solicitante.correo or "").strip()
            )
            expediente._aviso_faltantes = aviso
            expediente._correo_aviso_enviado = False
            expediente._correo_aviso_destino = correo_destino
            expediente._correo_aviso_error = ""

            def _despachar_aviso_faltantes(
                _exp=expediente, _aviso=aviso, _docs=tuple(docs_faltantes),
                _limite=limite, _destino=correo_destino, _sol=solicitante,
                _usr=usuario, _del=delegacion, _ahora=ahora,
            ):
                # X-01 / Y-02 / Paso 29 (DEC-3): envío SMTP y notificación gobernados por datos/notificaciones.json.
                if not notificaciones.debe_notificar("faltantes_ventanilla")[0]:
                    return
                enviado, err = _enviar_aviso_faltantes_correo(_exp, _aviso, _docs, _limite, _destino)
                _exp._correo_aviso_enviado = enviado
                _exp._correo_aviso_error = err
                momento_envio = timezone.now()
                try:
                    Notificacion.objects.create(
                        expediente=_exp,
                        tipo=TipoNotificacion.FALTANTES,
                        asunto=f"Aviso de documentación faltante ({_exp.folio})",
                        destinatario=_sol,
                        enviada_por=_usr,
                        unidad_origen=_del,
                        delegacion=_del,
                        enviada_en=_ahora,
                        acuse_envio=_aviso,
                        notificada_en=momento_envio if enviado else None,
                        notificada_por=_usr if enviado else None,
                        medio=MedioNotificacion.CORREO if enviado else MedioNotificacion.PERSONAL,
                        acuse_notificacion=_aviso if enviado else None,
                        observaciones=(
                            f"Aviso enviado por correo electrónico a {_destino}."
                            if enviado
                            else f"No se pudo enviar por correo ({err}); entregar aviso impreso en ventanilla."
                        ),
                        datos={
                            "origen": "ventanilla",
                            "correo": _destino,
                            "correo_enviado": enviado,
                            "error_correo": err,
                            "fecha_limite": _limite.isoformat() if _limite else "",
                            "faltantes": [r.requisito.clave for r in _docs],
                        },
                    )
                except Exception:
                    logger.exception(
                        "No se pudo registrar la Notificacion del aviso de faltantes %s para %s tras el commit.",
                        _aviso.folio, _exp.folio,
                    )

            transaction.on_commit(_despachar_aviso_faltantes, robust=True)
            Evento.registrar(
                expediente, usuario, "registro",
                f"Solicitud registrada para el predio «{predio.nombre}» ({predio.municipio.nombre}) en {delegacion.nombre} con "
                f"{len(docs_faltantes)} requisito(s) faltante(s); aviso {aviso.folio} emitido "
                + ("(plazo de 5 días hábiles para complementar)." if limite else f"({plazos.SIN_PLAZO} para complementar)."),
                estado_destino=expediente.estado, acuse=aviso,
                datos={
                    "aviso_faltantes": aviso.folio,
                    "correo": correo_destino,
                    "fecha_limite": limite.isoformat() if limite else "",
                    **datos_envio,
                },
            )
        else:
            visita_programada = None
            if (
                expediente.programa.usa_poligono
                and datos.visita_tecnico is not None
                and datos.visita_fecha is not None
                and (datos.visita_lugar or "").strip()
            ):
                if problema_base_visita(expediente):
                    raise ValidationError(
                        "Para dejar la cita desde el registro adjunte el polígono o croquis del predio. También puede "
                        "quitar la cita y programarla después en «Ubicación».", code="visita_tecnico")
                visita_programada = asignar_tecnico(
                    usuario, expediente, datos.visita_tecnico, datos.visita_fecha, datos.visita_lugar)
            acuse = _emitir_acuse_recepcion(
                expediente, usuario, datos_firma=datos.datos_firma or None,
                con_detalle=bool(procesados_docs), visita_cita=visita_programada,
            )
            Evento.registrar(
                expediente, usuario, "registro",
                f"Solicitud registrada para el predio «{predio.nombre}» ({predio.municipio.nombre}) en {delegacion.nombre}"
                + (f" con {docs_entregados} requisitos integrados." if procesados_docs else "."),
                estado_destino=expediente.estado, acuse=acuse, datos=datos_envio,
            )
            expediente._aviso_faltantes = None
            expediente._correo_aviso_enviado = False
            expediente._correo_aviso_destino = ""
            expediente._correo_aviso_error = ""
    return expediente


# ----------------------------------------------------------------------------- HU-1.2 revisión y envío
def vigencia_refrendo(expediente):
    """(cantidad, unidad, fundamento) de la vigencia de la documentación en refrendo, desde las reglas."""
    plazo = expediente.ejercicio.plazo(_clave_plazo("vigencia_refrendo"))
    if plazo is None or plazo.cantidad is None:
        return None
    return plazo


def fecha_minima_vigente(expediente):
    plazo = vigencia_refrendo(expediente)
    if plazo is None:
        return None
    recepcion = timezone.localtime(expediente.fecha_recepcion).date()
    meses = plazo.cantidad * (12 if plazo.unidad == "anios" else 1)
    return dias_habiles.sumar_meses(recepcion, -meses)


def documentacion_vigente(expediente, fecha_documento):
    """En un refrendo, la documentación que obra en PROBOSQUE vale si no tiene más de N años (reglas).

    Si las reglas no fijan antigüedad (PEG 8.1.2 k: basta el escrito de ratificación), vale con su fecha."""
    if fecha_documento is None:
        return False
    if plazos.modo_atemporal_activo():
        return True
    minima = fecha_minima_vigente(expediente)
    if minima is None:
        return fecha_documento <= timezone.localtime(expediente.fecha_recepcion).date()
    return fecha_documento >= minima


def puede_usar_archivo_probosque(revision):
    exp = revision.expediente
    if formularios_dinamicos.permite_archivo_probosque_siempre(exp.ejercicio, revision.requisito):
        return True
    return exp.es_refrendo and revision.requisito.aplica_en_refrendo is False


def _contenido(archivo):
    """SHA-256 del contenido de un archivo, sin mover su posición."""
    h = hashlib.sha256()
    archivo.seek(0)
    for parte in iter(lambda: archivo.read(65536), b""):
        h.update(parte)
    archivo.seek(0)
    return h.hexdigest()


def _responder_observacion(usuario, revision, obs, anterior, archivo, aclaracion):
    """U11 (A5): deja asentado cómo se atiende una observación de la Dirección.

    Un defecto real se atiende con otro documento. La aclaración sirve cuando el documento entregado ya prueba lo
    observado; la Dirección la acepta o la rechaza. Ni cambiar el estado ni repetir el mismo archivo la resuelven."""
    clave = revision.requisito.clave
    texto = " ".join((aclaracion or "").split())
    sustituido = revision.documento_id is not None and revision.documento_id != getattr(anterior, "pk", None)
    es_documento = archivo is not None or (
        revision.estado == EstadoRevision.ENTREGADO and (revision.en_archivo_probosque or sustituido))
    if archivo is not None and anterior is not None and anterior.archivo:
        try:
            with anterior.archivo.open("rb") as f:
                igual = _contenido(f) == _contenido(archivo)
        except OSError:  # el archivo devuelto ya no está en el almacén: no hay con qué comparar
            igual = False
        if igual:
            raise ValidationError(
                f"{clave}: es el mismo archivo que devolvió la Dirección. Adjunte la copia corregida. Si el documento ya "
                "es correcto, escriba la aclaración sin adjuntarlo de nuevo.")
    if not es_documento and not texto:
        raise ValidationError(
            f"{clave}: la Dirección observó «{obs.observacion}». Adjunte el documento corregido"
            + (" o escriba en qué página y párrafo se encuentra lo que pide." if anterior is not None or
               not revision.requisito.requiere_documento else "."))
    datos = {
        "tipo": TipoRespuesta.DOCUMENTO if es_documento else TipoRespuesta.ACLARACION, "texto": texto,
        "documento_anterior": anterior, "registrada_por": usuario, "registrada_en": timezone.now(),
        "documento": revision.documento,
    }
    previa = getattr(obs, "respuesta", None)
    if previa is not None:  # se corrige antes de reenviar: el historial conserva la primera
        datos["documento_anterior"] = previa.documento_anterior
        for k, v in datos.items():
            setattr(previa, k, v)
        previa.save()
        return previa
    return RespuestaObservacion.objects.create(observacion=obs, **datos)


@registra_usuario
def revisar_requisito(usuario, revision, estado, archivo=None, en_archivo_probosque=False, fecha_documento=None,
                      observaciones="", aclaracion=""):
    """La Delegación marca el requisito como entregado (con su archivo), faltante o no aplica."""
    exp = revision.expediente
    _exigir_unidad(usuario, TipoUnidad.DELEGACION)
    _exigir_acceso(usuario, exp)
    if revision.requisito.clave in claves_diferidas_registro(exp.programa.clave):
        raise ValidationError("Este contrato se revisa al formalizar el apoyo.")
    from nucleo import correcciones as srv_corr
    from nucleo.models import EtapaCorreccion

    con_autorizacion = False
    if exp.estado.clave not in ESTADOS_EDITABLES_DELEGACION:
        if srv_corr.autorizacion_vigente(exp, EtapaCorreccion.REQUISITOS) is None:
            raise ValidationError(
                f"El expediente está «{exp.estado}»; esta etapa está cerrada y requiere autorización del titular "
                f"de la unidad para corregir los requisitos."
            )
        con_autorizacion = True
    if estado not in EstadoRevision.values or estado == EstadoRevision.PENDIENTE:
        raise ValidationError("Elija entregado, faltante o no aplica.")
    if estado == EstadoRevision.NO_APLICA and not revision.requisito.es_condicional:
        raise ValidationError("Este requisito se pide siempre; no puede marcarse «no aplica».")
    # Paso 22 (Punto 23): comentar solo lo que no se aprueba; obligatorio en faltante/no cumple,
    # y se limpia al aprobar o marcar no aplica (el comentario previo se conserva en el historial).
    observaciones = (observaciones or "").strip()
    if estado == EstadoRevision.FALTANTE:
        if not observaciones:
            raise ValidationError("Escriba qué falta o por qué no cumple este requisito.")
    else:
        observaciones = ""
    obs_direccion = revision.observacion_por_resolver if estado != EstadoRevision.FALTANTE else None
    anterior = revision.documento
    if obs_direccion is not None and getattr(obs_direccion, "respuesta", None) is not None:
        anterior = obs_direccion.respuesta.documento_anterior
    with transaction.atomic():
        revision.en_archivo_probosque = False
        revision.fecha_documento = None
        if estado == EstadoRevision.ENTREGADO:
            if en_archivo_probosque:
                if not puede_usar_archivo_probosque(revision):
                    raise ValidationError("Solo en un refrendo, y para los requisitos que las reglas no piden "
                                          "en refrendo, vale la documentación que obra en PROBOSQUE.")
                permite_siempre = formularios_dinamicos.permite_archivo_probosque_siempre(exp.ejercicio, revision.requisito)
                if permite_siempre:
                    if not fecha_documento:
                        raise ValidationError("Indique la fecha de la documentación que obra en PROBOSQUE.")
                    if fecha_documento > timezone.localdate() and not plazos.modo_atemporal_activo():
                        raise ValidationError("La fecha de la documentación que obra en PROBOSQUE no puede ser futura.")
                elif not documentacion_vigente(exp, fecha_documento):
                    plazo = vigencia_refrendo(exp)
                    raise ValidationError(
                        f"La documentación que obra en PROBOSQUE tiene más de {plazo.texto_plazo}; debe entregarse de nuevo."
                        if plazo and fecha_documento else
                        "Indique la fecha de la documentación que obra en PROBOSQUE; no puede ser futura.")
                revision.en_archivo_probosque = True
                revision.fecha_documento = fecha_documento
            elif archivo is None and revision.documento_id is None and revision.requisito.requiere_documento:
                from convocatorias.documentos_formato import claves_generadas_sistema, claves_sin_archivo_registro

                cl_prog = exp.ejercicio.programa.clave
                claves_auto = claves_generadas_sistema(cl_prog) | claves_sin_archivo_registro(cl_prog)
                if revision.requisito.clave not in claves_auto:
                    raise ValidationError("Adjunte el archivo digitalizado del requisito.")
            if archivo is not None:
                formularios_dinamicos.validar_archivo_requisito(
                    exp.ejercicio, revision.requisito, archivo, municipio=exp.predio.municipio,
                    fecha_documento=fecha_documento, fecha_referencia=timezone.localdate(),
                )
                from nucleo.expediente_digital import etiqueta_requisito

                etiqueta = etiqueta_requisito(exp.programa.clave, revision.requisito)
                doc = Documento.objects.create(
                    expediente=exp, tipo=TipoDocumento.REQUISITO, requisito=revision.requisito,
                    nombre=f"{etiqueta}-{exp.folio}", archivo=archivo,
                    registrado_por=usuario, unidad=usuario.unidad,
                )
                revision.documento = doc
                if fecha_documento is not None:
                    revision.fecha_documento = fecha_documento
        revision.estado = estado
        revision.observaciones = observaciones
        revision.revisado_por = usuario
        revision.revisado_en = timezone.now()
        respuesta = None
        if obs_direccion is not None:
            respuesta = _responder_observacion(usuario, revision, obs_direccion, anterior, archivo, aclaracion)
        revision.save()
        Evento.registrar(exp, usuario, "revision_requisito",
                         f"{revision.requisito.clave}: {revision.get_estado_display()}"
                         + (" (documentación en archivo de PROBOSQUE)" if revision.en_archivo_probosque else "")
                         + (f". Atiende la observación de la Dirección: {respuesta.get_tipo_display().lower()}"
                            if respuesta else ""),
                         datos={"requisito": revision.requisito.clave, "estado": estado,
                                **({"respuesta": respuesta.tipo, "aclaracion": respuesta.texto,
                                    "observacion": obs_direccion.observacion} if respuesta else {})})
        if con_autorizacion:
            srv_corr.consumir_autorizacion(
                usuario, exp, EtapaCorreccion.REQUISITOS,
                descripcion_cambio=f"requisito {revision.requisito.clave}",
            )
        # R-1. El hito documental es el aviso de ventanilla, independiente del avance de la visita.
        # Bloquear el aviso antes de consultar el acuse evita duplicados al guardar simultáneamente.
        aviso = exp.acuses.select_for_update().filter(tipo="aviso_faltantes_ventanilla").first()
        if (aviso and not exp.acuses.filter(tipo="recepcion").exists()
                and not problemas_para_enviar(exp, ignorar_acuse_recepcion=True)):
            from nucleo.plazos import modo_atemporal_activo

            limite, _ = _limite_faltantes_ventanilla(exp)
            if limite is None or timezone.localdate() <= limite or modo_atemporal_activo():
                acuse_rec = _emitir_acuse_recepcion(exp, usuario, con_detalle=True, por_complemento=True)
                Evento.registrar(
                    exp, usuario, "acuse_recepcion",
                    f"Documentación completada dentro del plazo y acuse de recepción {acuse_rec.folio} emitido.",
                    acuse=acuse_rec,
                )
    return revision


def problemas_para_enviar(expediente, *, ignorar_acuse_recepcion=False):
    """Regla de envío a la Dirección (HU-1.2). Lista vacía = se puede enviar.

    1. Todos los requisitos aplicables están revisados (ninguno «sin revisar»).
    2. Ninguno está «faltante»: las ROP piden la documentación completa para atender la solicitud
       (CC 8.1.1.2 fr. XIV); la persona tiene el plazo de complemento para entregarlo.
    3. Cada requisito entregado tiene su archivo digitalizado, salvo la documentación que obra en
       PROBOSQUE en un refrendo (vigente según las reglas).
    4. Si se registró con aviso de faltantes en ventanilla (R-1), debe haberse emitido el acuse de
       recepción dentro del plazo de 5 días hábiles.
    El polígono no es condición: las ROP lo levantan después de entregar el expediente (CC 10.1 fr. III).
    """
    problemas = []
    revisiones = list(revisiones_de_recepcion(expediente).select_related("requisito"))
    if not revisiones:
        problemas.append("El expediente no tiene requisitos que revisar.")
    from convocatorias.documentos_formato import claves_generadas_sistema, claves_sin_archivo_registro

    cl_prog = expediente.ejercicio.programa.clave
    claves_auto = claves_generadas_sistema(cl_prog) | claves_sin_archivo_registro(cl_prog)
    pendientes = [r.requisito.clave for r in revisiones if r.estado == EstadoRevision.PENDIENTE]
    faltantes = [r.requisito.clave for r in revisiones if r.estado == EstadoRevision.FALTANTE]
    sin_archivo = [
        r.requisito.clave for r in revisiones
        if r.estado == EstadoRevision.ENTREGADO
        and not r.documento_id
        and not r.en_archivo_probosque
        and r.requisito.requiere_documento
        and r.requisito.clave not in claves_auto
    ]
    if pendientes:
        problemas.append("Requisitos sin revisar: " + ", ".join(pendientes))
    if faltantes:
        problemas.append("Requisitos faltantes: " + ", ".join(faltantes))
    if sin_archivo:
        problemas.append("Requisitos entregados sin archivo digitalizado: " + ", ".join(sin_archivo))
    if expediente.estado.clave == "faltantes":  # U11: cada observación de la Dirección lleva su respuesta
        sin_respuesta = [
            r.requisito.clave for r in revisiones if r.estado != EstadoRevision.FALTANTE
            and (obs := r.observacion_por_resolver) is not None and getattr(obs, "respuesta", None) is None]
        if sin_respuesta:
            problemas.append("Observaciones de la Dirección sin documento nuevo ni aclaración: " + ", ".join(sin_respuesta))
        aviso = aviso_vigente(expediente)
        if aviso is not None and aviso.notificacion_id and not aviso.notificado_en:   # W-77: el plazo corre desde ahí
            problemas.append("Falta registrar la notificación del aviso de faltantes a la persona solicitante (fecha, "
                             "hora y medio) antes de reenviar el expediente.")
    if (not ignorar_acuse_recepcion and not problemas
            and expediente.acuses.filter(tipo="aviso_faltantes_ventanilla").exists()):
        from nucleo.plazos import modo_atemporal_activo

        atemporal = modo_atemporal_activo()
        limite, _ = _limite_faltantes_ventanilla(expediente)
        acuses = expediente.acuses.filter(tipo="recepcion")
        if limite and not atemporal:
            acuses = acuses.filter(fecha_hora__date__lte=limite)
        if not acuses.exists():
            problemas.append(
                "El plazo para completar los documentos venció sin un acuse de recepción válido."
                if limite and not atemporal and timezone.localdate() > limite else
                "Falta emitir el acuse de recepción tras completar la documentación de ventanilla."
            )
    # Paso 17: cuando exigir_visita_verificada == "antes_de_enviar", el programa con polígono requiere
    # visita técnica verificada y constancia de visita antes de enviar a la Dirección (PEG omite visita).
    if not ignorar_acuse_recepcion and expediente.programa.usa_poligono:
        cfg_visita = formularios_dinamicos.config_visita_campo(expediente.ejercicio)
        if cfg_visita.get("exigir_visita_verificada") == "antes_de_enviar" and visita_verificada_vigente(expediente) is None:
            problemas.append(
                "Falta realizar la visita técnica de campo y emitir la Constancia de visita técnica verificada "
                "antes de enviar el expediente a la Dirección."
            )
    return problemas


def detalle_requisitos(expediente):
    con_observaciones = expediente.validaciones.filter(resultado=ResultadoValidacion.FALTANTES).exists()

    def _respuesta(r):
        obs = r.observacion_por_resolver if con_observaciones else None
        resp = getattr(obs, "respuesta", None) if obs else None
        if resp is None:
            return ""
        return f". Atiende la observación: {resp.get_tipo_display().lower()}" + (f" («{resp.texto}»)" if resp.texto else "")

    return [{"clave": r.requisito.clave, "texto": r.requisito.titulo,
             "estado": r.get_estado_display() + (" (archivo PROBOSQUE)" if r.en_archivo_probosque else "")
             + _respuesta(r)}
            for r in revisiones_de_recepcion(expediente).select_related("requisito")]


def respuestas_por_resolver(expediente):
    """``{id de la revisión: respuesta}`` de lo que la Delegación contestó y la Dirección aún no resuelve."""
    avisos = list(expediente.validaciones.filter(resultado=ResultadoValidacion.FALTANTES).values_list("pk", flat=True))
    if not avisos:  # lo común: nunca se devolvió
        return {}
    pendientes = (RespuestaObservacion.objects
                  .filter(observacion__validacion__in=avisos, resolucion=ResolucionRespuesta.PENDIENTE)
                  .exclude(observacion__revision__requisito__clave__in=claves_diferidas_registro(expediente.programa.clave))
                  .select_related("observacion__revision__requisito", "observacion__validacion", "documento",
                                  "documento_anterior", "registrada_por"))
    return {r.observacion.revision_id: r for r in pendientes}


@registra_usuario
def enviar_a_direccion(usuario, expediente):
    """Envía el expediente digital a la Dirección con fecha, hora y acuse."""
    _exigir_unidad(usuario, TipoUnidad.DELEGACION)
    _exigir_acceso(usuario, expediente)
    problemas = problemas_para_enviar(expediente)
    if problemas:
        raise ValidationError(problemas)
    direccion = expediente.programa.unidades_responsables.filter(tipo=TipoUnidad.DIRECCION).first()
    reenvio = expediente.estado.clave == "faltantes"
    with transaction.atomic():
        ahora = timezone.now()
        acuse = emitir_acuse(
            expediente, "envio_direccion",
            "Acuse de envío del expediente digital a la Dirección" + (" (con faltantes atendidos)" if reenvio else ""),
            usuario,
            [("Envía", expediente.delegacion.nombre), ("Recibe", direccion.nombre if direccion else "Dirección"),
             ("Fecha y hora del envío", fmt_fecha_hora(ahora)),
             ("Documentos digitalizados", str(expediente.documentos.filter(tipo=TipoDocumento.REQUISITO).count()))],
            destinatario=direccion.nombre if direccion else "", detalle=detalle_requisitos(expediente),
        )
        expediente.cambiar_estado("enviada_direccion", usuario, tipo_evento="envio", acuse=acuse,
                                  descripcion=f"Expediente digital enviado a {direccion or 'la Dirección'}.")
    return acuse


# ----------------------------------------------------------------------------- HU-1.3 polígono
def poligono_vigente(expediente):
    return expediente.poligonos.filter(vigente=True).first()


def levantamiento_verificado(expediente):
    """U10 (RU-26) · Polígono vigente que fijó la constancia de una visita verificada, o ``None``. Solo corregir este
    levantamiento exige motivo; un polígono sin visita (registrado antes de U10 con el archivo de la persona) es base
    declarada y la primera visita lo sustituye."""
    pol = poligono_vigente(expediente)
    if pol is None:
        return None
    verificada = expediente.visitas_campo.filter(
        estado=EstadoVisita.REALIZADA, poligono=pol,
        resultado__in=(ResultadoVisita.COINCIDE, ResultadoVisita.CON_DIFERENCIAS),
    ).exists()
    return pol if verificada else None


def vista_previa_poligono(usuario, expediente, geom):
    """Lo que resultaría de registrar el polígono (superficie, ubicación en el municipio, rango, traslapes y tipo de cambio),
    sin guardar nada: la Delegación lo ve en el mapa al elegir el archivo, antes de pulsar «Registrar polígono»."""
    _exigir_unidad(usuario, TipoUnidad.DELEGACION)
    _exigir_acceso(usuario, expediente)
    geometria.revisar_validez(geom)
    ubicacion, aviso = geometria.ubicacion_en_municipio(geom, expediente.predio.municipio)
    sup = geometria.superficie_ha(geom)
    rango = reglas.rango_superficie(expediente.ejercicio, expediente.modalidad, condiciones=reglas.condiciones(expediente))
    en_rango = reglas.en_rango(rango, sup)
    aviso_rango = ""
    if en_rango is False:
        aviso_rango = f"La superficie ({sup} ha) está fuera del rango del programa ({rango['texto']})."
    errores_geom = geometria.validar_reglas_geometricas(expediente.ejercicio, expediente.tipo_persona, geom, sup)
    if errores_geom:
        aviso_rango = (aviso_rango + " " if aviso_rango else "") + " ".join(errores_geom)
    traslapes = []
    otros = (Poligono.objects.filter(vigente=True, expediente__ejercicio=expediente.ejercicio, geom__intersects=geom)
             .exclude(expediente=expediente).select_related("expediente__predio"))
    for otro in otros:
        inter = otro.geom.intersection(geom)
        if not inter.empty:
            ha = geometria.superficie_ha(inter)
            if ha > 0:
                traslapes.append({"folio": otro.expediente.folio, "predio": otro.expediente.predio.nombre,
                                  "superficie_ha": float(ha)})
    anterior = poligono_vigente(expediente)
    tipo_cambio, traslape = TipoCambio.INICIAL, None
    if anterior:
        traslape = geometria.traslape_pct(geom, anterior.geom)
        tipo_cambio = TipoCambio.CAMBIO_LUGAR if traslape < UMBRAL_CAMBIO_LUGAR_PCT else TipoCambio.CORRECCION
    return {
        "superficie_ha": float(sup),
        "superficie_solicitada_ha": float(expediente.superficie_solicitada_ha) if expediente.superficie_solicitada_ha else None,
        "en_rango": en_rango,
        "aviso_rango": aviso_rango,
        "ubicacion": ubicacion,
        "bloqueado_fuera": ubicacion == "fuera",
        "aviso": aviso,
        "traslapes": traslapes,
        "tipo_cambio": TipoCambio(tipo_cambio).label,
        "traslape_pct": float(traslape) if traslape is not None else None,
        "pide_motivo": anterior is not None,
    }


@registra_usuario
def registrar_poligono(usuario, expediente, geom, origen, levantado_por, responsable="", fecha_levantamiento=None,
                       prestador=None, archivo=None, motivo_cambio="", tecnico=None, permitir_fuera=False):
    """Registra el polígono levantado en campo. Valida geometría, municipio, RFN según programa y conserva el anterior."""
    _exigir_unidad(usuario, TipoUnidad.DELEGACION)
    _exigir_acceso(usuario, expediente)
    if not expediente.programa.usa_poligono:
        raise ValidationError(f"El programa {expediente.programa.nombre} no usa polígono.")
    from nucleo import correcciones as srv_corr
    from nucleo.models import EtapaCorreccion

    con_autorizacion_pol = False
    if expediente.estado.clave not in ESTADOS_POLIGONO:
        if srv_corr.autorizacion_vigente(expediente, EtapaCorreccion.UBICACION) is None:
            raise ValidationError(
                f"El expediente está «{expediente.estado}»; la etapa de ubicación está cerrada y requiere "
                f"autorización del titular de la unidad para modificar el polígono."
            )
        con_autorizacion_pol = True
    if origen not in OrigenPoligono.values:
        raise ValidationError("Origen del polígono no reconocido.")
    if levantado_por == "prestador" and not formularios_dinamicos.permite_prestador_externo(expediente.ejercicio):
        raise ValidationError(
            f"El programa {expediente.programa.nombre} no utiliza prestadores externos con RFN; "
            "el polígono debe levantarlo el personal técnico de la Delegación."
        )
    if tecnico is not None:
        if not tecnico.activo:
            raise ValidationError(f"El técnico «{tecnico.nombre}» no está activo en el catálogo.")
        if not tecnico.programas.filter(pk=expediente.programa.pk).exists():
            raise ValidationError(
                f"«{tecnico.nombre}» no está asignado al programa {expediente.programa.nombre}."
            )
        if tecnico.tipo == TipoTecnico.DELEGACION:
            if tecnico.delegacion_id and tecnico.delegacion_id != expediente.delegacion_id:
                raise ValidationError(f"El técnico «{tecnico.nombre}» pertenece a otra Delegación.")
            levantado_por = "delegacion"
            responsable = responsable or tecnico.nombre
        else:
            if not formularios_dinamicos.permite_prestador_externo(expediente.ejercicio):
                raise ValidationError(
                    f"El programa {expediente.programa.nombre} no admite prestadores externos con RFN."
                )
            if not tecnico.vigente:
                raise ValidationError(f"El RFN del prestador «{tecnico.nombre}» no se encuentra vigente.")
            levantado_por = "prestador"
            responsable = responsable or tecnico.nombre
            if prestador is None and tecnico.rfn:
                prestador, _ = Persona.objects.get_or_create(
                    rfn=tecnico.rfn[:40], tipo="prestador", defaults={"nombre": tecnico.nombre[:250]},
                )
    if levantado_por == "prestador" and not (prestador or responsable):
        raise ValidationError("Indique el prestador de servicios forestales que levantó el polígono.")
    if not (responsable or "").strip():
        raise ValidationError("Indique o seleccione el técnico responsable del levantamiento.")
    if fecha_levantamiento is None:
        fecha_levantamiento = timezone.localdate()
    if fecha_levantamiento > timezone.localdate() and not plazos.modo_atemporal_activo():
        raise ValidationError("La fecha del levantamiento del polígono no puede ser futura.")
    if (not plazos.modo_atemporal_activo() and expediente.fecha_recepcion
            and fecha_levantamiento < timezone.localtime(expediente.fecha_recepcion).date()):
        raise ValidationError(
            f"La fecha del levantamiento del polígono no puede ser anterior a la recepción de la solicitud "
            f"({timezone.localtime(expediente.fecha_recepcion):%d/%m/%Y})."
        )
    geometria.revisar_validez(geom)
    errores_geom = geometria.validar_reglas_geometricas(expediente.ejercicio, expediente.tipo_persona, geom)
    if errores_geom:
        raise ValidationError(errores_geom)
    if not permitir_fuera:
        ubicacion, aviso = geometria.validar_ubicacion_delegacion(geom, expediente.predio.municipio)
    else:
        ubicacion, aviso = geometria.ubicacion_en_municipio(geom, expediente.predio.municipio)
    anterior = poligono_vigente(expediente)
    tipo_cambio, traslape = TipoCambio.INICIAL, None
    if anterior:
        traslape = geometria.traslape_pct(geom, anterior.geom)
        tipo_cambio = TipoCambio.CAMBIO_LUGAR if traslape < UMBRAL_CAMBIO_LUGAR_PCT else TipoCambio.CORRECCION
        if not motivo_cambio.strip():
            raise ValidationError("Indique el motivo del cambio del polígono.")
    with transaction.atomic():
        if anterior:
            anterior.vigente = False
            anterior.save(update_fields=["vigente"])
        pol = Poligono(
            expediente=expediente, geom=geom, superficie_ha=geometria.superficie_ha(geom),
            levantado_por=levantado_por, tecnico=tecnico, prestador=prestador, responsable=responsable.strip(),
            fecha_levantamiento=fecha_levantamiento, origen=origen, anterior=anterior, tipo_cambio=tipo_cambio,
            traslape_anterior_pct=traslape, ubicacion_municipio=ubicacion, aviso=aviso,
            motivo_cambio=motivo_cambio, registrado_por=usuario,
        )
        if archivo is not None:
            archivo.seek(0)
            pol.archivo.save(archivo.name, archivo, save=False)
        pol.save()
        texto = f"Polígono registrado ({pol.superficie_ha} ha, {pol.get_tipo_cambio_display().lower()})"
        if anterior:
            texto += f"; se conserva el anterior ({anterior.superficie_ha} ha, traslape {traslape} %)"
        Evento.registrar(expediente, usuario, "poligono", texto + ".",
                         datos={"poligono": pol.pk, "ubicacion": ubicacion, "aviso": aviso,
                                "tecnico": tecnico.clave if tecnico else ""})
        if con_autorizacion_pol:
            srv_corr.consumir_autorizacion(
                usuario, expediente, EtapaCorreccion.UBICACION,
                descripcion_cambio=f"polígono {pol.superficie_ha} ha",
            )
    return pol


# ----------------------------------------------------------------------------- HU-1.3 visita de campo (Cambio 1)
EXTENSIONES_TERRENO_GEO = (".geojson", ".json", ".kml", ".zip")
EXTENSIONES_TERRENO_DOC = (".pdf", ".jpg", ".jpeg", ".png", ".geojson", ".json", ".kml", ".zip")
EXTENSIONES_MINUTA = (".pdf", ".jpg", ".jpeg", ".png")


def documentos_terreno(expediente):
    """Todas las cargas del terreno declarado, de la más reciente a la más antigua: los archivos del requisito de
    croquis, plano o polígono (``requisitos_terreno`` del programa) y los subidos en la pestaña Ubicación."""
    cfg = formularios_dinamicos.config_visita_campo(expediente.ejercicio)
    claves = cfg.get("requisitos_terreno") or []
    filtro = Q(tipo=TipoDocumento.POLIGONO, clave="terreno_declarado")
    if claves:
        filtro |= Q(tipo=TipoDocumento.REQUISITO, requisito__clave__in=claves)
    return list(
        expediente.documentos.filter(filtro).select_related("requisito", "registrado_por").order_by("-fecha_entrega", "-id")
    )


def documento_terreno_de(expediente):
    """Archivo vigente del terreno declarado (croquis, plano o polígono): la carga más reciente, sea la del requisito
    o la subida después en la pestaña Ubicación. Antes se prefería siempre la del requisito y una carga nueva en
    Ubicación no reemplazaba nada (P-48). ``None`` si no hay."""
    docs = documentos_terreno(expediente)
    return docs[0] if docs else None


def geometria_terreno_declarado(expediente):
    """Si el terreno declarado vigente es un archivo geográfico (.geojson/.kml/.zip), devuelve ``(geom, doc)``; si es
    PDF o imagen, busca la carga geográfica más reciente y, si no hay, devuelve ``(None, doc)``; sin terreno,
    ``(None, None)``."""
    docs = documentos_terreno(expediente)
    for d in docs:
        if not d.archivo or not (d.archivo.name or "").lower().endswith(EXTENSIONES_TERRENO_GEO):
            continue
        try:
            with d.archivo.open("rb") as f:
                geom, _ = geometria.leer_archivo(f)
            return geom, d
        except Exception:
            continue
    return None, (docs[0] if docs else None)


def historial_terreno_declarado(expediente):
    """Renglones del terreno declarado para el historial de polígonos: fecha, quién lo cargó, de dónde viene, si es el
    vigente y, en los archivos geográficos, su superficie y su ubicación respecto al municipio del predio."""
    from .models import UbicacionMunicipio

    docs = documentos_terreno(expediente)
    filas = []
    for i, d in enumerate(docs):
        superficie = ubicacion = None
        if d.archivo and (d.archivo.name or "").lower().endswith(EXTENSIONES_TERRENO_GEO):
            try:
                with d.archivo.open("rb") as f:
                    geom, _ = geometria.leer_archivo(f)
                superficie = geometria.superficie_ha(geom)
                clave_ubic, _ = geometria.ubicacion_en_municipio(geom, expediente.predio.municipio)
                ubicacion = UbicacionMunicipio(clave_ubic).label if clave_ubic in UbicacionMunicipio.values else None
            except Exception:
                pass
        filas.append({
            "documento": d,
            "fecha": d.fecha_entrega,
            "vigente": i == 0,
            "origen": f"Archivo del requisito {d.requisito.clave}" if d.requisito_id else "Cargado en Ubicación",
            "superficie_ha": superficie,
            "ubicacion": ubicacion,
        })
    return filas


@registra_usuario
def subir_terreno_declarado(usuario, expediente, archivo, descripcion=""):
    """Registra el croquis, plano o archivo geográfico del terreno declarado por la persona (HU-1.3, Cambio 1)."""
    _exigir_unidad(usuario, TipoUnidad.DELEGACION)
    _exigir_acceso(usuario, expediente)
    if not expediente.programa.usa_poligono:
        raise ValidationError(f"{expediente.programa.nombre} no utiliza polígono ni visita técnica de terreno.")
    if expediente.estado.clave not in ESTADOS_POLIGONO:
        raise ValidationError(f"El expediente está «{expediente.estado}»; no se puede adjuntar terreno declarado.")
    if archivo is None or not getattr(archivo, "name", ""):
        raise ValidationError("Adjunte el archivo del terreno declarado (croquis, plano, GeoJSON, KML o Shapefile .zip).")
    if not archivo.name.lower().endswith(EXTENSIONES_TERRENO_DOC):
        raise ValidationError("El archivo del terreno debe ser PDF, JPG, PNG, GeoJSON, KML o Shapefile en .zip.")
    archivos.exigir_formato(archivo, EXTENSIONES_TERRENO_DOC, "El archivo del terreno")   # D-68
    if archivo.name.lower().endswith(EXTENSIONES_TERRENO_GEO):
        archivo.seek(0)
        geom, _ = geometria.leer_archivo(archivo)
        geometria.revisar_validez(geom)
        archivo.seek(0)
    with transaction.atomic():
        doc = Documento.objects.create(
            expediente=expediente, tipo=TipoDocumento.POLIGONO, clave="terreno_declarado",
            nombre=f"Terreno-{expediente.folio}", archivo=archivo,
            registrado_por=usuario, unidad=usuario.unidad,
            datos={"descripcion": (descripcion or "").strip()},
        )
        # U07: la visita que se programó sin archivo lo recibe en cuanto llega.
        for visita in expediente.visitas_campo.filter(estado=EstadoVisita.ASIGNADA, documento_terreno__isnull=True):
            visita.documento_terreno = doc
            visita._change_reason = "Terreno declarado cargado después de programar la visita"
            visita.save(update_fields=["documento_terreno"])
        Evento.registrar(
            expediente, usuario, "terreno_declarado",
            f"Archivo del terreno declarado cargado ({archivo.name}).",
            datos={"documento": doc.pk},
        )
    return doc


def problema_base_visita(expediente):
    """U07 · Qué falta para programar la visita, o "" si ya se puede. Vale igual al asignar, publicar en la cola o citar
    desde el registro.

    Las Delegaciones levantan la poligonal después de recibir la solicitud (ROP 10.1). En PS y RHF basta con poder
    localizar el predio (``visita_sin_terreno_previo``, A3); los demás programas piden antes el plano o archivo de su
    requisito. La medición oficial es siempre la del técnico."""
    if documento_terreno_de(expediente) is not None or poligono_vigente(expediente) is not None:
        return ""
    if not formularios_dinamicos.config_visita_campo(expediente.ejercicio).get("sin_terreno_previo"):
        return ("Antes de programar la visita debe estar cargado el archivo del terreno declarado (croquis, plano o "
                "polígono). Adjúntelo en «Ubicación».")
    if not (expediente.predio.localidad or "").strip():
        return ("El predio no tiene localidad ni paraje para ubicarlo. Pida un croquis con referencias y adjúntelo en "
                "«Ubicación» como terreno declarado.")
    return ""


def _validar_tecnico_visita(expediente, tecnico):
    if tecnico is None:
        raise ValidationError("Seleccione un técnico del catálogo para la visita de campo.")
    if not tecnico.activo:
        raise ValidationError(f"El técnico «{tecnico.nombre}» no está activo en el catálogo.")
    if not tecnico.programas.filter(pk=expediente.programa.pk).exists():
        raise ValidationError(
            f"«{tecnico.nombre}» no está habilitado para el programa {expediente.programa.nombre}."
        )
    if tecnico.tipo == TipoTecnico.DELEGACION:
        if tecnico.delegacion_id and tecnico.delegacion_id != expediente.delegacion_id:
            raise ValidationError(
                f"El técnico «{tecnico.nombre}» pertenece a otra Delegación ({tecnico.delegacion.nombre})."
            )
    else:
        if not formularios_dinamicos.permite_prestador_externo(expediente.ejercicio):
            raise ValidationError(
                f"El programa {expediente.programa.nombre} no admite prestadores externos con RFN; "
                "asigne personal técnico de la Delegación."
            )
        if not tecnico.vigente:
            raise ValidationError(f"El RFN del prestador «{tecnico.nombre}» no está vigente.")


def visita_actual(expediente):
    """Última visita de campo registrada para el expediente, o None."""
    return (
        expediente.visitas_campo.select_related("tecnico", "poligono", "documento_terreno", "asignada_por", "registrada_por")
        .order_by("-asignada_en", "-id")
        .first()
    )


def visita_verificada_vigente(expediente):
    """Última visita de campo con resultado verificado (coincide o con diferencias), o None."""
    return (
        expediente.visitas_campo.filter(
            estado=EstadoVisita.REALIZADA,
            resultado__in=(ResultadoVisita.COINCIDE, ResultadoVisita.CON_DIFERENCIAS),
        )
        .select_related("tecnico", "poligono", "documento_terreno")
        .order_by("-registrada_en", "-id")
        .first()
    )


def visitas_por_realizar(usuario):
    """Visitas de campo asignadas y pendientes de resultado visibles para la unidad (panel de bandeja)."""
    from nucleo.models import expedientes_visibles

    return (
        VisitaCampo.objects.filter(
            estado=EstadoVisita.ASIGNADA,
            expediente__in=expedientes_visibles(usuario),
        )
        .select_related("expediente__predio__municipio", "expediente__ejercicio__programa", "tecnico")
        .order_by("fecha_programada", "id")
    )


@registra_usuario
def asignar_tecnico(usuario, expediente, tecnico, fecha_programada, lugar_reunion, *, documento_terreno=None,
                    permitir_sin_terreno=False):
    """Asigna un técnico del catálogo para la visita de campo del expediente (HU-1.3, Cambio 1, Paso 17).

    ``permitir_sin_terreno`` solo lo usan los ayudantes de prueba que preparan visitas sin pasar por la pantalla."""
    _exigir_unidad(usuario, TipoUnidad.DELEGACION)
    _exigir_acceso(usuario, expediente)
    if not expediente.programa.usa_poligono:
        raise ValidationError(f"{expediente.programa.nombre} no utiliza polígono ni visita técnica de campo.")
    if expediente.estado.clave not in ESTADOS_POLIGONO:
        raise ValidationError(f"El expediente está «{expediente.estado}»; no se puede asignar visita de campo.")
    doc_terreno = documento_terreno or documento_terreno_de(expediente)
    problema = problema_base_visita(expediente) if doc_terreno is None and not permitir_sin_terreno else ""
    if problema:
        raise ValidationError(problema)
    _validar_tecnico_visita(expediente, tecnico)
    if fecha_programada is None:
        raise ValidationError("Indique la fecha programada de la visita de campo.")
    if expediente.fecha_recepcion and fecha_programada < timezone.localtime(expediente.fecha_recepcion).date():
        raise ValidationError(
            f"La fecha programada de la visita no puede ser anterior a la recepción de la solicitud "
            f"({timezone.localtime(expediente.fecha_recepcion):%d/%m/%Y})."
        )
    if not (lugar_reunion or "").strip():
        raise ValidationError("Indique el lugar de reunión para la visita de campo.")
    with transaction.atomic():
        visita = VisitaCampo.objects.create(
            expediente=expediente,
            documento_terreno=doc_terreno,
            tecnico=tecnico,
            asignada_por=usuario,
            fecha_programada=fecha_programada,
            lugar_reunion=lugar_reunion.strip(),
            estado=EstadoVisita.ASIGNADA,
        )
        if expediente.estado.clave == "recibida" and Estado.objects.filter(clave="visita_programada").exists():
            expediente.estado = Estado.objects.get(clave="visita_programada")
            expediente.save(update_fields=["estado"])
        Evento.registrar(
            expediente, usuario, "visita_asignada",
            f"Visita de campo asignada a {tecnico.nombre} para el {fecha_programada:%d/%m/%Y} "
            f"(lugar de reunión: {lugar_reunion.strip()}).",
            estado_destino=expediente.estado,
            datos={"visita": visita.pk, "tecnico": tecnico.clave, "fecha_programada": fecha_programada.isoformat()},
        )
    return visita


@registra_usuario
def reasignar_tecnico(usuario, visita, nuevo_tecnico, motivo, *, fecha_programada=None, lugar_reunion=None):
    """Reasigna el técnico de una visita de campo pendiente, dejando motivo e historial (HU-1.3, Cambio 1)."""
    exp = visita.expediente
    _exigir_unidad(usuario, TipoUnidad.DELEGACION)
    _exigir_acceso(usuario, exp)
    if visita.estado != EstadoVisita.ASIGNADA:
        raise ValidationError("Solo se puede reasignar una visita de campo en estado «Asignada».")
    if not (motivo or "").strip():
        raise ValidationError("Indique el motivo de la reasignación del técnico.")
    _validar_tecnico_visita(exp, nuevo_tecnico)
    anterior = visita.tecnico
    with transaction.atomic():
        visita.tecnico = nuevo_tecnico
        visita.motivo_reasignacion = motivo.strip()[:500]
        if fecha_programada is not None:
            visita.fecha_programada = fecha_programada
        if lugar_reunion and lugar_reunion.strip():
            visita.lugar_reunion = lugar_reunion.strip()
        visita._change_reason = f"Reasignación de técnico: {motivo.strip()[:70]}"
        visita.save()
        Evento.registrar(
            exp, usuario, "visita_reasignada",
            f"Visita de campo reasignada de {anterior.nombre} a {nuevo_tecnico.nombre}. Motivo: {motivo.strip()}.",
            datos={"visita": visita.pk, "tecnico_anterior": anterior.clave, "tecnico_nuevo": nuevo_tecnico.clave},
        )
    return visita


@registra_usuario
def registrar_resultado_visita(usuario, visita, fecha_realizada, resultado, *, geom=None, origen="dibujo",
                               archivo_poligono=None, minuta=None, motivo_cambio="", observaciones="",
                               permitir_fuera=False):
    """Registra el resultado de la visita de campo asignada (HU-1.3, Cambio 1).

    - Si ``resultado`` es «Verificado» (coincide o con diferencias), registra el polígono levantado por el
      técnico asignado reutilizando ``registrar_poligono``, calcula el traslape contra el terreno declarado
      geográfico (si existe) y la diferencia porcentual de superficie, y liga el polígono a la visita.
    - Si ``resultado`` es «No verificado», exige motivo en ``observaciones`` y deja la visita en «No realizada».
    """
    exp = visita.expediente
    _exigir_unidad(usuario, TipoUnidad.DELEGACION)
    _exigir_acceso(usuario, exp)
    if visita.estado != EstadoVisita.ASIGNADA:
        raise ValidationError("Esta visita de campo ya tiene resultado registrado; asigne una nueva visita si corresponde.")
    if resultado not in ResultadoVisita.values:
        raise ValidationError("Elija un resultado válido para la visita de campo.")
    if fecha_realizada is None:
        fecha_realizada = timezone.localdate()
    if fecha_realizada > timezone.localdate() and not plazos.modo_atemporal_activo():
        raise ValidationError("La fecha de realización de la visita no puede ser futura.")
    if (not plazos.modo_atemporal_activo() and exp.fecha_recepcion
            and fecha_realizada < timezone.localtime(exp.fecha_recepcion).date()):
        raise ValidationError(
            f"La fecha de realización de la visita no puede ser anterior a la recepción de la solicitud "
            f"({timezone.localtime(exp.fecha_recepcion):%d/%m/%Y})."
        )
    if minuta is not None and getattr(minuta, "name", ""):
        if not minuta.name.lower().endswith(EXTENSIONES_MINUTA):
            raise ValidationError("La minuta o formato de campo debe ser PDF, JPG o PNG.")
        archivos.exigir_formato(minuta, EXTENSIONES_MINUTA, "La minuta o formato de campo")   # D-68

    ahora = timezone.now()
    if resultado == ResultadoVisita.NO_VERIFICADO:
        if not (observaciones or "").strip():
            raise ValidationError(
                "Indique el motivo por el cual no se verificó el terreno (sin acceso, conflicto, persona ausente…)."
            )
        with transaction.atomic():
            visita.estado = EstadoVisita.NO_REALIZADA
            visita.resultado = resultado
            visita.fecha_realizada = fecha_realizada
            visita.observaciones = observaciones.strip()
            visita.registrada_por = usuario
            visita.registrada_en = ahora
            if minuta is not None and getattr(minuta, "name", ""):
                minuta.seek(0)
                visita.minuta.save(minuta.name, minuta, save=False)
            visita._change_reason = "Visita no verificada"
            visita.save()
            Evento.registrar(
                exp, usuario, "visita_no_verificada",
                f"Visita de campo ({visita.tecnico.nombre}) marcada como «No verificado»: {observaciones.strip()}.",
                datos={"visita": visita.pk, "resultado": resultado},
            )
        return visita

    # Resultado verificado (coincide o con diferencias): requiere polígono levantado
    if geom is None and archivo_poligono is not None:
        archivo_poligono.seek(0)
        geom, origen = geometria.leer_archivo(archivo_poligono)
        archivo_poligono.seek(0)
    if geom is None:
        raise ValidationError("Adjunte o dibuje el polígono levantado en campo por el técnico para concluir la visita.")

    levantado_por = "prestador" if visita.tecnico.tipo == TipoTecnico.PRESTADOR else "delegacion"
    prestador = None
    if levantado_por == "prestador" and visita.tecnico.rfn:
        prestador, _ = Persona.objects.get_or_create(
            rfn=visita.tecnico.rfn[:40], tipo="prestador", defaults={"nombre": visita.tecnico.nombre[:250]},
        )

    geom_decl, _ = geometria_terreno_declarado(exp)
    if not (motivo_cambio or "").strip() and poligono_vigente(exp) is not None and levantamiento_verificado(exp) is None:
        # U10: el vigente es una base sin visita (expediente anterior a U10); no hay corrección que justificar.
        motivo_cambio = "Primer levantamiento en campo; sustituye la base declarada sin visita."
    with transaction.atomic():
        pol = registrar_poligono(
            usuario, exp, geom, origen, levantado_por, visita.tecnico.nombre, fecha_realizada,
            prestador=prestador, archivo=archivo_poligono, motivo_cambio=motivo_cambio,
            tecnico=visita.tecnico, permitir_fuera=permitir_fuera,
        )
        traslape_decl = geometria.traslape_pct(pol.geom, geom_decl) if geom_decl is not None else None
        sup_ref = geometria.superficie_ha(geom_decl) if geom_decl is not None else exp.superficie_solicitada_ha
        diff_pct = None
        if sup_ref and sup_ref > 0:
            diff_pct = round(abs(pol.superficie_ha - sup_ref) * Decimal("100") / sup_ref, 2)
        visita.estado = EstadoVisita.REALIZADA
        visita.resultado = resultado
        visita.fecha_realizada = fecha_realizada
        visita.poligono = pol
        visita.traslape_declarado_pct = traslape_decl
        visita.diferencia_superficie_pct = diff_pct
        visita.observaciones = (observaciones or "").strip()
        visita.registrada_por = usuario
        visita.registrada_en = ahora
        if minuta is not None and getattr(minuta, "name", ""):
            minuta.seek(0)
            visita.minuta.save(minuta.name, minuta, save=False)
        visita._change_reason = f"Resultado de visita: {ResultadoVisita(resultado).label[:60]}"
        visita.save()
        detalle_comp = []
        if traslape_decl is not None:
            detalle_comp.append(f"traslape con terreno declarado {traslape_decl} %")
        if diff_pct is not None:
            detalle_comp.append(f"diferencia de superficie {diff_pct} %")
        # Paso 17: emitir Constancia de visita técnica (PDF) y avanzar estado a visita_realizada
        renglones_const = [
            ("Folio de solicitud", exp.folio),
            ("Programa", str(exp.ejercicio)),
            ("Predio", f"{exp.predio.nombre} ({exp.predio.municipio.nombre})"),
            ("Técnico que realizó la visita", visita.tecnico.nombre),
            ("Fecha de la visita", f"{fecha_realizada:%d/%m/%Y}"),
            ("Lugar de reunión", visita.lugar_reunion),
            ("Resultado", visita.get_resultado_display()),
            ("Superficie levantada en campo", f"{pol.superficie_ha} ha (UTM 14N)"),
            ("Ubicación respecto al municipio", pol.get_ubicacion_municipio_display()),
        ]
        if traslape_decl is not None:
            renglones_const.append(("Traslape con terreno declarado", f"{traslape_decl} %"))
        if diff_pct is not None:
            renglones_const.append(("Diferencia de superficie", f"{diff_pct} %"))
        if visita.observaciones:
            renglones_const.append(("Observaciones", visita.observaciones))
        constancia = emitir_acuse(
            exp, "constancia_visita", "Constancia de visita técnica de campo", usuario, renglones_const,
            destinatario=exp.solicitante.nombre,
            nota=(
                "Constancia emitida por el sistema tras la verificación en campo y registro del polígono vigente. "
                "Integra el expediente para su envío a la Dirección ejecutora."
            ),
        )
        if exp.estado.clave in ("recibida", "visita_programada") and Estado.objects.filter(clave="visita_realizada").exists():
            exp.estado = Estado.objects.get(clave="visita_realizada")
            exp.save(update_fields=["estado"])
        Evento.registrar(
            exp, usuario, "visita_verificada",
            f"Visita de campo verificada por {visita.tecnico.nombre}: {visita.get_resultado_display()} "
            f"({pol.superficie_ha} ha" + (f"; {', '.join(detalle_comp)}" if detalle_comp else "") + "). "
            f"Constancia {constancia.folio} emitida.",
            estado_destino=exp.estado,
            acuse=constancia,
            datos={
                "visita": visita.pk, "poligono": pol.pk, "resultado": resultado,
                "constancia": constancia.folio,
                "traslape_declarado_pct": float(traslape_decl) if traslape_decl is not None else None,
                "diferencia_superficie_pct": float(diff_pct) if diff_pct is not None else None,
            },
        )
    visita._constancia = constancia
    return visita


# ----------------------------------------------------------------------------- HU-1.4 validación
@dataclass
class RevisionEvaluada:
    revision: RevisionRequisito
    valida: bool
    motivo: str = ""


def evaluar_para_validacion(expediente):
    """Revisa cada requisito con las reglas (incluida la vigencia en refrendo)."""
    from convocatorias.documentos_formato import claves_generadas_sistema, claves_sin_archivo_registro

    resultado = []
    plazo = vigencia_refrendo(expediente)
    cl_prog = expediente.ejercicio.programa.clave
    claves_auto = claves_generadas_sistema(cl_prog) | claves_sin_archivo_registro(cl_prog)
    for r in revisiones_de_recepcion(expediente).select_related("requisito", "documento"):
        if r.estado == EstadoRevision.NO_APLICA:
            resultado.append(RevisionEvaluada(r, True, "No aplica"))
        elif r.estado != EstadoRevision.ENTREGADO:
            resultado.append(RevisionEvaluada(r, False, r.get_estado_display()))
        elif r.en_archivo_probosque:
            permite_siempre = formularios_dinamicos.permite_archivo_probosque_siempre(expediente.ejercicio, r.requisito)
            if permite_siempre:
                if r.fecha_documento:
                    resultado.append(RevisionEvaluada(
                        r, True, f"Documentación en archivo de PROBOSQUE ({r.fecha_documento:%d/%m/%Y})"))
                else:
                    resultado.append(RevisionEvaluada(
                        r, False, "Falta la fecha de la documentación en archivo de PROBOSQUE"))
            elif not expediente.es_refrendo or r.requisito.aplica_en_refrendo is not False:
                resultado.append(RevisionEvaluada(r, False, "Requisito que debe entregarse (no vale el archivo)"))
            elif documentacion_vigente(expediente, r.fecha_documento):
                resultado.append(RevisionEvaluada(
                    r, True, f"Refrendo: documentación de {r.fecha_documento:%d/%m/%Y}, vigente "
                             + (f"(hasta {plazo.texto_plazo})" if plazo else "(las reglas no fijan antigüedad)")))
            else:
                resultado.append(RevisionEvaluada(
                    r, False, f"Refrendo: documentación de {r.fecha_documento:%d/%m/%Y} con más de "
                              f"{plazo.texto_plazo if plazo else '—'}; no es válida"))
        elif not r.requisito.requiere_documento:
            resultado.append(RevisionEvaluada(r, True, "Cumple (condición sin documento)"))
        elif not r.documento_id and r.requisito.clave in claves_auto:
            resultado.append(RevisionEvaluada(r, True, "Generado por el sistema en el registro"))
        elif not r.documento_id:
            resultado.append(RevisionEvaluada(r, False, "Sin archivo digitalizado"))
        else:
            exts, _, _ = formularios_dinamicos.extensiones_para_requisito(expediente.ejercicio, r.requisito)
            from pathlib import Path
            ext = Path(r.documento.archivo.name).suffix.lower() if r.documento.archivo else ""
            if ext and ext not in exts:
                resultado.append(RevisionEvaluada(
                    r, False, f"Archivo con formato no permitido ({ext}); admitidos: {', '.join(exts)}"))
            else:
                resultado.append(RevisionEvaluada(r, True, "Entregado"))
    return resultado


@registra_usuario
def validar_expediente(usuario, expediente, faltantes_ids=(), observaciones="", observaciones_requisitos=None,
                       aceptaciones=None):
    """La Dirección valida el expediente o emite el aviso de faltantes con fecha límite.

    Cada requisito queda con su resultado y su observación (``ObservacionValidacion``):
    - los que no pasan la evaluación automática (por ejemplo, documentación de refrendo no vigente) son siempre
      faltantes; su observación es la que escriba la Dirección o, si no escribe nada, el motivo de la evaluación;
    - los que la Dirección señala como faltantes (``faltantes_ids``) deben llevar su observación: qué falta o por qué
      no es válido (ilegible, incompleto, no vigente…). Sin ella no se emite el aviso;
    - los válidos guardan la nota de la Dirección, si la escribió, o el resultado de la evaluación.
    ``observaciones_requisitos``: {id de la revisión: texto}. ``observaciones``: observación general del aviso.
    ``aceptaciones``: {id de la revisión: por qué se acepta la aclaración}. Una aclaración se acepta con su motivo; si el
    requisito vuelve a quedar como faltante, se rechaza con la observación nueva (U11, A5).
    """
    _exigir_unidad(usuario, TipoUnidad.DIRECCION)
    _exigir_acceso(usuario, expediente)
    notas = {int(k): (v or "").strip() for k, v in (observaciones_requisitos or {}).items()}
    evaluacion = evaluar_para_validacion(expediente)
    por_id = {e.revision.pk: e for e in evaluacion}
    resultado = {}   # pk -> (faltante, origen, observación)
    for e in evaluacion:
        if not e.valida:
            resultado[e.revision.pk] = (True, OrigenObservacion.REGLAS, notas.get(e.revision.pk) or e.motivo)
    sin_observacion = []
    for pk in faltantes_ids:
        pk = int(pk)
        if pk not in por_id or pk in resultado:
            continue
        if not notas.get(pk):
            sin_observacion.append(por_id[pk].revision.requisito.clave)
        resultado[pk] = (True, OrigenObservacion.DIRECCION, notas.get(pk, ""))
    if sin_observacion:
        raise ValidationError("Escriba la observación de cada requisito que señala como faltante (qué falta o por qué "
                              "no es válido): " + ", ".join(sin_observacion) + ".")
    respuestas = respuestas_por_resolver(expediente)
    motivos = {int(k): " ".join((v or "").split()) for k, v in (aceptaciones or {}).items()}
    sin_motivo = [r.observacion.revision.requisito.clave for pk, r in respuestas.items()
                  if r.tipo == TipoRespuesta.ACLARACION and pk not in resultado and not motivos.get(pk)]
    if sin_motivo:
        raise ValidationError("Escriba por qué acepta la aclaración de cada requisito, o márquelo como faltante: "
                              + ", ".join(sin_motivo) + ".")
    for e in evaluacion:
        if e.revision.pk not in resultado:
            # Paso 22 (Punto 23): en los requisitos válidos no se aceptan comentarios libres.
            resultado[e.revision.pk] = (False, "", "")
    faltantes = [pk for pk, (falta, _, _) in resultado.items() if falta]
    if not faltantes:
        if continuidad.antecedente_por_verificar(expediente):  # U51.b, A11
            raise ValidationError("Antes de validar, resuelva el folio anterior por verificar: si coincide, se reconoce "
                                  "como refrendo; si no, la solicitud sigue como nueva.")
        observaciones = ""
    else:
        observaciones = (observaciones or "").strip()
    detalle = [{"clave": e.revision.requisito.clave, "texto": e.revision.requisito.titulo,
                "estado": ("Faltante: " + resultado[e.revision.pk][2]) if resultado[e.revision.pk][0]
                          else ("Válido: " + e.motivo)}
               for e in evaluacion]
    ahora = timezone.now()

    def guardar_observaciones(val):
        for pk, resp in respuestas.items():
            falta, _, texto = resultado.get(pk, (False, "", ""))
            resp.resolucion = ResolucionRespuesta.RECHAZADA if falta else ResolucionRespuesta.ACEPTADA
            resp.motivo_resolucion = texto if falta else motivos.get(pk, "")
            resp.resuelta_por, resp.resuelta_en = usuario, ahora
            resp.save()
        for e in evaluacion:
            falta, origen, texto = resultado[e.revision.pk]
            ObservacionValidacion.objects.create(validacion=val, revision=e.revision, faltante=falta, origen=origen,
                                                 observacion=texto if falta else "")

    with transaction.atomic():
        if not faltantes:
            val = Validacion.objects.create(expediente=expediente, resultado=ResultadoValidacion.VALIDADO,
                                            usuario=usuario, fecha_hora=ahora, observaciones=observaciones,
                                            detalle=detalle)
            guardar_observaciones(val)
            acuse = emitir_acuse(expediente, "validacion", "Constancia de validación del expediente", usuario,
                                 [("Resultado", "Expediente validado: cumple los requisitos de las reglas"),
                                  ("Fecha y hora", fmt_fecha_hora(ahora)),
                                  ("Observaciones", observaciones or "—")],
                                 destinatario=expediente.delegacion.nombre, detalle=detalle,
                                 encabezado_detalle=["Clave", "Requisito", "Resultado y observación de la Dirección"])
            val.acuse = acuse
            val.save(update_fields=["acuse"])
            expediente.cambiar_estado("validada", usuario, tipo_evento="validacion", acuse=acuse,
                                      descripcion="Expediente validado por la Dirección.")
            return val
        venc = plazos.vencimiento(expediente, "faltantes_direccion", fecha_evento=ahora)
        if venc is None or (not venc.tiene_fecha and not venc.sin_plazo_en_reglas):
            raise ValidationError("Las reglas del programa no tienen un plazo calculable para los faltantes.")
        # PEG: las reglas no dan plazo para completar (R-18); el aviso sale sin fecha límite y lo dice.
        limite = venc.vencimiento
        texto_limite = f"{limite:%d/%m/%Y}" if limite else plazos.SIN_PLAZO
        texto_plazo = (f"{venc.texto_plazo} ({venc.fundamento})" if limite else
                       f"{plazos.SIN_PLAZO} ({venc.fundamento or venc.nota})")
        val = Validacion.objects.create(
            expediente=expediente, resultado=ResultadoValidacion.FALTANTES, usuario=usuario, fecha_hora=ahora,
            observaciones=observaciones, detalle=detalle, fecha_limite=limite, plazo_aplicado=texto_plazo[:300],
        )
        val.faltantes.set(faltantes)
        guardar_observaciones(val)
        # Uno por uno (no con update()) para que cada cambio quede en el historial de la revisión.
        for pk in faltantes:
            revision = por_id[pk].revision
            if revision.estado != EstadoRevision.FALTANTE:
                revision.estado = EstadoRevision.FALTANTE
                revision._change_reason = f"Aviso de faltantes: {resultado[pk][2]}"[:100]
                revision.save(update_fields=["estado"])
        acuse = emitir_acuse(
            expediente, "aviso_faltantes", "Aviso de faltantes", usuario,
            [("Fecha y hora del aviso", fmt_fecha_hora(ahora)),
             ("Fecha límite para entregar", texto_limite),
             ("Plazo aplicado", texto_plazo),
             ("Conducto", f"Por conducto de {expediente.delegacion.nombre}"),
             ("Requisitos faltantes", str(len(faltantes))),
             ("Observaciones generales", observaciones or "—")],
            destinatario=f"{expediente.solicitante.nombre}, por conducto de {expediente.delegacion.nombre}",
            detalle=[{"clave": d["clave"], "texto": d["texto"], "estado": d["estado"].removeprefix("Faltante: ")}
                     for d in detalle if d["estado"].startswith("Faltante")],
            encabezado_detalle=["Clave", "Requisito", "Observación de la Dirección (qué falta o por qué no es válido)"],
        )
        val.acuse = acuse
        val.notificacion = notificaciones.emitir_notificacion(
            expediente, TipoNotificacion.FALTANTES, "Aviso de faltantes", usuario, acuse_envio=acuse, fecha_hora=ahora,
            datos={"validacion": val.pk, "fecha_limite": limite.isoformat() if limite else None},
        )
        val.save(update_fields=["acuse", "notificacion"])
        expediente.cambiar_estado("faltantes", usuario, tipo_evento="aviso_faltantes", acuse=acuse,
                                  descripcion=f"Aviso de faltantes ({len(faltantes)}) con fecha límite {texto_limite}.",
                                  datos={"fecha_limite": limite.isoformat() if limite else None,
                                         "faltantes": {por_id[pk].revision.requisito.clave: resultado[pk][2]
                                                       for pk in faltantes}})
    return val


def observaciones_del_aviso(validacion):
    """Faltantes de un aviso con la observación de la Dirección: [(revisión, observación)]."""
    return [(o.revision, o.observacion) for o in
            validacion.observaciones_requisitos.filter(faltante=True).select_related("revision__requisito")]


def aviso_vigente(expediente):
    return expediente.validaciones.filter(resultado=ResultadoValidacion.FALTANTES).first()


@registra_usuario
def registrar_notificacion(usuario, validacion, medio=MedioNotificacion.PERSONAL, fecha_hora=None, enviar_correo=False):
    """La Delegación registra que notificó el aviso de faltantes a la persona solicitante (servicio general del núcleo,
    ``nucleo.notificaciones``)."""
    exp = validacion.expediente
    _exigir_unidad(usuario, TipoUnidad.DELEGACION)
    _exigir_acceso(usuario, exp)
    if validacion.notificado_en:
        raise ValidationError("El aviso ya se notificó.")
    if validacion.notificacion is None:
        raise ValidationError("El aviso no tiene notificación pendiente.")
    return notificaciones.registrar_notificacion(
        usuario, validacion.notificacion, medio=medio, fecha_hora=fecha_hora,
        titulo_acuse="Acuse de notificación del aviso de faltantes",
        renglones=[("Fecha límite para entregar", f"{validacion.fecha_limite:%d/%m/%Y}" if validacion.fecha_limite
                    else plazos.SIN_PLAZO)],
        detalle=[{"clave": r.requisito.clave, "texto": r.requisito.titulo, "estado": obs}
                 for r, obs in observaciones_del_aviso(validacion)],
        encabezado_detalle=["Clave", "Requisito", "Observación de la Dirección"],
        descripcion="Aviso de faltantes notificado a la persona solicitante.", enviar_correo=enviar_correo,
    )


def plazo_recepcion(expediente):
    """Fecha límite para completar la documentación en la Delegación (desde la recepción, con tope)."""
    venc = plazos.vencimiento(expediente, "faltantes_ventanilla")
    return venc.vencimiento if venc else None
