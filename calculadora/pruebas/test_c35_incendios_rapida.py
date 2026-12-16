"""C-35 (parte 2): una serie rápida más corta, corrida con --incendios, aporta sus comparaciones a la página.

Sin red ni corridas: carpetas sintéticas en tmp_path con los archivos que lee `mapa_interactivo.py`
(balance_*.csv, corrida_*.json, cambio_*.tif, serie_*.json/csv e incendios_dnbr.csv). Se comprueba la regla de
unión (la oficial gana; entre rápidas, la que midió los incendios), que la complementaria no cambia la serie
principal y que su bosque debe cuadrar con el de la principal (±0.5 ha por unidad) o la página no se arma.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import mapa_interactivo as mi  # noqa: E402

UNIDADES = ["Amecameca", "Tlalmanalco"]
# Bosque de cada año y unidad (el mismo en todas las carpetas: es la misma cadena)
BOSQUE = {2017: [100.0, 200.0], 2018: [98.0, 199.0], 2019: [95.0, 197.5], 2020: [96.0, 196.0]}


def _carpeta(raiz, nombre, anios, pares, fuentes="rapidas", incendios=None, ajuste=None):
    c = raiz / nombre
    c.mkdir()
    (c / f"serie_{anios[0]}_{anios[-1]}.json").write_text(json.dumps({"anios": anios, "fuentes": fuentes}), encoding="utf-8")
    (c / f"serie_{anios[0]}_{anios[-1]}.csv").write_text("anio,unidad\n", encoding="utf-8")
    import rasterio
    from rasterio.transform import from_origin
    for a, b in pares:
        clave = f"{a}_{b}"
        filas = []
        for k, u in enumerate(UNIDADES):
            base, actual = BOSQUE[a][k], BOSQUE[b][k]
            if ajuste and ajuste[0] == clave and ajuste[1] == u:
                actual += ajuste[2]
            inc = 1.0 if incendios is not None and clave in incendios else 0.0
            perd, gan = max(base - actual, 0) + 0.5, 0.5 + max(actual - base, 0)
            filas.append({"unidad": u, "umbral_ndvi": 0.51, "bosque_base_ha": base, "perdida_incendio_ha": inc,
                          "otras_perdidas_ha": perd - inc, "ganancia_ha": gan, "bosque_afectado_por_fuego_ha": inc,
                          "bosque_actual_ha": actual, "cambio_neto_ha": actual - base})
        pd.DataFrame(filas).to_csv(c / f"balance_{clave}.csv", index=False)
        (c / f"corrida_{clave}.json").write_text(json.dumps({"serie": True, "escenas": {str(a): 3, str(b): 4}}),
                                                 encoding="utf-8")
        arr = np.ones((8, 8), dtype=np.uint8)
        with rasterio.open(c / f"cambio_{clave}.tif", "w", driver="GTiff", height=8, width=8, count=1, dtype="uint8",
                           crs="EPSG:32614", transform=from_origin(500_000, 2_100_000, 10, 10)) as dst:
            dst.write(arr, 1)
    if incendios is not None:
        filas = [{"incendio": f"I-{p}-{i}", "periodo": p, "fecha_inicio": f"{p[-4:]}-03-0{i + 1}", "poligono_ha": 10.0,
                  "quemado_dnbr_ha": 4.0, "quemado_en_bosque_ha": 2.0, "perdido_al_cierre_ha": 1.0}
                 for p, n in incendios.items() for i in range(n)]
        pd.DataFrame(filas).to_csv(c / "incendios_dnbr.csv", index=False)
    return c


@pytest.fixture
def carpetas(tmp_path):
    principal = _carpeta(tmp_path, "edomex_serie_rapida", [2017, 2018, 2019, 2020],
                         [(2017, 2018), (2018, 2019), (2019, 2020), (2017, 2020)])
    # La complementaria mide incendios; 2018_2019 no tiene polígonos (como 2017 → 2018 en la corrida real)
    complementaria = _carpeta(tmp_path, "edomex_serie_incendios", [2018, 2019, 2020],
                              [(2018, 2019), (2019, 2020), (2018, 2020)], incendios={"2019_2020": 2, "2018_2020": 2})
    oficial = _carpeta(tmp_path, "edomex_serie_oficial", [2019, 2020], [(2019, 2020)], fuentes="estandar",
                       incendios={"2019_2020": 3})
    return principal, complementaria, oficial


def _por_clave(periodos):
    return {p["clave"]: p for p in periodos}


def test_c35_gana_entre_rapidas_la_que_midio_incendios():
    rapida = {"metodo": "rapida", "serie": True}
    con_inc = {"metodo": "rapida", "serie": True, "incendios_medidos": True}
    oficial = {"metodo": "oficial", "serie": True, "incendios_medidos": False}
    assert mi.gana(con_inc, rapida) and not mi.gana(rapida, con_inc)
    # La oficial sigue ganando, mida o no la rápida los incendios
    assert mi.gana(oficial, con_inc) and not mi.gana(con_inc, oficial)
    # Entre oficiales no cuenta (la regla anterior: la serie sobre la corrida directa)
    assert not mi.gana({"metodo": "oficial", "serie": False, "incendios_medidos": True}, oficial)


@pytest.mark.parametrize("orden", [(0, 1, 2), (2, 1, 0), (1, 0, 2)])
def test_c35_union_con_tres_series(carpetas, orden, capsys):
    principal, complementaria, oficial = carpetas
    periodos, serie, of = mi.unir_comparaciones([carpetas[i] for i in orden], 64)
    assert serie == principal and of == oficial      # la complementaria no es la serie principal ni la oficial
    p = _por_clave(periodos)
    assert set(p) == {"2017_2018", "2018_2019", "2019_2020", "2017_2020", "2018_2020"}
    origen = {k: v["carpeta"] for k, v in p.items()}
    assert origen == {"2017_2018": principal.name, "2017_2020": principal.name,     # solo la principal los tiene
                      "2018_2019": complementaria.name, "2018_2020": complementaria.name,
                      "2019_2020": oficial.name}                                   # la oficial gana
    assert all(v["metodo"] == "rapida" for k, v in p.items() if k != "2019_2020")
    # La complementaria midió los incendios: su par con polígonos los trae; el que no tiene, queda sin ellos
    assert p["2018_2020"]["_inc"] is not None and p["2018_2020"]["incendios"]["n"] == 2
    assert p["2018_2020"]["tot"]["inc"] == 2.0
    assert p["2018_2019"]["_inc"] is None and p["2018_2019"]["incendios_medidos"]
    assert not p["2017_2018"]["incendios_medidos"]
    assert "cuadra con la principal en 3 par(es)" in capsys.readouterr().out


def test_c35_el_bosque_de_la_complementaria_debe_cuadrar(tmp_path):
    principal = _carpeta(tmp_path, "rapida", [2017, 2018, 2019, 2020], [(2017, 2018), (2018, 2019), (2019, 2020)])
    mala = _carpeta(tmp_path, "incendios", [2018, 2019, 2020], [(2018, 2019), (2019, 2020)],
                    incendios={"2019_2020": 1}, ajuste=("2019_2020", "Tlalmanalco", 0.8))
    with pytest.raises(SystemExit, match="no cuadra con la serie rápida principal.*Tlalmanalco, bosque 2020"):
        mi.unir_comparaciones([principal, mala], 64)


def test_c35_tolerancia_medio_hectarea(tmp_path):
    principal = _carpeta(tmp_path, "rapida", [2017, 2018, 2019, 2020], [(2017, 2018), (2018, 2019), (2019, 2020)])
    casi = _carpeta(tmp_path, "incendios", [2018, 2019, 2020], [(2018, 2019), (2019, 2020)],
                    incendios={"2019_2020": 1}, ajuste=("2019_2020", "Amecameca", 0.4))
    periodos, _, _ = mi.unir_comparaciones([principal, casi], 64)
    assert _por_clave(periodos)["2019_2020"]["carpeta"] == "incendios"


def test_c35_anio_que_la_principal_no_tiene(tmp_path):
    principal = _carpeta(tmp_path, "rapida", [2018, 2019, 2020], [(2018, 2019), (2019, 2020), (2018, 2020)])
    fuera = _carpeta(tmp_path, "incendios", [2017, 2018], [(2017, 2018)])
    with pytest.raises(SystemExit, match="no tiene el año 2017"):
        mi.unir_comparaciones([principal, fuera], 64)


def test_c35_no_se_admiten_dos_oficiales(tmp_path):
    principal = _carpeta(tmp_path, "rapida", [2017, 2018, 2019, 2020], [(2017, 2018)])
    a = _carpeta(tmp_path, "of1", [2018, 2019], [(2018, 2019)], fuentes="estandar")
    b = _carpeta(tmp_path, "of2", [2019, 2020], [(2019, 2020)], fuentes="estandar")
    with pytest.raises(SystemExit, match="la más larga debe ser la rápida"):
        mi.unir_comparaciones([principal, a, b], 64)


# ---------- Página publicada con la serie rápida con incendios (se omite si aún no se regeneró con ella) ----------
CARPETA_INC = "edomex_serie_2017_2023_incendios"


def _comparacion_inc(indice, clave):
    c = next((x for x in indice["comparaciones"] if x["clave"] == clave and not x["preliminar"]), None)
    if not c or c.get("carpeta") != CARPETA_INC:
        pytest.skip(f"la página no trae {clave} de {CARPETA_INC}")
    return c


def test_c35_pagina_par_rapido_con_incendios(abrir, servidor, indice):
    from playwright.sync_api import expect
    from conftest import RAIZ, RESULTADOS, captura, pestana
    c = _comparacion_inc(indice, "2020_2021")
    assert c["metodo"] == "rapida" and c["incendios_estado"] == "completo"
    bal = pd.read_csv(RESULTADOS / CARPETA_INC / "balance_2020_2021.csv")
    inc = bal["perdida_incendio_ha"].sum()
    page, reg = abrir(servidor + "?modo=comparar&desde=2020&hasta=2021")
    # Balance: la cascada separa el incendio
    barras = dict(page.eval_on_selector_all("#cascada rect.barra-b", "rs => rs.map(r => [r.dataset.barra, r.dataset.ha])"))
    assert float(barras["Incendio"]) == pytest.approx(-inc, abs=1)
    assert float(barras["Otras pérdidas"]) == pytest.approx(-bal["otras_perdidas_ha"].sum(), abs=1)
    expect(page.locator("#balance-anual .leyenda-graf")).to_contain_text("Pérdida por incendio")
    capturas = RAIZ / "documentacion" / "5_seguimiento" / "capturas_c35"
    captura(page.locator("#balance"), capturas / "c35_5_balance_incendio_rapida_claro.jpg", type="jpeg", quality=85)
    # Incendios y uso: lista de incendios medidos, sin aviso de «sin dato»
    pestana(page, "incendios")
    expect(page.locator("#incendios-titulo")).to_contain_text("2020 → 2021")
    assert page.locator("#incendios-aviso").count() == 0
    captura(page.locator("#incendios"), capturas / "c35_6_incendios_rapida_claro.jpg", type="jpeg", quality=85)
    page.evaluate("document.documentElement.dataset.theme = 'dark'")
    page.wait_for_timeout(300)
    captura(page.locator("#incendios"), capturas / "c35_7_incendios_rapida_oscuro.jpg", type="jpeg", quality=85)
    pestana(page, "resumen")
    captura(page.locator("#balance"), capturas / "c35_8_balance_incendio_rapida_oscuro.jpg", type="jpeg", quality=85)
    assert reg.errores == [], reg.errores


def test_c35_pagina_par_sin_capa_de_incendios(indice):
    c = _comparacion_inc(indice, "2017_2018")
    assert c["incendios_estado"] == "sin_datos" and "empieza en 2019" in c["incendios_motivo"]
