"""Serie de hasta 16 años (2010-2025), pares clave y metadatos multi-sensor (C-23).

Todas las pruebas son sintéticas (sin red ni Chromium).
"""
import io
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import rasterio
from odc.geo.geobox import GeoBox
from PIL import Image
from rasterio.transform import from_origin
from shapely.geometry import box

from conftest import RAIZ

sys.path.insert(0, str(RAIZ / "calculadora" / "src"))
import mapa_interactivo as mi  # noqa: E402
import prototipo_masa_forestal as pm  # noqa: E402


def _malla_y_capas(n=32):
    x0, y0 = 450_000.0, 2_150_000.0
    gb = GeoBox((n, n), from_origin(x0, y0, pm.RES, pm.RES), pm.CRS)

    def caja(c0, r0, c1, r1):
        return box(x0 + c0 * pm.RES, y0 - r1 * pm.RES, x0 + c1 * pm.RES, y0 - r0 * pm.RES)

    aoi = gpd.GeoDataFrame(geometry=[caja(0, 0, n, n)], crs=pm.CRS)
    uni = gpd.GeoDataFrame(
        {"NOM_MUN": ["Norte", "Sur"]},
        geometry=[caja(0, 0, n, n // 2), caja(0, n // 2, n, n)],
        crs=pm.CRS,
    )
    zf = gpd.GeoDataFrame(
        {"CLAVE": ["BP", "BQ"], "_clave": np.array([1, 2], dtype="int16")},
        geometry=[caja(0, 0, n // 2, n), caja(n // 2, 0, n, n)],
        crs=pm.CRS,
    )
    capas = pm.CapasVector(aoi, zona_forestal=zf, unidades=uni)
    bloques = [
        pm.Bloque(0, n // 2, 0, n // 2, "T1"),
        pm.Bloque(0, n // 2, n // 2, n, "T1"),
        pm.Bloque(n // 2, n, 0, n // 2, "T1"),
        pm.Bloque(n // 2, n, n // 2, n, "T1"),
    ]
    return gb, capas, bloques, caja, ["Norte", "Sur"], ["BP", "BQ"]


def _ndvis_sinteticos(anios, n=32):
    """Genera arreglos NDVI donde cada columna t pierde o gana bosque en el año t."""
    ndvis = {}
    for t, anio in enumerate(anios):
        arr = np.full((n, n), 0.25, dtype="float32")
        # Franja t (dos columnas por año si caben): solo tiene bosque exactamente en el año t
        # Para que el encadenamiento siempre cambie, saltamos de 0.25 a 0.80 (> umbral 0.51 y delta >= 0.10)
        c0 = (2 * t) % n
        arr[:n // 2, c0:min(c0 + 2, n)] = 0.80
        # Mitad inferior: bosque continuo desde 2010 que pierde dos columnas cada año t >= 1
        arr[n // 2:, :] = 0.80
        for k in range(1, t + 1):
            ck = (2 * (k - 1)) % n
            arr[n // 2:, ck:min(ck + 2, n)] = 0.20
        ndvis[anio] = arr
    return ndvis


def test_pares_clave_consecutivos_lapso_hitos_sin_duplicados():
    anios16 = list(range(2010, 2026))
    pares = pm.pares_clave(anios16)
    esperados_anios = (
        [(a, a + 1) for a in range(2010, 2025)]
        + [(2010, 2025), (2010, 2016), (2017, 2025), (2020, 2025), (2023, 2025)]
    )
    esperados = sorted({(anios16.index(a), anios16.index(b)) for a, b in esperados_anios})
    assert pares == esperados
    assert len(pares) == len(set(pares)) == 20
    assert pares == sorted(pares)

    # Serie corta 2023-2025: el hito (2023, 2025) coincide con el lapso completo y no se duplica
    assert pm.pares_clave([2023, 2024, 2025]) == [(0, 1), (0, 2), (1, 2)]

    # Serie de 2 años: un solo par
    assert pm.pares_clave([2024, 2025]) == [(0, 1)]

    # Serie parcial 2015-2025: solo incluye los hitos cuyos dos extremos están presentes
    pares_parcial = pm.pares_clave(list(range(2015, 2026)))
    pares_parcial_anios = {(2015 + i, 2015 + j) for i, j in pares_parcial}
    assert (2010, 2016) not in pares_parcial_anios
    assert (2015, 2025) in pares_parcial_anios
    assert (2017, 2025) in pares_parcial_anios
    assert (2020, 2025) in pares_parcial_anios
    assert (2023, 2025) in pares_parcial_anios


def test_metadatos_fuentes_anios_esquema_rapidas_y_estandar():
    anios = list(range(2010, 2026))
    rap = pm.metadatos_fuentes_anios(anios, "rapidas")
    est = pm.metadatos_fuentes_anios(anios, "estandar")
    s2_def = pm.metadatos_fuentes_anios(anios, None)
    assert est == s2_def
    assert list(rap.keys()) == [str(a) for a in anios]

    claves_req = {"sensor", "grupo", "resolucion_m", "calidad", "nota"}
    for d in (rap, est):
        for a in anios:
            assert set(d[str(a)].keys()) == claves_req

    # 2010-2011
    for a in ("2010", "2011"):
        for d in (rap, est):
            assert d[a] == {
                "sensor": "Landsat 5/7",
                "grupo": "landsat",
                "resolucion_m": 30,
                "calidad": "media",
                "nota": "Compuesto Landsat Collection 2 armonizado (30 m remuestreado a 10 m)",
            }

    # 2012 (SLC-off)
    for d in (rap, est):
        assert d["2012"] == {
            "sensor": "Landsat 7 SLC-off",
            "grupo": "landsat",
            "resolucion_m": 30,
            "calidad": "baja",
            "nota": "Solo Landsat 7 ETM+ (SLC-off, bandas interpoladas): menor calidad",
        }

    # 2013-2016
    for a in ("2013", "2014", "2015", "2016"):
        for d in (rap, est):
            assert d[a] == {
                "sensor": "Landsat 8",
                "grupo": "landsat",
                "resolucion_m": 30,
                "calidad": "media",
                "nota": "Compuesto Landsat 8 OLI armonizado (30 m remuestreado a 10 m)",
            }

    # 2017-2025: rapidas vs estandar
    for a in map(str, range(2017, 2026)):
        assert rap[a] == {
            "sensor": "Sentinel-2 Q4",
            "grupo": "sentinel2",
            "resolucion_m": 20,
            "calidad": "alta",
            "nota": "Mosaico trimestral Q4 de Sentinel-2 armonizado (20 m → 10 m)",
        }
        assert est[a] == {
            "sensor": "Sentinel-2",
            "grupo": "sentinel2",
            "resolucion_m": 10,
            "calidad": "alta",
            "nota": "Compuesto Sentinel-2 L2A de noviembre-diciembre (10 m)",
        }


def test_calcular_por_bloques_16_anios_uint16_bits_y_pares_clave(tmp_path):
    assert pm.MAX_ANIOS == 16
    anios = list(range(2010, 2026))
    n = 32
    gb, capas, bloques, caja, nombres, claves = _malla_y_capas(n)
    ndvis = _ndvis_sinteticos(anios, n)

    # Incendio en el último periodo (p = 15 -> bit 14 de qbits, > 7) sobre las columnas que se pierden en 2025
    geom_inc = caja(28, n // 2, 30, n)
    incendios = [("INC-2025", pd.Timestamp("2025-04-10"), geom_inc, 15)]

    def leer_ndvi(anio, b):
        return ndvis[anio][b.ventana], 1

    def leer_dnbr(geom, fecha):
        return (slice(0, n), slice(0, n)), np.full((n, n), 0.50, dtype="float32")

    out_clave = tmp_path / "serie_clave"
    out_clave.mkdir()
    res_clave = pm.calcular_por_bloques(
        gb, bloques, capas, leer_ndvi, leer_dnbr, incendios, nombres,
        anios=anios, umbral=0.51, margen=0.10, umbral_dnbr=pm.UMBRAL_DNBR,
        salida=out_clave, firma={"test": "16_clave"}, log=lambda *_: None,
        claves=claves, capas_serie=True, pares="clave",
    )
    res_clave.progreso.borrar()

    # Exactamente los 20 pares clave
    assert sorted(res_clave.pares.keys()) == pm.pares_clave(anios)
    assert len(res_clave.pares) == 20
    assert (out_clave / "cambio_2010_2025.tif").exists()
    assert (out_clave / "cambio_2017_2025.tif").exists()
    assert not (out_clave / "cambio_2011_2019.tif").exists()

    # bosque_por_anio.tif debe ser uint16 y recuperar exactamente los 16 bits por píxel
    with rasterio.open(out_clave / "bosque_por_anio.tif") as src:
        assert src.dtypes[0] == "uint16"
        bits = src.read(1)
    assert bits.dtype == np.uint16

    esperados = pm.mascaras_serie([ndvis[a] for a in anios], 0.51, 0.10, np.ones((n, n), dtype=bool))
    for t in range(len(anios)):
        recuperado = ((bits >> np.uint16(t)) & np.uint16(1)).astype(bool)
        np.testing.assert_array_equal(recuperado, esperados[t], err_msg=f"Bit {t} ({anios[t]}) no coincide")

    # El incendio del periodo 15 (bit 14 en qbits uint16) debe aparecer como pérdida por incendio en 2024->2025
    with rasterio.open(out_clave / "cambio_2024_2025.tif") as src:
        cambio_ultimo = src.read(1)
    assert (cambio_ultimo[n // 2:, 28:30] == pm.PERD_INCENDIO).all()
    assert res_clave.pares[(14, 15)].balance["perdida_incendio_ha"].sum() > 0

    # anio_perdida.tif registra los años 2011..2025 (11..25) en uint8
    with rasterio.open(out_clave / "anio_perdida.tif") as src:
        assert src.dtypes[0] == "uint8"
        ap = src.read(1)
    assert int(ap[n // 2, 0]) == 11     # perdido en 2011 (2011 - 2000)
    assert int(ap[n // 2, 28]) == 25    # perdido en 2025 (2025 - 2000)

    # tabla_serie y tabla_tendencia funcionan limpiamente con pares="clave"
    tserie = pm.tabla_serie(res_clave)
    ttend = pm.tabla_tendencia(tserie)
    assert sorted(tserie["anio"].unique()) == anios
    assert not ttend.empty

    # Validación: 17 años excede MAX_ANIOS
    with pytest.raises(ValueError):
        pm.calcular_por_bloques(
            gb, bloques, capas, leer_ndvi, leer_dnbr, [], nombres,
            anios=list(range(2010, 2027)), umbral=0.51, margen=0.10, umbral_dnbr=pm.UMBRAL_DNBR,
            salida=tmp_path / "excede", firma={"test": "17"}, log=lambda *_: None,
        )


def test_retrocompatibilidad_ocho_anios_usa_uint8(tmp_path):
    anios = list(range(2018, 2026))  # exactamente 8 años
    n = 16
    gb, capas, bloques, _, nombres, claves = _malla_y_capas(n)
    ndvis = _ndvis_sinteticos(anios, n)

    out = tmp_path / "serie_8"
    out.mkdir()
    res = pm.calcular_por_bloques(
        gb, bloques, capas,
        leer_ndvi=lambda anio, b: (ndvis[anio][b.ventana], 1),
        leer_dnbr=lambda geom, fecha: None,
        incendios=[], nombres=nombres, anios=anios, umbral=0.51, margen=0.10,
        umbral_dnbr=pm.UMBRAL_DNBR, salida=out, firma={"test": "8_anios"},
        log=lambda *_: None, claves=claves, capas_serie=True,
    )
    res.progreso.borrar()

    # Con <= 8 años: todos los pares por defecto (8 * 7 / 2 = 28) y bosque_por_anio.tif en uint8
    assert len(res.pares) == 28
    with rasterio.open(out / "bosque_por_anio.tif") as src:
        assert src.dtypes[0] == "uint8"
        bits = src.read(1)
    esperados = pm.mascaras_serie([ndvis[a] for a in anios], 0.51, 0.10, np.ones((n, n), dtype=bool))
    for t in range(8):
        np.testing.assert_array_equal(((bits >> np.uint8(t)) & np.uint8(1)).astype(bool), esperados[t])


def test_mapa_interactivo_contar_uso_y_preparar_serie_16_anios_uint16(tmp_path):
    anios = list(range(2010, 2026))  # 16 años
    n = 32
    gb, capas, bloques, _, nombres, claves = _malla_y_capas(n)
    ndvis = _ndvis_sinteticos(anios, n)

    out = tmp_path / "serie_16"
    out.mkdir()
    res = pm.calcular_por_bloques(
        gb, bloques, capas,
        leer_ndvi=lambda anio, b: (ndvis[anio][b.ventana], 1),
        leer_dnbr=lambda geom, fecha: None,
        incendios=[], nombres=nombres, anios=anios, umbral=0.51, margen=0.10,
        umbral_dnbr=pm.UMBRAL_DNBR, salida=out, firma={"test": "mi_16"},
        log=lambda *_: None, claves=claves, capas_serie=True, pares="clave",
    )
    res.progreso.borrar()

    # Escribir los archivos esperados por preparar_serie
    cola = f"{anios[0]}_{anios[-1]}"
    tserie = pm.tabla_serie(res)
    ttend = pm.tabla_tendencia(tserie)
    tserie.to_csv(out / f"serie_{cola}.csv", index=False)
    ttend.to_csv(out / f"tendencia_{cola}.csv", index=False)
    meta = {
        "anios": anios,
        "ventana": ["11-01", "12-31"],
        "umbral_ndvi": 0.51,
        "fuentes": "rapidas",
        "fuentes_anios": pm.metadatos_fuentes_anios(anios, "rapidas"),
        "escenas": {str(a): 4 for a in anios},
        "incendios_por_periodo": {f"{anios[p - 1]}_{anios[p]}": 0 for p in range(1, len(anios))},
        "zona_forestal_ha": round(res.zona_ha, 2),
        "clases_forestales": pm.CLASES_FORESTALES,
        "fecha": "2026-12-15T12:00:00",
    }
    (out / f"serie_{cola}.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")

    # 1. contar_uso procesa los 16 bits sin truncar a uint8
    with rasterio.open(out / "bosque_por_anio.tif") as src:
        bits = src.read(1)
    assert bits.dtype == np.uint16
    grupo = np.ones((n, n), dtype=np.uint8)
    unidad = np.ones((n, n), dtype=np.uint16)
    conteo = mi.contar_uso(grupo, unidad, bits, n_unidades=1, n_anios=16)
    assert conteo.shape == (2, 16, len(mi.RESUMEN_USO))
    for t in range(16):
        esperado_copa = int((((bits >> np.uint16(t)) & np.uint16(1)) == 1).sum())
        esperado_sin = n * n - esperado_copa
        assert int(conteo[1, t, 0]) == esperado_copa, f"zona_con_copa año {anios[t]}"
        assert int(conteo[1, t, 1]) == esperado_sin, f"zona_sin_copa año {anios[t]}"

    # 2. preparar_serie genera 16 bosque_AAAA.png, anio_perdida.png válido y fuentes_anios completo
    ligero, por_anio, tendencias, pngs = mi.preparar_serie(out, f=2)
    assert ligero["anios"] == anios
    assert ligero["paso_perdida"] == 17  # 255 // 15 == 17
    assert len(por_anio) == 16
    assert "fuentes_anios" in ligero
    assert list(ligero["fuentes_anios"].keys()) == [str(a) for a in anios]
    assert ligero["fuentes_anios"]["2012"]["calidad"] == "baja"
    assert ligero["fuentes_anios"]["2025"]["sensor"] == "Sentinel-2 Q4"
    assert ligero["fuentes_anios"]["2025"]["resolucion_m"] == 20

    # Deben existir los 16 PNG de bosque + anio_perdida.png
    for a in anios:
        assert f"bosque_{a}.png" in pngs
    assert "anio_perdida.png" in pngs

    # Verificar que los bits altos (p. ej. 2025, bit 15) sí se reflejan en bosque_2025.png
    img_2025 = np.array(Image.open(io.BytesIO(pngs["bosque_2025.png"])))
    assert img_2025.shape == (n // 2, n // 2)
    # En la fila 0 de celdas (filas 0..1), las columnas 30..31 (celda col 15) tienen bosque en 2025 (bit 15)
    assert img_2025[0, 15] == 4 * mi.PASO_CLASES
    # Las columnas 0..1 (celda col 0) NO tienen bosque en 2025
    assert img_2025[0, 0] == 0

    # anio_perdida.png: pérdida en 2025 (t=15) -> 15 * 17 = 255; pérdida en 2011 (t=1) -> 1 * 17 = 17
    img_ap = np.array(Image.open(io.BytesIO(pngs["anio_perdida.png"])))
    assert int(img_ap[n // 4, 0]) == 1 * 17
    assert int(img_ap[n // 4, 14]) == 15 * 17

    # 3. Fallback: si serie_*.json no trae fuentes_anios, preparar_serie lo sintetiza
    meta_sin = {k: v for k, v in meta.items() if k != "fuentes_anios"}
    meta_sin["fuentes"] = "estandar"
    (out / f"serie_{cola}.json").write_text(json.dumps(meta_sin, ensure_ascii=False), encoding="utf-8")
    ligero2, _, _, _ = mi.preparar_serie(out, f=2)
    assert ligero2["fuentes_anios"]["2025"]["sensor"] == "Sentinel-2"
    assert ligero2["fuentes_anios"]["2025"]["resolucion_m"] == 10
    assert ligero2["fuentes_anios"]["2012"]["sensor"] == "Landsat 7 SLC-off"
