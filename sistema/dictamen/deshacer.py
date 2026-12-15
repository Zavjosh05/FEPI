"""Deshacer una sesión de demostración del Comité y autorizar después la publicación de un acta (14-dic-2026).

Decisiones de Joshua:
- Solo se deshacen las sesiones de demostración (``SesionComite.demostrativa``, la sesión inmediata de B-10). Las reales
  no se tocan: deshacer un acta real necesita una decisión del cliente.
- Deshacer el acta regresa cada folio a «Dictaminada», quita el inicio del plazo que arrancó la aprobación y deja la sesión
  «Convocada», con su propuesta de listados, para registrar el acta otra vez o eliminarla. Los acuses ya emitidos no se
  borran: se emite uno nuevo que dice que el acta se anuló y por qué.
- No se deshace si algo ya avanzó después del acta: listados publicados, un folio que ya cambió de estado (notificado,
  con contrato, dado de baja, reasignado…) o un acuerdo posterior que autorizó la publicación de esta sesión.
- Una sesión sin acta (en preparación o convocada) se elimina con su propuesta y sus documentos.
- La publicación que el acta no autorizó se autoriza después de dos formas: con el acuerdo «Autorización de publicación»
  de una sesión de seguimiento (``seguimiento.registrar_acuerdo``) o, solo en las sesiones de demostración, directamente
  por la Secretaría Técnica con un motivo (``autorizar_publicacion_demo``).
"""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from nucleo.acuses import emitir_acuse
from nucleo.models import Estado, Evento, Expediente, Hito, TipoUnidad
from nucleo.trazabilidad import con_usuario, registra_usuario

from .aprobacion import DESTINO
from .comun import exigir_unidad
from .models import EstadoSesion, TipoSesion

REGRESO = "dictaminada"


def _regresar(expediente, usuario, motivo, descripcion, acuse, datos):
    """Regresa el folio a «Dictaminada» fuera de la tabla de transiciones: deshacer una demostración no es un paso del
    trámite (la lista de espera sigue cerrada salvo reasignación). Queda en la bitácora y en el historial como cualquier
    cambio de estado."""
    destino = Estado.objects.get(clave=REGRESO)
    with con_usuario(usuario), transaction.atomic():
        actual = Expediente.objects.select_for_update().get(pk=expediente.pk)
        origen = actual.estado
        actual.estado = destino
        actual._change_reason = "Deshacer el acta de una sesión de demostración"
        actual.save()
        Evento.registrar(actual, usuario, "acta_comite_anulada", descripcion, estado_origen=origen,
                         estado_destino=destino, motivo=motivo, acuse=acuse, datos=datos)
    expediente.refresh_from_db()


def _tiene_publicacion(sesion):
    try:
        sesion.publicacion  # noqa: B018 (OneToOne inverso: lanza si no hay)
    except Exception:  # RelatedObjectDoesNotExist
        return False
    return True


def resoluciones_con_acta(sesion):
    """Resoluciones cuyo expediente cambió de estado con el acta de esta sesión (con «No aprobado» no hay ninguna)."""
    if sesion.tipo != TipoSesion.APROBACION or sesion.estado != EstadoSesion.CELEBRADA or sesion.acuse_acta is None:
        return []
    resoluciones = list(sesion.resoluciones.select_related("expediente__estado"))
    # Solo los del acta vigente: si un acta se anuló y se registró otra, sus eventos llevan otro folio.
    con_evento = set(Evento.objects.filter(expediente__in=[r.expediente for r in resoluciones], tipo="acta_comite",
                                           datos__sesion=sesion.pk, datos__acta_sesion=sesion.acuse_acta.folio)
                     .values_list("expediente_id", flat=True))
    return [r for r in resoluciones if r.expediente_id in con_evento]


def bloqueos(sesion):
    """Razones por las que la sesión no se puede deshacer (lista vacía = sí se puede)."""
    if not sesion.demostrativa:
        return ["Solo se deshacen las sesiones de demostración."]
    problemas = []
    if _tiene_publicacion(sesion):
        problemas.append("Los listados de esta sesión ya se publicaron.")
    if sesion.tipo == TipoSesion.SEGUIMIENTO and sesion.acuerdos.exists():
        problemas.append("La sesión de seguimiento ya tiene acuerdos: sus efectos en los listados no se deshacen aquí.")
    posteriores = list(sesion.autorizaciones_publicacion.values_list("numero", flat=True))
    if posteriores:
        problemas.append(f"El acuerdo {', '.join(posteriores)} ya autorizó la publicación de esta sesión.")
    for r in resoluciones_con_acta(sesion):
        esperado = DESTINO[r.resultado]
        if r.expediente.estado.clave != esperado:
            problemas.append(f"{r.expediente.folio} ya está «{r.expediente.estado}»: avanzó después del acta.")
    return problemas


