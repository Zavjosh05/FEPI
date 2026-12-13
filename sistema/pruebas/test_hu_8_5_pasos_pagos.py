"""HU-8.5 · Pasos reales de pagos y ejecución, incluyendo periodos simultáneos (U29)."""
from datetime import date

import pytest
from django.urls import reverse

from ejecucion import reportes
from nucleo import pasos, reloj
from nucleo.models import TipoUnidad
from pagos import solicitudes

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de
from .test_hu_4_3 import FIRMA, JULIO, _reporte, dos  # noqa: F401

pytestmark = pytest.mark.django_db


def test_hu_8_5_peg_cuenta_y_reporte_tienen_controles_distintos(client, usuarios, contratadas, settings):
    settings.PILOTO_SIN_FECHAS = False
    with reloj.en(FIRMA):
        _, (exp,) = contratadas("PEG")
        deleg = delegado_de(usuarios, exp)
        client.force_login(deleg)
        lista = pasos.pasos_expediente(deleg, exp)
        cuenta = next(p for p in lista if "cuenta bancaria" in p["texto"])
        reporte = next(p for p in lista if "Recibir el reporte" in p["texto"])
        assert cuenta["permitido"] and reporte["permitido"]
        assert reporte["plazo"] == date(2026, 7, 7) and cuenta["plazo"] is None
        assert 'id="form-comprobante"' in client.get(cuenta["url"]).content.decode()
        assert 'id="form-entrega"' in client.get(reporte["url"]).content.decode()
        assert all("Emitir el oficio" not in p["texto"] for p in lista)
        assert pasos.pasos_expediente(usuarios["dir_drff"], exp) == []


def test_hu_8_5_peg_no_ofrece_enviar_si_otro_reporte_del_mes_sigue_pendiente(client, dos, usuarios, pdf, settings):
    settings.PILOTO_SIN_FECHAS = False
    a, b = dos
    dpf = usuarios["dir_dpf"]
    ra = _reporte(usuarios, a, "2026-06", pdf, "2026-07-02 09:00")
    rb = _reporte(usuarios, b, "2026-06", pdf, "2026-07-02 10:00")
    with reloj.en(JULIO):
        reportes.revisar(delegado_de(usuarios, a), ra, "revisado")
        reportes.evaluar_periodo(dpf, a, "2026-06", "cumple")
        client.force_login(dpf)
        for estado in ("revisar", "evaluar"):
            lista = pasos.pasos_expediente(dpf, a)
            assert not any(p["permitido"] and "Enviar la evaluación" in p["texto"] for p in lista)
            espera = next(p for p in lista if estado in p["bloqueo"] and "junio" in p["bloqueo"].lower())
            assert not espera["url"] and not espera["permitido"]
            assert espera["actor"] == (TipoUnidad.DELEGACION if estado == "revisar" else TipoUnidad.DIRECCION).label
            if estado == "revisar":
                reportes.revisar(delegado_de(usuarios, b), rb, "revisado")
            else:
                reportes.evaluar_periodo(dpf, b, "2026-06", "cumple")
        enviar = pasos.siguiente_paso(dpf, a)
        assert "Enviar la evaluación" in enviar["texto"] and "2026-06" in enviar["url"]
        assert "/enviar/" in client.get(enviar["url"]).content.decode()
        reportes.enviar_evaluacion(dpf, a.ejercicio, "2026-06")
        vista = client.get(reverse("recepcion:expediente", args=[a.folio]))
        assert "CASPEG" in vista.content.decode()
        lista = pasos.pasos_expediente(dpf, a)
        assert any("CASPEG" in p["bloqueo"] and not p["url"] for p in lista)
        assert any("julio" in p["bloqueo"].lower() for p in lista)


def test_hu_8_5_peg_piloto_solo_adelanta_reportes_evaluados(usuarios, contratadas, pdf, settings, client):
    settings.PILOTO_SIN_FECHAS = True
    with reloj.en(FIRMA):
        _, (exp,) = contratadas("PEG")
    deleg, dpf = delegado_de(usuarios, exp), usuarios["dir_dpf"]
    r = _reporte(usuarios, exp, "2026-06", pdf, "2026-06-19 09:00")
    with reloj.en("2026-06-20 10:00"):
        reportes.revisar(deleg, r, "revisado")
        reportes.evaluar_periodo(dpf, exp, "2026-06", "cumple")
        solicitudes.adjuntar_comprobante(deleg, exp, pdf("cuenta.pdf"), "Cuenta")
        p = pasos.siguiente_paso(dpf, exp)
        assert "Enviar la evaluación" in p["texto"] and "piloto" in p["ayuda"].lower()
        client.force_login(dpf)
        assert "/enviar/" in client.get(p["url"]).content.decode()
