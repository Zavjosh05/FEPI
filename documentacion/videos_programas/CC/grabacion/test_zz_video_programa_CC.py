"""Graba el video del programa Capturando Carbono (CC) con todo su trámite (W-45). No es una prueba del proyecto: se copia
a pruebas/e2e/ solo mientras se graba.

Una sola solicitud de CC recorre, por la interfaz y con un cambio de usuario en cada relevo, todas las etapas que aplican al
programa: registro en la ventanilla con los datos y archivos de datos_prueba_programas/CC/ (en el orden de su
GUIA_DE_LLENADO_CC.pdf y datos_captura.json) y el acuse firmado con la e.firma de prueba; ubicación con el terreno declarado,
la visita técnica y el polígono levantado; envío a la Dirección y validación; dictámenes técnico y jurídico; sesión de
aprobación del Comité; publicación y notificación; modelo y elaboración del contrato; firma; oficio, cuenta y primera
ministración; aviso de término por el portal e Informe Final en la ventanilla; revisión satelital y verificación en campo;
segunda ministración; cierre del expediente, padrón e informe anual; y al final la bitácora y la trazabilidad.

Cada historia tiene su tarjeta (texto y criterios de especificacion/modelo.json, la unidad que la opera y su responsable
de desarrollo) y subtítulos que explican lo que se ve. Cada paso ocurre en su fecha del calendario de la Convocatoria 2026
con el reloj simulado (nucleo.reloj): registro el 3 de marzo, Comité el 7 de julio, cierre a fin de noviembre.

e.firma: el par de prueba de datos_prueba_programas/firma_electronica/ vale desde el 4-dic-2026 y con el reloj en marzo se
rechazaría por «certificado no vigente». Como en los demás videos de programa, se genera en la corrida un par con la misma
identidad y contraseña (Laura Mendoza Ruiz, RFC y CURP de del_amecameca) vigente desde enero de 2026, emitido por una AC de
prueba de la grabación que se agrega a las AC de confianza solo en esta corrida (settings.EFIRMA_AC_DIR). No toca el
sistema ni sus datos.

Con RAPIDO=1 las esperas se acortan, no se graba y se toma una captura de cada resaltado (sirve para revisar el recorrido).
"""
import html
import json
import os
import re
import shutil
import time
from datetime import datetime, timezone as dt_timezone
from pathlib import Path

import pytest
from playwright.sync_api import expect

expect.set_options(timeout=20000)   # los PDF verdaderos tardan con varias grabaciones a la vez
pytestmark = [pytest.mark.navegador, pytest.mark.timeout(5400)]  # la grabación pasa del límite de 300 s de pytest.ini

APP = Path(__file__).resolve().parents[2]
SALIDA = Path("/video/salida")
DATOS = Path("/datos_prueba")                 # datos_prueba_programas/ montado en solo lectura
CC = DATOS / "CC"
ANCHO, ALTO = 1280, 720
VERDE = "#1e4d2b"
RAPIDO = os.environ.get("RAPIDO") == "1"
HASTA = os.environ.get("HASTA", "")           # para revisar: corta el recorrido al llegar a esa historia (p. ej. HU-2.3)

ESPEC = json.loads((APP / "especificacion" / "modelo.json").read_text(encoding="utf-8"))
MODELO = {h["id"]: h for h in ESPEC["historias"]}
MODULOS = {"1": "Módulo 1 · Recepción y expediente", "2": "Módulo 2 · Dictamen y Comité",
           "3": "Módulo 3 · Publicación y contrato", "4": "Módulo 4 · Ejecución y verificación", "5": "Módulo 5 · Pagos",
           "6": "Módulo 6 · Seguimiento y cierre"}
# Unidad de PROBOSQUE que opera cada historia en CC (reglas/CC.json: instancias y mecánica operativa).
UNIDAD = {
    "HU-1.1": "Delegación Regional Forestal Amecameca (ventanilla)",
    "HU-1.3": "Delegación Regional Forestal Amecameca (personal técnico)",
    "HU-1.2": "Delegación Regional Forestal Amecameca",
    "HU-1.4": "Dirección de Restauración y Fomento Forestal (área técnica de CC)",
    "HU-2.1": "Dirección de Restauración y Fomento Forestal (área técnica de CC)",
    "HU-2.2": "Unidad Jurídica",
    "HU-2.3": "Comité de Admisión y Seguimiento de CC (Secretaría Técnica)",
    "HU-3.1": "Dirección de Restauración y Fomento Forestal (publica) y Delegación (notifica)",
    "HU-3.2": "Dirección de Restauración y Fomento Forestal, con el modelo validado por la Unidad Jurídica",
    "HU-3.3": "Delegación Regional Forestal Amecameca",
    "HU-5.1": "Dirección de Restauración y Fomento Forestal, con el oficio y la cuenta de la Delegación",
    "HU-5.2": "Dirección de Administración, Finanzas y de Gestión Documental",
    "HU-4.1": "Persona beneficiaria (portal) y Delegación (ventanilla)",
    "HU-4.2": "Delegación Regional Forestal Amecameca",
    "HU-6.3": "Dirección de Restauración y Fomento Forestal, con el informe al Comité",
}
# Responsables de desarrollo de cada historia (índices de los videos de los sprints).
RESPONSABLE = {"HU-1.1": "Omar", "HU-1.2": "Omar", "HU-1.3": "Omar", "HU-1.4": "Omar", "HU-3.3": "Omar", "HU-3.4": "Omar",
               "HU-4.1": "Omar", "HU-4.2": "Omar", "HU-5.1": "Omar",
               "HU-2.1": "Cin", "HU-2.2": "Cin", "HU-3.2": "Cin", "HU-4.3": "Cin", "HU-5.2": "Cin", "HU-5.3": "Cin",
               "HU-6.2": "Cin", "HU-7.5": "Cin",
               "HU-2.3": "Joshua", "HU-3.1": "Joshua", "HU-6.3": "Joshua",
               "HU-2.4": "Angel", "HU-6.1": "Angel", "HU-7.1": "Angel", "HU-7.2": "Angel", "HU-7.3": "Angel", "HU-7.4": "Angel"}
# Criterios que no se dan en un trámite de CC (son de otro programa o de un refrendo).
NO_APLICA = re.compile(r"^En (PEG|MFS|PSAHEM|un refrendo)\b")
ORDEN = ["HU-1.1", "HU-1.3", "HU-1.2", "HU-1.4", "HU-2.1", "HU-2.2", "HU-2.3", "HU-3.1", "HU-3.2", "HU-3.3", "HU-5.1",
         "HU-5.2", "HU-4.1", "HU-4.2", "HU-6.3"]

