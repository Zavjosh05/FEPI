"""HU-3.3, HU-4.1, HU-4.2 y HU-5.2. Avance de un solo folio de PS por sus etapas propias sin tocar los demás."""
from io import StringIO

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command

from ejecucion import verificacion
from nucleo import escenario, ps_por_folio as srv, reloj

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def demostracion(monkeypatch, settings):
    monkeypatch.setenv("CARGAR_DEMO", "1")
    settings.SESION_INMEDIATA_DEMO = True
    settings.PILOTO_SIN_FECHAS = True
    settings.VIGENCIA_PRUEBAS = True


def _folios():
    return list(escenario.expedientes("PS").order_by("id").values_list("folio", flat=True))


def test_hu_5_2_ps_mueve_un_solo_folio_por_vale_planta_pagos_y_cierre(catalogos):
    """El folio elegido pasa por vale, planta, M1, aviso, verificación, M2 y cierre; el testigo no se mueve."""
    with reloj.en("2026-12-15 10:00", tic=2) as reloj_demo:
        assert len(escenario.cargar_inicio(["PS"])) == 10
        assert escenario.avanzar("publicada", ["PS"]).problemas == []
        objetivo, testigo = _folios()[:2]
        estado_testigo = srv.resolver_expediente(testigo).estado.clave

        r = srv.mover_registro(objetivo, "firmada")
        assert r.expediente.estado.clave == "contratada"
        assert r.expediente.contrato.firmado

        r = srv.mover_registro(objetivo, "vale")
        exp = r.expediente
        vale = exp.vales.get()
        assert not vale.surtido and vale.vigente()
        assert exp.estado.clave in ("contratada", "vale_entregado")
        assert "vigente" in r.resumen["vale"]
        assert not srv.mover_registro(objetivo, "vale").pasos

        # La demostración se retoma otro año, después de vencer el vale de este folio.
        reloj_demo.ir_a("2028-02-29 23:50")
        assert vale.vigente()
        r = srv.mover_registro(objetivo, "planta")
        assert r.expediente.estado.clave == "planta_entregada"
        assert r.expediente.vales.get().surtido

        r = srv.mover_registro(objetivo, "m1")
        exp = r.expediente
        assert exp.solicitudes_pago.filter(ministracion=1, estado="pagada").exists()
        assert [m["pagada"] for m in r.resumen["ministraciones"]][0] is True
        assert not exp.comprobaciones.filter(tipo__in=escenario.ENTREGAS).exists()

        r = srv.mover_registro(objetivo, "aviso")
        exp = r.expediente
        assert exp.comprobaciones.filter(tipo__in=escenario.ENTREGAS).exists()
        assert verificacion.vigente(exp) is None

        r = srv.mover_registro(objetivo, "verificada")
        assert verificacion.vigente(r.expediente) is not None
        assert r.resumen["verificacion"] != "Sin verificar"

        r = srv.mover_registro(objetivo, "m2")
        exp = r.expediente
        assert verificacion.ministraciones_pendientes(exp) == []
        assert exp.estado.clave != "ejercicio_cerrado"
        assert r.resumen["total_pagado"] == r.resumen["total_aprobado"] > 0

        r = srv.mover_registro(objetivo, "cierre")
        assert r.expediente.estado.clave == "ejercicio_cerrado"
        assert srv.mover_registro(objetivo, "cierre").pasos == []

        exp_testigo = srv.resolver_expediente(testigo)
        assert exp_testigo.estado.clave == estado_testigo
        assert not exp_testigo.vales.exists()
        assert not exp_testigo.solicitudes_pago.exists()
        assert not exp_testigo.comprobaciones.exists()


def test_hu_3_3_ps_de_un_jalon_y_el_comite_sigue_siendo_de_todo_el_listado(catalogos):
    """Un folio llega al dictamen por su cuenta (el del faltante, también); después del dictamen pide el Comité."""
    with reloj.en("2026-12-15 10:00", tic=2):
        escenario.cargar_inicio(["PS"])
        folios = _folios()
        faltante = next(f for f in folios if escenario.caso_de(srv.resolver_expediente(f)).faltante)

        r = srv.mover_registro(faltante, "dictaminada")
        assert r.expediente.estado.clave == "dictaminada"
        assert all(srv.resolver_expediente(f).estado.clave == "recibida" for f in folios if f != faltante)

        with pytest.raises(ValidationError, match="05_comite"):
            srv.mover_registro(faltante, "planta")

        escenario.avanzar("comite", ["PS"])
        with pytest.raises(ValidationError, match="06_publicar"):
            srv.mover_registro(faltante, "firmada")

        escenario.avanzar("publicada", ["PS"])
        r = srv.mover_registro(faltante, "planta")
        assert r.expediente.estado.clave == "planta_entregada"


