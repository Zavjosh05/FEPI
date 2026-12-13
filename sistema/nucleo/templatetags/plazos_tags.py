"""U23 · Presentación común de plazos del expediente y de las obligaciones del portal."""
from django import template

from nucleo import avisos, plazos

register = template.Library()


@register.simple_tag
def plazos_expediente(usuario, expediente):
    if expediente.estado.final:
        return []
    return avisos.plazos_visibles(usuario, expediente=expediente)


@register.simple_tag
def plazo_pendiente(expediente, pendiente):
    # Las devoluciones conservan la fecha de la entrega original, no un plazo nuevo de corrección.
    if pendiente["estado"] == "devuelto" or not pendiente["fecha_limite"]:
        return None
    if pendiente["periodo"]:
        return plazos.indicador_fecha(pendiente["fecha_limite"])
    v = plazos.vencimiento(expediente, "entrega_comprobacion")
    return v.indicador() if v and v.tiene_fecha else None
