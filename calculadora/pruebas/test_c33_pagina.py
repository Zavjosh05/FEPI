"""C-33: antes y después del uso del suelo con MapBiomas en la página (pestaña «Incendios y uso»).

Base = uso del año «Desde»; el deslizador agrega por capas las celdas que cambiaron de uso; el cursor da el uso
del punto en los dos años y el clic el total de su capa (de la matriz a 30 m, estado y municipio). Las capas son
las PNG anuales del C-30 llevadas a uso con `uso_de_valor`; se comprueban contra `uso_mapbiomas.json`.

Capturas (solo con CAPTURAS=1) en documentacion/5_seguimiento/capturas_c33/.
"""
from __future__ import annotations

import json

import numpy as np
import pytest
from playwright.sync_api import expect

from conftest import ARCHIVO_UNICO, DATOS, RAIZ, abrir_plegable, captura, esperar_lista, miles, pestana

CAPTURAS_C33 = RAIZ / "documentacion" / "5_seguimiento" / "capturas_c33"
CAPAS = ["b_agr", "b_pas", "b_urb", "b_otr", "ganancia", "otros", "sin"]


def _capa(a, b):
    """Capa (1..7) de una transición entre usos 1..8, como la página."""
    if a == 1 and b == 4: return 1
    if a == 1 and b == 3: return 2
    if a == 1 and b == 5: return 3
    if a == 1 and b != 1: return 4
    if a != 1 and b == 1: return 5
    if a != b: return 6
    return 7


def _totales(m):
    m = np.asarray(m, dtype=float)
    t = np.zeros(7)
    for i in range(8):
        for j in range(8):
            t[_capa(i + 1, j + 1) - 1] += m[i, j]
    return t


