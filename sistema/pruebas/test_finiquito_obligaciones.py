"""HU-6.3 · La constancia de finiquito cierra con el listado de las obligaciones del contrato del programa y su situación."""
import pytest

from nucleo import reloj
from seguimiento import cierre, finiquito

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_6_3 import _concluida

pytestmark = pytest.mark.django_db


def test_hu_6_3_el_finiquito_lista_las_obligaciones_del_contrato_cumplidas(pagada, usuarios):
    exp = _concluida(pagada, usuarios)
    with reloj.en("2026-11-23 10:30"):
        cierre.cerrar_expediente(usuarios["dir_drff"], exp)
    exp.refresh_from_db()
    ctx = finiquito.contexto(exp)
    obligaciones = ctx["obligaciones"]
    esperadas = exp.ejercicio.datos["obligaciones"]
    assert ctx["cumplio"] and not ctx["pendientes"]
    assert len(obligaciones) == len(esperadas) > 0
    assert {o["situacion"] for o in obligaciones} == {"Cumplida"}
    assert obligaciones[0]["numeral"] == esperadas[0]["numeral"]
    from django.template.loader import render_to_string
    html = render_to_string("seguimiento/cierre/finiquito_pdf.html", ctx)
    assert "VI. Cumplimiento de las obligaciones del contrato" in html
    assert "se cumplieron las obligaciones del contrato" in html and esperadas[0]["numeral"] in html
    assert finiquito.generar_pdf(exp)[:4] == b"%PDF"


def test_hu_6_3_las_obligaciones_de_peg_incluyen_al_nucleo_y_marcan_lo_no_cumplido(peg, usuarios):
    from .fixtures_m2 import registrar_peg

    exp = registrar_peg(usuarios, peg, nombre="Guardabosque finiquito")
    filas = finiquito.obligaciones_contrato(exp, cumplio=False, pendientes=[])
    partes = {f["parte"] for f in filas}
    assert "Persona Guardabosque" in partes and len(partes) == 2
    assert {f["situacion"] for f in filas} == {"No cumplida"}
    con_pend = finiquito.obligaciones_contrato(exp, cumplio=True, pendientes=["algo"])
    assert {f["situacion"] for f in con_pend} == {"Cumplida, con pendientes del apartado IV"}
