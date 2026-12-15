"""HU-5.2 y HU-5.3 · Pago de la ministración: la revisión de Administración y Finanzas y el pago consolidado
(transferencia, cheque excepcional, depósito o ciclo completo de remisión a Fiduciaria y cheque en PSAHEM)."""
from django.conf import settings
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords

from nucleo.models import Acuse, Notificacion

from .solicitudes import SolicitudPago


class ResultadoRevision(models.TextChoices):
    ACEPTADA = "aceptada", "Aceptada"
    DEVUELTA = "devuelta", "Devuelta con observaciones"


class RevisionSolicitud(models.Model):
    """Revisión de una solicitud por Administración y Finanzas: la acepta o la devuelve al área responsable con
    observaciones. Una solicitud devuelta puede tener varias revisiones (se corrige y se reenvía)."""

    solicitud = models.ForeignKey(SolicitudPago, on_delete=models.PROTECT, related_name="revisiones")
    resultado = models.CharField(max_length=10, choices=ResultadoRevision.choices)
    envio = models.PositiveIntegerField(default=1, help_text="Número de envío de la solicitud que se revisó.")
    observaciones = models.TextField(blank=True)
    revisada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    revisada_en = models.DateTimeField(default=timezone.now)
    acuse = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    history = HistoricalRecords()

    class Meta:
        ordering = ["-revisada_en", "-id"]
        verbose_name = "revisión de solicitud de pago"
        verbose_name_plural = "revisiones de solicitudes de pago"

    def __str__(self):
        return f"{self.solicitud.folio}: {self.get_resultado_display()}"


class TipoPagoRegistrado(models.TextChoices):
    TRANSFERENCIA = "transferencia", "Transferencia electrónica"
    CHEQUE_EXCEPCIONAL = "cheque_excepcional", "Cheque (caso excepcional)"
    DEPOSITO = "deposito", "Depósito al Guardabosque"
    CHEQUE_FIDUCIARIA = "cheque_fiduciaria", "Cheque (Fiduciaria PSAHEM)"


