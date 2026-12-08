"""Pruebas del Paso 27 (HU-8.10 · Punto 27 · DEC-6): programación ponderada de sesiones del Comité."""
from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from dictamen import aprobacion, programacion, sesiones
from dictamen.models import CaracterSesion, ProgramacionSesion, TipoSesion
from nucleo.trazabilidad import historial_expediente

from .fixtures_m2 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db


def _sesion_cc(usuarios, cc, dias_adelante, capacidad=None):
    fecha = timezone.now() + timedelta(days=dias_adelante)
    return sesiones.crear_sesion(
        usuarios["comite"], cc, TipoSesion.APROBACION, fecha, "Sala Comité",
        "1. Lista de asistencia\n2. Aprobación de listados",
        caracter=CaracterSesion.ORDINARIA, presupuesto=Decimal("1000000"),
        capacidad=capacidad,
    )


def test_hu_8_10_puntuacion_sigue_pesos_configurados(dictaminada, cc):
    """La puntuación pondera las 4 dimensiones según los pesos configurados (40/30/15/15 y personalizables)."""
    exp_alta = dictaminada(nombre="Ref Refrendo", modalidad="reforestacion", refrendo=True, ha=10)
    exp_baja = dictaminada(nombre="Plant Normal", modalidad="plantacion_maderable", refrendo=False, ha=2, municipio="Ozumba")

    p_alta = programacion.puntuar_expediente(exp_alta, max_tamano=10.0)
    p_baja = programacion.puntuar_expediente(exp_baja, max_tamano=10.0)
    assert p_alta["puntuacion"] > p_baja["puntuacion"]
    assert set(p_alta["desglose"]) >= {"prioridad_rop", "urgencia_plazo", "importancia_programa", "tamano"}

    # Cambiando pesos (100 % tamaño) la diferencia refleja el peso nuevo
    p_tam_alta = programacion.puntuar_expediente(
        exp_alta, max_tamano=10.0,
        pesos={"prioridad_rop": 0, "urgencia_plazo": 0, "importancia_programa": 0, "tamano": 100},
    )
    p_tam_baja = programacion.puntuar_expediente(
        exp_baja, max_tamano=10.0,
        pesos={"prioridad_rop": 0, "urgencia_plazo": 0, "importancia_programa": 0, "tamano": 100},
    )
    assert p_tam_alta["puntuacion"] == Decimal("100.00")
    assert p_tam_baja["puntuacion"] < Decimal("30.00")


def test_hu_8_10_reparto_equitativo_capacidad_y_restriccion_rop(dictaminada, usuarios, cc):
    """Reparto equitativo entre sesiones abiertas respetando capacidad, sin invertir jamás el orden ROP,
    y cada sesión propone listados solo con sus expedientes programados."""
    e_pri1 = dictaminada(nombre="Prioritario 1", modalidad="reforestacion", refrendo=True, ha=5)
    e_pri2 = dictaminada(nombre="Prioritario 2", modalidad="reforestacion", refrendo=True, ha=4, municipio="Ozumba")
    e_norm1 = dictaminada(nombre="Normal 1", modalidad="plantacion_maderable", refrendo=False, ha=3, municipio="Tlalmanalco")
    e_norm2 = dictaminada(nombre="Normal 2", modalidad="plantacion_maderable", refrendo=False, ha=2, municipio="Juchitepec")

    s1 = _sesion_cc(usuarios, cc, dias_adelante=5, capacidad=5)
    s2 = _sesion_cc(usuarios, cc, dias_adelante=10, capacidad=5)

    res = programacion.programar_expedientes(usuarios["comite"], cc)
    assert len(res["programados"]) == 4

    en_s1 = {p.expediente_id for p in ProgramacionSesion.objects.filter(sesion=s1, vigente=True)}
    en_s2 = {p.expediente_id for p in ProgramacionSesion.objects.filter(sesion=s2, vigente=True)}
    # Reparto equitativo: 2 en s1 y 2 en s2
    assert len(en_s1) == 2 and len(en_s2) == 2
    # Restricción ROP: los dos prioritarios (reforestación + refrendo) quedan en la sesión más próxima (s1)
    assert en_s1 == {e_pri1.pk, e_pri2.pk}
    assert en_s2 == {e_norm1.pk, e_norm2.pk}

    # La sesión 1 propone listados SOLO con sus 2 expedientes programados
    resol_s1 = aprobacion.proponer_listados(usuarios["comite"], s1, Decimal("500000"))
    assert {r.expediente_id for r in resol_s1} == en_s1

    # La sesión 2 propone listados SOLO con sus 2 expedientes programados
    resol_s2 = aprobacion.proponer_listados(usuarios["comite"], s2, Decimal("500000"))
    assert {r.expediente_id for r in resol_s2} == en_s2


