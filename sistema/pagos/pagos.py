"""HU-5.2 · Pago de la ministración.

- ``revisar_solicitud``: Administración y Finanzas revisa la solicitud del área responsable y la **acepta** (si sus soportes siguen
  completos) o la **devuelve** con observaciones (el expediente vuelve a ``contratada`` y el área la corrige y la reenvía).
- ``registrar_pago``: el pago por transferencia (o depósito al Guardabosque, PEG) con referencia, fecha y un importe igual al
  solicitado; el cheque solo como caso excepcional, con su motivo. Siempre cuelga de una solicitud aceptada y no se paga dos veces la
  misma ministración. Deja acuse, el estado ``pagada`` y el aviso de pago a la persona por conducto de la Delegación.
- ``remitir_a_fiduciaria`` (PSAHEM): quién remite lo deciden las ROP. El pago se solicita a la Fiduciaria **a través de la Secretaría
  Técnica del Comité Técnico**, en un máximo de 5 días hábiles desde que recibe la solicitud del área (10.1 fr. X, líneas 2290 a
  2292); Administración y Finanzas es la responsable de los recursos y de que lo solicitado esté comprobado (10.1 fr. XIV, líneas
  2321 a 2323), así que acepta la solicitud y la Secretaría Técnica la remite. La remisión deja fecha y hora, acuse, el hito
  ``remision_fiduciaria`` y si se hizo dentro del plazo (R-16).
"""
from datetime import date
from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Q
from django.template.loader import render_to_string
from django.utils import timezone

from dictamen.comun import exigir_acceso, exigir_unidad
from nucleo import montos, plazos
from nucleo.acuses import _pdf, emitir_acuse
from nucleo.models import Evento, TipoNotificacion, TipoUnidad
from nucleo.notificaciones import emitir_notificacion

from . import solicitudes
from .models import (
    EstadoSolicitud, Pago, ResultadoRevision, RevisionSolicitud, SolicitudPago, TipoPagoRegistrado,
)
from nucleo.trazabilidad import registra_usuario

USO_REMISION = "instruccion_pago_fiduciaria"


def es_fiduciaria(expediente):
    """PSAHEM: el pago lo emite la Fiduciaria con cheque (HU-5.3), no Administración y Finanzas."""
    return solicitudes.tipo_pago(expediente) == "cheque_fiduciaria"


def tipos_de_pago(expediente):
    """Formas de pago que puede registrar Administración y Finanzas: la del programa y, siempre, el cheque excepcional."""
    propio = solicitudes.tipo_pago(expediente)
    return [] if es_fiduciaria(expediente) else [propio, TipoPagoRegistrado.CHEQUE_EXCEPCIONAL.value]


def _fmt(valor):
    return f"{timezone.localtime(valor):%d/%m/%Y %H:%M:%S} h"


def _recargar(solicitud, bloquear=False):
    qs = SolicitudPago.objects
    if bloquear:
        qs = qs.select_for_update(of=("self",))
    s = qs.select_related("expediente__ejercicio__programa", "expediente__estado",
                          "expediente__solicitante").get(pk=solicitud.pk)
    s.expediente.refresh_from_db()
    return s


# ----------------------------------------------------------------------------- consultas
def _visibles(usuario, estado):
    return [s for s in solicitudes.solicitudes_visibles(usuario).filter(estado=estado).order_by("enviada_en", "id")]


def por_revisar(usuario):
    """Solicitudes enviadas que Administración y Finanzas aún no revisa."""
    return _visibles(usuario, EstadoSolicitud.ENVIADA) if usuario.tipo_unidad == TipoUnidad.ADMIN_FINANZAS else []


def por_pagar(usuario):
    """Solicitudes aceptadas que Administración y Finanzas paga (todas menos PSAHEM, que paga la Fiduciaria con cheque)."""
    if usuario.tipo_unidad != TipoUnidad.ADMIN_FINANZAS:
        return []
    return [s for s in _visibles(usuario, EstadoSolicitud.ACEPTADA) if not es_fiduciaria(s.expediente)]


def por_remitir(usuario):
    """PSAHEM: solicitudes aceptadas que la Secretaría Técnica aún no solicita a la Fiduciaria."""
    if usuario.tipo_unidad != TipoUnidad.SECRETARIA_COMITE:
        return []
    return [s for s in _visibles(usuario, EstadoSolicitud.ACEPTADA) if es_fiduciaria(s.expediente)]


def en_revision_psa(usuario):
    """PSAHEM: solicitudes que la Secretaría Técnica recibió del área y Administración y Finanzas aún revisa."""
    if usuario.tipo_unidad != TipoUnidad.SECRETARIA_COMITE:
        return []
    return [s for s in _visibles(usuario, EstadoSolicitud.ENVIADA) if es_fiduciaria(s.expediente)]