class Pago(models.Model):
    """Pago de una ministración: uno por solicitud (cubre tanto transferencia/depósito/cheque excepcional como
    la remisión a la Fiduciaria y el ciclo de cheque de PSAHEM, sin llaves redundantes en 3FN)."""

    solicitud = models.OneToOneField(SolicitudPago, on_delete=models.PROTECT, related_name="pago")
    importe = models.DecimalField(max_digits=14, decimal_places=2)
    tipo = models.CharField(max_length=20, choices=TipoPagoRegistrado.choices)
    referencia = models.CharField(max_length=120, blank=True,
                                  help_text="Referencia de la transferencia o depósito, o número de cheque.")
    fecha_pago = models.DateField(null=True, blank=True, help_text="Fecha en que se realizó el pago.")
    motivo_cheque = models.TextField(blank=True, help_text="Obligatorio en el cheque: es un caso excepcional.")
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                       related_name="+")
    registrado_en = models.DateTimeField(null=True, blank=True)
    acuse = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                              help_text="Acuse del pago directo o de la remisión a la Fiduciaria (PSAHEM).")
    aviso = models.ForeignKey(Notificacion, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                              help_text="Aviso de pago a la persona beneficiaria por conducto de la Delegación.")
    # PEG · Solo se fija el reporte individual si se cubre un único mes. El acuse conserva todos
    # los periodos de la ministración. La recepción se verifica una vez por depósito (10.1 fr. XV).
    periodo = models.CharField(max_length=7, blank=True, db_index=True,
                               help_text="Periodo mensual asociado (ej. 2026-01 en PEG).")
    reporte = models.ForeignKey("ejecucion.Comprobacion", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="pagos_respaldados",
                                help_text="Reporte mensual que respalda este pago (PEG).")
    recepcion_confirmada_en = models.DateTimeField(null=True, blank=True,
                                                   help_text="Fecha y hora en que se confirmó la recepción del pago.")
    recepcion_confirmada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                                 on_delete=models.PROTECT, related_name="+")
    acuse_recepcion = models.ForeignKey("ejecucion.Comprobacion", null=True, blank=True, on_delete=models.SET_NULL,
                                        related_name="pagos_confirmados",
                                        help_text="Comprobación (acuse de depósito) que respalda la recepción del pago.")
    recepcion_verificada_en = models.DateTimeField(null=True, blank=True,
                                                   help_text="Fecha y hora en que Delegación o Finanzas verificó la recepción.")
    recepcion_verificada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                                 on_delete=models.PROTECT, related_name="+")
    # PSAHEM · Remisión a la Fiduciaria (HU-5.2, ROP PSAHEM 10.1 fr. X)
    remitida_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+")
    remitida_en = models.DateTimeField(null=True, blank=True, help_text="Fecha y hora de la remisión a la Fiduciaria.")
    recibida_en = models.DateTimeField(null=True, blank=True,
                                       help_text="Cuando la Secretaría Técnica recibió la solicitud del área (envío de HU-5.1).")
    vence_remision = models.DateField(null=True, blank=True, help_text="Fin de los 5 días hábiles de la Secretaría Técnica.")
    en_plazo = models.BooleanField(default=True)
    oficio_remision = models.CharField(max_length=120, blank=True, help_text="Oficio o referencia de la remisión.")
    observaciones_remision = models.TextField(blank=True)
    # PSAHEM · Cheque de la Fiduciaria (HU-5.3, ROP PSAHEM 8.1.7 fr. XVI)
    numero_cheque = models.CharField(max_length=40, unique=True, null=True, blank=True, help_text="Número de cheque (PSAHEM).")
    emitido_en = models.DateField(null=True, blank=True, help_text="Fecha de emisión del cheque.")
    emitido_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+")
    cheque_registrado_en = models.DateTimeField(null=True, blank=True)
    acuse_emision = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    enviado_en = models.DateTimeField(null=True, blank=True, help_text="Fecha y hora del envío del cheque a la Delegación.")
    enviado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+")
    acuse_envio = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    entregado_en = models.DateTimeField(null=True, blank=True, help_text="Fecha y hora de la entrega del cheque a la persona.")
    entregado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                      related_name="+")
    recibe_nombre = models.CharField(max_length=250, blank=True, help_text="Quién recibe: la persona o su representante.")
    acuse_entrega = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    vence_cobro = models.DateField(null=True, blank=True)
    cobrado_en = models.DateField(null=True, blank=True)
    cobro_registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                             related_name="+")
    aviso_cobro = models.CharField(max_length=15, blank=True, help_text="Último aviso de revisar_plazos: por_vencer o vencido.")

    history = HistoricalRecords()

    class Meta:
        ordering = ["-fecha_pago", "-remitida_en", "-id"]
        verbose_name = "pago de ministración"
        verbose_name_plural = "pagos de ministraciones"

    def __str__(self):
        if self.numero_cheque:
            return f"Cheque {self.numero_cheque} · {self.solicitud.folio}"
        return f"Pago de {self.solicitud.folio}"

    @property
    def expediente(self):
        return self.solicitud.expediente

    @property
    def expediente_id(self):
        return self.solicitud.expediente_id

    @property
    def ministracion(self):
        return self.solicitud.ministracion

    @property
    def persona(self):
        return self.solicitud.expediente.solicitante

    @property
    def delegacion(self):
        return self.solicitud.expediente.delegacion

    @property
    def delegacion_id(self):
        return self.solicitud.expediente.delegacion_id

    @property
    def es_fiduciaria(self):
        return self.tipo == TipoPagoRegistrado.CHEQUE_FIDUCIARIA

    @property
    def es_pago_directo(self):
        return self.fecha_pago is not None and not self.es_fiduciaria

    @property
    def remitido(self):
        return self.remitida_en is not None

    @property
    def remision(self):
        return self if self.remitido else None

    @property
    def numero(self):
        return self.numero_cheque

    @property
    def vence_el(self):
        return self.vence_remision

    @property
    def oficio(self):
        return self.oficio_remision

    @property
    def observaciones(self):
        return self.observaciones_remision

    @property
    def enviado(self):
        return self.enviado_en is not None

    @property
    def entregado(self):
        return self.entregado_en is not None

    @property
    def cobrado(self):
        return self.cobrado_en is not None

    @property
    def recepcion_estado(self):
        if not self.es_pago_directo:
            return "pendiente_envio"
        if self.recepcion_verificada_en is not None:
            return "verificado"
        if self.acuse_recepcion_id and getattr(self.acuse_recepcion, "revision_resultado", "") == "devuelto":
            return "observado"
        if self.recepcion_confirmada_en is not None:
            return "recibido_por_verificar"
        return "enviado"

    @property
    def recepcion_etiqueta(self):
        return {
            "pendiente_envio": "Pendiente de envío",
            "enviado": "Enviado · por confirmar recepción",
            "recibido_por_verificar": "Recepción confirmada · por verificar",
            "verificado": "Recepción verificada",
            "observado": "Acuse observado · por corregir",
        }.get(self.recepcion_estado, self.recepcion_estado)

    @property
    def situacion(self):
        if self.cobrado:
            return "Cobrado"
        if self.entregado:
            return "Entregado, por cobrar"
        if self.enviado:
            return "En la Delegación, por entregar"
        return "Emitido, por enviar"
