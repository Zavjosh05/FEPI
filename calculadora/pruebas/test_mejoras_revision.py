"""Pruebas de las mejoras de revisión de la Calculadora forestal.

Verifican las mejoras implementadas en `mapa_interactivo.py` y `plantilla_mapa.html`:
  - Modo «Un año» sin métricas ni columnas de cambio o tendencia;
  - Histograma de variación anual dentro de `#evolucion` (`#evolucion-var`);
  - Comparador «Antes / después» con deslizador y recorte sincronizado (`clipPath`);
  - Capa de referencia «Tipo de bosque» (INEGI Serie VII) con carga diferida y filtrado por clase;
  - Capa de referencia «Uso de suelo (Serie VII)» con carga diferida y resumen estatal/municipal;
  - Aislamiento interactivo de pérdida por incendio desde la tarjeta `#cifra-incendio`;
  - Ausencia de desborde horizontal en móvil (375x812) para las vistas nuevas.
"""

from __future__ import annotations

import csv
import json
import re

import pytest
from playwright.sync_api import expect

from conftest import DATOS, Registro, abrir_plegable, bosque_por_anio, capa_bosque, esperar_lista, miles, pestana


def _leer(ruta):
    return json.loads((DATOS / ruta).read_text(encoding="utf-8"))


def _comparacion_inicial(indice):
    """Balance anual más reciente de un año (mismo criterio que plantilla_mapa.html)."""
    anuales = [c for c in indice["comparaciones"] if not c["preliminar"]]
    return sorted(anuales, key=lambda c: (-c["actual"], c["actual"] - c["base"]))[0]


def _elegir_par(page, c):
    page.select_option("#hasta", str(c["actual"]))
    page.select_option("#desde", str(c["base"]))
    etiqueta = c["etiqueta"] + (" (preliminar)" if c["preliminar"] else "")
    page.wait_for_function(
        "e => document.getElementById('balance-titulo')?.textContent.includes(e) && document.getElementById('cargando').hidden",
        arg=etiqueta,
        timeout=30_000,
    )
    esperar_lista(page, f"cambio_{c['id']}.png")


def _ir_a_un_anio(page, indice):
    btn = page.get_by_role("radio", name="Un año", exact=True)
    btn.click()
    expect(btn).to_be_checked(timeout=30_000)
    anio = indice["anios"][-1]
    esperar_lista(page, capa_bosque(indice, anio))
    return anio


def _esperar_comparador(page, capa_antes, capa_despues):
    page.wait_for_function(
        """([antes, despues]) => {
            const c = document.getElementById("cargando");
            const r1 = document.querySelector("image.raster:not(.raster-despues)");
            const r2 = document.querySelector("image.raster-despues");
            return c && c.hidden
                && r1 && (r1.getAttribute("href") || "").startsWith("data:") && r1.getAttribute("data-capa") === antes
                && r2 && (r2.getAttribute("href") || "").startsWith("data:") && r2.getAttribute("data-capa") === despues;
        }""",
        arg=[capa_antes, capa_despues],
        timeout=30_000,
    )


def _esperar_cambio_raster(page, href_previo):
    page.wait_for_function(
        """prev => {
            const r = document.querySelector("image.raster:not(.raster-despues)");
            const c = document.getElementById("cargando");
            const h = r && r.getAttribute("href");
            return c && c.hidden && h && h.startsWith("data:") && h !== prev;
        }""",
        arg=href_previo,
        timeout=20_000,
    )


def _esperar_raster_exacto(page, href_esperado):
    page.wait_for_function(
        """esperado => {
            const r = document.querySelector("image.raster:not(.raster-despues)");
            const c = document.getElementById("cargando");
            return c && c.hidden && r && r.getAttribute("href") === esperado;
        }""",
        arg=href_esperado,
        timeout=20_000,
    )


