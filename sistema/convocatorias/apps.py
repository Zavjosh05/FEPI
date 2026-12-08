from django.apps import AppConfig


class ConvocatoriasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "convocatorias"
    verbose_name = "Convocatorias y catálogo público"

    def ready(self):
        from nucleo import extensiones

        from . import demo

        if demo.cargar_convocatorias_demo not in extensiones.DEMOS:
            extensiones.DEMOS.append(demo.cargar_convocatorias_demo)
