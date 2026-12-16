"""El sistema muestra todo en español aunque el navegador pida otro idioma: las fechas largas de las pantallas y de
los acuses PDF que se guardan no deben salir en inglés («Wednesday 16 de December»)."""
from datetime import datetime

import pytest
from django.template import Context, Template
from django.test import RequestFactory
from django.utils import translation

pytestmark = pytest.mark.django_db

INGLES = "en-US,en;q=0.9,es-MX;q=0.8"


def test_un_navegador_en_ingles_recibe_el_sistema_en_espanol(client):
    respuesta = client.get("/entrar/", HTTP_ACCEPT_LANGUAGE=INGLES)
    assert respuesta.status_code == 200
    assert respuesta["Content-Language"] == "es-mx"


def test_las_fechas_largas_no_salen_en_ingles_con_un_navegador_en_ingles():
    peticion = RequestFactory().get("/", HTTP_ACCEPT_LANGUAGE=INGLES)
    idioma = translation.get_language_from_request(peticion)
    assert idioma == "es-mx"
    with translation.override(idioma):
        texto = Template('{{ f|date:"l j \\d\\e F \\d\\e Y" }}').render(Context({"f": datetime(2026, 12, 16, 9, 21)}))
    assert "December" not in texto and "Wednesday" not in texto
    assert "16 de" in texto and "iciembre" in texto and "iércoles" in texto
