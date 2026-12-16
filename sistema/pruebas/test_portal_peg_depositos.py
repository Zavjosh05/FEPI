"""W-71, Computadora 01 · Portal del Guardabosque: depósitos por ministración (HU-4.1 y HU-5.2, ROP PEG 10.1 fr. XV).

* C1.1: los depósitos se ven una sola vez, una fila por ministración con sus meses, importe, fecha y estado de recepción;
  en PEG se distinguen el Guardabosque que recibe y el núcleo agrario que la designó.
* C1.2: la persona confirma desde su cuenta que recibió el depósito; sin archivo se genera la constancia. El acuse y el
  documento se descargan desde su expediente.
* C1.3: un acuse observado dice el motivo y el siguiente paso en «Lo que le toca»; la corrección conserva el anterior y la
  acción desaparece al quedar verificada.
* C1.4: la consulta sin cuenta, otra cuenta y el personal no confirman; un envío repetido no duplica el acuse; las fechas
  imposibles se rechazan; después del cuarto pago la cuenta sigue con la contraseña del primer acceso.

Usa los servicios de pagos (``resumen_mensual_peg``, ``confirmar_recepcion_pago`` y ``verificar_recepcion_pago``) sin
cambiarlos, y el ciclo de reportes de ``test_peg_pagos_cierre``."""
import re
from datetime import timedelta

import pytest
from django.contrib.auth import authenticate
from django.urls import reverse

from nucleo import expediente_digital as ed
from nucleo import reloj
from pagos import pagos

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m4 import CONTRASENA_PORTAL
from .fixtures_m5 import *  # noqa: F401,F403
from .test_peg_pagos_cierre import (FIRMA, MINISTRACIONES, _ciclo, _despues_del_plazo, _mensajes, _momento, _pagar,
                                    guardabosque)  # noqa: F401  (fixture)

pytestmark = pytest.mark.django_db


# ----------------------------------------------------------------------------- ayudantes
def _pagar_ministracion(usuarios, exp, n):
    """Ciclo de los meses de la ministración ``n`` y su depósito; devuelve el día del depósito."""
    for clave in MINISTRACIONES[n]:
        _ciclo(usuarios, exp, clave)
    dia = _despues_del_plazo(exp, MINISTRACIONES[n][-1]) + timedelta(days=1)
    _pagar(usuarios, exp, n, dia)
    return dia


def _entrar(client, exp):
    client.logout()
    r = client.post(reverse("portal:entrar"), {"curp": exp.portal["curp"], "contrasena": CONTRASENA_PORTAL})
    assert r.status_code == 302


def _portal(client, exp):
    return client.get(reverse("portal:expediente", args=[exp.folio])).content.decode()


def _bloque(html, prueba):
    m = re.search(rf'data-prueba="{prueba}".*?(?=<div class="tarjeta|<details class="tarjeta|$)', html, re.S)
    return m.group(0) if m else ""


def _deposito(html, n):
    m = re.search(rf'id="deposito-m{n}".*?(?=id="deposito-m|$)', _bloque(html, "depositos-portal"), re.S)
    return m.group(0) if m else ""


def _pago(exp, n):
    return exp.solicitudes_pago.get(ministracion=n).pago


def _confirmar(client, exp, n, **datos):
    pago = _pago(exp, n)
    campos = {f"dep{pago.pk}-{k}": v for k, v in datos.items()}
    return client.post(reverse("ejecucion_portal:confirmar_deposito", args=[exp.folio, pago.pk]), campos, follow=True)


def _acuses_deposito(exp):
    return exp.comprobaciones.filter(tipo="acuse_deposito").count()


# ----------------------------------------------------------------------------- C1.1
def test_c1_1_un_deposito_por_ministracion_con_meses_importe_y_partes(guardabosque, usuarios, client):
    exp = guardabosque
    dia = _pagar_ministracion(usuarios, exp, 1)
    _entrar(client, exp)
    with reloj.en(_momento(dia, 12)):
        html = _portal(client, exp)
    tarjeta = _bloque(html, "depositos-portal")
    assert [int(n) for n in re.findall(r'data-deposito="(\d)"', tarjeta)] == [1, 2, 3, 4]       # una sola vez cada una
    m1 = _deposito(html, 1)
    assert 'data-estado-deposito="enviado"' in m1 and "DEP-PEG-0001" in m1 and f"{dia:%d/%m/%Y}" in m1
    assert "$6,387.50" in m1
    assert 'data-estado-deposito="pendiente_envio"' in _deposito(html, 2)
    meses = [re.search(r'data-prueba="meses-deposito">([^<]*)<', _deposito(html, n)).group(1) for n in range(1, 5)]
    assert [len(m.split(", ")) for m in meses] == [len(MINISTRACIONES[n]) for n in range(1, 5)]
    partes = _bloque(html, "depositos-portal").split('data-prueba="partes-deposito"')[1].split("</span>")[0]
    assert exp.beneficiaria.nombre in partes and exp.solicitante.nombre in partes
    assert exp.beneficiaria.nombre != exp.solicitante.nombre
    assert exp.solicitante.nombre in html.split('data-prueba="nucleo-agrario-portal"')[1].split("</span>")[0]
    toca = _bloque(html, "lo-que-le-toca")
    assert 'data-pendiente="deposito:1"' in toca and 'href="#deposito-m1" data-prueba="confirmar-deposito"' in toca
    assert 'data-pendiente="deposito:2"' not in toca


