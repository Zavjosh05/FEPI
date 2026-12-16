"""HU-2.1 · El documento del dictamen técnico de PEG y PSAHEM trae el desglose del puntaje de selección (ROP 8.1.2) que
se capturó al dictaminar; los programas sin puntaje conservan la nota de que la priorización no se califica ahí."""
import re

import pytest

from dictamen import documentos, tecnico

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m2 import registrar_peg, registrar_validada

pytestmark = pytest.mark.django_db

NOTA_SIN_PUNTAJE = "Los criterios de priorización de las reglas no se califican aquí"


def _texto(html):
    sin_codigo = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", html)
    return " ".join(re.sub(r"<[^>]+>", " ", sin_codigo).split())


def test_hu_2_1_peg_el_pdf_del_dictamen_tecnico_desglosa_el_puntaje(peg, usuarios):
    exp = registrar_peg(usuarios, peg, nombre="Guardabosque con puntaje")
    d = tecnico.dictaminar(
        usuarios["dir_dpf"], exp, "factible", "Cumple los criterios del PEG.",
        {"priorizacion-3": {"respuesta": "si"}, "priorizacion-6": {"respuesta": "si"}},
    )
    total = tecnico.puntaje_expediente(exp)
    desglose = documentos.puntaje_para_pdf(d)
    assert desglose["total"] == total >= 10
    assert desglose["maximo"] == 42 and len(desglose["filas"]) == 9
    zona = next(f for f in desglose["filas"] if f["numeral"] == "8.1.2 c)")
    assert zona["cumple"] and zona["puntos"] == 5 and zona["origen"] == "revisión técnica"
    assert "tala ilegal" in zona["texto"]

    texto = _texto(documentos.html_tecnico(d, "DT-PRUEBA"))
    assert f"Puntaje de selección (PEG 8.1.2): {total} de 42 puntos." in texto
    assert "8.1.2 c)" in texto and "8.1.2 f)" in texto and "Revisión técnica" in texto
    assert f"Total {total} de 42" in texto
    assert "El puntaje no decide la factibilidad" in texto
    assert NOTA_SIN_PUNTAJE not in texto


def test_hu_2_1_psahem_el_pdf_del_dictamen_tecnico_desglosa_el_puntaje(psa, usuarios):
    exp = registrar_validada(usuarios, psa, municipio="Ozumba", nombre="Predio con puntaje", solicitante="Titular PSA",
                             modalidad="cuenca_alta", ha=50)
    d = tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Cumple.",
                           {"priorizacion-1": {"puntos_obtenidos": 3}})
    desglose = documentos.puntaje_para_pdf(d)
    assert desglose["total"] == tecnico.puntaje_expediente(exp) >= 3
    assert desglose["filas"][0]["puntos"] == 3 and desglose["filas"][0]["origen"] == "dictamen técnico"
    texto = _texto(documentos.html_tecnico(d, "DT-PRUEBA"))
    assert f"Puntaje de selección (PSA 8.1.2): {desglose['total']} de {desglose['maximo']} puntos." in texto
    assert NOTA_SIN_PUNTAJE not in texto


def test_hu_2_1_cc_sin_puntaje_conserva_la_nota(cc, usuarios):
    exp = registrar_validada(usuarios, cc, nombre="Predio CC sin puntaje")
    d = tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Reforestación de 6 años con densidad de 72 %.")
    assert documentos.puntaje_para_pdf(d) is None
    texto = _texto(documentos.html_tecnico(d, "DT-PRUEBA"))
    assert NOTA_SIN_PUNTAJE in texto and "Puntaje de selección" not in texto