# ----------------------------------------------------------------------------- revisión
@registra_usuario
def revisar_solicitud(usuario, solicitud, resultado, observaciones="", momento=None):
    """Administración y Finanzas acepta la solicitud o la devuelve al área responsable con observaciones."""
    exigir_unidad(usuario, TipoUnidad.ADMIN_FINANZAS)
    if resultado not in ResultadoRevision.values:
        raise ValidationError("Indique si la solicitud se acepta o se devuelve.")
    observaciones = (observaciones or "").strip()
    with transaction.atomic():
        solicitud = _recargar(solicitud, bloquear=True)
        exp = solicitud.expediente
        exigir_acceso(usuario, exp)
        if solicitud.estado != EstadoSolicitud.ENVIADA:
            raise ValidationError(f"La solicitud {solicitud.folio} está «{solicitud.get_estado_display().lower()}»: "
                                  "solo se revisa una solicitud enviada.")
        if resultado == ResultadoRevision.DEVUELTA and not observaciones:
            raise ValidationError("Al devolver la solicitud indique las observaciones para el área responsable.")
        lista = solicitudes.soportes(exp, solicitud.ministracion)
        faltan = solicitudes.faltantes(lista)
        if resultado == ResultadoRevision.ACEPTADA:
            if faltan:
                raise ValidationError("No se acepta la solicitud: falta " + "; ".join(s["nombre"] for s in faltan)
                                      + ". Devuélvala con observaciones.")
            esperado = next((m for m in montos.monto_aprobado(exp).ministraciones
                             if m.numero == solicitud.ministracion), None)
            if esperado is None:
                raise ValidationError("La ministración no corresponde al esquema actual. Devuelva la solicitud.")
            if esperado.importe != solicitud.importe:
                raise ValidationError(f"El importe de la solicitud (${solicitud.importe:,.2f}) no es el de la ministración "
                                      f"aprobada (${esperado.importe:,.2f}): devuélvala.")
        ahora = momento or timezone.now()
        titulo = "aceptada" if resultado == ResultadoRevision.ACEPTADA else "devuelta"
        revision = RevisionSolicitud(solicitud=solicitud, resultado=resultado, envio=solicitud.envios,
                                     observaciones=observaciones, revisada_por=usuario, revisada_en=ahora)
        renglones = [("Solicitud de pago", solicitud.folio), ("Expediente", exp.folio),
                     ("Persona beneficiaria", exp.beneficiaria.nombre),
                     *([("Núcleo agrario", exp.solicitante.nombre)] if exp.persona_beneficiaria_id else []),
                     ("Ministración", f"{solicitud.ministracion} (${solicitud.importe:,.2f})"),
                     ("Resultado de la revisión", ResultadoRevision(resultado).label),
                     ("Fecha y hora", _fmt(ahora)), ("Revisa", usuario.unidad.nombre)]
        if observaciones:
            renglones.append(("Observaciones", observaciones))
        acuse = emitir_acuse(exp, f"revision_solicitud_pago", f"Solicitud de pago {solicitud.folio} {titulo}", usuario,
                             renglones, destinatario=solicitud.enviada_por.unidad.nombre if solicitud.enviada_por else "")
        revision.acuse = acuse
        revision.save()
        if resultado == ResultadoRevision.ACEPTADA:
            solicitud.estado = EstadoSolicitud.ACEPTADA
            solicitud.save(update_fields=["estado"])
            Evento.registrar(exp, usuario, "solicitud_pago_aceptada",
                             f"Solicitud de pago {solicitud.folio} aceptada por Administración y Finanzas.", acuse=acuse,
                             datos={"solicitud": solicitud.pk})
        else:
            solicitud.estado = EstadoSolicitud.DEVUELTA
            solicitud.save(update_fields=["estado"])
            exp.cambiar_estado("contratada", usuario, motivo=observaciones, tipo_evento="solicitud_pago_devuelta",
                               acuse=acuse, descripcion=f"Solicitud de pago {solicitud.folio} devuelta al área responsable: "
                                                        f"{observaciones}", datos={"solicitud": solicitud.pk})
    return revision


