"""U22 · HU-4.1 y HU-8.11 · El portal dice lo que le toca a la persona beneficiaria (RU-12, PX-08, PX-10).

* «Lo que le toca» va primero: una entrada por obligación abierta, con su fecha y «Llenar aquí» o «Adjuntar archivo».
* Un envío devuelto lleva a corregir exactamente ese documento y periodo; los aceptados dejan de pedirse.
* «Plazos» solo muestra los abiertos: los de la firma desaparecen con el contrato firmado y el plazo general del reporte
  mensual lo sustituye el calendario.
* «Periodo que reporta» solo se ofrece con meses iniciados y no aceptados; el historial de acuses va plegado.
* U22.b: un solo formulario por obligación. El reporte mensual se llena o se adjunta en el formulario de su calendario;
  el general queda para los demás documentos."""
import re

import pytest
from django.urls import reverse

from ejecucion import obligaciones, reportes
from ejecucion.vistas.portal import _periodos_para_envio
from nucleo import reloj

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_4_3 import CONTRASENA_PORTAL, FIRMA, delegado_de

pytestmark = pytest.mark.django_db


def _peg_con_cuenta(contratadas, cuenta_portal):
    with reloj.en(FIRMA):
        _, (exp,) = contratadas("PEG", cuantas=1)
        persona = cuenta_portal(exp)
    return exp, persona


def _portal(client, exp, consulta=""):
    return client.get(reverse("portal:expediente", args=[exp.folio]) + consulta).content.decode()


def _bloque(html, prueba):
    m = re.search(rf'data-prueba="{prueba}".*?(?=<div class="tarjeta|<details class="tarjeta|$)', html, re.S)
    return m.group(0) if m else ""


def test_u22_lo_que_le_toca_va_primero_con_fecha_y_las_dos_formas_de_entregar(client, contratadas, cuenta_portal):
    exp, persona = _peg_con_cuenta(contratadas, cuenta_portal)
    client.login(username=persona.username, password=CONTRASENA_PORTAL)
    with reloj.en("2026-07-02 10:00"):
        html = _portal(client, exp)
    assert html.index('data-prueba="lo-que-le-toca"') < html.index("Situación actual")
    toca = _bloque(html, "lo-que-le-toca")
    assert 'data-pendiente="reporte_mensual:2026-06"' in toca and 'data-estado-pendiente="por_entregar"' in toca
    assert "a más tardar el" in toca and "07/07/2026" in toca
    assert 'href="?periodo=2026-06#form-reporte-periodico"' in toca
    assert 'href="?periodo=2026-06#id_rep_archivo"' in toca      # U22.b: adjuntar también en el formulario del reporte
    assert "#form-envio-portal" not in toca


def test_u22_solo_plazos_abiertos_y_historial_plegado(client, contratadas, cuenta_portal):
    exp, persona = _peg_con_cuenta(contratadas, cuenta_portal)
    assert exp.contrato.firmado
    client.login(username=persona.username, password=CONTRASENA_PORTAL)
    with reloj.en("2026-07-02 10:00"):
        html = _portal(client, exp)
    plazos = _bloque(html, "plazos-portal")
    for cerrado in ("firma_liberacion", "firma_programada", "notificacion_faltantes", "reporte_mensual"):
        assert f'data-plazo="{cerrado}"' not in plazos, cerrado
    assert "liberar el recurso por falta de firma" not in plazos
    assert '<details class="tarjeta" data-prueba="historial-portal">' in html
    assert 'data-prueba="acuses-portal"' in _bloque(html, "historial-portal")


