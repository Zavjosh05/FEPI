"""HU-4.3 · Modo piloto (W-51, C-03): con ``PILOTO_SIN_FECHAS`` se reporta un periodo de PEG que todavía no empieza y se
envía su evaluación al CASPEG antes de que termine; nadie queda «no entregó» antes de tiempo. Apagado, las fechas mandan."""
import pytest
from django.core.exceptions import ValidationError

from ejecucion import reportes
from ejecucion.models import EvaluacionPeriodo
from nucleo import reloj

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_4_3 import _reporte, dos  # noqa: F401

pytestmark = pytest.mark.django_db
JUNIO = "2026-06-25 10:00"   # junio en curso; julio todavía no empieza


def test_hu_4_3_sin_modo_piloto_las_fechas_del_periodo_mandan(dos, usuarios, pdf, settings):
    settings.PILOTO_SIN_FECHAS = False
    a, _ = dos
    with pytest.raises(ValidationError, match="todavía no empieza"):
        _reporte(usuarios, a, "2026-07", pdf, JUNIO)
    _reporte(usuarios, a, "2026-06", pdf, JUNIO)
    with reloj.en(JUNIO), pytest.raises(ValidationError, match="todavía no termina"):
        reportes.enviar_evaluacion(usuarios["dir_dpf"], a.ejercicio, "2026-06")
    with reloj.en(JUNIO):
        assert reportes.periodos_por_evaluar(usuarios["dir_dpf"]) == []


def test_hu_4_3_modo_piloto_reporta_evalua_y_envia_sin_esperar_al_periodo(dos, usuarios, pdf, settings):
    settings.PILOTO_SIN_FECHAS = True
    a, b = dos
    dpf = usuarios["dir_dpf"]
    c = _reporte(usuarios, a, "2026-07", pdf, JUNIO)          # julio todavía no empieza
    with reloj.en(JUNIO):
        assert [x["periodo"]["clave"] for x in reportes.historial(a)][-1] == "2026-07"
        reportes.revisar(delegado_de(usuarios, a), c, "revisado")
        reportes.evaluar_periodo(dpf, a, "2026-07", "cumple")
        pendientes = reportes.periodos_por_evaluar(dpf)
        assert [(p["periodo"]["clave"], p["por_enviar"]) for p in pendientes if p["periodo"]["clave"] == "2026-07"] == [("2026-07", 1)]
        envio = reportes.enviar_evaluacion(dpf, a.ejercicio, "2026-07")
    assert (envio.cumplen, envio.no_entregaron) == (1, 0)
    assert not EvaluacionPeriodo.objects.filter(expediente=b, periodo="2026-07").exists()   # b no queda «no entregó»


@pytest.mark.parametrize("piloto", [False, True])
def test_hu_4_3_no_marcar_ausencia_antes_del_corte_tras_devolucion(dos, usuarios, pdf, settings, piloto):
    settings.PILOTO_SIN_FECHAS = piloto
    a, b = dos
    dpf = usuarios["dir_dpf"]
    c = _reporte(usuarios, a, "2026-06", pdf, "2026-07-01 10:00")
    with reloj.en("2026-07-02 12:00"):
        reportes.revisar(delegado_de(usuarios, a), c, "devuelto", "Corregir el archivo.")
        with pytest.raises(ValidationError, match="No hay evaluaciones|todavía no termina"):
            reportes.enviar_evaluacion(dpf, a.ejercicio, "2026-06")
        assert not EvaluacionPeriodo.objects.filter(expediente__in=[a, b]).exists()
        assert not reportes.periodos_por_evaluar(dpf)
    with reloj.en("2026-07-08 12:00"):
        envio = reportes.enviar_evaluacion(dpf, a.ejercicio, "2026-06")
        assert envio.no_entregaron == 2
