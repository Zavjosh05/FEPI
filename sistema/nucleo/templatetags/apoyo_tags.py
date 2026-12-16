"""Tipo de apoyo de PS (planta y dinero, o planta y asesoría) para los documentos del expediente."""
from django import template

from nucleo import montos

register = template.Library()


@register.filter
def tipo_apoyo(expediente):
    return montos.tipo_apoyo(expediente)
