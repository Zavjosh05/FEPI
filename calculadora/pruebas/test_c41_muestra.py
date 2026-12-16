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
    expect(superficie).to_contain_text("64.1 %")
    expect(page.locator(".raster-oficial")).to_be_visible()
    expect(tarjetas).to_contain_text("+148 ha")
    expect(tarjetas).to_contain_text("6,698 ha")
    expect(page.locator("#mapa .raster").first).to_have_attribute("data-capa", "cambio_copa_2024_2025.png")
    page.locator("#tab-municipios").click()
    fila_mun = page.locator('tr[data-n="Amecameca"]')
    expect(fila_mun).to_contain_text("6,698")
    expect(fila_mun).to_contain_text("+148")
    page.locator("#tab-resumen").click()
    with page.expect_download() as archivo:
        page.locator("#exportar-consulta").click()
    with archivo.value.path().open(encoding="utf-8-sig") as csvfile:
        fila = next(csv.DictReader(csvfile))
    assert round(float(fila["Cambio (ha)"])) == 148
    assert round(float(fila["Final (ha)"])) == 6698
    assert fila["Porcentaje cubierto (%)"] == "64.1"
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
    expect(page.locator("#resumen-poligono")).to_contain_text("42.8 %")
    page.locator("#abrir-filtros").click()
    page.locator("[data-modo=anio]").click()
    expect(page.locator("#indicadores")).to_contain_text("Cobertura detectada")
    expect(page.locator("#resumen-poligono")).to_contain_text("42.8 %")
    expect(page.locator("#indicadores")).to_contain_text("459,947 ha")
    expect(page.locator("#mapa .raster").first).to_have_attribute("data-capa", "bosque_2025.png")
    page.locator("#ir-seccion").select_option("uso")
    expect(page.locator("#panel-uso")).to_be_visible()
    page.locator("#ir-seccion").select_option("incendios")
    expect(page.locator("#panel-incendios")).to_be_visible()
    page.locator('#panel-incendios button:visible').first.click()
    expect(page.locator("#incendios")).to_be_visible()
    expect(page.locator("#panel-incendios")).to_contain_text("Cobertura incompleta")


def test_hu_7_4_c43_copa_del_poligono_por_periodo(page, muestra, indice):
    page.goto(muestra)
    page.locator("#toggle-oficial").click()
    tarjetas = page.locator("#indicadores")
    expect(tarjetas).to_contain_text("−181 ha")
    for desde, hasta in [(2024, 2025), (2023, 2025), (2023, 2024)]:
        page.locator("#desde").select_option(str(desde))
        page.locator("#hasta").select_option(str(hasta))
        clave = f"{desde}_{hasta}"
        copa = indice["zona_ampliada"]["pares"][clave]["arb"]
        expect(tarjetas).to_contain_text(f"{copa['base']:,.0f} ha")
        expect(tarjetas).to_contain_text(f"{copa['actual']:,.0f} ha")
        expect(page.locator("#mapa .raster").first).to_have_attribute("data-capa", f"cambio_copa_{clave}.png")
    page.locator("#desde").select_option("2012")
    expect(tarjetas).to_contain_text("No comparable")
