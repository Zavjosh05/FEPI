"""Frente 3A · Portal del Guardabosques (PEG): tablero unificado de 12 reportes mensuales, 12 acuses de recibido y
12 pagos con verificación de envío y recepción (compatible antes y después de fusionar el backend de pagos de PEG)."""
import re

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from ejecucion import reportes
from nucleo import reloj
from pagos import pagos as pagos_servicio

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m4 import CONTRASENA_PORTAL
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_4_3 import FIRMA

pytestmark = pytest.mark.django_db


def _bloque(html, prueba):
    m = re.search(rf'data-prueba="{prueba}".*?(?=<div class="tarjeta|<details class="tarjeta|$)', html, re.S)
    return m.group(0) if m else ""


def _entrar(client, persona):
    client.force_login(persona)


def test_hu_4_1_portal_peg_muestra_tablero_12_meses_y_etiqueta_nucleo_agrario(client, contratadas, cuenta_portal):
    """El portal de un Guardabosques PEG muestra la etiqueta «Núcleo agrario», el tablero de 12 meses y conserva el
    expediente digital y el historial; un expediente CC conserva «Predio» y no muestra el tablero de PEG."""
    with reloj.en(FIRMA):
        _, (exp_peg,) = contratadas("PEG", cuantas=1)
        _, (exp_cc,) = contratadas("CC", cuantas=1)
        guardabosque = cuenta_portal(exp_peg)
        benef_cc = cuenta_portal(exp_cc)

    _entrar(client, guardabosque)
    with reloj.en("2026-07-02 10:00"):
        html_peg = client.get(reverse("portal:expediente", args=[exp_peg.folio])).content.decode()

    assert "Núcleo agrario:" in html_peg
    assert "Predio:" not in html_peg
    assert 'data-prueba="icono-expediente-digital-portal"' in html_peg
    assert 'data-prueba="historial-portal"' in html_peg
    assert 'data-prueba="peg-tablero-12-meses"' in html_peg
    assert "Mis 12 reportes mensuales, acuses y pagos" in html_peg

    resumen = _bloque(html_peg, "peg-resumen-12-meses")
    assert "Reportes entregados:" in resumen and "0/12" in resumen
    assert "Acuses de recibido:" in resumen
    assert "Pagos enviados:" in resumen
    assert "Recepciones confirmadas/verificadas:" in resumen
    for mes in range(1, 13):
        assert f'data-peg-mes="2026-{mes:02d}"' in html_peg

    _entrar(client, benef_cc)
    with reloj.en("2026-07-02 10:00"):
        html_cc = client.get(reverse("portal:expediente", args=[exp_cc.folio])).content.decode()
    assert "Predio:" in html_cc
    assert 'data-prueba="peg-tablero-12-meses"' not in html_cc


def test_hu_8_11_portal_peg_subida_12_reportes_y_acuses_visibles_en_piloto(
    client, contratadas, cuenta_portal, pdf, settings,
):
    """En modo piloto, el Guardabosques puede subir reportes para los 12 meses del ejercicio (aun si firmó a mitad de
    año) y ver directamente los 12 reportes y los 12 acuses de recibido en la tabla unificada."""
    settings.PILOTO_SIN_FECHAS = True
    with reloj.en(FIRMA):
        _, (exp,) = contratadas("PEG", cuantas=1)
        guardabosque = cuenta_portal(exp)

    _entrar(client, guardabosque)
    url_portal = reverse("portal:expediente", args=[exp.folio])
    url_capturar = reverse("ejecucion_portal:capturar_reporte", args=[exp.folio])

    with reloj.en("2026-07-02 10:00"):
        html_inicial = client.get(url_portal).content.decode()
        for mes in range(1, 13):
            assert f'value="2026-{mes:02d}"' in html_inicial

        for mes in range(1, 13):
            clave = f"2026-{mes:02d}"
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

    tablero = _bloque(html_final, "peg-tablero-12-meses")
    assert "Reportes entregados:</strong> 12/12" in tablero
    assert "Acuses de recibido:</strong> 12/12" in tablero

    comprobaciones_peg = list(exp.comprobaciones.filter(tipo="reporte_mensual").select_related("acuse"))
    assert len(comprobaciones_peg) == 12
    for comp in comprobaciones_peg:
        assert comp.acuse is not None
        assert comp.acuse.folio in tablero
        assert reverse("ejecucion_portal:archivo", args=[exp.folio, comp.pk]) in tablero
        assert reverse("portal:acuse", args=[exp.folio, comp.acuse.folio]) in tablero

    # Descarga directa del primer y último reporte y de sus acuses desde el portal.
    primero = exp.comprobaciones.get(tipo="reporte_mensual", periodo="2026-01")
    ultimo = exp.comprobaciones.get(tipo="reporte_mensual", periodo="2026-12")
    for comp in (primero, ultimo):
        assert client.get(reverse("ejecucion_portal:archivo", args=[exp.folio, comp.pk])).status_code == 200
        assert client.get(reverse("portal:acuse", args=[exp.folio, comp.acuse.folio])).status_code == 200


