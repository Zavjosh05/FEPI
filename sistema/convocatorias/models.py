"""Modelos del catálogo de programas históricos, convocatorias, bloques libres y documentos oficiales (HU-8.3)."""
import html
import re
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.safestring import mark_safe
from simple_history.models import HistoricalRecords

from nucleo.models import Ejercicio, Programa


def renderizar_markdown_seguro(texto):
    """Convierte un subconjunto sencillo de Markdown a HTML seguro (escapa HTML primero, sin XSS)."""
    if not texto:
        return ""
    lineas = texto.replace("\r\n", "\n").split("\n")
    salida = []
    en_lista = False

    def formato_linea(linea):
        s = html.escape(linea)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
        return s

    for raw in lineas:
        s = raw.strip()
        if not s:
            if en_lista:
                salida.append("</ul>")
                en_lista = False
            continue
        if s.startswith("- ") or s.startswith("* "):
            if not en_lista:
                salida.append("<ul class='mb-2'>")
                en_lista = True
            salida.append(f"<li>{formato_linea(s[2:].strip())}</li>")
            continue
        if en_lista:
            salida.append("</ul>")
            en_lista = False
        if s.startswith("### "):
            salida.append(f"<h4 class='h6 fw-semibold mt-2'>{formato_linea(s[4:].strip())}</h4>")
        elif s.startswith("## "):
            salida.append(f"<h3 class='h6 fw-semibold mt-2'>{formato_linea(s[3:].strip())}</h3>")
        else:
            salida.append(f"<p class='mb-2'>{formato_linea(s)}</p>")
    if en_lista:
        salida.append("</ul>")
    return mark_safe("\n".join(salida))


