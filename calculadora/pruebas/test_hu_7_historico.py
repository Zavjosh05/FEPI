"""Balances por clase, cobertura común y series anuales de incendios."""
import csv
import json
from itertools import combinations

import numpy as np
from playwright.sync_api import expect

from conftest import DATOS, RAIZ


def test_hu_7_2_historico_excluye_nubes_y_distingue_cambios_con_saldo_cero(monkeypatch):
    monkeypatch.syspath_prepend(str(RAIZ / "calculadora" / "src"))
    from historico import CLASES, comparar

    inicio = np.array([2, 5, 2, 10, 0])
    fin = np.array([5, 2, 10, 2, 2])
    territorio = np.ones(5, dtype=int)
    resultado = comparar(inicio, fin, territorio, territorio, 1, 2)
    assert resultado[0] == resultado[1]
    assert resultado[0][1] == [1, 1, 1, 1]
    assert resultado[0][2 + list(CLASES).index(5)] == [1, 1, 1, 1]


def test_hu_7_2_historico_cuadra_por_zona_y_por_municipio():
    h = json.loads((DATOS / "historico.json").read_bytes())
    assert len(set(h["municipios"])) == 125
    assert h["anios"] == list(range(2017, 2025))
    for a, b in combinations(h["anios"], 2):
        datos = np.array(h["pares"][f"{a}_{b}"])
        assert datos.shape == (126, 15, 4)
        assert (datos >= 0).all()
        np.testing.assert_array_equal(datos[0], datos[1:].sum(axis=0))
        np.testing.assert_array_equal(datos[..., 0] + datos[..., 2], datos[..., 1] + datos[..., 3])
        tipos, usos = np.split(datos, [len(h["tipos"])], axis=1)
        np.testing.assert_array_equal(tipos.sum(axis=1), usos[:, h["usos"].index("Árboles")])
        np.testing.assert_array_equal(usos[:, :, 0].sum(axis=1), usos[:, :, 1].sum(axis=1))
    for anio in range(1970, 2026):
        total, *municipales = h["incendios"][str(anio)]
        if anio < 2012:
            assert not municipales
        else:
            assert len(municipales) == 125 and sum(municipales) == total


def test_hu_7_2_historico_consulta_y_exportacion(abrir, servidor):
    page, registro = abrir()
    assert "historico.json" not in registro.datos(servidor)
    page.locator("#historico summary").click()
    datos = page.locator("#hist-datos")
    expect(datos).to_contain_text("Coníferas")
    expect(datos).to_contain_text("Agrícola")
    expect(datos).to_contain_text("1,079")
    expect(datos).to_contain_text("796")
    page.select_option("#hasta", "2026")
    expect(page.locator("#hist-fuegos")).to_contain_text("Sin dato")
    page.select_option("#hist-serie", "anual")
    page.select_option("#hist-zona", label="Toluca")
    page.select_option("#hist-desde", "2018")
    page.select_option("#hist-hasta", "2022")
    expect(datos).to_contain_text("Toluca · 2018 → 2022")
    expect(datos).to_contain_text("Cultivos")
    expect(datos).to_contain_text("Encino")
    with page.expect_download() as descarga:
        page.click("#hist-csv")
    with descarga.value.path().open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    assert {r["Territorio"] for r in filas} == {"Toluca"}
    assert {r["Unidad"] for r in filas} == {"ha", "eventos"}
    assert all(r["Ganancia"] and r["Pérdida"] for r in filas if r["Unidad"] == "ha")
    page.select_option("#hist-serie", "fuego")
    assert page.locator("#hist-desde option").first.inner_text() == "2012"
    page.select_option("#hist-zona", "0")
    page.select_option("#hist-desde", "1970")
    assert page.locator("#hist-fuegos div").count() == 56
    assert not registro.errores
