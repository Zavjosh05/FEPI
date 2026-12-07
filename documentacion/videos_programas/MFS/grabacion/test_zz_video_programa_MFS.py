"""Graba el video del programa Manejo Forestal Sustentable (MFS) con todo su trámite (W-45). No es una prueba del proyecto.

Una sola solicitud de MFS (Ejido San Antonio Zoyatzingo, predio «Ejido Bosque Los Volcanes», ETF 3, 120 ha) recorre por la
interfaz todas las etapas que aplican al programa, llenando en pantalla los datos y archivos de
``datos_prueba_programas/MFS/`` en el orden de su ``GUIA_DE_LLENADO_MFS.pdf`` / ``datos_captura.json``: registro con el
formato FO-PB-501-B y la e.firma de la ventanilla, requisitos con el polígono Shapefile, ubicación y visita técnica,
envío, validación, dictámenes técnico y jurídico, sesión del Comité, publicación y notificación, modelo de contrato,
contrato y su formalización propia (contrato de servicios técnicos y carta compromiso), oficio y cuenta mancomunada,
solicitud y pago de la primera ministración, acceso del prestador al portal y envío de la Bitácora, revisión del
entregable por el área, segunda ministración, conclusión de actividades, cierre del expediente, padrón e informe anual.

Cada paso ocurre en su fecha con el reloj simulado (``nucleo.reloj``), siguiendo el calendario de la Convocatoria de MFS
(recepción hasta el 27-mar-2026, Comité hasta el 24-jun, firma hasta el 15-jul). La fecha simulada se ve arriba a la
derecha. Como el reloj está en 2026 y los certificados de ``firma_electronica/`` se emitieron en diciembre de 2026, el
guion vuelve a emitir el par de la ventanilla (misma persona, RFC, CURP y contraseña) y su AC de prueba con vigencia desde
enero de 2026; la AC se configura solo para esta grabación (``settings.EFIRMA_AC_DIR``).

Lleva subtítulos, cursor visible, resaltado de lo que se explica y una tarjeta por historia con su texto y criterios
(de ``especificacion/modelo.json``), la unidad que la opera y su responsable de desarrollo.

Se corre desde ``sistema/`` (ver ``Indice_del_video.md``). Con RAPIDO=1 las esperas se acortan, no se graba y se deja una
captura por cada elemento resaltado.
"""
import base64
import html
import json
import os
import re
import shutil
import time
from datetime import datetime, timezone as dt_timezone
from pathlib import Path

import pytest
from django.utils import timezone
from playwright.sync_api import expect

# El guion vive fuera de sistema/pruebas: trae aquí las fixtures de las pruebas y de los recorridos de navegador.
from pruebas.conftest import *  # noqa: F401,F403,E402
from pruebas.e2e.conftest import *  # noqa: F401,F403,E402

pytestmark = [pytest.mark.navegador, pytest.mark.timeout(5400)]

APP = Path("/app")
SALIDA = Path("/video/salida")
DATOS = Path("/datos_programas/MFS")
FIRMA = Path("/datos_programas/firma_electronica")
ANCHO, ALTO = 1280, 720
VERDE = "#1e4d2b"
RAPIDO = os.environ.get("RAPIDO") == "1"
CONTRASENA_EFIRMA = "Probosque2026"          # la de los .key de prueba (solo pruebas locales)
CONTRASENA_PORTAL = "Portal-Prueba-2026"

ESPEC = json.loads((APP / "especificacion" / "modelo.json").read_text(encoding="utf-8"))
MODELO = {h["id"]: h for h in ESPEC["historias"]}
CAPTURA = json.loads((DATOS / "datos_captura.json").read_text(encoding="utf-8"))
MODULOS = {"1": "Módulo 1 · Recepción y expediente", "2": "Módulo 2 · Dictamen y Comité",
           "3": "Módulo 3 · Publicación y contrato", "4": "Módulo 4 · Ejecución y verificación", "5": "Módulo 5 · Pagos",
           "6": "Módulo 6 · Seguimiento y cierre"}
# Unidad de PROBOSQUE que opera cada historia en MFS.
UNIDAD = {"HU-1.1": "Delegación Regional Forestal Amecameca (ventanilla)",
          "HU-1.2": "Delegación Regional Forestal Amecameca",
          "HU-1.3": "Delegación Regional Forestal Amecameca, con el prestador de servicios forestales (RFN)",
          "HU-1.4": "Dirección de Restauración y Fomento Forestal (Instancia Ejecutora de MFS)",
          "HU-2.1": "Dirección de Restauración y Fomento Forestal",
          "HU-2.2": "Unidad Jurídica",
          "HU-2.3": "Comité del programa (Secretaría Técnica)",
          "HU-3.1": "Dirección de Restauración y Fomento Forestal (publica) y Delegación (notifica)",
          "HU-3.2": "Dirección de Restauración y Fomento Forestal, con la Unidad Jurídica (valida el modelo)",
          "HU-3.3": "Delegación Regional Forestal Amecameca",
          "HU-5.1": "Delegación (oficio y cuenta) y Dirección de Restauración y Fomento Forestal (solicitud)",
          "HU-5.2": "Dirección de Administración, Finanzas y de Gestión Documental",
          "HU-4.1": "Prestador de servicios forestales en el portal (o la Delegación en ventanilla)",
          "HU-4.2": "Dirección de Restauración y Fomento Forestal (en MFS revisa la Bitácora; no hay visita)",
          "HU-6.3": "Dirección de Restauración y Fomento Forestal y Secretaría Técnica del Comité",
          "traza": "Todas las unidades"}
# Responsables de desarrollo (índices de los videos de los sprints 1, 2 y 3).
RESPONSABLE = {"HU-1.1": "Omar", "HU-1.2": "Omar", "HU-1.3": "Omar", "HU-1.4": "Omar", "HU-2.1": "Cin", "HU-2.2": "Cin",
               "HU-2.3": "Joshua", "HU-3.1": "Joshua", "HU-3.2": "Cin", "HU-3.3": "Omar", "HU-5.1": "Omar",
               "HU-5.2": "Cin", "HU-4.1": "Omar", "HU-4.2": "Omar", "HU-6.3": "Joshua", "traza": "Joshua"}
TRAZA = "En la pestaña «Trazabilidad» del expediente: quién hizo cada cambio, con fecha, hora y valores anteriores y nuevos."
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
         "diciembre"]

INIT = r"""
(() => {
  const css = `#vid-nota{position:fixed;left:50%;transform:translateX(-50%);bottom:16px;width:max-content;max-width:1180px;
    background:rgba(16,36,22,.93);color:#fff;font:600 20px/1.38 'DejaVu Sans',sans-serif;padding:11px 22px;border-radius:10px;
    z-index:2147483646;box-shadow:0 4px 18px rgba(0,0,0,.35);display:none;text-align:left}
    #vid-nota b.hu{background:#f0a020;color:#1b1b1b;border-radius:6px;padding:1px 8px;margin-right:10px;font-size:16px}
    #vid-fecha{position:fixed;right:14px;top:64px;background:#fff8e6;color:#5a3d00;border:2px solid #f0a020;border-radius:8px;
    font:700 15px/1.2 'DejaVu Sans',sans-serif;padding:5px 10px;z-index:2147483645;box-shadow:0 2px 8px rgba(0,0,0,.2);display:none}
    #vid-cursor{position:fixed;width:24px;height:24px;border-radius:50%;background:rgba(240,160,32,.5);border:2px solid #b86f00;
    z-index:2147483647;pointer-events:none;transform:translate(-50%,-50%);transition:left .18s,top .18s;left:-60px;top:-60px}`;
  function montar(){
    if (document.getElementById('vid-nota') || !document.body) return;
    const s = document.createElement('style'); s.textContent = css; document.head.appendChild(s);
    const n = document.createElement('div'); n.id = 'vid-nota'; document.body.appendChild(n);
    const f = document.createElement('div'); f.id = 'vid-fecha'; document.body.appendChild(f);
    const c = document.createElement('div'); c.id = 'vid-cursor'; document.body.appendChild(c);
    try {
      const g = sessionStorage.getItem('vid-nota'); if (g) { n.innerHTML = g; n.style.display = 'block'; }
      const d = sessionStorage.getItem('vid-fecha'); if (d && !document.body.dataset.tarjeta) { f.innerHTML = d; f.style.display = 'block'; }
      const p = sessionStorage.getItem('vid-pos'); if (p) { const [x, y] = p.split(','); c.style.left = x + 'px'; c.style.top = y + 'px'; }
    } catch (e) {}
    document.addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px';
      try { sessionStorage.setItem('vid-pos', e.clientX + ',' + e.clientY); } catch (x) {} }, true);
  }
  function acomodar(){
    const f = document.getElementById('vid-fecha'); if (!f) return;
    let top = 64;
    document.querySelectorAll('#mensajes .alert').forEach(a => { const r = a.getBoundingClientRect();
      if (r.height && r.right > window.innerWidth - 420) top = Math.max(top, r.bottom + 6); });
    f.style.top = top + 'px';
  }
  setInterval(acomodar, 250);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', montar); else montar();
  window.__nota = (h) => { montar(); const n = document.getElementById('vid-nota'); if (!n) return;
    try { sessionStorage.setItem('vid-nota', h || ''); } catch (e) {}
    if (!h) { n.style.display = 'none'; return; } n.innerHTML = h; n.style.display = 'block'; };
  window.__fecha = (h) => { montar(); const f = document.getElementById('vid-fecha'); if (!f) return;
    try { sessionStorage.setItem('vid-fecha', h || ''); } catch (e) {}
    if (!h) { f.style.display = 'none'; return; } f.innerHTML = h; f.style.display = 'block'; };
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
        display: flex; justify-content: space-between; gap: 30px; }}
.ok li {{ list-style: none; position: relative; }}
.ok li::before {{ content: '✓'; position: absolute; left: -26px; color: #1f8a3b; font-weight: bold; }}
.ok .ev {{ display: block; font-size: 15px; color: #555; margin-top: 1px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 16px; background: #fff; }}
th {{ background: {VERDE}; color: #fff; text-align: left; padding: 6px 10px; }}
td {{ border-bottom: 1px solid #dde3dd; padding: 5px 10px; }}
.chip {{ display: inline-block; padding: 2px 10px; border-radius: 12px; font-size: 14px; font-weight: bold; }}
.si {{ background: #d4ecd9; color: #14532d; }} .no {{ background: #eceae4; color: #555; }}
.grande {{ font-size: 23px; line-height: 1.5; }}
.unidad {{ background: #fff8e6; border: 1px solid #f0c36a; border-radius: 6px; padding: 8px 14px; font-size: 17px;
          margin-top: 14px; }}
.pie {{ position: absolute; bottom: 16px; left: 46px; right: 46px; font-size: 18px; text-align: center; color: #222; }}
.salto {{ display: flex; flex-direction: column; align-items: center; justify-content: center; height: 520px; }}
.salto .dia {{ font-size: 46px; font-weight: bold; color: {VERDE}; }}
.salto .que {{ font-size: 24px; margin-top: 18px; color: #333; max-width: 1000px; text-align: center; line-height: 1.45; }}
"""


def e(t):
    return html.escape(str(t))


def pruebas_de(clave):
    nombre = "test_" + clave.lower().replace("-", "_").replace(".", "_")
    return sum(len(re.findall(r"^\s*def test_", f.read_text(encoding="utf-8"), re.M))
               for f in (APP / "pruebas").rglob(f"{nombre}*.py"))


def fecha_larga(momento):
    m = timezone.localtime(momento)
    return f"{m.day} de {MESES[m.month - 1]} de {m.year}"


