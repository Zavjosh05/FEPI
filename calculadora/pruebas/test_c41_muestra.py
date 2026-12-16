"""C-41 · Muestra local del resumen y capas de HU-7.4."""
import csv
import runpy

import pytest
from playwright.sync_api import expect

from conftest import RAIZ


@pytest.fixture(scope="session")
def muestra(tmp_path_factory):
    generar = runpy.run_path(str(RAIZ / "calculadora/muestra/generar.py"))["generar"]
    archivo = tmp_path_factory.mktemp("muestra") / "Calculadora.html"
    generar(archivo)
    return archivo.as_uri()


def test_hu_7_4_c41_consulta_y_capas(page, muestra):
    page.goto(muestra)
    tarjetas = page.locator("#indicadores")
    expect(tarjetas).to_contain_text("−1,897 ha")
    expect(page.locator("#informe")).to_contain_text("Datos incompletos")
    page.locator("#buscar").fill("Amecameca")
    page.locator("#buscar").press("Enter")
    expect(tarjetas).to_contain_text("+252 ha")
    expect(tarjetas).not_to_contain_text("466,058")
    superficie = page.locator("#resumen-poligono")
    expect(superficie).to_be_hidden()
    page.locator("#opciones-cobertura #toggle-oficial").click()
    expect(superficie).to_contain_text("10,457 ha")
    expect(superficie).to_contain_text("67.6 %")
    expect(page.locator(".raster-oficial")).to_be_visible()
    expect(tarjetas).to_contain_text("+252 ha")
    page.locator("#toggle-ampliada").click()
    expect(tarjetas).to_contain_text("+208 ha")
    expect(page.locator("#mapa .raster").first).to_have_attribute("data-capa", "cuadriculas_ampliada/cambio_2024_2025.png")
    expect(page.locator(".raster-oficial")).to_be_visible()
    expect(superficie).to_contain_text("71.3 %")
    with page.expect_download() as archivo:
        page.locator("#exportar-consulta").click()
    with archivo.value.path().open(encoding="utf-8-sig") as csvfile:
        fila = next(csv.DictReader(csvfile))
    assert fila["Territorio"] == "Amecameca"
    assert round(float(fila["Cambio (ha)"])) == 208
    assert fila["Porcentaje cubierto (%)"] == "71.3"
    page.locator("#ampliar").click()
    expect(page.locator("#opciones-cobertura #ver-poligono-oficial")).to_be_checked()
    page.locator("#tab-resumen").click()
    page.locator("#toggle-oficial").click()
    expect(superficie).to_be_hidden()
    expect(page.locator(".raster-oficial")).to_be_hidden()
    expect(tarjetas).to_contain_text("+208 ha")
    page.locator("#toggle-ampliada").click()
    expect(tarjetas).to_contain_text("+252 ha")


def test_hu_7_4_c41_movil(page, muestra):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(muestra)
    expect(page.locator("#indicadores")).to_contain_text("466,058")
    expect(page.locator("#controles")).to_be_hidden()
    expect(page.locator("#mini #toggle-ampliada")).to_be_visible()
    expect(page.locator("#mini #ver-poligono-oficial")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#toggle-oficial").click()
    expect(page.locator("#resumen-poligono")).to_contain_text("1,073,834 ha")
    expect(page.locator("#resumen-poligono")).to_contain_text("43.4 %")
    page.locator("#abrir-filtros").click()
    page.locator("[data-modo=anio]").click()
    expect(page.locator("#indicadores")).to_contain_text("Cobertura detectada")
    expect(page.locator("#resumen-poligono")).to_contain_text("43.4 %")
    page.locator("#ir-seccion").select_option("uso")
    expect(page.locator("#panel-uso")).to_be_visible()
    page.locator("#ir-seccion").select_option("incendios")
    expect(page.locator("#panel-incendios")).to_be_visible()
    page.locator('#panel-incendios button:visible').first.click()
    expect(page.locator("#incendios")).to_be_visible()
    expect(page.locator("#panel-incendios")).to_contain_text("Cobertura incompleta")
