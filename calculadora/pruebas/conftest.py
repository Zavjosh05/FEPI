"""Piezas comunes de las pruebas de la Calculadora forestal (sitio estático en ../docs/calculadora).

Sirve la carpeta con http.server en un puerto libre y abre la página en Chromium sin interfaz
(pytest-playwright). Las pruebas no regeneran el sitio: prueban lo que está en ../docs/; para
regenerarlo, ver «Página interactiva» en el README.
"""

from __future__ import annotations

import functools
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
RESULTADOS = RAIZ / "calculadora" / "resultados"
SITIO = RAIZ / "docs" / "calculadora"
DATOS = SITIO / "datos"
ARCHIVO_UNICO = RAIZ / "docs" / "mapa_edomex.html"


def _detectar_serie() -> Path:
    """Carpeta de la serie publicada según datos/indice.json (con fallback a 2023-2025)."""
    fallback = RESULTADOS / "edomex_serie_2023_2025"
    ruta_indice = DATOS / "indice.json"
    if ruta_indice.exists():
        try:
            datos = json.loads(ruta_indice.read_text(encoding="utf-8"))
            anios = (datos.get("serie") or {}).get("anios") or datos.get("anios") or []
            if len(anios) >= 2:
                for sufijo in ("", "_rapida"):
                    candidato = RESULTADOS / f"edomex_serie_{anios[0]}_{anios[-1]}{sufijo}"
                    if candidato.exists():
                        return candidato
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return fallback


SERIE = _detectar_serie()
CAPTURAS = RAIZ / "documentacion" / "3_sprints" / "sprint_1" / "capturas"
CAPTURAS_S2 = RAIZ / "documentacion" / "3_sprints" / "sprint_2" / "capturas"
PRELIMINAR = RESULTADOS / "edomex_2025_2026_sepoct"
# Serie oficial (Sentinel-2 10 m nov-dic, con incendios y destino): gana a la rápida en sus pares y años (C-26)
OFICIAL = RESULTADOS / "edomex_serie_2023_2025"


def carpeta_de(c) -> Path:
    """Carpeta de resultados de la que salió la comparación `c` del índice (una sola: nunca se mezclan).
    Desde C-35 el índice la trae (`carpeta`), p. ej. la serie rápida con incendios en sus pares."""
    if c.get("carpeta") and (RESULTADOS / c["carpeta"]).is_dir():
        return RESULTADOS / c["carpeta"]
    if c.get("preliminar"):
        return PRELIMINAR
    return OFICIAL if c.get("metodo") == "oficial" else SERIE


def capa_bosque(indice, anio) -> str:
    """Cuadrícula de bosque que pinta «Un año»: la oficial en sus años (C-26), la de la serie principal en los demás."""
    oficiales = ((indice.get("serie") or {}).get("oficial") or {}).get("anios") or []
    return f"bosque_oficial_{anio}.png" if int(anio) in oficiales else f"bosque_{anio}.png"


def bosque_por_anio(indice) -> dict:
    """Bosque de cada año como lo muestra «Un año»: la serie oficial en sus años y la principal en los demás."""
    ev = {e["anio"]: e["bosque_ha"] for e in indice["evolucion_estatal"]}
    ev.update({e["anio"]: e["bosque_ha"] for e in indice.get("evolucion_oficial") or []})
    return ev
VIEWPORT = {"width": 1366, "height": 900}


class _Silencioso(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session", autouse=True)
def _carpeta_capturas():
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    CAPTURAS_S2.mkdir(parents=True, exist_ok=True)


def captura(objetivo, ruta, **opciones):
    """Guarda una captura (page o locator) solo si existe la variable de entorno CAPTURAS=1, para que
    correr las pruebas no reescriba las capturas versionadas. La carpeta la elige cada historia."""
    if os.environ.get("CAPTURAS") == "1":
        objetivo.screenshot(path=str(ruta), **opciones)


def redondeo(x):
    """Entero más cercano, con .5 hacia arriba, como Intl.NumberFormat en la página."""
    import math
    return int(math.floor(x + 0.5))


def miles(x):
    """Hectáreas como las muestra la página (es-MX, sin decimales)."""
    return f"{redondeo(x):,}"


@pytest.fixture(scope="session")
def indice():
    return json.loads((DATOS / "indice.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def servidor():
    """URL de ../docs/calculadora servida en 127.0.0.1 con un puerto libre."""
    if not (SITIO / "index.html").exists():
        pytest.fail("No existe ../docs/calculadora/index.html: genera el sitio con src/mapa_interactivo.py --sitio")
    manejador = functools.partial(_Silencioso, directory=str(SITIO))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), manejador)
    hilo = threading.Thread(target=srv.serve_forever, daemon=True)
    hilo.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/"
    srv.shutdown()
    srv.server_close()


@pytest.fixture
def browser_context_args(browser_context_args):
    return {**browser_context_args, "viewport": VIEWPORT, "locale": "es-MX"}


class Registro:
    """Errores de consola y peticiones de la página."""

    def __init__(self, page):
        self.errores, self.peticiones = [], []
        page.on("console", lambda m: self.errores.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: self.errores.append(str(e)))
        page.on("requestfailed", lambda r: self.errores.append(f"falló {r.url}"))
        page.on("request", lambda r: self.peticiones.append(r.url))

    def datos(self, base):
        """Rutas pedidas dentro de datos/ (relativas a datos/)."""
        base = base.split("?", 1)[0].split("#", 1)[0]
        return [u.removeprefix(base + "datos/") for u in self.peticiones if u.startswith(base + "datos/")]


def esperar_lista(page, capa=None):
    """Espera a que la página termine de cargar lo que pide y pinte el ráster de la vista
    (o, si se da, la cuadrícula `capa`, p. ej. "bosque_2023.png")."""
    page.wait_for_function(
        """capa => {
            const c = document.getElementById("cargando");
            const r = document.querySelector("image.raster");
            const coropleta = document.getElementById("mapa").classList.contains("vista-coropleta");
            const pintada = r && (r.getAttribute("href") || "").startsWith("data:")
                && (!capa || r.getAttribute("data-capa") === capa);
            return c && c.hidden && document.querySelectorAll("#filas tr").length > 0 && (coropleta || pintada);
        }""", arg=capa, timeout=30_000)


def pestana(page, nombre):
    """Abre una pestaña de la página (C-29: resumen, mapa, evolucion, municipios, incendios, especies, fuentes)."""
    page.click(f"#tab-{nombre}")
    page.wait_for_selector(f"#panel-{nombre}:not([hidden])", state="visible")


def abrir_plegable(page, selector):
    """Despliega una sección plegable (<details>) con un clic en su título, si está cerrada."""
    det = page.locator(selector)
    if not det.evaluate("d => d.open"):
        det.locator(":scope > summary").click()
    page.wait_for_function("s => document.querySelector(s).open", arg=selector)


@pytest.fixture
def abrir(page, servidor):
    """Abre la página y regresa (page, registro)."""
    def _abrir(url=None):
        reg = Registro(page)
        page.goto(url or servidor)
        esperar_lista(page)
        return page, reg
    return _abrir