@pytest.fixture(scope="module")
def uso():
    return json.loads((DATOS / "uso_mapbiomas.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def uso_mun():
    return json.loads((DATOS / "uso_mapbiomas_municipios.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def tabla_uso(indice):
    t = np.full(256, 8, dtype=np.uint8)
    for v, u in indice["uso_mapbiomas"]["capas"]["uso_de_valor"].items():
        t[int(v)] = u
    return t


def _usos_de_anio(tabla, anio):
    from PIL import Image
    return tabla[np.array(Image.open(DATOS / "mapbiomas" / f"mapbiomas_{anio}.png"))]


def _bloque(capas, k, lado=13):
    """Centro (fila, col) de un bloque de lado × lado celdas todas de la capa k, o None."""
    sel = (capas == k).astype(np.int32)
    s = np.pad(sel.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    tot = s[lado:, lado:] - s[:-lado, lado:] - s[lado:, :-lado] + s[:-lado, :-lado]
    f, c = np.nonzero(tot == lado * lado)
    if not len(f):
        return None
    i = len(f) // 2
    return int(f[i]) + lado // 2, int(c[i]) + lado // 2


def _abrir_uso(abrir, servidor, desde, hasta):
    page, reg = abrir(servidor + f"?modo=comparar&desde={desde}&hasta={hasta}&pestana=incendios")
    pestana(page, "incendios")
    abrir_plegable(page, "#uso-mb")
    page.wait_for_function("p => document.getElementById('uso-mb-mapa').dataset.par === p "
                           "&& document.getElementById('uso-mb-mapa').dataset.listo === 'true'",
                           arg=f"{desde}_{hasta}", timeout=60_000)
    return page, reg


def _cantidades(page):
    return page.locator("#uso-mb-capas li").evaluate_all(
        "ls => ls.map(l => [l.dataset.capa, Number(l.dataset.ha), l.dataset.visible, l.innerText])")


def test_c33_carga_inicial_sin_uso_del_suelo(abrir, servidor, indice):
    """El índice trae solo el resumen; las capas y las matrices municipales se piden al abrir la sección. Desde C-35
    la pestaña pide las del estado (51 kB) para el destino del bosque perdido según MapBiomas."""
    um = indice["uso_mapbiomas"]
    assert um["anios"] == list(range(2010, 2026)) and um["capas"]["exacta"] is True
    page, reg = abrir()
    assert not any(r.startswith(("uso_mapbiomas", "mapbiomas/")) for r in reg.datos(servidor))
    pestana(page, "incendios")
    expect(page.locator("#uso-mb")).to_be_visible()
    assert not page.locator("#uso-mb").evaluate("d => d.open")
    page.wait_for_function("document.getElementById('destino-mb').dataset.estado !== 'cargando'")
    assert not any(r.startswith(("uso_mapbiomas_municipios", "mapbiomas/")) for r in reg.datos(servidor))
    assert reg.errores == [], reg.errores


def test_c33_par_consecutivo_capas_deslizador_cursor_y_clic(abrir, servidor, uso, uso_mun, tabla_uso):
    page, reg = _abrir_uso(abrir, servidor, 2024, 2025)
    caja = page.locator("#uso-mb")
    expect(caja.locator("#uso-mb-resumen")).to_contain_text("2024 → 2025")
    # Las siete capas con sus hectáreas (de la matriz a 30 m) y su %, siempre a la vista
    t = _totales(uso["transiciones"]["2024_2025"])
    filas = _cantidades(page)
    assert [f[0] for f in filas] == CAPAS
    for (k, v, vis, txt), esperado in zip(filas, t):
        assert v == pytest.approx(esperado, abs=0.01), k
        assert f"{miles(esperado)} ha" in txt and "%" in txt
    assert [f[2] for f in filas] == ["true"] * 6 + ["false"]     # por omisión, todos los cambios sin «sin cambio»
    bosque = sum(uso["transiciones"]["2024_2025"][0])
    expect(caja.locator("[data-capa=b_pas]")).to_contain_text(f"{t[1] / bosque * 100:.1f} % del bosque de 2024")
    assert round(t[4]) == 44_060                                   # ganancia hacia bosque, el salto del último año
    # Leyenda de la base y tabla
    expect(caja.locator("#uso-mb-leyenda [data-uso='1']")).to_contain_text(miles(sum(uso["transiciones"]["2024_2025"][0])))
    expect(caja.locator("#uso-mb-nota")).to_contain_text("CC BY 4.0")
    expect(caja.locator("#uso-mb-nota")).to_contain_text("Cautela")
    expect(caja.locator("#uso-mb-nota")).to_contain_text("1.2 y 1.6 %")
    # Deslizador: agrega por capas
    svg = page.locator("#uso-mb-mapa")
    expect(svg).to_have_attribute("data-capas", "6")
    page.locator("#uso-mb-deslizador").fill("2")
    expect(svg).to_have_attribute("data-capas", "2")
    assert [f[2] for f in _cantidades(page)] == ["true", "true"] + ["false"] * 5
    expect(svg.locator(".uso-base")).to_have_class("uso-base atenuada")
    page.locator("#uso-mb-deslizador").fill("0")
    expect(svg).to_have_attribute("data-capas", "0")
    expect(svg.locator(".uso-base")).to_have_class("uso-base")
    page.locator("#uso-mb-deslizador").fill("6")
    # Un punto dentro de un bloque grande de una capa de cambio, buscado en las mismas PNG
    ua, ub = _usos_de_anio(tabla_uso, 2024), _usos_de_anio(tabla_uso, 2025)
    lut = np.zeros((9, 9), dtype=np.uint8)
    for x in range(1, 9):
        for y in range(1, 9):
            lut[x, y] = _capa(x, y)
    capas = np.where((ua > 0) & (ub > 0), lut[ua, ub], 0)
    for k, lado in ((2, 3), (1, 3), (5, 3), (2, 1), (1, 1)):
        punto = _bloque(capas, k, lado)
        if punto:
            break
    assert punto, "no hay celdas de una capa de cambio"
    f, c = punto
    alto, ancho = capas.shape
    # Acercar con la rueda sobre el punto (d3.zoom: ×2 por cada 500 de rueda) y ubicarlo con la transformación
    box = svg.bounding_box()
    page.mouse.wheel(0, box["y"] + (f + 0.5) * box["width"] / ancho - 450)   # el punto a media pantalla
    page.wait_for_timeout(200)
    box = svg.bounding_box()
    escala = box["width"] / ancho
    page.mouse.move(box["x"] + (c + 0.5) * escala, box["y"] + (f + 0.5) * escala)
    for _ in range(4):
        page.mouse.wheel(0, -500)
        page.wait_for_timeout(150)
    tr = svg.locator(".uso-zoom").get_attribute("transform")
    import re
    tx, ty, kz = map(float, re.match(r"translate\(([-\d.e]+),([-\d.e]+)\) scale\(([-\d.e]+)\)", tr).groups())
    assert kz > 8
    x = box["x"] + (tx + kz * (c + 0.5)) * escala
    y = box["y"] + (ty + kz * (f + 0.5)) * escala
    page.mouse.move(x, y)
    globo = page.locator("#uso-mb-globo")
    expect(globo).to_be_visible()
    dl = globo.locator(".globo-uso")
    expect(dl).to_have_attribute("data-capa", CAPAS[k - 1])
    assert int(dl.get_attribute("data-uso-antes")) == ua[f, c] and int(dl.get_attribute("data-uso-despues")) == ub[f, c]
    expect(dl).to_contain_text(uso["usos"][int(ua[f, c]) - 1]["nombre"])
    expect(dl).to_contain_text(uso["usos"][int(ub[f, c]) - 1]["nombre"])
    municipio = globo.locator("b").inner_text()
    assert municipio in uso_mun["ha"]["2024_2025"]
    page.mouse.click(x, y)
    clic = page.locator("#uso-mb-clic")
    expect(clic).to_be_visible()
    expect(clic).to_contain_text("2024 → 2025")
    cd = clic.locator("dl")
    expect(cd).to_have_attribute("data-capa", CAPAS[k - 1])
    assert float(cd.get_attribute("data-ha-estado")) == pytest.approx(t[k - 1], abs=0.01)
    mm = np.array(uso_mun["ha"]["2024_2025"][municipio]).reshape(8, 8)
    assert float(cd.get_attribute("data-ha-municipio")) == pytest.approx(_totales(mm)[k - 1], abs=0.01)
    expect(clic).to_contain_text(f"{miles(t[k - 1])} ha")
    expect(clic).to_contain_text(municipio)
    captura(page, CAPTURAS_C33 / "c33_2_capas_y_clic_claro.jpg", type="jpeg", quality=85)
    # Una capa oculta no da total con el clic
    page.locator("#uso-mb-deslizador").fill(str(k - 1))
    page.mouse.click(x, y)
    expect(clic).to_be_hidden()
    assert reg.errores == [], reg.errores


def test_c33_cualquier_par_y_municipio_sin_cifra(abrir, servidor, uso):
    """Un par no consecutivo (de los 120): cantidades del estado; por municipio no hay matriz y lo dice."""
    page, reg = _abrir_uso(abrir, servidor, 2012, 2019)
    t = _totales(uso["transiciones"]["2012_2019"])
    for (k, v, vis, txt), esperado in zip(_cantidades(page), t):
        assert v == pytest.approx(esperado, abs=0.01), k
    expect(page.locator("#uso-mb-leyenda-titulo")).to_contain_text("2012")
    abrir_plegable(page, "#uso-mb-tabla-det")
    tabla = page.locator("#uso-mb-tabla")
    m = uso["transiciones"]["2012_2019"]
    expect(tabla.locator("tr[data-uso='1'] td").nth(4)).to_have_text(miles(m[0][3]))    # bosque → agrícola
    # Con un municipio elegido y sin matriz municipal para el par: las del estado, con aviso
    page.goto(servidor + "?modo=comparar&desde=2012&hasta=2019&pestana=incendios&mun=Amecameca")
    esperar_lista(page)
    abrir_plegable(page, "#uso-mb")
    page.wait_for_function("document.getElementById('uso-mb').dataset.estado === 'listo'")
    quien = page.locator("#uso-mb-quien")
    expect(quien).to_contain_text(f"Hectáreas de Estado de México")
    expect(quien).to_contain_text("Por municipio solo hay pares consecutivos")
    assert reg.errores == [], reg.errores


def test_c33_municipio_elegido_par_consecutivo(abrir, servidor, uso_mun):
    nombre = "Luvianos"
    page, reg = abrir(servidor + f"?modo=comparar&desde=2023&hasta=2024&pestana=incendios&mun={nombre}")
    pestana(page, "incendios")
    abrir_plegable(page, "#uso-mb")
    page.wait_for_function("document.getElementById('uso-mb').dataset.estado === 'listo'")
    expect(page.locator("#uso-mb-quien")).to_contain_text(f"Hectáreas de {nombre}")
    t = _totales(np.array(uso_mun["ha"]["2023_2024"][nombre]).reshape(8, 8))
    for (k, v, vis, txt), esperado in zip(_cantidades(page), t):
        assert v == pytest.approx(esperado, abs=0.01), k
    assert reg.errores == [], reg.errores


def test_c33_par_fuera_de_mapbiomas(abrir, servidor, indice):
    """2025 → 2026 (preliminar) sale de 2010–2025: mensaje claro, sin mapa."""
    pre = [c for c in indice["comparaciones"] if c.get("preliminar")]
    if not pre:
        pytest.skip("sin comparación preliminar")
    p = pre[0]
    page, reg = abrir(servidor + f"?modo=comparar&desde={p['base']}&hasta={p['actual']}&pestana=incendios")
    pestana(page, "incendios")
    abrir_plegable(page, "#uso-mb")
    aviso = page.locator("#uso-mb-aviso")
    expect(aviso).to_be_visible()
    expect(aviso).to_contain_text("cubre 2010–2025")
    expect(aviso).to_contain_text(f"{p['base']} → {p['actual']}")
    expect(page.locator("#uso-mb-contenido")).to_be_hidden()
    # Un año: tampoco hay cambio de uso
    page.goto(servidor + "?modo=anio&anio=2020&pestana=incendios")
    esperar_lista(page)
    expect(page.locator("#uso-mb-resumen")).to_contain_text("Comparar años")
    assert reg.errores == [], reg.errores


def test_c33_capturas_claro_y_oscuro(abrir, servidor):
    """Mapa base (sin capas), capas encima y tema oscuro; solo guarda con CAPTURAS=1."""
    page, reg = _abrir_uso(abrir, servidor, 2010, 2025)
    page.locator("#uso-mb-deslizador").fill("0")
    expect(page.locator("#uso-mb-mapa")).to_have_attribute("data-capas", "0")
    captura(page.locator("#uso-mb"), CAPTURAS_C33 / "c33_1_base_claro.jpg", type="jpeg", quality=85)
    page.locator("#uso-mb-deslizador").fill("6")
    captura(page.locator("#uso-mb"), CAPTURAS_C33 / "c33_3_capas_claro.jpg", type="jpeg", quality=85)
    page.evaluate("document.documentElement.dataset.theme = 'dark'")
    page.wait_for_function("document.getElementById('uso-mb-mapa').dataset.listo === 'true'")
    page.wait_for_timeout(300)
    captura(page.locator("#uso-mb"), CAPTURAS_C33 / "c33_4_capas_oscuro.jpg", type="jpeg", quality=85)
    page.locator("#uso-mb-deslizador").fill("0")
    captura(page.locator("#uso-mb"), CAPTURAS_C33 / "c33_5_base_oscuro.jpg", type="jpeg", quality=85)
    assert reg.errores == [], reg.errores


def test_c33_archivo_unico_solo_tabla(page, uso):
    """El archivo único no lleva las capas ni las matrices municipales: cantidades, tabla y aviso del sitio."""
    if not ARCHIVO_UNICO.exists():
        pytest.skip("No existe docs/mapa_edomex.html")
    html = ARCHIVO_UNICO.read_text(encoding="utf-8")
    assert '"uso_mapbiomas.json":{' in html and '"uso_mapbiomas_municipios.json":{' not in html
    page.goto(ARCHIVO_UNICO.as_uri() + "?modo=comparar&desde=2024&hasta=2025&pestana=incendios", timeout=120_000)
    esperar_lista(page)
    pestana(page, "incendios")
    abrir_plegable(page, "#uso-mb")
    page.wait_for_function("document.getElementById('uso-mb').dataset.estado === 'listo'", timeout=60_000)
    expect(page.locator("#uso-mb-solo-sitio")).to_be_visible()
    expect(page.locator("#uso-mb-lienzo")).to_be_hidden()
    expect(page.locator("#uso-mb-tabla")).to_be_visible()
    t = _totales(uso["transiciones"]["2024_2025"])
    for (k, v, vis, txt), esperado in zip(_cantidades(page), t):
        assert v == pytest.approx(esperado, abs=0.01), k