def _efirma_vigente_desde_enero(tmp):
    """AC de prueba y par e.firma de la ventanilla (Laura Mendoza Ruiz, del_amecameca) vigentes desde el 2-ene-2026, con la
    misma identidad y contraseña que los de ``datos_prueba_programas/firma_electronica/``; devuelve (dir_ac, cer, key)."""
    from nucleo import firma_electronica as fe

    class _Enero(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 1, 2, 12, 0, tzinfo=dt_timezone.utc)

    original = fe.datetime
    fe.datetime = _Enero
    try:
        ac_cert, ac_key, ac_der = fe.generar_ac_prueba(dias_vigencia=1825)
        cer, key, _ = fe.generar_efirma_prueba("LAURA MENDOZA RUIZ", rfc="MERL820418AB1", curp="MERL820418MMCNDR03",
                                               contrasena=CONTRASENA_EFIRMA, dias_vigencia=730, ac_cert=ac_cert,
                                               ac_key=ac_key)
    finally:
        fe.datetime = original
    dir_ac = tmp / "ac_prueba"
    dir_ac.mkdir()
    (dir_ac / "ac_prueba_probosque.cer").write_bytes(ac_der)
    dir_firma = tmp / "firma_electronica"
    dir_firma.mkdir()
    (dir_firma / "certificado_prueba_probosque.cer").write_bytes(cer)
    (dir_firma / "llave_privada_prueba_probosque.key").write_bytes(key)
    return dir_ac, dir_firma / "certificado_prueba_probosque.cer", dir_firma / "llave_privada_prueba_probosque.key"


