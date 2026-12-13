"""HU-1.1 · Señalar un folio externo pendiente sin tratarlo como un refrendo validado (M-38)."""
import pytest
from django.urls import reverse

from .test_hu_1_1_duplicados import guia  # noqa: F401
from .test_hu_1_1_folio_externo import FOLIO, _externo, sin_historial  # noqa: F401


@pytest.mark.django_db
@pytest.mark.parametrize("programa", ["CC", "PEG"])
def test_hu_1_1_folio_anterior_pendiente_en_bandeja_y_encabezado(sin_historial, programa):
    r = _externo(sin_historial(programa))
    folio = r.json()["folio"]
    bandeja = r.cliente.get("/bandeja/", {"alcance": "todos"}, HTTP_HOST="localhost").content.decode()
    fila = bandeja.split(f">{folio}</a>")[1].split("</tr>")[0]
    assert 'data-prueba="antecedente-pendiente"' in fila and "Por verificar" in fila
    assert FOLIO not in fila and "Refrendo" not in fila
    detalle = r.cliente.get(reverse("recepcion:expediente", args=[folio]), HTTP_HOST="localhost").content.decode()
    encabezado = detalle.split('data-prueba="pestanas-expediente"')[0]
    assert 'data-prueba="antecedente-pendiente"' in encabezado
    assert FOLIO in encabezado and "2025" in encabezado and "Por verificar" in encabezado


@pytest.mark.django_db
def test_hu_1_1_sin_antecedente_no_se_muestra_el_aviso(nueva_solicitud, client, usuarios):
    exp = nueva_solicitud()
    client.force_login(usuarios["del_amecameca"])
    for url in ("/bandeja/", reverse("recepcion:expediente", args=[exp.folio])):
        assert b'antecedente-pendiente' not in client.get(url).content
