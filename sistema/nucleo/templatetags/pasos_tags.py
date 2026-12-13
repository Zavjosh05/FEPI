"""Mostrar también las tareas en espera cuando recepción no tiene botón principal."""
from django import template

from nucleo.pasos import pasos_expediente

register = template.Library()


@register.simple_tag
def pasos_adicionales(usuario, exp, principal):
    if principal:
        return principal["otros"]
    return pasos_expediente(usuario, exp)
