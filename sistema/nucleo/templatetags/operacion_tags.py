"""Etiquetas de plantilla de las pantallas de operación de la Parte B (W-51).

Resuelven en la plantilla los permisos y los datos de la visita de campo sin tocar las vistas de recepción (B-03, B-04).
"""
from django import template

register = template.Library()


@register.simple_tag
def puede_programar_visita(usuario, exp):
    """B-03 · La Delegación asigna la visita o pide la corrección del polígono desde «Ubicación»."""
    from recepcion import campo

    return campo.puede_programar_visita(usuario, exp)


@register.simple_tag
def archivos_de_visita(visita):
    """B-04 · Archivos generados al cerrar la visita: ``{"poligono": [...], "fotos": [...]}``."""
    from recepcion import campo

    if visita is None:
        return {"poligono": [], "fotos": []}
    return campo.archivos_de_visita(visita)


@register.simple_tag
def visitas_del_expediente(exp):
    """B-03 · Visitas del expediente, de la más reciente a la más antigua."""
    return list(exp.visitas_campo.select_related("tecnico", "poligono", "constancia").order_by("-asignada_en", "-id"))


@register.filter
def extension(nombre):
    """Extensión en minúsculas de un nombre de archivo («.geojson», «.zip»…)."""
    texto = str(nombre or "").lower()
    punto = texto.rfind(".")
    return texto[punto:] if punto > 0 else ""
