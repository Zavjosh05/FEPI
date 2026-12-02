"""Graba el video de demostración del sprint 1 (no es una prueba del proyecto; se copia aquí solo para grabar).

Recorre la plataforma con una solicitud nueva, de la ventanilla al acta del Comité y sus reasignaciones, más la
Calculadora, con subtítulos, cursor visible, resaltado de lo que se explica y tarjetas por historia de usuario. Las
historias y sus criterios se leen de especificacion/modelo.json, así que el video sigue al modelo vigente.
"""
import base64
import functools
import html
import json
import re
import shutil
import threading
import time
from datetime import timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from django.core.management import call_command
from django.utils import timezone
from playwright.sync_api import expect

from dictamen.models import SesionComite
from nucleo import documentos_prueba as dp
from nucleo.models import Ejercicio, Requisito
from pruebas import vista_documentos as vd
from pruebas.fixtures_m2 import fecha_sesion

pytestmark = [pytest.mark.navegador, pytest.mark.timeout(3600)]  # la grabación pasa del límite de 300 s de pytest.ini

APP = Path(__file__).resolve().parents[2]
SALIDA = Path("/video/salida")
DATOS = Path("/datos_prueba/sprint_1")
CAPTURAS = Path("/entregas/sprint_1/capturas")
CALCULADORA = Path("/docs/calculadora")
ANCHO, ALTO = 1280, 720
VERDE = "#1e4d2b"

MODELO = {h["id"]: h for h in json.loads((APP / "especificacion" / "modelo.json").read_text(encoding="utf-8"))["historias"]}
MODULOS = {"1": "Módulo 1 · Recepción y expediente", "2": "Módulo 2 · Dictamen y Comité", "7": "Módulo 7 · Calculadora forestal"}
QUIEN = {"HU-1.1": "Personal de la Delegación", "HU-1.2": "Personal de la Delegación", "HU-1.3": "Personal de la Delegación",
         "HU-1.4": "Personal del área responsable del programa (Dirección)",
         "HU-2.1": "Personal del área responsable del programa (Dirección)", "HU-2.2": "Personal de la Unidad Jurídica",
         "HU-2.3": "Integrante del Comité (Secretaría Técnica)", "HU-2.4": "Integrante del Comité (Secretaría Técnica)",
         "HU-7.1": "Integrante del equipo desarrollador"}
RESPONSABLE = {"HU-1.1": "Omar", "HU-1.2": "Omar", "HU-1.3": "Omar", "HU-1.4": "Omar", "HU-2.1": "Cin", "HU-2.2": "Cin",
               "HU-2.3": "Joshua", "HU-2.4": "Angel", "HU-7.1": "Angel"}
TRAZA = "En la pestaña «Trazabilidad» del expediente: quién hizo cada cambio, con fecha, hora y valores anteriores y nuevos."


def pruebas_de(clave):
    nombre = "test_" + clave.lower().replace("-", "_").replace(".", "_")
    total = 0
    for f in list((APP / "pruebas").glob(f"{nombre}*.py")) + list((APP.parent / "pruebas" / "calculadora").glob(f"{nombre}*.py")):
        total += len(re.findall(r"^\s*def test_", f.read_text(encoding="utf-8"), re.M))
    return total


def total_pruebas():
    return sum(len(re.findall(r"^\s*def test_", f.read_text(encoding="utf-8"), re.M))
               for f in (APP / "pruebas").rglob("test_*.py") if "zz_video" not in f.name)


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


