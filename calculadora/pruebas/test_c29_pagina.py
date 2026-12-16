"""C-29: página de la Calculadora reorganizada.

- Pestañas (Resumen, Mapa, Evolución, Municipios, Incendios y uso, Especies, Fuentes y método) bajo una barra
  superior fija; al abrir solo se ve el Resumen; la pestaña va en la URL y se maneja con el teclado.
- Evolución del bosque en barras desde cero, coloreadas por fuente, con la serie oficial aparte y una línea en
  cada cambio de fuente (Estado y municipio).
- Todos los pares del mismo tramo de fuente; los que cruzan un tramo (C-38) se ven con la insignia «Fuentes distintas».
- Balance del periodo por año (pérdida abajo, ganancia arriba) y el grupo «Periodo» con el neto del par.
- Antes y después por capas: bosque del año inicial y, encima, pérdida, ganancia y sin cambio con sus hectáreas,
  información del punto al pasar el cursor y total de la capa al hacer clic.
"""

from __future__ import annotations

import json
import pytest
from playwright.sync_api import expect

from conftest import DATOS, esperar_lista

PESTANAS = ["resumen", "mapa", "evolucion", "municipios", "incendios", "especies", "fuentes"]


def _leer(ruta):
    return json.loads((DATOS / ruta).read_text(encoding="utf-8"))


def _num(txt):
    """«−1,234 ha» -> -1234."""
    t = txt.replace("ha", "").replace(",", "").replace("−", "-").replace("+", "").strip()
    return float(t)


def _par(indice, base, actual):
    return next(c for c in indice["comparaciones"] if c["base"] == base and c["actual"] == actual and not c["preliminar"])


def _elegir_par(page, c):
    page.select_option("#hasta", str(c["actual"]))
    page.select_option("#desde", str(c["base"]))
    page.wait_for_function(
        "e => document.getElementById('balance-titulo')?.textContent.includes(e) && document.getElementById('cargando').hidden",
        arg=c["etiqueta"], timeout=30_000)


def _tot_csv(c):
    """Balance directo del par como lo publica la página (comparaciones/<id>.json, que test_hu_7_2 ya cuadra
    contra los CSV), con los nombres de columna del CSV."""
    tot = _leer(f"comparaciones/{c['id']}.json")["tot"]
    return {"bosque_base_ha": tot["base"], "perdida_incendio_ha": tot.get("inc") or 0.0, "otras_perdidas_ha": tot["otras"],
            "ganancia_ha": tot["gan"], "bosque_actual_ha": tot["actual"]}


# ---------------------------------------------------------------- pestañas y Resumen

def test_c29_pestanas_resumen_al_abrir_url_y_teclado(abrir, servidor, indice):
    page, reg = abrir()
    # Barra superior fija con título, modo, años y municipio
    barra = page.locator("#barra-sup")
    for sel in ("#titulo", "#modos", "#desde", "#hasta", "#buscar", "#pestanas"):
        expect(barra.locator(sel)).to_be_attached()
    assert page.evaluate("getComputedStyle(document.getElementById('barra-sup')).position") == "sticky"
    # Al abrir, solo el Resumen: cifras clave, gráfica del balance del periodo y la tarjeta de superficie
    expect(page.locator("#tab-resumen")).to_have_attribute("aria-selected", "true")
    for n in PESTANAS:
        (expect(page.locator(f"#panel-{n}")).to_be_visible if n == "resumen" else expect(page.locator(f"#panel-{n}")).to_be_hidden)()
    expect(page.locator("#cifras .cifra").first).to_be_visible()
    expect(page.locator("#balance-anual svg")).to_be_visible()
    expect(page.locator("#cascada")).to_be_hidden()          # plegada en «Cascada del balance…»
    sup = page.locator("#tarjeta-superficie")
    expect(sup).to_be_visible()
    expect(sup.locator("#superficie-probosque")).to_contain_text("1,065,367 ha")
    expect(sup.locator("#superficie-contraste")).to_be_attached()   # lugar para el contraste posterior
    # Clic en una pestaña: su panel y la URL
    page.click("#tab-mapa")
    expect(page.locator("#panel-mapa")).to_be_visible()
    expect(page.locator("#panel-resumen")).to_be_hidden()
    page.wait_for_function("() => location.search.includes('pestana=mapa')")
    # Teclado: flechas, Inicio y Fin entre pestañas (con el foco)
    page.focus("#tab-mapa")
    page.keyboard.press("ArrowRight")
    expect(page.locator("#tab-evolucion")).to_be_focused()
    expect(page.locator("#panel-evolucion")).to_be_visible()
    page.keyboard.press("End")
    expect(page.locator("#tab-fuentes")).to_be_focused()
    expect(page.locator("#panel-fuentes")).to_be_visible()
    expect(page.locator("#alcances")).to_be_visible()
    page.keyboard.press("Home")
    expect(page.locator("#panel-resumen")).to_be_visible()
    # Solo la pestaña activa está en el orden de tabulación
    assert page.locator("#pestanas [role=tab][tabindex='0']").count() == 1
    # La URL restaura la pestaña
    page.goto(servidor + "?pestana=especies")
    esperar_lista(page)
    expect(page.locator("#panel-especies")).to_be_visible()
    expect(page.locator("#especies")).to_be_visible()
    assert reg.errores == [], reg.errores


