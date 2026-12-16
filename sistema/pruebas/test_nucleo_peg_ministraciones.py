"""HU-5.2 y HU-4.3. Avance de un folio manual o del escenario, sin cambiar el calendario."""
import zipfile
from decimal import Decimal
from io import BytesIO, StringIO

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.urls import reverse

from ejecucion import comprobaciones, obligaciones, reportes
from nucleo import escenario, expediente_digital, peg_ministraciones as srv, reloj
from pagos import pagos as srv_pagos
from pagos.models import Pago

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


def test_hu_4_3_folio_manual_conserva_reportes_y_firma(
        client, contratadas, cuenta_portal, pdf):
    """Al firmar en diciembre con modo demostración (PILOTO_SIN_FECHAS + VIGENCIA_PRUEBAS), los 12 meses quedan
    disponibles para subir reportes desde el portal o Delegación, evaluar y validar sin marcar «No entregó» a terceros."""
    with reloj.en("2026-12-15 10:00", tic=2):
        _, (exp1, exp2) = contratadas("PEG", cuantas=2)
        persona1 = cuenta_portal(exp1)

        # 12 periodos completos (enero..diciembre) y 4 grupos de ministración (3 por pago) aun firmando el 15-dic.
        assert len(comprobaciones.periodos(exp1)) == 12
        assert [len(g["periodos"]) for g in reportes.grupos_ministracion(exp1)] == [3, 3, 3, 3]
        cal = obligaciones.calendario_obligaciones(exp1)
        assert len(cal) == 12
        assert all(f["puede_capturar"] for f in cal)

        # Ningún mes arranca como «No entregó» automático por haber pasado la fecha límite.
        assert all(reportes.situacion(exp1, p)["estado"] == reportes.SIN_REPORTE for p in comprobaciones.periodos(exp1))

        # El Guardabosque puede subir reporte de enero (anterior a la firma real) y de junio desde el portal.
        client.force_login(persona1)
        resp = client.post(
            reverse("ejecucion_portal:enviar", args=[exp1.folio]),
            {"tipo": "reporte_mensual", "periodo": "2026-01", "archivo": pdf("enero.pdf")},
        )
        assert resp.status_code == 302
        rep_ene = exp1.comprobaciones.get(periodo="2026-01", tipo="reporte_mensual")
        assert rep_ene.acuse is not None

        rep_jun = obligaciones.capturar_o_actualizar_reporte(
            persona1, exp1, "2026-06", resumen="Recorrido de vigilancia en junio sin bloqueo por fecha."
        )
        assert rep_jun.periodo == "2026-06" and rep_jun.acuse is not None

        firma = exp1.contrato.firmado_en
        archivo = exp1.contrato.archivo_firmado.name
        assert not escenario.expedientes("PEG").filter(pk=exp1.pk).exists()
        r = srv.mover_registro(exp1.folio, "2", "reportes")
        assert r.expediente.contrato.firmado_en == firma
        assert r.expediente.contrato.archivo_firmado.name == archivo
        assert list(exp1.comprobaciones.filter(periodo="2026-01", tipo="reporte_mensual")) == [rep_ene]
        assert list(exp1.comprobaciones.filter(periodo="2026-06", tipo="reporte_mensual")) == [rep_jun]
        assert not exp2.evaluaciones_periodo.exists()
        assert not exp2.solicitudes_pago.exists()


def test_hu_5_2_sin_demostracion_no_mueve_ni_cambia_la_firma(contratadas, settings, monkeypatch):
    settings.PILOTO_SIN_FECHAS = False
    settings.VIGENCIA_PRUEBAS = False
    with reloj.en("2026-12-15 10:00", tic=2):
        _, (exp,) = contratadas("PEG", cuantas=1)
        anterior = exp.contrato.firmado_en
        assert [p["clave"] for p in comprobaciones.periodos(exp)] == ["2026-12"]
        for demo, vigencia in (("1", False), ("0", True)):
            monkeypatch.setenv("CARGAR_DEMO", demo)
            settings.VIGENCIA_PRUEBAS = vigencia
            with pytest.raises(ValidationError, match="demostración"):
                srv.mover_registro(exp.folio, "4")
        exp.refresh_from_db()
        assert exp.contrato.firmado_en == anterior
        assert not exp.comprobaciones.exists()
        assert not exp.solicitudes_pago.exists()


