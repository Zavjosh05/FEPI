"""Flujo completo de prueba · PSA (PSAHEM) — 15 tramos con errores (Paso 31 · §6.4)."""
import pytest

from pruebas.e2e._flujo_programa import ejecutar_flujo_programa

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def test_flujo_completo_psa(datos_e2e, page, live_server, entrar, tmp_path):
    spec = {
        "clave": "PSA",
        "municipio": "Valle de Bravo",
        "localidad": "Avándaro",
        "predio": "Bosque Hidrológico Monte Alto",
        "cp": "51200",
        "usuario_ventanilla": "del_valle",
        "delegacion_ajena": "del_amecameca",
        "usuario_direccion": "dir_drff",
        "usuario_titular": "tit_valle",
        "usuario_tecnico": "tec_valle",
        "usuario_verificador": "ver_valle",
        "tipo_persona_texto": "^Núcleo agrario",
        "modalidad_texto": "^Cuenca Alta",
        "calidad_juridica": "nucleo_agrario",
        "superficie_ha": 50.0,
        "superficie_bajo_minimo": 15.0,
        "superficie_sobre_maximo": 420.0,  # Cuenca Alta sin FSC: máximo 400 ha (7.1.1)
        "solicitante_nombre": "Ejido Monte Alto Valle de Bravo",
        "curp_base17": "DOPE760812HMCMRN0",
        "rfc": "EMA800520EF5",
        "telefono": "7262625070",
        "correo": "ejido.montealto@example.com",
        "grupos_prioritarios": ["mujeres_indigenas", "mujeres_cuidadoras"],
        "comisariado": {
            "presidente": ("Ernesto", "Domínguez", "Peralta", "DOPE760812HMCMRN0"),
            "secretario": ("Silvia", "Reyes", "Carbajal", "RECS800403MMCYCR0"),
            "tesorero": ("Héctor", "Luna", "Esquivel", "LUEH771019HMCNLQ0"),
        },
        "seg_ben": {"cargo": "secretario", "nombre": "Silvia", "ap1": "Reyes", "ap2": "Carbajal"},
        "f502": {"nombres": "Ernesto", "ap1": "Domínguez", "ap2": "Peralta", "fecha_nac": "1976-08-12", "sexo": "H"},
        "campos_dinamicos": {"din_pmf_vigente": "si", "din_predio_certificado": "no", "din_psa_fondos_concurrentes": "no"},
        "faltante_tramo7": "PSA-REQ-13",
    }
    exp = ejecutar_flujo_programa(page, live_server, entrar, tmp_path, spec)
    assert exp.delegacion.clave == "VALLE_DE_BRAVO"
