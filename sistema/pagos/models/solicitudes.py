"""HU-5.1 · Solicitud de pago: el oficio de la Delegación, el comprobante de la cuenta y la solicitud de cada
ministración con la copia de sus soportes."""
from django.conf import settings
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords

from nucleo.models import Acuse, Expediente


class EstadoSolicitud(models.TextChoices):
    """Ciclo de la solicitud de una ministración. HU-5.1 la deja ``enviada``; HU-5.2 la revisa, la devuelve, la acepta
    y la paga (o la remite a la Fiduciaria en PSAHEM).

    El oficio de solicitud de pago y los comprobantes de cuenta bancaria se guardan en ``nucleo.Documento`` (C1).
    """

    BORRADOR = "borrador", "Por enviar"
    ENVIADA = "enviada", "Enviada a Administración y Finanzas"
    DEVUELTA = "devuelta", "Devuelta con observaciones"
    ACEPTADA = "aceptada", "Aceptada por Administración y Finanzas"
    REMITIDA = "remitida", "Remitida a la Fiduciaria"
    PAGADA = "pagada", "Pagada"


def ruta_comprobante(instancia, nombre):
    """Compatibilidad con migraciones históricas (consolidado en ``nucleo.Documento``)."""
    exp = instancia.expediente
    return f"pagos/{exp.ejercicio.anio}/{exp.folio}/{nombre}"


class SolicitudPago(models.Model):
    """Solicitud de pago de una ministración de un expediente: una por expediente y número de ministración. Guarda
    la copia de los soportes que tenía al enviarse y la fecha y hora del envío a Administración y Finanzas."""

    expediente = models.ForeignKey(Expediente, on_delete=models.PROTECT, related_name="solicitudes_pago")
    ministracion = models.PositiveIntegerField(help_text="Número de la ministración (1 = primera).")
    periodo = models.CharField(max_length=7, blank=True, db_index=True,
                               help_text="Periodo mensual asociado (ej. 2026-01 en PEG).")
    porcentaje = models.DecimalField(max_digits=6, decimal_places=2)
    importe = models.DecimalField(max_digits=14, decimal_places=2, help_text="El de nucleo.montos.monto_aprobado.")
    tipo_pago = models.CharField(max_length=30, help_text="Clave de datos/pagos.json (tipos_pago).")
    estado = models.CharField(max_length=15, choices=EstadoSolicitud.choices, default=EstadoSolicitud.BORRADOR)
    preparada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    preparada_en = models.DateTimeField(default=timezone.now)
    enviada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+")
    enviada_en = models.DateTimeField(null=True, blank=True, help_text="Fecha y hora del envío a Administración y Finanzas.")
    envios = models.PositiveIntegerField(default=0, help_text="Veces que se envió (una devuelta se corrige y se reenvía).")
    acuse_envio = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    soportes = models.JSONField(default=list, blank=True, help_text="Copia de los soportes al momento del envío.")
    observaciones = models.TextField(blank=True)

    history = HistoricalRecords()

    class Meta:
        ordering = ["expediente__folio", "ministracion"]
        unique_together = [("expediente", "ministracion")]
        verbose_name = "solicitud de pago"
        verbose_name_plural = "solicitudes de pago"

    def __str__(self):
        return self.folio

    @property
    def folio(self):
        return f"{self.expediente.folio}/M{self.ministracion}"

    @property
    def enviada(self):
        return self.enviada_en is not None

    @property
    def remision(self):
        p = getattr(self, "pago", None)
        return p if (p is not None and p.remitida_en is not None) else None

    @property
    def cheque(self):
        p = getattr(self, "pago", None)
        return p if (p is not None and bool(p.numero_cheque)) else None
