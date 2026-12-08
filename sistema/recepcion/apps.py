from django.apps import AppConfig


class RecepcionConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "recepcion"
    verbose_name = "M1 · Recepción y expediente"

    def ready(self):
        from nucleo import extensiones

        from .pasos import siguiente_paso

        if siguiente_paso not in extensiones.SIGUIENTES_PASOS:
            extensiones.SIGUIENTES_PASOS.append(siguiente_paso)

        if fuentes_trazabilidad not in extensiones.TRAZABILIDAD:
            extensiones.TRAZABILIDAD.append(fuentes_trazabilidad)

        if panel_visitas_bandeja not in extensiones.PANELES_BANDEJA:
            extensiones.PANELES_BANDEJA.append(panel_visitas_bandeja)

        from . import demo_antecedentes
        if demo_antecedentes.cargar_antecedentes_demo not in extensiones.DEMOS:
            extensiones.DEMOS.append(demo_antecedentes.cargar_antecedentes_demo)


def panel_visitas_bandeja(request):
    """Panel «Visitas por realizar» en la bandeja de la Delegación (HU-1.3, Cambio 1)."""
    from nucleo.models import TipoUnidad
    from . import servicios

    if not request.user.is_authenticated or request.user.tipo_unidad != TipoUnidad.DELEGACION:
        return None
    visitas = list(servicios.visitas_por_realizar(request.user)[:50])
    if not visitas:
        return None
    return {
        "plantilla": "recepcion/_panel_visitas.html",
        "contexto": {"visitas_pendientes": visitas, "total_visitas_pendientes": len(visitas)},
    }


def fuentes_trazabilidad(expediente):
    """Registros del módulo M1 en la pestaña «Trazabilidad»."""
    from .models import ObservacionValidacion, Poligono, RevisionRequisito, Validacion, VisitaCampo

    return [
        ("Revisión de requisito", RevisionRequisito.history.filter(expediente_id=expediente.pk)),
        ("Polígono", Poligono.history.filter(expediente_id=expediente.pk)),
        ("Visita de campo", VisitaCampo.history.filter(expediente_id=expediente.pk)),
        ("Validación", Validacion.history.filter(expediente_id=expediente.pk)),
        ("Observación de la validación", ObservacionValidacion.history.filter(
            validacion_id__in=list(Validacion.objects.filter(expediente=expediente).values_list("pk", flat=True)))),
    ]