def test_modo_un_anio_sin_metricas_de_cambio(abrir, indice):
    page, reg = abrir()
    anio = _ir_a_un_anio(page, indice)

    etiquetas = [t.strip() for t in page.locator("#cifras .cifra .etiqueta").all_text_contents()]
    assert f"Bosque {anio}" in etiquetas, etiquetas
    assert "Zona forestal" in etiquetas, etiquetas
    assert "% de la zona forestal" in etiquetas, etiquetas

    texto_cifras = page.locator("#cifras").inner_text()
    for prohibida in ("Cambio", "Tendencia", "Pérdida por incendio", "Ganancia"):
        assert prohibida.lower() not in texto_cifras.lower(), (prohibida, texto_cifras)

    encabezados = [t.strip() for t in page.locator("table.municipios thead th").all_text_contents()]
    claves_col = page.eval_on_selector_all("table.municipios thead th", "ths => ths.map(th => th.dataset.c)")
    assert encabezados == ["Municipio", f"Bosque {anio} (ha)", "Zona forestal (ha)", "% bosque"], encabezados
    assert claves_col == ["nombre", "bosque", "zona", "pzona"], claves_col
    for col in encabezados:
        for prohibida in ("cambio", "tendencia", "neto", "incendio", "ganancia", "pérdida"):
            assert prohibida not in col.lower(), (col, prohibida)

    for seccion in ("#balance", "#destino", "#incendios"):
        el = page.locator(seccion)
        expect(el).to_have_js_property("hidden", True)
        expect(el).to_be_hidden()

    assert reg.errores == [], reg.errores


def test_histograma_variacion_anual(abrir, indice):
    page, reg = abrir()
    anios = indice["anios"]
    transiciones = [f"{a}→{b}" for a, b in zip(anios, anios[1:])]

    var = page.locator("#evolucion-var")
    pestana(page, "evolucion")  # C-29
    expect(var).to_be_visible()

    grupos = var.locator("svg g[data-trans]")
    assert grupos.count() == len(anios) - 1
    assert grupos.evaluate_all("gs => gs.map(g => g.dataset.trans)") == transiciones
    assert var.locator("line.var-cero").count() == 1
    # C-26: la transición que cruza un cambio de fuente no tiene barra, dice «n/c»
    reinicios = set(indice["serie"].get("reinicios") or [])
    nc = [f"{a}→{b}" for a, b in zip(anios, anios[1:]) if b in reinicios]
    assert var.locator("g.barra-nc").evaluate_all("gs => gs.map(g => g.dataset.trans)") == nc
    assert var.locator("text.var-etiqueta").count() == len(anios) - 1 - len(nc)
    for i in range(len(transiciones)):
        if transiciones[i] in nc:
            assert grupos.nth(i).locator("rect.var-barra").count() == 0, transiciones[i]
            assert "n/c" in (grupos.nth(i).text_content() or ""), transiciones[i]
        else:
            assert grupos.nth(i).locator("rect.var-barra").count() >= 1, transiciones[i]

    # No altera los conteos propios de la evolución estatal
    assert page.locator("#evolucion rect.ev-barra[data-serie='rapida']").count() == len(anios)
    assert page.locator("#evolucion tbody tr").count() == len(anios)
    assert reg.errores == [], reg.errores


