import logging

from django.apps import AppConfig
from django.conf import settings
from django.core import checks

logger = logging.getLogger(__name__)


def _debe_avisar_ac_prueba():
    from . import firma_electronica

    return (
        not settings.DEBUG
        and not getattr(settings, "EFIRMA_PERMITIR_AC_PRUEBA", False)
        and firma_electronica.es_ac_de_prueba()
    )


@checks.register(checks.Tags.security)
def verificar_ac_efirma_produccion(app_configs, **kwargs):
    """Avisa en arranque con DEBUG=False si EFIRMA_AC_DIR apunta a una AC de prueba fuera de demo/pruebas (W-03, X-03, Y-01)."""
    if _debe_avisar_ac_prueba():
        return [
            checks.Warning(
                "EFIRMA_AC_DIR apunta a una Autoridad Certificadora (AC) de prueba "
                f"({getattr(settings, 'EFIRMA_AC_DIR', '')}) con DEBUG=False.",
                hint=(
                    "En producción configure EFIRMA_AC_DIR en .env con los certificados públicos "
                    "de las AC del SAT y retire el montaje de datos_prueba_programas/.../ac_prueba "
                    "de docker-compose.yml."
                ),
                id="nucleo.W001",
            )
        ]
    return []


class NucleoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "nucleo"
    verbose_name = "Núcleo común"

    def ready(self):
        from . import avisos, correcciones, extensiones, trazabilidad

        if avisos.panel_por_vencer not in extensiones.PANELES_BANDEJA:
            extensiones.PANELES_BANDEJA.insert(0, avisos.panel_por_vencer)
        if correcciones.panel_correcciones_pendientes not in extensiones.PANELES_BANDEJA:
            extensiones.PANELES_BANDEJA.insert(1, correcciones.panel_correcciones_pendientes)
        if avisos.revisar not in extensiones.REVISIONES_PLAZO:
            extensiones.REVISIONES_PLAZO.append(avisos.revisar)

        if trazabilidad.fuentes_nucleo not in extensiones.TRAZABILIDAD:
            extensiones.TRAZABILIDAD.insert(0, trazabilidad.fuentes_nucleo)

        if _debe_avisar_ac_prueba():
            logger.warning(
                "AVISO DE SEGURIDAD (X-03): EFIRMA_AC_DIR apunta a una AC de prueba (%s) con DEBUG=False. "
                "En producción sustituya EFIRMA_AC_DIR con las AC públicas del SAT.",
                getattr(settings, "EFIRMA_AC_DIR", ""),
            )
