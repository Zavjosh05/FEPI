"""Graba el video del Programa Estatal de Guardabosques (PEG): una sola solicitud, de la ventanilla al cierre del ejercicio.

No es una prueba del proyecto: se corre desde esta carpeta (su ``conftest.py`` trae los fixtures de ``sistema/pruebas``) con
la imagen de pruebas, sin copiarlo a ``sistema/``. Ver ``../Indice_del_video.md`` («Volver a grabarlo»).

El Ejido San Juan Grande (Amecameca) registra a su Guardabosque con los datos y archivos de
``datos_prueba_programas/PEG/`` en el orden de ``GUIA_DE_LLENADO_PEG.pdf`` / ``datos_captura.json``: formato propio
SOLICITUD-PEG, Comisariado, Guardabosque con su fotografía JPG de 160 × 200 px y criterios de selección 8.1.2; la e.firma
de prueba se rechaza porque aún no es vigente en abril y el acuse sale con el sello de integridad del sistema. Siguen la revisión y el envío, la validación y los dictámenes de la Dirección de Protección Forestal y de la Unidad
Jurídica, la sesión del CASPEG con el puntaje, la publicación y la notificación, el modelo y el contrato, la firma con la
credencial del Guardabosque, el reporte de junio por el portal, su revisión, evaluación y validación por el CASPEG, la solicitud
y el pago de la primera ministración por depósito y el acuse de recibo del depósito. Los meses de julio a diciembre repiten ese
ciclo (se arman con los servicios del sistema, igual que los recorridos automáticos) y el video termina con el cierre del
ejercicio: resultados finales, padrón e informe anual.

Cada paso ocurre en su fecha con el reloj simulado (``nucleo.reloj``), del 20 de abril de 2026 al 11 de enero de 2027, así que
los plazos y las fechas de las pantallas son los del calendario del programa. Lleva subtítulos, cursor visible, resaltado de lo
que se explica y una tarjeta por historia de usuario con su texto y criterios (de ``especificacion/modelo.json``), la unidad
que la opera y su responsable de desarrollo.

Con RAPIDO=1 las esperas se acortan, no se graba y se toma una captura de cada resaltado (para comprobar el recorrido); con
HASTA=<clave de historia> se detiene al terminar esa historia.
"""
import functools  # noqa: F401
import html
import json
import os
import re
import shutil
import time
from datetime import timedelta
from pathlib import Path

import pytest
from django.utils import timezone
from playwright.sync_api import expect

pytestmark = [pytest.mark.navegador, pytest.mark.timeout(5400)]  # la grabación pasa del límite de 300 s de pytest.ini

APP = Path("/app")
SALIDA = Path(os.environ.get("VIDEO_SALIDA", "/video/salida"))
DATOS = Path(os.environ.get("DATOS_PEG", "/datos_prueba/PEG"))
EFIRMA = Path(os.environ.get("DATOS_EFIRMA", "/datos_prueba/firma_electronica"))
ANCHO, ALTO = 1280, 720
VERDE = "#1e4d2b"
RAPIDO = os.environ.get("RAPIDO") == "1"
HASTA = os.environ.get("HASTA", "")

ESPEC = json.loads((APP / "especificacion" / "modelo.json").read_text(encoding="utf-8"))
MODELO = {h["id"]: h for h in ESPEC["historias"]}
MODULOS = {"1": "Módulo 1 · Recepción y expediente", "2": "Módulo 2 · Dictamen y Comité", "3": "Módulo 3 · Publicación y contrato",
           "4": "Módulo 4 · Ejecución y verificación", "5": "Módulo 5 · Pagos", "6": "Módulo 6 · Seguimiento y cierre"}
# Unidad de PROBOSQUE que opera cada historia en PEG (reglas/PEG.json: la Instancia Ejecutora es la Dirección de Protección
# Forestal y el Comité es el CASPEG).
UNIDAD = {
    "HU-1.1": "Delegación Regional Forestal Amecameca (ventanilla)",
    "HU-1.2": "Delegación Regional Forestal Amecameca",
    "HU-1.4": "Dirección de Protección Forestal (Instancia Ejecutora del PEG)",
    "HU-2.1": "Dirección de Protección Forestal",
    "HU-2.2": "Unidad Jurídica",
    "HU-2.3": "CASPEG · Secretaría Técnica del Comité",
    "HU-3.1": "Dirección de Protección Forestal (publica) y Delegación (notifica)",
    "HU-3.2": "Dirección de Protección Forestal, con el modelo validado por la Unidad Jurídica",
    "HU-3.3": "Delegación Regional Forestal Amecameca",
    "HU-4.1": "Guardabosque por el portal, o la Delegación en ventanilla",
    "HU-4.3": "Delegación (revisa), Dirección de Protección Forestal (evalúa) y CASPEG (valida)",
    "HU-5.1": "Dirección de Protección Forestal",
    "HU-5.2": "Dirección de Administración, Finanzas y Gestión Documental",
    "HU-6.3": "Dirección de Protección Forestal; el informe anual lo recibe el CASPEG",
}
# Responsables de desarrollo (Indice_del_video.md de los sprints 1, 2 y 3).
RESPONSABLE = {"HU-1.1": "Omar", "HU-1.2": "Omar", "HU-1.3": "Omar", "HU-1.4": "Omar", "HU-3.3": "Omar", "HU-3.4": "Omar",
               "HU-4.1": "Omar", "HU-4.2": "Omar", "HU-5.1": "Omar",
               "HU-2.1": "Cin", "HU-2.2": "Cin", "HU-3.2": "Cin", "HU-4.3": "Cin", "HU-5.2": "Cin", "HU-5.3": "Cin",
               "HU-6.2": "Cin", "HU-7.5": "Cin",
               "HU-2.3": "Joshua", "HU-3.1": "Joshua", "HU-6.3": "Joshua",
               "HU-2.4": "Angel", "HU-6.1": "Angel", "HU-7.1": "Angel", "HU-7.2": "Angel", "HU-7.3": "Angel", "HU-7.4": "Angel"}
HISTORIAS = ["HU-1.1", "HU-1.2", "HU-1.4", "HU-2.1", "HU-2.2", "HU-2.3", "HU-3.1", "HU-3.2", "HU-3.3", "HU-4.1", "HU-4.3",
             "HU-5.1", "HU-5.2", "HU-6.3"]
TRAZA = "En la pestaña «Trazabilidad» del expediente: quién hizo cada cambio, con fecha, hora y valores anteriores y nuevos."
CONTRASENA_EFIRMA = "Probosque2026"      # la de los .key de prueba de datos_prueba_programas/firma_electronica (README)
CONTRASENA_PORTAL = "Guardabosque-2026"  # la que define el Guardabosque en su primer acceso al portal


def pruebas_de(clave):
    nombre = "test_" + clave.lower().replace("-", "_").replace(".", "_")
    return sum(len(re.findall(r"^\s*def test_", f.read_text(encoding="utf-8"), re.M))
               for f in (APP / "pruebas").rglob(f"{nombre}*.py"))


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
.meta {{ position: absolute; bottom: 18px; left: 46px; right: 46px; font-size: 16px; color: #333;
        display: flex; justify-content: space-between; gap: 24px; }}
