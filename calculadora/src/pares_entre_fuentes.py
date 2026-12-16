"""C-38: balances y cuadrículas de cambio de los pares de años que cruzan un cambio de fuente.

La serie rápida 2010–2025 solo calculó los pares del mismo tramo de fuente más cuatro pares clave
(`--pares comparables`). Este script completa los demás desde `bosque_por_anio.tif` (bit t = bosque del
año t), sin leer nada de internet: pérdida = bosque en el año base y no en el actual; ganancia = al
revés (la misma regla de la comparación larga de la serie, sin incendios).

Para cada par escribe `balance_<b>_<a>.csv` (mismo formato que la serie), `corrida_<b>_<a>.json`
(`"comparable": false`) y `cuadriculas/cambio_<b>_<a>.png` (la misma reducción y el mismo PNG que la
página usa para un par calculado), y un `pares.json` con la lista.

Uso, desde la raíz del repositorio:
  python calculadora/src/pares_entre_fuentes.py \
    --serie calculadora/resultados/edomex_serie_2010_2025_rapida \
    --aoi calculadora/datos/edomex/estado_mexico.gpkg \
    --unidades calculadora/datos/edomex/municipios_edomex.gpkg --campo-unidad NOM_MUN \
    --salida calculadora/resultados/edomex_serie_2010_2025_rapida_entre_fuentes
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prototipo_masa_forestal as pm  # noqa: E402
from prototipo_masa_forestal import (CRS, ESTABLE, GANANCIA, HA_PIXEL, PERD_OTRA, SIN_BOSQUE,  # noqa: E402
                                     CapasVector, cruza_reinicio, geobox_de, mapa_cambio)

ANCHO_PX = 2400                              # mismo valor por omisión que mapa_interactivo.py
HITOS = (2010, 2012, 2013, 2016, 2017, 2025)  # años de los pares si hay que limitar los PNG
COLUMNAS = ["unidad", "umbral_ndvi", "bosque_base_ha", "perdida_incendio_ha", "otras_perdidas_ha",
            "ganancia_ha", "ganancia_en_reforestacion_ha", "bosque_afectado_por_fuego_ha",
            "bosque_actual_ha", "cambio_neto_ha"]


def pares_faltantes(anios, reinicios, existentes):
    """Pares (i, j) de índices que no están entre los ya calculados (nombres 'AAAA_AAAA')."""
    n = len(anios)
    return [(i, j) for i in range(n) for j in range(i + 1, n)
            if f"{anios[i]}_{anios[j]}" not in existentes]


def conteos_y_agregado(bits, unidades, n_unidades, pares, f):
    """Una franja del ráster de bits. Regresa (conteos, agregados): por par, conteos por unidad
    [base, perdida, ganancia, actual] y la franja del cambio reducida a celdas de f x f píxeles
    (prioridad ganancia < pérdida, como leer_cambio_agregado)."""
    alto, ancho = bits.shape
    h, w = math.ceil(alto / f), math.ceil(ancho / f)
    u = unidades.ravel()
    uno = bits.dtype.type(1)
    bosques = {}

    def bosque(t):
        if t not in bosques:
            bosques[t] = ((bits >> bits.dtype.type(t)) & uno).astype(bool)
        return bosques[t]

    cuentas, agregados = {}, {}
    nada = np.zeros(bits.shape, dtype=bool)
    for i, j in pares:
        base, actual = bosque(i), bosque(j)
        cambio = mapa_cambio(base, actual, nada)
        cuentas[(i, j)] = np.stack([np.bincount(u, minlength=n_unidades + 1),
                                    np.bincount(u[base.ravel()], minlength=n_unidades + 1),
                                    np.bincount(u[(cambio == PERD_OTRA).ravel()], minlength=n_unidades + 1),
                                    np.bincount(u[(cambio == GANANCIA).ravel()], minlength=n_unidades + 1),
                                    np.bincount(u[actual.ravel()], minlength=n_unidades + 1)], axis=1)
        a = np.pad(cambio, ((0, h * f - alto), (0, w * f - ancho)))
        celdas = a.reshape(h, f, w, f)
        cat = np.zeros((h, w), dtype=np.uint8)
        for clase in (ESTABLE, GANANCIA, PERD_OTRA):
            cat[(celdas == clase).any(axis=(1, 3))] = clase
        agregados[(i, j)] = cat
    return cuentas, agregados


def calcular(ruta_bits, aoi, uni, campo_unidad, pares, ancho_px=ANCHO_PX, log=print):
    """Conteos por unidad y cuadrícula agregada de cada par. Regresa (nombres, conteos, cuadricula, f)."""
    import rasterio
    from rasterio.windows import Window

    gb = geobox_de(aoi)
    zona_aoi = aoi.union_all()
    uni = uni[uni.intersects(zona_aoi)].reset_index(drop=True)
    nombres = uni[campo_unidad].astype(str).tolist()
    capas = CapasVector(aoi, None, None, uni, None)
    n = len(nombres)
    with rasterio.open(ruta_bits) as src:
        alto, ancho = src.height, src.width
        if tuple(gb.shape) != (alto, ancho):
            raise SystemExit(f"La malla del AOI {tuple(gb.shape)} no coincide con {ruta_bits} {(alto, ancho)}")
        f = max(1, math.ceil(ancho / ancho_px))
        h, w = math.ceil(alto / f), math.ceil(ancho / f)
        paso = f * max(1, 2048 // f)
        conteos = {p: np.zeros((n + 1, 5), dtype=np.int64) for p in pares}
        cuadricula = {p: np.zeros((h, w), dtype=np.uint8) for p in pares}
        for r0 in range(0, alto, paso):
            r1 = min(r0 + paso, alto)
            bits = src.read(1, window=Window(0, r0, ancho, r1 - r0))
            unidades = capas.unidades(gb[r0:r1, :], None)
            cu, ag = conteos_y_agregado(bits, unidades, n, pares, f)
            for p in pares:
                conteos[p] += cu[p]
                cuadricula[p][r0 // f:r0 // f + ag[p].shape[0]] = ag[p]
            log(f"  franja {r0}-{r1} de {alto}")
    return nombres, conteos, cuadricula, f


def tabla_balance(conteos, nombres, umbral):
    """Mismo formato que el balance de la serie; la pérdida por incendio y la reforestación quedan en 0
    (esta corrida no los calcula, igual que la serie rápida)."""
    filas = []
    for k, nombre in enumerate(nombres, start=1):
        if conteos[k, 0] == 0:
            continue
        base, perd, gan, act = (round(float(x) * HA_PIXEL, 2) for x in conteos[k, 1:])
        filas.append({"unidad": nombre, "umbral_ndvi": umbral, "bosque_base_ha": base,
                      "perdida_incendio_ha": 0.0, "otras_perdidas_ha": perd, "ganancia_ha": gan,
                      "ganancia_en_reforestacion_ha": 0.0, "bosque_afectado_por_fuego_ha": 0.0,
                      "bosque_actual_ha": act, "cambio_neto_ha": round(act - base, 2)})
    return pd.DataFrame(filas, columns=COLUMNAS)


def png_cuadricula(cat) -> bytes:
    """El PNG de la página: clase x PASO_CLASES en gris, igual que mapa_interactivo._png_clases."""
    import io

    from PIL import Image
    buf = io.BytesIO()
    Image.fromarray((cat * 50).astype(np.uint8), mode="L").save(buf, "PNG", optimize=True)
    return buf.getvalue()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--serie", required=True, help="carpeta de la serie (serie_*.json y bosque_por_anio.tif)")
    p.add_argument("--aoi", required=True)
    p.add_argument("--unidades", required=True)
    p.add_argument("--campo-unidad", default="NOM_MUN")
    p.add_argument("--salida", required=True)
    p.add_argument("--solo-hitos", action="store_true",
                   help=f"PNG solo de los pares con un año en {HITOS} (los balances salen de todos)")
    a = p.parse_args()
    import geopandas as gpd

    serie = Path(a.serie)
    meta = json.loads(next(serie.glob("serie_*.json")).read_text(encoding="utf-8"))
    anios = [int(x) for x in meta["anios"]]
    reinicios = [int(x) for x in meta.get("reinicios_cadena", [])]
    existentes = {q.stem[len("balance_"):] for q in serie.glob("balance_*.csv")}
    pares = pares_faltantes(anios, reinicios, existentes)
    salida = Path(a.salida)
    (salida / "cuadriculas").mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    aoi = gpd.read_file(a.aoi).to_crs(CRS)
    uni = gpd.read_file(a.unidades).to_crs(CRS)
    nombres, conteos, cuad, f = calcular(serie / "bosque_por_anio.tif", aoi, uni, a.campo_unidad, pares)
    modelo = json.loads((serie / "corrida_2012_2013.json").read_text(encoding="utf-8"))
    lista = []
    for (i, j) in pares:
        clave = f"{anios[i]}_{anios[j]}"
        tabla_balance(conteos[(i, j)], nombres, meta["umbral_ndvi"]).to_csv(
            salida / f"balance_{clave}.csv", index=False)
        cf = cruza_reinicio(anios[i], anios[j], reinicios)
        corrida = {**modelo, "anio_base": anios[i], "anio": anios[j], "serie": "2010_2025",
                   "consecutivos": False, "comparable": False, "cambio_fuente": cf,
                   "entre_fuentes": True,
                   "escenas": {str(anios[i]): modelo["escenas"].get(str(anios[i]), meta["escenas"].get(str(anios[i]))),
                               str(anios[j]): meta["escenas"].get(str(anios[j]))}}
        (salida / f"corrida_{clave}.json").write_text(json.dumps(corrida, indent=1, ensure_ascii=False),
                                                      encoding="utf-8")
        hito = anios[i] in HITOS or anios[j] in HITOS
        con_png = hito or not a.solo_hitos
        if con_png:
            (salida / "cuadriculas" / f"cambio_{clave}.png").write_bytes(png_cuadricula(cuad[(i, j)]))
        lista.append({"id": clave, "base": anios[i], "actual": anios[j], "comparable": False,
                      "cambio_fuente": cf, "cuadricula": f"cuadriculas/cambio_{clave}.png" if con_png else None})
    (salida / "pares.json").write_text(json.dumps(
        {"serie": a.serie.replace("\\", "/"), "factor_cuadricula": f, "ancho_px": ANCHO_PX,
         "pares": lista}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(pares)} pares en {time.perf_counter() - t0:.0f} s -> {salida}")


if __name__ == "__main__":
    main()
