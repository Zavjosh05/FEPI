"""Filtros de plantilla para los campos de archivo (D-68)."""
from django import template

register = template.Library()


@register.filter
def accept_requisito(revision, expediente):
    """Extensiones admitidas del requisito de una revisión (``{{ r|accept_requisito:exp }}``), para el atributo
    ``accept`` de su campo de archivo. Recibe el expediente ya cargado para no consultar uno por renglón."""
    from nucleo.archivos import accept
    from recepcion import formularios_dinamicos

    exts, _, _ = formularios_dinamicos.extensiones_para_requisito(expediente.ejercicio, revision.requisito)
    return accept(exts)
