"""Genera las tres vistas de cambio de copa que el sitio sustituye por su serie de noviembre y diciembre."""
import argparse
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "src"))
from mapa_interactivo import _png_clases, leer_cambio_agregado


def preparar(serie):
    ruta = AQUI.parents[1] / "docs/calculadora/datos/indice.json"
    indice = json.loads(ruta.read_text(encoding="utf8"))
    destino = AQUI / "copa"
    destino.mkdir(exist_ok=True)
    for par in indice["comparaciones"]:
        if par["metodo"] != "oficial":
            continue
        nombre = "cambio_" + par["clave"]
        cambio, _, limites, crs = leer_cambio_agregado(serie / (nombre + ".tif"), indice["ancho"])
        malla = indice["malla"]
        if (cambio.shape != (indice["alto"], indice["ancho"]) or str(crs) != malla["crs"]
                or limites[0] != malla["izq"] or limites[3] != malla["arriba"]):
            raise ValueError(f"La malla de {nombre} difiere de la publicada")
        (destino / (nombre + ".png")).write_bytes(_png_clases(cambio))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("serie", type=Path, help="Carpeta de la serie rápida arbolada 2010–2025")
    preparar(parser.parse_args().serie)
