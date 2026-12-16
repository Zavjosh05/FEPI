"""Transiciones de uso del suelo con MapBiomas México (Colección 1.1, 30 m), 2010–2025 (C-33).

Agrupa la leyenda de MapBiomas en ocho usos legibles (`USOS`) y calcula, a resolución nativa
(cada píxel de 30 m con su área en el elipsoide WGS84), la matriz de transición entre usos para
todos los pares de años i < j del estado (120 pares con 2010–2025). Opcionalmente, la misma matriz
por municipio para los pares consecutivos y el par largo (primer → último año).

Para el mapa de la página no se generan imágenes nuevas: las capas anuales que ya publica la
validación (`resultados/validacion_mapbiomas/capas/mapbiomas_AAAA.png`, malla de 90 m de
`malla.json`) codifican una clase por celda que se lleva a un uso con `USO_DE_VALOR_CAPA`. El
navegador pinta cualquier par (año anterior como base, celdas que cambian de uso por capas) y los
totales se toman de la matriz a resolución nativa.

Uso (desde `calculadora/`):
    python src/transiciones_mapbiomas.py [--anios 2010 2025] [--salida resultados/validacion_mapbiomas/uso_suelo]
                                         [--sin-municipios]
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from datetime import date
from itertools import combinations
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import rasterize

import fuente_mapbiomas as fm

SALIDA = fm.RAIZ / "resultados" / "validacion_mapbiomas" / "uso_suelo"
VALIDACION = fm.RAIZ / "resultados" / "validacion_mapbiomas"

# Usos agrupados (id → nombre, códigos de la leyenda de la Colección 1.1). 0 = fuera del estado.
# Los de nivel 1 (1, 10, 14, 22, 26) solo aparecen donde no se asignó nivel 2; en el recorte del
# Estado de México no aparece ninguno, ni 66 (matorral) ni 27 (no observado).
USOS = {
    1: ("Bosque", (1, 88, 89, 3, 5)),
    2: ("Matorral y otra vegetación", (10, 66, 11, 9)),
    3: ("Pastizal", (15, 45)),
    4: ("Agrícola", (14, 19, 36)),
    5: ("Urbano e infraestructura", (24,)),
    6: ("Agua", (26, 33)),
    7: ("Suelo desnudo, nieve y otros", (22, 25, 34)),
    8: ("Sin dato", (27,)),
}
DESCRIPCION = {
    1: "Formación boscosa natural: bosque templado, tropical seco, tropical húmedo, manglar (sin plantación)",
    2: "Matorral, vegetación herbácea y arbustiva, vegetación inundable y plantación forestal",
    3: "Pastizal cultivado e inducido, y sabana y pastizal natural",
    4: "Cultivo anual, cultivo perenne y agropecuario sin nivel 2",
    5: "Área urbana y construida",
    6: "Ríos, lagos y otros cuerpos de agua",
    7: "Otras áreas no vegetadas (suelo desnudo), no vegetado sin nivel 2, hielo y nieve permanente",
    8: "No observado o código fuera de la leyenda",
}
K = len(USOS)  # la matriz va de uso 1..K (fila = año inicial, columna = año final)
SIN_DATO = 8

_TABLA_USO = np.full(256, SIN_DATO, dtype=np.uint8)
_TABLA_USO[0] = 0
for _u, (_n, _codigos) in USOS.items():
    _TABLA_USO[list(_codigos)] = _u

# Valor de las capas PNG de la página (`fuente_mapbiomas.VALORES_CAPA`) → uso agrupado. El valor 11
# («pastizal y matorral» del histórico) junta 10, 66, 45 y 15: aquí va a Pastizal, que es exacto
# mientras 10 y 66 no aparezcan en el recorte (se comprueba al generar: `capas.exacta`).
USO_DE_VALOR_CAPA = {0: 0, 10: SIN_DATO, 1: 6, 2: 2, 4: 2, 5: 4, 7: 5, 8: 7, 9: 7, 11: 3,
                     12: 1, 13: 1, 14: 1, 15: 1, 16: 1}
CODIGOS_AMBIGUOS_CAPA = (10, 66)


def agrupar_uso(codigos):
    """Códigos de la leyenda → uso agrupado (0 fuera del estado, 8 sin dato o código desconocido)."""
    return _TABLA_USO[np.asarray(codigos, dtype=np.uint8)]


def uso_de_capa(valores):
    """Valores de las capas PNG de la página → uso agrupado."""
    tabla = np.full(256, SIN_DATO, dtype=np.uint8)
    for v, u in USO_DE_VALOR_CAPA.items():
        tabla[v] = u
    return tabla[np.asarray(valores, dtype=np.uint8)]


def area_fila_elipsoide(transform, alto):
    """ha de un píxel de cada fila de una malla en grados, en el elipsoide WGS84 (fórmula exacta de
    la zona entre dos paralelos). Con la esfera autálica (`fuente_mapbiomas._area_pixel_4326`) el
    área sale ~0.30 % mayor que la de la plataforma a la latitud del estado."""
    a, f = 6378137.0, 1 / 298.257223563
    e2 = f * (2 - f)
    e = np.sqrt(e2)
    b2 = a * a * (1 - e2)
    lat = np.radians(transform.f + transform.e * np.arange(alto + 1))
    s = np.sin(lat)
    q = s / (1 - e2 * s * s) + np.log((1 + e * s) / (1 - e * s)) / (2 * e)
    return 0.5 * b2 * np.radians(abs(transform.a)) * np.abs(q[:-1] - q[1:]) / 10000


def _leer(carpeta, anios):
    """Usos por año solo en los píxeles dentro del estado, área de cada uno y datos del recorte."""
    usos, dentro, area, meta, codigos = {}, None, None, None, {}
    for anio in anios:
        with rasterio.open(Path(carpeta) / f"mapbiomas_{anio}.tif") as src:
            d = src.read(1)
            if dentro is None:
                dentro = d != 0
                filas = np.nonzero(dentro)[0]
                area = area_fila_elipsoide(src.transform, src.height)[filas]
                meta = {"crs": str(src.crs), "transform": src.transform, "forma": src.shape}
            v, c = np.unique(d[dentro], return_counts=True)
            codigos[anio] = dict(zip(v.tolist(), c.tolist()))
            usos[anio] = agrupar_uso(d[dentro])
            usos[anio][usos[anio] == 0] = SIN_DATO  # un 0 dentro del recorte de otro año
    return usos, area, dentro, meta, codigos


def matriz(inicio, fin, area):
    """Matriz K × K en ha: fila = uso del año inicial (1..K), columna = uso del año final."""
    idx = (inicio.astype(np.int16) - 1) * K + (fin.astype(np.int16) - 1)
    return np.bincount(idx, weights=area, minlength=K * K).reshape(K, K)


def matriz_por_unidad(inicio, fin, area, unidad, n):
    """Matriz por unidad (n + 1, K, K); la unidad 0 son los píxeles fuera de toda unidad."""
    idx = unidad.astype(np.int64) * K * K + (inicio.astype(np.int64) - 1) * K + (fin.astype(np.int64) - 1)
    return np.bincount(idx, weights=area, minlength=(n + 1) * K * K).reshape(n + 1, K, K)


def municipios_nativos(meta, dentro, ruta=fm.MUNICIPIOS, campo="NOM_MUN"):
    import geopandas as gpd
    gdf = gpd.read_file(ruta).to_crs(meta["crs"])
    r = rasterize(((g, i + 1) for i, g in enumerate(gdf.geometry)), out_shape=meta["forma"],
                  transform=meta["transform"], dtype="uint16")
    return list(gdf[campo]), r[dentro]


def _r(x):
    return round(float(x), 2)


def _c(x):
    """ha con 2 decimales; los ceros como 0 para que el JSON pese menos."""
    x = round(float(x), 2)
    return 0 if x == 0 else x


def _escribir(ruta, encabezado, filas):
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(encabezado)
        w.writerows(filas)


# ---------------------------------------------------------------- cuadre con lo existente

def cuadre_areas(area_ha, estadisticas=fm.ESTADISTICAS / "area_por_municipio.csv",
                 bosque_csv=VALIDACION / "bosque_por_anio.csv"):
    """ha por año y uso de la matriz contra la plataforma (estadísticas por código del estado, si
    están en disco; si no, solo el bosque de `bosque_por_anio.csv`)."""
    ref = {}
    if Path(estadisticas).exists():
        for (unidad, anio), ha in fm.leer_estadisticas(estadisticas).items():
            if unidad == "Estado de México":
                ref[anio] = {u: sum(ha.get(c, 0.0) for c in cod if c not in fm.NIVEL_1)
                             for u, (_, cod) in USOS.items()}
    elif Path(bosque_csv).exists():
        with open(bosque_csv, encoding="utf-8") as f:
            ref = {int(r["anio"]): {1: float(r["bosque_ha"])} for r in csv.DictReader(f)}
    filas = []
    for anio, fila in sorted(area_ha.items()):
        for u in USOS:
            h = ref.get(anio, {}).get(u)
            if h is None:
                continue
            filas.append([anio, USOS[u][0], _r(fila[u - 1]), _r(h),
                          round(100 * (fila[u - 1] - h) / h, 3) if h else ""])
    return filas


# clases de `transiciones.csv` (malla de 90 m, `fuente_mapbiomas.transiciones`) → uso agrupado
USO_DE_CLASE_MALLA90 = {"Bosque": 1, "Plantación forestal": 2, "Vegetación inundada": 2,
                        "Pastizal y matorral": 3, "Cultivos": 4, "Zona construida": 5, "Agua": 6,
                        "Suelo desnudo": 7, "Nieve y hielo": 7}


def leer_transiciones_malla90(ruta=VALIDACION / "transiciones.csv"):
    """{par: matriz K × K} de `transiciones.csv` llevada a los usos agrupados."""
    pares = {}
    with open(ruta, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            m = pares.setdefault(r["par"], np.zeros((K, K)))
            m[USO_DE_CLASE_MALLA90[r["clase_inicio"]] - 1, USO_DE_CLASE_MALLA90[r["clase_fin"]] - 1] += float(r["ha"])
    return pares


def cuadre_transiciones(matrices, ruta=VALIDACION / "transiciones.csv"):
    if not Path(ruta).exists():
        return []
    filas = []
    for par, m90 in leer_transiciones_malla90(ruta).items():
        m = matrices.get(par)
        if m is None:
            continue
        for i in range(K):
            for j in range(K):
                if m[i, j] or m90[i, j]:
                    filas.append([par, USOS[i + 1][0], USOS[j + 1][0], _r(m[i, j]), _r(m90[i, j]),
                                  round(100 * (m[i, j] - m90[i, j]) / m90[i, j], 2) if m90[i, j] else ""])
    return filas


# ---------------------------------------------------------------- generación

def generar(carpeta=fm.CARPETA, salida=SALIDA, anios=fm.ANIOS, municipios=True, cuadre=True):
    t0 = time.time()
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    anios = list(anios)
    usos, area, dentro, meta, codigos = _leer(carpeta, anios)
    t_lectura = time.time() - t0
    total = float(area.sum())
    area_ha = {a: np.bincount(usos[a].astype(np.int64) - 1, weights=area, minlength=K) for a in anios}
    matrices = {f"{i}_{j}": matriz(usos[i], usos[j], area) for i, j in combinations(anios, 2)}
    t_matrices = time.time() - t0 - t_lectura

    presentes = sorted({c for v in codigos.values() for c in v})
    ambiguos = sorted(c for c in presentes if c in CODIGOS_AMBIGUOS_CAPA)
    datos = {
        "fuente": "MapBiomas México, Colección 1.1 (Landsat 30 m), cobertura y uso del suelo anual",
        "licencia": "CC BY 4.0", "url": "https://plataforma.mapbiomas.org/", "cita": (
            "Proyecto MapBiomas México – Colección 1.1 de la Serie Anual de Mapas de Cobertura y Uso del "
            "Suelo de México, consultado el 16-dic-2026 a través del enlace: https://plataforma.mapbiomas.org/"),
        "generado": date.today().isoformat(),
        "metodo": ("Recorte estatal a resolución nativa (0.000269°, ~30 m); cada píxel con su área en el "
                   "elipsoide WGS84. Matriz: fila = uso del año inicial, columna = uso del año final, en ha."),
        "usos": [{"id": u, "nombre": n, "codigos": list(c), "descripcion": DESCRIPCION[u]}
                 for u, (n, c) in USOS.items()],
        "anios": anios,
        "total_ha": _r(total),
        "codigos_presentes": presentes,
        "area_ha": {str(a): [_r(x) for x in area_ha[a]] for a in anios},
        "transiciones": {par: [[_c(x) for x in fila] for fila in m] for par, m in matrices.items()},
        "capas": {
            "archivo": "../capas/mapbiomas_{anio}.png", "malla": "../malla.json",
            "uso_de_valor": {str(k): v for k, v in USO_DE_VALOR_CAPA.items()},
            "exacta": not ambiguos,
            "nota": ("Las capas de la validación (malla de 90 m, píxel de 30 m más cercano al centro) se "
                     "llevan a uso con uso_de_valor; sirven para pintar. Los totales salen de transiciones."),
        },
    }
    if ambiguos:
        datos["capas"]["aviso"] = f"códigos {ambiguos} presentes: el valor 11 de la capa no es solo Pastizal"

    filas = []
    for par, m in matrices.items():
        for i in range(K):
            for j in range(K):
                if m[i, j]:
                    filas.append([par, USOS[i + 1][0], USOS[j + 1][0], _r(m[i, j])])
    _escribir(salida / "transiciones_uso.csv", ["par", "uso_inicio", "uso_fin", "ha"], filas)

    if municipios:
        t1 = time.time()
        nombres, mun = municipios_nativos(meta, dentro)
        pares = [(a, b) for a, b in zip(anios[:-1], anios[1:])] + [(anios[0], anios[-1])]
        ha = {}
        for a, b in pares:
            m = matriz_por_unidad(usos[a], usos[b], area, mun, len(nombres))
            ha[f"{a}_{b}"] = {nombre: [_c(x) for x in m[k].ravel()] for k, nombre in enumerate(nombres, start=1)}
            fuera = float(m[0].sum())
        (salida / "transiciones_uso_municipios.json").write_text(json.dumps(
            {"pares": list(ha), "municipios": nombres, "fuente_limites": "municipios_edomex.gpkg (NOM_MUN)",
             "fuera_de_municipios_ha": _r(fuera),
             "formato": ("ha[par][municipio] = matriz de K × K usos aplanada por filas: el valor "
                         "(uso_inicio − 1) × K + (uso_fin − 1); K y los usos, en transiciones_uso.json"),
             "K": K, "ha": ha}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        datos["municipios"] = {"archivo": "transiciones_uso_municipios.json", "pares": list(ha),
                               "fuera_de_municipios_ha": _r(fuera)}
        datos["segundos_municipios"] = round(time.time() - t1, 1)

    if cuadre:
        _escribir(salida / "cuadre_areas.csv", ["anio", "uso", "ha_matriz", "ha_plataforma", "dif_pct"],
                  cuadre_areas(area_ha))
        _escribir(salida / "cuadre_transiciones_malla90.csv",
                  ["par", "uso_inicio", "uso_fin", "ha_matriz", "ha_malla90", "dif_pct"],
                  cuadre_transiciones(matrices))
    datos["segundos_lectura"] = round(t_lectura, 1)
    datos["segundos_matrices"] = round(t_matrices, 1)
    datos["segundos_total"] = round(time.time() - t0, 1)
    (salida / "transiciones_uso.json").write_text(
        json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return datos


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--anios", type=int, nargs=2, default=(2010, 2025))
    p.add_argument("--carpeta", default=str(fm.CARPETA), help="recortes mapbiomas_AAAA.tif")
    p.add_argument("--salida", default=str(SALIDA))
    p.add_argument("--sin-municipios", action="store_true")
    a = p.parse_args()
    d = generar(a.carpeta, a.salida, range(a.anios[0], a.anios[1] + 1), not a.sin_municipios)
    print(json.dumps({k: d[k] for k in ("total_ha", "codigos_presentes", "segundos_lectura",
                                        "segundos_matrices", "segundos_total")}, ensure_ascii=False))
    print("capas exactas:", d["capas"]["exacta"])


if __name__ == "__main__":
    main()