# ----------------------------------------------------------------------------- pago
@registra_usuario
def registrar_pago(usuario, solicitud, referencia, fecha_pago, importe=None, tipo=None, motivo_cheque="", momento=None):
    """Administración y Finanzas registra el pago de una solicitud aceptada (transferencia; cheque solo excepcional)."""
    exigir_unidad(usuario, TipoUnidad.ADMIN_FINANZAS)
    referencia, motivo_cheque = (referencia or "").strip(), (motivo_cheque or "").strip()
    with transaction.atomic():
        solicitud = _recargar(solicitud, bloquear=True)
        exp = solicitud.expediente
        exigir_acceso(usuario, exp)
        if es_fiduciaria(exp):
            raise ValidationError("En PSAHEM el pago lo emite la Fiduciaria con cheque: la Secretaría Técnica del Comité Técnico "
                                  "se lo solicita y la Delegación lo entrega (HU-5.3).")
        if hasattr(solicitud, "pago"):
            raise ValidationError(f"La ministración {solicitud.ministracion} ya se pagó (pago del "
                                  f"{solicitud.pago.fecha_pago:%d/%m/%Y}): no se paga dos veces.")
        if solicitud.estado != EstadoSolicitud.ACEPTADA:
            raise ValidationError(f"La solicitud {solicitud.folio} está «{solicitud.get_estado_display().lower()}»: "
                                  "solo se paga una solicitud aceptada por Administración y Finanzas.")
        tipo = tipo or solicitudes.tipo_pago(exp)
        if tipo not in tipos_de_pago(exp):
            raise ValidationError("Forma de pago no válida para este programa: "
                                  + ", ".join(solicitudes.nombre_tipo_pago(t) for t in tipos_de_pago(exp)) + ".")
        if tipo == TipoPagoRegistrado.CHEQUE_EXCEPCIONAL and not motivo_cheque:
            raise ValidationError("El cheque es un caso excepcional: indique el motivo.")
        if not referencia:
            raise ValidationError("Indique la referencia del pago (de la transferencia o depósito, o el número de cheque).")
        importe = solicitud.importe if importe in (None, "") else Decimal(importe)
        if importe != solicitud.importe:
            raise ValidationError(f"El importe pagado (${importe:,.2f}) debe ser igual al solicitado (${solicitud.importe:,.2f}).")
        ahora = momento or timezone.now()
        hoy = timezone.localtime(ahora).date()
        if fecha_pago is None:
            raise ValidationError("Indique la fecha del pago.")
        if fecha_pago > hoy and not plazos.modo_atemporal_activo():
            raise ValidationError("La fecha del pago no puede ser futura.")
        if fecha_pago < timezone.localtime(solicitud.enviada_en).date() and not plazos.modo_atemporal_activo():
            raise ValidationError("El pago no puede ser anterior al envío de la solicitud "
                                  f"({timezone.localtime(solicitud.enviada_en):%d/%m/%Y}).")
        aceptacion = solicitud.revisiones.filter(resultado=ResultadoRevision.ACEPTADA).order_by("-revisada_en").first()
        if (not plazos.modo_atemporal_activo()
                and aceptacion is not None and fecha_pago < timezone.localtime(aceptacion.revisada_en).date()):
            raise ValidationError("El pago no puede ser anterior a la aceptación de la solicitud "
                                  f"({timezone.localtime(aceptacion.revisada_en):%d/%m/%Y}).")
        from ejecucion import reportes as mod_reportes

        cubiertos = solicitudes.periodos_cubiertos(exp, solicitud.ministracion)
        periodo = cubiertos[0] if len(cubiertos) == 1 else ""
        reporte = mod_reportes.reporte_vigente(exp, periodo) if periodo else None
        if mod_reportes.config(exp):
            vigente = next((m for m in montos.monto_aprobado(exp).ministraciones
                            if m.numero == solicitud.ministracion), None)
            if not vigente or vigente.importe != importe:
                raise ValidationError("La solicitud no coincide con las ministraciones vigentes. Revise el monto.")
            cumple, detalle, *_ = mod_reportes.fuente_evaluacion(exp, solicitud.ministracion)
            if not cumple:
                raise ValidationError(detalle)
        pago = Pago(solicitud=solicitud, importe=importe, tipo=tipo,
                    referencia=referencia, fecha_pago=fecha_pago, motivo_cheque=motivo_cheque, registrado_por=usuario,
                    registrado_en=ahora, periodo=periodo, reporte=reporte)
        pago.save()
        renglones = [("Solicitud de pago", solicitud.folio), ("Expediente", exp.folio),
                     ("Persona beneficiaria", exp.beneficiaria.nombre),
                     *([("Núcleo agrario", exp.solicitante.nombre)] if exp.persona_beneficiaria_id else []),
                     ("Ministración", f"{solicitud.ministracion} ({solicitud.porcentaje:g} %)"),
                     *([("Periodos cubiertos", ", ".join(cubiertos))] if cubiertos else []),
                     ("Importe pagado", f"${importe:,.2f}"), ("Forma de pago", solicitudes.nombre_tipo_pago(tipo)),
                     ("Referencia", referencia), ("Fecha del pago", f"{fecha_pago:%d/%m/%Y}"),
                     ("Registrado", _fmt(ahora)), ("Registra", usuario.unidad.nombre)]
        if motivo_cheque:
            renglones.append(("Motivo del cheque (caso excepcional)", motivo_cheque))
        pago.acuse = emitir_acuse(exp, "pago_ministracion", f"Pago de la ministración {solicitud.ministracion} de {exp.folio}",
                                  usuario, renglones, destinatario=exp.beneficiaria.nombre)
        pago.save(update_fields=["acuse"])
        solicitud.estado = EstadoSolicitud.PAGADA
        solicitud.save(update_fields=["estado"])
        plazos.registrar_hito(exp, "pago_ministracion", usuario, ahora, referencia=solicitud.folio,
                              datos={"pago": pago.pk, "ministracion": solicitud.ministracion})
        exp.cambiar_estado("pagada", usuario, tipo_evento="pago_ministracion", acuse=pago.acuse,
                           descripcion=f"Ministración {solicitud.ministracion} pagada (${importe:,.2f}, "
                                       f"{solicitudes.nombre_tipo_pago(tipo).lower()}, referencia {referencia}) el "
                                       f"{fecha_pago:%d/%m/%Y}", datos={"pago": pago.pk, "solicitud": solicitud.pk})
        pago.aviso = emitir_notificacion(
            exp, TipoNotificacion.PAGO, f"Pago de su ministración {solicitud.ministracion} ({exp.programa.nombre})", usuario,
            destinatario=exp.beneficiaria, acuse_envio=pago.acuse, observaciones=f"Importe ${importe:,.2f}; {solicitudes.nombre_tipo_pago(tipo).lower()}; "
                                                  f"fecha {fecha_pago:%d/%m/%Y}.", datos={"pago": pago.pk})
        pago.save(update_fields=["aviso"])
    return pago


