"""Flujo completo de prueba · PS (Plantaciones Sustentables) — 15 tramos con errores (Paso 31 · §6.4)."""
import pytest

from pruebas.e2e._flujo_programa import ejecutar_flujo_programa

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def test_flujo_completo_ps(datos_e2e, page, live_server, entrar, tmp_path):
    spec = {
        "clave": "PS",
        "municipio": "Tlalmanalco",
        "localidad": "San Rafael",
        "predio": "Rancho Plantación Los Pinos",
        "cp": "56740",
        "usuario_ventanilla": "del_amecameca",
        "delegacion_ajena": "del_toluca",
        "usuario_direccion": "dir_drff",
        "usuario_titular": "tit_amecameca",
        "usuario_tecnico": "tec_amecameca",
        "usuario_verificador": "ver_amecameca",
        "tipo_persona_texto": "^Persona física",
        "modalidad_texto": "^Concepto I\\.",
        "calidad_juridica": "propietario",
        "superficie_ha": 4.0,
        "superficie_bajo_minimo": 0.7,
        "solicitante_nombre": "María Guadalupe Ramírez Flores",
        "curp_base17": "RAFM881105MMCLRN0",
        "rfc": "RAFM8811059K3",
        "telefono": "5979773050",
        "correo": "guadalupe.ramirez@example.com",
        "grupos_prioritarios": ["mujeres_indigenas", "repatriadas"],
        "seg_ben": {"nombre": "Jorge", "ap1": "Ramírez", "ap2": "Flores"},
        "f502": {"nombres": "María Guadalupe", "ap1": "Ramírez", "ap2": "Flores", "fecha_nac": "1988-11-05", "sexo": "M"},
        "campos_dinamicos": {"din_pmf_vigente": "no", "din_predio_certificado": "no", "din_otro_programa_apoyo": "no", "din_ps_maderable_ha": "4"},
        "faltante_tramo7": "PS-REQ-06",
    }
    exp = ejecutar_flujo_programa(page, live_server, entrar, tmp_path, spec)
    assert exp.predio.municipio.nombre == "Tlalmanalco"