def test_hu_5_2_peg_mover_un_solo_registro_por_ministraciones_y_modos(catalogos):
    """El script mueve únicamente el folio elegido paso a paso: reportes → solicitud → enviado → verificado → M2..M4 → cierre."""

    with reloj.en("2026-12-15 10:00", tic=2):
        assert len(escenario.cargar_inicio(["PEG"])) == 10
        assert escenario.avanzar("firmada", ["PEG"]).problemas == []
        folios = list(escenario.expedientes("PEG").order_by("id").values_list("folio", flat=True))
        objetivo, testigo = folios[0], folios[1]

        # 1) Ministración 1 solo reportes y validación CASPEG (sin solicitud de pago todavía).
        r1_rep = srv.mover_registro(folio=objetivo, hasta="1", modo="reportes")
        exp = escenario._recargar(r1_rep.expediente)
        assert exp.comprobaciones.filter(tipo="reporte_mensual", periodo="2026-01").exists()
        assert not exp.solicitudes_pago.exists()
        assert r1_rep.total_pagado == Decimal("0")
        assert exp.comprobaciones.filter(tipo="reporte_mensual").count() == 3
        assert not srv.mover_registro(objetivo, "1", "reportes").pasos

        # 2) Ministración 1 hasta solicitud aceptada por Finanzas (sin depósito aún).
        r1_sol = srv.mover_registro(folio=objetivo, hasta="1", modo="solicitud")
        exp = escenario._recargar(r1_sol.expediente)
        sol1 = exp.solicitudes_pago.get(ministracion=1)
        assert sol1.estado == "aceptada"
        assert not Pago.objects.filter(solicitud=sol1).exists()

        # 3) Ministración 1 hasta depósito enviado (pendiente confirmar recepción en el portal).
        r1_env = srv.mover_registro(folio=objetivo, hasta="1", modo="enviado")
        pago1 = Pago.objects.get(solicitud__expediente__folio=objetivo, solicitud__ministracion=1)
        assert pago1.recepcion_estado == "enviado"
        assert r1_env.filas[0]["puede_confirmar_recepcion"] is True
        assert r1_env.total_pagado == Decimal("6387.50")

        # 4) Ministración 2 en modo verificado: confirma M1 y completa M2 (6 reportes + 2 pagos verificados).
        r2 = srv.mover_registro(folio=objetivo, hasta="2", modo="verificado")
        exp = escenario._recargar(r2.expediente)
        pagos_m2 = list(Pago.objects.filter(solicitud__expediente=exp).order_by("solicitud__ministracion"))
        assert [p.solicitud.ministracion for p in pagos_m2] == [1, 2]
        assert all(p.recepcion_verificada_en for p in pagos_m2)
        assert exp.comprobaciones.filter(tipo="reporte_mensual").count() == 6
        assert r2.total_pagado == Decimal("12775.00")

        # 5) Ministración 3 hasta reportes (deja M3 con julio, agosto y septiembre validados, lista para solicitar pago).
        r3 = srv.mover_registro(folio=objetivo, hasta="3", modo="reportes")
        exp = escenario._recargar(r3.expediente)
        assert exp.comprobaciones.filter(tipo="reporte_mensual").count() == 9
        assert not exp.solicitudes_pago.filter(ministracion=3).exists()

        # 6) Cierre: completa M3, M4 (12 reportes + 4 depósitos = $25,550), evidencia al núcleo y cierra.
        rc = srv.mover_registro(folio=objetivo, hasta="cierre")
        exp = escenario._recargar(rc.expediente)
        assert exp.estado.clave == "ejercicio_cerrado"
        assert exp.comprobaciones.filter(tipo="reporte_mensual").count() == 12
        assert exp.comprobaciones.filter(tipo="evidencia_informe_nucleo").exists()
        assert exp.comprobaciones.filter(tipo="acuse_deposito").count() == 4
        assert all(f["validado_caspeg"] and f["pago"].recepcion_verificada_en for f in rc.filas)
        assert rc.total_pagado == Decimal("25550.00")
        assert len(srv_pagos.resumen_mensual_peg(exp)) == 12

        # Idempotencia: repetir cierre no duplica reportes ni pagos.
        rc2 = srv.mover_registro(folio=objetivo, hasta="cierre")
        assert rc2.pasos == []
        assert exp.comprobaciones.filter(tipo="reporte_mensual").count() == 12

        # Aislamiento: el otro folio de PEG no fue modificado en absoluto.
        exp_testigo = srv.resolver_expediente(testigo)
        assert exp_testigo.estado.clave == "contratada"
        assert not exp_testigo.comprobaciones.exists()
        assert not exp_testigo.solicitudes_pago.exists()


