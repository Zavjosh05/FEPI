"""Pruebas del Paso 28 (HU-8.11 · Punto 28 · I-3): obligaciones periódicas, captura/corrección en portal y monitoreo."""
import hashlib
from datetime import date

import pytest
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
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


def _renglones(acuse):
    return dict(acuse.contenido["renglones"])


def test_hu_8_11_cada_version_del_reporte_tiene_su_acuse(client, contratadas, usuarios, cuenta_portal):
    """RU-29: al actualizar un reporte sin revisar, la versión nueva lleva su propio acuse (archivo, fecha, plazo y
    huella); el de la primera entrega no cambia y sigue siendo una sola obligación."""
    exp = _peg_firmado(contratadas)
    deleg = delegado_de(usuarios, exp)
    with reloj.en(FIRMA):
        persona = cuenta_portal(exp)
    antes = exp.acuses.count()

    with reloj.en("2026-07-02 10:00"):
        comp = obligaciones.capturar_o_actualizar_reporte(persona, exp, "2026-06", resumen="Dos recorridos.")
    primero = comp.acuse
    entrega, huella_1, pdf_1 = comp.enviada_en, comp.huella, primero.huella

    with reloj.en("2026-07-03 11:00"):
        obligaciones.capturar_o_actualizar_reporte(persona, exp, "2026-06", resumen="Tres recorridos.")
    comp.refresh_from_db()
    segundo = comp.acuse
    assert exp.comprobaciones.filter(periodo="2026-06").count() == 1 and exp.acuses.count() == antes + 2
    assert segundo.pk != primero.pk and comp.huella != huella_1
    assert comp.enviada_en == entrega, "la fecha de la primera entrega se conserva"

    # El primer acuse queda como se emitió, y el segundo identifica la versión que se va a revisar.
    primero.refresh_from_db()
    assert primero.huella == pdf_1 == hashlib.sha256(primero.archivo.open("rb").read()).hexdigest()
    assert huella_1[:16] in _renglones(primero)["Documento"]
    r = _renglones(segundo)
    assert comp.huella[:16] in r["Documento"] and huella_1[:16] not in r["Documento"]
    assert r["Versión"].startswith("2") and "03/07/2026" in r["Fecha y hora"]
    assert "02/07/2026" in r["Primera entrega"] and primero.folio in r["Primera entrega"]
    assert "07/07/2026" in r["Plazo"] and "EN PLAZO" in r["Plazo"]
    evento = exp.eventos.get(tipo="reporte_actualizado")
    assert evento.acuse_id == segundo.pk

    # Una actualización después del límite lo dice en su acuse, sin alterar lo que se entregó a tiempo.
    with reloj.en("2026-07-08 09:00"):
        obligaciones.capturar_o_actualizar_reporte(persona, exp, "2026-06", resumen="Cuatro recorridos.")
    comp.refresh_from_db()
    r = _renglones(comp.acuse)
    assert r["Versión"].startswith("3") and "FUERA DE PLAZO" in r["Plazo"]
    assert "en plazo" in r["Primera entrega"]
    versiones = comp.versiones
    assert [(v["numero"], v["en_plazo"], v["fecha"].day) for v in versiones] == [(1, True, 2), (2, True, 3), (3, False, 8)]
    assert [v["acuse"].pk for v in versiones] == [primero.pk, segundo.pk, comp.acuse_id]
    for v in versiones:  # cada archivo se conserva y coincide con su huella y su acuse
        with default_storage.open(v["archivo"]) as f:
            assert hashlib.sha256(f.read()).hexdigest() == v["huella"]
        assert v["huella"][:16] in _renglones(v["acuse"])["Documento"]

    # En el portal y en la Delegación se ve la fecha de la actualización junto con la de la primera entrega.
    client.login(username=persona.username, password=CONTRASENA_PORTAL)
    html = client.get(reverse("portal:expediente", args=[exp.folio])).content.decode()
    assert "actualizado el 08/07/2026" in html and "versión 3" in html
    assert all(v["acuse"].folio in html for v in versiones)
    client.force_login(deleg)
    with reloj.en("2026-07-08 10:00"):
        html = client.get(reverse("ejecucion:reportes")).content.decode()
    assert "actualizado el 08/07/2026" in html and comp.acuse.folio in html

    # Devuelto y corregido: otro envío, con su propio acuse y su propia primera versión.
    with reloj.en("2026-07-09 09:00"):
        reportes.revisar(deleg, comp, "devuelto", "Precisar el paraje.")
    with reloj.en("2026-07-10 09:00"):
        nuevo = obligaciones.capturar_o_actualizar_reporte(persona, exp, "2026-06", resumen="Paraje El Mirador.")
    assert nuevo.pk != comp.pk and nuevo.acuse_id != comp.acuse_id
    assert [v["numero"] for v in nuevo.versiones] == [1] and len(comp.versiones) == 3
    assert nuevo.huella[:16] in _renglones(nuevo.acuse)["Documento"] and "Versión" not in _renglones(nuevo.acuse)


def test_hu_8_11_actualizar_un_reporte_ya_revisado_no_emite_acuse(contratadas, usuarios, cuenta_portal, monkeypatch):
    """Si la Delegación revisa mientras la persona edita, la actualización no reemplaza lo revisado."""
    exp = _peg_firmado(contratadas)
    with reloj.en(FIRMA):
        persona = cuenta_portal(exp)
    with reloj.en("2026-07-02 10:00"):
        comp = obligaciones.capturar_o_actualizar_reporte(persona, exp, "2026-06", resumen="Dos recorridos.")
        acuses = exp.acuses.count()
        original = obligaciones._generar_pdf_reporte_estandar

        def revisado_entretanto(*args, **kwargs):
            reportes.revisar(delegado_de(usuarios, exp), type(comp).objects.get(pk=comp.pk), "revisado", "")
            return original(*args, **kwargs)

        monkeypatch.setattr(obligaciones, "_generar_pdf_reporte_estandar", revisado_entretanto)
        with pytest.raises(ValidationError, match="ya lo revisó"):
            obligaciones.capturar_o_actualizar_reporte(persona, exp, "2026-06", resumen="Otro resumen.")
    huella = comp.huella
    comp.refresh_from_db()
    assert comp.huella == huella and exp.acuses.count() == acuses


def test_hu_8_11_el_informe_unico_actualizado_tambien_tiene_acuse(contratadas, cuenta_portal):
    """En CC el Informe Final usa el mismo registro: sin periodo, con el plazo de sus reglas."""
    with reloj.en(FIRMA):
        _, (exp,) = contratadas("CC", cuantas=1)
        persona = cuenta_portal(exp)
    with reloj.en("2026-07-02 10:00"):
        comp = obligaciones.capturar_o_actualizar_reporte(persona, exp, "", resumen="Trabajos concluidos.")
    primero = comp.acuse
    with reloj.en("2026-07-03 10:00"):
        obligaciones.capturar_o_actualizar_reporte(persona, exp, "", resumen="Trabajos concluidos y comprobados.")
    comp.refresh_from_db()
    r = _renglones(comp.acuse)
    assert comp.acuse_id != primero.pk and comp.huella[:16] in r["Documento"] and "Periodo que reporta" not in r
    assert comp.vence == obligaciones.calendario_obligaciones(exp)[0]["fecha_limite"]
    assert r["Plazo"].startswith(comp.plazo_texto) and comp.plazo_texto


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