def test_comparador_antes_despues(abrir, indice, servidor):
    page, reg = abrir()
    c0 = _comparacion_inicial(indice)
    # Los dos años de la oficial usan sus cuadrículas (C-26); nunca se mezcla una oficial con una rápida
    oficial = c0.get("metodo") == "oficial"
    capa_antes = f"bosque_{'oficial_' if oficial else ''}{c0['base']}.png"
    # C-29: con balance del par, encima del bosque del año inicial van las capas de cambio del par
    capa_despues = f"cambio_{c0['id']}.png"

    # Carga diferida: todavía no se han pedido los rásters anuales ni se ve el control
    assert f"cuadriculas/{capa_antes}" not in reg.datos(servidor)
    # (la cuadrícula de cambio del par ya llegó: es la de la vista inicial «Cambio de cobertura»)
    expect(page.locator("#comparador-ctrl")).to_be_hidden()

    pestana(page, "mapa")  # C-29
    page.get_by_role("radio", name="Antes / después", exact=True).click()
    _esperar_comparador(page, capa_antes, capa_despues)

    pedidos = reg.datos(servidor)
    assert f"cuadriculas/{capa_antes}" in pedidos
    assert pedidos.count(f"cuadriculas/{capa_despues}") == 1   # se reusa, no se vuelve a pedir

    expect(page.locator("#comparador-ctrl")).to_be_visible()
    expect(page.locator("#deslizador-comp")).to_be_visible()
    expect(page.locator("#comp-etq-antes")).to_contain_text(str(c0["base"]))
    expect(page.locator("#comp-etq-despues")).to_contain_text(str(c0["actual"]))

    raster_antes = page.locator("image.raster:not(.raster-despues)")
    raster_despues = page.locator("image.raster-despues")
    assert raster_antes.count() == 1
    assert raster_despues.count() == 1
    expect(raster_despues).to_be_visible()

    def _clip():
        return page.evaluate(
            """() => {
                const r = document.getElementById("clip-despues-rect");
                return { x: Number(r.getAttribute("x")), width: Number(r.getAttribute("width")) };
            }"""
        )

    w = float(indice["ancho"])
    c50 = _clip()
    assert c50["x"] == pytest.approx(w * 0.50, abs=1.0)
    assert c50["width"] == pytest.approx(w * 0.50, abs=1.0)

    slider = page.locator("#deslizador-comp")
    slider.evaluate("el => { el.value = '25'; el.dispatchEvent(new Event('input', { bubbles: true })); }")
    c25 = _clip()
    assert c25["x"] == pytest.approx(w * 0.25, abs=1.0)
    assert c25["width"] == pytest.approx(w * 0.75, abs=1.0)

    slider.evaluate("el => { el.value = '80'; el.dispatchEvent(new Event('input', { bubbles: true })); }")
    c80 = _clip()
    assert c80["x"] == pytest.approx(w * 0.80, abs=1.0)
    assert c80["width"] == pytest.approx(w * 0.20, abs=1.0)
    assert c25["width"] > c50["width"] > c80["width"]

    assert reg.errores == [], reg.errores


def test_capa_tipo_bosque(abrir, indice, servidor):
    assert "capas_usv" in indice and "tipo_bosque" in indice["capas_usv"]
    clases = indice["capas_usv"]["tipo_bosque"]["clases"]
    assert len(clases) == 6

    page, reg = abrir()
    assert "cuadriculas/tipo_bosque.png" not in reg.datos(servidor)

    _ir_a_un_anio(page, indice)
    assert "cuadriculas/tipo_bosque.png" not in reg.datos(servidor)

    pestana(page, "mapa")
    page.get_by_role("radio", name="Tipo de bosque", exact=True).click()
    esperar_lista(page, "tipo_bosque.png")

    assert "cuadriculas/tipo_bosque.png" in reg.datos(servidor)
    assert "Tipo de bosque" in page.locator("#leyenda-titulo").inner_text()

    casillas = page.locator("#leyenda input[type=checkbox]")
    assert casillas.count() == 6
    texto_leyenda = page.locator("#leyenda").inner_text()
    for cl in clases:
        assert cl["nombre"] in texto_leyenda, cl["nombre"]
    assert all(casillas.nth(i).is_checked() for i in range(6))

    href_inicial = page.locator("image.raster:not(.raster-despues)").get_attribute("href")
    assert href_inicial and href_inicial.startswith("data:")

    # Desmarcar Coníferas (id=1) actualiza el ráster y marca la etiqueta como apagada
    page.locator("#leyenda input[data-id='1']").uncheck()
    _esperar_cambio_raster(page, href_inicial)
    assert not page.locator("#leyenda input[data-id='1']").is_checked()
    assert "apagada" in (page.locator("#leyenda input[data-id='1']").locator("xpath=..").get_attribute("class") or "")

    # Volver a marcar restaura el ráster original
    page.locator("#leyenda input[data-id='1']").check()
    _esperar_raster_exacto(page, href_inicial)
    assert page.locator("#leyenda input[data-id='1']").is_checked()
    assert reg.errores == [], reg.errores


