"""HU-4.1, HU-4.3 y HU-8.11 · El periodo se valida antes de crear un reporte o su acuse."""
import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from ejecucion import comprobaciones, obligaciones, reportes
from nucleo import reloj

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("piloto", [False, True])
def test_hu_4_1_meses_del_contrato_portal_ventanilla_y_direccion(
        client, contratadas, cuenta_portal, usuarios, pdf, settings, piloto):
    settings.PILOTO_SIN_FECHAS = piloto
    with reloj.en("2026-06-16 10:00"):
        _, (exp,) = contratadas("PEG", cuantas=1)
        persona = cuenta_portal(exp)
        deleg = delegado_de(usuarios, exp)
        direccion = usuarios["dir_dpf"]
        inicio = exp.acuses.count()
        for actor, ruta in ((persona, "ejecucion_portal:enviar"), (deleg, "ejecucion:registrar")):
            client.force_login(actor)
            url = reverse(ruta, args=[exp.folio])
            for mes in (["2026-05"] if piloto else ["2026-05", "2026-07"]):
                resp = client.post(url, {"tipo": "reporte_mensual", "periodo": mes, "archivo": pdf("mes.pdf")})
                assert resp.status_code == 302
                assert not exp.comprobaciones.exists() and exp.acuses.count() == inicio
                with pytest.raises(ValidationError, match="periodo"):
                    comprobaciones.registrar_envio(actor, exp, "reporte_mensual", pdf("mes.pdf"), periodo=mes)
                with pytest.raises(ValidationError, match="periodo"):
                    obligaciones.capturar_o_actualizar_reporte(actor, exp, mes, resumen="Resumen de actividades")
        assert exp.acuses.count() == inicio and not exp.hitos.filter(clave="reporte_mensual").exists()
        with pytest.raises(ValidationError, match="mes de la firma"):
            reportes.evaluar_periodo(direccion, exp, "2026-05", "cumple")
        assert comprobaciones.periodos(exp) == reportes.periodos(exp)
        assert [p["clave"] for p in comprobaciones.periodos_disponibles(exp)] == (
            [f"2026-{m:02}" for m in range(6, 13)] if piloto else ["2026-06"]
        )
        client.force_login(persona)
        url = reverse("ejecucion_portal:enviar", args=[exp.folio])
        client.post(url, {"tipo": "reporte_mensual", "periodo": "2026-06", "archivo": pdf("junio.pdf")})
        primero = exp.comprobaciones.get(periodo="2026-06")
        assert primero.acuse_id
        with pytest.raises(ValidationError, match="Ya se entregó"):
            comprobaciones.registrar_envio(deleg, exp, "reporte_mensual", pdf("otro.pdf"), periodo="2026-06")
        reportes.revisar(deleg, primero, "devuelto", "Falta una página")
        client.force_login(deleg)
        client.post(reverse("ejecucion:registrar", args=[exp.folio]), {
            "tipo": "reporte_mensual", "periodo": "2026-06", "archivo": pdf("completo.pdf"),
        })
        nuevo = reportes.reporte_vigente(exp, "2026-06")
        assert nuevo.pk != primero.pk and nuevo.acuse_id != primero.acuse_id
        assert exp.comprobaciones.count() == 2
        if piloto:
            julio = obligaciones.capturar_o_actualizar_reporte(persona, exp, "2026-07", resumen="Prueba del piloto")
            assert julio.periodo == "2026-07"
