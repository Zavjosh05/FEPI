"""Balances por clase, cobertura común y series anuales de incendios."""
import csv
import json
from itertools import combinations

import numpy as np
from PIL import Image
from playwright.sync_api import expect

from conftest import ARCHIVO_UNICO, DATOS, RAIZ, pestana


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
        assert (usos[:, :, 0].sum(axis=1) <= h["celdas"]).all()
        assert sum(h["celdas"][1:]) == h["celdas"][0]
    for anio in range(1970, 2026):
        total, *municipales = h["incendios"][str(anio)]
        if anio < 2012:
            assert not municipales
        else:
            assert len(municipales) == 125 and sum(municipales) == total


def test_hu_7_2_historico_consulta_y_exportacion(abrir, servidor, indice):
    page, registro = abrir()
    assert "historico.json" not in registro.datos(servidor)
    pestana(page, "incendios")  # C-29: la tabla histórica está en «Incendios y uso»
    page.locator("#historico summary").click()
    datos = page.locator("#hist-datos")
    expect(datos).to_contain_text("Coníferas")
    c_ini = next(c for c in indice["comparaciones"] if c["id"] == "2024_2025")
    if c_ini["destino_estado"] == "completo":
        expect(datos).to_contain_text("Agrícola")
        expect(datos).to_contain_text("Exactitud estimada del destino")
    else:
        expect(datos).to_contain_text("Sin dato para este periodo.")
    expect(datos).to_contain_text("1,079")
    expect(datos).to_contain_text("796")
    # La tabla no tiene selector de años propio: usa el de arriba
    assert page.locator("#hist-controles select[id$='desde'], #hist-controles select[id$='hasta']").count() == 0
    expect(page.locator("#hist-periodo")).to_contain_text("2024 → 2025")
    page.select_option("#hasta", "2026")
    expect(page.locator("#hist-fuegos")).to_contain_text("Sin dato")
    expect(datos).to_contain_text("Sin datos de bosque NDVI para 2024 → 2026")
    if c_ini["destino_estado"] != "completo":
        pre = next((c for c in indice["comparaciones"] if c["destino_estado"] == "completo"), None)
        if pre is not None:
            page.select_option("#hasta", str(pre["actual"]))
            page.select_option("#desde", str(pre["base"]))
            expect(datos).to_contain_text("Agrícola")
            expect(datos).to_contain_text("Exactitud estimada del destino")
            page.select_option("#desde", "2024")
            page.select_option("#hasta", "2026")
    page.select_option("#hist-serie", "anual")
    expect(datos).to_contain_text("Sin datos para 2026 en esta serie")
    page.select_option("#desde", "2017")
    page.select_option("#hasta", "2024")
    expect(datos.locator("[data-superficie-comun]")).to_contain_text("2,310.93 ha")
    expect(datos).to_contain_text("1,735,829.19")
    page.select_option("#hist-zona", label="Toluca")
    page.select_option("#desde", "2018")
    page.select_option("#hasta", "2022")
    expect(datos).to_contain_text("Toluca · 2018 → 2022")
    expect(datos.locator("[data-superficie-comun]")).not_to_contain_text("-0.00")
    expect(datos).to_contain_text("Cultivos")
    expect(datos).to_contain_text("Encino")
    with page.expect_download() as descarga:
        page.click("#hist-csv")
    with descarga.value.path().open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    assert {r["Territorio"] for r in filas} == {"Toluca"}
    arboles, otras = [r for r in filas if r["Indicador"].endswith(("Árboles en todo el territorio", "Otras coberturas sin árboles"))]
    assert arboles["Ganancia"] == otras["Pérdida"] and arboles["Pérdida"] == otras["Ganancia"]
    assert {r["Unidad"] for r in filas} == {"ha", "eventos"}
    assert all(r["Ganancia"] and r["Pérdida"] for r in filas if r["Unidad"] == "ha")
    page.select_option("#hist-serie", "fuego")
    assert page.locator("#hist-fuegos div").first.get_attribute("data-anio") == "2012"
    page.select_option("#hist-zona", "0")
    assert page.locator("#hist-fuegos div").count() == 56
    expect(page.locator("#hist-fuegos div.marcado")).to_have_count(2)
    assert not registro.errores


def test_hu_7_2_celdas_del_mapa_coinciden_con_las_hectareas_publicadas(indice):
    h = json.loads((DATOS / "historico.json").read_bytes())
    capas = {}
    for anio in h["anios"]:
        with Image.open(DATOS / "cuadriculas" / f"historico_{anio}.png") as imagen:
            assert imagen.size == (indice["ancho"], indice["alto"])
            capas[anio] = np.asarray(imagen)
    a, b = capas[2017], capas[2024]
    # Una sola superficie común: celdas clasificadas en todos los años
    comunes = np.logical_and.reduce([(c != 0) & (c != 10) for c in capas.values()])
    assert np.count_nonzero(comunes) == h["superficie_comun"]
    assert np.count_nonzero(a) == h["celdas"][0]
    filas = h["pares"]["2017_2024"][0]
    for i in range(len(h["tipos"])):
        x, y = a == 12 + i, b == 12 + i
        assert [np.count_nonzero(comunes & m) for m in [x, y, y & ~x, x & ~y]] == filas[i]
    assert np.count_nonzero(comunes & (b == 5)) == filas[len(h["tipos"]) + h["usos"].index("Cultivos")][1]


