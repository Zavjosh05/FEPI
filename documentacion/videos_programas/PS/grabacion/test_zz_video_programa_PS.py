"""Graba el video del programa Plantaciones Sustentables (PS): una sola solicitud, de la ventanilla al cierre del ejercicio.

No es una prueba del proyecto: se copia a ``sistema/pruebas/e2e/`` solo mientras se graba y se borra después.

Una solicitud de PS (María Guadalupe Ramírez Flores, «Rancho Plantación Los Pinos», 4 ha en Tlalmanalco) recorre todas
las etapas que aplican al programa, todo por la interfaz y con los datos y archivos de ``datos_prueba_programas/PS/`` en
el orden de su ``GUIA_DE_LLENADO_PS.pdf`` / ``datos_captura.json``: registro con e.firma, requisitos, ubicación y visita
técnica, aviso de faltantes y validación, dictámenes, sesión del Comité, publicación y notificación, contrato y firma,
Vale de Planta y salida del vivero, primera ministración, comprobaciones por el portal, verificación en campo, segunda
ministración proporcional y cierre del ejercicio con el padrón y el informe anual.

Cada paso ocurre en su fecha del calendario 2026 del programa con el reloj simulado (``nucleo.reloj``); la fecha
simulada se ve en una etiqueta arriba a la derecha. Lleva subtítulos, cursor visible, resaltado de lo que se explica y
una tarjeta por historia de usuario con su texto y criterios (de ``especificacion/modelo.json``), la unidad que la opera
y su responsable de desarrollo.

Con RAPIDO=1 las esperas se acortan, no se graba y se toma una captura de cada resaltado (para revisar el recorrido).
"""
import html
import json
import os
import re
import shutil
import time
from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path

import pytest
from django.utils import timezone
from playwright.sync_api import expect

from pruebas.fixtures_m3 import catalogo_planta  # noqa: F401

pytestmark = [pytest.mark.navegador, pytest.mark.timeout(5400)]  # la grabación pasa del límite de 300 s de pytest.ini

APP = Path(__file__).resolve().parents[2]
SALIDA = Path("/video/salida")
DATOS = Path("/datos_prueba/PS")
FIRMAS = Path("/datos_prueba/firma_electronica")
ANCHO, ALTO = 1280, 720
VERDE = "#1e4d2b"
RAPIDO = os.environ.get("RAPIDO") == "1"

MODELO = {h["id"]: h for h in json.loads((APP / "especificacion" / "modelo.json").read_text(encoding="utf-8"))["historias"]}
REGLAS = json.loads((APP / "reglas" / "PS.json").read_text(encoding="utf-8"))
CAPTURA = json.loads((DATOS / "datos_captura.json").read_text(encoding="utf-8"))
MODULOS = {"1": "Módulo 1 · Recepción y expediente", "2": "Módulo 2 · Dictamen y Comité",
           "3": "Módulo 3 · Publicación y contrato", "4": "Módulo 4 · Ejecución y verificación", "5": "Módulo 5 · Pagos",
           "6": "Módulo 6 · Seguimiento y cierre"}
# Unidad de PROBOSQUE que opera cada historia en PS (numerales 9 y 10.1 de las Reglas de Operación del programa).
UNIDAD = {
    "HU-1.1": "Delegación Regional Forestal Amecameca (ventanilla)",
    "HU-1.2": "Delegación Regional Forestal Amecameca",
    "HU-1.3": "Delegación Regional Forestal Amecameca (personal técnico)",
    "HU-1.4": "Dirección de Restauración y Fomento Forestal (área responsable de PS)",
    "HU-2.1": "Dirección de Restauración y Fomento Forestal",
    "HU-2.2": "Unidad Jurídica",
    "HU-2.3": "Comité de Admisión y Seguimiento de PS (Secretaría Técnica)",
    "HU-3.1": "Dirección de Restauración y Fomento Forestal (publica) y Delegación (notifica)",
    "HU-3.2": "Dirección de Restauración y Fomento Forestal (elabora) y Unidad Jurídica (valida el modelo)",
    "HU-3.3": "Delegación Regional Forestal Amecameca",
    "HU-3.4": "Delegación (entrega el vale) y Vivero de PROBOSQUE (valida y surte)",
    "HU-5.1": "Delegación (oficio y cuenta) y Dirección de Restauración y Fomento Forestal (solicita)",
    "HU-5.2": "Dirección de Administración, Finanzas y de Gestión Documental",
    "HU-4.1": "Persona beneficiaria (portal) y Delegación (recibe y revisa)",
    "HU-4.2": "Delegación Regional Forestal Amecameca (verificación en campo)",
    "HU-6.3": "Dirección de Restauración y Fomento Forestal (cierre) y Secretaría Técnica del Comité",
}
RESPONSABLE = {"HU-1.1": "Omar", "HU-1.2": "Omar", "HU-1.3": "Omar", "HU-1.4": "Omar", "HU-2.1": "Cin", "HU-2.2": "Cin",
               "HU-2.3": "Joshua", "HU-2.4": "Angel", "HU-3.1": "Joshua", "HU-3.2": "Cin", "HU-3.3": "Omar",
               "HU-3.4": "Omar", "HU-4.1": "Omar", "HU-4.2": "Omar", "HU-4.3": "Cin", "HU-5.1": "Omar", "HU-5.2": "Cin",
               "HU-5.3": "Cin", "HU-6.1": "Angel", "HU-6.2": "Cin", "HU-6.3": "Joshua"}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
         "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

INIT = r"""
(() => {
  const css = `#vid-nota{position:fixed;left:50%;transform:translateX(-50%);bottom:16px;width:max-content;max-width:1180px;
    background:rgba(16,36,22,.93);color:#fff;font:600 20px/1.38 'DejaVu Sans',sans-serif;padding:11px 22px;border-radius:10px;
    z-index:2147483646;box-shadow:0 4px 18px rgba(0,0,0,.35);display:none;text-align:left}
    #vid-nota b.hu{background:#f0a020;color:#1b1b1b;border-radius:6px;padding:1px 8px;margin-right:10px;font-size:16px}
    #vid-fecha{position:fixed;right:14px;top:64px;background:rgba(240,160,32,.95);color:#1b1b1b;
    font:700 15px/1.2 'DejaVu Sans',sans-serif;padding:6px 12px;border-radius:8px;z-index:2147483645;display:none;
    box-shadow:0 2px 8px rgba(0,0,0,.25)}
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
      const d = sessionStorage.getItem('vid-fecha'); if (d) { f.textContent = d; f.style.display = 'block'; }
      const p = sessionStorage.getItem('vid-pos'); if (p) { const [x, y] = p.split(','); c.style.left = x + 'px'; c.style.top = y + 'px'; }
    } catch (e) {}
    document.addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px';
      try { sessionStorage.setItem('vid-pos', e.clientX + ',' + e.clientY); } catch (x) {} }, true);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', montar); else montar();
  window.__nota = (h) => { montar(); const n = document.getElementById('vid-nota'); if (!n) return;
    try { sessionStorage.setItem('vid-nota', h || ''); } catch (e) {}
    if (!h) { n.style.display = 'none'; return; } n.innerHTML = h; n.style.display = 'block'; };
  window.__fecha = (t) => { montar(); const f = document.getElementById('vid-fecha'); if (!f) return;
    try { sessionStorage.setItem('vid-fecha', t || ''); } catch (e) {}
    if (!t) { f.style.display = 'none'; return; } f.textContent = t; f.style.display = 'block'; };
})();
"""

