"""Módulo M2 · Dictamen y Comité (modelos compartidos por las cuatro historias).

- HU-2.1: DictamenTecnico (con su documento en PDF, adjunto al expediente).
- HU-2.2: DictamenJuridico (con su documento en PDF), RevisionPropiedad (acreditación de la propiedad o legal posesión
  del predio), PersonaIncumplida (Listado de Personas Beneficiarias Incumplidas) y PredioSancionado (predios con
  procedimiento o sanción).
- HU-2.3: SesionComite (tipo aprobación), DocumentoSesion y ResolucionSesion (listados del acta).
- HU-2.4: SesionComite (tipo seguimiento), Acuerdo (incidentes y reasignaciones) y MovimientoListado (quién sale de
  la lista de personas beneficiarias y quién entra de la lista de espera).
"""
from decimal import Decimal

from django.conf import settings
from django.contrib.gis.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords

from nucleo.models import Acuse, Documento, Ejercicio, Expediente, Municipio, Persona, Predio, Programa, Unidad


# ----------------------------------------------------------------------------- HU-2.1
class ResultadoTecnico(models.TextChoices):
    FACTIBLE = "factible", "Factible"
    NO_FACTIBLE = "no_factible", "No factible"


class DictamenTecnico(models.Model):
    expediente = models.OneToOneField(Expediente, on_delete=models.CASCADE, related_name="dictamen_tecnico")
    resultado = models.CharField(max_length=20, choices=ResultadoTecnico.choices)
    motivo = models.TextField()
    superficie_factible_ha = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    verificacion = models.JSONField(default=list, help_text="Lista de verificación con los criterios del programa.")
    analisis = models.JSONField(default=dict, help_text="Análisis cartográfico al momento de dictaminar.")
    fecha_limite = models.DateField(null=True, blank=True, help_text="Vencimiento del plazo de dictaminación.")
    dentro_de_plazo = models.BooleanField(null=True, blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    fecha_hora = models.DateTimeField(default=timezone.now)
    folio = models.CharField(max_length=40, unique=True, null=True, blank=True, editable=False,
                             help_text="Folio del documento del dictamen (DT-programa-año-consecutivo).")
    documento = models.ForeignKey(Documento, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                  help_text="Documento del dictamen en PDF, adjunto al expediente.")
    huella = models.CharField(max_length=64, blank=True, help_text="SHA-256 del PDF del dictamen.")
    history = HistoricalRecords()

    class Meta:
        verbose_name = "dictamen técnico"
        verbose_name_plural = "dictámenes técnicos"

    def __str__(self):
        return f"{self.expediente.folio} · {self.get_resultado_display()}"


# ----------------------------------------------------------------------------- HU-2.2
class ResultadoJuridico(models.TextChoices):
    PROCEDENTE = "procedente", "Procedente"
    NO_PROCEDENTE = "no_procedente", "No procedente"


class _VistaPropiedad:
    """Vista de lectura de los campos de propiedad integrados en ``DictamenJuridico`` (C4)."""

    __slots__ = ("_d",)

    def __init__(self, dictamen):
        self._d = dictamen

    def __getattr__(self, nombre):
        return getattr(self._d, f"propiedad_{nombre}")


class DictamenJuridico(models.Model):
    expediente = models.OneToOneField(Expediente, on_delete=models.CASCADE, related_name="dictamen_juridico")
    resultado = models.CharField(max_length=20, choices=ResultadoJuridico.choices)
    motivo = models.TextField()
    cotejo = models.JSONField(default=list, help_text="Coincidencias con el Listado y los predios sancionados.")
    documentacion = models.JSONField(default=list, blank=True,
                                     help_text="Revisión de cada documento legal: clave, requisito, válido y observación.")
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    fecha_hora = models.DateTimeField(default=timezone.now)
    folio = models.CharField(max_length=40, unique=True, null=True, blank=True, editable=False,
                             help_text="Folio del documento del dictamen (DJ-programa-año-consecutivo).")
    documento = models.ForeignKey(Documento, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                  help_text="Documento del dictamen en PDF, adjunto al expediente.")
    huella = models.CharField(max_length=64, blank=True, help_text="SHA-256 del PDF del dictamen.")
    # Acreditación de la propiedad o legal posesión del predio (CC 8.1.1.2 fr. VII; inelegibles 8.1.1.1 fr. VII).
    propiedad_tipo_documento = models.CharField(max_length=40, blank=True,
                                                help_text="Clave de datos/dictamen.json → propiedad.tipos_documento.")
    propiedad_nombre_documento = models.CharField(max_length=200, blank=True,
                                                  help_text="Nombre del tipo de documento al dictaminar.")
    propiedad_numero_documento = models.CharField(max_length=120, blank=True,
                                                  help_text="Número de escritura, certificado, inscripción o folio del documento.")
    propiedad_fecha_documento = models.DateField(null=True, blank=True)
    propiedad_titular_documento = models.CharField(max_length=250, blank=True,
                                                   help_text="Nombre que aparece como propietario o poseedor.")
    propiedad_titular_coincide = models.BooleanField(default=False,
                                                     help_text="El documento está a nombre del titular de la solicitud.")
    propiedad_superficie_documento_ha = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True,
                                                            help_text="Superficie que ampara el documento.")
    propiedad_superficie_predio_ha = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True,
                                                         help_text="Superficie del polígono vigente (o la solicitada) al dictaminar.")
    propiedad_superficie_suficiente = models.BooleanField(default=False,
                                                          help_text="El documento ampara la superficie que se apoya.")
    propiedad_vigente_hasta = models.DateField(null=True, blank=True,
                                               help_text="Vigencia (constancia de posesión, usufructo, arrendamiento).")
    propiedad_vigente = models.BooleanField(default=False, help_text="El documento está vigente para el ejercicio.")
    propiedad_sin_conflicto = models.BooleanField(default=False,
                                                  help_text="No hay evidencia de conflicto de propiedad, posesión o representación.")
    propiedad_observaciones = models.TextField(blank=True)
    propiedad_acreditada = models.BooleanField(default=False,
                                               help_text="Se acredita la propiedad o legal posesión (todas las condiciones).")
    propiedad_motivos = models.JSONField(default=list, blank=True, help_text="Por qué no se acredita, si es el caso.")
    history = HistoricalRecords()

    class Meta:
        verbose_name = "dictamen jurídico"
        verbose_name_plural = "dictámenes jurídicos"

    def __str__(self):
        return f"{self.expediente.folio} · {self.get_resultado_display()}"

    @property
    def propiedad(self):
        return _VistaPropiedad(self) if self.propiedad_tipo_documento else None