def test_hu_7_2_mapa_historico_periodo_municipio_y_corte(abrir, indice):
    page, registro = abrir()
    pestana(page, "incendios")
    page.locator("#historico summary").click()
    page.select_option("#hist-serie", "anual")
    page.select_option("#hist-zona", label="Toluca")
    page.select_option("#desde", "2018")
    page.select_option("#hasta", "2022")
    page.click("#hist-mapa")
    expect(page.locator("#detalle")).to_contain_text("Toluca · 2018 → 2022")
    primero = page.locator("image.raster:not(.raster-despues)")
    segundo = page.locator("image.raster-despues")
    expect(primero).to_have_attribute("data-capa", "historico_2018.png")
    expect(segundo).to_have_attribute("data-capa", "historico_2022.png")
    expect(primero).to_have_attribute("clip-path", "url(#clip-antes)")
    expect(segundo).to_have_attribute("clip-path", "url(#clip-despues)")
    page.select_option("#comp-capa", "tipo")
    expect(page.locator("#detalle")).to_contain_text("Encino")
    expect(segundo).to_have_attribute("data-tema", "tipo")
    page.select_option("#comp-capa", "uso")
    page.select_option("#hasta", "2024")
    expect(segundo).to_have_attribute("data-capa", "historico_2024.png")
    expect(page.locator("#leyenda")).to_contain_text("Cultivos")
    page.locator("#comp-drag").scroll_into_view_if_needed()
    caja = page.locator("#comp-drag").bounding_box()
    x, y = caja["x"] + caja["width"]/2, caja["y"] + caja["height"]/2
    page.mouse.move(x,y)
    page.mouse.down()
    page.mouse.move(x+55,y,steps=3)
    page.mouse.up()
    assert int(page.input_value("#deslizador-comp")) > 50
    assert page.locator("#clip-antes rect").get_attribute("width") == page.locator("#clip-despues-rect").get_attribute("x")
    page.click("#comp-tabla")
    expect(page.locator("#hist-datos")).to_contain_text("Toluca · 2018 → 2024")
    page.click("#hist-mapa")
    expect(page.locator("#comp-capa")).to_have_value("uso")
    # Densidad NDVI: un año sin capa NDVI deja su lado vacío y lo señala
    page.select_option("#comp-capa", "ndvi")
    anios_ndvi = set(indice["anios"])
    if 2018 not in anios_ndvi:
        expect(segundo).to_have_attribute("data-capa", "bosque_2024.png")
        expect(page.locator("#aviso-capa")).to_contain_text("Sin datos para 2018 en esta capa")
        expect(page.locator("#comp-anios b").first).to_contain_text("2018 · sin datos")
    else:
        # C-29: con balance del par, la base es el bosque del año inicial en todo el mapa y encima, del lado
        # del «después», las capas de cambio del par
        expect(primero).to_have_attribute("data-capa", "bosque_2018.png")
        expect(segundo).to_have_attribute("data-capa", "cambio_2018_2024.png")
        assert primero.get_attribute("clip-path") is None
        expect(page.locator("#capas-comp .capa-btn")).to_have_count(3)
        expect(page.locator("#aviso-capa")).to_be_hidden()
        page.select_option("#hasta", "2026")
        expect(primero).to_have_attribute("data-capa", "bosque_2018.png")
        expect(page.locator("#aviso-capa")).to_contain_text("Sin datos para 2026 en esta capa")
        expect(page.locator("#comp-anios b").last).to_contain_text("2026 · sin datos")
    page.select_option("#desde", "2023")
    page.select_option("#hasta", "2025")
    # Los dos años son de la serie oficial: el comparador usa sus cuadrículas (C-26)
    oficial = {2023, 2025} <= set((indice["serie"].get("oficial") or {}).get("anios") or [])
    expect(primero).to_have_attribute("data-capa", "bosque_oficial_2023.png" if oficial else "bosque_2023.png")
    expect(segundo).to_have_attribute("data-capa", "cambio_2023_2025.png")
    expect(page.locator("#aviso-capa")).to_be_hidden()
    assert not registro.errores


def test_hu_7_3_mapa_incendios_movil_archivo_unico(abrir):
    page, registro = abrir(ARCHIVO_UNICO.as_uri())
    page.set_viewport_size({"width": 375, "height": 812})
    pestana(page, "incendios")
    page.locator("#historico summary").click()
    page.select_option("#hist-serie", "fuego")
    page.select_option("#desde", "2012")
    page.click("#hist-mapa")
    expect(page.locator(".comp-incendios[data-anio='2012'] path")).to_have_count(125)
    expect(page.locator(".comp-incendios[data-anio='2025'] path")).to_have_count(125)
    expect(page.locator("#detalle")).to_contain_text("796")
    page.select_option("#desde", "2024")
    expect(page.locator("#detalle")).to_contain_text("1,079")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    # Un año sin recuento municipal deja su lado vacío y lo dice; nunca pinta ceros
    page.select_option("#hasta", "2026")
    expect(page.locator(".comp-incendios[data-anio='2026'] path")).to_have_count(0)
    expect(page.locator("#aviso-capa")).to_contain_text("Sin datos para 2026 en esta capa")
    expect(page.locator("#detalle")).to_contain_text("Sin dato")
    page.select_option("#hasta", "2025")
    page.select_option("#comp-capa", "uso")
    expect(page.locator("image.raster:not(.raster-despues)")).to_have_attribute("data-tema", "uso")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    assert not [u for u in registro.peticiones if "/datos/" in u]
    assert not registro.errores
