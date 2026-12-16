"""G-32 y G-44 · Diez casos por programa desde el registro, que los scripts suben de etapa a la vez.

Cada programa con casos en ``nucleo/casos_inicio/`` se registra con ``cargar_inicio`` y sube con ``avanzar`` por cada etapa de
los ``.bat`` (02_visita … 12_cierre). Después de cada etapa, cada caso debe estar en el estado que declara su ``estados``.
"""
import pytest

from nucleo import escenario
from nucleo.casos_inicio import PROGRAMAS, casos

pytestmark = pytest.mark.django_db

CON_CASOS = [c for c in PROGRAMAS if casos(c)]


@pytest.fixture
def sistema_de_prueba(catalogos, settings):
    settings.SESION_INMEDIATA_DEMO = True
    settings.PILOTO_SIN_FECHAS = True


def _estados(clave):
    return {escenario.perfil(e): e.estado.clave for e in escenario.expedientes(clave) if escenario.es_inicio(e)}


@pytest.mark.parametrize("clave", CON_CASOS)
def test_g32_los_casos_del_programa_estan_completos(clave):
    lista = casos(clave)
    assert [c["caso"] for c in lista] == list(range(1, 11))
    personas = [c.get("guardabosque") or c["persona"] for c in lista]
    assert len({p[:3] for p in personas}) == 10, "cada caso es otra persona"
    assert len({c["predio"] for c in lista}) == 10
    # G-44: casos que cumplen, uno en lista de espera y dos no aptos (técnico y jurídico) en cada programa
    assert [c.get("destino", "factible") for c in lista].count("tecnico_no") >= 1
    assert [c.get("destino", "factible") for c in lista].count("juridico_no") >= 1
    assert any(c.get("lista_espera") for c in lista)
    for c in lista:
        faltan = [e for e in escenario.ETAPAS if e not in c.get("estados", {})]
        assert not faltan, f"caso {c['caso']}: falta el estado esperado de {faltan}"


@pytest.mark.parametrize("clave", CON_CASOS)
def test_g32_cinco_casos_suben_juntos_desde_el_registro(sistema_de_prueba, clave):
    folios = escenario.cargar_inicio([clave])
    assert len(folios) == 10
    assert set(_estados(clave).values()) == {"recibida"}
    assert escenario.cargar_inicio([clave]) == []                    # repetir no duplica
    esperado_de = {escenario._perfil_de(s): s.estados for s in escenario.casos_inicio(clave)}
    for etapa in escenario.ETAPAS:
        avance = escenario.avanzar(etapa, [clave])
        assert avance.problemas == [], f"{clave} · {etapa}: {avance.problemas}"
        obtenidos = _estados(clave)
        esperados = {perfil: estados[etapa] for perfil, estados in esperado_de.items()}
        if clave == "PEG" and etapa == "cerrada":
            from ejecucion import reportes
            from nucleo import montos

            for e in escenario.expedientes(clave):
                if escenario.es_inicio(e) and getattr(getattr(e, "contrato", None), "firmado", False):
                    m = montos.monto_si_aprobado(e)
                    if m and all(reportes.periodos_de_ministracion(e, x.numero) for x in m.ministraciones):
                        esperados[escenario.perfil(e)] = "ejercicio_cerrado"
        assert obtenidos == esperados, f"{clave} · después de «{etapa}»"


def test_c3_4_seis_programas_de_la_carga_al_cierre_dos_veces(sistema_de_prueba):
    """C3.4 · Los seis programas desde la carga hasta el cierre, cada etapa pedida dos veces: el segundo intento no cambia
    nada, salvo el caso con faltante, que entrega otra copia al repetir; Guardabosques no pasa por visita ni por planta; PSAHEM paga con cheque y los demás con depósito o transferencia.
    Con ``TABLA_C3=<ruta>`` escribe la tabla de folios ficticios (etapa pedida, estado obtenido, segundo intento)."""
    import os

    from pagos.models import Pago

    claves = list(CON_CASOS)
    escenario.cargar_inicio(claves)
    filas, etapas_de = [], {}
    for etapa in escenario.ETAPAS:
        primero = escenario.avanzar(etapa, claves)
        assert primero.problemas == [], f"{etapa}: {primero.problemas}"
        estados = {e.folio: e.estado.clave for e in escenario.expedientes(claves) if escenario.es_inicio(e)}
        segundo = escenario.avanzar(etapa, claves)
        assert segundo.problemas == [], f"{etapa} (2.º intento): {segundo.problemas}"
        for e in escenario.expedientes(claves):
            if not escenario.es_inicio(e):
                continue
            tocado = [h for h in segundo.hechas if h.startswith(e.folio) and ": sigue en «" not in h]
            if any(h.startswith(e.folio) for h in primero.hechas):
                etapas_de.setdefault(e.folio, []).append(etapa)
            if e.estado.clave == estados[e.folio] and not tocado:
                resultado = "sin cambios"
            else:
                # Solo el caso con faltante avanza al repetir: entrega otra copia y se valida (diseño de ``_validar``).
                assert estados[e.folio] == "faltantes", (etapa, e.folio, estados[e.folio], tocado)
                resultado = f"avanza a «{e.estado.clave}» (entrega otra copia de lo faltante)"
            filas.append((e.folio, escenario.perfil(e), etapa, estados[e.folio], resultado))
    for e in escenario.expedientes("PEG"):
        if escenario.es_inicio(e):
            assert not {"visita", "planta"} & set(etapas_de.get(e.folio, [])), (e.folio, etapas_de.get(e.folio))
    tipos = {clave: set(Pago.objects.filter(solicitud__expediente__in=escenario.expedientes(clave))
                        .values_list("tipo", flat=True)) for clave in claves}
    if "PSA" in tipos:
        assert tipos["PSA"] == {"cheque_fiduciaria"}, tipos["PSA"]
    for clave in set(claves) - {"PSA"}:
        assert tipos[clave] and not any(t.startswith("cheque") for t in tipos[clave]), (clave, tipos[clave])

    ruta = os.environ.get("TABLA_C3")
    if ruta:
        finales = {f: (p, est) for f, p, et, est, _ in filas if et == escenario.ETAPAS[-1]}
        lineas = ["# Folios ficticios del escenario de inicio · etapa pedida, estado obtenido y segundo intento", "",
                  "Generado por `test_c3_4_seis_programas_de_la_carga_al_cierre_dos_veces` (C3.4). Cada etapa se pidió dos "
                  "veces con `escenario_prueba avanzar`; el segundo intento no cambia ningún folio, salvo el caso con faltante, que entrega otra copia y se valida (así está diseñado el paso de validación).", "",
                  "## Etapas que recorrió cada folio", "",
                  "| Folio | Caso | Etapas con movimiento | Estado al pedir «cerrada» | Pagos |", "|---|---|---|---|---|"]
        for e in escenario.expedientes(claves):
            if escenario.es_inicio(e):
                pagos = ", ".join(sorted(Pago.objects.filter(solicitud__expediente=e).values_list("tipo", flat=True))) or "—"
                lineas.append(f"| {e.folio} | {finales[e.folio][0]} | {', '.join(etapas_de.get(e.folio, [])) or '—'} | "
                              f"{finales[e.folio][1]} | {pagos} |")
        lineas += ["", "## Estado obtenido por etapa pedida", "",
                   "| Folio | Etapa pedida | Estado obtenido | Segundo intento |", "|---|---|---|---|"]
        lineas += [f"| {f} | {et} | {est} | {seg} |" for f, _, et, est, seg in filas]
        with open(ruta, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lineas) + "\n")
