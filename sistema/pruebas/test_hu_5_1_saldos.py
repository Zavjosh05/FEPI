"""U36 · La entrega de planta, la solicitud, el pago y el cobro se comprueban por separado."""
from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from contrato import planta
from ejecucion import verificacion
from nucleo import pasos, reloj
from pagos import cheques, pagos

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de
from .fixtures_m4 import pagada  # noqa: F401
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_3_4 import emitir, vencer
from .test_hu_4_2 import _archivo, _por_verificar

pytestmark = pytest.mark.django_db


def _pagos(client, exp, usuario):
    exp.refresh_from_db()
    client.force_login(usuario)
    r = client.get(reverse("recepcion:expediente", args=[exp.folio]), {"pestana": "pagos"})
    assert r.status_code == 200 and exp.folio in r.content.decode()
    return r


@pytest.mark.parametrize("programa", ["PS", "RHF"])
def test_hu_3_4_la_salida_parcial_y_reposicion_no_son_pago(client, contratadas, usuarios, catalogo_planta, programa):
    vivero, esp = catalogo_planta
    _, (exp,) = contratadas(programa)
    especie = esp["Oyamel"]
    cantidad = 4400 if programa == "PS" else 1800
    vale = emitir(usuarios, exp, vivero, [(especie, cantidad)])
    planta.registrar_salida(usuarios["vivero"], vale, especie, 400)
    r = _pagos(client, exp, usuarios["dir_drff"])
    saldo = r.context["saldo_planta"]
    assert saldo["entregadas"] == 400 and saldo["pendientes"] == cantidad - 400
    assert r.context["saldo_pago"]["pagado"] == 0
    html = r.content.decode()
    assert vale.folio in html and 'data-prueba="saldo-planta"' in html
    assert "400 piezas entregadas" in html and "Registrar el pago" not in html
    if programa == "RHF":
        vencer(vale)
        nuevo = emitir(usuarios, exp, vivero, [(especie, cantidad - 400)])
        planta.registrar_salida(usuarios["vivero"], nuevo, especie, 100)
        r = _pagos(client, exp, usuarios["dir_drff"])
        saldo = r.context["saldo_planta"]
        assert saldo["folio"] == nuevo.folio and saldo["entregadas"] == 500
        assert saldo["pendientes"] == cantidad - 500 and r.context["saldo_pago"]["pagado"] == 0


def test_hu_5_1_falta_instruccion_sin_boton_de_envio_ni_pago(client, con_soportes, usuarios):
    exp = con_soportes("PSA", instruccion=False)
    dirc = usuarios["dir_drff"]
    html = _pagos(client, exp, dirc).content.decode()
    assert 'data-prueba="form-envio-m1"' not in html and "Dejarla por enviar" in html
    espera = next(p for p in pasos.pasos_expediente(dirc, exp) if "instrucción" in p["bloqueo"].lower())
    assert not espera["url"] and "Comité" in espera["actor"]
    assert "Solicitar la ministración 1" not in html
    r = client.post(reverse("pagos:solicitud_enviar", args=[exp.folio, 1]), follow=True)
    assert "instruye el pago de la ministración 1" in r.content.decode()
    borrador = exp.solicitudes_pago.get()
    assert borrador.estado == "borrador" and borrador.enviada_en is None


def test_hu_5_2_solo_el_pago_confirmado_reduce_el_saldo(client, solicitada, usuarios):
    exp = solicitada("CC", ha=6)
    sol = exp.solicitudes_pago.get()
    fin = usuarios["finanzas"]
    r = _pagos(client, exp, fin)
    total = sum(m["importe"] for m in r.context["ministraciones"])
    assert r.context["saldo_pago"]["pendiente"] == total and total > sol.importe
    assert 'data-prueba="saldo-planta"' not in r.content.decode()
    pagos.revisar_solicitud(fin, sol, "aceptada")
    sol.refresh_from_db()
    assert _pagos(client, exp, fin).context["saldo_pago"]["pagado"] == 0
    pagos.registrar_pago(fin, sol, "REF-PRUEBA", timezone.localdate())
    r = _pagos(client, exp, usuarios["dir_drff"])
    assert r.context["saldo_pago"]["pagado"] == sol.importe
    assert r.context["saldo_pago"]["pendiente"] == total - sol.importe
    assert sol.folio in r.content.decode() and 'data-prueba="form-envio-m2"' not in r.content.decode()


def test_hu_4_2_saldo_pendiente_usa_la_segunda_ministracion_ajustada(client, pagada, usuarios):
    exp = _por_verificar(pagada, usuarios, "CC", "2026-11-12 10:00", date(2026, 11, 11))
    with reloj.en("2026-11-20 13:00"):
        verificacion.registrar_verificacion(delegado_de(usuarios, exp), exp, "informe_final_firmado",
                                            _archivo("informe.pdf"), fecha_visita=date(2026, 11, 18),
                                            superficie_verificada="5.4")
        r = _pagos(client, exp, usuarios["dir_drff"])
    assert r.context["monto"].total == 12000
    assert r.context["saldo_pago"]["pagado"] == 8400
    assert r.context["saldo_pago"]["pendiente"] == 2400
    assert 'data-prueba="form-envio-m2"' in r.content.decode()


def test_hu_5_3_folio_y_saldo_de_la_aceptacion_al_cobro(client, solicitada, usuarios):
    exp = solicitada("PSA")
    sol = exp.solicitudes_pago.get()
    fin, comite, fid = (usuarios[u] for u in ("finanzas", "comite", "fiduciaria"))
    deleg = delegado_de(usuarios, exp)

    def comprobar(estado, actor, control, entregado=False):
        r = _pagos(client, exp, actor)
        html = r.content.decode()
        assert sol.folio in html and estado in html and control in html
        assert r.context["ministraciones"][0]["avance"]["estado"] == estado
        saldo = r.context["saldo_pago"]
        assert saldo["pagado"] == (sol.importe if entregado else Decimal("0"))
        assert saldo["pendiente"] + saldo["pagado"] == r.context["monto"].total

    comprobar("Enviada a Administración y Finanzas", fin, "form-revision-m1")
    pagos.revisar_solicitud(fin, sol, "aceptada")
    sol.refresh_from_db()
    comprobar("Aceptada por Administración y Finanzas", comite, "form-remision-m1")
    pagos.remitir_a_fiduciaria(comite, sol)
    sol.refresh_from_db()
    comprobar("Remitida a la Fiduciaria", fid, "form-emision-m1")
    c = cheques.emitir_cheque(fid, sol, "CHQ-U36")
    comprobar("Cheque emitido", fid, "Enviar el cheque a la Delegación")
    cheques.enviar_a_delegacion(fid, c)
    comprobar("Cheque en la Delegación", deleg, "form-entrega-m1")
    c = cheques.registrar_entrega(deleg, c, "Persona de prueba")
    comprobar("Cheque entregado, por cobrar", deleg, "form-cobro-m1", True)
    cheques.registrar_cobro(deleg, c)
    comprobar("Cheque cobrado", deleg, "Cobrado el", True)
