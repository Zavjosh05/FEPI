"""C-41 · Muestra local del resumen y capas de HU-7.4."""
import csv
import json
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
    expect(tarjetas).to_contain_text("1,071,334 ha")
    page.locator("#toggle-oficial").click()
    page.locator("#toggle-ampliada").click()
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
    expect(superficie).to_contain_text("100.8 %")
    expect(page.locator(".raster-oficial")).to_be_visible()
    expect(tarjetas).to_contain_text("+148 ha")
    expect(tarjetas).to_contain_text("10,538 ha")
    expect(page.locator("#mapa .raster").first).to_have_attribute("data-capa", "cambio_copa_2024_2025.png")
    page.locator("#tab-municipios").click()
    fila_mun = page.locator('tr[data-n="Amecameca"]')
    expect(fila_mun).to_contain_text("10,538")
    expect(fila_mun).to_contain_text("+148")
    page.locator("#tab-resumen").click()
    with page.expect_download() as archivo:
        page.locator("#exportar-consulta").click()
    with archivo.value.path().open(encoding="utf-8-sig") as csvfile:
        fila = next(csv.DictReader(csvfile))
    assert round(float(fila["Cambio (ha)"])) == 148
    assert round(float(fila["Final (ha)"])) == 10538
    assert round(float(fila["Respecto a 2021 (%)"]), 1) == 100.8
    page.locator("#toggle-ampliada").click()
    expect(tarjetas).to_contain_text("+208 ha")
    expect(page.locator("#mapa .raster").first).to_have_attribute("data-capa", "cuadriculas_ampliada/cambio_2024_2025.png")
    expect(page.locator(".raster-oficial")).to_be_visible()
    expect(superficie).to_contain_text("101.2 %")
    with page.expect_download() as archivo:
        page.locator("#exportar-consulta").click()
    with archivo.value.path().open(encoding="utf-8-sig") as csvfile:
        fila = next(csv.DictReader(csvfile))
    assert fila["Territorio"] == "Amecameca"
    assert round(float(fila["Cambio (ha)"])) == 208
    assert round(float(fila["Respecto a 2021 (%)"]), 1) == 101.2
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
    expect(page.locator("#indicadores")).to_contain_text("1,071,334")
    expect(page.locator("#controles")).to_be_hidden()
    expect(page.locator("#mini #toggle-ampliada")).to_be_visible()
    expect(page.locator("#mini #ver-poligono-oficial")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#toggle-ampliada").click()
    expect(page.locator("#resumen-poligono")).to_contain_text("1,073,834 ha")
    expect(page.locator("#resumen-poligono")).to_contain_text("99.7 %")
    page.locator("#abrir-filtros").click()
    page.locator("[data-modo=anio]").click()
    expect(page.locator("#indicadores")).to_contain_text("Estimación en")
    expect(page.locator("#resumen-poligono")).to_contain_text("99.7 %")
    expect(page.locator("#indicadores")).to_contain_text("1,071,114 ha")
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
    page.locator("#toggle-ampliada").click()
    tarjetas = page.locator("#indicadores")
    expect(tarjetas).to_contain_text("−181 ha")
    for desde, hasta in [(2024, 2025), (2023, 2025), (2023, 2024)]:
        page.locator("#desde").select_option(str(desde))
        page.locator("#hasta").select_option(str(hasta))
        clave = f"{desde}_{hasta}"
        zona = indice["zona_ampliada"]
        ajuste = 1_073_834 - zona["estado"]["arb"][zona["anios"].index(2021)]
        copa = indice["zona_ampliada"]["pares"][clave]["arb"]
        expect(tarjetas).to_contain_text(f"{ajuste + copa['base']:,.0f} ha")
        expect(tarjetas).to_contain_text(f"{ajuste + copa['actual']:,.0f} ha")
        expect(page.locator("#mapa .raster").first).to_have_attribute("data-capa", f"cambio_copa_{clave}.png")
    page.locator("#desde").select_option("2012")
    expect(tarjetas).to_contain_text("No comparable")


def _descarga(page, boton):
    with page.expect_download() as archivo:
        page.locator(boton).click()
    with archivo.value.path().open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("campo", ["bosque", "arb"])
def test_hu_7_4_c44_evolucion_y_125_municipios(page, muestra, indice, campo):
    """Verifica las dos series en el navegador con los datos locales de todos los municipios."""
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.goto(muestra)
    expect(page.locator("#indicadores")).to_contain_text("1,071,334")
    if campo == "arb":
        page.locator("#toggle-ampliada").click()
    page.locator("#tab-evolucion").click()
    zona = indice["zona_ampliada"]
    anios = zona["anios"]
    expect(page.locator("#serie-base g[data-periodo] rect")).to_have_count(len(anios))
    expect(page.locator('#serie-base tr[data-anio="2021"]')).to_contain_text("1,073,834")
    evolucion = _descarga(page, "#csv-serie-base")
    assert len(evolucion) == len(anios)
    estado = zona["estado"][campo]
    i0 = anios.index(2021)
    for i, fila in enumerate(evolucion):
        assert int(fila["Año"]) == anios[i]
        assert float(fila["Estimación (ha)"]) == pytest.approx(1_073_834 + estado[i] - estado[i0])
        if i == 0 or anios[i] in (2013, 2017):
            assert not fila["Cambio anual (ha)"]
        else:
            assert float(fila["Cambio anual (ha)"]) == pytest.approx(estado[i] - estado[i-1])
    page.locator("#tab-municipios").click()
    page.locator("#solo-bosque").uncheck()
    pares = _descarga(page, "#csv-municipios")
    assert len(pares) == 125
    for col, i in [("Inicio (ha)", -2), ("Final (ha)", -1)]:
        total = sum(float(d[col]) for d in pares)
        assert total == pytest.approx(float(evolucion[i]["Estimación (ha)"]), abs=0.001)
    datos = json.loads((RAIZ / "docs/calculadora/datos/zona_ampliada.json").read_text(encoding="utf8"))["municipios"]
    page.locator("[data-modo=anio]").click()
    for i, anio in enumerate(anios):
        page.locator("#anio").select_option(str(anio))
        expect(page.locator("#tabla-titulo")).to_contain_text(str(anio))
        filas = _descarga(page, "#csv-municipios")
        assert len(filas) == len(datos)
        total = 0
        for fila in filas:
            d = datos[fila["Municipio"]]
            base = float(fila["Base 2021 (ha)"])
            assert abs(base-d["zona"]) < 0.011
            actual = float(fila["Final (ha)"])
            assert actual == pytest.approx(base + d[campo][i] - d[campo][i0], abs=0.001)
            assert bool(fila["Respecto a 2021 (%)"]) == bool(base)
            total += actual
        assert total == pytest.approx(float(evolucion[i]["Estimación (ha)"]), abs=0.001)
    assert not errores
