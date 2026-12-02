"""Graba el video de demostración del sprint 2 (no es una prueba del proyecto; se copia aquí solo para grabar).

Recorre la plataforma con la demostración cargada (fecha de corte: el día de la grabación) y los dos casos de
datos_prueba/sprint_2/preparar_casos_ps.py: Plantaciones Sustentables de la publicación al pago (Plantación Cumbres),
PSAHEM de la revisión de Administración y Finanzas al cheque entregado (Rancho El Pedregal), el contrato sin firma en
plazo, el vale vencido, la baja y la reasignación con contrato, la trazabilidad y la Calculadora. Lleva subtítulos,
cursor visible, resaltado de lo que se explica y tarjetas por historia de usuario; las historias y sus criterios se leen
de especificacion/modelo.json, así que el video sigue al modelo vigente.

Con RAPIDO=1 las esperas se acortan (sirve para comprobar el recorrido sin grabar a velocidad normal).
"""
import base64
import functools
import html
import json
import os
import re
import runpy
import shutil
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from django.core.management import call_command
from django.utils import timezone
from playwright.sync_api import expect

pytestmark = [pytest.mark.navegador, pytest.mark.timeout(3600)]  # la grabación pasa del límite de 300 s de pytest.ini

APP = Path(__file__).resolve().parents[2]
SALIDA = Path("/video/salida")
DATOS = Path("/datos_prueba/sprint_2")
CAPTURAS = Path("/entregas/sprint_2/capturas")
CALCULADORA = Path("/docs/calculadora")
ANCHO, ALTO = 1280, 720
VERDE = "#1e4d2b"
RAPIDO = os.environ.get("RAPIDO") == "1"

ESPEC = json.loads((APP / "especificacion" / "modelo.json").read_text(encoding="utf-8"))
MODELO = {h["id"]: h for h in ESPEC["historias"]}
MODULOS = {"2": "Módulo 2 · Dictamen y Comité", "3": "Módulo 3 · Publicación y contrato", "5": "Módulo 5 · Pagos",
           "7": "Módulo 7 · Calculadora forestal"}
QUIEN = {"HU-2.4": "Integrante del Comité (Secretaría Técnica)",
         "HU-3.1": "Personal del área responsable del programa (Dirección)",
         "HU-3.2": "Personal del área responsable del programa (Dirección)", "HU-3.3": "Personal de la Delegación",
         "HU-3.4": "Personal del vivero", "HU-5.1": "Personal del área responsable del programa (Dirección)",
         "HU-5.2": "Personal de Administración y Finanzas", "HU-5.3": "Personal de la Fiduciaria (FIPASAHEM)",
         "HU-7.2": "Integrante del equipo desarrollador", "HU-7.3": "Integrante del equipo desarrollador"}
# De entregas/sprint_2/planeacion/TAREAS_POR_PERSONA_SPRINT_2.md
RESPONSABLE = {"HU-3.1": "Joshua", "HU-3.2": "Cin", "HU-3.3": "Omar", "HU-3.4": "Omar", "HU-5.1": "Omar", "HU-5.2": "Cin",
               "HU-5.3": "Cin", "HU-7.2": "Angel", "HU-7.3": "Angel", "HU-2.4": "Angel", "traza": "Joshua"}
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


