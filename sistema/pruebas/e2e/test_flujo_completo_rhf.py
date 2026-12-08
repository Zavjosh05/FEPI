"""Flujo completo de prueba · RHF (Restauración Hidrológico-Forestal) — 15 tramos con errores (Paso 31 · §6.4)."""
import pytest

from pruebas.e2e._flujo_programa import ejecutar_flujo_programa

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def test_flujo_completo_rhf(datos_e2e, page, live_server, entrar, tmp_path):
    spec = {
        "clave": "RHF",
        "municipio": "Amecameca",
        "localidad": "Santiago Cuauhtenco",
        "predio": "Microcuenca Barranca Honda",
        "cp": "56905",
        "usuario_ventanilla": "del_amecameca",
        "delegacion_ajena": "del_toluca",
        "usuario_direccion": "dir_drff",
        "usuario_titular": "tit_amecameca",
        "usuario_tecnico": "tec_amecameca",
        "usuario_verificador": "ver_amecameca",
        "tipo_persona_texto": "^Núcleo agrario",
        "modalidad_texto": "Modalidad dos",
        "calidad_juridica": "nucleo_agrario",
        "superficie_ha": 8.0,
        "superficie_bajo_minimo": 0.4,
        "solicitante_nombre": "Comunidad Agraria Santiago Cuauhtenco",
        "curp_base17": "CAHM720918HMCSRN0",
        "rfc": "CAS850410CD4",
        "telefono": "5979784060",
        "correo": "comunidad.cuauhtenco@example.com",
        "grupos_prioritarios": ["mujeres_indigenas", "repatriadas"],
        "comisariado": {
            "presidente": ("Miguel Ángel", "Castillo", "Herrera", "CAHM720918HMCSRN0"),
            "secretario": ("Rosa María", "Juárez", "Vega", "JUVR790512MMCRVG0"),
            "tesorero": ("Antonio", "Morales", "León", "MOLA740228HMCRLN0"),
        },
        "seg_ben": {"cargo": "tesorero", "nombre": "Antonio", "ap1": "Morales", "ap2": "León"},
        "f502": {"nombres": "Miguel Ángel", "ap1": "Castillo", "ap2": "Herrera", "fecha_nac": "1972-09-18", "sexo": "H"},
        "campos_dinamicos": {"din_pmf_vigente": "no", "din_predio_certificado": "no", "din_rhf_mod_dos_ha": "8"},
        "faltante_tramo7": "RHF-REQ-17",
    }
    exp = ejecutar_flujo_programa(page, live_server, entrar, tmp_path, spec)
    assert exp.predio.nombre == "Microcuenca Barranca Honda"