def test_zz_video_programa_MFS(datos_e2e, browser, live_server, contrasena, settings, tmp_path):
    from nucleo import reloj

    dir_ac, cer, key = _efirma_vigente_desde_enero(tmp_path)
    settings.EFIRMA_AC_DIR = str(dir_ac)
    settings.EFIRMA_PERMITIR_AC_PRUEBA = True

    base = live_server.url
    crudo = SALIDA / "crudo"
    shutil.rmtree(crudo, ignore_errors=True)
    SALIDA.mkdir(parents=True, exist_ok=True)
    for viejo in SALIDA.glob("r*.png"):
        viejo.unlink()
    opciones = dict(viewport={"width": ANCHO, "height": ALTO}, locale="es-MX", timezone_id="America/Mexico_City",
                    accept_downloads=True)
    if not RAPIDO:
        opciones.update(record_video_dir=str(crudo), record_video_size={"width": ANCHO, "height": ALTO})
    ctx = browser.new_context(**opciones)
    ctx.add_init_script(INIT)
    ctx.add_init_script("try { localStorage.setItem('probosque.avisos-abiertos', '[\"*\"]') } catch (e) {}")
    page = ctx.new_page()
    page.set_default_timeout(30000)
    t0 = time.monotonic()
    marcas = []
    plan = {"ms": 0}
    fotos = {"n": 0}

    def esperar(ms):
        plan["ms"] += ms
        page.wait_for_timeout(ms if not RAPIDO else min(ms, 60))

    def marca(titulo, quien="—", unidad="—"):
        marcas.append((round(time.monotonic() - t0), titulo, quien, unidad, round(plan["ms"] / 1000)))

    def foto():
        if RAPIDO:
            fotos["n"] += 1
            page.screenshot(path=str(SALIDA / f"r{fotos['n']:03d}.png"))

    def nota(texto, ms=3800, hu=None):
        h = (f"<b class='hu'>{hu}</b>" if hu else "") + texto
        for _ in range(4):
            try:
                page.wait_for_load_state("load")
                page.evaluate("h => window.__nota && window.__nota(h)", h)
                break
            except Exception:
                page.wait_for_timeout(400)
        if ms:
            esperar(ms)

    def fecha_chip():
        ahora = timezone.localtime(timezone.now())
        for _ in range(4):
            try:
                page.wait_for_load_state("load")
                page.evaluate("h => window.__fecha && window.__fecha(h)",
                              f"Fecha del trámite: {ahora:%d/%m/%Y} · {ahora:%H:%M} h")
                return
            except Exception:
                page.wait_for_timeout(400)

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
            loc.first.evaluate("el => { const r = el.getBoundingClientRect();"
                               " if (r.bottom > 590) window.scrollBy(0, r.bottom - 470); }")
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
        apuntar(el, 400)
        try:
            el.click(timeout=5000)
        except Exception:
            loc.first.click(force=True)
        esperar(ms)

    def escribir(selector, texto, retardo=22):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 200)
        loc.click(force=True)
        loc.fill("")
        loc.press_sequentially(str(texto), delay=retardo if not RAPIDO else 0)

    def subir(selector, ruta, ms=600):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 250)
        loc.set_input_files(str(ruta))
        esperar(ms)

    def tarjeta(cuerpo, ms, sup="PROBOSQUE · Programas 2026", titulo=""):
        page.evaluate("() => { try { sessionStorage.removeItem('vid-nota') } catch (e) {} }") if page.url.startswith("http") else None
        page.set_content(f"<!doctype html><html lang='es'><head><meta charset='utf-8'><style>{CSS_TARJETA}</style></head>"
                         f"<body data-tarjeta='1'><div class='barra'><div class='sup'>{sup}</div><h1>{titulo}</h1></div>{cuerpo}"
                         "</body></html>")
        page.evaluate("() => { const f = document.getElementById('vid-fecha'); if (f) f.style.display = 'none';"
                      " const n = document.getElementById('vid-nota'); if (n) n.style.display = 'none'; }")
        foto()
        esperar(ms)

    def tarjeta_hu(clave, ms=None, capitulo=None, nota_extra=""):
        h = MODELO[clave]
        criterios = h["criterios"]
        marca(capitulo or f"{clave} · {h['titulo']}", RESPONSABLE[clave], UNIDAD[clave])
        crit = "".join(f"<li>{e(c)}</li>" for c in criterios)
        extra = f"<p style='font-size:16px;color:#444;margin:10px 0 0'>{nota_extra}</p>" if nota_extra else ""
        cuerpo = (f"<div class='cuerpo'><div class='historia'>{e(h['texto'])}</div>"
                  f"<h2>Criterio{'s' if len(criterios) > 1 else ''} de aceptación</h2><ol>{crit}</ol>"
                  f"<div class='unidad'><b>Unidad que la opera en MFS:</b> {e(UNIDAD[clave])}</div>{extra}</div>"
                  f"<div class='meta'><span><b>Responsable de desarrollo: {RESPONSABLE[clave]}</b></span>"
                  f"<span>{h['puntos']} puntos · sprint {h['sprint']}</span></div>")
        tarjeta(cuerpo, ms or 7000 + 2000 * len(criterios), sup=e(MODULOS[clave[3]]), titulo=f"{clave} · {e(h['titulo'])}")

    def tarjeta_ok(clave, evidencias, ms=None):
        h = MODELO[clave]
        criterios = h["criterios"]
        assert len(evidencias) == len(criterios), (clave, len(evidencias), len(criterios))
        items = "".join(f"<li>{e(c)}<span class='ev'>{ev}</span></li>" for c, ev in zip(criterios, evidencias))
        cuerpo = (f"<div class='cuerpo'><h2>Cómo se cumple en MFS</h2><ul class='ok'>{items}</ul></div>"
                  f"<div class='meta'><span>Pruebas automáticas de la historia: {pruebas_de(clave)}</span>"
                  f"<span><b>Responsable: {RESPONSABLE[clave]}</b> · {e(UNIDAD[clave])}</span></div>")
        tarjeta(cuerpo, ms or 4200 + 2300 * len(criterios), sup=f"{clave} · {e(h['titulo'])}", titulo="Criterios cumplidos")

    def responsable(clave):
        nota(f"Opera: <b>{e(UNIDAD[clave])}</b> · desarrolló: <b>{RESPONSABLE[clave]}</b>.", 2200, clave)

    def ver_documentos(docs, titulo, pie, sup="Documento que genera el sistema", ms=7000, paginas=1):
        from pruebas import vista_documentos as vd

        if not docs:
            print("AVISO: no hay documentos para mostrar:", titulo)
            return
        volver = page.url
        tarjeta(vd.tarjeta_html(docs[:4], paginas=paginas) + f"<div class='pie'>{pie}</div>", ms, sup=sup, titulo=titulo)
        page.goto(volver)
        page.wait_for_load_state("networkidle")
        fecha_chip()
        esperar(500)

    def ver_archivos(rutas, titulo, pie, ms=6500, paginas=1):
        ver_documentos([(Path(r).name, Path(r).read_bytes()) for r in rutas], titulo, pie, sup="Archivo de datos_prueba_programas/MFS",
                       ms=ms, paginas=paginas)

    def entrar(usuario, quien):
        page.context.clear_cookies()
        page.goto(f"{base}/entrar/")
        fecha_chip()
        nota(f"Entra <b>{quien}</b> (usuario <code>{usuario}</code>).", 1300)
        escribir("#id_username", usuario, 40)
        page.fill("#id_password", contrasena)
        esperar(250)
        clic(page.locator("button[type=submit]"), 300)
        page.wait_for_url("**/bandeja/**")
        fecha_chip()
        esperar(700)
        nota("", 0)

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
        fecha_chip()

    def bandeja():
        menu("Bandeja", 300)
        page.wait_for_url("**/bandeja/**")
        esperar(500)

    ultimo = {}

    def en_tarjeta():
        return page.locator("body[data-tarjeta]").count() > 0

    def abrir_expediente(folio, ms=900):
        if en_tarjeta():
            page.goto(f"{base}/bandeja/")
            fecha_chip()
        elif "/bandeja/" not in page.url:
            bandeja()
        enlace = page.locator(f"#tabla-bandeja a:has-text('{folio}')")
        if not enlace.count():
            page.goto(f"{base}/bandeja/?alcance=todos&q={folio}")
            fecha_chip()
            esperar(700)
        if enlace.count():
            clic(enlace, 300)
        else:
            print("AVISO: expediente fuera de la bandeja, se abre directo", folio)
            page.goto(f"{base}/recepcion/expediente/{folio}/")
        page.wait_for_url(f"**/recepcion/expediente/{folio}/**")
        ultimo["exp"] = f"{base}/recepcion/expediente/{folio}/"
        fecha_chip()
        esperar(ms)

    def pestana(clave, ms=900):
        if en_tarjeta() and ultimo.get("exp"):
            page.goto(ultimo["exp"])
            fecha_chip()
            esperar(500)
        clic(page.locator(f"a[data-pestana={clave}]"), 200)
        page.wait_for_url(f"**pestana={clave}**")
        page.wait_for_load_state("networkidle")
        fecha_chip()
        esperar(ms)

    def siguiente_paso(texto, ms=900):
        if en_tarjeta() and ultimo.get("exp"):
            page.goto(ultimo["exp"])
            fecha_chip()
            esperar(500)
        boton = page.locator("[data-prueba=siguiente-paso] a")
        expect(boton).to_contain_text(texto)
        resaltar(boton, 900)
        clic(boton, ms)
        fecha_chip()

    def estado(texto):
        expect(page.locator("[data-prueba=estado]")).to_contain_text(texto)

    with reloj.en("2026-03-09 09:30") as rel:
        def dia(momento, que, ms=3800):
            """Salta el reloj simulado a ``momento`` con una tarjeta que lo dice."""
            rel.ir_a(momento)
            ahora = timezone.localtime(timezone.now())
            tarjeta(f"<div class='salto'><div class='dia'>{fecha_larga(ahora)} · {ahora:%H:%M} h</div>"
                    f"<div class='que'>{que}</div></div>", ms, sup="Calendario del trámite (reloj simulado)",
                    titulo="Avanza el calendario de MFS 2026")

        a = dict(page=page, base=base, rel=rel, dia=dia, esperar=esperar, marca=marca, nota=nota, resaltar=resaltar,
                 apuntar=apuntar, clic=clic, escribir=escribir, subir=subir, menu=menu, tarjeta=tarjeta, tarjeta_hu=tarjeta_hu,
                 responsable=responsable, tarjeta_ok=tarjeta_ok, entrar=entrar, ver=ver_documentos, ver_archivos=ver_archivos,
                 tmp=tmp_path, bandeja=bandeja, abrir=abrir_expediente, pestana=pestana, siguiente=siguiente_paso,
                 estado=estado, fecha_chip=fecha_chip, cer=cer, key=key, foto=foto)
        try:
            _recorrido(type("A", (), a))
        except Exception:
            page.screenshot(path=str(SALIDA / "error.png"), full_page=True)
            (SALIDA / "error.html").write_text(page.content(), encoding="utf-8")
            (SALIDA / "marcas_parcial.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
            raise
    video = page.video
    ctx.close()
    if video:
        shutil.copy(video.path(), SALIDA / "video_crudo.webm")
    (SALIDA / "marcas.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Duración planeada (s):", round(plan["ms"] / 1000), "· marcas:", marcas)


# =====================================================================================================================
def _recorrido(A):
    from nucleo.models import Expediente
    from pruebas import vista_documentos as vd

    page = A.page
    nota, resaltar, clic, escribir, esperar, subir = A.nota, A.resaltar, A.clic, A.escribir, A.esperar, A.subir
    entrar, abrir, pestana, siguiente, menu, estado = A.entrar, A.abrir, A.pestana, A.siguiente, A.menu, A.estado
    ver, dia = A.ver, A.dia
    datos = {c["name"]: c for s in CAPTURA["registro"] for c in s["campos"]}

    _apertura(A)

    # ======================= HU-1.1 · Registro =======================
    A.tarjeta_hu("HU-1.1", nota_extra="En MFS: formato FO-PB-501-B (versión 6) y FO-PB-502; el ejido se registra con su "
                 "Comisariado completo y el prestador de servicios forestales propuesto con su RFN.")
    entrar("del_amecameca", "la Delegación Regional Forestal Amecameca (ventanilla)")
    A.responsable("HU-1.1")
    nota("En la bandeja, <b>Registrar solicitud</b>. Se captura en el orden de la guía de llenado de MFS.", 400, "HU-1.1")
    clic(page.locator(".navbar a:has-text('Registrar solicitud')"), 500)
    page.wait_for_url("**/recepcion/registrar/")
    A.fecha_chip()
    esperar(600)
    folio = _registro(A, datos)
    exp = Expediente.objects.get(folio=folio)

    # ======================= HU-1.3 · Ubicación y visita =======================
    A.tarjeta_hu("HU-1.3", nota_extra="En MFS el polígono del estudio es el Shapefile (.zip) del requisito MFS-REQ-17; la "
                 "visita puede hacerla personal de la Delegación o un prestador con RFN vigente.")
    entrar("del_amecameca", "la Delegación Amecameca")
    A.responsable("HU-1.3")
    abrir(folio)
    pestana("ubicacion", 800)
    page.wait_for_selector("#mapa[data-listo='1']")
    esperar(900)
    nota("El Shapefile que se subió con el requisito <b>MFS-REQ-17</b> ya se ve en el mapa, sobre el municipio.", 600, "HU-1.3")
    resaltar(page.locator("#mapa"), 3400)
    nota("Paso 2 de la guía: el <b>archivo del terreno declarado</b> por el ejido.", 300, "HU-1.3")
    form_terreno = page.locator("form[action$='/terreno/'], form:has(button:has-text('Subir archivo del terreno'))").first
    subir(form_terreno.locator("input[type=file]"), DATOS / "02_ubicacion" / "terreno_declarado_amecameca.geojson")
    clic(form_terreno.locator("button[type=submit]"), 900)
    page.wait_for_selector("#mapa[data-listo='1']")
    A.fecha_chip()
    resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 2600)
    nota("Paso 3: se <b>asigna el técnico</b> de la visita. En MFS el catálogo trae también a los prestadores con RFN "
         "vigente.", 300, "HU-1.3")
    form = page.locator("[data-prueba=form-asignar-visita]")
    _elegir_opcion(A, form.locator("select[name=tecnico]"), r"Ortega Villalobos")
    page.fill("[data-prueba=form-asignar-visita] input[name=fecha_programada]", "2026-03-11")
    esperar(400)
    escribir(form.locator("input[name=lugar_reunion]"), "Casa ejidal de San Antonio Zoyatzingo, Amecameca")
    clic(form.locator("button[type=submit]"), 1000)
    A.fecha_chip()
    resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 2600)

    dia("2026-03-11 13:00", "El prestador hace la visita técnica de campo con el ejido; la Delegación registra su resultado.")
    entrar("del_amecameca", "la Delegación Amecameca")
    abrir(folio)
    pestana("ubicacion", 600)
    page.wait_for_selector("#mapa[data-listo='1']")
    nota("Paso 4: el <b>resultado de la visita</b>: fecha real, «Verificado: coincide», el polígono levantado en campo y la "
         "minuta.", 300, "HU-1.3")
    form = page.locator("[data-prueba=form-resultado-visita]")
    page.fill("[data-prueba=form-resultado-visita] input[name=fecha_realizada]", "2026-03-11")
    _elegir_opcion(A, form.locator("select[name=resultado]"), r"coincide")
    subir(form.locator("input[name=archivo_poligono]"), DATOS / "03_visita_tecnica" / "poligono_tecnico_coincide_amecameca.geojson")
    subir(form.locator("input[name=minuta]"), DATOS / "03_visita_tecnica" / "minuta_visita_tecnica_MFS.pdf")
    if form.locator("input[name=motivo_cambio]").count():
        escribir(form.locator("input[name=motivo_cambio]"), "Polígono levantado en la visita técnica de campo")
    if form.locator("textarea[name=observaciones]").count():
        escribir(form.locator("textarea[name=observaciones]"), "Recorrido con el Comisariado; linderos confirmados.")
    clic(form.locator("button[type=submit]"), 1200)
    page.wait_for_selector("#mapa[data-listo='1']")
    A.fecha_chip()
    nota("La tarjeta calcula el <b>traslape</b> con el terreno declarado y la <b>diferencia de superficie</b> (umbral de 10 %).",
         600, "HU-1.3")
    resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 4200)
    nota("El polígono vigente, con su superficie y quién lo levantó; el anterior queda en el historial.", 600, "HU-1.3")
    resaltar(page.locator("[data-prueba=poligono-vigente]"), 3000)
    if page.locator("#historial-poligonos").count():
        resaltar(page.locator("#historial-poligonos"), 2600)
    A.ver_archivos([DATOS / "03_visita_tecnica" / "minuta_visita_tecnica_MFS.pdf"], "Minuta de la visita técnica",
                   "La minuta de campo que se sube (documento de prueba de MFS).")
    A.tarjeta_ok("HU-1.3", _evidencias("HU-1.3", [
        "En pantalla: el Shapefile de MFS-REQ-17 y el polígono levantado en campo, sobre el municipio de Amecameca.",
        "En pantalla: superficie del polígono vigente y su comparación con la declarada; traslape y diferencia con su umbral.",
        "En pantalla: el polígono anterior queda en el historial y el nuevo es el vigente, con quién lo levantó y cuándo.",
        TRAZA]))

    # ======================= HU-1.2 · Revisión y envío =======================
    A.tarjeta_hu("HU-1.2")
    A.responsable("HU-1.2")
    abrir(folio)
    pestana("requisitos", 800)
    nota("Los requisitos se revisaron al registrar: entregados con su archivo, «Cumple» los que salen de lo capturado y "
         "«No aplica» los condicionales.", 600, "HU-1.2")
    resaltar(page.locator("[data-prueba=panel-envio]"), 3200)
    filas = page.locator("tbody.req-fila")
    if filas.count():
        resaltar(filas.nth(min(15, filas.count() - 1)), 2600)
    nota("Con todo revisado y la visita verificada, se envía el <b>expediente digital a la Dirección</b>.", 300, "HU-1.2")
    antes = vd.marca()
    clic(page.locator("[data-prueba=boton-enviar]"), 1000)
    page.wait_for_url("**pestana=documentos")
    A.fecha_chip()
    estado("En revisión de la Dirección")
    resaltar(page.locator("[data-prueba=estado]"), 2000)
    resaltar(page.locator("#tabla-acuses"), 2600)
    ver(vd.nuevos(antes)[:2], "Acuse del envío a la Dirección", "El acuse del envío del expediente digital, con fecha y hora.")
    A.tarjeta_ok("HU-1.2", _evidencias("HU-1.2", [
        "En pantalla: cada requisito con su estado (entregado, cumple o no aplica) y su archivo.",
        "En pantalla: el envío solo se habilitó con todos los requisitos revisados y la visita verificada; el expediente "
        "pasó a «En revisión de la Dirección» con su acuse.", TRAZA]))

    # ======================= HU-1.4 · Validación =======================
    dia("2026-03-13 10:00", "La Dirección de Restauración y Fomento Forestal recibe el expediente en su bandeja.")
    A.tarjeta_hu("HU-1.4")
    entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.responsable("HU-1.4")
    nota(f"El expediente {folio} está en su bandeja, «En revisión de la Dirección».", 300, "HU-1.4")
    resaltar(page.locator("#tabla-bandeja tr", has_text=folio), 2400)
    abrir(folio)
    clic(page.locator("a:has-text('Validar expediente')"), 900)
    page.wait_for_url("**/validar/")
    A.fecha_chip()
    nota("La pantalla de validación lista cada requisito con su documento. Si faltara algo, se marca y se emite el "
         "<b>aviso de faltantes</b> con su plazo; aquí está completo.", 600, "HU-1.4")
    resaltar(page.locator("form").filter(has=page.locator("button:has-text('Validar expediente')")).first, 4200)
    clic(page.locator("button:has-text('Validar expediente')"), 1000)
    page.wait_for_url("**pestana=validacion")
    A.fecha_chip()
    estado("Validado")
    resaltar(page.locator("[data-prueba=estado]"), 2400)
    A.tarjeta_ok("HU-1.4", _evidencias("HU-1.4", [
        "En pantalla: la Dirección revisó el expediente completo en su pantalla de validación.",
        "En pantalla: quedó «Validado · en dictamen» con fecha y hora; el aviso de faltantes con plazo se prueba en sus "
        "pruebas automáticas.",
        "En pantalla: sin faltantes no hay aviso; con faltantes, la Delegación lo notifica y reenvía.", TRAZA]))

    # ======================= HU-2.1 · Dictamen técnico =======================
    A.tarjeta_hu("HU-2.1")
    A.responsable("HU-2.1")
    pestana("dictamenes", 600)
    clic(page.locator("a:has-text('Elaborar dictamen técnico')"), 900)
    page.wait_for_url("**/dictamen/tecnico/**")
    page.wait_for_selector("#mapa[data-listo='1']")
    A.fecha_chip()
    nota("El dictamen técnico muestra el polígono, sus <b>traslapes</b> y la lista de verificación de MFS.", 600, "HU-2.1")
    resaltar(page.locator("[data-prueba=traslapes]"), 2600)
    resaltar(page.locator("#tabla-verificacion"), 3400)
    for criterio in page.locator("#tabla-verificacion tr[data-criterio]").all():
        si = criterio.locator("label[for$='-si']")
        if si.count():
            clic(si, 120)
    clic(page.locator("#id_resultado_0"), 300)
    from decimal import ROUND_DOWN, Decimal
    vigente = exp.poligonos.get(vigente=True).superficie_ha.quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    if page.locator("#id_superficie_factible_ha").count():
        nota(f"La superficie factible no puede pasar de la del polígono levantado en campo: <b>{vigente} ha</b> "
             "(se solicitaron 120 ha).", 300, "HU-2.1")
        escribir("#id_superficie_factible_ha", str(vigente))
        esperar(1800)
    escribir("#id_motivo", f"Predio con aptitud para el Programa de Manejo Forestal Maderable; {vigente} ha según el "
             "polígono levantado en la visita")
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar dictamen técnico')"), 1200)
    page.wait_for_url("**pestana=dictamenes")
    A.fecha_chip()
    resaltar(page.locator("[data-prueba=resumen-tecnico]"), 2800)
    ver(vd.nuevos(antes)[:2], "Dictamen técnico", "El dictamen técnico (DT) que genera el sistema: lista de verificación, "
        "superficie y resultado «Factible».")
    A.tarjeta_ok("HU-2.1", _evidencias("HU-2.1", [
        "En pantalla: la lista de verificación de MFS contestada criterio por criterio.",
        "En pantalla: el polígono y sus traslapes (ninguno) antes de dictaminar.",
        "En pantalla: resultado «Factible» con la superficie del polígono levantado (no la solicitada), su motivo y el PDF.",
        TRAZA]))

    # ======================= HU-2.2 · Dictamen jurídico =======================
    dia("2026-03-17 10:00", "La Unidad Jurídica dictamina la documentación legal del ejido.")
    A.tarjeta_hu("HU-2.2")
    entrar("juridica", "la Unidad Jurídica")
    A.responsable("HU-2.2")
    abrir(folio)
    pestana("dictamenes", 600)
    clic(page.locator("a:has-text('Elaborar dictamen jurídico')"), 900)
    page.wait_for_url("**/dictamen/juridico/**")
    A.fecha_chip()
    nota("Primero, el <b>cotejo con el Listado de Personas Incumplidas</b>: sin coincidencias.", 600, "HU-2.2")
    resaltar(page.locator("[data-prueba=cotejo]"), 2800)
    nota("Cada documento legal (Carpeta Básica, actas de asamblea, identificaciones…) se marca como válido.", 300, "HU-2.2")
    for radio in page.locator("input[type=radio][name^=doc_][value=si]").all():
        ident = radio.get_attribute("id")
        etiqueta = page.locator(f"label[for='{ident}']")
        clic(etiqueta if etiqueta.count() else radio, 150)
        if not radio.is_checked():
            radio.check(force=True)
    _elegir_opcion(A, page.locator("#id_tipo_documento"), r"(?i)carpeta|resoluci|agrari|ejid|escritura")
    escribir("#id_numero_documento", "Resolución Presidencial y Carpeta Básica del ejido")
    escribir("#id_superficie_documento_ha", "450")
    clic(page.locator("#id_titular_coincide_0"), 200)
    clic(page.locator("#id_sin_conflicto_0"), 200)
    clic(page.locator("#id_resultado_0"), 200)
    escribir("#id_motivo", "Documentación agraria vigente; el ejido acredita la propiedad del predio")
    page.fill("#id_fecha_documento", "1938-05-20")
    invalidos = page.evaluate("() => [...document.querySelectorAll('form :invalid')].map(e => e.name || e.id)")
    if invalidos:
        print("AVISO: campos inválidos en el dictamen jurídico:", invalidos)
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar dictamen jurídico')"), 1200)
    page.wait_for_url("**pestana=dictamenes")
    A.fecha_chip()
    estado("Dictaminada")
    resaltar(page.locator("[data-prueba=resumen-juridico]"), 2400)
    resaltar(page.locator("[data-prueba=estado]"), 1800)
    ver(vd.nuevos(antes)[:2], "Dictamen jurídico", "El dictamen jurídico (DJ): documentos legales, propiedad acreditada y "
        "cotejo con el Listado de Incumplidas.")
    A.tarjeta_ok("HU-2.2", _evidencias("HU-2.2", [
        "En pantalla: cada documento legal revisado como válido y la propiedad del ejido acreditada.",
        "En pantalla: el cotejo con el Listado de Personas Incumplidas, sin coincidencias.",
        "En pantalla: resultado «Procedente» con su motivo; el expediente quedó «Dictaminada».", TRAZA]))

    # ======================= HU-2.3 · Comité =======================
    dia("2026-04-06 10:00", "La Secretaría Técnica convoca la sesión de aprobación del Comité de MFS (mínimo 3 días hábiles "
        "de anticipación).")
    _comite(A, folio)

    # ======================= HU-3.1 · Publicación y notificación =======================
    dia("2026-04-13 10:00", "Con el acta que autoriza la publicación, la Dirección publica los listados.")
    _publicacion(A, folio)

    # ======================= HU-3.2 · Contrato =======================
    _contrato(A, folio, exp)

    # ======================= HU-3.3 · Firma =======================
    _firma(A, folio, exp)

    # ======================= HU-5.1 y HU-5.2 · Primera ministración =======================
    _primera_ministracion(A, folio)

    # ======================= HU-4.1 y HU-4.2 · Ejecución =======================
    _ejecucion(A, folio, exp)

    # ======================= Segunda ministración y conclusión =======================
    _segunda_ministracion(A, folio)

    # ======================= HU-6.3 · Cierre =======================
    _cierre(A, folio, exp)

    # ======================= Trazabilidad y final =======================
    _trazabilidad_y_final(A, folio, exp)


