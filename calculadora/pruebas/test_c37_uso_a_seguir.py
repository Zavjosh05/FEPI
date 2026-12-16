"""C-37: «Uso a seguir» en el antes y después del uso del suelo (MapBiomas, pestaña «Incendios y uso»).

Con Bosque (por omisión) las capas son las de C-33, idénticas. Con otro uso U: una capa por cada uso al que pasó
U (pérdidas, % del área de U en el año inicial), una por cada uso del que llegó a U (ganancias, % de lo que no era
U), los cambios que no involucran a U y sin cambio; todo de la matriz de transición a 30 m.

Capturas (solo con CAPTURAS=1) en documentacion/5_seguimiento/capturas_c37/.
"""
from __future__ import annotations

import json
import re

import numpy as np
import pytest
from playwright.sync_api import expect

from conftest import DATOS, RAIZ, abrir_plegable, captura, miles, pestana

CAPTURAS_C37 = RAIZ / "documentacion" / "5_seguimiento" / "capturas_c37"
CAPAS_BOSQUE = ["b_agr", "b_pas", "b_urb", "b_otr", "ganancia", "otros", "sin"]


@pytest.fixture(scope="module")
def uso():
    return json.loads((DATOS / "uso_mapbiomas.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def tabla_uso(indice):
    t = np.full(256, 8, dtype=np.uint8)
    for v, u in indice["uso_mapbiomas"]["capas"]["uso_de_valor"].items():
        t[int(v)] = u
    return t


def _capa_bosque(a, b):
    if a == 1 and b == 4: return 1
    if a == 1 and b == 3: return 2
    if a == 1 and b == 5: return 3
    if a == 1 and b != 1: return 4
    if a != 1 and b == 1: return 5
    if a != b: return 6
    return 7


def _capas_u(m, u):
    """Capas esperadas para el uso u (1..7): [(clave, ha, tipo)] como la página, ordenadas por hectáreas."""
    m = np.asarray(m, dtype=float)
    i = u - 1
    otros = [v for v in range(1, 9) if v != u]
    perd = sorted([v for v in otros if m[i, v - 1] > 0], key=lambda v: -m[i, v - 1])
    gan = sorted([v for v in otros if m[v - 1, i] > 0], key=lambda v: -m[v - 1, i])
    mask = np.ones_like(m, dtype=bool)
    mask[i, :] = mask[:, i] = False
    np.fill_diagonal(mask, False)
    return ([(f"pierde_{v}", m[i, v - 1], "perdida") for v in perd]
            + [(f"gana_{v}", m[v - 1, i], "ganancia") for v in gan]
            + [("otros", m[mask].sum(), "otros"), ("sin", np.trace(m), "sin")])


def _abrir_uso(abrir, servidor, desde, hasta):
    page, reg = abrir(servidor + f"?modo=comparar&desde={desde}&hasta={hasta}&pestana=incendios")
    pestana(page, "incendios")
    abrir_plegable(page, "#uso-mb")
    page.wait_for_function("p => document.getElementById('uso-mb-mapa').dataset.par === p "
                           "&& document.getElementById('uso-mb-mapa').dataset.listo === 'true'",
                           arg=f"{desde}_{hasta}", timeout=60_000)
    return page, reg


def _seguir(page, u):
    page.locator("#uso-mb-seguir").select_option(str(u))
    page.wait_for_function("u => document.getElementById('uso-mb').dataset.estado === 'listo' "
                           "&& document.getElementById('uso-mb-balance').dataset.uso === u "
                           "&& document.getElementById('uso-mb-mapa').dataset.uso === u "
                           "&& document.getElementById('uso-mb-mapa').dataset.listo === 'true'",
                           arg=str(u), timeout=60_000)


def _cantidades(page):
    return page.locator("#uso-mb-capas li").evaluate_all(
        "ls => ls.map(l => [l.dataset.capa, Number(l.dataset.ha), l.dataset.visible, l.dataset.tipo, l.innerText])")


def _balance(page):
    return page.locator("#uso-mb-balance").evaluate(
        "b => Object.fromEntries(['inicial', 'final', 'pierde', 'gana', 'neto'].map(k => [k, Number(b.dataset[k])]))")


def test_c37_bosque_por_omision_igual_que_antes(abrir, servidor, uso):
    """Bosque es el uso por omisión y da las siete capas de C-33; volver a Bosque tras otro uso las repite."""
    page, reg = _abrir_uso(abrir, servidor, 2024, 2025)
    expect(page.locator("#uso-mb-seguir")).to_have_value("1")
    m = np.array(uso["transiciones"]["2024_2025"])
    t = np.zeros(7)
    for i in range(8):
        for j in range(8):
            t[_capa_bosque(i + 1, j + 1) - 1] += m[i, j]
    antes = _cantidades(page)
    assert [f[0] for f in antes] == CAPAS_BOSQUE
    for f, esperado in zip(antes, t):
        assert f[1] == pytest.approx(esperado, abs=0.01), f[0]
    assert [f[2] for f in antes] == ["true"] * 6 + ["false"]
    expect(page.locator("#uso-mb-deslizador")).to_have_attribute("max", "7")
    expect(page.locator("#uso-mb-mapa")).to_have_attribute("data-capas", "6")
    expect(page.locator("[data-capa=b_pas]")).to_contain_text("% del bosque de 2024")
    expect(page.locator("#uso-mb-resumen")).to_contain_text(f"el bosque pierde {miles(t[:4].sum())} ha y gana {miles(t[4])} ha")
    b = _balance(page)
    assert b["inicial"] == pytest.approx(m[0].sum(), abs=0.01) and b["final"] == pytest.approx(m[:, 0].sum(), abs=0.01)
    assert b["pierde"] == pytest.approx(t[:4].sum(), abs=0.01) and b["gana"] == pytest.approx(t[4], abs=0.01)
    assert b["neto"] == pytest.approx(b["final"] - b["inicial"], abs=0.02)
    expect(page.locator("#uso-mb-balance")).to_contain_text("Bosque")
    # Otro uso y de regreso: lo mismo que al principio
    _seguir(page, 4)
    assert _cantidades(page)[0][0].startswith("pierde_")
    _seguir(page, 1)
    assert _cantidades(page) == antes
    expect(page.locator("#uso-mb-mapa")).to_have_attribute("data-capas", "6")
    assert reg.errores == [], reg.errores


def test_c37_agricola_2020_2021_cifras_contra_la_matriz(abrir, servidor, uso, tabla_uso):
    page, reg = _abrir_uso(abrir, servidor, 2020, 2021)
    _seguir(page, 4)
    m = np.array(uso["transiciones"]["2020_2021"])
    esperadas = _capas_u(m, 4)
    filas = _cantidades(page)
    assert [f[0] for f in filas] == [e[0] for e in esperadas]
    assert [f[3] for f in filas] == [e[2] for e in esperadas]
    for f, (k, v, tipo) in zip(filas, esperadas):
        assert f[1] == pytest.approx(v, abs=0.01), k
        assert f"{miles(v)} ha" in f[4] and "%" in f[4], k
    area = m[3].sum()
    no_u = m.sum() - area
    # Pérdidas: suman el área agrícola inicial menos la diagonal; % del área agrícola de 2020
    perdidas = sum(f[1] for f in filas if f[3] == "perdida")
    assert perdidas == pytest.approx(area - m[3, 3], abs=0.05)
    ganancias = sum(f[1] for f in filas if f[3] == "ganancia")
    assert ganancias == pytest.approx(m[:, 3].sum() - m[3, 3], abs=0.05)
    agr_bos = page.locator("[data-capa=pierde_1]")
    expect(agr_bos).to_contain_text("Agrícola → bosque")
    expect(agr_bos).to_contain_text(f"{m[3, 0] / area * 100:.1f} % del área agrícola de 2020")
    bos_agr = page.locator("[data-capa=gana_1]")
    expect(bos_agr).to_contain_text("Bosque → agrícola")
    expect(bos_agr).to_contain_text(f"{m[0, 3] / no_u * 100:.1f} % de lo que no era agrícola en 2020")
    expect(page.locator("[data-capa=otros]")).to_contain_text("no involucran a agrícola")
    # Resumen y balance: área inicial → final, pierde, gana, neto
    b = _balance(page)
    assert b["inicial"] == pytest.approx(area, abs=0.01) and b["final"] == pytest.approx(m[:, 3].sum(), abs=0.01)
    assert b["pierde"] == pytest.approx(perdidas, abs=0.01) and b["gana"] == pytest.approx(ganancias, abs=0.01)
    assert b["neto"] == pytest.approx(ganancias - perdidas, abs=0.05)
    bal = page.locator("#uso-mb-balance")
    expect(bal).to_contain_text(f"{miles(area)} ha en 2020 → {miles(m[:, 3].sum())} ha en 2021")
    expect(bal).to_contain_text(f"pierde {miles(perdidas)} ha, gana {miles(ganancias)} ha, neto")
    expect(page.locator("#uso-mb-resumen")).to_contain_text(f"agrícola pierde {miles(perdidas)} ha y gana {miles(ganancias)} ha")
    # Deslizador: todas las capas menos «sin cambio»
    n = len(esperadas)
    expect(page.locator("#uso-mb-deslizador")).to_have_attribute("max", str(n))
    expect(page.locator("#uso-mb-mapa")).to_have_attribute("data-capas", str(n - 1))
    page.locator("#uso-mb-deslizador").fill("1")
    assert [f[2] for f in _cantidades(page)] == ["true"] + ["false"] * (n - 1)
    page.locator("#uso-mb-deslizador").fill(str(n - 1))
    # Cursor y clic sobre una celda de una capa de pérdida o ganancia de lo agrícola
    from PIL import Image
    ua = tabla_uso[np.array(Image.open(DATOS / "mapbiomas" / "mapbiomas_2020.png"))]
    ub = tabla_uso[np.array(Image.open(DATOS / "mapbiomas" / "mapbiomas_2021.png"))]
    punto = None
    for (x, y) in ((4, 1), (1, 4), (4, 3), (3, 4), (4, 5)):
        f_, c_ = np.nonzero((ua == x) & (ub == y))
        if len(f_):
            punto, clave = (int(f_[len(f_) // 2]), int(c_[len(f_) // 2])), (f"pierde_{y}" if x == 4 else f"gana_{x}")
            break
    assert punto, "no hay celdas de cambio de lo agrícola"
    f, c = punto
    alto, ancho = ua.shape
    svg = page.locator("#uso-mb-mapa")
    box = svg.bounding_box()
    page.mouse.wheel(0, box["y"] + (f + 0.5) * box["width"] / ancho - 450)
    page.wait_for_timeout(200)
    box = svg.bounding_box()
    escala = box["width"] / ancho
    page.mouse.move(box["x"] + (c + 0.5) * escala, box["y"] + (f + 0.5) * escala)
    for _ in range(4):
        page.mouse.wheel(0, -500)
        page.wait_for_timeout(150)
    tr = svg.locator(".uso-zoom").get_attribute("transform")
    tx, ty, kz = map(float, re.match(r"translate\(([-\d.e]+),([-\d.e]+)\) scale\(([-\d.e]+)\)", tr).groups())
    x = box["x"] + (tx + kz * (c + 0.5)) * escala
    y = box["y"] + (ty + kz * (f + 0.5)) * escala
    page.mouse.move(x, y)
    dl = page.locator("#uso-mb-globo .globo-uso")
    expect(dl).to_have_attribute("data-capa", clave)
    page.mouse.click(x, y)
    cd = page.locator("#uso-mb-clic dl")
    expect(cd).to_have_attribute("data-capa", clave)
    v = dict((e[0], e[1]) for e in esperadas)[clave]
    assert float(cd.get_attribute("data-ha-estado")) == pytest.approx(v, abs=0.01)
    expect(page.locator("#uso-mb-clic")).to_contain_text(f"{miles(v)} ha")
    assert reg.errores == [], reg.errores


def test_c37_cada_uso_cuadra_con_la_matriz(abrir, servidor, uso):
    """Para cada uso: suma de pérdidas = área inicial − diagonal y final − inicial = ganancias − pérdidas."""
    page, reg = _abrir_uso(abrir, servidor, 2012, 2019)
    m = np.array(uso["transiciones"]["2012_2019"])
    for u in range(2, 8):
        _seguir(page, u)
        filas = _cantidades(page)
        esperadas = _capas_u(m, u)
        assert [f[0] for f in filas] == [e[0] for e in esperadas], u
        perd = sum(f[1] for f in filas if f[3] == "perdida")
        gan = sum(f[1] for f in filas if f[3] == "ganancia")
        assert perd == pytest.approx(m[u - 1].sum() - m[u - 1, u - 1], abs=0.05), u
        b = _balance(page)
        assert b["final"] - b["inicial"] == pytest.approx(gan - perd, abs=0.05), u
    assert reg.errores == [], reg.errores


def test_c37_capturas_claro_y_oscuro(abrir, servidor):
    """Agrícola 2020 → 2021 con sus capas, en claro y en oscuro; solo guarda con CAPTURAS=1."""
    CAPTURAS_C37.mkdir(parents=True, exist_ok=True)
    page, reg = _abrir_uso(abrir, servidor, 2020, 2021)
    _seguir(page, 4)
    captura(page.locator("#uso-mb"), CAPTURAS_C37 / "c37_1_agricola_claro.jpg", type="jpeg", quality=85)
    _seguir(page, 3)
    captura(page.locator("#uso-mb"), CAPTURAS_C37 / "c37_2_pastizal_claro.jpg", type="jpeg", quality=85)
    _seguir(page, 4)
    page.evaluate("document.documentElement.dataset.theme = 'dark'")
    page.wait_for_function("document.getElementById('uso-mb-mapa').dataset.listo === 'true'")
    page.wait_for_timeout(300)
    captura(page.locator("#uso-mb"), CAPTURAS_C37 / "c37_3_agricola_oscuro.jpg", type="jpeg", quality=85)
    _seguir(page, 5)
    page.wait_for_timeout(300)
    captura(page.locator("#uso-mb"), CAPTURAS_C37 / "c37_4_urbano_oscuro.jpg", type="jpeg", quality=85)
    assert reg.errores == [], reg.errores
