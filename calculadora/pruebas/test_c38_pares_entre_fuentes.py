"""C-38: balances de los pares que cruzan un cambio de fuente (src/pares_entre_fuentes.py)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "calculadora" / "src"))
import pares_entre_fuentes as pe  # noqa: E402

SERIE = RAIZ / "calculadora" / "resultados" / "edomex_serie_2010_2025_rapida"
DATOS = RAIZ / "calculadora" / "datos" / "edomex"
CUADRICULAS = RAIZ / "docs" / "calculadora" / "datos" / "cuadriculas"


def test_regla_sintetica():
    # bits: año 0 = bit 0, año 1 = bit 1. Píxeles: [solo 0, solo 1, ambos, ninguno] en dos unidades
    bits = np.array([[1, 2, 3, 0], [1, 1, 2, 3]], dtype=np.uint8)
    unidades = np.array([[1, 1, 1, 1], [2, 2, 2, 2]], dtype=np.int32)
    cu, ag = pe.conteos_y_agregado(bits, unidades, 2, [(0, 1)], f=2)
    c = cu[(0, 1)]
    # columnas: píxeles, base, pérdida, ganancia, actual
    assert c[1].tolist() == [4, 2, 1, 1, 2]
    assert c[2].tolist() == [4, 3, 2, 1, 2]
    for fila in c[1:]:  # actual = base - pérdida + ganancia
        assert fila[4] == fila[1] - fila[2] + fila[3]
    t = pe.tabla_balance(c, ["a", "b"], 0.51)
    assert t.loc[0, "otras_perdidas_ha"] == pytest.approx(0.01)
    assert t.loc[1, "cambio_neto_ha"] == pytest.approx(-0.01)
    assert (t["perdida_incendio_ha"] == 0).all()
    assert ag[(0, 1)].shape == (1, 2) and ag[(0, 1)][0, 0] == 3 and ag[(0, 1)][0, 1] == 4


@pytest.mark.parametrize("clave", ["2017_2025", "2013_2016", "2010_2012", "2012_2013"])
def test_identico_a_pares_ya_calculados(clave):
    bits = SERIE / "bosque_por_anio.tif"
    if not bits.exists() or not (DATOS / "estado_mexico.gpkg").exists():
        pytest.skip("faltan bosque_por_anio.tif o los datos del estado")
    import geopandas as gpd
    from prototipo_masa_forestal import CRS
    aoi = gpd.read_file(DATOS / "estado_mexico.gpkg").to_crs(CRS)
    uni = gpd.read_file(DATOS / "municipios_edomex.gpkg").to_crs(CRS)
    anios = list(range(2010, 2026))
    b, a = (int(x) for x in clave.split("_"))
    par = (anios.index(b), anios.index(a))
    nombres, conteos, cuad, _ = pe.calcular(bits, aoi, uni, "NOM_MUN", [par], log=lambda *x: None)
    mio = pe.tabla_balance(conteos[par], nombres, 0.51)
    ref = pd.read_csv(SERIE / f"balance_{clave}.csv")
    pd.testing.assert_frame_equal(mio, ref, check_dtype=False)
    png = CUADRICULAS / f"cambio_{clave}.png"
    if png.exists():
        assert pe.png_cuadricula(cuad[par]) == png.read_bytes()