INIT = r"""
(() => {
  const css = `#vid-nota{position:fixed;left:50%;transform:translateX(-50%);bottom:16px;width:max-content;max-width:1180px;
    background:rgba(16,36,22,.93);color:#fff;font:600 20px/1.38 'DejaVu Sans',sans-serif;padding:11px 22px;border-radius:10px;
    z-index:2147483646;box-shadow:0 4px 18px rgba(0,0,0,.35);display:none;text-align:left}
    #vid-nota b.hu{background:#f0a020;color:#1b1b1b;border-radius:6px;padding:1px 8px;margin-right:10px;font-size:16px}
    #vid-nota .fecha{display:inline-block;background:#dfe9e1;color:#14361f;border-radius:6px;padding:0 7px;margin-right:9px;font-size:15px}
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

# Cierra los avisos flotantes (P-48) que tapan el elemento que se va a resaltar (los de éxito se quedan 10 s).
CERRAR_AVISOS_ENCIMA = """el => { const r = el.getBoundingClientRect();
  document.querySelectorAll('#mensajes .alert').forEach(a => { const s = a.getBoundingClientRect();
    if (s.left < r.right && s.right > r.left && s.top < r.bottom && s.bottom > r.top) {
      const b = a.querySelector('.btn-close'); if (b) b.click(); else a.remove(); } }); }"""

CSS_TARJETA = f"""
* {{ box-sizing: border-box; }}
body {{ margin: 0; width: {ANCHO}px; height: {ALTO}px; font-family: 'DejaVu Sans', sans-serif; color: #1c1c1c;
       background: #f3f5f2; overflow: hidden; }}
.barra {{ background: {VERDE}; color: #fff; padding: 20px 46px 16px; }}
.barra .sup {{ font-size: 15px; letter-spacing: .08em; text-transform: uppercase; opacity: .8; }}
.barra h1 {{ margin: 6px 0 0; font-size: 32px; }}
.cuerpo {{ padding: 20px 46px; }}
.historia {{ font-size: 20px; line-height: 1.4; background: #fff; border-left: 6px solid {VERDE}; padding: 13px 20px;
            border-radius: 6px; margin-bottom: 14px; }}
h2 {{ font-size: 17px; color: {VERDE}; margin: 0 0 7px; text-transform: uppercase; letter-spacing: .05em; }}
ol, ul {{ margin: 0; padding-left: 26px; font-size: 17px; line-height: 1.36; }}
li {{ margin-bottom: 5px; }}
li.na {{ color: #8a8a8a; }}
li.na .chip {{ margin-left: 6px; }}
.meta {{ position: absolute; bottom: 14px; left: 46px; right: 46px; font-size: 16px; color: #333; display: grid;
        grid-template-columns: 1fr auto; gap: 4px 24px; border-top: 1px solid #cdd6cd; padding-top: 9px; }}
.meta .u {{ color: #1c1c1c; }}
.meta .r {{ text-align: right; }}
table {{ border-collapse: collapse; width: 100%; font-size: 15px; background: #fff; }}
th {{ background: {VERDE}; color: #fff; text-align: left; padding: 6px 9px; }}
td {{ border-bottom: 1px solid #dde3dd; padding: 4px 9px; }}
.chip {{ display: inline-block; padding: 1px 9px; border-radius: 12px; font-size: 13px; font-weight: bold; }}
.si {{ background: #d4ecd9; color: #14532d; }} .no {{ background: #eceae4; color: #666; }}
.grande {{ font-size: 22px; line-height: 1.5; }}
.img {{ position: absolute; top: 92px; left: 0; right: 0; bottom: 66px; display: flex; align-items: center; justify-content: center; }}
.img img {{ max-width: 1180px; max-height: 100%; border: 1px solid #ccd; box-shadow: 0 4px 16px rgba(0,0,0,.18); }}
.pie {{ position: absolute; bottom: 16px; left: 46px; right: 46px; font-size: 18px; text-align: center; color: #222; }}
"""


def e(t):
    return html.escape(str(t))


def _captura_registro():
    """Los campos del registro de datos_captura.json, en el orden de la pantalla: [(sección, campo)]."""
    datos = json.loads((CC / "datos_captura.json").read_text(encoding="utf-8"))
    return [(s["seccion"], c) for s in datos["registro"] for c in s["campos"]]


class _Enero2026(datetime):
    """Fecha de emisión del par e.firma de la grabación (ver ``_efirma_de_grabacion``)."""

    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 1, 5, 9, 0, tzinfo=dt_timezone.utc)


def _efirma_de_grabacion(tmp_path, settings, monkeypatch):
    """Par e.firma de la servidora pública de la ventanilla (Laura Mendoza Ruiz) vigente en 2026, con su AC de prueba
    agregada a las AC de confianza solo en esta corrida (ver el encabezado). Devuelve las rutas (.cer, .key)."""
    from nucleo import firma_electronica as fe

    with monkeypatch.context() as m:
        m.setattr(fe, "datetime", _Enero2026)
        ac_cert, ac_key, ac_der = fe.generar_ac_prueba("AC DE PRUEBA PROBOSQUE EDOMEX GRABACION", dias_vigencia=1500)
        cer, key, _ = fe.generar_efirma_prueba("LAURA MENDOZA RUIZ", rfc="MERL820418AB1", curp="MERL820418MMCNDR03",
                                               contrasena="Probosque2026", dias_vigencia=900, ac_cert=ac_cert, ac_key=ac_key)
    ac_dir = tmp_path / "ac_prueba_grabacion"
    ac_dir.mkdir()
    for f in Path(settings.EFIRMA_AC_DIR or "/srv/ac_prueba").glob("*.cer"):
        shutil.copy(f, ac_dir / f.name)
    (ac_dir / "ac_prueba_grabacion.cer").write_bytes(ac_der)
    settings.EFIRMA_AC_DIR = str(ac_dir)
    settings.EFIRMA_PERMITIR_AC_PRUEBA = True
    ruta_cer, ruta_key = tmp_path / "efirma_laura_mendoza_ruiz.cer", tmp_path / "efirma_laura_mendoza_ruiz.key"
    ruta_cer.write_bytes(cer)
    ruta_key.write_bytes(key)
    return ruta_cer, ruta_key


def test_zz_video_programa_CC(datos_e2e, browser, live_server, contrasena, usuarios, settings, tmp_path, monkeypatch):
    from nucleo import reloj

    efirma = _efirma_de_grabacion(tmp_path, settings, monkeypatch)
    with reloj.en("2026-03-03 09:30") as rel:
        _grabar(rel, browser, live_server, contrasena, usuarios, tmp_path, efirma)


def _grabar(rel, browser, live_server, contrasena, usuarios, tmp_path, efirma):
    from django.utils import timezone

    from nucleo.models import Expediente
    from pruebas import vista_documentos as vd
    from pruebas.fixtures_m4 import CONTRASENA_PORTAL, _codigos

    base = live_server.url
    crudo = SALIDA / "crudo"
    shutil.rmtree(crudo, ignore_errors=True)
    opciones = dict(viewport={"width": ANCHO, "height": ALTO}, locale="es-MX", timezone_id="America/Mexico_City")
    if not RAPIDO:
        opciones.update(record_video_dir=str(crudo), record_video_size={"width": ANCHO, "height": ALTO})
    ctx = browser.new_context(**opciones)
    ctx.add_init_script(INIT)
    ctx.add_init_script("try { localStorage.setItem('probosque.avisos-abiertos', '[\"*\"]'); } catch (e) {}")
    page = ctx.new_page()
    page.set_default_timeout(25000)
    t0 = time.monotonic()
    marcas = []
    plan = {"ms": 0}
    fotos = {"n": 0}
    estado = {"folio": None}

    # ---- ayudas de grabación ----------------------------------------------------------------------------------------
    def esperar(ms):
        plan["ms"] += ms
        page.wait_for_timeout(ms if not RAPIDO else min(ms, 60))

    def marca(titulo, unidad="—", quien="—"):
        marcas.append((round(time.monotonic() - t0), titulo, unidad, quien, round(plan["ms"] / 1000)))

    def fecha_txt():
        return timezone.localtime(timezone.now()).strftime("%d/%m/%Y %H:%M")

    def nota(texto, ms=3800, hu=None, fecha=False):
        h = (f"<b class='hu'>{hu}</b>" if hu else "") + (f"<span class='fecha'>{fecha_txt()} h</span>" if fecha else "") + texto
        page.evaluate("h => window.__nota && window.__nota(h)", h)
        if ms:
            esperar(ms)

    def foto(etiqueta=""):
        if RAPIDO:
            fotos["n"] += 1
            SALIDA.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(SALIDA / f"r_{fotos['n']:03d}{etiqueta}.png"))

    def resaltar(loc, ms=2200):
        ms = int(ms * 0.85)
        try:
            loc.first.wait_for(state="attached", timeout=6000)
        except Exception:
            pass
        if loc.count() == 0:
            print("AVISO: no se encontró el elemento para resaltar", loc)
            foto("_sin_elemento")
            esperar(ms)
            return
        loc.first.scroll_into_view_if_needed()
        loc.first.evaluate("el => { const r = el.getBoundingClientRect(); const meta = Math.max(64, (600 - r.height) / 2);"
                           " if (r.top < 60 || r.bottom > 600) window.scrollBy(0, r.top - meta); }")
        page.wait_for_timeout(150)
        loc.first.evaluate(CERRAR_AVISOS_ENCIMA)
        loc.first.evaluate("el => { el.dataset.vidOutline = el.style.outline; el.style.outline = '4px solid #f0a020';"
                           " el.style.outlineOffset = '3px'; }")
        foto()
        esperar(ms)
        try:
            loc.first.evaluate("el => { el.style.outline = el.dataset.vidOutline || ''; }")
        except Exception:
            pass

    def apuntar(loc, ms=400):
        try:
            loc.first.scroll_into_view_if_needed(timeout=3000)
            loc.first.evaluate("el => { const r = el.getBoundingClientRect();"
                               " if (r.top < 70 || r.bottom > 590) window.scrollBy(0, r.top - 260); }")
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
        apuntar(el, 380)
        try:
            el.click(timeout=6000)
        except Exception:
            loc.first.click(force=True)
        esperar(ms)

    def escribir(selector, texto, retardo=22):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 200)
        loc.click(force=True)
        loc.fill("")
        loc.press_sequentially(str(texto), delay=retardo if not RAPIDO else 0)

    def llenar(selector, texto, ms=250):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 150)
        loc.fill(str(texto))
        esperar(ms)

    def subir(selector, ruta, ms=500):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 250)
        loc.set_input_files(str(ruta))
        esperar(ms)

    def elegir(selector, patron, ms=450):
        """Elige la opción cuyo texto coincide con ``patron``; si el campo recarga el formulario con HTMX, lo espera."""
        sel = page.locator(selector).first
        apuntar(sel, 250)
        usa_htmx = bool(sel.get_attribute("hx-post") or sel.get_attribute("hx-get"))
        actual = sel.input_value()
        for o in sel.locator("option").all():
            if re.search(patron, o.inner_text()):
                valor = o.get_attribute("value")
                if usa_htmx and valor != actual:
                    page.wait_for_function("s => { const x = document.querySelector(s); return !!(x && x['htmx-internal-data']"
                                           " && x['htmx-internal-data'].initHash); }", arg=selector)
                    with page.expect_response(lambda r: "/registrar/campos/" in r.url or "/municipio" in r.url):
                        sel.select_option(valor, force=True)
                    page.wait_for_timeout(250)
                else:
                    sel.select_option(valor, force=True)
                esperar(ms)
                return
        raise AssertionError(f"No hay opción {patron} en {selector}")

    def menu(texto, ms=700):
        barra = page.locator("nav.barra-probosque")
        enlace = barra.locator("a", has_text=re.compile(rf"^\s*{re.escape(texto)}\s*$")).first
        if not enlace.is_visible():
            grupo = barra.locator("li.dropdown", has=page.locator(f"a.dropdown-item:text-is('{texto}')")).first
            if grupo.count():
                clic(grupo.locator("button.dropdown-toggle"), 450)
        if enlace.is_visible():
            clic(enlace, ms)
        else:
            page.goto(base + enlace.get_attribute("href"))
            esperar(ms)

    def tarjeta(cuerpo, ms, sup="PROBOSQUE · Capturando Carbono 2026", titulo=""):
        page.set_content(f"<!doctype html><html lang='es'><head><meta charset='utf-8'><style>{CSS_TARJETA}</style></head>"
                         f"<body><div class='barra'><div class='sup'>{sup}</div><h1>{titulo}</h1></div>{cuerpo}</body></html>")
        foto("_tarjeta")
        esperar(ms)

    def tarjeta_hu(clave, extra=""):
        if HASTA and clave == HASTA:
            raise _Hasta()
        h = MODELO[clave]
        marca(f"{clave} · {h['titulo']}", UNIDAD[clave], RESPONSABLE[clave])
        crit = ""
        aplican = 0
        for c in h["criterios"]:
            if NO_APLICA.match(c):
                crit += f"<li class='na'>{e(c)}<span class='chip no'>no aplica en CC</span></li>"
            else:
                crit += f"<li>{e(c)}</li>"
                aplican += 1
        paso = ORDEN.index(clave) + 1
        cuerpo = (f"<div class='cuerpo'><div class='historia'>{e(h['texto'])}</div>"
                  f"<h2>Criterios de aceptación</h2><ol>{crit}</ol>{extra}</div>"
                  f"<div class='meta'><span class='u'>Unidad que la opera: <b>{e(UNIDAD[clave])}</b></span>"
                  f"<span class='r'><b>Responsable de desarrollo: {RESPONSABLE[clave]}</b></span>"
                  f"<span>Etapa {paso} de {len(ORDEN)} del trámite de CC</span>"
                  f"<span class='r'>{h['puntos']} puntos · sprint {h['sprint']}</span></div>")
        tarjeta(cuerpo, 6800 + 2000 * aplican, sup=f"{e(MODULOS[clave[3]])} · Capturando Carbono 2026",
                titulo=f"{clave} · {e(h['titulo'])}")

    def entrar(usuario, quien, hu=None):
        page.context.clear_cookies()
        page.goto(f"{base}/entrar/")
        nota(f"Entra <b>{quien}</b> (usuario <code>{usuario}</code>).", 1200, hu, fecha=True)
        escribir("#id_username", usuario, 40)
        page.fill("#id_password", contrasena)
        esperar(250)
        clic(page.locator("button[type=submit]"), 300)
        page.wait_for_url("**/bandeja/**")
        esperar(700)

    def bandeja():
        if page.locator("nav.barra-probosque").count() == 0:      # después de una tarjeta
            page.goto(f"{base}/bandeja/")
        menu("Bandeja", 300)
        page.wait_for_url("**/bandeja/**")
        esperar(500)

    def abrir_expediente(ms=900):
        folio = estado["folio"]
        if "/bandeja/" not in page.url:
            bandeja()
        enlace = page.locator(f"#tabla-bandeja a:has-text('{folio}')")
        if not enlace.count():
            clic(page.locator("label[for=alcance-todos]"), 700)
        if enlace.count():
            resaltar(page.locator("#tabla-bandeja tr", has_text=folio), 1600)
            clic(enlace, 300)
        else:
            print("AVISO: expediente fuera de la bandeja, se abre directo", folio)
            page.goto(f"{base}/recepcion/expediente/{folio}/")
        page.wait_for_url(f"**/recepcion/expediente/{folio}/**")
        esperar(ms)

    def ir(ruta, ms=800):
        page.goto(base + ruta)
        page.wait_for_load_state("networkidle")
        esperar(ms)

    def pestana(clave, ms=900):
        clic(page.locator(f"a[data-pestana={clave}]"), 200)
        page.wait_for_url(f"**pestana={clave}**")
        page.wait_for_load_state("networkidle")
        esperar(ms)

    def siguiente_paso(texto, ms=900):
        boton = page.locator("[data-prueba=siguiente-paso] a")
        expect(boton).to_contain_text(texto)
        resaltar(boton, 1100)
        clic(boton, ms)

    def ver_estado(texto, hu=None, ms=2200):
        expect(page.locator("[data-prueba=estado]")).to_contain_text(re.compile(texto))
        texto = re.sub(r"^[●•·\s]+", "", page.locator("[data-prueba=estado]").first.text_content().strip())
        nota(f"El expediente queda en <b>«{e(texto)}»</b>.", 300, hu)
        resaltar(page.locator("[data-prueba=estado]"), ms)

    def ver(docs, titulo, pie, sup="Documento que genera el sistema", ms=7000, paginas=1):
        """Muestra las primeras hojas de los PDF ``docs`` [(título, bytes)] y vuelve a la pantalla en la que estaba."""
        if not docs:
            print("AVISO: no hay documentos para mostrar:", titulo)
            return
        volver = page.url
        tarjeta(vd.tarjeta_html(docs[:4], paginas=paginas) + f"<div class='pie'>{pie}</div>", ms, sup=sup, titulo=titulo)
        page.goto(volver)
        page.wait_for_load_state("networkidle")
        esperar(500)

    def leer(ruta):
        return Path(ruta).read_bytes()

    def salir():
        if page.locator("button:has-text('Salir')").count():
            clic(page.locator("button:has-text('Salir')"), 400)
        page.context.clear_cookies()

    def hora(momento):
        rel.ir_a(momento)

    def exp():
        return Expediente.objects.get(folio=estado["folio"])

    A = type("A", (), dict(
        page=page, base=base, esperar=esperar, marca=marca, nota=nota, resaltar=resaltar, apuntar=apuntar, clic=clic,
        escribir=escribir, llenar=llenar, subir=subir, elegir=elegir, menu=menu, tarjeta=tarjeta, tarjeta_hu=tarjeta_hu,
        entrar=entrar, bandeja=bandeja, abrir=abrir_expediente, ir=ir, pestana=pestana, siguiente_paso=siguiente_paso,
        ver_estado=ver_estado, ver=ver, leer=leer, salir=salir, hora=hora, exp=exp, estado=estado, usuarios=usuarios,
        tmp=tmp_path, vd=vd, foto=foto, efirma=efirma, CONTRASENA_PORTAL=CONTRASENA_PORTAL, codigos=_codigos))
    try:
        for paso in (_apertura, _registro, _ubicacion, _envio, _validacion, _dictamen_tecnico, _dictamen_juridico, _comite,
                     _publicacion, _contrato, _firma, _primera_ministracion, _pago_m1, _comprobaciones, _verificacion,
                     _segunda_ministracion, _cierre, _final):
            paso(A)
    except _Hasta:
        print("Recorrido cortado en", HASTA)
    except Exception:
        SALIDA.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SALIDA / "error.png"), full_page=True)
        (SALIDA / "marcas_parcial.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
        raise
    video = page.video
    ctx.close()
    SALIDA.mkdir(parents=True, exist_ok=True)
    if video:
        shutil.copy(video.path(), SALIDA / "segmento_00.webm")
    (SALIDA / "marcas_00.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Duración planeada (s):", round(plan["ms"] / 1000), "· marcas:", len(marcas), "· folio:", estado["folio"])


class _Hasta(Exception):
    pass


# ==== Partes del recorrido ============================================================================================

def _apertura(A):
    A.marca("Presentación")
    A.tarjeta("<div class='cuerpo grande'><p><b>Capturando Carbono (CC) · Programa 2026</b></p>"
              "<p>Una sola solicitud recorre todo el trámite en la plataforma: de su registro en la ventanilla de la "
              "Delegación al cierre del ejercicio, con el padrón publicado y el informe anual al Comité.</p>"
              "<p>Solicitante: <b>Carlos Alberto Mendoza Soto</b> · predio <b>Paraje Los Pinos de Nexapa</b>, San Pedro "
              "Nexapa, Amecameca · <b>10 ha de reforestación</b> establecida en 2019.</p>"
              "<p style='color:#555;font-size:19px'>Los datos y archivos son los de prueba de <code>datos_prueba_programas/CC/</code> "
              "(ficticios), capturados en pantalla en el orden de su guía de llenado. Cada paso ocurre en su fecha del calendario "
              "de la Convocatoria 2026, con el reloj simulado del sistema: registro el 3 de marzo, Comité el 7 de julio y "
              "cierre a fin de noviembre.</p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span class='r'>Video del programa CC</span></div>",
              11000, titulo="Capturando Carbono · el trámite completo")
    filas = "".join(
        f"<tr><td><b>{k}</b></td><td>{e(MODELO[k]['titulo'])}</td><td>{e(UNIDAD[k])}</td><td>{RESPONSABLE[k]}</td></tr>"
        for k in ORDEN)
    A.marca("Las etapas del trámite y sus historias")
    A.tarjeta(f"<div class='cuerpo' style='padding-top:12px'><table><tr><th>Historia</th><th>Etapa</th><th>Unidad que la opera"
              f"</th><th>Responsable</th></tr>{filas}</table></div>", 15000,
              titulo="15 historias de usuario en el orden del trámite")


def _registro(A):
    page = A.page
    A.tarjeta_hu("HU-1.1")
    A.entrar("del_amecameca", "la ventanilla de la Delegación Regional Forestal Amecameca", "HU-1.1")
    A.nota("La persona solicitante llega con su documentación: la ventanilla registra la solicitud.", 300, "HU-1.1")
    A.menu("Registrar solicitud", 900)
    page.wait_for_url("**/recepcion/registrar/")
    expect(page.locator("#id_ejercicio option:checked")).to_contain_text("Capturando Carbono")
    seccion_actual = None
    for seccion, c in _captura_registro():
        nombre, valor = c["name"], c["enviar"]
        if seccion != seccion_actual:
            seccion_actual = seccion
            titulo = re.sub(r"^\d+\.\s*", "", seccion)
            A.nota(f"Sección <b>{e(titulo)}</b>.", 1300, "HU-1.1")
            if seccion.startswith("6."):
                A.nota("Cada requisito con su <b>estatus</b> y su <b>archivo digitalizado</b> (carpeta <code>01_registro/</code>); "
                       "los condicionales que no aplican se marcan «No aplica».", 2600, "HU-1.1")
        if nombre == "ejercicio":
            A.resaltar(page.locator("#id_ejercicio"), 1400)
            continue
        if valor is None:
            continue
        _capturar(A, nombre, valor)
        if nombre == "municipio":
            expect(page.locator("#delegacion-municipio")).to_contain_text("lo atiende esta Delegación")
            A.resaltar(page.locator("#delegacion-municipio"), 2000)
    A.resaltar(page.locator("#tabla-documentos-registro"), 2600)
    # e.firma del servidor público que recibe (datos_prueba_programas/firma_electronica/)
    A.nota("El acuse lo firma con su <b>e.firma</b> la persona servidora pública que recibe: certificado, llave privada y "
           "contraseña (par de prueba de la grabación, vigente en 2026).", 300, "HU-1.1")
    A.resaltar(page.locator("[data-prueba=firmante-esperado]"), 2400)
    A.subir("#id_firma_cer", A.efirma[0], 900)
    A.resaltar(page.locator("#id_firma_rfc"), 1800)
    A.subir("#id_firma_key", A.efirma[1], 500)
    A.escribir("#id_firma_contrasena", "Probosque2026", 45)
    A.esperar(500)
    A.nota("Con todo lo obligatorio entregado se registra la solicitud y se emite el <b>acuse de recepción</b>.", 300, "HU-1.1")
    antes = A.vd.marca()
    A.clic(page.locator("[data-prueba=boton-registrar-solicitud]"), 400)
    page.wait_for_url("**/recepcion/expediente/**", timeout=60000)
    A.estado["folio"] = re.search(r"/expediente/([^/?]+)/", page.url).group(1)
    A.esperar(900)
    A.nota(f"Folio único: <b>{A.estado['folio']}</b>, con su acuse de recepción firmado.", 300, "HU-1.1")
    A.resaltar(page.locator(".alert-success").first, 2600)
    A.resaltar(page.locator("[data-prueba=acuse-recepcion]"), 2800)
    A.ver_estado("Solicitud recibida", "HU-1.1")
    A.ver(A.vd.nuevos(antes)[:2], "Acuse de recepción con e.firma",
          "El acuse que genera el sistema: folio, requisitos entregados y el sello de la e.firma de quien recibe.", paginas=2)
    if page.locator("a:has-text('Verificar firma')").count():
        A.nota("La firma del acuse se puede <b>verificar</b> en cualquier momento.", 300, "HU-1.1")
        A.resaltar(page.locator("a:has-text('Verificar firma')"), 2200)


def _capturar(A, nombre, valor):
    """Captura un campo del registro con el valor de datos_captura.json según su tipo en la pantalla."""
    page = A.page
    loc = page.locator(f"[name='{nombre}']")
    if loc.count() == 0:
        print("AVISO: no está en la pantalla el campo", nombre)
        return
    primero = loc.first
    tag = primero.evaluate("el => el.tagName.toLowerCase()")
    tipo = (primero.get_attribute("type") or "").lower()
    if nombre in ("tipo_persona", "modalidad"):
        A.elegir(f"select[name='{nombre}']", "^" + re.escape(valor))
    elif nombre == "municipio":
        A.elegir("#id_municipio", "^" + re.escape(valor))
    elif tag == "select":
        A.apuntar(primero, 200)
        valores = primero.locator("option").evaluate_all("os => os.map(o => o.value)")
        if valor in valores:
            primero.select_option(valor, force=True)
        else:
            primero.select_option(label=valor, force=True)
        A.esperar(260)
    elif tipo == "radio":
        A.clic(page.locator(f"[name='{nombre}'][value='{valor}']"), 260)
    elif tipo == "checkbox":
        if not primero.is_checked():
            A.clic(primero, 260)
    elif tipo == "file":
        A.subir(primero, CC / valor, 350)
    elif tipo in ("date", "number", "email", "tel") or nombre.startswith("din_sup"):
        A.llenar(primero, valor, 200)
    else:
        A.escribir(primero, valor, 16)
        A.esperar(120)


def _ubicacion(A):
    page = A.page
    A.hora("2026-03-03 10:30")
    A.tarjeta_hu("HU-1.3")
    A.ir("/bandeja/", 500)
    A.nota("La misma Delegación ubica el predio.", 300, "HU-1.3", fecha=True)
    A.abrir()
    A.pestana("ubicacion", 1200)
    page.wait_for_selector("#mapa[data-listo='1']", timeout=30000)
    A.nota("Primero, el <b>archivo del terreno declarado</b> por la persona solicitante (carpeta <code>02_ubicacion/</code>).",
           300, "HU-1.3")
    form_terreno = page.locator("form[action*='terreno']")
    A.subir(form_terreno.locator("input[type=file]"), CC / "02_ubicacion" / "terreno_declarado_amecameca.geojson", 700)
    A.clic(form_terreno.locator("button[type=submit]"), 1200)
    page.wait_for_selector("#mapa[data-listo='1']", timeout=30000)
    A.resaltar(page.locator("#mapa"), 2600)
    A.nota("Se asigna la <b>visita técnica de campo</b> a un técnico del catálogo de la Delegación (CC no admite prestadores "
           "con RFN), con fecha y lugar de reunión.", 300, "HU-1.3")
    form = page.locator("[data-prueba=form-asignar-visita]")
    A.elegir("[data-prueba=form-asignar-visita] select[name=tecnico]", "Morales Reyes")
    A.llenar(form.locator("input[name=fecha_programada]"), "2026-03-05", 300)
    A.escribir(form.locator("input[name=lugar_reunion]"), "Delegación de Amecameca, salida 8:00 h al predio", 14)
    A.clic(form.locator("button[type=submit]"), 1000)
    A.resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 2600)

    A.hora("2026-03-05 13:00")
    A.entrar("del_amecameca", "la Delegación, de regreso de la visita", "HU-1.3")
    A.abrir(600)
    A.pestana("ubicacion", 900)
    page.wait_for_selector("#mapa[data-listo='1']", timeout=30000)
    A.nota("Resultado de la visita: <b>verificado, coincide</b>, con el polígono levantado en campo y la minuta firmada "
           "(carpeta <code>03_visita_tecnica/</code>).", 300, "HU-1.3")
    A.ver([("Minuta de la visita técnica", A.leer(CC / "03_visita_tecnica" / "minuta_visita_tecnica_CC.pdf"))],
          "Minuta de la visita técnica", "Documento de prueba: la minuta de campo con el técnico, la persona solicitante y la "
          "superficie recorrida.", sup="Documento de prueba", ms=6000)
    page.wait_for_selector("#mapa[data-listo='1']", timeout=30000)
    form = page.locator("[data-prueba=form-resultado-visita]")
    A.llenar(form.locator("input[name=fecha_realizada]"), "2026-03-05", 300)
    A.elegir("[data-prueba=form-resultado-visita] select[name=resultado]", "[Cc]oincide")
    A.subir(form.locator("input[name=archivo_poligono]"),
            CC / "03_visita_tecnica" / "poligono_tecnico_coincide_amecameca.geojson", 900)
    A.subir(form.locator("input[name=minuta]"), CC / "03_visita_tecnica" / "minuta_visita_tecnica_CC.pdf", 500)
    if form.locator("input[name=motivo_cambio]").count():
        A.escribir(form.locator("input[name=motivo_cambio]"), "Polígono levantado en la visita técnica", 14)
    A.escribir(form.locator("textarea[name=observaciones]"), "Reforestación de 2019 en buen estado; linderos recorridos.", 14)
    A.clic(form.locator("button[type=submit]"), 1500)
    page.wait_for_selector("#mapa[data-listo='1']", timeout=30000)
    A.nota("Queda el <b>polígono vigente</b> con su superficie real, el técnico y el resultado de la visita; el traslape con el "
           "terreno declarado y la diferencia de superficie, contra el umbral del programa.", 300, "HU-1.3")
    A.resaltar(page.locator("[data-prueba=poligono-vigente]"), 3200)
    A.resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 3600)
    A.resaltar(page.locator("#mapa"), 2600)


def _envio(A):
    page = A.page
    A.hora("2026-03-05 13:30")
    A.tarjeta_hu("HU-1.2")
    A.nota("La Delegación revisa los requisitos del expediente.", 300, "HU-1.2")
    A.ir(f"/recepcion/expediente/{A.estado['folio']}/", 600)
    A.pestana("requisitos", 1000)
    A.nota("Cada requisito queda <b>entregado</b> con su archivo digitalizado, o <b>no aplica</b> si es condicional; ninguno "
           "faltante.", 300, "HU-1.2")
    A.resaltar(page.locator("tbody.req-fila").first.locator("xpath=ancestor::table"), 3800)
    fila = page.locator("tbody.req-fila[data-clave='CC-REQ-13']")
    if fila.count():
        A.resaltar(fila, 2400)
    boton = page.locator("[data-prueba=boton-enviar]")
    expect(boton).to_be_enabled()
    A.nota("Con los requisitos revisados y la visita verificada, se envía el <b>expediente digital</b> a la Dirección.", 300,
           "HU-1.2")
    A.resaltar(boton, 1400)
    antes = A.vd.marca()
    A.clic(boton, 900)
    page.wait_for_url("**pestana=documentos**")
    A.esperar(700)
    A.nota("Queda el acuse del envío, con la <b>fecha y la hora</b>.", 300, "HU-1.2")
    A.resaltar(page.locator("#tabla-acuses"), 3000)
    A.ver_estado("En revisión de la Dirección", "HU-1.2")
    A.ver(A.vd.nuevos(antes)[:2], "Acuse del envío a la Dirección", "El acuse del envío del expediente digital, con la fecha y "
          "la hora.", ms=5500)


def _validacion(A):
    page = A.page
    A.hora("2026-03-10 10:00")
    A.tarjeta_hu("HU-1.4")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal", "HU-1.4")
    A.nota("La Dirección lo tiene en su bandeja.", 300, "HU-1.4")
    A.abrir()
    A.clic(page.locator("a:has-text('Validar expediente')").first, 900)
    page.wait_for_url("**/validar/**")
    A.nota("Revisa cada requisito contra las reglas de CC. Si alguno faltara, se marca con su <b>observación</b> y se emite un "
           "aviso de faltantes con fecha límite; aquí todos cumplen.", 300, "HU-1.4")
    tabla = page.locator("table").first
    A.resaltar(tabla, 4200)
    boton = page.locator("button:has-text('Validar expediente')")
    A.resaltar(boton, 1400)
    A.clic(boton, 900)
    page.wait_for_url("**pestana=validacion**")
    A.esperar(600)
    A.ver_estado("Validado", "HU-1.4")


def _dictamen_tecnico(A):
    page = A.page
    A.hora("2026-04-07 10:00")
    A.tarjeta_hu("HU-2.1")
    A.entrar("dir_drff", "la Dirección, que elabora el dictamen técnico", "HU-2.1")
    A.abrir()
    A.pestana("dictamenes", 800)
    A.clic(page.locator("a:has-text('Elaborar dictamen técnico')"), 900)
    page.wait_for_url("**/dictamen/tecnico/**")
    page.wait_for_selector("#mapa[data-listo='1']", timeout=30000)
    A.nota("El polígono, sin traslapes con otros predios, y la visita verificada.", 300, "HU-2.1")
    A.resaltar(page.locator("[data-prueba=traslapes]"), 2600)
    A.nota("Lista de verificación de los criterios técnicos de CC.", 300, "HU-2.1")
    A.resaltar(page.locator("#tabla-verificacion"), 2600)
    for criterio in page.locator("#tabla-verificacion tr[data-criterio]").all():
        no_aplica = criterio.locator("label", has_text="No aplica")
        si = criterio.locator("label[for$='-si']")
        if "Refrendo" in criterio.inner_text() and no_aplica.count():
            A.clic(no_aplica, 160)          # la solicitud no es refrendo
        elif si.count():
            A.clic(si, 160)
    A.clic(page.locator("#id_resultado_0"), 300)
    A.escribir("#id_motivo", "Reforestación de 2019 con densidad suficiente; superficie del polígono levantado en campo.", 12)
    A.esperar(500)
    antes = A.vd.marca()
    A.clic(page.locator("button:has-text('Registrar dictamen técnico')"), 900)
    page.wait_for_url("**pestana=dictamenes**")
    A.nota("Dictamen <b>factible</b>, expedido como documento PDF con folio y adjunto al expediente.", 300, "HU-2.1")
    A.resaltar(page.locator("[data-prueba=resumen-tecnico]"), 3000)
    if page.locator("text=fuera de plazo").count():
        print("AVISO: el dictamen técnico salió fuera de plazo")
    A.ver(A.vd.nuevos(antes)[:1], "Dictamen técnico", "El dictamen técnico que genera el sistema, con su folio, la lista de "
          "verificación y la superficie factible.", paginas=2)


def _dictamen_juridico(A):
    page = A.page
    A.hora("2026-04-08 10:00")
    A.tarjeta_hu("HU-2.2")
    A.entrar("juridica", "la Unidad Jurídica", "HU-2.2")
    A.abrir()
    A.pestana("dictamenes", 800)
    A.clic(page.locator("a:has-text('Elaborar dictamen jurídico')"), 900)
    page.wait_for_url("**/dictamen/juridico/**")
    A.nota("El <b>cotejo</b>: la persona no está en el Listado de Personas Beneficiarias Incumplidas y el predio no tiene "
           "procedimiento ni sanción.", 300, "HU-2.2")
    A.resaltar(page.locator("[data-prueba=cotejo]"), 3400)
    A.nota("Revisa la documentación legal y la <b>propiedad</b> del predio: documento, a nombre de quién y la superficie que "
           "ampara.", 300, "HU-2.2")
    for radio in page.locator("input[type=radio][name^=doc_][value=si]").all():
        A.clic(radio, 120)
    A.elegir("#id_tipo_documento", "[Ee]scritura")
    A.escribir("#id_numero_documento", "Escritura 18,452 del Notario 3 de Amecameca", 12)
    A.escribir("#id_titular_documento", "Carlos Alberto Mendoza Soto", 14)
    A.clic(page.locator("#id_titular_coincide_0"), 200)
    A.llenar("#id_superficie_documento_ha", "12", 200)
    A.clic(page.locator("#id_sin_conflicto_0"), 200)
    A.clic(page.locator("#id_resultado_0"), 300)
    A.escribir("#id_motivo", "Propiedad acreditada con escritura vigente a nombre del titular; sin conflicto.", 12)
    antes = A.vd.marca()
    A.clic(page.locator("button:has-text('Registrar dictamen jurídico')"), 900)
    page.wait_for_url("**pestana=dictamenes**")
    A.nota("Dictamen <b>procedente</b> con la propiedad acreditada; con los dos dictámenes, la solicitud queda dictaminada.",
           300, "HU-2.2")
    A.resaltar(page.locator("[data-prueba=resumen-juridico]"), 2600)
    A.resaltar(page.locator("[data-prueba=resumen-propiedad]"), 2200)
    A.ver_estado("Dictaminada", "HU-2.2")
    A.ver(A.vd.nuevos(antes)[:1], "Dictamen jurídico", "El dictamen jurídico que genera el sistema, con su folio, la propiedad "
          "acreditada y el cotejo.", paginas=2)


def _comite(A):
    from django.utils import timezone  # noqa: F401

    page = A.page
    A.hora("2026-07-01 10:00")
    A.tarjeta_hu("HU-2.3")
    A.entrar("comite", "la Secretaría Técnica del Comité", "HU-2.3")
    A.menu("Sesiones del Comité", 900)
    page.wait_for_url("**/dictamen/sesiones/**")
    A.nota("Convoca la <b>sesión de aprobación</b> con al menos 3 días hábiles de anticipación: el martes 7 de julio.",
           300, "HU-2.3")
    A.clic(page.locator("a:has-text('Nueva sesión de aprobación')"), 900)
    page.wait_for_url("**/sesiones/nueva/**")
    if page.locator("#id_ejercicio").count():
        A.elegir("#id_ejercicio", "Capturando Carbono")
    A.llenar("#id_fecha_hora", "2026-07-07T10:00", 300)
    A.escribir("#id_lugar", "Sala de juntas de PROBOSQUE, Metepec", 14)
    A.llenar("#id_orden_del_dia", "Lista de asistencia y quórum\nListado preliminar de CC\nAprobación de listados\n"
                                  "Autorización de publicación", 500)
    A.clic(page.locator("button:has-text('Crear sesión')"), 1000)
    expect(page.locator("[data-prueba=estado-sesion]")).to_be_visible()
    A.nota("La convocatoria lleva su orden del día y sus documentos.", 300, "HU-2.3")
    lista = A.tmp / "listado_preliminar_CC.pdf"
    from nucleo.demo import pdf_prueba
    lista.write_bytes(pdf_prueba("Listado preliminar de Capturando Carbono 2026", A.exp()))
    A.escribir("input[name=nombre]", "Listado preliminar de CC", 14)
    A.subir("input[name=archivo]", lista, 400)
    A.clic(page.locator("button:has-text('Agregar documento')"), 900)
    A.clic(page.locator("button:has-text('Enviar convocatoria')"), 1000)
    expect(page.locator("[data-prueba=convocatoria]")).to_contain_text("Enviada el")
    A.resaltar(page.locator("[data-prueba=convocatoria]"), 3000)
    A.nota("La propuesta de listados con el presupuesto del programa: el <b>listado preliminar</b> con el resultado técnico y "
           "jurídico de cada solicitud.", 300, "HU-2.3")
    A.llenar("#id_presupuesto", "500000", 300)
    A.clic(page.locator("button:has-text('Generar propuesta')"), 1000)
    expect(page.locator("[data-listado=beneficiaria]")).to_contain_text(A.estado["folio"])
    A.resaltar(page.locator("[data-listado=beneficiaria]"), 3400)

    A.hora("2026-07-07 12:30")
    A.nota("Celebrada la sesión, la Secretaría Técnica registra el <b>acta</b>: quórum, asistentes, votación y autorización "
           "de publicación.", 300, "HU-2.3", fecha=True)
    page.reload()
    page.wait_for_load_state("networkidle")
    A.esperar(600)
    A.clic(page.locator("#id_quorum_verificado"), 300)
    A.escribir("#id_asistentes", "Presidencia, Secretaría Técnica y Vocales", 12)
    A.escribir("#id_votacion", "Aprobado por unanimidad", 14)
    A.clic(page.locator("#id_autoriza_publicacion"), 300)
    A.clic(page.locator("button:has-text('Registrar acta')"), 1100)
    expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")
    A.resaltar(page.locator("[data-prueba=acta]"), 3200)
    A.nota("Las <b>personas beneficiarias</b> (con su monto) y las solicitudes candidatas se consultan en vistas separadas.",
           300, "HU-2.3")
    A.resaltar(page.locator("[data-listado=beneficiaria]"), 3000)
    A.clic(page.locator(f"[data-listado=beneficiaria] a:has-text('{A.estado['folio']}')"), 900)
    page.wait_for_url("**/recepcion/expediente/**")
    A.ver_estado("Aprobada", "HU-2.3")


def _publicacion(A):
    page = A.page
    A.hora("2026-07-08 10:00")
    A.tarjeta_hu("HU-3.1")
    A.entrar("dir_drff", "la Dirección", "HU-3.1")
    A.nota("En su bandeja, la sesión con listados <b>por publicar</b>.", 300, "HU-3.1")
    A.resaltar(page.locator("[data-prueba=panel-por-publicar]"), 2400)
    A.clic(page.locator("[data-prueba=panel-por-publicar] a").first, 900)
    page.wait_for_url("**/contrato/publicacion/**")
    for campo in page.locator("form input[type=text]:visible, form input[type=url]:visible").all():
        if not campo.input_value():
            A.escribir(campo, "https://probosque.edomex.gob.mx", 10)
    antes = A.vd.marca()
    A.clic(page.locator("button:has-text('Publicar los listados')"), 1100)
    expect(page.locator("[data-prueba=publicada]")).to_contain_text("AC-")
    A.nota("Publicados, con su acuse; y el <b>aviso</b> a cada persona sale por conducto de su Delegación.", 300, "HU-3.1")
    A.resaltar(page.locator("[data-prueba=publicada]"), 2600)
    A.resaltar(page.locator("[data-prueba=avisos-enviados]"), 2800)
    A.ver(A.vd.nuevos(antes)[:2], "Acuse de la publicación", "El acuse de la publicación de los listados autorizados por el "
          "Comité.", ms=5500)
    A.salir()
    A.ir("/contrato/resultados/", 700)
    A.nota("Cualquier persona consulta los resultados <b>sin iniciar sesión</b> y busca su folio.", 300, "HU-3.1")
    if page.locator("a:has-text('Ver listados')").count():
        A.clic(page.locator("a:has-text('Ver listados')").first, 900)
    if page.locator("#folio").count():
        A.escribir("#folio", A.estado["folio"], 30)
        A.clic(page.locator("button:has-text('Buscar')"), 900)
        A.resaltar(page.locator("tr[data-folio]"), 2800)

    A.hora("2026-07-08 12:00")
    A.entrar("del_amecameca", "la Delegación", "HU-3.1")
    A.abrir()
    A.nota("La Delegación <b>notifica</b> a la persona su resultado: medio, fecha y hora.", 300, "HU-3.1")
    A.siguiente_paso("Notificar")
    page.wait_for_url("**/contrato/notificaciones/**")
    fila = page.locator("tr[data-tipo=resultados]")
    if fila.locator("details:not([open]) summary").count():
        A.clic(fila.locator("summary"), 500)
    A.apuntar(fila.locator("select"), 250)
    fila.locator("select").select_option("personal")
    A.esperar(400)
    A.escribir(fila.locator("textarea"), "Se entregó el aviso en la ventanilla de la Delegación; firma de recibido.", 12)
    A.clic(fila.locator("button:has-text('Registrar notificación')"), 1000)
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Notificación registrada")
    A.resaltar(page.locator("#mensajes .alert-success"), 2600)
    A.ir(f"/recepcion/expediente/{A.estado['folio']}/", 500)
    A.ver_estado("notificada", "HU-3.1")


def _contrato(A):
    from contrato import contratos

    page = A.page
    A.hora("2026-07-08 13:00")
    A.tarjeta_hu("HU-3.2")
    A.entrar("dir_drff", "la Dirección", "HU-3.2")
    A.abrir()
    A.siguiente_paso("Elaborar el contrato")
    A.nota("Sin un <b>modelo de contrato validado</b> por la Unidad Jurídica no se puede elaborar.", 300, "HU-3.2")
    A.resaltar(page.locator("[data-prueba=sin-modelo-validado]"), 2800)
    A.clic(page.locator("[data-prueba=sin-modelo-validado] a:has-text('Modelos de contrato')"), 900)
    A.elegir("#base_ejercicio", "Capturando Carbono 2026")
    A.clic(page.locator("button:has-text('Crear plantilla base')"), 1000)
    expect(page.locator("[data-prueba=estado-version]")).to_contain_text("Por validar")
    A.nota("La Dirección revisa la plantilla del Contrato de Adhesión, le quita la marca de borrador y guarda la versión.", 300,
           "HU-3.2")
    texto = contratos.PLANTILLAS_BASE["contrato_adhesion"].replace(contratos.MARCA_BORRADOR, "").strip()
    A.resaltar(page.locator("#id_texto"), 2200)
    page.fill("#id_texto", texto)
    A.esperar(800)
    A.clic(page.locator("button:has-text('Guardar versión nueva')"), 1000)
    A.resaltar(page.locator("[data-prueba=versiones]"), 2400)

    A.hora("2026-07-09 10:00")
    A.entrar("juridica", "la Unidad Jurídica", "HU-3.2")
    A.nota("La Unidad Jurídica <b>valida</b> el modelo.", 300, "HU-3.2")
    A.clic(page.locator("[data-prueba=panel-modelos-por-validar] a").first, 900)
    A.clic(page.locator("#id_decision_0"), 300)
    A.escribir("#id_observaciones", "Cláusulas conformes con las Reglas de Operación de CC.", 12)
    A.clic(page.locator("button:has-text('Registrar la revisión')"), 1000)
    expect(page.locator("[data-prueba=estado-version]")).to_contain_text("Validada")
    A.resaltar(page.locator("[data-prueba=estado-version]"), 2200)

    A.hora("2026-07-09 13:00")
    A.entrar("dir_drff", "la Dirección", "HU-3.2")
    A.abrir()
    A.siguiente_paso("Elaborar el contrato")
    A.nota("Con el modelo validado se elabora el contrato de esta solicitud aprobada y se envía a la Delegación.", 300, "HU-3.2")
    A.resaltar(page.locator("#form-elaborar"), 2400)
    antes = A.vd.marca()
    A.clic(page.locator("button:has-text('Elaborar el contrato')"), 1000)
    expect(page.locator("[data-prueba=estado-contrato]")).to_contain_text("Elaborado")
    A.clic(page.locator("button:has-text('Enviar a la Delegación')"), 1000)
    expect(page.locator("[data-prueba=envio-contrato]")).to_contain_text("AC-")
    A.nota("Queda la <b>fecha y la hora del envío</b> a la Delegación.", 300, "HU-3.2")
    A.resaltar(page.locator("[data-prueba=envio-contrato]"), 2800)
    A.ver(A.vd.nuevos(antes)[:2], "El Contrato de Adhesión", "El contrato que genera el sistema sobre el modelo validado, con "
          "los datos de la solicitud aprobada.", paginas=2)


def _firma(A):
    page = A.page
    A.hora("2026-07-10 10:00")
    A.tarjeta_hu("HU-3.3")
    A.entrar("del_amecameca", "la Delegación", "HU-3.3")
    A.abrir()
    A.siguiente_paso("Registrar la firma del contrato")
    A.nota("La firma se recaba <b>dentro del plazo</b> de 10 días hábiles; el sistema muestra el vencimiento.", 300, "HU-3.3")
    A.resaltar(page.locator("[data-prueba=fechas-firma]"), 2800)
    A.ver([("Contrato firmado", A.leer(CC / "04_firma" / "contrato_firmado_CC.pdf"))], "El contrato firmado",
          "Documento de prueba: el Contrato de Adhesión con la firma autógrafa de la persona beneficiaria y el sello "
          "(carpeta 04_firma/).", sup="Documento de prueba", ms=6000)
    A.escribir("#id_firmante_nombre", "Carlos Alberto Mendoza Soto", 16)
    A.subir("#id_archivo", CC / "04_firma" / "contrato_firmado_CC.pdf", 500)
    A.nota("Se verifican las <b>firmas y el sello</b>: sin todos los puntos no se recibe.", 300, "HU-3.3")
    for caja in page.locator("#form-firma input[type=checkbox][id^=id_v_]").all():
        A.clic(caja, 220)
    A.resaltar(page.locator("#form-firma [data-prueba=verificacion]"), 2200)
    antes = A.vd.marca()
    A.clic(page.locator("button:has-text('Registrar la firma')"), 1100)
    expect(page.locator("[data-prueba=firma-contrato]")).to_contain_text("Contrato firmado")
    A.nota("Contrato firmado, con la <b>fecha y la hora</b>. Con la firma se crea la cuenta de la persona en el <b>portal</b>.",
           300, "HU-3.3")
    A.resaltar(page.locator("[data-prueba=firma-contrato]"), 3000)
    A.ver(A.vd.nuevos(antes)[:3], "Acuses de la firma", "Los acuses que genera el sistema: la firma del contrato y el acceso "
          "al portal, con el código de un solo uso que se entrega a la persona.", paginas=1)
    A.ver_estado("Contrato firmado", "HU-3.3")


def _primera_ministracion(A):
    page = A.page
    folio = A.estado["folio"]
    A.hora("2026-07-10 11:00")
    A.tarjeta_hu("HU-5.1")
    A.nota("Para el pago, la Delegación emite el <b>oficio</b> de solicitud y guarda el <b>comprobante de la cuenta</b> "
           "(carpeta <code>05_oficio_y_cuenta/</code>).", 300, "HU-5.1")
    A.bandeja()
    A.resaltar(page.locator("[data-prueba=panel-oficios-por-emitir]"), 2200)
    A.clic(page.locator(f"[data-prueba=panel-oficios-por-emitir] a:has-text('{folio}')"), 900)
    antes = A.vd.marca()
    A.clic(page.locator("[data-prueba=oficio-pago] button:has-text('Emitir el oficio')"), 1000)
    expect(page.locator("[data-prueba=oficio-pago]")).to_contain_text("OFP-CC-2026-")
    A.subir("#form-comprobante input[type=file]", CC / "05_oficio_y_cuenta" / "comprobante_cuenta_bancaria_CC.pdf", 500)
    A.clic(page.locator("#form-comprobante button[type=submit]"), 1000)
    expect(page.locator("[data-prueba=comprobante-cuenta]")).to_contain_text("Recibido el")
    A.resaltar(page.locator("[data-prueba=oficio-pago]"), 2200)
    A.resaltar(page.locator("[data-prueba=comprobante-cuenta]"), 2200)
    A.ver(A.vd.nuevos(antes)[:1] + [("Comprobante de la cuenta", A.leer(CC / "05_oficio_y_cuenta" /
                                                                       "comprobante_cuenta_bancaria_CC.pdf"))],
          "Oficio y comprobante de la cuenta", "El oficio de solicitud de pago que genera el sistema y el comprobante de la "
          "cuenta bancaria (documento de prueba).", ms=6500)

    A.hora("2026-07-13 10:00")
    A.entrar("dir_drff", "la Dirección", "HU-5.1")
    A.resaltar(page.locator("[data-prueba=panel-por-solicitar]"), 2200)
    A.abrir()
    A.siguiente_paso("Solicitar la ministración 1")
    A.nota("10 ha: dos ministraciones, <b>70 %</b> tras la firma y 30 % al concluir. La solicitud lleva <b>todos sus "
           "soportes</b>: no le falta ninguno.", 300, "HU-5.1")
    A.resaltar(page.locator("[data-prueba=soportes-m1]"), 3600)
    A.clic(page.locator("[data-prueba=form-envio-m1] button"), 1000)
    expect(page.locator("[data-prueba=envio-solicitud]")).to_contain_text("Enviada a Administración y Finanzas el")
    A.nota("Queda la <b>fecha y la hora</b> del envío a Administración y Finanzas.", 300, "HU-5.1")
    A.resaltar(page.locator("[data-prueba=envio-solicitud]"), 2600)


def _pagar(A, n, referencia, fecha):
    page = A.page
    A.entrar("finanzas", "Administración y Finanzas", "HU-5.2")
    A.resaltar(page.locator("[data-prueba=panel-por-revisar]"), 2000)
    A.abrir()
    A.siguiente_paso(f"Revisar la solicitud de pago de la ministración {n}")
    A.nota(f"Revisa la solicitud de la ministración {n} con sus soportes y la <b>acepta</b>.", 300, "HU-5.2")
    A.resaltar(page.locator(f"[data-prueba=solicitud-m{n}]"), 2600)
    A.clic(page.locator(f"[data-prueba=form-revision-m{n}] button:has-text('Aceptar')"), 1000)
    pago = page.locator(f"[data-prueba=form-pago-m{n}]")
    expect(pago).to_be_visible()
    A.nota("Registra el <b>pago por transferencia</b> con su referencia y la fecha.", 300, "HU-5.2")
    A.escribir(pago.locator("input[name=referencia]"), referencia, 30)
    A.llenar(pago.locator("input[name=fecha_pago]"), fecha, 300)
    A.resaltar(pago, 1800)
    A.clic(pago.locator("button:has-text('Registrar el pago')"), 1100)
    expect(page.locator(f"[data-prueba=pago-m{n}]")).to_contain_text("Pagada")
    A.resaltar(page.locator(f"[data-prueba=pago-m{n}]"), 3000)


def _pago_m1(A):
    A.hora("2026-07-14 10:00")
    A.tarjeta_hu("HU-5.2")
    _pagar(A, 1, "SPEI-CC-2026-0001", "2026-07-14")
    A.ver_estado("pagada|ejecución", "HU-5.2")


def _comprobaciones(A):
    page = A.page
    folio = A.estado["folio"]
    alta = A.exp().acuses.filter(tipo="alta_portal").first()
    codigo_acceso, codigo_consulta = A.codigos(alta)
    A.estado["consulta"] = codigo_consulta
    A.hora("2026-11-09 10:00")
    A.tarjeta_hu("HU-4.1")
    A.salir()
    A.ir("/portal/entrar/", 600)
    A.nota("Terminados los trabajos, la persona beneficiaria entra al <b>portal</b> por primera vez con su CURP y el código de "
           "un solo uso de su acuse.", 300, "HU-4.1", fecha=True)
    A.clic(page.locator("a:has-text('Primer acceso')"), 700)
    A.escribir("#curp", "MESC840620HMCNDR09", 30)
    A.escribir("#codigo", codigo_acceso, 55)
    page.fill("#contrasena", A.CONTRASENA_PORTAL)
    page.fill("#confirmacion", A.CONTRASENA_PORTAL)
    A.esperar(700)
    A.clic(page.locator("button[type=submit]"), 900)
    expect(page.locator("[data-prueba=mis-expedientes]")).to_contain_text(folio)
    A.nota("Solo ve <b>su</b> expediente.", 300, "HU-4.1")
    A.resaltar(page.locator("[data-prueba=mis-expedientes]"), 2400)
    A.clic(page.locator(f"a:has-text('{folio}')"), 900)
    A.nota("Envía su <b>aviso de término</b> de actividades.", 300, "HU-4.1")
    page.select_option("#form-envio-portal #id_tipo", "aviso_termino")
    A.esperar(400)
    A.llenar("#form-envio-portal #id_fecha_hecho", "2026-11-06", 300)
    A.escribir("#form-envio-portal #id_descripcion", "Concluimos los trabajos de la propuesta de actividades en las 10 ha.", 14)
    antes = A.vd.marca()
    A.clic(page.locator("#form-envio-portal button[type=submit]"), 1000)
    expect(page.locator(".alert-success")).to_contain_text("Envío registrado")
    A.nota("Cada envío deja su <b>acuse con la fecha y la hora</b>.", 300, "HU-4.1")
    A.resaltar(page.locator("[data-prueba=lista-envios]"), 3000)
    A.ver(A.vd.nuevos(antes)[:1], "Acuse del aviso de término", "El acuse que genera el sistema al recibir el aviso por el "
          "portal.", ms=5000)
    if page.locator("button:has-text('Salir')").count():
        A.clic(page.locator("button:has-text('Salir')"), 500)

    A.hora("2026-11-10 12:00")
    A.entrar("del_amecameca", "la Delegación", "HU-4.1")
    A.nota("La persona lleva en persona su <b>Informe Final</b> (FO-PB-509-A) a la Delegación: la entrega en ventanilla tiene "
           "el mismo registro.", 300, "HU-4.1")
    A.ver([("Informe Final FO-PB-509-A", A.leer(CC / "06_comprobacion_en_ventanilla" / "informe_final_FO_PB_509_A.pdf"))],
          "El Informe Final de actividades", "Documento de prueba: el Informe Final firmado por la persona beneficiaria y el "
          "personal comisionado (carpeta 06_comprobacion_en_ventanilla/).", sup="Documento de prueba", ms=6000, paginas=2)
    A.ir(f"/recepcion/expediente/{folio}/?pestana=ejecucion", 700)
    form = page.locator("#form-entrega")
    if form.locator("summary").count() and not form.locator("select").first.is_visible():
        A.clic(form.locator("summary").first, 400)
    page.select_option("#form-entrega #id_tipo", "informe_final")
    A.esperar(400)
    A.subir("#form-entrega input[type=file]", CC / "06_comprobacion_en_ventanilla" / "informe_final_FO_PB_509_A.pdf", 500)
    A.escribir("#form-entrega #id_persona_entrega", "Carlos Alberto Mendoza Soto", 16)
    antes = A.vd.marca()
    A.clic(page.locator("#form-entrega button[type=submit]"), 1000)
    expect(page.locator(".alert-success")).to_contain_text(re.compile("[Ee]ntrega registrada"))
    A.nota("Queda quién entrega, quién recibe, la fecha, la hora y su acuse, junto al aviso que llegó por el portal.", 300,
           "HU-4.1")
    A.resaltar(page.locator("[data-prueba=comprobaciones]"), 3600)
    A.ver(A.vd.nuevos(antes)[:1], "Acuse de la entrega en ventanilla", "El acuse que genera el sistema al recibir el Informe "
          "Final en la Delegación.", ms=5000)
    A.ver_estado("Comprobación enviada", "HU-4.1")


def _verificacion(A):
    page = A.page
    folio = A.estado["folio"]
    A.hora("2026-11-12 10:00")
    A.tarjeta_hu("HU-4.2")
    A.entrar("del_amecameca", "la Delegación", "HU-4.2")
    A.ir(f"/recepcion/expediente/{folio}/?pestana=ejecucion", 700)
    revisar = page.locator("[data-prueba=comprobaciones] button:has-text('Marcar como revisado')")
    if revisar.count():
        A.nota("Marca como revisado lo que llegó por el portal.", 300, "HU-4.2")
        for _ in range(revisar.count()):
            A.clic(revisar.first, 900)
    A.nota("Antes de ir a campo, una <b>revisión satelital</b> preliminar del polígono con los rásters de la Calculadora "
           "forestal: solo informa, no cambia el estado.", 300, "HU-4.2")
    tarjeta_sat = page.locator("[data-prueba=tarjeta-revision-satelital]")
    if page.locator("[data-prueba=boton-revision-satelital]").count():
        A.clic(page.locator("[data-prueba=boton-revision-satelital]"), 2500)
        page.wait_for_load_state("networkidle")
    A.resaltar(tarjeta_sat, 3600)
    if page.locator("[data-prueba=resultado-satelital]").count():
        A.nota("Aquí la revisión satelital <b>no es concluyente</b>: lo que decide es la verificación en campo.", 300, "HU-4.2")
        A.resaltar(page.locator("[data-prueba=resultado-satelital]").first, 3000)
    A.nota("Registra el resultado de la <b>verificación en campo</b>: minuta, fecha, técnico y <b>superficie verificada</b> "
           "(carpeta <code>07_verificacion_en_campo/</code>).", 300, "HU-4.2")
    A.resaltar(page.locator("[data-prueba=plazo-entrega-verificacion]"), 2400)
    A.ver([("Minuta de la verificación en campo", A.leer(CC / "07_verificacion_en_campo" / "minuta_verificacion_campo_CC.pdf"))],
          "Minuta de la verificación en campo", "Documento de prueba: la minuta de la verificación con la superficie "
          "verificada (carpeta 07_verificacion_en_campo/).", sup="Documento de prueba", ms=6000)
    form = page.locator("#form-verificacion")
    opciones = form.locator("#id_tipo_documento option").evaluate_all("os => os.map(o => [o.value, o.textContent])")
    valor = next((v for v, t in opciones if "minuta" in (v + t).lower()), None) or next(v for v, _t in opciones if v)
    A.apuntar(form.locator("#id_tipo_documento"), 200)
    page.select_option("#form-verificacion #id_tipo_documento", valor)
    A.esperar(300)
    A.subir("#form-verificacion #id_archivo", CC / "07_verificacion_en_campo" / "minuta_verificacion_campo_CC.pdf", 400)
    A.llenar("#form-verificacion #id_fecha_visita", "2026-11-11", 300)
    if form.locator("#id_tecnico").count():
        A.elegir("#form-verificacion #id_tecnico", "Morales Reyes")
    from nucleo import montos
    aprobada = montos.superficie_aprobada(A.exp())
    sup = form.locator("#id_superficie_verificada")
    if sup.count():
        A.escribir(sup, f"{aprobada:.4f}".rstrip("0").rstrip("."), 60)
    A.escribir("#form-verificacion #id_observaciones", "Actividades de la propuesta FO-PB-520-B cumplidas en toda la superficie.",
               12)
    antes = A.vd.marca()
    A.clic(page.locator("#form-verificacion button[type=submit]"), 1100)
    expect(page.locator(".alert-success")).to_contain_text("Verificación registrada")
    A.nota("Resultado: <b>cumple</b>, superficie verificada y su ajuste, entregado <b>en plazo</b>, con su acuse.", 300, "HU-4.2")
    A.resaltar(page.locator("[data-prueba=verificacion]").first, 4000)
    A.ver(A.vd.nuevos(antes)[:1], "Acuse de la verificación", "El acuse que genera el sistema con el resultado de la "
          "verificación en campo.", ms=5500)
    A.ver_estado("Verificada", "HU-4.2")


def _segunda_ministracion(A):
    page = A.page
    A.hora("2026-11-17 10:00")
    A.marca("Segunda ministración (30 %) · HU-5.1 y HU-5.2", "Dirección y Administración y Finanzas", "Omar y Cin")
    A.entrar("dir_drff", "la Dirección", "HU-5.1")
    A.abrir()
    A.siguiente_paso("Solicitar la ministración 2")
    A.nota("La <b>segunda ministración</b> (30 %) se solicita con la verificación en campo como soporte, conforme a lo "
           "verificado.", 300, "HU-5.1")
    A.resaltar(page.locator("[data-prueba=solicitud-m2]"), 3600)
    A.clic(page.locator("[data-prueba=form-envio-m2] button"), 1000)
    expect(page.locator("[data-prueba=solicitud-m2] [data-prueba=estado-solicitud]")).to_contain_text("Enviada")
    A.resaltar(page.locator("[data-prueba=solicitud-m2]"), 2200)
    A.hora("2026-11-18 10:00")
    _pagar(A, 2, "SPEI-CC-2026-0002", "2026-11-18")
    A.ver_estado("pagada|concluidas", "HU-5.2")


def _cierre(A):
    page = A.page
    folio = A.estado["folio"]
    A.hora("2026-11-25 10:00")
    A.tarjeta_hu("HU-6.3")
    A.entrar("dir_drff", "la Dirección", "HU-6.3")
    A.abrir()
    if page.locator("#form-concluir").count() == 0:
        A.pestana("ejecucion", 500)
    if page.locator("#form-concluir button").count():
        A.nota("Pagadas las dos ministraciones, la Dirección da por <b>concluidas las actividades</b>.", 300, "HU-6.3")
        A.clic(page.locator("#form-concluir button"), 1000)
    A.ir(f"/recepcion/expediente/{folio}/", 400)
    A.pestana("seguimiento", 900)
    A.nota("Los <b>resultados finales</b> del expediente: aprobado, verificado y pagado coinciden.", 300, "HU-6.3")
    A.resaltar(page.locator("[data-prueba=resultados-expediente]"), 4000)
    A.clic(page.locator("[data-prueba=cerrar-expediente]"), 1000)
    expect(page.locator("[data-prueba=expediente-cerrado]")).to_contain_text("25/11/2026")
    A.resaltar(page.locator("[data-prueba=expediente-cerrado]"), 2400)
    A.ver_estado("Ejercicio cerrado", "HU-6.3")

    A.hora("2026-11-26 10:00")
    A.menu("Cierre del ejercicio", 900)
    A.clic(page.locator("[data-programa=CC] a.btn"), 900)
    A.nota("En el cierre del ejercicio de CC, el expediente aparece <b>cerrado con resultados finales</b>; se publica el "
           "<b>padrón</b>.", 300, "HU-6.3", fecha=True)
    A.resaltar(page.locator(f"tr[data-folio='{folio}']"), 2800)
    antes = A.vd.marca()
    A.clic(page.locator("[data-prueba=publicar-padron]"), 1000)
    expect(page.locator("[data-prueba=padron-publicado]")).to_contain_text("26/11/2026")
    A.resaltar(page.locator("[data-prueba=padron-publicado]"), 2400)
    A.hora("2026-11-27 10:00")
    page.reload()
    page.wait_for_load_state("networkidle")
    A.nota("Y se envía el <b>informe anual</b> al Comité, con la fecha y la hora.", 300, "HU-6.3", fecha=True)
    A.clic(page.locator("[data-prueba=enviar-informe]"), 1000)
    expect(page.locator("[data-prueba=informe-enviado]")).to_contain_text("27/11/2026")
    A.resaltar(page.locator("[data-prueba=informe-enviado]"), 2800)
    A.ver(A.vd.nuevos(antes)[:3], "Padrón e informe anual", "Lo que genera el sistema al cerrar: el acuse de la publicación "
          "del padrón y el informe anual que se envía al Comité.")

    A.hora("2026-11-30 10:00")
    A.entrar("comite", "la Secretaría Técnica del Comité", "HU-6.3")
    A.nota("La Secretaría Técnica registra la <b>recepción del informe</b> anual.", 300, "HU-6.3")
    A.resaltar(page.locator("[data-prueba=panel-informes-por-recibir]"), 2200)
    A.clic(page.locator("[data-prueba=panel-informes-por-recibir] a").first, 900)
    A.escribir("[data-prueba=form-recepcion] #id_observaciones", "Se presentará en la próxima sesión de seguimiento del Comité.", 12)
    A.clic(page.locator("[data-prueba=form-recepcion] button[type=submit]"), 1000)
    expect(page.locator("[data-prueba=informe-recepcion]")).to_contain_text("Recibido")
    A.resaltar(page.locator("[data-prueba=informe-recepcion]"), 2600)

    A.salir()
    A.ir("/padron/", 600)
    A.nota("Cualquier persona consulta el <b>padrón</b> sin iniciar sesión; nunca muestra CURP, domicilio ni cuentas.", 300,
           "HU-6.3")
    A.clic(page.locator("text=Ver el padrón").first, 900)
    A.resaltar(page.locator(f"[data-prueba=padron-filas] tr[data-folio='{folio}']"), 3200)
    A.ir("/portal/consulta/", 600)
    A.nota("Y la persona consulta su expediente con su <b>folio y el código</b> de consulta de su acuse.", 300, "HU-6.3")
    A.escribir("#folio", folio, 30)
    A.escribir("#codigo", A.estado["consulta"], 50)
    A.clic(page.locator("button[type=submit]"), 900)
    A.resaltar(page.locator("[data-prueba=estado-portal]"), 2600)
    if page.locator("button:has-text('Terminar la consulta')").count():
        A.clic(page.locator("button:has-text('Terminar la consulta')"), 500)


def _final(A):
    page = A.page
    folio = A.estado["folio"]
    A.marca("Bitácora y trazabilidad del trámite")
    A.entrar("dir_drff", "la Dirección", None)
    A.ir(f"/recepcion/expediente/{folio}/", 500)
    A.pestana("bitacora", 900)
    A.nota("La <b>bitácora</b> cuenta toda la historia del expediente: cada estado, con la unidad, la fecha y la hora.", 300)
    A.resaltar(page.locator("#tabla-bitacora"), 5200)
    page.mouse.wheel(0, 900)
    A.esperar(2500)
    A.pestana("trazabilidad", 900)
    A.nota("Y la <b>trazabilidad</b> (criterio de las 15 historias): quién hizo cada cambio, con fecha, hora y los valores "
           "anteriores y nuevos.", 300)
    A.resaltar(page.locator("#tabla-trazabilidad"), 5200)

    A.marca("Historias que no aparecen en este trámite")
    filas = [("HU-2.4", "Acuerdos de incidentes y reasignaciones", "Solo si hay un incidente (desistimiento, baja…)"),
             ("HU-6.1", "Lista de espera y sustituciones", "Solo si se libera recurso"),
             ("HU-6.2", "Incumplimientos y reintegros", "Solo si hay omisiones o una cancelación"),
             ("HU-3.4", "Entrega de planta", "CC no entrega planta (es de RHF y PS)"),
             ("HU-4.3", "Evaluación de reportes", "Es de Guardabosques (PEG)"),
             ("HU-5.3", "Entrega de cheques", "Es de PSAHEM (CC paga por transferencia)"),
             ("HU-7.1 a 7.5", "Calculadora forestal", "Herramienta aparte; en CC alimenta la revisión satelital")]
    cuerpo = "".join(f"<tr><td><b>{h}</b></td><td>{e(t)}</td><td>{e(p)}</td><td>{RESPONSABLE.get(h, 'Angel y Cin')}</td></tr>"
                     for h, t, p in filas)
    A.tarjeta(f"<div class='cuerpo'><table><tr><th>Historia</th><th>Qué hace</th><th>Por qué no está aquí</th>"
              f"<th>Responsable</th></tr>{cuerpo}</table>"
              "<p style='font-size:18px;margin-top:14px'>Un trámite de CC sin incidentes recorre <b>15 de las 26 historias</b>. "
              "Las demás se ven en los videos de los sprints y de los otros programas.</p></div>", 13000,
              titulo="Historias que no aparecen en este trámite")
    A.marca("Resumen")
    A.tarjeta("<div class='cuerpo'><ul class='grande'>"
              f"<li>Una solicitud de CC (<b>{folio}</b>) de la ventanilla al ejercicio cerrado: 15 historias, cinco unidades "
              "(Delegación, Dirección, Unidad Jurídica, Comité y Finanzas) y la persona beneficiaria en el portal.</li>"
              "<li>Datos y archivos de <code>datos_prueba_programas/CC/</code> capturados en pantalla; acuse de recepción con "
              "e.firma.</li>"
              "<li>Pagos de 70 % y 30 % por transferencia; padrón publicado e informe anual al Comité.</li>"
              "<li>Cada paso deja su acuse, fecha y hora en la bitácora y en la trazabilidad.</li></ul></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span class='r'>PROBOSQUE · Programas 2026</span>"
              "</div>", 11000, titulo="Resumen")
