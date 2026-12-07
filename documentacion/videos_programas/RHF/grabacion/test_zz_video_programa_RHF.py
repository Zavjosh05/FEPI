"""Graba el video del programa Restauración Hidrológico-Forestal (RHF): una sola solicitud, de la ventanilla al cierre.

No es una prueba del proyecto: se copia a ``sistema/pruebas/e2e/`` solo mientras se graba y se borra después.

La solicitud de la Comunidad Agraria Santiago Cuauhtenco (RFI Modalidad dos, 8 ha en Amecameca) recorre todas las etapas que
aplican a RHF, con los datos y archivos de ``datos_prueba_programas/RHF/`` en el orden de su guía de llenado
(``datos_captura.json``): registro con e.firma, terreno declarado y visita técnica, envío, aviso de faltantes y validación,
dictámenes técnico y jurídico, sesión de aprobación del Comité, publicación y notificación, modelo y contrato, firma, Vale de
Planta y salida del vivero, oficio y primera ministración, aviso de caso fortuito y su acuerdo del Comité, aviso de omisiones,
aviso de término y consulta con folio y código, verificación en campo, segunda ministración, cierre del ejercicio y padrón.

Cada paso ocurre en su fecha del calendario del programa con el reloj simulado (``nucleo.reloj``): la recepción en marzo, el
Comité en abril, la ejecución hasta septiembre y el cierre en noviembre de 2026. Cada historia lleva su tarjeta (historia,
criterios de ``especificacion/modelo.json``, unidad que la opera y responsable de desarrollo), subtítulos, cursor visible y
resaltado; al final de cada una, la tarjeta «Cómo se cumple».

Con RAPIDO=1 las esperas se acortan y se toma una captura de cada resaltado (sirve para comprobar el recorrido).
"""
import html
import json
import os
import re
import shutil
import time
from pathlib import Path

import pytest
from playwright.sync_api import expect

from pruebas.fixtures_m3 import catalogo_planta  # noqa: F401

pytestmark = [pytest.mark.navegador, pytest.mark.timeout(5400)]  # la grabación pasa del límite de 300 s de pytest.ini

APP = Path(__file__).resolve().parents[2]
SALIDA = Path("/video/salida")
DATOS = Path("/datos_prueba/RHF")
EFIRMA = Path("/datos_prueba/firma_electronica")
ANCHO, ALTO = 1280, 720
VERDE = "#1e4d2b"
RAPIDO = os.environ.get("RAPIDO") == "1"

ESPEC = json.loads((APP / "especificacion" / "modelo.json").read_text(encoding="utf-8"))
MODELO = {h["id"]: h for h in ESPEC["historias"]}
REGLAS = json.loads((APP / "reglas" / "RHF.json").read_text(encoding="utf-8"))
CAPTURA = json.loads((DATOS / "datos_captura.json").read_text(encoding="utf-8"))
MODULOS = {"1": "Módulo 1 · Recepción y expediente", "2": "Módulo 2 · Dictamen y Comité",
           "3": "Módulo 3 · Publicación y contrato", "4": "Módulo 4 · Ejecución y verificación", "5": "Módulo 5 · Pagos",
           "6": "Módulo 6 · Seguimiento y cierre"}
# Unidad de PROBOSQUE que opera cada historia en RHF (numerales 9 y 10.1 de las Reglas de Operación).
UNIDAD = {"HU-1.1": "Delegación Regional Forestal Amecameca (ventanilla)",
          "HU-1.2": "Delegación Regional Forestal Amecameca",
          "HU-1.3": "Delegación Regional Forestal Amecameca (técnico de campo)",
          "HU-1.4": "Dirección de Restauración y Fomento Forestal (área responsable)",
          "HU-2.1": "Dirección de Restauración y Fomento Forestal (área responsable)",
          "HU-2.2": "Unidad Jurídica",
          "HU-2.3": "Comité de Admisión y Seguimiento de RHF (Secretaría Técnica)",
          "HU-2.4": "Comité de Admisión y Seguimiento de RHF (Secretaría Técnica)",
          "HU-3.1": "Dirección (publica) y Delegación (notifica)",
          "HU-3.2": "Dirección (elabora) y Unidad Jurídica (valida el modelo)",
          "HU-3.3": "Delegación Regional Forestal Amecameca",
          "HU-3.4": "Delegación (Vale de Planta) y Vivero de PROBOSQUE (salida)",
          "HU-4.1": "Persona beneficiaria, por conducto de la Delegación (ventanilla)",
          "HU-4.2": "Delegación Regional Forestal Amecameca",
          "HU-5.1": "Dirección (con el oficio de la Delegación)",
          "HU-5.2": "Dirección de Administración y Finanzas",
          "HU-6.1": "Dirección (propone) y Comité (acuerda)",
          "HU-6.2": "Dirección de Restauración y Fomento Forestal (área responsable)",
          "HU-6.3": "Dirección (cierra) y Comité (recibe el informe)"}
# Responsables de desarrollo (índices de los videos de los sprints).
RESPONSABLE = {"HU-1.1": "Omar", "HU-1.2": "Omar", "HU-1.3": "Omar", "HU-1.4": "Omar", "HU-3.3": "Omar", "HU-3.4": "Omar",
               "HU-4.1": "Omar", "HU-4.2": "Omar", "HU-5.1": "Omar",
               "HU-2.1": "Cin", "HU-2.2": "Cin", "HU-3.2": "Cin", "HU-4.3": "Cin", "HU-5.2": "Cin", "HU-5.3": "Cin",
               "HU-6.2": "Cin", "HU-7.5": "Cin",
               "HU-2.3": "Joshua", "HU-3.1": "Joshua", "HU-6.3": "Joshua",
               "HU-2.4": "Angel", "HU-6.1": "Angel", "HU-7.1": "Angel", "HU-7.2": "Angel", "HU-7.3": "Angel", "HU-7.4": "Angel"}
TRAZA = "En la pestaña «Trazabilidad» del expediente: quién hizo cada cambio, con fecha, hora y valores anteriores y nuevos."
NOMBRE = REGLAS["nombre"]
COMUNIDAD = "Comunidad Agraria Santiago Cuauhtenco"
PRESIDENTE = "Miguel Ángel Castillo Herrera"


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
    #vid-nota b.fecha{background:#d4ecd9;color:#14532d;border-radius:6px;padding:1px 8px;margin-right:10px;font-size:16px}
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
        display: flex; justify-content: space-between; gap: 20px; }}
