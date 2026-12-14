"""Pruebas de A-06 (HU-1.1): campos que dependen de otro (`depende_de`) se habilitan solo si aplica."""
from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from nucleo.models import Ejercicio
from recepcion import formularios_dinamicos

pytestmark = pytest.mark.django_db


def test_hu_1_1_peg_cobeneficiaria_deshabilitada_e_ignorada_sin_casilla(client, usuarios, catalogos):
    """En PEG, sin marcar «Registrar una persona cobeneficiaria», nombre y CURP salen deshabilitados y se ignoran."""
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    tp = peg.tipos_persona.get(clave="nucleo_agrario")
    client.force_login(usuarios["del_amecameca"])

    html = client.get(reverse("recepcion:registrar"), {"ejercicio": peg.pk}).content.decode()
    assert "Registrar una persona cobeneficiaria" in html
    assert "Criterio 8.1.2 h)" in html
    assert "ROP 8.1.6, inciso h" in html
    assert 'name="din_peg_registrar_cobeneficiaria"' in html
    assert 'data-depende-campo="din_peg_registrar_cobeneficiaria"' in html
    assert 'name="din_peg_cobeneficiaria_nombre"' in html
    assert 'name="din_peg_cobeneficiaria_curp"' in html

    # Sin marcar la casilla, aunque se fuerce POST con nombre y CURP inválida, el servidor los ignora y limpia
    datos_sin = formularios_dinamicos.extraer_datos_post(
        {
            "din_peg_cobeneficiaria_nombre": "Persona Ignorada",
            "din_peg_cobeneficiaria_curp": "INVALIDA",
        },
        peg,
    )
    assert datos_sin["programa_extra"]["peg_registrar_cobeneficiaria"] is False
    assert datos_sin["programa_extra"]["peg_cobeneficiaria_nombre"] == ""
    assert datos_sin["programa_extra"]["peg_cobeneficiaria_curp"] == ""

    errores_sin = formularios_dinamicos.validar_datos_solicitud(
        peg, tp, None, None,
        {
            **datos_sin,
            "programa_extra": {
                "peg_registrar_cobeneficiaria": False,
                "peg_cobeneficiaria_nombre": "No Guardar",
                "peg_cobeneficiaria_curp": "INVALIDA",
            },
        },
        estricto=False,
    )
    assert not any("INVALIDA" in e for e in errores_sin)

    # Con la casilla marcada, el servidor sí conserva y valida la CURP de la cobeneficiaria
    datos_con = formularios_dinamicos.extraer_datos_post(
        {
            "din_peg_registrar_cobeneficiaria": "on",
            "din_peg_cobeneficiaria_nombre": "Sofía Torres",
            "din_peg_cobeneficiaria_curp": "INVALIDA",
        },
        peg,
    )
    assert datos_con["programa_extra"]["peg_registrar_cobeneficiaria"] is True
    assert datos_con["programa_extra"]["peg_cobeneficiaria_nombre"] == "Sofía Torres"
    errores_con = formularios_dinamicos.validar_datos_solicitud(
        peg, tp, None, None, datos_con, estricto=False,
    )
    assert any("CURP" in e and "INVALIDA" in e for e in errores_con)


def test_hu_1_1_calidad_otro_otro_programa_y_certificado_ignorados_si_inactivos(client, cc, usuarios, catalogos):
    """calidad_juridica_otro, tipo_certificado, otro_programa_donde y fondos CONAFOR se ignoran cuando no aplican."""
    ps = Ejercicio.objects.get(programa__clave="PS", anio=2026)
    psa = Ejercicio.objects.get(programa__clave="PSA", anio=2026)

    # 1. Calidad jurídica != otro -> calidad_juridica_otro se limpia
    d_cc = formularios_dinamicos.extraer_datos_post(
        {
            "calidad_juridica": "propietario",
            "calidad_juridica_otro": "No debe guardarse",
            "din_predio_certificado": "no",
            "din_tipo_certificado": "FSC fantasma",
        },
        cc,
    )
    assert d_cc["calidad_juridica_otro"] == ""
    assert d_cc["predio_extra"]["tipo_certificado"] == ""

    # Calidad jurídica == otro -> sí se guarda
    d_cc_otro = formularios_dinamicos.extraer_datos_post(
        {
            "calidad_juridica": "otro",
            "calidad_juridica_otro": "Usufructuario",
            "din_predio_certificado": "si",
            "din_tipo_certificado": "FSC",
        },
        cc,
    )
    assert d_cc_otro["calidad_juridica_otro"] == "Usufructuario"
    assert d_cc_otro["predio_extra"]["tipo_certificado"] == "FSC"

    # 2. PS: otro_programa_apoyo == no -> otro_programa_donde se ignora; == si -> se conserva
    d_ps_no = formularios_dinamicos.extraer_datos_post(
        {"din_otro_programa_apoyo": "no", "din_otro_programa_donde": "Programa fantasma"},
        ps,
    )
    assert d_ps_no["predio_extra"]["otro_programa_donde"] == ""
    d_ps_si = formularios_dinamicos.extraer_datos_post(
        {"din_otro_programa_apoyo": "si", "din_otro_programa_donde": "CONAFOR 2025"},
        ps,
    )
    assert d_ps_si["predio_extra"]["otro_programa_donde"] == "CONAFOR 2025"

    # 3. PSA: psa_fondos_concurrentes == no -> psa_anio_convenio y psa_superficie_conafor_ha se ignoran
    d_psa_no = formularios_dinamicos.extraer_datos_post(
        {
            "din_psa_fondos_concurrentes": "no",
            "din_psa_anio_convenio": "2024",
            "din_psa_superficie_conafor_ha": "50",
        },
        psa,
    )
    assert d_psa_no["programa_extra"]["psa_anio_convenio"] == ""
    assert d_psa_no["programa_extra"]["psa_superficie_conafor_ha"] == ""

    # En HTML inicial de PS, otro_programa_donde viene con data-depende-campo y disabled
    client.force_login(usuarios["del_amecameca"])
    html_ps = client.get(reverse("recepcion:registrar"), {"ejercicio": ps.pk}).content.decode()
    assert 'data-depende-campo="din_otro_programa_apoyo"' in html_ps
    assert 'data-depende-campo="calidad_juridica"' in html_ps
