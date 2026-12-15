"""Rutas de M4 dentro del portal de personas beneficiarias (``/portal/envios/``)."""
from django.urls import path

from .vistas import portal

app_name = "ejecucion_portal"

urlpatterns = [
    path("<str:folio>/enviar/", portal.enviar, name="enviar"),
    path("<str:folio>/reporte/", portal.capturar_reporte, name="capturar_reporte"),
    path("<str:folio>/archivo/<int:pk>/", portal.archivo, name="archivo"),
    path("<str:folio>/deposito/<int:pk>/confirmar/", portal.confirmar_deposito, name="confirmar_deposito"),
]
