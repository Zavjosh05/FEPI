"""Graba el video de demostración del sprint 3 (no es una prueba del proyecto; se copia a pruebas/e2e/ solo para grabar).

Recorre las 8 historias del sprint 3 con los mismos datos de prueba que sus recorridos automáticos (pruebas/e2e/
test_recorrido_hu_4_1.py … 6_3.py): envío de comprobaciones por el portal y en ventanilla, verificación en campo con
incidencia, evaluación de reportes de Guardabosques, lista de espera y sustitución, incumplimientos y reintegro, cierre
del ejercicio con el padrón, la trazabilidad y, en la Calculadora, el destino de la pérdida y las especies. Lleva
subtítulos, cursor visible, resaltado de lo que se explica y tarjetas por historia de usuario; las historias y sus
criterios se leen de especificacion/modelo.json, así que el video sigue al modelo vigente.

Con RAPIDO=1 las esperas se acortan y se toma una captura de cada resaltado (sirve para comprobar el recorrido).
"""
import functools
import html
import json
import os
import re
import shutil
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from django.utils import timezone
from playwright.sync_api import expect

from pruebas.fixtures_m3 import *  # noqa: F401,F403
from pruebas.fixtures_m4 import *  # noqa: F401,F403
from pruebas.fixtures_m5 import *  # noqa: F401,F403

pytestmark = [pytest.mark.navegador, pytest.mark.timeout(3600)]  # la grabación pasa del límite de 300 s de pytest.ini

APP = Path(__file__).resolve().parents[2]
SALIDA = Path("/video/salida")
CALCULADORA = Path("/docs/calculadora")
ANCHO, ALTO = 1280, 720
VERDE = "#1e4d2b"
RAPIDO = os.environ.get("RAPIDO") == "1"

ESPEC = json.loads((APP / "especificacion" / "modelo.json").read_text(encoding="utf-8"))
MODELO = {h["id"]: h for h in ESPEC["historias"]}
MODULOS = {"4": "Módulo 4 · Ejecución y verificación", "6": "Módulo 6 · Seguimiento y cierre",
           "7": "Módulo 7 · Calculadora forestal"}
QUIEN = {"HU-4.1": "Persona beneficiaria", "HU-4.2": "Personal de la Delegación",
         "HU-4.3": "Personal del área responsable del programa (Dirección de Protección Forestal)",
         "HU-6.1": "Personal del área responsable del programa (Dirección)",
         "HU-6.2": "Personal del área responsable del programa (Dirección)",
         "HU-6.3": "Personal del área responsable del programa (Dirección)",
         "HU-7.4": "Integrante del equipo desarrollador", "HU-7.5": "Integrante del equipo desarrollador"}
# De documentacion/3_sprints/sprint_3/planeacion/TAREAS_POR_PERSONA_SPRINT_3.md
RESPONSABLE = {"HU-4.1": "Omar", "HU-4.2": "Omar", "HU-4.3": "Cin", "HU-6.1": "Angel", "HU-6.2": "Cin", "HU-6.3": "Joshua",
               "HU-7.4": "Angel", "HU-7.5": "Cin", "traza": "Joshua"}
TRAZA = "En la pestaña «Trazabilidad» del expediente: quién hizo cada cambio, con fecha, hora y valores anteriores y nuevos."
def pruebas_de(clave):
    nombre = "test_" + clave.lower().replace("-", "_").replace(".", "_")
    total = 0
    for f in list((APP / "pruebas").glob(f"{nombre}*.py")) + list(Path("/pruebas/calculadora").glob(f"{nombre}*.py")):
        total += len(re.findall(r"^\s*def test_", f.read_text(encoding="utf-8"), re.M))
    return total


def total_pruebas():
    sistema = sum(len(re.findall(r"^\s*def test_", f.read_text(encoding="utf-8"), re.M))
                  for f in (APP / "pruebas").rglob("test_*.py") if "zz_video" not in f.name)
    calc = sum(len(re.findall(r"^\s*def test_", f.read_text(encoding="utf-8"), re.M))
               for f in Path("/pruebas/calculadora").glob("test_*.py"))
    return sistema, calc


INIT = r"""
(() => {
  const css = `#vid-nota{position:fixed;left:50%;transform:translateX(-50%);bottom:16px;width:max-content;max-width:1180px;
    background:rgba(16,36,22,.93);color:#fff;font:600 20px/1.38 'DejaVu Sans',sans-serif;padding:11px 22px;border-radius:10px;
    z-index:2147483646;box-shadow:0 4px 18px rgba(0,0,0,.35);display:none;text-align:left}
    #vid-nota b.hu{background:#f0a020;color:#1b1b1b;border-radius:6px;padding:1px 8px;margin-right:10px;font-size:16px}
    #vid-cursor{position:fixed;width:24px;height:24px;border-radius:50%;background:rgba(240,160,32,.5);border:2px solid #b86f00;
    z-index:2147483647;pointer-events:none;transform:translate(-50%,-50%);transition:left .18s,top .18s;left:-60px;top:-60px}`;
  function montar(){
    if (document.getElementById('vid-nota') || !document.body) return;
    const s = document.createElement('style'); s.textContent = css; document.head.appendChild(s);
    const n = document.createElement('div'); n.id = 'vid-nota'; document.body.appendChild(n);
    const c = document.createElement('div'); c.id = 'vid-cursor'; document.body.appendChild(c);
    try {
      const g = sessionStorage.getItem('vid-nota'); if (g) { n.innerHTML = g; n.style.display = 'block'; }
      const p = sessionStorage.getItem('vid-pos'); if (p) { const [x, y] = p.split(','); c.style.left = x + 'px'; c.style.top = y + 'px'; }
    } catch (e) {}
    document.addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px';
      try { sessionStorage.setItem('vid-pos', e.clientX + ',' + e.clientY); } catch (x) {} }, true);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', montar); else montar();
  window.__nota = (h) => { montar(); const n = document.getElementById('vid-nota'); if (!n) return;
    try { sessionStorage.setItem('vid-nota', h || ''); } catch (e) {}
    if (!h) { n.style.display = 'none'; return; } n.innerHTML = h; n.style.display = 'block'; };
})();
"""