# ----------------------------------------------------------------------------- PSAHEM: remisión a la Fiduciaria
@registra_usuario
def remitir_a_fiduciaria(usuario, solicitud, oficio="", observaciones="", momento=None):
    """PSAHEM: la Secretaría Técnica del Comité Técnico solicita el pago a la Fiduciaria (fecha y hora, acuse y plazo)."""
    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    with transaction.atomic():
        solicitud = _recargar(solicitud, bloquear=True)
        exp = solicitud.expediente
        exigir_acceso(usuario, exp)
        if not es_fiduciaria(exp):
            raise ValidationError(f"{exp.programa.nombre} no paga por la Fiduciaria: solo PSAHEM (ROP PSAHEM 10.1 fr. X).")
        if solicitud.remision is not None:
            raise ValidationError(f"La ministración {solicitud.ministracion} ya se remitió a la Fiduciaria "
                                  f"el {timezone.localtime(solicitud.remision.remitida_en):%d/%m/%Y}.")
        if solicitud.estado == EstadoSolicitud.ENVIADA:
            raise ValidationError("Administración y Finanzas todavía no acepta la solicitud: no se remite lo que no está comprobado.")
        if solicitud.estado != EstadoSolicitud.ACEPTADA:
            raise ValidationError(f"La solicitud {solicitud.folio} está «{solicitud.get_estado_display().lower()}»: solo se "
                                  "remite una solicitud aceptada por Administración y Finanzas.")
        ahora = momento or timezone.now()
        if momento is None and ahora < solicitud.enviada_en:   # P-206: sin hora capturada, «ahora» nunca queda antes del paso anterior (el reloj del equipo puede atrasarse)
            ahora = solicitud.enviada_en
        if ahora < solicitud.enviada_en and not plazos.modo_atemporal_activo():
            raise ValidationError("La remisión no puede ser anterior al envío de la solicitud.")
        venc = plazos.vencimiento(exp, USO_REMISION, fecha_evento=solicitud.enviada_en)
        vence = venc.vencimiento if venc is not None else None
        en_plazo = vence is None or timezone.localtime(ahora).date() <= vence
        remision = Pago(
            solicitud=solicitud, importe=solicitud.importe, tipo=TipoPagoRegistrado.CHEQUE_FIDUCIARIA,
            remitida_por=usuario, remitida_en=ahora, recibida_en=solicitud.enviada_en, vence_remision=vence,
            en_plazo=en_plazo, oficio_remision=(oficio or "").strip(), observaciones_remision=(observaciones or "").strip())
        remision.save()
        renglones = [("Solicitud de pago", solicitud.folio), ("Expediente", exp.folio),
                     ("Persona beneficiaria", exp.beneficiaria.nombre),
                     ("Ministración", f"{solicitud.ministracion} ({solicitud.porcentaje:g} %)"),
                     ("Importe", f"${solicitud.importe:,.2f}"),
                     ("Solicitud del área recibida", _fmt(solicitud.enviada_en)),
                     ("Plazo de la Secretaría Técnica", f"5 días hábiles, hasta el {vence:%d/%m/%Y}" if vence else "—"),
                     ("Fecha y hora de la remisión a la Fiduciaria", _fmt(ahora)),
                     ("Situación", "En plazo" if en_plazo else "Fuera de plazo"), ("Remite", usuario.unidad.nombre)]
        if remision.oficio:
            renglones.append(("Oficio", remision.oficio))
        if remision.observaciones:
            renglones.append(("Observaciones", remision.observaciones))
        remision.acuse = emitir_acuse(exp, "remision_fiduciaria", f"Remisión a la Fiduciaria de {solicitud.folio}", usuario,
                                      renglones, destinatario="Fiduciaria del FIPASAHEM",
                                      nota="ROP PSAHEM 10.1 fr. X (líneas 2290 a 2292) y fr. XIV (líneas 2321 a 2323).")
        remision.save(update_fields=["acuse"])
        solicitud.estado = EstadoSolicitud.REMITIDA
        solicitud.save(update_fields=["estado"])
        plazos.registrar_hito(exp, "remision_fiduciaria", usuario, ahora, referencia=solicitud.folio,
                              datos={"remision": remision.pk, "ministracion": solicitud.ministracion, "en_plazo": en_plazo})
        exp.cambiar_estado("remitida_fiduciaria", usuario, tipo_evento="remision_fiduciaria", acuse=remision.acuse,
                           descripcion=f"Pago de la ministración {solicitud.ministracion} solicitado a la Fiduciaria el "
                                       f"{timezone.localtime(ahora):%d/%m/%Y %H:%M} h ({'en plazo' if en_plazo else 'fuera de plazo'}).",
                           datos={"remision": remision.pk, "solicitud": solicitud.pk})
    return remision


def revisar_remisiones(hoy):
    """``manage.py revisar_plazos``: señala (una vez, en la bitácora) las solicitudes de PSAHEM cuyos 5 días hábiles para
    solicitar el pago a la Fiduciaria ya vencieron sin remisión."""
    senaladas = 0
    pendientes = SolicitudPago.objects.filter(
        estado__in=(EstadoSolicitud.ENVIADA, EstadoSolicitud.ACEPTADA),
    ).filter(Q(pago__isnull=True) | Q(pago__remitida_en__isnull=True)).select_related(
        "expediente__ejercicio__programa", "expediente__estado")
    for sol in pendientes:
        if not es_fiduciaria(sol.expediente):
            continue
        venc = solicitudes.plazo_remision(sol)
        if venc is None or not venc.tiene_fecha or hoy <= venc.vencimiento:
            continue
        if Evento.objects.filter(expediente=sol.expediente, tipo="remision_vencida", datos__solicitud=sol.pk).exists():
            continue
        Evento.registrar(sol.expediente, None, "remision_vencida",
                         f"Venció el {venc.vencimiento:%d/%m/%Y} el plazo de 5 días hábiles de la Secretaría Técnica para "
                         f"solicitar a la Fiduciaria el pago de la ministración {sol.ministracion} ({sol.folio}).",
                         datos={"solicitud": sol.pk})
        senaladas += 1
    return senaladas