def test_capa_uso_suelo_serie_vii(abrir, indice, servidor):
    assert "capas_usv" in indice and "uso_suelo" in indice["capas_usv"]
    clases = indice["capas_usv"]["uso_suelo"]["clases"]
    # Desde la revisión del 14-dic-2026 «Otro uso» se separa en cuatro clases (8 en el mapa)
    assert [c["nombre"] for c in clases] == ["Zona forestal", "Agrícola", "Pecuario", "Urbano", "Vegetación secundaria",
                                             "Cuerpos de agua", "Otra vegetación no forestal", "Sin vegetación aparente"]

    usv = _leer("uso_suelo_serie_vii.json")
    page, reg = abrir()
    assert "cuadriculas/uso_suelo_serie_vii.png" not in reg.datos(servidor)
    assert "uso_suelo_serie_vii.json" not in reg.datos(servidor)

    _ir_a_un_anio(page, indice)
    assert "cuadriculas/uso_suelo_serie_vii.png" not in reg.datos(servidor)
    assert "uso_suelo_serie_vii.json" not in reg.datos(servidor)

    pestana(page, "mapa")
    page.get_by_role("radio", name="Uso de suelo (Serie VII)", exact=True).click()
    esperar_lista(page, "uso_suelo_serie_vii.png")

    pedidos = reg.datos(servidor)
    assert "cuadriculas/uso_suelo_serie_vii.png" in pedidos
    assert "uso_suelo_serie_vii.json" in pedidos

    assert "Uso de suelo (Serie VII)" in page.locator("#leyenda-titulo").inner_text()
    casillas = page.locator("#leyenda input[type=checkbox]")
    assert casillas.count() == len(clases)
    texto_leyenda = page.locator("#leyenda").inner_text()
    for cl in clases:
        assert cl["nombre"] in texto_leyenda, cl["nombre"]

    # El resumen sigue el año elegido (el último de la serie al entrar a «Un año»)
    t = usv["anios"].index(indice["anios"][-1])
    visibles = lambda fila: [v for v, capa in zip(fila, usv["capa"]) if capa > 0 or v > 0]
    oficiales = (indice["serie"].get("oficial") or {}).get("anios") or []
    if indice["anios"][-1] in oficiales:  # C-26: en un año de la serie oficial la copa es su bosque
        k = usv["claves"]
        fila = list(usv["totales"][t])
        zona = fila[k.index("zona_con_copa")] + fila[k.index("zona_sin_copa")]
        fila[k.index("zona_con_copa")] = min(bosque_por_anio(indice)[indice["anios"][-1]], zona)
        fila[k.index("zona_sin_copa")] = zona - fila[k.index("zona_con_copa")]
        usv["totales"][t] = fila
    resumen = page.locator("#usv-resumen")
    expect(resumen).to_be_visible()
    assert indice["titulo"] in resumen.locator("h4").inner_text()
    assert resumen.locator(".usv-barras li").count() == len(visibles(usv["totales"][t]))
    texto_estatal = resumen.inner_text()
    # Una sola referencia estatal: la superficie oficial (límite de INEGI = 22,351.8 km² publicados)
    assert "Superficie oficial del estado: " + miles(indice["superficie"]["oficial_ha"]) + " ha" in texto_estatal
    expect(resumen.locator("[data-referencia-inegi] a")).to_have_attribute("href", re.compile(r"inegi\.org\.mx"))
    expect(page.locator("#aviso")).to_contain_text("fuera de la cobertura arbórea estimada")
    for val in visibles(usv["totales"][t]):
        assert miles(val) + " ha" in texto_estatal, (val, texto_estatal)
    # C-26: junto a la superficie oficial, las dos cifras de superficie forestal (PROBOSQUE y la de la calculadora)
    if indice.get("superficie_forestal"):
        expect(resumen.locator("#usv-superficie-forestal")).to_contain_text("según PROBOSQUE: 1,065,367 ha")

    # Elegir un municipio actualiza #usv-resumen con las cifras municipales
    muni = "Toluca" if "Toluca" in usv["por_mun"] else next(m for m, vs in usv["por_mun"].items() if vs[t][0] > 0)
    page.fill("#buscar", muni)
    page.dispatch_event("#buscar", "change")
    page.wait_for_function(
        "n => document.querySelector('#usv-resumen h4')?.textContent.includes(n) && document.getElementById('cargando').hidden",
        arg=muni,
        timeout=20_000,
    )
    texto_muni = resumen.inner_text()
    assert "Superficie oficial del estado" not in texto_muni
    if indice["anios"][-1] in oficiales:  # la copa del municipio es la de la serie oficial (C-26)
        a = _leer(f"anios/{indice['anios'][-1]}.json")
        ib = indice["serie"]["campos"].index("bosque")
        fila = list(usv["por_mun"][muni][t])
        zona = fila[k.index("zona_con_copa")] + fila[k.index("zona_sin_copa")]
        fila[k.index("zona_con_copa")] = min(a["oficial"]["filas"][muni]["Todos"][ib], zona)
        fila[k.index("zona_sin_copa")] = zona - fila[k.index("zona_con_copa")]
        usv["por_mun"][muni][t] = fila
    assert muni in resumen.locator("h4").inner_text()
    for val in visibles(usv["por_mun"][muni][t]):
        assert miles(val) + " ha" in texto_muni, (muni, val, texto_muni)
    assert texto_muni != texto_estatal
    assert reg.errores == [], reg.errores


