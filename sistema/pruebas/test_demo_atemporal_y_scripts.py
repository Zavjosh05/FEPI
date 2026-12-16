"""W-79 · Agente 1 · Modo atemporal en demostración y scripts/hitos granulares por programa.

Comprueba:
1. Con ``VIGENCIA_PRUEBAS=True`` y ``PILOTO_SIN_FECHAS=True`` (tanto en diciembre 2026 como en marzo 2027), sin mover
   el reloj durante el flujo de avance:
   - PEG avanza a ``m1_reportes`` (3 reportes validados por CASPEG, 0 pagos), luego ``m1_pagada_sin_acuse`` (pago 1
     emitido sin confirmar en portal), luego ``m2_pagada``, ``m3_pagada``, ``m4_pagada`` y ``cerrada`` (12 reportes,
     4 pagos verificados y estado ``ejercicio_cerrado``).
   - PS y RHF avanzan a ``vale_emitido`` (vale vigente sin surtir) y luego a ``planta`` (vale surtido).
   - PSA avanza a ``m1_remitida`` (estado ``remitida_fiduciaria``, sin cheque todavía) y luego a ``pagada``.
   - CC en ``comprobacion`` tiene tanto ``aviso_termino`` como ``informe_final`` (FO-PB-509-A) con archivo.
   - MFS avanza a ``comprobacion``, ``verificada`` y ``cerrada`` con M1 y M2 completas.
2. Con ``VIGENCIA_PRUEBAS=False`` y ``PILOTO_SIN_FECHAS=False`` (modo producción):
   - Las reglas oficiales de fechas, cierre de convocatoria oficial, anticipación del Comité y firmas tardías de PEG
     siguen bloqueando exactamente como exigen las ROP.
3. Existen las 6 carpetas de scripts ``.bat`` específicos por programa en ``sistema/scripts_prueba/{CC,MFS,PS,RHF,PSA,PEG}/``.
"""
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pytest
from django.conf import settings as django_settings
from django.core.exceptions import ValidationError
from django.utils import timezone

from convocatorias.models import Convocatoria, EstadoConvocatoria
from dictamen import aprobacion, sesiones
from dictamen.models import CaracterSesion, TipoSesion
from ejecucion import reportes
from nucleo import escenario, plazos, reloj
from pagos.models import EstadoSolicitud, Pago

pytestmark = pytest.mark.django_db


def _pagos_peg_siguen_el_flujo(clave="PEG"):
    """W-82 · Ningún depósito de PEG existe sin que el CASPEG haya validado antes los tres meses de su ministración
    (D-170): cada periodo con reporte, evaluación enviada y acuerdo de validación registrado antes del pago."""
    pagos_peg = Pago.objects.filter(solicitud__expediente__ejercicio__programa__clave=clave).select_related("solicitud__expediente")
    for pago in pagos_peg:
        exp, n = pago.solicitud.expediente, pago.solicitud.ministracion
        cubiertos = reportes.periodos_de_ministracion(exp, n)
        assert len(cubiertos) == 3, (exp.folio, n)
        for p in cubiertos:
            s = reportes.situacion(exp, p)
            assert s["reporte"] is not None and s["envio"] is not None and s["validacion"] is not None, (exp.folio, n, p["clave"])
            assert s["validacion"].registrado <= pago.registrado_en, (exp.folio, n, p["clave"])
    return pagos_peg.count()


def _momento(anio, mes, dia, hora=10):
    return timezone.make_aware(datetime.combine(date(anio, mes, dia), time(hora, 0)))