@pytest.mark.pdf_real
def test_hu_5_2_comando_firma_y_entrega_documentos_en_zip(catalogos, monkeypatch):
    """El comando CLI lista los expedientes de PEG, mueve un folio y muestra la tabla de reportes y pagos."""

    with reloj.en("2026-12-15 10:00", tic=2):
        escenario.cargar_inicio(["PEG"])
        escenario.avanzar("contrato", ["PEG"])
        folio = escenario.expedientes("PEG").order_by("id").first().folio

        out_listar = StringIO()
        call_command("peg_ministraciones", "listar", stdout=out_listar)
        assert folio in out_listar.getvalue()

        # Aunque estaba en contrato_en_delegacion, el comando firma solo ese folio y lo lleva a ministración 2.
        from contrato import contratos
        generador = contratos.generar_contrato_firmado_pdf
        firmados = []

        def guardar_firma(contrato, **kwargs):
            archivo = generador(contrato, **kwargs)
            firmados.append(archivo.read())
            archivo.seek(0)
            return archivo

        monkeypatch.setattr(contratos, "generar_contrato_firmado_pdf", guardar_firma)
        out_mover = StringIO()
        call_command("peg_ministraciones", "mover", "--folio", folio, "--hasta", "2", "--modo", "enviado", stdout=out_mover)
        txt = out_mover.getvalue()
        assert folio in txt
        assert "Ministración 2: depósito enviado por Finanzas" in txt
        assert "$12,775.00 de $25,550.00" in txt
        assert "Validado CASPEG" in txt

        out_estado = StringIO()
        call_command("peg_ministraciones", "estado", "--folio", folio, stdout=out_estado)
        assert "Enero 2026" in out_estado.getvalue()
        assert "Diciembre 2026" in out_estado.getvalue()
        assert reverse("nucleo:expediente_digital", args=[folio]) in out_estado.getvalue()
        assert reverse("nucleo:expediente_digital_zip", args=[folio]) in out_estado.getvalue()

        exp = srv.resolver_expediente(folio)
        assert len(firmados) == 1 and firmados[0].startswith(b"%PDF")
        assert exp.contrato.archivo_firmado.read() == firmados[0]
        assert exp.comprobaciones.filter(tipo="reporte_mensual").count() == 6
        assert exp.comprobaciones.filter(tipo="acuse_deposito").count() == 1
        with zipfile.ZipFile(BytesIO(expediente_digital.exportar_expediente_zip(exp))) as z:
            assert z.read("00_INDICE_EXPEDIENTE.pdf").startswith(b"%PDF")
            # PEG omite la visita de campo, de modo que el número de carpeta difiere de otros programas.
            contrato_zip, = [n for n in z.namelist() if "Formalizacion_y_Contrato/" in n and "_firmado-" in n]
            assert z.read(contrato_zip) == firmados[0]
            contenido = {z.read(n) for n in z.namelist()}
            for comp in exp.comprobaciones.all():
                assert comp.archivo.read() in contenido


