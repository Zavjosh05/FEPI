"""C-30: superficie forestal según MapBiomas en la página de la Calculadora.

- Tarjeta «Superficie forestal» del Resumen: el bosque de MapBiomas (clases 1 = 88 + 89 + 3 + 5, sin la plantación
  9) del año, para el Estado o el municipio, con su desglose por tipo, junto a la cifra de PROBOSQUE y a la
  medición propia («bosque con copa»), una línea de por qué difieren y la fuente con su cita.
- Evolución de MapBiomas 2010–2025 aparte, en barras apiladas por tipo con un solo eje.
- Bloque «Según MapBiomas» del balance del periodo (transiciones del ráster o diferencia de superficie).
- Capa «MapBiomas: cobertura AAAA» con leyenda y clase al pasar el cursor (solo en el sitio).
- Ruido anual, cuadre con la API y el salto de 2024 → 2025 en «Fuentes y método».
"""

from __future__ import annotations

import csv
import json

import pytest
from playwright.sync_api import expect

from conftest import ARCHIVO_UNICO, DATOS, RESULTADOS, esperar_lista, miles, pestana

MB_CSV = RESULTADOS / "validacion_mapbiomas"


def _num(txt):
    t = txt.replace("ha", "").replace(",", "").replace("−", "-").replace("+", "").strip()
    return float(t)


@pytest.fixture(scope="module")
def mb(indice):
    if not indice.get("mapbiomas"):
        pytest.skip("El sitio no tiene MapBiomas (falta resultados/validacion_mapbiomas)")
    return indice["mapbiomas"]


def _api_estado(anio):
    """Bosque del estado según la API: suma de las clases 88, 89, 3 y 5 (bosque_por_anio.csv de C-28)."""
    with open(MB_CSV / "bosque_por_anio.csv", encoding="utf-8") as f:
        fila = next(r for r in csv.DictReader(f) if int(r["anio"]) == anio)
    tipos = [float(fila[c]) for c in ("bosque_templado_ha", "bosque_tropical_seco_ha", "bosque_tropical_humedo_ha", "manglar_ha")]
    return sum(tipos), float(fila["bosque_ha"]), float(fila["superficie_territorio_ha"])


def test_c30_tarjeta_superficie_mapbiomas_cuadra_con_la_api(abrir, servidor, indice, mb):
    """Al abrir (Hasta = 2025): 1,281,495 ha de MapBiomas en 2025, el 57 % del estado, igual a la suma de la
    API por clase; junto a PROBOSQUE y a la medición propia, con el porqué, la fuente y la cita."""
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    suma, bosque, sup = _api_estado(2025)
    assert abs(suma - bosque) < 0.05                       # el nivel 1 es la suma de sus hijos
    assert round(bosque) == 1_281_495
    tarjeta = page.locator("#tarjeta-superficie")
    expect(tarjeta).to_be_visible()
    cifra = tarjeta.locator("#superficie-contraste")
    expect(cifra).to_be_visible()
    expect(cifra).to_have_attribute("data-anio", "2025")
    expect(cifra).to_contain_text("1,281,495 ha")
    expect(cifra).to_contain_text(f"{bosque / sup * 100:.1f} % del estado")
    assert round(bosque / sup * 100) == 57
    # Desglose por clase, que suma el total
    tipos = tarjeta.locator("#superficie-tipos li")
    assert tipos.count() == 4
    vals = [_num(t) for t in tipos.locator("b").all_text_contents()]
    assert abs(sum(vals) - round(bosque)) <= 2
    expect(tarjeta.locator("#superficie-tipos")).to_contain_text("Bosque templado")
    expect(tarjeta.locator("#superficie-tipos")).to_contain_text("Bosque tropical seco")
    # Siempre junto a PROBOSQUE y a la medición propia
    expect(tarjeta.locator("#superficie-probosque")).to_contain_text("1,065,367 ha")
    propia = tarjeta.locator("#superficie-propia")
    expect(propia).to_contain_text("Bosque con copa (Sentinel-2/Landsat, umbral NDVI)")
    of = {e["anio"]: e["bosque_ha"] for e in indice.get("evolucion_oficial") or []}
    if 2025 in of:
        expect(propia).to_contain_text(f"{miles(of[2025])} ha")
    # Por qué difieren, fuente, colección, licencia y cita
    expect(tarjeta.locator("#superficie-por-que")).to_contain_text("vegetación secundaria")
    expect(tarjeta.locator("#superficie-por-que")).to_contain_text("cuatro veces la selva baja")
    expect(tarjeta).to_contain_text("colección 1.1")
    expect(tarjeta).to_contain_text("CC BY 4.0")
    expect(tarjeta).to_contain_text("Proyecto MapBiomas México – Colección 1.1")
    # Un año: el año elegido
    page.goto(servidor + "?modo=anio&anio=2013")
    esperar_lista(page)
    s13, b13, _ = _api_estado(2013)
    expect(page.locator("#superficie-contraste")).to_contain_text(f"{miles(b13)} ha")
    assert reg.errores == [], reg.errores


