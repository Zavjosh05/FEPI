"""Rutas de M4 dentro del portal de personas beneficiarias (``/portal/envios/``)."""
from django.urls import path

from .vistas import portal

app_name = "ejecucion_portal"

urlpatterns = [
    path("<str:folio>/enviar/", portal.enviar, name="enviar"),
    path("<str:folio>/reporte/", portal.capturar_reporte, name="capturar_reporte"),
    path("<str:folio>/pago/<int:pago_id>/confirmar/", portal.confirmar_pago, name="confirmar_pago"),
    path("<str:folio>/archivo/<int:pk>/", portal.archivo, name="archivo"),
]