# ----------------------------------------------------------------------------- C1.2
def test_c1_2_confirmar_genera_la_constancia_y_se_descarga_desde_su_expediente(guardabosque, usuarios, client):
    exp = guardabosque
    dia = _pagar_ministracion(usuarios, exp, 1)
    _entrar(client, exp)
    with reloj.en(_momento(dia, 12)):
        r = _confirmar(client, exp, 1, fecha_recepcion=dia.isoformat(), observaciones="Recibido en la sucursal.")
        html = r.content.decode()
    pago = _pago(exp, 1)
    comp = pago.acuse_recepcion
    assert pago.recepcion_estado == "recibido_por_verificar" and comp.expediente_id == exp.pk
    assert comp.archivo and comp.acuse and f"acuse {comp.acuse.folio}" in _mensajes(r)
    m1 = _deposito(html, 1)
    assert 'data-estado-deposito="recibido_por_verificar"' in m1 and 'data-prueba="form-confirmar-deposito-m1"' not in m1
    assert reverse("portal:acuse", args=[exp.folio, comp.acuse.folio]) in m1
    assert reverse("ejecucion_portal:archivo", args=[exp.folio, comp.pk]) in m1
    assert 'data-pendiente="deposito:1"' not in _bloque(html, "lo-que-le-toca")
    # El acuse se ve una sola vez: en su ministración y no repetido en «Mis envíos».
    assert 'data-comprobacion="acuse_deposito"' not in _bloque(html, "lista-envios")
    pdf = client.get(reverse("portal:acuse", args=[exp.folio, comp.acuse.folio]))
    doc = client.get(reverse("ejecucion_portal:archivo", args=[exp.folio, comp.pk]))
    assert pdf.status_code == 200 and doc.status_code == 200
    rutas = [e.get("url_ver", "") for g in ed.arbol_expediente(exp, para_portal=True) for e in g["elementos"]]
    assert reverse("ejecucion_portal:archivo", args=[exp.folio, comp.pk]) in rutas   # también en su expediente digital


# ----------------------------------------------------------------------------- C1.3
def test_c1_3_el_acuse_observado_dice_el_motivo_se_corrige_y_conserva_el_anterior(guardabosque, usuarios, client, pdf):
    exp = guardabosque
    dia = _pagar_ministracion(usuarios, exp, 1)
    deleg = delegado_de(usuarios, exp)
    _entrar(client, exp)
    with reloj.en(_momento(dia, 12)):
        _confirmar(client, exp, 1, fecha_recepcion=dia.isoformat())
        primero = _pago(exp, 1).acuse_recepcion
        pagos.verificar_recepcion_pago(deleg, _pago(exp, 1), resultado="devuelto", observaciones="Falta la firma.")
        html = _portal(client, exp)
    m1 = _deposito(html, 1)
    assert 'data-estado-deposito="observado"' in m1 and "Motivo: Falta la firma." in m1
    assert "Enviar acuse corregido" in m1
    toca = _bloque(html, "lo-que-le-toca")
    assert 'data-pendiente="deposito:1"' in toca and 'data-estado-pendiente="devuelto"' in toca
    assert "Falta la firma." in toca and 'data-prueba="siguiente-paso"' in toca and "Corregir el acuse" in toca

    with reloj.en(_momento(dia, 13)):
        r = _confirmar(client, exp, 1, fecha_recepcion=dia.isoformat(), archivo=pdf("acuse_firmado.pdf"))
    pago = _pago(exp, 1)
    assert pago.recepcion_estado == "recibido_por_verificar" and pago.acuse_recepcion_id != primero.pk
    m1 = _deposito(r.content.decode(), 1)
    assert 'data-prueba="acuses-anteriores"' in m1 and primero.acuse.folio in m1 and "Falta la firma." in m1
    assert _acuses_deposito(exp) == 2

    with reloj.en(_momento(dia, 14)):
        pagos.verificar_recepcion_pago(deleg, pago, resultado="revisado")
        html = _portal(client, exp)
    m1 = _deposito(html, 1)
    assert 'data-estado-deposito="verificado"' in m1 and "form-confirmar-deposito" not in m1
    assert 'data-pendiente="deposito:1"' not in _bloque(html, "lo-que-le-toca")