# ----------------------------------------------------------------------------- PEG · recepción y verificación de pago
def _generar_pdf_acuse_recepcion(pago, usuario, fecha_rec, observaciones, ahora):
    exp = pago.expediente
    renglones = [
        ("Programa", str(exp.ejercicio)),
        ("Expediente", exp.folio),
        ("Persona beneficiaria", exp.beneficiaria.nombre),
        *([("Núcleo agrario", exp.solicitante.nombre)] if exp.persona_beneficiaria_id else []),
        ("Ministración", f"{pago.ministracion}" + (f" · periodo {pago.periodo}" if pago.periodo else "")),
        ("Importe recibido", f"${pago.importe:,.2f}"),
        ("Referencia del depósito", pago.referencia or "—"),
        ("Fecha del depósito", f"{pago.fecha_pago:%d/%m/%Y}" if pago.fecha_pago else "—"),
        ("Fecha de recepción confirmada", f"{fecha_rec:%d/%m/%Y}"),
        ("Confirma", f"{usuario.get_full_name() or usuario.username} ({_fmt(ahora)})"),
    ]
    if observaciones:
        renglones.append(("Observaciones", observaciones))
    from nucleo import firmas_graficas

    fecha_local = timezone.localtime(ahora)
    titulo_doc = f"Acuse de recibo del depósito · Ministración {pago.ministracion}"
    folio_doc = f"REC-{exp.folio}-M{pago.ministracion}"
    beneficiaria_nombre = exp.beneficiaria.nombre
    firmas_formato = [
        firmas_graficas.bloque_firma(
            beneficiaria_nombre,
            "Persona Guardabosque" if exp.programa.clave == "PEG" else "Persona beneficiaria",
            firmado=True,
            fecha=fecha_local,
        ),
        firmas_graficas.bloque_firma(
            exp.delegacion.nombre,
            "Recepción · PROBOSQUE",
            unidad=exp.delegacion.nombre,
            firmado=True,
            fecha=fecha_local,
            con_sello=True,
        ),
    ]
    html = render_to_string("documentos/formato_estandar_pdf.html", {
        "exp": exp,
        "titulo_doc": titulo_doc,
        "folio_solicitud": exp.folio,
        "folio_documento": folio_doc,
        "unidad_emisora": exp.delegacion.nombre,
        "fecha_local": fecha_local,
        "renglones": renglones,
        "secciones": [],
        "nota": "Constancia de recepción del depósito registrada en el sistema (ROP PEG 10.1 fr. XV).",
        "leyenda_version_sistema": "Versión del sistema (constancia de recepción del depósito)",
        "clave_formato": "ACUSE-DEPOSITO-ESTANDAR",
        "version_sistema": True,
        "firmado": True,
        "firmas_formato": firmas_formato,
    })
    pdf_bytes = _pdf(html)
    return ContentFile(pdf_bytes, name=f"acuse_deposito_{pago.periodo or f'm{pago.ministracion}'}.pdf")