def _evidencias(clave, lista):
    """Ajusta la lista de evidencias al número de criterios de la historia (la última es la trazabilidad)."""
    n = len(MODELO[clave]["criterios"])
    if len(lista) == n:
        return lista
    if len(lista) > n:
        return lista[:n - 1] + [lista[-1]]
    return lista[:-1] + ["En pantalla y en sus pruebas automáticas."] * (n - len(lista)) + [lista[-1]]


def _elegir_opcion(A, sel, patron, ms=500):
    """Elige en el ``select`` la opción cuyo texto coincide con ``patron``; si el select recarga con htmx, espera."""
    page = A.page
    A.apuntar(sel, 300)
    for o in sel.locator("option").all():
        if re.search(patron, o.inner_text()):
            valor = o.get_attribute("value")
            if sel.get_attribute("hx-post") and sel.input_value() != valor:
                with page.expect_response(lambda r: "/registrar/campos/" in r.url):
                    sel.select_option(valor, force=True)
                page.wait_for_load_state("networkidle")
            else:
                sel.select_option(valor, force=True)
            A.esperar(ms)
            return valor
    raise AssertionError(f"No hay opción {patron}")


def _apertura(A):
    from nucleo import montos  # noqa: F401  (se importa para fallar pronto si cambia el módulo)

    A.marca("Presentación")
    A.tarjeta("<div class='cuerpo grande'><p><b>Manejo Forestal Sustentable (MFS) 2026 · todo el trámite de una solicitud</b></p>"
              "<p>El <b>Ejido San Antonio Zoyatzingo</b> (Amecameca) solicita el apoyo <b>ETF 3 · Programa de Manejo Forestal "
              "Maderable</b> (más de 95 y hasta 250 ha) para el predio <b>Ejido Bosque Los Volcanes</b>, de 120 ha: "
              "$65,000 en dos ministraciones (70 % y 30 %).</p>"
              "<p style='font-size:19px;color:#444'>Se llena en pantalla con los datos y archivos de "
              "<code>datos_prueba_programas/MFS/</code>, en el orden de su guía de llenado. Todos son ficticios.</p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>Prototipo · video por programa</span></div>",
              10500, titulo="PROBOSQUE · Manejo Forestal Sustentable")
    A.marca("Las etapas de MFS y sus historias")
    filas = [("Recepción", "Registro FO-PB-501-B con e.firma · ubicación y visita · revisión y envío", "HU-1.1, 1.3, 1.2", "Delegación"),
             ("Validación y dictamen", "Validación · dictamen técnico · dictamen jurídico", "HU-1.4, 2.1, 2.2",
              "Dirección · Unidad Jurídica"),
             ("Comité", "Sesión de aprobación, convocatoria, listados y acta", "HU-2.3", "Secretaría Técnica"),
             ("Publicación y contrato", "Publicación y notificación · modelo y contrato · firma con formalización propia",
              "HU-3.1, 3.2, 3.3", "Dirección · Jurídica · Delegación"),
             ("Pagos", "Oficio y cuenta mancomunada · solicitud · pago (70 % y 30 %)", "HU-5.1, 5.2",
              "Delegación · Dirección · Finanzas"),
             ("Ejecución", "El prestador envía la Bitácora por el portal · el área revisa el entregable", "HU-4.1, 4.2",
              "Prestador · Dirección"),
             ("Cierre", "Cierre del expediente · padrón · informe anual al Comité", "HU-6.3", "Dirección · Comité")]
    tabla = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d in filas)
    A.tarjeta(f"<div class='cuerpo'><table><tr><th>Etapa</th><th>Qué se ve</th><th>Historias</th><th>Unidad</th></tr>{tabla}"
              "</table><p style='font-size:16px;margin-top:12px;color:#444'>No aplican a MFS: Vale de Planta (HU-3.4, PS y "
              "RHF), evaluación de reportes (HU-4.3, Guardabosques) y cheques de la Fiduciaria (HU-5.3, PSAHEM). Las "
              "reasignaciones, sustituciones e incumplimientos (HU-2.4, 6.1 y 6.2) son caminos alternos que esta solicitud no "
              "toma. En MFS no hay verificación en campo ni revisión satelital en la ejecución.</p></div>",
              16000, titulo="Las etapas de MFS y sus historias")