def test_zz_video_sprint_1(datos_e2e, browser, live_server, contrasena):
    call_command("cargar_demo")
    base = live_server.url
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Silencioso, directory=str(CALCULADORA)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    calc = f"http://127.0.0.1:{srv.server_address[1]}/"

    crudo = SALIDA / "crudo"
    shutil.rmtree(crudo, ignore_errors=True)
    ctx = browser.new_context(viewport={"width": ANCHO, "height": ALTO}, locale="es-MX", timezone_id="America/Mexico_City",
                              record_video_dir=str(crudo), record_video_size={"width": ANCHO, "height": ALTO})
    ctx.add_init_script(INIT)
    # Los avisos de la bandeja son plegables y se recuerdan en el navegador: en el video empiezan todos abiertos.
    ctx.add_init_script("try { localStorage.setItem('probosque.avisos-abiertos', '[\"*\"]') } catch (e) {}")
    page = ctx.new_page()
    t0 = time.monotonic()
    marcas = []

    def esperar(ms):
        page.wait_for_timeout(ms)

    def marca(titulo):
        marcas.append((round(time.monotonic() - t0), titulo))

    def nota(texto, ms=3800, hu=None):
        h = (f"<b class='hu'>{hu}</b>" if hu else "") + texto
        page.evaluate("h => window.__nota && window.__nota(h)", h)
        if ms:
            esperar(ms)

    def sin_nota():
        page.evaluate("() => window.__nota && window.__nota('')")

    def resaltar(loc, ms=2200):
        if loc.count() == 0:
            print("AVISO: no se encontró el elemento para resaltar")
            esperar(ms)
            return
        loc.first.scroll_into_view_if_needed()
        loc.first.evaluate("el => { el.dataset.vidOutline = el.style.outline; el.style.outline = '4px solid #f0a020';"
                           " el.style.outlineOffset = '3px'; }")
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
        loc = page.locator(selector).first
        apuntar(loc, 250)
        loc.click(force=True)
        loc.press_sequentially(texto, delay=retardo)

    def elegir(selector, patron, ms=500):
        apuntar(page.locator(selector), 300)
        for o in page.locator(f"{selector} option").all():
            if re.search(patron, o.inner_text()):
                page.select_option(selector, o.get_attribute("value"), force=True)
                esperar(ms)
                return
        raise AssertionError(f"No hay opción {patron} en {selector}")


    def menu(texto, ms=700):
        enlace = page.locator(f".navbar a:has-text('{texto}')").first
        if not enlace.is_visible():
            padre = enlace.locator("xpath=ancestor::*[contains(@class,'dropdown')][1]")
            boton = padre.locator(".dropdown-toggle").first
            if boton.count():
                clic(boton, 500)
        if enlace.is_visible():
            clic(enlace, ms)
        else:
            page.goto(base + enlace.get_attribute("href"))
            esperar(ms)

    def tarjeta(cuerpo, ms, sup="PROBOSQUE · Programas 2026", titulo=""):
        page.set_content(f"<!doctype html><html lang='es'><head><meta charset='utf-8'><style>{CSS_TARJETA}</style></head>"
                         f"<body><div class='barra'><div class='sup'>{sup}</div><h1>{titulo}</h1></div>{cuerpo}</body></html>")
        esperar(ms)

    def tarjeta_hu(clave, ms=None):
        h = MODELO[clave]
        marca(f"{clave} · {h['titulo']}")
        crit = "".join(f"<li>{e(c)}</li>" for c in h["criterios"])
        cuerpo = (f"<div class='cuerpo'><div class='historia'>{e(h['texto'])}</div>"
                  f"<h2>Criterio{'s' if len(h['criterios']) > 1 else ''} de aceptación</h2><ol>{crit}</ol></div>"
                  f"<div class='meta'><span>Usuario: {e(QUIEN[clave])}</span><span><b>Responsable: {RESPONSABLE[clave]}</b> · "
                  f"{h['puntos']} puntos · sprint 1</span></div>")
        tarjeta(cuerpo, ms or 9000 + 2500 * len(h["criterios"]), sup=e(MODULOS[clave[3]]), titulo=f"{clave} · {e(h['titulo'])}")

    def responsable(clave):
        nota(f"Responsable de {clave}: <b>{RESPONSABLE[clave]}</b>.", 2200, clave)

    def tarjeta_ok(clave, evidencias, ms=None):
        h = MODELO[clave]
        assert len(evidencias) == len(h["criterios"]), (clave, len(evidencias), len(h["criterios"]))
        items = "".join(f"<li>{e(c)}<span class='ev'>{ev}</span></li>" for c, ev in zip(h["criterios"], evidencias))
        cuerpo = (f"<div class='cuerpo'><h2>Cómo se cumple</h2><ul class='ok'>{items}</ul></div>"
                  f"<div class='meta'><span>Pruebas automáticas de la historia: {pruebas_de(clave)}</span>"
                  f"<span><b>Responsable: {RESPONSABLE[clave]}</b></span></div>")
        tarjeta(cuerpo, ms or 6000 + 2600 * len(h["criterios"]), sup=f"{clave} · {e(h['titulo'])}", titulo="Criterios cumplidos")

    def imagen(nombre, titulo, pie, ms=8500, sup="Captura del sistema"):
        datos = base64.b64encode((CAPTURAS / nombre).read_bytes()).decode()
        cuerpo = f"<div class='img'><img src='data:image/png;base64,{datos}'></div><div class='pie'>{pie}</div>"
        tarjeta(cuerpo, ms, sup=sup, titulo=titulo)

    def ver_documentos(docs, titulo, pie, sup="Documento que genera el sistema", ms=7500, paginas=1):
        """Muestra las primeras hojas de los PDF ``docs`` [(título, bytes)] y vuelve a la pantalla en la que estaba."""
        if not docs:
            print("AVISO: no hay documentos para mostrar:", titulo)
            return
        volver = page.url
        tarjeta(vd.tarjeta_html(docs[:4], paginas=paginas) + f"<div class='pie'>{pie}</div>", ms, sup=sup, titulo=titulo)
        page.goto(volver)
        page.wait_for_load_state("networkidle")
        esperar(600)

    subidos = SALIDA / "documentos_subidos"
    subidos.mkdir(parents=True, exist_ok=True)

    def entrar(usuario, quien):
        page.context.clear_cookies()
        page.goto(f"{base}/entrar/")
        nota(f"Entra <b>{quien}</b> (usuario <code>{usuario}</code>).", 1800)
        escribir("#id_username", usuario, 45)
        page.fill("#id_password", contrasena)
        esperar(400)
        clic(page.locator("button[type=submit]"), 300)
        page.wait_for_url("**/bandeja/**")
        esperar(1200)

    def abrir_expediente(folio):
        clic(page.locator(f"#tabla-bandeja a:has-text('{folio}')"), 300)
        page.wait_for_url(f"**/recepcion/expediente/{folio}/**")
        esperar(900)

    def pestana(clave, ms=900):
        clic(page.locator(f"a[data-pestana={clave}]"), 200)
        page.wait_for_url(f"**pestana={clave}")
        esperar(ms)

    try:
        _recorrido(page, base, cc, calc, contrasena, esperar, marca, nota, sin_nota, resaltar, apuntar, clic, escribir, elegir,
                   tarjeta, tarjeta_hu, responsable, tarjeta_ok, imagen, entrar, abrir_expediente, pestana, menu, ver_documentos)
    except Exception:
        SALIDA.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SALIDA / "error.png"), full_page=True)
        raise
    video = page.video
    ctx.close()
    srv.shutdown()
    SALIDA.mkdir(parents=True, exist_ok=True)
    shutil.copy(video.path(), SALIDA / "video_crudo.webm")
    (SALIDA / "marcas.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")


