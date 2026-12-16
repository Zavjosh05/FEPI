"""W-77 · Parte 2: contrato, firma, planta, pagos y cierre (etapas 08 a 12) en los seis programas.

Comprueba la matriz de momentos 08 a 12 sobre los diez casos de cada programa (``cargar_inicio`` + ``avanzar``):
- En cada etapa existe lo que le toca y nada de las posteriores.
- PS (incluidos los casos sin recurso, plantaciones navideñas) integra entregable con archivo y verificación en la
  carpeta 07 del Expediente digital y vale/salida en la carpeta 06.
- PEG nunca regresa vacío en silencio en ``_cerrar_peg``: paga la primera ministración si falta, explica cuando un grupo
  no tiene meses en cada corrida, registra la evidencia al núcleo y cierra los casos que siguen el trámite con la vigencia de pruebas.
"""
import pytest
from django.apps import apps

from contrato import planta
from ejecucion import reportes
from nucleo import escenario, expediente_digital as ed, montos, reloj
from nucleo.casos_inicio import PROGRAMAS, casos
from pagos import pagos as srv_pagos
from pagos.models import Pago

pytestmark = pytest.mark.django_db

CON_CASOS = [c for c in PROGRAMAS if casos(c)]
ETAPAS_CIERRE = ("contrato", "firmada", "planta", "pagada", "cerrada")
ENTREGAS_FINALES = set(escenario.ENTREGAS) | {"evidencia_informe_nucleo"}

# Matriz de momentos 08 a 12: modelos que NO deben existir todavía al terminar cada etapa.
MOMENTOS = {
    "contrato": {
        "prohibidos": ("contrato.ValePlanta", "pagos.SolicitudPago", "pagos.Pago",
                       "ejecucion.Comprobacion", "ejecucion.Verificacion", "seguimiento.CierreExpediente"),
    },
    "firmada": {
        "prohibidos": ("contrato.ValePlanta", "pagos.SolicitudPago", "pagos.Pago",
                       "ejecucion.Comprobacion", "ejecucion.Verificacion", "seguimiento.CierreExpediente"),
    },
    "planta": {
        "prohibidos": ("pagos.SolicitudPago", "pagos.Pago",
                       "ejecucion.Comprobacion", "ejecucion.Verificacion", "seguimiento.CierreExpediente"),
    },
    "pagada": {
        "prohibidos": ("ejecucion.Verificacion", "seguimiento.CierreExpediente"),
    },
    "cerrada": {
        "prohibidos": (),
    },
}


@pytest.fixture
def sistema_de_prueba(catalogos, settings):
    settings.SESION_INMEDIATA_DEMO = True
    settings.PILOTO_SIN_FECHAS = True


def _hay(modelo, exp):
    m = apps.get_model(modelo)
    if modelo == "pagos.Pago":
        return m.objects.filter(solicitud__expediente=exp).exists()
    return m.objects.filter(expediente=exp).exists()


def _carpeta(exp, sufijo):
    """Elementos del Expediente digital cuya carpeta termina con ``sufijo`` (p. ej. ``Ejecucion_y_Verificacion``)."""
    for g in ed.arbol_expediente(exp):
        if g["carpeta"].endswith(sufijo):
            return g["elementos"]
    return []