def _registro(A, datos):
    """Llena el formulario de registro con ``datos_captura.json`` (sección por sección) y la e.firma; devuelve el folio."""
    page = A.page
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    secciones = CAPTURA["registro"]
    for seccion in secciones:
        titulo = seccion["seccion"]
        if titulo.startswith("6."):
            nota("Sección 6: la <b>documentación del programa</b>. Cada requisito con su estatus y, si se entrega, su archivo "
                 "de <code>01_registro/</code>; el polígono del estudio va como <b>Shapefile .zip</b> (MFS-REQ-17).", 600, "HU-1.1")
        elif titulo.startswith("7."):
            nota("Sección 7: la <b>declaratoria</b> y la <b>e.firma</b> de la servidora pública que recibe: certificado, "
                 "llave privada y contraseña.", 600, "HU-1.1")
        else:
            nota(f"Sección {e(titulo)}.", 300, "HU-1.1")
        for c in seccion["campos"]:
            _llenar(A, c)
        if titulo.startswith("4."):
            nota("El municipio del predio lo atiende esta Delegación; el mapa lo marca.", 300, "HU-1.1")
            if page.locator("#delegacion-municipio").count():
                resaltar(page.locator("#delegacion-municipio"), 2200)
        if titulo.startswith("5."):
            nota("Al elegir al prestador del catálogo RFN se llenan sus datos; se revisan contra la guía.", 300, "HU-1.1")
            resaltar(page.locator("[name=din_psf_nombre]").locator("xpath=ancestor::*[contains(@class,'tarjeta') or "
                                                                    "contains(@class,'card') or self::fieldset][1]"), 2600)
    # e.firma de la ventanilla (opcional en la guía; el video la usa)
    nota("Se carga la <b>e.firma</b>: el certificado público (.cer) y la llave privada (.key).", 300, "HU-1.1")
    A.subir("[name=firma_cer]", A.cer, 900)
    A.subir("[name=firma_key]", A.key, 600)
    if page.locator("[name=firma_rfc_curp]").count():
        nota("El RFC se lee del certificado y se coteja con el de la persona servidora pública que recibe.", 300, "HU-1.1")
        resaltar(page.locator("[name=firma_rfc_curp]"), 2400)
    escribir("[name=firma_contrasena]", CONTRASENA_EFIRMA, 60)
    esperar(500)
    nota("Se registra la solicitud y se genera el <b>acuse de recepción</b> firmado.", 300, "HU-1.1")
    from pruebas import vista_documentos as vd
    antes = vd.marca()
    clic(page.locator("[data-prueba=boton-registrar-solicitud]"), 400)
    page.wait_for_url("**/recepcion/expediente/**", timeout=90000)
    A.fecha_chip()
    folio = re.search(r"/expediente/([^/?]+)/", page.url).group(1)
    esperar(900)
    nota(f"Folio único <b>{folio}</b>: «Solicitud recibida», con su acuse de recepción firmado con e.firma.", 600, "HU-1.1")
    resaltar(page.locator("[data-prueba=estado]"), 2000)
    resaltar(page.locator("[data-prueba=acuse-recepcion]"), 3200)
    ver_firma = page.locator("a:has-text('Verificar firma'), button:has-text('Verificar firma')")
    if ver_firma.count():
        nota("«Verificar firma electrónica» comprueba el sello con el certificado y su AC.", 300, "HU-1.1")
        clic(ver_firma, 1200)
        A.fecha_chip()
        resaltar(page.locator("main"), 3000)
        page.go_back()
        page.wait_for_load_state("networkidle")
        A.fecha_chip()
    A.ver(vd.nuevos(antes)[:2], "Acuse de recepción con e.firma", "El acuse que genera el sistema con el folio, los requisitos "
          "entregados y la firma electrónica de la ventanilla.")
    A.tarjeta_ok("HU-1.1", _evidencias("HU-1.1", [
        f"En pantalla: el folio {e(folio)}, único, con el programa, la Delegación y el año.",
        "En pantalla: la documentación obligatoria de MFS completa, por eso se emitió el acuse de recepción (con e.firma). "
        "Si falta un requisito, el aviso de faltantes va por correo con su fecha límite (pruebas automáticas).",
        TRAZA]))
    return folio


def _llenar(A, c):
    """Un campo de ``datos_captura.json`` en la pantalla de registro."""
    page = A.page
    nombre, valor = c["name"], c["enviar"]
    if valor is None:
        return
    loc = page.locator(f"[name='{nombre}']")
    if not loc.count():
        print("AVISO: no está el campo", nombre)
        return
    el = loc.first
    tag = el.evaluate("x => x.tagName.toLowerCase()")
    tipo = (el.get_attribute("type") or "").lower()
    if not el.is_visible() and tipo not in ("file", "checkbox", "radio"):
        if tag == "select" or tipo in ("hidden",):
            return
    if el.is_disabled():
        return
    if tag == "select":
        opciones = el.locator("option").evaluate_all("os => os.map(o => [o.value, o.textContent.trim()])")
        elegido = next((v for v, t in opciones if v == valor), None)
        if elegido is None:
            elegido = next((v for v, t in opciones if t.startswith(valor) or valor in t), None)
        if elegido is None:
            elegido = next((v for v, t in opciones if c["mostrar"] and c["mostrar"] in t), None)
        if elegido is None:
            print("AVISO: sin opción", nombre, valor)
            return
        if el.input_value() == elegido:
            A.apuntar(el, 150)
            return
        A.apuntar(el, 250)
        if el.get_attribute("hx-post") or el.get_attribute("hx-get"):
            page.wait_for_function("n => { const s = document.querySelector(`[name='${n}']`);"
                                   " return !!(s && s['htmx-internal-data'] && s['htmx-internal-data'].initHash); }", arg=nombre)
            url = el.get_attribute("hx-post") or el.get_attribute("hx-get") or ""
            try:
                with page.expect_response(lambda r: url and url.split("?")[0] in r.url, timeout=8000):
                    el.select_option(elegido, force=True)
            except Exception:
                pass
            page.wait_for_load_state("networkidle")
            A.esperar(600)
        else:
            el.select_option(elegido, force=True)
            A.esperar(250)
        return
    if tipo == "checkbox":
        if not el.is_checked():
            A.clic(loc, 200)
        return
    if tipo == "radio":
        A.clic(page.locator(f"[name='{nombre}'][value='{valor}']"), 200)
        return
    if tipo == "file":
        A.subir(el, DATOS / valor, 350)
        return
    if tipo == "date":
        A.apuntar(el, 200)
        el.fill(valor)
        A.esperar(250)
        return
    if el.input_value() == valor:
        A.apuntar(el, 120)
        return
    A.escribir(el, valor)


def _agregar_y_convocar(A):
    page = A.page
    A.clic(page.locator("button:has-text('Agregar documento')"), 600)
    page.wait_for_load_state("networkidle")
    expect(page.locator("[data-prueba=convocatoria]")).to_contain_text(re.compile(r"MFS 2026"))
    A.esperar(500)
    boton = page.locator("button:has-text('Enviar convocatoria')")
    if boton.count():
        A.clic(boton, 600)
        page.wait_for_load_state("networkidle")
    expect(page.locator("[data-prueba=convocatoria]")).to_contain_text("Enviada el")
    A.fecha_chip()


def _comite(A, folio):
    from dictamen.models import SesionComite
    from pruebas import vista_documentos as vd

    page = A.page
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    A.tarjeta_hu("HU-2.3")
    A.entrar("comite", "la Secretaría Técnica del Comité")
    A.responsable("HU-2.3")
    nota(f"{folio} está «Dictaminada»: lista para la sesión de aprobación.", 300, "HU-2.3")
    resaltar(page.locator("#tabla-bandeja tr", has_text=folio), 2200)
    A.menu("Sesiones del Comité", 800)
    page.wait_for_url("**/dictamen/sesiones/**")
    clic(page.locator("a:has-text('Nueva sesión de aprobación')"), 900)
    page.wait_for_url("**/sesiones/nueva/**")
    A.fecha_chip()
    if page.locator("#id_ejercicio").count():
        _elegir_opcion(A, page.locator("#id_ejercicio"), r"Manejo Forestal")
    nota("Sesión el <b>viernes 10 de abril</b>, con más de 3 días hábiles de anticipación.", 300, "HU-2.3")
    page.fill("#id_fecha_hora", "2026-04-10T10:00")
    esperar(600)
    escribir("#id_lugar", "Sala de juntas de PROBOSQUE, Metepec")
    escribir("#id_orden_del_dia", "Quórum\nListado preliminar de MFS\nAprobación de listados\nAutorización de publicación", 12)
    clic(page.locator("button:has-text('Crear sesión')"), 1000)
    expect(page.locator("[data-prueba=estado-sesion]")).to_be_visible()
    A.fecha_chip()
    nota("Se agrega el listado preliminar a la convocatoria y se envía.", 300, "HU-2.3")
    escribir("input[name=nombre]", "Listado preliminar MFS 2026")
    listado = A.tmp / "listado_preliminar_MFS.pdf"
    from nucleo.demo import pdf_prueba
    listado.write_bytes(pdf_prueba("Listado preliminar de solicitudes dictaminadas de MFS 2026"))
    A.subir("input[name=archivo]", listado, 500)
    _agregar_y_convocar(A)
    resaltar(page.locator("[data-prueba=convocatoria]"), 2800)
    nota("La <b>propuesta de listados</b> sale de las solicitudes dictaminadas y del presupuesto.", 300, "HU-2.3")
    escribir("#id_presupuesto", "500000", 40)
    clic(page.locator("button:has-text('Generar propuesta')"), 1200)
    expect(page.locator("[data-listado=beneficiaria]")).to_contain_text(folio)
    resaltar(page.locator("[data-listado=beneficiaria]"), 3400)
    sesion_url = page.url

    A.dia("2026-04-10 13:00", "Se celebra la sesión del Comité; la Secretaría Técnica registra el acta.")
    A.entrar("comite", "la Secretaría Técnica")
    page.goto(sesion_url)
    A.fecha_chip()
    esperar(700)
    nota("El acta: <b>quórum</b>, asistentes, votación y la <b>autorización de publicación</b>.", 300, "HU-2.3")
    clic(page.locator("#id_quorum_verificado"), 200)
    escribir("#id_asistentes", "Presidencia, Secretaría Técnica, Vocales y Unidad Jurídica")
    escribir("#id_votacion", "Aprobado por unanimidad")
    clic(page.locator("#id_autoriza_publicacion"), 300)
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar acta')"), 1300)
    expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")
    resaltar(page.locator("[data-prueba=acta]"), 3200)
    ver = vd.nuevos(antes)[:2]
    A.ver(ver, "Acta de la sesión", "El acta y los listados aprobados que genera el sistema.")
    clic(page.locator(f"[data-listado=beneficiaria] a:has-text('{folio}')"), 900)
    A.fecha_chip()
    A.estado("Aprobada")
    resaltar(page.locator("[data-prueba=estado]"), 2000)
    assert SesionComite.objects.exists()
    A.tarjeta_ok("HU-2.3", _evidencias("HU-2.3", [
        "En pantalla: la sesión de aprobación de MFS con fecha, lugar y orden del día, convocada con anticipación.",
        "En pantalla: la convocatoria enviada con su documento y la propuesta de listados por presupuesto.",
        "En pantalla: el acta con quórum, votación y autorización de publicación; la solicitud quedó «Aprobada».", TRAZA]))