def test_clic_perdida_incendio_aisla_en_mapa(abrir, indice):
    # Comparación principal de la serie (lapso completo cerrado) con pérdida por incendio > 0
    c = next(
        (
            x
            for x in indice["comparaciones"]
            if not x["preliminar"]
            and x["incendios_estado"] != "sin_datos"
            and _leer(f"comparaciones/{x['id']}.json")["tot"]["inc"] > 0
        ),
        None,
    )
    if c is None:
        pytest.skip("La serie publicada no tiene pérdida por incendio dNBR para aislar")

    page, reg = abrir()
    _elegir_par(page, c)

    tarjeta = page.locator("#cifra-incendio")
    expect(tarjeta).to_be_visible()
    assert tarjeta.get_attribute("role") == "button"
    assert tarjeta.get_attribute("aria-pressed") == "false"
    assert "pérdida por incendio" in tarjeta.inner_text().lower()

    def _estado_casillas():
        raw = page.eval_on_selector_all(
            "#leyenda input[type=checkbox]",
            "els => Object.fromEntries(els.map(e => [Number(e.dataset.k), e.checked]))",
        )
        return {int(k): v for k, v in raw.items()}

    assert _estado_casillas() == {1: True, 2: True, 3: True, 4: True}
    href_todas = page.locator("image.raster:not(.raster-despues)").get_attribute("href")
    assert href_todas and href_todas.startswith("data:")

    # Primer clic: aísla solo pérdida por incendio (clase 2)
    tarjeta.click()
    _esperar_cambio_raster(page, href_todas)
    assert tarjeta.get_attribute("aria-pressed") == "true"
    assert "activa" in (tarjeta.get_attribute("class") or "")
    assert _estado_casillas() == {1: False, 2: True, 3: False, 4: False}
    assert "solo pérdida por incendio" in page.locator("#nota-mapa").inner_text().lower()

    # Segundo clic: restaura todas las clases
    tarjeta.click()
    _esperar_raster_exacto(page, href_todas)
    assert tarjeta.get_attribute("aria-pressed") == "false"
    assert "activa" not in (tarjeta.get_attribute("class") or "")
    assert _estado_casillas() == {1: True, 2: True, 3: True, 4: True}
    assert reg.errores == [], reg.errores


