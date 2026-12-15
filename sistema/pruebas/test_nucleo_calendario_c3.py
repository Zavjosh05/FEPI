"""C3.1 · Calendario de demostración separado de las vigencias oficiales (plan del 15-dic, «Fechas · C3»).

Las cinco convocatorias de demostración cierran la recepción el 20-dic-2026 y la de Guardabosques no tiene cierre. Se prueba
el cambio de año con el reloj simulado (20 y 21-dic, 31-dic y 1-ene-2027) en los dos modos:

* operación (``VIGENCIA_PRUEBAS`` apagado): rigen las fechas cargadas, sin excepción;
* pruebas (``VIGENCIA_PRUEBAS`` encendido): solo las convocatorias marcadas «fecha de demostración» siguen recibiendo
  después de su cierre; una convocatoria oficial (sin esa marca) cierra en su fecha también en modo de pruebas.
"""
from datetime import date

import pytest
from django.core.exceptions import ValidationError

from convocatorias.demo import cargar_convocatorias_demo
from convocatorias.models import Convocatoria
from nucleo import reloj
from nucleo.models import Ejercicio, Expediente

from .fixtures_m2 import peg, registrar_peg  # noqa: F401

pytestmark = pytest.mark.django_db

CON_CIERRE = ("CC", "MFS", "PS", "RHF", "PSA")
FIN_DE_ANIO = date(2026, 12, 31)

# (fecha, modo de pruebas) → ¿recibe la convocatoria de demostración con cierre el 20-dic?, ¿el ejercicio 2026 está en vigor?
MATRIZ = [
    (date(2026, 12, 20), False, True, True),
    (date(2026, 12, 21), False, False, True),
    (date(2026, 12, 31), False, False, True),
    (date(2027, 1, 1), False, False, False),
    (date(2026, 12, 20), True, True, True),
    (date(2026, 12, 21), True, True, True),
    (date(2026, 12, 31), True, True, True),
    (date(2027, 1, 1), True, True, True),
]


@pytest.fixture
def calendario(catalogos):
    cargar_convocatorias_demo()
    Ejercicio.objects.filter(anio=2026).update(fecha_fin=FIN_DE_ANIO)
    return {c.programa.clave: c for c in Convocatoria.objects.filter(anio=2026).select_related("programa", "ejercicio")}


def test_c3_1_las_cinco_de_demostracion_cierran_el_20_y_peg_no_tiene_cierre(calendario):
    for clave in CON_CIERRE:
        conv = calendario[clave]
        assert conv.fechas_demostracion and conv.cierre_recepcion == date(2026, 12, 20), clave
    # Guardabosques: sus reglas no ponen fecha límite (Convocatoria base quinta); la fecha guardada no rige.
    assert calendario["PEG"].recepcion_permanente and calendario["PEG"].cierre_vigente is None


@pytest.mark.parametrize("fecha, pruebas, recibe, en_vigor", MATRIZ,
                         ids=[f"{f:%Y-%m-%d}-{'pruebas' if p else 'operacion'}" for f, p, *_ in MATRIZ])
def test_c3_1_matriz_de_fechas_operacion_y_pruebas(calendario, settings, fecha, pruebas, recibe, en_vigor):
    settings.VIGENCIA_PRUEBAS = pruebas
    with reloj.en(f"{fecha.isoformat()} 10:00"):
        for clave in CON_CIERRE:
            motivo = calendario[clave].motivo_sin_recepcion()
            assert (motivo == "") is recibe, (clave, motivo)
            if not recibe:
                assert "la recepción cerró el 20/12/2026" in motivo
        assert calendario["PEG"].motivo_sin_recepcion() == "", "Guardabosques recibe todo el año"
        for clave, conv in calendario.items():
            assert conv.ejercicio.en_vigor(fecha) is en_vigor, clave
        visibles = set(Ejercicio.objects.filter(anio=2026).filter(Ejercicio.en_vigor_el(fecha))
                       .values_list("programa__clave", flat=True))
        assert (set(calendario) <= visibles) is en_vigor


@pytest.mark.parametrize("fecha", [date(2026, 12, 21), date(2027, 1, 1)])
def test_c3_1_una_convocatoria_oficial_cierra_en_su_fecha_tambien_en_modo_de_pruebas(calendario, settings, fecha):
    oficial = calendario["CC"]
    oficial.fechas_demostracion = False
    oficial.save(update_fields=["fechas_demostracion"])
    settings.VIGENCIA_PRUEBAS = True
    with reloj.en(f"{fecha.isoformat()} 10:00"):
        assert oficial.cierre_vigente == date(2026, 12, 20)
        assert "la recepción cerró el 20/12/2026" in oficial.motivo_sin_recepcion()
        assert calendario["MFS"].motivo_sin_recepcion() == "", "la de demostración sigue recibiendo"


@pytest.mark.parametrize("fecha, pruebas, registra", [
    (date(2026, 12, 20), False, True),
    (date(2026, 12, 21), False, False),
    (date(2026, 12, 21), True, True),
    (date(2027, 1, 1), False, False),
    (date(2027, 1, 1), True, True),
])
def test_c3_1_la_ventanilla_respeta_el_calendario_al_registrar(calendario, settings, nueva_solicitud, fecha, pruebas,
                                                             registra):
    settings.VIGENCIA_PRUEBAS = pruebas
    with reloj.en(f"{fecha.isoformat()} 10:00"):
        if registra:
            assert nueva_solicitud().folio
        else:
            with pytest.raises(ValidationError, match="cerró el 20/12/2026|ya terminó"):
                nueva_solicitud()
            assert not Expediente.objects.filter(ejercicio=calendario["CC"].ejercicio).exists()


@pytest.mark.parametrize("fecha, pruebas, registra", [
    (date(2026, 12, 21), False, True),
    (date(2026, 12, 31), False, True),
    (date(2027, 1, 1), False, False),
    (date(2027, 1, 1), True, True),
])
def test_c3_1_guardabosques_sin_cierre_hasta_el_fin_del_ejercicio(calendario, settings, usuarios, peg, fecha, pruebas,
                                                                registra):
    settings.VIGENCIA_PRUEBAS = pruebas
    with reloj.en(f"{fecha.isoformat()} 10:00"):
        if registra:
            assert registrar_peg(usuarios, peg).folio
        else:
            with pytest.raises(ValidationError, match="ya terminó"):
                registrar_peg(usuarios, peg)


def test_c3_1_el_reloj_de_demostracion_no_se_queda_fuera_del_bloque(calendario, settings):
    """El reloj simulado está aislado: al salir del bloque vuelve la fecha real y la convocatoria conserva su cierre."""
    settings.VIGENCIA_PRUEBAS = True
    with reloj.en("2027-01-01 10:00"):
        assert calendario["CC"].cierre_vigente > date(2026, 12, 20)
    assert not reloj.activo()
    calendario["CC"].refresh_from_db()
    assert calendario["CC"].cierre_recepcion == date(2026, 12, 20), "la fecha guardada no se toca"