def _solo_demostracion(usuario, sesion):
    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    if not sesion.demostrativa:
        raise ValidationError("Solo se deshacen las sesiones de demostración.")


def _exigir(usuario, sesion, motivo):
    _solo_demostracion(usuario, sesion)
    problemas = bloqueos(sesion)
    if problemas:
        raise ValidationError(problemas)
    if not (motivo or "").strip():
        raise ValidationError("Escriba el motivo para deshacer la sesión.")


@registra_usuario
def deshacer_acta(usuario, sesion, motivo):
    """Anula el acta de una sesión de aprobación de demostración: los folios regresan a «Dictaminada» y la sesión
    queda «Convocada» con su propuesta de listados. Devuelve el acuse de la anulación."""
    _solo_demostracion(usuario, sesion)
    if sesion.estado != EstadoSesion.CELEBRADA:
        raise ValidationError("La sesión no tiene acta que deshacer.")
    if sesion.tipo != TipoSesion.APROBACION:
        raise ValidationError("Solo se deshace el acta de una sesión de aprobación.")
    _exigir(usuario, sesion, motivo)
    motivo = motivo.strip()
    ahora = timezone.now()
    with transaction.atomic():
        resoluciones = resoluciones_con_acta(sesion)
        acta = sesion.acuse_acta
        acuse = emitir_acuse(
            None, "acta_comite_anulada", f"Anulación del acta de la sesión de demostración {sesion.numero}", usuario,
            [("Comité", (sesion.integrantes or {}).get("nombre", "")),
             ("Sesión", sesion.numero),
             ("Acta que se anula", acta.folio if acta else "—"),
             ("Fecha y hora de la anulación", f"{timezone.localtime(ahora):%d/%m/%Y %H:%M:%S} h"),
             ("Motivo", motivo),
             ("Efecto", "Las solicitudes regresan a «Dictaminada» y la sesión queda convocada para registrar el acta "
                        "otra vez o eliminarla.")],
            destinatario="Integrantes del Comité", referencia=f"Sesión {sesion.numero}",
            detalle=[{"clave": r.get_resultado_display(), "texto": r.expediente.folio, "estado": "Dictaminada"}
                     for r in resoluciones],
            encabezado_detalle=["Listado del acta", "Solicitud", "Regresa a"],
        )
        for r in resoluciones:
            _regresar(r.expediente, usuario, motivo,
                      f"Se deshizo el acta de la sesión de demostración {sesion.numero}: regresa a «Dictaminada».",
                      acuse, {"sesion": sesion.pk, "acta_anulada": acta.folio if acta else ""})
            Hito.objects.filter(expediente=r.expediente, clave="aprobacion_comite", datos__sesion=sesion.pk).delete()
        integrantes = dict(sesion.integrantes or {})
        anuladas = list(integrantes.get("actas_anuladas", []))
        anuladas.append({"acta": acta.folio if acta else "", "anulacion": acuse.folio, "motivo": motivo,
                         "fecha": ahora.isoformat(), "usuario": usuario.get_username(),
                         "detalle": integrantes.pop("acta_detalle", {}),
                         "autorizacion_posterior": integrantes.pop("autorizacion_posterior", None)})
        integrantes["actas_anuladas"] = anuladas
        sesion.integrantes = integrantes
        sesion.estado = EstadoSesion.CONVOCADA
        sesion.acta_fecha = None
        sesion.autoriza_publicacion = False
        sesion.observaciones_acta = ""
        sesion.acuse_acta = None
        sesion._change_reason = f"Acta anulada: {motivo}"[:100]
        sesion.save()
    return acuse