def test_movil_nuevas_vistas_sin_desborde(browser, servidor, indice):
    ctx = browser.new_context(
        viewport={"width": 375, "height": 812},
        locale="es-MX",
        is_mobile=True,
        device_scale_factor=2,
    )
    page = ctx.new_page()
    reg = Registro(page)
    try:
        page.goto(servidor)
        esperar_lista(page)
        c0 = _comparacion_inicial(indice)

        # Modo «Comparar años», vista «Antes / después» (comparador)
        pestana(page, "mapa")
        page.get_by_role("radio", name="Antes / después", exact=True).click()
        _esperar_comparador(page, capa_bosque(indice, c0['base']) if c0.get('metodo') == 'oficial' else f"bosque_{c0['base']}.png",
                            f"cambio_{c0['id']}.png")
        expect(page.locator("#capas-comp .capa-btn")).to_have_count(3)
        expect(page.locator("#comparador-ctrl")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), (
            "scroll horizontal en móvil (comparador)"
        )

        # Modo «Un año», vista «Tipo de bosque»
        _ir_a_un_anio(page, indice)
        page.get_by_role("radio", name="Tipo de bosque", exact=True).click()
        esperar_lista(page, "tipo_bosque.png")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), (
            "scroll horizontal en móvil (tipo_bosque)"
        )

        # Modo «Un año», vista «Uso de suelo (Serie VII)»
        page.get_by_role("radio", name="Uso de suelo (Serie VII)", exact=True).click()
        esperar_lista(page, "uso_suelo_serie_vii.png")
        expect(page.locator("#usv-resumen")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), (
            "scroll horizontal en móvil (uso_suelo)"
        )

        assert reg.errores == [], reg.errores
    finally:
        ctx.close()


# ---------------------------------------------------------------- Bloques A, B y C (mejoras de interfaz)

def test_bloque_a_multisensor_divisor_badges_y_aviso_cruce_eras(abrir, indice):
    anios = indice["anios"]
    cruza_eras = any(a <= 2016 for a in anios) and any(a >= 2017 for a in anios)
    page, reg = abrir()

    expect(page.locator("#estado-barra .badge-sensor").first).to_be_visible()
    if cruza_eras:
        # Un divisor por cada cambio de fuente (C-26: reinicios de la cadena) o, sin ellos, Landsat / Sentinel-2
        reinicios = (indice.get("serie") or {}).get("reinicios") or []
        divisores = len(reinicios) or 1
        # C-29: en las barras de la evolución, una línea «cambio de fuente» por divisor y la fuente en la leyenda
        assert page.locator("#evolucion .evo-graf .cambio-fuente").count() == divisores
        assert page.locator("#evolucion-var .era-div").count() == divisores
        etq_eras = " ".join(page.locator("#evolucion .evo-graf .leyenda-graf li").all_text_contents())
        assert "Landsat" in etq_eras and "Sentinel-2" in etq_eras

        # La serie completa cruza los cambios de fuente: dos badges y el aviso correspondiente
        if reinicios:
            # No hay atajo para una comparación no comparable; se elige con los selectores
            expect(page.locator("#atajos-periodo button", has_text="Serie completa")).to_have_count(0)
            page.select_option("#hasta", str(anios[-1]))
            page.select_option("#desde", str(anios[0]))
        else:
            btn_completa = page.locator("#atajos-periodo button", has_text="Serie completa")
            expect(btn_completa).to_be_visible()
            btn_completa.click()
        page.wait_for_function(
            "([a, b]) => document.getElementById('desde').value === String(a) && document.getElementById('hasta').value === String(b) && document.getElementById('cargando').hidden",
            arg=[anios[0], anios[-1]],
            timeout=30_000,
        )
        assert page.locator("#estado-barra .badge-sensor").count() == 2
        assert page.locator("#estado-barra .badge-sensor-landsat").count() == 1
        assert page.locator("#estado-barra .badge-sensor-sentinel2").count() == 1
        if reinicios:
            # C-38: el par entre fuentes muestra sus cifras con la insignia «Fuentes distintas» y el aviso
            expect(page.locator("#aviso")).to_contain_text("tómalo como referencia")
            expect(page.locator("#cifra-fuentes-distintas")).to_contain_text("Fuentes distintas")
        else:
            expect(page.locator("#aviso")).to_contain_text("Cambio de sensor entre eras")

        # En «Un año», 2012 lleva el distintivo de baja calidad (Landsat 7 SLC-off)
        if 2012 in anios:
            _ir_a_un_anio(page, indice)
            page.select_option("#anio", "2012")
            esperar_lista(page, "bosque_2012.png")
            expect(page.locator("#estado-barra .badge-sensor-baja")).to_be_visible()
            expect(page.locator("#aviso")).to_contain_text("Calidad reducida en 2012")

    assert reg.errores == [], reg.errores


