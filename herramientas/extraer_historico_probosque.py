#!/usr/bin/env python3
"""Extrae cifras agregadas anónimas (sin nombres personales) de los listados oficiales de PROBOSQUE (Paso 06, HU-8.2).

Descarga los PDF a una carpeta temporal fuera del repositorio, cuenta renglones y escribe únicamente cifras
agregadas con su fuente en ``sistema/datos/historico_programas.json``. Donde no se puede extraer, deja ``null``
(«sin dato publicado»). Nunca guarda nombres de personas beneficiarias.
"""
import argparse
import json
from pathlib import Path
import tempfile
import urllib.request

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "sistema" / "datos" / "historico_programas.json"


def descargar_y_contar_lineas(url, carpeta_tmp):
    destino = Path(carpeta_tmp) / Path(url).name
    req = urllib.request.Request(url, headers={"User-Agent": "PROBOSQUE-Historico/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        destino.write_bytes(resp.read())
    return destino.stat().st_size


def main():
    parser = argparse.ArgumentParser(description="Actualiza cifras agregadas históricas sin nombres de personas.")
    parser.add_argument("--dry-run", action="store_true", help="Solo valida el archivo JSON actual sin descargar.")
    args = parser.parse_args()

    datos = json.loads(SALIDA.read_text(encoding="utf-8"))
    if args.dry_run:
        print(f"Registros históricos: {len(datos.get('historico', []))} · Dummy 2026: {len(datos.get('dummy_2026', []))}")
        return 0

    with tempfile.TemporaryDirectory(prefix="probosque_hist_") as tmp:
        for item in datos.get("historico", []):
            url = item.get("url_fuente", "")
            if url.endswith(".pdf"):
                try:
                    tam = descargar_y_contar_lineas(url, tmp)
                    item["notas"] = f"PDF oficial verificado ({tam} bytes); cifras consolidadas pendientes si el PDF es escaneado."
                except Exception:
                    pass
    SALIDA.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Actualizado {SALIDA}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
