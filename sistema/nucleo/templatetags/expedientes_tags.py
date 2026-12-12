"""Folios y acuses que se enlazan solo si la cuenta puede abrirlos (U14.b, RU-03).

Las listas de sesiones, acuerdos, cierre y publicación las comparten varias unidades. Un expediente que avanzó a otra
unidad, o de un programa ajeno, se muestra como texto con quién lo atiende: no se amplían permisos ni se revela más de
lo que la lista ya mostraba."""
from django import template
from django.urls import reverse
from django.utils.html import format_html

from nucleo.models import TipoUnidad, expedientes_visibles

register = template.Library()


def _visibles(context):
    """Claves de los expedientes que la cuenta puede abrir, calculadas una vez por petición de consulta."""
    request = context.get("request")
    usuario = getattr(request, "user", None) or context.get("user")
    if usuario is None:
        return set()
    guardar = request is not None and request.method == "GET"
    if guardar and hasattr(request, "_expedientes_visibles"):
        return request._expedientes_visibles
    claves = set(expedientes_visibles(usuario).values_list("pk", flat=True))
    if guardar:
        request._expedientes_visibles = claves
    return claves


def quien_lo_atiende(expediente):
    estado = expediente.estado
    if estado.final:
        return "expediente concluido"
    tipo = (estado.tipo_unidad_bandeja or "").split(",")[0].strip()
    if tipo == TipoUnidad.DELEGACION and expediente.delegacion_id:
        return f"lo atiende {expediente.delegacion.nombre}"
    if tipo == TipoUnidad.DIRECCION:
        return "lo atiende el área responsable del programa"
    if tipo in TipoUnidad.values:
        return f"lo atiende {TipoUnidad(tipo).label}"
    return "lo atiende otra unidad"


@register.simple_tag(takes_context=True)
def folio_expediente(context, expediente, pestana="", clase=""):
    """El folio como enlace al expediente si la cuenta lo puede abrir; si no, como texto con quién lo atiende."""
    if expediente.pk in _visibles(context):
        url = reverse("recepcion:expediente", args=[expediente.folio]) + (f"?pestana={pestana}" if pestana else "")
        return format_html('<a class="{}" href="{}">{}</a>', clase, url, expediente.folio)
    return format_html('<span class="{}" data-prueba="folio-sin-acceso" title="{}">{} <span class="text-secondary small">'
                       '({})</span></span>', clase, quien_lo_atiende(expediente), expediente.folio,
                       quien_lo_atiende(expediente))


@register.simple_tag(takes_context=True)
def folio_acuse(context, acuse):
    """El acuse como enlace si la cuenta puede abrir su expediente (o es de una sesión); si no, solo el folio."""
    usuario = getattr(context.get("request"), "user", None) or context.get("user")
    if acuse.expediente_id is None:
        permitido = usuario is not None and (usuario.is_superuser or usuario.unidad_id is not None)
    else:
        permitido = acuse.expediente_id in _visibles(context)
    if permitido:
        return format_html('<a href="{}" target="_blank">{}</a>', reverse("nucleo:acuse", args=[acuse.folio]), acuse.folio)
    return format_html('<span data-prueba="acuse-sin-acceso">{}</span>', acuse.folio)
