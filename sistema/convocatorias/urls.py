from django.urls import path

from . import views

app_name = "convocatorias"

urlpatterns = [
    path("", views.portada_convocatorias, name="lista"),
    path("<str:clave>/solicitud-unica.pdf", views.solicitud_unica_informativa_pdf, name="solicitud_unica_pdf"),
    path("<int:anio>/<str:clave>/", views.ficha_convocatoria, name="ficha_anio"),
    path("<str:clave>/", views.ficha_convocatoria, name="ficha"),
]
