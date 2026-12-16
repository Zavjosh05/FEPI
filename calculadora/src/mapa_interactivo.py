#!/usr/bin/env python3
"""
Página HTML interactiva con los resultados de una o varias corridas
===================================================================

Arma la página para explorar el balance de masa forestal, de dos formas que comparten la misma
plantilla, el mismo código de la página y los mismos datos:

  - `--salida ARCHIVO.html`: un solo archivo (sin servidor) con todos los datos dentro;
  - `--sitio CARPETA` (desde 0.8.0): un sitio estático, listo para GitHub Pages, con la página sin
    datos (`index.html`) y los datos en archivos separados que la página pide con `fetch` solo al
    consultarlos:

        datos/indice.json                  lo mínimo para arrancar (años, comparaciones, totales
                                           estatales por año, umbral, validación)
        datos/municipios.topojson          municipios y contorno estatal, EPSG:32614
        datos/anios/AAAA.json              cifras del año por municipio y tipo de bosque
        datos/tendencias.json              tendencia de la serie por municipio y tipo
        datos/comparaciones/<id>.json      una comparación entre dos años
        datos/incendios/<id>.json          los incendios de esa comparación, con su ubicación y fecha
                                           (HU-7.3; solo se piden al consultar la capa o la tabla)
        datos/cuadriculas/*.png            cuadrícula de 90 m (clase x paso en gris)

La página tiene:

  - la evolución del bosque del Estado año con año (CF-DEV-01 de las Tablas v12), siempre a la vista;
  - modo "Comparar años" (Desde → Hasta): el ráster de cambio (con capas que se prenden y apagan),
    el cambio neto por unidad en porcentaje o el año de pérdida; cifras, detalle y tabla de la
    comparación elegida;
  - modo "Un año" (CF-DEV-10, si hay una serie): el bosque de ese año en el mapa, sus cifras, su
    cambio desde el año anterior y la tendencia, con tabla por municipio y por tipo de bosque;
  - capa del año de pérdida (CF-DEV-12) y, en el detalle de cada municipio, su serie y su tendencia
    (CF-DEV-08);
  - sección "Alcances" (CF-DEV-14): qué mide, dónde, cuándo, con qué fuentes y qué no puede afirmar.

Cada carpeta puede traer una comparación (`correr`) o varias (`serie`: una por par de años, más
serie_*.csv, tendencia_*.csv, bosque_por_anio.tif y anio_perdida.tif). Si dos carpetas traen el mismo
par de años y la misma temporada, gana el método oficial (Sentinel-2 10 m) sobre la serie rápida y,
entre iguales, la serie sobre la corrida directa (C-26). Puede haber dos series: la rápida (la más
larga, principal: evolución, tendencia y año de pérdida) y la oficial, que da las cifras de sus años
en «Un año»; además, series rápidas más cortas que solo aportan sus comparaciones (C-35: la corrida con
--incendios, que gana a la principal en sus pares y debe tener su mismo bosque, ±0.5 ha por unidad); la evolución no mezcla métodos y muestra los puntos oficiales aparte. Todas deben ser de la misma zona (mismo
--aoi), para que sus rásters coincidan. Solo las librerías D3 y TopoJSON se cargan de internet
(cdnjs).

Uso (desde la raíz del repositorio):
    python src/mapa_interactivo.py resultados/edomex_serie_2010_2025_rapida resultados/edomex_serie_2023_2025 \
        resultados/edomex_2025_2026_sepoct --unidades datos/edomex/municipios_edomex.gpkg --campo-unidad NOM_MUN \
        --titulo "Estado de México" --validacion resultados/validacion_hansen \
        --salida ../docs/mapa_edomex.html --sitio ../docs/calculadora

Con --fragmento escribe el archivo único sin <html>/<head>/<body>, para publicarlo como Artifact.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import math
import re
import shutil
import sys
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa_cambio import leer_cambio_agregado  # noqa: E402
from prototipo_masa_forestal import (  # noqa: E402
    CLASES_AGRICOLA,
    CLASES_FORESTALES,
    CLASES_PECUARIO,
    CLASES_URBANO,
    DESTINOS,
    TIPOS_ORDEN,
    clase_destino,
    metadatos_fuentes_anios,
    tipo_bosque,
)

VERSION_DATOS = 1  # forma de los archivos de datos/ (subirla si cambia)
BOSQUE_MINIMO_HA = 500
CAMPOS = {"bosque_base_ha": "base", "perdida_incendio_ha": "inc", "otras_perdidas_ha": "otras",
          "ganancia_ha": "gan", "bosque_afectado_por_fuego_ha": "afect", "bosque_actual_ha": "actual",
          "cambio_neto_ha": "neto"}
IC = {v: i for i, v in enumerate(CAMPOS.values())}
# Desglose por tipo de bosque (tipo_bosque_<base>_<actual>.csv, desde 0.6.0)
CAMPOS_TIPO = {"bosque_base_ha": "base", "perdida_incendio_ha": "inc", "otras_perdidas_ha": "otras",
               "ganancia_ha": "gan", "bosque_actual_ha": "actual", "cambio_neto_ha": "neto"}
# Serie (serie_*.csv, desde 0.7.0): por año
CAMPOS_SERIE = {"zona_forestal_ha": "zona", "bosque_ha": "bosque", "perdida_incendio_ha": "inc",
                "otras_perdidas_ha": "otras", "ganancia_ha": "gan", "cambio_neto_ha": "neto"}
TODOS = "Todos"
TOTAL = "Total"  # unidad del total estatal en tendencia_*.csv
# Clases del bosque de un año en la malla reducida: parte de la celda con bosque
CORTES_DENSIDAD = [0.25, 0.5, 0.75]
PASO_CLASES, PASO_PERDIDA = 50, 25
# Incendios (HU-7.3): último año con capa de CONAFOR si no se puede leer el GeoPackage, y campos de la lista
ULTIMO_ANIO_CONAFOR = 2024
CAMPOS_INCENDIO = ["clave", "fecha", "municipio", "municipio_conafor", "lon", "lat", "px", "py",
                   "poligono_ha", "quemado_ha", "en_bosque_ha", "perdido_ha"]

# Capas de referencia de INEGI Uso de Suelo y Vegetación Serie VII (carga diferida)
FUENTE_USV_SERIE_VII = "INEGI Uso de Suelo y Vegetación Serie VII (2021)"
PALETA_TIPO_BOSQUE = [
    (0, 0, 0, 0),          # 0: fuera de zona forestal
    (27, 94, 32, 215),     # 1: Coníferas (#1b5e20)
    (102, 187, 106, 215),  # 2: Encino (#66bb6a)
    (0, 137, 123, 215),    # 3: Mesófilo (#00897b)
    (192, 202, 51, 215),   # 4: Selva baja caducifolia (#c0ca33)
    (212, 160, 86, 215),   # 5: Zonas semiáridas (#d4a056)
    (141, 110, 99, 215),   # 6: Otro (#8d6e63)
]
CLASES_TIPO_BOSQUE = [
    {"id": 1, "nombre": "Coníferas", "color": "#1b5e20", "rgb": [27, 94, 32]},
    {"id": 2, "nombre": "Encino", "color": "#66bb6a", "rgb": [102, 187, 106]},
    {"id": 3, "nombre": "Mesófilo", "color": "#00897b", "rgb": [0, 137, 123]},
    {"id": 4, "nombre": "Selva baja caducifolia", "color": "#c0ca33", "rgb": [192, 202, 51]},
    {"id": 5, "nombre": "Zonas semiáridas", "color": "#d4a056", "rgb": [212, 160, 86]},
    {"id": 6, "nombre": "Otro", "color": "#8d6e63", "rgb": [141, 110, 99]},
]
PALETA_USO_SUELO = [
    (0, 0, 0, 0),          # 0: fuera del estado
    (46, 125, 50, 210),    # 1: Zona forestal (#2e7d32)
    (233, 196, 106, 210),  # 2: Agrícola (#e9c46a)
    (244, 162, 97, 210),   # 3: Pecuario (#f4a261)
    (231, 111, 81, 210),   # 4: Urbano (#e76f51)
    (158, 157, 36, 210),   # 5: Vegetación secundaria fuera de la zona (#9e9d24)
    (58, 134, 200, 210),   # 6: Cuerpos de agua (#3a86c8)
    (141, 153, 174, 210),  # 7: Otra vegetación no forestal (#8d99ae)
    (188, 170, 164, 210),  # 8: Sin vegetación aparente (#bcaaa4)
]
# Clases del mapa «Uso de suelo (Serie VII)». Desde la revisión del 14-dic-2026 el antiguo «Otro uso»
# se separa en vegetación secundaria (VSa/ y VSh/, fuera de la zona forestal), agua, otra vegetación
# no forestal y sin vegetación (observaciones 29 y 30).
CLASES_USO_SUELO = [
    {"id": 1, "nombre": "Zona forestal", "color": "#2e7d32", "rgb": [46, 125, 50]},
    {"id": 2, "nombre": "Agrícola", "color": "#e9c46a", "rgb": [233, 196, 106]},
    {"id": 3, "nombre": "Pecuario", "color": "#f4a261", "rgb": [244, 162, 97]},
    {"id": 4, "nombre": "Urbano", "color": "#e76f51", "rgb": [231, 111, 81]},
    {"id": 5, "nombre": "Vegetación secundaria", "color": "#9e9d24", "rgb": [158, 157, 36]},
    {"id": 6, "nombre": "Cuerpos de agua", "color": "#3a86c8", "rgb": [58, 134, 200]},
    {"id": 7, "nombre": "Otra vegetación no forestal", "color": "#8d99ae", "rgb": [141, 153, 174]},
    {"id": 8, "nombre": "Sin vegetación aparente", "color": "#bcaaa4", "rgb": [188, 170, 164]},
]
PALETA_ZONA_OFICIAL = [
    (0, 0, 0, 0),          # 0: fuera del polígono forestal ampliado
    (27, 94, 32, 215),     # 1: Zona arbolada (#1b5e20)
    (102, 187, 106, 215),  # 2: Vegetación secundaria arbustiva (#66bb6a)
    (158, 157, 36, 215),   # 3: Vegetación secundaria herbácea (#9e9d24)
    (0, 137, 123, 215),    # 4: Pradera, tular y pastizal halófilo (#00897b)
    (212, 160, 86, 215),   # 5: Pastizal inducido y cultivado (#d4a056)
]
CLASES_ZONA_OFICIAL = [
    {"id": 1, "nombre": "Zona arbolada (bosques, selva baja y matorral)", "color": "#1b5e20", "rgb": [27, 94, 32]},
    {"id": 2, "nombre": "Vegetación secundaria arbustiva", "color": "#66bb6a", "rgb": [102, 187, 106]},
    {"id": 3, "nombre": "Vegetación secundaria herbácea", "color": "#9e9d24", "rgb": [158, 157, 36]},
    {"id": 4, "nombre": "Pradera, tular y pastizal halófilo", "color": "#00897b", "rgb": [0, 137, 123]},
    {"id": 5, "nombre": "Pastizal inducido y cultivado", "color": "#d4a056", "rgb": [212, 160, 86]},
]


def grupo_zona_oficial(clave: str) -> int:
    c = str(clave or "").strip()
    if re.search(CLASES_FORESTALES, c):
        return 1
    if c.startswith("VSa/"):
        return 2
    if c.startswith("VSh/"):
        return 3
    if c in ("PH", "VW", "VT", "VHH"):
        return 4
    if c in ("PI", "PC"):
        return 5
    return 0
# Desglose del resumen (estado y municipios): (clave, nombre, clase del mapa, color). La zona forestal
# se parte en con copa (bosque NDVI del año) y sin copa; «sin_clave» son huecos de la Serie VII.
RESUMEN_USO = [
    ("zona_con_copa", "Zona forestal con copa", 1, "#2e7d32"),
    ("zona_sin_copa", "Zona forestal sin copa", 1, "#a5d6a7"),
    ("agricola", "Agrícola", 2, "#e9c46a"),
    ("pecuario", "Pecuario", 3, "#f4a261"),
    ("urbano", "Urbano", 4, "#e76f51"),
    ("veg_secundaria", "Vegetación secundaria (fuera de la zona forestal)", 5, "#9e9d24"),
    ("agua", "Cuerpos de agua", 6, "#3a86c8"),
    ("otra_vegetacion", "Otra vegetación no forestal", 7, "#8d99ae"),
    ("sin_vegetacion", "Sin vegetación aparente", 8, "#bcaaa4"),
    ("sin_clave", "Sin clave de la Serie VII", 0, "#d9d9d9"),
]
# Superficie forestal oficial del Estado según PROBOSQUE (fuente secundaria), para explicar por qué
# no coincide con la zona que mide la calculadora (C-26, pedido de Joshua del 15-dic-2026)
SUPERFICIE_FORESTAL_PROBOSQUE = {
    "ha": 1_065_367, "pct_territorio": 47.1, "anio": 2021,
    "fuente": "PROBOSQUE 2021, citado en la revista Quivera (UAEMex)",
    "url": "https://quivera.uaemex.mx/article/download/19556/14504/",
    "tipo": "cifra de PROBOSQUE, fuente secundaria",
    "veg_secundaria_arbustiva_herbacea_ha": 258_629,
}
# Zona «superficie forestal INEGI ampliada» (C-31): serie rápida 2010-2025 con toda la vegetación forestal de la
# Serie VII más el pastizal inducido y el cultivado. Va aparte: nunca entra en las comparaciones de la página.
ZONA_AMPLIADA = Path(__file__).resolve().parents[1] / "resultados" / "edomex_serie_2010_2025_zona_ampliada"
ZONA_AMPLIADA_GRUPOS = [  # (grupo, expresión de sus claves) para explicar qué se suma; la zona es la expresión de la corrida
    ("Bosques (B*)", r"^B"), ("Selva baja caducifolia (S*)", r"^S"), ("Matorrales (M*)", r"^M"),
    ("Vegetación secundaria arbórea (VSA/)", r"^VSA/"), ("Vegetación secundaria arbustiva (VSa/)", r"^VSa/"),
    ("Vegetación secundaria herbácea (VSh/)", r"^VSh/"),
    ("Pastizal halófilo, pradera de alta montaña, tular y vegetación halófila hidrófila (PH, VW, VT, VHH)",
     r"^(PH|VW|VT|VHH)$"),
    ("Pastizal inducido y cultivado (PI, PC; hipótesis)", r"^(PI|PC)$")]
# MapBiomas México (C-28 y C-30): superficie forestal oficial de la plataforma por año, estado y municipio
MAPBIOMAS = Path(__file__).resolve().parents[1] / "resultados" / "validacion_mapbiomas"
MAPBIOMAS_TIPOS = [("templado", "Bosque templado", "bosque_templado_ha"),
                   ("seco", "Bosque tropical seco", "bosque_tropical_seco_ha"),
                   ("humedo", "Bosque tropical húmedo", "bosque_tropical_humedo_ha"),
                   ("manglar", "Manglar", "manglar_ha")]
# Capa del mapa: valor del PNG (malla.json) -> grupo de la leyenda. El bosque va por tipo; lo demás, agrupado
MAPBIOMAS_GRUPOS = [  # (clave, nombre, valores del PNG, token de color)
    ("templado", "Bosque templado", [12], "--mb-templado"),
    ("seco", "Bosque tropical seco", [13], "--mb-seco"),
    ("humedo", "Bosque tropical húmedo, manglar y otro bosque", [14, 15, 16], "--mb-humedo"),
    ("pastizal", "Pastizal y matorral", [11], "--mb-pastizal"),
    ("cultivos", "Cultivos", [5], "--mb-cultivos"),
    ("construida", "Zona construida", [7], "--mb-construida"),
    ("agua", "Agua", [1], "--mb-agua"),
    ("otra", "Otras (plantación forestal, vegetación inundada, suelo desnudo, nieve)", [2, 4, 8, 9], "--mb-otra"),
    ("no_observado", "No observado", [10], "--mb-sin"),
]
MAPBIOMAS_CITA = ("Proyecto MapBiomas México – Colección 1.1 de la Serie Anual de Mapas de Cobertura y Uso del "
                  "Suelo de México, consultado el 16-dic-2026 a través del enlace: https://plataforma.mapbiomas.org/")
TENDENCIA_BASE_MIN_HA = 50  # con menos bosque el primer año, la tendencia no se da en %/año
COPA_HANSEN_MIN = 30        # % de copa en 2000 para contar bosque en Hansen GFC (referencia en Alcances)


def grupo_uso(clave) -> int:
    """Clase del mapa de uso de suelo (1..8) de una clave de la Serie VII; 0 si no tiene clave."""
    c = "" if clave is None else str(clave)
    if not c:
        return 0
    if re.match(CLASES_FORESTALES, c):
        return 1
    k = clase_destino(c, CLASES_AGRICOLA, CLASES_PECUARIO, CLASES_URBANO)
    if k < 4:
        return k + 1
    if re.match(r"^VS[ah]/", c):
        return 5
    if c == "H2O":
        return 6
    if re.match(r"^(DV|ADV)$", c):
        return 8
    return 7


def contar_uso(grupo, unidad, bits, n_unidades, n_anios):
    """Píxeles por unidad, año y clase de RESUMEN_USO. `grupo` (0..8, ver grupo_uso), `unidad`
    (0 fuera, 1..n) y `bits` (bit t = bosque el año t; None sin serie) son arreglos del mismo tamaño.
    Regresa un arreglo (n_unidades + 1, max(n_anios, 1), len(RESUMEN_USO)); la fila 0 es lo de fuera."""
    k = len(RESUMEN_USO)
    g = np.asarray(grupo, dtype=np.int64).ravel()
    u = np.asarray(unidad, dtype=np.int64).ravel()
    base = np.where(g == 0, k - 1, g)  # 2..8 quedan igual; 1 se decide con el bit; 0 = sin clave
    bits_arr = None if bits is None else np.asarray(bits, dtype=np.uint16).ravel()
    salida = []
    for t in range(max(n_anios, 1)):
        clase = base.copy()
        if bits_arr is not None:
            con = ((bits_arr >> np.uint16(t)) & np.uint16(1)).astype(bool)
            clase[g == 1] = np.where(con[g == 1], 0, 1)
        else:
            clase[g == 1] = 1  # sin serie no se sabe la copa: toda la zona va como «sin copa»
        salida.append(np.bincount(u * k + clase, minlength=(n_unidades + 1) * k).reshape(n_unidades + 1, k))
    return np.stack(salida, axis=1)


def superficie_geodesica_ha(ruta) -> float | None:
    """Área sobre el elipsoide WGS84 (ha) de la unión de los polígonos de `ruta`, o None si no existe."""
    if not ruta or not Path(ruta).exists():
        return None
    import geopandas as gpd
    from pyproj import Geod
    g = gpd.read_file(ruta).to_crs(4326).union_all()
    return abs(Geod(ellps="WGS84").geometry_area_perimeter(g)[0]) / 10_000


def _tipos(carpeta, clave):
    """{"filas": {unidad: {tipo: [cifras]}}, "tot": {tipo: [cifras]}} o None si la corrida no lo tiene."""
    ruta = Path(carpeta) / f"tipo_bosque_{clave}.csv"
    if not ruta.exists():
        return None
    t = pd.read_csv(ruta)
    filas = {}
    for _, r in t.iterrows():
        filas.setdefault(str(r["unidad"]), {})[r["tipo_bosque"]] = [round(float(r[c]), 2) for c in CAMPOS_TIPO]
    tot = t.groupby("tipo_bosque")[list(CAMPOS_TIPO)].sum()
    tot = {tipo: [round(float(v), 2) for v in tot.loc[tipo]] for tipo in TIPOS_ORDEN if tipo in tot.index}
    return {"filas": filas, "tot": tot}


def _png_clases(arr, paso=PASO_CLASES) -> bytes:
    """Ráster de clases como PNG en escala de grises (valor x paso)."""
    from PIL import Image
    buf = io.BytesIO()
    Image.fromarray((arr * paso).astype(np.uint8), mode="L").save(buf, "PNG", optimize=True)
    return buf.getvalue()


def png_indexado(arr, paleta) -> bytes:
    """Ráster de índices uint8 como PNG indexado de 8 bits con paleta RGBA."""
    from PIL import Image
    img = Image.fromarray(np.asarray(arr, dtype=np.uint8), mode="P")
    rgb = [c for rgba in paleta for c in rgba[:3]]
    trns = bytes(rgba[3] for rgba in paleta)
    img.putpalette(rgb)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True, transparency=trns)
    return buf.getvalue()


def _escenas(carpeta, anio):
    log = Path(carpeta) / "correr.log"
    if not log.exists():
        return None
    m = re.search(rf"(\d+) escenas para el compuesto de {anio}", log.read_text(encoding="utf-8", errors="replace"))
    return int(m.group(1)) if m else None


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]
VENTANA_NORMAL = ["11-01", "12-31"]


def _texto_ventana(ventana):
    (m0, d0), (m1, d1) = [(int(x) for x in v.split("-")) for v in ventana]
    if ventana == VENTANA_NORMAL:
        return "de noviembre-diciembre", "nov-dic"
    return (f"del {d0} de {MESES[m0 - 1]} al {d1} de {MESES[m1 - 1]}",
            f"{MESES[m0 - 1][:3]}-{MESES[m1 - 1][:3]}")


def _incendios(carpeta, clave):
    """Incendios de la comparación: incendios_dnbr_<clave>.csv (comparaciones largas de una serie),
    o incendios_dnbr.csv filtrado por su columna periodo (desde 0.7.0), o completo (antes)."""
    carpeta = Path(carpeta)
    if (carpeta / f"incendios_dnbr_{clave}.csv").exists():
        return pd.read_csv(carpeta / f"incendios_dnbr_{clave}.csv")
    if not (carpeta / "incendios_dnbr.csv").exists():
        return None
    i = pd.read_csv(carpeta / "incendios_dnbr.csv")
    if "periodo" in i.columns:
        i = i[i["periodo"].astype(str) == clave]
    return i if len(i) else None


# Uso al que pasó el terreno perdido (HU-7.4 / CF-DEV-04): estimación por clasificación de imágenes
PASO_DESTINO = 50  # 1 agrícola, 2 pecuario, 3 urbano, 4 otro, 5 sin dato (0 no aplica)
CAMPOS_DESTINO = ["otras", "agricola", "pecuario", "urbano", "otro", "sin_dato"]
FUENTE_DESTINO = ("Clasificación de imágenes Sentinel-2 L2A del año final de cada periodo (bosque aleatorio), "
                  "entrenada con las zonas no forestales de la Serie VII de uso del suelo y vegetación de INEGI (2021)")


def _exactitud_destino(carpeta, a, b):
    """Exactitud del clasificador de destino a→b según destino_exactitud_<a>_<b>.csv, o None."""
    ruta = Path(carpeta) / f"destino_exactitud_{a}_{b}.csv"
    if not ruta.exists():
        return None
    e = pd.read_csv(ruta)
    g = e[e["clase"] == "global"].iloc[0]
    return {"anio": b, "global": _num(g["exactitud_global"], 4), "kappa": _num(g["kappa"], 4),
            "prueba": int(g["prueba"]), "entrenamiento": int(g["entrenamiento"]),
            "clases": {str(r["clase"]): [_num(r["exactitud_productor"], 4), _num(r["exactitud_usuario"], 4)]
                       for _, r in e[e["clase"] != "global"].iterrows()}}


def _clase_dominante(c):
    """Clase 1..5 más frecuente de cada celda (0 si ninguna aplica; en empate, la de menor número)."""
    cuentas = np.stack([(c == k).sum(axis=(1, 3)) for k in range(1, 6)])
    yield np.where(cuentas.max(axis=0) == 0, 0, cuentas.argmax(axis=0) + 1).astype(np.uint8)


def preparar_destino(carpeta, clave, base, actual, etiquetas_anio, f):
    """Datos de la tarjeta «A qué uso pasó el terreno perdido» de una comparación y su cuadrícula.
    Regresa (dict, png o None). Sin destino_perdidas_<clave>.csv el periodo queda «sin dato»."""
    carpeta = Path(carpeta)
    ruta = carpeta / f"destino_perdidas_{clave}.csv"
    exact = [x for x in (_exactitud_destino(carpeta, a, a + 1) for a in range(base, actual)) if x]
    if not exact:  # el preliminar de otra temporada guarda el par completo (p. ej. 2025_2026)
        x = _exactitud_destino(carpeta, base, actual)
        exact = [x] if x else []
    clasificados = {x["anio"] for x in exact}
    anios = [{"anio": a, "etiqueta": etiquetas_anio[a],
              "estado": "clasificado" if a in clasificados else "sin_dato",
              "motivo": ("" if a in clasificados else
                         "año base: no hay pérdida que clasificar" if a == base else "no se clasificó")}
             for a in range(base, actual + 1)]
    d = {"clave": clave, "campos": CAMPOS_DESTINO, "fuente": FUENTE_DESTINO, "anios": anios,
         "exactitud": exact, "anio_imagenes": sorted(clasificados), "serie_inegi": 2021}
    if not ruta.exists():
        return {**d, "estado": "sin_datos", "filas": {}, "total": None}, None
    t = pd.read_csv(ruta)
    cols = ["otras_perdidas_ha", "agricola_ha", "pecuario_ha", "urbano_ha", "otro_ha", "sin_dato_ha"]
    d["filas"] = {str(r["unidad"]): [_num(r[c]) for c in cols] for _, r in t.iterrows()}
    d["total"] = [round(float(t[c].sum()), 2) for c in cols]
    d["estado"] = "completo"
    tif = carpeta / f"destino_{clave}.tif"
    png = _png_clases(leer_por_celdas(tif, f, _clase_dominante)[0], paso=PASO_DESTINO)         if tif.exists() else None
    return d, png


def preparar_periodo(carpeta, clave, ancho_px):
    """Una comparación entre dos años. Las claves que empiezan con "_" no van a la página."""
    carpeta = Path(carpeta)
    base, actual = (int(x) for x in clave.split("_"))
    bal = pd.read_csv(carpeta / f"balance_{clave}.csv")
    ruta_corrida = carpeta / f"corrida_{clave}.json"
    corrida = json.loads(ruta_corrida.read_text(encoding="utf-8")) if ruta_corrida.exists() else {}
    ventana = corrida.get("ventana", VENTANA_NORMAL)
    preliminar = ventana != VENTANA_NORMAL
    meses, meses_corto = _texto_ventana(ventana)
    escenas = corrida.get("escenas")
    escenas = [escenas.get(str(base)), escenas.get(str(actual))] if escenas else \
        [_escenas(carpeta, base), _escenas(carpeta, actual)]
    png_listo = carpeta / "cuadriculas" / f"cambio_{clave}.png"
    if not (carpeta / f"cambio_{clave}.tif").exists() and png_listo.exists():
        # Pares entre fuentes (C-38): la cuadrícula ya viene reducida (misma malla y mismo PNG que la página);
        # la georreferencia se toma de la serie principal en unir_comparaciones
        from PIL import Image
        cambio = np.asarray(Image.open(png_listo)) // PASO_CLASES
        pares = json.loads((carpeta / "pares.json").read_text(encoding="utf-8")) if (carpeta / "pares.json").exists() else {}
        f, limites, crs = int(pares.get("factor_cuadricula", 0)) or None, None, None
    else:
        cambio, f, limites, crs = leer_cambio_agregado(carpeta / f"cambio_{clave}.tif", ancho_px)
    tot = {CAMPOS[c]: round(float(bal[c].sum()), 2) for c in CAMPOS}
    filas = {str(r["unidad"]): [round(float(r[c]), 2) for c in CAMPOS] for _, r in bal.iterrows()}

    inc = {"n": 0}
    notas = []
    if preliminar:
        notas.append(f"Preliminar: compara {meses} de {base} con lo mismo de {actual}, las imágenes más "
                     f"recientes que hay. Es otra temporada que la de los balances anuales (noviembre-"
                     f"diciembre) y usa su propio umbral de NDVI, así que sus hectáreas no se suman ni se "
                     f"comparan con las de esos balances. Sirve para ver dónde cambió el bosque en el último año.")
    i = _incendios(carpeta, clave)
    if i is not None:
        anios = pd.to_datetime(i["fecha_inicio"], errors="coerce").dt.year
        inc = {"n": int(len(i)), "poligono": round(float(i["poligono_ha"].sum())),
               "quemado": round(float(i["quemado_dnbr_ha"].sum())),
               "en_bosque": round(float(i["quemado_en_bosque_ha"].sum())),
               "perdido": round(float(i["perdido_al_cierre_ha"].sum()))}
        if (anios == actual).sum() == 0:
            notas.append(f"No hay polígonos de incendios de {actual} en la capa utilizada. La pérdida "
                         f"por incendio no incluye lo que se quemó en {actual}; eso quedó dentro de "
                         f"“otras pérdidas”.")
    else:
        notas.append("El mapa no incluye polígonos de incendios de CONAFOR para este periodo, así "
                     "que toda la pérdida aparece como “otras pérdidas”.")
    sufijo = f" ({meses_corto})" if preliminar else ""
    # Identificador de archivo: el par de años, y la ventana si no es la de nov-dic (para que un
    # preliminar no choque con el balance anual del mismo par)
    ident = clave if not preliminar else f"{clave}_{ventana[0].replace('-', '')}_{ventana[1].replace('-', '')}"
    tipos = _tipos(carpeta, clave)
    etq_anio = {a: (f"{a} ({meses_corto})" if preliminar else str(a)) for a in range(base, actual + 1)}
    destino, png_destino = preparar_destino(carpeta, clave, base, actual, etq_anio, f)
    return {"id": ident, "clave": clave, "base": base, "actual": actual, "preliminar": preliminar,
            "serie": bool(corrida.get("serie")),
            "etiqueta": f"{base} → {actual}", "meses": meses,
            "base_txt": f"{meses_corto} {base}" if preliminar else str(base),
            "actual_txt": f"{meses_corto} {actual}" if preliminar else str(actual),
            "corto": f"{str(base)[2:]}→{str(actual)[2:]}{'*' if preliminar else ''}", "sufijo": sufijo,
            "umbral": round(float(bal["umbral_ndvi"].iloc[0]), 2), "escenas": escenas,
            "fuego_incompleto": any("incendios" in n for n in notas), "tiene_tipos": tipos is not None,
            "tot": tot, "filas": filas, "incendios": inc, "notas": notas, "tipos": tipos,
            "base_ha": tot["base"], "actual_ha": tot["actual"],
            "comparable": corrida.get("comparable", True), "cambio_fuente": corrida.get("cambio_fuente", []),
            "entre_fuentes": bool(corrida.get("entre_fuentes")) or corrida.get("comparable", True) is False,
            "destino_estado": destino["estado"], "_destino": destino, "_png_destino": png_destino,
            "_png": _png_clases(cambio), "_malla": (cambio.shape, f, limites, crs), "_ventana": ventana, "_inc": i}


# Campos de una comparación que van en el índice (los demás van en su archivo)
LIGEROS = ["id", "clave", "base", "actual", "preliminar", "serie", "etiqueta", "meses", "base_txt",
           "actual_txt", "corto", "sufijo", "umbral", "escenas", "fuego_incompleto", "tiene_tipos",
           "anios_sin_capa", "incendios_estado", "destino_estado", "base_ha", "actual_ha",
           "metodo", "fuentes", "comparable", "cambio_fuente", "entre_fuentes", "incendios_motivo", "carpeta"]
PESADOS = ["tot", "filas", "incendios", "notas", "tipos"]


def leer_por_celdas(ruta, f, funcion, capas=1):
    """Reduce un ráster entero (uint8 o uint16) a celdas de f x f píxeles con `funcion(celdas)`
    (celdas de forma (filas, f, columnas, f)), que regresa `capas` arreglos uint8 (filas, columnas).
    Lee por franjas."""
    import rasterio
    from rasterio.windows import Window
    with rasterio.open(ruta) as src:
        alto, ancho = src.height, src.width
        h, w = math.ceil(alto / f), math.ceil(ancho / f)
        salida = [np.zeros((h, w), dtype=np.uint8) for _ in range(capas)]
        paso = f * max(1, 4096 // f)
        for r0 in range(0, alto, paso):
            r1 = min(r0 + paso, alto)
            a = src.read(1, window=Window(0, r0, ancho, r1 - r0))
            filas = math.ceil((r1 - r0) / f)
            a = np.pad(a, ((0, filas * f - (r1 - r0)), (0, w * f - ancho)))
            for k, v in enumerate(funcion(a.reshape(filas, f, w, f))):
                salida[k][r0 // f:r0 // f + filas] = v
    return salida


def _num(v, nd=2):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else round(float(v), nd)


def meta_serie(carpeta):
    """serie_*.json de una carpeta de serie, o None si la carpeta es de una corrida directa."""
    rutas = sorted(Path(carpeta).glob("serie_*.json"))
    return json.loads(rutas[0].read_text(encoding="utf-8")) if rutas else None


def es_rapida(meta):
    """La serie rápida (C-23: Landsat 2010-2016 y mosaico Q4 de Sentinel-2) cede ante la oficial."""
    return bool(meta) and str(meta.get("fuentes") or "estandar").lower() == "rapidas"


def fuentes_de(meta, anios=None):
    """Sensor, resolución y calidad de cada año de una carpeta: lo guardado en serie_*.json, o lo
    que corresponde a su juego de fuentes (una corrida directa usa las estándar: Sentinel-2 10 m)."""
    anios = anios if anios is not None else [int(x) for x in (meta or {}).get("anios", [])]
    calc = metadatos_fuentes_anios(anios, (meta or {}).get("fuentes"))
    guardado = (meta or {}).get("fuentes_anios") or {}
    return {k: {**v, **guardado.get(k, {})} for k, v in calc.items()}


def gana(nuevo, previo):
    """Regla de unión (C-26) para dos comparaciones del mismo par y temporada: gana el método oficial
    (Sentinel-2 a 10 m, con incendios y destino) sobre la serie rápida; entre dos rápidas, la que midió
    los incendios (C-35: la serie rápida corrida con --incendios); entre iguales, la serie sobre una
    corrida directa. Una comparación sale siempre de una sola carpeta."""
    rango = lambda x: (not x.get("_solo_llena"),  # noqa: E731  (C-38: los pares entre fuentes solo llenan huecos)
                       x["metodo"] != "rapida",
                       x["metodo"] == "rapida" and bool(x.get("incendios_medidos")),
                       bool(x["serie"]))
    return rango(nuevo) > rango(previo)


# Cuadre del bosque de una serie rápida complementaria con la principal (C-35), por unidad y en ha
TOLERANCIA_CUADRE_HA = 0.5


def cuadre_complementaria(principal, complementaria, nombre):
    """Comprueba que una serie rápida complementaria (más corta, p. ej. corrida con --incendios) tenga el
    mismo bosque que la principal: para cada par suyo, el bosque base y el actual de cada unidad contra el
    de ese año en la principal (de cualquier par de la principal que lo tenga). `principal` y
    `complementaria` son listas de comparaciones (preparar_periodo) de la temporada normal. Regresa la
    lista de pares comprobados; si algo difiere más de TOLERANCIA_CUADRE_HA, termina con un mensaje."""
    ref = {}
    for pp in principal:
        for anio, k in ((pp["base"], "base"), (pp["actual"], "actual")):
            ref.setdefault(anio, {u: f[IC[k]] for u, f in pp["filas"].items()})
    comprobados, errores = [], []
    for pp in complementaria:
        for anio, k in ((pp["base"], "base"), (pp["actual"], "actual")):
            if anio not in ref:
                errores.append(f"{pp['clave']}: la serie principal no tiene el año {anio}")
                continue
            for u, f in pp["filas"].items():
                r = ref[anio].get(u)
                if r is None or abs(f[IC[k]] - r) > TOLERANCIA_CUADRE_HA:
                    errores.append(f"{pp['clave']}, {u}, bosque {anio}: {f[IC[k]]} contra {r} de la principal")
        comprobados.append(pp["clave"])
    if errores:
        sys.exit(f"La serie {nombre} no cuadra con la serie rápida principal (tolerancia "
                 f"{TOLERANCIA_CUADRE_HA} ha por unidad; {len(errores)} diferencia(s)): " + "; ".join(errores[:5]))
    return comprobados


def preparar_serie(carpeta, f):
    """Datos del modo "Un año", de la evolución y de la capa del año de pérdida.

    Regresa (ligero, anios, tendencias, pngs): `ligero` va en el índice (totales estatales por año);
    `anios[t]` es el archivo de cada año; `pngs` las cuadrículas {nombre: bytes}."""
    carpeta = Path(carpeta)
    ruta = sorted(carpeta.glob("serie_*.csv"))[0]
    cola = ruta.stem.removeprefix("serie_")
    s = pd.read_csv(ruta)
    meta = json.loads((carpeta / f"serie_{cola}.json").read_text(encoding="utf-8"))
    tend = pd.read_csv(carpeta / f"tendencia_{cola}.csv")
    anios = [int(x) for x in meta["anios"]]
    N = len(anios)
    escenas = [meta["escenas"].get(str(a)) for a in anios]
    hay_sin_enc = "bosque_sin_encadenar_ha" in s.columns

    # Un archivo por año. Cada uno trae las mismas unidades y tipos (con None si el tipo no tiene
    # cifras ese año), para que la página pueda armar la serie de cualquier unidad.
    por_anio = [{"anio": a, "t": t, "campos": list(CAMPOS_SERIE.values()), "destinos": DESTINOS,
                 "escenas": escenas[t], "filas": {}, "destino": {}, "sin_encadenar": {}} for t, a in enumerate(anios)]
    for (u, tipo), g in s.groupby(["unidad", "tipo_bosque"], sort=False):
        g = g.set_index("anio").reindex(anios)
        for t, (_, r) in enumerate(g.iterrows()):
            por_anio[t]["filas"].setdefault(str(u), {})[tipo] = [_num(r[c]) for c in CAMPOS_SERIE]
            if tipo == TODOS:
                por_anio[t]["destino"][str(u)] = [_num(r[f"{d}_ha"]) for d in DESTINOS]
                if hay_sin_enc:
                    por_anio[t]["sin_encadenar"][str(u)] = _num(r["bosque_sin_encadenar_ha"])
    tot = {}
    for tipo, g in s.groupby("tipo_bosque", sort=False):
        suma = g.groupby("anio")[list(CAMPOS_SERIE)].sum(min_count=1).reindex(anios)
        tot[tipo] = [[_num(r[c], 2) for c in CAMPOS_SERIE] for _, r in suma.iterrows()]
    sd = s[s["tipo_bosque"] == TODOS].groupby("anio")[[f"{d}_ha" for d in DESTINOS]].sum(min_count=1).reindex(anios)
    destino_tot = [[_num(v, 2) for v in r] for _, r in sd.iterrows()]
    sin_enc = (s[s["tipo_bosque"] == TODOS].groupby("anio")["bosque_sin_encadenar_ha"].sum()
               .reindex(anios).round(2).tolist() if hay_sin_enc else None)
    for t in range(N):
        por_anio[t]["estado"] = {tipo: filas[t] for tipo, filas in tot.items()}
        por_anio[t]["destino_estado"] = destino_tot[t]
        por_anio[t]["sin_encadenar_estado"] = sin_enc[t] if sin_enc else None
    # Con muy poco bosque el primer año, el %/año no dice nada (Acolman: 2.7 ha → +1,244 %/año)
    base0 = s[s["anio"] == anios[0]].set_index(["unidad", "tipo_bosque"])["bosque_ha"]
    base0 = {(str(u), t): v for (u, t), v in base0.items()}
    tendencias = {}
    for _, r in tend.iterrows():
        u, tipo = str(r["unidad"]), r["tipo_bosque"]
        b0 = base0.get((u, tipo))
        poco = u != TOTAL and not (b0 is not None and b0 >= TENDENCIA_BASE_MIN_HA)
        pct = None if poco else _num(r["tendencia_pct_anio"], 3)
        tendencias.setdefault(u, {})[tipo] = [_num(r["tendencia_ha_anio"]), pct]

    # Bosque de cada año: parte de la celda con bosque, en 5 clases (0 nada, 1 <25 %, ... 4 >=75 %)
    def densidad(c):
        c_bits = c if (c.dtype != np.uint8 or N <= 8) else c.astype(np.uint16)
        uno = c_bits.dtype.type(1)
        for t in range(N):
            frac = ((c_bits >> c_bits.dtype.type(t)) & uno).mean(axis=(1, 3))
            yield np.where(frac == 0, 0, 1 + np.searchsorted(CORTES_DENSIDAD, frac, side="right")).astype(np.uint8)
    pngs = {f"bosque_{a}.png": _png_clases(arr)
            for a, arr in zip(anios, leer_por_celdas(carpeta / "bosque_por_anio.tif", f, densidad, N))}

    # Año de pérdida: el más reciente de la celda, como índice t del año (1..N-1)
    codigos = np.zeros(256, dtype=np.uint8)
    for t in range(1, N):
        codigos[anios[t] - 2000] = t
    paso_perdida = PASO_PERDIDA if (N - 1) * PASO_PERDIDA <= 255 else max(1, 255 // max(1, N - 1))

    def ultimo(c):
        yield codigos[c.max(axis=(1, 3))]
    pngs["anio_perdida.png"] = _png_clases(leer_por_celdas(carpeta / "anio_perdida.tif", f, ultimo)[0],
                                           paso=paso_perdida)
    exactitud = {k: ({"global": v.get("exactitud_global"), "kappa": v.get("kappa"),
                      "prueba": v.get("muestras_prueba")} if v else None)
                 for k, v in (meta.get("destino") or {}).items()}
    fuentes_anios = fuentes_de(meta)
    ligero = {"anios": anios, "clave": cola, "umbral": round(float(meta["umbral_ndvi"]), 2),
              "escenas": escenas, "incendios": meta.get("incendios_por_periodo"),
              "zona_ha": meta.get("zona_forestal_ha"), "clases": meta.get("clases_forestales"),
              "campos": list(CAMPOS_SERIE.values()), "tot": tot, "destino_tot": destino_tot,
              "destinos": DESTINOS, "tend_total": tendencias.get(TOTAL, {}), "sin_encadenar": sin_enc,
              "exactitud": exactitud, "paso_perdida": paso_perdida, "fecha": meta.get("fecha"),
              "fuentes_anios": fuentes_anios, "metodo": "rapida" if es_rapida(meta) else "oficial",
              "reinicios": [int(r) for r in meta.get("reinicios_cadena") or []],
              "tramos": meta.get("tramos") or [[anios[0], anios[-1]]]}
    return ligero, por_anio, tendencias, pngs


def preparar_unidades(ruta, campo, nombres, malla):
    """Municipios y contorno estatal como TopoJSON en EPSG:32614 (metros), simplificados a media
    celda sobre los arcos compartidos (sin huecos entre municipios). La página los proyecta a los
    píxeles de la cuadrícula con d3.geoIdentity, con los datos de `malla` del índice."""
    import geopandas as gpd
    import topojson as tp
    (alto, ancho), f, (izq, abajo, der, arriba), crs = malla
    tam = 10 * f  # metros por píxel de la malla reducida
    uni = gpd.read_file(ruta).to_crs(crs)
    uni = uni[uni[campo].astype(str).isin(nombres)].reset_index(drop=True)
    uni = gpd.GeoDataFrame({"nombre": uni[campo].astype(str)}, geometry=uni.geometry, crs=crs)
    estado = gpd.GeoDataFrame({"nombre": ["Estado"]}, geometry=[uni.union_all()], crs=crs)
    topo = tp.Topology([uni, estado], object_name=["municipios", "estado"], prequantize=1e5,
                       toposimplify=tam * 0.5, topology=True)
    datos = json.loads(topo.to_json())
    for obj in datos["objects"].values():
        for g in obj["geometries"]:
            g.pop("id", None)
    epsg = crs.to_epsg()
    return datos, {"crs": f"EPSG:{epsg}" if epsg else str(crs), "izq": izq, "arriba": arriba, "tam": tam}


def preparar_incendios_conafor(ruta, malla, unidades, campo, claves):
    """Ubicación de los incendios (HU-7.3): {clave: {...}} para las `claves` pedidas, y los años con capa.

    Lee el GeoPackage de CONAFOR (datos/edomex/incendios_conafor_edomex.gpkg). La ubicación es el
    centroide del polígono, en la malla de la página (px, py) y en lon/lat. El municipio es el de la
    capa de unidades con más superficie dentro del polígono (algunos incendios tocan otro estado o
    el límite); `municipio_conafor` es el que reportó CONAFOR."""
    import geopandas as gpd
    (alto, ancho), f, (izq, abajo, der, arriba), crs = malla
    tam = 10 * f
    g = gpd.read_file(ruta)
    anios = sorted(int(a) for a in g["ANIO_CAPA"].dropna().unique())
    g = g[g["CLAVEINC"].isin(set(claves))].drop_duplicates("CLAVEINC").to_crs(crs).reset_index(drop=True)
    uni = gpd.read_file(unidades).to_crs(crs)[[campo, "geometry"]]
    cruce = gpd.overlay(gpd.GeoDataFrame({"clave": g["CLAVEINC"]}, geometry=g.geometry, crs=crs), uni, how="intersection")
    cruce["area"] = cruce.geometry.area
    municipio = cruce.sort_values("area", ascending=False).drop_duplicates("clave").set_index("clave")[campo].astype(str)
    c = g.geometry.centroid
    # Sin superficie dentro de ninguna unidad (el polígono cae en el borde): la unidad más cercana al centroide
    faltan = g[~g["CLAVEINC"].isin(municipio.index)]
    if len(faltan):
        pts = gpd.GeoDataFrame({"clave": faltan["CLAVEINC"].values}, geometry=c[faltan.index].values, crs=crs)
        cerca = gpd.sjoin_nearest(pts, uni, how="left").drop_duplicates("clave").set_index("clave")[campo].astype(str)
        municipio = pd.concat([municipio, cerca])
    ll = c.to_crs(4326)
    datos = {}
    for k, r in g.iterrows():
        cl = r["CLAVEINC"]
        datos[cl] = {"municipio": municipio.get(cl), "municipio_conafor": None if pd.isna(r["MUNICIPIO"]) else str(r["MUNICIPIO"]),
                     "lon": round(float(ll.iloc[k].x), 4), "lat": round(float(ll.iloc[k].y), 4),
                     "px": round(float((c.iloc[k].x - izq) / tam), 1), "py": round(float((arriba - c.iloc[k].y) / tam), 1)}
    return datos, anios


def lista_incendios(i, ubic):
    """Filas de incendios_<periodo>.json: una por incendio con su ubicación (si se encontró)."""
    filas = []
    for _, r in i.iterrows():
        u = ubic.get(str(r["incendio"]))
        if u is None:
            continue
        filas.append([str(r["incendio"]), str(r["fecha_inicio"]), u["municipio"], u["municipio_conafor"], u["lon"], u["lat"],
                      u["px"], u["py"], round(float(r["poligono_ha"]), 2), round(float(r["quemado_dnbr_ha"]), 2),
                      round(float(r["quemado_en_bosque_ha"]), 2), round(float(r["perdido_al_cierre_ha"]), 2)])
    return filas


def _validacion(carpeta):
    """Precisión y exhaustividad contra Hansen por periodo (validacion_estatal.csv), si existe."""
    if not carpeta or not (Path(carpeta) / "validacion_estatal.csv").exists():
        return None
    v = pd.read_csv(Path(carpeta) / "validacion_estatal.csv")
    return [{"periodo": str(r["periodo"]), "precision": _num(r.get("precision"), 3),
             "exhaustividad": _num(r.get("exhaustividad"), 3)} for _, r in v.iterrows()]


def preparar_capas_usv(ruta_usv, unidades, campo_unidad, nombres, malla, campo_clase="CLAVE",
                       serie=None, hansen=None):
    """Capas de referencia de INEGI Uso de Suelo y Vegetación Serie VII sobre la malla de salida.

    Genera:
      - `tipo_bosque.png`: polígonos forestales (`CLASES_FORESTALES`) clasificados con `tipo_bosque`.
      - `uso_suelo_serie_vii.png`: las 8 clases de `CLASES_USO_SUELO` (ver `grupo_uso`).
      - `uso_suelo_serie_vii.json`: desglose de `RESUMEN_USO` en hectáreas por municipio, año y total
        estatal. Se cuenta con píxeles de 10 m en EPSG:32614, los mismos del cálculo NDVI, así que la
        zona forestal y el bosque cuadran al centavo con la serie. Con `serie` = (bosque_por_anio.tif,
        años) la zona forestal se parte en con copa y sin copa cada año.
    `hansen` = carpeta con los recortes de Hansen GFC (treecover2000 y lossyear), opcional: da la
    superficie con copa ≥ COPA_HANSEN_MIN % del primer año de la serie, como referencia.
    Regresa (png_tipo, png_uso, resumen_uso, meta_capas_usv, hansen_ref o None).
    """
    import geopandas as gpd
    import rasterio
    from rasterio.features import rasterize
    from rasterio.transform import from_bounds, from_origin
    from rasterio.windows import Window
    from rasterio.windows import transform as transform_ventana

    (alto, ancho), _f, (izq, abajo, der, arriba), crs = malla
    crs_metrico = crs if (crs is not None and crs.is_projected) else "EPSG:32614"
    tr = from_bounds(izq, abajo, der, arriba, ancho, alto)

    usv = gpd.read_file(ruta_usv).to_crs(crs_metrico)
    clave_txt = usv[campo_clase].fillna("").astype(str)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        forestal = clave_txt.str.contains(CLASES_FORESTALES, regex=True)

    indice_tipo = {t: i + 1 for i, t in enumerate(TIPOS_ORDEN)}
    pares_tipo = [
        (geom, indice_tipo[tipo_bosque(c)])
        for geom, c in zip(usv.geometry[forestal], clave_txt[forestal])
        if geom is not None and not geom.is_empty
    ]
    arr_tipo = (rasterize(pares_tipo, out_shape=(alto, ancho), transform=tr, fill=0, dtype=np.uint8)
                if pares_tipo else np.zeros((alto, ancho), dtype=np.uint8))
    png_tipo = png_indexado(arr_tipo, PALETA_TIPO_BOSQUE)

    grupos = [grupo_uso(c) for c in clave_txt]
    pares_uso = [(geom, g) for geom, g in zip(usv.geometry, grupos)
                 if g and geom is not None and not geom.is_empty]
    arr_uso = (rasterize(pares_uso, out_shape=(alto, ancho), transform=tr, fill=0, dtype=np.uint8)
               if pares_uso else np.zeros((alto, ancho), dtype=np.uint8))
    png_uso = png_indexado(arr_uso, PALETA_USO_SUELO)

    uni = gpd.read_file(unidades).to_crs(crs_metrico)
    uni = uni[uni[campo_unidad].astype(str).isin(nombres)]
    pos = {n: i + 1 for i, n in enumerate(nombres)}
    pares_uni = [(geom, pos[str(n)]) for geom, n in zip(uni.geometry, uni[campo_unidad])]

    # Malla de 10 m: la de bosque_por_anio.tif si hay serie; si no, la de la cuadrícula de la página
    ruta_bits, anios = (serie if serie else (None, []))
    src_bits = rasterio.open(ruta_bits) if ruta_bits else None
    if src_bits is not None:
        tr10, alto10, ancho10 = src_bits.transform, src_bits.height, src_bits.width
    else:
        tr10 = from_origin(izq, arriba, 10, 10)
        alto10, ancho10 = round((arriba - abajo) / 10), round((der - izq) / 10)
    # Hansen (opcional): copa en 2000 y año de pérdida, llevados a la malla de 10 m por vecino más cercano
    tc_src = ly_src = None
    anio_h = anios[0] if anios else None
    if hansen and anio_h and Path(hansen).exists():
        tc = sorted(Path(hansen).glob("*treecover2000*.tif"))
        ly = sorted(Path(hansen).glob("*lossyear*.tif"))
        if tc and ly:
            tc_src, ly_src = rasterio.open(tc[0]), rasterio.open(ly[0])
    conteo = np.zeros((len(nombres) + 1, max(len(anios), 1), len(RESUMEN_USO)), dtype=np.int64)
    copa_h = np.zeros(2, dtype=np.int64)  # [zona forestal, todo el territorio]
    paso = 1024
    for r0 in range(0, alto10, paso):
        h = min(paso, alto10 - r0)
        ventana = Window(0, r0, ancho10, h)
        trv = transform_ventana(ventana, tr10)
        g = rasterize(pares_uso, out_shape=(h, ancho10), transform=trv, fill=0, dtype=np.uint8)
        u = rasterize(pares_uni, out_shape=(h, ancho10), transform=trv, fill=0, dtype=np.uint16)
        bits = src_bits.read(1, window=ventana) if src_bits is not None else None
        conteo += contar_uso(g, u, bits, len(nombres), len(anios))
        if tc_src is not None:
            from rasterio.warp import Resampling, reproject
            copa = np.zeros((h, ancho10), dtype=np.uint8)
            perdida = np.zeros((h, ancho10), dtype=np.uint8)
            for s, d in ((tc_src, copa), (ly_src, perdida)):
                reproject(rasterio.band(s, 1), d, dst_transform=trv, dst_crs=crs_metrico, resampling=Resampling.nearest)
            bosque_h = (copa >= COPA_HANSEN_MIN) & ~((perdida >= 1) & (perdida <= anio_h - 2000)) & (u > 0)
            copa_h += [np.count_nonzero(bosque_h & (g == 1)), np.count_nonzero(bosque_h)]
    for s in (src_bits, tc_src, ly_src):
        if s is not None:
            s.close()

    ha = conteo / 100  # píxeles de 10 m → ha
    totales = ha[1:].sum(axis=0)
    claves = [c for c, *_ in RESUMEN_USO]
    # Vegetación secundaria fuera de la zona, por el tipo de bosque o selva de origen (para el texto)
    sec = [(geom, c) for geom, c, g in zip(usv.geometry, clave_txt, grupos) if g == 5]
    origen = {}
    if sec:
        sg = gpd.GeoDataFrame({"tipo": [tipo_bosque(c.split("/", 1)[1]) for _, c in sec]},
                              geometry=[x for x, _ in sec], crs=crs_metrico)
        sg = gpd.overlay(sg, gpd.GeoDataFrame(geometry=list(uni.geometry), crs=crs_metrico), how="intersection")
        area = sg.assign(a=sg.geometry.area / 10_000).groupby("tipo")["a"].sum().sort_values(ascending=False)
        origen = {str(k): round(float(v), 1) for k, v in area.items()}
    resumen_uso = {
        "fuente": FUENTE_USV_SERIE_VII,
        "metodo": "Píxeles de 10 m en EPSG:32614 (los del cálculo NDVI); la copa es el bosque NDVI de cada año.",
        "anios": [int(a) for a in anios],
        "claves": claves,
        "clases": [n for _, n, _, _ in RESUMEN_USO],
        "colores": [c for *_, c in RESUMEN_USO],
        "capa": [k for _, _, k, _ in RESUMEN_USO],
        "copa_por_anio": bool(anios),
        "totales": [[round(float(v), 2) for v in fila] for fila in totales],
        "por_mun": {n: [[round(float(v), 2) for v in fila] for fila in ha[i + 1]] for i, n in enumerate(nombres)},
        "superficie_ha": round(float(totales[0].sum()), 2),
        "veg_secundaria_por_tipo": origen,
    }
    hansen_ref = ({"anio": int(anio_h), "copa_min": COPA_HANSEN_MIN, "zona_ha": round(copa_h[0] / 100, 2),
                   "estado_ha": round(copa_h[1] / 100, 2)} if tc_src is not None else None)
    meta_capas = {
        "tipo_bosque": {
            "archivo": "cuadriculas/tipo_bosque.png",
            "clases": CLASES_TIPO_BOSQUE,
        },
        "uso_suelo": {
            "archivo": "cuadriculas/uso_suelo_serie_vii.png",
            "resumen": "uso_suelo_serie_vii.json",
            "clases": CLASES_USO_SUELO,
        },
    }
    return png_tipo, png_uso, resumen_uso, meta_capas, hansen_ref


def _orden_periodo(x, max_lapso):
    """Orden de comparaciones: lapso completo cerrado, consecutivos (1 año), otros intermedios y preliminares."""
    lapso = x["actual"] - x["base"]
    if x["preliminar"]:
        grupo = 3
    elif lapso == max_lapso and max_lapso > 1:
        grupo = 0
    elif lapso == 1:
        grupo = 1
    else:
        grupo = 2
    return (grupo, lapso, x["base"], x["actual"], x["id"])


def unir_comparaciones(carpetas, ancho_px):
    """Comparaciones de todas las carpetas, una por par y temporada según `gana` (C-26 y C-35). Regresa
    (comparaciones, carpeta de la serie principal, carpeta de la serie oficial); las series rápidas más cortas
    solo aportan sus comparaciones y deben cuadrar con la principal (`cuadre_complementaria`)."""
    periodos, series, por_carpeta = {}, [], {}
    # Pares entre fuentes de la serie rápida (C-38, pares.json de src/pares_entre_fuentes.py): van al final,
    # con las fuentes de la serie principal, y solo llenan los pares que ninguna otra carpeta tiene
    entre = [c for c in carpetas if (Path(c) / "pares.json").exists() and not list(Path(c).glob("serie_*.csv"))]
    carpetas = [c for c in carpetas if c not in entre] + entre
    meta_rapida = None
    for c in carpetas:
        claves = sorted(x.stem.removeprefix("balance_") for x in Path(c).glob("balance_*.csv"))
        if not claves:
            sys.exit(f"No hay balance_*.csv en {c}.")
        meta = meta_serie(c) if list(Path(c).glob("serie_*.csv")) else None
        if meta:
            series.append((c, meta))
            if es_rapida(meta) and (meta_rapida is None or len(meta["anios"]) > len(meta_rapida["anios"])):
                meta_rapida = meta
        solo_llena = c in entre
        if solo_llena:
            if meta_rapida is None:
                sys.exit(f"{c} trae pares entre fuentes: hace falta también la carpeta de la serie rápida.")
            meta = meta_rapida
        rapida = es_rapida(meta)
        # La carpeta midió los incendios (dNBR de los polígonos de CONAFOR) aunque algún par no tenga polígonos
        midio = (Path(c) / "incendios_dnbr.csv").exists() or any(Path(c).glob("incendios_dnbr_*.csv"))
        for clave in claves:
            pp = preparar_periodo(c, clave, ancho_px)
            pp["metodo"] = "preliminar" if pp["preliminar"] else "rapida" if rapida else "oficial"
            pp["incendios_medidos"] = midio
            pp["carpeta"] = Path(c).name
            if solo_llena:
                pp["_solo_llena"] = True
                pp["entre_fuentes"] = True
                pp["comparable"] = False
            if not pp["preliminar"]:
                por_carpeta.setdefault(c, []).append({k: pp[k] for k in ("clave", "base", "actual", "filas")})
            fa = fuentes_de(meta, [pp["base"], pp["actual"]])
            pp["fuentes"] = [fa[str(pp["base"])], fa[str(pp["actual"])]]
            llave = (clave, tuple(pp["_ventana"]))
            if llave not in periodos or gana(pp, periodos[llave]):
                periodos[llave] = pp
    # La serie principal (evolución, tendencia, año de pérdida y los años sin otra cifra) es la más
    # larga; otra serie que no sea rápida es la oficial y da las cifras de sus años en «Un año».
    series.sort(key=lambda cm: -len(cm[1]["anios"]))
    carpeta_serie = series[0][0] if series else None
    oficiales = [c for c, m in series[1:] if not es_rapida(m)]
    complementarias = [c for c, m in series[1:] if es_rapida(m)]
    if len(series) > 1 and (len(oficiales) > 1 or not es_rapida(series[0][1])):
        sys.exit("Con varias carpetas de serie, la más larga debe ser la rápida (--fuentes rapidas); puede haber "
                 "una oficial y series rápidas más cortas que solo aportan sus comparaciones (C-35).")
    carpeta_oficial = oficiales[0] if oficiales else None
    # Pares entre fuentes (C-38): misma malla que la principal (su PNG ya viene reducido) y mismo bosque por año
    if entre:
        ref = next((pp for pp in periodos.values() if not pp.get("_solo_llena") and pp["_malla"][2] is not None), None)
        for pp in periodos.values():
            if pp.get("_solo_llena"):
                if ref is None or pp["_malla"][0] != ref["_malla"][0] or pp["_malla"][1] not in (None, ref["_malla"][1]):
                    sys.exit(f"{pp['carpeta']}/{pp['clave']}: la cuadrícula no tiene la malla de la serie principal.")
                pp["_malla"] = ref["_malla"]
        for c in entre:
            pares = cuadre_complementaria(por_carpeta.get(carpeta_serie, []), por_carpeta.get(c, []), Path(c).name)
            usados = sum(1 for pp in periodos.values() if pp.get("_solo_llena") and pp["carpeta"] == Path(c).name)
            print(f"Pares entre fuentes {Path(c).name}: el bosque cuadra con la principal en {len(pares)} par(es); "
                  f"{usados} llenan pares que nadie más tiene.")
    # Series rápidas complementarias (C-35, p. ej. la corrida con --incendios): solo sus comparaciones, que ganan
    # a las de la principal si midieron los incendios; su bosque debe ser el de la principal
    for c in complementarias:
        pares = cuadre_complementaria(por_carpeta.get(carpeta_serie, []), por_carpeta.get(c, []), Path(c).name)
        print(f"Serie complementaria {Path(c).name}: el bosque cuadra con la principal en {len(pares)} par(es) "
              f"(tolerancia {TOLERANCIA_CUADRE_HA} ha por unidad).")
    return list(periodos.values()), carpeta_serie, carpeta_oficial


def armar_datos(carpetas, unidades, campo_unidad, titulo, ancho_px, validacion, conafor=None, infys=None,
                zona_forestal=None, limite=None, hansen=None, mapbiomas=None, zona_ampliada=None):
    """Todos los archivos de datos de la página: {ruta relativa a datos/: dict (JSON) o bytes (PNG)}.
    Los dos modos de salida usan exactamente estos archivos."""
    periodos, carpeta_serie, carpeta_oficial = unir_comparaciones(carpetas, ancho_px)
    max_lapso = max((x["actual"] - x["base"] for x in periodos if not x["preliminar"]), default=0)
    periodos.sort(key=lambda x: _orden_periodo(x, max_lapso))
    mallas = {(pp["_malla"][0], pp["_malla"][1], tuple(round(v) for v in pp["_malla"][2])) for pp in periodos}
    if len(mallas) > 1:
        sys.exit("Las corridas no tienen la misma malla (¿distinto --aoi?).")
    malla = periodos[0]["_malla"]
    (alto, ancho), f = malla[0], malla[1]
    nombres = sorted({n for pp in periodos for n in pp["filas"]})
    topo, georef = preparar_unidades(unidades, campo_unidad, nombres, malla)

    # Incendios (HU-7.3): ubicación de cada uno, y qué años no tienen capa de CONAFOR todavía
    ubic, anios_pub = {}, None
    if conafor and Path(conafor).exists():
        claves = {str(c) for pp in periodos if pp["_inc"] is not None for c in pp["_inc"]["incendio"]}
        ubic, anios_pub = preparar_incendios_conafor(conafor, malla, unidades, campo_unidad, claves)
    else:
        print(f"Aviso: no se encontró {conafor}; la página no tendrá la ubicación de los incendios.")
    ultimo = max(anios_pub) if anios_pub else ULTIMO_ANIO_CONAFOR

    archivos = {"municipios.topojson": topo}
    # Capas de referencia de la Serie VII (tipo de bosque y uso de suelo) si existe el GeoPackage
    capas_usv, resumen_uso, ref_hansen = None, None, None
    if zona_forestal is None:
        candidato_usv = Path(unidades).parent / "usv_serie7_edomex.gpkg"
        ruta_usv = candidato_usv if candidato_usv.exists() else None
    elif zona_forestal and Path(zona_forestal).exists():
        ruta_usv = Path(zona_forestal)
    else:
        if zona_forestal:
            print(f"Aviso: no se encontró {zona_forestal}; la página no tendrá las capas de la Serie VII.")
        ruta_usv = None
    if ruta_usv is not None:
        serie_bits = None
        if carpeta_serie and (Path(carpeta_serie) / "bosque_por_anio.tif").exists():
            meta_principal = json.loads(next(Path(carpeta_serie).glob("serie_*.json")).read_text(encoding="utf-8"))
            serie_bits = (Path(carpeta_serie) / "bosque_por_anio.tif", [int(x) for x in meta_principal["anios"]])
        png_tipo, png_uso, resumen_uso, capas_usv, ref_hansen = preparar_capas_usv(
            ruta_usv, unidades, campo_unidad, nombres, malla, serie=serie_bits, hansen=hansen
        )
        archivos["cuadriculas/tipo_bosque.png"] = png_tipo
        archivos["cuadriculas/uso_suelo_serie_vii.png"] = png_uso
        archivos["uso_suelo_serie_vii.json"] = resumen_uso
        png_of, res_of = preparar_zona_oficial(ruta_usv, malla, zona_ampliada, nombres)
        if png_of and res_of:
            archivos["cuadriculas/zona_oficial_ampliada.png"] = png_of
            archivos["zona_oficial_ampliada.json"] = res_of
            capas_usv["zona_oficial"] = {
                "archivo": "cuadriculas/zona_oficial_ampliada.png",
                "resumen": "zona_oficial_ampliada.json",
                "clases": CLASES_ZONA_OFICIAL,
            }

    # Especies registradas en el INFyS (HU-7.5): agregado por municipio, archivo propio que se pide al consultarlo
    inventario = None
    if infys and Path(infys).exists():
        import especies_infys
        esp = especies_infys.construir(infys, nombres)
        archivos["especies.json"] = esp
        inventario = {k: esp[k] for k in ("fuente", "periodo", "anios_campo", "malla_km", "nota", "licencia", "resumen", "textos_situacion")}
        # Regla del reparto por especie (C-27): la página la explica sin pedir especies.json
        inventario["reparto"] = {"generos_por_tipo": especies_infys.GENEROS_POR_TIPO,
                                 "otro": especies_infys.TIPO_OTRO_REPARTO,
                                 "pct_otro": esp["reparto"]["cobertura"]["pct_otro"],
                                 "solo_vivos": esp["reparto"]["solo_vivos"]}
    else:
        print(f"Aviso: no se encontró {infys}; la página no tendrá las especies del inventario.")
    for pp in periodos:
        # Años de la ventana del periodo sin capa de CONAFOR: sus incendios no se conocen (no son cero)
        pp["anios_sin_capa"] = [a for a in range(pp["base"], pp["actual"] + 1) if a > ultimo]
        pp["incendios_estado"] = ("completo" if not pp["anios_sin_capa"]
                                  else "parcial" if pp["incendios"].get("n") else "sin_datos")
        pp["incendios_motivo"] = ""
        if pp["metodo"] == "rapida" and pp["_inc"] is None:
            # La serie rápida no calcula el dNBR de cada incendio: su pérdida por incendio no se conoce. Si la
            # carpeta sí los midió (C-35) y el par no tiene polígonos, es que no hay capa de CONAFOR (antes de 2019)
            pp["incendios_estado"] = "sin_datos"
            pp["incendios_motivo"] = (
                f"No hay polígonos de incendios de CONAFOR para {pp['base']} → {pp['actual']} (la capa de IDEFOR "
                f"empieza en 2019)" if pp["incendios_medidos"] else
                "La serie rápida no calcula la pérdida por incendio (no mide el dNBR de cada polígono de CONAFOR)")
        lista = lista_incendios(pp["_inc"], ubic) if pp["_inc"] is not None else []
        archivos[f"incendios/{pp['id']}.json"] = {
            "id": pp["id"], "clave": pp["clave"], "etiqueta": pp["etiqueta"], "preliminar": pp["preliminar"],
            "estado": pp["incendios_estado"], "motivo": pp["incendios_motivo"], "anios_sin_capa": pp["anios_sin_capa"], "ultimo_anio_conafor": ultimo,
            "campos": CAMPOS_INCENDIO, "lista": lista,
            "sin_ubicacion": (0 if pp["_inc"] is None else int(len(pp["_inc"]) - len(lista)))}
        archivos[f"comparaciones/{pp['id']}.json"] = {
            "id": pp["id"], "clave": pp["clave"], "etiqueta": pp["etiqueta"], "preliminar": pp["preliminar"],
            "campos": list(CAMPOS.values()), "campos_tipo": list(CAMPOS_TIPO.values()),
            **{k: pp[k] for k in PESADOS}}
        archivos[f"cuadriculas/cambio_{pp['id']}.png"] = pp["_png"]
        archivos[f"destino/{pp['id']}.json"] = {"id": pp["id"], "etiqueta": pp["etiqueta"], "preliminar": pp["preliminar"],
                                                "tiene_cuadricula": pp["_png_destino"] is not None, **pp["_destino"]}
        if pp["_png_destino"] is not None:
            archivos[f"cuadriculas/destino_{pp['id']}.png"] = pp["_png_destino"]

    serie = None
    evolucion_oficial = None
    if carpeta_serie:
        serie, por_anio, tendencias, pngs = preparar_serie(carpeta_serie, f)
        if carpeta_oficial:
            # La serie oficial (Sentinel-2 10 m nov-dic) da las cifras de sus años en «Un año»: van en
            # el mismo anios/AAAA.json, en "oficial", y su cuadrícula en bosque_oficial_AAAA.png. Las
            # filas de la serie principal se quedan para la evolución, que no mezcla métodos.
            of, por_anio_of, tend_of, pngs_of = preparar_serie(carpeta_oficial, f)
            comunes = [a for a in of["anios"] if a in serie["anios"]]
            ko = {a: k for k, a in enumerate(of["anios"])}
            for d in por_anio:
                if d["anio"] in ko:
                    o = por_anio_of[ko[d["anio"]]]
                    d["oficial"] = {k: o[k] for k in ("filas", "destino", "sin_encadenar", "estado",
                                                       "destino_estado", "sin_encadenar_estado", "escenas")}
                    pngs[f"bosque_oficial_{d['anio']}.png"] = pngs_of[f"bosque_{d['anio']}.png"]
            serie["oficial"] = {k: of[k] for k in ("anios", "clave", "umbral", "escenas", "incendios", "zona_ha",
                                                    "tot", "destino_tot", "tend_total", "sin_encadenar",
                                                    "exactitud", "fuentes_anios", "tramos")}
            serie["oficial"]["anios"] = comunes
            serie["oficial"]["k"] = [ko[a] for a in comunes]
            serie["oficial"]["tendencias"] = {u: v for u, v in tend_of.items() if u == TOTAL}
            IO = {c: i for i, c in enumerate(of["campos"])}
            evolucion_oficial = [{"anio": a, "zona_ha": of["tot"][TODOS][ko[a]][IO["zona"]],
                                  "bosque_ha": of["tot"][TODOS][ko[a]][IO["bosque"]],
                                  "cambio_neto_ha": of["tot"][TODOS][ko[a]][IO["neto"]]} for a in comunes]
        for d in por_anio:
            archivos[f"anios/{d['anio']}.json"] = d
        archivos["tendencias.json"] = {"anios": serie["anios"], "tendencias": tendencias}
        for nombre, png in pngs.items():
            archivos[f"cuadriculas/{nombre}"] = png
        anios = serie["anios"]
        IS = {c: i for i, c in enumerate(serie["campos"])}
        evolucion = [{"anio": a, "zona_ha": r[IS["zona"]], "bosque_ha": r[IS["bosque"]],
                      "cambio_neto_ha": r[IS["neto"]]} for a, r in zip(anios, serie["tot"][TODOS])]
    else:
        anios = sorted({a for pp in periodos if not pp["preliminar"] for a in (pp["base"], pp["actual"])})
        evolucion = None
    articulo = "del" if titulo.lower().startswith("estado") else "de"
    indice = {
        "version_datos": VERSION_DATOS, "generado": datetime.now().isoformat(timespec="seconds"),
        "titulo": titulo, "nombre": f"Masa forestal {articulo} {titulo}",
        "ancho": ancho, "alto": alto, "celda": 10 * f, "malla": georef,
        "minimo": BOSQUE_MINIMO_HA, "campos": list(CAMPOS.values()),
        "campos_tipo": list(CAMPOS_TIPO.values()), "tipos": TIPOS_ORDEN,
        "anios": anios, "evolucion_estatal": evolucion, "evolucion_oficial": evolucion_oficial,
        "conafor": {"anios": anios_pub or list(range(2019, ultimo + 1)), "ultimo": ultimo},
        "comparaciones": [{k: pp[k] for k in LIGEROS} for pp in periodos],
        "serie": serie, "validacion": _validacion(validacion), "inventario": inventario,
        "pasos": {"clases": PASO_CLASES, "perdida": serie["paso_perdida"] if serie else PASO_PERDIDA, "destino": PASO_DESTINO},
        "destinos": DESTINOS,
        "archivos": sorted(k for k in archivos if k != "indice.json")}
    if capas_usv is not None:
        indice["capas_usv"] = capas_usv
    # Superficie del estado (observación 28): la oficial, del límite estatal de INEGI medido sobre el
    # elipsoide, y la que suman las cifras de la página, medidas en la proyección UTM de la malla
    if limite is None:
        limite = Path(unidades).parent / "estado_mexico.gpkg"
    oficial = superficie_geodesica_ha(limite)
    if oficial is None:
        oficial = superficie_geodesica_ha(unidades)
    malla_ha = resumen_uso["superficie_ha"] if resumen_uso else None
    indice["superficie"] = {
        "oficial_ha": round(oficial) if oficial else None,
        "fuente": "límite estatal de INEGI (2025) medido sobre el elipsoide WGS84",
        "malla_ha": malla_ha, "crs": georef["crs"],
        "diferencia_pct": round((malla_ha - oficial) / oficial * 100, 3) if oficial and malla_ha else None}
    # Referencias para leer el bosque NDVI frente a otras fuentes (se completan con --historico)
    indice["referencias"] = {
        "hansen": ref_hansen,
        "urbano_inegi_ha": resumen_uso["totales"][0][resumen_uso["claves"].index("urbano")] if resumen_uso else None}
    indice["tendencia_base_min_ha"] = TENDENCIA_BASE_MIN_HA
    # Dos cifras distintas de «superficie forestal»: la de PROBOSQUE y la zona con árboles que mide la página
    zona_calc = (serie or {}).get("zona_ha") or next((pp["tot"].get("zona") for pp in periodos if pp["tot"].get("zona")), None)
    indice["superficie_forestal"] = {
        "probosque": SUPERFICIE_FORESTAL_PROBOSQUE,
        "calculadora_ha": round(float(zona_calc)) if zona_calc else None,
        "calculadora_que": "zona arbolada de INEGI Serie VII: bosques, selvas, matorrales y vegetación secundaria arbórea"}
    # Zona INEGI ampliada (C-31/C-39): resumen estatal en el índice; municipios y pares en zona_ampliada.json;
    # cuadrículas PNG (solo sitio) para pintar el mapa cuando el marcador «Incluir arbustos y otra vegetación» está activo
    if zona_ampliada and Path(zona_ampliada).exists():
        za, za_mun = preparar_zona_ampliada(zona_ampliada, nombres)
        if za:
            indice["zona_ampliada"] = za
            archivos["zona_ampliada.json"] = za_mun
            archivos.update(preparar_cuadriculas_zona_ampliada(zona_ampliada, f, ancho_px, za["anios"], za["pares"]))
    # Superficie forestal según MapBiomas (C-30): el resumen estatal va en el índice (la tarjeta del Resumen se
    # ve al abrir); los municipios y las capas anuales se piden solo al consultarlos
    mb, mb_mun, mb_capas = preparar_mapbiomas(mapbiomas, nombres) if mapbiomas else (None, None, {})
    if mb:
        indice["mapbiomas"] = mb
        archivos["mapbiomas.json"] = mb_mun
        archivos.update(mb_capas)
        # Antes y después del uso del suelo (C-33): matrices de transición a 30 m; las capas son las mismas del C-30
        uso, uso_est, uso_mun = preparar_uso_mapbiomas(mapbiomas, nombres)
        if uso:
            indice["uso_mapbiomas"] = uso
            archivos["uso_mapbiomas.json"] = uso_est
            if uso_mun:
                archivos["uso_mapbiomas_municipios.json"] = uso_mun
    indice["archivos"] = sorted(k for k in archivos if k != "indice.json")
    archivos["indice.json"] = indice
    return archivos


def _clave_nombre(nombre):
    from unicodedata import normalize
    return normalize("NFD", str(nombre)).encode("ascii", "ignore").decode().lower().strip()


def copa_separada_ampliada(carpeta, anios):
    """Separa la copa de la zona ampliada en sus dos partes (C-32), con los vegetacion_<b>_<a>.csv ya calculados:
    «arb» = claves de la zona arbolada (CLASES_FORESTALES) y «otra» = el complemento (matorral secundario,
    herbácea, pastizal). Regresa (anual, pares): anual[(unidad, parte)] = {anio: copa} y
    pares[clave][(unidad, parte)] = (base, actual, perdida, ganancia, neto); zonas[(unidad, parte)] = ha.
    No vuelve a correr nada."""
    from prototipo_masa_forestal import CLASES_FORESTALES
    carpeta = Path(carpeta)
    anual, pares, zonas = {}, {}, {}
    for ruta in sorted(carpeta.glob("vegetacion_*.csv")):
        clave = ruta.stem.removeprefix("vegetacion_")
        b, a = (int(x) for x in clave.split("_"))
        v = pd.read_csv(ruta)
        with warnings.catch_warnings():  # pandas avisa que la expresión tiene grupos; no se usan
            warnings.simplefilter("ignore", UserWarning)
            es_arb = v["clave"].astype(str).str.contains(CLASES_FORESTALES, regex=True)
        v["parte"] = es_arb.map({True: "arb", False: "otra"})
        v["perdida"] = v["perdida_incendio_ha"].fillna(0) + v["otras_perdidas_ha"].fillna(0)
        cols = ["zona_forestal_ha", "bosque_base_ha", "bosque_actual_ha", "perdida", "ganancia_ha", "cambio_neto_ha"]
        g = v.groupby(["unidad", "parte"])[cols].sum()
        for (u, parte), r in g.iterrows():
            zonas[(u, parte)] = float(r["zona_forestal_ha"])
            pares.setdefault(clave, {})[(u, parte)] = (
                float(r["bosque_base_ha"]), float(r["bosque_actual_ha"]), float(r["perdida"]),
                float(r["ganancia_ha"]), float(r["cambio_neto_ha"]))
            # el año a sale del par (a-1, a); el primer año, del par que lo tiene de base
            if b + 1 == a or (b == anios[0] and a == anios[1]):
                anual.setdefault((u, parte), {})[a] = float(r["bosque_actual_ha"])
            if b == anios[0] and a == anios[1]:
                anual.setdefault((u, parte), {})[b] = float(r["bosque_base_ha"])
    return anual, pares, zonas


def preparar_zona_ampliada(carpeta, nombres):
    """Serie de la zona INEGI ampliada para la página (C-31): (resumen para indice.json, zona_ampliada.json).
    Solo cifras (sin rásters): la zona y el bosque con copa por año del Estado y de cada municipio, y la
    pérdida, la ganancia y el neto de cada par que calculó la serie. No entra en las comparaciones."""
    carpeta = Path(carpeta)
    meta = meta_serie(carpeta)
    rutas = sorted(carpeta.glob("serie_*.csv"))
    if not meta or not rutas:
        print(f"Aviso: no se encontró la serie de la zona ampliada en {carpeta}; la página no la tendrá.")
        return None, None
    s = pd.read_csv(rutas[0])
    s = s[s["tipo_bosque"] == TODOS]
    anios = [int(a) for a in meta["anios"]]
    r2 = lambda v: round(float(v), 2) if pd.notna(v) else None  # noqa: E731
    tot = s.groupby("anio")[["zona_forestal_ha", "bosque_ha", "bosque_sin_encadenar_ha"]].sum(min_count=1)
    estado = {"bosque": [r2(tot.loc[a, "bosque_ha"]) for a in anios],
              "sin_encadenar": [r2(tot.loc[a, "bosque_sin_encadenar_ha"]) for a in anios]}
    # C-32: la copa separada en bosque con copa (zona arbolada) y otra vegetación verde (el complemento)
    anual, pares_sep, zonas_sep = copa_separada_ampliada(carpeta, anios)
    unidades = {u for u, _ in anual}
    for parte in ("arb", "otra"):
        estado[parte] = [r2(sum(anual[(u, parte)].get(a, np.nan) for u in unidades if (u, parte) in anual)) for a in anios]
    zona_mun = s.groupby("unidad")["zona_forestal_ha"].first()
    municipios = {}
    for n, g in s.groupby("unidad"):
        if n not in nombres:
            continue
        g = g.set_index("anio")
        municipios[n] = {"zona": r2(zona_mun[n]), "bosque": [r2(g.loc[a, "bosque_ha"]) if a in g.index else None
                                                             for a in anios]}
        for parte in ("arb", "otra"):
            # un municipio sin filas en los vegetacion_*.csv no tiene esa parte de la zona: 0 ha
            municipios[n][parte] = [r2(anual.get((n, parte), {}).get(a, 0.0)) for a in anios]
            municipios[n]["zona_" + parte] = r2(zonas_sep.get((n, parte), 0.0))
    pares, pares_mun = {}, {}
    for ruta in sorted(carpeta.glob("balance_*.csv")):
        clave = ruta.stem.removeprefix("balance_")
        b = pd.read_csv(ruta)
        cj = carpeta / f"corrida_{clave}.json"
        comparable = json.loads(cj.read_text(encoding="utf-8")).get("comparable", True) if cj.exists() else True
        perd = b["perdida_incendio_ha"].fillna(0) + b["otras_perdidas_ha"].fillna(0)
        pares[clave] = {"base": r2(b["bosque_base_ha"].sum()), "actual": r2(b["bosque_actual_ha"].sum()),
                        "perdida": r2(perd.sum()), "ganancia": r2(b["ganancia_ha"].sum()),
                        "neto": r2(b["cambio_neto_ha"].sum()), "comparable": bool(comparable)}
        sep = pares_sep.get(clave, {})
        for parte in ("arb", "otra"):  # C-32: base, actual, pérdida, ganancia y neto de cada parte
            t = np.array([v for (u, p_), v in sep.items() if p_ == parte]).sum(axis=0) if sep else None
            pares[clave][parte] = None if t is None else {
                k: r2(x) for k, x in zip(("base", "actual", "perdida", "ganancia", "neto"), t)}
        # [pérdida, ganancia, neto] del total y, seguidos, los de la zona arbolada y los de la otra vegetación
        pares_mun[clave] = {}
        for n, x, y, z in zip(b["unidad"], perd, b["ganancia_ha"], b["cambio_neto_ha"]):
            if n not in nombres:
                continue
            fila = [r2(x), r2(y), r2(z)]
            for parte in ("arb", "otra"):
                t = sep.get((n, parte))
                fila += [r2(t[2]), r2(t[3]), r2(t[4])] if t else [None, None, None]
            pares_mun[clave][n] = fila
    clases = meta.get("clases_forestales") or ""
    from prototipo_masa_forestal import CLASES_FORESTALES
    # Zona y copa del último año por grupo de claves: la zona arbolada de siempre y lo que suma cada grupo nuevo
    desglose = []
    ruta_v = carpeta / f"vegetacion_{anios[-2]}_{anios[-1]}.csv" if len(anios) > 1 else None
    if ruta_v is not None and ruta_v.exists():
        v = pd.read_csv(ruta_v)
        cl = v["clave"].astype(str)
        def contiene(e):
            with warnings.catch_warnings():  # pandas avisa que la expresión tiene grupos; no se usan
                warnings.simplefilter("ignore", UserWarning)
                return cl.str.contains(e, regex=True)
        arbolada = contiene(CLASES_FORESTALES)
        grupos = [("Zona arbolada (B, S, M, VSA/)", arbolada)] + [
            (g, ~arbolada & contiene(e)) for g, e in ZONA_AMPLIADA_GRUPOS if (~arbolada & contiene(e)).any()]
        desglose = [{"grupo": g, "zona": r2(v.loc[m, "zona_forestal_ha"].sum()), "copa": r2(v.loc[m, "bosque_actual_ha"].sum())}
                    for g, m in grupos]
    resumen = {
        "carpeta": carpeta.name, "anios": anios, "zona_ha": r2(meta.get("zona_forestal_ha")),
        "clases": clases, "clases_arbolada": CLASES_FORESTALES,
        "zona_arbolada_ha": r2(sum(v for (u, p_), v in zonas_sep.items() if p_ == "arb")),
        "zona_otra_ha": r2(sum(v for (u, p_), v in zonas_sep.items() if p_ == "otra")),
        "grupos": [g for g, _ in ZONA_AMPLIADA_GRUPOS],
        "umbral": meta.get("umbral_ndvi"), "tramos": meta.get("tramos"), "reinicios": meta.get("reinicios_cadena"),
        "fuentes_anios": fuentes_de(meta, anios), "estado": estado, "pares": pares, "desglose": desglose,
        "hipotesis": ("PROBOSQUE no publica qué claves suma; contar el pastizal inducido (PI) y el cultivado (PC) como "
                      "terreno preferentemente forestal es una hipótesis sin confirmar que acerca la zona a su cifra"),
    }
    return resumen, {"municipios": municipios, "pares": pares_mun}


def preparar_zona_oficial(ruta_usv, malla, carpeta_za, nombres, campo_clase="CLAVE"):
    """Polígono oficial de la superficie forestal INEGI Serie VII ampliada (1,073,834 ha):
    PNG indexado con 5 grupos + JSON de hectáreas por estado y municipio."""
    import geopandas as gpd
    from rasterio.features import rasterize
    from rasterio.transform import from_bounds

    (alto, ancho), _f, (izq, abajo, der, arriba), crs = malla
    crs_metrico = crs if (crs is not None and crs.is_projected) else "EPSG:32614"
    tr = from_bounds(izq, abajo, der, arriba, ancho, alto)

    usv = gpd.read_file(ruta_usv).to_crs(crs_metrico)
    clave_txt = usv[campo_clase].fillna("").astype(str)
    pares = [(geom, g) for geom, g in zip(usv.geometry, (grupo_zona_oficial(c) for c in clave_txt))
             if g and geom is not None and not geom.is_empty]
    if not pares:
        return None, None
    arr = rasterize(pares, out_shape=(alto, ancho), transform=tr, fill=0, dtype=np.uint8)
    png = png_indexado(arr, PALETA_ZONA_OFICIAL)

    por_mun = {n: [0.0] * len(CLASES_ZONA_OFICIAL) for n in nombres}
    veg_csv = None
    if carpeta_za and Path(carpeta_za).exists():
        cand = sorted(Path(carpeta_za).glob("vegetacion_*.csv"))
        veg_csv = cand[-1] if cand else None
    if veg_csv is not None:
        v = pd.read_csv(veg_csv)
        col_c = next((c for c in ("clave", "CLAVE", "clase") if c in v.columns), None)
        if col_c and "unidad" in v.columns and "zona_forestal_ha" in v.columns:
            for _, row in v.iterrows():
                u = str(row["unidad"])
                g = grupo_zona_oficial(row[col_c])
                if g and u in por_mun:
                    por_mun[u][g - 1] += float(row["zona_forestal_ha"] or 0.0)
    totales = [round(sum(vals[i] for vals in por_mun.values()), 2) for i in range(len(CLASES_ZONA_OFICIAL))]
    por_mun_r = {n: [round(x, 2) for x in vals] for n, vals in por_mun.items()}
    resumen = {
        "fuente": FUENTE_USV_SERIE_VII,
        "clases": [c["nombre"] for c in CLASES_ZONA_OFICIAL],
        "colores": [c["color"] for c in CLASES_ZONA_OFICIAL],
        "totales": totales,
        "total_ha": round(sum(totales), 2),
        "por_mun": por_mun_r,
    }
    return png, resumen


def preparar_cuadriculas_zona_ampliada(carpeta, f, ancho_px, anios, pares):
    """Cuadrículas PNG de la zona INEGI ampliada (C-39, solo sitio) en la misma malla que la serie principal:
    bosque_AAAA.png (densidad por año) y cambio_B_A.png (clases de cambio para cada par comparable)."""
    carpeta = Path(carpeta)
    salida = {}
    ruta_bits = carpeta / "bosque_por_anio.tif"
    if ruta_bits.exists():
        N = len(anios)

        def densidad(c):
            c_bits = c if (c.dtype != np.uint8 or N <= 8) else c.astype(np.uint16)
            uno = c_bits.dtype.type(1)
            for t in range(N):
                frac = ((c_bits >> c_bits.dtype.type(t)) & uno).mean(axis=(1, 3))
                yield np.where(frac == 0, 0, 1 + np.searchsorted(CORTES_DENSIDAD, frac, side="right")).astype(np.uint8)

        for a, arr in zip(anios, leer_por_celdas(ruta_bits, f, densidad, N)):
            salida[f"cuadriculas_ampliada/bosque_{a}.png"] = _png_clases(arr)
    for clave, info in (pares or {}).items():
        if not info.get("comparable", True):
            continue
        ruta_cambio = carpeta / f"cambio_{clave}.tif"
        if not ruta_cambio.exists():
            continue
        cambio, _, _, _ = leer_cambio_agregado(ruta_cambio, ancho_px)
        salida[f"cuadriculas_ampliada/cambio_{clave}.png"] = _png_clases(cambio)
    return salida


def preparar_mapbiomas(carpeta, nombres):
    """Superficie forestal de MapBiomas para la página (C-30), de los CSV versionados de C-28:
    (resumen para indice.json, mapbiomas.json por municipio, {ruta: PNG} de las capas anuales).
    Las hectáreas son las oficiales de la plataforma (clases 1 = 88 + 89 + 3 + 5, sin la plantación 9);
    las transiciones y el ruido salen del ráster en la malla de 90 m de la página."""
    carpeta = Path(carpeta)
    if not (carpeta / "bosque_por_anio.csv").exists():
        print(f"Aviso: no se encontró {carpeta / 'bosque_por_anio.csv'}; la página no tendrá MapBiomas.")
        return None, None, {}
    est = pd.read_csv(carpeta / "bosque_por_anio.csv").sort_values("anio")
    anios = [int(a) for a in est["anio"]]
    r2 = lambda v: round(float(v), 2) if pd.notna(v) else None
    estado = {"bosque": [r2(v) for v in est["bosque_ha"]],
              "tipos": {k: [r2(v) for v in est[c]] for k, _, c in MAPBIOMAS_TIPOS},
              "superficie_ha": r2(est["superficie_territorio_ha"].iloc[-1]) if "superficie_territorio_ha" in est else None}
    # Transiciones del bosque (ráster, superficie común) para los pares que calculó C-28
    transiciones = {}
    rt = carpeta / "transiciones.csv"
    if rt.exists():
        t = pd.read_csv(rt)
        for par, g in t.groupby("par", sort=False):
            perd = g[(g.clase_inicio == "Bosque") & (g.clase_fin != "Bosque")]
            gan = g[(g.clase_fin == "Bosque") & (g.clase_inicio != "Bosque")]
            transiciones[par] = {
                "perdida": r2(perd.ha.sum()), "ganancia": r2(gan.ha.sum()),
                "a": {c: r2(v) for c, v in perd.sort_values("ha", ascending=False)[["clase_fin", "ha"]].values if v >= 0.5},
                "de": {c: r2(v) for c, v in gan.sort_values("ha", ascending=False)[["clase_inicio", "ha"]].values if v >= 0.5}}
    ruido = []
    if (carpeta / "ruido_anual.csv").exists():
        ruido = [{"par": r.par, "clase_pct": float(r.cambia_clase_pct), "bosque_pct": float(r.cambia_bosque_pct)}
                 for r in pd.read_csv(carpeta / "ruido_anual.csv").itertuples()]
    cuadre = None
    if (carpeta / "cuadre_api.csv").exists():
        c = pd.read_csv(carpeta / "cuadre_api.csv")
        ce = c[(c.unidad == "Estado de México") & (c.clase == "Árboles")]
        cm = c[(c.unidad != "Estado de México") & (c.ha_api > 1000)]
        cu = c[c.unidad.str.startswith("Cuautitl") & ~c.unidad.str.contains("Izcalli") & (c.clase == "Zona construida")]
        cuadre = {"estado_nativo_pct": round(float(ce.dif_nativo_pct.mean()), 2),
                  "estado_malla_pct": round(float(ce.dif_malla90_pct.mean()), 2),
                  "municipios_mediana_pct": round(float(cm.dif_malla90_pct.abs().median()), 2),
                  "municipios_p95_pct": round(float(cm.dif_malla90_pct.abs().quantile(0.95)), 2),
                  "cuautitlan_construida_pct": round(float(cu.dif_malla90_pct.mean()), 1) if len(cu) else None}
    # Por municipio, con los nombres de la página (la plataforma usa otras mayúsculas y acentos)
    municipios, sup_mun = {}, {}
    rm = carpeta / "bosque_por_municipio.csv"
    if rm.exists():
        m = pd.read_csv(rm)
        por_clave = {_clave_nombre(n): n for n in nombres}
        for u, g in m.groupby("unidad"):
            n = por_clave.get(_clave_nombre(u))
            if n is None:
                continue
            g = g.set_index("anio").reindex(anios)
            municipios[n] = [[r2(g.loc[a, "bosque_mapbiomas_ha"]), *[r2(g.loc[a, c]) if c in g else None
                              for _, _, c in MAPBIOMAS_TIPOS]] for a in anios]
            if "superficie_territorio_ha" in g:
                sup_mun[n] = r2(g["superficie_territorio_ha"].dropna().iloc[-1])
        faltan = [n for n in nombres if n not in municipios]
        if faltan:
            print(f"Aviso: MapBiomas sin {len(faltan)} municipio(s): {', '.join(faltan[:5])}")
    capas = {}
    for a in anios:
        png = carpeta / "capas" / f"mapbiomas_{a}.png"
        if png.exists():
            capas[f"mapbiomas/mapbiomas_{a}.png"] = png.read_bytes()
    i24 = f"{anios[-2]}_{anios[-1]}" if len(anios) > 1 else None
    resumen = {
        "fuente": "MapBiomas México", "coleccion": "1.1", "sensor": "Landsat 30 m",
        "licencia": "CC BY 4.0", "url": "https://plataforma.mapbiomas.org/", "cita": MAPBIOMAS_CITA,
        "clases": "formación boscosa: clases 1 (= 88 templado + 89 tropical seco + 3 tropical húmedo + 5 manglar); "
                  "sin la plantación forestal (9)",
        "anios": anios, "estado": estado, "tipos": [[k, n] for k, n, _ in MAPBIOMAS_TIPOS],
        "transiciones": transiciones, "ruido": ruido, "cuadre": cuadre,
        "ruido_io_pct": [6.2, 8.3],
        "salto": {"par": i24, **(transiciones.get(i24) or {})} if i24 else None,
        "capas": {"anios": [a for a in anios if f"mapbiomas/mapbiomas_{a}.png" in capas],
                  "archivo": "mapbiomas/mapbiomas_{anio}.png",
                  "grupos": [{"k": k, "nombre": n, "valores": v, "token": tok} for k, n, v, tok in MAPBIOMAS_GRUPOS]},
    }
    detalle = {"anios": anios, "campos": ["bosque", *[k for k, _, _ in MAPBIOMAS_TIPOS]],
               "municipios": municipios, "superficie_ha": sup_mun}
    return resumen, detalle, capas


def preparar_uso_mapbiomas(carpeta, nombres):
    """Antes y después del uso del suelo con MapBiomas (C-33), de `uso_suelo/` (src/transiciones_mapbiomas.py):
    (resumen para indice.json, uso_mapbiomas.json con las 120 matrices del estado, uso_mapbiomas_municipios.json
    con las de los pares consecutivos y el largo por municipio). Las capas son `mapbiomas/mapbiomas_AAAA.png` (C-30)
    llevadas a uso con `uso_de_valor`; las hectáreas salen siempre de las matrices a 30 m."""
    ruta = Path(carpeta) / "uso_suelo" / "transiciones_uso.json"
    if not ruta.exists():
        print(f"Aviso: no se encontró {ruta}; la página no tendrá el antes y después del uso del suelo.")
        return None, None, None
    t = json.loads(ruta.read_text(encoding="utf-8"))
    estado = {"usos": [{"id": u["id"], "nombre": u["nombre"], "descripcion": u["descripcion"]} for u in t["usos"]],
              "anios": t["anios"], "total_ha": t["total_ha"], "area_ha": t["area_ha"], "transiciones": t["transiciones"]}
    municipios, pares_mun = None, []
    rm = Path(carpeta) / "uso_suelo" / "transiciones_uso_municipios.json"
    if rm.exists():
        m = json.loads(rm.read_text(encoding="utf-8"))
        por_clave = {_clave_nombre(n): n for n in nombres}
        municipios = {"pares": m["pares"], "K": m["K"],
                      "ha": {par: {por_clave.get(_clave_nombre(u), u): v for u, v in fila.items()}
                             for par, fila in m["ha"].items()}}
        pares_mun = m["pares"]
        faltan = [n for n in nombres if n not in municipios["ha"][pares_mun[0]]]
        if faltan:
            print(f"Aviso: uso del suelo MapBiomas sin {len(faltan)} municipio(s): {', '.join(faltan[:5])}")
    resumen = {"anios": t["anios"], "pares_municipio": pares_mun, "total_ha": t["total_ha"],
               "capas": {"archivo": "mapbiomas/mapbiomas_{anio}.png", "uso_de_valor": t["capas"]["uso_de_valor"],
                         "exacta": t["capas"]["exacta"]},
               "generado": t.get("generado")}
    return resumen, estado, municipios


def _json(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _pagina(plantilla, nombre, titulo, datos_embebidos, fragmento):
    """La plantilla con o sin los datos dentro. Sin datos, la página los pide a datos/."""
    html = plantilla.replace("__NOMBRE__", nombre).replace("__TITULO__", titulo)
    if datos_embebidos is None:
        html = re.sub(r'<script type="application/json" id="datos">__DATOS__</script>\n?', "", html)
    else:
        html = html.replace("__DATOS__", datos_embebidos.replace("</", "<\\/"))
    if not fragmento:
        return ('<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
                + html.replace("<!--FIN_HEAD-->", "</head>\n<body>") + "\n</body>\n</html>\n")
    return html.replace("<!--FIN_HEAD-->", "")


# Las capas anuales de MapBiomas (16 PNG, ~8.8 MB), las matrices de uso del suelo por municipio (C-33, ~0.5 MB)
# y las cuadrículas de la zona INEGI ampliada (C-39, 65 PNG) van solo en el sitio para no inflar el archivo único.
SOLO_SITIO = ("mapbiomas/mapbiomas_", "uso_mapbiomas_municipios.json", "cuadriculas_ampliada/")


def escribir_archivo_unico(archivos, plantilla, salida, fragmento):
    archivos = {k: v for k, v in archivos.items() if not k.startswith(SOLO_SITIO)}
    idx = dict(archivos["indice.json"])
    idx["archivos"] = [k for k in idx["archivos"] if not k.startswith(SOLO_SITIO)]
    if idx.get("mapbiomas"):
        idx["mapbiomas"] = {**idx["mapbiomas"], "capas": {**idx["mapbiomas"]["capas"], "anios": [], "solo_sitio": True}}
    if idx.get("uso_mapbiomas"):  # C-33: sin capas ni municipios; la página muestra la tabla del estado
        idx["uso_mapbiomas"] = {**idx["uso_mapbiomas"], "pares_municipio": [], "solo_sitio": True}
    archivos["indice.json"] = idx
    embebidos = {k: ("data:image/png;base64," + base64.b64encode(v).decode("ascii")) if isinstance(v, bytes) else v
                 for k, v in archivos.items()}
    idx = archivos["indice.json"]
    html = _pagina(plantilla, idx["nombre"], idx["titulo"], _json({"archivos": embebidos}), fragmento)
    Path(salida).parent.mkdir(parents=True, exist_ok=True)
    Path(salida).write_text(html, encoding="utf-8")
    return len(html.encode())


def escribir_sitio(archivos, plantilla, carpeta):
    """index.html + datos/. Borra antes la carpeta datos/ del sitio (solo la genera este script)."""
    carpeta = Path(carpeta)
    datos = carpeta / "datos"
    if datos.exists():
        shutil.rmtree(datos)
    tam = {}
    for ruta, v in archivos.items():
        destino = datos / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        contenido = v if isinstance(v, bytes) else _json(v).encode("utf-8")
        destino.write_bytes(contenido)
        tam[ruta] = len(contenido)
    idx = archivos["indice.json"]
    html = _pagina(plantilla, idx["nombre"], idx["titulo"], None, False)
    (carpeta / "index.html").write_text(html, encoding="utf-8")
    tam["index.html"] = len(html.encode())
    return tam


def main():
    p = argparse.ArgumentParser(description="Página HTML interactiva de una o varias corridas")
    p.add_argument("carpetas", nargs="+", help="carpetas de resultados (de correr o de serie)")
    p.add_argument("--unidades", required=True)
    p.add_argument("--campo-unidad", default="NOM_MUN")
    p.add_argument("--titulo", default="Estado de México")
    p.add_argument("--ancho-px", type=int, default=2400, help="resolución del ráster en la página")
    p.add_argument("--validacion", help="carpeta de src/validar_hansen.py, para citar sus cifras en Alcances")
    p.add_argument("--salida", help="archivo HTML único, con los datos dentro")
    p.add_argument("--fragmento", action="store_true",
                   help="con --salida: sin <html>/<head>/<body> (para publicarla como Artifact)")
    p.add_argument("--sitio", help="carpeta del sitio estático (index.html + datos/), p. ej. ../docs/calculadora")
    p.add_argument("--historico", action="store_true",
                   help="descargar y agregar las coberturas anuales de 14Q e incendios del Estado de México")
    p.add_argument("--infys", default="datos/edomex/infys",
                   help="carpeta con los CSV del INFyS 2015-2020 (ver su LEEME.md), para las especies por municipio")
    p.add_argument("--incendios", default="datos/edomex/incendios_conafor_edomex.gpkg",
                   help="polígonos de incendios de CONAFOR (src/descargar_capas.py), para ubicar cada incendio")
    p.add_argument("--zona-forestal", default=None,
                   help="polígonos de uso de suelo y vegetación INEGI Serie VII (por defecto busca "
                        "usv_serie7_edomex.gpkg junto a --unidades)")
    p.add_argument("--limite-estatal", default=None,
                   help="límite estatal de INEGI para la superficie oficial (por defecto estado_mexico.gpkg "
                        "junto a --unidades; si no existe, la unión de las unidades)")
    p.add_argument("--hansen", default="datos/edomex/hansen",
                   help="recortes de Hansen GFC de src/validar_hansen.py, para comparar el bosque en Alcances")
    p.add_argument("--zona-ampliada", default=str(ZONA_AMPLIADA),
                   help="serie de la zona INEGI ampliada (C-31) para la tarjeta de superficie forestal, su evolución y "
                        "su balance; va aparte de las comparaciones. Vacío para omitirla")
    p.add_argument("--mapbiomas", default=str(MAPBIOMAS),
                   help="carpeta de la validación con MapBiomas (src/fuente_mapbiomas.py), para la superficie forestal "
                        "oficial de la plataforma, su evolución, su balance y su capa (C-30); vacío para omitirla")
    a = p.parse_args()
    if not a.salida and not a.sitio:
        p.error("falta --salida, --sitio o los dos")

    archivos = armar_datos(a.carpetas, a.unidades, a.campo_unidad, a.titulo, a.ancho_px, a.validacion,
                           a.incendios, a.infys, a.zona_forestal, a.limite_estatal, a.hansen, a.mapbiomas,
                           a.zona_ampliada)
    if a.historico:
        from historico import generar
        h = archivos["historico.json"] = generar(archivos)
        archivos["indice.json"]["archivos"] = sorted(k for k in archivos if k != "indice.json")
        # Años del histórico en el índice: la página arma su único selector de años sin bajar historico.json
        archivos["indice.json"]["historico_anios"] = {
            "cobertura": sorted(int(a) for a in h["anios"]),
            "incendios": sorted(int(a) for a, v in h["incendios"].items() if len(v) > 1),
            "incendios_estatal": sorted(int(a) for a in h["incendios"])}
        # Árboles de Impact Observatory en el primer año de la serie NDVI que también tenga cobertura anual
        serie = archivos["indice.json"].get("serie") or {}
        comunes = [x for x in serie.get("anios", []) if x in h["anios"]]
        if comunes:
            t = h["anios"].index(comunes[0])
            arboles = h["anual"]["tipos"][t]
            archivos["indice.json"]["referencias"]["io"] = {
                "anio": comunes[0], "zona_ha": round(sum(arboles[1:]) * h["ha"], 2),
                "estado_ha": round(sum(arboles) * h["ha"], 2),
                "construido_ha": round(h["anual"]["usos"][t][h["usos"].index("Zona construida")] * h["ha"], 2),
                "ruido_pct": [min(f[0] for f in h["ruido"]["pct"]), max(f[0] for f in h["ruido"]["pct"])]}
    idx = archivos["indice.json"]
    plantilla = (Path(__file__).resolve().parent / "plantilla_mapa.html").read_text(encoding="utf-8")
    resumen = (f"{len(idx['comparaciones'])} comparación(es)"
               f"{', con serie ' + idx['serie']['clave'] if idx['serie'] else ''}")
    if a.salida:
        n = escribir_archivo_unico(archivos, plantilla, a.salida, a.fragmento)
        print(f"Página en {Path(a.salida).resolve()} ({n / 1e6:.1f} MB, {resumen})")
    if a.sitio:
        tam = escribir_sitio(archivos, plantilla, a.sitio)
        inicial = tam["index.html"] + tam["indice.json"] + tam["municipios.topojson"]
        print(f"Sitio en {Path(a.sitio).resolve()} ({len(tam)} archivos, {sum(tam.values()) / 1e6:.1f} MB en total; "
              f"index + índice + municipios = {inicial / 1e3:.0f} kB; {resumen})")


if __name__ == "__main__":
    main()