@registra_usuario
def confirmar_recepcion_pago(usuario, pago, archivo=None, fecha_recepcion=None, observaciones="", medio="portal",
                             momento=None):
    """Registra que el Guardabosques (portal) o la Delegación/Finanzas (ventanilla) recibió el depósito y crea/liga
    ``Comprobacion(tipo='acuse_deposito')`` con su ``Acuse``."""
    from ejecucion import comprobaciones
    from ejecucion.models import Comprobacion, MedioEnvio
    from portal import cuentas

    ahora = momento or timezone.now()
    hoy = timezone.localtime(ahora).date()
    observaciones = (observaciones or "").strip()
    if isinstance(fecha_recepcion, str) and fecha_recepcion:
        fecha_recepcion = date.fromisoformat(fecha_recepcion)
    with transaction.atomic():
        pago = Pago.objects.select_for_update(of=("self",)).select_related(
            "solicitud__expediente__ejercicio__programa", "solicitud__expediente__solicitante",
            "solicitud__expediente__persona_beneficiaria", "solicitud__expediente__delegacion",
            "acuse_recepcion",
        ).get(pk=pago.pk)
        exp = pago.expediente
        if not pago.es_pago_directo:
            raise ValidationError("El pago todavía no se ha registrado como enviado.")
        es_portal = cuentas.es_externo(usuario)
        if es_portal:
            if not cuentas.expedientes_de(usuario).filter(pk=exp.pk).exists():
                raise PermissionDenied("Solo puede confirmar pagos de sus propios expedientes.")
            medio_real = MedioEnvio.PORTAL
        elif usuario.tipo_unidad == TipoUnidad.DELEGACION and usuario.unidad_id == exp.delegacion_id:
            medio_real = MedioEnvio.VENTANILLA
        elif usuario.tipo_unidad == TipoUnidad.ADMIN_FINANZAS:
            medio_real = MedioEnvio.VENTANILLA
        else:
            raise PermissionDenied("Solo la persona beneficiaria, la Delegación del expediente o Administración y "
                                   "Finanzas pueden confirmar la recepción del pago.")
        if pago.recepcion_estado == "verificado":
            raise ValidationError("La recepción de este pago ya fue verificada.")
        if pago.recepcion_estado == "recibido_por_verificar":
            raise ValidationError("La recepción de este pago ya se confirmó y está pendiente de verificación.")
        fecha_rec = fecha_recepcion or pago.fecha_pago or hoy
        if fecha_rec > hoy and not plazos.modo_atemporal_activo():
            raise ValidationError("La fecha de recepción no puede ser futura.")
        if pago.fecha_pago and fecha_rec < pago.fecha_pago and not plazos.modo_atemporal_activo():
            raise ValidationError(f"La fecha de recepción no puede ser anterior a la fecha del pago "
                                  f"({pago.fecha_pago:%d/%m/%Y}).")

        if archivo is None or not getattr(archivo, "name", ""):
            archivo_envio = _generar_pdf_acuse_recepcion(pago, usuario, fecha_rec, observaciones, ahora)
        else:
            archivo_envio = archivo

        desc = observaciones or f"Acuse de recibo del depósito de la ministración {pago.ministracion}" + (
            f" ({pago.periodo})" if pago.periodo else ""
        )
        if usuario.tipo_unidad == TipoUnidad.ADMIN_FINANZAS:
            import hashlib

            contenido, nombre_arch = comprobaciones._leer_archivo(archivo_envio)
            t = comprobaciones.tipo_de_envio(exp, "acuse_deposito")
            comp = Comprobacion(
                expediente=exp, tipo="acuse_deposito", nombre=t["nombre"][:200],
                fundamento=t.get("fundamento", "")[:400], medio=medio_real, enviada_en=ahora,
                enviada_por=usuario, persona_entrega=exp.beneficiaria.nombre[:250], recibida_por=usuario,
                descripcion=desc, fecha_hecho=fecha_rec, periodo="", plazo_uso="",
                estado_al_enviar=exp.estado.clave,
            )
            if contenido is not None:
                comp.huella = hashlib.sha256(contenido).hexdigest()
                comp.archivo.save(f"acuse_deposito_{nombre_arch}", ContentFile(contenido), save=False)
            comp.save()
            comprobaciones.calificar_plazo(comp, exp, t, hoy)
            comp.acuse = comprobaciones._acuse(comp, exp, t, usuario, False, exp.beneficiaria.nombre, "", ahora)
            comp.save()
        else:
            comp = comprobaciones.registrar_envio(
                usuario, exp, "acuse_deposito", archivo=archivo_envio, descripcion=desc,
                fecha_hecho=fecha_rec, momento=ahora,
            )

        pago.recepcion_confirmada_en = ahora
        pago.recepcion_confirmada_por = usuario
        pago.acuse_recepcion = comp
        pago.recepcion_verificada_en = None
        pago.recepcion_verificada_por = None
        pago.save(update_fields=[
            "recepcion_confirmada_en", "recepcion_confirmada_por", "acuse_recepcion",
            "recepcion_verificada_en", "recepcion_verificada_por",
        ])
        Evento.registrar(
            exp, None if es_portal else usuario, "recepcion_pago_confirmada",
            f"Recepción del pago de la ministración {pago.ministracion}"
            + (f" ({pago.periodo})" if pago.periodo else "")
            + f" confirmada el {fecha_rec:%d/%m/%Y} (acuse {comp.acuse.folio if comp.acuse else '—'}).",
            acuse=comp.acuse, datos={"pago": pago.pk, "comprobacion": comp.pk, "medio": medio_real},
        )
    return pago