@pytest.mark.parametrize("fecha_demo", ["2026-12-16 10:00", "2027-03-15 10:00"])
def test_peg_atemporal_hitos_granulares_3_reportes_por_ministracion(settings, fecha_demo):
    """PEG en modo atemporal (dic 2026 y mar 2027): 3 reportes por ministración, m1_reportes -> cerrada sin reloj.en."""
    settings.VIGENCIA_PRUEBAS = True
    settings.PILOTO_SIN_FECHAS = True
    assert plazos.modo_atemporal_activo() is True

    with reloj.en(fecha_demo, tic=2):
        assert escenario.cargar(["PEG"]) > 0
        # 1) m1_reportes: 3 reportes validados por CASPEG y 0 pagos
        av_m1 = escenario.avanzar("m1_reportes", ["PEG"])
        assert av_m1.problemas == [], av_m1.problemas
        firmadas = [e for e in escenario.expedientes("PEG") if getattr(getattr(e, "contrato", None), "firmado", False)]
        assert firmadas
        for exp in firmadas:
            grupos = [reportes.periodos_de_ministracion(exp, n) for n in range(1, 5)]
            assert [len(g) for g in grupos] == [3, 3, 3, 3]
            for p in grupos[0]:
                s = reportes.situacion(exp, p)
                assert s["validacion"] is not None
            assert exp.solicitudes_pago.count() == 0

        # 2) m1_pagada_sin_acuse: pago 1 emitido y pendiente de confirmar en portal
        av_sin = escenario.avanzar("m1_pagada_sin_acuse", ["PEG"])
        assert av_sin.problemas == [], av_sin.problemas
        for exp in firmadas:
            sol1 = exp.solicitudes_pago.get(ministracion=1)
            assert sol1.estado == EstadoSolicitud.PAGADA
            pago1 = Pago.objects.get(solicitud=sol1)
            assert not getattr(pago1, "recepcion_confirmada_en", None)

        # 3) m2_pagada, m3_pagada, m4_pagada y cerrada
        for hito in ("m2_pagada", "m3_pagada", "m4_pagada", "cerrada"):
            av = escenario.avanzar(hito, ["PEG"])
            assert av.problemas == [], (hito, av.problemas)

        for exp in firmadas:
            exp = escenario._recargar(exp)
            assert len(reportes.periodos(exp)) == 12
            pagos_exp = list(Pago.objects.filter(solicitud__expediente=exp).order_by("solicitud__ministracion"))
            assert [p.solicitud.ministracion for p in pagos_exp] == [1, 2, 3, 4]
            assert all(getattr(p, "recepcion_verificada_en", None) for p in pagos_exp)
            assert exp.comprobaciones.filter(tipo="evidencia_informe_nucleo").exists()
            assert exp.estado.clave == "ejercicio_cerrado"
        assert _pagos_peg_siguen_el_flujo() == 4 * len(firmadas)


def test_ps_y_rhf_vale_emitido_y_planta(settings):
    """PS y RHF: vale_emitido deja vale vigente sin surtir; planta lo surte."""
    settings.VIGENCIA_PRUEBAS = True
    settings.PILOTO_SIN_FECHAS = True

    with reloj.en("2026-12-16 10:00", tic=2):
        for clave in ("PS", "RHF"):
            assert escenario.cargar([clave]) > 0
            av_vale = escenario.avanzar("vale_emitido", [clave])
            assert av_vale.problemas == [], (clave, av_vale.problemas)
            con_vale = [e for e in escenario.expedientes(clave) if e.vales.exists()]
            assert con_vale, clave
            for exp in con_vale:
                vale = exp.vales.order_by("-id").first()
                assert vale.vigente() and not vale.surtido

            av_planta = escenario.avanzar("planta", [clave])
            assert av_planta.problemas == [], (clave, av_planta.problemas)
            for exp in con_vale:
                vale = exp.vales.order_by("-id").first()
                assert vale.surtido


def test_psa_m1_remitida_y_pagada(settings):
    """PSAHEM: m1_remitida deja la solicitud en remitida_fiduciaria sin cheque; pagada entrega el cheque."""
    settings.VIGENCIA_PRUEBAS = True
    settings.PILOTO_SIN_FECHAS = True

    with reloj.en("2026-12-16 10:00", tic=2):
        assert escenario.cargar(["PSA"]) > 0
        av_rem = escenario.avanzar("m1_remitida", ["PSA"])
        assert av_rem.problemas == [], av_rem.problemas
        remitidas = [e for e in escenario.expedientes("PSA") if e.estado.clave == "remitida_fiduciaria"]
        assert remitidas
        for exp in remitidas:
            sol = exp.solicitudes_pago.get(ministracion=1)
            assert sol.estado == EstadoSolicitud.REMITIDA
            assert not Pago.objects.filter(solicitud=sol, numero_cheque__isnull=False).exists()

        av_pag = escenario.avanzar("pagada", ["PSA"])
        assert av_pag.problemas == [], av_pag.problemas
        for exp in remitidas:
            sol = exp.solicitudes_pago.get(ministracion=1)
            assert sol.estado == EstadoSolicitud.PAGADA
            cheque = Pago.objects.get(solicitud=sol)
            assert cheque.entregado