def _recorrido(page, base, cc, calc, contrasena, esperar, marca, nota, sin_nota, resaltar, apuntar, clic, escribir, elegir,
               tarjeta, tarjeta_hu, responsable, tarjeta_ok, imagen, entrar, abrir_expediente, pestana, menu, ver_documentos):
    subidos = SALIDA / "documentos_subidos"   # los documentos de prueba que se suben (los crea el test)
    # ======================= Apertura =======================
    marca("Presentación")
    tarjeta("<div class='cuerpo grande'><p><b>Sistema de programas y Calculadora forestal</b></p>"
            "<p>Demostración de las 9 historias de usuario del sprint 1, con los ajustes de la revisión del profesor: "
            "recepción de la solicitud, dictamen, Comité, reasignaciones e incidentes, y masa forestal por año.</p>"
            "<p style='color:#555;font-size:20px'>Todo lo que se ve es la plataforma funcionando con datos de demostración "
            "(ficticios).</p></div>"
            "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>Prototipo · sprint 1</span></div>",
            9000, titulo="PROBOSQUE · Programas 2026")
    filas = [("M1", "Recepción y expediente", "HU-1.1 a HU-1.4", True), ("M2", "Dictamen y Comité", "HU-2.1 a HU-2.4", True),
             ("M3", "Publicación y contrato", "HU-3.1 a HU-3.4", False), ("M4", "Ejecución y verificación", "HU-4.1 a HU-4.3", False),
             ("M5", "Pagos", "HU-5.1 a HU-5.3", False), ("M6", "Seguimiento y cierre", "HU-6.1 a HU-6.3", False),
             ("M7", "Calculadora forestal", "HU-7.1 a HU-7.5", None)]
    tabla = "".join(
        f"<tr><td><b>{m}</b></td><td>{n}</td><td>{h}</td><td>"
        + ("<span class='chip si'>Construido</span>" if s else "<span class='chip si'>HU-7.1 construida</span> "
           "<span class='chip no'>7.2 a 7.5: sprints 2 y 3</span>" if s is None else "<span class='chip no'>Sprints 2 y 3</span>")
        + "</td></tr>" for m, n, h, s in filas)
    tarjeta(f"<div class='cuerpo'><table><tr><th>Módulo</th><th>Nombre</th><th>Historias</th><th>Situación</th></tr>{tabla}"
            "</table><p style='font-size:18px;margin-top:16px'>26 funciones y 26 historias de usuario: una historia por función. "
            "Los seis programas de PROBOSQUE comparten estos módulos; en el sprint 1 se cargaron las reglas de "
            "Capturando Carbono.</p></div>", 12000, titulo="Los 7 módulos y sus historias")
    marca("El equipo y sus tareas")
    equipo = [("Joshua", "Coordinación y núcleo técnico", "Infraestructura, núcleo común, HU-2.3 Sesión de aprobación; "
               "vistas de candidatos y beneficiarios, y trazabilidad", 13),
              ("Omar", "Recepción (M1)", "HU-1.1 Registro, HU-1.2 Revisión, HU-1.3 Ubicación y HU-1.4 Validación, con la "
               "observación de cada faltante", 14),
              ("Cin", "Reglas y dictamen (M2)", "Reglas de Capturando Carbono, HU-2.1 y HU-2.2 con su documento PDF y la "
               "revisión de la propiedad", 13),
              ("Angel", "Calculadora, seguimiento e integración", "HU-7.1 Masa forestal por año, HU-2.4 Reasignaciones e "
               "incidentes y los recorridos completos de prueba", 14)]
    filas_eq = "".join(f"<tr><td><b>{n}</b></td><td>{r}</td><td>{t}</td><td style='text-align:center'>{p}</td></tr>"
                       for n, r, t, p in equipo)
    tarjeta(f"<div class='cuerpo'><table><tr><th>Persona</th><th>Rol</th><th>Tareas del sprint 1</th><th>Puntos</th></tr>"
            f"{filas_eq}</table><p style='font-size:18px;margin-top:16px'>En cada historia se indica quién es responsable.</p>"
            "</div>", 13000, titulo="El equipo y sus tareas")

    # ======================= HU-1.1 =======================
    tarjeta_hu("HU-1.1")
    entrar("del_amecameca", "el personal de la Delegación Regional Forestal Amecameca")
    responsable("HU-1.1")
    nota("La <b>bandeja</b> muestra lo que le toca atender a la Delegación.", 3000, "HU-1.1")
    menu("Registrar solicitud", 300)
    page.wait_for_url("**/recepcion/registrar/")
    esperar(800)
    secciones = page.locator(".titulo-seccion")
    nota("El formulario tiene los tres grupos de datos que pide la historia: <b>específicos del programa</b>, "
         "<b>del predio</b> y <b>generales de la persona solicitante</b>.", 1500, "HU-1.1")
    for i in range(3):
        resaltar(secciones.nth(i), 1500)
    nota("Datos específicos del programa: tipo de persona y modalidad, según las reglas de Capturando Carbono.", 300, "HU-1.1")
    elegir("#id_tipo_persona", "Persona física", 700)
    elegir("#id_modalidad", "Reforestación", 900)
    nota("Datos del predio. Al elegir el municipio, el sistema confirma que lo atiende esta Delegación.", 300, "HU-1.1")
    elegir("#id_municipio", "^Amecameca", 900)
    resaltar(page.locator("#delegacion-municipio"), 2000)
    escribir("#id_nombre_predio", "Predio Las Palomas")
    escribir("#id_superficie_solicitada_ha", "12")
    escribir("#id_localidad", "San Diego Huehuecalco")
    nota("Datos generales de la persona solicitante.", 300, "HU-1.1")
    escribir("#id_solicitante_nombre", "Teresa Aguilar Montes")
    escribir("#id_curp", "AUMT780214MMCGNR03", 40)
    escribir("#id_telefono", "5550000001")
    esperar(600)
    nota("Se registra la solicitud.", 1200, "HU-1.1")
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar y generar acuse')"), 300)
    page.wait_for_url("**/recepcion/expediente/**")
    folio = re.search(r"/expediente/([^/?]+)/", page.url).group(1)
    esperar(900)
    nota(f"Se genera el <b>folio único</b> de la solicitud: <b>{folio}</b> (programa, ejercicio, Delegación y consecutivo).",
         1000, "HU-1.1")
    resaltar(page.locator("h1"), 3200)
    nota("Además queda el acuse de recepción en PDF, con fecha y hora, y el expediente en «Solicitud recibida».", 800, "HU-1.1")
    resaltar(page.locator("[data-prueba=acuse-recepcion]"), 2200)
    ver_documentos(vd.nuevos(antes), "Acuse de recepción", "El acuse que genera el sistema al registrar la solicitud: "
                   "folio, fecha y hora de recepción, datos del predio y de la persona solicitante.", paginas=2)
    nota("<b>Trazabilidad</b>: la pestaña del mismo nombre guarda en la base de datos quién hizo cada cambio, con fecha, "
         "hora y valores anteriores y nuevos.", 300, "HU-1.1")
    pestana("trazabilidad", 800)
    resaltar(page.locator("#tabla-trazabilidad"), 4200)
    tarjeta_ok("HU-1.1", [f"En pantalla: folio {folio}. La base de datos no admite dos folios iguales y el consecutivo no se "
                          "repite aunque cambie la Delegación.", TRAZA])

    # ======================= HU-1.2 (revisión) =======================
    tarjeta_hu("HU-1.2")
    entrar("del_amecameca", "la Delegación")
    responsable("HU-1.2")
    abrir_expediente(folio)
    pestana("requisitos", 600)
    nota("La pestaña <b>Requisitos</b> trae los de Capturando Carbono para persona física y reforestación, con su numeral "
         "de las Reglas de Operación.", 4000, "HU-1.2")
    resaltar(page.locator("[data-prueba=boton-enviar]"), 600)
    nota("Mientras haya requisitos sin revisar, el botón para enviar a la Dirección está desactivado.", 3000, "HU-1.2")
    filas = page.eval_on_selector_all("tbody.req-fila", "els => els.map(e => ({id: e.id, clave: e.dataset.clave}))")
    # Cada requisito con el documento que la persona entregaría (datos inventados de Teresa Aguilar Montes).
    datos_persona = dict(dp.EJEMPLO, folio=folio)
    documentos = {}
    for f in filas:
        texto = Requisito.objects.filter(ejercicio=cc, clave=f["clave"]).values_list("texto", flat=True).first() or ""
        ruta = subidos / f"{f['clave']}.pdf"
        ruta.write_bytes(dp.para_requisito(texto, **datos_persona))
        documentos[f["id"]] = (dp.tipo_para_requisito(texto), ruta)
    muestra, vistos = [], set()
    for tipo, ruta in documentos.values():
        if tipo not in vistos and tipo in ("solicitud_unica", "identificacion", "comprobante_domicilio",
                                           "acreditacion_propiedad", "plano", "curp"):
            vistos.add(tipo)
            muestra.append((dp.TIPOS[tipo][1], ruta.read_bytes()))
    nota("La persona entregó sus documentos; cada uno se digitaliza y se sube en su requisito.", 2000, "HU-1.2")
    ver_documentos(muestra, "Documentos que entrega la persona solicitante",
                   "Documentos de prueba con datos inventados (sin validez oficial), uno por requisito.",
                   sup="Documentos de prueba", ms=9000)
    for n, f in enumerate(filas):
        lento = n < 3
        fila = page.locator(f"#{f['id']}")
        boton = fila.locator("button:has-text('Revisar')")
        if lento:
            clic(boton, 500)
        else:
            boton.scroll_into_view_if_needed()
            boton.click()
        form = fila.locator("form")
        expect(form).to_be_visible()
        opciones = form.locator("select[name=estado] option").evaluate_all("os => os.map(o => o.value)")
        lleva_archivo = form.locator("input[name=archivo]").count() > 0
        if "no_aplica" in opciones and n != 0:
            form.locator("select[name=estado]").select_option("no_aplica")
            texto = "Un requisito condicional que no aplica se marca <b>no aplica</b>."
        else:
            form.locator("select[name=estado]").select_option("entregado")
            texto = "Un requisito presentado se marca <b>entregado</b>"
            if lleva_archivo:
                form.locator("input[name=archivo]").set_input_files(str(documentos[f["id"]][1]))
                texto += ", con su <b>archivo digitalizado</b>."
            else:
                texto += " (o «cumple», si es una condición sin documento)."
        if lento:
            nota(texto, 2600, "HU-1.2")
            clic(form.locator("button:has-text('Guardar')"), 900)
        else:
            if n == 3:
                nota("Así se revisan todos los requisitos del expediente.", 0, "HU-1.2")
            form.locator("button:has-text('Guardar')").click()
            esperar(220)
        expect(page.locator(f"#{f['id']} [data-prueba=estado-req]")).not_to_have_text("Sin revisar")
    esperar(800)
    resaltar(page.locator("[data-prueba=panel-envio]"), 600)
    nota("Ya revisados todos (entregados, «cumple» o «no aplica»), el envío queda disponible. Antes se ubica el predio.",
         3400, "HU-1.2")

    # ======================= HU-1.3 =======================
    tarjeta_hu("HU-1.3")
    entrar("del_amecameca", "la Delegación")
    responsable("HU-1.3")
    abrir_expediente(folio)
    pestana("ubicacion", 600)
    page.wait_for_selector("#mapa[data-listo='1']")
    nota("En <b>Ubicación</b> se sube el polígono levantado en campo (GeoJSON, KML o Shapefile) o se dibuja en el mapa.",
         3400, "HU-1.3")
    page.set_input_files("#id_archivo", str(DATOS / "poligonos" / "01_amecameca_12ha.geojson"))
    nota("Lo levantó el <b>personal de la Delegación</b>: se carga el archivo del levantamiento.", 300, "HU-1.3")
    elegir("#id_levantado_por", "Delegación", 400)
    escribir("#id_responsable", "Brigada de la Delegación Amecameca")
    clic(page.locator("button:has-text('Registrar polígono')"), 300)
    page.wait_for_selector("#mapa[data-listo='1']")
    esperar(2200)
    nota("El polígono queda asociado al expediente: superficie calculada (12 ha) y «dentro del municipio».", 800, "HU-1.3")
    resaltar(page.locator("[data-prueba=poligono-vigente]"), 3000)
    nota("Ahora el <b>prestador de servicios forestales</b> corrige el levantamiento: el predio estaba en otro lugar.",
         3000, "HU-1.3")
    page.set_input_files("#id_archivo", str(DATOS / "poligonos" / "03_amecameca_cambio_de_lugar.geojson"))
    elegir("#id_levantado_por", "[Pp]restador", 500)
    escribir("#id_responsable", "Ing. Mario Ruiz Peña")
    escribir("#id_prestador_rfn", "RFN-MEX-0001", 35)
    escribir("#id_motivo_cambio", "El predio estaba mal ubicado en el primer levantamiento")
    clic(page.locator("button:has-text('Registrar polígono')"), 300)
    page.wait_for_selector("#mapa[data-listo='1']")
    esperar(2200)
    nota("Cambió de lugar: el historial conserva <b>el polígono anterior y el nuevo</b>, quién levantó cada uno y el motivo.",
         800, "HU-1.3")
    resaltar(page.locator("#historial-poligonos"), 4000)
    tarjeta_ok("HU-1.3", ["En pantalla: polígono vigente de 12 ha, dentro del municipio, levantado por la Delegación.",
                          "En pantalla: el historial marca «Cambio de lugar» y conserva los dos polígonos, con quién los "
                          "levantó (Delegación o prestador con su RFN).", TRAZA])

    # ======================= HU-1.2 (envío) =======================
    entrar("del_amecameca", "la Delegación")
    abrir_expediente(folio)
    pestana("requisitos", 500)
    nota("Con los requisitos revisados, la Delegación <b>envía el expediente digital a la Dirección</b>.", 600, "HU-1.2")
    clic(page.locator("[data-prueba=boton-enviar]"), 300)
    page.wait_for_url("**pestana=documentos")
    esperar(900)
    nota("Queda el acuse del envío con su <b>fecha y hora</b>, y el expediente pasa a «En revisión de la Dirección».",
         800, "HU-1.2")
    resaltar(page.locator("#tabla-acuses"), 2800)
    resaltar(page.locator("[data-prueba=estado]"), 2000)
    tarjeta_ok("HU-1.2", ["En pantalla: cada requisito con su resultado; los entregados llevan su archivo. Con alguno sin "
                          "revisar o faltante, el envío no se permite.",
                          "En pantalla: acuse del envío del expediente digital con fecha y hora; estado «En revisión de la "
                          "Dirección».", TRAZA])

    # ======================= HU-1.4 =======================
    tarjeta_hu("HU-1.4")
    entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    responsable("HU-1.4")
    nota("En la bandeja de la Dirección están la solicitud del video y <b>La Cañada</b>, otra de la demostración.", 3200, "HU-1.4")
    abrir_expediente("CC-2026-AME-0003")
    clic(page.locator("a:has-text('Validar expediente')"), 300)
    page.wait_for_url("**/validar/")
    esperar(800)
    nota("La pantalla de validación compara cada requisito con la revisión de la Delegación y con las reglas.", 3400, "HU-1.4")
    faltante = page.locator("input[aria-label^='Faltante']").first
    clave = faltante.get_attribute("aria-label").replace("Faltante", "").strip()
    clic(faltante, 300)
    nota(f"A La Cañada le falta un documento: se marca <b>faltante</b> y se escribe <b>su observación</b> (obligatoria): "
         f"qué falta o por qué no es válido.", 300, "HU-1.4")
    escribir(f"input[aria-label='Observación {clave}']", "El documento está ilegible; presentar una copia legible")
    escribir("#observaciones", "Un requisito por corregir")
    clic(page.locator("button:has-text('Emitir aviso de faltantes')"), 300)
    page.wait_for_url("**pestana=validacion")
    esperar(900)
    nota("Se emite el <b>aviso de faltantes con su fecha límite</b> (5 días hábiles), y el aviso <b>incluye la observación</b> "
         "de cada faltante.", 800, "HU-1.4")
    resaltar(page.locator("[data-prueba=fecha-limite]"), 2600)
    resaltar(page.locator("[data-prueba=aviso-faltantes]"), 3400)
    menu("Bandeja", 300)
    page.wait_for_url("**/bandeja/**")
    abrir_expediente(folio)
    clic(page.locator("a:has-text('Validar expediente')"), 300)
    page.wait_for_url("**/validar/")
    esperar(900)
    nota(f"El expediente {folio} está completo: se <b>valida</b>.", 1500, "HU-1.4")
    clic(page.locator("button:has-text('Validar expediente')"), 300)
    page.wait_for_url("**pestana=validacion")
    esperar(900)
    nota("Queda <b>validado</b>, con su constancia, y pasa a dictamen.", 800, "HU-1.4")
    resaltar(page.locator("[data-prueba=estado]"), 2600)
    sin_nota()
    imagen("hu_1_4_05_refrendo_documentacion_vigente.png", "Refrendo: documentación vigente",
           "En un refrendo vale la documentación legal que ya obra en PROBOSQUE si tiene hasta 3 años (dato de las reglas).",
           8500, sup="HU-1.4 · Validación del expediente")
    tarjeta_ok("HU-1.4", ["En pantalla: el expediente del video quedó validado y La Cañada con aviso de faltantes y fecha "
                          "límite en días hábiles.",
                          "En pantalla: el faltante de La Cañada lleva la observación de la Dirección, y el aviso la incluye.",
                          "En la captura: en refrendo, la documentación vigente de hasta 3 años se acepta.", TRAZA])

    # ======================= HU-2.1 =======================
    tarjeta_hu("HU-2.1")
    entrar("dir_drff", "la Dirección")
    responsable("HU-2.1")
    abrir_expediente(folio)
    pestana("dictamenes", 500)
    clic(page.locator("a:has-text('Elaborar dictamen técnico')"), 300)
    page.wait_for_url("**/dictamen/tecnico/**")
    page.wait_for_selector("#mapa[data-listo='1']")
    esperar(1800)
    nota("El <b>análisis cartográfico</b> lo hace la base de datos geográfica: superficie, rango del programa, municipio "
         "y traslapes con otras solicitudes.", 800, "HU-2.1")
    resaltar(page.locator("[data-prueba=traslapes]").locator("xpath=ancestor::table[1]"), 4000)
    nota("La <b>lista de verificación</b> trae los criterios de las reglas; se marca cada uno.", 1500, "HU-2.1")
    for criterio in page.locator("#tabla-verificacion tr[data-criterio]").all():
        si = criterio.locator("label[for$='-si']")
        if si.count():
            si.scroll_into_view_if_needed()
            si.hover()
            si.click()
            esperar(240)
    clic(page.locator("#id_resultado_0"), 300)
    escribir("#id_motivo", "Reforestación de 6 años con densidad suficiente; cumple los criterios de 8.1.1.1")
    nota("Resultado: <b>factible</b>, con su motivo.", 1200, "HU-2.1")
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar dictamen técnico')"), 300)
    page.wait_for_url("**pestana=dictamenes")
    esperar(800)
    resaltar(page.locator("[data-prueba=resumen-tecnico]"), 2600)
    nota("El dictamen se <b>expide como documento PDF</b> con folio, firmas y huella, y queda <b>adjunto al expediente</b>.",
         300, "HU-2.1")
    pestana("documentos", 800)
    resaltar(page.locator("[data-prueba=documento-dictamen]"), 3800)
    ver_documentos(vd.nuevos(antes), "Dictamen técnico", "El dictamen técnico que expide el sistema, con folio, resultado, "
                   "motivo y firmas.")
    nota("El <b>listado preliminar</b> reúne el resultado técnico y jurídico de cada solicitud y se exporta a Excel.", 300, "HU-2.1")
    menu("Listado preliminar", 300)
    page.wait_for_url("**/dictamen/listado/**")
    esperar(1000)
    resaltar(page.locator("table").first, 3800)
    sin_nota()
    imagen("hu_2_1_05_plazo_de_45_dias_habiles_peg.png", "Guardabosques: dictamen en 45 días hábiles",
           "En PEG el plazo de dictaminación es de 45 días hábiles desde la recepción; la pantalla dice si va en plazo.",
           8000, sup="HU-2.1 · Dictamen técnico")
    tarjeta_ok("HU-2.1", [f"En pantalla: dictamen técnico «Factible» de {folio}, con su motivo, expedido como PDF (folio DT-) "
                          "y adjunto en «Documentos y acuses».",
                          "En pantalla: listado preliminar con el resultado técnico y jurídico, exportable a CSV.",
                          "En la captura y en sus pruebas: el plazo de 45 días hábiles de Guardabosques.", TRAZA])

    # ======================= HU-2.2 =======================
    tarjeta_hu("HU-2.2")
    entrar("juridica", "la Unidad Jurídica")
    responsable("HU-2.2")
    menu("Incumplidas", 300)
    page.wait_for_url("**/dictamen/incumplidas/**")
    esperar(1000)
    nota("Dos catálogos con historial: el <b>Listado de Personas Beneficiarias Incumplidas</b> y los <b>predios con "
         "procedimiento o sanción</b>.", 4400, "HU-2.2")
    menu("Bandeja", 300)
    page.wait_for_url("**/bandeja/**")
    abrir_expediente(folio)
    pestana("dictamenes", 400)
    clic(page.locator("a:has-text('Elaborar dictamen jurídico')"), 300)
    page.wait_for_url("**/dictamen/juridico/**")
    esperar(900)
    nota("El <b>cotejo es automático</b>: la persona contra el Listado y el predio contra los predios sancionados.", 800, "HU-2.2")
    resaltar(page.locator("[data-prueba=cotejo]"), 3200)
    nota("Cada documento legal se marca <b>válido</b> o no, con su observación.", 300, "HU-2.2")
    for radio in page.locator("input[type=radio][name^=doc_][value=si]").all():
        radio.scroll_into_view_if_needed()
        radio.check(force=True)
        esperar(150)
    esperar(800)
    nota("<b>Propiedad o legal posesión del predio</b>: documento a nombre del titular, que ampare la superficie, vigente y "
         "sin conflicto.", 300, "HU-2.2")
    elegir("#id_tipo_documento", "[Ee]scritura", 500)
    escribir("#id_numero_documento", "Escritura 4521")
    page.fill("#id_titular_documento", "")
    escribir("#id_titular_documento", "Teresa Aguilar Montes")
    clic(page.locator("#id_titular_coincide_0"), 200)
    escribir("#id_superficie_documento_ha", "12", 60)
    clic(page.locator("#id_sin_conflicto_0"), 300)
    clic(page.locator("#id_resultado_0"), 300)
    escribir("#id_motivo", "Documentación legal completa y vigente; propiedad acreditada")
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar dictamen jurídico')"), 300)
    page.wait_for_url("**pestana=dictamenes")
    esperar(900)
    nota("Dictamen jurídico <b>procedente</b>, con la <b>propiedad acreditada</b>; también se expide como PDF adjunto. "
         "Con los dos dictámenes, el expediente queda «Dictaminada».", 800, "HU-2.2")
    resaltar(page.locator("[data-prueba=resumen-propiedad]"), 2600)
    resaltar(page.locator("[data-prueba=resumen-juridico]"), 2400)
    ver_documentos(vd.nuevos(antes), "Dictamen jurídico", "El dictamen jurídico que expide el sistema, con la propiedad "
                   "acreditada, su resultado y firmas.")
    resaltar(page.locator("[data-prueba=estado]"), 1800)
    sin_nota()
    imagen("hu_2_2_08_propiedad_no_acreditada.png", "Sin propiedad acreditada, no puede ser procedente",
           "Una constancia vencida o que no ampara toda la superficie no acredita la legal posesión: el sistema impide "
           "«procedente».", 8500, sup="HU-2.2 · Dictamen jurídico")
    imagen("hu_2_2_04_procedente_impedido.png", "Con coincidencia en el Listado, tampoco",
           "Si el titular está en el Listado de Incumplidas (o el predio tiene sanción), no se puede dictaminar «procedente».",
           8000, sup="HU-2.2 · Dictamen jurídico")
    tarjeta_ok("HU-2.2", [f"En pantalla: dictamen jurídico «Procedente» de {folio}, con su motivo, expedido como PDF (folio DJ-) "
                          "y adjunto al expediente.",
                          "En pantalla y en la captura: con la propiedad acreditada procede; si no se acredita, se impide.",
                          "En la captura y en sus pruebas: con coincidencia en el Listado o en los predios sancionados, se "
                          "impide «procedente».", TRAZA])

    # ======================= HU-2.3 =======================
    tarjeta_hu("HU-2.3")
    entrar("comite", "la Secretaría Técnica del Comité")
    responsable("HU-2.3")
    menu("Sesiones del Comité", 300)
    page.wait_for_url("**/dictamen/sesiones/")
    clic(page.locator("a:has-text('Nueva sesión de aprobación')"), 300)
    page.wait_for_url("**/sesiones/nueva/**")
    nota("Nueva <b>sesión de aprobación</b>: fecha, lugar y orden del día.", 300, "HU-2.3")
    page.fill("#id_fecha_hora", timezone.localtime(fecha_sesion(6)).strftime("%Y-%m-%dT%H:%M"))
    escribir("#id_lugar", "Sala de juntas de PROBOSQUE, Metepec")
    escribir("#id_orden_del_dia", "Lista de asistencia\nListado preliminar\nAprobación de listados\nAutorización de publicación", 18)
    clic(page.locator("button:has-text('Crear sesión')"), 300)
    expect(page.locator("[data-prueba=estado-sesion]")).to_be_visible()
    esperar(800)
    nota("Se agregan los documentos y se envía la <b>convocatoria</b>; las reglas piden 3 días hábiles de anticipación.",
         300, "HU-2.3")
    escribir("input[name=nombre]", "Listado preliminar")
    listado = subidos / "listado_preliminar.pdf"
    listado.write_bytes(dp.pdf("listado", "Listado preliminar de solicitudes factibles", **dp.EJEMPLO))
    page.set_input_files("input[name=archivo]", str(listado))
    antes = vd.marca()
    clic(page.locator("button:has-text('Agregar documento')"), 600)
    clic(page.locator("button:has-text('Enviar convocatoria')"), 900)
    nota("Convocatoria enviada con su orden del día, sus documentos y la <b>fecha y la hora del envío</b> (acuse).", 800, "HU-2.3")
    resaltar(page.locator("[data-prueba=convocatoria]"), 3400)
    nota("La propuesta ordena las factibles por priorización y asigna hasta donde alcanza el recurso. Con solo $1,000 "
         "disponibles, la solicitud del video queda en la <b>lista de espera</b>.", 300, "HU-2.3")
    escribir("#id_presupuesto", "1000", 60)
    clic(page.locator("button:has-text('Generar propuesta')"), 900)
    resaltar(page.locator("[data-listado]").last, 3400)
    sesion = SesionComite.objects.order_by("-pk").first()
    sesion.fecha_hora = timezone.now() - timedelta(hours=3)
    sesion.save(update_fields=["fecha_hora"])
    page.reload()
    esperar(800)
    nota("Para el video, la sesión se da por celebrada (se adelanta su hora). Se registra el <b>acta</b> con la "
         "autorización de publicación.", 3600, "HU-2.3")
    clic(page.locator("#id_autoriza_publicacion"), 300)
    clic(page.locator("button:has-text('Registrar acta')"), 900)
    expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")
    nota("Acta registrada con los <b>listados aprobados</b> y la <b>autorización de publicación</b>.", 800, "HU-2.3")
    resaltar(page.locator("[data-prueba=acta]"), 3400)
    ver_documentos([("Listado preliminar (se adjunta a la convocatoria)", listado.read_bytes())] + vd.nuevos(antes)[:2],
                   "Documentos de la sesión", "El listado que se adjunta a la convocatoria, y lo que genera el sistema: "
                   "la convocatoria con su acuse y el acta de la sesión.", sup="Sesión de aprobación del Comité")
    nota(f"Candidatos y beneficiarios se consultan en <b>dos vistas separadas</b> (menú «Listados»). Primero, las "
         f"<b>candidatas</b>: en dictamen, por aprobar y en lista de espera, en su orden; ahí está {folio}.", 300, "HU-2.3")
    page.goto(f"{base}/dictamen/candidatos/?ejercicio={cc.pk}")
    esperar(1000)
    resaltar(page.locator("#tabla-candidatos"), 4200)
    nota("Y las <b>personas beneficiarias</b> aprobadas, con su monto y cómo entraron.", 300, "HU-2.3")
    page.goto(f"{base}/dictamen/beneficiarios/?ejercicio={cc.pk}")
    esperar(1000)
    resaltar(page.locator("table").first, 4200)
    tarjeta_ok("HU-2.3", ["En pantalla: convocatoria con orden del día, documentos y fecha y hora de envío, con su acuse.",
                          "En pantalla: acta con la Lista de Personas Beneficiarias, la Lista de espera, las No factibles y la "
                          "autorización de publicación.",
                          "En pantalla: las vistas de Candidatos y de Beneficiarios, exportables a CSV.", TRAZA])

    # ======================= HU-2.4 =======================
    tarjeta_hu("HU-2.4")
    entrar("comite", "la Secretaría Técnica del Comité")
    responsable("HU-2.4")
    seg = SesionComite.objects.get(numero="SO-CC-2026-02")
    from nucleo.models import Expediente
    page.goto(f"{base}/dictamen/sesiones/{seg.pk}/")
    esperar(1000)
    nota("En la <b>sesión de seguimiento</b> se atienden los incidentes del ejercicio. A la izquierda, la <b>lista de "
         "espera</b> en su orden.", 300, "HU-2.4")
    resaltar(page.locator("[data-prueba=lista-espera]"), 4000)
    primera = re.search(r"CC-2026-[A-Z]{3}-\d{4}", page.locator("[data-prueba=lista-espera]").inner_text()).group(0)
    primera_pk = Expediente.objects.get(folio=primera).pk
    salen = list(Expediente.objects.filter(ejercicio=cc, estado__clave="aprobada").exclude(folio=folio)
                 .order_by("folio").values_list("folio", "pk")[:2])
    nota(f"Incidente: dos personas beneficiarias ({salen[0][0]} y {salen[1][0]}) <b>desisten</b>. El acuerdo lleva su "
         "<b>causa</b>, los expedientes y el área que lo atiende.", 300, "HU-2.4")
    page.locator("#form-acuerdo").scroll_into_view_if_needed()
    elegir("#id_tipo", "[Dd]esistimiento", 500)
    escribir("#id_causa", "Escritos de desistimiento presentados en las Delegaciones", 22)
    escribir("#id_descripcion", "Se aceptan los desistimientos y se libera su recurso", 22)
    page.select_option("#id_expedientes", [str(pk) for _, pk in salen])
    esperar(500)
    clic(page.locator("button:has-text('Registrar acuerdo')"), 900)
    nota("Salen de la lista de beneficiarios (quedan <b>dadas de baja</b>) y su monto pasa a <b>recurso liberado</b>.",
         800, "HU-2.4")
    resaltar(page.locator("[data-prueba=recurso-liberado]"), 3200)
    resaltar(page.locator("#tabla-acuerdos"), 3200)
    nota(f"<b>Reasignación</b>: el recurso liberado va a la <b>primera</b> solicitud de la lista de espera ({primera}), sin "
         "rebasar lo liberado. Si se salta el orden, el sistema no lo permite.", 300, "HU-2.4")
    page.locator("#form-acuerdo").scroll_into_view_if_needed()
    elegir("#id_tipo", "[Rr]easignaci", 500)
    escribir("#id_descripcion", "Reasignar el recurso liberado a la primera solicitud de la lista de espera", 22)
    page.select_option("#id_expedientes", [str(primera_pk)])
    esperar(500)
    clic(page.locator("button:has-text('Registrar acuerdo')"), 900)
    resaltar(page.locator("[data-prueba=movimientos]"), 4000)
    nota("En la vista de <b>Beneficiarios</b>: la reasignada entra y las que desistieron aparecen en las bajas.", 300, "HU-2.4")
    page.goto(f"{base}/dictamen/beneficiarios/?ejercicio={cc.pk}")
    esperar(1000)
    resaltar(page.locator("[data-prueba=reasignada]"), 2600)
    resaltar(page.locator("#tabla-bajas"), 2600)
    nota("Cada salida y entrada queda en la <b>trazabilidad</b> del expediente («Movimiento de listado»).", 300, "HU-2.4")
    page.goto(f"{base}/recepcion/expediente/{primera}/?pestana=trazabilidad")
    esperar(1000)
    resaltar(page.locator("#tabla-trazabilidad"), 4200)
    tarjeta_ok("HU-2.4", [f"En pantalla: el desistimiento de {salen[0][0]} y {salen[1][0]} quedó en un acuerdo con su causa, "
                          "los expedientes y el área que lo atiende.",
                          f"En pantalla: quienes desistieron quedaron dadas de baja y entró {primera}, la primera de la lista "
                          "de espera, sin rebasar el recurso liberado.",
                          "En pantalla: la pestaña «Trazabilidad» registra el movimiento de listado con usuario, fecha y hora."])

    # ======================= HU-7.1 =======================
    tarjeta_hu("HU-7.1")
    page.goto(calc)
    page.wait_for_function("document.querySelectorAll('#evolucion circle.punto').length > 0", timeout=60000)
    esperar(1500)
    responsable("HU-7.1")
    nota("La <b>Calculadora forestal</b> mide la superficie con cobertura arbórea con imágenes Sentinel-2 de "
         "noviembre-diciembre de cada año.", 4000, "HU-7.1")
    nota("<b>Evolución año con año</b> del Estado: 2023, 2024 y 2025, con su tendencia.", 800, "HU-7.1")
    resaltar(page.locator("#evolucion"), 4000)
    clic(page.get_by_role("button", name=re.compile("Ver el bosque de 2025")), 300)
    page.wait_for_timeout(2500)
    nota("<b>Un año</b>: la superficie de 2025 en hectáreas para el Estado, en el mapa y por municipio.", 800, "HU-7.1")
    resaltar(page.locator("#cifras"), 3400)
    nota("Cada municipio tiene su cifra y su evolución: por ejemplo, Luvianos.", 300, "HU-7.1")
    escribir("#buscar", "Luvianos", 60)
    page.dispatch_event("#buscar", "change")
    page.wait_for_function("document.querySelector('#detalle h3')?.textContent === 'Luvianos'", timeout=20000)
    esperar(2000)
    resaltar(page.locator("#detalle"), 4400)
    tarjeta_ok("HU-7.1", ["En pantalla: hectáreas de bosque de 2023, 2024 y 2025 para el Estado y los 125 municipios.",
                          "En pantalla: la evolución del Estado y la de cada municipio, año con año."])

    # ======================= Cierre =======================
    marca("Cómo se comprobó")
    tarjeta("<div class='cuerpo'><ul class='grande'>"
            f"<li><b>9 historias</b> del sprint 1 construidas, con <b>{total_pruebas()} pruebas automáticas</b>: al menos una "
            "por criterio de aceptación, más recorridos completos con el navegador como el de este video.</li>"
            "<li>Cada paso deja <b>acuse en PDF</b>, fecha y hora; los dictámenes se expiden como <b>documento PDF</b>; y todo "
            "queda en la <b>trazabilidad</b> de la base de datos.</li>"
            "<li>Las reglas de cada programa son <b>datos</b> tomados de las Reglas de Operación, con su numeral.</li>"
            "</ul><p style='font-size:17px;color:#444'>Recorridos completos y modelo de datos: Angel · Reglas de Capturando "
            "Carbono: Cin · Infraestructura, núcleo, trazabilidad e integración: Joshua.</p></div>", 13000,
            titulo="Cómo se comprobó")
    marca("Lo que sigue")
    tarjeta("<div class='cuerpo'><ul class='grande'>"
            "<li><b>Sprint 2:</b> publicación y contrato (M3), pagos (M5), balance e incendios en la Calculadora.</li>"
            "<li><b>Sprint 3:</b> ejecución y verificación (M4), seguimiento y cierre (M6), uso del suelo y especies.</li>"
            "<li>Las otras 17 historias siguen el mismo camino: criterio, prueba y pantalla.</li></ul>"
            "<p style='font-size:22px;margin-top:30px'><b>Gracias.</b></p></div>"
            "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>github.com/Zavjosh05/FEPI · rama sprint-1</span></div>",
            10000, titulo="Lo que sigue")