def _publicacion(A, folio):
    from pruebas import vista_documentos as vd

    page = A.page
    nota, resaltar, clic, esperar = A.nota, A.resaltar, A.clic, A.esperar
    A.tarjeta_hu("HU-3.1")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.responsable("HU-3.1")
    nota("En la bandeja, <b>Listados autorizados por publicar</b>.", 300, "HU-3.1")
    resaltar(page.locator("[data-prueba=panel-por-publicar]"), 2600)
    clic(page.locator("[data-prueba=panel-por-publicar] a").first, 400)
    page.wait_for_url("**/contrato/publicacion/**")
    A.fecha_chip()
    esperar(800)
    if page.locator("[data-prueba=fecha-convocatoria]").count():
        resaltar(page.locator("[data-prueba=fecha-convocatoria]"), 2600)
    antes = vd.marca()
    clic(page.locator("button:has-text('Publicar los listados')"), 1200)
    expect(page.locator("[data-prueba=publicada]")).to_be_visible()
    nota("Listados <b>publicados</b> con fecha, hora y acuse; sale el aviso del resultado a la Delegación.", 600, "HU-3.1")
    resaltar(page.locator("[data-prueba=publicada]"), 2600)
    if page.locator("[data-prueba=avisos-enviados]").count():
        resaltar(page.locator("[data-prueba=avisos-enviados]"), 2800)
    A.ver(vd.nuevos(antes)[:3], "Publicación y aviso de resultado", "El acuse de la publicación y el aviso del resultado al "
          "ejido.")
    nota("El público consulta los resultados <b>sin iniciar sesión</b>.", 300, "HU-3.1")
    clic(page.locator("button:has-text('Salir')"), 600)
    clic(page.locator("[data-prueba=enlace-resultados]"), 900)
    clic(page.locator("a[href*='/contrato/resultados/MFS/']").first, 900)
    A.fecha_chip()
    A.escribir("#folio", folio, 35)
    clic(page.locator("button:has-text('Buscar')"), 900)
    resaltar(page.locator("tr[data-folio]").first, 2800)

    A.dia("2026-04-14 10:00", "La Delegación entrega el aviso del resultado al ejido.")
    A.entrar("del_amecameca", "la Delegación Amecameca")
    A.abrir(folio)
    A.siguiente("Notificar")
    page.wait_for_url("**/contrato/notificaciones/**")
    A.fecha_chip()
    esperar(700)
    for _ in range(3):
        filas = page.locator("tr[data-tipo]", has_text=folio).filter(has=page.locator("summary"))
        if not filas.count():
            break
        fila = filas.first
        nota("Se registra la entrega del aviso: medio y fecha y hora de la notificación.", 300, "HU-3.1")
        clic(fila.locator("summary"), 400)
        sel = fila.locator("select").first
        valores = sel.locator("option").evaluate_all("os => os.map(o => o.value)")
        sel.select_option("personal" if "personal" in valores else valores[-1])
        esperar(500)
        clic(fila.locator("button:has-text('Registrar notificación')"), 600)
        page.wait_for_load_state("networkidle")
        esperar(400)
    for _ in range(5):
        try:
            page.wait_for_timeout(800)
            page.wait_for_load_state("networkidle")
            page.goto(f"{A.base}/contrato/notificaciones/?ver=entregadas")
            break
        except Exception as error:
            print("AVISO: reintento de navegación a entregadas:", str(error)[:120])
    A.fecha_chip()
    esperar(700)
    resaltar(page.locator("tr[data-tipo]", has_text=folio).first, 2800)
    A.tarjeta_ok("HU-3.1", _evidencias("HU-3.1", [
        "En pantalla: los listados de MFS publicados con fecha, hora y acuse, y la consulta pública por folio sin sesión.",
        "En pantalla: el aviso del resultado con su acuse y las fechas y horas de envío y de notificación al ejido.", TRAZA]))


def _contrato(A, folio, exp):
    from contrato.models import ModeloContrato
    from pruebas import vista_documentos as vd

    page = A.page
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    A.dia("2026-04-14 12:00", "La Dirección elabora el Contrato de Adhesión sobre el modelo de MFS validado por la Unidad "
          "Jurídica.")
    A.tarjeta_hu("HU-3.2")
    A.entrar("dir_drff", "la Dirección")
    A.responsable("HU-3.2")
    nota("Primero, el <b>modelo de contrato de MFS</b>: solo se usa si la Unidad Jurídica lo validó.", 300, "HU-3.2")
    A.menu("Modelos", 900)
    resaltar(page.locator("[data-prueba=lista-modelos]"), 2400)
    modelo = ModeloContrato.objects.filter(ejercicio=exp.ejercicio).order_by("-es_base", "pk").first()
    if modelo is None:
        nota("MFS aún no tiene modelo: la Dirección parte de la <b>plantilla base</b> del sistema.", 300, "HU-3.2")
        form = page.locator("#form-plantilla-base")
        _elegir_opcion(A, form.locator("#base_ejercicio"), r"Manejo Forestal Sustentable 2026")
        _elegir_opcion(A, form.locator("#base_tipo"), r"Adhesi")
        clic(form.locator("button[type=submit]"), 1000)
        page.wait_for_load_state("networkidle")
        A.fecha_chip()
        modelo = ModeloContrato.objects.filter(ejercicio=exp.ejercicio).order_by("-es_base", "pk").first()
        if page.locator("[data-prueba=lista-modelos]").count():
            resaltar(page.locator(f"tr[data-modelo='{modelo.pk}']"), 2400)
    if not page.locator("#id_texto").count():
        clic(page.locator(f"tr[data-modelo='{modelo.pk}'] a"), 900)
        A.fecha_chip()
    from contrato import contratos as srv_contratos
    if page.locator("#id_texto").count():
        texto = page.locator("#id_texto").input_value()
        if srv_contratos.MARCA_BORRADOR in texto:
            nota("La plantilla base de MFS está «por validar»: se quita la marca de borrador y se guarda una <b>versión "
                 "nueva</b>.", 300, "HU-3.2")
            page.locator("#id_texto").scroll_into_view_if_needed()
            page.fill("#id_texto", texto.replace(srv_contratos.MARCA_BORRADOR, "").strip())
            esperar(1200)
        clic(page.locator("button:has-text('Guardar versión nueva')"), 900)
        resaltar(page.locator("[data-prueba=versiones]"), 2600)
    modelo_url = page.url
    A.entrar("juridica", "la Unidad Jurídica")
    nota("La Unidad Jurídica tiene en su bandeja los <b>modelos por validar</b>.", 300, "HU-3.2")
    resaltar(page.locator("[data-prueba=panel-modelos-por-validar]"), 2400)
    page.goto(modelo_url)
    A.fecha_chip()
    esperar(700)
    clic(page.locator("#id_decision_0"), 300)
    escribir("#id_observaciones", "Cláusulas conformes con las Reglas de Operación de MFS 2026")
    clic(page.locator("button:has-text('Registrar la revisión')"), 900)
    resaltar(page.locator("[data-prueba=estado-version]"), 2600)
    A.entrar("dir_drff", "la Dirección")
    A.abrir(folio)
    A.siguiente("Elaborar el contrato")
    A.fecha_chip()
    nota("Los datos del contrato: el ejido, el predio, el concepto ETF 3, el monto y las ministraciones (70 % y 30 %).", 600,
         "HU-3.2")
    resaltar(page.locator("[data-prueba=datos-contrato]"), 4200)
    antes = vd.marca()
    clic(page.locator("#form-elaborar button[type=submit]"), 1200)
    resaltar(page.locator("[data-prueba=estado-contrato]"), 2200)
    clic(page.locator("button:has-text('Enviar a la Delegación')"), 1000)
    nota("Contrato <b>elaborado</b> en PDF y <b>enviado a la Delegación</b>, con fecha, hora y acuse.", 600, "HU-3.2")
    resaltar(page.locator("[data-prueba=envio-contrato]"), 2800)
    A.ver(vd.nuevos(antes)[:2], "Contrato de Adhesión de MFS", "El contrato que genera el sistema sobre el modelo validado, "
          "con el ejido, el predio, el monto y las ministraciones.", paginas=2)
    A.tarjeta_ok("HU-3.2", _evidencias("HU-3.2", [
        f"En pantalla: el contrato de {e(folio)} elaborado sobre el modelo de MFS que la Unidad Jurídica validó.",
        "En pantalla: la fecha y la hora del envío a la Delegación, con su acuse.", TRAZA]))


def _firma(A, folio, exp):
    from pruebas import vista_documentos as vd

    page = A.page
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    comp = DATOS / "complementarios"
    A.dia("2026-04-16 10:00", "El Comisariado del ejido acude a la Delegación a firmar el Contrato de Adhesión.")
    A.tarjeta_hu("HU-3.3", nota_extra="En MFS (ETF) la firma se completa con el contrato de servicios técnicos entre el ejido "
                 "y el prestador (con su RFN) y la carta compromiso del prestador.")
    A.entrar("del_amecameca", "la Delegación Amecameca")
    A.responsable("HU-3.3")
    A.abrir(folio)
    A.siguiente("Registrar la firma del contrato")
    A.fecha_chip()
    nota("La <b>fecha programada de firma</b> y el <b>vencimiento para liberar el recurso</b>.", 600, "HU-3.3")
    resaltar(page.locator("[data-prueba=fechas-firma]"), 3200)
    A.ver_archivos([comp / "contrato_adhesion_firmado_MFS.pdf", comp / "contrato_servicios_tecnicos_PSF_MFS.pdf",
                    comp / "carta_compromiso_prestador_MFS.pdf"], "Lo que se entrega al firmar",
                   "El contrato firmado y la formalización propia de MFS: contrato de servicios técnicos y carta compromiso.")
    if page.locator("#id_firmante_0").count():
        radios = page.locator("input[name=firmante]")
        etiquetas = radios.evaluate_all("rs => rs.map(r => r.value)")
        objetivo = next((v for v in etiquetas if "comisar" in v or "represent" in v), etiquetas[0])
        clic(page.locator(f"input[name=firmante][value='{objetivo}']"), 300)
    escribir("#id_firmante_nombre", "Roberto Martínez Cruz (Presidente del Comisariado)")
    A.subir("#id_archivo", comp / "contrato_adhesion_firmado_MFS.pdf", 600)
    nota("Se verifican firmas y sello del contrato.", 300, "HU-3.3")
    for caja in page.locator("#form-firma input[type=checkbox][id^=id_v_]").all():
        clic(caja, 200)
    nota("Y la <b>formalización propia de MFS</b>: cada documento con su archivo y el RFN del prestador.", 300, "HU-3.3")
    archivos = {"servicio": comp / "contrato_servicios_tecnicos_PSF_MFS.pdf", "carta": comp / "carta_compromiso_prestador_MFS.pdf"}
    for inp in page.locator("#form-firma input[type=file]").all():
        nombre = inp.get_attribute("name") or ""
        if nombre in ("archivo", "certificado_efirma", "llave_efirma"):
            continue
        ruta = archivos["carta"] if "carta" in nombre.lower() else archivos["servicio"]
        A.subir(inp, ruta, 400)
    for inp in page.locator("#form-firma input[type=text]").all():
        nombre = inp.get_attribute("name") or ""
        if nombre.startswith(("elem", "dato", "form")) or "rfn" in nombre.lower():
            if not inp.input_value():
                escribir(inp, "RFN-L3-PF-V2-0145-2021")
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar la firma')"), 1300)
    expect(page.locator("[data-prueba=firma-contrato]")).to_contain_text("Contrato firmado")
    A.fecha_chip()
    nota("<b>Contrato firmado</b> con fecha y hora, en plazo, y la formalización propia registrada.", 600, "HU-3.3")
    resaltar(page.locator("[data-prueba=firma-contrato]"), 4200)
    A.ver(vd.nuevos(antes)[:2], "Acuse de la firma", "El acuse que genera el sistema al recibir el contrato firmado.")
    A.tarjeta_ok("HU-3.3", _evidencias("HU-3.3", [
        "En pantalla: el contrato firmado con fecha y hora, en la fecha programada; sin verificar firmas y sello no se recibe.",
        "En pantalla: la formalización propia de MFS (contrato de servicios técnicos con el RFN y carta compromiso).",
        "En pantalla: el vencimiento para liberar el recurso; un contrato sin firma en plazo se señala (pruebas automáticas).",
        TRAZA]))


