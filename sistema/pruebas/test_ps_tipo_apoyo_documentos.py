"""PS · Los documentos del expediente dicen el tipo de apoyo: planta y apoyo económico (conceptos I y II) o planta y
asesoría técnica sin recurso económico (concepto III, plantaciones navideñas)."""
import pytest
from django.template.loader import render_to_string

from dictamen import documentos, tecnico
from nucleo import montos
from nucleo.models import Ejercicio

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m2 import registrar_validada

pytestmark = pytest.mark.django_db


def _ps(usuarios, modalidad, nombre, municipio):
    ps = Ejercicio.objects.get(programa__clave="PS", anio=2026)
    return registrar_validada(usuarios, ps, municipio=municipio, nombre=nombre, modalidad=modalidad, ha=4,
                              direccion="dir_drff")


def test_ps_los_documentos_dicen_el_tipo_de_apoyo(catalogos, usuarios, cc):
    dinero = _ps(usuarios, "plantacion_forestal_comercial", "Predio PS dinero", "Amecameca")
    asesoria = _ps(usuarios, "mantenimiento_navidenas", "Predio PS navidad", "Ozumba")
    assert montos.tipo_apoyo(dinero) == montos.PLANTA_Y_DINERO
    assert montos.tipo_apoyo(asesoria) == montos.PLANTA_Y_ASESORIA

    for exp, texto in ((dinero, montos.PLANTA_Y_DINERO), (asesoria, montos.PLANTA_Y_ASESORIA)):
        d = tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Cumple.")
        assert f'data-prueba="tipo-apoyo">{texto}<' in documentos.html_tecnico(d, "DT-PRUEBA")
        assert texto in render_to_string("recepcion/pdf/solicitud_501_a.html", {"exp": exp})
        assert texto in render_to_string("documentos/hoja_identificacion_pdf.html", {"exp": exp})

    otro = registrar_validada(usuarios, cc, nombre="Predio CC sin tipo")
    assert montos.tipo_apoyo(otro) == ""
    d = tecnico.dictaminar(usuarios["dir_drff"], otro, "factible", "Reforestación de 6 años con densidad de 72 %.")
    assert "Tipo de apoyo" not in documentos.html_tecnico(d, "DT-PRUEBA")
