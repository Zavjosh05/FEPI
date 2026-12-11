"""Pruebas del Paso 28 (HU-8.11 · Punto 28 · I-3): obligaciones periódicas, captura/corrección en portal y monitoreo."""
from datetime import date

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from ejecucion import obligaciones, reportes
from nucleo import dias_habiles, reloj
from seguimiento.models import Senalamiento

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_4_3 import CONTRASENA_PORTAL, FIRMA, delegado_de

pytestmark = pytest.mark.django_db


def _peg_firmado(contratadas):
    with reloj.en(FIRMA):
        _, (exp,) = contratadas("PEG", cuantas=1)
    return exp


def test_hu_8_11_periodos_desde_firma_y_quinto_dia_habil(contratadas):
    """En PEG los periodos arrancan desde el mes de firma del contrato y su límite es el quinto día hábil
    del mes siguiente; en CC se genera la obligación única del Informe Final."""
    exp_peg = _peg_firmado(contratadas)
    cal = obligaciones.calendario_obligaciones(exp_peg, hoy=date(2026, 7, 2))
    claves = [f["clave"] for f in cal]
    assert "2026-06" in claves and "2026-05" not in claves
    junio = next(f for f in cal if f["clave"] == "2026-06")
    assert junio["fecha_limite"] == dias_habiles.sumar_dias_habiles(date(2026, 6, 30), 5)
    assert junio["estado"] == "por_entregar"
    assert junio["fecha_limite"] == date(2026, 7, 7)
    for dia in (1, 2, 7, 8):
        hoy = date(2026, 7, dia)
        monitor = obligaciones.analizar_cumplimiento(exp_peg, hoy=hoy)
        assert monitor["faltas_totales"] == int(dia > 7)

    with reloj.en(FIRMA):
        _, (exp_cc,) = contratadas("CC", cuantas=1)
    cal_cc = obligaciones.calendario_obligaciones(exp_cc, hoy=date(2026, 7, 2))
    assert len(cal_cc) == 1 and cal_cc[0]["clave"] == "unico"


def test_hu_8_11_corte_configurable_compartido(contratadas, monkeypatch):
    exp = _peg_firmado(contratadas)
    periodo = reportes.periodos(exp)[0]
    monkeypatch.setitem(obligaciones.config_obligacion(exp), "dias_habiles_mes_siguiente", 2)
    limite = date(2026, 7, 2)
    assert obligaciones.calendario_obligaciones(exp, limite)[0]["fecha_limite"] == limite
    assert reportes.situacion(exp, periodo, limite)["estado"] == "sin_reporte"
    assert reportes.situacion(exp, periodo, date(2026, 7, 3))["estado"] == "no_entrego"