CSS_TARJETA = f"""
* {{ box-sizing: border-box; }}
body {{ margin: 0; width: {ANCHO}px; height: {ALTO}px; font-family: 'DejaVu Sans', sans-serif; color: #1c1c1c;
       background: #f3f5f2; overflow: hidden; }}
.barra {{ background: {VERDE}; color: #fff; padding: 20px 46px 16px; }}
.barra .sup {{ font-size: 15px; letter-spacing: .08em; text-transform: uppercase; opacity: .8; }}
.barra h1 {{ margin: 6px 0 0; font-size: 32px; }}
.cuerpo {{ padding: 20px 46px; }}
.historia {{ font-size: 21px; line-height: 1.42; background: #fff; border-left: 6px solid {VERDE}; padding: 14px 20px;
            border-radius: 6px; margin-bottom: 16px; }}
h2 {{ font-size: 18px; color: {VERDE}; margin: 0 0 8px; text-transform: uppercase; letter-spacing: .05em; }}
ol, ul {{ margin: 0; padding-left: 26px; font-size: 18px; line-height: 1.4; }}
li {{ margin-bottom: 6px; }}
.meta {{ position: absolute; bottom: 18px; left: 46px; right: 46px; font-size: 16px; color: #555;
        display: flex; justify-content: space-between; }}
.ok li {{ list-style: none; position: relative; }}
.ok li::before {{ content: '✓'; position: absolute; left: -26px; color: #1f8a3b; font-weight: bold; }}
.ok .ev {{ display: block; font-size: 15px; color: #555; margin-top: 1px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 17px; background: #fff; }}
th {{ background: {VERDE}; color: #fff; text-align: left; padding: 7px 10px; }}
td {{ border-bottom: 1px solid #dde3dd; padding: 6px 10px; }}
.chip {{ display: inline-block; padding: 2px 10px; border-radius: 12px; font-size: 15px; font-weight: bold; }}
.si {{ background: #d4ecd9; color: #14532d; }} .no {{ background: #eceae4; color: #555; }}
.nuevo {{ background: #fde7b0; color: #6b4300; }}
.grande {{ font-size: 23px; line-height: 1.5; }}
.img {{ position: absolute; top: 92px; left: 0; right: 0; bottom: 66px; display: flex; align-items: center; justify-content: center; }}
.img img {{ max-width: 1180px; max-height: 100%; border: 1px solid #ccd; box-shadow: 0 4px 16px rgba(0,0,0,.18); }}
.pie {{ position: absolute; bottom: 16px; left: 46px; right: 46px; font-size: 18px; text-align: center; color: #222; }}
"""


def e(t):
    return html.escape(t)


