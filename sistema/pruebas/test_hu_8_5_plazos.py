"""HU-8.5 y HU-8.11 · Un aviso de fecha no altera estados ni convierte dos plazos en dos expedientes."""
from datetime import date

import pytest
from django.urls import reverse

from ejecucion import obligaciones
from nucleo import avisos, plazos, reloj
from nucleo.models import Estado

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_4_3 import FIRMA, delegado_de

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("limite, unidad, clave, texto", [
    (None, "dias_habiles", "sin_fecha", "Sin fecha"),
    ("2026-12-29", "dias_habiles", "vencido", "Venció hace 1 día hábil"),
    ("2026-12-30", "dias_habiles", "hoy", "Vence hoy"),
    ("2027-01-04", "dias_habiles", "por_vencer", "Vence en 2 días hábiles"),
    ("2027-01-04", "dias_naturales", "por_vencer", "Vence en 5 días naturales"),
    ("2027-01-07", "dias_habiles", "por_vencer", "Vence en 5 días hábiles"),
    ("2027-01-08", "dias_habiles", "en_tiempo", "En tiempo"),
])
def test_hu_8_5_plazo_local(limite, unidad, clave, texto):
    with reloj.en("2026-12-30 23:55"):
        info = plazos.indicador_fecha(date.fromisoformat(limite) if limite else None,
                                     unidad=unidad, inhabiles={date(2027, 1, 1)})
    assert info.clave == clave and texto in info.texto


def test_hu_8_5_un_viernes_vencido_no_se_presenta_como_hoy():
    info = plazos.indicador_fecha(date(2026, 11, 13), hoy=date(2026, 11, 15), inhabiles=set())
    assert info.clave == "vencido" and "Venció" in info.texto and "0 días" not in info.texto


def test_hu_8_5_cada_filtro_muestra_su_propio_plazo(client, usuarios, contratadas):
    # Un expediente de CC con conclusión vencida e informe próximo. Un folio y dos obligaciones.
    _, (exp,) = contratadas("CC")
    client.force_login(usuarios["dir_drff"])
    with reloj.en("2026-12-01 11:00"):
        r = client.get("/bandeja/", {"alcance": "todos"})
        panel = r.context["por_vencer"]
        assert panel["vencidos"] == panel["proximos"] == 1
        assert r.context["total"] == 1
        assert len(panel["filas"]) == 2
        for filtro, debe, no_debe in [
            ("vencido", "13/11/2026", "07/12/2026"),
            ("por_vencer", "07/12/2026", "13/11/2026"),
        ]:
            r = client.get("/bandeja/", {"alcance": "todos", "plazo": filtro},
                           HTTP_HX_REQUEST="true", HTTP_HX_TARGET="tabla-bandeja")
            tabla = r.content.decode().split("</tbody>")[0]
            assert exp.folio in tabla and debe in tabla and no_debe not in tabla
        detalle = client.get(reverse("recepcion:expediente", args=[exp.folio])).content.decode()
        assert 'data-plazo-estado="vencido"' in detalle and 'data-plazo-estado="por_vencer"' in detalle
    with reloj.en("2026-12-08 10:00"):
        r = client.get("/bandeja/", {"alcance": "todos", "plazo": "por_vencer"})
        assert r.context["total"] == 0 and r.context["por_vencer"]["proximos"] == 0
        assert r.context["por_vencer"]["vencidos"] == 2
        # Al cerrar ya no hay una fecha accionable, aunque sus hitos históricos se conserven.
        exp.estado = Estado.objects.filter(final=True).first()
        exp.save(update_fields=["estado"])
        assert not avisos.plazos_visibles(usuarios["dir_drff"], expediente=exp)


def test_hu_8_11_el_reporte_pendiente_coincide_con_el_portal_y_sale_al_entregar(
        client, contratadas, cuenta_portal, usuarios, settings):
    settings.PILOTO_SIN_FECHAS = False
    with reloj.en(FIRMA):
        _, (exp,) = contratadas("PEG", cuantas=1)
        persona = cuenta_portal(exp)
    deleg = delegado_de(usuarios, exp)
    client.force_login(persona)
    for dia, estado in [(7, "hoy"), (8, "vencido")]:
        with reloj.en(f"2026-07-{dia:02} 10:00"):
            portal = client.get(reverse("portal:expediente", args=[exp.folio])).content.decode()
            assert f'data-plazo-estado="{estado}"' in portal and "07/07/2026" in portal
            filas = avisos.por_vencer(deleg)
            assert len(filas) == 1 and filas[0]["indicador"].clave == estado
            assert filas[0]["vencimiento"].vencimiento == date(2026, 7, 7)
    with reloj.en("2026-07-08 11:00"):
        obligaciones.capturar_o_actualizar_reporte(persona, exp, "2026-06", actividades=["recorridos_vigilancia"],
                                                    resumen="Dos recorridos.", lugares="El Mirador")
        assert not avisos.por_vencer(deleg)
        assert 'data-pendiente="reporte_mensual:2026-06"' not in client.get(
            reverse("portal:expediente", args=[exp.folio])).content.decode()
