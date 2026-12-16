from django.urls import path

from . import views

app_name = "portal"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("entrar/", views.entrar, name="entrar"),
    path("primer-acceso/", views.primer_acceso, name="primer_acceso"),
    path("consulta/", views.consulta, name="consulta"),
    path("expediente/<str:folio>/", views.expediente, name="expediente"),
    path("expediente/<str:folio>/digital/", views.expediente_digital, name="expediente_digital"),
    path("expediente/<str:folio>/digital/zip/", views.expediente_digital_zip, name="expediente_digital_zip"),
    path("expediente/<str:folio>/documento/<int:pk>/", views.documento, name="documento"),
    path("expediente/<str:folio>/acuse/<str:acuse_folio>/", views.acuse, name="acuse"),
    path("expediente/<str:folio>/contrato-firmado/", views.contrato_firmado, name="contrato_firmado"),
    path("expediente/<str:folio>/adendum/<int:pk>/", views.adendum_archivo, name="adendum_archivo"),
    path("expediente/<str:folio>/vale/<int:pk>/pdf/", views.vale_pdf, name="vale_pdf"),
    path("expediente/<str:folio>/vale/<int:pk>/carta/", views.vale_carta, name="vale_carta"),
    path("expediente/<str:folio>/solicitud-pdf/", views.solicitud_pdf, name="solicitud_pdf"),
    path("expediente/<str:folio>/finiquito.pdf", views.finiquito_pdf, name="finiquito_pdf"),
    path("expediente/<str:folio>/fo-pb-502/", views.fo_pb_502_pdf, name="fo_pb_502_pdf"),
    path("expediente/<str:folio>/verificacion/<int:pk>/", views.verificacion_archivo, name="verificacion_archivo"),
    path("expediente/<str:folio>/solicitud-persona/<int:pk>/", views.solicitud_persona_archivo, name="solicitud_persona_archivo"),
    path("salir/", views.salir, name="salir"),
]
