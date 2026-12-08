"""Flujo completo de prueba · MFS (Manejo Forestal Sustentable) — 15 tramos con errores (Paso 31 · §6.4)."""
import pytest

from pruebas.e2e._flujo_programa import ejecutar_flujo_programa

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def test_flujo_completo_mfs(datos_e2e, page, live_server, entrar, tmp_path):
    spec = {
        "clave": "MFS",
        "municipio": "Amecameca",
        "localidad": "San Antonio Zoyatzingo",
        "predio": "Ejido Bosque Los Volcanes",
        "cp": "56910",
        "usuario_ventanilla": "del_amecameca",
        "delegacion_ajena": "del_toluca",
        "usuario_direccion": "dir_drff",
        "usuario_titular": "tit_amecameca",
        "usuario_tecnico": "tec_amecameca",
        "usuario_verificador": None,
        "tipo_persona_texto": "^Núcleo agrario",
        "modalidad_texto": "ETF 3\\.",
        "calidad_juridica": "nucleo_agrario",
        "superficie_ha": 120.0,
        "superficie_bajo_minimo": 90.0,
        "solicitante_nombre": "Ejido San Antonio Zoyatzingo",
        "curp_base17": "MACR780315HMCRTN0",
        "rfc": "ESZ900101AB2",
        "telefono": "5979782040",
        "correo": "ejido.zoyatzingo@example.com",
        "grupos_prioritarios": ["mujeres_cuidadoras_menores", "mujeres_privadas_libertad"],
        "comisariado": {
            "presidente": ("Roberto", "Martínez", "Cruz", "MACR780315HMCRTN0"),
            "secretario": ("Lucía", "Gómez", "Nava", "GONL810722MMCMNV0"),
            "tesorero": ("Pedro", "Sánchez", "Díaz", "SADP751109HMCNDZ0"),
        },
        "seg_ben": {"cargo": "secretario", "nombre": "Lucía", "ap1": "Gómez", "ap2": "Nava"},
        "f502": {"nombres": "Roberto", "ap1": "Martínez", "ap2": "Cruz", "fecha_nac": "1978-03-15", "sexo": "H"},
        "campos_dinamicos": {"din_recursos_aprovechar": "maderables"},
        "prestador_rfn": "RFN-L3-PF-V2-0145-2021",
        "faltante_tramo7": "MFS-REQ-17",
    }
    exp = ejecutar_flujo_programa(page, live_server, entrar, tmp_path, spec)
    assert set(exp.datos_solicitud.get("grupos_prioritarios", [])) == {"mujeres_cuidadoras_menores", "mujeres_privadas_libertad"}
