"""HU-3.2 · Modelos de contrato (con sus versiones y la validación de la Unidad Jurídica), contratos elaborados
y, preparado para el sprint 3, el adendum (ampliación de plazo por causa externa en MFS).

Las ROP no traen el texto del modelo de Contrato de Adhesión ni del Convenio de Concertación (R-07): el área
responsable lo registra y la Unidad Jurídica lo valida (S2-04). Cada cambio del texto crea una **versión**
nueva que queda sin validar; un contrato se elabora siempre sobre una versión validada y la conserva.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords

from nucleo.models import Acuse, Ejercicio, Expediente


class TipoModelo(models.TextChoices):
    CONTRATO_ADHESION = "contrato_adhesion", "Contrato de Adhesión"
    CONVENIO_CONCERTACION = "convenio_concertacion", "Convenio de Concertación"
    ADENDUM = "adendum", "Adendum"


class EstadoVersion(models.TextChoices):
    PENDIENTE = "pendiente", "Por validar"
    VALIDADA = "validada", "Validada por la Unidad Jurídica"
    DEVUELTA = "devuelta", "Devuelta con observaciones"


class ModeloContrato(models.Model):
    """Un modelo (por programa-ejercicio y tipo) con sus versiones; la vigente es la última."""

    ejercicio = models.ForeignKey(Ejercicio, on_delete=models.PROTECT, related_name="modelos_contrato")
    tipo = models.CharField(max_length=30, choices=TipoModelo.choices)
    nombre = models.CharField(max_length=200)
    es_base = models.BooleanField(default=False, help_text="Plantilla base propia del sistema (borrador por validar).")
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    creado_en = models.DateTimeField(default=timezone.now)

    history = HistoricalRecords()

    class Meta:
        ordering = ["ejercicio", "tipo", "nombre"]
        unique_together = [("ejercicio", "tipo", "nombre")]
        verbose_name = "modelo de contrato"
        verbose_name_plural = "modelos de contrato"

    def __str__(self):
        return f"{self.nombre} ({self.ejercicio})"

    @property
    def vigente(self):
        """Última versión del texto (la que cuenta para elaborar contratos)."""
        return self.versiones.order_by("-numero").first()

    @property
    def validado(self):
        v = self.vigente
        return v is not None and v.estado == EstadoVersion.VALIDADA

    @property
    def por_validar_base(self):
        """Plantilla base del sistema que aún no se valida: se muestra con la marca «BORRADOR – modelo por validar»."""
        return self.es_base and not self.validado


class VersionModelo(models.Model):
    modelo = models.ForeignKey(ModeloContrato, on_delete=models.CASCADE, related_name="versiones")
    numero = models.PositiveIntegerField()
    texto = models.TextField(help_text="Plantilla con campos «{{campo}}» que se llenan con los datos del expediente.")
    estado = models.CharField(max_length=12, choices=EstadoVersion.choices, default=EstadoVersion.PENDIENTE)
    creada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    creada_en = models.DateTimeField(default=timezone.now)
    revisada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+")
    revisada_en = models.DateTimeField(null=True, blank=True, help_text="Fecha y hora de la validación o devolución.")
    observaciones = models.TextField(blank=True, help_text="Observaciones de la Unidad Jurídica.")

    history = HistoricalRecords()

    class Meta:
        ordering = ["modelo", "-numero"]
        unique_together = [("modelo", "numero")]

    def __str__(self):
        return f"{self.modelo.nombre}, versión {self.numero}"


class EstadoContrato(models.TextChoices):
    ELABORADO = "elaborado", "Elaborado"
    ENVIADO = "enviado", "Enviado a la Delegación"
    FIRMADO = "firmado", "Firmado"
    SIN_FIRMA = "sin_firma", "Sin firma en plazo"
    LIBERADO = "liberado", "Recurso liberado"


class Firmante(models.TextChoices):
    PERSONA = "persona", "La persona beneficiaria"
    REPRESENTANTE = "representante", "Su representante"


class TipoFirma(models.TextChoices):
    AUTOGRAFA = "autografa", "Firma autógrafa digitalizada"
    ELECTRONICA = "electronica", "Firma electrónica (e.firma: .cer, .key y contraseña)"


def ruta_contrato(instancia, nombre):
    exp = getattr(instancia, "expediente", None) or instancia.contrato.expediente  # el adendum cuelga del contrato
    return f"contratos/{exp.ejercicio.anio}/{nombre}"


def ruta_firma(instancia, nombre):
    exp = getattr(instancia, "expediente", None) or instancia.contrato.expediente
    return f"contratos/{exp.ejercicio.anio}/firmados/{exp.folio}/{nombre}"


class Contrato(models.Model):
    """El contrato (o convenio) de una solicitud aprobada: elaboración, envío, firma y control de plazo (uno por expediente)."""

    expediente = models.OneToOneField(Expediente, on_delete=models.PROTECT, related_name="contrato")
    folio = models.CharField(max_length=40, unique=True, null=True, blank=True, editable=False)
    version_modelo = models.ForeignKey(VersionModelo, null=True, blank=True, on_delete=models.PROTECT, related_name="contratos")
    tipo = models.CharField(max_length=30, choices=TipoModelo.choices, blank=True)
    texto = models.TextField(blank=True, help_text="Texto del modelo con los datos del expediente (copia de lo elaborado).")
    datos = models.JSONField(default=dict, blank=True, help_text="Datos con los que se llenó el modelo.")
    archivo = models.FileField(upload_to=ruta_contrato, max_length=300, blank=True)
    huella = models.CharField(max_length=64, blank=True, help_text="SHA-256 del PDF.")
    elaborado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    elaborado_en = models.DateTimeField(null=True, blank=True)
    rehechos = models.PositiveIntegerField(default=0, help_text="Veces que se rehízo antes de enviarlo.")
    estado = models.CharField(max_length=12, choices=EstadoContrato.choices, default=EstadoContrato.ELABORADO)
    enviado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+")
    enviado_en = models.DateTimeField(null=True, blank=True, help_text="Fecha y hora del envío a la Delegación.")
    acuse_envio = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    # Firma del contrato (HU-3.3)
    firmado_en = models.DateTimeField(null=True, blank=True, help_text="Fecha y hora de la firma.")
    firmante = models.CharField(max_length=15, choices=Firmante.choices, blank=True)
    firmante_nombre = models.CharField(max_length=250, blank=True)
    firma_tipo = models.CharField(max_length=20, choices=TipoFirma.choices, default=TipoFirma.AUTOGRAFA)
    firma_cadena_original = models.TextField(blank=True, help_text="Cadena original de la firma electrónica (e.firma).")
    firma_sello = models.TextField(
        blank=True,
        help_text="Firma electrónica RSA-SHA256 en Base64 generada con la llave privada (.key) y verificable con el certificado.",
    )
    firma_certificado_serie = models.CharField(
        max_length=64, blank=True,
        help_text="Número de serie real del certificado X.509 (e.firma).",
    )
    firma_certificado_pem = models.TextField(
        blank=True,
        help_text="Certificado público X.509 en formato PEM (e.firma) para verificar la firma sin SECRET_KEY.",
    )
    archivo_firmado = models.FileField(upload_to=ruta_firma, max_length=300, blank=True, help_text="Contrato firmado, digitalizado.")
    huella_firma = models.CharField(max_length=64, blank=True, help_text="SHA-256 del archivo firmado.")
    verificacion_firma = models.JSONField(default=list, blank=True, help_text="Puntos verificados: clave, texto y si se cumple.")
    fecha_programada = models.DateField(null=True, blank=True, help_text="Fecha programada de firma (R-03).")
    fecha_liberacion = models.DateField(null=True, blank=True, help_text="Vencimiento para liberar el recurso (R-03).")
    en_fecha_programada = models.BooleanField(default=True)
    dentro_de_plazo = models.BooleanField(default=True, help_text="La firma es anterior al vencimiento para liberar.")
    observaciones_firma = models.TextField(blank=True)
    firma_registrada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                             related_name="+")
    firma_registrada_en = models.DateTimeField(null=True, blank=True)
    acuse_firma = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    # Contrato sin firma en plazo y liberación del recurso (HU-3.3, P-08)
    vencio_el = models.DateField(null=True, blank=True, help_text="Vencimiento para liberar el recurso que pasó.")
    senalado_en = models.DateTimeField(null=True, blank=True)
    motivo_sin_firma = models.TextField(blank=True)
    liberado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+")
    liberado_en = models.DateTimeField(null=True, blank=True)
    motivo_liberacion = models.TextField(blank=True)
    acuse_liberacion = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    history = HistoricalRecords()

    class Meta:
        ordering = ["-elaborado_en", "-senalado_en", "-id"]

    def __str__(self):
        return f"{self.folio or 'Sin firma'} · {self.expediente.folio}"

    @property
    def elaborado(self):
        return bool(self.folio)

    @property
    def enviado(self):
        return self.enviado_en is not None

    @property
    def firmado(self):
        return self.firmado_en is not None

    @property
    def sin_firma(self):
        return self.senalado_en is not None

    @property
    def liberado(self):
        return self.liberado_en is not None

    @property
    def situacion(self):
        """«En la fecha programada» o «Fuera de la fecha programada» (antes del vencimiento para liberar)."""
        return "En la fecha programada" if self.en_fecha_programada else "Fuera de la fecha programada"

    @property
    def contrato(self):
        return self

    @property
    def acuse(self):
        return self.acuse_firma

    @property
    def verificacion(self):
        return self.verificacion_firma

    @property
    def observaciones(self):
        return self.observaciones_firma

    @property
    def registrada_por(self):
        return self.firma_registrada_por

    @property
    def registrada_en(self):
        return self.firma_registrada_en

    @property
    def motivo(self):
        return self.motivo_sin_firma

    @property
    def tipo_firma(self):
        return self.firma_tipo

    def get_tipo_firma_display(self):
        return self.get_firma_tipo_display()

    @property
    def cadena_original(self):
        return self.firma_cadena_original

    @property
    def sello_digital(self):
        return self.firma_sello

    @property
    def certificado_serie(self):
        return self.firma_certificado_serie

    @property
    def certificado_pem(self):
        return self.firma_certificado_pem

    @property
    def elementos(self):
        from nucleo.models import TipoDocumento

        return self.expediente.documentos.filter(tipo=TipoDocumento.FORMALIZACION).order_by("id")


class Adendum(models.Model):
    """Preparado para el sprint 3 (sin pantalla ni servicio): adendum o ampliación de plazo ligada a un contrato.

    La función M3.2 incluye la ampliación de plazo por causa externa en MFS; MFS aún no tiene archivo de reglas
    (llegan en el sprint 3), por eso solo queda el modelo de datos."""

    contrato = models.ForeignKey(Contrato, on_delete=models.PROTECT, related_name="adendums")
    version_modelo = models.ForeignKey(VersionModelo, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    motivo = models.TextField(help_text="Causa externa que justifica la ampliación.")
    plazo_original = models.DateField(null=True, blank=True)
    plazo_nuevo = models.DateField(null=True, blank=True)
    archivo = models.FileField(upload_to=ruta_contrato, max_length=300, blank=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    creado_en = models.DateTimeField(default=timezone.now)

    history = HistoricalRecords()

    class Meta:
        ordering = ["contrato", "creado_en"]
        verbose_name = "adendum"
        verbose_name_plural = "adendums"

    def __str__(self):
        return f"Adendum de {self.contrato.folio}"
