"""HU-6.3 · Cierre del ejercicio: el cierre de cada expediente con sus resultados finales, y el cierre anual del programa
(publicación del padrón de personas beneficiarias e informe anual al Comité con su envío y su recepción)."""
from django.conf import settings
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords

from nucleo.models import Acuse, Ejercicio, Expediente


class CierreExpediente(models.Model):
    """El expediente quedó cerrado con lo aprobado, verificado, pagado y reintegrado que se ve en ``resumen`` (copia al cerrar)."""

    expediente = models.OneToOneField(Expediente, on_delete=models.PROTECT, related_name="cierre")
    tipo = models.CharField(max_length=20, help_text="Clave de datos/seguimiento.json (cierre.cierre_expediente.tipos).")
    resumen = models.JSONField(default=dict, blank=True, help_text="Aprobado, verificado, pagado, reintegrado y liberado al cerrar.")
    motivo = models.TextField(blank=True)
    cerrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    cerrado_en = models.DateTimeField(default=timezone.now)
    acuse = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    history = HistoricalRecords()

    class Meta:
        ordering = ["-cerrado_en", "-id"]
        verbose_name = "cierre de expediente"
        verbose_name_plural = "cierres de expedientes"

    def __str__(self):
        return f"{self.expediente.folio} · cierre"


def ruta_informe(instancia, nombre):
    return f"seguimiento/{instancia.ejercicio.anio}/{instancia.ejercicio.programa.clave}/informe/{nombre}"


class CierreEjercicio(models.Model):
    """Cierre anual consolidado de un programa y ejercicio: unifica la constancia de publicación del padrón y el informe
    anual enviado al Comité con su recepción (ambos 1:1 con ``Ejercicio``)."""

    ejercicio = models.OneToOneField(Ejercicio, on_delete=models.PROTECT, related_name="cierre_ejercicio")
    # Publicación del padrón de personas beneficiarias
    publicada_en = models.DateTimeField(null=True, blank=True)
    publicada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    acuse_padron = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    fundamento = models.CharField(max_length=300, blank=True)
    # Informe anual al Comité (envío y recepción)
    resumen = models.JSONField(default=dict, blank=True, help_text="Totales y diferencias al enviar el informe.")
    archivo = models.FileField(upload_to=ruta_informe, max_length=300, blank=True)
    huella = models.CharField(max_length=64, blank=True)
    enviado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    enviado_en = models.DateTimeField(null=True, blank=True, help_text="Fecha y hora del envío al Comité.")
    acuse_informe = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    sesion = models.ForeignKey("dictamen.SesionComite", null=True, blank=True, on_delete=models.SET_NULL, related_name="informes_anuales")
    recibido_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    recibido_en = models.DateTimeField(null=True, blank=True)
    acuse_recepcion = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    observaciones = models.TextField(blank=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "cierre del ejercicio"
        verbose_name_plural = "cierres de ejercicios"

    def __str__(self):
        return f"Cierre {self.ejercicio}"

    @property
    def acuse(self):
        """Compatibilidad: devuelve el acuse del informe si ya se envió; si no, el del padrón."""
        return self.acuse_informe or self.acuse_padron
