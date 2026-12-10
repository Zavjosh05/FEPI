"""B-12 (W-51) · Tildes y ñ en el texto visible de las pantallas de la parte B (``herramientas/revisar_textos.py``)."""
import sys
from pathlib import Path

import pytest

from dictamen import aprobacion, sesiones
from dictamen.models import TipoSesion

from .fixtures_m2 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "herramientas"))
import revisar_textos  # noqa: E402


def test_hu_8_5_revisor_detecta_faltas_y_respeta_lo_tecnico():
    hallazgos = revisar_textos.buscar_hallazgos_en_texto("Sesion del comite con poligono.geojson", "prueba")
    assert {h["palabra"].lower() for h in hallazgos} == {"sesion", "comite"}


def test_hu_8_5_pantallas_de_la_parte_b_sin_faltas_de_tildes(cc, dictaminada, validada, usuarios):
    dictaminada(nombre="Predio Textos Dictaminado")
    validada(nombre="Predio Textos Validado")
    s = sesiones.crear_sesion(usuarios["comite"], cc, TipoSesion.APROBACION, fecha_sesion(8), "Sala", "Quórum\nListados")
    sesiones.agregar_documento(usuarios["comite"], s, documento_sesion(), "Listado")
    sesiones.enviar_convocatoria(usuarios["comite"], s)
    aprobacion.proponer_listados(usuarios["comite"], s)
    rutas = revisar_textos.rutas_para_parte("B")
    assert any("Dictamen técnico" in r[2] for r in rutas) and any("Sesión del Comité" in r[2] for r in rutas)
    hallazgos = revisar_textos.revisar_parte(rutas=rutas)
    assert hallazgos == [], "\n".join(f"[{h['pantalla']}] {h['palabra']} -> {h['fragmento']}" for h in hallazgos)