@registra_usuario
def eliminar_sesion(usuario, sesion, motivo):
    """Elimina una sesión de demostración que no tiene acta (con su propuesta de listados y sus documentos)."""
    _solo_demostracion(usuario, sesion)
    if sesion.estado == EstadoSesion.CELEBRADA:
        raise ValidationError("Primero deshaga el acta de la sesión.")
    _exigir(usuario, sesion, motivo)
    numero = sesion.numero
    with transaction.atomic():
        expedientes = {r.expediente for r in sesion.resoluciones.select_related("expediente")}
        for e in expedientes:
            Evento.registrar(e, usuario, "sesion_eliminada",
                             f"Se eliminó la sesión de demostración {numero}; la solicitud queda para otra sesión.",
                             motivo=motivo.strip(), datos={"sesion": numero})
        sesion._change_reason = f"Sesión eliminada: {motivo.strip()}"[:100]
        sesion.delete()
    return numero


def _autorizar(usuario, sesion, via, referencia, motivo=""):
    """Deja autorizada la publicación del acta de aprobación ``sesion`` y emite su acuse."""
    if sesion.tipo != TipoSesion.APROBACION or sesion.estado != EstadoSesion.CELEBRADA:
        raise ValidationError("Solo se autoriza la publicación de una sesión de aprobación con acta.")
    if sesion.autoriza_publicacion:
        raise ValidationError(f"El acta de la sesión {sesion.numero} ya autoriza la publicación.")
    if not resoluciones_con_acta(sesion):
        raise ValidationError(f"El acta de la sesión {sesion.numero} no aprobó listados: no hay qué publicar.")
    ahora = timezone.now()
    acuse = emitir_acuse(
        None, "autorizacion_publicacion", f"Autorización de publicación de los listados de la sesión {sesion.numero}",
        usuario,
        [("Comité", (sesion.integrantes or {}).get("nombre", "")),
         ("Sesión de aprobación", sesion.numero),
         ("Acta", sesion.acuse_acta.folio if sesion.acuse_acta else "—"),
         ("Autorizada por", via),
         ("Referencia", referencia),
         *([("Motivo", motivo)] if motivo else []),
         ("Fecha y hora", f"{timezone.localtime(ahora):%d/%m/%Y %H:%M:%S} h"),
         ("Publicación", "En las Delegaciones Regionales Forestales y en la página de PROBOSQUE (9.4.3 fr. III)")],
        destinatario="Dirección del programa", referencia=f"Sesión {sesion.numero}",
    )
    integrantes = dict(sesion.integrantes or {})
    integrantes["autorizacion_posterior"] = {"via": via, "referencia": referencia, "motivo": motivo,
                                             "acuse": acuse.folio, "fecha": ahora.isoformat(),
                                             "usuario": usuario.get_username()}
    sesion.integrantes = integrantes
    sesion.autoriza_publicacion = True
    sesion._change_reason = f"Publicación autorizada después del acta ({via})"[:100]
    sesion.save(update_fields=["integrantes", "autoriza_publicacion"])
    for r in resoluciones_con_acta(sesion):
        Evento.registrar(r.expediente, usuario, "autorizacion_publicacion",
                         f"Se autorizó la publicación de los listados de la sesión {sesion.numero} ({via}: {referencia}).",
                         acuse=acuse, datos={"sesion": sesion.pk})
    return acuse


@registra_usuario
def autorizar_publicacion_demo(usuario, sesion, motivo):
    """Solo en las sesiones de demostración: la Secretaría Técnica autoriza la publicación sin otra sesión."""
    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    if not sesion.demostrativa:
        raise ValidationError("En una sesión real la publicación se autoriza con un acuerdo del Comité en una sesión "
                              "de seguimiento («Autorización de publicación de los listados»).")
    if not (motivo or "").strip():
        raise ValidationError("Escriba el motivo de la autorización.")
    with transaction.atomic():
        return _autorizar(usuario, sesion, "Secretaría Técnica (sesión de demostración)", sesion.numero, motivo.strip())


def sesiones_por_autorizar(ejercicio):
    """Sesiones de aprobación con acta del ejercicio cuya publicación no se autorizó (para el acuerdo de seguimiento)."""
    from .models import SesionComite

    return (SesionComite.objects.filter(ejercicio=ejercicio, tipo=TipoSesion.APROBACION, estado=EstadoSesion.CELEBRADA,
                                        autoriza_publicacion=False, publicacion__isnull=True)
            .order_by("fecha_hora"))