# ---------------------------------------------------------------- evolución en barras

def test_c29_evolucion_en_barras_por_fuente_estado_y_municipio(abrir, servidor, indice):
    page, reg = abrir(servidor + "?pestana=evolucion")
    anios = indice["serie"]["anios"]
    graf = page.locator("#evolucion-barras .evo-graf")
    expect(graf).to_be_visible()
    assert graf.locator(".ev-col").count() == len(anios)
    rapida = {e["anio"]: e["bosque_ha"] for e in indice["evolucion_estatal"]}
    oficial = {e["anio"]: e["bosque_ha"] for e in indice.get("evolucion_oficial") or []}
    barras = graf.locator("rect.ev-barra").evaluate_all(
        "rs => rs.map(r => [Number(r.dataset.anio), r.dataset.serie, Number(r.dataset.ha), r.style.fill, Number(r.getAttribute('height'))])")
    por = {(a, s): (v, fill) for a, s, v, fill, _ in barras}
    for a in anios:
        assert por[(a, "rapida")][0] == round(rapida[a])
    # Serie oficial: otra barra junto a la de su año, con su propio color
    assert {a for a, s, *_ in barras if s == "oficial"} == set(oficial)
    for a, v in oficial.items():
        assert por[(a, "oficial")] == (round(v), "var(--ev-of)")
    # Color por fuente (tramo)
    reinicios = indice["serie"].get("reinicios") or []
    if reinicios == [2013, 2017]:
        assert por[(2010, "rapida")][1] == "var(--ev-l7)"
        assert por[(2014, "rapida")][1] == "var(--ev-l8)"
        assert por[(2020, "rapida")][1] == "var(--ev-s2)"
    # Línea punteada y rótulo en cada cambio de fuente; leyenda propia
    cambios = graf.locator(".cambio-fuente")
    assert cambios.count() == len(reinicios)
    if reinicios:
        expect(cambios.first).to_contain_text("cambio de fuente")
    expect(graf.locator(".leyenda-graf")).to_contain_text("Serie oficial")
    # Eje desde cero: la barra más alta mide lo que su valor en la escala (sin recorte del eje)
    ticks = graf.locator(".rejilla-y text").all_text_contents()
    assert ticks[0] == "0"
    # Tooltip con las hectáreas de cada barra
    a_of = max(oficial) if oficial else anios[-1]
    graf.locator(f".ev-col[data-anio='{a_of}']").hover()
    dato = graf.locator(".dato-graf")
    expect(dato).to_be_visible()
    expect(dato).to_contain_text(f"{round(rapida[a_of]):,} ha")
    if oficial:
        expect(dato).to_contain_text(f"{round(oficial[a_of]):,} ha")
    # Teclado: cada barra recibe el foco y muestra su dato
    graf.locator(f".ev-col[data-anio='{anios[0]}']").focus()
    expect(dato).to_contain_text(str(anios[0]))
    # Municipio: mismas barras en su detalle
    page.fill("#buscar", "Amecameca")
    page.press("#buscar", "Enter")
    page.click("#tab-mapa")
    det = page.locator("#detalle .evo-graf")
    expect(det).to_be_visible(timeout=30_000)
    assert det.locator(".ev-col").count() == len(anios)
    expect(det.locator(".leyenda-graf")).to_be_visible()
    expect(page.locator("#evolucion")).to_be_hidden()   # otra pestaña
    assert reg.errores == [], reg.errores