def _revisar_momento(etapa, exp):
    """Devuelve lista de problemas del expediente al terminar ``etapa`` (08 a 12)."""
    problemas = [f"se adelantó {m}" for m in MOMENTOS[etapa]["prohibidos"] if _hay(m, exp)]
    clave = exp.programa.clave
    contrato = getattr(exp, "contrato", None)

    if etapa == "contrato":
        if contrato is None or contrato.firmado:
            problemas.append("contrato ausente o ya firmado en etapa contrato")
        if exp.estado.clave != "contrato_en_delegacion":
            problemas.append(f"esperaba contrato_en_delegacion, está en {exp.estado.clave}")
        return problemas

    if contrato is None or not contrato.firmado:
        problemas.append("contrato no firmado")

    if etapa == "firmada":
        if exp.estado.clave != "contratada":
            problemas.append(f"esperaba contratada, está en {exp.estado.clave}")
        return problemas

    usa_planta = planta.aplica(exp)[0]
    if etapa == "planta":
        if usa_planta:
            if not exp.vales.exists() or not any(v.surtido for v in exp.vales.all()):
                problemas.append("sin vale de planta surtido")
            if exp.estado.clave != "planta_entregada":
                problemas.append(f"esperaba planta_entregada, está en {exp.estado.clave}")
            carp06 = _carpeta(exp, "Pagos_y_Planta")
            if not any(el["clase"] == "acuse" and "vale" in el["obj"].tipo for el in carp06):
                problemas.append("carpeta 06 sin acuse de vale de planta")
            if not any(el["clase"] == "acuse" and "planta" in el["obj"].tipo for el in carp06):
                problemas.append("carpeta 06 sin acuse de salida de planta")
        else:
            if exp.vales.exists():
                problemas.append("vale de planta creado cuando no aplica")
            if exp.estado.clave != "contratada":
                problemas.append(f"esperaba contratada sin planta, está en {exp.estado.clave}")
        return problemas

    if etapa == "pagada":
        if escenario._sin_recurso(exp):
            if exp.solicitudes_pago.exists():
                problemas.append("solicitud de pago creada en caso sin recurso")
            if exp.estado.clave != "planta_entregada":
                problemas.append(f"caso sin recurso en {exp.estado.clave}")
            return problemas
        if not exp.solicitudes_pago.filter(ministracion=1, estado="pagada").exists():
            problemas.append("primera ministración no pagada")
        if exp.solicitudes_pago.filter(ministracion__gt=1).exists():
            problemas.append("se adelantó una ministración posterior a la primera")
        if exp.comprobaciones.filter(tipo__in=ENTREGAS_FINALES).exists():
            problemas.append("se adelantó comprobación de ejecución/cierre en etapa pagada")
        esperado_est = "cheque_entregado" if clave == "PSA" else "pagada"
        if exp.estado.clave != esperado_est:
            problemas.append(f"esperaba {esperado_est}, está en {exp.estado.clave}")
        if clave == "PEG":
            pago1 = Pago.objects.filter(solicitud__expediente=exp, solicitud__ministracion=1).first()
            if pago1 is None or not pago1.recepcion_verificada_en:
                problemas.append("PEG: depósito 1 sin recepción verificada")
        return problemas

    # etapa == "cerrada"
    if clave == "PEG":
        if not exp.comprobaciones.filter(tipo="evidencia_informe_nucleo").exclude(archivo="").exists():
            problemas.append("PEG: sin archivo de evidencia de informe al núcleo")
        conc = srv_pagos.conciliar_pagos_peg(exp)
        if conc["requiere_conciliacion"]:
            problemas.append(f"PEG: requiere conciliación ({conc['excepciones']})")
        pagos_peg = list(Pago.objects.filter(solicitud__expediente=exp))
        if not pagos_peg or not all(p.recepcion_verificada_en for p in pagos_peg):
            problemas.append("PEG: algún depósito sin recepción verificada")
        return problemas

    # CC, MFS, RHF, PSA, PS
    entrega = exp.comprobaciones.filter(tipo__in=escenario.ENTREGAS).exclude(archivo="").first()
    if entrega is None:
        problemas.append("sin comprobación de entrega con archivo")
    verif = exp.verificaciones.exclude(archivo="").first()
    if verif is None:
        problemas.append("sin verificación con archivo")
    monto = montos.monto_si_aprobado(exp)
    esperadas = [m.numero for m in (monto.ministraciones if monto else [])]
    pagadas = list(exp.solicitudes_pago.filter(estado="pagada").order_by("ministracion").values_list("ministracion", flat=True))
    if pagadas != esperadas:
        problemas.append(f"ministraciones pagadas {pagadas} != esperadas {esperadas}")
    if exp.estado.clave != "ejercicio_cerrado" or not _hay("seguimiento.CierreExpediente", exp):
        problemas.append(f"no cerró (estado={exp.estado.clave})")
    carp07 = _carpeta(exp, "Ejecucion_y_Verificacion")
    if not any(el["clase"] == "comprobacion" for el in carp07):
        problemas.append("carpeta 07 sin entregable (comprobación con archivo)")
    if not any(el["clase"] == "verificacion" for el in carp07):
        problemas.append("carpeta 07 sin documento de verificación")
    carp08 = _carpeta(exp, "Seguimiento_y_Cierre")
    if not any(el["clase"] == "acuse" and el["obj"].tipo == "cierre_expediente" for el in carp08):
        problemas.append("carpeta 08 sin acuse de cierre")
    return problemas


@pytest.mark.parametrize("clave", CON_CASOS)
def test_w77_matriz_momentos_08_a_12_en_los_seis_programas(sistema_de_prueba, clave):
    """P2.3 · Cada etapa de 08 (contrato) a 12 (cierre) deja lo suyo y nada de las posteriores en los casos que siguen el
    trámite (G-44: los que quedaron en lista de espera o no factibles en el Comité no llegan al contrato)."""
    assert len(escenario.cargar_inicio([clave])) == 10
    assert escenario.avanzar("notificada", [clave]).problemas == []
    for etapa in ETAPAS_CIERRE:
        avance = escenario.avanzar(etapa, [clave])
        assert avance.problemas == [], f"{clave} · {etapa}: {avance.problemas}"
        hallazgos = {}
        for exp in escenario.expedientes(clave):
            if escenario.es_inicio(exp) and exp.estado.clave not in ("lista_espera", "no_factible"):
                probs = _revisar_momento(etapa, escenario._recargar(exp))
                if probs:
                    hallazgos[exp.folio] = probs
        assert hallazgos == {}, f"{clave} · después de «{etapa}»"


