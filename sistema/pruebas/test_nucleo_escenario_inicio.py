"""G-32 · Cinco casos por programa desde el registro, que los scripts suben de etapa a la vez.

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
    assert [c["caso"] for c in lista] == [1, 2, 3, 4, 5]
    personas = [c.get("guardabosque") or c["persona"] for c in lista]
    assert len({p[:3] for p in personas}) == 5, "cada caso es otra persona"
    assert len({c["predio"] for c in lista}) == 5
    for c in lista:
        faltan = [e for e in escenario.ETAPAS if e not in c.get("estados", {})]
        assert not faltan, f"caso {c['caso']}: falta el estado esperado de {faltan}"


@pytest.mark.parametrize("clave", CON_CASOS)
def test_g32_cinco_casos_suben_juntos_desde_el_registro(sistema_de_prueba, clave):
    folios = escenario.cargar_inicio([clave])
    assert len(folios) == 5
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
