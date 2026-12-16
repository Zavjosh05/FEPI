"""W-79 · Etiquetas de plantilla para firmas autógrafas y sellos institucionales SVG."""
from django import template

from nucleo.firmas_graficas import firma_autografa_svg, sello_institucional_svg

register = template.Library()


@register.simple_tag
def firma_autografa(nombre, cargo="", firmado=True, ancho=180, alto=54, tinta="#14264f", semilla=None):
    """Devuelve el ``<svg>`` inline de firma autógrafa para el firmante dado."""
    return firma_autografa_svg(
        nombre,
        cargo,
        semilla=semilla,
        ancho=ancho,
        alto=alto,
        tinta=tinta,
        firmado=bool(firmado),
    )


@register.simple_tag
def sello_probosque(unidad="PROBOSQUE", fecha=None, leyenda="ESTADO DE MÉXICO", color="#4a2c5a", tam=86):
    """Devuelve el ``<svg>`` inline del sello circular institucional."""
    return sello_institucional_svg(
        unidad=unidad or "PROBOSQUE",
        fecha=fecha,
        leyenda=leyenda,
        color=color,
        tam=tam,
    )
