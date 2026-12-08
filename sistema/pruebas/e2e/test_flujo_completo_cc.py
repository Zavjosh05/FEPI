"""Flujo completo de prueba · CC (Capturando Carbono) — 15 tramos con errores (Paso 31 · §6.4)."""
import pytest

from pruebas.e2e._flujo_programa import ejecutar_flujo_programa

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def test_flujo_completo_cc(datos_e2e, page, live_server, entrar, tmp_path):
    spec = {
        "clave": "CC",
        "municipio": "Amecameca",
        "localidad": "San Pedro Nexapa",
        "predio": "Paraje Los Pinos de Nexapa",
        "cp": "56900",
        "usuario_ventanilla": "del_amecameca",
        "delegacion_ajena": "del_toluca",
        "usuario_direccion": "dir_drff",
        "usuario_titular": "tit_amecameca",
        "usuario_tecnico": "tec_amecameca",
        "usuario_verificador": "ver_amecameca",
        "tipo_persona_texto": "^Persona física",
        "modalidad_texto": "^Reforestación",
        "calidad_juridica": "propietario",
        "superficie_ha": 10.0,
        "superficie_bajo_minimo": 0.8,
        "solicitante_nombre": "Carlos Alberto Mendoza Soto",
        "curp_base17": "MESC840620HMCNDR0",
        "rfc": "MESC8406204A1",
        "telefono": "5979781020",
        "correo": "carlos.mendoza@example.com",
        "grupos_prioritarios": ["mujeres_indigenas", "mujeres_cuidadoras"],
        "seg_ben": {"nombre": "Laura", "ap1": "Mendoza", "ap2": "Soto"},
        "f502": {"nombres": "Carlos Alberto", "ap1": "Mendoza", "ap2": "Soto", "fecha_nac": "1984-06-20", "sexo": "H"},
        "campos_dinamicos": {"din_pmf_vigente": "no", "din_predio_certificado": "no", "din_sup_reforestacion_ha": "10", "din_anio_establecimiento": "2019"},
        "faltante_tramo7": "CC-REQ-10",
    }
    exp = ejecutar_flujo_programa(page, live_server, entrar, tmp_path, spec)
    assert exp.datos_solicitud.get("grupos_prioritarios") == ["mujeres_indigenas", "mujeres_cuidadoras"]
    assert exp.datos_solicitud.get("f502_dom_num_int", "") == ""