def test_hu_8_11_captura_actualizacion_devolucion_y_reenvio_en_portal(client, contratadas, usuarios, cuenta_portal):
    """Desde el portal se captura el reporte (generando PDF estándar), se actualiza antes de revisar sin duplicar,
    la Delegación lo devuelve con comentario y la persona lo corrige y reenvía."""
    exp = _peg_firmado(contratadas)
    deleg = delegado_de(usuarios, exp)
    with reloj.en(FIRMA):
        persona = cuenta_portal(exp)

    client.login(username=persona.username, password=CONTRASENA_PORTAL)
    html_portal = client.get(reverse("portal:expediente", args=[exp.folio])).content.decode()
    assert 'data-prueba="obligaciones-periodicas-portal"' in html_portal
    assert 'data-prueba="form-reporte-periodico"' in html_portal

    # 1. Captura en el portal sin subir archivo -> genera PDF estándar del sistema
    with reloj.en("2026-07-02 10:00"):
        resp = client.post(
            reverse("ejecucion_portal:capturar_reporte", args=[exp.folio]),
            {
                "periodo": "2026-06",
                "actividades": ["recorridos_vigilancia", "prevencion_incendios"],
                "fechas_actividades": "5, 12 y 20 de junio",
                "lugares": "Paraje El Mirador",
                "resumen": "Tres recorridos de vigilancia sin incidentes de incendio.",
            },
            follow=True,
        )
    assert resp.status_code == 200 and "Reporte registrado" in resp.content.decode()
    assert exp.comprobaciones.filter(tipo="reporte_mensual", periodo="2026-06").count() == 1
    comp = exp.comprobaciones.get(tipo="reporte_mensual", periodo="2026-06")
    assert comp.en_plazo is True and comp.datos["generado_desde_formulario"] is True
    assert comp.archivo.open("rb").read(4) == b"%PDF"

    # 2. Actualizar antes de revisar -> actualiza el mismo registro sin duplicarlo y conserva historial
    with reloj.en("2026-07-03 11:00"):
        obligaciones.capturar_o_actualizar_reporte(
            persona, exp, "2026-06",
            actividades=["recorridos_vigilancia", "deteccion_plagas"],
            resumen="Actualización: cuatro recorridos y revisión de arbolado sano.",
            lugares="Paraje El Mirador y Cañada Norte",
        )
    assert exp.comprobaciones.filter(tipo="reporte_mensual", periodo="2026-06").count() == 1
    comp.refresh_from_db()
    assert "cuatro recorridos" in comp.descripcion
    assert comp.history.count() >= 2

    # 3. Delegación devuelve con comentario obligatorio (sin comentario se rechaza)
    with pytest.raises(ValidationError, match="observaciones"):
        reportes.revisar(deleg, comp, "devuelto", "")
    with reloj.en("2026-07-04 09:00"):
        reportes.revisar(deleg, comp, "devuelto", "Precisar coordenadas o paraje exacto del recorrido.")

    # 4. Persona corrige y vuelve a enviar desde el portal -> genera un segundo envío vigente
    with reloj.en("2026-07-05 10:00"):
        comp2 = obligaciones.capturar_o_actualizar_reporte(
            persona, exp, "2026-06",
            actividades=["recorridos_vigilancia"],
            resumen="Corrección: paraje El Mirador, sector sur, sin novedades.",
            lugares="El Mirador Sector Sur",
        )
    assert exp.comprobaciones.filter(tipo="reporte_mensual", periodo="2026-06").count() == 2
    assert comp2.pk != comp.pk


def test_hu_8_11_monitoreo_semaforo_y_senalamientos_1_y_3_meses(client, contratadas, usuarios):
    """Un mes sin reporte dispara señalamiento de suspensión temporal (8.1.9.1 a);
    tres meses seguidos sin reporte disparan propuesta de cancelación (8.1.8 i / 8.1.9.2 f)."""
    exp = _peg_firmado(contratadas)
    dpf = usuarios["dir_dpf"]

    # Al 15 de julio (junio ya venció el 7 de julio): 1 falta -> señalamiento de suspensión, aún no cancelación
    r1 = obligaciones.evaluar_faltas_y_senalamientos(dpf, exp, hoy=date(2026, 7, 15))
    assert r1["faltas_totales"] == 1 and r1["alerta_suspension"] is True and r1["alerta_cancelacion"] is False
    assert r1["semaforo"] == "atrasado"
    assert Senalamiento.objects.filter(expediente=exp, tipo="reportes_incumplidos").exists()
    assert not Senalamiento.objects.filter(expediente=exp, tipo="baja_reportes").exists()

    # Al 15 de septiembre (junio, julio y agosto vencidos sin reporte): 3 meses seguidos -> propuesta de cancelación
    r3 = obligaciones.evaluar_faltas_y_senalamientos(dpf, exp, hoy=date(2026, 9, 15))
    assert r3["faltas_consecutivas"] >= 3 and r3["alerta_cancelacion"] is True
    assert r3["semaforo"] == "critico"
    assert Senalamiento.objects.filter(expediente=exp, tipo="baja_reportes").exists()

    # Tablero de monitoreo carga para la Dirección de Protección Forestal
    client.force_login(dpf)
    with reloj.en("2026-09-15 10:00"):
        html = client.get(reverse("ejecucion:monitoreo") + f"?ejercicio={exp.ejercicio_id}").content.decode()
    assert 'data-prueba="tabla-monitoreo"' in html and exp.folio in html and 'data-semaforo="critico"' in html