CSS_TARJETA = f"""
* {{ box-sizing: border-box; }}
body {{ margin: 0; width: {ANCHO}px; height: {ALTO}px; font-family: 'DejaVu Sans', sans-serif; color: #1c1c1c;
       background: #f3f5f2; overflow: hidden; }}
.barra {{ background: {VERDE}; color: #fff; padding: 20px 46px 16px; }}
.barra .sup {{ font-size: 15px; letter-spacing: .08em; text-transform: uppercase; opacity: .8; }}
.barra h1 {{ margin: 6px 0 0; font-size: 32px; }}
.cuerpo {{ padding: 18px 46px; }}
.historia {{ font-size: 20px; line-height: 1.4; background: #fff; border-left: 6px solid {VERDE}; padding: 13px 20px;
            border-radius: 6px; margin-bottom: 14px; }}
h2 {{ font-size: 17px; color: {VERDE}; margin: 0 0 8px; text-transform: uppercase; letter-spacing: .05em; }}
ol, ul {{ margin: 0; padding-left: 26px; font-size: 17px; line-height: 1.36; }}
li {{ margin-bottom: 5px; }}
.meta {{ position: absolute; bottom: 14px; left: 46px; right: 46px; font-size: 16px; color: #333;
        display: flex; justify-content: space-between; gap: 20px; background: #fff; border: 1px solid #dde3dd;
        border-radius: 8px; padding: 9px 14px; }}
.meta b {{ color: {VERDE}; }}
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


def fecha_larga(momento):
    m = timezone.localtime(momento)
    return f"{DIAS[m.weekday()]} {m.day} de {MESES[m.month - 1]} de {m.year}"


class _Enero2026(datetime):
    """Para generar el par e.firma de la grabación con vigencia desde enero de 2026 (ver ``_efirma_de_grabacion``)."""

    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 1, 5, 9, 0, tzinfo=dt_timezone.utc)


def _efirma_de_grabacion(tmp_path, settings, monkeypatch):
    """El par e.firma de prueba de ``datos_prueba_programas/firma_electronica`` vale desde el 4-dic-2026 y el trámite del video
    ocurre de marzo a noviembre de 2026 con el reloj simulado: con él, la firma del acuse se rechazaría por «certificado no
    vigente». Se genera un par con los mismos datos de la servidora pública de la ventanilla (Laura Mendoza Ruiz, RFC y CURP
    de ``del_amecameca``), vigente en 2026 y emitido por una AC de prueba de la grabación, que se agrega a las AC de
    confianza solo en esta corrida (junto a la AC de prueba del proyecto). Nada de esto toca el sistema ni sus datos."""
    from nucleo import firma_electronica as fe

    with monkeypatch.context() as m:
        m.setattr(fe, "datetime", _Enero2026)
        ac_cert, ac_key, ac_der = fe.generar_ac_prueba("AC DE PRUEBA PROBOSQUE EDOMEX GRABACION", dias_vigencia=1500)
        cer, key, _ = fe.generar_efirma_prueba("LAURA MENDOZA RUIZ", rfc="MERL820418AB1", curp="MERL820418MMCNDR03",
                                               contrasena="Probosque2026", dias_vigencia=900, ac_cert=ac_cert, ac_key=ac_key,
                                               serie_sat="30001000000500009926")
    ac_dir = tmp_path / "ac_prueba_grabacion"
    ac_dir.mkdir()
    oficial = Path(settings.EFIRMA_AC_DIR or "/srv/ac_prueba")
    for f in oficial.glob("*.cer"):
        shutil.copy(f, ac_dir / f.name)
    (ac_dir / "ac_prueba_grabacion.cer").write_bytes(ac_der)
    settings.EFIRMA_AC_DIR = str(ac_dir)
    ruta_cer, ruta_key = tmp_path / "efirma_laura_mendoza_ruiz.cer", tmp_path / "efirma_laura_mendoza_ruiz.key"
    ruta_cer.write_bytes(cer)
    ruta_key.write_bytes(key)
    return ruta_cer, ruta_key


def test_zz_video_programa_PS(datos_e2e, browser, live_server, contrasena, usuarios, catalogo_planta,  # noqa: F811
                              settings, tmp_path, monkeypatch):
    from nucleo import reloj

    base = live_server.url
    cer, key = _efirma_de_grabacion(tmp_path, settings, monkeypatch)

    crudo = SALIDA / "crudo"
    shutil.rmtree(crudo, ignore_errors=True)
    opciones = dict(viewport={"width": ANCHO, "height": ALTO}, locale="es-MX", timezone_id="America/Mexico_City")
    if not RAPIDO:
        opciones.update(record_video_dir=str(crudo), record_video_size={"width": ANCHO, "height": ALTO})
    ctx = browser.new_context(**opciones)
    ctx.add_init_script(INIT)
    ctx.add_init_script("try { localStorage.setItem('probosque.avisos-abiertos', '[\"*\"]'); } catch (e) {}")
    page = ctx.new_page()
    page.set_default_timeout(60000)
    expect.set_options(timeout=60000)   # los PDF verdaderos (WeasyPrint) tardan varios segundos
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
        for _ in range(3):   # si un clic anterior todavía está navegando, se espera a la página nueva
            try:
                page.wait_for_load_state("load")
                page.evaluate("h => window.__nota && window.__nota(h)", h)
                break
            except Exception:
                page.wait_for_timeout(700)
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
            print("AVISO: no se encontró (o no está visible) el elemento para resaltar", loc)
            foto()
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
        try:
            loc.first.evaluate("el => { el.style.outline = el.dataset.vidOutline || ''; }")
        except Exception:
            pass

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
            el.click(timeout=5000)
        except Exception:
            loc.first.click(force=True)
        esperar(ms)
        try:
            page.wait_for_load_state("load", timeout=15000)
        except Exception:
            pass

    def escribir(selector, texto, retardo=24):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 200)
        loc.click(force=True)
        loc.fill("")
        loc.press_sequentially(str(texto), delay=retardo if not RAPIDO else 0)

    def elegir(selector, patron, ms=500):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 250)
        for valor, texto in loc.locator("option").evaluate_all("os => os.map(o => [o.value, o.textContent.trim()])"):
            if re.search(patron, texto):
                loc.select_option(valor, force=True)
                esperar(ms)
                return
        raise AssertionError(f"No hay opción {patron} en {selector}")

    def subir(selector, ruta, ms=600):
        loc = page.locator(selector).first if isinstance(selector, str) else selector.first
        apuntar(loc, 250)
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

    def tarjeta(cuerpo, ms, sup="PROBOSQUE · Plantaciones Sustentables 2026", titulo=""):
        page.set_content(f"<!doctype html><html lang='es'><head><meta charset='utf-8'><style>{CSS_TARJETA}</style></head>"
                         f"<body><div class='barra'><div class='sup'>{sup}</div><h1>{titulo}</h1></div>{cuerpo}</body></html>")
        esperar(ms)

    def tarjeta_hu(clave, ms=None, capitulo=None):
        h = MODELO[clave]
        marca(capitulo or f"{clave} · {h['titulo']}", UNIDAD[clave], RESPONSABLE[clave])
        crit = "".join(f"<li>{e(c)}</li>" for c in h["criterios"])
        cuerpo = (f"<div class='cuerpo'><div class='historia'>{e(h['texto'])}</div>"
                  f"<h2>Criterio{'s' if len(h['criterios']) > 1 else ''} de aceptación</h2><ol>{crit}</ol></div>"
                  f"<div class='meta'><span>Unidad que la opera: <b>{e(UNIDAD[clave])}</b></span>"
                  f"<span style='white-space:nowrap'>Responsable de desarrollo: <b>{RESPONSABLE[clave]}</b> · sprint {h['sprint']}"
                  f"</span></div>")
        tarjeta(cuerpo, ms or 7000 + 2000 * len(h["criterios"]), sup=e(MODULOS[clave[3]]) + " · Plantaciones Sustentables",
                titulo=f"{clave} · {e(h['titulo'])}")

    def responsable(clave):
        nota(f"Opera: <b>{e(UNIDAD[clave])}</b> · responsable de desarrollo: <b>{RESPONSABLE[clave]}</b>.", 2300, clave)

    def ver(docs, titulo, pie, sup="Documento que genera el sistema", ms=7000, paginas=1):
        """Muestra las primeras hojas de los PDF ``docs`` [(título, bytes)] y vuelve a la pantalla en la que estaba."""
        from pruebas import vista_documentos as vd

        if not docs:
            print("AVISO: no hay documentos para mostrar:", titulo)
            return
        volver = page.url
        tarjeta(vd.tarjeta_html(docs[:4], paginas=paginas) + f"<div class='pie'>{pie}</div>", ms, sup=sup, titulo=titulo)
        foto()
        page.goto(volver)
        page.wait_for_load_state("networkidle")
        esperar(500)

    def poner_fecha(momento):
        for _ in range(3):
            try:
                page.wait_for_load_state("load")
                page.evaluate("t => window.__fecha && window.__fecha(t)", "Fecha simulada: " + fecha_larga(momento))
                break
            except Exception:
                page.wait_for_timeout(700)

    def entrar(usuario, quien):
        page.context.clear_cookies()
        page.goto(f"{base}/entrar/")
        poner_fecha(timezone.now())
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

    def abrir_expediente(folio, ms=800):
        if "/bandeja/" not in page.url:
            bandeja()
        enlace = page.locator(f"#tabla-bandeja a:has-text('{folio}')")
        if not enlace.count():
            page.goto(f"{base}/bandeja/?alcance=todos&q={folio}")
            esperar(600)
        if enlace.count():
            clic(enlace, 300)
        else:
            print("AVISO: expediente fuera de la bandeja, se abre directo", folio)
            page.goto(f"{base}/recepcion/expediente/{folio}/")
        page.wait_for_url(f"**/recepcion/expediente/{folio}/**")
        esperar(ms)

    def pestana(clave, ms=800):
        clic(page.locator(f"a[data-pestana={clave}]"), 200)
        page.wait_for_url(f"**pestana={clave}**")
        page.wait_for_load_state("networkidle")
        esperar(ms)

    def siguiente_paso(texto, ms=800):
        boton = page.locator("[data-prueba=siguiente-paso] a")
        expect(boton).to_contain_text(texto)
        resaltar(boton, 900)
        clic(boton, ms)

    def ir(ruta, ms=800):
        page.goto(base + ruta)
        page.wait_for_load_state("networkidle")
        esperar(ms)

    A = type("A", (), dict(
        page=page, base=base, esperar=esperar, marca=marca, nota=nota, sin_nota=sin_nota, resaltar=resaltar,
        apuntar=apuntar, clic=clic, escribir=escribir, elegir=elegir, subir=subir, menu=menu, tarjeta=tarjeta,
        tarjeta_hu=tarjeta_hu, responsable=responsable, ver=ver, entrar=entrar, bandeja=bandeja,
        abrir_expediente=abrir_expediente, pestana=pestana, siguiente_paso=siguiente_paso, ir=ir, poner_fecha=poner_fecha,
        usuarios=usuarios, catalogo_planta=catalogo_planta, tmp_path=tmp_path, cer=cer, key=key, contrasena=contrasena))
    try:
        with reloj.en("2026-03-02 09:30") as rel:
            A.rel = rel
            _recorrido(A)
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


def _recorrido(A):
    rel = A.rel

    def dia(momento):
        """Mueve el reloj simulado y la etiqueta de la fecha."""
        rel.ir_a(momento)
        A.poner_fecha(timezone.now())

    folio = _apertura_y_registro(A, dia)
    _ubicacion_y_envio(A, dia, folio)
    _validacion(A, dia, folio)
    _dictamenes(A, dia, folio)
    _comite(A, dia, folio)
    codigos = _publicacion_contrato_y_firma(A, dia, folio)
    _vale_y_vivero(A, dia, folio)
    _primera_ministracion(A, dia, folio)
    _comprobaciones_y_verificacion(A, dia, folio, codigos)
    _cierre(A, dia, folio, codigos)


# ============================================================================================================================
def _apertura_y_registro(A, dia):
    from pruebas import vista_documentos as vd

    page, nota, resaltar, clic, escribir, esperar = A.page, A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    persona = "María Guadalupe Ramírez Flores"
    concepto = REGLAS["modalidades"][0]["nombre"]

    A.marca("Presentación")
    A.tarjeta("<div class='cuerpo grande'>"
              f"<p><b>Programa {e(REGLAS['nombre'])} ({REGLAS['clave']}) · ejercicio {REGLAS['ejercicio']}</b></p>"
              "<p>Una solicitud recorre todo el trámite en el sistema, de la ventanilla de la Delegación al cierre del "
              "ejercicio, con los datos y archivos de prueba del programa (<code>datos_prueba_programas/PS/</code>).</p>"
              "<p style='font-size:19px;color:#444'>Cada paso ocurre en su fecha del calendario 2026 del programa (reloj "
              "simulado; la fecha se ve arriba a la derecha). Todos los datos son ficticios.</p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>Video por programa · W-45</span></div>",
              9000, titulo="PROBOSQUE · Plantaciones Sustentables")
    A.marca("La solicitud del video")
    A.tarjeta("<div class='cuerpo'><table>"
              f"<tr><th colspan='2'>La solicitud que se sigue en el video</th></tr>"
              f"<tr><td>Persona solicitante</td><td><b>{persona}</b> (persona física, propietaria)</td></tr>"
              "<tr><td>Predio</td><td>Rancho Plantación Los Pinos · San Rafael, <b>Tlalmanalco</b> · 4 ha solicitadas</td></tr>"
              f"<tr><td>Concepto de apoyo</td><td>{e(concepto)} (maderable, 4 ha)</td></tr>"
              "<tr><td>Apoyo</td><td>$10,000 por hectárea en dos ministraciones (70 % y 30 % o lo proporcional verificado), "
              "más planta (1,100 piezas por ha) y acompañamiento técnico</td></tr>"
              "<tr><td>Ventanilla</td><td>Delegación Regional Forestal Amecameca</td></tr>"
              "<tr><td>Instancia ejecutora</td><td>Dirección de Restauración y Fomento Forestal</td></tr>"
              "<tr><td>Instancia normativa</td><td>Comité de Admisión y Seguimiento del Programa PS</td></tr>"
              "</table><p style='font-size:17px;margin-top:12px'>Recepción de solicitudes: 28 de enero a 27 de marzo de "
              "2026 · conclusión de actividades: a más tardar el último día hábil de septiembre (Reglas de Operación y "
              "Convocatoria 2026).</p></div>", 12000, titulo="La solicitud del video")
    filas = [("HU-1.1 a HU-1.4", "Registro, revisión, ubicación y validación", "Delegación y Dirección", "Omar"),
             ("HU-2.1 y HU-2.2", "Dictámenes técnico y jurídico", "Dirección y Unidad Jurídica", "Cin"),
             ("HU-2.3", "Sesión de aprobación del Comité", "Comité (Secretaría Técnica)", "Joshua"),
             ("HU-3.1", "Publicación y notificaciones", "Dirección y Delegación", "Joshua"),
             ("HU-3.2", "Elaboración del contrato", "Dirección y Unidad Jurídica", "Cin"),
             ("HU-3.3 y HU-3.4", "Firma del contrato; Vale de Planta y vivero", "Delegación y Vivero", "Omar"),
             ("HU-5.1 y HU-5.2", "Solicitud de pago y pago (dos ministraciones)", "Dirección y Finanzas", "Omar · Cin"),
             ("HU-4.1 y HU-4.2", "Comprobaciones y verificación en campo", "Persona beneficiaria y Delegación", "Omar"),
             ("HU-6.3", "Cierre del ejercicio", "Dirección y Secretaría Técnica", "Joshua")]
    tabla = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d in filas)
    A.tarjeta(f"<div class='cuerpo'><table><tr><th>Historias</th><th>Etapa</th><th>Unidad</th><th>Responsable</th></tr>"
              f"{tabla}</table><p style='font-size:16px;margin-top:10px;color:#444'>No aparecen porque no son de PS o "
              "porque esta solicitud no tiene incidentes: HU-4.3 (reportes de Guardabosques), HU-5.3 (cheques de PSAHEM), "
              "HU-2.4, HU-6.1 y HU-6.2 (desistimientos, reasignaciones e incumplimientos) y HU-7.x (Calculadora).</p></div>",
              13000, titulo="Las 16 historias que recorre la solicitud")

    # ------------------------------------------------------------------ HU-1.1 Registro con e.firma ------------------
    A.tarjeta_hu("HU-1.1")
    dia("2026-03-02 09:40")
    A.entrar("del_amecameca", "la ventanilla de la Delegación Regional Forestal Amecameca")
    A.responsable("HU-1.1")
    A.menu("Registrar solicitud", 300)
    page.wait_for_url("**/recepcion/registrar/")
    esperar(700)
    nota("La persona llega con su <b>Solicitud Única (FO-PB-501-A)</b> y su <b>Registro de Información (FO-PB-502)</b>; "
         "la ventanilla los captura en el orden de la guía de llenado de PS.", 3800, "HU-1.1")
    for seccion in CAPTURA["registro"]:
        titulo = seccion["seccion"]
        if titulo.startswith("6."):
            _documentos_registro(A, seccion)
            continue
        if titulo.startswith("7."):
            break
        cab = page.locator(".titulo-seccion", has_text=titulo.split(" ", 1)[1][:30])
        nota(f"<b>{e(titulo)}</b>", 0, "HU-1.1")
        if cab.count():
            A.apuntar(cab, 600)
        for campo in seccion["campos"]:
            _llenar(A, campo)
        esperar(500)
    resaltar(page.locator("#delegacion-municipio"), 2200)
    # 7. Declaratoria y e.firma de la persona servidora pública que recibe
    nota("<b>7. Declaratoria y firma electrónica</b>: se acepta la declaratoria de no litigio y la servidora pública "
         "firma el acuse con su <b>e.firma</b> (.cer, .key y contraseña).", 300, "HU-1.1")
    _llenar(A, {"name": "declaratoria_aceptada", "enviar": "on"})
    resaltar(page.locator("[data-prueba=firmante-esperado]"), 2600)
    A.subir("#id_firma_cer", A.cer, 400)
    A.subir("#id_firma_key", A.key, 400)
    escribir("#id_firma_contrasena", A.contrasena, 40)
    esperar(900)
    antes = vd.marca()
    nota("Se registra la solicitud: el sistema valida la e.firma y genera el folio y el acuse.", 900, "HU-1.1")
    clic(page.locator("[data-prueba=boton-registrar-solicitud]"), 300)
    page.wait_for_url("**/recepcion/expediente/**", timeout=90000)
    folio = re.search(r"/expediente/([^/?]+)/", page.url).group(1)
    page.wait_for_load_state("networkidle")
    esperar(800)
    nota(f"Folio único <b>{folio}</b> (programa, ejercicio, Delegación y consecutivo). Con la documentación obligatoria "
         "completa se emite el <b>acuse de recepción</b>.", 600, "HU-1.1")
    resaltar(page.locator("h1"), 2600)
    resaltar(page.locator("[data-prueba=acuse-recepcion]"), 2400)
    A.ver(vd.nuevos(antes)[:2], "Acuse de recepción firmado con e.firma", "El acuse que genera el sistema: folio, fecha y "
          "hora, datos del predio y de la persona, documentos recibidos y la firma electrónica de quien recibe.", paginas=2,
          ms=8500)
    imprimir = page.locator("[data-prueba=imprimir-acuse-recepcion]")
    if imprimir.count():
        nota("«Mandar a imprimir acuse» abre la versión para imprimir; desde ahí se <b>verifica la firma electrónica</b>.",
             300, "HU-1.1")
        A.apuntar(imprimir, 500)
        A.ir(imprimir.first.get_attribute("href"), 900)
        verificar = page.locator("[data-prueba=verificar-firma-acuse]")
        if verificar.count():
            clic(verificar, 900)
            page.wait_for_load_state("networkidle")
            resaltar(page.locator("main, .container").first, 4200)
        A.ir(f"/recepcion/expediente/{folio}/", 700)
    return folio


def _llenar(A, campo):
    """Captura un campo del registro con el valor de ``datos_captura.json`` (como lo haría la persona en la ventanilla)."""
    page = A.page
    nombre, valor = campo["name"], campo["enviar"]
    if valor is None:
        return
    loc = page.locator(f"[name='{nombre}']")
    if not loc.count():
        print("AVISO: no está el campo", nombre)
        return
    el = loc.first
    etiqueta = el.evaluate("e => e.tagName.toLowerCase()")
    tipo = (el.get_attribute("type") or "").lower()
    url_htmx = (el.get_attribute("hx-post") or el.get_attribute("hx-get") or "").split("?")[0]
    htmx = bool(url_htmx)

    def con_recarga(accion):
        if htmx:
            page.wait_for_function("n => { const s = document.querySelector(`[name='${n}']`);"
                                   " return !!(s && s['htmx-internal-data'] && s['htmx-internal-data'].initHash); }", arg=nombre,
                                   timeout=10000)
            with page.expect_response(lambda r: url_htmx in r.url):
                accion()
            page.wait_for_load_state("networkidle")
            A.esperar(500)
        else:
            accion()

    if etiqueta == "select":
        opciones = el.locator("option").evaluate_all("os => os.map(o => [o.value, o.textContent.trim()])")
        elegido = (next((v for v, t in opciones if v == valor), None)
                   or next((v for v, t in opciones if t.startswith(valor)), None)
                   or next((v for v, t in opciones if valor.lower() in t.lower()), None))
        if elegido is None:
            raise AssertionError(f"No hay opción {valor!r} en {nombre}: {opciones}")
        A.apuntar(el, 250)
        if el.input_value() != elegido:
            con_recarga(lambda: el.select_option(elegido, force=True))
        A.esperar(250)
    elif tipo in ("checkbox", "radio"):
        objetivo = el if tipo == "checkbox" else page.locator(f"[name='{nombre}'][value='{valor}']").first
        A.apuntar(objetivo, 250)
        if not objetivo.is_checked():
            con_recarga(lambda: objetivo.check(force=True))
        A.esperar(200)
    elif tipo == "date":
        A.apuntar(el, 250)
        el.fill(valor)
        A.esperar(250)
    elif tipo == "file":
        A.subir(el, DATOS / valor, 400)
    else:
        if not el.is_visible():
            print("AVISO: campo oculto", nombre)
            return
        A.escribir(el, valor)
        A.esperar(120)


def _documentos_registro(A, seccion):
    """Sección 6: cada requisito con su estatus y, si es «Entregado», el archivo de 01_registro/ en el orden de la pantalla."""
    page, nota, resaltar = A.page, A.nota, A.resaltar
    nota("<b>6. Documentación del programa</b>: cada requisito con su estatus; los entregados llevan su archivo "
         "digitalizado de <code>01_registro/</code> y los condicionales que no aplican se marcan «No aplica».", 300, "HU-1.1")
    tabla = page.locator("#tabla-documentos-registro")
    A.apuntar(tabla, 600)
    campos = {c["name"]: c for c in seccion["campos"]}
    lentos = 0
    for c in seccion["campos"]:
        if not c["name"].startswith("doc_estado_"):
            continue
        clave = c["name"].removeprefix("doc_estado_")
        _llenar(A, c)
        archivo = campos.get(f"doc_archivo_{clave}", {}).get("enviar")
        if archivo:
            A.subir(f"[name='doc_archivo_{clave}']", DATOS / archivo, 650 if lentos < 3 else 250)
            lentos += 1
        fecha = campos.get(f"doc_fecha_{clave}", {}).get("enviar")
        if fecha:
            page.fill(f"[name='doc_fecha_{clave}']", fecha)
    A.esperar(500)
    resaltar(tabla, 3000)


# ============================================================================================================================
def _ubicacion_y_envio(A, dia, folio):
    page, nota, resaltar, clic, escribir, esperar = A.page, A.nota, A.resaltar, A.clic, A.escribir, A.esperar

    # ------------------------------------------------------------------ HU-1.2 Requisitos revisados -------------------
    A.tarjeta_hu("HU-1.2")
    A.ir(f"/recepcion/expediente/{folio}/", 500)
    A.responsable("HU-1.2")
    A.pestana("requisitos", 600)
    nota("En <b>Requisitos</b> están los de PS para persona física y Concepto I, cada uno con su numeral: los entregados "
         "con su archivo digitalizado, los que se cumplen con lo capturado y los que no aplican.", 300, "HU-1.2")
    resaltar(page.locator("table").first, 4200)
    nota("Antes de enviarlo a la Dirección falta ubicar el predio y la visita técnica.", 2600, "HU-1.2")

    # ------------------------------------------------------------------ HU-1.3 Ubicación y visita técnica --------------
    A.tarjeta_hu("HU-1.3")
    dia("2026-03-03 10:00")
    A.entrar("del_amecameca", "la Delegación")
    A.responsable("HU-1.3")
    A.abrir_expediente(folio)
    A.pestana("ubicacion", 500)
    page.wait_for_selector("#mapa[data-listo='1']")
    nota("En <b>Ubicación</b> se sube primero el <b>terreno declarado</b> por la persona solicitante "
         "(<code>02_ubicacion/terreno_declarado_tlalmanalco.geojson</code>).", 300, "HU-1.3")
    form_terreno = page.locator("form[action$='/terreno/']")
    A.subir(form_terreno.locator("input[type=file]"), DATOS / "02_ubicacion" / "terreno_declarado_tlalmanalco.geojson", 800)
    clic(form_terreno.locator("button[type=submit]"), 600)
    page.wait_for_selector("#mapa[data-listo='1']")
    esperar(1500)
    resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 2600)
    nota("Se asigna la <b>visita técnica</b> a personal del catálogo de la propia Delegación (PS no admite prestadores con "
         "RFN): Ing. Patricia Hernández Gómez, con fecha y lugar de reunión.", 300, "HU-1.3")
    asignar = page.locator("[data-prueba=form-asignar-visita]")
    A.elegir(asignar.locator("select[name=tecnico]"), "Patricia Hern")
    page.fill("[data-prueba=form-asignar-visita] [name=fecha_programada]", "2026-03-05")
    escribir("[data-prueba=form-asignar-visita] [name=lugar_reunion]", "Plaza principal de San Rafael, Tlalmanalco")
    clic(asignar.locator("button[type=submit]"), 900)
    page.wait_for_selector("#mapa[data-listo='1']")
    esperar(800)
    resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 2600)
    A.bandeja()
    panel = page.locator("[data-prueba=panel-visitas]")
    if panel.count():
        nota("La visita aparece en el panel <b>Visitas técnicas de campo por realizar</b> de la bandeja.", 300, "HU-1.3")
        resaltar(panel, 3000)

    dia("2026-03-05 16:00")
    A.entrar("del_amecameca", "la Delegación, tras la visita")
    A.abrir_expediente(folio)
    A.pestana("ubicacion", 500)
    page.wait_for_selector("#mapa[data-listo='1']")
    nota("Se registra el <b>resultado de la visita</b>: fecha real, «Verificado: coincide», el polígono levantado en campo y "
         "la minuta (<code>03_visita_tecnica/</code>).", 300, "HU-1.3")
    res = page.locator("[data-prueba=form-resultado-visita]")
    page.fill("[data-prueba=form-resultado-visita] [name=fecha_realizada]", "2026-03-05")
    A.elegir(res.locator("select[name=resultado]"), "[Cc]oincide")
    A.subir(res.locator("[name=archivo_poligono]"), DATOS / "03_visita_tecnica" / "poligono_tecnico_coincide_tlalmanalco.geojson")
    A.subir(res.locator("[name=minuta]"), DATOS / "03_visita_tecnica" / "minuta_visita_tecnica_PS.pdf")
    if res.locator("[name=observaciones]").count():
        escribir(res.locator("[name=observaciones]"), "Se delimitó el polígono con la persona solicitante.")
    clic(res.locator("button[type=submit]"), 900)
    page.wait_for_selector("#mapa[data-listo='1']")
    esperar(1800)
    nota("El polígono queda asociado al expediente con su superficie; la tarjeta compara con el terreno declarado "
         "(traslape y diferencia de superficie, umbral 10 %).", 300, "HU-1.3")
    resaltar(page.locator("[data-prueba=poligono-vigente]"), 3000)
    resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 3600)
    nota("El <b>historial</b> conserva el terreno declarado y cada polígono: si cambia de lugar, quedan el anterior y el "
         "nuevo.", 300, "HU-1.3")
    resaltar(page.locator("#historial-poligonos"), 3400)

    # ------------------------------------------------------------------ HU-1.2 Envío a la Dirección -------------------
    A.pestana("requisitos", 500)
    nota("Con los requisitos revisados y la visita verificada, la Delegación <b>envía el expediente digital a la "
         "Dirección</b>.", 300, "HU-1.2")
    resaltar(page.locator("[data-prueba=panel-envio]"), 1800)
    clic(page.locator("[data-prueba=boton-enviar]"), 300)
    page.wait_for_url("**pestana=documentos")
    esperar(800)
    nota("Queda el acuse del envío con su <b>fecha y hora</b>, y el expediente pasa a «En revisión de la Dirección».", 300,
         "HU-1.2")
    resaltar(page.locator("#tabla-acuses"), 2800)
    resaltar(page.locator("[data-prueba=estado]"), 1800)


# ============================================================================================================================
def _validacion(A, dia, folio):
    page, nota, resaltar, clic, escribir, esperar = A.page, A.nota, A.resaltar, A.clic, A.escribir, A.esperar

    A.tarjeta_hu("HU-1.4")
    dia("2026-03-09 10:00")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.responsable("HU-1.4")
    A.abrir_expediente(folio)
    clic(page.locator("a:has-text('Validar expediente')"), 300)
    page.wait_for_url("**/validar/")
    esperar(800)
    nota("La pantalla de validación compara cada requisito con la revisión de la Delegación y con las reglas de PS.", 3200,
         "HU-1.4")
    clave = "PS-REQ-06"
    clic(page.locator(f"input[aria-label='Faltante {clave}']"), 300)
    nota("La copia de la identificación está ilegible: se marca <b>faltante</b> con su <b>observación</b> (obligatoria).",
         300, "HU-1.4")
    escribir(f"input[aria-label='Observación {clave}']", "La copia de la credencial para votar está ilegible; presentar "
             "una copia legible")
    escribir("#observaciones", "Un requisito por corregir")
    clic(page.locator("button:has-text('Emitir aviso de faltantes')"), 300)
    page.wait_for_url("**pestana=validacion")
    esperar(800)
    nota("Se emite el <b>aviso de faltantes con su fecha límite</b> (5 días hábiles) y el aviso <b>incluye la observación</b>.",
         300, "HU-1.4")
    resaltar(page.locator("[data-prueba=fecha-limite]"), 2400)
    resaltar(page.locator("[data-prueba=aviso-faltantes]"), 3200)

    dia("2026-03-10 11:00")
    A.entrar("del_amecameca", "la Delegación")
    A.abrir_expediente(folio)
    A.pestana("validacion", 500)
    nota("La Delegación <b>registra la notificación</b> del aviso a la persona solicitante…", 300, "HU-1.4")
    clic(page.locator("button:has-text('Registrar notificación')"), 900)
    resaltar(page.locator("[data-prueba=aviso-faltantes]"), 2400)
    A.pestana("requisitos", 500)
    nota("…recibe la copia legible (<code>04_PS-REQ-06.pdf</code>) y <b>reenvía a la Dirección</b>.", 300, "HU-1.4")
    fila = page.locator(f"tbody.req-fila[data-clave={clave}]")
    clic(fila.locator("button:has-text('Revisar')"), 500)
    form = fila.locator("form")
    expect(form).to_be_visible()
    form.locator("select[name=estado]").select_option("entregado")
    A.subir(form.locator("input[name=archivo]"), DATOS / "01_registro" / "04_PS-REQ-06.pdf", 500)
    clic(form.locator("button:has-text('Guardar')"), 900)
    expect(page.locator(f"tbody.req-fila[data-clave={clave}] [data-prueba=estado-req]")).to_have_text(re.compile("Entregado"))
    resaltar(page.locator(f"tbody.req-fila[data-clave={clave}]"), 1800)
    clic(page.locator("[data-prueba=boton-enviar]"), 300)
    page.wait_for_url("**pestana=documentos")
    esperar(700)

    dia("2026-03-11 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.abrir_expediente(folio)
    clic(page.locator("a:has-text('Validar expediente')"), 300)
    page.wait_for_url("**/validar/")
    esperar(700)
    nota("Completo: la Dirección <b>valida</b> el expediente.", 1500, "HU-1.4")
    clic(page.locator("button:has-text('Validar expediente')"), 300)
    page.wait_for_url("**pestana=validacion")
    esperar(800)
    nota("Queda <b>validado</b>, con su constancia, y pasa a dictamen.", 300, "HU-1.4")
    resaltar(page.locator("[data-prueba=estado]"), 2400)


# ============================================================================================================================
def _dictamenes(A, dia, folio):
    from pruebas import vista_documentos as vd
    from nucleo.models import Expediente

    page, nota, resaltar, clic, escribir, esperar = A.page, A.nota, A.resaltar, A.clic, A.escribir, A.esperar

    A.tarjeta_hu("HU-2.1")
    A.ir(f"/recepcion/expediente/{folio}/", 400)
    A.responsable("HU-2.1")
    A.pestana("dictamenes", 500)
    clic(page.locator("a:has-text('Elaborar dictamen técnico')"), 300)
    page.wait_for_url("**/dictamen/tecnico/**")
    page.wait_for_selector("#mapa[data-listo='1']")
    esperar(1500)
    nota("El <b>análisis cartográfico</b>: superficie del polígono, rango del concepto (1 a 150 ha), municipio y traslapes.",
         300, "HU-2.1")
    resaltar(page.locator("[data-prueba=traslapes]").locator("xpath=ancestor::table[1]"), 3600)
    nota("La <b>lista de verificación</b> trae los criterios de elegibilidad técnica de PS; se marca cada uno.", 900, "HU-2.1")
    for criterio in page.locator("#tabla-verificacion tr[data-criterio]").all():
        si = criterio.locator("label[for$='-si']")
        if si.count():
            si.scroll_into_view_if_needed()
            si.hover()
            si.click()
            esperar(200)
    for sel in page.locator("select[name^='p-']").all():
        opciones = sel.locator("option").evaluate_all("os => os.map(o => o.value).filter(v => v)")
        if opciones:
            sel.select_option(opciones[-1])
    for num in page.locator("input[type=number][name^='p-']").all():
        num.fill(num.get_attribute("max") or "0")
    poligono = Expediente.objects.get(folio=folio).poligonos.filter(vigente=True).first()
    superficie = round(min(4, float(poligono.superficie_ha)), 2) if poligono else 4
    A.sup = superficie
    clic(page.locator("#id_resultado_0"), 300)
    if page.locator("[name=superficie_factible_ha]").count():
        escribir("[name=superficie_factible_ha]", f"{superficie:.2f}".rstrip("0").rstrip("."), 60)
    escribir("#id_motivo", "Terreno agropecuario apto para plantación forestal comercial maderable; cumple los "
             "criterios de elegibilidad técnica de PS")
    nota(f"Resultado: <b>factible</b> por {superficie:g} ha (no más que el polígono levantado), con su motivo.", 1200, "HU-2.1")
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar dictamen técnico')"), 300)
    page.wait_for_url("**pestana=dictamenes", timeout=90000)
    esperar(700)
    resaltar(page.locator("[data-prueba=resumen-tecnico]"), 2400)
    A.ver(vd.nuevos(antes)[:1], "Dictamen técnico", "El dictamen técnico que expide el sistema como PDF con folio, resultado, "
          "superficie, motivo y firmas; queda adjunto al expediente.")
    nota("El <b>listado preliminar</b> reúne el resultado técnico y jurídico de cada solicitud del programa.", 300, "HU-2.1")
    A.menu("Listado preliminar", 300)
    page.wait_for_url("**/dictamen/listado/**")
    esperar(600)
    sel = page.locator("select[name=ejercicio]")
    if sel.count():
        try:
            A.elegir(sel, "Plantaciones|PS", 300)
            page.wait_for_load_state("networkidle")
        except AssertionError:
            print("AVISO: el listado preliminar no ofrece PS en su filtro")
    resaltar(page.locator("table").first, 3400)

    A.tarjeta_hu("HU-2.2")
    dia("2026-03-12 10:00")
    A.entrar("juridica", "la Unidad Jurídica")
    A.responsable("HU-2.2")
    A.abrir_expediente(folio)
    A.pestana("dictamenes", 400)
    clic(page.locator("a:has-text('Elaborar dictamen jurídico')"), 300)
    page.wait_for_url("**/dictamen/juridico/**")
    esperar(800)
    nota("El <b>cotejo es automático</b>: la persona contra el Listado de Personas Beneficiarias Incumplidas y el predio "
         "contra los predios con procedimiento o sanción.", 300, "HU-2.2")
    resaltar(page.locator("[data-prueba=cotejo]"), 3200)
    nota("Cada documento legal se marca <b>válido</b>, y se revisa la <b>propiedad del predio</b>: escritura a nombre de la "
         "titular, que ampare la superficie, vigente y sin conflicto.", 300, "HU-2.2")
    for radio in page.locator("input[type=radio][name^=doc_][value=si]").all():
        radio.scroll_into_view_if_needed()
        radio.check(force=True)
        esperar(120)
    A.elegir("#id_tipo_documento", "[Ee]scritura", 400)
    escribir("#id_numero_documento", "Escritura pública 18,240")
    page.fill("#id_titular_documento", "")
    escribir("#id_titular_documento", "María Guadalupe Ramírez Flores")
    clic(page.locator("#id_titular_coincide_0"), 200)
    escribir("#id_superficie_documento_ha", "4", 60)
    clic(page.locator("#id_sin_conflicto_0"), 200)
    clic(page.locator("#id_resultado_0"), 300)
    escribir("#id_motivo", "Documentación legal completa y vigente; propiedad acreditada; sin coincidencias en el Listado")
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar dictamen jurídico')"), 300)
    page.wait_for_url("**pestana=dictamenes", timeout=90000)
    esperar(800)
    nota("Dictamen jurídico <b>procedente</b>, con la propiedad acreditada; con los dos dictámenes el expediente queda "
         "«Dictaminada».", 300, "HU-2.2")
    resaltar(page.locator("[data-prueba=resumen-juridico]"), 2400)
    resaltar(page.locator("[data-prueba=estado]"), 1600)
    A.ver(vd.nuevos(antes)[:1], "Dictamen jurídico", "El dictamen jurídico que expide el sistema como PDF, con la propiedad "
          "acreditada, el cotejo, su resultado y firmas.")


# ============================================================================================================================
def _comite(A, dia, folio):
    from pruebas import vista_documentos as vd
    from dictamen.models import SesionComite
    from nucleo.demo import pdf_prueba
    from pruebas.fixtures_m2 import fecha_sesion

    page, nota, resaltar, clic, escribir, esperar = A.page, A.nota, A.resaltar, A.clic, A.escribir, A.esperar

    A.tarjeta_hu("HU-2.3")
    dia("2026-04-13 10:00")
    A.entrar("comite", "la Secretaría Técnica del Comité de Admisión y Seguimiento de PS")
    A.responsable("HU-2.3")
    A.menu("Sesiones del Comité", 300)
    page.wait_for_url("**/dictamen/sesiones/**")
    clic(page.locator("a:has-text('Nueva sesión de aprobación')"), 300)
    page.wait_for_url("**/sesiones/nueva/**")
    nota("Nueva <b>sesión de aprobación</b> del Comité de PS: la convocatoria va con <b>3 días hábiles</b> de anticipación "
         "como mínimo.", 300, "HU-2.3")
    A.elegir("#id_ejercicio", "Plantaciones Sustentables", 500)
    page.wait_for_load_state("networkidle")
    cuando = timezone.localtime(fecha_sesion(4))
    page.fill("#id_fecha_hora", cuando.strftime("%Y-%m-%dT%H:%M"))
    escribir("#id_lugar", "Sala de juntas de PROBOSQUE, Metepec")
    escribir("#id_orden_del_dia", "Lista de asistencia y quórum\nListado preliminar de PS\nAprobación de listados\n"
                                  "Autorización de publicación", 14)
    clic(page.locator("button:has-text('Crear sesión')"), 300)
    expect(page.locator("[data-prueba=estado-sesion]")).to_be_visible()
    esperar(700)
    nota("Se agrega el listado preliminar y se envía la <b>convocatoria</b> con su orden del día.", 300, "HU-2.3")
    listado = A.tmp_path / "listado_preliminar_PS.pdf"
    listado.write_bytes(pdf_prueba("Listado preliminar de solicitudes factibles de Plantaciones Sustentables"))
    escribir("input[name=nombre]", "Listado preliminar de PS")
    A.subir("input[name=archivo]", listado)
    antes = vd.marca()
    clic(page.locator("button:has-text('Agregar documento')"), 600)
    clic(page.locator("button:has-text('Enviar convocatoria')"), 900)
    nota("Convocatoria enviada con sus documentos y la <b>fecha y la hora del envío</b> (acuse).", 300, "HU-2.3")
    resaltar(page.locator("[data-prueba=convocatoria]"), 3000)
    nota("La propuesta ordena las factibles por los criterios de selección y asigna hasta donde alcanza el recurso.", 300,
         "HU-2.3")
    escribir("#id_presupuesto", "2000000", 50)
    clic(page.locator("button:has-text('Generar propuesta')"), 900)
    resaltar(page.locator("[data-listado=beneficiaria]"), 3000)

    sesion = SesionComite.objects.order_by("-pk").first()
    dia(sesion.fecha_hora + timedelta(hours=2))
    A.entrar("comite", "la Secretaría Técnica, el día de la sesión")
    A.ir(f"/dictamen/sesiones/{sesion.pk}/", 700)
    nota("Celebrada la sesión, se registra el <b>acta</b>: quórum, asistentes, votación y la <b>autorización de "
         "publicación</b>.", 300, "HU-2.3")
    clic(page.locator("#id_quorum_verificado"), 200)
    escribir("#id_asistentes", "Presidencia, Secretaría Técnica y Vocales del Comité de PS", 14)
    escribir("#id_votacion", "Aprobado por unanimidad", 20)
    clic(page.locator("#id_autoriza_publicacion"), 300)
    clic(page.locator("button:has-text('Registrar acta')"), 900)
    expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")
    resaltar(page.locator("[data-prueba=acta]"), 3200)
    A.ver([("Listado preliminar (adjunto a la convocatoria)", listado.read_bytes())] + vd.nuevos(antes)[:2],
          "Documentos de la sesión", "El listado que se adjunta a la convocatoria y lo que genera el sistema: la convocatoria "
          "con su acuse y el acta con los listados aprobados.", sup="Sesión de aprobación del Comité de PS")
    ej = sesion.ejercicio_id
    nota("Candidatas y personas beneficiarias se consultan en <b>dos vistas separadas</b>: en candidatas ya no queda ninguna "
         "(la única solicitud se aprobó)…", 300,
         "HU-2.3")
    A.ir(f"/dictamen/candidatos/?ejercicio={ej}", 700)
    resaltar(page.locator("#tabla-candidatos"), 3000)
    nota(f"…y las <b>personas beneficiarias</b>, con su monto y cómo entraron: {folio} queda <b>aprobada</b>.", 300, "HU-2.3")
    A.ir(f"/dictamen/beneficiarios/?ejercicio={ej}", 700)
    resaltar(page.locator("table").first, 3400)


# ============================================================================================================================
def _publicacion_contrato_y_firma(A, dia, folio):
    from pruebas import vista_documentos as vd
    from contrato import contratos
    from nucleo.models import Expediente
    from pruebas.fixtures_m4 import _codigos

    page, nota, resaltar, clic, escribir, esperar = A.page, A.nota, A.resaltar, A.clic, A.escribir, A.esperar

    # ------------------------------------------------------------------ HU-3.1 Publicación y notificación ------------
    A.tarjeta_hu("HU-3.1")
    dia("2026-04-20 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.responsable("HU-3.1")
    nota("En la bandeja, el aviso de <b>listados por publicar</b> que autorizó el Comité.", 300, "HU-3.1")
    resaltar(page.locator("[data-prueba=panel-por-publicar]"), 2400)
    clic(page.locator("[data-prueba=panel-por-publicar] a").first, 300)
    page.wait_for_url("**/contrato/publicacion/**")
    esperar(700)
    resaltar(page.locator("[data-prueba=fecha-convocatoria]"), 2400)
    antes = vd.marca()
    clic(page.locator("button:has-text('Publicar los listados')"), 900)
    expect(page.locator("[data-prueba=publicada]")).to_contain_text("AC-")
    nota("Publicados, con su acuse; se generan los <b>avisos a cada persona</b> (resultado y cita a firma) para que la "
         "Delegación los notifique.", 300, "HU-3.1")
    resaltar(page.locator("[data-prueba=publicada]"), 2400)
    resaltar(page.locator("[data-prueba=avisos-enviados]"), 2800)
    page.context.clear_cookies()
    A.ir("/", 500)
    enlace = page.locator("[data-prueba=enlace-resultados]")
    if enlace.count():
        nota("Cualquier persona consulta los resultados en la <b>página pública</b>, sin iniciar sesión, y busca su folio.",
             300, "HU-3.1")
        clic(enlace, 700)
        clic(page.locator("a:has-text('Ver listados')").first, 800)
        page.fill("#folio", folio)
        clic(page.locator("button:has-text('Buscar')"), 800)
        resaltar(page.locator("tr[data-folio]"), 3000)

    dia("2026-04-21 10:00")
    A.entrar("del_amecameca", "la Delegación")
    A.abrir_expediente(folio)
    nota("La Delegación <b>notifica</b> a la persona su resultado y la <b>cita a firma</b> (5 días hábiles para notificar).",
         300, "HU-3.1")
    A.siguiente_paso("Notificar a la persona beneficiaria")
    page.wait_for_url("**/contrato/notificaciones/**")
    fila = page.locator("tr[data-tipo=resultados]")
    clic(fila.locator("summary"), 400)
    fila.locator("select").select_option("personal")
    escribir(fila.locator("textarea"), "Se notificó en la ventanilla de la Delegación; se cita a firma del contrato.", 14)
    clic(fila.locator("button:has-text('Registrar notificación')"), 900)
    nota("Cada aviso queda con su acuse y la <b>fecha y la hora de envío y de notificación</b>.", 300, "HU-3.1")
    resaltar(page.locator("#mensajes .alert-success"), 2000)
    A.ir(f"/recepcion/expediente/{folio}/?pestana=contrato", 600)
    resaltar(page.locator("[data-prueba=notificaciones-exp]").first, 3200)

    # ------------------------------------------------------------------ HU-3.2 Contrato ------------------------------
    A.tarjeta_hu("HU-3.2")
    dia("2026-04-22 09:30")
    A.entrar("dir_drff", "la Dirección")
    A.responsable("HU-3.2")
    A.abrir_expediente(folio)
    A.siguiente_paso("Elaborar el contrato")
    nota("Sin un <b>modelo de contrato validado</b> por la Unidad Jurídica no se elabora: la Dirección prepara el modelo "
         "del Contrato de Adhesión de PS.", 300, "HU-3.2")
    resaltar(page.locator("[data-prueba=sin-modelo-validado]"), 2600)
    clic(page.locator("[data-prueba=sin-modelo-validado] a:has-text('Modelos de contrato')"), 600)
    page.select_option("#base_ejercicio", label="Plantaciones Sustentables 2026")
    clic(page.locator("button:has-text('Crear plantilla base')"), 900)
    texto = contratos.PLANTILLAS_BASE["contrato_adhesion"].replace(contratos.MARCA_BORRADOR, "").strip()
    page.fill("#id_texto", texto)
    clic(page.locator("button:has-text('Guardar versión nueva')"), 900)
    resaltar(page.locator("[data-prueba=estado-version]"), 2000)

    dia("2026-04-22 12:00")
    A.entrar("juridica", "la Unidad Jurídica")
    nota("La Unidad Jurídica <b>valida el modelo</b>.", 300, "HU-3.2")
    clic(page.locator("[data-prueba=panel-modelos-por-validar] a").first, 700)
    clic(page.locator("#id_decision_0"), 200)
    escribir("#id_observaciones", "Cláusulas conformes con las Reglas de Operación de PS.", 16)
    clic(page.locator("button:has-text('Registrar la revisión')"), 900)
    resaltar(page.locator("[data-prueba=estado-version]"), 2200)

    dia("2026-04-22 16:00")
    A.entrar("dir_drff", "la Dirección")
    A.abrir_expediente(folio)
    A.siguiente_paso("Elaborar el contrato")
    nota("Con el modelo validado, la Dirección <b>elabora el contrato</b> con los datos del expediente y lo <b>envía a la "
         "Delegación</b>.", 300, "HU-3.2")
    antes = vd.marca()
    clic(page.locator("button:has-text('Elaborar el contrato')"), 900)
    expect(page.locator("[data-prueba=estado-contrato]")).to_contain_text("Elaborado")
    clic(page.locator("button:has-text('Enviar a la Delegación')"), 900)
    expect(page.locator("[data-prueba=envio-contrato]")).to_contain_text("AC-")
    resaltar(page.locator("[data-prueba=envio-contrato]"), 2800)
    A.ver(vd.nuevos(antes)[:2], "Contrato de Adhesión", "El contrato que elabora el sistema sobre el modelo validado, con los "
          "datos de la persona beneficiaria, el predio, la superficie y el monto; y el acuse de su envío.", paginas=1)

    # ------------------------------------------------------------------ HU-3.3 Firma ---------------------------------
    A.tarjeta_hu("HU-3.3")
    dia("2026-04-24 11:00")
    A.entrar("del_amecameca", "la Delegación")
    A.responsable("HU-3.3")
    A.abrir_expediente(folio)
    A.siguiente_paso("Registrar la firma del contrato")
    nota("La firma va <b>dentro del plazo</b> (10 días hábiles desde la notificación); al vencer sin firma, se señala para "
         "liberar el recurso.", 300, "HU-3.3")
    resaltar(page.locator("[data-prueba=fechas-firma]"), 3200)
    nota("Se sube el contrato firmado (<code>04_firma/contrato_firmado_PS.pdf</code>) y se <b>verifican las firmas y el "
         "sello</b>.", 300, "HU-3.3")
    if page.locator("#id_firmante_nombre").count():
        escribir("#id_firmante_nombre", "María Guadalupe Ramírez Flores")
    A.subir("#id_archivo", DATOS / "04_firma" / "contrato_firmado_PS.pdf")
    for caja in page.locator("#form-firma input[type=checkbox][id^=id_v_]").all():
        caja.scroll_into_view_if_needed()
        caja.hover()
        caja.check()
        esperar(250)
    antes = vd.marca()
    clic(page.locator("button:has-text('Registrar la firma')"), 900)
    expect(page.locator("[data-prueba=firma-contrato]")).to_contain_text("Contrato firmado")
    nota("<b>Contrato firmado</b> con la fecha y la hora de la firma, en la fecha programada. Con la firma se crea la "
         "cuenta del <b>portal</b> de la persona beneficiaria.", 300, "HU-3.3")
    resaltar(page.locator("[data-prueba=firma-contrato]"), 3600)
    exp = Expediente.objects.get(folio=folio)
    acuse_portal = exp.acuses.filter(tipo="alta_portal").first()
    codigos = _codigos(acuse_portal) if acuse_portal else []
    A.ver(vd.nuevos(antes)[:2], "Acuses de la firma", "El acuse de la firma del contrato y el de alta en el portal, con los "
          "códigos de un solo uso que recibe la persona beneficiaria.", paginas=1)
    return codigos


# ============================================================================================================================
def _vale_y_vivero(A, dia, folio):
    from pruebas import vista_documentos as vd

    page, nota, resaltar, clic, escribir, esperar = A.page, A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    vivero, esp = A.catalogo_planta

    A.tarjeta_hu("HU-3.4")
    dia("2026-04-27 10:00")
    A.entrar("del_amecameca", "la Delegación")
    A.responsable("HU-3.4")
    nota("En la bandeja, el aviso de <b>Vales de Planta por entregar</b>.", 300, "HU-3.4")
    resaltar(page.locator("[data-prueba=panel-vales-por-entregar]"), 2200)
    clic(page.locator(f"[data-prueba=panel-vales-por-entregar] a:has-text('{folio}')"), 800)
    planta = round(1100 * A.sup)
    nota(f"La planta propuesta sale de las reglas: <b>1,100 piezas por hectárea</b> para maderables × {A.sup:g} ha aprobadas "
         f"= <b>{planta:,}</b>.", 300, "HU-3.4")
    resaltar(page.locator("[data-prueba=propuesta-planta]"), 3000)
    A.elegir("#id_vivero", re.escape(vivero.nombre), 400)
    escribir(f"#id_esp_{esp['Pino patula'].pk}", "3000", 60)
    escribir(f"#id_esp_{esp['Oyamel'].pk}", str(planta - 3000), 60)
    antes = vd.marca()
    clic(page.locator("button:has-text('Entregar el vale')"), 900)
    nota("El <b>Vale de Planta</b> queda vigente <b>30 días</b> (8.1.7 e) por especie y cantidad; en PS las reglas no prevén "
         "reposición.", 300, "HU-3.4")
    resaltar(page.locator("[data-prueba=vigencia]"), 3200)
    A.ver(vd.nuevos(antes)[:2], "Vale de Planta", "El vale que genera el sistema, con su folio, las especies y cantidades "
          "autorizadas, el vivero y su vigencia.")

    dia("2026-04-29 09:00")
    A.entrar("vivero", "el personal del vivero")
    nota("El vivero ve el vale <b>por surtir</b>…", 300, "HU-3.4")
    resaltar(page.locator("[data-prueba=panel-vales-por-surtir]"), 2400)
    clic(page.locator("[data-prueba=panel-vales-por-surtir] a:has-text('Abrir la salida de planta')").first, 800)
    folio_vale = re.search(r"VP-PS-2026-\d+", page.locator("body").inner_text()).group(0)
    nota(f"…y lo <b>valida con su folio</b> ({folio_vale}) antes de entregar.", 300, "HU-3.4")
    escribir("#folio", folio_vale, 40)
    clic(page.locator("button:has-text('Validar el vale')"), 900)
    expect(page.locator("#form-salida")).to_be_visible()
    nota("Cada <b>salida</b> lleva especie, cantidad y fecha; primero 3,000 pinos…", 300, "HU-3.4")
    page.select_option("#id_especie", label=str(esp["Pino patula"]))
    escribir("#id_cantidad", "3000", 60)
    clic(page.locator("button:has-text('Registrar la salida')"), 900)
    nota("…y no se entrega más de lo autorizado: 9,999 oyameles se rechazan.", 300, "HU-3.4")
    page.select_option("#id_especie", label=str(esp["Oyamel"]))
    escribir("#id_cantidad", "9999", 60)
    clic(page.locator("button:has-text('Registrar la salida')"), 900)
    resaltar(page.locator(".alert-danger"), 2600)
    page.select_option("#id_especie", label=str(esp["Oyamel"]))
    escribir("#id_cantidad", str(round(1100 * A.sup) - 3000), 60)
    clic(page.locator("button:has-text('Registrar la salida')"), 900)
    nota("Con la salida final, el expediente pasa a <b>«Planta entregada»</b>.", 300, "HU-3.4")
    resaltar(page.locator("[data-prueba=salidas]"), 3400)


# ============================================================================================================================
def _primera_ministracion(A, dia, folio):
    from pruebas import vista_documentos as vd

    page, nota, resaltar, clic, escribir, esperar = A.page, A.nota, A.resaltar, A.clic, A.escribir, A.esperar

    A.tarjeta_hu("HU-5.1")
    dia("2026-05-04 10:00")
    A.entrar("del_amecameca", "la Delegación")
    A.responsable("HU-5.1")
    nota("La Delegación emite el <b>oficio de solicitud de pago</b> y recibe el <b>comprobante de la cuenta bancaria</b> "
         "(PS-REQ-20, <code>complementarios/</code>).", 300, "HU-5.1")
    clic(page.locator(f"[data-prueba=panel-oficios-por-emitir] a:has-text('{folio}')"), 800)
    clic(page.locator("[data-prueba=oficio-pago] button:has-text('Emitir el oficio')"), 900)
    A.subir("#form-comprobante input[type=file]", DATOS / "complementarios" / "comprobante_cuenta_bancaria_PS.pdf")
    clic(page.locator("#form-comprobante button[type=submit]"), 900)
    resaltar(page.locator("[data-prueba=oficio-pago]"), 2200)
    resaltar(page.locator("[data-prueba=comprobante-cuenta]"), 2200)

    dia("2026-05-06 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.abrir_expediente(folio)
    A.siguiente_paso("Solicitar la ministración 1")
    A.m1 = round(A.sup * 10000 * 0.7, 2)
    nota(f"La solicitud de la <b>primera ministración (70 %)</b>: {A.sup:g} ha × $10,000 × 70 % = <b>${A.m1:,.2f}</b>, con "
         "todos sus <b>soportes</b> completos.", 300, "HU-5.1")
    resaltar(page.locator("[data-prueba=soportes-m1]"), 3600)
    antes = vd.marca()
    clic(page.locator("[data-prueba=form-envio-m1] button"), 900)
    nota("Enviada a Administración y Finanzas, con la <b>fecha y la hora del envío</b>.", 300, "HU-5.1")
    resaltar(page.locator("[data-prueba=envio-solicitud]"), 2800)
    A.ver(vd.nuevos(antes)[:2], "Solicitud de pago", "La solicitud de la primera ministración con sus soportes, y su acuse "
          "de envío a Administración y Finanzas.")

    A.tarjeta_hu("HU-5.2")
    dia("2026-05-07 10:00")
    _pagar(A, folio, 1, "SPEI-PS-2026-0001", "2026-05-07")

    dia("2026-05-08 10:00")
    A.entrar("del_amecameca", "la Delegación")
    nota("La Delegación <b>avisa el pago</b> a la persona beneficiaria.", 300, "HU-5.2")
    aviso = page.locator("[data-prueba=panel-notificaciones] li:has-text('Aviso de pago') a")
    if aviso.count():
        clic(aviso, 800)
        fila = page.locator("tr[data-tipo=pago]")
        fila.locator("select").select_option("telefono")
        clic(fila.locator("button:has-text('Registrar notificación')"), 900)
        resaltar(page.locator("#mensajes .alert-success"), 2400)


def _pagar(A, folio, n, referencia, fecha):
    page, nota, resaltar, clic, escribir = A.page, A.nota, A.resaltar, A.clic, A.escribir
    A.entrar("finanzas", "la Dirección de Administración, Finanzas y de Gestión Documental")
    if n == 1:
        A.responsable("HU-5.2")
    A.abrir_expediente(folio)
    A.siguiente_paso(f"Revisar la solicitud de pago de la ministración {n}")
    nota(f"Finanzas revisa la solicitud de la <b>ministración {n}</b> con sus soportes, la <b>acepta</b> y registra el "
         "pago por transferencia.", 300, "HU-5.2")
    clic(page.locator(f"[data-prueba=form-revision-m{n}] button:has-text('Aceptar')"), 900)
    pago = page.locator(f"[data-prueba=form-pago-m{n}]")
    expect(pago).to_be_visible()
    escribir(pago.locator("input[name=referencia]"), referencia, 30)
    pago.locator("input[name=fecha_pago]").fill(fecha)
    clic(pago.locator("button:has-text('Registrar el pago')"), 900)
    expect(page.locator(f"[data-prueba=pago-m{n}]")).to_contain_text("Pagada")
    nota("Cada pago queda asociado a su solicitud, con la <b>fecha del pago</b>.", 300, "HU-5.2")
    resaltar(page.locator(f"[data-prueba=pago-m{n}]"), 3000)


# ============================================================================================================================
def _comprobaciones_y_verificacion(A, dia, folio, codigos):
    from pruebas import vista_documentos as vd
    from nucleo.demo import pdf_prueba
    from nucleo.models import Expediente
    from pruebas.fixtures_m4 import CONTRASENA_PORTAL

    page, nota, resaltar, clic, escribir, esperar = A.page, A.nota, A.resaltar, A.clic, A.escribir, A.esperar
    exp = Expediente.objects.get(folio=folio)
    curp = "RAFM881105MMCLRN04"

    A.tarjeta_hu("HU-4.1")
    dia("2026-09-24 18:00")
    page.context.clear_cookies()
    A.ir("/portal/entrar/", 500)
    A.poner_fecha(timezone.now())
    A.responsable("HU-4.1")
    nota("Concluida la plantación, la persona beneficiaria entra al <b>portal</b> por primera vez con su CURP y el código "
         "de un solo uso de su acuse.", 300, "HU-4.1")
    clic(page.locator("a:has-text('Primer acceso')"), 600)
    escribir("#curp", curp, 30)
    escribir("#codigo", codigos[0] if codigos else "", 50)
    page.fill("#contrasena", CONTRASENA_PORTAL)
    page.fill("#confirmacion", CONTRASENA_PORTAL)
    esperar(600)
    clic(page.locator("button[type=submit]"), 900)
    expect(page.locator("[data-prueba=mis-expedientes]")).to_contain_text(folio)
    resaltar(page.locator("[data-prueba=mis-expedientes]"), 2200)
    clic(page.locator(f"a:has-text('{folio}')"), 800)
    nota("Envía su <b>aviso de término</b> de actividades (antes del último día hábil de septiembre)…", 300, "HU-4.1")
    page.select_option("#form-envio-portal #id_tipo", "aviso_termino")
    page.fill("#form-envio-portal #id_fecha_hecho", "2026-09-23")
    escribir("#form-envio-portal #id_descripcion", "Concluimos la plantación de Pino patula y Oyamel en el predio.", 16)
    antes = vd.marca()
    clic(page.locator("#form-envio-portal button[type=submit]"), 900)
    expect(page.locator(".alert-success")).to_contain_text("Envío registrado")
    nota("Cada envío deja su <b>acuse con la fecha y la hora</b>; PS recibe por el portal el aviso de término, el cambio de "
         "polígono, la justificación de un ajuste y el aviso de caso fortuito.", 300, "HU-4.1")
    resaltar(page.locator("[data-prueba=lista-envios]"), 3000)
    A.ver(vd.nuevos(antes)[:1], "Acuse del aviso de término", "El acuse que genera el sistema al recibir el aviso por el "
          "portal, con la fecha y la hora.")

    dia("2026-10-05 09:00")
    A.entrar("del_amecameca", "la Delegación")
    nota("La Delegación ve en su bandeja lo recibido por el portal y lo <b>revisa</b>.", 300, "HU-4.1")
    resaltar(page.locator("[data-prueba=panel-comprobaciones-por-revisar]"), 2400)
    A.abrir_expediente(folio)
    A.pestana("ejecucion", 600)
    resaltar(page.locator("[data-prueba=comprobaciones]"), 2400)
    boton = page.locator("[data-prueba=comprobaciones] button:has-text('Marcar como revisado')")
    if boton.count():
        clic(boton, 900)
    acta = A.tmp_path / "acta_helada_PS.pdf"
    acta.write_bytes(pdf_prueba("Acta circunstanciada de la helada", exp))
    entrega = page.locator("#form-entrega")
    if entrega.count():
        nota("Una entrega <b>en persona</b> tiene el mismo registro: la persona lleva a la Delegación su escrito de "
             "<b>justificación del ajuste</b> (una helada dañó parte de la plantación) con el acta; queda quién entrega, quién "
             "recibe, fecha, hora y acuse.", 300, "HU-4.1")
        entrega.locator("[name=tipo]").select_option("justificacion_ajuste")
        A.esperar(400)
        if entrega.locator("[name=descripcion]").count():
            escribir(entrega.locator("[name=descripcion]"), "Una helada dañó la plantación en la parte alta del predio.", 16)
        A.subir(entrega.locator("input[type=file]").first, acta)
        escribir(entrega.locator("[name=persona_entrega]"), "María Guadalupe Ramírez Flores", 16)
        clic(entrega.locator("button[type=submit]"), 900)
        resaltar(page.locator("[data-prueba=comprobaciones] tr[data-medio=ventanilla]"), 3200)
    A.tarjeta_hu("HU-4.2")
    dia("2026-10-06 10:00")
    A.ir(f"/recepcion/expediente/{folio}/?pestana=ejecucion", 700)
    A.responsable("HU-4.2")
    satelital = page.locator("[data-prueba=boton-revision-satelital]")
    if satelital.count():
        nota("Antes de ir a campo, una <b>revisión satelital</b> de gabinete compara el polígono con la cobertura del año "
             "(solo informativa).", 300, "HU-4.2")
        clic(satelital, 1500)
        page.wait_for_load_state("networkidle")
        resaltar(page.locator("[data-prueba=tarjeta-revision-satelital]"), 3600)
    nota("Se registra la <b>verificación en campo</b> con el formato de verificación (<code>complementarios/</code>): "
         f"<b>3.6 de {A.sup:g} ha</b> establecidas, sobrevivencia del 85 % y una helada como caso fortuito con su acta.", 300,
         "HU-4.2")
    form = page.locator("#form-verificacion")
    tipo = form.locator("[name=tipo_documento]")
    opciones = tipo.locator("option").evaluate_all("os => os.map(o => [o.value, o.textContent.trim()])")
    elegido = next((v for v, t in opciones if re.search("[Vv]erificaci", t) and v), None) or next(v for v, t in opciones if v)
    tipo.select_option(elegido)
    A.subir(form.locator("[name=archivo]"), DATOS / "complementarios" / "formato_verificacion_campo_PS.pdf")
    form.locator("[name=fecha_visita]").fill("2026-10-05")
    if form.locator("select[name=tecnico]").count():
        try:
            A.elegir(form.locator("select[name=tecnico]"), "Patricia Hern", 300)
        except AssertionError:
            pass
    escribir(form.locator("[name=superficie_verificada]"), "3.6", 70)
    if form.locator("[name=sobrevivencia]").count():
        escribir(form.locator("[name=sobrevivencia]"), "85", 70)
    escribir(form.locator("[name=observaciones]"), "Plantación establecida con Pino patula y Oyamel.", 14)
    form.locator("[name=incidencia_1_tipo]").select_option("caso_fortuito")
    escribir(form.locator("[name=incidencia_1_descripcion]"), "Helada en 0.24 ha de la parte alta del predio.", 14)
    A.subir(form.locator("[name=incidencia_1_archivo]"), acta)
    antes = vd.marca()
    clic(form.locator("button[type=submit]"), 1200)
    expect(page.locator(".alert-success")).to_contain_text("Verificación registrada")
    nota(f"Resultado: superficie verificada y su <b>ajuste del {3.6 / A.sup * 100:.1f} %</b>, <b>dentro del plazo</b> del programa (30 días hábiles "
         "después del último día hábil de septiembre); la incidencia con su tipo y su documento.", 300, "HU-4.2")
    resaltar(page.locator("[data-prueba=verificacion]"), 4600)
    A.ver([("Formato de verificación en campo", (DATOS / "complementarios" / "formato_verificacion_campo_PS.pdf").read_bytes())]
          + vd.nuevos(antes)[:1], "Verificación en campo", "El formato de verificación que entrega la Delegación y el acuse "
          "que genera el sistema con la superficie verificada, el ajuste y la incidencia.", sup="Documentos de la verificación")

    dia("2026-10-08 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.abrir_expediente(folio)
    A.siguiente_paso("Solicitar la ministración 2")
    nota(f"La <b>segunda ministración</b> es proporcional a lo verificado: 3.6 ha × $10,000 − ${A.m1:,.2f} ya pagados = "
         f"<b>${36000 - A.m1:,.2f}</b>, con la verificación como soporte.", 300, "HU-5.1")
    resaltar(page.locator("[data-prueba=solicitud-m2]"), 4200)
    clic(page.locator("[data-prueba=form-envio-m2] button"), 900)
    expect(page.locator("[data-prueba=solicitud-m2] [data-prueba=estado-solicitud]")).to_contain_text("Enviada")
    resaltar(page.locator("[data-prueba=solicitud-m2]"), 2400)
    dia("2026-10-09 10:00")
    _pagar(A, folio, 2, "SPEI-PS-2026-0002", "2026-10-09")


# ============================================================================================================================
def _cierre(A, dia, folio, codigos):
    from pruebas import vista_documentos as vd
    from nucleo.models import Expediente
    from pruebas.e2e.test_recorrido_hu_2_4 import _sesion

    page, nota, resaltar, clic, escribir, esperar = A.page, A.nota, A.resaltar, A.clic, A.escribir, A.esperar

    A.tarjeta_hu("HU-6.3")
    dia("2026-11-25 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.responsable("HU-6.3")
    A.abrir_expediente(folio)
    A.pestana("seguimiento", 600)
    nota("Los <b>resultados finales</b> del expediente: aprobado, verificado y pagado coinciden.", 300, "HU-6.3")
    resaltar(page.locator("[data-prueba=resultados-expediente]"), 3800)
    clic(page.locator("[data-prueba=cerrar-expediente]"), 900)
    resaltar(page.locator("[data-prueba=expediente-cerrado]"), 2400)

    dia("2026-11-26 10:00")
    A.entrar("dir_drff", "la Dirección")
    A.menu("Cierre del ejercicio", 800)
    clic(page.locator("[data-programa=PS] a.btn"), 900)
    nota("El <b>cierre del ejercicio</b> de PS: una fila por persona beneficiaria con aprobado, verificado y pagado.", 300,
         "HU-6.3")
    resaltar(page.locator(f"tr[data-folio='{folio}']"), 3200)
    antes = vd.marca()
    nota("Se <b>publica el padrón</b> de personas beneficiarias…", 300, "HU-6.3")
    clic(page.locator("[data-prueba=publicar-padron]"), 900)
    resaltar(page.locator("[data-prueba=padron-publicado]"), 2400)
    dia("2026-11-27 10:00")
    page.reload()
    page.wait_for_load_state("networkidle")
    A.poner_fecha(timezone.now())
    nota("…y se <b>envía el informe anual</b> al Comité, con la fecha y la hora.", 300, "HU-6.3")
    clic(page.locator("[data-prueba=enviar-informe]"), 900)
    resaltar(page.locator("[data-prueba=informe-enviado]"), 3000)
    A.ver(vd.nuevos(antes)[:3], "Padrón e informe anual", "Lo que genera el sistema al cerrar: el acuse de la publicación del "
          "padrón y el informe anual que se envía al Comité.")
    _sesion(A.usuarios, Expediente.objects.get(folio=folio).ejercicio)   # sesión de seguimiento convocada para presentarlo

    dia("2026-11-30 10:00")
    A.entrar("comite", "la Secretaría Técnica del Comité")
    nota("La Secretaría Técnica <b>registra la recepción</b> del informe en la sesión de seguimiento.", 300, "HU-6.3")
    clic(page.locator("[data-prueba=panel-informes-por-recibir] a").first, 800)
    page.select_option("[data-prueba=form-recepcion] #id_sesion", index=1)
    escribir("[data-prueba=form-recepcion] #id_observaciones", "Se presenta en la sesión de seguimiento.", 16)
    clic(page.locator("[data-prueba=form-recepcion] button[type=submit]"), 900)
    resaltar(page.locator("[data-prueba=informe-recepcion]"), 2600)
    resaltar(page.locator("[data-prueba=estado-cierre]"), 2000)

    page.context.clear_cookies()
    A.ir("/padron/", 600)
    nota("Cualquier persona consulta el <b>padrón</b> sin iniciar sesión; nunca muestra CURP, domicilio ni cuentas.", 300,
         "HU-6.3")
    clic(page.locator("text=Ver el padrón").first, 900)
    resaltar(page.locator(f"[data-prueba=padron-filas] tr[data-folio='{folio}']"), 3400)
    if len(codigos) > 1:
        A.ir("/portal/consulta/", 500)
        nota("Y la persona consulta su expediente con su folio y su código de consulta: <b>ejercicio cerrado</b>.", 300,
             "HU-6.3")
        escribir("#folio", folio, 30)
        escribir("#codigo", codigos[1], 50)
        clic(page.locator("button[type=submit]"), 900)
        resaltar(page.locator("[data-prueba=estado-portal]"), 2600)

    A.marca("Bitácora y trazabilidad", "Todas las unidades", "Joshua")
    A.entrar("dir_drff", "la Dirección")
    A.ir(f"/recepcion/expediente/{folio}/", 500)
    A.pestana("bitacora", 600)
    nota("La <b>bitácora</b> cuenta toda la historia de la solicitud: cada estado, con la unidad, la fecha y la hora.", 300)
    resaltar(page.locator("#tabla-bitacora"), 4600)
    page.mouse.wheel(0, 1600)
    esperar(2200)
    A.pestana("trazabilidad", 600)
    nota("Y la <b>trazabilidad</b> (criterio de todas las historias): quién hizo cada cambio, con fecha, hora y los valores "
         "anteriores y nuevos.", 300)
    resaltar(page.locator("#tabla-trazabilidad"), 4600)

    A.marca("Resumen")
    A.tarjeta("<div class='cuerpo'><table>"
              "<tr><th>Fecha (2026)</th><th>Paso</th></tr>"
              "<tr><td>2 de marzo</td><td>Registro con e.firma y acuse (HU-1.1)</td></tr>"
              "<tr><td>3 a 11 de marzo</td><td>Visita técnica, envío, aviso de faltantes y validación (HU-1.2 a 1.4)</td></tr>"
              "<tr><td>11 y 12 de marzo</td><td>Dictámenes técnico y jurídico (HU-2.1 y 2.2)</td></tr>"
              "<tr><td>13 a 17 de abril</td><td>Convocatoria, sesión y acta del Comité (HU-2.3)</td></tr>"
              "<tr><td>20 a 24 de abril</td><td>Publicación, notificación, contrato y firma (HU-3.1 a 3.3)</td></tr>"
              "<tr><td>27 y 29 de abril</td><td>Vale de Planta y salida del vivero (HU-3.4)</td></tr>"
              f"<tr><td>4 a 8 de mayo</td><td>Primera ministración: ${A.m1:,.2f} (HU-5.1 y 5.2)</td></tr>"
              f"<tr><td>24 sep. a 9 oct.</td><td>Comprobaciones, verificación y segunda ministración: ${36000 - A.m1:,.2f} (HU-4.1, 4.2, "
              "5.1 y 5.2)</td></tr>"
              "<tr><td>25 a 30 de noviembre</td><td>Cierre, padrón e informe anual (HU-6.3)</td></tr>"
              "</table></div><div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span>"
              "<span>Datos de prueba ficticios · prototipo</span></div>", 12000,
              titulo="De la ventanilla al cierre: Plantaciones Sustentables")