def test_hu_5_2_portal_peg_pago_enviado_alerta_y_confirmacion_de_recepcion(
    client, pagada, usuarios, cuenta_portal, pdf,
):
    """Al enviarse un pago de PEG, el portal muestra envío (fecha, monto, referencia y acuse), alerta accionable en
    «Lo que le toca», permite confirmar recepción con acuse de depósito y refleja la verificación de la Delegación."""
    with reloj.en(FIRMA):
        exp = pagada("PEG")
        guardabosque = cuenta_portal(exp)

    pago = exp.solicitudes_pago.get(ministracion=1).pago
    _entrar(client, guardabosque)
    url_portal = reverse("portal:expediente", args=[exp.folio])
    url_confirmar = reverse("ejecucion_portal:confirmar_pago", args=[exp.folio, pago.pk])

    html = client.get(url_portal).content.decode()
    toca = _bloque(html, "lo-que-le-toca")
    assert f'data-pendiente="confirmar_pago:{pago.pk}"' in toca
    assert "enviado: confirme recepción y suba su acuse de depósito" in toca
    assert 'href="#peg-tablero-12-meses"' in toca

    assert 'data-prueba="resumen-pagos-peg"' in html
    assert pago.referencia in html
    assert pago.acuse.folio in html
    assert "Pendiente de confirmar recepción" in html
    assert url_confirmar in html

    # Sin archivo o con archivo inválido no confirma.
    resp_sin_arch = client.post(url_confirmar, {"observaciones": "Recibido"}, follow=True)
    assert "Adjunte el acuse de recibo del depósito" in resp_sin_arch.content.decode()
    assert not exp.comprobaciones.filter(tipo="acuse_deposito").exists()

    txt_invalido = SimpleUploadedFile("nota.txt", b"no es pdf", content_type="text/plain")
    resp_invalido = client.post(url_confirmar, {"archivo": txt_invalido}, follow=True)
    assert "Recepción del pago confirmada" not in resp_invalido.content.decode()
    assert not exp.comprobaciones.filter(tipo="acuse_deposito").exists()

    # Confirmar recepción con PDF válido.
    resp_ok = client.post(
        url_confirmar,
        {"archivo": pdf("acuse_deposito_m1.pdf"), "observaciones": "Depósito recibido conforme."},
        follow=True,
    )
    html_confirmado = resp_ok.content.decode()
    assert resp_ok.status_code == 200
    assert "Recepción del pago confirmada" in html_confirmado
    assert f'data-pendiente="confirmar_pago:{pago.pk}"' not in _bloque(html_confirmado, "lo-que-le-toca")
    assert 'data-recepcion-estado="recibido_por_verificar"' in html_confirmado
    assert "Recepciones confirmadas/verificadas:</strong> 1/12" in html_confirmado

    acuse_dep = exp.comprobaciones.filter(tipo="acuse_deposito").order_by("-id").first()
    assert acuse_dep is not None and acuse_dep.acuse is not None
    assert acuse_dep.acuse.folio in _bloque(html_confirmado, "peg-tablero-12-meses")

    # Delegación verifica el acuse de depósito -> estado pasa a «verificado».
    deleg = delegado_de(usuarios, exp)
    fn_verificar = getattr(pagos_servicio, "verificar_recepcion_pago", None)
    if callable(fn_verificar):
        pago.refresh_from_db()
        fn_verificar(deleg, pago, resultado="revisado")
    else:
        reportes.revisar(deleg, acuse_dep, "revisado")

    html_verificado = client.get(url_portal).content.decode()
    assert 'data-recepcion-estado="verificado"' in html_verificado
    assert "(1 verificadas)" in html_verificado