def test_hu_5_2_rechaza_folio_ajeno_o_vacio(catalogos):
    escenario.cargar(["CC"])
    folio_cc = escenario.expedientes("CC").first().folio
    with pytest.raises(ValidationError, match="en PEG"):
        srv.mover_registro(folio_cc, "1")
    with pytest.raises(ValidationError, match="Indica el folio"):
        srv.mover_registro(" ", "1")


def test_hu_5_2_peg_mueve_un_grupo_de_folios_y_deja_fuera_a_los_demas(catalogos):
    """Varios folios de PEG van al mismo destino uno por uno; los que no se nombran no cambian."""
    with reloj.en("2026-12-15 10:00", tic=2):
        escenario.cargar_inicio(["PEG"])
        assert escenario.avanzar("firmada", ["PEG"]).problemas == []
        f1, f2, f3, *_ = escenario.expedientes("PEG").order_by("id").values_list("folio", flat=True)

        resultados = srv.mover_grupo([f1, f2], "1", "reportes")
        assert [f for f, _, _ in resultados] == [f1, f2]
        for f in (f1, f2):
            exp = srv.resolver_expediente(f)
            assert exp.comprobaciones.filter(tipo="reporte_mensual").count() == 3
            assert not exp.solicitudes_pago.exists()
        assert not srv.resolver_expediente(f3).comprobaciones.exists()

        out = StringIO()
        call_command("peg_ministraciones", "mover", "--hasta", "1", "--modo", "solicitud", "--folio", f1, f2, stdout=out)
        assert "=== 2 de 2 folio(s) de PEG hacia la ministración 1 (solicitud) ===" in out.getvalue()
        assert all(srv.resolver_expediente(f).solicitudes_pago.get(ministracion=1).estado == "aceptada" for f in (f1, f2))
        assert not srv.resolver_expediente(f3).solicitudes_pago.exists()

        resultados = srv.mover_grupo(["todos"], "1", "reportes")
        detenidos = {e.folio for e in escenario.expedientes("PEG") if e.estado.clave in ("lista_espera", "no_factible")}   # G-44
        assert len(resultados) == 10 and len(detenidos) == 3
        assert all(res is not None for f, res, _ in resultados if f not in detenidos)


def test_hu_4_3_evaluacion_atemporal_sin_piloto(contratadas, client, usuarios, settings):
    settings.PILOTO_SIN_FECHAS = False
    with reloj.en("2026-06-15 10:00", tic=2) as demo:
        _, (exp,) = contratadas("PEG", cuantas=1)
        client.force_login(usuarios["dir_dpf"])
        url = reverse("ejecucion:reportes")
        consulta = {"ejercicio": exp.ejercicio_id, "periodo": "2026-12"}
        vista = client.get(url, consulta)
        assert vista.context["periodo"]["clave"] == "2026-12"
        assert len(vista.context["periodos"]) == 12
        assert not vista.context["puede_enviar"]
        demo.ir_a("2028-01-01 00:01")
        client.force_login(usuarios["dir_dpf"])  # La sesión de 2026 ya caducó.
        vista = client.get(url, consulta)
        assert vista.context["por_enviar"] == 0
        assert not vista.context["puede_enviar"]


def test_hu_1_1_peg_carga_despues_de_vencer_documentos_y_representacion(catalogos, peg, pdf, settings):
    from datetime import date
    from recepcion.formularios_dinamicos import validar_archivo_requisito

    with reloj.en("2029-12-31 23:55", tic=2):
        assert len(escenario.cargar_inicio(["PEG"])) == 10
        requisito = peg.requisitos.get(clave="PEG-REQ-08")
        validar_archivo_requisito(peg, requisito, pdf("constancia.pdf"), fecha_documento=date(2026, 1, 2))
        settings.VIGENCIA_PRUEBAS = False
        with pytest.raises(ValidationError, match="90 días"):
            validar_archivo_requisito(peg, requisito, pdf("constancia.pdf"), fecha_documento=date(2026, 1, 2))