def test_hu_8_10_capacidad_y_aviso_en_riesgo_de_vencer(dictaminada, usuarios, cc):
    """Cuando no caben en las sesiones abiertas o la sesión excede el límite ROP, genera aviso en riesgo."""
    e1 = dictaminada(nombre="Predio Cupo 1", modalidad="reforestacion", refrendo=True)
    e2 = dictaminada(nombre="Predio Cupo 2", modalidad="plantacion_maderable", refrendo=False, municipio="Ozumba")
    s1 = _sesion_cc(usuarios, cc, dias_adelante=5, capacidad=1)

    res = programacion.programar_expedientes(usuarios["comite"], cc)
    assert len(res["programados"]) == 1 and res["programados"][0].expediente_id == e1.pk
    assert [e.pk for e in res["sin_sesion"]] == [e2.pk]
    assert any(r["expediente"].pk == e2.pk for r in res["en_riesgo"])


def test_hu_8_10_mover_manual_con_motivo_trazabilidad_y_restriccion_rop(client, dictaminada, usuarios, cc):
    """Mover a mano exige motivo, bloquea inversiones ROP, permite movimientos válidos y deja trazabilidad."""
    e_pri = dictaminada(nombre="Pri ROP", modalidad="reforestacion", refrendo=True)
    e_norm1 = dictaminada(nombre="Norm A", modalidad="plantacion_maderable", refrendo=False, municipio="Ozumba")
    e_norm2 = dictaminada(nombre="Norm B", modalidad="plantacion_maderable", refrendo=False, municipio="Tlalmanalco")

    s1 = _sesion_cc(usuarios, cc, dias_adelante=5, capacidad=3)
    s2 = _sesion_cc(usuarios, cc, dias_adelante=10, capacidad=3)
    programacion.programar_expedientes(usuarios["comite"], cc)

    prog_pri = ProgramacionSesion.objects.get(expediente=e_pri, vigente=True)
    prog_norm1 = ProgramacionSesion.objects.get(expediente=e_norm1, vigente=True)
    assert prog_pri.sesion == s1

    # Sin motivo se rechaza
    with pytest.raises(ValidationError, match="motivo"):
        programacion.mover_expediente_sesion(usuarios["comite"], prog_pri, s2, "   ")

    # Mover e_pri (mayor prioridad ROP) a s2 mientras e_norm1 está en s1 rompe restricción ROP -> se rechaza
    if prog_norm1.sesion == s1:
        with pytest.raises(ValidationError, match="mayor prioridad según las ROP"):
            programacion.mover_expediente_sesion(usuarios["comite"], prog_pri, s2, "Intento que invierte ROP")

    # Mover e_norm1 (igual prioridad que e_norm2 en s2) de s1 a s2 sí procede y queda en trazabilidad
    prog_mov = prog_norm1 if prog_norm1.sesion == s1 else ProgramacionSesion.objects.get(expediente=e_norm2, vigente=True)
    dest = s2 if prog_mov.sesion == s1 else s1
    programacion.mover_expediente_sesion(usuarios["comite"], prog_mov, dest, "Ajuste de agenda del Comité")
    prog_mov.refresh_from_db()
    assert prog_mov.sesion == dest and prog_mov.movido_manualmente is True
    assert any(f["registro"] == "Programación de sesión" for f in historial_expediente(prog_mov.expediente))

    # Pantalla de programación de sesiones carga con el desglose
    client.force_login(usuarios["comite"])
    html = client.get(reverse("dictamen:programacion_sesiones") + f"?ejercicio={cc.pk}").content.decode()
    assert 'data-prueba="tabla-cola-sesiones"' in html and e_pri.folio in html