# ---------------------------------------------------------------- pares y balance por año

def test_c29_todos_los_pares_del_mismo_tramo_y_no_comparables(abrir, indice):
    page, reg = abrir()
    serie = indice["serie"]
    reinicios = serie.get("reinicios") or []
    if reinicios != [2013, 2017]:
        pytest.skip("la serie publicada no es la de 2010-2025 con dos tramos")
    pares = {(c["base"], c["actual"]) for c in indice["comparaciones"] if not c["preliminar"]}
    tramos = [range(2010, 2013), range(2013, 2017), range(2017, 2026)]
    for t in tramos:
        for a in t:
            for b in t:
                if a < b:
                    assert (a, b) in pares, (a, b)
    # Un par nuevo (no consecutivo, no clave) se consulta
    c = _par(indice, 2018, 2023)
    _elegir_par(page, c)
    expect(page.locator("#balance")).to_be_visible()
    page.select_option("#hasta", "2014")
    page.select_option("#desde", "2011")
    if (2011, 2014) in pares:
        # C-38: el par entre tramos tiene su balance (carpeta de pares entre fuentes), con la insignia y el aviso
        expect(page.locator("#cifra-fuentes-distintas")).to_be_visible(timeout=30_000)
        expect(page.locator("#cifras")).to_contain_text("Bosque 2011")
        expect(page.locator("#pista")).to_contain_text("Fuentes distintas")
        expect(page.locator("#balance-fuentes-distintas")).to_be_visible()
        assert reg.errores == [], reg.errores
        return
    # Un par entre tramos sin comparación: «Cambio de fuente: no comparable», con el bosque de cada año
    nc = page.locator("#cifra-no-comparable")
    expect(nc).to_be_visible(timeout=30_000)
    expect(nc).to_contain_text("No comparable")
    expect(page.locator("#cifras")).to_contain_text("Bosque 2011")
    expect(page.locator("#pista")).to_contain_text("Cambio de fuente: no comparable")
    expect(page.locator("#balance")).to_be_hidden()
    assert reg.errores == [], reg.errores


def test_c29_balance_por_anio_cuadra_con_el_balance_directo(abrir, indice):
    page, reg = abrir()
    c = _par(indice, 2017, 2022) if any(x["id"] == "2017_2022" for x in indice["comparaciones"]) else \
        max((x for x in indice["comparaciones"] if not x["preliminar"] and x.get("comparable", True) and x.get("metodo") == "rapida"),
            key=lambda x: x["actual"] - x["base"])
    _elegir_par(page, c)
    ba = page.locator("#balance-anual")
    expect(ba).to_be_visible()
    n = c["actual"] - c["base"]
    assert ba.locator(".ba-col").count() == n + 1          # un grupo por año + «Periodo»
    tot = _tot_csv(c)
    neto_directo = tot["bosque_actual_ha"] - tot["bosque_base_ha"]
    per = ba.locator(".ba-periodo")
    assert int(per.locator("rect[data-serie='neto']").get_attribute("data-ha")) == round(neto_directo)
    assert int(per.locator("rect[data-serie='ganancia']").get_attribute("data-ha")) == round(tot["ganancia_ha"])
    # Los netos de los años suman el neto directo del par (misma serie encadenada)
    filas = ba.locator("#tabla-balance-anual tbody tr").evaluate_all(
        "trs => trs.map(t => [t.dataset.grupo, ...[...t.cells].slice(1).map(c => c.textContent)])")
    anuales = [f for f in filas if f[0] != "periodo"]
    assert len(anuales) == n
    suma = sum(_num(f[-1]) for f in anuales)
    assert abs(suma - neto_directo) <= n, (suma, neto_directo)   # redondeo de cada año a la hectárea
    # Contra la serie: cada año es su cambio desde el anterior (bosque encadenado del Estado)
    bosque = {e["anio"]: e["bosque_ha"] for e in indice["evolucion_estatal"]}
    for f in anuales:
        a = int(f[0])
        assert abs(_num(f[-1]) - (bosque[a] - bosque[a - 1])) <= 1
    # En la serie rápida la pérdida es «otras pérdidas»; el neto es violeta
    expect(ba.locator(".leyenda-graf")).to_contain_text("otras pérdidas")
    assert per.locator("rect[data-serie='neto']").evaluate("r => r.style.fill") == "var(--bp-neto)"
    # Tooltip por año
    ba.locator(f".ba-col[data-grupo='{c['actual']}']").hover()
    expect(ba.locator(".dato-graf")).to_contain_text("Cambio neto")
    # Periodo de un año: solo el grupo «Periodo»
    c1 = _par(indice, c["actual"] - 1, c["actual"])
    _elegir_par(page, c1)
    assert page.locator("#balance-anual .ba-col").count() == 1
    expect(page.locator("#balance-anual-nota")).to_contain_text("solo el grupo «Periodo»")
    assert reg.errores == [], reg.errores


