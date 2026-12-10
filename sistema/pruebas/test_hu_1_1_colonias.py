"""Pruebas de A-03 (HU-1.1, S-1): colonia o localidad como lista desplegable desde catálogo local SEPOMEX."""
import pytest
from django.urls import reverse

from nucleo.models import Ejercicio
from recepcion import formularios_dinamicos

pytestmark = pytest.mark.django_db


def test_hu_1_1_catalogo_colonias_edomex_y_endpoint(client, usuarios, catalogos):
    """El catálogo local cubre 50000-57999, 56900 devuelve colonias de Amecameca y un CP inexistente devuelve lista vacía."""
    info = formularios_dinamicos.colonias_por_cp("56900")
    assert info["municipio"] == "Amecameca"
    assert "Amecameca Centro" in info["colonias"]
    assert "Sector Sacromonte" in info["colonias"]

    # Endpoint local autenticado
    client.force_login(usuarios["del_amecameca"])
    r_ok = client.get(reverse("recepcion:colonias_cp"), {"cp": "56900"})
    assert r_ok.status_code == 200
    data = r_ok.json()
    assert data["municipio"] == "Amecameca"
    assert "Amecameca Centro" in data["colonias"]

    # CP inexistente en catálogo -> lista vacía
    r_vacio = client.get(reverse("recepcion:colonias_cp"), {"cp": "57998"})
    assert r_vacio.status_code == 200
    assert r_vacio.json()["colonias"] == []


def test_hu_1_1_colonias_extraccion_servidor_y_conservacion_en_error(client, cc, usuarios):
    """El servidor toma la colonia de la lista o de «Otra (escribir)» y la conserva si hay error de registro (P-47)."""
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")

    # Selección desde lista
    datos_lista = formularios_dinamicos.extraer_datos_post(
        {"f502_dom_cp": "56900", "f502_dom_colonia_select": "Amecameca Centro", "f502_dom_colonia": ""},
        cc, modalidad=mod,
    )
    assert datos_lista["fo_pb_502"]["dom_colonia"] == "Amecameca Centro"

    # Selección de «Otra (escribir)»
    datos_otra = formularios_dinamicos.extraer_datos_post(
        {"f502_dom_cp": "57998", "f502_dom_colonia_select": "__otra__", "f502_dom_colonia": "Paraje El Cedro"},
        cc, modalidad=mod,
    )
    assert datos_otra["fo_pb_502"]["dom_colonia"] == "Paraje El Cedro"

    # Al recargar por error de validación en POST (no AJAX), se conserva la colonia elegida y el CP
    client.force_login(usuarios["del_amecameca"])
    resp_err = client.post(reverse("recepcion:registrar"), {
        "ejercicio": str(cc.pk),
        "tipo_persona": str(tp.pk),
        "modalidad": str(mod.pk),
        "f502_dom_cp": "56900",
        "f502_dom_colonia_select": "Sector Sacromonte",
        "f502_dom_colonia": "Sector Sacromonte",
    })
    assert resp_err.status_code == 200
    html_err = resp_err.content.decode()
    assert 'value="Sector Sacromonte" selected' in html_err

    # Con CP inexistente y «Otra (escribir)», solo ofrece «Otra (escribir)» seleccionada y campo visible
    resp_otra = client.post(reverse("recepcion:campos_registro"), {
        "ejercicio": str(cc.pk),
        "tipo_persona": str(tp.pk),
        "f502_dom_cp": "57998",
        "f502_dom_colonia_select": "__otra__",
        "f502_dom_colonia": "Paraje El Cedro",
    })
    assert resp_otra.status_code == 200
    html_otra = resp_otra.content.decode()
    assert 'value="__otra__" selected' in html_otra
    assert 'value="Paraje El Cedro"' in html_otra