def test_w77_p2_1_ps_sin_recurso_navidenas_cierra_con_carpeta_07_completa(sistema_de_prueba):
    """P2.1 (H-4) · Plantaciones Navideñas (PS sin recurso monetario) entrega aviso con archivo, se verifica y cierra."""
    escenario.cargar(["PS"])
    escenario._comite(escenario._usuarios(), "PS", en_espera=False)
    avance_pag = escenario.avanzar("pagada", ["PS"])
    assert avance_pag.problemas == []
    nav = next(e for e in escenario.expedientes("PS") if escenario._sin_recurso(e))
    assert nav.estado.clave == "planta_entregada"
    assert not nav.solicitudes_pago.exists()

    avance_cierre = escenario.avanzar("cerrada", ["PS"])
    assert avance_cierre.problemas == [], avance_cierre.problemas
    nav = escenario._recargar(nav)
    assert _revisar_momento("cerrada", nav) == []
    assert nav.estado.clave == "ejercicio_cerrado"
    assert not nav.solicitudes_pago.exists()
    carp06 = _carpeta(nav, "Pagos_y_Planta")
    assert any(el["clase"] == "acuse" and "vale" in el["obj"].tipo for el in carp06)
    assert any(el["clase"] == "acuse" and "planta" in el["obj"].tipo for el in carp06)


def test_w77_p2_2_peg_casos_cierran_con_vigencia_de_pruebas(catalogos, settings):
    """P2.2 (H-5) · Con vigencia de pruebas activa (C3.2) y firma en junio, los casos de PEG que siguen el trámite cierran
    con 4 depósitos; los que el CASPEG dejó en lista de espera o no factibles no se mueven (G-44)."""
    settings.SESION_INMEDIATA_DEMO = True
    settings.PILOTO_SIN_FECHAS = False
    settings.VIGENCIA_PRUEBAS = True
    with reloj.en("2026-06-16 10:00", tic=2):
        assert len(escenario.cargar_inicio(["PEG"])) == 10
        assert escenario.avanzar("firmada", ["PEG"]).problemas == []
    with reloj.en("2027-01-12 10:00", tic=2):
        avance = escenario.avanzar("cerrada", ["PEG"])
        assert avance.problemas == [], avance.problemas
        for exp in escenario.expedientes("PEG"):
            exp = escenario._recargar(exp)
            if exp.estado.clave in ("lista_espera", "no_factible"):
                continue
            assert _revisar_momento("cerrada", exp) == []
            assert exp.estado.clave == "ejercicio_cerrado", exp.folio
            pagos_ = list(Pago.objects.filter(solicitud__expediente=exp).order_by("solicitud__ministracion"))
            assert [p.solicitud.ministracion for p in pagos_] == [1, 2, 3, 4]
            assert all(p.recepcion_verificada_en for p in pagos_)


def test_w77_p2_2_cerrar_peg_nunca_regresa_vacio_en_silencio(sistema_de_prueba):
    """P2.2 (H-5) · Si falta la primera ministración la paga; si un grupo no tiene meses lo explica en cada corrida."""
    with reloj.en("2026-12-15 10:00", tic=2):
        assert len(escenario.cargar_inicio(["PEG"])) == 10
        assert escenario.avanzar("firmada", ["PEG"]).problemas == []
        u = escenario._usuarios()
        exp = escenario.expedientes("PEG").first()
        # Llamar _cerrar_peg directo sin haber corrido _pago: paga la 1.ª ministración y explica la detención del grupo 2.
        primera = escenario._cerrar_peg(u, escenario._recargar(exp))
        assert any("primera ministración pagada" in h for h in primera), primera
        assert any("sigue en «" in h and "ministración 2" in h for h in primera), primera
        assert escenario._recargar(exp).comprobaciones.filter(tipo="evidencia_informe_nucleo").exists()
        # Al repetir, vuelve a explicar por qué no cierra (nunca regresa vacío en silencio).
        segunda = escenario._cerrar_peg(u, escenario._recargar(exp))
        assert segunda and any("sigue en «" in h and "ministración 2" in h for h in segunda), segunda