def test_c30_tarjeta_y_evolucion_por_municipio(abrir, servidor, mb):
    """Un municipio: su bosque de MapBiomas (cifras de la API por municipio) y su serie 2010–2025 aparte."""
    with open(MB_CSV / "bosque_por_municipio.csv", encoding="utf-8") as f:
        filas = [r for r in csv.DictReader(f) if r["unidad"] == "Amecameca"]
    api = {int(r["anio"]): float(r["bosque_mapbiomas_ha"]) for r in filas}
    page, reg = abrir(servidor + "?modo=comparar&desde=2017&hasta=2020&mun=Amecameca")
    page.wait_for_function("() => document.querySelector('#superficie-contraste')?.dataset.ha")
    expect(page.locator("#superficie-titulo")).to_contain_text("Amecameca")
    expect(page.locator("#superficie-contraste")).to_contain_text(f"{miles(api[2020])} ha")
    expect(page.locator("#superficie-contraste")).to_contain_text("del municipio")
    expect(page.locator("#superficie-probosque")).to_contain_text("todo el estado")
    # Balance según MapBiomas del par (municipio: diferencia de superficie)
    bloque = page.locator("#balance-mapbiomas")
    expect(bloque).to_be_visible()
    expect(bloque.locator("#balance-mb-cifras")).to_have_attribute("data-modo", "diferencia")
    assert int(bloque.locator("#balance-mb-cifras").get_attribute("data-neto")) == round(api[2020] - api[2017])
    # Evolución: barras de MapBiomas del municipio, 16 años, eje desde cero
    pestana(page, "evolucion")
    ev = page.locator("#evolucion-mapbiomas")
    expect(ev.locator("#evolucion-mb-titulo")).to_contain_text("Amecameca")
    cols = ev.locator(".ev-col")
    assert cols.count() == len(mb["anios"])
    has = {int(a): int(v) for a, v in cols.evaluate_all("cs => cs.map(c => [c.dataset.anio, c.dataset.ha])")}
    assert has == {a: round(v) for a, v in api.items()}
    assert ev.locator(".rejilla-y text").first.text_content() == "0"
    assert reg.errores == [], reg.errores


def test_c30_evolucion_estado_aparte_con_un_eje(abrir, servidor, mb):
    page, reg = abrir(servidor + "?pestana=evolucion")
    ev = page.locator("#evolucion-mapbiomas")
    expect(ev).to_be_visible()
    cols = ev.locator(".ev-col")
    assert cols.count() == 16
    has = cols.evaluate_all("cs => cs.map(c => Number(c.dataset.ha))")
    assert has == [round(v) for v in mb["estado"]["bosque"]]
    assert ev.locator("svg").count() == 1                     # una sola gráfica, un solo eje y
    expect(ev.locator("#mb-ref-probosque")).to_contain_text("PROBOSQUE 2021")
    # La evolución propia sigue en su escala (no la aplastan los 1.28 millones)
    expect(page.locator("#evolucion-barras .evo-graf")).to_be_visible()
    ev.locator(".ev-col[data-anio='2025']").hover()
    expect(ev.locator(".dato-graf")).to_contain_text("1,281,495 ha")
    assert reg.errores == [], reg.errores


def test_c30_balance_segun_mapbiomas_con_transiciones(abrir, servidor, mb):
    """Par consecutivo en el Estado: pérdida y ganancia brutas de las transiciones de C-28 y el neto."""
    tr = mb["transiciones"]["2024_2025"]
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    bloque = page.locator("#balance-mapbiomas")
    expect(bloque).to_be_visible()
    expect(bloque.locator("#balance-mb-titulo")).to_contain_text("Según MapBiomas")
    cifras = bloque.locator("#balance-mb-cifras")
    expect(cifras).to_have_attribute("data-modo", "transiciones")
    expect(cifras).to_contain_text(f"−{miles(tr['perdida'])}")
    expect(cifras).to_contain_text(f"+{miles(tr['ganancia'])}")
    assert int(cifras.get_attribute("data-neto")) == round(tr["ganancia"] - tr["perdida"])
    assert round(tr["ganancia"]) == 43_892
    expect(bloque).to_contain_text("Cautela")
    # Va aparte del balance de la medición propia
    assert page.locator("#balance #balance-mb-cifras").count() == 0
    # Un año: sin bloque de balance
    page.goto(servidor + "?modo=anio&anio=2020")
    esperar_lista(page)
    expect(page.locator("#balance-mapbiomas")).to_be_hidden()
    assert reg.errores == [], reg.errores