def test_zz_video_sprint_2(datos_e2e, browser, live_server, contrasena, monkeypatch, tmp_path):
    # La demostración toma por fecha de corte el día de la carga (D-32): sin la fecha fija de las pruebas, los plazos se ven
    # «en plazo» con el reloj real. Los PDF son los verdaderos: el video muestra los que se generan.
    monkeypatch.delenv("DEMO_FECHA_CORTE", raising=False)
    call_command("cargar_demo")
    runpy.run_path(str(DATOS / "preparar_casos_ps.py"))

    base = live_server.url
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Silencioso, directory=str(CALCULADORA)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    calc = f"http://127.0.0.1:{srv.server_address[1]}/"

    crudo = SALIDA / "crudo"
    shutil.rmtree(crudo, ignore_errors=True)
    opciones = dict(viewport={"width": ANCHO, "height": ALTO}, locale="es-MX", timezone_id="America/Mexico_City")
    if not RAPIDO:
        opciones.update(record_video_dir=str(crudo), record_video_size={"width": ANCHO, "height": ALTO})
    ctx = browser.new_context(**opciones)
    ctx.add_init_script(INIT)
    # Los avisos de la bandeja son plegables y se recuerdan en el navegador: en el video empiezan todos abiertos.
    ctx.add_init_script("try { localStorage.setItem('probosque.avisos-abiertos', '[\"*\"]') } catch (e) {}")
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
            page.screenshot(path=str(SALIDA / f"r{fotos['n']:03d}.png"))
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

    def imagen(nombre, titulo, pie, ms=8000, sup="Captura del sistema"):
        datos = base64.b64encode((CAPTURAS / nombre).read_bytes()).decode()
        cuerpo = f"<div class='img'><img src='data:image/png;base64,{datos}'></div><div class='pie'>{pie}</div>"
        tarjeta(cuerpo, ms, sup=sup, titulo=titulo)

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

    def siguiente_paso(texto, ms=900):
        boton = page.locator("[data-prueba=siguiente-paso] a")
        expect(boton).to_contain_text(texto)
        resaltar(boton, 900)
        clic(boton, ms)

    a = dict(page=page, base=base, calc=calc, esperar=esperar, marca=marca, nota=nota, sin_nota=sin_nota,
             resaltar=resaltar, apuntar=apuntar, clic=clic, escribir=escribir, elegir=elegir, menu=menu, tarjeta=tarjeta,
             tarjeta_hu=tarjeta_hu, responsable=responsable, tarjeta_ok=tarjeta_ok, imagen=imagen, entrar=entrar,
             ver_documentos=ver_documentos, tmp=tmp_path,
             bandeja=bandeja, abrir_expediente=abrir_expediente, pestana=pestana, siguiente_paso=siguiente_paso)
    try:
        _recorrido(type("A", (), a))
    except Exception:
        SALIDA.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SALIDA / "error.png"), full_page=True)
        (SALIDA / "marcas_parcial.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
        raise
    video = page.video
    ctx.close()
    srv.shutdown()
    SALIDA.mkdir(parents=True, exist_ok=True)
    if video:
        shutil.copy(video.path(), SALIDA / "video_crudo.webm")
    (SALIDA / "marcas.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Duración planeada (s):", round(plan["ms"] / 1000), "· marcas:", marcas)


def _recorrido(A):
    from contrato.models import ModeloContrato, ValePlanta
    from dictamen.models import SesionComite, TipoSesion
    from nucleo.demo import pdf_prueba
    from nucleo.models import Ejercicio, Expediente, TipoUnidad, Unidad
    from pruebas import vista_documentos as vd

    page, base = A.page, A.base
    ver = A.ver_documentos

    def subir(nombre, texto, expediente):
        """Un documento de prueba con los datos del expediente, listo para subirse."""
        ruta = A.tmp / nombre
        ruta.write_bytes(pdf_prueba(texto, expediente))
        return ruta
    nota, resaltar, clic, escribir, elegir, esperar = A.nota, A.resaltar, A.clic, A.escribir, A.elegir, A.esperar
    entrar, abrir, pestana, siguiente, menu = A.entrar, A.abrir_expediente, A.pestana, A.siguiente_paso, A.menu

    def exp(predio):
        return Expediente.objects.get(predio__nombre=predio)

    ps = Ejercicio.objects.get(programa__clave="PS", anio=2026)
    cumbres = exp("Plantación Cumbres")
    folio = cumbres.folio
    persona = cumbres.solicitante.nombre
    pedregal = exp("Rancho El Pedregal")   # enviada dos días hábiles antes de la fecha de corte: la remisión queda en plazo
    vivero = Unidad.objects.get(clave="VIVERO-DEMO")  # el del usuario «vivero» de la demostración
    sesiones_ps = list(SesionComite.objects.filter(ejercicio=ps, tipo=TipoSesion.APROBACION).order_by("pk"))
    s_cumbres = sesiones_ps[-2]
    seg = SesionComite.objects.filter(ejercicio=ps, tipo=TipoSesion.SEGUIMIENTO).exclude(estado="celebrada").order_by("-pk")[0]

    # ======================= Apertura =======================
    A.marca("Presentación")
    A.tarjeta("<div class='cuerpo grande'><p><b>Sistema de programas y Calculadora forestal</b></p>"
              "<p>Demostración de las 9 historias de usuario del sprint 2: publicación de resultados, contrato, firma, "
              "Vale de Planta, solicitud de pago, pago y cheques, y en la Calculadora el balance entre dos años y los "
              "incendios. Incluye lo que se agregó por la revisión del profesor.</p>"
              "<p style='color:#555;font-size:20px'>Todo lo que se ve es la plataforma funcionando con datos de demostración "
              "(ficticios).</p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>Prototipo · sprint 2</span></div>",
              8500, titulo="PROBOSQUE · Programas 2026")
    filas = [("M1", "Recepción y expediente", "HU-1.1 a HU-1.4", "s1"), ("M2", "Dictamen y Comité", "HU-2.1 a HU-2.4", "s1+"),
             ("M3", "Publicación y contrato", "HU-3.1 a HU-3.4", "s2"), ("M4", "Ejecución y verificación", "HU-4.1 a HU-4.3", "s3"),
             ("M5", "Pagos", "HU-5.1 a HU-5.3", "s2"), ("M6", "Seguimiento y cierre", "HU-6.1 a HU-6.3", "s3"),
             ("M7", "Calculadora forestal", "HU-7.1 a HU-7.5", "calc")]
    chips = {"s1": "<span class='chip si'>Sprint 1</span>",
             "s1+": "<span class='chip si'>Sprint 1</span> <span class='chip nuevo'>HU-2.4 ampliada con contrato y pagos</span>",
             "s2": "<span class='chip nuevo'>Sprint 2 · en este video</span>", "s3": "<span class='chip no'>Sprint 3</span>",
             "calc": "<span class='chip si'>7.1: sprint 1</span> <span class='chip nuevo'>7.2 y 7.3: en este video</span> "
                     "<span class='chip no'>7.4 y 7.5: sprint 3</span>"}
    tabla = "".join(f"<tr><td><b>{m}</b></td><td>{n}</td><td>{h}</td><td>{chips[s]}</td></tr>" for m, n, h, s in filas)
    A.tarjeta(f"<div class='cuerpo'><table><tr><th>Módulo</th><th>Nombre</th><th>Historias</th><th>Situación</th></tr>{tabla}"
              "</table><p style='font-size:18px;margin-top:16px'>En el sprint 2 se cargaron además las reglas de Plantaciones "
              "Sustentables (PS), Restauración Hidrológico Forestal (RHF) y Servicios Ambientales Hidrológicos (PSAHEM), junto a "
              "las de Capturando Carbono (CC).</p></div>", 10500, titulo="Los 7 módulos y sus historias")
    A.marca("El equipo y sus tareas")
    equipo = [("Joshua", "Coordinación, núcleo y publicación", "Base de M3 y M5, HU-3.1 Publicación y notificaciones, "
               "trazabilidad de M3 y M5, cierre técnico y resumen", 20),
              ("Omar", "Firma, planta y solicitud de pago", "HU-3.3 Firma, HU-3.4 Entrega de planta, HU-5.1 Solicitud de pago, "
               "datos de prueba y pruebas en paralelo", 18),
              ("Cin", "Reglas, contrato y pagos", "Reglas de PS, RHF y PSAHEM, HU-3.2 Contrato, HU-5.2 Pago de la "
               "ministración y HU-5.3 Cheques", 20),
              ("Angel", "Calculadora, integración y bajas", "HU-7.2 Balance, HU-7.3 Incendios, bajas y reasignaciones con "
               "contrato o pagos, y recorridos completos", 20)]
    filas_eq = "".join(f"<tr><td><b>{n}</b></td><td>{r}</td><td>{t}</td><td style='text-align:center'>{p}</td></tr>"
                       for n, r, t, p in equipo)
    A.tarjeta(f"<div class='cuerpo'><table><tr><th>Persona</th><th>Rol</th><th>Tareas del sprint 2</th><th>Puntos</th></tr>"
              f"{filas_eq}</table><p style='font-size:18px;margin-top:16px'>En cada historia se indica quién es responsable. "
              "El recorrido sigue la secuencia de prueba del sprint 2.</p></div>", 11000, titulo="El equipo y sus tareas")

    # ======================= HU-3.1 =======================
    A.tarjeta_hu("HU-3.1")
    entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.responsable("HU-3.1")
    nota("En la bandeja, el panel <b>Listados autorizados por publicar</b>: el acta del Comité autorizó la publicación de "
         f"<b>Plantación Cumbres</b> ({folio}, Plantaciones Sustentables).", 800, "HU-3.1")
    resaltar(page.locator("[data-prueba=panel-por-publicar]"), 3400)
    clic(page.locator(f"[data-prueba=panel-por-publicar] a:has-text('{s_cumbres.numero}')"), 300)
    page.wait_for_url("**/contrato/publicacion/**")
    esperar(900)
    expect(page.locator("body")).to_contain_text(folio)
    nota("Las Reglas de Operación no fijan fecha para publicar: la pantalla lo dice y registra la fecha y la hora reales.",
         600, "HU-3.1")
    resaltar(page.locator("[data-prueba=fecha-convocatoria]"), 3200)
    antes = vd.marca()
    clic(page.locator("button:has-text('Publicar los listados')"), 900)
    expect(page.locator("[data-prueba=publicada]")).to_contain_text("AC-")
    nota("Queda <b>publicada</b>, con fecha, hora y su acuse.", 600, "HU-3.1")
    resaltar(page.locator("[data-prueba=publicada]"), 2800)
    nota("Y sale un <b>aviso por solicitud</b> a su Delegación: el resultado y, en PS, la <b>cita a firma del contrato</b>.",
         600, "HU-3.1")
    resaltar(page.locator("[data-prueba=avisos-enviados]"), 3600)
    ver(vd.nuevos(antes)[:3], "Publicación y avisos", "Lo que genera el sistema al publicar: el acuse de la publicación y "
        "el aviso de resultado con la cita a firma de cada solicitud.")
    nota("El público consulta los resultados <b>sin iniciar sesión</b>: desde la entrada, «Consulta ciudadana · Resultados».",
         400, "HU-3.1")
    clic(page.locator("button:has-text('Salir')"), 600)
    clic(page.locator("[data-prueba=enlace-resultados]"), 900)
    resaltar(page.locator("[data-prueba=indice-publico]"), 3000)
    clic(page.locator(f"a[href*='/contrato/resultados/PS/']"), 900)
    nota("El listado de personas beneficiarias trae el nombre; los demás, solo folio, predio y municipio. Nunca CURP, RFC ni "
         "documentos.", 4200, "HU-3.1")
    nota("Se busca un <b>folio</b>.", 200, "HU-3.1")
    escribir("#folio", folio, 40)
    clic(page.locator("button:has-text('Buscar')"), 900)
    resaltar(page.locator("tr[data-folio]"), 2600)
    clic(page.locator("a:has-text('Iniciar sesión')"), 500)
    entrar("del_amecameca", "la Delegación Regional Forestal Amecameca")
    nota("La Delegación entrega los avisos a la persona.", 300, "HU-3.1")
    abrir(folio)
    siguiente("Notificar a la persona beneficiaria")
    page.wait_for_url("**/contrato/notificaciones/**")
    esperar(800)
    for tipo, texto in (("resultados", "el <b>resultado</b>"), (None, "la <b>cita a firma</b>")):
        filas_n = page.locator("tr[data-tipo]", has_text=folio)
        fila = page.locator(f"tr[data-tipo={tipo}]", has_text=folio) if tipo else filas_n.filter(
            has=page.locator("summary"))
        fila = fila.first
        nota(f"Se registra la entrega de {texto}: medio y fecha y hora de la notificación.", 300, "HU-3.1")
        clic(fila.locator("summary"), 400)
        fila.locator("select").first.select_option("telefono")
        esperar(500)
        clic(fila.locator("button:has-text('Registrar notificación')"), 900)
        expect(page.locator("#mensajes .alert-success")).to_contain_text("Notificación registrada")
    nota("Cada aviso queda con su <b>acuse</b> y las fechas y horas de <b>envío</b> y de <b>notificación</b>.", 300, "HU-3.1")
    page.goto(f"{base}/contrato/notificaciones/?ver=entregadas")
    esperar(800)
    filas_folio = page.locator("tr[data-tipo]", has_text=folio)
    resaltar(filas_folio.first, 2600)
    resaltar(filas_folio.nth(1), 2200)
    A.tarjeta_ok("HU-3.1", [f"En pantalla: el listado de la sesión {e(s_cumbres.numero)} quedó publicado con fecha, hora y acuse; "
                            "las reglas no fijan fecha y la pantalla lo dice. Página pública sin sesión, con búsqueda por folio.",
                            "En pantalla: cada aviso (resultado y cita a firma) con su acuse, la fecha y la hora del envío a la "
                            "Delegación y de la notificación a la persona.", TRAZA])

    # ======================= HU-3.2 =======================
    A.tarjeta_hu("HU-3.2")
    entrar("dir_drff", "la Dirección")
    A.responsable("HU-3.2")
    nota("Primero, los <b>modelos de contrato</b>: cada programa tiene el suyo y solo se usa si la Unidad Jurídica lo validó.",
         300, "HU-3.2")
    menu("Modelos", 900)
    resaltar(page.locator("[data-prueba=lista-modelos]"), 3400)
    base_cc = ModeloContrato.objects.filter(ejercicio__programa__clave="CC", es_base=True).first()
    clic(page.locator(f"tr[data-modelo='{base_cc.pk}'] a"), 900)
    nota("La plantilla base de Capturando Carbono está «por validar». Se quita la marca de borrador y se guarda una "
         "<b>versión nueva</b>.", 300, "HU-3.2")
    from contrato import contratos as srv_contratos
    texto = page.locator("#id_texto").input_value().replace(srv_contratos.MARCA_BORRADOR, "").strip()
    page.locator("#id_texto").scroll_into_view_if_needed()
    page.fill("#id_texto", texto)
    esperar(1500)
    clic(page.locator("button:has-text('Guardar versión nueva')"), 900)
    resaltar(page.locator("[data-prueba=versiones]"), 3000)
    entrar("juridica", "la Unidad Jurídica")
    nota("La Unidad Jurídica tiene en su bandeja los <b>modelos por validar</b>.", 300, "HU-3.2")
    resaltar(page.locator("[data-prueba=panel-modelos-por-validar]"), 2600)
    clic(page.locator(f"[data-prueba=panel-modelos-por-validar] a[href$='/modelos/{base_cc.pk}/']"), 900)
    clic(page.locator("#id_decision_0"), 300)
    escribir("#id_observaciones", "Cláusulas conformes con las Reglas de Operación")
    clic(page.locator("button:has-text('Registrar la revisión')"), 900)
    nota("La versión queda <b>validada</b>, con fecha, hora, quién la validó y su observación. La marca de borrador sale "
         "del nombre del modelo.", 600, "HU-3.2")
    resaltar(page.locator("[data-prueba=estado-version]"), 3000)
    resaltar(page.locator("h1"), 2200)
    entrar("dir_drff", "la Dirección")
    nota(f"Ya notificada, {folio} espera su contrato. El de PS se elabora sobre su modelo validado.", 300, "HU-3.2")
    abrir(folio)
    siguiente("Elaborar el contrato")
    nota("Los datos que llevará el contrato: persona, predio, superficie aprobada, monto y ministraciones (70 % y 30 %).",
         600, "HU-3.2")
    resaltar(page.locator("[data-prueba=datos-contrato]"), 4200)
    antes = vd.marca()
    clic(page.locator("#form-elaborar button[type=submit]"), 1000)
    nota("Contrato <b>elaborado</b> como PDF con su folio. Se envía a la Delegación.", 600, "HU-3.2")
    resaltar(page.locator("[data-prueba=estado-contrato]"), 2400)
    clic(page.locator("button:has-text('Enviar a la Delegación')"), 1000)
    nota("Queda la <b>fecha y la hora del envío</b> a la Delegación, con su acuse.", 600, "HU-3.2")
    resaltar(page.locator("[data-prueba=envio-contrato]"), 3000)
    ver(vd.nuevos(antes)[:2], "Contrato elaborado", "El contrato que genera el sistema sobre el modelo validado, con los "
        "datos de la persona, el predio, el monto y las ministraciones.", paginas=2)
    A.tarjeta_ok("HU-3.2", [f"En pantalla: el contrato de {folio}, elaborado sobre el modelo validado de PS; un modelo por "
                            "validar (como la plantilla base de CC) no se usa hasta que la Unidad Jurídica lo valida.",
                            "En pantalla: fecha y hora del envío a la Delegación, con su acuse.", TRAZA])

    # ======================= HU-3.3 =======================
    A.tarjeta_hu("HU-3.3")
    entrar("del_amecameca", "la Delegación Amecameca")
    A.responsable("HU-3.3")
    abrir(folio)
    siguiente("Registrar la firma del contrato")
    nota("Cada contrato tiene dos fechas: la <b>programada de firma</b> y el <b>vencimiento para liberar el recurso</b>.",
         600, "HU-3.3")
    resaltar(page.locator("[data-prueba=fechas-firma]"), 3600)
    firmado = subir("contrato_firmado.pdf", "contrato firmado", cumbres)
    ver([("Contrato firmado (digitalizado)", firmado.read_bytes())], "El contrato firmado que se sube",
        f"Documento de prueba con los datos de {persona}: el contrato con las firmas y el sello.",
        sup="Documento de prueba", paginas=2)
    escribir("#id_firmante_nombre", persona)
    page.set_input_files("#id_archivo", str(firmado))
    nota("Se sube el contrato firmado digitalizado <b>sin verificar</b> firmas y sello…", 1500, "HU-3.3")
    clic(page.locator("button:has-text('Registrar la firma')"), 900)
    nota("…y no se recibe: pide la <b>verificación de firmas y sello</b>.", 600, "HU-3.3")
    resaltar(page.locator("[data-prueba=verificacion]"), 2800)
    for caja in page.locator("#form-firma input[type=checkbox][id^=id_v_]").all():
        clic(caja, 250)
    page.set_input_files("#id_archivo", str(firmado))
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar la firma')"), 1000)
    nota("<b>Contrato firmado</b>, con la fecha y la hora de la firma, dentro del plazo, y su acuse.", 600, "HU-3.3")
    resaltar(page.locator("[data-prueba=firma-contrato]"), 3400)
    ver(vd.nuevos(antes)[:2], "Acuse de la firma", "El acuse que genera el sistema al recibir el contrato firmado, con la "
        "fecha y la hora de la firma.")
    seca = exp("Cañada Seca")
    entrar("del_valle", "la Delegación Valle de Bravo")
    nota("<b>Cañada Seca</b> (PS) no se firmó en plazo: la revisión diaria de plazos la señaló y ya no se recibe su firma.",
         300, "HU-3.3")
    page.goto(f"{base}/contrato/contratos/{seca.folio}/firmar/")
    esperar(900)
    resaltar(page.locator("[data-prueba=fechas-firma]"), 2400)
    resaltar(page.locator("[data-prueba=sin-firma-no-se-recibe]"), 3600)
    entrar("dir_drff", "la Dirección")
    nota("La Dirección confirma la <b>liberación del recurso</b> con un motivo (menú Publicación y contrato › Firmas).", 300,
         "HU-3.3")
    menu("Firmas", 900)
    resaltar(page.locator("[data-prueba=sin-firma]"), 2600)
    fila = page.locator(f"[data-prueba=sin-firma] tr[data-folio='{seca.folio}']")
    escribir(fila.locator("input[aria-label='Motivo de la liberación']"), "La persona no acudió a firmar en el plazo")
    clic(fila.locator("button:has-text('Liberar el recurso')"), 1000)
    nota("Recurso liberado, con fecha, hora y motivo; el Comité podrá reasignarlo a la lista de espera.", 600, "HU-3.3")
    resaltar(page.locator("[data-prueba=liberados]"), 3400)
    A.tarjeta_ok("HU-3.3", [f"En pantalla: el contrato de {folio} firmado con fecha y hora, en la fecha programada; sin la "
                            "verificación de firmas y sello no se recibe.",
                            "En sus pruebas automáticas: en MFS se exige el contrato de servicios técnicos con el RFN y la carta "
                            "compromiso, y en PEG la credencial entregada (las reglas de MFS y PEG se cargan en el sprint 3).",
                            "En pantalla: Cañada Seca quedó señalada «sin firma en plazo», ya no recibe firma y la Dirección "
                            "liberó el recurso con su motivo.", TRAZA])

    # ======================= HU-3.4 =======================
    A.tarjeta_hu("HU-3.4")
    entrar("del_amecameca", "la Delegación Amecameca")
    A.responsable("HU-3.4")
    nota("Con el contrato firmado, la Delegación entrega el <b>Vale de Planta</b> (panel de la bandeja).", 300, "HU-3.4")
    resaltar(page.locator("[data-prueba=panel-vales-por-entregar]"), 2200)
    clic(page.locator(f"[data-prueba=panel-vales-por-entregar] a:has-text('{folio}')"), 900)
    nota("La propuesta sale de las reglas: <b>1,100 plantas por hectárea × 4 ha aprobadas</b>.", 600, "HU-3.4")
    resaltar(page.locator("[data-prueba=propuesta-planta]"), 3200)
    from contrato.models import Especie
    esp = {x.nombre: x for x in Especie.objects.all()}
    page.select_option("#id_vivero", label=vivero.nombre)
    escribir(f"#id_esp_{esp['Pino patula'].pk}", "3000", 60)
    escribir(f"#id_esp_{esp['Oyamel'].pk}", "1400", 60)
    nota("Vivero, especies y cantidades: 3,000 de pino patula y 1,400 de oyamel.", 1600, "HU-3.4")
    antes = vd.marca()
    clic(page.locator("button:has-text('Entregar el vale')"), 1000)
    nota("Vale entregado con su folio, acuse y <b>vigencia</b> (30 días naturales en PS).", 600, "HU-3.4")
    resaltar(page.locator("[data-prueba=vigencia]"), 3000)
    ver(vd.nuevos(antes)[:2], "Vale de Planta", "El vale que genera el sistema: folio, vivero, especies, cantidades y "
        "vigencia.")
    vale = ValePlanta.objects.filter(expediente=cumbres).order_by("-pk").first()
    entrar("vivero", "el vivero")
    nota("El vivero <b>valida el vale</b> con su folio y registra cada salida por especie y cantidad.", 300, "HU-3.4")
    clic(page.locator("[data-prueba=panel-vales-por-surtir] a:has-text('Abrir la salida de planta')"), 900)
    escribir("#folio", vale.folio, 40)
    clic(page.locator("button:has-text('Validar el vale')"), 900)
    expect(page.locator("#form-salida")).to_be_visible()
    for especie, cantidad, texto in (("Pino patula", "3000", "Salida parcial: 3,000 de pino patula."),
                                     ("Oyamel", "9999", "Si piden más de lo autorizado…"),
                                     ("Oyamel", "1400", "Con la última salida se completa el vale.")):
        nota(texto, 300, "HU-3.4")
        page.select_option("#id_especie", label=str(esp[especie]))
        escribir("#id_cantidad", cantidad, 70)
        clic(page.locator("button:has-text('Registrar la salida')"), 900)
        if cantidad == "9999":
            nota("…se rechaza: <b>no se entrega más de lo autorizado</b> por especie.", 600, "HU-3.4")
            resaltar(page.locator(".alert-danger"), 2600)
        else:
            resaltar(page.locator("[data-prueba=salidas]"), 2200)
    nota("Cada salida con especie, cantidad, fecha y hora; el expediente pasó a «Planta entregada».", 600, "HU-3.4")
    resaltar(page.locator("#mensajes .alert-success"), 2400)
    ladera = ValePlanta.objects.filter(expediente=exp("Ladera Verde")).order_by("pk").first()
    nota("Otro vale, el de <b>Ladera Verde</b> (PS), ya venció.", 300, "HU-3.4")
    page.goto(f"{base}/contrato/vivero/")
    escribir("#folio", ladera.folio, 40)
    clic(page.locator("button:has-text('Validar el vale')"), 900)
    nota("Un vale vencido <b>no es válido</b>: no se entrega planta. Las reglas de PS no prevén reponerlo.", 600, "HU-3.4")
    resaltar(page.locator("[data-prueba=vale-no-valido]"), 4000)
    gordo = ValePlanta.objects.filter(expediente=exp("Cerro Gordo")).order_by("pk").first()
    entrar("del_valle", "la Delegación Valle de Bravo")
    nota("En RHF sí se repone: el vale de <b>Cerro Gordo</b> venció con planta sin entregar (menú Vales).", 300, "HU-3.4")
    menu("Vales", 800)
    resaltar(page.locator("[data-prueba=vales]"), 2000)
    page.goto(f"{base}/contrato/vales/{gordo.folio}/")
    esperar(900)
    resaltar(page.locator("[data-prueba=datos-vale]"), 3000)
    nota("El vale original quedó «Repuesto» y el vale de reposición cubre <b>solo lo no entregado</b>.", 600, "HU-3.4")
    resaltar(page.locator("[data-prueba=salidas]"), 2400)
    nuevo = gordo.reposiciones.first()
    if nuevo:
        page.goto(f"{base}/contrato/vales/{nuevo.folio}/")
        esperar(900)
        resaltar(page.locator("[data-prueba=datos-vale]"), 3200)
    A.tarjeta_ok("HU-3.4", [f"En pantalla: el vale {e(vale.folio)} de {folio}, vigente, con las especies y cantidades "
                            "autorizadas; lo que excede se rechaza.",
                            "En pantalla: cada salida de planta con especie, cantidad, fecha y hora.",
                            "En pantalla: el vale vencido de Ladera Verde no es válido (PS no repone) y el de Cerro Gordo (RHF) "
                            "se repuso por lo no entregado.", TRAZA])

    # ======================= HU-5.1 =======================
    A.tarjeta_hu("HU-5.1")
    entrar("del_amecameca", "la Delegación Amecameca")
    A.responsable("HU-5.1")
    nota("Con la planta entregada, la Delegación emite el <b>oficio de solicitud de pago</b> (panel de la bandeja).", 300,
         "HU-5.1")
    resaltar(page.locator("[data-prueba=panel-oficios-por-emitir]"), 2000)
    clic(page.locator(f"[data-prueba=panel-oficios-por-emitir] a:has-text('{folio}')"), 900)
    antes = vd.marca()
    clic(page.locator("[data-prueba=oficio-pago] button:has-text('Emitir el oficio')"), 1000)
    resaltar(page.locator("[data-prueba=oficio-pago]"), 2600)
    ver(vd.nuevos(antes)[:2], "Oficio de solicitud de pago", "El oficio que genera el sistema para solicitar el pago de la "
        "ministración.")
    entrar("dir_drff", "la Dirección")
    nota("La Dirección solicita la <b>ministración 1</b> a Administración y Finanzas.", 300, "HU-5.1")
    abrir(folio)
    siguiente("Solicitar la ministración 1")
    clic(page.locator("[data-prueba=form-envio-m1] button"), 1000)
    nota("No se envía: falta el <b>comprobante de la cuenta bancaria</b>. La lista dice qué falta y quién lo resuelve.",
         600, "HU-5.1")
    resaltar(page.locator(".alert-danger"), 2400)
    resaltar(page.locator("[data-prueba=soportes-m1]"), 3200)
    entrar("del_amecameca", "la Delegación Amecameca")
    nota("La Delegación sube el comprobante en la pestaña <b>Pagos</b> del expediente.", 300, "HU-5.1")
    abrir(folio)
    pestana("pagos", 700)
    cuenta = subir("estado_de_cuenta.pdf", "Estado de cuenta", cumbres)
    ver([("Estado de cuenta bancario", cuenta.read_bytes())], "El comprobante de la cuenta que se sube",
        f"Documento de prueba de un banco ficticio, a nombre de {persona}.", sup="Documento de prueba")
    page.set_input_files("#form-comprobante input[type=file]", str(cuenta))
    esperar(700)
    clic(page.locator("#form-comprobante button[type=submit]"), 1000)
    resaltar(page.locator("[data-prueba=comprobante-cuenta]"), 2400)
    entrar("dir_drff", "la Dirección")
    abrir(folio)
    siguiente("Solicitar la ministración 1")
    nota("Ahora la solicitud tiene <b>todos sus soportes</b>: contrato, oficio, comprobante y lo demás que piden las reglas.",
         600, "HU-5.1")
    resaltar(page.locator("[data-prueba=soportes-m1]"), 3600)
    clic(page.locator("[data-prueba=form-envio-m1] button"), 1000)
    nota("Queda la <b>fecha y la hora del envío</b> a Administración y Finanzas, con su acuse; el importe es el 70 % del monto.",
         600, "HU-5.1")
    resaltar(page.locator("[data-prueba=envio-solicitud]"), 3400)
    A.tarjeta_ok("HU-5.1", ["En pantalla: sin el comprobante de la cuenta la solicitud no se envía y dice qué falta; con todos "
                            "sus soportes, sí.",
                            "En pantalla: «Enviada a Administración y Finanzas» con fecha, hora y acuse.", TRAZA])

    # ======================= HU-5.2 =======================
    A.tarjeta_hu("HU-5.2")
    entrar("finanzas", "Administración y Finanzas")
    A.responsable("HU-5.2")
    nota("En su bandeja, las <b>solicitudes por revisar</b>.", 300, "HU-5.2")
    resaltar(page.locator("[data-prueba=panel-por-revisar]"), 2400)
    abrir(folio)
    siguiente("Revisar la solicitud de pago de la ministración 1")
    nota("Puede <b>devolverla con observaciones</b> o <b>aceptarla</b>. Se acepta.", 600, "HU-5.2")
    resaltar(page.locator("[data-prueba=form-revision-m1]"), 2600)
    clic(page.locator("[data-prueba=form-revision-m1] button:has-text('Aceptar')"), 1000)
    nota("Se registra el pago: forma, referencia, fecha e importe (debe ser igual al solicitado).", 300, "HU-5.2")
    escribir("#id_referencia", "SPEI-2026-0001", 40)
    page.fill("#id_fecha_pago", timezone.localdate().isoformat())
    esperar(800)
    antes = vd.marca()
    clic(page.locator("[data-prueba=form-pago-m1] button:has-text('Registrar el pago')"), 1000)
    nota("Pago <b>asociado a su solicitud</b>, con la fecha del pago y su acuse. La Delegación tendrá el aviso de pago.", 600,
         "HU-5.2")
    resaltar(page.locator("[data-prueba=pago-m1]"), 3400)
    ver(vd.nuevos(antes)[:2], "Acuse del pago", "El acuse que genera el sistema al registrar el pago de la ministración.")
    A.imagen("hu_5_2_02_solicitud_devuelta_con_observaciones.png", "Solicitud devuelta con observaciones",
             "Si falta algo, Administración y Finanzas la devuelve con su observación y el área responsable la corrige y "
             "reenvía.", 7500, sup="HU-5.2 · Pago de la ministración")
    entrar("finanzas", "Administración y Finanzas")
    nota(f"En PSAHEM se paga con cheque por la Fiduciaria. <b>Rancho El Pedregal</b> ({pedregal.folio}): se acepta…", 300,
         "HU-5.2")
    abrir(pedregal.folio)
    siguiente("Revisar la solicitud de pago de la ministración 1")
    clic(page.locator("[data-prueba=form-revision-m1] button:has-text('Aceptar')"), 1000)
    nota("…y no hay formulario de pago: la solicitud pasa a la Secretaría Técnica para remitirla a la Fiduciaria.", 600,
         "HU-5.2")
    resaltar(page.locator("[data-prueba=revision-m1]"), 3000)
    entrar("comite", "la Secretaría Técnica del Comité")
    nota("Panel <b>Pagos por solicitar a la Fiduciaria</b>.", 300, "HU-5.2")
    resaltar(page.locator("[data-prueba=panel-por-remitir]"), 2200)
    abrir(pedregal.folio)
    siguiente("Solicitar el pago a la Fiduciaria")
    nota("Tiene <b>5 días hábiles</b> desde que el área envió la solicitud.", 600, "HU-5.2")
    resaltar(page.locator("[data-prueba=plazo-remision]"), 2800)
    escribir("#id_oficio", "ST-FIPASAHEM/001/2026", 35)
    clic(page.locator("[data-prueba=form-remision-m1] button:has-text('Solicitar el pago')"), 1000)
    nota("Queda la <b>fecha de remisión a la Fiduciaria</b>, en plazo, con su acuse.", 600, "HU-5.2")
    resaltar(page.locator("[data-prueba=remision-m1]"), 3200)
    A.tarjeta_ok("HU-5.2", [f"En pantalla: el pago de {folio} asociado a su solicitud, con la fecha del pago, la referencia y "
                            "el acuse.",
                            f"En pantalla: la remisión de {pedregal.folio} (PSAHEM) a la Fiduciaria con fecha y hora, dentro de "
                            "los 5 días hábiles.", TRAZA])

    # ======================= HU-5.3 =======================
    A.tarjeta_hu("HU-5.3")
    entrar("fiduciaria", "la Fiduciaria")
    A.responsable("HU-5.3")
    abrir(pedregal.folio)
    siguiente("Emitir el cheque")
    nota("La Fiduciaria emite el <b>cheque</b>: número y fecha de emisión.", 300, "HU-5.3")
    escribir("#id_numero", "CHQ-FIPASAHEM-0101", 35)
    page.fill("#id_fecha_emision", timezone.localdate().isoformat())
    esperar(700)
    clic(page.locator("[data-prueba=form-emision-m1] button:has-text('Emitir el cheque')"), 1000)
    nota("El cheque queda a nombre de la <b>persona beneficiaria</b> y de su <b>ministración 1</b>.", 600, "HU-5.3")
    resaltar(page.locator("[data-prueba=cheque-m1]"), 3400)
    abrir(pedregal.folio, 600)
    siguiente("Enviar el cheque a la Delegación")
    clic(page.locator("button:has-text('Enviar el cheque a la Delegación')"), 1000)
    nota("Enviado a la Delegación, con la <b>fecha y la hora del envío</b>.", 600, "HU-5.3")
    resaltar(page.locator("[data-prueba=envio-cheque]"), 3000)
    entrar("del_toluca", "la Delegación Toluca")
    nota("La Delegación tiene el cheque por entregar.", 300, "HU-5.3")
    resaltar(page.locator("[data-prueba=panel-cheques-por-entregar]"), 2200)
    abrir(pedregal.folio)
    siguiente("Registrar la entrega del cheque")
    escribir("#id_recibe_nombre", pedregal.solicitante.nombre)
    clic(page.locator("[data-prueba=form-entrega-m1] button:has-text('Registrar la entrega')"), 1000)
    nota("Queda la <b>fecha de entrega</b> y el plazo para cobrarlo (3 meses desde la entrega).", 600, "HU-5.3")
    resaltar(page.locator("[data-prueba=entrega-cheque]"), 2600)
    resaltar(page.locator("[data-prueba=cobro-cheque]"), 2400)
    nota("En el menú <b>Cheques</b>, los entregados sin cobro con su vencimiento (Loma Verde está por vencer).", 300, "HU-5.3")
    menu("Cheques", 900)
    resaltar(page.locator("[data-prueba=cheques-por-cobrar]"), 3600)
    A.tarjeta_ok("HU-5.3", ["En pantalla: el cheque CHQ-FIPASAHEM-0101 a nombre de la persona y de su ministración 1, con la "
                            "fecha y la hora del envío a la Delegación Toluca.",
                            "En pantalla: la fecha de entrega y el vencimiento del cobro; la tabla de cheques entregados sin cobro.",
                            TRAZA])

    # ======================= Bajas y reasignaciones con contrato o pagos (HU-2.4) =======================
    crit_24 = MODELO["HU-2.4"]["criterios"]
    A.tarjeta_hu("HU-2.4", titulo="Reasignaciones e incidentes, con contrato y pagos",
                 capitulo="Observación del profesor · Bajas y reasignaciones con contrato o pagos (HU-2.4)")
    A.tarjeta("<div class='cuerpo grande'><p>Por la revisión del profesor, HU-2.4 quedó como <b>«Reasignaciones e "
              "incidentes»</b>. En el sprint 2 se extendió a la publicación, el contrato y los pagos:</p><ul>"
              "<li>La baja procede en cualquier etapa <b>antes de la primera ministración solicitada</b>; después, el acuerdo es "
              "de <b>reintegro</b>.</li><li>La persona dada de baja <b>ya no avanza</b>: no firma, no recibe vale ni cobra.</li>"
              "<li>La reasignación <b>se publica</b> y la persona que entra sigue el trámite.</li></ul></div>"
              "<div class='meta'><span>Responsable: <b>Angel</b></span><span>Observación del profesor (23-nov)</span></div>",
              9500, sup="Observación del profesor", titulo="Bajas y reasignaciones con contrato o pagos")
    entrar("comite", "la Secretaría Técnica del Comité")
    A.responsable("HU-2.4")
    nota(f"La <b>sesión de seguimiento</b> de PS ({e(seg.numero)}): la lista de espera en su orden y el recurso liberado sin "
         "reasignar, que ya incluye el de Cañada Seca.", 300, "HU-2.4")
    page.goto(f"{base}/dictamen/sesiones/{seg.pk}/")
    esperar(1000)
    resaltar(page.locator("[data-prueba=lista-espera]"), 4200)
    cedro = exp("Plantación El Cedro")
    vereda = exp("Vereda Alta")
    honda = exp("Cañada Honda")
    nota(f"Desistimiento de <b>Plantación El Cedro</b>: ya tiene una ministración solicitada.", 300, "HU-2.4")
    page.locator("#form-acuerdo").scroll_into_view_if_needed()
    elegir("#id_tipo", "[Dd]esistimiento", 400)
    escribir("#id_causa", "Escrito de desistimiento presentado en la Delegación", 18)
    escribir("#id_descripcion", "Se acepta el desistimiento y se libera su recurso", 18)
    page.select_option("#id_expedientes", [str(cedro.pk)])
    esperar(500)
    clic(page.locator("button:has-text('Registrar acuerdo')"), 1000)
    nota("No se permite: con una ministración solicitada o pagada <b>procede el reintegro</b>, no la baja.", 600, "HU-2.4")
    resaltar(page.locator("#mensajes .alert-danger"), 3600)
    nota(f"El mismo acuerdo con <b>Vereda Alta</b>, que tiene su contrato en la Delegación y aún no firma.", 300, "HU-2.4")
    page.locator("#form-acuerdo").scroll_into_view_if_needed()
    elegir("#id_tipo", "[Dd]esistimiento", 400)
    escribir("#id_causa", "Escrito de desistimiento presentado en la Delegación", 18)
    escribir("#id_descripcion", "Se acepta el desistimiento y se libera su recurso", 18)
    page.select_option("#id_expedientes", [str(vereda.pk)])
    esperar(500)
    clic(page.locator("button:has-text('Registrar acuerdo')"), 1000)
    nota("Sale de la lista («Baja · recurso liberado») y su monto se suma al <b>recurso liberado</b>.", 600, "HU-2.4")
    resaltar(page.locator("[data-prueba=recurso-liberado]"), 2600)
    resaltar(page.locator("[data-prueba=movimientos]"), 2800)
    entrar("del_toluca", "la Delegación Toluca")
    nota("La persona dada de baja <b>ya no firma</b> su contrato.", 300, "HU-2.4")
    page.goto(f"{base}/contrato/contratos/{vereda.folio}/firmar/")
    esperar(900)
    resaltar(page.locator("[data-prueba=sin-firma-no-se-recibe]"), 3600)
    entrar("comite", "la Secretaría Técnica")
    page.goto(f"{base}/dictamen/sesiones/{seg.pk}/")
    esperar(800)
    nota(f"<b>Reasignación</b> a la primera de la lista de espera, <b>Cañada Honda</b>, sin rebasar el recurso liberado.", 300,
         "HU-2.4")
    page.locator("#form-acuerdo").scroll_into_view_if_needed()
    elegir("#id_tipo", "[Rr]easignaci", 400)
    escribir("#id_descripcion", "Reasignar el recurso liberado a la primera solicitud de la lista de espera", 18)
    page.select_option("#id_expedientes", [str(honda.pk)])
    esperar(500)
    clic(page.locator("button:has-text('Registrar acuerdo')"), 1000)
    resaltar(page.locator("[data-prueba=movimientos]"), 3200)
    resaltar(page.locator("#tabla-acuerdos"), 3200)
    nota("Se cierra la sesión: con una reasignación, su acta queda autorizada para publicar.", 300, "HU-2.4")
    clic(page.locator("button:has-text('Cerrar la sesión')"), 1200)
    entrar("dir_drff", "la Dirección")
    nota("La Dirección <b>publica</b> la reasignación: Cañada Honda aparece como «Reasignación».", 300, "HU-2.4")
    resaltar(page.locator("[data-prueba=panel-por-publicar]"), 2000)
    clic(page.locator(f"[data-prueba=panel-por-publicar] a:has-text('{seg.numero}')"), 900)
    resaltar(page.locator("[data-prueba=reasignada]"), 2800)
    clic(page.locator("button:has-text('Publicar los listados')"), 1000)
    resaltar(page.locator("[data-prueba=publicada]"), 2400)
    nota("En <b>Beneficiarios</b>: Cañada Honda resaltada con su acuerdo y su situación; abajo, la baja de Vereda Alta con su "
         "causa y el recurso que liberó.", 300, "HU-2.4")
    page.goto(f"{base}/dictamen/beneficiarios/?ejercicio={ps.pk}")
    esperar(1000)
    resaltar(page.locator("[data-prueba=reasignada]"), 3000)
    resaltar(page.locator("#tabla-bajas"), 3400)
    A.tarjeta_ok("HU-2.4", ["En pantalla: el desistimiento de Vereda Alta con su causa, el expediente y el área que lo atiende; "
                            "el de Plantación El Cedro se rechazó por tener una ministración solicitada (procede el reintegro).",
                            "En pantalla: Vereda Alta dada de baja (ya no firma) y Cañada Honda, primera de la lista de espera, "
                            "entra sin rebasar el recurso liberado; la reasignación se publica.",
                            "En la pestaña «Trazabilidad»: los movimientos del listado con usuario, fecha y hora."],
                 titulo="Reasignaciones e incidentes, con contrato y pagos", criterios=crit_24)

    # ======================= Trazabilidad de M3 y M5 =======================
    A.marca("Observación del profesor · Trazabilidad en M3 y M5", RESPONSABLE["traza"])
    A.tarjeta(f"<div class='cuerpo'><div class='historia'>{e(ESPEC['criterio_trazabilidad'])}</div>"
              "<ul class='grande'><li>Es criterio de aceptación de las <b>siete historias de M3 y M5</b>.</li>"
              "<li>Cada registro de publicación, contrato, firma, vale, salida de planta, oficio, comprobante, solicitud, "
              "revisión, pago, remisión y cheque guarda su <b>historial</b> en la base de datos.</li>"
              "<li>Se consulta en la pestaña <b>«Trazabilidad»</b> del expediente, con filtro por registro.</li></ul></div>"
              "<div class='meta'><span>Responsable: <b>Joshua</b></span><span>Observación del profesor (23-nov)</span></div>",
              9500, sup="Observación del profesor", titulo="Trazabilidad en la base de datos (M3 y M5)")
    entrar("dir_drff", "la Dirección")
    A.responsable("traza")
    abrir(folio)
    nota(f"La pestaña <b>Trazabilidad</b> de {folio}: cada alta y cambio, con usuario, unidad, fecha y hora, y los valores "
         "anteriores y nuevos.", 300)
    pestana("trazabilidad", 900)
    resaltar(page.locator("#tabla-trazabilidad"), 4400)
    opciones = page.locator("select[name=registro] option").all_inner_texts()
    for patron, texto in (("[Vv]ale", "Filtrada por el <b>Vale de Planta</b>."), ("[Pp]ago", "Y por el <b>pago</b>.")):
        op = next((o for o in opciones if re.search(patron, o)), None)
        if op:
            nota(texto, 300)
            with page.expect_navigation():
                page.select_option("select[name=registro]", label=op)
            page.wait_for_load_state("networkidle")
            esperar(900)
            resaltar(page.locator("#tabla-trazabilidad"), 3600)
    nota("La <b>Bitácora</b> trae cada paso del trámite en orden, con la unidad que lo hizo.", 300)
    pestana("bitacora", 900)
    resaltar(page.locator("#tabla-bitacora"), 4000)
    A.sin_nota()

    # ======================= HU-7.2 =======================
    A.tarjeta_hu("HU-7.2")
    page.goto(A.calc)
    page.wait_for_function("""() => { const c = document.getElementById('cargando');
        return c && c.hidden && document.querySelectorAll('#filas tr').length > 0; }""", timeout=60000)
    esperar(1200)
    A.responsable("HU-7.2")
    nota("En la Calculadora, modo <b>Comparar años</b>: se eligen el año inicial y el final. Desde 2024 hasta 2025.", 300,
         "HU-7.2")
    apuntar = A.apuntar
    apuntar(page.locator("#hasta"), 300)
    page.select_option("#hasta", "2025")
    apuntar(page.locator("#desde"), 300)
    page.select_option("#desde", "2024")
    page.wait_for_function("() => document.getElementById('balance-titulo')?.textContent.includes('2024 → 2025') && "
                           "document.getElementById('cargando').hidden", timeout=30000)
    esperar(1500)
    nota("<b>Balance del periodo</b> para el Estado: pérdida por incendio, otras pérdidas, ganancia y cambio neto, en hectáreas.",
         600, "HU-7.2")
    resaltar(page.locator("#balance"), 5200)
    nota("El <b>histograma</b>: cuántos municipios pierden o ganan bosque, por intervalos de cambio neto.", 600, "HU-7.2")
    resaltar(page.locator("#histograma"), 3600)
    resaltar(page.locator("#hist-resumen"), 2800)
    nota("Y para cada municipio: por ejemplo, <b>Luvianos</b>, resaltado en su intervalo.", 300, "HU-7.2")
    escribir("#buscar", "Luvianos", 60)
    page.dispatch_event("#buscar", "change")
    page.wait_for_function("n => document.getElementById('balance-resumen').textContent.startsWith(n)", arg="Luvianos",
                           timeout=20000)
    esperar(1200)
    resaltar(page.locator("#balance"), 4400)
    resaltar(page.locator("#histograma"), 2600)
    A.tarjeta_ok("HU-7.2", ["En pantalla: pérdida, ganancia y cambio neto 2024 → 2025 del Estado y de Luvianos; los 125 municipios "
                            "tienen su balance.",
                            "En pantalla: el histograma del periodo elegido, con su tabla equivalente; cambia con el periodo."])

    # ======================= HU-7.3 =======================
    A.tarjeta_hu("HU-7.3")
    page.goto(A.calc)
    page.wait_for_function("""() => { const c = document.getElementById('cargando');
        return c && c.hidden && document.querySelectorAll('#filas tr').length > 0; }""", timeout=60000)
    esperar(900)
    A.responsable("HU-7.3")
    page.select_option("#hasta", "2025")
    page.select_option("#desde", "2023")
    page.wait_for_function("() => document.getElementById('incendios-titulo')?.textContent.includes('2023 → 2025') && "
                           "document.getElementById('cargando').hidden", timeout=30000)
    esperar(900)
    nota("Periodo <b>2023 → 2025</b>. La vista <b>Incendios</b> del mapa: un círculo por incendio de CONAFOR, proporcional a "
         "lo quemado en el bosque.", 300, "HU-7.3")
    A.clic(page.get_by_role("radio", name="Incendios", exact=True), 300)
    page.wait_for_function("() => document.getElementById('cargando').hidden && document.querySelector('#vistas "
                           "[data-vista=incendios]').getAttribute('aria-checked') === 'true'", timeout=30000)
    esperar(1200)
    resaltar(page.locator("#mapa"), 3600)
    puntos = page.locator("circle.punto-inc")
    if puntos.count():
        grandes = puntos.evaluate_all("cs => cs.map((c, i) => [Number(c.getAttribute('r')) || 0, i]).sort((a, b) => b[0] - a[0])"
                                      ".slice(0, 1).map(x => x[1])")
        objetivo = puntos.nth(grandes[0] if grandes else 0)
        nota("Al tocar uno: su clave, <b>fecha</b>, municipio y hectáreas; su posición es su <b>ubicación</b>.", 300, "HU-7.3")
        try:
            objetivo.hover(timeout=3000)
            objetivo.click(timeout=3000)
        except Exception:
            pass
        esperar(3600)
    nota("Y 2025 queda <b>señalado</b>: CONAFOR aún no publica sus incendios; no se presenta como cero.", 300, "HU-7.3")
    resaltar(page.locator("#aviso-capa"), 3200)
    nota("Debajo, los incendios del periodo y la <b>pérdida por incendio por año</b>.", 300, "HU-7.3")
    page.locator("#incendios").scroll_into_view_if_needed()
    A.clic(page.locator("#inc-abrir"), 300)
    page.wait_for_function("() => document.querySelector('#tabla-incendios tbody') !== null && "
                           "document.getElementById('cargando').hidden", timeout=30000)
    esperar(900)
    resaltar(page.locator("#tabla-incendios-anio"), 4400)
    nota("La tabla de incendios se ordena por fecha o por hectáreas (aquí, por lo quemado en el bosque); cada fila con fecha, "
         "municipio y clave.", 300, "HU-7.3")
    A.clic(page.locator("#tabla-incendios th[data-c=en_bosque_ha] button"), 400)
    columna = page.locator("#tabla-incendios th[aria-sort]")
    if columna.count() and columna.first.get_attribute("aria-sort") == "ascending":
        A.clic(columna.first.locator("button"), 400)
    resaltar(page.locator("#tabla-incendios"), 3800)
    nota("Por municipio: <b>Amatepec</b>, con sus incendios y su pérdida.", 300, "HU-7.3")
    escribir("#buscar", "Amatepec", 60)
    page.dispatch_event("#buscar", "change")
    page.wait_for_function("n => document.getElementById('inc-cuenta')?.textContent.includes(n)", arg="Amatepec",
                           timeout=20000)
    esperar(1200)
    resaltar(page.locator("#tabla-incendios-anio"), 3200)
    A.tarjeta_ok("HU-7.3", ["En pantalla: cada incendio en el mapa en su ubicación, con su clave, fecha y municipio.",
                            "En pantalla: la pérdida por incendio por año del Estado y de Amatepec, y en la tabla por municipio.",
                            "En pantalla: 2025 señalado «CONAFOR aún no publica los incendios de 2025», nunca como cero."])

    # ======================= Cierre =======================
    sistema, calc_n = total_pruebas()
    A.marca("Cómo se comprobó")
    A.tarjeta("<div class='cuerpo'><ul class='grande'>"
              f"<li><b>9 historias</b> del sprint 2 construidas, con <b>{sistema} pruebas automáticas</b> del sistema y "
              f"<b>{calc_n}</b> de la Calculadora: al menos una por criterio, más los recorridos completos por la interfaz.</li>"
              "<li>De la publicación al pago, cada paso deja <b>acuse</b>, fecha y hora, y queda en la <b>trazabilidad</b>.</li>"
              "<li>Plazos, montos, requisitos y formas de pago son <b>datos</b> tomados de las Reglas de Operación de cada "
              "programa (CC, PS, RHF y PSAHEM).</li></ul>"
              "<p style='font-size:17px;color:#444'>Recorrido guiado por la secuencia de prueba del sprint 2 (datos de "
              "prueba: Omar · recorridos completos: Angel · revisión e integración: Joshua).</p></div>", 12000,
              titulo="Cómo se comprobó")
    A.marca("Lo que sigue (sprint 3)")
    A.tarjeta("<div class='cuerpo'><ul class='grande'>"
              "<li><b>Sprint 3:</b> ejecución y verificación (M4), seguimiento y cierre (M6).</li>"
              "<li>En la Calculadora: uso del suelo en las pérdidas (HU-7.4) y especies (HU-7.5).</li>"
              "<li>Reglas de Manejo Forestal Sustentable (MFS) y Guardabosques (PEG).</li>"
              "<li>Las 8 historias restantes siguen el mismo camino: criterio, prueba y pantalla.</li></ul>"
              "<p style='font-size:22px;margin-top:30px'><b>Gracias.</b></p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>github.com/Zavjosh05/FEPI · rama sprint-2</span></div>",
              10000, titulo="Lo que sigue")