def _pagar(A, folio, n, referencia, fecha):
    from pruebas import vista_documentos as vd

    page = A.page
    A.entrar("finanzas", "la Dirección de Administración, Finanzas y de Gestión Documental")
    if n == 1:
        A.responsable("HU-5.2")
    A.nota("En su bandeja, las <b>solicitudes de pago por revisar</b>.", 300, "HU-5.2")
    A.resaltar(page.locator("[data-prueba=panel-por-revisar]"), 2200)
    A.abrir(folio)
    A.siguiente(f"Revisar la solicitud de pago de la ministración {n}")
    A.fecha_chip()
    A.nota("Puede <b>devolverla con observaciones</b> o <b>aceptarla</b>. Se acepta.", 600, "HU-5.2")
    A.resaltar(page.locator(f"[data-prueba=form-revision-m{n}]"), 2400)
    A.clic(page.locator(f"[data-prueba=form-revision-m{n}] button:has-text('Aceptar')"), 1000)
    A.nota("Se registra el pago por transferencia: referencia, fecha e importe (igual al solicitado).", 300, "HU-5.2")
    pago = page.locator(f"[data-prueba=form-pago-m{n}]")
    A.escribir(pago.locator("input[name=referencia]"), referencia, 35)
    pago.locator("input[name=fecha_pago]").fill(fecha)
    A.esperar(700)
    antes = vd.marca()
    A.clic(pago.locator("button:has-text('Registrar el pago')"), 1200)
    expect(page.locator(f"[data-prueba=pago-m{n}]")).to_contain_text("Pagada")
    A.nota(f"Ministración {n} <b>pagada</b> y asociada a su solicitud, con fecha y acuse.", 600, "HU-5.2")
    A.resaltar(page.locator(f"[data-prueba=pago-m{n}]"), 3000)
    A.ver(vd.nuevos(antes)[:2], f"Acuse del pago de la ministración {n}", "El acuse que genera el sistema al registrar el pago.")


def _primera_ministracion(A, folio):
    from pruebas import vista_documentos as vd

    page = A.page
    nota, resaltar, clic, esperar = A.nota, A.resaltar, A.clic, A.esperar
    A.dia("2026-04-20 10:00", "Con el contrato firmado, la Delegación emite el oficio de solicitud de pago y recibe el "
          "comprobante de la cuenta mancomunada del ejido.")
    A.tarjeta_hu("HU-5.1")
    A.entrar("del_amecameca", "la Delegación Amecameca")
    A.responsable("HU-5.1")
    nota("En la bandeja, <b>oficios de solicitud de pago por emitir</b>.", 300, "HU-5.1")
    resaltar(page.locator("[data-prueba=panel-oficios-por-emitir]"), 2200)
    clic(page.locator(f"[data-prueba=panel-oficios-por-emitir] a:has-text('{folio}')"), 900)
    A.fecha_chip()
    antes = vd.marca()
    clic(page.locator("[data-prueba=oficio-pago] button:has-text('Emitir el oficio')"), 1200)
    resaltar(page.locator("[data-prueba=oficio-pago]"), 2600)
    nota("Y el <b>comprobante de la cuenta mancomunada</b> del ejido (archivo de <code>04_oficio_y_cuenta/</code>).", 300,
         "HU-5.1")
    A.subir("#form-comprobante input[type=file]", DATOS / "04_oficio_y_cuenta" / "comprobante_cuenta_mancomunada_MFS.pdf", 700)
    clic(page.locator("#form-comprobante button[type=submit]"), 1000)
    resaltar(page.locator("[data-prueba=comprobante-cuenta]"), 2400)
    A.ver(vd.nuevos(antes)[:2], "Oficio de solicitud de pago", "El oficio que genera el sistema para la ministración 1.")

    A.dia("2026-04-21 10:00", "La Dirección solicita la primera ministración (70 %) a Administración y Finanzas.")
    A.entrar("dir_drff", "la Dirección")
    A.abrir(folio)
    A.siguiente("Solicitar la ministración 1")
    A.fecha_chip()
    nota("La solicitud reúne sus <b>soportes</b>: contrato firmado, formalización propia, oficio y cuenta.", 600, "HU-5.1")
    resaltar(page.locator("[data-prueba=soportes-m1]"), 3600)
    antes = vd.marca()
    clic(page.locator("[data-prueba=form-envio-m1] button"), 1200)
    nota("Enviada a Administración y Finanzas con fecha, hora y acuse: el 70 % de $65,000.", 600, "HU-5.1")
    resaltar(page.locator("[data-prueba=envio-solicitud]"), 3200)
    A.ver(vd.nuevos(antes)[:2], "Solicitud de pago", "El acuse de la solicitud de la ministración 1.")
    A.tarjeta_ok("HU-5.1", _evidencias("HU-5.1", [
        "En pantalla: la solicitud de la ministración 1 con todos sus soportes (contrato, formalización de MFS, oficio y "
        "cuenta mancomunada); si falta uno, no se envía y dice cuál.",
        "En pantalla: «Enviada a Administración y Finanzas» con fecha, hora y acuse.", TRAZA]))

    A.dia("2026-04-22 10:00", "Administración y Finanzas revisa la solicitud y paga la primera ministración.")
    A.tarjeta_hu("HU-5.2")
    _pagar(A, folio, 1, "SPEI-MFS-2026-0001", "2026-04-22")
    A.tarjeta_ok("HU-5.2", _evidencias("HU-5.2", [
        "En pantalla: la solicitud revisada y aceptada (también se puede devolver con observaciones).",
        "En pantalla: el pago de la ministración 1 asociado a su solicitud, con referencia, fecha, importe y acuse.", TRAZA]))


def _curp_prestador():
    """CURP ficticia del prestador con dígito verificador válido para el portal."""
    from portal import cuentas

    for d in "0123456789":
        curp = f"OEVR800614HMCRLL0{d}"
        if cuentas.curp_valida(curp):
            return curp
    return "OEVR800614HMCRLL09"


def _ejecucion(A, folio, exp):
    from nucleo.models import Expediente
    from pruebas import vista_documentos as vd

    page = A.page
    nota, resaltar, clic, escribir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    curp = _curp_prestador()
    A.dia("2026-04-23 10:00", "Empieza la ejecución: el prestador elabora el Programa de Manejo Forestal. La Delegación le da "
          "acceso al portal.")
    A.tarjeta_hu("HU-4.1", nota_extra="En MFS quien envía el entregable es el prestador de servicios forestales con RFN, por "
                 "el portal; también puede entregarse en la ventanilla de la Delegación.")
    A.entrar("del_amecameca", "la Delegación Amecameca")
    A.responsable("HU-4.1")
    A.abrir(folio)
    A.pestana("ejecucion", 700)
    nota("En la pestaña <b>Ejecución</b>: dar acceso al portal al <b>prestador</b> que atiende el predio.", 300, "HU-4.1")
    clic(page.locator("[data-prueba=dar-acceso-prestador] summary"), 500)
    escribir("#prestador-nombre", "Ing. Raúl Antonio Ortega Villalobos")
    escribir("#prestador-curp", curp, 40)
    escribir("#prestador-rfn", "RFN-L3-PF-V2-0145-2021", 30)
    antes = vd.marca()
    clic(page.locator("#form-prestador button[type=submit]"), 1200)
    A.fecha_chip()
    resaltar(page.locator("[data-prueba=prestadores-portal]"), 3000)
    nuevos = vd.nuevos(antes)
    A.ver(nuevos[:1], "Acuse de acceso al portal", "El acuse con el usuario (CURP) y el código de primer acceso del prestador.")
    acuse = Expediente.objects.get(folio=folio).acuses.order_by("-id").first()
    codigos = re.findall(r"[A-Z2-9]{4}-[A-Z2-9]{4}", str(acuse.contenido))

    A.dia("2026-09-30 10:00", "El prestador obtuvo la Bitácora para la autorización del Programa de Manejo y la envía por el "
          "portal.")
    page.context.clear_cookies()
    page.goto(f"{A.base}/portal/entrar/")
    A.fecha_chip()
    nota("El prestador entra al <b>portal</b> por primera vez: su CURP y el código del acuse, y define su contraseña.", 300,
         "HU-4.1")
    clic(page.locator("a:has-text('Primer acceso')"), 700)
    escribir("#curp", curp, 40)
    escribir("#codigo", codigos[0] if codigos else "", 50)
    page.fill("#contrasena", CONTRASENA_PORTAL)
    page.fill("#confirmacion", CONTRASENA_PORTAL)
    esperar(500)
    clic(page.locator("button[type=submit]"), 1000)
    expect(page.locator("[data-prueba=mis-expedientes]")).to_be_visible()
    A.fecha_chip()
    resaltar(page.locator("[data-prueba=mis-expedientes]"), 2400)
    clic(page.locator(f"a:has-text('{folio}')"), 900)
    A.fecha_chip()
    nota("Envía la <b>Copia de la Bitácora</b> para la autorización del PMF (archivo de <code>05_entregable_etf/</code>).", 300,
         "HU-4.1")
    tipos = page.locator("#form-envio-portal #id_tipo option").evaluate_all("os => os.map(o => [o.value, o.textContent])")
    valor = next((v for v, t in tipos if "bitacora" in v or "Bitácora" in t), tipos[-1][0])
    A.apuntar(page.locator("#form-envio-portal #id_tipo"), 300)
    page.select_option("#form-envio-portal #id_tipo", valor)
    esperar(500)
    A.subir("#form-envio-portal input[type=file]", DATOS / "05_entregable_etf" / "bitacora_autorizacion_PMF_MFS.pdf", 600)
    if page.locator("#form-envio-portal #id_descripcion").count():
        escribir("#form-envio-portal #id_descripcion", "Bitácora de la autorización del Programa de Manejo Forestal Maderable.")
    antes = vd.marca()
    clic(page.locator("#form-envio-portal button[type=submit]"), 1200)
    expect(page.locator(".alert-success")).to_contain_text("Envío registrado", timeout=60000)
    nota("Queda con su <b>acuse</b> y la fecha y hora del envío; el expediente pasa a «Comprobación enviada».", 600, "HU-4.1")
    resaltar(page.locator("[data-prueba=lista-envios]"), 3000)
    A.ver(vd.nuevos(antes)[:1] + [("bitacora_autorizacion_PMF_MFS.pdf",
                                    (DATOS / "05_entregable_etf" / "bitacora_autorizacion_PMF_MFS.pdf").read_bytes())],
          "La Bitácora enviada y su acuse", "El acuse del envío por el portal y el entregable ETF que subió el prestador.")
    clic(page.locator("button:has-text('Salir')"), 600)
    A.tarjeta_ok("HU-4.1", _evidencias("HU-4.1", [
        "En pantalla: el prestador entra al portal con su CURP y el código de su acuse, y envía la Bitácora.",
        "En pantalla: el envío con fecha, hora y acuse; el expediente pasó a «Comprobación enviada».", TRAZA]))

    A.dia("2026-10-05 10:00", "El área responsable revisa el entregable ETF (en MFS no hay visita de verificación).")
    A.tarjeta_hu("HU-4.2", nota_extra="En MFS la «verificación» la hace el área responsable revisando el entregable (la "
                 "Bitácora en ETF; la solicitud o el plan de auditoría en FSC): sin visita de campo ni revisión satelital.")
    A.entrar("dir_drff", "la Dirección")
    A.responsable("HU-4.2")
    A.abrir(folio)
    A.pestana("ejecucion", 700)
    resaltar(page.locator("[data-prueba=comprobaciones]"), 2600)
    nota("Registra el <b>resultado de la revisión del entregable</b> con su documento (de <code>06_revision_del_entregable/</code>).",
         300, "HU-4.2")
    form = page.locator("#form-verificacion")
    tipos = form.locator("#id_tipo_documento option").evaluate_all("os => os.map(o => [o.value, o.textContent])")
    valor = next((v for v, t in tipos if "revision" in v or "entregable" in v), tipos[-1][0])
    A.apuntar(form.locator("#id_tipo_documento"), 300)
    form.locator("#id_tipo_documento").select_option(valor)
    esperar(400)
    A.subir(form.locator("#id_archivo"), DATOS / "06_revision_del_entregable" / "revision_entregable_MFS.pdf", 600)
    if form.locator("#id_fecha_visita").count() and form.locator("#id_fecha_visita").is_visible():
        form.locator("#id_fecha_visita").fill("2026-10-05")
    if form.locator("#id_superficie_verificada").count():
        escribir(form.locator("#id_superficie_verificada"), "120", 50)
    escribir(form.locator("#id_observaciones"), "La Bitácora corresponde al Programa de Manejo del concepto aprobado (ETF 3).")
    antes = vd.marca()
    clic(form.locator("button[type=submit]"), 1300)
    page.wait_for_load_state("load", timeout=90000)
    expect(page.locator(".alert-success")).to_be_visible(timeout=60000)
    A.fecha_chip()
    A.estado("Verificada")
    nota("Resultado <b>registrado con su acuse</b>; el expediente queda «Verificada» y habilita la segunda ministración.",
         600, "HU-4.2")
    resaltar(page.locator("[data-prueba=verificacion]"), 3600)
    A.ver(vd.nuevos(antes)[:2], "Acuse de la revisión del entregable", "El acuse que genera el sistema con el resultado "
          "de la revisión.")
    A.tarjeta_ok("HU-4.2", _evidencias("HU-4.2", [
        "En pantalla: el resultado de la revisión del entregable ETF con su documento, fecha y hora.",
        "En pantalla: el resultado «Cumple» deja el expediente «Verificada» y habilita la ministración 2 (30 %).", TRAZA]))


