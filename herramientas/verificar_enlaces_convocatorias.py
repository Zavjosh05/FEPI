#!/usr/bin/env python3
"""Verifica que cada enlace oficial de las convocatorias 2026 responda HTTP 200 (Paso 05, HU-8.1).

Uso:
    python herramientas/verificar_enlaces_convocatorias.py [--solo-listar] [--timeout 10]
"""
import argparse
import json
from pathlib import Path
import sys
import urllib.error
import urllib.request

RAIZ = Path(__file__).resolve().parents[1]
ARCHIVO = RAIZ / "sistema" / "datos" / "convocatorias_2026.json"


def recolectar_enlaces(ruta=ARCHIVO):
    data = json.loads(Path(ruta).read_text(encoding="utf-8"))
    prefijo = data.get("prefijo_oficial", "")
    enlaces = []
    if data.get("listado_incumplidos_url"):
        enlaces.append(("GENERAL", "Listado de Incumplidos", data["listado_incumplidos_url"]))
    for conv in data.get("convocatorias", []):
        prog = conv.get("programa", "")
        for doc in conv.get("documentos", []):
            url = doc.get("url") or (prefijo + doc["ruta"] if doc.get("ruta") else "")
            if url:
                enlaces.append((prog, doc.get("titulo", ""), url))
    return enlaces


def verificar_url(url, timeout=10):
    cabeceras = {"User-Agent": "Mozilla/5.0 (PROBOSQUE-Verificador/1.0)"}
    req = urllib.request.Request(url, method="HEAD", headers=cabeceras)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, 200 <= resp.status < 300
    except Exception:
        # Algunos servidores institucionales cierran conexiones HEAD o exigen GET parcial.
        req_get = urllib.request.Request(
            url,
            method="GET",
            headers={**cabeceras, "Range": "bytes=0-63"},
        )
        try:
            with urllib.request.urlopen(req_get, timeout=timeout) as resp:
                return resp.status, 200 <= resp.status < 300
        except urllib.error.HTTPError as err2:
            return err2.code, False
        except Exception:
            return 0, False


def main():
    parser = argparse.ArgumentParser(description="Verifica los enlaces oficiales de las convocatorias.")
    parser.add_argument("--solo-listar", action="store_true", help="Solo lista las URL sin realizar peticiones de red.")
    parser.add_argument("--timeout", type=int, default=10)
    args = parser.parse_args()

    enlaces = recolectar_enlaces()
    fallidos = 0
    vistos = {}
    for prog, titulo, url in enlaces:
        if args.solo_listar:
            print(f"[{prog}] {titulo}: {url}")
            continue
        if url not in vistos:
            vistos[url] = verificar_url(url, timeout=args.timeout)
        codigo, ok = vistos[url]
        marca = "OK" if ok else "NO DISPONIBLE"
        print(f"[{marca} {codigo}] [{prog}] {titulo} -> {url}")
        if not ok:
            fallidos += 1
    if not args.solo_listar:
        print(f"\nTotal enlaces revisados: {len(enlaces)} (únicos: {len(vistos)}, no disponibles: {fallidos})")
    return 0 if fallidos == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
