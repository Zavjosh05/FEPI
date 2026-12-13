"""HU-1.1 · U24 (RU-05, PX-04): un solo envío señala todo lo que hay que corregir, en su campo."""
import pytest

from nucleo.models import Expediente

from .test_hu_1_1_duplicados import guia  # noqa: F401

pytestmark = pytest.mark.django_db


@pytest.fixture
def envio_cc(guia):  # noqa: F811
    exp, envio = guia("CC")
    Expediente.objects.filter(pk=exp.pk).delete()
    return envio


def _errores(envio, **cambios):
    r = envio.repetir(ajax=True, **cambios)
    assert r.status_code == 422 and not Expediente.objects.exists(), r.content.decode()
    return r.json()


def test_hu_1_1_un_envio_senala_datos_formatos_documentos_y_terreno(envio_cc):
    """CURP, superficie, «Otro» sin especificar, domicilio, documento faltante, documento inválido y polígono."""
    envio_cc.archivos["doc_archivo_CC-REQ-06"] = ("ine.exe", b"MZ no es un pdf")
    envio_cc.archivos["poligono_predio_archivo"] = ("predio.geojson", b"{}")
    d = _errores(envio_cc, curp="XXXX", superficie_solicitada_ha="0.5", calidad_juridica="otro", calidad_juridica_otro="",
                 f502_dom_cp="99999", din_anio_establecimiento="", sin_archivo="doc_archivo_CC-REQ-13",
                 declaratoria_aceptada="")
    campos = d["field_errors"]
    for campo in ("curp", "superficie_solicitada_ha", "calidad_juridica_otro", "f502_dom_cp", "din_anio_establecimiento",
                  "doc_archivo_CC-REQ-13", "doc_archivo_CC-REQ-06", "poligono_predio_archivo", "declaratoria_aceptada"):
        assert campos.get(campo), (campo, list(campos))
    assert d["non_field_errors"] == []
    # El documento que falta se puede dejar pendiente con aviso; el que no es válido, no.
    assert "Faltante" in str(campos["doc_archivo_CC-REQ-13"]) and "marcarlo" not in str(campos["doc_archivo_CC-REQ-06"])


def test_hu_1_1_con_datos_basicos_vacios_tambien_se_revisa_lo_demas(envio_cc):
    """Antes, un campo obligatorio vacío del primer bloque escondía todo lo demás hasta el siguiente envío."""
    d = _errores(envio_cc, nombre_predio="", curp="XXXX", f502_sexo="", sin_archivo="doc_archivo_CC-REQ-13")
    campos = d["field_errors"]
    assert {"nombre_predio", "curp", "f502_sexo", "doc_archivo_CC-REQ-13"} <= set(campos)
    assert len(campos["nombre_predio"]) == 1
    campos = _errores(envio_cc, municipio="", f502_sexo="", sin_archivo="doc_archivo_CC-REQ-13")["field_errors"]
    assert {"municipio", "f502_sexo", "doc_archivo_CC-REQ-13"} <= set(campos)


def test_hu_1_1_corregir_un_error_deja_solo_los_demas(envio_cc):
    malos = {"calidad_juridica": "otro", "calidad_juridica_otro": "", "f502_dom_cp": "99999"}
    assert {"calidad_juridica_otro", "f502_dom_cp"} <= set(_errores(envio_cc, **malos)["field_errors"])
    quedan = _errores(envio_cc, **{**malos, "calidad_juridica_otro": "Albacea"})["field_errors"]
    assert list(quedan) == ["f502_dom_cp"]
    r = envio_cc.repetir(ajax=True, calidad_juridica="otro", calidad_juridica_otro="Albacea")
    assert r.status_code == 200, r.json()


def test_hu_1_1_sin_javascript_los_errores_van_en_la_pagina(envio_cc):
    r = envio_cc.repetir(f502_dom_cp="99999", calidad_juridica="otro", calidad_juridica_otro="")
    html = r.content.decode()
    assert r.status_code == 200 and "no corresponde al rango" in html and "especifique cuál" in html


def test_hu_1_1_un_envio_casi_vacio_no_falla(client, usuarios, cc):
    client.force_login(usuarios["del_amecameca"])
    r = client.post("/recepcion/registrar/", {"ejercicio": cc.pk}, HTTP_X_REGISTRO_AJAX="1")
    assert r.status_code == 422 and {"municipio", "nombre_predio"} <= set(r.json()["field_errors"])