def test_hu_4_1_portal_peg_rechaza_confirmar_pago_de_otro_expediente_y_sin_cuenta(
    client, pagada, cuenta_portal, pdf,
):
    """Un Guardabosques no puede confirmar un ``pago_id`` ajeno (404); la consulta sin cuenta no puede confirmar (403)."""
    with reloj.en(FIRMA):
        a, b = pagada("PEG", cuantas=2)
        guarda_a = cuenta_portal(a)

    pago_a = a.solicitudes_pago.get(ministracion=1).pago
    pago_b = b.solicitudes_pago.get(ministracion=1).pago

    _entrar(client, guarda_a)
    # pago_id ajeno sobre folio propio -> 404
    r_cruzado = client.post(
        reverse("ejecucion_portal:confirmar_pago", args=[a.folio, pago_b.pk]),
        {"archivo": pdf("acuse.pdf")},
    )
    assert r_cruzado.status_code == 404

    # folio ajeno con su propio pago -> 404
    r_ajeno = client.post(
        reverse("ejecucion_portal:confirmar_pago", args=[b.folio, pago_b.pk]),
        {"archivo": pdf("acuse.pdf")},
    )
    assert r_ajeno.status_code == 404
    assert not b.comprobaciones.filter(tipo="acuse_deposito").exists()

    # Consulta sin cuenta: ve el tablero pero sin botón/formulario y POST da 403.
    client.logout()
    session = client.session
    session["portal_consulta"] = a.folio
    session.save()
    html_consulta = client.get(reverse("portal:expediente", args=[a.folio])).content.decode()
    assert 'data-prueba="peg-tablero-12-meses"' in html_consulta
    assert 'data-prueba="form-confirmar-pago"' not in html_consulta
    assert 'data-prueba="ir-confirmar-pago"' not in html_consulta
    r_sin_cuenta = client.post(
        reverse("ejecucion_portal:confirmar_pago", args=[a.folio, pago_a.pk]),
        {"archivo": pdf("acuse.pdf")},
    )
    assert r_sin_cuenta.status_code == 403


def test_hu_5_2_portal_peg_usa_servicios_de_pagos_cuando_existen(
    client, pagada, cuenta_portal, pdf, monkeypatch,
):
    """Cuando Agente 2 expone ``pagos.pagos.resumen_mensual_peg`` y ``confirmar_recepcion_pago``, el portal los
    consume directamente conservando el mismo tablero y flujo de confirmación."""
    with reloj.en(FIRMA):
        exp = pagada("PEG")
        guardabosque = cuenta_portal(exp)

    pago = exp.solicitudes_pago.get(ministracion=1).pago
    llamadas_resumen = []

    def fake_resumen(expediente):
        llamadas_resumen.append(expediente.pk)
        filas = []
        for n in range(1, 13):
            clave = f"2026-{n:02d}"
            es_uno = n == 1
            es_dos = n == 2
            filas.append({
                "numero": n,
                "periodo": clave,
                "etiqueta": f"Mes {n} 2026",
                "reporte": None,
                "acuse_reporte": None,
                "revision_reporte": "",
                "evaluacion": None,
                "validado_caspeg": es_uno,
                "solicitud_pago": pago.solicitud if (es_uno or es_dos) else None,
                "pago": pago if (es_uno or es_dos) else None,
                "enviado": es_uno or es_dos,
                "recepcion_estado": "verificado" if es_uno else ("enviado" if es_dos else "pendiente_envio"),
                "acuse_recepcion": None,
                "puede_subir_reporte": n >= 3,
                "puede_confirmar_recepcion": es_dos,
            })
        return filas

    llamadas_confirmar = []

    def fake_confirmar(usuario, pago_arg, archivo=None, fecha_recepcion=None, observaciones="", medio="portal"):
        llamadas_confirmar.append({
            "usuario_id": usuario.pk,
            "pago_id": pago_arg.pk,
            "tiene_archivo": archivo is not None,
            "observaciones": observaciones,
            "medio": medio,
        })
        return pago_arg

    monkeypatch.setattr(pagos_servicio, "resumen_mensual_peg", fake_resumen, raising=False)
    monkeypatch.setattr(pagos_servicio, "confirmar_recepcion_pago", fake_confirmar, raising=False)

    _entrar(client, guardabosque)
    html = client.get(reverse("portal:expediente", args=[exp.folio])).content.decode()
    assert llamadas_resumen == [exp.pk]
    assert "Mes 1 2026" in html and "Mes 12 2026" in html
    assert "Pagos enviados:</strong> 2/12" in html
    assert "Recepciones confirmadas/verificadas:</strong> 1/12 (1 verificadas)" in html
    assert "Validado CASPEG" in html
    assert 'data-recepcion-estado="verificado"' in html
    assert 'data-recepcion-estado="enviado"' in html

    resp = client.post(
        reverse("ejecucion_portal:confirmar_pago", args=[exp.folio, pago.pk]),
        {"archivo": pdf("acuse_mock.pdf"), "observaciones": "Confirmado vía servicio"},
        follow=True,
    )
    assert resp.status_code == 200
    assert len(llamadas_confirmar) == 1
    assert llamadas_confirmar[0] == {
        "usuario_id": guardabosque.pk,
        "pago_id": pago.pk,
        "tiene_archivo": True,
        "observaciones": "Confirmado vía servicio",
        "medio": "portal",
    }
    assert "Recepción del pago confirmada" in resp.content.decode()
