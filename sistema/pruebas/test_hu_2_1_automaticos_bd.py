"""B-07 (W-51) · HU-2.1: criterios que el sistema resuelve con la base de datos, con su evidencia escrita.

cumplio_anteriores, sin_otro_apoyo, refrendo_concluyo y grupo_prioritario; las preferencias que dependen de capas
geográficas que el sistema no tiene quedan a mano con la nota «Sin capa geográfica en el sistema».
"""
import pytest

from dictamen import tecnico
from nucleo.models import Estado
from recepcion import demo_antecedentes

from .fixtures_m2 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db

CURP_CONCLUIDO = "MOPE850412MMCRLN01"   # antecedente CC concluido de la demostración (demo_antecedentes)
CURP_INCUMPLIO = "OICR780315HMCRTS02"   # antecedente CC 2025 cancelado


@pytest.fixture
def con_antecedentes(catalogos):
    demo_antecedentes.cargar_antecedentes_demo()


def _items(exp):
    return {i["clave"]: i for i in tecnico.lista_verificacion(exp.ejercicio, exp.modalidad, expediente=exp)}


def test_hu_2_1_refrendo_con_antecedente_concluido_cumple_automatico(con_antecedentes, validada, usuarios):
    exp = validada(refrendo=True, curp=CURP_CONCLUIDO, nombre="Predio Refrendo Concluido")
    items = _items(exp)
    ref = items["elegibilidad-5"]
    assert ref["auto_resuelto"] and ref["auto_respuesta"] == "si"
    assert "concluyó" in ref["auto_evidencia"] and "CC-" in ref["auto_evidencia"]
    prev = items["priorizacion-2"]
    assert prev["auto_resuelto"] and prev["auto_respuesta"] == "si" and "Concluyó sus apoyos anteriores" in prev["auto_evidencia"]


def test_hu_2_1_incumplimiento_anterior_y_sin_antecedentes(con_antecedentes, validada):
    malo = _items(validada(curp=CURP_INCUMPLIO, nombre="Predio Incumplió"))["priorizacion-2"]
    assert malo["auto_respuesta"] == "no" and "Incumplimiento en ejercicios anteriores" in malo["auto_evidencia"]
    nuevo = _items(validada(curp="NUEV900101HMCVVV01", nombre="Predio Sin Antecedentes"))["priorizacion-2"]
    assert nuevo["auto_respuesta"] == "na" and "Sin antecedentes" in nuevo["auto_evidencia"]


def test_hu_2_1_refrendo_sin_expediente_anterior_queda_a_mano_con_nota(validada):
    ref = _items(validada(refrendo=True, curp="SINA900101HMCVVV02", nombre="Predio Refrendo Sin Previo"))["elegibilidad-5"]
    assert not ref.get("auto_resuelto") and "Sin expediente del ejercicio anterior en el sistema" in ref["nota_auto"]


def test_hu_2_1_refrendo_con_antecedente_incumplido_no_cumple(con_antecedentes, validada, usuarios):
    ref = _items(validada(refrendo=True, curp=CURP_INCUMPLIO, nombre="Predio Refrendo Incumplido"))["elegibilidad-5"]
    assert ref["auto_respuesta"] == "no" and "no concluyó" in ref["auto_evidencia"]


def test_hu_2_1_sin_otro_apoyo_detecta_otro_programa_del_ejercicio(validada, peg, usuarios):
    exp = validada(curp="OTRA900101HMCVVV03", nombre="Predio Otro Apoyo")
    assert _items(exp)["priorizacion-6"]["auto_respuesta"] == "si"
    otro = registrar_peg(usuarios, peg, nombre="Ejido Otro Apoyo", curp="OTRA900101HMCVVV03")
    otro.estado = Estado.objects.get(clave="en_ejecucion")
    otro.save()
    item = _items(exp)["priorizacion-6"]
    assert item["auto_respuesta"] == "no" and otro.folio in item["auto_evidencia"]


def test_hu_2_1_grupo_prioritario_del_registro(validada):
    exp = validada(nombre="Predio Grupo")
    exp.datos_solicitud = {**(exp.datos_solicitud or {}), "grupos_prioritarios": ["mujeres_indigenas"]}
    exp.save()
    item = _items(exp)["priorizacion-10"]
    assert item["auto_respuesta"] == "si" and "Grupos de mujeres y/o pueblos indígenas" in item["auto_evidencia"]
    exp.datos_solicitud = {**exp.datos_solicitud, "grupos_prioritarios": ["ninguno"]}
    exp.save()
    assert _items(exp)["priorizacion-10"]["auto_respuesta"] == "no"


def test_hu_2_1_preferencias_sin_capa_quedan_a_mano_con_nota(validada, client, contrasena):
    exp = validada(nombre="Predio Sin Capa")
    item = _items(exp)["priorizacion-5"]
    assert item.get("sin_capa") and not item.get("auto_resuelto")
    client.login(username="dir_drff", password=contrasena)
    html = client.get(f"/dictamen/tecnico/{exp.folio}/").content.decode()
    assert "Sin capa geográfica en el sistema" in html


def test_hu_2_1_automaticos_entran_al_dictamen_sin_captura(con_antecedentes, validada, usuarios):
    exp = validada(refrendo=True, curp=CURP_CONCLUIDO, nombre="Predio Refrendo Dictamen")
    d = tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Cumple")
    filas = {i["clave"]: i for i in d.verificacion}
    assert filas["elegibilidad-5"]["respuesta"] == "si" and "concluyó" in filas["elegibilidad-5"]["nota"]
    assert filas["priorizacion-2"]["respuesta"] == "si"
