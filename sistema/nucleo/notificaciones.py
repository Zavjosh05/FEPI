"""Notificaciones a la persona por conducto de la Delegación (servicio general del núcleo).

Sirve igual para el aviso de faltantes (M1), los resultados y la cita a firma (M3), las omisiones y
las devoluciones (M5, M6). Cada notificación tiene dos momentos con fecha, hora y acuse:

1. ``emitir_notificacion``: la unidad que decide (Dirección, Secretaría Técnica, Unidad Jurídica…)
   la envía a la Delegación. El acuse del envío puede ser el del propio documento (por ejemplo, el
   aviso de faltantes) o uno que se emite aquí.
2. ``registrar_notificacion``: la Delegación registra que notificó a la persona, con el medio; se
   emite el acuse de la notificación. Los plazos que corren «desde la notificación» usan esa fecha.

Ambos escriben la bitácora del expediente. ``extensiones.AL_NOTIFICAR`` recibe la notificación ya
registrada, para que un módulo reaccione sin que el núcleo lo conozca.
"""
import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from . import correo, extensiones, plazos
from .acuses import emitir_acuse
from .models import (
    Evento, MedioNotificacion, Notificacion, TipoNotificacion, TipoUnidad, puede_ver_expediente,
)
from .trazabilidad import registra_usuario


@lru_cache(maxsize=1)
def politica_notificaciones():
    """Carga la tabla central ``sistema/datos/notificaciones.json`` (DEC-3, Paso 29)."""
    ruta = Path(settings.BASE_DIR) / "datos" / "notificaciones.json"
    if not ruta.exists():
        return {"eventos": {}}
    return json.loads(ruta.read_text(encoding="utf-8"))


def debe_notificar(evento_clave):
    """Devuelve ``(True/False, regla)`` según la política DEC-3: solo se notifican eventos negativos
    y eventos positivos expresamente exigidos por las ROP (con ``numeral_rop``)."""
    regla = (politica_notificaciones().get("eventos") or {}).get(evento_clave)
    if regla is None:
        return False, {}
    if not regla.get("notificar"):
        return False, regla
    if regla.get("naturaleza") == "positivo" and not (regla.get("numeral_rop") or "").strip():
        return False, regla
    return True, regla


def _fmt(valor):
    return timezone.localtime(valor).strftime("%d/%m/%Y %H:%M:%S h")


@registra_usuario
def emitir_notificacion(expediente, tipo, asunto, usuario, acuse_envio=None, renglones=(), detalle=None,
                        delegacion=None, destinatario=None, observaciones="", datos=None, fecha_hora=None,
                        titulo_acuse=None, evento_clave=None):
    """Crea la notificación (momento del envío a la Delegación) y escribe la bitácora.

    Si se proporciona ``evento_clave``, aplica la política de ``datos/notificaciones.json`` (DEC-3):
    los eventos positivos no obligatorios devuelven ``None`` sin generar notificación ni correo.
    """
    if evento_clave is not None:
        permitido, _ = debe_notificar(evento_clave)
        if not permitido:
            return None
    if tipo not in TipoNotificacion.values:
        raise ValidationError(f"Tipo de notificación no reconocido: {tipo}.")
    if not puede_ver_expediente(usuario, expediente):
        raise PermissionDenied("El expediente no pertenece a su unidad.")
    delegacion = delegacion or expediente.delegacion
    destinatario = destinatario or expediente.solicitante
    ahora = fecha_hora or timezone.now()
    with transaction.atomic():
        if acuse_envio is None:
            acuse_envio = emitir_acuse(
                expediente, f"envio_notificacion_{tipo}", titulo_acuse or f"Envío a la Delegación: {asunto}", usuario,
                [("Asunto", asunto), ("Envía", getattr(usuario.unidad, "nombre", "—")),
                 ("Notifica", delegacion.nombre), ("Fecha y hora del envío", _fmt(ahora)), *renglones],
                destinatario=f"{destinatario.nombre}, por conducto de {delegacion.nombre}", detalle=detalle,
            )
        notif = Notificacion.objects.create(
            expediente=expediente, tipo=tipo, asunto=asunto[:250], destinatario=destinatario, enviada_por=usuario,
            unidad_origen=getattr(usuario, "unidad", None), delegacion=delegacion, enviada_en=ahora,
            acuse_envio=acuse_envio, observaciones=observaciones, datos=datos or {},
        )
        Evento.registrar(expediente, usuario, "notificacion_enviada",
                         f"{asunto}: enviada a {delegacion.nombre} para notificar a la persona.",
                         acuse=acuse_envio, datos={"notificacion": notif.pk, "tipo": tipo})
    return notif


def puede_notificar(usuario, notificacion):
    return (usuario.tipo_unidad == TipoUnidad.DELEGACION and usuario.unidad_id == notificacion.delegacion_id
            and notificacion.notificada_en is None)


