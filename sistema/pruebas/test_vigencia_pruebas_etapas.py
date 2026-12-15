"""Frente 3B · Vigencia de fechas y plazos en todas las etapas en modo de pruebas."""
from datetime import date, timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from contrato import firma
from convocatorias.demo import cargar_convocatorias_demo
from convocatorias.models import Convocatoria, EstadoConvocatoria
from dictamen import seguimiento, sesiones
from dictamen.models import TipoSesion
from nucleo import demo_calendario, dias_habiles, plazos, reloj
from nucleo.models import Ejercicio, Hito, Notificacion

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de

pytestmark = pytest.mark.django_db

PROGRAMAS = ("CC", "MFS", "PS", "RHF", "PSA", "PEG")
FECHAS_PRUEBA = (date(2026, 12, 22), date(2027, 2, 10))


def test_vigencia_pruebas_activa_respeta_pytest_settings_y_entorno(settings, monkeypatch):
    monkeypatch.delenv("VIGENCIA_PRUEBAS", raising=False)
    monkeypatch.setenv("CARGAR_DEMO", "1")
    if hasattr(settings, "VIGENCIA_PRUEBAS"):
        delattr(settings, "VIGENCIA_PRUEBAS")
    # En pytest permanece apagada por omisión aunque CARGAR_DEMO=1.
    assert plazos.vigencia_pruebas_activa() is False

    settings.VIGENCIA_PRUEBAS = True
    assert plazos.vigencia_pruebas_activa() is True

    settings.VIGENCIA_PRUEBAS = False
    assert plazos.vigencia_pruebas_activa() is False

    settings.VIGENCIA_PRUEBAS = None
    monkeypatch.setenv("VIGENCIA_PRUEBAS", "1")
    assert plazos.vigencia_pruebas_activa() is True

    monkeypatch.setenv("VIGENCIA_PRUEBAS", "0")
    assert plazos.vigencia_pruebas_activa() is False


@pytest.mark.parametrize("fecha", FECHAS_PRUEBA)
def test_ejercicios_en_vigor_en_diciembre_2026_y_2027_para_los_seis_programas(catalogos, settings, fecha):
    Ejercicio.objects.filter(anio=2026, programa__clave__in=PROGRAMAS).update(fecha_fin=date(2026, 12, 31))
    ejercicios = {e.programa.clave: e for e in Ejercicio.objects.filter(anio=2026).select_related("programa")}
    assert set(ejercicios) >= set(PROGRAMAS)

    settings.VIGENCIA_PRUEBAS = True
    for clave in PROGRAMAS:
        assert ejercicios[clave].en_vigor(fecha) is True, (clave, fecha)
    visibles = set(
        Ejercicio.objects.filter(anio=2026)
        .filter(Ejercicio.en_vigor_el(fecha))
        .values_list("programa__clave", flat=True)
    )
    assert set(PROGRAMAS) <= visibles

    settings.VIGENCIA_PRUEBAS = False
    if fecha > date(2026, 12, 31):
        for clave in PROGRAMAS:
            assert ejercicios[clave].en_vigor(fecha) is False, (clave, fecha)
        visibles_off = set(
            Ejercicio.objects.filter(anio=2026)
            .filter(Ejercicio.en_vigor_el(fecha))
            .values_list("programa__clave", flat=True)
        )
        assert not (set(PROGRAMAS) & visibles_off)


@pytest.mark.parametrize("fecha", FECHAS_PRUEBA)
def test_convocatorias_vigentes_en_diciembre_2026_y_2027(catalogos, settings, fecha):
    cargar_convocatorias_demo()
    convs = {c.programa.clave: c for c in Convocatoria.objects.filter(anio=2026).select_related("programa", "ejercicio")}
    assert set(convs) >= set(PROGRAMAS)

    settings.VIGENCIA_PRUEBAS = False
    assert "la recepción cerró el" in convs["CC"].motivo_sin_recepcion(fecha)

    settings.VIGENCIA_PRUEBAS = True
    with reloj.en(f"{fecha.isoformat()} 10:00"):
        for clave in PROGRAMAS:
            conv = convs[clave]
            assert conv.motivo_sin_recepcion(fecha) == "", (clave, fecha)
            assert conv.motivo_sin_recepcion() == "", (clave, fecha)
            if not conv.recepcion_permanente:
                assert conv.cierre_vigente is not None
                assert conv.cierre_vigente >= fecha + timedelta(days=30), (clave, fecha)

    # Una convocatoria cerrada explícitamente sigue bloqueando recepción.
    convs["CC"].estado = EstadoConvocatoria.CERRADA
    convs["CC"].save(update_fields=["estado"])
    assert "Cerrada" in convs["CC"].motivo_sin_recepcion(fecha)