def test_c30_capa_mapbiomas_en_el_mapa(abrir, servidor, indice, mb):
    """La capa del año se pide solo al verla, con su leyenda por tipo de bosque y la clase en el cursor."""
    assert mb["capas"]["anios"] == list(range(2010, 2026))
    assert all((DATOS / f"mapbiomas/mapbiomas_{a}.png").exists() for a in mb["capas"]["anios"])
    page, reg = abrir()
    assert not any(r.startswith("mapbiomas/") for r in reg.datos(servidor))   # carga inicial ligera
    page.goto(servidor + "?modo=anio&anio=2025&vista=mapbiomas&pestana=mapa")
    esperar_lista(page, "mapbiomas_2025.png")
    assert "mapbiomas/mapbiomas_2025.png" in reg.datos(servidor)
    assert not any(r.startswith("mapbiomas/mapbiomas_2024") for r in reg.datos(servidor))
    expect(page.locator("#vistas [data-vista=mapbiomas]")).to_have_attribute("aria-checked", "true")
    expect(page.locator("#leyenda-titulo")).to_have_text("MapBiomas: cobertura 2025")
    ley = page.locator("#leyenda")
    for nombre in ("Bosque templado", "Bosque tropical seco", "Pastizal y matorral", "Cultivos", "Zona construida", "Agua"):
        expect(ley).to_contain_text(nombre)
    expect(ley.locator("[data-grupo=templado]")).to_contain_text(f"{miles(mb['estado']['tipos']['templado'][-1])} ha")
    # Cursor: la clase del punto y el bosque del municipio
    caja = page.locator("#mapa").bounding_box()
    page.mouse.move(caja["x"] + caja["width"] * 0.35, caja["y"] + caja["height"] * 0.5)
    globo = page.locator("#globo")
    expect(globo).to_be_visible()
    expect(globo).to_contain_text("MapBiomas 2025")
    clase = globo.locator(".globo-mb").get_attribute("data-clase")
    assert clase in {g["k"] for g in mb["capas"]["grupos"]} | {"ninguna"}
    # En Comparar años, la capa es la del año «Hasta»
    page.goto(servidor + "?modo=comparar&desde=2017&hasta=2020&vista=mapbiomas&pestana=mapa")
    esperar_lista(page, "mapbiomas_2020.png")
    expect(page.locator("#leyenda-titulo")).to_have_text("MapBiomas: cobertura 2020")
    assert reg.errores == [], reg.errores


def test_c30_fuentes_ruido_cuadre_y_salto(abrir, servidor, mb):
    page, reg = abrir(servidor + "?pestana=fuentes")
    li = page.locator("#lectura-mapbiomas")
    expect(li).to_be_visible()
    expect(li.locator("#mb-ruido")).to_contain_text("1.2–1.6 %")
    expect(li.locator("#mb-ruido")).to_contain_text("6.2–8.3 % de Impact Observatory")
    expect(li.locator("#mb-cuadre")).to_contain_text("+0.3 %")
    expect(li.locator("#mb-cuadre")).to_contain_text("Cuautitlán")
    expect(li.locator("#mb-salto")).to_contain_text("43,892 ha")
    expect(page.locator("#alcances")).to_contain_text("MapBiomas México, colección 1.1")
    assert reg.errores == [], reg.errores


def test_c30_archivo_unico_sin_las_capas(mb):
    """El archivo único lleva la tarjeta, la evolución y el balance, pero no las 16 capas (van solo en el sitio)."""
    if not ARCHIVO_UNICO.exists():
        pytest.skip("No existe docs/mapa_edomex.html")
    html = ARCHIVO_UNICO.read_text(encoding="utf-8")
    assert '"mapbiomas.json"' in html and "superficie-contraste" in html
    assert "mapbiomas/mapbiomas_2025.png" not in html
    assert '"solo_sitio":true' in html