def _segunda_ministracion(A, folio):
    page = A.page
    nota, resaltar, clic = A.nota, A.resaltar, A.clic
    A.marca("Segunda ministración (HU-5.1 y HU-5.2) y conclusión", "Omar y Cin",
            "Dirección y Administración y Finanzas")
    A.abrir(folio)
    nota("La Dirección solicita la <b>ministración 2</b>: su soporte es el entregable revisado (la Bitácora).", 300, "HU-5.1")
    A.siguiente("Solicitar la ministración 2")
    A.fecha_chip()
    resaltar(page.locator("[data-prueba=soportes-m2], [data-prueba=form-envio-m2]").first, 3200)
    clic(page.locator("[data-prueba=form-envio-m2] button"), 1200)
    expect(page.locator("[data-prueba=solicitud-m2] [data-prueba=estado-solicitud]")).to_contain_text("Enviada")
    resaltar(page.locator("[data-prueba=solicitud-m2]"), 2600)
    A.dia("2026-10-07 10:00", "Administración y Finanzas paga la segunda ministración (30 %).")
    _pagar(A, folio, 2, "SPEI-MFS-2026-0002", "2026-10-07")
    A.dia("2026-10-08 10:00", "Con las dos ministraciones pagadas, el área da por concluidas las actividades.")
    A.entrar("dir_drff", "la Dirección")
    A.abrir(folio)
    A.pestana("ejecucion", 700)
    if page.locator("#form-concluir").count():
        nota("«<b>Dar por concluidas las actividades</b>»: el expediente pasa a «Actividades concluidas».", 300, "HU-4.2")
        clic(page.locator("#form-concluir button"), 1200)
        A.fecha_chip()
        resaltar(page.locator("[data-prueba=estado]"), 2400)


def _cierre(A, folio, exp):
    from pruebas import vista_documentos as vd

    page = A.page
    nota, resaltar, clic, esperar = A.nota, A.resaltar, A.clic, A.esperar
    A.dia("2026-11-20 10:00", "La Secretaría Técnica convoca la sesión de seguimiento del Comité de MFS, donde se presentará "
          "el informe anual.")
    A.tarjeta_hu("HU-6.3")
    A.entrar("comite", "la Secretaría Técnica del Comité")
    A.responsable("HU-6.3")
    A.menu("Sesiones del Comité", 800)
    nueva = page.locator("a:has-text('Nueva sesión de seguimiento')")
    clic(nueva, 900)
    A.fecha_chip()
    if page.locator("#id_ejercicio").count():
        _elegir_opcion(A, page.locator("#id_ejercicio"), r"Manejo Forestal")
    page.fill("#id_fecha_hora", "2026-11-30T10:00")
    A.escribir("#id_lugar", "Sala de juntas de PROBOSQUE, Metepec")
    A.escribir("#id_orden_del_dia", "Quórum\nInforme anual de MFS 2026", 12)
    clic(page.locator("button:has-text('Crear sesión')"), 1000)
    A.escribir("input[name=nombre]", "Informe anual MFS 2026")
    doc = A.tmp / "informe_preliminar_MFS.pdf"
    from nucleo.demo import pdf_prueba
    doc.write_bytes(pdf_prueba("Orden del día de la sesión de seguimiento de MFS 2026"))
    A.subir("input[name=archivo]", doc, 400)
    _agregar_y_convocar(A)
    resaltar(page.locator("[data-prueba=convocatoria]"), 2400)

    A.dia("2026-11-25 10:00", "Fin del ejercicio: la Dirección revisa los resultados finales y cierra el expediente.")
    A.entrar("dir_drff", "la Dirección")
    A.abrir(folio)
    A.pestana("seguimiento", 700)
    prorroga = page.locator("text=Prórroga por causa externa").first
    if prorroga.count():
        nota("En MFS existe además la <b>prórroga por causa externa</b> con su adendum: un camino alterno que esta solicitud "
             "no necesitó.", 300, "HU-6.3")
        resaltar(prorroga.locator("xpath=.."), 3000)
    nota("Los <b>resultados finales</b> del expediente: aprobado, pagado y reintegrado, sin diferencias.", 600, "HU-6.3")
    resaltar(page.locator("[data-prueba=resultados-expediente]"), 4000)
    antes = vd.marca()
    clic(page.locator("[data-prueba=cerrar-expediente]"), 1200)
    expect(page.locator("[data-prueba=expediente-cerrado]")).to_be_visible()
    A.fecha_chip()
    A.estado("Ejercicio cerrado")
    resaltar(page.locator("[data-prueba=expediente-cerrado]"), 2800)
    A.ver(vd.nuevos(antes)[:2], "Acuse del cierre del expediente", "El acuse con los resultados finales del expediente.")

    A.dia("2026-11-26 10:00", "La Dirección publica el padrón de personas beneficiarias de MFS 2026.")
    A.entrar("dir_drff", "la Dirección")
    A.menu("Cierre del ejercicio", 900)
    clic(page.locator("[data-programa=MFS] a.btn"), 900)
    A.fecha_chip()
    resaltar(page.locator(f"tr[data-folio='{folio}']"), 2600)
    antes = vd.marca()
    clic(page.locator("[data-prueba=publicar-padron]"), 1200)
    resaltar(page.locator("[data-prueba=padron-publicado]"), 2600)
    A.rel.ir_a("2026-11-27 10:00")
    page.reload()
    A.fecha_chip()
    nota("Al día siguiente, el <b>informe anual</b> se envía al Comité.", 300, "HU-6.3")
    clic(page.locator("[data-prueba=enviar-informe]"), 1300)
    resaltar(page.locator("[data-prueba=informe-enviado]"), 2800)
    A.ver(vd.nuevos(antes)[:3], "Padrón e informe anual", "El acuse del padrón publicado y el informe anual que genera el "
          "sistema.")

    A.dia("2026-11-30 11:00", "En la sesión de seguimiento, la Secretaría Técnica registra la recepción del informe anual.")
    A.entrar("comite", "la Secretaría Técnica")
    resaltar(page.locator("[data-prueba=panel-informes-por-recibir]"), 2400)
    clic(page.locator("[data-prueba=panel-informes-por-recibir] a").first, 900)
    A.fecha_chip()
    page.select_option("[data-prueba=form-recepcion] #id_sesion", index=1)
    A.escribir("[data-prueba=form-recepcion] #id_observaciones", "Se presenta en la sesión de seguimiento de MFS.")
    clic(page.locator("[data-prueba=form-recepcion] button[type=submit]"), 1200)
    expect(page.locator("[data-prueba=informe-recepcion]")).to_contain_text("Recibido")
    resaltar(page.locator("[data-prueba=informe-recepcion]"), 2600)
    if page.locator("[data-prueba=estado-cierre]").count():
        resaltar(page.locator("[data-prueba=estado-cierre]"), 2200)
    nota("Cualquier persona consulta el <b>padrón</b> sin iniciar sesión: el ejido aparece como persona beneficiaria.", 300,
         "HU-6.3")
    clic(page.locator("button:has-text('Salir')"), 600)
    page.goto(f"{A.base}/padron/")
    A.fecha_chip()
    esperar(700)
    enlace = page.locator("a[href*='/padron/MFS/']")
    if enlace.count():
        clic(enlace, 900)
    else:
        page.goto(f"{A.base}/padron/MFS/2026/")
    A.fecha_chip()
    resaltar(page.locator(f"[data-folio='{folio}']"), 3000)
    A.tarjeta_ok("HU-6.3", _evidencias("HU-6.3", [
        "En pantalla: los resultados finales del expediente (aprobado, pagado y sin reintegros) antes de cerrarlo.",
        "En pantalla: el expediente cerrado con su acuse y el padrón de MFS publicado, consultable sin sesión.",
        "En pantalla: el informe anual enviado al Comité y su recepción por la Secretaría Técnica en la sesión.", TRAZA]))


def _trazabilidad_y_final(A, folio, exp):
    page = A.page
    nota, resaltar = A.nota, A.resaltar
    A.marca("Bitácora y trazabilidad del expediente", RESPONSABLE["traza"], UNIDAD["traza"])
    A.entrar("del_amecameca", "la Delegación Amecameca")
    page.goto(f"{A.base}/recepcion/expediente/{folio}/")
    A.fecha_chip()
    A.pestana("bitacora", 700)
    nota("La <b>bitácora</b> cuenta toda la historia de la solicitud: cada estado, con fecha, hora, usuario y unidad.", 600)
    resaltar(page.locator("#tabla-bitacora"), 5200)
    page.mouse.wheel(0, 900)
    A.esperar(2200)
    A.pestana("trazabilidad", 700)
    nota("Y la <b>trazabilidad</b>: quién cambió cada dato, con los valores anteriores y nuevos.", 600)
    resaltar(page.locator("#tabla-trazabilidad"), 4600)
    A.pestana("documentos", 700)
    nota("Todos los <b>acuses y documentos</b> del trámite, en un solo expediente digital.", 600)
    resaltar(page.locator("#tabla-acuses"), 4200)

    from nucleo.models import Expediente
    exp = Expediente.objects.get(folio=folio)
    estados = exp.eventos.exclude(estado_destino=None).count()
    acuses = exp.acuses.count()
    A.marca("Resumen del trámite")
    A.tarjeta("<div class='cuerpo'><ul class='grande'>"
              f"<li>Una sola solicitud de MFS (<b>{e(folio)}</b>) recorrió de la ventanilla al padrón: <b>{estados} cambios de "
              f"estado</b> y <b>{acuses} acuses</b>, cada uno con fecha, hora y quién lo hizo.</li>"
              "<li>Siete unidades la operaron: Delegación Amecameca, Dirección de Restauración y Fomento Forestal, Unidad "
              "Jurídica, Secretaría Técnica del Comité, Administración y Finanzas, el prestador en el portal y el público.</li>"
              "<li>Lo propio de MFS: FO-PB-501-B con el Comisariado, Shapefile del estudio, prestador con RFN en la visita y en "
              "la firma, entregable ETF revisado por el área y ministraciones 70/30.</li></ul>"
              "<p style='font-size:17px;color:#444'>Historias cubiertas: HU-1.1, 1.2, 1.3, 1.4, 2.1, 2.2, 2.3, 3.1, 3.2, 3.3, "
              "5.1, 5.2, 4.1, 4.2 y 6.3 · responsables: Omar, Cin y Joshua.</p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>Datos ficticios de prueba</span></div>",
              14000, titulo="Resumen del trámite de MFS")
