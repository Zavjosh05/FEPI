"""Módulo M1 · Recepción y expediente.

- RevisionRequisito (HU-1.2): cada requisito aplicable queda entregado, faltante o no aplica.
- Poligono (HU-1.3): polígono levantado en campo; los anteriores se conservan (historial).
- Validacion (HU-1.4): validación de la Dirección o aviso de faltantes con fecha límite.
- ObservacionValidacion (HU-1.4): resultado y observación de la Dirección sobre cada requisito al validar (qué falta o
  por qué no es válido); el aviso de faltantes las lleva una por una.
"""
from django.conf import settings
from django.contrib.gis.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords

from nucleo.models import Acuse, Documento, Expediente, Notificacion, Persona, Requisito


class EstadoRevision(models.TextChoices):
    PENDIENTE = "pendiente", "Sin revisar"
    ENTREGADO = "entregado", "Entregado"
    FALTANTE = "faltante", "Faltante"
    NO_APLICA = "no_aplica", "No aplica"


class RevisionRequisito(models.Model):
    expediente = models.ForeignKey(Expediente, on_delete=models.CASCADE, related_name="revisiones")
    requisito = models.ForeignKey(Requisito, on_delete=models.PROTECT, related_name="revisiones")
    estado = models.CharField(max_length=20, choices=EstadoRevision.choices, default=EstadoRevision.PENDIENTE)
    documento = models.ForeignKey(Documento, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    en_archivo_probosque = models.BooleanField(
        default=False, help_text="Refrendo: la documentación obra en los archivos de PROBOSQUE (no se vuelve a pedir).",
    )
    fecha_documento = models.DateField(
        null=True, blank=True, help_text="Fecha de la documentación que obra en PROBOSQUE (para su vigencia).",
    )
    observaciones = models.CharField(max_length=500, blank=True)
    revisado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+")
    revisado_en = models.DateTimeField(null=True, blank=True)
    history = HistoricalRecords()

    class Meta:
        unique_together = [("expediente", "requisito")]
        ordering = ["requisito__orden"]
        verbose_name = "revisión de requisito"
        verbose_name_plural = "revisiones de requisitos"

    def __str__(self):
        return f"{self.expediente.folio} · {self.requisito.clave}: {self.get_estado_display()}"

    @property
    def tiene_archivo(self):
        return self.documento_id is not None

    @property
    def observacion_direccion(self):
        """Última observación de la Dirección sobre este requisito en un aviso de faltantes (HU-1.4), o None."""
        return (self.observaciones_direccion.filter(faltante=True, validacion__resultado="faltantes")
                .select_related("validacion", "respuesta").order_by("-validacion__fecha_hora", "-id").first())

    @property
    def observacion_por_resolver(self):
        """La observación de la Dirección que aún no se acepta (sin respuesta o con la respuesta por revisar), o None."""
        obs = self.observacion_direccion
        if obs is None:
            return None
        respuesta = getattr(obs, "respuesta", None)
        return obs if respuesta is None or respuesta.resolucion == ResolucionRespuesta.PENDIENTE else None


class LevantadoPor(models.TextChoices):
    DELEGACION = "delegacion", "Personal de la Delegación"
    PRESTADOR = "prestador", "Prestador de servicios forestales"


class OrigenPoligono(models.TextChoices):
    GEOJSON = "geojson", "Archivo GeoJSON"
    KML = "kml", "Archivo KML"
    SHP = "shp", "Shapefile (zip)"
    DIBUJO = "dibujo", "Dibujado en el mapa"


class TipoCambio(models.TextChoices):
    INICIAL = "inicial", "Primer polígono"
    CORRECCION = "correccion", "Corrección en el mismo lugar"
    CAMBIO_LUGAR = "cambio_lugar", "Cambio de lugar"


class UbicacionMunicipio(models.TextChoices):
    DENTRO = "dentro", "Dentro del municipio"
    PARCIAL = "parcial", "Parte fuera del municipio"
    FUERA = "fuera", "Fuera del municipio"


def ruta_poligono(instancia, nombre):
    exp = instancia.expediente
    return f"expedientes/{exp.ejercicio.anio}/{exp.folio}/poligonos/{nombre}"


class Poligono(models.Model):
    expediente = models.ForeignKey(Expediente, on_delete=models.CASCADE, related_name="poligonos")
    geom = models.MultiPolygonField(srid=4326)
    superficie_ha = models.DecimalField(max_digits=12, decimal_places=4, help_text="Calculada en EPSG:32614.")
    levantado_por = models.CharField(max_length=20, choices=LevantadoPor.choices)
    tecnico = models.ForeignKey(
        "nucleo.Tecnico", null=True, blank=True, on_delete=models.PROTECT, related_name="poligonos",
        help_text="Técnico de la Delegación o Prestador con RFN seleccionado del catálogo.",
    )
    prestador = models.ForeignKey(Persona, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    responsable = models.CharField(max_length=200, help_text="Nombre de quien levantó el polígono en campo.")
    fecha_levantamiento = models.DateField()
    origen = models.CharField(max_length=20, choices=OrigenPoligono.choices)
    archivo = models.FileField(upload_to=ruta_poligono, blank=True, max_length=300)
    vigente = models.BooleanField(default=True)
    anterior = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="posteriores")
    tipo_cambio = models.CharField(max_length=20, choices=TipoCambio.choices, default=TipoCambio.INICIAL)
    traslape_anterior_pct = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    ubicacion_municipio = models.CharField(max_length=10, choices=UbicacionMunicipio.choices)
    aviso = models.CharField(max_length=500, blank=True)
    motivo_cambio = models.CharField(max_length=500, blank=True)
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    registrado_en = models.DateTimeField(default=timezone.now)
    history = HistoricalRecords()

    class Meta:
        ordering = ["-registrado_en", "-id"]
        verbose_name = "polígono"
        verbose_name_plural = "polígonos"

    def __str__(self):
        return f"{self.expediente.folio} · {self.superficie_ha} ha ({'vigente' if self.vigente else 'anterior'})"


class ResultadoValidacion(models.TextChoices):
    VALIDADO = "validado", "Expediente validado"
    FALTANTES = "faltantes", "Aviso de faltantes"


class Validacion(models.Model):
    expediente = models.ForeignKey(Expediente, on_delete=models.CASCADE, related_name="validaciones")
    resultado = models.CharField(max_length=20, choices=ResultadoValidacion.choices)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    fecha_hora = models.DateTimeField(default=timezone.now)
    observaciones = models.TextField(blank=True)
    faltantes = models.ManyToManyField(RevisionRequisito, blank=True, related_name="avisos")
    detalle = models.JSONField(default=list, blank=True, help_text="Copia de lo revisado al momento de validar.")
    fecha_limite = models.DateField(null=True, blank=True)
    plazo_aplicado = models.CharField(max_length=300, blank=True)
    acuse = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    notificacion = models.OneToOneField(
        Notificacion, null=True, blank=True, on_delete=models.SET_NULL, related_name="validacion",
        help_text="Aviso de faltantes: su notificación por conducto de la Delegación (núcleo).",
    )
    vencimiento_avisado = models.BooleanField(default=False)
    history = HistoricalRecords()

    class Meta:
        ordering = ["-fecha_hora", "-id"]
        verbose_name = "validación"
        verbose_name_plural = "validaciones"

    def __str__(self):
        return f"{self.expediente.folio} · {self.get_resultado_display()}"

    # Compatibilidad con las pantallas de M1: la notificación vive en el núcleo.
    @property
    def notificado_en(self):
        return self.notificacion.notificada_en if self.notificacion_id else None

    @property
    def notificado_por(self):
        return self.notificacion.notificada_por if self.notificacion_id else None

    @property
    def acuse_notificacion(self):
        return self.notificacion.acuse_notificacion if self.notificacion_id else None


class OrigenObservacion(models.TextChoices):
    REGLAS = "reglas", "Revisión con las reglas"
    DIRECCION = "direccion", "Señalado por la Dirección"


class ObservacionValidacion(models.Model):
    """HU-1.4 · Lo que la Dirección dictó sobre cada requisito en una validación: válido o faltante, y su observación."""

    validacion = models.ForeignKey(Validacion, on_delete=models.CASCADE, related_name="observaciones_requisitos")
    revision = models.ForeignKey(RevisionRequisito, on_delete=models.PROTECT, related_name="observaciones_direccion")
    faltante = models.BooleanField(default=False)
    origen = models.CharField(max_length=20, choices=OrigenObservacion.choices, blank=True,
                              help_text="Quién lo marcó como faltante: la revisión con las reglas o la Dirección.")
    observacion = models.TextField(help_text="Qué falta o por qué no es válido; en los válidos, la nota de la revisión.")
    history = HistoricalRecords()

    class Meta:
        ordering = ["revision__requisito__orden", "id"]
        verbose_name = "observación de la validación"
        verbose_name_plural = "observaciones de la validación"

    def __str__(self):
        return f"{self.revision.requisito.clave}: {'Faltante' if self.faltante else 'Válido'} · {self.observacion[:60]}"


class TipoRespuesta(models.TextChoices):
    DOCUMENTO = "documento", "Documento nuevo o corregido"
    ACLARACION = "aclaracion", "Aclaración"


class ResolucionRespuesta(models.TextChoices):
    PENDIENTE = "pendiente", "Por revisar en la Dirección"
    ACEPTADA = "aceptada", "Aceptada"
    RECHAZADA = "rechazada", "Rechazada"


class RespuestaObservacion(models.Model):
    """HU-1.4 · U11 (A5): cómo se atendió una observación de la Dirección y qué se resolvió.

    La observación original no cambia. Si la respuesta se rechaza, el aviso nuevo trae otra observación con su propia
    respuesta."""

    observacion = models.OneToOneField(ObservacionValidacion, on_delete=models.PROTECT, related_name="respuesta")
    tipo = models.CharField(max_length=20, choices=TipoRespuesta.choices)
    texto = models.TextField(blank=True, help_text="Aclaración: dónde está en el documento lo que se observó.")
    documento_anterior = models.ForeignKey(Documento, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                           help_text="El documento que se devolvió.")
    documento = models.ForeignKey(Documento, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                  help_text="El documento que lo sustituye; en una aclaración, el mismo.")
    registrada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    registrada_en = models.DateTimeField(default=timezone.now)
    resolucion = models.CharField(max_length=20, choices=ResolucionRespuesta.choices,
                                  default=ResolucionRespuesta.PENDIENTE)
    motivo_resolucion = models.TextField(blank=True, help_text="Por qué la Dirección aceptó o rechazó la respuesta.")
    resuelta_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+")
    resuelta_en = models.DateTimeField(null=True, blank=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ["observacion__revision__requisito__orden", "id"]
        verbose_name = "respuesta a una observación"
        verbose_name_plural = "respuestas a observaciones"

    def __str__(self):
        return f"{self.observacion.revision.requisito.clave}: {self.get_tipo_display()} · {self.get_resolucion_display()}"


class EstadoVisita(models.TextChoices):
    ASIGNADA = "asignada", "Asignada (por realizar)"
    REALIZADA = "realizada", "Realizada"
    NO_REALIZADA = "no_realizada", "No realizada"


class ResultadoVisita(models.TextChoices):
    COINCIDE = "verificado_coincide", "Verificado: coincide con el terreno declarado"
    CON_DIFERENCIAS = "verificado_diferencias", "Verificado con diferencias"
    NO_VERIFICADO = "no_verificado", "No verificado"


class MotivoCorreccion(models.TextChoices):
    """B-02 · Motivo fijo de la corrección del polígono que se levanta en una visita nueva."""
    ERROR_LEVANTAMIENTO = "error_levantamiento", "Error en el levantamiento anterior"
    CAMBIO_LINDERO = "cambio_lindero", "Cambio de lindero"
    PETICION_DIRECCION = "peticion_direccion", "Petición de la Dirección"
    OTRO = "otro", "Otro (especifique)"


def ruta_minuta_visita(instancia, nombre):
    exp = instancia.expediente
    return f"expedientes/{exp.ejercicio.anio}/{exp.folio}/visitas/{nombre}"


class TipoCobertura(models.TextChoices):
    """B-06 · Tipo de cobertura que el técnico observa en campo."""

    PLANTACION_MADERABLE = "plantacion_maderable", "Plantación comercial maderable"
    PLANTACION_NAVIDENA = "plantacion_navidena", "Plantación de árboles de Navidad"
    REFORESTACION = "reforestacion", "Reforestación"
    BOSQUE_NATURAL = "bosque_natural", "Bosque natural"
    AGROPECUARIO = "agropecuario", "Terreno agropecuario o sin cobertura forestal"
    OTRO = "otro", "Otro"


class RespuestaCampo(models.TextChoices):
    """B-06 · Respuesta del técnico a un criterio que se confirma en la visita."""

    SI = "si", "Sí"
    NO = "no", "No"
    NO_VERIFICADO = "no_verificado", "No se pudo verificar"


class VisitaCampo(models.Model):
    """HU-1.3 · Visita técnica de campo con técnico del catálogo para verificar el terreno declarado y levantar el polígono."""

    expediente = models.ForeignKey(Expediente, on_delete=models.CASCADE, related_name="visitas_campo")
    documento_terreno = models.ForeignKey(
        Documento, null=True, blank=True, on_delete=models.SET_NULL, related_name="visitas_terreno",
        help_text="Archivo del terreno declarado por la persona solicitante (croquis, plano o polígono).",
    )
    tecnico = models.ForeignKey(
        "nucleo.Tecnico", null=True, blank=True, on_delete=models.PROTECT, related_name="visitas_campo",
        help_text="Técnico del catálogo asignado para realizar la visita de campo (vacío mientras está en la cola).",
    )
    en_cola = models.BooleanField(
        default=False, help_text="B-05: la Delegación la publicó en la cola de técnicos y nadie la ha tomado.",
    )
    tomada_en = models.DateTimeField(null=True, blank=True, help_text="Fecha y hora en que un técnico la tomó de la cola.")
    confirmaciones = models.JSONField(
        null=True, blank=True,
        help_text="B-06 · Respuesta del técnico a cada criterio que se confirma en campo: {clave: si | no | no_verificado}.",
    )
    densidad_pct = models.DecimalField(
        "densidad o cobertura medida (%)", max_digits=5, decimal_places=2, null=True, blank=True,
    )
    edad_estimada_anios = models.PositiveSmallIntegerField("edad estimada (años)", null=True, blank=True)
    tipo_cobertura = models.CharField("tipo de cobertura", max_length=30, choices=TipoCobertura.choices, blank=True)
    asignada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    asignada_en = models.DateTimeField(default=timezone.now)
    fecha_programada = models.DateField(help_text="Fecha programada de la visita técnica de campo (FO-PB-501-A).")
    lugar_reunion = models.CharField(max_length=250, help_text="Lugar de reunión acordado para la visita.")
    estado = models.CharField(max_length=20, choices=EstadoVisita.choices, default=EstadoVisita.ASIGNADA)
    motivo_reasignacion = models.CharField(max_length=500, blank=True)
    fecha_realizada = models.DateField(null=True, blank=True)
    poligono = models.ForeignKey(
        Poligono, null=True, blank=True, on_delete=models.SET_NULL, related_name="visitas_campo",
        help_text="Polígono levantado en campo durante esta visita.",
    )
    resultado = models.CharField(max_length=30, choices=ResultadoVisita.choices, blank=True)
    traslape_declarado_pct = models.DecimalField(
        max_digits=6, decimal_places=2, null=True, blank=True,
        help_text="Porcentaje de traslape entre el polígono levantado y el terreno declarado geográfico.",
    )
    diferencia_superficie_pct = models.DecimalField(
        max_digits=7, decimal_places=2, null=True, blank=True,
        help_text="Diferencia porcentual de superficie respecto a la declarada.",
    )
    minuta = models.FileField(upload_to=ruta_minuta_visita, blank=True, max_length=300)
    observaciones = models.TextField(blank=True)
    registrada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
    )
    registrada_en = models.DateTimeField(null=True, blank=True)
    motivo_correccion_tipo = models.CharField(
        max_length=30, choices=MotivoCorreccion.choices, blank=True,
        help_text="Motivo de la corrección del polígono vigente (precargado si la corrección la pidió la Delegación "
                  "o la Dirección).",
    )
    motivo_correccion = models.CharField(
        max_length=500, blank=True, help_text="Detalle del motivo de la corrección (obligatorio si el motivo es «Otro»).",
    )
    constancia = models.ForeignKey(
        "nucleo.Acuse", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
        help_text="Constancia de visita técnica emitida al cerrar la visita desde /campo/.",
    )
    history = HistoricalRecords()

    class Meta:
        ordering = ["-asignada_en", "-id"]
        verbose_name = "visita de campo"
        verbose_name_plural = "visitas de campo"

    def __str__(self):
        quien = self.tecnico.nombre if self.tecnico_id else "en cola de técnicos"
        return f"{self.expediente.folio} · {quien} ({self.get_estado_display()})"

    @property
    def texto_motivo_correccion(self):
        """«Cambio de lindero» u «Otro: detalle», listo para la constancia y el historial (B-02)."""
        if not self.motivo_correccion_tipo:
            return ""
        etiqueta = MotivoCorreccion(self.motivo_correccion_tipo).label
        if self.motivo_correccion_tipo == MotivoCorreccion.OTRO:
            etiqueta = "Otro"
        return f"{etiqueta}: {self.motivo_correccion}" if self.motivo_correccion else etiqueta

    @property
    def verificada(self):
        return (self.estado == EstadoVisita.REALIZADA
                and self.resultado in (ResultadoVisita.COINCIDE, ResultadoVisita.CON_DIFERENCIAS))
