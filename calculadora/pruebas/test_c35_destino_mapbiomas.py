"""C-35: destino del bosque perdido según MapBiomas en la pestaña «Incendios y uso».

Segunda fuente del destino, clara y aparte: la fila «bosque» de la matriz de transición a 30 m de C-33
(`uso_mapbiomas.json` y, por municipio, `uso_mapbiomas_municipios.json`). En los pares de la serie rápida el
clasificador propio dice «sin dato»; en 2023 → 2024 siguen sus cifras y MapBiomas va debajo.

Capturas (solo con CAPTURAS=1) en documentacion/5_seguimiento/capturas_c35/.
"""
from __future__ import annotations

import json

import pytest
from playwright.sync_api import expect

from conftest import ARCHIVO_UNICO, DATOS, RAIZ, captura, esperar_lista, miles, pestana

CAPTURAS_C35 = RAIZ / "documentacion" / "5_seguimiento" / "capturas_c35"
# (clave en la página, uso de destino 1..8 en la matriz de C-33)
DESTINOS = [("agricola", 4), ("pastizal", 3), ("urbano", 5), ("matorral", 2), ("agua", 6), ("suelo", 7)]


@pytest.fixture(scope="module")
def uso():
    return json.loads((DATOS / "uso_mapbiomas.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def uso_mun():
    return json.loads((DATOS / "uso_mapbiomas_municipios.json").read_text(encoding="utf-8"))


def _abrir(abrir, servidor, desde, hasta, mun=None):
    url = servidor + f"?modo=comparar&desde={desde}&hasta={hasta}&pestana=incendios" + (f"&mun={mun}" if mun else "")
    page, reg = abrir(url)
    pestana(page, "incendios")
    page.wait_for_function("p => { const e = document.getElementById('destino-mb'); "
                           "return e && e.dataset.par === p && e.dataset.estado === 'listo'; }",
                           arg=f"{desde}_{hasta}", timeout=30_000)
    return page, reg


def _comprobar(bloque, fila):
    """Hectáreas y % de cada destino contra la fila «bosque» de la matriz."""
    perdida = sum(fila) - fila[0]
    assert float(bloque.get_attribute("data-perdida")) == pytest.approx(perdida, abs=0.01)
    for k, u in DESTINOS:
        li = bloque.locator(f"li[data-destino={k}]")
        v = fila[u - 1]
        assert float(li.get_attribute("data-ha")) == pytest.approx(v, abs=0.01), k
        expect(li).to_contain_text(f"{miles(v)} ha · {v / perdida * 100:.1f} %")
    if fila[7] == 0:
        assert bloque.locator("li[data-destino=sin_dato]").count() == 0
    expect(bloque.locator("h4")).to_contain_text(f"pierde {miles(perdida)} ha")


def test_c35_par_rapido_estado_contra_el_json(abrir, servidor, uso):
    page, reg = _abrir(abrir, servidor, 2020, 2021)
    # El clasificador propio no tiene este par: lo dice y remite a MapBiomas
    expect(page.locator("#destino-sin-dato")).to_contain_text("Sin dato")
    expect(page.locator("#destino-sin-dato")).to_contain_text("según MapBiomas")
    assert page.locator("#barras-destino").count() == 0
    caja = page.locator("#destino-mb")
    expect(caja.locator("#destino-mb-titulo")).to_have_text("Destino del bosque perdido según MapBiomas · 2020 → 2021")
    expect(caja.locator(".fuente-2")).to_contain_text("Segunda fuente")
    assert caja.locator(".destino-mb-ambito").count() == 1
    _comprobar(caja.locator("[data-ambito=estado]"), uso["transiciones"]["2020_2021"][0])
    nota = caja.locator("#destino-mb-nota")
    expect(nota).to_contain_text("No son las «otras pérdidas»")
    expect(nota).to_contain_text("no se restan")
    expect(nota).to_contain_text("CC BY 4.0")
    # Los colores son los de las capas de C-33
    estilos = caja.locator("li .relleno").evaluate_all("rs => rs.map(r => r.getAttribute('style'))")
    assert [s.split("var(")[1].rstrip(")") for s in estilos] == ["--ut-1", "--ut-2", "--ut-3", "--ut-4", "--ut-4", "--ut-4"]
    # Solo se pidieron las matrices del estado
    pedidos = reg.datos(servidor)
    assert "uso_mapbiomas.json" in pedidos and "uso_mapbiomas_municipios.json" not in pedidos
    captura(page.locator("#destino"), CAPTURAS_C35 / "c35_1_par_rapido_claro.jpg", type="jpeg", quality=85)
    page.evaluate("document.documentElement.dataset.theme = 'dark'")
    page.wait_for_timeout(300)
    captura(page.locator("#destino"), CAPTURAS_C35 / "c35_2_par_rapido_oscuro.jpg", type="jpeg", quality=85)
    assert reg.errores == [], reg.errores


def test_c35_municipio_con_matriz_del_par(abrir, servidor, uso, uso_mun):
    nombre = "Luvianos"
    page, reg = _abrir(abrir, servidor, 2020, 2021, mun=nombre)
    caja = page.locator("#destino-mb")
    assert caja.locator(".destino-mb-ambito").count() == 2
    mun = caja.locator("[data-ambito=municipio]")
    expect(mun.locator("h4")).to_contain_text(nombre)
    _comprobar(mun, uso_mun["ha"]["2020_2021"][nombre][:8])
    _comprobar(caja.locator("[data-ambito=estado]"), uso["transiciones"]["2020_2021"][0])
    captura(page.locator("#destino-mb"), CAPTURAS_C35 / "c35_3_municipio_claro.jpg", type="jpeg", quality=85)
    assert reg.errores == [], reg.errores


def test_c35_municipio_sin_matriz_del_par(abrir, servidor, uso):
    """2017 → 2020 no es consecutivo: por municipio no hay matriz; va el estado con su aviso."""
    page, reg = _abrir(abrir, servidor, 2017, 2020, mun="Amecameca")
    caja = page.locator("#destino-mb")
    assert caja.locator(".destino-mb-ambito").count() == 1
    expect(caja.locator("#destino-mb-sin-municipio")).to_contain_text("Sin cifra de Amecameca")
    _comprobar(caja.locator("[data-ambito=estado]"), uso["transiciones"]["2017_2020"][0])
    assert "uso_mapbiomas_municipios.json" not in reg.datos(servidor)
    assert reg.errores == [], reg.errores


def test_c35_oficial_sigue_con_el_clasificador_propio(abrir, servidor, uso):
    page, reg = _abrir(abrir, servidor, 2023, 2024)
    d = json.loads((DATOS / "destino" / "2023_2024.json").read_text(encoding="utf-8"))
    assert d["estado"] == "completo"
    barras = page.locator("#barras-destino")
    expect(barras).to_be_visible()
    total = d["total"]
    for i, k in enumerate(["agricola", "pecuario", "urbano", "otro"]):
        expect(barras.locator(f"li[data-destino={k}]")).to_contain_text(f"{miles(total[i + 1])} ha")
    expect(page.locator("#destino-resumen")).to_contain_text("(estimación)")
    assert page.locator("#destino-sin-dato").count() == 0
    # MapBiomas va debajo, como segunda fuente
    _comprobar(page.locator("#destino-mb [data-ambito=estado]"), uso["transiciones"]["2023_2024"][0])
    orden = page.evaluate("() => { const a = document.getElementById('barras-destino'), b = document.getElementById('destino-mb');"
                          " return !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING); }")
    assert orden
    captura(page.locator("#destino"), CAPTURAS_C35 / "c35_4_oficial_y_mapbiomas_claro.jpg", type="jpeg", quality=85)
    assert reg.errores == [], reg.errores


def test_c35_preliminar_fuera_de_mapbiomas(abrir, servidor, indice):
    pre = [c for c in indice["comparaciones"] if c.get("preliminar")]
    if not pre:
        pytest.skip("sin comparación preliminar")
    p = pre[0]
    page, reg = abrir(servidor + f"?modo=comparar&desde={p['base']}&hasta={p['actual']}&pestana=incendios")
    pestana(page, "incendios")
    fuera = page.locator("#destino-mb-fuera")
    expect(fuera).to_contain_text("cubre 2010–2025")
    assert "uso_mapbiomas.json" not in reg.datos(servidor)
    assert reg.errores == [], reg.errores


def test_c35_no_se_pide_fuera_de_la_pestana(abrir, servidor):
    """En otra pestaña no se pide nada de MapBiomas; al abrir «Incendios y uso», solo el estado."""
    page, reg = abrir(servidor + "?modo=comparar&desde=2020&hasta=2021")
    assert not any(r.startswith("uso_mapbiomas") for r in reg.datos(servidor))
    expect(page.locator("#destino-mb")).to_have_attribute("data-estado", "pendiente")
    pestana(page, "incendios")
    page.wait_for_function("document.getElementById('destino-mb').dataset.estado === 'listo'")
    assert [r for r in reg.datos(servidor) if r.startswith("uso_mapbiomas")] == ["uso_mapbiomas.json"]
    assert reg.errores == [], reg.errores


def test_c35_archivo_unico_estado(page, uso):
    if not ARCHIVO_UNICO.exists():
        pytest.skip("No existe docs/mapa_edomex.html")
    page.goto(ARCHIVO_UNICO.as_uri() + "?modo=comparar&desde=2020&hasta=2021&pestana=incendios&mun=Luvianos",
              timeout=120_000)
    esperar_lista(page)
    pestana(page, "incendios")
    page.wait_for_function("document.getElementById('destino-mb').dataset.estado === 'listo'", timeout=60_000)
    caja = page.locator("#destino-mb")
    assert caja.locator(".destino-mb-ambito").count() == 1
    expect(caja.locator("#destino-mb-sin-municipio")).to_contain_text("en el sitio publicado")
    _comprobar(caja.locator("[data-ambito=estado]"), uso["transiciones"]["2020_2021"][0])
