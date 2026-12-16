"""C-32: la copa de la zona ampliada separada en «bosque con copa» y «otra vegetación verde».

- Cuadre numérico sin red: la parte «bosque con copa» (claves de la zona arbolada) coincide, año por año y par
  por par, con la serie de la zona arbolada; las dos partes suman la copa de la zona ampliada.
- Página: la tarjeta, la evolución y el balance de la zona ampliada muestran los dos renglones.
"""
from __future__ import annotations

import json
import sys

import pandas as pd
import pytest

from conftest import RAIZ, esperar_lista

sys.path.insert(0, str(RAIZ / "calculadora" / "src"))
RES = RAIZ / "calculadora" / "resultados"
AMP = RES / "edomex_serie_2010_2025_zona_ampliada"
RAP = RES / "edomex_serie_2010_2025_rapida"
hay = (AMP / "serie_2010_2025.json").exists() and (RAP / "serie_2010_2025.csv").exists()
pytestmark_series = pytest.mark.skipif(not hay, reason="faltan las series de la zona ampliada o de la arbolada")
OTRA = "Otra vegetación verde (matorral secundario y pastizal; no son árboles)"


def _separada():
    from mapa_interactivo import copa_separada_ampliada
    anios = json.loads((AMP / "serie_2010_2025.json").read_text(encoding="utf-8"))["anios"]
    return anios, copa_separada_ampliada(AMP, anios)


@pytestmark_series
def test_c32_bosque_con_copa_coincide_con_la_zona_arbolada_cada_anio():
    anios, (anual, _, _) = _separada()
    s = pd.read_csv(RAP / "serie_2010_2025.csv")
    s = s[s["tipo_bosque"] == "Todos"]
    sa = pd.read_csv(AMP / "serie_2010_2025.csv")
    sa = sa[sa["tipo_bosque"] == "Todos"]
    for a in anios:
        rap = s[s["anio"] == a].set_index("unidad")["bosque_ha"]
        amp = sa[sa["anio"] == a].set_index("unidad")["bosque_ha"]
        for u, v in rap.items():
            arb = anual.get((u, "arb"), {}).get(a, 0.0)  # sin zona forestal: no hay filas
            otra = anual.get((u, "otra"), {}).get(a, 0.0)
            assert abs(arb - v) < 0.02, (a, u, arb, v)  # mismos píxeles, mismas hectáreas
            assert abs(arb + otra - amp[u]) < 0.02, (a, u)  # las dos partes suman la copa ampliada


@pytestmark_series
def test_c32_balance_de_la_parte_arbolada_coincide_con_el_de_la_zona_arbolada():
    anios, (_, pares, _) = _separada()
    comparados = 0
    for ruta in sorted(RAP.glob("balance_*.csv")):
        clave = ruta.stem.removeprefix("balance_")
        if clave not in pares:
            continue
        b = pd.read_csv(ruta)
        perd = (b["perdida_incendio_ha"].fillna(0) + b["otras_perdidas_ha"].fillna(0)).sum()
        # En las corridas rápidas no hay incendios: la pérdida es la misma suma en las dos zonas
        t = [sum(v[k] for (_, parte), v in pares[clave].items() if parte == "arb") for k in range(5)]
        assert abs(t[1] - b["bosque_actual_ha"].sum()) < 0.5, clave
        assert abs(t[0] - b["bosque_base_ha"].sum()) < 0.5, clave
        assert abs(t[2] - perd) < 0.5 and abs(t[3] - b["ganancia_ha"].sum()) < 0.5, clave
        assert abs(t[4] - b["cambio_neto_ha"].sum()) < 0.5, clave
        comparados += 1
    assert comparados >= 45


# ---------------------------------------------------------------- página
def _za(indice):
    if not indice.get("zona_ampliada") or "arb" not in indice["zona_ampliada"].get("estado", {}):
        pytest.skip("El sitio no tiene la zona ampliada con la copa separada")
    return indice["zona_ampliada"]