def test_u22_devuelto_lleva_a_corregir_ese_periodo_y_aceptado_deja_de_pedirse(client, contratadas, usuarios, cuenta_portal):
    exp, persona = _peg_con_cuenta(contratadas, cuenta_portal)
    deleg = delegado_de(usuarios, exp)
    with reloj.en("2026-07-02 10:00"):
        comp = obligaciones.capturar_o_actualizar_reporte(persona, exp, "2026-06", actividades=["recorridos_vigilancia"],
                                                          resumen="Dos recorridos.", lugares="El Mirador")
    with reloj.en("2026-07-03 09:00"):
        reportes.revisar(deleg, comp, "devuelto", "Precisar el paraje del segundo recorrido.")
    client.login(username=persona.username, password=CONTRASENA_PORTAL)
    with reloj.en("2026-07-03 10:00"):
        html = _portal(client, exp)
        con_periodo = _portal(client, exp, "?periodo=2026-06")
    toca = _bloque(html, "lo-que-le-toca")
    assert 'data-estado-pendiente="devuelto"' in toca and "Corregir el reporte de" in toca
    assert "Precisar el paraje del segundo recorrido." in toca
    assert "plazo original:" in toca and "a más tardar" not in toca.split("Corregir el reporte de")[1].split("data-pendiente")[0]
    assert 'data-situacion="devuelto"' in html and 'data-prueba="corregir-envio"' in html
    assert 'href="?periodo=2026-06#form-reporte-periodico" data-prueba="corregir-envio"' in html
    assert '<option value="2026-06" selected>' in con_periodo

    with reloj.en("2026-07-04 10:00"):
        nuevo = obligaciones.capturar_o_actualizar_reporte(persona, exp, "2026-06", actividades=["recorridos_vigilancia"],
                                                           resumen="Paraje El Mirador, sector sur.", lugares="El Mirador")
        reportes.revisar(deleg, nuevo, "revisado", "")
        html = _portal(client, exp)
        periodos = [p["clave"] for p in _periodos_para_envio(exp)]
    assert 'data-pendiente="reporte_mensual:2026-06"' not in _bloque(html, "lo-que-le-toca")
    assert "2026-06" not in periodos and "2026-07" in periodos
    lista = _bloque(html, "lista-envios")
    assert lista.count('data-comprobacion="reporte_mensual"') == 1 and 'data-situacion="aceptado"' in lista
    assert 'data-prueba="versiones-anteriores"' in html


def test_u22_b_el_reporte_mensual_se_entrega_solo_en_su_formulario(client, contratadas, cuenta_portal):
    exp, persona = _peg_con_cuenta(contratadas, cuenta_portal)
    client.login(username=persona.username, password=CONTRASENA_PORTAL)
    with reloj.en("2026-07-02 10:00"):
        html = _portal(client, exp, "?tipo=acuse_deposito")
    general = html[html.index('id="form-envio-portal"'):html.index("</form>", html.index('id="form-envio-portal"'))]
    assert 'value="reporte_mensual"' not in general and 'data-segun-tipo="periodo"' not in general
    assert '"reporte_mensual"' not in html.split('id="tipos-envio-portal"')[1].split("</script>")[0]
    assert 'data-prueba="otros-documentos"' in html and 'data-prueba="llenar-o-adjuntar"' in html
    assert re.search(r'"acuse_deposito": \{"periodo": false, "fecha_hecho": "Fecha del dep', html)
    assert re.search(r'<option value="acuse_deposito" selected>', html)
    assert "js/portal_envio.js" in html


def test_u22_la_consulta_sin_cuenta_no_ofrece_botones_de_envio(client, contratadas, cuenta_portal):
    exp, persona = _peg_con_cuenta(contratadas, cuenta_portal)
    session = client.session
    session["portal_consulta"] = exp.folio
    session.save()
    with reloj.en("2026-07-02 10:00"):
        html = _portal(client, exp)
    toca = _bloque(html, "lo-que-le-toca")
    assert 'data-pendiente="reporte_mensual:2026-06"' in toca
    assert 'data-prueba="llenar-aqui"' not in toca and 'data-prueba="adjuntar"' not in toca


def test_u22_b_adjuntar_el_formato_firmado_basta_sin_escribir_el_resumen(client, contratadas, cuenta_portal, pdf):
    exp, persona = _peg_con_cuenta(contratadas, cuenta_portal)
    client.login(username=persona.username, password=CONTRASENA_PORTAL)
    with reloj.en("2026-07-02 10:00"):
        resp = client.post(reverse("ejecucion_portal:capturar_reporte", args=[exp.folio]),
                           {"periodo": "2026-06", "archivo": pdf("reporte_junio.pdf")}, follow=True)
    assert "Reporte registrado" in resp.content.decode()
    comp = exp.comprobaciones.get(tipo="reporte_mensual", periodo="2026-06")
    assert comp.archivo and comp.acuse
