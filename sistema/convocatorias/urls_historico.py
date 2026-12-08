from django.urls import path

from . import views_historico

app_name = "historico"

urlpatterns = [
    path("", views_historico.historico_publico, name="indice"),
]
