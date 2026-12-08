from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "PROBOSQUE · Administración de catálogos"
admin.site.site_title = "PROBOSQUE"
admin.site.index_title = "Catálogos y reglas"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("administracion/", include("convocatorias.urls_admin")),
    path("administracion/", include("nucleo.urls_admin")),
    path("recepcion/", include("recepcion.urls")),
    path("dictamen/", include("dictamen.urls")),
    path("contrato/", include("contrato.urls")),
    path("pagos/", include("pagos.urls")),
    path("ejecucion/", include("ejecucion.urls")),
    path("seguimiento/", include("seguimiento.urls")),
    path("padron/", include("seguimiento.urls_publicas")),  # HU-6.3: padron publico de personas beneficiarias
    path("convocatorias/", include("convocatorias.urls")),  # HU-8.1: convocatorias vigentes públicas
    path("historico/", include("convocatorias.urls_historico")),  # HU-8.2: histórico y estadísticas públicas
    path("portal/envios/", include("ejecucion.urls_portal")),  # HU-4.1: envíos desde el portal
    path("portal/seguimiento/", include("seguimiento.urls_portal")),  # HU-6.1: desistimiento y sustitución
    path("portal/", include("portal.urls")),
    path("", include("nucleo.urls")),
]