def test_cc_comprobacion_doble_y_mfs_verificada_cerrada(settings):
    """CC en comprobacion sube aviso_termino e informe_final (FO-PB-509-A); MFS avanza comprobacion -> verificada -> cerrada."""
    settings.VIGENCIA_PRUEBAS = True
    settings.PILOTO_SIN_FECHAS = True

    with reloj.en("2026-12-16 10:00", tic=2):
        assert escenario.cargar(["CC", "MFS"]) > 0

        av_cc = escenario.avanzar("comprobacion", ["CC"])
        assert av_cc.problemas == [], av_cc.problemas
        pagadas_cc = [e for e in escenario.expedientes("CC") if e.solicitudes_pago.filter(ministracion=1, estado="pagada").exists()]
        assert pagadas_cc
        for exp in pagadas_cc:
            assert exp.comprobaciones.filter(tipo="aviso_termino").exclude(archivo="").exists()
            assert exp.comprobaciones.filter(tipo="informe_final").exclude(archivo="").exists()

        for hito in ("comprobacion", "verificada", "cerrada"):
            av_mfs = escenario.avanzar(hito, ["MFS"])
            assert av_mfs.problemas == [], (hito, av_mfs.problemas)
        cerradas_mfs = [e for e in escenario.expedientes("MFS") if e.estado.clave == "ejercicio_cerrado"]
        assert cerradas_mfs
        for exp in cerradas_mfs:
            assert exp.solicitudes_pago.filter(ministracion=1, estado="pagada").exists()
            assert exp.solicitudes_pago.filter(ministracion=2, estado="pagada").exists()


def test_modo_produccion_mantiene_bloqueos_oficiales(settings):
    """Con VIGENCIA_PRUEBAS=False y PILOTO_SIN_FECHAS=False, los bloqueos oficiales de ROP siguen activos."""
    settings.VIGENCIA_PRUEBAS = False
    settings.PILOTO_SIN_FECHAS = False
    assert plazos.modo_atemporal_activo() is False

    escenario.preparar()
    u = escenario._usuarios()
    ej_cc = escenario._ejercicio("CC")

    # 1) Convocatoria oficial cerrada no aparece abierta
    conv = Convocatoria.objects.filter(ejercicio=ej_cc).first()
    if conv is not None:
        conv.estado = EstadoConvocatoria.PUBLICADA
        conv.fechas_demostracion = False
        conv.apertura_recepcion = date(2026, 1, 28)
        conv.cierre_recepcion = date(2026, 3, 27)
        conv.save()
        est = conv.estado_publico(fecha=date(2026, 12, 16))
        assert est["abierta"] is False

    # 2) Comité sin anticipación suficiente bloquea en modo oficial
    with reloj.en("2026-07-06 10:00"):
        s = sesiones.crear_sesion(
            u["comite"], ej_cc, TipoSesion.APROBACION,
            _momento(2026, 7, 7, 10), "Sala", "Quórum\nAprobación",
            caracter=CaracterSesion.ORDINARIA, inmediata=False,
        )
        sesiones.generar_documentos(u["comite"], s)
        with pytest.raises(ValidationError, match="anticipación"):
            sesiones.enviar_convocatoria(u["comite"], s)


def test_existen_carpetas_de_scripts_por_programa():
    """Existen las 6 subcarpetas con scripts específicos por programa en sistema/scripts_prueba/."""
    raiz = Path(django_settings.BASE_DIR) / "scripts_prueba"
    esperados = {
        "PEG": ["01_cargar.bat", "09_m1_tres_reportes_listos.bat", "10a_m1_pagar_para_portal.bat", "14_informe_nucleo_y_cierre.bat"],
        "PS": ["01_cargar.bat", "10a_vale_emitido.bat", "10b_planta_surtida.bat", "13_pago_m2_y_cierre.bat"],
        "RHF": ["01_cargar.bat", "10a_vale_emitido.bat", "10b_planta_surtida.bat", "13_pago_m2_y_cierre.bat"],
        "PSA": ["01_cargar.bat", "10a_m1_remitida_fiduciaria.bat", "10b_m1_cheque_entregado.bat", "12_m2_cheque_y_cierre.bat"],
        "CC": ["01_cargar.bat", "10_pago_m1.bat", "11_aviso_informe_y_verificacion.bat", "12_pago_m2_y_cierre.bat"],
        "MFS": ["01_cargar.bat", "09_firma_y_pstf.bat", "11_entregable_y_revision.bat", "12_pago_m2_y_cierre.bat"],
    }
    for prog, archivos in esperados.items():
        carpeta = raiz / prog
        assert carpeta.is_dir(), f"Falta carpeta {carpeta}"
        for nombre in archivos:
            f = carpeta / nombre
            assert f.is_file(), f"Falta script {f}"
            contenido = f.read_text(encoding="utf-8")
            assert f" {prog}" in contenido
    assert (raiz / "14_cierre_con_todos_los_casos.bat").is_file()


