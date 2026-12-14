"""Correos a las personas (D-157): un solo lugar decide si hay servidor, a quién se escribe y qué pasa si falla.

Sin ``EMAIL_HOST`` Django escribe los mensajes en la consola y no le llegan a nadie: ``hay_servidor`` lo distingue para que
ninguna pantalla diga «enviado» cuando el correo no salió.
"""
import logging

from django.conf import settings
from django.core.mail import EmailMessage

from . import reglas

logger = logging.getLogger(__name__)
SIN_SERVIDOR = "el sistema no tiene configurado un servidor de correo"
SIN_CORREO = "la persona no tiene un correo electrónico registrado"
RECHAZADO = "el servidor de correo no respondió o rechazó el envío"
# Los que aceptan el mensaje sin entregarlo.
NO_ENTREGAN = ("console", "dummy", "filebased")
# Renglones del acuse de envío que no van en el texto: trámite interno entre la unidad y la Delegación, o el folio y el predio,
# que el correo ya dice arriba.
INTERNOS = {"Asunto", "Envía", "Notifica", "Fecha y hora del envío", "Conducto", "Solicitud"}


def hay_servidor():
    return not any(f".{x}." in settings.EMAIL_BACKEND for x in NO_ENTREGAN)


def correo_de(expediente, persona=None):
    """Correo para avisar a ``persona`` (por omisión, quien solicita: el del FO-PB-502 o el de la solicitud).

    El correo de la solicitud no sirve para quien entró por sustitución: le llegaría a la persona anterior. Solo en PEG es
    común al núcleo agrario y al Guardabosque, que no captura uno propio."""
    if persona is not None and persona.pk != expediente.solicitante_id:
        if persona.correo:
            return persona.correo.strip()
        if not reglas.persona_beneficiaria_distinta(expediente.ejercicio):
            return ""
    del_formato = ((expediente.datos_solicitud or {}).get("fo_pb_502") or {}).get("correo") or ""
    return (del_formato or expediente.solicitante.correo or "").strip()


def enviar(asunto, cuerpo, destino, adjuntos=()):
    """``(enviado, motivo)``. ``adjuntos``: ``[(nombre, archivo de un FileField)]``. No lanza: quien llama decide qué hacer."""
    if not destino:
        return False, SIN_CORREO
    if not hay_servidor():
        return False, SIN_SERVIDOR
    try:
        mensaje = EmailMessage(subject=asunto, body=cuerpo, from_email=settings.DEFAULT_FROM_EMAIL, to=[destino])
        for nombre, archivo in adjuntos:
            with archivo.open("rb") as f:
                mensaje.attach(nombre, f.read(), "application/pdf")
        if not mensaje.send(fail_silently=False):
            return False, RECHAZADO
    except Exception as e:
        # El detalle técnico va al registro del servidor; a la pantalla y al expediente, solo el motivo. Sin la dirección.
        logger.warning("No se pudo enviar el correo «%s»: %s", asunto, type(e).__name__)
        return False, RECHAZADO
    return True, ""


def mensaje_de_notificacion(notificacion, renglones=()):
    """``(asunto, cuerpo, adjuntos)`` del aviso a la persona. El documento completo va en PDF."""
    exp, acuse = notificacion.expediente, notificacion.acuse_envio
    persona = notificacion.destinatario or exp.solicitante
    del_acuse = [] if acuse is None else [
        (k, v) for k, v in acuse.contenido.get("renglones", []) if k not in INTERNOS and v not in ("", "—")]
    ya = {k for k, _ in del_acuse}
    lineas = [f"{k}: {v}" for k, v in [*del_acuse, *[(k, v) for k, v in renglones if k not in ya]]]
    cuerpo = "\n".join([
        "Protectora de Bosques del Estado de México (PROBOSQUE)", notificacion.delegacion.nombre, "",
        f"{persona.nombre}:", "", notificacion.asunto, "",
        f"Folio: {exp.folio}", f"Programa: {exp.ejercicio}",
        f"Predio: {exp.predio.nombre} ({exp.predio.municipio.nombre})", *lineas, "",
        "El aviso va adjunto en PDF." if acuse is not None and acuse.archivo else "",
        f"Para cualquier aclaración, acuda a la {notificacion.delegacion.nombre} con su folio. Este correo se envía de "
        "forma automática: no responda a esta dirección.",
    ])
    adjuntos = [(f"{acuse.folio}.pdf", acuse.archivo)] if acuse is not None and acuse.archivo else []
    asunto = notificacion.asunto if exp.folio in notificacion.asunto else f"{notificacion.asunto} · {exp.folio}"
    return f"PROBOSQUE · {asunto}", cuerpo, adjuntos