def test_demo_calendario_avanza_en_2027_con_vigencia_pruebas(catalogos, settings, monkeypatch):
    monkeypatch.delenv("DEMO_FECHA_CORTE", raising=False)

    settings.VIGENCIA_PRUEBAS = False
    with reloj.en("2027-02-10 08:00"):
        assert demo_calendario.fecha_corte() == date(2026, 12, 31)

    settings.VIGENCIA_PRUEBAS = True
    with reloj.en("2027-02-10 08:00"):
        assert demo_calendario.fecha_corte() == date(2027, 2, 10)
        assert demo_calendario.meses_terminados("2026-10") == ["2026-10", "2026-11", "2026-12"]

    monkeypatch.setenv("DEMO_FECHA_CORTE", "2027-02-10")
    assert demo_calendario.fecha_corte() == date(2027, 2, 10)


def test_dias_habiles_calcula_2027_y_anios_posteriores_sin_error(catalogos):
    assert not dias_habiles.es_habil(date(2027, 1, 1))       # Año Nuevo 2027
    assert not dias_habiles.es_habil(date(2027, 2, 1))       # Constitución 2027
    assert dias_habiles.es_habil(date(2027, 2, 2))
    # 31-dic-2026 + 1 hábil salta 1-ene (inhábil) y 2-3-ene (fin de semana) -> lunes 4-ene-2027
    assert dias_habiles.sumar_dias_habiles(date(2026, 12, 31), 1) == date(2027, 1, 4)
    assert dias_habiles.sumar_dias_habiles(date(2027, 2, 10), 5) == date(2027, 2, 17)
    # Año posterior sin archivo JSON (2028) calcula sin fallar
    assert dias_habiles.sumar_dias_habiles(date(2028, 1, 10), 5) == date(2028, 1, 17)

    with dias_habiles.inhabiles_en_memoria():
        assert not dias_habiles.es_habil(date(2027, 3, 15))  # Benito Juárez 2027
        assert dias_habiles.sumar_dias_habiles(date(2027, 2, 10), 5) == date(2027, 2, 17)


def test_contrato_revisar_firmas_y_registrar_firma_con_vigencia_pruebas(en_delegacion, usuarios, pdf, settings):
    _, (exp,) = en_delegacion("PS")
    Hito.objects.filter(expediente=exp, clave="publicacion_resultados").update(
        fecha_hora=timezone.now() - timedelta(days=45))
    Notificacion.objects.filter(expediente=exp, tipo="resultados").update(
        notificada_en=timezone.now() - timedelta(days=45),
        enviada_en=timezone.now() - timedelta(days=46),
    )

    settings.VIGENCIA_PRUEBAS = True
    assert firma.revisar_firmas(date(2027, 2, 10)) == 0
    exp.refresh_from_db()
    assert exp.estado.clave == "contrato_en_delegacion"

    puntos = [p["clave"] for p in firma.puntos_de_verificacion(exp)]
    contrato = firma.registrar_firma(
        delegado_de(usuarios, exp),
        exp,
        firmado_en=None,
        firmante="persona",
        firmante_nombre=exp.solicitante.nombre,
        archivo=pdf("firmado.pdf"),
        verificacion=puntos,
    )
    exp.refresh_from_db()
    assert exp.estado.clave == "contratada"
    assert contrato.dentro_de_plazo is False
    assert any(k == "Situación" and "fuera de plazo" in v.lower()
               for k, v in contrato.acuse_firma.contenido["renglones"])


def test_seguimiento_cerrar_sesion_demostrativa_antes_de_fecha_hora(cc, validada, usuarios):
    exp = validada()
    s = sesiones.crear_sesion(
        usuarios["comite"], cc, TipoSesion.SEGUIMIENTO, fecha_sesion(6), "Sala",
        "Quórum\nSeguimiento de prueba",
    )
    sesiones.agregar_documento(usuarios["comite"], s, documento_sesion(), "Casos")
    sesiones.enviar_convocatoria(usuarios["comite"], s)
    seguimiento.registrar_acuerdo(
        usuarios["comite"], s, "caso_fortuito", "Atender el caso fortuito", [exp], causa="Aviso",
    )

    # Sesión ordinaria no demostrativa sigue bloqueando cierre anticipado.
    with pytest.raises(ValidationError, match="antes de celebrarse"):
        seguimiento.cerrar_sesion(usuarios["comite"], s, "Cierre")

    # Sesión demostrativa sí permite cerrar aun con ahora < fecha_hora (consistente con aprobacion.py).
    s.demostrativa = True
    s.save(update_fields=["demostrativa"])
    seguimiento.cerrar_sesion(usuarios["comite"], s, "Cierre demostrativo")
    s.refresh_from_db()
    assert s.estado == "celebrada"
