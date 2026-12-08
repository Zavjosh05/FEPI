from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from . import models


class DocumentoEnLinea(admin.TabularInline):
    model = models.DocumentoConvocatoria
    extra = 0


class BloqueEnLinea(admin.TabularInline):
    model = models.BloqueConvocatoria
    extra = 0


class CampoExtraEnLinea(admin.TabularInline):
    model = models.CampoExtra
    extra = 0


@admin.register(models.ProgramaHistorico)
class ProgramaHistoricoAdmin(SimpleHistoryAdmin):
    list_display = ["nombre", "programa", "anios"]
    list_filter = ["programa"]
    search_fields = ["nombre", "programa__clave"]


@admin.register(models.Convocatoria)
class ConvocatoriaAdmin(SimpleHistoryAdmin):
    list_display = ["programa", "anio", "titulo", "estado", "abre_recepcion", "apertura_recepcion", "cierre_recepcion"]
    list_filter = ["estado", "anio", "programa", "fechas_demostracion"]
    search_fields = ["titulo", "programa__clave", "programa__nombre"]
    inlines = [DocumentoEnLinea, BloqueEnLinea, CampoExtraEnLinea]


@admin.register(models.DocumentoConvocatoria)
class DocumentoConvocatoriaAdmin(SimpleHistoryAdmin):
    list_display = ["convocatoria", "tipo", "titulo", "formato_archivo", "disponible", "orden"]
    list_filter = ["tipo", "disponible"]


@admin.register(models.BloqueConvocatoria)
class BloqueConvocatoriaAdmin(SimpleHistoryAdmin):
    list_display = ["convocatoria", "titulo", "es_faq", "orden"]
    list_filter = ["es_faq"]


@admin.register(models.CampoExtra)
class CampoExtraAdmin(SimpleHistoryAdmin):
    list_display = ["convocatoria", "clave", "etiqueta", "tipo", "orden"]


@admin.register(models.ResultadoEjercicio)
class ResultadoEjercicioAdmin(SimpleHistoryAdmin):
    list_display = ["programa", "anio", "es_demostracion", "personas_beneficiarias", "superficie_apoyada_ha", "monto_ejercido"]
    list_filter = ["anio", "es_demostracion", "programa"]
    search_fields = ["programa__clave", "nombre_historico", "fuente"]
