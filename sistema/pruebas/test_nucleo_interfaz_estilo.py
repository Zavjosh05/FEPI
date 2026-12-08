"""Identidad visual «Bitácora Operativa» y riel de seis etapas del trámite.

Verifica:
* Todos los estados definidos en datos/flujo_tramite.json tienen posición en el riel de seis etapas.
* El riel refleja avance normal, flujos alternos, salidas detenidas y ejercicio cerrado.
* Las pantallas clave (entrada, bandeja y expediente) incluyen los elementos del estilo sin dependencias externas.
"""
import json
import re
from pathlib import Path

import pytest

from nucleo.etapas import _MAPA_ESTADOS, riel_etapas

SISTEMA = Path(__file__).resolve().parents[1]


def test_riel_etapas_cubre_todos_los_estados_del_flujo():
    flujo = json.loads((SISTEMA / "datos" / "flujo_tramite.json").read_text(encoding="utf-8"))
    claves = {e["clave"] for e in flujo["estados"]}
    faltantes = claves - set(_MAPA_ESTADOS)
    assert not faltantes, f"Estados sin etapa en el riel: {sorted(faltantes)}"
    for clave in claves:
        pasos = riel_etapas(clave)
        assert len(pasos) == 6
        assert [p["numero"] for p in pasos] == [1, 2, 3, 4, 5, 6]


def test_riel_etapas_refleja_progreso_alternos_y_cierre():
    inicio = riel_etapas("recibida")
    assert inicio[0]["estado"] == "actual" and all(p["estado"] == "pendiente" for p in inicio[1:])

    for clave_visita in ("visita_programada", "visita_realizada"):
        visita = riel_etapas(clave_visita)
        assert visita[0]["estado"] == "actual" and all(p["estado"] == "pendiente" for p in visita[1:])

    dictamen = riel_etapas("validada")
    assert dictamen[0]["estado"] == "hecha" and dictamen[1]["estado"] == "actual"

    alterno = riel_etapas("faltantes")
    assert alterno[0]["estado"] == "alterno" and alterno[0]["marca"] == "◆"

    detenida = riel_etapas("no_factible")
    assert detenida[0]["estado"] == "hecha" and detenida[1]["estado"] == "detenida" and detenida[1]["marca"] == "✕"

    cerrado = riel_etapas("ejercicio_cerrado")
    assert all(p["estado"] == "hecha" and p["marca"] == "✓" for p in cerrado)


def test_plantillas_y_css_sin_dependencias_externas():
    for ruta in (
        SISTEMA / "estaticos" / "css" / "probosque.css",
        SISTEMA / "plantillas" / "base.html",
        SISTEMA / "portal" / "templates" / "portal" / "base.html",
    ):
        texto = ruta.read_text(encoding="utf-8")
        assert not re.search(r"https?://(?!www\.w3\.org)", texto), f"Referencia externa en {ruta}"


@pytest.mark.django_db
def test_pantallas_principales_aplican_estilo_bitacora_operativa(client, nueva_solicitud, contrasena):
    entrada = client.get("/entrar/").content.decode()
    assert "franja-institucional" in entrada and "emblema-nav" in entrada
    assert "pantalla-entrar-grid" in entrada and 'data-prueba="enlace-calculadora"' in entrada

    exp = nueva_solicitud()
    client.login(username="del_amecameca", password=contrasena)

    bandeja = client.get("/bandeja/").content.decode()
    assert 'data-prueba="resumen-bandeja"' in bandeja and "encabezado-bandeja" in bandeja
    assert 'id="kpi-por-atender"' in bandeja and 'id="cuenta-bandeja"' in bandeja

    detalle = client.get(f"/recepcion/expediente/{exp.folio}/").content.decode()
    assert 'data-prueba="riel-etapas"' in detalle and "panel-pestana" in detalle
    assert 'data-prueba="pestanas-expediente"' in detalle
