"""Frente 3A · Portal del Guardabosques (PEG): «Núcleo agrario» en lugar de «Predio» y los reportes de todos los periodos
desde la firma con su acuse de recibido. Los depósitos, su confirmación y su acuse los cubre C1 en
``test_portal_peg_depositos.py`` (D-167, W-71): el tablero propio de 12 pagos de esta entrega se retiró al integrarla."""
import re

import pytest
from django.urls import reverse

from ejecucion import reportes
from nucleo import reloj

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_4_3 import FIRMA

pytestmark = pytest.mark.django_db


def _bloque(html, prueba):
    m = re.search(rf'data-prueba="{prueba}".*?(?=<div class="tarjeta|<details class="tarjeta|$)', html, re.S)
    return m.group(0) if m else ""


def _entrar(client, persona):
    client.force_login(persona)


def test_hu_4_1_portal_peg_etiqueta_nucleo_agrario_y_cc_conserva_predio(client, contratadas, cuenta_portal):
    """El portal de un Guardabosques PEG dice «Núcleo agrario» y conserva el expediente digital y el historial; un
    expediente CC conserva «Predio»."""
    with reloj.en(FIRMA):
        _, (exp_peg,) = contratadas("PEG", cuantas=1)
        _, (exp_cc,) = contratadas("CC", cuantas=1)
        guardabosque = cuenta_portal(exp_peg)
        benef_cc = cuenta_portal(exp_cc)

    _entrar(client, guardabosque)
    with reloj.en("2026-07-02 10:00"):
        html_peg = client.get(reverse("portal:expediente", args=[exp_peg.folio])).content.decode()
    assert "Núcleo agrario:" in html_peg and "Predio:" not in html_peg
    assert 'data-prueba="icono-expediente-digital-portal"' in html_peg
    assert 'data-prueba="historial-portal"' in html_peg
    assert 'data-prueba="periodos-peg"' in html_peg

    _entrar(client, benef_cc)
    with reloj.en("2026-07-02 10:00"):
        html_cc = client.get(reverse("portal:expediente", args=[exp_cc.folio])).content.decode()
    assert "Predio:" in html_cc and "Núcleo agrario:" not in html_cc
    assert 'data-prueba="periodos-peg"' not in html_cc


def test_hu_8_11_portal_peg_sube_los_reportes_desde_la_firma_y_ve_sus_acuses_en_piloto(
    client, contratadas, cuenta_portal, pdf, settings,
):
    """En modo piloto, el Guardabosques sube los reportes de todos sus periodos desde la firma, aunque no hayan empezado,
    y descarga cada reporte y su acuse de recibido desde el portal; los meses anteriores a la firma no se ofrecen."""
    settings.PILOTO_SIN_FECHAS = True
    with reloj.en(FIRMA):
        _, (exp,) = contratadas("PEG", cuantas=1)
        guardabosque = cuenta_portal(exp)

    _entrar(client, guardabosque)
    url_portal = reverse("portal:expediente", args=[exp.folio])
    url_capturar = reverse("ejecucion_portal:capturar_reporte", args=[exp.folio])
    claves = [p["clave"] for p in reportes.periodos(exp)]
    assert claves[0] == "2026-06" and claves[-1] == "2026-12"

    with reloj.en("2026-07-02 10:00"):
        html_inicial = client.get(url_portal).content.decode()
        for clave in claves:
            assert f'value="{clave}"' in html_inicial
        assert 'value="2026-01"' not in html_inicial  # antes de la firma

        for mes, clave in enumerate(claves, start=1):
            payload = {"periodo": clave}
            if mes % 2 == 1:
                payload["archivo"] = pdf(f"reporte_{clave}.pdf")
            else:
                payload["resumen"] = f"Recorridos de vigilancia realizados durante {clave}."
                payload["lugares"] = "Paraje El Mirador"
            resp = client.post(url_capturar, payload, follow=True)
            assert resp.status_code == 200
            assert "Reporte registrado" in resp.content.decode(), clave

        html_final = client.get(url_portal).content.decode()

    comprobaciones_peg = list(exp.comprobaciones.filter(tipo="reporte_mensual").select_related("acuse"))
    assert len(comprobaciones_peg) == len(claves)
    for comp in comprobaciones_peg:
        assert comp.acuse is not None and comp.acuse.folio in html_final
        assert reverse("portal:acuse", args=[exp.folio, comp.acuse.folio]) in html_final
        assert client.get(reverse("ejecucion_portal:archivo", args=[exp.folio, comp.pk])).status_code == 200
        assert client.get(reverse("portal:acuse", args=[exp.folio, comp.acuse.folio])).status_code == 200