def test_c32_indice_trae_las_dos_partes_y_suman(indice):
    za = _za(indice)
    for k, (arb, otra, tot) in enumerate(zip(za["estado"]["arb"], za["estado"]["otra"], za["estado"]["bosque"])):
        assert abs(arb + otra - tot) < 0.1, za["anios"][k]
    assert abs(za["zona_arbolada_ha"] + za["zona_otra_ha"] - za["zona_ha"]) < 0.1
    par = za["pares"]["2024_2025"]
    assert abs(par["arb"]["neto"] + par["otra"]["neto"] - par["neto"]) < 0.1
    assert abs(par["arb"]["perdida"] + par["otra"]["perdida"] - par["perdida"]) < 0.1
    assert abs(par["arb"]["ganancia"] + par["otra"]["ganancia"] - par["ganancia"]) < 0.1


def test_c32_tarjeta_muestra_dos_renglones(abrir, servidor, indice):
    from playwright.sync_api import expect
    from conftest import miles
    za = _za(indice)
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    cifra = page.locator("#tarjeta-superficie #superficie-ampliada")
    expect(cifra).to_be_visible()
    expect(cifra.locator("#za-copa-arb")).to_contain_text(f"bosque con copa: {miles(za['estado']['arb'][-1])} ha")
    expect(cifra.locator("#za-copa-otra")).to_contain_text(OTRA)
    expect(cifra.locator("#za-copa-otra")).to_contain_text(f"{miles(za['estado']['otra'][-1])} ha")
    assert int(cifra.get_attribute("data-ha")) == round(za["estado"]["arb"][-1])
    assert int(cifra.get_attribute("data-otra-ha")) == round(za["estado"]["otra"][-1])
    assert reg.errores == [], reg.errores


def test_c32_evolucion_apilada_con_leyenda_y_tabla(abrir, servidor, indice):
    from playwright.sync_api import expect
    from conftest import pestana
    za = _za(indice)
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    pestana(page, "evolucion")
    ev = page.locator("#evolucion-ampliada")
    expect(ev).to_be_visible()
    arb = ev.locator(".ev-col").evaluate_all("cs => cs.map(c => Number(c.dataset.ha))")
    otra = ev.locator(".ev-col").evaluate_all("cs => cs.map(c => Number(c.dataset.otraHa))")
    assert arb == [round(v) for v in za["estado"]["arb"]] and otra == [round(v) for v in za["estado"]["otra"]]
    assert ev.locator(".ev-barra.ev-otra").count() == len(za["anios"])
    expect(ev.locator("#za-leyenda-otra")).to_contain_text("no son árboles")
    ev.locator("#za-tabla > summary").click()
    expect(ev.locator("#za-tabla th", has_text="Otra vegetación verde")).to_be_visible()
    assert reg.errores == [], reg.errores


def test_c32_balance_con_las_dos_partes(abrir, servidor, indice):
    from playwright.sync_api import expect
    za = _za(indice)
    page, reg = abrir(servidor + "?modo=comparar&desde=2024&hasta=2025")
    par = za["pares"]["2024_2025"]
    b = page.locator("#balance-ampliada")
    expect(b).to_be_visible()
    assert int(b.locator("#balance-za-arb-cifras").get_attribute("data-neto")) == round(par["arb"]["neto"])
    assert int(b.locator("#balance-za-otra-cifras").get_attribute("data-neto")) == round(par["otra"]["neto"])
    assert int(b.locator("#balance-za-cifras").get_attribute("data-neto")) == round(par["neto"])
    expect(b.locator("#balance-za-otra-titulo")).to_contain_text(OTRA)
    # Un municipio: las dos partes salen de zona_ampliada.json
    page.goto(servidor + "?modo=comparar&desde=2024&hasta=2025&mun=Amecameca")
    esperar_lista(page)
    page.wait_for_selector("#balance-za-arb-cifras")
    assert page.locator("#balance-za-otra-cifras").count() == 1
    assert reg.errores == [], reg.errores
