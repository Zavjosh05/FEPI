"""Pruebas de A-05 (HU-1.1, P-73, S-2): solo municipios de la Delegación y buscador de otra Delegación."""
import re

import pytest
from django.urls import reverse

from nucleo.models import Municipio
from recepcion.forms import RegistroSolicitudForm

pytestmark = pytest.mark.django_db


def _opciones_select(html, select_id):
    m = re.search(rf'<select[^>]*id="{re.escape(select_id)}"[^>]*>(.*?)</select>', html, re.S)
    assert m, f"No se encontró <select id={select_id}>"
    return [
        (opt.group(1), " ".join(opt.group(2).split()))
        for opt in re.finditer(r'<option[^>]*value="([^"]*)"[^>]*>(.*?)</option>', m.group(1), re.S)
        if opt.group(1)
    ]


def test_hu_1_1_lista_solo_municipios_de_la_delegacion_sin_sufijo_drf(client, cc, usuarios):
    """del_amecameca solo ve los municipios de Amecameca, sin el sufijo «— DRF …», y no ve Toluca."""
    client.force_login(usuarios["del_amecameca"])
    html = client.get(reverse("recepcion:registrar"), {"ejercicio": cc.pk}).content.decode()

    opciones = _opciones_select(html, "id_municipio")
    pks_html = {int(v) for v, _ in opciones}
    textos_html = [t for _, t in opciones]

    esperados = set(
        Municipio.objects.filter(delegacion=usuarios["del_amecameca"].unidad).values_list("pk", flat=True)
    )
    assert pks_html == esperados
    assert all("DRF" not in t and "—" not in t for t in textos_html)
    assert "Amecameca" in textos_html
    assert "Toluca" not in textos_html

    # También al recargar con HTMX (/registrar/campos/)
    tp = cc.tipos_persona.first()
    html_htmx = client.post(reverse("recepcion:campos_registro"), {
        "ejercicio": str(cc.pk), "tipo_persona": str(tp.pk),
    }).content.decode()
    assert {int(v) for v, _ in _opciones_select(html_htmx, "id_municipio")} == esperados


def test_hu_1_1_buscador_otro_municipio_muestra_drf_sin_permitir_registrar(client, cc, usuarios):
    """El enlace «¿El predio está en otro municipio?» y el buscador con «Toluca» muestran la DRF Toluca."""
    client.force_login(usuarios["del_amecameca"])
    html = client.get(reverse("recepcion:registrar"), {"ejercicio": cc.pk}).content.decode()
    assert "¿El predio está en otro municipio?" in html
    assert 'id="id_buscar_otro_municipio"' in html

    resp = client.get(reverse("recepcion:buscar_delegacion_municipio"), {"q": "Toluca"})
    assert resp.status_code == 200
    cuerpo = resp.content.decode()
    assert "Delegación Regional Forestal Toluca" in cuerpo
    assert "Dirección:" in cuerpo
    assert "Teléfono:" in cuerpo
    assert "Horario:" in cuerpo
    assert "No se puede registrar" in cuerpo


def test_hu_1_1_post_forzado_municipio_ajeno_da_error_en_campo_municipio(client, cc, usuarios):
    """Un POST forzado con un municipio de otra Delegación falla con error junto al campo municipio."""
    toluca = Municipio.objects.get(nombre="Toluca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")

    form = RegistroSolicitudForm(
        {
            "ejercicio": str(cc.pk),
            "tipo_persona": str(tp.pk),
            "modalidad": str(mod.pk),
            "municipio": str(toluca.pk),
            "nombre_predio": "Predio Forzado",
            "localidad": "Toluca",
            "superficie_solicitada_ha": "5",
            "solicitante_nombre": "Persona Prueba",
            "curp": "PEPR850415HMCRRN07",
        },
        delegacion=usuarios["del_amecameca"].unidad,
    )
    assert not form.is_valid()
    assert "municipio" in form.errors
    assert any("Delegación Regional Forestal Toluca" in e for e in form.errors["municipio"])

    # También por vista AJAX (422 con field_errors["municipio"])
    client.force_login(usuarios["del_amecameca"])
    resp = client.post(
        reverse("recepcion:registrar"),
        {
            "ejercicio": str(cc.pk),
            "tipo_persona": str(tp.pk),
            "modalidad": str(mod.pk),
            "municipio": str(toluca.pk),
            "nombre_predio": "Predio Forzado",
            "localidad": "Toluca",
            "superficie_solicitada_ha": "5",
            "solicitante_nombre": "Persona Prueba",
            "curp": "PEPR850415HMCRRN07",
        },
        HTTP_X_REGISTRO_AJAX="1",
    )
    assert resp.status_code == 422
    data = resp.json()
    assert any("Delegación Regional Forestal Toluca" in m for m in data["field_errors"].get("municipio", []))
