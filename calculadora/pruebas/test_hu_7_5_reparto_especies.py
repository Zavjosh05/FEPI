"""HU-7.5 reparto de la pérdida/ganancia por tipo de bosque entre especies (estimación, sin red).

Con un INFyS sintético en una carpeta temporal: asignación por género, proporciones que suman 1,
respaldo estatal marcado y ningún dato por árbol en la salida.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import especies_infys as ei  # noqa: E402

COLS = ["cve_mun_inegi", "municipio", "id_conglomerado", "anio", "lon", "lat", "especie", "nivel", "genero",
        "familia", "nombre_comun", "condicion"]


def _fila(mun, cgl, esp, cond="Arbol vivo", nivel="especie"):
    return [15001, mun, cgl, 2015, -99.5, 19.1, esp, nivel, esp.split()[0], "F", "x", cond]


@pytest.fixture()
def carpeta(tmp_path):
    filas = ([_fila("A", 111, "Pinus montezumae")] * 3 + [_fila("A", 111, "Abies religiosa")]
             + [_fila("A", 111, "Quercus rugosa")] * 2 + [_fila("A", 111, "Arbutus xalapensis")]
             + [_fila("A", 111, "Quercus laurina", cond="Tocon sin marca")]
             + [_fila("B", 222, "Lysiloma microphylla")] * 2
             + [_fila("B", 222, "Quercus", nivel="genero")]
             + [_fila("B", 222, "ZZ Genero Desconocido", nivel="desconocido")])
    pd.DataFrame(filas, columns=COLS).to_csv(tmp_path / ei.ARBOLADO, index=False)
    return tmp_path


def test_asignacion_por_genero():
    assert ei.tipo_de_genero("Pinus") == "Coníferas"
    assert ei.tipo_de_genero("Quercus") == "Encino"
    assert ei.tipo_de_genero("Lysiloma") == "Selva baja caducifolia"
    assert ei.tipo_de_genero("Arbutus") == "Otro"
    assert ei.tipo_de_genero("Genero inventado") == "Otro"


def test_proporciones_suman_uno_y_cuentan_solo_vivos(carpeta):
    r = ei.reparto_por_tipo(carpeta)
    for reparto in [r["estado"], *r["municipios"].values()]:
        for tipo, filas in reparto.items():
            assert tipo in r["tipos"]
            assert sum(f[2] for f in filas) == pytest.approx(1, abs=1e-3)
            assert sum(f[1] for f in filas) > 0
    a = dict((f[0], f[1:]) for f in r["municipios"]["A"]["Coníferas"])
    assert a["Pinus montezumae"] == [3, 0.75] and a["Abies religiosa"] == [1, 0.25]
    assert [f[0] for f in r["municipios"]["A"]["Encino"]] == ["Quercus rugosa"]  # el tocón no cuenta
    assert r["cobertura"]["sin_tipo"] == 1 and r["cobertura"]["por_tipo"]["Otro"] == 1


def test_respaldo_estatal_marcado(carpeta):
    r = ei.reparto_por_tipo(carpeta)
    propio, resp = ei.especies_del_tipo(r, "A", "Coníferas")
    assert not resp and propio == r["municipios"]["A"]["Coníferas"]
    lista, resp = ei.especies_del_tipo(r, "B", "Coníferas")  # B no tiene coníferas
    assert resp and lista == r["estado"]["Coníferas"]
    lista, resp = ei.especies_del_tipo(r, "Municipio inexistente", "Encino")
    assert resp and lista == r["estado"]["Encino"]
    assert ei.especies_del_tipo(r, "A", "Mesófilo de montaña") == ([], True)


def test_sin_datos_por_arbol(carpeta):
    r = ei.reparto_por_tipo(carpeta)
    txt = json.dumps(r, ensure_ascii=False)
    for prohibido in ("111", "222", "-99.5", "19.1", "id_conglomerado", "lon", "lat"):
        assert prohibido not in txt
    for reparto in [r["estado"], *r["municipios"].values()]:
        for filas in reparto.values():
            assert all(len(f) == 3 and isinstance(f[0], str) for f in filas)


@pytest.mark.skipif(not (ei.CARPETA / ei.ARBOLADO).exists(), reason="sin los CSV del INFyS")
def test_datos_reales_compactos_y_consistentes():
    r = ei.reparto_por_tipo()
    assert len(json.dumps(r, ensure_ascii=False, separators=(",", ":"))) < 100_000
    for reparto in [r["estado"], *r["municipios"].values()]:
        for filas in reparto.values():
            assert sum(f[2] for f in filas) == pytest.approx(1, abs=1e-2)


# --------------------------------------------------------------------------
# C-27: la página muestra la estimación por especie debajo del balance por tipo de bosque
# --------------------------------------------------------------------------
from conftest import DATOS, Registro, esperar_lista  # noqa: E402


def _datos(nombre):
    return json.loads((DATOS / nombre).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def sitio():
    if not (DATOS / "especies.json").exists() or "reparto" not in _datos("especies.json"):
        pytest.skip("el sitio publicado no trae el reparto del inventario")
    ind = _datos("indice.json")
    par = next(c for c in ind["comparaciones"] if (c["base"], c["actual"]) == (2023, 2024) and not c["preliminar"])
    return {"indice": ind, "par": par, "comp": _datos(f"comparaciones/{par['id']}.json"),
            "reparto": _datos("especies.json")["reparto"]}


def _abrir_reparto(page, servidor, desde=2023, hasta=2024, mun=None, en_especies=True):
    """Abre el par (y el municipio), despliega la estimación por especie y regresa el registro."""
    reg = Registro(page)
    # C-29: la estimación por especie está en la pestaña «Especies»
    url = f"{servidor}?modo=comparar&desde={desde}&hasta={hasta}" + ("&pestana=especies" if en_especies else "") + (f"&mun={mun}" if mun else "")
    page.goto(url)
    esperar_lista(page)
    page.wait_for_selector("#reparto-especies", state="attached", timeout=20_000)
    return reg


def _desplegar(page):
    page.locator("#reparto-especies > summary").click()
    page.wait_for_function("() => document.querySelector('#reparto-especies[open] #tabla-reparto, #reparto-especies[open] #reparto-no-comparable')"
                           " && document.getElementById('cargando').hidden", timeout=20_000)


def _filas(page):
    return page.eval_on_selector_all("#tabla-reparto tbody tr", """rs => rs.map(r => ({tipo: r.dataset.tipo,
        perd: +r.dataset.perdida, gan: +r.dataset.ganancia, resp: r.dataset.respaldo === '1',
        esp: r.cells[0].querySelector('i').textContent,
        celdas: [...r.cells].map(c => c.textContent.trim())}))""")


def _perdidas(tv, campos):
    i = {c: k for k, c in enumerate(campos)}
    return tv[i["inc"]] + tv[i["otras"]], tv[i["gan"]]


@pytest.mark.parametrize("mun", ["Amecameca", None])
def test_c27_suma_por_especie_igual_a_la_del_tipo(page, servidor, sitio, mun):
    reg = _abrir_reparto(page, servidor, mun=mun)
    _desplegar(page)
    filas = _filas(page)
    assert filas, "la tabla de la estimación por especie está vacía"
    tipos = sitio["comp"]["tipos"]["filas"][mun] if mun else sitio["comp"]["tipos"]["tot"]
    campos = sitio["indice"]["campos_tipo"]
    vistos = {f["tipo"] for f in filas}
    assert "Otro" not in vistos
    for tipo in vistos:
        perd, gan = _perdidas(tipos[tipo], campos)
        assert sum(f["perd"] for f in filas if f["tipo"] == tipo) == pytest.approx(perd, abs=0.05 + perd * 2e-3)
        assert sum(f["gan"] for f in filas if f["tipo"] == tipo) == pytest.approx(gan, abs=0.05 + gan * 2e-3)
    # ordenada por pérdida estimada, con un decimal
    assert [f["perd"] for f in filas] == sorted((f["perd"] for f in filas), reverse=True)
    assert filas[0]["celdas"][3].startswith("−") and "." in filas[0]["celdas"][3]
    if mun == "Amecameca":
        con = [f for f in filas if f["tipo"] == "Coníferas"]
        assert [f["esp"] for f in con[:2]] == ["Cupressus lusitanica", "Pinus hartwegii"]
        assert con[0]["celdas"][2].startswith("57.0")
        assert not any(f["resp"] for f in filas)
    assert not reg.errores, reg.errores


def test_c27_marca_el_respaldo_estatal(page, servidor, sitio):
    rep, campos = sitio["reparto"], sitio["indice"]["campos_tipo"]
    # Un municipio con inventario que perdió bosque de un tipo del que no tiene árboles registrados
    mun, tipo = next((m, t) for m, tv in sorted(sitio["comp"]["tipos"]["filas"].items()) for t, v in tv.items()
                     if t != "Otro" and _perdidas(v, campos)[0] > 1 and m in rep["municipios"]
                     and t not in rep["municipios"][m])
    reg = _abrir_reparto(page, servidor, mun=mun)
    _desplegar(page)
    filas = _filas(page)
    del_tipo = [f for f in filas if f["tipo"] == tipo]
    assert del_tipo and all(f["resp"] for f in del_tipo)
    assert sorted(f["esp"] for f in del_tipo) == sorted(e[0] for e in rep["estado"][tipo])
    assert all("†" in f["celdas"][0] and "(estatal)" in f["celdas"][2] for f in del_tipo)
    assert not any(f["resp"] for f in filas if f["tipo"] in rep["municipios"][mun])
    nota = page.locator("#reparto-nota-respaldo").inner_text()
    assert "Proporción estatal" in nota and tipo in nota and mun in nota
    assert not reg.errores, reg.errores


def test_c27_aviso_de_estimacion_y_carga_al_abrir(page, servidor, sitio):
    reg = _abrir_reparto(page, servidor, en_especies=False)
    assert "especies.json" not in reg.datos(page.url)  # el Estado no pide el inventario hasta abrir «Especies»
    page.click("#tab-especies")
    _desplegar(page)
    assert "especies.json" in reg.datos(page.url)
    aviso = page.locator("#reparto-aviso").inner_text()
    for texto in ("Es una estimación, no una medición", "El satélite no distingue especies",
                  "proporción de árboles vivos", "2015–2020", "malla de 5 km",
                  "todas las especies del tipo se pierden y se ganan por igual", "no se reparten"):
        assert texto in aviso, texto
    assert f"{sitio['reparto']['cobertura']['pct_otro'] * 100:.1f} %" in aviso
    # El aviso queda arriba de la tabla
    assert page.evaluate("() => !!(document.getElementById('reparto-aviso').compareDocumentPosition("
                         "document.getElementById('tabla-reparto')) & Node.DOCUMENT_POSITION_FOLLOWING)")
    assert page.locator("#reparto-especies > summary").inner_text() == "Estimación por especie (reparto del inventario)"
    # La regla de asignación por género en «Cómo leer las cifras»
    regla = page.locator("#lectura-reparto").inner_text()
    assert "género" in regla and "Pinus" in regla and "Quercus" in regla
    # Descarga CSV
    with page.expect_download() as d:
        page.click("#csv-reparto")
    texto = Path(d.value.path()).read_text(encoding="utf-8-sig")
    assert texto.splitlines()[0].startswith('"Territorio","Comparación","Especie"')
    assert len(texto.splitlines()) == len(_filas(page)) + 1
    assert not reg.errores, reg.errores


def test_c27_no_comparable_explica_por_que(page, servidor, sitio):
    par = next(c for c in sitio["indice"]["comparaciones"] if c.get("comparable") is False and c["tiene_tipos"])
    reg = _abrir_reparto(page, servidor, desde=par["base"], hasta=par["actual"])
    _desplegar(page)
    assert "no comparable" in page.locator("#reparto-no-comparable").inner_text()
    assert page.locator("#tabla-reparto").count() == 0
    assert not reg.errores, reg.errores
