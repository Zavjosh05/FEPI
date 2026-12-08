from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.gis.admin import GISModelAdmin
from simple_history.admin import SimpleHistoryAdmin

from . import models


@admin.register(models.Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ["username", "first_name", "last_name", "unidad", "rfc", "curp", "debe_cambiar_contrasena", "is_active"]
    list_filter = ["unidad__tipo", "unidad", "is_active", "debe_cambiar_contrasena"]
    fieldsets = UserAdmin.fieldsets + (("PROBOSQUE", {"fields": ["unidad", "cargo", "rfc", "curp", "debe_cambiar_contrasena", "motivo_cambio_unidad"]}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("PROBOSQUE", {"fields": ["unidad", "cargo", "rfc", "curp"]}),)


@admin.register(models.RolUsuario)
class RolUsuarioAdmin(SimpleHistoryAdmin):
    list_display = ["usuario", "rol", "asignado_por", "asignado_en"]
    list_filter = ["rol"]
    search_fields = ["usuario__username", "usuario__first_name", "usuario__last_name"]


class MunicipioEnLinea(admin.TabularInline):
    model = models.Municipio
    fields = ["clave", "nombre"]
    readonly_fields = ["clave", "nombre"]
    extra = 0
    can_delete = False
    show_change_link = True


@admin.register(models.Unidad)
class UnidadAdmin(admin.ModelAdmin):
    list_display = ["nombre", "clave", "tipo", "sede", "asignacion_confirmada"]
    list_filter = ["tipo", "asignacion_confirmada"]
    search_fields = ["nombre", "clave"]
    filter_horizontal = ["programas"]
    inlines = [MunicipioEnLinea]


@admin.register(models.Tecnico)
class TecnicoAdmin(SimpleHistoryAdmin):
    list_display = ["clave", "nombre", "tipo", "delegacion", "usuario", "rfn", "vigente", "activo"]
    list_filter = ["tipo", "delegacion", "vigente", "activo", "programas"]
    search_fields = ["clave", "nombre", "rfn", "registro_conafor", "usuario__username"]
    filter_horizontal = ["programas"]


@admin.register(models.Municipio)
class MunicipioAdmin(GISModelAdmin):
    list_display = ["nombre", "clave", "delegacion"]
    list_filter = ["delegacion"]
    list_editable = ["delegacion"]
    search_fields = ["nombre"]


@admin.register(models.DiaInhabil)
class DiaInhabilAdmin(admin.ModelAdmin):
    list_display = ["fecha", "descripcion", "fuente"]
    date_hierarchy = "fecha"


class RequisitoEnLinea(admin.TabularInline):
    model = models.Requisito
    fields = ["clave", "vigente", "texto", "aplica_en_refrendo", "es_documento_legal", "opcional", "condicion"]
    extra = 0


class PlazoEnLinea(admin.TabularInline):
    model = models.Plazo
    fields = ["clave", "cantidad", "unidad", "fundamento"]
    extra = 0


@admin.register(models.Programa)
class ProgramaAdmin(admin.ModelAdmin):
    list_display = ["clave", "nombre", "usa_poligono"]


@admin.register(models.Ejercicio)
class EjercicioAdmin(admin.ModelAdmin):
    list_display = ["programa", "anio", "fecha_inicio", "fecha_fin", "vigente", "vigencia_supuesta", "generado_de",
                    "reglas_cargadas", "archivo_reglas"]
    list_filter = ["programa", "anio", "vigente"]
    inlines = [PlazoEnLinea, RequisitoEnLinea]
    readonly_fields = ["reglas_cargadas", "generado_de", "datos"]
    actions = ["generar_anio_siguiente"]

    @admin.action(description="Generar el ejercicio del año siguiente (copia las reglas con las fechas recorridas)")
    def generar_anio_siguiente(self, request, queryset):
        from django.contrib import messages
        from django.core.exceptions import ValidationError

        from .ejercicios import generar_ejercicio

        for ej in queryset.select_related("programa"):
            try:
                nuevo = generar_ejercicio(ej.programa, ej.anio + 1, desde=ej.anio)
            except ValidationError as e:
                self.message_user(request, f"{ej}: {' '.join(e.messages)}", messages.WARNING)
                continue
            self.message_user(request, f"{nuevo} generado del {nuevo.fecha_inicio:%d/%m/%Y} al {nuevo.fecha_fin:%d/%m/%Y}, en "
                                       "preparación: revise sus plazos y márquelo como vigente para abrir el registro.")


@admin.register(models.Requisito)
class RequisitoAdmin(admin.ModelAdmin):
    list_display = ["clave", "ejercicio", "titulo", "vigente", "aplica_en_refrendo", "es_documento_legal", "opcional"]
    list_filter = ["ejercicio", "vigente", "es_documento_legal", "aplica_en_refrendo"]
    filter_horizontal = ["tipos_persona", "modalidades"]
    search_fields = ["clave", "texto"]


@admin.register(models.Plazo)
class PlazoAdmin(admin.ModelAdmin):
    list_display = ["clave", "ejercicio", "cantidad", "unidad", "fundamento"]
    list_filter = ["ejercicio", "unidad"]


for m in [models.TipoPersona, models.Modalidad, models.MontoApoyo, models.Ministracion]:
    admin.site.register(m)


@admin.register(models.Estado)
class EstadoAdmin(admin.ModelAdmin):
    list_display = ["clave", "nombre", "tipo_unidad_bandeja", "flujo_alterno", "final", "orden"]


@admin.register(models.Transicion)
class TransicionAdmin(admin.ModelAdmin):
    list_display = ["origen", "destino", "tipo_unidad", "accion", "programa", "requiere_motivo"]
    list_filter = ["tipo_unidad", "programa"]


@admin.register(models.Persona)
class PersonaAdmin(SimpleHistoryAdmin):
    list_display = ["nombre", "tipo", "curp", "rfn"]
    search_fields = ["nombre", "curp", "rfn"]


@admin.register(models.Predio)
class PredioAdmin(SimpleHistoryAdmin):
    list_display = ["folio", "nombre", "municipio", "titular"]
    search_fields = ["folio", "nombre"]


@admin.register(models.Expediente)
class ExpedienteAdmin(SimpleHistoryAdmin):
    list_display = ["folio", "ejercicio", "predio", "estado", "delegacion", "fecha_recepcion"]
    list_filter = ["ejercicio", "estado", "delegacion"]
    search_fields = ["folio", "predio__nombre", "solicitante__nombre"]
    readonly_fields = ["estado"]  # el estado solo cambia con Expediente.cambiar_estado


@admin.register(models.Acuse)
class AcuseAdmin(admin.ModelAdmin):
    list_display = ["folio", "titulo", "expediente", "fecha_hora", "emitido_por"]
    search_fields = ["folio", "expediente__folio"]


@admin.register(models.Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ["fecha_hora", "expediente", "tipo", "usuario", "descripcion"]
    list_filter = ["tipo"]


@admin.register(models.Notificacion)
class NotificacionAdmin(SimpleHistoryAdmin):
    list_display = ["expediente", "tipo", "asunto", "delegacion", "enviada_en", "notificada_en", "medio"]
    list_filter = ["tipo", "medio", "delegacion"]
    search_fields = ["expediente__folio", "asunto"]