# ----------------------------------------------------------------------------- C1.4
def test_c1_4_sin_cuenta_otra_cuenta_y_personal_no_confirman(guardabosque, usuarios, client, contratadas, cuenta_portal):
    exp = guardabosque
    dia = _pagar_ministracion(usuarios, exp, 1)
    pago = _pago(exp, 1)
    url = reverse("ejecucion_portal:confirmar_deposito", args=[exp.folio, pago.pk])
    datos = {f"dep{pago.pk}-fecha_recepcion": dia.isoformat()}
    # Consulta de solo lectura con folio + código: ve el depósito, pero no hay formulario ni puede enviarlo.
    client.logout()
    sesion = client.session
    sesion["portal_consulta"] = exp.folio
    sesion.save()
    with reloj.en(_momento(dia, 12)):
        html = _portal(client, exp)
        assert 'data-prueba="deposito-sin-cuenta"' in _deposito(html, 1)
        assert "form-confirmar-deposito" not in html and 'data-prueba="confirmar-deposito"' not in html
        assert client.post(url, datos).status_code == 403
    # Otra persona beneficiaria con su propia cuenta.
    with reloj.en("2026-06-16 10:00"):
        _, (otro,) = contratadas("CC")
        ajena = cuenta_portal(otro)
    client.logout()
    client.login(username=ajena.username, password=CONTRASENA_PORTAL)
    with reloj.en(_momento(dia, 12)):
        assert client.post(url, datos).status_code == 404
    # El personal confirma en la pestaña «Pagos», no por esta ruta.
    client.logout()
    client.force_login(delegado_de(usuarios, exp))
    with reloj.en(_momento(dia, 12)):
        assert client.post(url, datos).status_code in (302, 403)
    pago.refresh_from_db()
    assert pago.recepcion_confirmada_en is None and _acuses_deposito(exp) == 0


def test_c1_4_envio_repetido_y_fechas_imposibles(guardabosque, usuarios, client):
    exp = guardabosque
    dia = _pagar_ministracion(usuarios, exp, 1)
    _entrar(client, exp)
    with reloj.en(_momento(dia + timedelta(days=2), 12)):
        r = _confirmar(client, exp, 1, fecha_recepcion=(dia + timedelta(days=3)).isoformat())
        assert "no puede ser futura" in _mensajes(r)
        r = _confirmar(client, exp, 1, fecha_recepcion=(dia - timedelta(days=1)).isoformat())
        assert "no puede ser anterior" in _mensajes(r)
        r = _confirmar(client, exp, 1, fecha_recepcion="31/02/2026")
        assert "Fecha de recepción" in _mensajes(r)
        assert _acuses_deposito(exp) == 0
        _confirmar(client, exp, 1, fecha_recepcion=dia.isoformat())
        r = _confirmar(client, exp, 1, fecha_recepcion=dia.isoformat())
    assert "ya está confirmada" in _mensajes(r)
    assert _acuses_deposito(exp) == 1 and exp.eventos.filter(tipo="recepcion_pago_confirmada").count() == 1


def test_c1_4_despues_del_cuarto_pago_la_cuenta_sigue_y_no_quedan_acciones(guardabosque, usuarios, client):
    exp = guardabosque
    cuenta = exp.accesos_portal.get().cuenta
    activada = cuenta.activada_en
    deleg = delegado_de(usuarios, exp)
    for n in range(1, 5):
        dia = _pagar_ministracion(usuarios, exp, n)
        with reloj.en(_momento(dia, 12)):          # la sesión se abre en la fecha simulada del depósito
            _entrar(client, exp)
            r = _confirmar(client, exp, n, fecha_recepcion=dia.isoformat())
            assert f"ministración {n} confirmada" in _mensajes(r)
            pagos.verificar_recepcion_pago(deleg, _pago(exp, n), resultado="revisado")
    with reloj.en(_momento(dia, 15)):
        assert authenticate(username=exp.portal["curp"], password=CONTRASENA_PORTAL) is not None
        _entrar(client, exp)
        html = _portal(client, exp)
    cuenta.refresh_from_db()
    assert cuenta.activada_en == activada
    assert re.findall(r'data-estado-deposito="(\w+)"', html) == ["verificado"] * 4
    assert "form-confirmar-deposito" not in html and 'data-pendiente="deposito:' not in html
    assert sum(1 for c in exp.comprobaciones.filter(tipo="acuse_deposito") if c.acuse) == 4


@pytest.mark.parametrize("adjuntar", [True, False])
def test_hu_5_2_demo_recibe_acuse_firmado_o_genera_constancia_sin_espera(
        guardabosque, usuarios, client, settings, pdf, adjuntar):
    exp = guardabosque
    dia = _pagar_ministracion(usuarios, exp, 1)
    settings.VIGENCIA_PRUEBAS = True
    with reloj.en(_momento(dia, 12)):
        _entrar(client, exp)
        datos = {"archivo": pdf("acuse.pdf")} if adjuntar else {}
        fecha = dia + timedelta(days=30 if adjuntar else -30)
        _confirmar(client, exp, 1, fecha_recepcion=fecha.isoformat(), **datos)
        acuse = exp.comprobaciones.get(tipo="acuse_deposito")
        assert acuse.archivo and acuse.acuse_id
        assert _pago(exp, 1).recepcion_estado == "recibido_por_verificar"