class PersonaIncumplida(models.Model):
    """Registro del Listado de Personas Beneficiarias Incumplidas de PROBOSQUE."""

    nombre = models.CharField(max_length=250)
    curp = models.CharField("CURP", max_length=18, blank=True)
    rfc = models.CharField("RFC", max_length=13, blank=True)
    persona = models.ForeignKey(Persona, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    programa = models.ForeignKey(Programa, null=True, blank=True, on_delete=models.SET_NULL, related_name="incumplidas",
                                 help_text="Programa del incumplimiento.")
    anio = models.PositiveSmallIntegerField("Año", null=True, blank=True, help_text="Ejercicio del incumplimiento.")
    motivo = models.TextField()
    acuerdo = models.CharField(max_length=200, blank=True, help_text="Acuerdo del Comité que ordenó la inscripción.")
    fecha_inscripcion = models.DateField(default=timezone.localdate)
    activa = models.BooleanField(default=True, help_text="Desactivar (no borrar) si se da de baja del Listado.")
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    history = HistoricalRecords()

    class Meta:
        ordering = ["nombre"]
        verbose_name = "persona en el Listado de Incumplidas"
        verbose_name_plural = "Listado de Personas Beneficiarias Incumplidas"

    def __str__(self):
        return self.nombre


class TipoSancion(models.TextChoices):
    PROCEDIMIENTO = "procedimiento", "Procedimiento administrativo en curso"
    SANCION = "sancion", "Sanción administrativa"


class PredioSancionado(models.Model):
    """Predio con procedimiento administrativo o sanción por la normatividad forestal."""

    predio = models.ForeignKey(Predio, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    descripcion_predio = models.CharField(max_length=250, help_text="Nombre o ubicación del predio.")
    municipio = models.ForeignKey(Municipio, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    tipo = models.CharField(max_length=20, choices=TipoSancion.choices)
    descripcion = models.TextField()
    autoridad = models.CharField(max_length=200, blank=True)
    fecha = models.DateField(default=timezone.localdate)
    reintegro_realizado = models.BooleanField(default=False,
                                              help_text="Con el reintegro hecho deja de impedir el apoyo (CC 8.1.1.1 fr. III).")
    activo = models.BooleanField(default=True)
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    history = HistoricalRecords()

    class Meta:
        ordering = ["descripcion_predio"]
        verbose_name = "predio con procedimiento o sanción"
        verbose_name_plural = "predios con procedimiento o sanción"

    def __str__(self):
        return self.descripcion_predio


# ----------------------------------------------------------------------------- HU-2.3 y HU-2.4
class TipoSesion(models.TextChoices):
    APROBACION = "aprobacion", "Sesión de aprobación"
    SEGUIMIENTO = "seguimiento", "Sesión de seguimiento"


class CaracterSesion(models.TextChoices):
    ORDINARIA = "ordinaria", "Ordinaria"
    EXTRAORDINARIA = "extraordinaria", "Extraordinaria"


class EstadoSesion(models.TextChoices):
    PREPARACION = "preparacion", "En preparación"
    CONVOCADA = "convocada", "Convocada"
    CELEBRADA = "celebrada", "Celebrada (acta registrada)"


class SesionComite(models.Model):
    ejercicio = models.ForeignKey(Ejercicio, on_delete=models.PROTECT, related_name="sesiones")
    tipo = models.CharField(max_length=20, choices=TipoSesion.choices)
    caracter = models.CharField(max_length=20, choices=CaracterSesion.choices, default=CaracterSesion.ORDINARIA)
    numero = models.CharField(max_length=60, help_text="Número o clave de la sesión.")
    fecha_hora = models.DateTimeField(help_text="Fecha y hora de celebración.")
    lugar = models.CharField(max_length=250, help_text="Lugar o plataforma digital.")
    orden_del_dia = models.TextField(help_text="Un punto por renglón.")
    integrantes = models.JSONField(default=dict, blank=True)
    estado = models.CharField(max_length=20, choices=EstadoSesion.choices, default=EstadoSesion.PREPARACION)
    capacidad = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Número máximo de expedientes que caben en esta sesión (vacío = capacidad por omisión del programa).",
    )
    presupuesto = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True,
                                      help_text="Recurso disponible para la propuesta de listados.")
    demostrativa = models.BooleanField(
        default=False, help_text="B-10: sesión inmediata de demostración; no cumple la anticipación de las Reglas.")
    convocatoria_enviada = models.DateTimeField(null=True, blank=True)
    acuse_convocatoria = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    acta_fecha = models.DateTimeField(null=True, blank=True)
    autoriza_publicacion = models.BooleanField(default=False)
    observaciones_acta = models.TextField(blank=True)
    acuse_acta = models.ForeignKey(Acuse, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    creada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    history = HistoricalRecords()

    class Meta:
        ordering = ["-fecha_hora"]
        verbose_name = "sesión del Comité"
        verbose_name_plural = "sesiones del Comité"

    def __str__(self):
        return f"{self.numero} ({self.get_tipo_display().lower()})"

    @property
    def puntos(self):
        return [p.strip() for p in self.orden_del_dia.splitlines() if p.strip()]


def ruta_documento_sesion(instancia, nombre):
    """Compatibilidad con migraciones históricas (consolidado en ``nucleo.Documento``)."""
    return f"sesiones/{instancia.sesion.ejercicio.anio}/{instancia.sesion.pk}/{nombre}"


class ResultadoListado(models.TextChoices):
    BENEFICIARIA = "beneficiaria", "Lista de Personas Beneficiarias"
    LISTA_ESPERA = "lista_espera", "Lista de espera"
    NO_FACTIBLE = "no_factible", "Lista de solicitudes No factibles"


class ResolucionSesion(models.Model):
    """Lugar de cada expediente en los listados de una sesión de aprobación."""

    sesion = models.ForeignKey(SesionComite, on_delete=models.CASCADE, related_name="resoluciones")
    expediente = models.ForeignKey(Expediente, on_delete=models.PROTECT, related_name="resoluciones_comite")
    resultado = models.CharField(max_length=20, choices=ResultadoListado.choices)
    resultado_propuesto = models.CharField(max_length=20, choices=ResultadoListado.choices)
    orden = models.PositiveIntegerField(null=True, blank=True)
    orden_propuesto = models.PositiveIntegerField(null=True, blank=True)
    monto = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    criterios = models.JSONField(default=list, blank=True, help_text="Criterios de priorización que cumple.")
    motivo_ajuste = models.TextField(blank=True, help_text="Constancia del Comité si cambió la propuesta.")
    history = HistoricalRecords()

    class Meta:
        unique_together = [("sesion", "expediente")]
        ordering = ["resultado", "orden"]

    def __str__(self):
        return f"{self.sesion.numero} · {self.expediente.folio}: {self.get_resultado_display()}"

    @property
    def ajustada(self):
        """Solo la resolución que el Comité cambió (lleva constancia); las que apenas se recorren de lugar no."""
        return bool(self.motivo_ajuste)


class ProgramacionSesion(models.Model):
    """HU-8.10 (Paso 27 · DEC-6): asignación de un expediente dictaminado a una sesión abierta del Comité,
    con su puntuación ponderada desglosada y registro de movimientos manuales con motivo."""

    expediente = models.ForeignKey(Expediente, on_delete=models.CASCADE, related_name="programaciones_sesion")
    sesion = models.ForeignKey(SesionComite, on_delete=models.CASCADE, related_name="programaciones")
    puntuacion = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0"))
    desglose = models.JSONField(default=dict, blank=True)
    programado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    programado_en = models.DateTimeField(default=timezone.now)
    movido_manualmente = models.BooleanField(default=False)
    motivo_movimiento = models.TextField(blank=True)
    vigente = models.BooleanField(default=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ["sesion__fecha_hora", "-puntuacion", "expediente__fecha_recepcion"]
        verbose_name = "programación en sesión del Comité"
        verbose_name_plural = "programaciones en sesiones del Comité"
        constraints = [
            models.UniqueConstraint(
                fields=["expediente"],
                condition=models.Q(vigente=True),
                name="una_programacion_vigente_por_expediente",
            ),
        ]

    def __str__(self):
        return f"{self.expediente.folio} → {self.sesion.numero} ({self.puntuacion} pts)"


class EstadoAcuerdo(models.TextChoices):
    PENDIENTE = "pendiente", "Pendiente"
    CUMPLIDO = "cumplido", "Cumplido"


class Acuerdo(models.Model):
    sesion = models.ForeignKey(SesionComite, on_delete=models.PROTECT, related_name="acuerdos")
    numero = models.CharField(max_length=80)
    tipo = models.CharField(max_length=40, help_text="Clave del tipo de acuerdo (datos/dictamen.json).")
    descripcion = models.TextField()
    expedientes = models.ManyToManyField(Expediente, related_name="acuerdos_comite")
    unidad_responsable = models.ForeignKey(Unidad, on_delete=models.PROTECT, related_name="acuerdos_pendientes")
    ministracion = models.PositiveIntegerField(null=True, blank=True, help_text="PSAHEM: número de ministración.")
    periodo = models.CharField(max_length=40, blank=True, help_text="PEG: periodo de reportes evaluado.")
    estado = models.CharField(max_length=20, choices=EstadoAcuerdo.choices, default=EstadoAcuerdo.PENDIENTE)
    cumplido_en = models.DateTimeField(null=True, blank=True)
    cumplido_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+")
    observaciones_cumplimiento = models.TextField(blank=True)
    registrado = models.DateTimeField(default=timezone.now)
    causa = models.TextField(blank=True, help_text="Incidente que origina el acuerdo (escrito de desistimiento, dictamen…).")
    monto_liberado = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True,
                                         help_text="Recurso que libera el acuerdo (bajas).")
    monto_reasignado = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True,
                                           help_text="Recurso que el acuerdo asigna a la lista de espera.")
    sesion_autorizada = models.ForeignKey(
        SesionComite, null=True, blank=True, on_delete=models.PROTECT, related_name="autorizaciones_publicacion",
        help_text="Acuerdo «Autorización de publicación»: sesión de aprobación cuya publicación se autoriza.")
    history = HistoricalRecords()

    class Meta:
        ordering = ["sesion", "numero"]

    def __str__(self):
        return f"{self.numero} {self.descripcion[:50]}"



class TipoMovimiento(models.TextChoices):
    SALE = "sale", "Sale de la Lista de Personas Beneficiarias"
    ENTRA = "entra", "Entra desde la Lista de espera"
    LIBERA = "libera", "Libera recurso sin salir de la lista"


class MovimientoListado(models.Model):
    """HU-2.4 y HU-6.1 · Registro único de lo que sale, entra o se libera en los listados del ejercicio.

    - ``sale``: la persona beneficiaria deja la Lista de Personas Beneficiarias (desistimiento, fallecimiento, cancelación,
      baja, sustitución por la lista de espera, caso fortuito) y libera lo no ministrado;
    - ``entra``: la solicitud de la lista de espera que pasa a la lista por reasignación (con el monto que usa);
    - ``libera``: recurso que se libera sin que la persona salga (ajuste de superficie de la verificación, reintegro
      depositado).
    Lo hace un acuerdo de seguimiento (tomado directamente por el Comité o al cumplirse la propuesta del área de M6). Sin
    acuerdo: el contrato sin firma en plazo que el área responsable liberó (HU-3.3), el ajuste de superficie y el reintegro.
    El recurso por reasignar del ejercicio es lo que salió o se liberó menos lo que entró (``seguimiento.recurso_liberado``)."""

    acuerdo = models.ForeignKey(Acuerdo, null=True, blank=True, on_delete=models.PROTECT, related_name="movimientos",
                                help_text="Vacío cuando el recurso se liberó por falta de firma del contrato en plazo (HU-3.3).")
    motivo = models.CharField(max_length=300, blank=True, help_text="Origen del movimiento cuando no viene de un acuerdo.")
    origen = models.CharField(max_length=30, blank=True,
                              help_text="Clave de datos/dictamen.json (movimientos.origenes): desistimiento, sin_firma, reintegro…")
    referencia = models.CharField(max_length=120, blank=True, help_text="Acuse o acuerdo que lo origina.")
    expediente = models.ForeignKey(Expediente, on_delete=models.PROTECT, related_name="movimientos_listado")
    movimiento = models.CharField(max_length=10, choices=TipoMovimiento.choices)
    estado_anterior = models.CharField(max_length=40)
    estado_nuevo = models.CharField(max_length=40)
    lugar_lista_espera = models.PositiveIntegerField(null=True, blank=True, help_text="Lugar que tenía en la lista de espera.")
    monto = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                help_text="Vacío cuando lo registra el sistema (ajuste de superficie de la verificación).")
    fecha_hora = models.DateTimeField(default=timezone.now)
    history = HistoricalRecords()

    class Meta:
        ordering = ["fecha_hora", "id"]
        verbose_name = "movimiento de listado"
        verbose_name_plural = "movimientos de listado"

    def __str__(self):
        origen = self.acuerdo.numero if self.acuerdo_id else self.nombre_origen
        return f"{origen} · {self.expediente.folio}: {self.get_movimiento_display()}"

    @property
    def nombre_origen(self):
        from .comun import datos_dictamen

        return datos_dictamen().get("movimientos", {}).get("origenes", {}).get(self.origen, self.origen or "Acuerdo del Comité")