.meta .unidad {{ background: #fff; border: 1px solid #cfd8cf; border-radius: 6px; padding: 6px 12px; }}
.meta .resp {{ background: #fde7b0; border-radius: 6px; padding: 6px 12px; white-space: nowrap; }}
.ok li {{ list-style: none; position: relative; }}
.ok li::before {{ content: '✓'; position: absolute; left: -26px; color: #1f8a3b; font-weight: bold; }}
.ok .ev {{ display: block; font-size: 15px; color: #555; margin-top: 1px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 16px; background: #fff; }}
th {{ background: {VERDE}; color: #fff; text-align: left; padding: 6px 10px; }}
td {{ border-bottom: 1px solid #dde3dd; padding: 5px 10px; }}
.chip {{ display: inline-block; padding: 2px 10px; border-radius: 12px; font-size: 14px; font-weight: bold; }}
.si {{ background: #d4ecd9; color: #14532d; }} .no {{ background: #eceae4; color: #555; }}
.grande {{ font-size: 23px; line-height: 1.5; }}
.img {{ position: absolute; top: 92px; left: 0; right: 0; bottom: 66px; display: flex; align-items: center; justify-content: center; }}
.img img {{ max-width: 1180px; max-height: 100%; border: 1px solid #ccd; box-shadow: 0 4px 16px rgba(0,0,0,.18); }}
.pie {{ position: absolute; bottom: 16px; left: 46px; right: 46px; font-size: 18px; text-align: center; color: #222; }}
"""


def e(t):
    return html.escape(str(t))


def test_zz_video_programa_PEG(datos_e2e, browser, live_server, contrasena, tmp_path):
    from nucleo import reloj

    base = live_server.url
    crudo = SALIDA / "crudo"
    shutil.rmtree(crudo, ignore_errors=True)
    opciones = dict(viewport={"width": ANCHO, "height": ALTO}, locale="es-MX", timezone_id="America/Mexico_City")
    if not RAPIDO:
        opciones.update(record_video_dir=str(crudo), record_video_size={"width": ANCHO, "height": ALTO})
    ctx = browser.new_context(**opciones)
    ctx.add_init_script(INIT)
    # Los avisos de la bandeja se pliegan (D-49); el video los muestra abiertos para usar sus botones.
    ctx.add_init_script("try { localStorage.setItem('probosque.avisos-abiertos', '[\"*\"]'); } catch (e) {}")
    page = ctx.new_page()
    page.set_default_timeout(25000)
    t0 = time.monotonic()
    marcas = []
    plan = {"ms": 0}
    fotos = {"n": 0}

    def esperar(ms):
        plan["ms"] += ms
        page.wait_for_timeout(ms if not RAPIDO else min(ms, 60))

    def marca(titulo, quien="—", unidad="—"):
        marcas.append((round(time.monotonic() - t0), titulo, quien, unidad, round(plan["ms"] / 1000)))

    def foto(nombre=None):
        if RAPIDO:
            fotos["n"] += 1
            SALIDA.mkdir(parents=True, exist_ok=True)
            try:   # Chromium a veces no captura («Unable to capture screenshot»): la captura es solo de comprobación
                page.screenshot(path=str(SALIDA / f"r_{fotos['n']:03d}{'_' + nombre if nombre else ''}.png"))
            except Exception as error:
                print("AVISO: captura omitida", error)

    def nota(texto, ms=3800, hu=None):
        h = (f"<b class='hu'>{hu}</b>" if hu else "") + texto
        page.evaluate("h => window.__nota && window.__nota(h)", h)
        if ms:
            esperar(ms)

    def sin_nota():
        page.evaluate("() => window.__nota && window.__nota('')")

    def resaltar(loc, ms=2200):
        ms = int(ms * 0.85)
        try:
            loc.first.wait_for(state="attached", timeout=6000)
        except Exception:
            pass
        if loc.count() == 0:
            print("AVISO: no se encontró el elemento para resaltar", loc)
            foto("falta")
            esperar(ms)
            return
        loc.first.scroll_into_view_if_needed()
        # Que lo resaltado quede entre la barra superior y los subtítulos (abajo, desde ~600 px).
        loc.first.evaluate("el => { const r = el.getBoundingClientRect(); const meta = Math.max(64, (600 - r.height) / 2);"
                           " if (r.top < 60 || r.bottom > 600) window.scrollBy(0, r.top - meta); }")
        page.wait_for_timeout(150)
        loc.first.evaluate("el => { el.dataset.vidOutline = el.style.outline; el.style.outline = '4px solid #f0a020';"
                           " el.style.outlineOffset = '3px'; }")
        foto()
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
        antes = page.url
        try:
            el.click(timeout=5000)
        except Exception:
            page.wait_for_timeout(1500)
            if page.url == antes:                    # si el clic sí navegó (la página cambió), no se repite
                loc.first.click(force=True)
        esperar(ms)

    def escribir(selector, texto, retardo=24):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 200)
        loc.click(force=True)
        loc.fill("")
        loc.press_sequentially(str(texto), delay=retardo if not RAPIDO else 0)

    def llenar(selector, valor, ms=250):
        """Campos de fecha y similares: se apunta y se llena de una vez."""
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 200)
        loc.fill(str(valor))
        esperar(ms)

    def marcar(selector, ms=250):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 200)
        loc.check(force=True)
        esperar(ms)

    def elegir(selector, patron=None, valor=None, ms=500):
        """Elige por texto (expresión regular) o por valor; si el campo recarga el formulario con htmx, espera la respuesta."""
        sel = page.locator(selector).first
        apuntar(sel, 250)
        if valor is None:
            valor = next((o.get_attribute("value") for o in sel.locator("option").all() if re.search(patron, o.inner_text())),
                         None)
            if valor is None:
                raise AssertionError(f"No hay opción {patron} en {selector}")
        htmx = sel.get_attribute("hx-post") or sel.get_attribute("hx-get")
        if htmx and sel.input_value() != valor:
            page.wait_for_function("s => { const el = document.querySelector(s); return !!(el && el['htmx-internal-data']"
                                   " && el['htmx-internal-data'].initHash); }", arg=selector)
            with page.expect_response(lambda r: htmx.split("?")[0] in r.url):
                sel.select_option(valor)
            page.wait_for_timeout(300)
        else:
            sel.select_option(valor)
        esperar(ms)

    def subir(selector, ruta, ms=400):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 200)
        loc.set_input_files(str(ruta))
        esperar(ms)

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

    def tarjeta(cuerpo, ms, sup="PROBOSQUE · Programa Estatal de Guardabosques 2026", titulo=""):
        page.set_content(f"<!doctype html><html lang='es'><head><meta charset='utf-8'><style>{CSS_TARJETA}</style></head>"
                         f"<body><div class='barra'><div class='sup'>{sup}</div><h1>{titulo}</h1></div>{cuerpo}</body></html>")
        if RAPIDO:
            foto("tarjeta")
        esperar(ms)

    def tarjeta_hu(clave, ms=None):
        h = MODELO[clave]
        criterios = h["criterios"]
        marca(f"{clave} · {h['titulo']}", RESPONSABLE[clave], UNIDAD[clave])
        crit = "".join(f"<li>{e(c)}</li>" for c in criterios)
        cuerpo = (f"<div class='cuerpo'><div class='historia'>{e(h['texto'])}</div>"
                  f"<h2>Criterio{'s' if len(criterios) > 1 else ''} de aceptación</h2><ol>{crit}</ol></div>"
                  f"<div class='meta'><span class='unidad'>Unidad que la opera en PEG: <b>{e(UNIDAD[clave])}</b></span>"
                  f"<span class='resp'>Responsable de desarrollo: <b>{RESPONSABLE[clave]}</b></span></div>")
        tarjeta(cuerpo, ms or 7000 + 2200 * len(criterios), sup=e(MODULOS[clave[3]]), titulo=f"{clave} · {e(h['titulo'])}")

    def responsable(clave):
        nota(f"Lo opera: <b>{e(UNIDAD[clave])}</b> · desarrolló {clave}: <b>{RESPONSABLE[clave]}</b>.", 2400, clave)

    def tarjeta_ok(clave, evidencias, ms=None):
        h = MODELO[clave]
        criterios = h["criterios"]
        assert len(evidencias) == len(criterios), (clave, len(evidencias), len(criterios))
        items = "".join(f"<li>{e(c)}<span class='ev'>{ev}</span></li>" for c, ev in zip(criterios, evidencias))
        cuerpo = (f"<div class='cuerpo'><h2>Cómo se cumple en PEG</h2><ul class='ok'>{items}</ul></div>"
                  f"<div class='meta'><span>Pruebas automáticas de la historia: {pruebas_de(clave)}</span>"
                  f"<span class='resp'>Responsable de desarrollo: <b>{RESPONSABLE[clave]}</b></span></div>")
        tarjeta(cuerpo, ms or 4600 + 2300 * len(criterios), sup=f"{clave} · {e(h['titulo'])}", titulo="Criterios cumplidos")

    def entrar(usuario, quien):
        page.context.clear_cookies()
        page.goto(f"{base}/entrar/")
        nota(f"Entra <b>{quien}</b> (usuario <code>{usuario}</code>).", 1300)
        escribir("#id_username", usuario, 40)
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

    def ir(ruta, ms=900):
        page.goto(base + ruta)
        page.wait_for_load_state("networkidle")
        esperar(ms)

    def siguiente_paso(texto, ms=900):
        boton = page.locator("[data-prueba=siguiente-paso] a")
        expect(boton).to_contain_text(texto)
        resaltar(boton, 900)
        clic(boton, ms)

    def ver(docs, titulo, pie, sup="Documento que genera el sistema", ms=7500, paginas=1):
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

    def exito(texto=None):
        alerta = page.locator(".alert-success").first
        expect(alerta).to_be_visible()
        if texto:
            expect(alerta).to_contain_text(texto)

    a = type("A", (), dict(page=page, base=base, esperar=esperar, marca=marca, nota=nota, sin_nota=sin_nota,
                           resaltar=resaltar, apuntar=apuntar, clic=clic, escribir=escribir, llenar=llenar, marcar=marcar,
                           elegir=elegir, subir=subir, menu=menu, tarjeta=tarjeta, tarjeta_hu=tarjeta_hu,
                           responsable=responsable, tarjeta_ok=tarjeta_ok, entrar=entrar, bandeja=bandeja,
                           abrir_expediente=abrir_expediente, pestana=pestana, ir=ir, siguiente_paso=siguiente_paso,
                           ver=ver, exito=exito, foto=foto, tmp=tmp_path, contrasena=contrasena))
    try:
        with reloj.en("2026-04-20 09:00") as rel:
            a.rel = rel
            _recorrido(a)
    except _Alto:
        pass
    except Exception:
        SALIDA.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SALIDA / "error.png"), full_page=True)
        (SALIDA / "marcas_parcial.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
        raise
    video = page.video
    ctx.close()
    SALIDA.mkdir(parents=True, exist_ok=True)
    if video:
        shutil.copy(video.path(), SALIDA / "video_crudo.webm")
    (SALIDA / "marcas.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Duración planeada (s):", round(plan["ms"] / 1000), "· marcas:", marcas)


class _Alto(Exception):
    """HASTA=<historia>: se detiene el recorrido al terminar esa historia (para probar por tramos)."""


def _alto(clave):
    if HASTA and HASTA == clave:
        raise _Alto()


def _recorrido(A):
    from nucleo.models import Expediente

    page = A.page
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    llenar, marcar, elegir, subir = A.llenar, A.marcar, A.elegir, A.subir
    entrar, abrir_expediente, pestana, ir = A.entrar, A.abrir_expediente, A.pestana, A.ir
    rel = A.rel
    reg = DATOS / "01_registro"
    comp = DATOS / "complementarios"

    # ======================= Apertura =======================
    A.marca("Presentación")
    A.tarjeta("<div class='cuerpo grande'><p><b>Programa Estatal de Guardabosques (PEG) · todo su trámite en la plataforma</b></p>"
              "<p>Una sola solicitud: el <b>Ejido San Juan Grande</b> (Amecameca) registra a su Guardabosque, "
              "<b>Margarito Sánchez Ruiz</b>, y la solicitud recorre recepción, dictamen, CASPEG, publicación, contrato, "
              "reportes mensuales, pagos y cierre del ejercicio.</p>"
              "<p style='color:#555;font-size:19px'>Los datos y archivos que se capturan son los de "
              "<code>datos_prueba_programas/PEG/</code> (ficticios), en el orden de su guía de llenado. Cada paso ocurre en su "
              "fecha del calendario 2026 con el reloj simulado del sistema.</p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>Prototipo · rama integracion-procesos-3fn</span></div>",
              10000, titulo="PROBOSQUE · Guardabosques 2026")
    filas = [(h, MODELO[h]["titulo"], UNIDAD[h], RESPONSABLE[h]) for h in HISTORIAS]
    tabla = "".join(f"<tr><td><b>{h}</b></td><td>{e(t)}</td><td>{e(u)}</td><td>{r}</td></tr>" for h, t, u, r in filas)
    A.marca("Las historias de PEG en este video")
    A.tarjeta(f"<div class='cuerpo' style='padding-top:12px'><table><tr><th>Historia</th><th>Nombre</th><th>Unidad que la opera</th>"
              f"<th>Desarrolló</th></tr>{tabla}</table><p style='font-size:15px;margin:8px 0 0;color:#444'>No aplican a PEG: "
              "HU-1.3 (polígono y visita), HU-3.4 (planta), HU-4.2 (verificación en campo), HU-5.3 (cheques de PSAHEM) y la "
              "Calculadora (M7). HU-2.4, HU-6.1 y HU-6.2 atienden incidentes que esta solicitud no tiene.</p></div>",
              14000, titulo="Las 14 historias que recorre PEG")

    # ======================= HU-1.1 Registro =======================
    A.tarjeta_hu("HU-1.1")
    entrar("del_amecameca", "el personal de la Delegación Regional Forestal Amecameca")
    A.responsable("HU-1.1")
    nota("El lunes 20 de abril de 2026 el Ejido San Juan Grande llega a la ventanilla de la Delegación.", 2600, "HU-1.1")
    A.menu("Registrar solicitud", 300)
    page.wait_for_url("**/recepcion/registrar/")
    esperar(800)
    nota("<b>1.</b> Programa y ejercicio: <b>Guardabosques 2026</b>. El formulario cambia al formato propio <b>SOLICITUD-PEG</b>.",
         300, "HU-1.1")
    elegir("#id_ejercicio", "Guardabosques", ms=900)
    resaltar(page.locator("#id_ejercicio").locator("xpath=ancestor::div[contains(@class,'tarjeta')][1]"), 2400)
    nota("Solicita el <b>núcleo agrario</b> por conducto de su Comisariado; la modalidad es el apoyo monetario al Guardabosque.",
         300, "HU-1.1")
    elegir("#id_tipo_persona", "[Nn]úcleo agrario", ms=900)
    if page.locator("#id_modalidad").count():
        elegir("#id_modalidad", "[Aa]poyo monetario", ms=700)
    nota("<b>2.</b> Datos generales del Ejido y de su Comisariado (con CURP, obligatoria).", 300, "HU-1.1")
    escribir("#id_solicitante_nombre", "Ejido San Juan Grande")
    escribir("#id_telefono", "5979789012")
    escribir("#id_correo", "guardabosque.sanjuangrande@example.com", 14)
    escribir("#id_representante", "Francisco Javier Nava Ortiz")
    comisariado = [("presidente", "Francisco Javier", "Nava", "Ortiz", "NAOF730614HMCNVR03"),
                   ("secretario", "Teresa", "Mendoza", "Ríos", "MERT790821MMCNDR03"),
                   ("tesorero", "Guillermo", "Paredes", "Salas", "PASG760110HMCRDS00")]
    resaltar(page.locator("[data-prueba=bloque-comisariado]"), 1600)
    for cargo, nombre, ap1, ap2, curp in comisariado:
        escribir(f"input[name=com_{cargo}_nombre]", nombre, 16)
        escribir(f"input[name=com_{cargo}_primer_apellido]", ap1, 16)
        escribir(f"input[name=com_{cargo}_segundo_apellido]", ap2, 16)
        escribir(f"input[name=com_{cargo}_curp]", curp, 12)
    nota("El <b>Guardabosque</b> que designó la Asamblea es la persona beneficiaria: recibe el apoyo monetario.", 300, "HU-1.1")
    resaltar(page.locator("[data-prueba=persona-beneficiaria]"), 1800)
    escribir("#id_beneficiaria_nombre", "Margarito Sánchez Ruiz")
    escribir("#id_beneficiaria_curp", "SARM850415HMCNZR09", 20)
    escribir("#id_beneficiaria_telefono", "5979789012")
    nota("<b>3.</b> Datos del Guardabosque que se cotejan con su CURP: mayoría de edad y criterios g) e i) del puntaje.",
         300, "HU-1.1")
    llenar("input[name=f502_fecha_nacimiento]", "1985-04-15")
    elegir("select[name=f502_sexo]", valor="H", ms=250)
    elegir("select[name=f502_entidad_nacimiento]", valor="MC", ms=250)
    escribir("input[name=f502_dom_cp]", "56900")
    escribir("input[name=f502_dom_calle]", "Calle Bosque 10")
    escribir("input[name=f502_dom_colonia]", "San Juan Grande")
    nota("<b>4.</b> Datos del predio: al elegir el municipio, el sistema confirma que lo atiende esta Delegación y lo marca en el "
         "mapa. PEG no pide superficie ni polígono.", 300, "HU-1.1")
    elegir("#id_municipio", "^Amecameca", ms=1200)
    resaltar(page.locator("#delegacion-municipio"), 2000)
    escribir("#id_nombre_predio", "Ejido San Juan Grande")
    escribir("#id_localidad", "San Juan Grande")
    llenar("#din_vigencia_representacion_inicio", "2024-06-01")
    llenar("#din_vigencia_representacion_fin", "2027-05-31")
    nota("<b>5.</b> Criterios de selección de las reglas (8.1.2): de ellos sale el <b>puntaje</b> con que el CASPEG ordena las "
         "solicitudes.", 300, "HU-1.1")
    for clave in ("indigena", "sin_otro_apoyo", "bosque_agua"):
        marcar(f"#din_peg_criterio_{clave}", 400)
    resaltar(page.locator("[data-prueba=seccion-programa]").last, 2400)

    nota("<b>6.</b> Documentación del programa: cada requisito con su archivo digitalizado, en el orden de la pantalla.", 300,
         "HU-1.1")
    resaltar(page.locator("[data-prueba=bloque-documentos-registro] .alert-info"), 2600)
    hoy = timezone.localdate().isoformat()
    archivos = {re.search(r"PEG-REQ-\d+", f.name).group(0): f for f in sorted(reg.iterdir())
                if f.is_file() and re.search(r"PEG-REQ-\d+", f.name)}
    filas_req = page.locator("#tabla-documentos-registro tbody tr[data-req-clave]")
    for i in range(filas_req.count()):
        fila = filas_req.nth(i)
        rc = fila.get_attribute("data-req-clave")
        estado = fila.locator(f"select[name='doc_estado_{rc}']")
        entrada = fila.locator(f"input[name='doc_archivo_{rc}']")
        archivo = archivos.get(rc)
        opcional = archivo is not None and "_opcional" in archivo.name
        if rc == "PEG-REQ-17" and archivo is not None:
            opcional = False                                # la fotografía del Guardabosque sí se entrega
        if archivo is None or opcional:
            if estado.locator("option[value=no_aplica]").count():
                elegir(f"select[name='doc_estado_{rc}']", valor="no_aplica", ms=150)
            continue
        if estado.input_value() != "entregado":
            elegir(f"select[name='doc_estado_{rc}']", valor="entregado", ms=150)
        if entrada.count():
            subir(entrada, archivo, 250 if i > 2 else 600)
        fecha = fila.locator(f"#fdoc_reg_{rc}")
        if fecha.count():
            llenar(fecha, hoy, 150)
        if rc == "PEG-REQ-17":
            nota("La <b>fotografía del Guardabosque</b> solo se admite en JPG de 160 × 200 px; el navegador lo revisa al elegirla.",
                 300, "HU-1.1")
            resaltar(fila, 2600)
            nota("<b>6.</b> Documentación del programa: cada requisito con su archivo digitalizado.", 0, "HU-1.1")
    nota("Todos los obligatorios adjuntos: con eso se emite el <b>acuse de recepción</b>. Los opcionales que no presentó el Ejido "
         "quedan como «no aplica».", 300, "HU-1.1")
    resaltar(page.locator("#tabla-documentos-registro"), 2600)
    nota("<b>7.</b> Declaratoria bajo protesta de decir verdad y <b>e.firma</b> de la persona servidora pública que recibe "
         "(.cer, .key y contraseña).", 300, "HU-1.1")
    marcar("#id_declaratoria", 500)
    resaltar(page.locator("[data-prueba=firmante-esperado]"), 2400)
    subir("#id_firma_cer", EFIRMA / "certificado_prueba_probosque.cer", 500)
    subir("#id_firma_key", EFIRMA / "llave_privada_prueba_probosque.key", 500)
    page.fill("#id_firma_contrasena", CONTRASENA_EFIRMA)
    esperar(800)
    from pruebas import vista_documentos as vd
    antes = vd.marca()
    nota("Se registra la solicitud.", 900, "HU-1.1")
    with page.expect_response(lambda r: r.url.endswith("/recepcion/registrar/") and r.request.method == "POST"):
        clic(page.locator("[data-prueba=boton-registrar-solicitud]"), 300)
    page.wait_for_load_state("networkidle")
    error = page.locator("[data-prueba=error-registro]")
    if error.count():
        # La e.firma de prueba de datos_prueba_programas se emitió el 04/12/2026: el 20/04/2026 del reloj simulado todavía
        # no está vigente y el sistema la rechaza (validación local del certificado X.509).
        nota("El sistema <b>valida la e.firma</b>: el certificado de prueba se emitió el 4/12/2026 y hoy (20/04/2026) "
             "<b>aún no está vigente</b>. Lo capturado se conserva.", 300, "HU-1.1")
        resaltar(error, 4600)
        nota("La e.firma es opcional: se quitan el certificado y la llave, y el acuse sale con el <b>sello de integridad</b> "
             "del sistema.", 300, "HU-1.1")
        for campo in ("#id_firma_cer", "#id_firma_key"):
            quitar = page.locator(campo).locator("xpath=..").locator("button[aria-label='Quitar archivo']")
            if quitar.count():
                clic(quitar, 400)
            else:
                page.locator(campo).set_input_files([])
        page.fill("#id_firma_contrasena", "")
        page.fill("#id_firma_nombre", "")
        page.fill("#id_firma_rfc", "")
        esperar(600)
        clic(page.locator("[data-prueba=boton-registrar-solicitud]"), 300)
    page.wait_for_url("**/recepcion/expediente/**", timeout=60000)
    folio = re.search(r"/expediente/([^/?]+)/", page.url).group(1)
    A.folio = folio
    esperar(900)
    nota(f"<b>Folio único</b> de la solicitud: <b>{folio}</b> (programa, ejercicio, Delegación y consecutivo).", 300, "HU-1.1")
    resaltar(page.locator("h1").first, 3000)
    nota("Con la documentación completa se emite el <b>acuse de recepción</b>, con el sello de integridad del sistema (HMAC-SHA256).", 300,
         "HU-1.1")
    resaltar(page.locator("[data-prueba=acuse-recepcion]"), 2600)
    A.ver(vd.nuevos(antes), "Acuse de recepción", "El acuse que genera el sistema: folio, fecha y hora de recepción, el Ejido, "
          "su Guardabosque, los documentos recibidos y el sello de integridad.", paginas=2)
    nota("<b>Trazabilidad</b>: cada alta y cambio queda en la base con usuario, fecha, hora y valores.", 300, "HU-1.1")
    pestana("trazabilidad", 700)
    resaltar(page.locator("#tabla-trazabilidad"), 3600)
    A.tarjeta_ok("HU-1.1", [f"En pantalla: el folio {folio}; la base no admite dos folios iguales.",
                            "En pantalla: con los obligatorios adjuntos se emitió el acuse de recepción; la e.firma se validó y se rechazó por no estar vigente en la fecha. Si faltara uno, el "
                            "registro queda sin acuse y sale el aviso de faltantes por correo (en PEG el correo es obligatorio).",
                            TRAZA])
    _alto("HU-1.1")

    # ======================= HU-1.2 Revisión y envío =======================
    rel.ir_a("2026-04-20 12:30")
    A.tarjeta_hu("HU-1.2")
    entrar("del_amecameca", "la Delegación")
    A.responsable("HU-1.2")
    abrir_expediente(folio)
    pestana("requisitos", 700)
    nota("La pestaña <b>Requisitos</b> trae los de PEG para núcleo agrario, cada uno con su numeral de las reglas y el archivo "
         "que se subió al registrar.", 300, "HU-1.2")
    resaltar(page.locator("tbody.req-fila").first.locator("xpath=ancestor::table[1]"), 4200)
    nota("Todos quedaron revisados: entregados con su archivo, o «no aplica» en los condicionales.", 300, "HU-1.2")
    resaltar(page.locator("[data-prueba=panel-envio]"), 3000)
    nota("La Delegación <b>envía el expediente digital a la Dirección de Protección Forestal</b>.", 300, "HU-1.2")
    antes = vd.marca()
    clic(page.locator("[data-prueba=boton-enviar]"), 300)
    page.wait_for_url("**pestana=documentos**")
    esperar(900)
    nota("Queda el acuse del envío con su <b>fecha y hora</b>, y el expediente pasa a «En revisión de la Dirección».", 300, "HU-1.2")
    resaltar(page.locator("#tabla-acuses"), 2800)
    resaltar(page.locator("[data-prueba=estado]"), 1800)
    A.tarjeta_ok("HU-1.2", ["En pantalla: cada requisito de PEG revisado como entregado (con su archivo) o «no aplica».",
                            "En pantalla: el acuse del envío del expediente digital, con fecha y hora; el expediente en la "
                            "Dirección de Protección Forestal.", TRAZA])
    _alto("HU-1.2")

    # ======================= HU-1.4 Validación =======================
    rel.ir_a("2026-04-22 10:00")
    A.tarjeta_hu("HU-1.4")
    entrar("dir_dpf", "la Dirección de Protección Forestal")
    A.responsable("HU-1.4")
    nota("En PEG la Instancia Ejecutora es la <b>Dirección de Protección Forestal</b>: la solicitud llegó a su bandeja.", 300,
         "HU-1.4")
    resaltar(page.locator(f"#tabla-bandeja tr:has-text('{folio}')"), 2600)
    abrir_expediente(folio)
    clic(page.locator("a:has-text('Validar expediente')"), 300)
    page.wait_for_url("**/validar/")
    esperar(800)
    nota("La validación compara cada requisito con la revisión de la Delegación y con las reglas. Un faltante se marcaría con "
         "su observación; aquí todo está completo.", 300, "HU-1.4")
    resaltar(page.locator("#tabla-validacion"), 4200)
    clic(page.locator("button:has-text('Validar expediente')"), 300)
    page.wait_for_url("**pestana=validacion**")
    esperar(900)
    nota("Queda <b>validado</b>, con su constancia, y pasa a dictamen.", 300, "HU-1.4")
    resaltar(page.locator("[data-prueba=estado]"), 2400)
    A.tarjeta_ok("HU-1.4", [f"En pantalla: {folio} validado y en dictamen.",
                            "En la pantalla de validación: cada requisito se puede marcar faltante con su observación "
                            "obligatoria (lo prueban sus pruebas automáticas).",
                            "No aplica a esta solicitud: el Ejido no es refrendo. Las pruebas de la historia lo cubren.", TRAZA])
    _alto("HU-1.4")

    # ======================= HU-2.1 Dictamen técnico =======================
    rel.ir_a("2026-04-27 10:00")
    A.tarjeta_hu("HU-2.1")
    entrar("dir_dpf", "la Dirección de Protección Forestal")
    A.responsable("HU-2.1")
    abrir_expediente(folio)
    pestana("dictamenes", 600)
    nota("En PEG el dictamen se emite dentro de <b>45 días hábiles</b> desde la recepción; la pestaña dice el límite y si va en "
         "plazo.", 300, "HU-2.1")
    resaltar(page.locator("[data-prueba=plazo-dictamen]"), 3200)
    clic(page.locator("a:has-text('Elaborar dictamen técnico')"), 300)
    page.wait_for_url("**/dictamen/tecnico/**")
    esperar(1200)
    nota("La <b>lista de verificación</b> trae los criterios de las reglas del PEG; los de puntaje dicen cuántos puntos valen.",
         300, "HU-2.1")
    tabla_v = page.locator("#tabla-verificacion")
    resaltar(tabla_v, 3000)
    for criterio in tabla_v.locator("tr[data-criterio]").all():
        sel = criterio.locator("select[name^='p-']")
        if sel.count():
            sel.select_option(index=sel.locator("option").count() - 1)
        si = criterio.locator("label[for$='-si']")
        if si.count():
            si.scroll_into_view_if_needed()
            si.hover()
            si.click()
            esperar(200)
    clic(page.locator("#id_resultado_0"), 300)
    escribir("#id_motivo", "Guardabosque mayor de edad, núcleo agrario con superficie forestal y Comisariado vigente; "
                           "cumple los requisitos y criterios de 8.1.2", 10)
    nota("Resultado: <b>factible</b>, con su motivo.", 1200, "HU-2.1")
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar dictamen técnico')"), 300)
    page.wait_for_url("**pestana=dictamenes**")
    esperar(800)
    resaltar(page.locator("[data-prueba=resumen-tecnico]"), 3000)
    A.ver(vd.nuevos(antes), "Dictamen técnico", "El dictamen técnico que expide el sistema como PDF, con folio, resultado, "
          "motivo y firmas; queda adjunto al expediente.")
    nota("El <b>listado preliminar</b> reúne el resultado técnico y jurídico de cada solicitud del programa.", 300, "HU-2.1")
    A.menu("Listado preliminar", 300)
    page.wait_for_url("**/dictamen/listado/**")
    if page.locator("select[name=ejercicio]").count():
        elegir("select[name=ejercicio]", "PEG|Guardabosques", ms=300)
        page.wait_for_load_state("networkidle")
    esperar(800)
    resaltar(page.locator("#tabla-listado"), 3600)
    A.tarjeta_ok("HU-2.1", [f"En pantalla: el dictamen técnico «Factible» de {folio} con su motivo, expedido como PDF (folio "
                            "DT-PEG-) y adjunto al expediente.",
                            "En pantalla: el listado preliminar de Guardabosques con el resultado técnico y jurídico.",
                            "En pantalla: el plazo de 45 días hábiles del PEG, cumplido.", TRAZA])
    _alto("HU-2.1")

    # ======================= HU-2.2 Dictamen jurídico =======================
    rel.ir_a("2026-04-28 10:00")
    A.tarjeta_hu("HU-2.2")
    entrar("juridica", "la Unidad Jurídica")
    A.responsable("HU-2.2")
    abrir_expediente(folio)
    pestana("dictamenes", 400)
    clic(page.locator("a:has-text('Elaborar dictamen jurídico')"), 300)
    page.wait_for_url("**/dictamen/juridico/**")
    esperar(900)
    nota("El <b>cotejo es automático</b>: el Ejido y su Guardabosque contra el Listado de Personas Beneficiarias Incumplidas, y "
         "el predio contra los procedimientos y sanciones.", 300, "HU-2.2")
    resaltar(page.locator("[data-prueba=cotejo]"), 3600)
    nota("Cada documento legal se marca <b>válido</b>, con su observación si hace falta.", 300, "HU-2.2")
    for radio in page.locator("input[type=radio][name^=doc_][value=si]").all():
        radio.scroll_into_view_if_needed()
        radio.check(force=True)
        esperar(120)
    esperar(600)
    if page.locator("#id_tipo_documento").count():
        nota("<b>Legal posesión</b> del núcleo agrario: documento a su nombre, vigente y sin conflicto.", 300, "HU-2.2")
        opciones = page.locator("#id_tipo_documento option").all_inner_texts()
        patron = next((p for p in ("[Cc]arpeta", "[Rr]esoluci", "[Cc]ertificado", "[Aa]cta") if any(re.search(p, o) for o in opciones)),
                      None)
        if patron:
            elegir("#id_tipo_documento", patron, ms=400)
        else:
            elegir("#id_tipo_documento", valor=page.locator("#id_tipo_documento option").nth(1).get_attribute("value"), ms=400)
        if page.locator("#id_numero_documento").count():
            escribir("#id_numero_documento", "RAN-15-SJG-1938")
        if page.locator("#id_titular_documento").count():
            escribir("#id_titular_documento", "Ejido San Juan Grande")
        for campo in ("#id_titular_coincide_0", "#id_sin_conflicto_0"):
            if page.locator(campo).count():
                clic(page.locator(campo), 200)
        if page.locator("#id_superficie_documento_ha").count() and page.locator("#id_superficie_documento_ha").is_visible():
            escribir("#id_superficie_documento_ha", "850")
    clic(page.locator("#id_resultado_0"), 300)
    escribir("#id_motivo", "Documentación legal completa y vigente; Comisariado con representación vigente hasta 2027", 10)
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar dictamen jurídico')"), 300)
    page.wait_for_url("**pestana=dictamenes**")
    esperar(900)
    nota("Dictamen jurídico <b>procedente</b>; con los dos dictámenes el expediente queda «Dictaminada».", 300, "HU-2.2")
    resaltar(page.locator("[data-prueba=resumen-juridico]"), 2800)
    A.ver(vd.nuevos(antes), "Dictamen jurídico", "El dictamen jurídico que expide el sistema como PDF, con el cotejo, el "
          "resultado y las firmas.")
    resaltar(page.locator("[data-prueba=estado]"), 1800)
    A.tarjeta_ok("HU-2.2", [f"En pantalla: el dictamen jurídico «Procedente» de {folio}, expedido como PDF (folio DJ-) y "
                            "adjunto al expediente.",
                            "En pantalla: la legal posesión acreditada del núcleo agrario; si no se acredita, el sistema "
                            "impide «procedente» (pruebas de la historia).",
                            "En pantalla: el cotejo sin coincidencias; con una coincidencia en el Listado o una sanción, se "
                            "impide «procedente».", TRAZA])
    _alto("HU-2.2")

    # ======================= HU-2.3 Sesión del CASPEG =======================
    rel.ir_a("2026-05-14 10:00")
    A.tarjeta_hu("HU-2.3")
    entrar("comite", "la Secretaría Técnica del CASPEG")
    A.responsable("HU-2.3")
    A.menu("Sesiones del Comité", 300)
    page.wait_for_url("**/dictamen/sesiones/**")
    clic(page.locator("a:has-text('Nueva sesión de aprobación')"), 300)
    page.wait_for_url("**/sesiones/nueva/**")
    esperar(600)
    nota("Nueva <b>sesión de aprobación</b> del CASPEG: el Comité se convoca con 5 días hábiles de anticipación.", 300, "HU-2.3")
    if page.locator("#id_ejercicio").count():
        elegir("#id_ejercicio", "PEG|Guardabosques", ms=400)
    llenar("#id_fecha_hora", "2026-05-22T11:00")
    escribir("#id_lugar", "Sala de juntas de PROBOSQUE, Metepec")
    escribir("#id_orden_del_dia", "Quórum\nListado preliminar de Guardabosques\nAprobación de listados\nAutorización de publicación", 10)
    clic(page.locator("button:has-text('Crear sesión')"), 300)
    expect(page.locator("[data-prueba=estado-sesion]")).to_be_visible()
    esperar(800)
    nota("Se adjunta el listado preliminar y se envía la <b>convocatoria</b>, con su acuse de fecha y hora.", 300, "HU-2.3")
    escribir("input[name=nombre]", "Listado preliminar de Guardabosques")
    listado = A.tmp / "listado_preliminar_PEG.pdf"
    from nucleo.demo import pdf_prueba
    exp = Expediente.objects.get(folio=folio)
    listado.write_bytes(pdf_prueba("Listado preliminar de solicitudes factibles del PEG", exp))
    subir("input[name=archivo]", listado)
    antes_sesion = vd.marca()
    clic(page.locator("button:has-text('Agregar documento')"), 600)
    clic(page.locator("button:has-text('Enviar convocatoria')"), 900)
    resaltar(page.locator("[data-prueba=convocatoria]"), 3200)
    nota("La <b>propuesta de listados</b> ordena las factibles por el <b>puntaje de los criterios 8.1.2</b> y asigna $25,550 por "
         "Guardabosque mientras alcance el recurso.", 300, "HU-2.3")
    if page.locator("#id_presupuesto").count():
        escribir("#id_presupuesto", "511000", 40)
    clic(page.locator("button:has-text('Generar propuesta')"), 900)
    resaltar(page.locator("[data-listado=beneficiaria]"), 4200)
    rel.ir_a("2026-05-22 13:30")
    page.reload()
    esperar(800)
    nota("El viernes 22 de mayo sesiona el CASPEG. Se registra el <b>acta</b>: quórum, asistentes, votación y autorización de "
         "publicación.", 300, "HU-2.3")
    marcar("#id_quorum_verificado")
    escribir("#id_asistentes", "Presidencia, Secretaría Técnica y Vocales del CASPEG", 12)
    escribir("#id_votacion", "Aprobado por unanimidad", 16)
    marcar("#id_autoriza_publicacion")
    clic(page.locator("button:has-text('Registrar acta')"), 900)
    expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")
    resaltar(page.locator("[data-prueba=acta]"), 3400)
    A.ver(vd.nuevos(antes_sesion)[:3], "Documentos de la sesión", "La convocatoria con su acuse y el acta de la sesión del "
          "CASPEG que genera el sistema.", sup="Sesión de aprobación del CASPEG")
    nota("Candidatas y personas beneficiarias se consultan en <b>dos vistas</b>: aquí, el Guardabosque aprobado con su monto y "
         "cómo entró.", 300, "HU-2.3")
    ejercicio = exp.ejercicio
    ir(f"/dictamen/beneficiarios/?ejercicio={ejercicio.pk}", 700)
    resaltar(page.locator("table").first, 3800)
    A.tarjeta_ok("HU-2.3", ["En pantalla: la convocatoria del CASPEG con orden del día, documentos y fecha y hora de envío.",
                            "En pantalla: el acta con los listados aprobados (ordenados por puntaje) y la autorización de "
                            "publicación.",
                            "En pantalla: la vista de personas beneficiarias con el Guardabosque, su monto y cómo entró.", TRAZA])
    _alto("HU-2.3")

    _segunda_parte(A, folio)


def _segunda_parte(A, folio):
    """De la publicación al cierre del ejercicio."""
    from nucleo.models import Expediente
    from pruebas import vista_documentos as vd

    page = A.page
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    llenar, marcar, elegir, subir = A.llenar, A.marcar, A.elegir, A.subir
    entrar, abrir_expediente, pestana, ir = A.entrar, A.abrir_expediente, A.pestana, A.ir
    rel = A.rel
    comp = DATOS / "complementarios"
    exp = Expediente.objects.get(folio=folio)

    # ======================= HU-3.1 Publicación y notificación =======================
    rel.ir_a("2026-05-25 10:00")
    A.tarjeta_hu("HU-3.1")
    entrar("dir_dpf", "la Dirección de Protección Forestal")
    A.responsable("HU-3.1")
    nota("La bandeja avisa que hay listados autorizados por el CASPEG <b>por publicar</b>.", 300, "HU-3.1")
    resaltar(page.locator("[data-prueba=panel-por-publicar]"), 2600)
    clic(page.locator("[data-prueba=panel-por-publicar] a").first, 300)
    page.wait_for_url("**/contrato/publicacion/**")
    esperar(800)
    nota("Se <b>publican los listados</b>; el sistema prepara el aviso de resultado para cada persona.", 300, "HU-3.1")
    antes = vd.marca()
    clic(page.locator("button:has-text('Publicar los listados')"), 900)
    resaltar(page.locator("[data-prueba=publicada]"), 2800)
    resaltar(page.locator("[data-prueba=avisos-enviados]"), 2600)
    nota("Cualquier persona consulta los resultados <b>sin iniciar sesión</b>, y busca por folio.", 300, "HU-3.1")
    page.context.clear_cookies()
    page.goto(A.base + "/")
    esperar(600)
    enlace = page.locator("[data-prueba=enlace-resultados]")
    if enlace.count():
        clic(enlace, 700)
    else:
        print("AVISO: sin enlace a resultados en la entrada")
    ver_listados = page.locator("a:has-text('Ver listados')")
    fila_peg = page.locator("tr:has-text('Guardabosques'), li:has-text('Guardabosques'), div.tarjeta:has-text('Guardabosques')")
    if fila_peg.count() and fila_peg.first.locator("a:has-text('Ver listados')").count():
        clic(fila_peg.first.locator("a:has-text('Ver listados')"), 800)
    elif ver_listados.count():
        clic(ver_listados.last, 800)
    if page.locator("#folio").count():
        escribir("#folio", folio, 30)
        clic(page.locator("button:has-text('Buscar')"), 800)
        resaltar(page.locator("tr[data-folio]"), 3000)
    rel.ir_a("2026-05-26 10:00")
    entrar("del_amecameca", "la Delegación")
    nota("La <b>Delegación notifica</b> el resultado al Ejido y a su Guardabosque, y registra cómo y cuándo.", 300, "HU-3.1")
    abrir_expediente(folio)
    A.siguiente_paso("Notificar")
    page.wait_for_url("**/contrato/notificaciones/**")
    esperar(700)
    fila = page.locator("tr[data-tipo=resultados]")
    clic(fila.locator("summary"), 400)
    fila.locator("select").select_option("personal")
    esperar(400)
    escribir(fila.locator("textarea"), "Se entregó al Comisariado y al Guardabosque en la ventanilla de la Delegación.", 10)
    clic(fila.locator("button:has-text('Registrar notificación')"), 900)
    A.exito("Notificación registrada")
    resaltar(page.locator(".alert-success").first, 3000)
    A.ver(vd.nuevos(antes)[:3], "Publicación y aviso de resultado", "El acuse de la publicación de los listados y el aviso de "
          "resultado que genera el sistema.")
    A.tarjeta_ok("HU-3.1", ["En pantalla: los listados autorizados por el CASPEG, publicados con su acuse y consultables sin "
                            "cuenta (el PEG no fija fecha de publicación: se publica después de la aprobación).",
                            "En pantalla: el aviso de resultado con su acuse, la fecha y hora de envío y la de la notificación "
                            "en la Delegación.", TRAZA])
    _alto("HU-3.1")

    # ======================= HU-3.2 Contrato =======================
    rel.ir_a("2026-05-27 10:00")
    A.tarjeta_hu("HU-3.2")
    entrar("dir_dpf", "la Dirección de Protección Forestal")
    A.responsable("HU-3.2")
    abrir_expediente(folio)
    A.siguiente_paso("Elaborar el contrato")
    esperar(600)
    nota("Sin un modelo de contrato <b>validado por la Unidad Jurídica</b> no se elabora: se registra el Contrato de Adhesión del "
         "PEG.", 300, "HU-3.2")
    resaltar(page.locator("[data-prueba=sin-modelo-validado]"), 2600)
    clic(page.locator("[data-prueba=sin-modelo-validado] a:has-text('Modelos de contrato')"), 600)
    elegir("#base_ejercicio", "PEG|Guardabosques", ms=400)
    clic(page.locator("button:has-text('Crear plantilla base')"), 900)
    from contrato import contratos
    texto = contratos.PLANTILLAS_BASE["contrato_adhesion"].replace(contratos.MARCA_BORRADOR, "").strip()
    llenar("#id_texto", texto)
    nota("La Dirección ajusta el texto y guarda la versión; queda <b>por validar</b>.", 300, "HU-3.2")
    clic(page.locator("button:has-text('Guardar versión nueva')"), 900)
    resaltar(page.locator("[data-prueba=estado-version]"), 2000)
    rel.ir_a("2026-05-27 13:00")
    entrar("juridica", "la Unidad Jurídica")
    nota("La Unidad Jurídica <b>valida el modelo</b>.", 300, "HU-3.2")
    clic(page.locator("[data-prueba=panel-modelos-por-validar] a").first, 700)
    marcar("#id_decision_0")
    escribir("#id_observaciones", "Cláusulas conformes con las Reglas de Operación del PEG.", 12)
    clic(page.locator("button:has-text('Registrar la revisión')"), 900)
    resaltar(page.locator("[data-prueba=estado-version]"), 2200)
    rel.ir_a("2026-05-28 10:00")
    entrar("dir_dpf", "la Dirección de Protección Forestal")
    abrir_expediente(folio)
    A.siguiente_paso("Elaborar el contrato")
    nota("Con el modelo validado se <b>elabora el contrato</b> del Guardabosque y se <b>envía a la Delegación</b>.", 300, "HU-3.2")
    antes = vd.marca()
    clic(page.locator("button:has-text('Elaborar el contrato')"), 900)
    resaltar(page.locator("[data-prueba=estado-contrato]"), 2000)
    clic(page.locator("button:has-text('Enviar a la Delegación')"), 900)
    resaltar(page.locator("[data-prueba=envio-contrato]"), 3000)
    A.ver(vd.nuevos(antes)[:2], "Contrato de Adhesión", "El contrato que elabora el sistema sobre el modelo validado, con los "
          "datos del Ejido, del Guardabosque y el monto de $25,550.00 en cuatro ministraciones.", paginas=2)
    A.tarjeta_ok("HU-3.2", [f"En pantalla: el contrato de {folio} elaborado sobre el modelo validado por la Unidad Jurídica.",
                            "En pantalla: la fecha y la hora del envío a la Delegación, con su acuse.", TRAZA])
    _alto("HU-3.2")

    # ======================= HU-3.3 Firma =======================
    rel.ir_a("2026-06-01 11:00")
    A.tarjeta_hu("HU-3.3")
    entrar("del_amecameca", "la Delegación")
    A.responsable("HU-3.3")
    abrir_expediente(folio)
    A.siguiente_paso("Registrar la firma")
    esperar(600)
    nota("El contrato se firma <b>10 días hábiles</b> después de la aprobación del CASPEG; la pantalla dice el vencimiento.", 300,
         "HU-3.3")
    resaltar(page.locator("[data-prueba=fechas-firma]"), 3000)
    nota("Firman el Guardabosque y el Comisariado; se sube el contrato firmado y se verifican firmas y sello.", 300, "HU-3.3")
    escribir("#id_firmante_nombre", "Margarito Sánchez Ruiz")
    subir("#id_archivo", comp / "contrato_firmado_PEG.pdf", 600)
    for caja in page.locator("#form-firma input[type=checkbox][id^=id_v_]").all():
        caja.scroll_into_view_if_needed()
        caja.check()
        esperar(250)
    nota("Formalización propia del PEG: la <b>credencial gratuita del Guardabosque</b>, entregada con su número.", 300, "HU-3.3")
    elementos = page.locator("#form-firma [data-elemento]")
    resaltar(elementos.first, 1800)
    for i in range(elementos.count()):
        el = elementos.nth(i)
        archivo = el.locator("input[type=file]")
        if archivo.count():
            subir(archivo, comp / "credencial_guardabosque_PEG.pdf", 500)
        dato = el.locator("input[type=text]")
        if dato.count():
            escribir(dato, "CRED-PEG-2026-0001", 25)
    A.ver([("Contrato firmado", (comp / "contrato_firmado_PEG.pdf").read_bytes()),
           ("Credencial del Guardabosque", (comp / "credencial_guardabosque_PEG.pdf").read_bytes())],
          "Lo que se recibe en la firma", "Documentos de prueba de datos_prueba_programas/PEG/complementarios: el contrato "
          "firmado por el Guardabosque y el Comisariado, y la credencial entregada.", sup="Documentos de prueba")
    # al volver, el formulario se recarga: se vuelve a llenar sin pausas
    page.fill("#id_firmante_nombre", "Margarito Sánchez Ruiz")
    page.set_input_files("#id_archivo", str(comp / "contrato_firmado_PEG.pdf"))
    for caja in page.locator("#form-firma input[type=checkbox][id^=id_v_]").all():
        caja.check()
    for i in range(elementos.count()):
        el = elementos.nth(i)
        if el.locator("input[type=file]").count():
            el.locator("input[type=file]").set_input_files(str(comp / "credencial_guardabosque_PEG.pdf"))
        if el.locator("input[type=text]").count():
            el.locator("input[type=text]").fill("CRED-PEG-2026-0001")
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar la firma')"), 1000)
    expect(page.locator("[data-prueba=firma-contrato]")).to_contain_text("Contrato firmado")
    nota("<b>Contrato firmado</b> con fecha y hora, dentro del plazo, con la credencial; se crea la cuenta del Guardabosque en "
         "el <b>portal</b>.", 300, "HU-3.3")
    resaltar(page.locator("[data-prueba=firma-contrato]"), 4200)
    A.ver(vd.nuevos(antes)[:2], "Acuse de la firma y alta en el portal", "Lo que genera el sistema: el acuse de la firma del "
          "contrato y el del alta del Guardabosque en el portal, con su código de primer acceso.")
    nota("La Delegación guarda también el <b>estado de cuenta del Guardabosque</b>: es un soporte del pago por depósito.", 300,
         "HU-3.3")
    pestana("pagos", 600)
    subir("#form-comprobante input[type=file]", comp / "comprobante_cuenta_guardabosque_PEG.pdf", 600)
    clic(page.locator("#form-comprobante button[type=submit]"), 900)
    resaltar(page.locator("[data-prueba=comprobante-cuenta]"), 2400)
    A.tarjeta_ok("HU-3.3", ["En pantalla: el contrato firmado el 01/06/2026, dentro de los 10 días hábiles.",
                            "En pantalla: en PEG, la credencial del Guardabosque entregada (CRED-PEG-2026-0001).",
                            "Un contrato sin firma al vencer el plazo queda señalado para liberar el recurso (pruebas de la "
                            "historia).", TRAZA])
    _alto("HU-3.3")

    _ejecucion_y_pago(A, folio)


def _ejecucion_y_pago(A, folio):
    """Reporte de junio, su evaluación y validación, la primera ministración y el acuse del depósito."""
    from dictamen import sesiones
    from dictamen.models import TipoSesion
    from nucleo.models import Expediente
    from pruebas import vista_documentos as vd
    from pruebas.fixtures_m2 import documento_sesion

    page = A.page
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    llenar, marcar, elegir, subir = A.llenar, A.marcar, A.elegir, A.subir
    entrar, abrir_expediente, pestana, ir = A.entrar, A.abrir_expediente, A.pestana, A.ir
    rel = A.rel
    comp = DATOS / "complementarios"
    exp = Expediente.objects.get(folio=folio)
    from pruebas.fixtures_m4 import _codigos
    codigo, _ = _codigos(exp.acuses.get(tipo="alta_portal"))
    curp = exp.beneficiaria.curp

    # La Secretaría Técnica convoca con anticipación la sesión de seguimiento del CASPEG que validará la evaluación de junio.
    rel.ir_a("2026-06-26 10:00")
    usuarios = {u: _usuario(u) for u in ("comite",)}
    s = sesiones.crear_sesion(usuarios["comite"], exp.ejercicio, TipoSesion.SEGUIMIENTO,
                              timezone.make_aware(timezone.datetime(2026, 7, 8, 11, 0)), "Sala de juntas de PROBOSQUE, Metepec",
                              "Quórum\nValidación de la evaluación de reportes de junio")
    sesiones.agregar_documento(usuarios["comite"], s, documento_sesion(), "Evaluación de reportes de junio")
    sesiones.enviar_convocatoria(usuarios["comite"], s)

    # ======================= HU-4.1 Reporte por el portal =======================
    rel.ir_a("2026-07-01 10:00")
    A.tarjeta_hu("HU-4.1")
    page.context.clear_cookies()
    ir("/portal/entrar/", 600)
    A.responsable("HU-4.1")
    nota("El 1 de julio el Guardabosque entra al <b>portal</b> por primera vez con su CURP y el código de un solo uso del acuse "
         "de alta.", 300, "HU-4.1")
    clic(page.locator("a:has-text('Primer acceso')"), 600)
    escribir("#curp", curp, 30)
    escribir("#codigo", codigo, 50)
    page.fill("#contrasena", CONTRASENA_PORTAL)
    page.fill("#confirmacion", CONTRASENA_PORTAL)
    esperar(700)
    clic(page.locator("button[type=submit]"), 900)
    expect(page.locator("[data-prueba=mis-expedientes]")).to_contain_text(folio)
    nota("Solo ve <b>su</b> expediente.", 300, "HU-4.1")
    resaltar(page.locator("[data-prueba=mis-expedientes]"), 2400)
    clic(page.locator(f"a:has-text('{folio}')"), 900)
    A.ver([("Reporte mensual de junio", (DATOS / "02_reporte_mensual_por_el_portal" / "reporte_mensual_junio_PEG.pdf").read_bytes())],
          "El reporte de junio del Guardabosque", "Documento de prueba de datos_prueba_programas/PEG/02_reporte_mensual_por_el_portal: "
          "recorridos, actividades de protección y novedades del mes.", sup="Documento de prueba")
    nota("Envía su <b>reporte mensual de junio</b>, el primer mes desde la firma del contrato.", 300, "HU-4.1")
    elegir("#form-envio-portal #id_tipo", valor="reporte_mensual", ms=400)
    elegir("#form-envio-portal #id_periodo", valor="2026-06", ms=400)
    subir("#form-envio-portal input[type=file]", DATOS / "02_reporte_mensual_por_el_portal" / "reporte_mensual_junio_PEG.pdf", 600)
    antes = vd.marca()
    clic(page.locator("#form-envio-portal button[type=submit]"), 900)
    A.exito("Envío registrado")
    nota("Cada envío deja su <b>acuse con la fecha y la hora</b>.", 300, "HU-4.1")
    resaltar(page.locator("[data-prueba=lista-envios]"), 3200)
    A.ver(vd.nuevos(antes)[:2], "Acuse del envío por el portal", "El acuse que genera el sistema al recibir el reporte de junio, "
          "con la fecha y la hora.")
    if page.locator("button:has-text('Salir')").count():
        clic(page.locator("button:has-text('Salir')"), 600)
    _alto("HU-4.1a")

    # ======================= HU-4.3 Evaluación de reportes =======================
    rel.ir_a("2026-07-02 10:00")
    A.tarjeta_hu("HU-4.3")
    entrar("del_amecameca", "la Delegación")
    A.responsable("HU-4.3")
    nota("La bandeja de la Delegación tiene el reporte recibido por el portal, <b>por revisar</b>.", 300, "HU-4.3")
    panel = page.locator("[data-prueba=panel-reportes-por-revisar]")
    resaltar(panel, 2600)
    clic(panel.locator("a").first, 700)
    page.wait_for_url("**/ejecucion/reportes/**")
    esperar(700)
    nota("Los supuestos que las reglas no dicen (qué meses cubre cada ministración) se dicen en pantalla.", 300, "HU-4.3")
    resaltar(page.locator("[data-prueba=supuestos]"), 3000)
    nota("La Delegación <b>revisa</b> el reporte: revisado, con observaciones o devuelto para corregir.", 300, "HU-4.3")
    form = page.locator("[data-prueba=form-revision]").first
    form.locator("select").select_option("revisado")
    esperar(500)
    clic(form.locator("button"), 900)
    A.exito("revisado")
    rel.ir_a("2026-07-03 11:00")
    entrar("dir_dpf", "la Dirección de Protección Forestal")
    nota("La Dirección de Protección Forestal evalúa <b>por Guardabosque y por periodo</b>.", 300, "HU-4.3")
    panel = page.locator("[data-prueba=panel-evaluaciones-por-hacer]")
    resaltar(panel, 2400)
    clic(panel.locator("a", has_text="Junio").first, 700)
    page.wait_for_url("**periodo=2026-06**")
    esperar(700)
    fila = page.locator(f"tr[data-prueba=fila-guardabosque][data-folio='{folio}']")
    resaltar(page.locator("[data-prueba=tabla-periodo]"), 3200)
    nota("Un Guardabosque que no enviara su reporte quedaría como <b>«no entregó»</b>, señalado para el seguimiento. Margarito "
         "<b>cumple</b>.", 300, "HU-4.3")
    fila.locator("select").select_option("cumple")
    esperar(500)
    clic(fila.locator("button:has-text('Guardar la evaluación')"), 900)
    A.exito("cumple")
    nota("La evaluación del periodo se <b>envía al CASPEG</b> con su acuse.", 300, "HU-4.3")
    antes = vd.marca()
    clic(page.locator("[data-prueba=enviar-al-caspeg] button"), 900)
    resaltar(page.locator("[data-prueba=enviados-al-caspeg]"), 3200)
    A.ver(vd.nuevos(antes)[:2], "Evaluación enviada al CASPEG", "El acuse que genera el sistema al enviar la evaluación de "
          "junio, con quién cumplió, quién no y quién no entregó.")
    rel.ir_a("2026-07-08 12:30")
    entrar("comite", "la Secretaría Técnica del CASPEG")
    nota("En su <b>sesión de seguimiento</b> del 8 de julio, el CASPEG <b>valida</b> la evaluación con un acuerdo; sin esa "
         "validación no se paga.", 300, "HU-4.3")
    ir(f"/dictamen/sesiones/{s.pk}/", 800)
    page.locator("#form-acuerdo").scroll_into_view_if_needed() if page.locator("#form-acuerdo").count() else None
    elegir("#id_tipo", valor="validacion_reportes", ms=500)
    escribir("#id_descripcion", "Se valida la evaluación de los reportes mensuales de junio.", 12)
    page.select_option("#id_expedientes", [str(exp.pk)])
    esperar(400)
    llenar("#id_periodo", "2026-06")
    clic(page.locator("button:has-text('Registrar acuerdo')"), 900)
    resaltar(page.locator("#tabla-acuerdos"), 3200)
    rel.ir_a("2026-07-08 13:00")
    entrar("dir_dpf", "la Dirección de Protección Forestal")
    ir(f"/recepcion/expediente/{folio}/?pestana=ejecucion", 700)
    nota("El expediente muestra el <b>historial por periodo</b>: reporte, revisión, evaluación y validación del CASPEG.", 300,
         "HU-4.3")
    resaltar(page.locator("[data-prueba=historial-reportes]"), 3600)
    A.tarjeta_ok("HU-4.3", ["En pantalla: la evaluación de junio de Margarito Sánchez Ruiz («cumple»), enviada al CASPEG y "
                            "validada por su acuerdo.",
                            "En pantalla: la tabla del periodo distingue «no entregó»; en el ejercicio, quien no entrega queda "
                            "señalado para el seguimiento de incumplimientos (HU-6.2).", TRAZA])
    _alto("HU-4.3")

    # ======================= HU-5.1 Solicitud de pago =======================
    rel.ir_a("2026-07-09 10:00")
    A.tarjeta_hu("HU-5.1")
    entrar("dir_dpf", "la Dirección de Protección Forestal")
    A.responsable("HU-5.1")
    abrir_expediente(folio)
    A.siguiente_paso("Solicitar la ministración 1")
    esperar(600)
    nota("La <b>ministración 1</b> (25 %: $6,387.50) con todos sus soportes: contrato firmado, estado de cuenta y la evaluación de "
         "junio validada por el CASPEG. En PEG no hay oficio de la Delegación.", 300, "HU-5.1")
    resaltar(page.locator("[data-prueba=solicitud-m1]"), 4600)
    antes = vd.marca()
    clic(page.locator("[data-prueba=form-envio-m1] button"), 900)
    resaltar(page.locator("[data-prueba=envio-solicitud]"), 3000)
    A.ver(vd.nuevos(antes)[:2], "Solicitud de pago", "La solicitud de la ministración 1 que genera el sistema, con sus soportes y "
          "la fecha y hora del envío a Administración y Finanzas.")
    A.tarjeta_ok("HU-5.1", ["En pantalla: los soportes de la ministración 1 completos, incluida la evaluación de reportes "
                            "validada por el CASPEG.",
                            "En pantalla: enviada a Administración y Finanzas con su fecha y hora.", TRAZA])
    _alto("HU-5.1")

    # ======================= HU-5.2 Pago =======================
    rel.ir_a("2026-07-10 10:00")
    A.tarjeta_hu("HU-5.2")
    entrar("finanzas", "Administración y Finanzas")
    A.responsable("HU-5.2")
    nota("La solicitud llegó a su bandeja, <b>por revisar</b>.", 300, "HU-5.2")
    resaltar(page.locator("[data-prueba=panel-por-revisar]"), 2400)
    abrir_expediente(folio)
    A.siguiente_paso("Revisar la solicitud de pago de la ministración 1")
    nota("Revisa los soportes y la <b>acepta</b>; en PEG el apoyo se paga por <b>depósito</b> a la cuenta del Guardabosque.", 300,
         "HU-5.2")
    clic(page.locator("[data-prueba=form-revision-m1] button:has-text('Aceptar')"), 900)
    pago = page.locator("[data-prueba=form-pago-m1]")
    expect(pago).to_be_visible()
    escribir(pago.locator("input[name=referencia]"), "DEP-PEG-2026-0001", 30)
    llenar(pago.locator("input[name=fecha_pago]"), "2026-07-10")
    antes = vd.marca()
    clic(pago.locator("button:has-text('Registrar el pago')"), 900)
    expect(page.locator("[data-prueba=pago-m1]")).to_contain_text("Pagada")
    resaltar(page.locator("[data-prueba=pago-m1]"), 3400)
    A.ver(vd.nuevos(antes)[:2], "Pago de la ministración 1", "El acuse del pago que genera el sistema: referencia del depósito, "
          "importe y fecha, asociado a su solicitud.")
    rel.ir_a("2026-07-14 10:00")
    entrar("del_amecameca", "la Delegación")
    nota("La Delegación recaba el <b>acuse de recibo del depósito</b> firmado por el Guardabosque y lo registra en ventanilla "
         "(una entrega en persona tiene el mismo registro que el portal, HU-4.1).", 300, "HU-5.2")
    ir(f"/recepcion/expediente/{folio}/?pestana=ejecucion", 700)
    form = page.locator("#form-entrega")
    tipos = form.locator("#id_tipo option").evaluate_all("os => os.map(o => o.value)")
    tipo = next((t for t in tipos if "acuse" in t or "deposito" in t), None)
    if tipo:
        elegir("#form-entrega #id_tipo", valor=tipo, ms=400)
        if form.locator("#id_periodo").count():
            opciones = form.locator("#id_periodo option").evaluate_all("os => os.map(o => o.value)")
            if "2026-06" in opciones:
                elegir("#form-entrega #id_periodo", valor="2026-06", ms=300)
        if form.locator("#id_ministracion").count():
            llenar("#form-entrega #id_ministracion", "1")
        if form.locator("#id_fecha_hecho").count():
            llenar("#form-entrega #id_fecha_hecho", "2026-07-10")
        subir("#form-entrega input[type=file]", comp / "acuse_deposito_ministracion_1_PEG.pdf", 500)
        escribir("#form-entrega #id_persona_entrega", "Margarito Sánchez Ruiz", 20)
        antes = vd.marca()
        clic(page.locator("#form-entrega button[type=submit]"), 900)
        A.foto("acuse_deposito")
        resaltar(page.locator("[data-prueba=comprobaciones] tr[data-medio=ventanilla]"), 3400)
        A.ver([("Acuse de recibo del depósito", (comp / "acuse_deposito_ministracion_1_PEG.pdf").read_bytes())]
              + vd.nuevos(antes)[:1], "Acuse de recibo del depósito",
              "El acuse firmado por el Guardabosque (documento de prueba) y el acuse de recepción en ventanilla que genera el "
              "sistema.")
    else:
        print("AVISO: el formulario de entrega en ventanilla no tiene el acuse de depósito:", tipos)
    A.tarjeta_ok("HU-5.2", ["En pantalla: el pago de la ministración 1 por depósito (DEP-PEG-2026-0001), asociado a su "
                            "solicitud, con la fecha del pago.",
                            "No aplica a PEG: la remisión a la Fiduciaria es solo de PSAHEM.", TRAZA])
    _alto("HU-5.2")

    _resto_del_ejercicio(A, folio)


def _usuario(nombre):
    from nucleo.models import Usuario

    return Usuario.objects.get(username=nombre)


def _resto_del_ejercicio(A, folio):
    """Julio a diciembre con los servicios del sistema (el mismo ciclo que se vio), y el cierre del ejercicio por la interfaz."""
    from datetime import date

    from ejecucion import comprobaciones, reportes
    from nucleo.models import Expediente
    from pagos import pagos, solicitudes
    from pruebas import vista_documentos as vd
    from pruebas.fixtures_m5 import validar_reportes

    page = A.page
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    entrar, abrir_expediente, pestana, ir = A.entrar, A.abrir_expediente, A.pestana, A.ir
    rel = A.rel
    exp = Expediente.objects.get(folio=folio)
    usuarios = {u: _usuario(u) for u in ("comite", "dir_dpf", "finanzas", "del_amecameca", "juridica")}

    resumen = []
    for n in (2, 3, 4):
        claves = [p["clave"] for p in reportes.periodos_de_ministracion(exp, n)]
        # Reportes, revisión, evaluación y validación del CASPEG: validar_reportes los registra el día siguiente al fin del
        # último periodo (en su propio bloque de reloj); la solicitud y el pago van dos días después de ese fin.
        validar_reportes(usuarios, exp, ministracion=n)
        fin = max(date.fromisoformat(p["fin"]) for p in comprobaciones.periodos(exp) if p["clave"] in claves)
        rel.ir_a(f"{fin + timedelta(days=2)} 10:00")
        solicitudes.enviar_solicitud(usuarios["dir_dpf"], exp, n)
        sol = exp.solicitudes_pago.get(ministracion=n)
        pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")
        sol.refresh_from_db()
        rel.avanzar(days=1)
        pagos.registrar_pago(usuarios["finanzas"], sol, f"DEP-PEG-2026-000{n}", timezone.localdate())
        exp.refresh_from_db()
        resumen.append((n, claves, sol.importe, timezone.localdate()))
    A.marca("Julio a diciembre: el mismo ciclo")
    filas = "".join(f"<tr><td><b>Ministración {n}</b></td><td>{', '.join(claves)}</td><td>${imp:,.2f}</td>"
                    f"<td>{fecha:%d/%m/%Y}</td></tr>" for n, claves, imp, fecha in resumen)
    A.tarjeta("<div class='cuerpo'><p class='grande' style='margin-top:0'>Cada mes se repite lo que se vio con junio: el "
              "Guardabosque entrega su reporte, la Delegación lo revisa, la Dirección de Protección Forestal lo evalúa y el CASPEG "
              "valida la evaluación; con eso se solicita y se paga la ministración que cubre esos meses.</p>"
              f"<table><tr><th>Ministración</th><th>Periodos que cubre</th><th>Importe</th><th>Pagada el</th></tr>{filas}</table>"
              "<p style='font-size:16px;color:#444'>Para no alargar el video, estos meses se registran con los mismos servicios "
              "del sistema que usan los recorridos automáticos. La correspondencia de meses por ministración es un supuesto "
              "configurable (las reglas no la dicen).</p></div>", 15000, titulo="Julio a diciembre: el mismo ciclo")
    _alto("resto")

    # ======================= HU-6.3 Cierre del ejercicio =======================
    rel.ir_a("2027-01-11 10:00")
    A.tarjeta_hu("HU-6.3")
    entrar("dir_dpf", "la Dirección de Protección Forestal")
    A.responsable("HU-6.3")
    nota("Terminado el ejercicio 2026, la Dirección de Protección Forestal hace el <b>cierre</b> del programa.", 300, "HU-6.3")
    A.menu("Cierre del ejercicio", 900)
    resaltar(page.locator("[data-prueba=ejercicios-cierre]"), 2400)
    clic(page.locator("[data-programa=PEG] a.btn").first, 900)
    nota("Los <b>resultados finales</b>: aprobado, pagado en cuatro ministraciones, reintegrado y liberado; las diferencias se "
         "señalan. El de Margarito cuadra.", 300, "HU-6.3")
    resaltar(page.locator("[data-prueba=resultados-finales]"), 4600)
    antes = vd.marca()
    clic(page.locator("[data-prueba=cerrar-listos]"), 1000)
    nota("Se cierran los que cuadran, se <b>publica el padrón</b> y se <b>envía el informe anual</b> al CASPEG con fecha y hora.",
         300, "HU-6.3")
    clic(page.locator("[data-prueba=publicar-padron]"), 1000)
    clic(page.locator("[data-prueba=enviar-informe]"), 1000)
    resaltar(page.locator("[data-prueba=informe-enviado]"), 3000)
    A.ver(vd.nuevos(antes)[:3], "Cierre, padrón e informe anual", "Lo que genera el sistema al cerrar: el acuse del cierre del "
          "expediente, el de la publicación del padrón y el informe anual que se envía al CASPEG.")
    page.context.clear_cookies()
    ir("/padron/", 700)
    nota("Cualquier persona consulta el padrón <b>sin iniciar sesión</b>: en PEG muestra el núcleo agrario; nunca CURP, "
         "domicilio ni cuentas.", 300, "HU-6.3")
    ver_padron = page.locator("[data-programa=PEG] a:has-text('Ver el padrón'), a:has-text('Ver el padrón')")
    clic(ver_padron.first, 900)
    if page.locator("select[name=ejercicio], select[name=programa]").count():
        pass
    resaltar(page.locator("[data-prueba=padron-filas]"), 3600)
    entrar("dir_dpf", "la Dirección de Protección Forestal")
    ir(f"/recepcion/expediente/{folio}/?pestana=bitacora", 800)
    nota(f"La <b>bitácora</b> de {folio} cuenta toda la historia: de «Solicitud recibida» a «Ejercicio cerrado», con quién y "
         "cuándo.", 300, "HU-6.3")
    resaltar(page.locator("#tabla-bitacora"), 4600)
    A.tarjeta_ok("HU-6.3", [f"En pantalla: los resultados finales de Guardabosques 2026; {folio} cuadra ($25,550.00 aprobado y "
                            "pagado) y queda cerrado.",
                            "En pantalla: el padrón publicado, consultado sin cuenta.",
                            "En pantalla: el informe anual enviado al CASPEG, con la fecha y la hora.", TRAZA])
    _alto("HU-6.3")

    # ======================= Cierre del video =======================
    A.marca("Resumen")
    A.tarjeta("<div class='cuerpo'><ul class='grande'>"
              f"<li>Una solicitud de PEG ({folio}) recorrió <b>14 historias</b>, de la ventanilla al padrón publicado.</li>"
              "<li>Lo propio del PEG: formato SOLICITUD-PEG, núcleo agrario con Comisariado, Guardabosque con fotografía, "
              "puntaje 8.1.2, CASPEG, credencial, reportes mensuales evaluados y pago por depósito en cuatro ministraciones.</li>"
              "<li>Cada paso dejó <b>acuse</b>, fecha y hora, y quedó en la <b>trazabilidad</b> y la bitácora.</li></ul>"
              "<p style='font-size:22px;margin-top:24px'><b>Gracias.</b></p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>Datos de prueba ficticios</span></div>",
              11000, titulo="Guardabosques 2026 · resumen")