@registra_usuario
def verificar_recepcion_pago(usuario, pago, resultado="revisado", observaciones="", momento=None):
    """Delegación o Administración y Finanzas verifica el acuse de recibo del pago (ROP PEG 10.1 fr. XV) y lo marca
    como verificado o devuelto/observado si falta firma o hay inconsistencia."""
    from ejecucion.models import ResultadoRevision as RevComprobacion

    if usuario.tipo_unidad not in (TipoUnidad.DELEGACION, TipoUnidad.ADMIN_FINANZAS):
        raise PermissionDenied("Solo la Delegación del expediente o Administración y Finanzas verifican la recepción del pago.")
    if resultado not in RevComprobacion.values:
        raise ValidationError("Indique el resultado de la verificación (revisado, con observaciones o devuelto).")
    observaciones = (observaciones or "").strip()
    if resultado == RevComprobacion.DEVUELTO and not observaciones:
        raise ValidationError("Indique el motivo al devolver/observar el acuse de recepción.")
    ahora = momento or timezone.now()
    with transaction.atomic():
        pago = Pago.objects.select_for_update(of=("self",)).select_related(
            "solicitud__expediente__delegacion", "solicitud__expediente__persona_beneficiaria",
            "solicitud__expediente__solicitante", "acuse_recepcion",
        ).get(pk=pago.pk)
        exp = pago.expediente
        if usuario.tipo_unidad == TipoUnidad.DELEGACION and usuario.unidad_id != exp.delegacion_id:
            raise PermissionDenied("Solo la Delegación del expediente puede verificar la recepción de este pago.")
        if not pago.es_pago_directo or pago.recepcion_confirmada_en is None:
            raise ValidationError("Primero debe confirmarse la recepción del pago antes de verificarla.")
        comp = pago.acuse_recepcion
        if comp is not None:
            comp.revision_resultado = resultado
            comp.revision_observaciones = "" if resultado == RevComprobacion.REVISADO else observaciones
            comp.revision_unidad = usuario.unidad
            comp.revisada_por = usuario
            comp.revisada_en = ahora
            comp.save(update_fields=[
                "revision_resultado", "revision_observaciones", "revision_unidad", "revisada_por", "revisada_en",
            ])
        if resultado == RevComprobacion.DEVUELTO:
            pago.recepcion_verificada_en = None
            pago.recepcion_verificada_por = None
            pago.save(update_fields=["recepcion_verificada_en", "recepcion_verificada_por"])
            emitir_notificacion(
                exp, "otro", f"Acuse de recepción del pago {pago.solicitud.folio} devuelto para corregir", usuario,
                observaciones=observaciones, destinatario=exp.beneficiaria,
                renglones=[("Ministración", f"{pago.ministracion}" + (f" ({pago.periodo})" if pago.periodo else "")),
                           ("Observaciones", observaciones),
                           ("Qué hacer", "Suba nuevamente el acuse de recibo del depósito firmado en el portal o en la Delegación.")],
            )
            desc_ev = (f"Acuse de recepción del pago de la ministración {pago.ministracion} observado/devuelto por "
                       f"{usuario.unidad.nombre}: {observaciones}")
        else:
            pago.recepcion_verificada_en = ahora
            pago.recepcion_verificada_por = usuario
            pago.save(update_fields=["recepcion_verificada_en", "recepcion_verificada_por"])
            desc_ev = (f"Recepción del pago de la ministración {pago.ministracion} verificada por "
                       f"{usuario.unidad.nombre} ({RevComprobacion(resultado).label.lower()}).")
        Evento.registrar(
            exp, usuario, "recepcion_pago_verificada", desc_ev,
            acuse=comp.acuse if comp else None,
            datos={"pago": pago.pk, "resultado": resultado, "comprobacion": comp.pk if comp else None},
        )
    return pago


def resumen_mensual_peg(expediente, hoy=None):
    """Tabla de los meses contratados en PEG (reporte, acuse de reporte, evaluación/CASPEG, pago enviado y
    recepción verificada). Contrato compartido con Portal y Escenario."""
    from ejecucion import obligaciones, reportes as mod_reportes

    if mod_reportes.config(expediente) is None:
        return []
    hoy = hoy or timezone.localdate()
    periodos_exp = mod_reportes.periodos(expediente)
    if not periodos_exp:
        return []
    cal_por_clave = {f["clave"]: f for f in obligaciones.calendario_obligaciones(expediente, hoy=hoy)}
    solicitudes_por_num = {
        s.ministracion: s
        for s in expediente.solicitudes_pago.select_related(
            "acuse_envio", "pago", "pago__acuse", "pago__acuse_recepcion", "pago__acuse_recepcion__acuse",
            "pago__recepcion_confirmada_por", "pago__recepcion_verificada_por", "pago__reporte",
        )
    }
    monto = montos.monto_si_aprobado(expediente)
    importes_por_num = {m.numero: m.importe for m in (monto.ministraciones if monto else [])}
    filas = []
    grupos = {n: len(mod_reportes.periodos_de_ministracion(expediente, n)) for n in importes_por_num}
    mostradas = set()
    for p in periodos_exp:
        clave = p["clave"]
        sit = mod_reportes.situacion(expediente, p, hoy=hoy)
        cal = cal_por_clave.get(clave) or {}
        numero = sit["ministracion"]
        primera = numero not in mostradas
        mostradas.add(numero)
        sol = solicitudes_por_num.get(numero)
        pago = None
        if sol is not None:
            p_obj = getattr(sol, "pago", None)
            if p_obj is not None and p_obj.es_pago_directo:
                pago = p_obj
        enviado = pago is not None
        recepcion_estado = pago.recepcion_estado if pago is not None else "pendiente_envio"
        reporte = sit["reporte"]
        filas.append({
            "numero": numero, "filas_pago": grupos.get(numero, 1) if primera else 0,
            "periodo": clave,
            "etiqueta": p.get("nombre") or clave,
            "importe": importes_por_num.get(numero, 0) if primera else 0,
            "reporte": reporte,
            "acuse_reporte": reporte.acuse if reporte is not None else None,
            "revision_reporte": sit["revision"],
            "evaluacion": sit["evaluacion"],
            "validado_caspeg": sit["validacion"],
            "estado_reporte": sit["estado"],
            "etiqueta_reporte": sit["etiqueta"],
            "clase_reporte": sit["clase"],
            "solicitud_pago": sol,
            "pago": pago,
            "enviado": enviado,
            "recepcion_estado": recepcion_estado,
            "recepcion_etiqueta": pago.recepcion_etiqueta if pago is not None else "Pendiente de envío",
            "acuse_recepcion": pago.acuse_recepcion if pago is not None else None,
            "puede_subir_reporte": bool(cal.get("puede_capturar")),
            "puede_confirmar_recepcion": bool(primera and pago is not None and recepcion_estado in ("enviado", "observado")),
        })
    return filas


