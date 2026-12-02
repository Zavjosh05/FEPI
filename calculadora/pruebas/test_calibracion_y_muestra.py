"""Regresiones de calibración con puntos de referencia y generación de la muestra."""
import sys

import numpy as np
import pandas as pd
import pytest
import rasterio
from rasterio.transform import from_origin

from conftest import RAIZ


def test_solo_los_puntos_interpretados_cuentan_para_el_umbral(monkeypatch):
    monkeypatch.syspath_prepend(str(RAIZ / "calculadora" / "src"))
    from prototipo_masa_forestal import calibrar_umbral

    ndvi = np.array([.30, .49, .80, .85])
    umbral, tabla = calibrar_umbral(ndvi, [0, 0, 1, 1])
    con_pendientes, otra = calibrar_umbral(np.r_[ndvi, .34, .35, .36], ["0", 0, "1", 1, "", " ", np.nan])
    assert con_pendientes == umbral == .50
    pd.testing.assert_frame_equal(otra, tabla)
    for invalida in ("sin revisar", 2, -1):
        with pytest.raises(ValueError, match="Clase de referencia inválida"):
            calibrar_umbral(ndvi, [0, 1, 0, invalida])
    with pytest.raises(ValueError, match="ambas clases"):
        calibrar_umbral(np.array([.2, .4, np.nan]), [0, "", 1])


def test_muestra_con_las_rutas_predeterminadas(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RAIZ / "calculadora" / "src"))
    import muestra_puntos

    monkeypatch.chdir(tmp_path)
    salida = tmp_path / "resultados" / "validacion_hansen"
    cambio = tmp_path / "resultados" / "edomex_serie_2023_2025" / "cambio_2023_2024.tif"
    for ruta in (cambio, salida / "coincidencia_2023_2024.tif"):
        ruta.parent.mkdir(parents=True)
        with rasterio.open(ruta, "w", driver="GTiff", width=2, height=2, count=1, dtype="uint8",
                           crs="EPSG:32614", transform=from_origin(450000, 2150000, 10, 10)) as raster:
            raster.write(np.ones((2, 2), dtype="uint8"), 1)
    monkeypatch.setattr(sys, "argv", ["muestra_puntos.py"])
    muestra_puntos.main()
    puntos = pd.read_csv(salida / "muestra_puntos_2023_2024.csv")
    assert len(puntos) == 4 and puntos["clase"].isna().all()
    assert puntos["estrato"].eq("bosque_estable").all()
