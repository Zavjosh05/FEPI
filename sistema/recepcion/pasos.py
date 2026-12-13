"""Acciones de M1 (P-13, U29): lo que le toca a la Delegación o a la Dirección en recepción, visita y validación, y lo que
espera de otra persona. Contrato de cada paso en ``nucleo.pasos``."""
from django.urls import reverse
from django.utils import timezone

from nucleo.models import TipoUnidad

from .models import EstadoRevision, EstadoVisita

EN_DELEGACION = ("recibida", "visita_programada", "visita_realizada", "faltantes")


def _url(exp, pestana):
    return reverse("recepcion:expediente", args=[exp.folio]) + f"?pestana={pestana}"


def estado_visita(exp):
    """U19 · Dónde va la visita de campo: ``no_aplica``, ``pendiente``, ``en_cola``, ``asignada`` o ``verificada``.

    Una cita sin publicar ni asignar sigue pendiente. Devuelve ``(clave, visita)``."""
    from . import servicios

    if not exp.programa.usa_poligono:
        return "no_aplica", None
    abierta = exp.visitas_campo.filter(estado=EstadoVisita.ASIGNADA).select_related("tecnico").order_by("-id").first()
    if abierta is not None:
        return ("asignada" if abierta.tecnico_id else "en_cola"), abierta
    verificada = servicios.visita_verificada_vigente(exp)
    if verificada is not None or servicios.poligono_vigente(exp):
        return "verificada", verificada
    return "pendiente", None


def paso_visita(exp):
    """La tarea de la visita: la acción de la Delegación o la espera del técnico; None si ya está o no aplica."""
    from . import servicios

    clave, visita = estado_visita(exp)
    if clave == "pendiente":
        problema = servicios.problema_base_visita(exp)
        if problema:
            return {"texto": "Adjuntar el terreno declarado", "url": _url(exp, "ubicacion"), "ayuda": problema}
        previa = servicios.visita_actual(exp)
        ayuda = ("La visita anterior no se realizó. " if previa and previa.estado == EstadoVisita.NO_REALIZADA else "")
        return {"texto": "Programar la visita de campo", "url": _url(exp, "ubicacion"),
                "ayuda": ayuda + "Asigne a un técnico o publíquela en la cola."}
    if clave in ("en_cola", "asignada"):
        vencida = visita.fecha_programada < timezone.localdate()
        if clave == "en_cola":
            bloqueo = f"La visita está en la cola desde el {timezone.localtime(visita.asignada_en):%d/%m/%Y}. Ningún técnico la ha tomado."
        else:
            bloqueo = (f"La visita era el {visita.fecha_programada:%d/%m/%Y} y falta su resultado." if vencida else
                       f"Visita de campo el {visita.fecha_programada:%d/%m/%Y} en {visita.lugar_reunion}.")
        return {"texto": "Levantar el polígono y cerrar la visita", "permitido": False, "url": None,
                "actor": visita.tecnico.nombre if visita.tecnico_id else "Técnicos de la Delegación",
                "ayuda": "El técnico lo hace desde su vista de campo.", "plazo": visita.fecha_programada, "bloqueo": bloqueo}
    return None


def siguiente_paso(usuario, exp):
    """Pasos de recepción para esa cuenta: primero lo que puede hacer y al final lo que espera de otra persona."""
    from . import servicios

    estado, tipo = exp.estado.clave, usuario.tipo_unidad
    if tipo == TipoUnidad.DIRECCION and estado == "enviada_direccion":
        return {"texto": "Validar expediente", "url": reverse("recepcion:validar", args=[exp.folio])}
    if tipo != TipoUnidad.DELEGACION or usuario.unidad_id != exp.delegacion_id or estado not in EN_DELEGACION:
        return None
    pasos = []
    if estado == "faltantes":
        aviso = servicios.aviso_vigente(exp)
        if aviso and not aviso.notificado_en:
            pasos.append({"texto": "Registrar la notificación del aviso de faltantes", "url": _url(exp, "validacion"),
                          "ayuda": "La Dirección avisó faltantes; notifique a la persona solicitante."})
    pendientes = exp.revisiones.filter(estado__in=[EstadoRevision.PENDIENTE, EstadoRevision.FALTANTE]).exists()
    if pendientes:
        pasos.append({"texto": "Revisar requisitos", "url": _url(exp, "requisitos"),
                      "ayuda": "Atienda cada observación con el documento corregido o una aclaración."
                      if estado == "faltantes" else "Hay requisitos sin revisar o faltantes."})
    visita = paso_visita(exp)
    if visita:
        pasos.append(visita)
    problemas = servicios.problemas_para_enviar(exp)
    if not problemas:
        pasos.insert(0, {"texto": "Reenviar a la Dirección" if estado == "faltantes" else "Enviar a la Dirección",
                         "url": _url(exp, "requisitos"), "ayuda": "El expediente está completo."})
    elif not pasos:
        pasos.append({"texto": "Revisar requisitos", "url": _url(exp, "requisitos"), "ayuda": problemas[0]})
    return pasos