def test_bloque_b_conmutador_nucleo_forestal(abrir):
    page, reg = abrir()
    pestana(page, "evolucion")  # C-29
    filtro = page.locator("#filtro-nucleo")
    expect(filtro).to_be_visible()
    btn_todos = filtro.get_by_role("radio", name="Todos los tipos", exact=True)
    btn_nucleo = filtro.get_by_role("radio", name="Núcleo forestal", exact=True)
    expect(btn_todos).to_have_attribute("aria-checked", "true")
    expect(btn_nucleo).to_have_attribute("aria-checked", "false")

    cab_todos = page.locator("#evolucion > header p").inner_text()
    celda_todos = page.locator("#evolucion tbody tr").first.locator("td").nth(1).inner_text()

    btn_nucleo.click()
    expect(btn_nucleo).to_have_attribute("aria-checked", "true")
    cab_nucleo = page.locator("#evolucion > header p").inner_text()
    celda_nucleo = page.locator("#evolucion tbody tr").first.locator("td").nth(1).inner_text()
    assert "Núcleo forestal: incluye" in cab_nucleo
    assert cab_nucleo != cab_todos
    assert int(celda_nucleo.replace(",", "")) < int(celda_todos.replace(",", ""))

    btn_todos.click()
    expect(btn_todos).to_have_attribute("aria-checked", "true")
    assert page.locator("#evolucion tbody tr").first.locator("td").nth(1).inner_text() == celda_todos
    assert reg.errores == [], reg.errores


def test_bloque_b_atajos_periodo_y_leyenda_agrupada_perdida(abrir, indice):
    page, reg = abrir()
    atajos = page.locator("#atajos-periodo button")
    assert atajos.count() >= 2
    segundo_atajo = atajos.nth(1)
    d_esp = segundo_atajo.get_attribute("data-desde")
    h_esp = segundo_atajo.get_attribute("data-hasta")
    segundo_atajo.click()
    page.wait_for_function(
        "([d, h]) => document.getElementById('desde').value === d && document.getElementById('hasta').value === h && document.getElementById('cargando').hidden",
        arg=[d_esp, h_esp],
        timeout=30_000,
    )
    expect(page.locator(f"#atajos-periodo button[data-desde='{d_esp}'][data-hasta='{h_esp}']")).to_have_attribute(
        "aria-pressed", "true"
    )

    # Leyenda agrupada de «Año de pérdida» cuando la serie supera 6 transiciones
    pestana(page, "mapa")
    page.get_by_role("radio", name="Año de pérdida", exact=True).click()
    esperar_lista(page, "anio_perdida.png")
    if len(indice["anios"]) - 1 > 6:
        filtros = page.locator("#perd-filtros")
        expect(filtros).to_be_visible()
        expect(filtros.locator("button[data-filtro='todos']")).to_be_visible()
        expect(page.locator("details.perd-anios-ind")).to_be_visible()
        btn_s2 = filtros.locator("button[data-filtro='sentinel2']")
        if btn_s2.count() > 0:
            href_prev = page.locator("image.raster:not(.raster-despues)").get_attribute("href")
            btn_s2.click()
            expect(page.locator("#perd-filtros button[data-filtro='sentinel2']")).to_have_attribute(
                "aria-pressed", "true"
            )
            _esperar_cambio_raster(page, href_prev)

    assert reg.errores == [], reg.errores


