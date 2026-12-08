"""Flujo completo de prueba · PEG (Programa Estatal de Guardabosques) — 15 tramos (Paso 31 · §6.4)."""
import pytest

from pruebas.e2e._flujo_programa import ejecutar_flujo_programa

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def test_flujo_completo_peg(datos_e2e, page, live_server, entrar, tmp_path):
    spec = {
        "clave": "PEG",
        "municipio": "Amecameca",
        "localidad": "San Juan Grande",
        "predio": "Ejido San Juan Grande",
        "cp": "56900",
        "usuario_ventanilla": "del_amecameca",
        "delegacion_ajena": "del_toluca",
        "usuario_direccion": "dir_dpf",
        "usuario_titular": "tit_amecameca",
        "usuario_tecnico": None,
        "usuario_verificador": None,
        "tipo_persona_texto": "^Núcleo agrario",
        "modalidad_texto": "^Apoyo monetario",
        "calidad_juridica": "nucleo_agrario",
        "superficie_ha": None,
        "superficie_bajo_minimo": None,
        "solicitante_nombre": "Ejido San Juan Grande",
        "curp_base17": "NAOF730614HMCNVR0",
        "rfc": "",
        "telefono": "5979789012",
        "correo": "guardabosque.sanjuangrande@example.com",
        "grupos_prioritarios": [],
        "comisariado": {
            "presidente": ("Francisco Javier", "Nava", "Ortiz", "NAOF730614HMCNVR0"),
            "secretario": ("Teresa", "Mendoza", "Ríos", "MERT790821MMCNDR0"),
            "tesorero": ("Guillermo", "Paredes", "Salas", "PASG760110HMCRDS0"),
        },
        "guardabosque": {
            "nombre_completo": "Margarito Sánchez Ruiz",
            "curp_base17": "SARM850415HMCNZR0",
            "fecha_nac": "1985-04-15",
            "sexo": "H",
        },
        "campos_dinamicos": {
            "din_vigencia_representacion_inicio": "2024-06-01",
            "din_vigencia_representacion_fin": "2027-05-31",
            "din_peg_criterio_indigena": True,
            "din_peg_criterio_sin_otro_apoyo": True,
            "din_peg_criterio_bosque_agua": True,
        },
        "faltante_tramo7": "PEG-REQ-04",
    }
    exp = ejecutar_flujo_programa(page, live_server, entrar, tmp_path, spec)
    assert not exp.programa.usa_poligono
    assert not exp.visitas_campo.exists()