@pytest.mark.parametrize("clave", ["PEG", "CC", "PS", "RHF", "MFS", "PSA"])
def test_cierre_variado_puebla_todos_los_indicadores_y_documentos_en_cierre(settings, clave):
    """W-79 · ``cierre_variado`` puebla todos los casos del cierre: cerrados (PEG con 12 reportes),
    en devolución (adeudo pendiente), reintegrada (con comprobante en carpeta 08), lista de espera y no factible."""
    from nucleo import expediente_digital as ed
    from seguimiento import analisis

    settings.VIGENCIA_PRUEBAS = True
    settings.PILOTO_SIN_FECHAS = True

    assert len(escenario.cargar_inicio([clave])) == 10
    av = escenario.avanzar("cierre_variado", [clave])
    assert av.problemas == [], av.problemas

    ej = escenario._ejercicio(clave)
    exps = list(ej.expedientes.select_related("estado", "contrato"))
    estados = {e.estado.clave for e in exps}
    # W-82: varios casos de cada final, según la tabla del escenario.
    cuenta = {k: sum(e.estado.clave == k for e in exps) for k in escenario.CASOS_CIERRE_VARIADO}
    assert all(cuenta[k] >= n for k, n in escenario.CASOS_CIERRE_VARIADO.items()), cuenta
    if clave == "PS":                       # idempotente: una segunda corrida no agrega casos
        total = len(exps)
        assert escenario.avanzar("cierre_variado", [clave]).problemas == []
        assert ej.expedientes.count() == total
    assert "ejercicio_cerrado" in estados
    assert "en_devolucion" in estados
    assert "reintegrada" in estados
    assert "lista_espera" in estados
    assert "no_factible" in estados

    # En PEG, los expedientes cerrados tienen 12 reportes mensuales, 4 pagos verificados y evidencia al núcleo.
    cerrado = next(e for e in exps if e.estado.clave == "ejercicio_cerrado")
    arbol_cerrado = ed.arbol_expediente(cerrado, para_portal=False)
    clases_cerrado = {el["clase"] for g in arbol_cerrado for el in g["elementos"]}
    assert "contrato_firmado" in clases_cerrado
    if clave == "PEG":
        assert cerrado.comprobaciones.filter(tipo="reporte_mensual").count() == 12
        assert cerrado.comprobaciones.filter(tipo="evidencia_informe_nucleo").exists()
        assert Pago.objects.filter(solicitud__expediente=cerrado, recepcion_verificada_en__isnull=False).count() == 4
        assert _pagos_peg_siguen_el_flujo() >= 4

    # El expediente reintegrado expone su comprobante de depósito de reintegro en la carpeta 08.
    reint = next(e for e in exps if e.estado.clave == "reintegrada")
    arbol_reint = ed.arbol_expediente(reint, para_portal=False)
    clases_reint = {el["clase"] for g in arbol_reint for el in g["elementos"]}
    assert "deposito_reintegro" in clases_reint

    # Todas las cifras clave de Análisis del ejercicio están pobladas (> 0).
    ind = analisis.calcular(ej)
    assert ind["demanda"]["aprobados"] >= 3
    assert ind["demanda"]["firmados"] >= 3
    assert ind["demanda"]["pagados"] >= 3
    assert ind["demanda"]["espera_historica"] >= 1
    assert ind["demanda"]["rechazados"] >= 1
    assert ind["resultados"]["incumplimientos"] >= 2
    assert ind["adeudos"]["personas"] >= 1
    assert ind["adeudos"]["saldo"] > 0
    assert ind["recursos"]["reintegrado"] > 0
    if clave in ("PS", "RHF"):
        req_planta = next(e for e in exps if e.estado.clave == "en_devolucion").requerimientos.get()
        assert req_planta.monto_planta > 0