class _Silencioso(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


# Un segmento por historia, cada uno con su base de datos limpia y los mismos datos de prueba que su recorrido automático
# (los fabricantes de datos no admiten repetir un programa en la misma base). montar.py los une en orden.
SEGMENTOS = ["apertura", "hu_4_1", "hu_4_2", "hu_4_3", "hu_6_1", "hu_6_2", "hu_6_3", "calculadora", "cierre"]


@pytest.mark.parametrize("segmento", SEGMENTOS)
def test_zz_video_sprint_3(segmento, datos_e2e, browser, live_server, contrasena, usuarios, pagada, cuenta_portal,
                           notificadas, contratadas, tmp_path, monkeypatch):
    n = SEGMENTOS.index(segmento)
    # Los PDF son los verdaderos (WeasyPrint): el video muestra los que genera el sistema.
    base = live_server.url
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Silencioso, directory=str(CALCULADORA)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    calc = f"http://127.0.0.1:{srv.server_address[1]}/"

    crudo = SALIDA / "crudo" / f"{n:02d}"
    shutil.rmtree(crudo, ignore_errors=True)
    opciones = dict(viewport={"width": ANCHO, "height": ALTO}, locale="es-MX", timezone_id="America/Mexico_City")
    if not RAPIDO:
        opciones.update(record_video_dir=str(crudo), record_video_size={"width": ANCHO, "height": ALTO})
    ctx = browser.new_context(**opciones)
    ctx.add_init_script(INIT)
    # Los avisos de la bandeja se pliegan (D-49); el video los muestra abiertos para usar sus botones.
    ctx.add_init_script("try { localStorage.setItem('probosque.avisos-abiertos', '[\"*\"]'); } catch (e) {}")
    page = ctx.new_page()
    page.set_default_timeout(20000)
    t0 = time.monotonic()
    marcas = []
    plan = {"ms": 0}

    def esperar(ms):
        plan["ms"] += ms
        page.wait_for_timeout(ms if not RAPIDO else min(ms, 60))

    def marca(titulo, quien="—"):
        marcas.append((round(time.monotonic() - t0), titulo, quien, round(plan["ms"] / 1000)))

    def nota(texto, ms=3800, hu=None):
        h = (f"<b class='hu'>{hu}</b>" if hu else "") + texto
        page.evaluate("h => window.__nota && window.__nota(h)", h)
        if ms:
            esperar(ms)

    def sin_nota():
        page.evaluate("() => window.__nota && window.__nota('')")

    fotos = {"n": 0}

    def resaltar(loc, ms=2200):
        ms = int(ms * 0.85)
        try:
            loc.first.wait_for(state="attached", timeout=6000)
        except Exception:
            pass
        if loc.count() == 0:
            print("AVISO: no se encontró el elemento para resaltar", loc)
            esperar(ms)
            return
        loc.first.scroll_into_view_if_needed()
        # Que lo resaltado quede entre la barra superior y los subtítulos (abajo, desde ~600 px).
        loc.first.evaluate("el => { const r = el.getBoundingClientRect(); const meta = Math.max(64, (600 - r.height) / 2);"
                           " if (r.top < 60 || r.bottom > 600) window.scrollBy(0, r.top - meta); }")
        page.wait_for_timeout(150)
        loc.first.evaluate("el => { el.dataset.vidOutline = el.style.outline; el.style.outline = '4px solid #f0a020';"
                           " el.style.outlineOffset = '3px'; }")
        if RAPIDO:
            fotos["n"] += 1
            SALIDA.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(SALIDA / f"r{n:02d}_{fotos['n']:03d}.png"))
        esperar(ms)
        loc.first.evaluate("el => { el.style.outline = el.dataset.vidOutline || ''; }")

    def apuntar(loc, ms=500):
        try:
            loc.first.scroll_into_view_if_needed(timeout=3000)
            loc.first.hover(timeout=3000)
        except Exception:
            pass
        esperar(ms)

    def clic(loc, ms=700):
        el = loc.first
        if not el.is_visible():
            ident = el.get_attribute("id")
            etiqueta = page.locator(f"label[for='{ident}']") if ident else None
            if etiqueta is not None and etiqueta.count() and etiqueta.first.is_visible():
                el = etiqueta.first
        apuntar(el, 450)
        try:
            el.click(timeout=5000)
        except Exception:
            loc.first.click(force=True)
        esperar(ms)

    def escribir(selector, texto, retardo=28):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 250)
        loc.click(force=True)
        loc.fill("")
        loc.press_sequentially(texto, delay=retardo if not RAPIDO else 0)

    def elegir(selector, patron, ms=500):
        apuntar(page.locator(selector), 300)
        for o in page.locator(f"{selector} option").all():
            if re.search(patron, o.inner_text()):
                page.select_option(selector, o.get_attribute("value"), force=True)
                esperar(ms)
                return
        raise AssertionError(f"No hay opción {patron} en {selector}")

    def menu(texto, ms=700):
        barra = page.locator("nav.barra-probosque")
        enlace = barra.locator("a", has_text=re.compile(rf"^\s*{re.escape(texto)}\s*$")).first
        if not enlace.is_visible():
            grupo = barra.locator("li.dropdown", has=page.locator(f"a.dropdown-item:text-is('{texto}')")).first
            if grupo.count():
                clic(grupo.locator("button.dropdown-toggle"), 500)
        if enlace.is_visible():
            clic(enlace, ms)
        else:
            page.goto(base + enlace.get_attribute("href"))
            esperar(ms)

    def tarjeta(cuerpo, ms, sup="PROBOSQUE · Programas 2026", titulo=""):
        page.set_content(f"<!doctype html><html lang='es'><head><meta charset='utf-8'><style>{CSS_TARJETA}</style></head>"
                         f"<body><div class='barra'><div class='sup'>{sup}</div><h1>{titulo}</h1></div>{cuerpo}</body></html>")
        esperar(ms)

    def tarjeta_hu(clave, titulo=None, criterios=None, ms=None, capitulo=None):
        h = MODELO[clave]
        titulo = titulo or h["titulo"]
        criterios = criterios or h["criterios"]
        marca(capitulo or f"{clave} · {titulo}", RESPONSABLE[clave])
        crit = "".join(f"<li>{e(c)}</li>" for c in criterios)
        cuerpo = (f"<div class='cuerpo'><div class='historia'>{e(h['texto'])}</div>"
                  f"<h2>Criterio{'s' if len(criterios) > 1 else ''} de aceptación</h2><ol>{crit}</ol></div>"
                  f"<div class='meta'><span>Usuario: {e(QUIEN[clave])}</span><span><b>Responsable: {RESPONSABLE[clave]}</b> · "
                  f"{h['puntos']} puntos · sprint {h['sprint']}</span></div>")
        tarjeta(cuerpo, ms or 6500 + 2100 * len(criterios), sup=e(MODULOS[clave[3]]), titulo=f"{clave} · {e(titulo)}")

    def responsable(clave):
        nota(f"Responsable de {'esta parte' if clave == 'traza' else clave}: <b>{RESPONSABLE[clave]}</b>.", 1600,
             None if clave == "traza" else clave)

    def tarjeta_ok(clave, evidencias, ms=None, criterios=None, titulo=None):
        h = MODELO[clave]
        criterios = criterios or h["criterios"]
        assert len(evidencias) == len(criterios), (clave, len(evidencias), len(criterios))
        items = "".join(f"<li>{e(c)}<span class='ev'>{ev}</span></li>" for c, ev in zip(criterios, evidencias))
        cuerpo = (f"<div class='cuerpo'><h2>Cómo se cumple</h2><ul class='ok'>{items}</ul></div>"
                  f"<div class='meta'><span>Pruebas automáticas de la historia: {pruebas_de(clave)}</span>"
                  f"<span><b>Responsable: {RESPONSABLE[clave]}</b></span></div>")
        tarjeta(cuerpo, ms or 4200 + 2200 * len(criterios), sup=f"{clave} · {e(titulo or h['titulo'])}",
                titulo="Criterios cumplidos")

    def entrar(usuario, quien):
        page.context.clear_cookies()
        page.goto(f"{base}/entrar/")
        nota(f"Entra <b>{quien}</b> (usuario <code>{usuario}</code>).", 1300)
        escribir("#id_username", usuario, 45)
        page.fill("#id_password", contrasena)
        esperar(300)
        clic(page.locator("button[type=submit]"), 300)
        page.wait_for_url("**/bandeja/**")
        esperar(700)

    def bandeja():
        menu("Bandeja", 300)
        page.wait_for_url("**/bandeja/**")
        esperar(500)

    def abrir_expediente(folio, ms=900):
        if "/bandeja/" not in page.url:
            bandeja()
        enlace = page.locator(f"#tabla-bandeja a:has-text('{folio}')")
        if not enlace.count():
            page.goto(f"{base}/bandeja/?alcance=todos&q={folio}")
            esperar(700)
        if enlace.count():
            clic(enlace, 300)
        else:
            print("AVISO: expediente fuera de la bandeja, se abre directo", folio)
            page.goto(f"{base}/recepcion/expediente/{folio}/")
        page.wait_for_url(f"**/recepcion/expediente/{folio}/**")
        esperar(ms)

    def pestana(clave, ms=900):
        clic(page.locator(f"a[data-pestana={clave}]"), 200)
        page.wait_for_url(f"**pestana={clave}**")
        page.wait_for_load_state("networkidle")
        esperar(ms)

    def ver_documentos(docs, titulo, pie, sup="Documento que genera el sistema", ms=7500, paginas=1):
        """Muestra las primeras hojas de los PDF ``docs`` [(título, bytes)] y vuelve a la pantalla en la que estaba."""
        from pruebas import vista_documentos as vd

        if not docs:
            print("AVISO: no hay documentos para mostrar:", titulo)
            return
        volver = page.url
        tarjeta(vd.tarjeta_html(docs[:4], paginas=paginas) + f"<div class='pie'>{pie}</div>", ms, sup=sup, titulo=titulo)
        page.goto(volver)
        page.wait_for_load_state("networkidle")
        esperar(600)

    def siguiente_paso(texto, ms=900):
        boton = page.locator("[data-prueba=siguiente-paso] a")
        expect(boton).to_contain_text(texto)
        resaltar(boton, 900)
        clic(boton, ms)

    a = dict(page=page, base=base, calc=calc, esperar=esperar, marca=marca, nota=nota, sin_nota=sin_nota,
             resaltar=resaltar, apuntar=apuntar, clic=clic, escribir=escribir, elegir=elegir, menu=menu, tarjeta=tarjeta,
             tarjeta_hu=tarjeta_hu, responsable=responsable, tarjeta_ok=tarjeta_ok, entrar=entrar,
             bandeja=bandeja, abrir_expediente=abrir_expediente, pestana=pestana, siguiente_paso=siguiente_paso,
             usuarios=usuarios, pagada=pagada, cuenta_portal=cuenta_portal, notificadas=notificadas,
             contratadas=contratadas, tmp_path=tmp_path, ver=ver_documentos)
    try:
        a.update(_comunes(page, base, tmp_path))
        globals()["_" + segmento](type("A", (), a))
    except Exception:
        SALIDA.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SALIDA / f"error_{n:02d}.png"), full_page=True)
        (SALIDA / f"marcas_parcial_{n:02d}.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
        raise
    video = page.video
    ctx.close()
    srv.shutdown()
    SALIDA.mkdir(parents=True, exist_ok=True)
    if video:
        shutil.copy(video.path(), SALIDA / f"segmento_{n:02d}.webm")
    (SALIDA / f"marcas_{n:02d}.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(segmento, "· duración planeada (s):", round(plan["ms"] / 1000), "· marcas:", marcas)


def _comunes(page, base, tmp_path):
    """Ayudas de los segmentos: un PDF de prueba, ir a una ruta y cerrar la sesión."""
    from nucleo.demo import pdf_prueba

    def pdf(nombre, titulo, exp=None):
        """Un documento de prueba con apariencia real y los datos del expediente (nucleo.documentos_prueba)."""
        ruta = tmp_path / nombre
        ruta.write_bytes(pdf_prueba(titulo, exp))
        return str(ruta)

    def leer(ruta):
        return open(ruta, "rb").read()

    def ir(ruta, ms=900):
        page.goto(base + ruta)
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(ms if not RAPIDO else 60)

    def salir():
        page.context.clear_cookies()

    return dict(pdf=pdf, leer=leer, ir=ir, salir=salir, hoy=timezone.localdate())

def _apertura(A):
    from datetime import timedelta  # noqa: F401

    page, base = A.page, A.base  # noqa: F841
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar  # noqa: F841
    entrar, menu = A.entrar, A.menu  # noqa: F841
    usuarios, pdf, ir, salir, hoy = A.usuarios, A.pdf, A.ir, A.salir, A.hoy  # noqa: F841

    A.marca("Presentación")
    A.tarjeta("<div class='cuerpo grande'><p><b>Sistema de programas y Calculadora forestal</b></p>"
              "<p>Demostración de las 8 historias de usuario del sprint 3: envío de comprobaciones por el portal o en la "
              "Delegación, verificación en campo, evaluación de reportes de Guardabosques, lista de espera y sustituciones, "
              "incumplimientos y reintegros, cierre del ejercicio, y en la Calculadora el uso del suelo y las especies.</p>"
              "<p style='color:#555;font-size:20px'>Todo lo que se ve es la plataforma funcionando con datos de prueba "
              "(ficticios).</p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>Prototipo · sprint 3</span></div>",
              8500, titulo="PROBOSQUE · Programas 2026")
    filas = [("M1", "Recepción y expediente", "HU-1.1 a HU-1.4", "s1"), ("M2", "Dictamen y Comité", "HU-2.1 a HU-2.4", "s1"),
             ("M3", "Publicación y contrato", "HU-3.1 a HU-3.4", "s2"), ("M4", "Ejecución y verificación", "HU-4.1 a HU-4.3", "s3"),
             ("M5", "Pagos", "HU-5.1 a HU-5.3", "s2"), ("M6", "Seguimiento y cierre", "HU-6.1 a HU-6.3", "s3"),
             ("M7", "Calculadora forestal", "HU-7.1 a HU-7.5", "calc")]
    chips = {"s1": "<span class='chip si'>Sprint 1</span>", "s2": "<span class='chip si'>Sprint 2</span>",
             "s3": "<span class='chip nuevo'>Sprint 3 · en este video</span>",
             "calc": "<span class='chip si'>7.1: sprint 1 · 7.2 y 7.3: sprint 2</span> "
                     "<span class='chip nuevo'>7.4 y 7.5: en este video</span>"}
    tabla = "".join(f"<tr><td><b>{m}</b></td><td>{n}</td><td>{h}</td><td>{chips[s]}</td></tr>" for m, n, h, s in filas)
    A.tarjeta(f"<div class='cuerpo'><table><tr><th>Módulo</th><th>Nombre</th><th>Historias</th><th>Situación</th></tr>{tabla}"
              "</table><p style='font-size:18px;margin-top:16px'>En el sprint 3 se cargaron además las reglas de Manejo "
              "Forestal Sustentable (MFS) y Guardabosques (PEG): los seis programas recorren el trámite completo. Con este "
              "sprint quedan las 26 historias.</p></div>", 10500, titulo="Los 7 módulos y sus historias")
    A.marca("El equipo y sus tareas")
    equipo = [("Joshua", "Coordinación, núcleo y cierre", "Base de M4 y M6, HU-6.3 Cierre del ejercicio, trazabilidad de M4 y "
               "M6, cierre técnico y resumen", 19),
              ("Omar", "Portal, comprobaciones y verificación", "Portal de personas beneficiarias, HU-4.1 Comprobaciones, HU-4.2 "
               "Verificación, tropiezos y verificación final", 18),
              ("Cin", "Reglas, reportes e incumplimientos", "Reglas de MFS y PEG, HU-4.3 Reportes de Guardabosques, HU-6.2 "
               "Incumplimientos y HU-7.5 Especies", 19),
              ("Angel", "Calculadora, lista de espera e integración", "HU-6.1 Lista de espera, HU-7.4 Uso del suelo, registro "
               "único de bajas y recorridos completos", 19)]
    filas_eq = "".join(f"<tr><td><b>{n}</b></td><td>{r}</td><td>{t}</td><td style='text-align:center'>{p}</td></tr>"
                       for n, r, t, p in equipo)
    A.tarjeta(f"<div class='cuerpo'><table><tr><th>Persona</th><th>Rol</th><th>Tareas del sprint 3</th><th>Puntos</th></tr>"
              f"{filas_eq}</table><p style='font-size:18px;margin-top:16px'>En cada historia se indica quién es responsable. "
              "El recorrido sigue la secuencia de prueba del sprint 3.</p></div>", 11000, titulo="El equipo y sus tareas")


def _hu_4_1(A):
    from pruebas import vista_documentos as vd
    from pruebas.fixtures_m3 import delegado_de
    from pruebas.fixtures_m4 import CONTRASENA_PORTAL
    from datetime import timedelta  # noqa: F401

    page, base = A.page, A.base  # noqa: F841
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar  # noqa: F841
    entrar, menu = A.entrar, A.menu  # noqa: F841
    usuarios, pdf, ir, salir, hoy = A.usuarios, A.pdf, A.ir, A.salir, A.hoy  # noqa: F841

    exp41, otro41, otra = A.pagada("CC", cuantas=3)   # una base por segmento: los tres de una vez
    persona, codigo, _ = A.cuenta_portal(exp41, con_codigos=True)
    A.cuenta_portal(otro41, curp="ROSR700101HMCRLM05")
    informe = pdf("informe_final.pdf", "Informe Final de Actividades", exp41)
    ayer = (hoy - timedelta(days=1)).isoformat()
    A.tarjeta_hu("HU-4.1")
    page.context.clear_cookies()
    ir("/portal/entrar/", 600)
    A.responsable("HU-4.1")
    nota(f"La persona beneficiaria ({e(exp41.beneficiaria.nombre)}) entra al <b>portal</b> por primera vez con su CURP y el "
         "código de un solo uso que le dieron al firmar el contrato.", 300, "HU-4.1")
    clic(page.locator("a:has-text('Primer acceso')"), 600)
    escribir("#curp", persona.username, 35)
    escribir("#codigo", codigo, 60)
    page.fill("#contrasena", CONTRASENA_PORTAL)
    page.fill("#confirmacion", CONTRASENA_PORTAL)
    esperar(800)
    clic(page.locator("button[type=submit]"), 900)
    expect(page.locator("[data-prueba=mis-expedientes]")).to_contain_text(exp41.folio)
    nota("Solo ve <b>sus</b> expedientes.", 300, "HU-4.1")
    resaltar(page.locator("[data-prueba=mis-expedientes]"), 2600)
    clic(page.locator(f"a:has-text('{exp41.folio}')"), 900)
    nota("Envía el <b>aviso de término</b> de actividades…", 300, "HU-4.1")
    page.select_option("#form-envio-portal #id_tipo", "aviso_termino")
    page.fill("#form-envio-portal #id_fecha_hecho", ayer)
    escribir("#form-envio-portal #id_descripcion", "Concluimos la reforestación del predio.", 20)
    clic(page.locator("#form-envio-portal button[type=submit]"), 900)
    expect(page.locator(".alert-success")).to_contain_text("Envío registrado")
    nota("…y el <b>Informe Final</b> con su documento. Cada envío deja su <b>acuse con la fecha y la hora</b>.", 300, "HU-4.1")
    A.ver([("Informe Final de actividades", A.leer(informe))], "El Informe Final que se envía",
          f"Documento de prueba con los datos de {exp41.solicitante.nombre}: actividades, resultados y memoria fotográfica.",
          sup="Documento de prueba", paginas=2)
    page.select_option("#form-envio-portal #id_tipo", "informe_final")
    page.set_input_files("#form-envio-portal input[type=file]", informe)
    esperar(600)
    antes = vd.marca()
    clic(page.locator("#form-envio-portal button[type=submit]"), 900)
    expect(page.locator("[data-prueba=lista-envios] li")).to_have_count(2)
    resaltar(page.locator("[data-prueba=lista-envios]"), 3600)
    resaltar(page.locator("[data-prueba=acuses-portal]"), 2600)
    A.ver(vd.nuevos(antes)[:2], "Acuse del envío", "El acuse que genera el sistema al recibir el Informe Final por el "
          "portal, con la fecha y la hora.")
    entrar(delegado_de(usuarios, exp41).username, "la Delegación")
    nota("La Delegación ve en su bandeja lo recibido por el portal, por revisar.", 300, "HU-4.1")
    resaltar(page.locator("[data-prueba=panel-comprobaciones-por-revisar]"), 2800)
    if delegado_de(usuarios, otra) != delegado_de(usuarios, exp41):
        entrar(delegado_de(usuarios, otra).username, "la Delegación de otro expediente")
    ir(f"/recepcion/expediente/{otra.folio}/?pestana=ejecucion", 600)
    nota("Y una entrega <b>en persona</b> en la Delegación tiene el mismo registro: quién entrega, quién recibe, fecha, hora y "
         "acuse.", 300, "HU-4.1")
    page.select_option("#form-entrega #id_tipo", "informe_final")
    page.set_input_files("#form-entrega input[type=file]", pdf("informe_firmado.pdf", "Informe Final firmado", otra))
    escribir("#form-entrega #id_persona_entrega", "Beatriz Lara Pineda", 25)
    clic(page.locator("#form-entrega button[type=submit]"), 900)
    expect(page.locator(".alert-success")).to_contain_text("entrega registrada")
    resaltar(page.locator("[data-prueba=comprobaciones] tr[data-medio=ventanilla]"), 3600)
    A.tarjeta_ok("HU-4.1", [f"En pantalla: el aviso y el Informe Final de {exp41.folio} enviados por el portal, cada uno con su "
                            "acuse, fecha y hora.",
                            "En pantalla: la entrega en ventanilla con quién entrega, quién recibe, fecha, hora y acuse.",
                            TRAZA])


def _hu_4_2(A):
    from pruebas import vista_documentos as vd
    from ejecucion import comprobaciones
    from pruebas.fixtures_m3 import delegado_de
    from datetime import timedelta  # noqa: F401

    page, base = A.page, A.base  # noqa: F841
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar  # noqa: F841
    entrar, menu = A.entrar, A.menu  # noqa: F841
    usuarios, pdf, ir, salir, hoy = A.usuarios, A.pdf, A.ir, A.salir, A.hoy  # noqa: F841

    exp42 = A.pagada("CC")
    deleg = delegado_de(usuarios, exp42)
    comprobaciones.registrar_envio(deleg, exp42, "aviso_termino", fecha_hecho=hoy - timedelta(days=2))
    A.tarjeta_hu("HU-4.2")
    entrar(deleg.username, "la Delegación")
    A.responsable("HU-4.2")
    ir(f"/recepcion/expediente/{exp42.folio}/?pestana=ejecucion", 600)
    nota(f"{exp42.folio} (6 ha, 70 % ya pagado) tiene su comprobación por verificar y el <b>plazo</b> para entregar el "
         "documento de verificación.", 300, "HU-4.2")
    resaltar(page.locator("[data-prueba=plazo-entrega-verificacion]"), 3000)
    nota("Se registra el resultado: Informe Final firmado, <b>5.4 de 6 ha</b> verificadas y una <b>incidencia</b> (helada) con "
         "su acta.", 300, "HU-4.2")
    firmado = pdf("informe_final_firmado.pdf", "Informe Final firmado", exp42)
    acta = pdf("acta_de_helada.pdf", "Acta de la helada", exp42)
    A.ver([("Informe Final firmado", A.leer(firmado)), ("Acta de la helada", A.leer(acta))],
          "Documentos de la verificación", "Documentos de prueba: el Informe Final firmado en la visita, con el sello de "
          "recibido, y el acta circunstanciada de la helada.", sup="Documentos de prueba")
    page.select_option("#form-verificacion #id_tipo_documento", "informe_final_firmado")
    page.set_input_files("#form-verificacion #id_archivo", firmado)
    page.fill("#form-verificacion #id_fecha_visita", (hoy - timedelta(days=1)).isoformat())
    escribir("#form-verificacion #id_superficie_verificada", "5.4", 80)
    page.select_option("#form-verificacion #id_incidencia_1_tipo", "caso_fortuito")
    escribir("#form-verificacion #id_incidencia_1_descripcion", "Helada en 0.6 ha del rodal norte.", 20)
    page.set_input_files("#form-verificacion #id_incidencia_1_archivo", acta)
    esperar(700)
    antes = vd.marca()
    clic(page.locator("#form-verificacion button[type=submit]"), 1000)
    expect(page.locator(".alert-success")).to_contain_text("Verificación registrada")
    nota("Resultado: <b>cumple con ajuste del 90 %</b>, la incidencia con su tipo y documento, y el acuse.", 300, "HU-4.2")
    resaltar(page.locator("[data-prueba=verificacion]"), 4600)
    A.ver(vd.nuevos(antes)[:2], "Acuse de la verificación", "El acuse que genera el sistema con el resultado de la "
          "verificación: superficie verificada, ajuste e incidencia.")
    entrar("dir_drff", "la Dirección")
    ir(f"/recepcion/expediente/{exp42.folio}/?pestana=pagos", 600)
    nota("La <b>segunda ministración</b> se ajusta a lo verificado: 5.4 ha × $2,000 − $8,400 ya pagados = <b>$2,400</b>, con la "
         "verificación como soporte.", 300, "HU-4.2")
    resaltar(page.locator("[data-prueba=solicitud-m2]"), 4200)
    A.tarjeta_ok("HU-4.2", [f"En pantalla: la verificación de {exp42.folio}: 5.4 de 6 ha, ajuste del 90 %, dentro del plazo de "
                            "15 días hábiles, con su acuse; la segunda ministración ajustada.",
                            "En pantalla: la incidencia «caso fortuito» con su descripción y el acta que la avala.",
                            TRAZA])

    A.marca("Trazabilidad en M4 y M6", RESPONSABLE["traza"])
    entrar("dir_drff", "la Dirección")
    A.responsable("traza")
    ir(f"/recepcion/expediente/{exp42.folio}/?pestana=trazabilidad", 700)
    nota(f"La pestaña <b>Trazabilidad</b> de {exp42.folio}: cada alta y cambio de la comprobación, la verificación y la "
         "incidencia, con usuario, fecha, hora y los valores anteriores y nuevos.", 300)
    resaltar(page.locator("#tabla-trazabilidad"), 4200)
    opciones = [o for o in page.locator("select[name=registro] option").all_inner_texts() if "erificaci" in o]
    if opciones:
        nota("Se puede filtrar por registro: aquí, solo la verificación.", 300)
        page.select_option("select[name=registro]", label=opciones[0])
        page.wait_for_load_state("networkidle")
        esperar(700)
        resaltar(page.locator("#tabla-trazabilidad"), 4200)


def _hu_4_3(A):
    from pruebas import vista_documentos as vd
    from dictamen import seguimiento, sesiones
    from dictamen.models import TipoSesion
    from ejecucion import comprobaciones
    from nucleo import reloj
    from nucleo.demo import pdf_prueba
    from pruebas.e2e.test_recorrido_hu_4_3 import _Archivo
    from pruebas.fixtures_m2 import documento_sesion, fecha_sesion
    from pruebas.fixtures_m3 import delegado_de
    from datetime import timedelta  # noqa: F401

    page, base = A.page, A.base  # noqa: F841
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar  # noqa: F841
    entrar, menu = A.entrar, A.menu  # noqa: F841
    usuarios, pdf, ir, salir, hoy = A.usuarios, A.pdf, A.ir, A.salir, A.hoy  # noqa: F841

    with reloj.en("2026-06-16 10:00"):
        _, (g1, g2) = A.contratadas("PEG", cuantas=2)
    reporte = A.tmp_path / "reporte_junio.pdf"
    reporte.write_bytes(pdf_prueba("Reporte mensual de junio", g1, mes="junio"))
    with reloj.en("2026-07-02 10:00"):
        comprobaciones.registrar_envio(delegado_de(usuarios, g1), g1, "reporte_mensual", archivo=_Archivo(reporte),
                                       periodo="2026-06")
    url43 = "/ejecucion/reportes/?periodo=2026-06"
    A.tarjeta_hu("HU-4.3")
    entrar(delegado_de(usuarios, g1).username, "la Delegación")
    A.responsable("HU-4.3")
    ir(url43, 600)
    nota("Guardabosques: la Delegación revisa el <b>reporte de junio</b> que envió un Guardabosque. Los supuestos (meses por "
         "ministración) se dicen en pantalla.", 300, "HU-4.3")
    resaltar(page.locator("[data-prueba=supuestos]"), 2600)
    A.ver([("Reporte mensual de junio", reporte.read_bytes())], "El reporte que envió el Guardabosque",
          f"Documento de prueba con los datos de {g1.solicitante.nombre}: recorridos del mes, kilómetros y novedades.",
          sup="Documento de prueba")
    page.locator("[data-prueba=form-revision] select").select_option("revisado")
    clic(page.locator("[data-prueba=form-revision] button"), 900)
    entrar("dir_dpf", "la Dirección de Protección Forestal")
    ir(url43, 600)
    nota("La Dirección evalúa <b>por Guardabosque y por periodo</b>: el que no envió su reporte queda como <b>«no entregó»</b>, "
         "señalado para el seguimiento.", 300, "HU-4.3")
    fila_a = page.locator(f"tr[data-prueba=fila-guardabosque][data-folio='{g1.folio}']")
    fila_b = page.locator(f"tr[data-prueba=fila-guardabosque][data-folio='{g2.folio}']")
    resaltar(fila_b, 3400)
    fila_a.locator("select").select_option("cumple")
    clic(fila_a.locator("button:has-text('Guardar la evaluación')"), 900)
    nota("Evaluado el que cumple, la evaluación del periodo se <b>envía al CASPEG</b> con su acuse.", 300, "HU-4.3")
    resaltar(page.locator("[data-prueba=tabla-periodo]"), 2800)
    antes = vd.marca()
    clic(page.locator("[data-prueba=enviar-al-caspeg] button"), 900)
    expect(page.locator("[data-prueba=enviados-al-caspeg]")).to_contain_text("no entregaron")
    resaltar(page.locator("[data-prueba=enviados-al-caspeg]"), 3000)
    A.ver(vd.nuevos(antes)[:2], "Evaluación enviada al CASPEG", "El acuse que genera el sistema al enviar la evaluación "
          "del periodo, con quién cumplió y quién no entregó.")
    s = sesiones.crear_sesion(usuarios["comite"], g1.ejercicio, TipoSesion.SEGUIMIENTO, fecha_sesion(8), "Sala",
                              "Quórum\nValidación")
    sesiones.agregar_documento(usuarios["comite"], s, documento_sesion(), "Evaluación")
    sesiones.enviar_convocatoria(usuarios["comite"], s)
    seguimiento.registrar_acuerdo(usuarios["comite"], s, "validacion_reportes", "Se valida la evaluación de junio", [g1, g2],
                                  periodo="2026-06")
    entrar("comite", "la Secretaría Técnica (CASPEG)")
    ir("/ejecucion/reportes/", 600)
    nota("El CASPEG la <b>valida</b> con el acuerdo de su sesión de seguimiento; sin esa validación no se paga.", 300, "HU-4.3")
    resaltar(page.locator("[data-prueba=enviados-al-caspeg]"), 3200)
    A.tarjeta_ok("HU-4.3", ["En pantalla: la tabla del periodo junio con la evaluación de cada Guardabosque, enviada al CASPEG "
                            "y validada por él.",
                            f"En pantalla: {g2.folio} «no entregó», señalado para el seguimiento de incumplimientos.",
                            TRAZA])


def _hu_6_1(A):
    from pruebas import vista_documentos as vd
    from pruebas.e2e.test_recorrido_hu_6_1 import _sesion
    from pruebas.fixtures_m3 import delegado_de
    from datetime import timedelta  # noqa: F401

    page, base = A.page, A.base  # noqa: F841
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar  # noqa: F841
    entrar, menu = A.entrar, A.menu  # noqa: F841
    usuarios, pdf, ir, salir, hoy = A.usuarios, A.pdf, A.ir, A.salir, A.hoy  # noqa: F841

    _, (uno, dos, tres) = A.notificadas("CC", cuantas=3, presupuesto=12000)
    _sesion(usuarios, uno.ejercicio)
    pest61 = f"/recepcion/expediente/{uno.folio}/?pestana=seguimiento"
    A.tarjeta_hu("HU-6.1")
    entrar(delegado_de(usuarios, uno).username, "la Delegación")
    A.responsable("HU-6.1")
    ir(pest61, 600)
    nota("La persona beneficiaria <b>desiste por escrito</b>: la Delegación lo recibe y verifica la firma.", 300, "HU-6.1")
    escrito = pdf("escrito_desistimiento.pdf", "Escrito de desistimiento", uno)
    A.ver([("Escrito de desistimiento", A.leer(escrito))], "El escrito que entrega la persona",
          f"Documento de prueba: {uno.solicitante.nombre} desiste por escrito, con su firma y el sello de recibido.",
          sup="Documento de prueba")
    page.select_option("#form-solicitud #id_tipo", "desistimiento")
    page.set_input_files("#form-solicitud #id_archivo", escrito)
    escribir("#form-solicitud #id_motivo", "Cambio de residencia: no podrá atender las actividades.", 18)
    page.check("#form-solicitud input[name=firmas]")
    antes = vd.marca()
    clic(page.locator("#form-solicitud button[type=submit]"), 900)
    nota("Queda su <b>acuse con la fecha y la hora</b>.", 300, "HU-6.1")
    resaltar(page.locator("[data-solicitud=desistimiento]"), 3000)
    A.ver(vd.nuevos(antes)[:2], "Acuse del desistimiento", "El acuse que genera el sistema al recibir el escrito.")
    entrar("dir_drff", "la Dirección")
    ir(pest61, 600)
    nota("El área responsable lo <b>propone al Comité</b>: la propuesta dice el <b>recurso que libera</b>.", 300, "HU-6.1")
    page.select_option("#form-propuesta #id_tipo", "desistimiento")
    clic(page.locator("#form-propuesta button[type=submit]"), 900)
    resaltar(page.locator("[data-prueba=propuestas-expediente]"), 3000)
    entrar("comite", "la Secretaría Técnica")
    ir("/seguimiento/", 600)
    nota("La Secretaría Técnica registra el acuerdo en la sesión de seguimiento.", 300, "HU-6.1")
    clic(page.locator("[data-prueba=propuestas-por-llevar] button:has-text('Registrar el acuerdo del Comité')").first, 900)
    entrar("dir_drff", "la Dirección")
    ir("/", 500)
    clic(page.locator("[data-prueba=acuerdos-pendientes] button:has-text('Marcar cumplido')").first, 900)
    ir("/seguimiento/", 600)
    lista = page.locator(f"[data-prueba=lista-espera][data-ejercicio='{uno.ejercicio.pk}']")
    nota("Cumplido el acuerdo, el recurso queda <b>liberado</b>, y la lista de espera en <b>su orden</b> dice a quién le alcanza.",
         300, "HU-6.1")
    resaltar(lista, 4200)
    clic(lista.locator("[data-prueba=form-reasignacion] button"), 900)
    nota("La <b>propuesta de reasignación</b> sigue ese orden y no rebasa lo liberado.", 300, "HU-6.1")
    resaltar(page.locator("[data-prueba=propuestas] tr[data-tipo=reasignacion]"), 3200)
    A.tarjeta_ok("HU-6.1", ["En pantalla: el recurso liberado ($12,000) y la propuesta de reasignación al primer lugar de la "
                            "lista de espera, en su orden.",
                            f"En pantalla: el desistimiento de {uno.folio} con su acuse, fecha y hora.",
                            TRAZA])


def _hu_6_2(A):
    from pruebas import vista_documentos as vd
    from seguimiento import incumplimientos
    from datetime import timedelta  # noqa: F401

    page, base = A.page, A.base  # noqa: F841
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar  # noqa: F841
    entrar, menu = A.entrar, A.menu  # noqa: F841
    usuarios, pdf, ir, salir, hoy = A.usuarios, A.pdf, A.ir, A.salir, A.hoy  # noqa: F841

    from pruebas.e2e.test_recorrido_hu_6_1 import _sesion
    exp62 = A.pagada("CC")
    _sesion(usuarios, exp62.ejercicio)
    pest62 = f"/recepcion/expediente/{exp62.folio}/?pestana=seguimiento"
    A.tarjeta_hu("HU-6.2")
    entrar("dir_drff", "la Dirección")
    A.responsable("HU-6.2")
    ir(pest62, 600)
    nota("El área avisa las <b>omisiones</b> con la fecha límite que fija (las reglas no dan días).", 300, "HU-6.2")
    clic(page.locator("[data-prueba=avisar-omision] summary"), 500)
    escribir("#form-omision #id_omisiones", "Entregar la evidencia fotográfica de los trabajos.", 18)
    page.fill("#form-omision #id_vence", (hoy + timedelta(days=14)).isoformat())
    clic(page.locator("#form-omision button[type=submit]"), 900)
    resaltar(page.locator("[data-prueba=avisos-omision]"), 3200)
    aviso = exp62.avisos_omision.get()
    type(aviso).objects.filter(pk=aviso.pk).update(vence=hoy - timedelta(days=1))
    incumplimientos.revisar(hoy)
    ir(pest62, 600)
    nota("Vencido sin subsanar, el sistema lo <b>señala</b>, pero nada se ejecuta hasta que una persona lo confirma.", 300,
         "HU-6.2")
    alerta = page.locator("[data-prueba=senalamiento][data-tipo=omision_vencida]")
    resaltar(alerta, 3400)
    clic(alerta.locator("button:has-text('Proponer la cancelación al Comité')"), 900)
    entrar("comite", "la Secretaría Técnica")
    ir("/seguimiento/", 500)
    clic(page.locator("[data-prueba=propuestas-por-llevar] button:has-text('Registrar el acuerdo del Comité')").first, 900)
    entrar("juridica", "la Unidad Jurídica")
    ir("/", 500)
    clic(page.locator("[data-prueba=acuerdos-pendientes] button:has-text('Marcar cumplido')").first, 900)
    ir(pest62, 600)
    nota("Cancelado: la persona queda en el <b>Listado de Personas Beneficiarias Incumplidas</b> y se prepara el requerimiento.",
         300, "HU-6.2")
    resaltar(page.locator("[data-prueba=inscripcion-listado]"), 3200)
    entrar("finanzas", "Administración y Finanzas")
    ir("/seguimiento/incumplimientos/", 600)
    nota("Administración y Finanzas registra la <b>cuenta para reintegros</b> del programa.", 300, "HU-6.2")
    page.select_option("#form-cuenta #id_programa", label=exp62.programa.nombre)
    escribir("#form-cuenta #id_titular", "PROBOSQUE", 30)
    page.fill("#form-cuenta #id_banco", "Banco de prueba")
    page.fill("#form-cuenta #id_cuenta", "CUENTA-PRUEBA-0001")
    clic(page.locator("#form-cuenta button[type=submit]"), 900)
    entrar("juridica", "la Unidad Jurídica")
    ir(pest62, 600)
    antes = vd.marca()
    clic(page.locator("#form-requerimiento button[type=submit]"), 900)
    nota("El <b>requerimiento de devolución</b> lleva el monto y la cuenta para el depósito.", 300, "HU-6.2")
    resaltar(page.locator("[data-prueba=requerimiento][data-estado=emitido]"), 4200)
    A.ver(vd.nuevos(antes)[:2], "Requerimiento de devolución", "El documento que genera el sistema: monto por reintegrar "
          "y la cuenta para el depósito.", paginas=2)
    A.tarjeta_ok("HU-6.2", ["En pantalla: el aviso de omisiones con su fecha límite y, al vencer, el señalamiento.",
                            f"En pantalla: el requerimiento de {exp62.folio}: $8,400.00 a la cuenta CUENTA-PRUEBA-0001.",
                            "En pantalla: la inscripción en el Listado de Personas Beneficiarias Incumplidas.",
                            TRAZA])


def _hu_6_3(A):
    from pruebas import vista_documentos as vd
    from pruebas.e2e.test_recorrido_hu_6_1 import _sesion
    from pruebas.test_hu_6_3 import _concluida
    from datetime import timedelta  # noqa: F401

    page, base = A.page, A.base  # noqa: F841
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar  # noqa: F841
    entrar, menu = A.entrar, A.menu  # noqa: F841
    usuarios, pdf, ir, salir, hoy = A.usuarios, A.pdf, A.ir, A.salir, A.hoy  # noqa: F841

    exp63 = _concluida(A.pagada, usuarios)
    ej = exp63.ejercicio
    _sesion(usuarios, ej)
    A.tarjeta_hu("HU-6.3")
    entrar("dir_drff", "la Dirección")
    A.responsable("HU-6.3")
    menu("Cierre del ejercicio", 900)
    nota("El <b>cierre del ejercicio</b> por programa.", 300, "HU-6.3")
    resaltar(page.locator("[data-prueba=ejercicios-cierre]"), 2400)
    clic(page.locator(f"[data-programa={ej.programa.clave}] a.btn"), 900)
    nota("Los <b>resultados finales</b>: aprobado, verificado, pagado, reintegrado, liberado y reasignado; una fila por persona "
         "beneficiaria, con sus diferencias.", 300, "HU-6.3")
    resaltar(page.locator("[data-prueba=resultados-finales]"), 4200)
    clic(page.locator("[data-prueba=cerrar-listos]"), 900)
    nota("Se cierran los que cuadran, se <b>publica el padrón</b> y se <b>envía el informe anual</b> al Comité con fecha y hora.",
         300, "HU-6.3")
    antes = vd.marca()
    clic(page.locator("[data-prueba=publicar-padron]"), 900)
    clic(page.locator("[data-prueba=enviar-informe]"), 900)
    resaltar(page.locator("[data-prueba=informe-enviado]"), 3000)
    A.ver(vd.nuevos(antes)[:3], "Padrón e informe anual", "Lo que genera el sistema al cerrar: el acuse de la publicación "
          "del padrón y el informe anual que se envía al Comité.")
    salir()
    ir("/padron/", 600)
    nota("Cualquier persona consulta el padrón <b>sin iniciar sesión</b>; nunca muestra CURP, domicilio ni cuentas.", 300,
         "HU-6.3")
    clic(page.locator("text=Ver el padrón").first, 900)
    resaltar(page.locator("[data-prueba=padron-filas]"), 3600)
    A.tarjeta_ok("HU-6.3", ["En pantalla: los resultados finales del ejercicio y el expediente que cuadra, cerrado.",
                            "En pantalla: el padrón publicado, consultado sin cuenta.",
                            "En pantalla: el informe anual enviado al Comité, con la fecha y la hora.",
                            TRAZA])


def _calculadora(A):
    from datetime import timedelta  # noqa: F401

    page, base = A.page, A.base  # noqa: F841
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar  # noqa: F841
    entrar, menu = A.entrar, A.menu  # noqa: F841
    usuarios, pdf, ir, salir, hoy = A.usuarios, A.pdf, A.ir, A.salir, A.hoy  # noqa: F841

    A.tarjeta_hu("HU-7.4")
    page.goto(A.calc)
    page.wait_for_function("""() => { const c = document.getElementById('cargando');
        return c && c.hidden && document.querySelectorAll('#filas tr').length > 0; }""", timeout=60000)
    esperar(900)
    A.responsable("HU-7.4")
    page.select_option("#hasta", "2025")
    page.select_option("#desde", "2024")
    page.wait_for_function("() => document.getElementById('cargando').hidden", timeout=30000)
    esperar(900)
    nota("Periodo 2024 → 2025: ¿a qué uso pasó el terreno donde se perdió bosque? <b>Agrícola, pecuario, urbano u otro</b>.",
         300, "HU-7.4")
    resaltar(page.locator("#destino"), 4600)
    nota("Es una <b>estimación</b> con imágenes Sentinel-2: la página dice el año, la fuente y su <b>exactitud</b> medida.", 300,
         "HU-7.4")
    resaltar(page.locator("#destino-estimacion"), 4000)
    resaltar(page.locator("#tabla-destino-anios"), 3400)
    nota("En el mapa, la capa <b>Destino de la pérdida</b>.", 300, "HU-7.4")
    clic(page.get_by_role("radio", name="Destino de la pérdida", exact=True), 1500)
    resaltar(page.locator("#mapa"), 3600)
    A.tarjeta_ok("HU-7.4", ["En pantalla: la pérdida 2024 → 2025 clasificada como agrícola, pecuaria, urbana u otra, con el año, "
                            "la fuente y la exactitud (55 %).",
                            "En pantalla: la tabla por año dice qué años tienen clasificación; uno sin ella dice «sin dato»."])

    A.tarjeta_hu("HU-7.5")
    page.goto(A.calc)
    page.wait_for_function("""() => { const c = document.getElementById('cargando');
        return c && c.hidden && document.querySelectorAll('#filas tr').length > 0; }""", timeout=60000)
    esperar(900)
    A.responsable("HU-7.5")
    nota("La capa <b>Inventario forestal</b>: los municipios con especies registradas por el INFyS 2015–2020 de CONAFOR.", 300,
         "HU-7.5")
    clic(page.get_by_role("radio", name="Inventario forestal", exact=True), 1500)
    resaltar(page.locator("#mapa"), 3200)

    def municipio(nombre):
        escribir("#buscar", nombre, 60)
        page.dispatch_event("#buscar", "change")
        page.wait_for_function("n => document.getElementById('especies-titulo')?.textContent.endsWith(n) && "
                               "document.getElementById('cargando').hidden", arg=nombre, timeout=20000)
        esperar(900)

    nota("<b>Luvianos</b>: su lista de especies registradas, con el periodo del inventario.", 300, "HU-7.5")
    municipio("Luvianos")
    resaltar(page.locator("#especies"), 4600)
    resaltar(page.locator("#especies-fuente"), 2600)
    nota("<b>Acolman</b>: el muestreo no lo tocó; queda señalado «sin registros en el inventario», no «sin especies».", 300,
         "HU-7.5")
    municipio("Acolman")
    resaltar(page.locator("#especies-sin-registros"), 3400)
    A.tarjeta_ok("HU-7.5", ["En pantalla: la lista de especies de Luvianos con el periodo 2015–2020 y la fuente.",
                            "En pantalla: Acolman señalado «sin registros en el inventario»."])


def _cierre(A):
    from datetime import timedelta  # noqa: F401

    page, base = A.page, A.base  # noqa: F841
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar  # noqa: F841
    entrar, menu = A.entrar, A.menu  # noqa: F841
    usuarios, pdf, ir, salir, hoy = A.usuarios, A.pdf, A.ir, A.salir, A.hoy  # noqa: F841

    sistema, calc_n = total_pruebas()
    A.marca("Cómo se comprobó")
    A.tarjeta("<div class='cuerpo'><ul class='grande'>"
              f"<li><b>8 historias</b> del sprint 3 construidas, con <b>{sistema} pruebas automáticas</b> del sistema y "
              f"<b>{calc_n}</b> de la Calculadora: al menos una por criterio, más los recorridos completos.</li>"
              "<li>Una solicitud de cada uno de los <b>seis programas</b> recorre el trámite de la solicitud al padrón y al "
              "informe anual.</li>"
              "<li>Cada paso deja <b>acuse</b>, fecha y hora, y queda en la <b>trazabilidad</b>; lo que el sistema detecta solo "
              "lo confirma una persona.</li></ul>"
              "<p style='font-size:17px;color:#444'>Recorrido guiado por la secuencia de prueba del sprint 3 (recorridos completos: "
              "Angel · verificación final: Omar · revisión e integración: Joshua).</p></div>", 12000,
              titulo="Cómo se comprobó")
    A.marca("Estado final del proyecto")
    A.tarjeta("<div class='cuerpo'><ul class='grande'>"
              "<li>Las <b>26 historias</b> de los siete módulos construidas y probadas.</li>"
              "<li>La base de datos completa (65 tablas en 3FN) y la Calculadora en <code>/calculadora/</code>.</li>"
              "<li>Cada año nuevo se prepara con sus fechas de inicio y fin (<code>generar_ejercicio</code>).</li>"
              "<li>Las dudas de las Reglas de Operación quedan para el cliente, anotadas en la bitácora.</li></ul>"
              "<p style='font-size:22px;margin-top:30px'><b>Gracias.</b></p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>github.com/Zavjosh05/FEPI · rama main</span></div>",
              10000, titulo="Estado final")