@registra_usuario
def registrar_notificacion(usuario, notificacion, medio=MedioNotificacion.PERSONAL, fecha_hora=None,
                           titulo_acuse=None, renglones=(), detalle=None, descripcion=None, observaciones="",
                           encabezado_detalle=None, enviar_correo=False):
    """La Delegación registra que notificó a la persona; emite el acuse de la notificación.

    ``fecha_hora`` permite registrar una notificación hecha antes (no futura ni anterior al envío).
    ``enviar_correo`` (D-157, lo usan las pantallas): con el medio «correo» y sin ``fecha_hora``, el sistema manda el aviso y
    solo registra la notificación si salió. Con ``fecha_hora`` se registra un correo que la Delegación ya había enviado.
    """
    exp = notificacion.expediente
    if usuario.tipo_unidad != TipoUnidad.DELEGACION:
        raise PermissionDenied(f"Esta acción le corresponde a: {TipoUnidad.DELEGACION.label}.")
    if usuario.unidad_id != notificacion.delegacion_id or not puede_ver_expediente(usuario, exp):
        raise PermissionDenied("La notificación corresponde a otra Delegación.")
    if notificacion.notificada_en:
        raise ValidationError("La notificación ya se registró.")
    if medio not in MedioNotificacion.values:
        raise ValidationError("Medio de notificación no reconocido.")
    ahora = max(timezone.now(), notificacion.enviada_en)   # P-206: sin hora capturada, «ahora» nunca queda antes del paso anterior (el reloj del equipo puede atrasarse)
    cuando = fecha_hora or ahora
    if cuando > ahora and not plazos.modo_atemporal_activo():
        raise ValidationError("La fecha de la notificación no puede ser futura.")
    if cuando < notificacion.enviada_en.replace(microsecond=0) and not plazos.modo_atemporal_activo():
        raise ValidationError("La notificación no puede ser anterior a su envío a la Delegación.")
    cuando = max(cuando, notificacion.enviada_en)   # W-77: la pantalla captura al segundo; el mismo segundo del envío vale
    manda = enviar_correo and medio == MedioNotificacion.CORREO and fecha_hora is None
    del_aviso = renglones = list(renglones)
    with transaction.atomic():
        # Bloqueada hasta terminar: dos personas o dos clics no registran (ni mandan) el mismo aviso dos veces.
        if Notificacion.objects.select_for_update().get(pk=notificacion.pk).notificada_en:
            raise ValidationError("La notificación ya se registró.")
        if manda:
            destino = correo.correo_de(exp, notificacion.destinatario)
            renglones = [*renglones, ("Correo electrónico", destino)]
            notificacion.datos = {**(notificacion.datos or {}), "correo": destino, "correo_enviado": True}
        acuse = emitir_acuse(
            exp, f"notificacion_{notificacion.tipo}", titulo_acuse or f"Acuse de notificación: {notificacion.asunto}",
            usuario,
            [("Aviso", notificacion.acuse_envio.folio if notificacion.acuse_envio else "—"),
             ("Fecha y hora de la notificación", _fmt(cuando)),
             ("Medio", MedioNotificacion(medio).label), *renglones],
            destinatario=notificacion.destinatario.nombre if notificacion.destinatario else exp.solicitante.nombre,
            detalle=detalle, encabezado_detalle=encabezado_detalle,
        )
        notificacion.notificada_en = cuando
        notificacion.notificada_por = usuario
        notificacion.medio = medio
        notificacion.acuse_notificacion = acuse
        if observaciones:
            notificacion.observaciones = (notificacion.observaciones + "\n" + observaciones).strip()
        notificacion.save(update_fields=["notificada_en", "notificada_por", "medio", "acuse_notificacion",
                                         "observaciones", "datos"])
        Evento.registrar(exp, usuario, "notificacion",
                         descripcion or f"{notificacion.asunto}: notificada a la persona.", acuse=acuse,
                         datos={"notificacion": notificacion.pk, "tipo": notificacion.tipo, "medio": medio})
        for reaccion in extensiones.AL_NOTIFICAR:
            reaccion(notificacion)
        if manda:   # al final: si no sale se deshace el registro, y si falla el registro no se mandó nada
            asunto, cuerpo, adjuntos = correo.mensaje_de_notificacion(notificacion, del_aviso)
            enviado, motivo = correo.enviar(asunto, cuerpo, destino, adjuntos)
            if not enviado:
                raise ValidationError(f"No se envió el correo: {motivo}. El aviso sigue por notificar; intente de nuevo o "
                                      "elija otro medio.")
    return acuse


def pendientes_de_notificar(delegacion, tipo=None):
    """Notificaciones que la Delegación aún no registra como hechas."""
    qs = Notificacion.objects.filter(delegacion=delegacion, notificada_en__isnull=True).select_related("expediente")
    if tipo:
        qs = qs.filter(tipo=tipo)
    return qs


def ultima_notificada(expediente, tipo):
    """La notificación más reciente de ese tipo que ya se hizo a la persona (o None)."""
    return expediente.notificaciones.filter(tipo=tipo, notificada_en__isnull=False).order_by("-notificada_en").first()