class ProgramaHistorico(models.Model):
    """Nombre anterior de un programa en años pasados (ej. PROCARBONO → CC, PRORRIM → MFS)."""

    programa = models.ForeignKey(Programa, on_delete=models.CASCADE, related_name="nombres_historicos")
    nombre = models.CharField(max_length=250)
    anios = models.CharField(max_length=60, blank=True, help_text="Ej. 2016-2023 o 2019.")
    nota = models.CharField(max_length=300, blank=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ["programa__clave", "nombre"]
        verbose_name = "nombre histórico de programa"
        verbose_name_plural = "nombres históricos de programas"

    def __str__(self):
        return f"{self.nombre} ({self.anios or 'histórico'}) → {self.programa.clave}"


class EstadoConvocatoria(models.TextChoices):
    BORRADOR = "borrador", "Borrador"
    PUBLICADA = "publicada", "Publicada"
    CERRADA = "cerrada", "Cerrada"
    RESULTADOS = "resultados", "Resultados publicados"
    ARCHIVADA = "archivada", "Archivada"


class Convocatoria(models.Model):
    """Convocatoria anual de un programa de PROBOSQUE (HU-8.3 / HU-8.1)."""

    programa = models.ForeignKey(Programa, on_delete=models.PROTECT, related_name="convocatorias")
    ejercicio = models.ForeignKey(
        Ejercicio, null=True, blank=True, on_delete=models.PROTECT, related_name="convocatorias",
    )
    anio = models.PositiveIntegerField()
    titulo = models.CharField(max_length=250)
    estado = models.CharField(
        max_length=20, choices=EstadoConvocatoria.choices, default=EstadoConvocatoria.BORRADOR,
    )
    abre_recepcion = models.BooleanField(
        default=True,
        help_text="Si está activo, habilita recepción en el sistema (requiere reglas cargadas del programa).",
    )
    fecha_publicacion = models.DateField(null=True, blank=True)
    apertura_recepcion = models.DateField(null=True, blank=True)
    cierre_recepcion = models.DateField(null=True, blank=True)
    fecha_resultados = models.DateField(null=True, blank=True)
    fechas_demostracion = models.BooleanField(
        default=False,
        help_text="Marca visible «fecha de demostración» (no corresponde a las fechas oficiales de las ROP, DEC-8).",
    )
    resumen = models.TextField(blank=True, help_text="Descripción breve en lenguaje claro.")
    quien_puede = models.TextField(blank=True, help_text="Población objetivo y tipos de persona.")
    quien_no_puede = models.TextField(blank=True, help_text="Supuestos de inelegibilidad de las ROP.")
    que_apoya = models.TextField(blank=True, help_text="Conceptos y montos de apoyo con su numeral.")
    superficie_texto = models.TextField(blank=True, help_text="Superficie mínima, máxima y reglas de conjunto.")
    obligaciones = models.TextField(blank=True, help_text="Obligaciones principales, plazos y causas de cancelación.")
    donde_entrega = models.TextField(blank=True, help_text="Delegaciones receptoras y horario de atención.")
    contacto = models.TextField(blank=True, help_text="Domicilio central, teléfonos y medios de contacto.")
    creada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
    )
    creada_en = models.DateTimeField(default=timezone.now)
    actualizada_en = models.DateTimeField(auto_now=True)
    history = HistoricalRecords()

    class Meta:
        unique_together = [("programa", "anio")]
        ordering = ["-anio", "programa__clave"]
        verbose_name = "convocatoria"
        verbose_name_plural = "convocatorias"

    def __str__(self):
        return f"{self.programa.clave} {self.anio} · {self.titulo}"

    @property
    def tiene_solicitudes(self):
        return bool(self.ejercicio_id and self.ejercicio.expedientes.exists())

    @property
    def recepcion_permanente(self):
        """Las reglas dejan abierta la recepción todo el ejercicio, sin fecha límite (PEG, Convocatoria base quinta)."""
        plazo = self.ejercicio.plazo("recepcion_solicitudes") if self.ejercicio_id else None
        return plazo is not None and plazo.fecha_fin is None and plazo.unidad == "sin_plazo_fijo"

    @property
    def cierre_vigente(self):
        """Fecha en que cierra la recepción; ``None`` si el programa recibe solicitudes de forma permanente."""
        if self.recepcion_permanente:
            return None
        cierre = self.cierre_recepcion
        if cierre is None:
            return None
        from nucleo.plazos import vigencia_pruebas_activa

        # C3.1: en modo de pruebas solo se mueve el calendario de demostración; una convocatoria oficial cierra en su fecha.
        if (vigencia_pruebas_activa() and self.fechas_demostracion and self.estado == EstadoConvocatoria.PUBLICADA
                and self.abre_recepcion):
            hoy = timezone.localdate()
            if cierre < hoy:
                return hoy + timedelta(days=30)
        return cierre

    def motivo_sin_recepcion(self, fecha=None):
        """Por qué la ventanilla no recibe solicitudes de esta convocatoria ese día (vacío si las recibe)."""
        hoy = fecha or timezone.localdate()
        if self.estado == EstadoConvocatoria.BORRADOR:
            return "la convocatoria aún no se publica"
        if self.estado != EstadoConvocatoria.PUBLICADA:
            return f"la convocatoria está «{self.get_estado_display()}»"
        if not self.abre_recepcion:
            return "la convocatoria es informativa y no abre recepción en el sistema"
        if self.apertura_recepcion and hoy < self.apertura_recepcion:
            return f"la recepción abre el {self.apertura_recepcion:%d/%m/%Y}"
        cierre = self.cierre_vigente
        if cierre and hoy > cierre:
            from nucleo.plazos import vigencia_pruebas_activa

            if vigencia_pruebas_activa() and self.fechas_demostracion:
                return ""
            return f"la recepción cerró el {cierre:%d/%m/%Y}"
        return ""

    def estado_publico(self, fecha=None):
        """Etiqueta y estilo del estado visible en la página pública según el reloj actual."""
        hoy = fecha or timezone.localdate()
        if self.estado == EstadoConvocatoria.RESULTADOS:
            return {"clave": "resultados", "etiqueta": "Resultados publicados", "color": "primary", "abierta": False}
        if self.estado == EstadoConvocatoria.CERRADA:
            return {"clave": "cerrada", "etiqueta": "Cerrada", "color": "secondary", "abierta": False}
        if self.estado == EstadoConvocatoria.ARCHIVADA:
            return {"clave": "archivada", "etiqueta": "Archivada", "color": "secondary", "abierta": False}
        if self.estado == EstadoConvocatoria.BORRADOR:
            return {"clave": "borrador", "etiqueta": "Borrador (no pública)", "color": "warning", "abierta": False}
        # Publicada: depende de fechas de recepción
        if self.apertura_recepcion and hoy < self.apertura_recepcion:
            return {
                "clave": "proxima",
                "etiqueta": f"Abre el {self.apertura_recepcion:%d/%m/%Y}",
                "color": "info",
                "abierta": False,
            }
        if self.abre_recepcion and self.recepcion_permanente:
            return {"clave": "abierta", "etiqueta": "Recepción permanente", "color": "success", "abierta": True}
        cierre = self.cierre_vigente
        if cierre and hoy <= cierre:
            return {
                "clave": "abierta",
                "etiqueta": f"Recepción abierta hasta el {cierre:%d/%m/%Y}",
                "color": "success",
                "abierta": True,
            }
        if cierre and hoy > cierre:
            from nucleo.plazos import modo_atemporal_activo

            if modo_atemporal_activo() and self.fechas_demostracion:
                return {
                    "clave": "abierta",
                    "etiqueta": f"Recepción abierta (demostración · cierre {cierre:%d/%m/%Y})",
                    "color": "success",
                    "abierta": True,
                }
            if self.fecha_resultados and hoy >= self.fecha_resultados:
                return {"clave": "resultados", "etiqueta": "Resultados publicados", "color": "primary", "abierta": False}
            return {"clave": "cerrada", "etiqueta": "Cerrada", "color": "secondary", "abierta": False}
        return {"clave": "publicada", "etiqueta": "Publicada (informativa)", "color": "success", "abierta": True}