def test_bloque_c_tema_oscuro_csv_y_busqueda_sin_acentos(abrir):
    page, reg = abrir()

    # Conmutador de tema claro / oscuro con persistencia en localStorage
    btn_tema = page.locator("#btn-tema")
    expect(btn_tema).to_be_visible()
    antes_oscuro = btn_tema.get_attribute("aria-pressed") == "true"
    btn_tema.click()
    esperado = "light" if antes_oscuro else "dark"
    assert page.evaluate("() => document.documentElement.dataset.theme") == esperado
    assert page.evaluate("() => localStorage.getItem('probosque_calc_tema')") == esperado
    expect(btn_tema).to_have_attribute("aria-pressed", "false" if antes_oscuro else "true")
    btn_tema.click()
    assert page.evaluate("() => document.documentElement.dataset.theme") == ("dark" if antes_oscuro else "light")

    # Descarga CSV de municipios y de evolución
    pestana(page, "municipios")  # C-29
    with page.expect_download() as desc_mun:
        page.click("#csv-municipios")
    with desc_mun.value.path().open(encoding="utf-8-sig", newline="") as f:
        filas_mun = list(csv.DictReader(f))
    assert len(filas_mun) > 50 and "Municipio" in filas_mun[0]

    pestana(page, "evolucion")
    with page.expect_download() as desc_evol:
        page.click("#csv-evolucion")
    with desc_evol.value.path().open(encoding="utf-8-sig", newline="") as f:
        filas_evol = list(csv.DictReader(f))
    assert len(filas_evol) >= 3 and {"Año", "Sensor", "Bosque (ha)"} <= set(filas_evol[0])

    # Búsqueda tolerante a acentos y botón limpiar (#buscar-limpiar)
    expect(page.locator("#buscar-limpiar")).to_be_hidden()
    page.fill("#buscar", "san jose del rincon")
    page.dispatch_event("#buscar", "change")
    page.wait_for_function(
        "() => document.querySelector('#detalle h3')?.textContent === 'San José del Rincón' && document.getElementById('cargando').hidden",
        timeout=20_000,
    )
    expect(page.locator("#buscar")).to_have_value("San José del Rincón")
    expect(page.locator("#buscar-limpiar")).to_be_visible()
    page.click("#buscar-limpiar")
    expect(page.locator("#buscar")).to_have_value("")
    expect(page.locator("#buscar-limpiar")).to_be_hidden()
    page.wait_for_function(
        "() => document.querySelector('#detalle h3')?.textContent === 'Detalle'",
        timeout=20_000,
    )
    assert reg.errores == [], reg.errores


def test_bloque_c_graficas_historico_y_matriz_cobertura(abrir):
    page, reg = abrir()

    # Gráficas del panel histórico (#hist-grafica-anual y #hist-grafica-fuegos con #fuego-rango)
    pestana(page, "incendios")  # C-29
    page.locator("#historico summary").click()
    page.select_option("#hist-serie", "anual")
    page.select_option("#desde", "2017")
    page.select_option("#hasta", "2024")
    graf_anual = page.locator("#hist-grafica-anual")
    expect(graf_anual).to_be_visible()
    assert graf_anual.locator("path").count() >= 2
    assert graf_anual.locator("circle").count() >= 10

    page.select_option("#hist-serie", "fuego")
    expect(page.locator("#hist-grafica-fuegos")).to_be_visible()
    rango = page.locator("#fuego-rango")
    expect(rango).to_be_visible()
    expect(rango.locator("button[data-rango='15']")).to_have_attribute("aria-checked", "true")
    barras_15 = page.locator("#hist-grafica-fuegos g[data-clave]").count()
    assert barras_15 <= 15

    rango.locator("button[data-rango='decada']").click()
    expect(page.locator("#fuego-rango button[data-rango='decada']")).to_have_attribute("aria-checked", "true")
    barras_dec = page.locator("#hist-grafica-fuegos g[data-clave]").count()
    assert 3 <= barras_dec <= 10

    page.locator("#fuego-rango button[data-rango='todo']").click()
    expect(page.locator("#fuego-rango button[data-rango='todo']")).to_have_attribute("aria-checked", "true")
    assert page.locator("#hist-grafica-fuegos g[data-clave]").count() > barras_15

    # Matriz de cobertura temporal en Alcances (C-29: pestaña «Fuentes y método», plegable)
    pestana(page, "fuentes")
    abrir_plegable(page, "#matriz-plegable")
    matriz = page.locator("#matriz-cobertura")
    expect(matriz).to_be_visible()
    expect(matriz).to_contain_text("Cobertura temporal de fuentes")
    assert matriz.locator(".mc-fila").count() >= 5
    assert matriz.locator(".mc-barra").count() >= 6
    assert reg.errores == [], reg.errores