def test_hu_5_2_ps_sin_demostracion_o_con_folio_ajeno_no_mueve(catalogos, settings):
    escenario.cargar(["CC"])
    folio_cc = escenario.expedientes("CC").first().folio
    with pytest.raises(ValidationError, match="en PS"):
        srv.mover_registro(folio_cc, "vale")
    with pytest.raises(ValidationError, match="Indica el folio"):
        srv.mover_registro(" ", "vale")
    with pytest.raises(ValidationError, match="no válida"):
        srv.mover_registro(folio_cc, "m4")
    settings.VIGENCIA_PRUEBAS = False
    settings.PILOTO_SIN_FECHAS = False
    with pytest.raises(ValidationError, match="demostración"):
        srv.mover_registro(folio_cc, "vale")


def test_hu_5_2_ps_comando_lista_mueve_y_muestra_el_estado(catalogos):
    with reloj.en("2026-12-15 10:00", tic=2):
        escenario.cargar_inicio(["PS"])
        escenario.avanzar("publicada", ["PS"])
        folio = _folios()[0]

        out = StringIO()
        call_command("ps_por_folio", "listar", stdout=out)
        assert folio in out.getvalue() and "Sin vale" in out.getvalue()

        out = StringIO()
        call_command("ps_por_folio", "mover", "--folio", folio, "--hasta", "vale", stdout=out)
        txt = out.getvalue()
        assert f"=== Movimiento aplicado a {folio} ===" in txt
        assert "vigente" in txt
        assert "Ministración 1:" in txt and "pendiente" in txt

        out = StringIO()
        call_command("ps_por_folio", "estado", "--folio", folio, stdout=out)
        assert "Verificación: Sin verificar" in out.getvalue()


def test_hu_5_2_ps_mueve_un_grupo_de_folios_o_todos_y_deja_fuera_a_los_demas(catalogos):
    """Varios folios van a la misma etapa uno por uno; «todos» mueve los de PS y el que no puede avanzar se reporta."""
    with reloj.en("2026-12-15 10:00", tic=2):
        escenario.cargar_inicio(["PS"])
        escenario.avanzar("publicada", ["PS"])
        f1, f2, f3, *resto = _folios()

        resultados = srv.mover_grupo([f"{f1}, {f2}", f1.lower()], "vale")
        assert [f for f, _, _ in resultados] == [f1, f2]
        assert all(res is not None and not motivo for _, res, motivo in resultados)
        assert all(not srv.resolver_expediente(f).vales.get().surtido for f in (f1, f2))
        assert not srv.resolver_expediente(f3).vales.exists()

        escenario.cargar(["CC"])
        folio_cc = escenario.expedientes("CC").first().folio
        resultados = srv.mover_grupo([f3, folio_cc], "firmada")
        assert resultados[0][1].expediente.estado.clave == "contratada"
        assert resultados[1][1] is None and "en PS" in resultados[1][2]

        resultados = srv.mover_grupo(["todos"], "planta")
        assert {f for f, _, _ in resultados} == set(_folios())
        # G-44: los casos en lista de espera o no factibles no avanzan y se reportan con su motivo
        detenidos = {e.folio for e in escenario.expedientes("PS") if e.estado.clave in ("lista_espera", "no_factible")}
        assert len(detenidos) == 3
        assert all(res.expediente.estado.clave == "planta_entregada" for f, res, _ in resultados if f not in detenidos)
        assert all(res is None and motivo for f, res, motivo in resultados if f in detenidos)

        with pytest.raises(ValidationError, match="o «todos»"):
            srv.mover_grupo([" ", ","], "vale")


def test_hu_5_2_ps_comando_con_varios_folios(catalogos):
    with reloj.en("2026-12-15 10:00", tic=2):
        escenario.cargar_inicio(["PS"])
        escenario.avanzar("publicada", ["PS"])
        f1, f2, f3, *_ = _folios()
        out = StringIO()
        call_command("ps_por_folio", "mover", "--hasta", "firmada", "--folio", f1, f2, stdout=out)
        txt = out.getvalue()
        assert "=== 2 de 2 folio(s) de PS hacia «contrato firmado» ===" in txt
        assert f1 in txt and f2 in txt and f3 not in txt

        out = StringIO()
        call_command("ps_por_folio", "estado", "--folio", f1, f2, stdout=out)
        assert out.getvalue().count("Folio:") == 2