.ok li {{ list-style: none; position: relative; }}
.ok li::before {{ content: '✓'; position: absolute; left: -26px; color: #1f8a3b; font-weight: bold; }}
.ok .ev {{ display: block; font-size: 15px; color: #555; margin-top: 1px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 16px; background: #fff; }}
th {{ background: {VERDE}; color: #fff; text-align: left; padding: 6px 10px; }}
td {{ border-bottom: 1px solid #dde3dd; padding: 5px 10px; }}
.chip {{ display: inline-block; padding: 2px 10px; border-radius: 12px; font-size: 14px; font-weight: bold; }}
.si {{ background: #d4ecd9; color: #14532d; }} .no {{ background: #eceae4; color: #555; }}
.grande {{ font-size: 22px; line-height: 1.5; }}
.pie {{ position: absolute; bottom: 16px; left: 46px; right: 46px; font-size: 18px; text-align: center; color: #222; }}
"""


def e(t):
    return html.escape(str(t))


def test_zz_video_programa_RHF(datos_e2e, browser, live_server, contrasena, usuarios, catalogo_planta,  # noqa: F811
                               tmp_path, settings, monkeypatch):
    from nucleo import reloj

    _efirma_del_ejercicio(tmp_path, settings, monkeypatch)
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

    def marca(titulo, unidad="—", quien="—"):
        marcas.append((round(time.monotonic() - t0), titulo, unidad, quien, round(plan["ms"] / 1000)))

    def nota(texto, ms=3600, hu=None):
        h = (f"<b class='hu'>{hu}</b>" if hu else "") + texto
        page.evaluate("h => window.__nota && window.__nota(h)", h)
        if ms:
            esperar(ms)

    def sin_nota():
        page.evaluate("() => window.__nota && window.__nota('')")

    def foto():
        if RAPIDO:
            fotos["n"] += 1
            SALIDA.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(SALIDA / f"r_{fotos['n']:03d}.png"))

    def resaltar(loc, ms=2200):
        ms = int(ms * 0.85)
        try:
            loc.first.wait_for(state="attached", timeout=6000)
        except Exception:
            pass
        if loc.count() == 0 or not loc.first.is_visible():
            print("AVISO: no se encontró (o no se ve) el elemento para resaltar", loc)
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

    def apuntar(loc, ms=450):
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
        apuntar(el, 400)
        try:
            el.click(timeout=6000)
        except Exception as error:
            print("AVISO: clic con reintento:", str(error).splitlines()[0])
            try:
                page.wait_for_load_state("networkidle", timeout=8000)
                if loc.count() and loc.first.is_visible():
                    loc.first.click(force=True, timeout=8000)
            except Exception:
                pass
        try:
            page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        esperar(ms)

    def escribir(selector, texto, retardo=26):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 200)
        loc.click(force=True)
        loc.fill("")
        loc.press_sequentially(texto, delay=retardo if not RAPIDO else 0)

    def elegir(selector, patron, ms=500):
        sel = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(sel, 250)
        for o in sel.locator("option").all():
            if re.search(patron, o.inner_text()):
                sel.select_option(o.get_attribute("value"), force=True)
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

    def tarjeta(cuerpo, ms, sup=f"PROBOSQUE · {NOMBRE} 2026", titulo=""):
        page.set_content(f"<!doctype html><html lang='es'><head><meta charset='utf-8'><style>{CSS_TARJETA}</style></head>"
                         f"<body><div class='barra'><div class='sup'>{sup}</div><h1>{titulo}</h1></div>{cuerpo}</body></html>")
        foto()
        esperar(ms)

    def tarjeta_hu(clave, ms=None, capitulo=None):
        h = MODELO[clave]
        marca(capitulo or f"{clave} · {h['titulo']}", UNIDAD[clave], RESPONSABLE[clave])
        crit = "".join(f"<li>{e(c)}</li>" for c in h["criterios"])
        cuerpo = (f"<div class='cuerpo'><div class='historia'>{e(h['texto'])}</div>"
                  f"<h2>Criterio{'s' if len(h['criterios']) > 1 else ''} de aceptación</h2><ol>{crit}</ol></div>"
                  f"<div class='meta'><span>Unidad que la opera en RHF: <b>{e(UNIDAD[clave])}</b></span>"
                  f"<span><b>Responsable de desarrollo: {RESPONSABLE[clave]}</b> · sprint {h['sprint']}</span></div>")
        tarjeta(cuerpo, ms or 6500 + 2000 * len(h["criterios"]), sup=e(MODULOS[clave[3]]), titulo=f"{clave} · {e(h['titulo'])}")

    def responsable(clave):
        nota(f"Opera: <b>{e(UNIDAD[clave])}</b> · desarrolló: <b>{RESPONSABLE[clave]}</b>.", 2000, clave)

    def tarjeta_ok(clave, evidencias, ms=None):
        h = MODELO[clave]
        criterios = h["criterios"]
        assert len(evidencias) == len(criterios), (clave, len(evidencias), len(criterios))
        items = "".join(f"<li>{e(c)}<span class='ev'>{ev}</span></li>" for c, ev in zip(criterios, evidencias))
        cuerpo = (f"<div class='cuerpo'><h2>Cómo se cumple con la solicitud de RHF</h2><ul class='ok'>{items}</ul></div>"
                  f"<div class='meta'><span>Pruebas automáticas de la historia: {pruebas_de(clave)}</span>"
                  f"<span><b>Responsable de desarrollo: {RESPONSABLE[clave]}</b></span></div>")
        tarjeta(cuerpo, ms or 4200 + 2100 * len(criterios), sup=f"{clave} · {e(h['titulo'])}", titulo="Criterios cumplidos")

    def entrar(usuario, quien):
        page.context.clear_cookies()
        page.goto(f"{base}/entrar/")
        nota(f"Entra <b>{quien}</b> (usuario <code>{usuario}</code>).", 1300)
        escribir("#id_username", usuario, 40)
        page.fill("#id_password", contrasena)
        esperar(250)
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
            page.wait_for_timeout(800)
            page.wait_for_load_state("networkidle")
            try:
                page.goto(f"{base}/bandeja/?alcance=todos&q={folio}")
            except Exception:
                page.wait_for_timeout(1500)
                page.goto(f"{base}/bandeja/?alcance=todos&q={folio}")
            esperar(600)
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
        esperar(500)

    def siguiente_paso(texto, ms=900):
        boton = page.locator("[data-prueba=siguiente-paso] a")
        expect(boton).to_contain_text(texto)
        resaltar(boton, 900)
        clic(boton, ms)

    def ir(ruta, ms=900):
        page.goto(base + ruta)
        page.wait_for_load_state("networkidle")
        esperar(ms)

    def estado(texto):
        expect(page.locator("[data-prueba=estado]")).to_contain_text(re.compile(texto))

    def pdf(nombre, titulo, exp=None):
        from nucleo.demo import pdf_prueba

        ruta = tmp_path / nombre
        ruta.write_bytes(pdf_prueba(titulo, exp))
        return str(ruta)

    def leer(ruta):
        return Path(ruta).read_bytes()

    A = type("A", (), dict(page=page, base=base, esperar=esperar, marca=marca, nota=nota, sin_nota=sin_nota,
                           resaltar=resaltar, apuntar=apuntar, clic=clic, escribir=escribir, elegir=elegir, menu=menu,
                           tarjeta=tarjeta, tarjeta_hu=tarjeta_hu, responsable=responsable, tarjeta_ok=tarjeta_ok,
                           entrar=entrar, bandeja=bandeja, abrir_expediente=abrir_expediente, pestana=pestana, ver=ver,
                           siguiente_paso=siguiente_paso, ir=ir, estado=estado, pdf=pdf, leer=leer, usuarios=usuarios,
                           catalogo_planta=catalogo_planta, tmp_path=tmp_path, datos={}))
    try:
        with reloj.en("2026-03-02 09:30") as rel:
            A.rel = rel
            for paso in (_apertura, _registro, _ubicacion, _envio, _validacion, _dictamen_tecnico, _dictamen_juridico,
                         _comite, _publicacion, _contrato, _firma, _planta, _primera_ministracion, _caso_fortuito,
                         _omisiones, _termino, _verificacion, _segunda_ministracion, _cierre, _final):
                paso(A)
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
    print("Duración planeada (s):", round(plan["ms"] / 1000), "· marcas:", len(marcas))


# ============================================================================================ utilidades del recorrido
def _efirma_del_ejercicio(tmp_path, settings, monkeypatch):
    """Par e.firma de prueba de la servidora pública de ventanilla (Laura Mendoza Ruiz, del_amecameca) vigente en 2026.

    El par común de ``datos_prueba_programas/firma_electronica`` se emitió el 04/12/2026 y no es vigente el 02/03/2026, día
    del registro con el reloj simulado: el sistema lo rechaza con razón. Para el video se emite, con los generadores de
    prueba del propio sistema, una AC de prueba y un par del mismo titular vigentes desde enero de 2026; la AC se instala
    solo en la configuración de esta grabación (``EFIRMA_AC_DIR`` temporal)."""
    from datetime import datetime as _dt, timezone as _tz

    from nucleo import firma_electronica as fe

    class _Enero(_dt):
        @classmethod
        def now(cls, tz=None):
            return _dt(2026, 1, 5, 12, 0, tzinfo=_tz.utc)

    with monkeypatch.context() as m:
        m.setattr(fe, "datetime", _Enero)
        ac_cert, ac_key, ac_der = fe.generar_ac_prueba()
        cer, key, _ = fe.generar_efirma_prueba("LAURA MENDOZA RUIZ", rfc="MERL820418AB1", curp="MERL820418MMCNDR03",
                                               contrasena="Probosque2026", dias_vigencia=700, ac_cert=ac_cert, ac_key=ac_key)
    carpeta_ac, carpeta = tmp_path / "ac_prueba", tmp_path / "efirma"
    carpeta_ac.mkdir()
    carpeta.mkdir()
    (carpeta_ac / "ac_prueba_probosque.cer").write_bytes(ac_der)
    (carpeta / "certificado_prueba_probosque.cer").write_bytes(cer)
    (carpeta / "llave_privada_prueba_probosque.key").write_bytes(key)
    settings.EFIRMA_AC_DIR = str(carpeta_ac)


def _fecha(A, momento, texto=None):
    """Mueve el reloj simulado al momento dado y lo dice en un subtítulo breve."""
    A.rel.ir_a(momento)
    from django.utils import timezone

    hoy = timezone.localtime()
    if texto:
        A.nota(f"<b class='fecha'>{hoy:%d/%m/%Y}</b>{texto}", 2200)


def _folio(A):
    return A.datos["folio"]


def _exp(A):
    from nucleo.models import Expediente

    return Expediente.objects.get(folio=_folio(A))


def _pagar(A, n, referencia, fecha):
    """Administración y Finanzas acepta la solicitud de la ministración ``n`` y registra su pago."""
    page, folio = A.page, _folio(A)
    A.entrar("finanzas", "la Dirección de Administración y Finanzas")
    A.resaltar(page.locator("[data-prueba=panel-por-revisar]"), 2000)
    A.abrir_expediente(folio)
    A.siguiente_paso(f"Revisar la solicitud de pago de la ministración {n}")
    A.nota(f"Revisa la solicitud de la <b>ministración {n}</b> con sus soportes y la acepta.", 300, "HU-5.2")
    A.resaltar(page.locator(f"[data-prueba=solicitud-m{n}]"), 2600)
    A.clic(page.locator(f"[data-prueba=form-revision-m{n}] button:has-text('Aceptar')"), 900)
    pago = page.locator(f"[data-prueba=form-pago-m{n}]")
    expect(pago).to_be_visible()
    A.nota("Registra el pago por transferencia: referencia y fecha.", 300, "HU-5.2")
    A.escribir(pago.locator("input[name=referencia]"), referencia, 40)
    pago.locator("input[name=fecha_pago]").fill(fecha)
    A.esperar(400)
    A.clic(pago.locator("button:has-text('Registrar el pago')"), 1000)
    expect(page.locator(f"[data-prueba=pago-m{n}]")).to_contain_text("Pagada")
    A.resaltar(page.locator(f"[data-prueba=pago-m{n}]"), 2800)


# ============================================================================================ apertura
def _apertura(A):
    A.marca("Presentación")
    md = next(m for m in REGLAS["modalidades"] if m["clave"] == "rfi_modalidad_dos")
    A.tarjeta("<div class='cuerpo grande'>"
              f"<p><b>{NOMBRE} (RHF)</b>: una solicitud recorre todo el trámite en el sistema, de la ventanilla de la "
              "Delegación al cierre del ejercicio 2026.</p>"
              f"<p>Solicitante: <b>{COMUNIDAD}</b> (núcleo agrario), predio «Microcuenca Barranca Honda», Amecameca, "
              f"<b>8 ha</b> en <b>{e(md['nombre'])}</b>.</p>"
              "<p style='color:#555;font-size:19px'>Los datos y archivos son los de prueba del programa "
              "(<code>datos_prueba_programas/RHF</code>), capturados en el orden de su guía de llenado. Son ficticios. "
              "Cada paso ocurre en su fecha del calendario del programa (reloj simulado).</p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>Sistema de programas · PROBOSQUE</span></div>",
              11000, titulo=f"{NOMBRE} · el trámite completo")
    A.marca("Lo que dicen las Reglas de Operación de RHF")
    inst = REGLAS["instancias"]
    filas = [("Instancia normativa", e(inst["comite"]["nombre"]) + " (numeral 9.4)"),
             ("Instancia ejecutora", "Dirección de Restauración y Fomento Forestal, con las nueve Delegaciones Regionales"),
             ("Recepción de solicitudes", "28 de enero al 27 de marzo de 2026, solo en la Delegación del municipio del predio"),
             ("Apoyo (Modalidad dos)", "$14,000 por hectárea al año en dos ministraciones (70 % y 30 %), Vale de Planta y "
                                       "acompañamiento técnico gratuito"),
             ("Proyecto técnico", "PTRFI (Proyecto Técnico de Restauración Forestal Integral), elaborado por la persona o un "
                                  "prestador con RFN"),
             ("Ejecución", "Conclusión de actividades a más tardar el 30 de septiembre; verificación en campo de la Delegación"),
             ("Casos especiales", "Caso fortuito o siniestro: aviso en 15 días hábiles y acuerdo del Comité (8.1.7 i)")]
    tabla = "".join(f"<tr><td style='width:250px'><b>{a}</b></td><td>{b}</td></tr>" for a, b in filas)
    A.tarjeta(f"<div class='cuerpo'><table>{tabla}</table></div>", 15000, titulo="RHF según sus Reglas de Operación")
    A.marca("Historias de usuario que aplican a RHF")
    aplica = [("M1", "HU-1.1 a HU-1.4", "Registro, revisión, ubicación y visita, validación", True),
              ("M2", "HU-2.1 a HU-2.4", "Dictámenes, sesión de aprobación y acuerdos de seguimiento", True),
              ("M3", "HU-3.1 a HU-3.4", "Publicación, contrato, firma y Vale de Planta", True),
              ("M4", "HU-4.1 y HU-4.2", "Comprobaciones y verificación en campo", True),
              ("M4", "HU-4.3", "Reportes mensuales: solo Guardabosques (PEG)", False),
              ("M5", "HU-5.1 y HU-5.2", "Solicitud y pago de las dos ministraciones", True),
              ("M5", "HU-5.3", "Cheques de la Fiduciaria: solo PSAHEM", False),
              ("M6", "HU-6.1 a HU-6.3", "Caso fortuito, omisiones, cierre y padrón", True),
              ("M7", "HU-7.1 a HU-7.5", "Calculadora forestal: no es parte del trámite", False)]
    tabla = "".join(f"<tr><td><b>{m}</b></td><td>{h}</td><td>{t}</td><td>"
                    + ("<span class='chip si'>En este video</span>" if s else "<span class='chip no'>No aplica a RHF</span>")
                    + "</td></tr>" for m, h, t, s in aplica)
    A.tarjeta(f"<div class='cuerpo'><table><tr><th>Módulo</th><th>Historias</th><th>Qué cubren</th><th></th></tr>{tabla}"
              "</table><p style='font-size:17px;margin-top:14px'>19 historias aplican a RHF. Cada una se presenta con su "
              "tarjeta: la historia, sus criterios, la unidad que la opera y quién la desarrolló.</p></div>",
              13000, titulo="Las historias de usuario en RHF")
    A.marca("El equipo")
    equipo = [("Omar", "HU-1.1, 1.2, 1.3, 1.4, 3.3, 3.4, 4.1, 4.2 y 5.1"),
              ("Cin", "HU-2.1, 2.2, 3.2, 5.2 y 6.2 (en RHF)"),
              ("Joshua", "HU-2.3, 3.1 y 6.3, coordinación y núcleo"),
              ("Angel", "HU-2.4 y 6.1 (en RHF), Calculadora e integración")]
    filas = "".join(f"<tr><td><b>{n}</b></td><td>{t}</td></tr>" for n, t in equipo)
    A.tarjeta(f"<div class='cuerpo'><table><tr><th>Persona</th><th>Historias que desarrolló (las de RHF)</th></tr>{filas}"
              "</table></div>", 9000, titulo="Quién desarrolló cada historia")


# ============================================================================================ M1 · Recepción
def _llenar_campo(A, campo, lento):
    """Captura un campo del registro con el valor «enviar» de datos_captura.json, según el tipo de control."""
    page = A.page
    nombre, valor = campo["name"], campo["enviar"]
    loc = page.locator(f"[name='{nombre}']")
    if loc.count() == 0:
        print("AVISO: el registro no trae el campo", nombre)
        return
    el = loc.first
    tag, tipo = el.evaluate("x => [x.tagName, (x.type || '').toLowerCase()]")
    if tipo == "hidden":
        return
    if tag == "SELECT":
        A.apuntar(el, 150 if lento else 30)
        valores = el.locator("option").evaluate_all("os => os.map(o => [o.value, o.textContent.trim()])")
        elegido = next((v for v, t in valores if v == valor), None) or next((v for v, t in valores if t == valor), None) \
            or next((v for v, t in valores if t.lower().startswith(valor.lower())), None) \
            or next((v for v, t in valores if valor.lower() in t.lower()), None)
        if elegido is None:
            raise AssertionError(f"No hay opción «{valor}» en {nombre}: {valores}")
        hx = el.get_attribute("hx-post") or el.get_attribute("hx-get")
        if hx and el.input_value() != elegido:
            with page.expect_response(lambda r: "/recepcion/" in r.url and r.request.method in ("POST", "GET")):
                el.select_option(elegido)
            page.wait_for_load_state("networkidle")
            A.esperar(700)
        else:
            el.select_option(elegido)
            A.esperar(260 if lento else 60)
    elif tipo == "checkbox":
        if not el.is_checked():
            A.apuntar(el, 120)
            el.check(force=True)
            A.esperar(150)
    elif tipo == "file":
        A.apuntar(el.locator("xpath=.."), 120 if lento else 30)    # el control de archivo visible es su contenedor
        el.set_input_files(str(DATOS / valor))
        A.esperar(220 if lento else 90)
    elif tipo == "date":
        A.apuntar(el, 120)
        el.fill(valor)
        A.esperar(150)
    else:
        A.escribir(el, valor, 22 if lento else 9)
        A.esperar(80)


def _registro(A):
    page = A.page
    from pruebas import vista_documentos as vd

    A.tarjeta_hu("HU-1.1")
    _fecha(A, "2026-03-02 09:40")
    A.entrar("del_amecameca", "el personal de ventanilla de la Delegación Regional Forestal Amecameca")
    A.responsable("HU-1.1")
    A.nota("<b class='fecha'>02/03/2026</b>Recepción de solicitudes abierta (28 de enero al 27 de marzo). La Comunidad "
           "Agraria Santiago Cuauhtenco entrega su Solicitud Única en la ventanilla.", 3200, "HU-1.1")
    A.menu("Registrar solicitud", 300)
    page.wait_for_url("**/recepcion/registrar/")
    A.esperar(800)
    explicacion = {
        0: "Programa y ejercicio, tipo de persona (núcleo agrario) y modalidad: <b>Restauración Forestal Integral, Modalidad dos</b>.",
        1: "Datos generales (FO-PB-501-A, Apartado I): calidad jurídica, RFC y el <b>Comisariado completo</b>; la segunda "
           "persona beneficiaria es un integrante del Comisariado, como piden las reglas.",
        2: "Registro de Información (FO-PB-502): los datos del Presidente del Comisariado. La CURP se coteja con la fecha "
           "de nacimiento y el sexo.",
        3: "Datos del predio (Apartado II): el municipio confirma que lo atiende esta Delegación.",
        4: "Superficie por concepto (III.b): 8 ha en RFI Modalidad dos.",
        5: "Documentación (Apartado IV): cada requisito con su estatus y su archivo. El <b>PTRFI</b> va en su requisito.",
        6: "Declaratoria de no litigio y <b>firma electrónica (e.firma)</b> del acuse por la persona servidora pública que recibe.",
    }
    for i, seccion in enumerate(CAPTURA["registro"]):
        A.nota(explicacion.get(i, e(seccion["seccion"])), 2600, "HU-1.1")
        lento = i in (0, 1, 3)
        for campo in seccion["campos"]:
            if campo["name"] == "doc_estado_RHF-REQ-23":
                # Modalidad dos: la comunidad presenta su PTRFI (complementarios/ptrfi_proyecto_tecnico_RHF.pdf).
                page.select_option("[name='doc_estado_RHF-REQ-23']", "entregado")
                page.locator("[name='doc_archivo_RHF-REQ-23']").set_input_files(
                    str(DATOS / "complementarios" / "ptrfi_proyecto_tecnico_RHF.pdf"))
                A.resaltar(page.locator("tr", has=page.locator("[name='doc_estado_RHF-REQ-23']")), 2200)
                continue
            if campo["name"] == "doc_archivo_RHF-REQ-23" or campo["enviar"] is None:
                continue
            _llenar_campo(A, campo, lento)
            if campo["name"] == "municipio":
                expect(page.locator("#delegacion-municipio")).to_contain_text("lo atiende esta Delegación")
                A.resaltar(page.locator("#delegacion-municipio"), 1800)
        if i == 1:
            A.resaltar(page.locator("[data-prueba=bloque-comisariado]"), 2400)
        if i == 5:
            A.resaltar(page.locator("#tabla-documentos-registro"), 2600)
    A.ver([("PTRFI · Proyecto Técnico", A.leer(DATOS / "complementarios" / "ptrfi_proyecto_tecnico_RHF.pdf")),
           ("Solicitud Única (RHF-REQ-02)", A.leer(DATOS / "01_registro" / "01_RHF-REQ-02.pdf")),
           ("Acta de asamblea (RHF-REQ-15)", A.leer(DATOS / "01_registro" / "07_RHF-REQ-15.pdf"))],
          "Documentos que entrega la comunidad", "Documentos de prueba de RHF (datos inventados, sin validez): el PTRFI, "
          "la Solicitud Única y el acta de asamblea del núcleo agrario.", sup="Documentos de prueba", ms=8500)
    # Al volver de la tarjeta el formulario se recarga: se captura de nuevo de forma rápida (sin video adicional).
    if page.locator("#id_nombre_predio").input_value() != "Microcuenca Barranca Honda":
        for seccion in CAPTURA["registro"]:
            for campo in seccion["campos"]:
                if campo["name"] == "doc_estado_RHF-REQ-23":
                    page.select_option("[name='doc_estado_RHF-REQ-23']", "entregado")
                    page.locator("[name='doc_archivo_RHF-REQ-23']").set_input_files(
                        str(DATOS / "complementarios" / "ptrfi_proyecto_tecnico_RHF.pdf"))
                elif campo["enviar"] is not None and campo["name"] != "doc_archivo_RHF-REQ-23":
                    _llenar_campo(A, campo, False)
    A.nota("Firma con e.firma de prueba: certificado <code>.cer</code>, llave <code>.key</code> y su contraseña. El sistema "
           "valida que la emitió una AC de confianza y que es de quien recibe.", 300, "HU-1.1")
    A.resaltar(page.locator("[data-prueba=bloque-declaratoria-firma]"), 1800)
    page.locator("#id_firma_cer").set_input_files(str(A.tmp_path / "efirma" / "certificado_prueba_probosque.cer"))
    page.locator("#id_firma_key").set_input_files(str(A.tmp_path / "efirma" / "llave_privada_prueba_probosque.key"))
    A.escribir("#id_firma_contrasena", "Probosque2026", 50)
    A.esperar(800)
    antes = vd.marca()
    A.clic(page.locator("[data-prueba=boton-registrar-solicitud]"), 300)
    page.wait_for_url("**/recepcion/expediente/**", timeout=60000)
    folio = re.search(r"/expediente/([^/?]+)/", page.url).group(1)
    A.datos["folio"] = folio
    A.esperar(900)
    A.nota(f"Folio único <b>{folio}</b> (programa, ejercicio, Delegación y consecutivo) y acuse de recepción firmado con "
           "e.firma; el expediente queda en «Solicitud recibida».", 800, "HU-1.1")
    A.resaltar(page.locator("h1"), 2600)
    A.resaltar(page.locator("[data-prueba=acuse-recepcion]"), 2400)
    A.ver(vd.nuevos(antes)[:2], "Acuse de recepción con e.firma", "El acuse que genera el sistema: folio, fecha y hora, datos "
          "del predio y de la comunidad, documentos recibidos y la firma electrónica de quien recibe.", paginas=2)
    A.pestana("trazabilidad", 700)
    A.nota("Cada alta queda en la <b>trazabilidad</b>: usuario, fecha, hora y valores.", 300, "HU-1.1")
    A.resaltar(page.locator("#tabla-trazabilidad"), 3200)
    A.tarjeta_ok("HU-1.1", [f"En pantalla: folio {folio}, único; el consecutivo lo da la base de datos.",
                            "En pantalla: los tres grupos de datos (programa, predio y persona solicitante con su Comisariado), "
                            "los documentos de cada requisito y el acuse con e.firma.",
                            TRAZA])


def _ubicacion(A):
    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-1.3")
    A.entrar("del_amecameca", "la Delegación")
    A.responsable("HU-1.3")
    A.abrir_expediente(folio)
    A.pestana("ubicacion", 600)
    page.wait_for_selector("#mapa[data-listo='1']")
    A.nota("Primero, el <b>terreno declarado</b> por la comunidad (archivo GeoJSON de la carpeta 02_ubicacion).", 300, "HU-1.3")
    form_terreno = page.locator("form[action$='/terreno/']")
    form_terreno.locator("input[type=file]").set_input_files(str(DATOS / "02_ubicacion" / "terreno_declarado_amecameca.geojson"))
    A.esperar(900)
    A.clic(form_terreno.locator("button[type=submit]"), 600)
    page.wait_for_selector("#mapa[data-listo='1']")
    A.esperar(1500)
    A.resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 2600)
    A.nota("Con el terreno cargado se <b>asigna el técnico</b> del catálogo para la visita técnica de campo.", 300, "HU-1.3")
    form = page.locator("[data-prueba=form-asignar-visita]")
    tecnico = form.locator("select[name=tecnico]")
    try:
        A.elegir(tecnico, "Luis Fernando Aguilar", 500)
    except AssertionError:
        tecnico.select_option(index=1)
    form.locator("input[name=fecha_programada]").fill("2026-03-05")
    A.escribir(form.locator("input[name=lugar_reunion]"), "Comisariado de Bienes Comunales, Santiago Cuauhtenco", 16)
    A.clic(form.locator("button[type=submit]"), 900)
    A.resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 2600)
    _fecha(A, "2026-03-05 13:00")
    page.reload()
    page.wait_for_selector("#mapa[data-listo='1']")
    A.nota("<b class='fecha'>05/03/2026</b>Hecha la visita, se registra el resultado: «Verificado: coincide», con la "
           "<b>minuta</b> y el <b>polígono técnico</b> levantado en campo.", 300, "HU-1.3")
    res = page.locator("[data-prueba=form-resultado-visita]")
    res.locator("input[name=fecha_realizada]").fill("2026-03-05")
    A.elegir(res.locator("select[name=resultado]"), "[Cc]oincide", 500)
    res.locator("input[name=archivo_poligono]").set_input_files(
        str(DATOS / "03_visita_tecnica" / "poligono_tecnico_coincide_amecameca.geojson"))
    res.locator("input[name=minuta]").set_input_files(str(DATOS / "03_visita_tecnica" / "minuta_visita_tecnica_RHF.pdf"))
    if res.locator("[name=motivo_cambio]").count():
        res.locator("[name=motivo_cambio]").fill("Levantamiento técnico en la visita de campo")
    if res.locator("[name=observaciones]").count():
        A.escribir(res.locator("[name=observaciones]"), "Recorrido con el Comisariado; linderos confirmados.", 14)
    A.esperar(500)
    A.clic(res.locator("button[type=submit]"), 900)
    page.wait_for_selector("#mapa[data-listo='1']")
    A.esperar(1800)
    A.nota("El sistema compara con el terreno declarado: <b>traslape</b> y <b>diferencia de superficie</b> contra el umbral "
           "de 10 %. El polígono queda vigente, con su superficie y dentro del municipio.", 300, "HU-1.3")
    A.resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 3600)
    A.resaltar(page.locator("[data-prueba=poligono-vigente]"), 3000)
    sup = re.search(r"([\d.]+)\s*ha", page.locator("[data-prueba=poligono-vigente]").inner_text())
    A.datos["sup_poligono"] = float(sup.group(1)) if sup else 8.0
    A.resaltar(page.locator("#historial-poligonos"), 2600)
    A.ver([("Minuta de la visita técnica", A.leer(DATOS / "03_visita_tecnica" / "minuta_visita_tecnica_RHF.pdf"))],
          "Minuta de la visita técnica de campo", "Documento de prueba de la visita: asistentes, recorrido y resultado.",
          sup="Documento de prueba")
    A.tarjeta_ok("HU-1.3", [f"En pantalla: polígono vigente de {A.datos['sup_poligono']} ha dentro de Amecameca, levantado en "
                            "la visita técnica, con la minuta.",
                            "Un cambio de lugar conserva el polígono anterior y el nuevo (historial de polígonos; lo cubren "
                            "sus pruebas automáticas).",
                            "En pantalla: el técnico del catálogo asignado y el resultado «Verificado: coincide», con el "
                            "traslape y la diferencia de superficie contra el terreno declarado.", TRAZA])


def _envio(A):
    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-1.2")
    A.entrar("del_amecameca", "la Delegación")
    A.responsable("HU-1.2")
    A.abrir_expediente(folio)
    A.pestana("requisitos", 600)
    A.nota("Los requisitos se revisaron al registrar: entregados con su archivo, «cumple» o «no aplica», con su numeral.",
           300, "HU-1.2")
    A.resaltar(page.locator("#tabla-requisitos, table").first, 3400)
    A.resaltar(page.locator("[data-prueba=panel-envio]"), 1600)
    A.nota("Revisado todo y ubicado el predio, se <b>envía el expediente digital a la Dirección</b>.", 300, "HU-1.2")
    A.clic(page.locator("[data-prueba=boton-enviar]"), 300)
    page.wait_for_url("**pestana=documentos")
    A.esperar(900)
    A.nota("Queda el <b>acuse del envío</b> con fecha y hora; el expediente pasa a «En revisión de la Dirección».", 300, "HU-1.2")
    A.resaltar(page.locator("#tabla-acuses"), 2800)
    A.resaltar(page.locator("[data-prueba=estado]"), 1800)
    A.tarjeta_ok("HU-1.2", ["En pantalla: cada requisito con su resultado y su archivo; sin revisar todo, el envío no se habilita.",
                            "En pantalla: el acuse del envío del expediente digital con fecha y hora.",
                            TRAZA])


def _validacion(A):
    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-1.4")
    _fecha(A, "2026-03-06 10:00")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.responsable("HU-1.4")
    A.abrir_expediente(folio)
    A.clic(page.locator("a:has-text('Validar expediente')"), 300)
    page.wait_for_url("**/validar/")
    A.esperar(800)
    A.nota("La validación compara cada requisito con la revisión de la Delegación y con las reglas de RHF.", 3000, "HU-1.4")
    A.nota("El acta de asamblea de elección (RHF-REQ-15) no trae el sello del RAN: se marca <b>faltante</b> con su "
           "<b>observación</b>.", 300, "HU-1.4")
    A.clic(page.locator("input[aria-label='Faltante RHF-REQ-15']"), 300)
    A.escribir("input[aria-label='Observación RHF-REQ-15']", "El acta de elección no trae el sello de inscripción del RAN", 18)
    A.escribir("#observaciones", "Un requisito por corregir", 20)
    A.clic(page.locator("button:has-text('Emitir aviso de faltantes')"), 300)
    page.wait_for_url("**pestana=validacion")
    A.esperar(900)
    A.nota("Aviso de faltantes con su <b>fecha límite</b> (5 días hábiles, sin pasar del 27 de marzo) y la observación.", 300,
           "HU-1.4")
    A.resaltar(page.locator("[data-prueba=fecha-limite]"), 2400)
    A.resaltar(page.locator("[data-prueba=aviso-faltantes]"), 3000)
    _fecha(A, "2026-03-09 10:00")
    A.entrar("del_amecameca", "la Delegación")
    A.abrir_expediente(folio)
    A.pestana("validacion", 500)
    A.nota("<b class='fecha'>09/03/2026</b>La Delegación <b>notifica</b> el aviso a la comunidad y recibe el acta corregida.",
           300, "HU-1.4")
    A.clic(page.locator("button:has-text('Registrar notificación')"), 900)
    A.pestana("requisitos", 500)
    fila = page.locator("tbody.req-fila[data-clave='RHF-REQ-15']")
    A.clic(fila.locator("button:has-text('Revisar')"), 500)
    form = fila.locator("form")
    form.locator("select[name=estado]").select_option("entregado")
    form.locator("input[name=archivo]").set_input_files(str(DATOS / "01_registro" / "07_RHF-REQ-15.pdf"))
    A.esperar(500)
    A.clic(form.locator("button:has-text('Guardar')"), 900)
    A.resaltar(page.locator("[data-prueba=boton-enviar]"), 1500)
    A.clic(page.locator("[data-prueba=boton-enviar]"), 300)
    page.wait_for_url("**pestana=documentos")
    A.esperar(700)
    _fecha(A, "2026-03-10 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.abrir_expediente(folio)
    A.clic(page.locator("a:has-text('Validar expediente')"), 300)
    page.wait_for_url("**/validar/")
    A.esperar(800)
    A.nota("<b class='fecha'>10/03/2026</b>Con el acta corregida, el expediente está completo: se <b>valida</b>.", 1600,
           "HU-1.4")
    A.clic(page.locator("button:has-text('Validar expediente')"), 300)
    page.wait_for_url("**pestana=validacion")
    A.esperar(900)
    A.estado("Validado")
    A.resaltar(page.locator("[data-prueba=estado]"), 2200)
    A.tarjeta_ok("HU-1.4", [f"En pantalla: {folio} con aviso de faltantes y fecha límite en días hábiles; luego validado.",
                            "En pantalla: el faltante RHF-REQ-15 lleva su observación y el aviso la incluye.",
                            "Con la documentación vigente se acepta (en refrendo, hasta 3 años); lo prueban sus pruebas "
                            "automáticas.", TRAZA])


# ============================================================================================ M2 · Dictamen y Comité
def _dictamen_tecnico(A):
    from pruebas import vista_documentos as vd

    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-2.1")
    _fecha(A, "2026-03-11 10:00")
    A.entrar("dir_drff", "la Dirección (área responsable del programa)")
    A.responsable("HU-2.1")
    A.abrir_expediente(folio)
    A.pestana("dictamenes", 500)
    A.clic(page.locator("a:has-text('Elaborar dictamen técnico')"), 300)
    page.wait_for_url("**/dictamen/tecnico/**")
    page.wait_for_selector("#mapa[data-listo='1']")
    A.esperar(1500)
    A.nota("El <b>análisis cartográfico</b>: superficie, municipio, traslapes con otras solicitudes y el resultado de la "
           "visita técnica.", 300, "HU-2.1")
    A.resaltar(page.locator("[data-prueba=analisis]"), 4200)
    A.nota("La <b>lista de verificación</b> trae los criterios de elegibilidad de RHF; se marca cada uno.", 1200, "HU-2.1")
    for criterio in page.locator("#tabla-verificacion tr[data-criterio]").all():
        si = criterio.locator("label[for$='-si']")
        if si.count():
            si.scroll_into_view_if_needed()
            si.hover()
            si.click()
            A.esperar(160)
        sel = criterio.locator("select")
        if sel.count():
            valores = sel.locator("option").evaluate_all("os => os.map(o => o.value).filter(v => v)")
            if valores:
                sel.select_option(max(valores, key=lambda v: float(v)))
                A.esperar(160)
    A.clic(page.locator("#id_resultado_0"), 300)
    sup = min(8.0, A.datos.get("sup_poligono", 8.0))
    A.datos["sup_factible"] = sup
    if page.locator("#id_superficie_factible_ha").count():
        A.escribir("#id_superficie_factible_ha", f"{sup:g}", 60)
    A.escribir("#id_motivo", "Cobertura arbórea menor al 49 %, polígono verificado en campo y PTRFI con reforestación y "
                             "dos actividades alternas", 10)
    A.nota(f"Resultado: <b>factible</b>, con {sup:g} ha (no más que el polígono levantado) y su motivo.", 1500, "HU-2.1")
    antes = vd.marca()
    A.clic(page.locator("button:has-text('Registrar dictamen técnico')"), 300)
    page.wait_for_url("**pestana=dictamenes")
    A.esperar(800)
    A.resaltar(page.locator("[data-prueba=resumen-tecnico]"), 2800)
    A.ver(vd.nuevos(antes)[:2], "Dictamen técnico", "El dictamen técnico que expide el sistema en PDF (folio DT-), con la lista "
          "de verificación, el resultado, la superficie y el motivo; queda adjunto al expediente.")
    A.nota("El <b>listado preliminar</b> reúne el resultado técnico y jurídico de cada solicitud; se exporta a Excel.", 300,
           "HU-2.1")
    A.menu("Listado preliminar", 300)
    page.wait_for_url("**/dictamen/listado/**")
    opciones = page.locator("select[name=ejercicio] option")
    if opciones.count():
        for o in opciones.all():
            if "Restauración" in o.inner_text():
                page.select_option("select[name=ejercicio]", o.get_attribute("value"))
                page.wait_for_load_state("networkidle")
                break
    A.esperar(800)
    A.resaltar(page.locator("table").first, 3200)
    A.tarjeta_ok("HU-2.1", [f"En pantalla: dictamen técnico «Factible» de {folio} expedido como PDF y adjunto al expediente.",
                            "En pantalla: el listado preliminar con el resultado técnico y jurídico, exportable a CSV.",
                            "El plazo de 45 días hábiles es de PEG; en RHF el resumen muestra su límite (30 de abril).",
                            TRAZA])


def _dictamen_juridico(A):
    from pruebas import vista_documentos as vd

    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-2.2")
    _fecha(A, "2026-03-12 10:00")
    A.entrar("juridica", "la Unidad Jurídica")
    A.responsable("HU-2.2")
    A.abrir_expediente(folio)
    A.pestana("dictamenes", 400)
    A.clic(page.locator("a:has-text('Elaborar dictamen jurídico')"), 300)
    page.wait_for_url("**/dictamen/juridico/**")
    A.esperar(900)
    A.nota("El <b>cotejo es automático</b>: la comunidad contra el Listado de Personas Beneficiarias Incumplidas y el predio "
           "contra los predios con procedimiento o sanción.", 300, "HU-2.2")
    A.resaltar(page.locator("[data-prueba=cotejo]"), 3200)
    A.nota("Cada documento legal se marca <b>válido</b>, con su observación si hace falta.", 300, "HU-2.2")
    for radio in page.locator("input[type=radio][name^=doc_][value=si]").all():
        radio.scroll_into_view_if_needed()
        radio.check(force=True)
        A.esperar(110)
    A.esperar(600)
    A.nota("<b>Legal posesión</b> del núcleo agrario: PHINA a nombre de la comunidad, que ampara la superficie y sin "
           "conflicto.", 300, "HU-2.2")
    tipo = page.locator("#id_tipo_documento")
    try:
        A.elegir(tipo, "PHINA|[Cc]arpeta|[Aa]grari", 400)
    except AssertionError:
        tipo.select_option(index=1)
    A.escribir("#id_numero_documento", "PHINA 15-009-0042", 30)
    if page.locator("#id_titular_documento").count():
        page.fill("#id_titular_documento", "")
        A.escribir("#id_titular_documento", COMUNIDAD, 15)
    A.clic(page.locator("#id_titular_coincide_0"), 200)
    A.escribir("#id_superficie_documento_ha", "120", 60)
    A.clic(page.locator("#id_sin_conflicto_0"), 200)
    A.clic(page.locator("#id_resultado_0"), 300)
    A.escribir("#id_motivo", "Documentación legal completa y vigente; legal posesión acreditada con el PHINA", 12)
    antes = vd.marca()
    A.clic(page.locator("button:has-text('Registrar dictamen jurídico')"), 300)
    page.wait_for_url("**pestana=dictamenes")
    A.esperar(900)
    A.nota("Dictamen jurídico <b>procedente</b> con la legal posesión acreditada; con los dos dictámenes queda «Dictaminada».",
           300, "HU-2.2")
    A.resaltar(page.locator("[data-prueba=resumen-propiedad]"), 2400)
    A.resaltar(page.locator("[data-prueba=resumen-juridico]"), 2400)
    A.estado("Dictaminada")
    A.ver(vd.nuevos(antes)[:2], "Dictamen jurídico", "El dictamen jurídico que expide el sistema en PDF (folio DJ-): documentos "
          "válidos, legal posesión acreditada, cotejo y resultado.")
    A.tarjeta_ok("HU-2.2", [f"En pantalla: dictamen jurídico «Procedente» de {folio}, expedido como PDF y adjunto.",
                            "En pantalla: la legal posesión del núcleo agrario acreditada con su documento y superficie.",
                            "En pantalla: el cotejo sin coincidencias con el Listado ni con predios sancionados.",
                            TRAZA])


def _nueva_sesion(A, tipo, fecha_hora, orden, documento):
    """La Secretaría Técnica crea la sesión del Comité de RHF, agrega su documento y envía la convocatoria."""
    page = A.page
    A.menu("Sesiones del Comité", 300)
    page.wait_for_url("**/dictamen/sesiones/")
    A.clic(page.locator(f"a:has-text('Nueva sesión de {tipo}')"), 300)
    page.wait_for_url("**/sesiones/nueva/**")
    A.esperar(500)
    A.elegir("#id_ejercicio", "Restauración Hidrológico", 400)
    page.fill("#id_fecha_hora", fecha_hora)
    A.escribir("#id_lugar", "Sala de juntas de PROBOSQUE, Metepec", 18)
    A.escribir("#id_orden_del_dia", orden, 10)
    A.clic(page.locator("button:has-text('Crear sesión')"), 600)
    expect(page.locator("[data-prueba=estado-sesion]")).to_be_visible()
    A.escribir("input[name=nombre]", documento, 22)
    page.set_input_files("input[name=archivo]", A.pdf(f"{documento}.pdf".replace(" ", "_"), documento))
    A.clic(page.locator("button:has-text('Agregar documento')"), 600)
    A.clic(page.locator("button:has-text('Enviar convocatoria')"), 900)
    expect(page.locator("[data-prueba=convocatoria]")).to_contain_text("Enviada el")
    return page.url


def _comite(A):
    from pruebas import vista_documentos as vd

    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-2.3")
    _fecha(A, "2026-04-07 10:00")
    A.entrar("comite", "la Secretaría Técnica del Comité de Admisión y Seguimiento de RHF")
    A.responsable("HU-2.3")
    A.nota("<b class='fecha'>07/04/2026</b>Se convoca la <b>sesión de aprobación</b> para el 14 de abril: las reglas piden "
           "3 días hábiles de anticipación.", 300, "HU-2.3")
    antes = vd.marca()
    url = _nueva_sesion(A, "aprobación", "2026-04-14T10:00", "Lista de asistencia y quórum\nListado preliminar de RHF\n"
                        "Aprobación de listados\nAutorización de publicación", "Listado preliminar")
    A.datos["sesion_aprobacion"] = url
    A.nota("Convocatoria enviada con su orden del día, sus documentos y la <b>fecha y hora del envío</b>.", 300, "HU-2.3")
    A.resaltar(page.locator("[data-prueba=convocatoria]"), 3000)
    A.nota("La propuesta ordena las factibles y asigna hasta donde alcanza el recurso disponible.", 300, "HU-2.3")
    A.escribir("#id_presupuesto", "500000", 50)
    A.clic(page.locator("button:has-text('Generar propuesta')"), 900)
    expect(page.locator("[data-listado=beneficiaria]")).to_contain_text(folio)
    A.resaltar(page.locator("[data-listado=beneficiaria]"), 3000)
    _fecha(A, "2026-04-14 12:30")
    page.goto(url)
    A.esperar(800)
    A.nota("<b class='fecha'>14/04/2026</b>Celebrada la sesión, se registra el <b>acta</b>: quórum, asistentes, votación y "
           "autorización de publicación.", 300, "HU-2.3")
    A.clic(page.locator("#id_quorum_verificado"), 200)
    A.escribir("#id_asistentes", "Presidencia, Secretaría Técnica, CONAFOR, SEMARNAT, UACh, UAEMex y Ejidos", 10)
    A.escribir("#id_votacion", "Aprobado por unanimidad", 20)
    A.clic(page.locator("#id_autoriza_publicacion"), 300)
    A.clic(page.locator("button:has-text('Registrar acta')"), 900)
    expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")
    A.resaltar(page.locator("[data-prueba=acta]"), 3200)
    A.ver(vd.nuevos(antes)[:3], "Documentos de la sesión", "Lo que genera el sistema: la convocatoria con su acuse y el acta "
          "con los listados aprobados y la autorización de publicación.", sup="Sesión de aprobación del Comité")
    from nucleo.models import Ejercicio

    rhf = Ejercicio.objects.get(programa__clave="RHF", anio=2026)
    A.nota(f"Candidatos y beneficiarios en <b>dos vistas separadas</b>; {folio} ya es persona beneficiaria.", 300, "HU-2.3")
    A.ir(f"/dictamen/beneficiarios/?ejercicio={rhf.pk}", 800)
    A.resaltar(page.locator("table").first, 3400)
    A.tarjeta_ok("HU-2.3", ["En pantalla: convocatoria con orden del día, documentos y fecha y hora de envío, con su acuse.",
                            "En pantalla: acta con quórum, votación, los listados aprobados y la autorización de publicación.",
                            "En pantalla: las vistas de Candidatos y de Beneficiarios, exportables a CSV.",
                            TRAZA])


# ============================================================================================ M3 · Publicación y contrato
def _publicacion(A):
    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-3.1")
    _fecha(A, "2026-04-15 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.responsable("HU-3.1")
    A.nota("<b class='fecha'>15/04/2026</b>La Dirección tiene los listados autorizados <b>por publicar</b>.", 300, "HU-3.1")
    A.resaltar(page.locator("[data-prueba=panel-por-publicar]"), 2400)
    A.clic(page.locator("[data-prueba=panel-por-publicar] a").first, 900)
    page.wait_for_url("**/contrato/publicacion/**")
    A.esperar(700)
    A.clic(page.locator("button:has-text('Publicar los listados')"), 1000)
    expect(page.locator("[data-prueba=publicada]")).to_contain_text("AC-")
    A.nota("Publicados con su acuse; los avisos a cada persona (resultado y cita a firma) se envían por conducto de la "
           "Delegación.", 300, "HU-3.1")
    A.resaltar(page.locator("[data-prueba=publicada]"), 2600)
    A.resaltar(page.locator("[data-prueba=avisos-enviados]"), 2600)
    A.nota("Cualquier persona consulta los resultados <b>sin iniciar sesión</b> y busca su folio.", 300, "HU-3.1")
    page.context.clear_cookies()
    A.ir("/", 500)
    enlace = page.locator("[data-prueba=enlace-resultados]")
    if enlace.count():
        A.clic(enlace, 800)
    tarjeta = page.locator("[data-prueba=indice-publico] a:has-text('Ver listados')")
    rhf = page.locator("[data-prueba=indice-publico] *:has-text('Restauración Hidrológico') a:has-text('Ver listados')")
    A.clic(rhf if rhf.count() else tarjeta, 900)
    A.escribir("#folio", folio, 35)
    A.clic(page.locator("button:has-text('Buscar')"), 900)
    A.resaltar(page.locator("tr[data-folio]"), 3000)
    _fecha(A, "2026-04-16 10:00")
    A.entrar("del_amecameca", "la Delegación")
    A.abrir_expediente(folio)
    A.siguiente_paso("Notificar a la persona beneficiaria")
    page.wait_for_url("**/contrato/notificaciones/**")
    A.nota("<b class='fecha'>16/04/2026</b>La Delegación <b>notifica</b> a la comunidad: medio y constancia. Desde aquí corren "
           "los plazos.", 300, "HU-3.1")
    fila = page.locator("tr[data-tipo=resultados]")
    A.clic(fila.locator("summary"), 400)
    fila.locator("select").select_option("personal")
    A.escribir(fila.locator("textarea"), "Se entregó al Presidente del Comisariado en la ventanilla.", 14)
    A.clic(fila.locator("button:has-text('Registrar notificación')"), 900)
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Notificación registrada")
    A.resaltar(page.locator("tr[data-tipo=resultados]"), 2800)
    A.tarjeta_ok("HU-3.1", ["En pantalla: los listados de RHF publicados con su acuse y la consulta pública por folio.",
                            f"En pantalla: la notificación a la comunidad de {folio} por la Delegación, con fecha y hora.",
                            TRAZA])


def _contrato(A):
    from contrato import contratos
    from pruebas import vista_documentos as vd

    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-3.2")
    _fecha(A, "2026-04-17 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.responsable("HU-3.2")
    A.abrir_expediente(folio)
    A.siguiente_paso("Elaborar el contrato")
    A.nota("Sin <b>modelo de contrato validado</b> por la Unidad Jurídica no se elabora: se registra el de RHF.", 300, "HU-3.2")
    A.resaltar(page.locator("[data-prueba=sin-modelo-validado]"), 2600)
    A.clic(page.locator("[data-prueba=sin-modelo-validado] a:has-text('Modelos de contrato')"), 800)
    page.select_option("#base_ejercicio", label=f"{NOMBRE} 2026")
    A.esperar(400)
    A.clic(page.locator("button:has-text('Crear plantilla base')"), 900)
    texto = contratos.PLANTILLAS_BASE["contrato_adhesion"].replace(contratos.MARCA_BORRADOR, "").strip()
    page.fill("#id_texto", texto)
    A.esperar(600)
    A.clic(page.locator("button:has-text('Guardar versión nueva')"), 900)
    A.resaltar(page.locator("[data-prueba=versiones]"), 2400)
    A.entrar("juridica", "la Unidad Jurídica")
    A.nota("La Unidad Jurídica <b>valida</b> el modelo: cláusulas conformes con las Reglas de Operación.", 300, "HU-3.2")
    A.clic(page.locator("[data-prueba=panel-modelos-por-validar] a").first, 900)
    A.clic(page.locator("#id_decision_0"), 200)
    A.escribir("#id_observaciones", "Cláusulas conformes con las Reglas de Operación de RHF 2026.", 14)
    A.clic(page.locator("button:has-text('Registrar la revisión')"), 900)
    expect(page.locator("[data-prueba=estado-version]")).to_contain_text("Validada")
    A.resaltar(page.locator("[data-prueba=estado-version]"), 2200)
    _fecha(A, "2026-04-20 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.abrir_expediente(folio)
    A.siguiente_paso("Elaborar el contrato")
    A.nota("<b class='fecha'>20/04/2026</b>Con el modelo validado, se <b>elabora el contrato</b> con los datos del expediente "
           "y se envía a la Delegación.", 300, "HU-3.2")
    antes = vd.marca()
    A.clic(page.locator("button:has-text('Elaborar el contrato')"), 900)
    expect(page.locator("[data-prueba=estado-contrato]")).to_contain_text("Elaborado")
    A.resaltar(page.locator("[data-prueba=estado-contrato]"), 2000)
    A.clic(page.locator("button:has-text('Enviar a la Delegación')"), 900)
    expect(page.locator("[data-prueba=envio-contrato]")).to_contain_text("AC-")
    A.resaltar(page.locator("[data-prueba=envio-contrato]"), 2400)
    A.ver(vd.nuevos(antes)[:2], "Contrato de Adhesión", "El contrato que genera el sistema sobre el modelo validado, con los "
          "datos de la comunidad, el predio, la superficie y el monto, y el acuse de su envío.", paginas=2)
    A.tarjeta_ok("HU-3.2", [f"En pantalla: el modelo de RHF validado por la Unidad Jurídica y el contrato de {folio} elaborado "
                            "sobre él.",
                            "En pantalla: el envío a la Delegación con su acuse, fecha y hora.",
                            TRAZA])


def _firma(A):
    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-3.3")
    _fecha(A, "2026-04-22 10:00")
    A.entrar("del_amecameca", "la Delegación")
    A.responsable("HU-3.3")
    A.abrir_expediente(folio)
    A.siguiente_paso("Registrar la firma del contrato")
    A.nota("<b class='fecha'>22/04/2026</b>El plazo de firma: fecha programada y vencimiento para liberar el recurso.", 300,
           "HU-3.3")
    A.resaltar(page.locator("[data-prueba=fechas-firma]"), 2600)
    A.resaltar(page.locator("[data-prueba=firmante-esperado]"), 2600)
    firmante = page.locator("#form-firma input[name=firmante]")
    if firmante.count() and not page.locator("#form-firma input[name=firmante]:checked").count():
        A.clic(firmante.first, 200)
    A.escribir("#id_firmante_nombre", PRESIDENTE, 22)
    autografa = page.locator("#form-firma input[name=tipo_firma][value*=autograf]")
    if autografa.count():
        A.clic(autografa, 200)
    page.set_input_files("#id_archivo", str(DATOS / "04_firma" / "contrato_firmado_RHF.pdf"))
    A.nota("Núcleo agrario: se verifican las firmas de <b>Presidencia, Secretaría y Tesorería</b> del Comisariado y el "
           "<b>sello</b>.", 300, "HU-3.3")
    for caja in page.locator("#form-firma input[type=checkbox][id^=id_v_]").all():
        caja.scroll_into_view_if_needed()
        caja.hover()
        caja.check()
        A.esperar(350)
    for el in page.locator("#form-firma [data-elemento] input[type=file]").all():
        el.set_input_files(str(DATOS / "complementarios" / "comprobante_cuenta_mancomunada_RHF.pdf"))
    for el in page.locator("#form-firma [data-elemento] input[type=text]").all():
        el.fill("Cuenta mancomunada 0123 4567 89 · Banco de prueba")
    A.esperar(500)
    A.clic(page.locator("button:has-text('Registrar la firma')"), 1000)
    expect(page.locator("[data-prueba=firma-contrato]")).to_contain_text("Contrato firmado")
    A.nota("Contrato firmado, <b>en la fecha programada</b>, con la verificación de cada firma y del sello.", 300, "HU-3.3")
    A.resaltar(page.locator("[data-prueba=firma-contrato]"), 3400)
    A.ver([("Contrato firmado", A.leer(DATOS / "04_firma" / "contrato_firmado_RHF.pdf"))], "Contrato firmado",
          "Documento de prueba: el contrato con las firmas del Comisariado y el sello del núcleo agrario.",
          sup="Documento de prueba")
    A.tarjeta_ok("HU-3.3", ["En pantalla: la firma registrada dentro del plazo, con su fecha y hora.",
                            "En RHF no hay contrato de servicios técnicos ni credencial (son de MFS y PEG); se verifican las "
                            "firmas de Presidencia, Secretaría y Tesorería y el sello.",
                            "Sin firma al vencer el plazo, el contrato queda señalado para liberar el recurso (pruebas "
                            "automáticas; aquí se firmó a tiempo).",
                            TRAZA])


def _planta(A):
    from pruebas import vista_documentos as vd

    page, folio = A.page, _folio(A)
    vivero, especies = A.catalogo_planta
    A.tarjeta_hu("HU-3.4")
    _fecha(A, "2026-04-23 10:00")
    A.entrar("del_amecameca", "la Delegación")
    A.responsable("HU-3.4")
    A.nota("<b class='fecha'>23/04/2026</b>Modalidad dos incluye <b>planta nativa</b>: la Delegación entrega el Vale de Planta.",
           300, "HU-3.4")
    A.resaltar(page.locator("[data-prueba=panel-vales-por-entregar]"), 2200)
    A.clic(page.locator(f"[data-prueba=panel-vales-por-entregar] a:has-text('{folio}')"), 900)
    A.resaltar(page.locator("[data-prueba=propuesta-planta]"), 2800)
    m = re.search(r"(\d[\d,]*)\s*piezas", page.locator("[data-prueba=propuesta-planta]").inner_text())
    total = int(m.group(1).replace(",", "")) if m else 4800
    page.select_option("#id_vivero", label=vivero.nombre)
    A.esperar(400)
    campos = page.locator("[data-prueba=especies] input").all()
    primera = round(total * 0.6)
    reparto = [primera, total - primera]
    usadas = []
    for campo, cantidad in zip(campos[:2], reparto):
        A.escribir(campo, str(cantidad), 60)
        etiqueta = page.locator(f"label[for='{campo.get_attribute('id')}']").inner_text().strip()
        usadas.append((etiqueta, cantidad))
    A.esperar(500)
    antes = vd.marca()
    A.clic(page.locator("button:has-text('Entregar el vale')"), 1000)
    expect(page.locator("[data-prueba=vigencia]")).to_contain_text("hasta el")
    A.nota("Vale entregado con su <b>vigencia de 15 días hábiles</b>.", 300, "HU-3.4")
    A.resaltar(page.locator("[data-prueba=vigencia]"), 2600)
    A.ver(vd.nuevos(antes)[:2], "Vale de Planta", "El vale que genera el sistema: folio, vivero, especies, cantidades y vigencia.")
    _fecha(A, "2026-04-24 10:00")
    A.entrar("vivero", "el Vivero de PROBOSQUE")
    A.nota("<b class='fecha'>24/04/2026</b>El vivero <b>valida el vale</b> por su folio y registra la salida por especie.", 300,
           "HU-3.4")
    A.resaltar(page.locator("[data-prueba=panel-vales-por-surtir]"), 2200)
    A.clic(page.locator("[data-prueba=panel-vales-por-surtir] a:has-text('Abrir la salida de planta')").first, 900)
    folio_vale = re.search(r"VP-RHF-2026-\d+", page.locator("body").inner_text()).group(0)
    A.escribir("#folio", folio_vale, 40)
    A.clic(page.locator("button:has-text('Validar el vale')"), 900)
    expect(page.locator("#form-salida")).to_be_visible()
    for etiqueta, cantidad in usadas:
        opciones = page.locator("#id_especie option").evaluate_all("os => os.map(o => [o.value, o.textContent.trim()])")
        valor = next((v for v, t in opciones if v and (t in etiqueta or etiqueta in t)), None)
        if valor is None:
            valor = next(v for v, t in opciones if v)
        page.select_option("#id_especie", valor)
        A.escribir("#id_cantidad", str(cantidad), 60)
        A.clic(page.locator("button:has-text('Registrar la salida')"), 1000)
        page.wait_for_load_state("networkidle")
        expect(page.locator("[data-prueba=salidas]")).to_contain_text(str(cantidad))
    A.nota("Solo sale la planta autorizada; completa la salida, el expediente pasa a «Planta entregada».", 300, "HU-3.4")
    A.resaltar(page.locator("[data-prueba=salidas]"), 3200)
    A.tarjeta_ok("HU-3.4", [f"En pantalla: el vale {folio_vale} validado por su folio en el vivero.",
                            "En pantalla: la salida por especie, cantidad y fecha, sin rebasar lo autorizado.",
                            "Un vale vencido no es válido y se repone por lo no entregado (vigencia de 15 días hábiles; "
                            "pruebas automáticas).",
                            TRAZA])


# ============================================================================================ M5 · Pagos
def _primera_ministracion(A):
    from pruebas import vista_documentos as vd

    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-5.1")
    _fecha(A, "2026-04-27 10:00")
    A.entrar("del_amecameca", "la Delegación")
    A.responsable("HU-5.1")
    A.nota("<b class='fecha'>27/04/2026</b>La Delegación emite el <b>oficio de solicitud de pago</b> y recibe el comprobante de "
           "la <b>cuenta mancomunada</b> del Comisariado.", 300, "HU-5.1")
    A.resaltar(page.locator("[data-prueba=panel-oficios-por-emitir]"), 2000)
    A.clic(page.locator(f"[data-prueba=panel-oficios-por-emitir] a:has-text('{folio}')"), 900)
    A.clic(page.locator("[data-prueba=oficio-pago] button:has-text('Emitir el oficio')"), 900)
    expect(page.locator("[data-prueba=oficio-pago]")).to_contain_text("OFP-RHF-2026-")
    page.set_input_files("#form-comprobante input[type=file]",
                         str(DATOS / "complementarios" / "comprobante_cuenta_mancomunada_RHF.pdf"))
    A.esperar(500)
    A.clic(page.locator("#form-comprobante button[type=submit]"), 900)
    expect(page.locator("[data-prueba=comprobante-cuenta]")).to_contain_text("Recibido el")
    A.resaltar(page.locator("[data-prueba=oficio-pago]"), 2200)
    A.resaltar(page.locator("[data-prueba=comprobante-cuenta]"), 2200)
    _fecha(A, "2026-04-28 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.abrir_expediente(folio)
    A.siguiente_paso("Solicitar la ministración 1")
    A.nota("<b class='fecha'>28/04/2026</b>La Dirección arma la <b>solicitud de pago</b> del 70 %: el sistema revisa cada "
           "soporte (contrato, oficio, cuenta).", 300, "HU-5.1")
    A.resaltar(page.locator("[data-prueba=soportes-m1]"), 3600)
    antes = vd.marca()
    A.clic(page.locator("[data-prueba=form-envio-m1] button"), 1000)
    expect(page.locator("[data-prueba=envio-solicitud]")).to_contain_text("Enviada a Administración y Finanzas el")
    A.resaltar(page.locator("[data-prueba=envio-solicitud]"), 2600)
    A.ver(vd.nuevos(antes)[:2], "Solicitud de pago", "La solicitud de la ministración 1 que genera el sistema con sus soportes.")
    A.tarjeta_ok("HU-5.1", ["En pantalla: la solicitud de la ministración 1 con todos sus soportes completos.",
                            "En pantalla: el envío a Administración y Finanzas con su fecha y hora.",
                            TRAZA])
    A.tarjeta_hu("HU-5.2")
    _fecha(A, "2026-04-29 10:00")
    A.nota("<b class='fecha'>29/04/2026</b>", 600)
    _pagar(A, 1, "SPEI-RHF-2026-0001", "2026-04-29")
    A.responsable("HU-5.2")
    A.tarjeta_ok("HU-5.2", ["En pantalla: la solicitud aceptada y el pago de la ministración 1 registrado con su referencia.",
                            "La remisión a la Fiduciaria es de PSAHEM; RHF paga por transferencia (fecha y referencia).",
                            TRAZA])


# ============================================================================================ M4 y M6 · Ejecución y seguimiento
def _caso_fortuito(A):
    from pruebas import vista_documentos as vd

    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-4.1")
    _fecha(A, "2026-07-14 10:00")
    A.entrar("del_amecameca", "la Delegación")
    A.responsable("HU-4.1")
    A.abrir_expediente(folio)
    A.pestana("ejecucion", 600)
    A.nota("<b class='fecha'>14/07/2026</b>Durante la ejecución, un <b>incendio</b> el 10 de julio dañó parte del predio. El "
           "Comisariado lo avisa por escrito en la ventanilla (núcleo agrario: sin cuenta del portal).", 300, "HU-4.1")
    acta = A.pdf("acta_incendio.pdf", "Acta circunstanciada del incendio forestal", _exp(A))
    A.ver([("Aviso y acta del incendio", A.leer(acta))], "Aviso de siniestro", "Documento de prueba: el acta circunstanciada "
          "del incendio con la superficie afectada.", sup="Documento de prueba")
    A.elegir("#form-entrega #id_tipo", "caso fortuito", 500)
    page.fill("#form-entrega #id_fecha_hecho", "2026-07-10")
    page.set_input_files("#form-entrega input[type=file]", acta)
    A.escribir("#form-entrega #id_persona_entrega", PRESIDENTE, 20)
    A.escribir("#form-entrega #id_descripcion", "Incendio en 0.8 ha del paraje Barranca Honda; se perdió planta establecida.", 10)
    antes = vd.marca()
    A.clic(page.locator("#form-entrega button[type=submit]"), 1000)
    expect(page.locator(".alert-success")).to_be_visible()
    A.nota("Queda el registro con <b>quién entrega, quién recibe, fecha, hora y acuse</b>, dentro de los 15 días hábiles; el "
           "expediente pasa a «Caso fortuito».", 300, "HU-4.1")
    A.resaltar(page.locator("[data-prueba=comprobaciones]"), 3200)
    A.resaltar(page.locator("[data-prueba=estado]"), 1800)
    A.ver(vd.nuevos(antes)[:2], "Acuse del aviso", "El acuse que genera el sistema al recibir el aviso en ventanilla.")

    # ---- HU-6.1: la Dirección propone al Comité la atención del caso fortuito
    A.tarjeta_hu("HU-6.1")
    _fecha(A, "2026-07-15 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.responsable("HU-6.1")
    A.abrir_expediente(folio)
    A.pestana("seguimiento", 600)
    A.nota("<b class='fecha'>15/07/2026</b>Caso especial de RHF (8.1.7 i): el área responsable <b>propone al Comité</b> "
           "continuar con la meta ajustada para recuperar la superficie dañada.", 300, "HU-6.1")
    A.elegir("#form-propuesta #id_tipo", "[Cc]aso fortuito", 400)
    A.elegir("#form-propuesta #id_resolucion", "[Cc]ontinuar", 400)
    A.escribir("#form-propuesta #id_descripcion", "Reforestar de nuevo las 0.8 ha afectadas con planta del vivero.", 12)
    A.clic(page.locator("#form-propuesta button[type=submit]"), 1000)
    A.resaltar(page.locator("[data-prueba=propuestas-expediente]"), 3200)

    # ---- HU-2.4: la Secretaría Técnica convoca la sesión de seguimiento y registra el acuerdo
    A.tarjeta_hu("HU-2.4")
    A.entrar("comite", "la Secretaría Técnica del Comité")
    A.responsable("HU-2.4")
    A.nota("Se convoca la <b>sesión de seguimiento</b> para el 21 de julio.", 300, "HU-2.4")
    url = _nueva_sesion(A, "seguimiento", "2026-07-21T10:00", "Lista de asistencia y quórum\nCaso fortuito en RHF\n"
                        "Asuntos generales", "Caso fortuito RHF")
    A.datos["sesion_seguimiento"] = url
    A.resaltar(page.locator("[data-prueba=convocatoria]"), 2400)
    _fecha(A, "2026-07-21 12:00")
    A.ir("/seguimiento/", 800)
    A.nota("<b class='fecha'>21/07/2026</b>En la sesión, el Comité <b>aprueba</b> la propuesta: el acuerdo dice qué se resuelve "
           "y qué área lo atiende.", 300, "HU-2.4")
    llevar = page.locator("[data-prueba=propuestas-por-llevar]")
    A.resaltar(llevar, 2600)
    form = llevar.locator("form").first
    if form.locator("select[name$=sesion]").count():
        form.locator("select[name$=sesion]").select_option(index=1 if form.locator("select[name$=sesion] option").count() > 1
                                                           else 0)
    A.clic(form.locator("button:has-text('Registrar el acuerdo del Comité')"), 1000)
    page.goto(url)
    A.esperar(700)
    A.resaltar(page.locator("#tabla-acuerdos"), 3200)
    _fecha(A, "2026-07-22 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.nota("<b class='fecha'>22/07/2026</b>El área marca el acuerdo como <b>cumplido</b>: el expediente reanuda la ejecución "
           "con la meta ajustada.", 300, "HU-2.4")
    pendientes = page.locator("[data-prueba=acuerdos-pendientes]")
    A.resaltar(pendientes, 2200)
    A.clic(pendientes.locator("button:has-text('Marcar cumplido')").first, 1000)
    A.abrir_expediente(folio)
    A.pestana("seguimiento", 600)
    A.resaltar(page.locator("[data-prueba=propuestas-expediente]"), 2600)
    A.resaltar(page.locator("[data-prueba=estado]"), 1800)
    A.tarjeta_ok("HU-6.1", ["En pantalla: la propuesta del caso fortuito con su resolución y su acuse, llevada al Comité.",
                            f"En pantalla: el aviso de {folio} con su acuse, fecha y hora, y la propuesta resuelta.",
                            TRAZA])
    A.tarjeta_ok("HU-2.4", ["En pantalla: el acuerdo de la sesión de seguimiento con la atención del caso y el área que lo "
                            "cumple.",
                            "El recurso liberado de otros casos se reasigna en orden a la lista de espera; aquí no se libera "
                            "recurso porque la comunidad continúa (lo prueban sus pruebas automáticas).",
                            TRAZA])


def _omisiones(A):
    from pruebas import vista_documentos as vd

    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-6.2")
    _fecha(A, "2026-08-17 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.responsable("HU-6.2")
    A.abrir_expediente(folio)
    A.pestana("seguimiento", 600)
    A.nota("<b class='fecha'>17/08/2026</b>En el acompañamiento técnico falta la evidencia de una actividad alterna: el área "
           "<b>avisa la omisión</b> con la fecha límite que fija.", 300, "HU-6.2")
    A.clic(page.locator("[data-prueba=avisar-omision] summary"), 500)
    A.escribir("#form-omision #id_omisiones", "Entregar la evidencia fotográfica de la brecha cortafuego comprometida en el PTRFI.",
               10)
    page.fill("#form-omision #id_vence", "2026-08-31")
    antes = vd.marca()
    A.clic(page.locator("#form-omision button[type=submit]"), 1000)
    A.resaltar(page.locator("[data-prueba=avisos-omision]"), 3000)
    A.resaltar(page.locator("[data-prueba=estado]"), 1600)
    A.ver(vd.nuevos(antes)[:2], "Aviso de omisiones", "El aviso que genera el sistema, con la omisión y la fecha límite; se "
          "entrega por conducto de la Delegación.")
    _fecha(A, "2026-08-26 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.abrir_expediente(folio)
    A.pestana("seguimiento", 600)
    A.nota("<b class='fecha'>26/08/2026</b>La comunidad entregó la evidencia antes del 31: el área la da por <b>subsanada</b> y "
           "el expediente vuelve a su estado. Si venciera, el sistema lo señalaría para proponer la cancelación.", 300, "HU-6.2")
    form = page.locator("#form-subsanar")
    A.escribir(form.locator("input[type=text], textarea").first, "Evidencia fotográfica entregada en la Delegación el 25/08/2026.",
               12)
    A.clic(form.locator("button:has-text('Dar por subsanadas')"), 1000)
    A.resaltar(page.locator("[data-prueba=avisos-omision]"), 2800)
    A.resaltar(page.locator("[data-prueba=estado]"), 1600)
    A.tarjeta_ok("HU-6.2", ["En pantalla: la omisión con su fecha límite y su acuse; subsanada en plazo.",
                            "Esta solicitud cumple y no se cancela: el requerimiento de devolución con monto y cuenta lo "
                            "cubren sus pruebas automáticas.",
                            "Igual la inscripción en el Listado de Personas Beneficiarias Incumplidas (pruebas automáticas).",
                            TRAZA])


def _termino(A):
    from pruebas import vista_documentos as vd
    from pruebas.fixtures_m4 import _codigos

    page, folio = A.page, _folio(A)
    _fecha(A, "2026-09-29 10:00")
    A.marca("HU-4.1 · Aviso de término y consulta con folio y código", UNIDAD["HU-4.1"], RESPONSABLE["HU-4.1"])
    A.entrar("del_amecameca", "la Delegación")
    A.abrir_expediente(folio)
    A.pestana("ejecucion", 600)
    A.nota("<b class='fecha'>29/09/2026</b>Concluidos los trabajos (límite: 30 de septiembre), el Comisariado entrega el "
           "<b>aviso de término</b> en la ventanilla.", 300, "HU-4.1")
    A.elegir("#form-entrega #id_tipo", "término", 500)
    page.fill("#form-entrega #id_fecha_hecho", "2026-09-28")
    archivo = page.locator("#form-entrega input[type=file]")
    if archivo.count():
        archivo.set_input_files(A.pdf("aviso_termino.pdf", "Aviso de término de actividades", _exp(A)))
    A.escribir("#form-entrega #id_persona_entrega", PRESIDENTE, 20)
    A.escribir("#form-entrega #id_descripcion", "Reforestación y actividades alternas concluidas; replante de las 0.8 ha.", 10)
    antes = vd.marca()
    A.clic(page.locator("#form-entrega button[type=submit]"), 1000)
    expect(page.locator(".alert-success")).to_be_visible()
    A.resaltar(page.locator("[data-prueba=comprobaciones]"), 3200)
    A.estado("Comprobación enviada")
    A.ver(vd.nuevos(antes)[:2], "Acuse del aviso de término", "El acuse con la fecha y la hora de la entrega en la ventanilla.")
    acuse = _exp(A).acuses.filter(tipo="alta_portal").first()
    codigos = _codigos(acuse) if acuse else []
    if codigos:
        A.nota("Sin cuenta del portal, la comunidad consulta su expediente con el <b>folio</b> y el <b>código de consulta</b> que "
               "recibió al firmar.", 300, "HU-4.1")
        page.context.clear_cookies()
        A.ir("/portal/consulta/", 600)
        A.escribir("#folio", folio, 30)
        A.escribir("#codigo", codigos[-1], 50)
        A.clic(page.locator("button[type=submit]"), 1000)
        A.resaltar(page.locator("[data-prueba=estado-portal]"), 2400)
        A.resaltar(page.locator("[data-prueba=lista-envios]"), 3000)
        if page.locator("button:has-text('Terminar la consulta')").count():
            A.clic(page.locator("button:has-text('Terminar la consulta')"), 500)
    else:
        print("AVISO: el expediente no tiene código de consulta")
    A.tarjeta_ok("HU-4.1", ["En pantalla: el aviso de caso fortuito y el aviso de término, cada uno con su acuse, fecha y hora; "
                            "la consulta con folio y código muestra los envíos.",
                            "En pantalla: las entregas en ventanilla con quién entrega, quién recibe, fecha, hora y acuse.",
                            TRAZA])


def _verificacion(A):
    from pruebas import vista_documentos as vd

    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-4.2")
    _fecha(A, "2026-10-06 10:00")
    A.entrar("del_amecameca", "la Delegación")
    A.responsable("HU-4.2")
    A.abrir_expediente(folio)
    A.pestana("ejecucion", 600)
    A.nota("<b class='fecha'>06/10/2026</b>Antes de la visita, una <b>revisión satelital</b> de gabinete con los rásters de "
           "la Calculadora forestal (solo informativa).", 300, "HU-4.2")
    boton = page.locator("[data-prueba=boton-revision-satelital]")
    if boton.count():
        A.clic(boton, 1500)
        A.resaltar(page.locator("[data-prueba=tarjeta-revision-satelital]"), 3600)
    else:
        A.resaltar(page.locator("[data-prueba=tarjeta-revision-satelital]"), 2400)
    A.nota("Plazo para entregar el documento de verificación: 10 días hábiles desde el 30 de septiembre.", 300, "HU-4.2")
    A.resaltar(page.locator("[data-prueba=plazo-entrega-verificacion]"), 2400)
    sup = A.datos.get("sup_factible", 8.0)
    verificada = round(sup * 0.9, 2)
    A.datos["sup_verificada"] = verificada
    A.nota(f"Resultado de la visita del 5 de octubre: formato de verificación, <b>{verificada:g} de {sup:g} ha</b> trabajadas, "
           "sobrevivencia y la <b>incidencia</b> del incendio con su acta.", 300, "HU-4.2")
    formato = DATOS / "complementarios" / "formato_verificacion_campo_RHF.pdf"
    acta = A.pdf("acta_incendio_verificacion.pdf", "Acta circunstanciada del incendio forestal", _exp(A))
    A.ver([("Formato de verificación en campo", A.leer(formato))], "Formato de verificación en campo",
          "Documento de prueba de RHF: superficie trabajada, sobrevivencia y actividades verificadas.", sup="Documento de prueba")
    f = page.locator("#form-verificacion")
    tipos = f.locator("#id_tipo_documento option").evaluate_all("os => os.map(o => [o.value, o.textContent])")
    valor = next((v for v, t in tipos if v and "erific" in t), None) or next(v for v, t in tipos if v)
    f.locator("#id_tipo_documento").select_option(valor)
    f.locator("#id_archivo").set_input_files(str(formato))
    f.locator("#id_fecha_visita").fill("2026-10-05")
    if f.locator("#id_tecnico").count():
        f.locator("#id_tecnico").select_option(index=1)
    if f.locator("#id_superficie_verificada").count():
        A.escribir(f.locator("#id_superficie_verificada"), f"{verificada:g}", 70)
    if f.locator("#id_sobrevivencia").count():
        A.escribir(f.locator("#id_sobrevivencia"), "85", 70)
    if f.locator("#id_observaciones").count():
        A.escribir(f.locator("#id_observaciones"), "Reforestación, cajeteo y brecha cortafuego verificados.", 10)
    f.locator("#id_incidencia_1_tipo").select_option("caso_fortuito")
    A.escribir(f.locator("#id_incidencia_1_descripcion"), "Incendio del 10/07/2026 en 0.8 ha; acuerdo del Comité.", 10)
    f.locator("#id_incidencia_1_archivo").set_input_files(acta)
    A.esperar(600)
    antes = vd.marca()
    A.clic(f.locator("button[type=submit]"), 1200)
    expect(page.locator(".alert-success")).to_contain_text("Verificación registrada")
    A.nota("Resultado con su <b>ajuste</b>, la incidencia y el acuse; el importe de la segunda ministración se ajusta a lo "
           "verificado.", 300, "HU-4.2")
    A.resaltar(page.locator("[data-prueba=verificacion]"), 4400)
    A.ver(vd.nuevos(antes)[:2], "Acuse de la verificación", "El acuse que genera el sistema con el resultado de la verificación: "
          "superficie, ajuste, sobrevivencia e incidencia.")
    A.tarjeta_ok("HU-4.2", [f"En pantalla: la verificación de {folio}: {verificada:g} de {sup:g} ha, ajuste del 90 %, en plazo, "
                            "con su acuse; la segunda ministración ajustada.",
                            "En pantalla: la incidencia «caso fortuito» con su descripción y el acta que la avala.",
                            TRAZA])


def _segunda_ministracion(A):
    page, folio = A.page, _folio(A)
    A.marca("HU-5.1 y HU-5.2 · Segunda ministración ajustada", "Dirección y Administración y Finanzas", "Omar y Cin")
    _fecha(A, "2026-10-07 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.abrir_expediente(folio)
    A.siguiente_paso("Solicitar la ministración 2")
    A.nota("<b class='fecha'>07/10/2026</b>Segunda ministración: el 30 % ajustado a lo verificado, con la verificación en "
           "campo como soporte.", 300, "HU-5.1")
    A.resaltar(page.locator("[data-prueba=solicitud-m2]"), 3600)
    A.clic(page.locator("[data-prueba=form-envio-m2] button"), 1000)
    expect(page.locator("[data-prueba=solicitud-m2] [data-prueba=estado-solicitud]")).to_contain_text("Enviada")
    _fecha(A, "2026-10-08 10:00")
    _pagar(A, 2, "SPEI-RHF-2026-0002", "2026-10-08")


def _cierre(A):
    from pruebas import vista_documentos as vd
    from pruebas.e2e.test_recorrido_hu_2_4 import _sesion

    page, folio = A.page, _folio(A)
    A.tarjeta_hu("HU-6.3")
    _fecha(A, "2026-11-25 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.responsable("HU-6.3")
    A.abrir_expediente(folio)
    A.pestana("seguimiento", 600)
    A.nota("<b class='fecha'>25/11/2026</b>Los <b>resultados finales</b> del expediente: aprobado, verificado y pagado. Cuadra: "
           "se <b>cierra</b>.", 300, "HU-6.3")
    A.resaltar(page.locator("[data-prueba=resultados-expediente]"), 3600)
    A.clic(page.locator("[data-prueba=cerrar-expediente]"), 1000)
    expect(page.locator("[data-prueba=expediente-cerrado]")).to_contain_text("25/11/2026")
    A.resaltar(page.locator("[data-prueba=expediente-cerrado]"), 2200)
    _fecha(A, "2026-11-26 10:00")
    A.menu("Cierre del ejercicio", 800)
    A.clic(page.locator("[data-programa=RHF] a.btn"), 900)
    A.nota("<b class='fecha'>26/11/2026</b>El cierre del ejercicio de RHF: una fila por persona beneficiaria. Se "
           "<b>publica el padrón</b>.", 300, "HU-6.3")
    A.resaltar(page.locator(f"tr[data-folio='{folio}']"), 2800)
    antes = vd.marca()
    A.clic(page.locator("[data-prueba=publicar-padron]"), 1000)
    expect(page.locator("[data-prueba=padron-publicado]")).to_contain_text("Publicado el 26/11/2026")
    A.resaltar(page.locator("[data-prueba=padron-publicado]"), 2200)
    _fecha(A, "2026-11-27 10:00")
    page.reload()
    A.esperar(600)
    A.nota("<b class='fecha'>27/11/2026</b>Y se <b>envía el informe anual</b> al Comité, con fecha y hora.", 300, "HU-6.3")
    A.clic(page.locator("[data-prueba=enviar-informe]"), 1000)
    expect(page.locator("[data-prueba=informe-enviado]")).to_contain_text("27/11/2026")
    A.resaltar(page.locator("[data-prueba=informe-enviado]"), 2400)
    A.ver(vd.nuevos(antes)[:3], "Padrón e informe anual", "Lo que genera el sistema al cerrar: el acuse de la publicación del "
          "padrón y el informe anual de RHF que se envía al Comité.")
    _sesion(A.usuarios, _exp(A).ejercicio)            # sesión de seguimiento convocada para presentarlo
    _fecha(A, "2026-11-30 10:00")
    A.entrar("comite", "la Secretaría Técnica del Comité")
    A.nota("<b class='fecha'>30/11/2026</b>La Secretaría Técnica registra la <b>recepción del informe</b> en su sesión.", 300,
           "HU-6.3")
    A.resaltar(page.locator("[data-prueba=panel-informes-por-recibir]"), 2200)
    A.clic(page.locator("[data-prueba=panel-informes-por-recibir] a").first, 900)
    page.select_option("[data-prueba=form-recepcion] #id_sesion", index=1)
    A.escribir("[data-prueba=form-recepcion] #id_observaciones", "Se presenta en la sesión de seguimiento.", 14)
    A.clic(page.locator("[data-prueba=form-recepcion] button[type=submit]"), 1000)
    expect(page.locator("[data-prueba=informe-recepcion]")).to_contain_text("Recibido por la Secretaría Técnica")
    A.resaltar(page.locator("[data-prueba=informe-recepcion]"), 2600)
    A.nota("Cualquier persona consulta el padrón <b>sin iniciar sesión</b>; nunca muestra CURP, RFC, domicilio ni cuentas.",
           300, "HU-6.3")
    page.context.clear_cookies()
    A.ir("/padron/", 600)
    rhf = page.locator("*:has-text('Restauración Hidrológico') >> text=Ver el padrón")
    A.clic(rhf if rhf.count() else page.locator("text=Ver el padrón"), 900)
    A.resaltar(page.locator(f"[data-prueba=padron-filas] tr[data-folio='{folio}']"), 3400)
    A.tarjeta_ok("HU-6.3", [f"En pantalla: los resultados finales de {folio}, que cuadran, y el expediente cerrado.",
                            "En pantalla: el padrón de RHF publicado y consultado sin cuenta.",
                            "En pantalla: el informe anual enviado al Comité con fecha y hora, y su recepción.",
                            TRAZA])


def _final(A):
    page, folio = A.page, _folio(A)
    A.marca("La historia completa del expediente (bitácora y trazabilidad)", "Todas las unidades", "Joshua")
    A.entrar("dir_drff", "la Dirección")
    A.ir(f"/recepcion/expediente/{folio}/?pestana=bitacora", 800)
    A.nota(f"La <b>bitácora</b> de {folio} cuenta todo el trámite, de la ventanilla al cierre, con cada unidad que intervino.",
           300)
    A.resaltar(page.locator("#tabla-bitacora"), 4200)
    page.mouse.wheel(0, 900)
    A.esperar(1800)
    A.pestana("trazabilidad", 600)
    A.nota("Y la <b>trazabilidad</b>: cada alta y cambio con usuario, fecha, hora y valores anteriores y nuevos.", 300)
    A.resaltar(page.locator("#tabla-trazabilidad"), 3800)
    A.sin_nota()
    A.marca("Resumen")
    from nucleo.models import Expediente

    exp = Expediente.objects.get(folio=folio)
    A.tarjeta("<div class='cuerpo'><ul class='grande'>"
              f"<li>Una solicitud de RHF, <b>{folio}</b>, recorrió <b>todo el trámite</b>: de la ventanilla (2 de marzo) al "
              f"cierre del ejercicio (30 de noviembre). Estado final: <b>{e(exp.estado)}</b>.</li>"
              "<li><b>19 historias de usuario</b> en pantalla, cada una operada por su unidad: Delegación, Dirección, Unidad "
              "Jurídica, Comité, Vivero y Administración y Finanzas.</li>"
              "<li>Cada paso deja su <b>acuse en PDF</b> con fecha y hora, y queda en la <b>bitácora</b> y la "
              "<b>trazabilidad</b>.</li>"
              "<li>Requisitos, plazos y montos salen de las <b>Reglas de Operación de RHF</b> (sistema/reglas/RHF.json), "
              "con su numeral.</li></ul></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>PROBOSQUE · Programas 2026</span></div>",
              14000, titulo="Restauración Hidrológico-Forestal, de principio a fin")