class TipoDocumentoConvocatoria(models.TextChoices):
    ROP = "rop", "Reglas de Operación (ROP)"
    CONVOCATORIA = "convocatoria", "Convocatoria"
    FORMATO = "formato", "Formato editable"
    GUIA = "guia", "Guía o manual"
    LISTADO = "listado", "Listado de resultados"
    FE_ERRATAS = "fe_erratas", "Fe de erratas"
    MAPA = "mapa", "Mapa o capa de referencia"
    OTRO = "otro", "Otro documento"


class DocumentoConvocatoria(models.Model):
    """Documento oficial enlazado o adjunto a una convocatoria (ROP, formatos, guías, listados)."""

    convocatoria = models.ForeignKey(Convocatoria, on_delete=models.CASCADE, related_name="documentos")
    tipo = models.CharField(max_length=20, choices=TipoDocumentoConvocatoria.choices)
    titulo = models.CharField(max_length=250)
    url_oficial = models.URLField(max_length=500, blank=True)
    archivo = models.FileField(upload_to="convocatorias/%Y/", blank=True, max_length=300)
    formato_archivo = models.CharField(max_length=20, blank=True, help_text="Ej. PDF, DOCX.")
    tamano_texto = models.CharField(max_length=40, blank=True, help_text="Ej. 450 KB.")
    disponible = models.BooleanField(default=True, help_text="Actualizado por el verificador de enlaces oficiales.")
    fecha = models.DateField(null=True, blank=True)
    orden = models.PositiveIntegerField(default=0)
    history = HistoricalRecords()

    class Meta:
        ordering = ["orden", "id"]
        verbose_name = "documento de convocatoria"
        verbose_name_plural = "documentos de convocatoria"

    def __str__(self):
        return f"{self.convocatoria.programa.clave} {self.convocatoria.anio} · {self.titulo}"

    @property
    def ruta_local_estatica(self):
        """Resuelve ``ruta_local`` desde ``datos/convocatorias_2026.json`` sin alterar el esquema de BD (A-11)."""
        return _mapa_rutas_locales_convocatorias().get(
            (self.convocatoria.programa.clave, self.convocatoria.anio, self.titulo), ""
        )

    @property
    def enlace(self):
        if self.archivo:
            return self.archivo.url
        ruta_local = self.ruta_local_estatica
        if ruta_local:
            from django.templatetags.static import static

            return static(ruta_local)
        return self.url_oficial

    @property
    def etiqueta_tipo(self):
        if self.tipo == TipoDocumentoConvocatoria.FORMATO and (self.formato_archivo or "").upper() == "PDF":
            return "Formato oficial"
        return self.get_tipo_display()


def _mapa_rutas_locales_convocatorias():
    """Mapa ``(clave_programa, anio, titulo) -> ruta_local`` cargado de ``datos/convocatorias_2026.json``."""
    import json
    from functools import lru_cache

    return _cargar_mapa_rutas_locales()


from functools import lru_cache as _lru_cache


@_lru_cache(maxsize=1)
def _cargar_mapa_rutas_locales():
    import json

    ruta = settings.DATOS_DIR / "convocatorias_2026.json"
    if not ruta.exists():
        return {}
    with open(ruta, encoding="utf-8") as f:
        data = json.load(f)
    res = {}
    for c in data.get("convocatorias", []):
        prog = c.get("programa")
        anio = int(c.get("anio", 2026))
        for d in c.get("documentos", []):
            if d.get("ruta_local"):
                res[(prog, anio, d.get("titulo", ""))] = d["ruta_local"]
    return res


