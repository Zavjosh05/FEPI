"""
Compuestos anuales de NDVI guardados en disco (C-23)
=====================================================

Cada año se lee de internet una sola vez: su compuesto de NDVI se guarda en
``<carpeta>/ndvi_<año>.tif`` y las corridas lo leen por ventanas en lugar de volver a bajar las
escenas. Junto a él:

    ndvi_<año>.json            todo lo que cambia el resultado (fuente, cálculo, ventana, nubes,
                               escenas por tesela, formato), la malla (CRS, transform, forma), el
                               recorte, las escenas usadas, el avance por bloques y la fecha
    ndvi_<año>.escenas.json.gz las escenas STAC completas (las mismas que usó el compuesto; con
                               ellas se alinean los bloques y se leen los rasgos del clasificador)

Valores del GeoTIFF (float32, mosaico de 512, zstd con predictor de punto flotante, sin pérdida):
  - NDVI tal cual lo calculó el motor (mismos bits que sin caché);
  - NaN: dentro del recorte pero sin ninguna observación válida (nubes en todas las escenas);
  - -9999 (nodata del archivo): fuera del recorte o en un bloque que no se ha calculado. Las
    corridas no pueden usar esos píxeles: si los necesitan, se detienen con un error.
Con ``formato="int16"`` (opcional, con pérdida): NDVI × 10000 redondeado, -32767 sin
observación y -32768 fuera del recorte.

Este módulo no lee nada de internet: solo guarda y lee. El cálculo de cada bloque lo hace el
motor (``prototipo_masa_forestal.generar_compuesto``) o cualquier otra fuente (p. ej. Landsat).
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

import numpy as np

VERSION_FORMATO = 1
FUERA_F32 = -9999.0
FUERA_I16, SIN_OBS_I16, ESCALA_I16 = -32768, -32767, 10000
FORMATOS = ("float32", "int16")
TAM_MOSAICO = 512


class ErrorCompuesto(ValueError):
    """El compuesto guardado no sirve para lo que se pide (otros parámetros, otra malla, no cubre)."""


def rutas(carpeta, anio):
    carpeta = Path(carpeta)
    return (carpeta / f"ndvi_{anio}.tif", carpeta / f"ndvi_{anio}.json",
            carpeta / f"ndvi_{anio}.escenas.json.gz")


def clave(parametros) -> str:
    """Huella corta de los parámetros que cambian el resultado."""
    texto = json.dumps(parametros, sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(texto.encode("utf-8")).hexdigest()[:12]


def _canonico(v):
    return json.loads(json.dumps(v))


def _distintos(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def _escribir_json(ruta, datos):
    tmp = ruta.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, ruta)


def _perfil(malla, formato):
    alto, ancho = malla["forma"]
    perfil = dict(driver="GTiff", height=alto, width=ancho, count=1, crs=malla["crs"],
                  transform=_affine(malla["transform"]), compress="zstd", zstd_level=9,
                  tiled=True, blockxsize=TAM_MOSAICO, blockysize=TAM_MOSAICO,
                  sparse_ok=True, bigtiff="IF_SAFER")
    if formato == "float32":
        perfil.update(dtype="float32", predictor=3, nodata=FUERA_F32)
    else:
        perfil.update(dtype="int16", predictor=2, nodata=FUERA_I16)
    return perfil


def _affine(t):
    from affine import Affine
    return Affine(*t[:6])


def malla_de(geobox) -> dict:
    """Malla de un GeoBox de odc-geo: CRS, transform (6 números) y forma (filas, columnas)."""
    t = geobox.affine
    return {"crs": str(geobox.crs), "transform": [t.a, t.b, t.c, t.d, t.e, t.f],
            "forma": [int(geobox.shape[0]), int(geobox.shape[1])]}


def desfase(malla_compuesto, malla_corrida):
    """(filas, columnas) que hay que sumar a una ventana de la corrida para leerla del compuesto.
    Error si las mallas no coinciden (otro CRS, otra resolución o píxeles desfasados)."""
    a, b = malla_compuesto, malla_corrida
    ta, tb = a["transform"], b["transform"]
    if str(a["crs"]).upper() != str(b["crs"]).upper():
        raise ErrorCompuesto(f"la malla no coincide: el compuesto está en {a['crs']} y la corrida en {b['crs']}")
    if any(abs(ta[k] - tb[k]) > 1e-9 for k in (0, 1, 3, 4)):
        raise ErrorCompuesto(f"la malla no coincide: píxel {ta[0]} x {ta[4]} en el compuesto y "
                             f"{tb[0]} x {tb[4]} en la corrida")
    dc, dr = (tb[2] - ta[2]) / ta[0], (tb[5] - ta[5]) / ta[4]
    if abs(dc - round(dc)) > 1e-6 or abs(dr - round(dr)) > 1e-6:
        raise ErrorCompuesto(f"la malla no coincide: la corrida está desfasada ({dc:.3f}, {dr:.3f}) "
                             "píxeles respecto del compuesto (los bordes deben caer en múltiplos de 10 m)")
    return int(round(dr)), int(round(dc))


def codificar(valores, cubierto, formato):
    """Arreglo a escribir: valores (float32, NaN = sin observación) dentro de `cubierto` y el
    nodata del archivo fuera."""
    valores = np.asarray(valores, dtype="float32")
    if formato == "float32":
        return np.where(cubierto, valores, np.float32(FUERA_F32)).astype("float32")
    with np.errstate(invalid="ignore"):
        q = np.round(np.clip(valores, -3.2766, 3.2767) * ESCALA_I16)
    q = np.where(np.isnan(valores), SIN_OBS_I16, q)
    return np.where(cubierto, q, FUERA_I16).astype("int16")


def decodificar(arr, formato):
    """(valores float32 con NaN fuera y sin observación, cubierto)."""
    if formato == "float32":
        cubierto = arr != np.float32(FUERA_F32)
        return np.where(cubierto, arr, np.float32(np.nan)).astype("float32", copy=False), cubierto
    cubierto = arr != FUERA_I16
    vals = arr.astype("float32") / np.float32(ESCALA_I16)
    vals[(arr == SIN_OBS_I16) | ~cubierto] = np.nan
    return vals, cubierto


def guardar_escenas(ruta, items):
    """Escenas STAC (pystac.Item o dict) comprimidas; regresa su huella."""
    dicts = [it if isinstance(it, dict) else it.to_dict(transform_hrefs=False) for it in items]
    datos = json.dumps(dicts, sort_keys=True).encode("utf-8")
    tmp = Path(str(ruta) + ".tmp")
    with gzip.open(tmp, "wb", compresslevel=6) as f:
        f.write(datos)
    os.replace(tmp, ruta)
    return hashlib.sha1(datos).hexdigest()[:16]


def leer_escenas(ruta):
    import pystac
    with gzip.open(ruta, "rb") as f:
        dicts = json.loads(f.read().decode("utf-8"))
    return [pystac.Item.from_dict(d, preserve_dict=False, migrate=False) for d in dicts]


class Compuesto:
    """Compuesto terminado, abierto para leer ventanas."""

    def __init__(self, carpeta, anio, datos):
        self.anio = anio
        self.ruta, self.ruta_json, self.ruta_escenas = rutas(carpeta, anio)
        self.datos = datos
        self.formato = datos["parametros"]["formato"]
        self.malla = datos["malla"]
        self.recorte = datos["recorte"]
        self.complementos = []
        self._items = None

    def agregar_complemento(self, otro):
        """C-31: otro compuesto del mismo año con los mismos parámetros, malla y escenas que guarda
        otros píxeles (p. ej. solo las claves que le faltan a este para una zona forestal más grande).
        `leer` llena con él lo que este no cubre; como el NDVI de cada píxel solo depende de las
        escenas, los dos juntos dan los mismos valores que un solo compuesto de la zona entera."""
        for nombre, a, b in (("parámetros", self.datos["parametros"], otro.datos["parametros"]),
                             ("malla", self.malla, otro.malla),
                             ("escenas", self.datos["escenas"]["ids"], otro.datos["escenas"]["ids"])):
            if a != b:
                raise ErrorCompuesto(f"{otro.ruta_json} no complementa a {self.ruta_json}: tiene otra {nombre}"
                                     if nombre != "parámetros" else
                                     f"{otro.ruta_json} no complementa a {self.ruta_json}: tiene otros parámetros")
        self.complementos.append(otro)

    @property
    def items(self):
        if self._items is None:
            self._items = leer_escenas(self.ruta_escenas)
        return self._items

    def leer(self, r0, r1, c0, c1):
        """Ventana [r0:r1, c0:c1] en filas y columnas del compuesto (puede salirse de la malla).
        Regresa (valores float32, cubierto)."""
        import rasterio
        from rasterio.windows import Window
        alto, ancho = self.malla["forma"]
        forma = (r1 - r0, c1 - c0)
        fuera = FUERA_F32 if self.formato == "float32" else FUERA_I16
        arr = np.full(forma, fuera, dtype=self.formato)
        rr0, rr1, cc0, cc1 = max(r0, 0), min(r1, alto), max(c0, 0), min(c1, ancho)
        if rr0 < rr1 and cc0 < cc1:
            with rasterio.open(self.ruta) as src:
                arr[rr0 - r0:rr1 - r0, cc0 - c0:cc1 - c0] = src.read(
                    1, window=Window(cc0, rr0, cc1 - cc0, rr1 - rr0))
        vals, cubierto = decodificar(arr, self.formato)
        for otro in self.complementos:
            if cubierto.all():
                break
            v2, c2 = otro.leer(r0, r1, c0, c1)
            usar = c2 & ~cubierto
            vals[usar] = v2[usar]
            cubierto = cubierto | usar
        return vals, cubierto


def leer_json(carpeta, anio):
    ruta = rutas(carpeta, anio)[1]
    if not ruta.exists():
        return None
    return json.loads(ruta.read_text(encoding="utf-8"))


def abrir(carpeta, anio, parametros):
    """Compuesto terminado del año con esos parámetros; None si no existe o está a medias.
    ErrorCompuesto si existe con otros parámetros (nunca se mezclan compuestos distintos)."""
    datos = leer_json(carpeta, anio)
    if datos is None:
        return None
    comprobar_parametros(datos, parametros, rutas(carpeta, anio)[1])
    if datos.get("estado") != "completo":
        return None
    if not rutas(carpeta, anio)[0].exists() or not rutas(carpeta, anio)[2].exists():
        raise ErrorCompuesto(f"{rutas(carpeta, anio)[1]} dice que el compuesto está completo pero falta "
                             "su .tif o su .escenas.json.gz; bórralo y vuelve a generarlo")
    return Compuesto(carpeta, anio, datos)


def comprobar_parametros(datos, parametros, ruta):
    guardados, pedidos = datos.get("parametros", {}), _canonico(parametros)
    if guardados != pedidos:
        dif = _distintos(guardados, pedidos)
        detalle = "; ".join(f"{k}: guardado {guardados.get(k)!r}, pedido {pedidos.get(k)!r}" for k in dif)
        raise ErrorCompuesto(f"{ruta} es un compuesto con otros parámetros ({detalle}). No se mezclan "
                             "compuestos distintos: usa otra carpeta de --compuestos para estos parámetros")


class Escritor:
    """Crea un compuesto, o retoma uno interrumpido, bloque por bloque.

    El avance vive en el propio JSON (``estado: incompleto`` y la lista de bloques hechos): cada
    bloque se escribe primero en el GeoTIFF y luego se anota, así que si la corrida se corta a la
    mitad de un bloque, ese bloque se vuelve a calcular. Al terminar se reescribe el GeoTIFF de
    corrido (sin los mosaicos que quedaron viejos al escribir bloques que comparten mosaico) y el
    JSON pasa a ``completo``.
    """

    def __init__(self, carpeta, anio, parametros, malla, items, recorte, *, bloques_total,
                 info=None, reiniciar=False, log=print):
        import rasterio
        self.carpeta = Path(carpeta)
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.anio, self.log = anio, log
        self.ruta, self.ruta_json, self.ruta_escenas = rutas(carpeta, anio)
        parametros, malla, recorte = _canonico(parametros), _canonico(malla), _canonico(recorte)
        self.formato = parametros["formato"]
        if self.formato not in FORMATOS:
            raise ErrorCompuesto(f"formato {self.formato!r} desconocido; usa uno de {FORMATOS}")
        ids = [it["id"] if isinstance(it, dict) else it.id for it in items]
        previo = leer_json(carpeta, anio)
        if previo is not None and reiniciar:
            for r in (self.ruta, self.ruta_json, self.ruta_escenas):
                r.unlink(missing_ok=True)
            previo = None
        if previo is not None:
            comprobar_parametros(previo, parametros, self.ruta_json)
            if previo.get("estado") == "completo":
                raise ErrorCompuesto(f"{self.ruta_json} ya está completo")
            cambios = [n for n, a, b in (("malla", previo["malla"], malla), ("recorte", previo["recorte"], recorte),
                                         ("escenas", previo["escenas"]["ids"], ids)) if a != b]
            if cambios or not self.ruta.exists():
                raise ErrorCompuesto(
                    f"{self.ruta_json} es un compuesto a medias con otra {', '.join(cambios) or 'imagen'} "
                    "(otra zona o el catálogo cambió). Termínalo con el mismo comando o usa --reiniciar")
            self.datos = previo
            log(f"  Retomando el compuesto {anio}: {len(previo['bloques']['hechos'])} de "
                f"{previo['bloques']['total']} bloques ya calculados")
            return
        huella = guardar_escenas(self.ruta_escenas, items)
        with rasterio.open(self.ruta, "w", **_perfil(malla, self.formato)):
            pass
        self.datos = {
            "version_formato": VERSION_FORMATO, "anio": anio, "clave": clave(parametros),
            "parametros": parametros, "malla": malla, "recorte": recorte,
            "escenas": {"n": len(ids), "ids": ids, "sha1": huella, "archivo": self.ruta_escenas.name},
            **(_canonico(info) if info else {}),
            "bloques": {"total": bloques_total, "hechos": []},
            "estado": "incompleto", "inicio": datetime.now().isoformat(timespec="seconds"),
        }
        _escribir_json(self.ruta_json, self.datos)

    def hecho(self, id_bloque):
        return id_bloque in self.datos["bloques"]["hechos"]

    def escribir(self, id_bloque, r0, c0, valores, cubierto):
        """Escribe un bloque y lo anota como hecho (solo bloques leídos sin fallas)."""
        import rasterio
        from rasterio.windows import Window
        arr = codificar(valores, cubierto, self.formato)
        with rasterio.open(self.ruta, "r+") as dst:
            dst.write(arr, 1, window=Window(c0, r0, arr.shape[1], arr.shape[0]))
        self.datos["bloques"]["hechos"].append(id_bloque)
        _escribir_json(self.ruta_json, self.datos)

    def terminar(self, extra=None):
        """Compacta el GeoTIFF, cuenta píxeles y marca el compuesto como completo."""
        import rasterio
        tmp = self.ruta.with_suffix(".tif.tmp")
        cubiertos = con_dato = 0
        with rasterio.open(self.ruta) as src:
            perfil = _perfil(self.datos["malla"], self.formato)
            with rasterio.open(tmp, "w", **perfil) as dst:
                for _, w in src.block_windows(1):
                    arr = src.read(1, window=w)
                    vals, cub = decodificar(arr, self.formato)
                    cubiertos += int(cub.sum())
                    con_dato += int((cub & ~np.isnan(vals)).sum())
                    if cub.any():
                        dst.write(arr, 1, window=w)
        os.replace(tmp, self.ruta)
        self.datos.update(extra or {})
        self.datos["pixeles"] = {"cubiertos": cubiertos, "con_dato": con_dato}
        self.datos["bytes"] = self.ruta.stat().st_size
        self.datos["estado"] = "completo"
        self.datos["fin"] = datetime.now().isoformat(timespec="seconds")
        _escribir_json(self.ruta_json, self.datos)
        return Compuesto(self.carpeta, self.anio, self.datos)