def conciliar_pagos_peg(expediente):
    """Conciliación de solo lectura de pagos y grupos de PEG por folio (C2.2).
    Detecta expedientes con el reparto mensual anterior sin borrar ni alterar depósitos ni acuses reales."""
    from ejecucion import reportes as mod_reportes

    cero = Decimal("0")
    monto = montos.monto_si_aprobado(expediente)
    esperadas = {m.numero: m.importe for m in (monto.ministraciones if monto else [])}
    total_aprobado = (monto.total if monto and monto.total is not None else cero)
    sols = list(
        expediente.solicitudes_pago.select_related(
            "acuse_envio", "pago", "pago__acuse", "pago__acuse_recepcion", "pago__acuse_recepcion__acuse",
        ).order_by("ministracion", "pk")
    )
    pagos_registrados = []
    excepciones = []
    usa_reparto_anterior = False
    total_pagado = cero
    for sol in sols:
        p = getattr(sol, "pago", None)
        es_pagado = sol.estado == EstadoSolicitud.PAGADA or (p is not None and p.es_pago_directo)
        importe_pago = p.importe if (p is not None and p.es_pago_directo) else (sol.importe if es_pagado else cero)
        if es_pagado:
            total_pagado += importe_pago
        esperado = esperadas.get(sol.ministracion)
        if esperado is None:
            usa_reparto_anterior = True
            excepciones.append({
                "tipo": "reparto_anterior",
                "ministracion": sol.ministracion,
                "detalle": (
                    f"La ministración {sol.ministracion} (${sol.importe:,.2f}) proviene de una distribución "
                    f"anterior (fuera de las {len(esperadas)} ministraciones vigentes). Se conservan el depósito y sus acuses."
                ),
            })
        elif es_pagado and sol.importe != esperado:
            usa_reparto_anterior = True
            excepciones.append({
                "tipo": "reparto_anterior",
                "ministracion": sol.ministracion,
                "detalle": (
                    f"La ministración {sol.ministracion} se pagó por ${sol.importe:,.2f} y el esquema vigente "
                    f"prevé ${esperado:,.2f}. Se conservan el depósito y sus acuses hasta conciliar."
                ),
            })
        if p is not None and p.es_pago_directo and p.importe != sol.importe:
            excepciones.append({
                "tipo": "pago_distinto_solicitud",
                "ministracion": sol.ministracion,
                "detalle": f"Ministración {sol.ministracion}: pagado ${p.importe:,.2f} contra solicitado ${sol.importe:,.2f}.",
            })
        if p is not None and p.es_pago_directo:
            pagos_registrados.append({
                "ministracion": sol.ministracion,
                "periodo": p.periodo or sol.periodo,
                "solicitud_folio": sol.folio,
                "importe": p.importe,
                "referencia": p.referencia,
                "fecha_pago": p.fecha_pago,
                "acuse_pago": p.acuse.folio if p.acuse_id else "",
                "recepcion_estado": p.recepcion_estado,
                "acuse_recepcion": (
                    p.acuse_recepcion.acuse.folio
                    if p.acuse_recepcion_id and p.acuse_recepcion.acuse_id else ""
                ),
            })
    grupos = mod_reportes.grupos_ministracion(expediente) if getattr(getattr(expediente, "contrato", None), "firmado", False) else []
    grupos_sin_meses = [g for g in grupos if g["sin_meses"]]
    for g in grupos_sin_meses:
        excepciones.append({
            "tipo": "grupo_sin_meses",
            "ministracion": g["numero"],
            "detalle": g["motivo_detencion"],
        })
    return {
        "folio": expediente.folio,
        "total_aprobado": total_aprobado,
        "total_pagado": total_pagado,
        "diferencia": total_aprobado - total_pagado,
        "pagos": pagos_registrados,
        "pagos_enviados": len(pagos_registrados),
        "recepciones_verificadas": sum(1 for x in pagos_registrados if x["recepcion_estado"] == "verificado"),
        "recepciones_observadas": sum(1 for x in pagos_registrados if x["recepcion_estado"] == "observado"),
        "recepciones_pendientes": sum(1 for x in pagos_registrados if x["recepcion_estado"] in ("enviado", "recibido_por_verificar")),
        "grupos_sin_meses": grupos_sin_meses,
        "usa_reparto_anterior": usa_reparto_anterior,
        "requiere_conciliacion": usa_reparto_anterior or any(e["tipo"] == "pago_distinto_solicitud" for e in excepciones),
        "excepciones": excepciones,
    }


def conciliar_ejercicio_peg(ejercicio):
    """Resumen de conciliación por folio para todos los contratos firmados de un ejercicio PEG."""
    from nucleo.models import Expediente

    exps = (
        Expediente.objects.filter(ejercicio=ejercicio, contrato__firmado_en__isnull=False)
        .select_related("ejercicio__programa", "contrato")
        .order_by("folio")
    )
    folios = [conciliar_pagos_peg(exp) for exp in exps]
    cero = Decimal("0")
    return {
        "ejercicio": ejercicio,
        "folios": folios,
        "con_excepciones": [f for f in folios if f["excepciones"]],
        "total_aprobado": sum((f["total_aprobado"] for f in folios), cero),
        "total_pagado": sum((f["total_pagado"] for f in folios), cero),
    }