class BloqueConvocatoria(models.Model):
    """Sección libre en Markdown seguro (hace escalable la convocatoria sin migraciones)."""

    convocatoria = models.ForeignKey(Convocatoria, on_delete=models.CASCADE, related_name="bloques")
    titulo = models.CharField(max_length=200)
    contenido_md = models.TextField(help_text="Texto en Markdown sencillo (sin HTML crudo).")
    es_faq = models.BooleanField(default=False, help_text="Mostrar en la sección de preguntas frecuentes.")
    orden = models.PositiveIntegerField(default=0)
    history = HistoricalRecords()

    class Meta:
        ordering = ["orden", "id"]
        verbose_name = "bloque de convocatoria"
        verbose_name_plural = "bloques de convocatoria"

    def __str__(self):
        return f"{self.convocatoria} · {self.titulo}"

    @property
    def contenido_html(self):
        return renderizar_markdown_seguro(self.contenido_md)


class TipoCampoExtra(models.TextChoices):
    TEXTO = "texto", "Texto"
    NUMERO = "numero", "Número"
    FECHA = "fecha", "Fecha"
    URL = "url", "Enlace"
    BOOLEANO = "booleano", "Sí / No"


class CampoExtra(models.Model):
    """Dato estructurado adicional para convocatorias de programas nuevos sin migraciones."""

    convocatoria = models.ForeignKey(Convocatoria, on_delete=models.CASCADE, related_name="campos_extra")
    clave = models.CharField(max_length=60)
    etiqueta = models.CharField(max_length=150)
    tipo = models.CharField(max_length=20, choices=TipoCampoExtra.choices, default=TipoCampoExtra.TEXTO)
    valor = models.TextField(blank=True)
    orden = models.PositiveIntegerField(default=0)
    history = HistoricalRecords()

    class Meta:
        unique_together = [("convocatoria", "clave")]
        ordering = ["orden", "id"]
        verbose_name = "campo extra de convocatoria"
        verbose_name_plural = "campos extra de convocatoria"

    def __str__(self):
        return f"{self.etiqueta}: {self.valor[:40]}"


class ResultadoEjercicio(models.Model):
    """Estadísticas consolidadas por programa y año (HU-8.2, Paso 06, DEC-9).

    Los datos de muestra (``es_demostracion=True``) solo se permiten para el ejercicio 2026 y se borran
    automáticamente al cerrar el ejercicio 2026 (HU-6.3), reemplazados por las cifras reales del sistema.
    """

    programa = models.ForeignKey(Programa, on_delete=models.PROTECT, related_name="resultados_ejercicio")
    anio = models.PositiveIntegerField()
    nombre_historico = models.CharField(
        max_length=250, blank=True,
        help_text="Nombre que tenía el programa en ese año (ej. PROCARBONO, PRORRIM).",
    )
    fuente = models.CharField(max_length=350, blank=True)
    url_fuente = models.URLField(max_length=500, blank=True)
    es_demostracion = models.BooleanField(
        default=False,
        help_text="Solo permitido para 2026: muestra la leyenda «Datos de muestra» y se borra al cerrar 2026.",
    )
    personas_solicitantes = models.PositiveIntegerField(null=True, blank=True)
    personas_beneficiarias = models.PositiveIntegerField(null=True, blank=True)
    hombres = models.PositiveIntegerField(null=True, blank=True)
    mujeres = models.PositiveIntegerField(null=True, blank=True)
    nucleos_agrarios = models.PositiveIntegerField(null=True, blank=True)
    grupos_prioritarios = models.PositiveIntegerField(null=True, blank=True)
    superficie_apoyada_ha = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    monto_ejercido = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    municipios_atendidos = models.PositiveIntegerField(null=True, blank=True)
    solicitudes_no_factibles = models.PositiveIntegerField(null=True, blank=True)
    lista_espera = models.PositiveIntegerField(null=True, blank=True)
    incumplidas = models.PositiveIntegerField(null=True, blank=True)
    reintegros_monto = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    notas = models.TextField(blank=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    history = HistoricalRecords()

    class Meta:
        unique_together = [("programa", "anio", "es_demostracion")]
        ordering = ["-anio", "programa__clave"]
        verbose_name = "resultado de ejercicio"
        verbose_name_plural = "resultados de ejercicios"

    def __str__(self):
        marca = " (muestra)" if self.es_demostracion else ""
        return f"{self.programa.clave} {self.anio}{marca}"

    def clean(self):
        super().clean()
        if self.es_demostracion and self.anio != 2026:
            raise ValidationError(
                "Los datos de muestra (dummy) solo están permitidos para el ejercicio 2026 (DEC-9)."
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