def test_c29_balance_por_anio_oficial_apila_incendio_y_otras(abrir, indice):
    page, reg = abrir()
    of = [c for c in indice["comparaciones"] if c.get("metodo") == "oficial" and c["actual"] - c["base"] >= 2]
    if not of:
        pytest.skip("sin par oficial de dos años o más")
    c = of[0]
    _elegir_par(page, c)
    ba = page.locator("#balance-anual")
    assert ba.locator(".ba-col").count() == c["actual"] - c["base"] + 1
    expect(ba.locator(".leyenda-graf")).to_contain_text("Pérdida por incendio")
    tot = _tot_csv(c)
    per = ba.locator(".ba-periodo")
    assert int(per.locator("rect[data-serie='otras']").get_attribute("data-ha")) == round(tot["otras_perdidas_ha"])
    if round(tot.get("perdida_incendio_ha", 0)):
        assert int(per.locator("rect[data-serie='incendio']").get_attribute("data-ha")) == round(tot["perdida_incendio_ha"])
    assert int(per.locator("rect[data-serie='neto']").get_attribute("data-ha")) == round(tot["bosque_actual_ha"] - tot["bosque_base_ha"])
    assert reg.errores == [], reg.errores


# ---------------------------------------------------------------- antes y después por capas

def test_c29_antes_despues_por_capas(abrir, indice):
    page, reg = abrir()
    c = _par(indice, 2017, 2022) if any(x["id"] == "2017_2022" for x in indice["comparaciones"]) else \
        next(x for x in indice["comparaciones"] if not x["preliminar"] and x.get("metodo") == "rapida")
    _elegir_par(page, c)
    page.click("#tab-mapa")
    page.get_by_role("radio", name="Antes / después", exact=True).click()
    base = f"bosque_{c['base']}.png"
    page.wait_for_function(
        """([b, cam]) => {
            const r1 = document.querySelector("image.raster:not(.raster-despues)"), r2 = document.querySelector("image.raster-despues");
            return document.getElementById("cargando").hidden && r1.getAttribute("data-capa") === b && r2.getAttribute("data-capa") === cam
              && (r2.getAttribute("href") || "").startsWith("data:");
        }""", arg=[base, f"cambio_{c['id']}.png"], timeout=30_000)
    # La base cubre todo el mapa; las capas de cambio, el lado del «después»
    assert page.locator("image.raster:not(.raster-despues)").get_attribute("clip-path") is None
    assert page.locator("image.raster-despues").get_attribute("clip-path") == "url(#clip-despues)"
    expect(page.locator("#comp-etq-antes")).to_contain_text(f"Bosque · {c['base']}")
    # Tres botones con sus hectáreas del Estado, siempre a la vista
    tot = _tot_csv(c)
    esperado = {"perdida": tot["perdida_incendio_ha"] + tot["otras_perdidas_ha"] if "perdida_incendio_ha" in tot else tot["otras_perdidas_ha"],
                "ganancia": tot["ganancia_ha"]}
    esperado["estable"] = tot["bosque_base_ha"] - esperado["perdida"]
    for k, v in esperado.items():
        b = page.locator(f"#capas-comp .capa-btn[data-capa='{k}']")
        expect(b).to_be_visible()
        expect(b).to_have_attribute("aria-pressed", "true")
        assert abs(int(b.locator(".capa-ha").get_attribute("data-ha")) - round(v)) <= 1, (k, v)
    # Apagar una capa: el botón y el ráster lo reflejan; la cantidad sigue a la vista
    page.click("#capas-comp .capa-btn[data-capa='estable']")
    expect(page.locator("#capas-comp .capa-btn[data-capa='estable']")).to_have_attribute("aria-pressed", "false")
    page.wait_for_function("() => document.querySelector('image.raster-despues').getAttribute('data-capas') === 'perdida ganancia'")
    expect(page.locator("#capas-comp .capa-btn[data-capa='estable'] .capa-ha")).to_be_visible()
    page.wait_for_function("() => location.search.includes('sin_capas=estable')")
    page.click("#capas-comp .capa-btn[data-capa='estable']")
    # Hover y clic: se busca un punto de pérdida en la cuadrícula ya leída y se apunta ahí
    punto = page.evaluate(
        """id => new Promise(res => {
            const img = new Image();
            img.onload = () => {
              const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
              const x = c.getContext("2d"); x.drawImage(img, 0, 0);
              const d = x.getImageData(0, 0, img.width, img.height).data;
              const svg = document.getElementById("mapa"), ctm = svg.querySelector("g").getScreenCTM();
              const paso = 50;
              for (let j = 0; j < img.width * img.height; j += 7) {
                const v = Math.round(d[j * 4] / paso), px = j % img.width, py = Math.floor(j / img.width);
                if (v !== 3) continue;
                // El ratón va a píxeles enteros de la pantalla: la celda de ese píxel también debe ser pérdida
                const p0 = new DOMPoint(px + .5, py + .5).matrixTransform(ctm);
                const p = { x: Math.round(p0.x), y: Math.round(p0.y) };
                const q = new DOMPoint(p.x, p.y).matrixTransform(ctm.inverse());
                if (Math.round(d[(Math.floor(q.y) * img.width + Math.floor(q.x)) * 4] / paso) !== 3) continue;
                const r = svg.getBoundingClientRect();
                if (p.x < r.left + r.width * .55 || p.x > r.right - 4 || p.y < r.top + 4 || p.y > r.bottom - 4) continue;
                res({ x: p.x, y: p.y }); return;
              }
              res(null);
            };
            img.src = "datos/cuadriculas/cambio_" + id + ".png";
        })""", c["id"])
    assert punto, "no se halló un punto de pérdida a la derecha del corte"
    page.mouse.move(punto["x"], punto["y"])
    globo = page.locator("#globo")
    expect(globo).to_be_visible()
    expect(globo.locator(".globo-capas")).to_have_attribute("data-clase", "perdida")
    expect(globo).to_contain_text("Pérdida")
    nombre = globo.locator("b").first.text_content()
    page.mouse.click(punto["x"], punto["y"])
    clic = page.locator("#capa-clic")
    expect(clic).to_be_visible()
    expect(clic).to_have_attribute("data-capa", "perdida")
    assert abs(int(clic.locator("dd[data-ambito='estado']").get_attribute("data-ha")) - round(esperado["perdida"])) <= 1
    fila = _leer(f"comparaciones/{c['id']}.json")["filas"][nombre]
    campos = indice["campos"]
    perd_mun = fila[campos.index("inc")] + fila[campos.index("otras")] if "inc" in campos else None
    if perd_mun is not None:
        assert abs(int(clic.locator("dd[data-ambito='municipio']").get_attribute("data-ha")) - round(perd_mun)) <= 1
    # El clic en la capa no cambia el municipio elegido; Escape cierra el cuadro
    expect(page.locator("#capas-quien")).to_contain_text("Estado de México")
    page.keyboard.press("Escape")
    expect(clic).to_be_hidden()
    # Al elegir un municipio, las cantidades son las suyas
    page.fill("#buscar", nombre)
    page.press("#buscar", "Enter")
    expect(page.locator("#capas-quien")).to_contain_text(nombre, timeout=30_000)
    if perd_mun is not None:
        assert abs(int(page.locator("#capas-comp .capa-btn[data-capa='perdida'] .capa-ha").get_attribute("data-ha")) - round(perd_mun)) <= 1
    assert reg.errores == [], reg.errores
