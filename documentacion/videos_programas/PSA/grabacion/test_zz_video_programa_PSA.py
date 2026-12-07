"""Graba el video del programa PSAHEM (clave PSA) con todo su trámite (no es una prueba del proyecto; se copia a
pruebas/e2e/ solo para grabar y se borra después).

Una sola solicitud de PSAHEM recorre todas las etapas que aplican al programa, del registro en la ventanilla de la
Delegación Valle de Bravo al cierre del ejercicio: registro con e.firma y requisitos, ubicación y visita técnica,
validación, dictámenes técnico (con los puntos de priorización) y jurídico, sesión de aprobación del Comité Técnico del
FIPASAHEM, publicación y notificación, contrato y su firma con e.firma, las dos ministraciones pagadas con cheque por la
Fiduciaria (cada una con la instrucción de pago del Comité), el Informe Final, la revisión satelital y la verificación en
campo, el cierre del ejercicio con el padrón y el informe anual, y la bitácora y la trazabilidad.

Los datos y los archivos son los de ``datos_prueba_programas/PSA/`` (``datos_captura.json`` y las carpetas numeradas de
su guía de llenado), llenados en pantalla en el orden de la guía. Cada paso ocurre en su fecha del calendario del
programa con el reloj simulado (``nucleo.reloj``): recepción en marzo, dictamen en abril, Comité en julio, verificación
en octubre y cierre en noviembre de 2026.

La e.firma de prueba de ``datos_prueba_programas/firma_electronica/`` es de la ventanilla de Amecameca y se emitió con
la fecha real; para la ventanilla de Valle de Bravo y el presidente del comisariado, el guion emite al empezar un par
X.509 de prueba con su RFC o CURP, vigente en 2026, con una Autoridad Certificadora de prueba que agrega a las de
confianza solo durante la grabación (el sistema valida la firma igual que con cualquier otra AC).

Lleva subtítulos, cursor visible, resaltado de lo que se explica y una tarjeta por historia de usuario con su texto y
sus criterios (de especificacion/modelo.json), la unidad que la opera y su responsable de desarrollo.

Variables: RAPIDO=1 acorta las esperas, no graba y toma una captura de cada resaltado; HASTA=<etapa> se detiene después
de esa etapa (para revisar el recorrido por partes).
"""
import html
import json
import os
import re
import shutil
import time
from datetime import date, datetime, timedelta, timezone as dt_timezone
from pathlib import Path

import pytest
from playwright.sync_api import expect

pytestmark = [pytest.mark.navegador, pytest.mark.timeout(5400)]

APP = Path(__file__).resolve().parents[2]
SALIDA = Path("/video/salida")
DATOS = Path("/datos/PSA")
ANCHO, ALTO = 1280, 720
VERDE = "#1e4d2b"
RAPIDO = os.environ.get("RAPIDO") == "1"
HASTA = os.environ.get("HASTA", "")
CONTRASENA_EFIRMA = "Probosque2026"

ESPEC = json.loads((APP / "especificacion" / "modelo.json").read_text(encoding="utf-8"))
MODELO = {h["id"]: h for h in ESPEC["historias"]}
CAPTURA = json.loads((DATOS / "datos_captura.json").read_text(encoding="utf-8"))
MODULOS = {"1": "Módulo 1 · Recepción y expediente", "2": "Módulo 2 · Dictamen y Comité",
           "3": "Módulo 3 · Publicación y contrato", "4": "Módulo 4 · Ejecución y verificación", "5": "Módulo 5 · Pagos",
           "6": "Módulo 6 · Seguimiento y cierre"}
# Responsables de desarrollo (índices de los videos de los sprints).
RESPONSABLE = {"HU-1.1": "Omar", "HU-1.2": "Omar", "HU-1.3": "Omar", "HU-1.4": "Omar", "HU-2.1": "Cin", "HU-2.2": "Cin",
               "HU-2.3": "Joshua", "HU-2.4": "Angel", "HU-3.1": "Joshua", "HU-3.2": "Cin", "HU-3.3": "Omar",
               "HU-4.1": "Omar", "HU-4.2": "Omar", "HU-5.1": "Omar", "HU-5.2": "Cin", "HU-5.3": "Cin", "HU-6.3": "Joshua",
               "traza": "Joshua"}
# Unidad de PROBOSQUE (o del FIPASAHEM) que opera cada historia en PSAHEM (Reglas de Operación, numerales 9 y 10.1).
UNIDAD = {
    "HU-1.1": "Delegación Regional Forestal Valle de Bravo (ventanilla)",
    "HU-1.2": "Delegación Regional Forestal Valle de Bravo",
    "HU-1.3": "Delegación Regional Forestal Valle de Bravo (técnico de campo)",
    "HU-1.4": "Dirección de Restauración y Fomento Forestal (área responsable del programa)",
    "HU-2.1": "Dirección de Restauración y Fomento Forestal",
    "HU-2.2": "Unidad Jurídica, de Igualdad de Género y Erradicación de la Violencia",
    "HU-2.3": "Comité Técnico del FIPASAHEM (Secretaría Técnica)",
    "HU-2.4": "Comité Técnico del FIPASAHEM (Secretaría Técnica)",
    "HU-3.1": "Dirección de Restauración y Fomento Forestal y Delegación Valle de Bravo",
    "HU-3.2": "Dirección de Restauración y Fomento Forestal (modelo validado por la Unidad Jurídica)",
    "HU-3.3": "Delegación Regional Forestal Valle de Bravo",
    "HU-4.1": "Persona beneficiaria, en la ventanilla de la Delegación",
    "HU-4.2": "Delegación Regional Forestal Valle de Bravo",
    "HU-5.1": "Dirección de Restauración y Fomento Forestal (con el oficio de la Delegación)",
    "HU-5.2": "Dirección de Administración, Finanzas y de Gestión Documental y Secretaría Técnica del Comité",
    "HU-5.3": "Fiduciaria del FIPASAHEM y Delegación Valle de Bravo",
    "HU-6.3": "Dirección de Restauración y Fomento Forestal y Comité Técnico del FIPASAHEM",
}
PERSONA = "Ejido Monte Alto Valle de Bravo"
PRESIDENTE = ("ERNESTO DOMINGUEZ PERALTA", None, "DOPE760812HMCMRN00")
VENTANILLA = ("ROSA ALBARRAN DIAZ", "ALDR830925EF3", "ALDR830925MMCLBD04")   # del_valle (nucleo.demo.USUARIOS)
ETAPAS = ["apertura", "registro", "ubicacion", "validacion", "dictamenes", "comite", "publicacion", "contrato", "pago_1",
          "ejecucion", "pago_2", "cierre", "trazabilidad", "final"]


INIT = r"""
(() => {
  const css = `#vid-nota{position:fixed;left:50%;transform:translateX(-50%);bottom:16px;width:max-content;max-width:1180px;
    background:rgba(16,36,22,.93);color:#fff;font:600 20px/1.38 'DejaVu Sans',sans-serif;padding:11px 22px;border-radius:10px;
    z-index:2147483646;box-shadow:0 4px 18px rgba(0,0,0,.35);display:none;text-align:left}
    #vid-nota b.hu{background:#f0a020;color:#1b1b1b;border-radius:6px;padding:1px 8px;margin-right:10px;font-size:16px}
    #vid-nota b.fecha{background:#d9ecdc;color:#123;border-radius:6px;padding:1px 8px;margin-right:10px;font-size:16px}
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
        display: flex; justify-content: space-between; gap: 24px; }}
.meta .unidad {{ background: #e4efe6; color: #143d22; border-radius: 8px; padding: 6px 12px; font-weight: bold; }}
.meta .resp {{ background: #fde7b0; color: #4a3000; border-radius: 8px; padding: 6px 12px; white-space: nowrap; }}
table {{ border-collapse: collapse; width: 100%; font-size: 16px; background: #fff; }}
th {{ background: {VERDE}; color: #fff; text-align: left; padding: 6px 10px; }}
td {{ border-bottom: 1px solid #dde3dd; padding: 5px 10px; }}
.chip {{ display: inline-block; padding: 2px 10px; border-radius: 12px; font-size: 15px; font-weight: bold; }}
.si {{ background: #d4ecd9; color: #14532d; }} .no {{ background: #eceae4; color: #555; }}
.grande {{ font-size: 23px; line-height: 1.5; }}
.img {{ position: absolute; top: 92px; left: 0; right: 0; bottom: 66px; display: flex; align-items: center; justify-content: center; }}
.img img {{ max-width: 1180px; max-height: 100%; border: 1px solid #ccd; box-shadow: 0 4px 16px rgba(0,0,0,.18); }}
.pie {{ position: absolute; bottom: 16px; left: 46px; right: 46px; font-size: 18px; text-align: center; color: #222; }}
"""


def e(t):
    return html.escape(str(t))


class Detener(Exception):
    """Fin anticipado del recorrido (HASTA=<etapa>)."""


def _efirmas(carpeta):
    """Emite una AC de prueba y dos pares e.firma (ventanilla de Valle de Bravo y presidente del comisariado) vigentes
    en 2026, y deja la AC junto a la de prueba del proyecto en ``carpeta`` (que será la de AC de confianza)."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    from nucleo.firma_electronica import OID_CURP, OID_RFC

    inicio = datetime(2025, 1, 1, tzinfo=dt_timezone.utc)
    fin = datetime(2030, 12, 31, tzinfo=dt_timezone.utc)
    ac_llave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ac_nombre = x509.Name([x509.NameAttribute(NameOID.COUNTRY_NAME, "MX"),
                           x509.NameAttribute(NameOID.ORGANIZATION_NAME, "PROBOSQUE PRUEBA LOCAL"),
                           x509.NameAttribute(NameOID.COMMON_NAME, "AC DE PRUEBA PROBOSQUE (VIDEO PSA)")])
    ac = (x509.CertificateBuilder().subject_name(ac_nombre).issuer_name(ac_nombre).public_key(ac_llave.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(inicio).not_valid_after(fin)
          .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
          .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False, key_encipherment=False,
                                       data_encipherment=False, key_agreement=False, key_cert_sign=True, crl_sign=True,
                                       encipher_only=False, decipher_only=False), critical=True)
          .sign(ac_llave, hashes.SHA256()))
    carpeta.mkdir(parents=True, exist_ok=True)
    for original in Path("/srv/ac_prueba").glob("*.cer"):
        shutil.copy(original, carpeta / original.name)
    (carpeta / "ac_prueba_video_psa.cer").write_bytes(ac.public_bytes(serialization.Encoding.DER))

    def par(nombre, rfc, curp, serie, archivo):
        llave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        atributos = [x509.NameAttribute(NameOID.COUNTRY_NAME, "MX"),
                     x509.NameAttribute(NameOID.ORGANIZATION_NAME, "PROBOSQUE PRUEBA LOCAL"),
                     x509.NameAttribute(NameOID.COMMON_NAME, nombre)]
        if rfc:
            atributos.append(x509.NameAttribute(OID_RFC, rfc))
        if curp:
            atributos.append(x509.NameAttribute(OID_CURP, curp))
        cert = (x509.CertificateBuilder().subject_name(x509.Name(atributos)).issuer_name(ac.subject)
                .public_key(llave.public_key()).serial_number(int.from_bytes(serie.encode("ascii"), "big"))
                .not_valid_before(inicio).not_valid_after(fin)
                .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=True, key_encipherment=False,
                                             data_encipherment=False, key_agreement=False, key_cert_sign=False,
                                             crl_sign=False, encipher_only=False, decipher_only=False), critical=True)
                .sign(ac_llave, hashes.SHA256()))
        cer = carpeta.parent / f"{archivo}.cer"
        key = carpeta.parent / f"{archivo}.key"
        cer.write_bytes(cert.public_bytes(serialization.Encoding.DER))
        key.write_bytes(llave.private_bytes(serialization.Encoding.DER, serialization.PrivateFormat.PKCS8,
                                            serialization.BestAvailableEncryption(CONTRASENA_EFIRMA.encode())))
        return str(cer), str(key)

    return (par(*VENTANILLA, "00001000000700002031", "certificado_ventanilla_valle_de_bravo"),
            par(*PRESIDENTE, "00001000000700002032", "certificado_presidente_comisariado"))


def test_zz_video_programa_psa(datos_e2e, browser, live_server, contrasena, usuarios, tmp_path, settings):
    from nucleo import reloj

    base = live_server.url
    ventanilla, presidente = _efirmas(tmp_path / "efirma" / "ac")
    settings.EFIRMA_AC_DIR = str(tmp_path / "efirma" / "ac")

    crudo = SALIDA / "crudo"
    shutil.rmtree(crudo, ignore_errors=True)
    opciones = dict(viewport={"width": ANCHO, "height": ALTO}, locale="es-MX", timezone_id="America/Mexico_City")
    if not RAPIDO:
        opciones.update(record_video_dir=str(crudo), record_video_size={"width": ANCHO, "height": ALTO})
    ctx = browser.new_context(**opciones)
    ctx.add_init_script(INIT)
    ctx.add_init_script("try { localStorage.setItem('probosque.avisos-abiertos', '[\"*\"]'); } catch (e) {}")
    page = ctx.new_page()
    page.set_default_timeout(30000)
    expect.set_options(timeout=30000)   # los PDF (WeasyPrint) tardan más con otras grabaciones a la vez
    t0 = time.monotonic()
    marcas = []
    plan = {"ms": 0}
    fotos = {"n": 0}
    estado = {"rel": None, "fecha": "", "pendiente": None}

    # ---- Ayudas de presentación ------------------------------------------------------------------------------------
    def esperar(ms):
        plan["ms"] += ms
        page.wait_for_timeout(ms if not RAPIDO else min(ms, 60))

    def marca(titulo, quien="—", unidad="—"):
        marcas.append((round(time.monotonic() - t0), titulo, quien, round(plan["ms"] / 1000), unidad))

    def nota(texto, ms=3800, hu=None):
        h = (f"<b class='fecha'>{estado['fecha']}</b>" if estado["fecha"] else "") + \
            (f"<b class='hu'>{hu}</b>" if hu else "") + texto
        try:
            page.evaluate("h => window.__nota && window.__nota(h)", h)
        except Exception:
            pass
        if ms:
            esperar(ms)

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
        try:
            loc.first.scroll_into_view_if_needed(timeout=4000)
            loc.first.evaluate("el => { const r = el.getBoundingClientRect(); const meta = Math.max(64, (600 - r.height) / 2);"
                               " if (r.top < 60 || r.bottom > 600) window.scrollBy(0, r.top - meta); }")
            page.wait_for_timeout(150)
            loc.first.evaluate("el => { el.dataset.vidOutline = el.style.outline; el.style.outline = '4px solid #f0a020';"
                               " el.style.outlineOffset = '3px'; }")
        except Exception as ex:
            print("AVISO: no se pudo resaltar", loc, ex)
        if RAPIDO:
            fotos["n"] += 1
            SALIDA.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(SALIDA / f"r_{fotos['n']:03d}.png"))
        esperar(ms)
        try:
            loc.first.evaluate("el => { el.style.outline = el.dataset.vidOutline || ''; }")
        except Exception:
            pass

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
        apuntar(el, 400)
        try:
            el.click(timeout=5000)
        except Exception:
            loc.first.click(force=True)
        esperar(ms)

    def escribir(loc, texto, retardo=26):
        loc = page.locator(loc).first if isinstance(loc, str) else loc.first
        apuntar(loc, 200)
        loc.click(force=True)
        loc.fill("")
        loc.press_sequentially(str(texto), delay=retardo if not RAPIDO else 0)

    def elegir(loc, patron, ms=450):
        loc = page.locator(loc) if isinstance(loc, str) else loc
        apuntar(loc, 250)
        for o in loc.first.locator("option").all():
            if re.search(patron, o.inner_text()):
                loc.first.select_option(o.get_attribute("value"), force=True)
                esperar(ms)
                return o.inner_text()
        raise AssertionError(f"No hay opción {patron} en {loc}")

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

    def tarjeta(cuerpo, ms, sup="PROBOSQUE · PSAHEM 2026", titulo=""):
        page.set_content(f"<!doctype html><html lang='es'><head><meta charset='utf-8'><style>{CSS_TARJETA}</style></head>"
                         f"<body><div class='barra'><div class='sup'>{sup}</div><h1>{titulo}</h1></div>{cuerpo}</body></html>")
        esperar(ms)

    def tarjeta_hu(clave, ms=None):
        h = MODELO[clave]
        marca(f"{clave} · {h['titulo']}", RESPONSABLE[clave], UNIDAD[clave])
        criterios = h["criterios"]
        crit = "".join(f"<li>{e(c)}</li>" for c in criterios)
        cuerpo = (f"<div class='cuerpo'><div class='historia'>{e(h['texto'])}</div>"
                  f"<h2>Criterios de aceptación</h2><ol>{crit}</ol></div>"
                  f"<div class='meta'><span class='unidad'>Unidad que la opera: {e(UNIDAD[clave])}</span>"
                  f"<span class='resp'>Responsable de desarrollo: <b>{RESPONSABLE[clave]}</b> · sprint {h['sprint']}</span></div>")
        tarjeta(cuerpo, ms or 6000 + 2000 * len(criterios), sup=e(MODULOS[clave[3]]), titulo=f"{clave} · {e(h['titulo'])}")

    def volver_a(url):
        page.goto(url)
        page.wait_for_load_state("networkidle")
        esperar(500)

    def ver(docs, titulo, pie, sup="Documento que genera el sistema", ms=7000, paginas=1):
        from pruebas import vista_documentos as vd

        if not docs:
            print("AVISO: no hay documentos para mostrar:", titulo)
            return
        volver = page.url
        tarjeta(vd.tarjeta_html(docs[:3], paginas=paginas) + f"<div class='pie'>{pie}</div>", ms, sup=sup, titulo=titulo)
        volver_a(volver)

    def archivo(ruta):
        return (DATOS / ruta).read_bytes()

    # ---- Ayudas de navegación --------------------------------------------------------------------------------------
    def dia(momento, texto=None):
        """Mueve el reloj simulado al momento dado y lo muestra en los subtítulos. El ``texto`` se dice en la pantalla de
        entrada que sigue (no encima de la tarjeta de historia que puede estar a la vista)."""
        estado["rel"].ir_a(momento)
        m = datetime.fromisoformat(momento)
        estado["fecha"] = m.strftime("%d/%m/%Y")
        estado["pendiente"] = texto

    def entrar(usuario, quien):
        estado["rel"].avanzar(minutes=4)
        page.context.clear_cookies()
        page.goto(f"{base}/entrar/")
        if estado["pendiente"]:
            nota(estado["pendiente"], 2800)
            estado["pendiente"] = None
        nota(f"Entra <b>{quien}</b> (usuario <code>{usuario}</code>).", 1300)
        escribir("#id_username", usuario, 40)
        page.fill("#id_password", contrasena)
        esperar(250)
        clic(page.locator("button[type=submit]"), 300)
        page.wait_for_url("**/bandeja/**")
        esperar(700)

    def salir():
        page.context.clear_cookies()

    def bandeja():
        menu("Bandeja", 300)
        page.wait_for_url("**/bandeja/**")
        esperar(500)

    def abrir(folio, ms=900):
        if "/bandeja/" not in page.url:
            bandeja()
        enlace = page.locator(f"#tabla-bandeja a:has-text('{folio}')")
        if enlace.count():
            resaltar(page.locator("#tabla-bandeja tr", has_text=folio), 1600)
            clic(enlace, 300)
        else:
            print("AVISO: expediente fuera de la bandeja «por atender», se abre directo", folio)
            page.goto(f"{base}/recepcion/expediente/{folio}/")
        page.wait_for_url(f"**/recepcion/expediente/{folio}/**")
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
        resaltar(boton, 1000)
        clic(boton, ms)
        page.wait_for_load_state("networkidle")

    def estado_exp(texto, ms=1800):
        loc = page.locator("[data-prueba=estado]")
        expect(loc).to_contain_text(re.compile(texto))
        resaltar(loc, ms)

    def pdf_prueba(nombre, titulo):
        from nucleo.demo import pdf_prueba as fabricar
        from nucleo.models import Expediente

        ruta = tmp_path / nombre
        ruta.write_bytes(fabricar(titulo, Expediente.objects.filter(predio__nombre="Bosque Hidrológico Monte Alto").first()))
        return str(ruta)

    def fin_de(etapa):
        if HASTA == etapa:
            raise Detener(etapa)

    A = type("A", (), {})()
    A.__dict__.update(dict(page=page, base=base, esperar=esperar, marca=marca, nota=nota, resaltar=resaltar,
                           apuntar=apuntar, clic=clic, escribir=escribir, elegir=elegir, menu=menu, tarjeta=tarjeta,
                           tarjeta_hu=tarjeta_hu, ver=ver, archivo=archivo, dia=dia, entrar=entrar, salir=salir,
                           bandeja=bandeja, abrir=abrir, pestana=pestana, siguiente_paso=siguiente_paso,
                           estado_exp=estado_exp, pdf_prueba=pdf_prueba, usuarios=usuarios, tmp_path=tmp_path,
                           ventanilla=ventanilla, presidente=presidente, volver_a=volver_a, folio=None))
    try:
        with reloj.en("2026-03-02 09:30", tic=0.4) as rel:
            estado["rel"] = rel
            for etapa in ETAPAS:
                globals()["_" + etapa](A)
                fin_de(etapa)
    except Detener:
        pass
    except Exception:
        SALIDA.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SALIDA / "error.png"), full_page=True)
        (SALIDA / "error.html").write_text(page.content(), encoding="utf-8")
        (SALIDA / "marcas_parcial.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
        raise
    video = page.video
    ctx.close()
    SALIDA.mkdir(parents=True, exist_ok=True)
    if video:
        shutil.copy(video.path(), SALIDA / "segmento_00.webm")
    (SALIDA / "marcas_00.json").write_text(json.dumps(marcas, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Duración planeada (s):", round(plan["ms"] / 1000), "· marcas:", marcas)


# ======================================================================================================================
# Etapas
# ======================================================================================================================

def _apertura(A):
    A.marca("Presentación")
    A.tarjeta("<div class='cuerpo grande'><p><b>Pago por Servicios Ambientales Hidrológicos del Estado de México "
              "(PSAHEM) 2026</b></p>"
              "<p>Una solicitud recorre en la plataforma todo su trámite: del registro en la ventanilla de la Delegación al "
              "cierre del ejercicio. Se llena en pantalla con los datos de prueba del programa "
              "(<code>datos_prueba_programas/PSA/</code>), en el orden de su guía de llenado.</p>"
              "<ul style='font-size:20px'><li>Solicitante: <b>Ejido Monte Alto Valle de Bravo</b> (núcleo agrario, "
              "representado por su comisariado).</li>"
              "<li>Predio: <b>Bosque Hidrológico Monte Alto</b>, 50 ha en Cuenca Alta (Prioridad 1), Valle de Bravo.</li>"
              "<li>Apoyo: $3,500 por hectárea, en dos ministraciones (70 % y 30 %) <b>con cheque de la Fiduciaria</b> del "
              "FIPASAHEM.</li></ul>"
              "<p style='color:#555;font-size:19px'>Datos ficticios. Cada paso ocurre en su fecha del calendario 2026 del "
              "programa (la fecha va en los subtítulos).</p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>Prototipo · video por programa</span></div>",
              12000, titulo="PROBOSQUE · PSAHEM, de la solicitud al cierre")
    filas = [("HU-1.1 a HU-1.3", "Registro, revisión y ubicación del predio", UNIDAD["HU-1.1"].split(" (")[0], "Omar"),
             ("HU-1.4", "Validación del expediente", "Dirección de Restauración y Fomento Forestal", "Omar"),
             ("HU-2.1 · HU-2.2", "Dictámenes técnico y jurídico", "Dirección · Unidad Jurídica", "Cin"),
             ("HU-2.3", "Sesión de aprobación", "Comité Técnico del FIPASAHEM", "Joshua"),
             ("HU-3.1", "Publicación y notificaciones", "Dirección y Delegación", "Joshua"),
             ("HU-3.2 · HU-3.3", "Contrato y su firma", "Dirección · Delegación", "Cin · Omar"),
             ("HU-5.1 a HU-5.3", "Solicitud de pago, remisión a la Fiduciaria y cheques", "Dirección, Finanzas, Comité y "
              "Fiduciaria", "Omar · Cin"),
             ("HU-4.1 · HU-4.2", "Informe Final y verificación en campo", "Persona beneficiaria · Delegación", "Omar"),
             ("HU-6.3", "Cierre del ejercicio", "Dirección y Comité", "Joshua")]
    tabla = "".join(f"<tr><td><b>{h}</b></td><td>{n}</td><td>{u}</td><td>{r}</td></tr>" for h, n, u, r in filas)
    A.marca("Historias del recorrido")
    A.tarjeta(f"<div class='cuerpo'><table><tr><th>Historias</th><th>Qué se ve</th><th>Unidad que la opera</th>"
              f"<th>Responsable</th></tr>{tabla}</table>"
              "<p style='font-size:17px;margin-top:12px'>No aplican a PSAHEM: la entrega de planta (HU-3.4, viveros) y la "
              "evaluación de reportes de Guardabosques (HU-4.3). Las sustituciones, incumplimientos y reintegros "
              "(HU-2.4, HU-6.1 y HU-6.2) se atienden solo si ocurre un incidente; esta solicitud no tiene ninguno.</p></div>",
              13000, titulo="Las historias de usuario de este programa")


def _llenar_campo(A, form, c):
    page = A.page
    name, valor = c["name"], c["enviar"]
    loc = form.locator(f"[name='{name}']")
    if not loc.count():
        print("AVISO: campo no encontrado en el registro:", name)
        return
    el = loc.first
    tag = el.evaluate("x => x.tagName.toLowerCase()")
    tipo = (el.get_attribute("type") or "").lower()
    if tag == "select":
        opciones = el.locator("option").evaluate_all("os => os.map(o => [o.value, o.textContent.trim()])")
        v = valor.lower()
        elegido = (next((o for o, t in opciones if o == valor), None)
                   or next((o for o, t in opciones if t.lower().startswith(v)), None)
                   or next((o for o, t in opciones if v in t.lower()), None))
        assert elegido is not None, (name, valor, opciones)
        A.apuntar(el, 250)
        if el.input_value() == elegido:
            A.esperar(250)
            return
        if el.get_attribute("hx-post"):
            page.wait_for_function("n => { const s = document.querySelector(`[name='${n}']`);"
                                   " return !!(s && s['htmx-internal-data'] && s['htmx-internal-data'].initHash); }", arg=name)
            with page.expect_response(lambda r: "/registrar/campos/" in r.url):
                el.select_option(elegido, force=True)
            page.wait_for_load_state("networkidle")
            A.esperar(600)
        else:
            el.select_option(elegido, force=True)
            A.esperar(400)
    elif tipo == "file":
        A.apuntar(el, 250)
        el.set_input_files(str(DATOS / valor))
        A.esperar(450)
    elif tipo == "radio":
        A.clic(form.locator(f"[name='{name}'][value='{valor}']"), 300)
    elif tipo == "checkbox":
        if not el.is_checked():
            A.clic(el, 300)
            if not el.is_checked():
                el.check(force=True)
    elif tipo == "date":
        A.apuntar(el, 250)
        el.fill(valor)
        A.esperar(300)
    else:
        A.escribir(el, valor, 22)


def _registro(A):
    from pruebas import vista_documentos as vd

    page = A.page
    A.dia("2026-03-02 09:40")
    A.tarjeta_hu("HU-1.1")
    A.entrar("del_valle", "la ventanilla de la Delegación Valle de Bravo")
    A.nota("La recepción de solicitudes de PSAHEM corre del 28 de enero al 27 de marzo de 2026. La ventanilla abre "
           "<b>Registrar solicitud</b>.", 300, "HU-1.1")
    A.ver([("Solicitud Única (PSA-REQ-02)", A.archivo("01_registro/01_PSA-REQ-02.pdf")),
           ("Acta de asamblea (PSA-REQ-14)", A.archivo("01_registro/09_PSA-REQ-14.pdf"))],
          "Lo que entrega el ejido en la ventanilla", "Dos de los documentos de prueba de la carpeta 01_registro/: la "
          "Solicitud Única y el acta de asamblea del ejido.", sup="Documentos de prueba", ms=6500)
    A.menu("Registrar solicitud", 900)
    page.wait_for_url("**/recepcion/registrar/")
    page.wait_for_load_state("networkidle")
    form = page.locator("form").filter(has=page.locator("[data-prueba=boton-registrar-solicitud]")).first
    explicacion = {
        "1.": "Programa PSAHEM 2026, <b>núcleo agrario</b> (lo representa su comisariado) y la categoría <b>Cuenca Alta</b>.",
        "2.": "Datos del solicitante (FO-PB-501-A, apartado I): el ejido, su RFC y los tres integrantes del "
              "<b>comisariado</b>; la segunda persona beneficiaria es la Secretaria.",
        "3.": "Registro de información (Anexo 2, FO-PB-502) del presidente del comisariado, con su domicilio y el aviso "
              "de privacidad.",
        "4.": "Datos del predio (apartado II): <b>Bosque Hidrológico Monte Alto</b>, 50 ha en Valle de Bravo; el sistema "
              "confirma que lo atiende esta Delegación.",
        "5.": "Datos propios de PSAHEM (apartado III.a): no recibe fondos concurrentes de PSA-CONAFOR.",
        "6.": "Documentación (apartado IV): cada requisito con su estatus y su archivo, de la carpeta "
              "<code>01_registro/</code>, en el orden de la pantalla.",
    }
    for seccion in CAPTURA["registro"]:
        clave = seccion["seccion"][:2]
        if clave.startswith("7"):
            break
        A.nota(explicacion.get(clave, e(seccion["seccion"])), 300, "HU-1.1")
        for c in seccion["campos"]:
            if c["enviar"] is None:
                continue
            _llenar_campo(A, form, c)
            if c["name"] == "municipio":
                expect(page.locator("#delegacion-municipio")).to_contain_text("lo atiende esta Delegación")
                A.resaltar(page.locator("#delegacion-municipio"), 1800)
        if clave == "6.":
            A.resaltar(page.locator("#tabla-documentos-registro"), 2600)
    A.nota("Declaratoria de no litigio y <b>e.firma</b> de la persona servidora pública que recibe: su certificado "
           "(.cer), su llave privada (.key) y su contraseña.", 300, "HU-1.1")
    _llenar_campo(A, form, {"name": "declaratoria_aceptada", "enviar": "on"})
    A.apuntar(form.locator("[name=firma_cer]"), 200)
    form.locator("[name=firma_cer]").set_input_files(A.ventanilla[0])
    A.esperar(600)
    form.locator("[name=firma_key]").set_input_files(A.ventanilla[1])
    A.esperar(500)
    A.escribir(form.locator("[name=firma_contrasena]"), CONTRASENA_EFIRMA, 40)
    A.resaltar(form.locator("[name=firma_cer]").locator("xpath=ancestor::*[contains(@class,'tarjeta') or "
                                                         "contains(@class,'border')][1]"), 2800)
    antes = vd.marca()
    A.clic(page.locator("[data-prueba=boton-registrar-solicitud]"), 500)
    page.wait_for_url("**/recepcion/expediente/**", timeout=60000)
    page.wait_for_load_state("networkidle")
    A.folio = re.search(r"/expediente/([^/?]+)/", page.url).group(1)
    A.nota(f"Folio único <b>{A.folio}</b>: con la documentación completa se emite el <b>acuse de recepción</b> firmado "
           "con la e.firma de la ventanilla.", 300, "HU-1.1")
    A.estado_exp("Solicitud recibida", 2000)
    A.resaltar(page.locator("[data-prueba=acuse-recepcion]"), 3000)
    A.ver(vd.nuevos(antes)[:2], "Acuse de recepción", f"El acuse que genera el sistema para {A.folio}: datos de la "
          "solicitud, documentos recibidos y la firma electrónica de la ventanilla.", paginas=1)


def _ubicacion(A):
    page = A.page
    folio = A.folio
    A.tarjeta_hu("HU-1.2")
    A.dia("2026-03-02 11:00")
    A.entrar("del_valle", "la Delegación Valle de Bravo")
    A.abrir(folio)
    A.pestana("requisitos")
    A.nota("Cada requisito del programa, del tipo de persona y de la categoría quedó revisado al registrar: "
           "<b>entregado</b> con su archivo o <b>no aplica</b> (comprobante de domicilio y certificado FSC).", 300, "HU-1.2")
    A.resaltar(page.locator("table").first, 3600)
    A.resaltar(page.locator("[data-prueba=panel-envio]"), 2400)
    A.nota("Antes de enviarlo a la Dirección falta la <b>ubicación del predio</b> con la visita técnica de campo.", 2600,
           "HU-1.2")

    A.tarjeta_hu("HU-1.3")
    A.dia("2026-03-04 10:00")
    A.entrar("del_valle", "la Delegación Valle de Bravo")
    A.abrir(folio)
    A.pestana("ubicacion")
    page.wait_for_selector("#mapa[data-listo='1']")
    A.nota("Primero el <b>terreno declarado</b> por el ejido (<code>02_ubicacion/terreno_declarado_valle_de_bravo"
           ".geojson</code>).", 300, "HU-1.3")
    form_t = page.locator("form[action$='/terreno/']")
    A.apuntar(form_t.locator("input[type=file]"), 300)
    form_t.locator("input[type=file]").set_input_files(str(DATOS / "02_ubicacion/terreno_declarado_valle_de_bravo.geojson"))
    A.esperar(700)
    A.clic(form_t.locator("button[type=submit]"), 900)
    page.wait_for_selector("#mapa[data-listo='1']")
    A.resaltar(page.locator("#mapa"), 2600)
    A.nota("Se asigna el <b>técnico del catálogo</b> que hará la visita, con fecha y lugar de reunión.", 300, "HU-1.3")
    fa = page.locator("[data-prueba=form-asignar-visita]")
    A.elegir(fa.locator("[name=tecnico]"), "Verónica Estrada")
    A.apuntar(fa.locator("[name=fecha_programada]"), 200)
    fa.locator("[name=fecha_programada]").fill("2026-03-09")
    A.escribir(fa.locator("[name=lugar_reunion]"), "Casa ejidal de Monte Alto, Avándaro", 22)
    A.clic(fa.locator("button[type=submit]"), 900)
    page.wait_for_load_state("networkidle")
    A.resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 2600)

    A.dia("2026-03-09 16:00", "El día de la visita, el técnico recorre el predio con el comisariado.")
    A.entrar("del_valle", "la Delegación Valle de Bravo")
    A.abrir(folio)
    A.pestana("ubicacion")
    page.wait_for_selector("#mapa[data-listo='1']")
    A.nota("Resultado de la visita: <b>Verificado: coincide</b>, con el polígono levantado en campo y la minuta "
           "(<code>03_visita_tecnica/</code>).", 300, "HU-1.3")
    fr = page.locator("[data-prueba=form-resultado-visita]")
    A.apuntar(fr.locator("[name=fecha_realizada]"), 200)
    fr.locator("[name=fecha_realizada]").fill("2026-03-09")
    A.esperar(300)
    A.elegir(fr.locator("[name=resultado]"), "(?i)coincide")
    A.apuntar(fr.locator("[name=archivo_poligono]"), 200)
    fr.locator("[name=archivo_poligono]").set_input_files(
        str(DATOS / "03_visita_tecnica/poligono_tecnico_coincide_valle_de_bravo.geojson"))
    A.esperar(500)
    fr.locator("[name=minuta]").set_input_files(str(DATOS / "03_visita_tecnica/minuta_visita_tecnica_PSA.pdf"))
    A.esperar(500)
    if fr.locator("[name=observaciones]").count():
        A.escribir(fr.locator("[name=observaciones]"), "Recorrido con el comisariado; linderos confirmados.", 18)
    A.clic(fr.locator("button[type=submit]"), 1000)
    page.wait_for_selector("#mapa[data-listo='1']")
    A.nota("El polígono queda asociado al expediente; la visita muestra el <b>traslape</b> con el terreno declarado y la "
           "<b>diferencia de superficie</b> (umbral 10 %).", 300, "HU-1.3")
    A.resaltar(page.locator("#mapa"), 2600)
    A.resaltar(page.locator("[data-prueba=tarjeta-visita-campo]"), 3600)
    A.resaltar(page.locator("[data-prueba=poligono-vigente]"), 2400)
    A.ver([("Minuta de la visita técnica", A.archivo("03_visita_tecnica/minuta_visita_tecnica_PSA.pdf"))],
          "Minuta de la visita técnica", "Documento de prueba: la minuta de campo firmada por el técnico y el comisariado.",
          sup="Documento de prueba", ms=6000)

    A.dia("2026-03-10 10:00")
    A.pestana("requisitos")
    A.nota("Con requisitos y ubicación completos, la Delegación <b>envía el expediente digital a la Dirección</b> (HU-1.2).",
           300, "HU-1.2")
    boton = page.locator("[data-prueba=boton-enviar]")
    expect(boton).to_be_enabled()
    A.resaltar(boton, 1400)
    A.clic(boton, 900)
    page.wait_for_url("**pestana=documentos**")
    A.estado_exp("En revisión de la Dirección", 1800)
    A.resaltar(page.locator("#tabla-acuses"), 2800)


def _validacion(A):
    page = A.page
    A.tarjeta_hu("HU-1.4")
    A.dia("2026-04-06 10:00", "Cerrada la recepción, la Dirección revisa los expedientes recibidos.")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.abrir(A.folio)
    A.nota("La <b>validación</b> compara cada requisito con las reglas del programa; aquí no hay faltantes que avisar.",
           300, "HU-1.4")
    A.clic(page.locator("a:has-text('Validar expediente')"), 900)
    page.wait_for_url("**/validar/**")
    A.resaltar(page.locator("[data-prueba=consistencia-validacion]"), 2600)
    A.resaltar(page.locator("table").first, 3000)
    A.clic(page.locator("button[value=validar]"), 900)
    page.wait_for_url("**pestana=validacion**")
    A.estado_exp("Validado", 2400)


def _dictamenes(A):
    from pruebas import vista_documentos as vd
    from nucleo.models import Expediente

    page = A.page
    folio = A.folio
    A.tarjeta_hu("HU-2.1")
    A.dia("2026-04-08 10:00")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.abrir(folio)
    A.pestana("dictamenes")
    A.clic(page.locator("a:has-text('Elaborar dictamen técnico')"), 900)
    page.wait_for_url("**/dictamen/tecnico/**")
    page.wait_for_selector("#mapa[data-listo='1']")
    A.nota("El análisis del polígono: superficie, municipio, <b>traslapes</b> con otros expedientes y el resultado de la "
           "visita técnica.", 300, "HU-2.1")
    A.resaltar(page.locator("[data-prueba=analisis]"), 4000)
    A.nota("La <b>lista de verificación</b> con los criterios de las reglas y los <b>puntos de priorización</b> de "
           "PSAHEM, con los que el Comité ordena las solicitudes.", 300, "HU-2.1")
    for fila in page.locator("#tabla-verificacion tr[data-criterio]").all():
        si = fila.locator("label[for$='-si']")
        sel = fila.locator("select[name^=p-]")
        num = fila.locator("input[type=number][name^=p-]")
        if si.count():
            A.clic(si, 120)
        elif sel.count():
            valores = [v for v in sel.locator("option").evaluate_all("os => os.map(o => o.value)") if v]
            if valores:
                A.apuntar(sel, 150)
                sel.select_option(max(valores, key=lambda v: float(v)))
                A.esperar(250)
        elif num.count():
            A.escribir(num, num.get_attribute("max") or "0", 30)
    A.resaltar(page.locator("#tabla-verificacion"), 2600)
    A.clic(page.locator("#id_resultado_0"), 300)
    sup = page.locator("[name=superficie_factible_ha]")
    exp = Expediente.objects.get(folio=folio)
    poligono = exp.poligonos.filter(vigente=True).first()
    if sup.count() and not sup.input_value():
        A.escribir(sup, str(min(50, float(poligono.superficie_ha)) if poligono else 50), 40)
    A.escribir("#id_motivo", "Bosque templado con cobertura arbolada mayor al 50 % en zona de recarga hídrica de Cuenca Alta.",
               14)
    antes = vd.marca()
    A.clic(page.locator("button:has-text('Registrar dictamen técnico')"), 900)
    page.wait_for_url("**pestana=dictamenes**")
    A.nota("Dictamen <b>factible</b>, expedido como PDF con folio y adjunto al expediente.", 300, "HU-2.1")
    A.resaltar(page.locator("[data-prueba=resumen-tecnico]"), 3200)
    A.ver(vd.nuevos(antes)[:1], "Dictamen técnico", "El dictamen técnico que genera el sistema, con la lista de "
          "verificación, los puntos de priorización y la superficie factible.")

    A.tarjeta_hu("HU-2.2")
    A.dia("2026-04-10 10:00")
    A.entrar("juridica", "la Unidad Jurídica")
    A.abrir(folio)
    A.pestana("dictamenes")
    A.clic(page.locator("a:has-text('Elaborar dictamen jurídico')"), 900)
    page.wait_for_url("**/dictamen/juridico/**")
    A.nota("El <b>cotejo</b>: el ejido no está en el Listado de Personas Beneficiarias Incumplidas y el predio no tiene "
           "procedimientos ni sanciones.", 300, "HU-2.2")
    A.resaltar(page.locator("[data-prueba=cotejo]"), 3200)
    A.nota("Se revisa cada documento legal y que la carpeta básica acredite la <b>propiedad</b> del predio a nombre del "
           "ejido.", 300, "HU-2.2")
    for radio in page.locator("input[type=radio][name^=doc_][value=si]").all():
        etiqueta = page.locator(f"label[for='{radio.get_attribute('id')}']")
        if etiqueta.count() and etiqueta.first.is_visible():
            A.clic(etiqueta, 100)
        else:
            radio.check(force=True)
    A.elegir("#id_tipo_documento", "(?i)carpeta|phina|resoluci|agrari|ejid|escritura")
    A.escribir("#id_numero_documento", "Carpeta Básica RAN 15-107-001", 18)
    A.escribir("#id_superficie_documento_ha", "320", 40)
    A.clic(page.locator("#id_titular_coincide_0"), 200)
    A.clic(page.locator("#id_sin_conflicto_0"), 200)
    A.clic(page.locator("#id_resultado_0"), 200)
    A.escribir("#id_motivo", "Propiedad acreditada con la Carpeta Básica; comisariado vigente y sin conflictos.", 14)
    antes = vd.marca()
    A.clic(page.locator("button:has-text('Registrar dictamen jurídico')"), 900)
    page.wait_for_url("**pestana=dictamenes**")
    A.nota("Dictamen <b>procedente</b> con su PDF; con los dos dictámenes la solicitud queda <b>dictaminada</b>.", 300,
           "HU-2.2")
    A.resaltar(page.locator("[data-prueba=resumen-juridico]"), 3000)
    A.estado_exp("Dictaminada", 1600)
    A.ver(vd.nuevos(antes)[:1], "Dictamen jurídico", "El dictamen jurídico que genera el sistema: documentos revisados, "
          "propiedad acreditada y cotejo sin coincidencias.")


def _comite(A):
    from pruebas import vista_documentos as vd

    page = A.page
    folio = A.folio
    A.tarjeta_hu("HU-2.3")
    A.dia("2026-07-01 10:00", "La aprobación de PSAHEM corre del 1 al 31 de julio.")
    A.entrar("comite", "la Secretaría Técnica del Comité Técnico del FIPASAHEM")
    A.menu("Sesiones del Comité", 900)
    A.nota("Nueva <b>sesión de aprobación</b> con 3 días hábiles de anticipación: orden del día y documentos.", 300,
           "HU-2.3")
    A.clic(page.locator("a:has-text('Nueva sesión de aprobación')"), 900)
    page.wait_for_url("**/sesiones/nueva/**")
    if page.locator("#id_ejercicio").count():
        A.elegir("#id_ejercicio", "Servicios Ambientales")
    A.apuntar(page.locator("#id_fecha_hora"), 200)
    page.fill("#id_fecha_hora", "2026-07-07T10:00")
    A.esperar(300)
    A.escribir("#id_lugar", "Sala de juntas del FIPASAHEM, Metepec", 18)
    A.escribir("#id_orden_del_dia", "Quórum\nListado preliminar de PSAHEM\nAprobación de listados\nAutorización de "
               "publicación", 10)
    A.clic(page.locator("button:has-text('Crear sesión')"), 900)
    expect(page.locator("[data-prueba=estado-sesion]")).to_be_visible()
    ruta_sesion = re.search(r"/dictamen/sesiones/\d+/", page.url).group(0)
    A.escribir("input[name=nombre]", "Listado preliminar PSAHEM 2026", 18)
    page.set_input_files("input[name=archivo]", A.pdf_prueba("listado_preliminar.pdf", "Listado preliminar PSAHEM 2026"))
    A.esperar(400)
    A.clic(page.locator("button:has-text('Agregar documento')"), 900)
    A.clic(page.locator("button:has-text('Enviar convocatoria')"), 900)
    expect(page.locator("[data-prueba=convocatoria]")).to_contain_text("Enviada el")
    A.resaltar(page.locator("[data-prueba=convocatoria]"), 3000)
    A.nota("Con el presupuesto disponible se genera la <b>propuesta de listados</b>, ordenada por el <b>puntaje de "
           "selección</b> del dictamen técnico.", 300, "HU-2.3")
    A.escribir("#id_presupuesto", "2500000", 50)
    A.clic(page.locator("button:has-text('Generar propuesta')"), 1000)
    expect(page.locator("[data-listado=beneficiaria]")).to_contain_text(folio)
    A.resaltar(page.locator("[data-listado=beneficiaria]"), 4200)

    A.dia("2026-07-07 12:00", "Celebrada la sesión, la Secretaría Técnica registra el acta.")
    A.entrar("comite", "la Secretaría Técnica del Comité Técnico del FIPASAHEM")
    A.menu("Sesiones del Comité", 700)
    A.clic(page.locator(f"a[href='{ruta_sesion}']"), 900)
    A.nota("El <b>acta</b>: quórum, asistentes, votación, los listados aprobados y la <b>autorización de publicación</b>.",
           300, "HU-2.3")
    A.clic(page.locator("#id_quorum_verificado"), 200)
    A.escribir("#id_asistentes", "Presidencia, Secretaría Técnica y vocales del Comité Técnico del FIPASAHEM", 10)
    A.escribir("#id_votacion", "Aprobado por unanimidad", 18)
    A.clic(page.locator("#id_autoriza_publicacion"), 200)
    antes = vd.marca()
    A.clic(page.locator("button:has-text('Registrar acta')"), 1000)
    expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")
    A.resaltar(page.locator("[data-prueba=acta]"), 3400)
    A.ver(vd.nuevos(antes)[:2], "Acta de la sesión de aprobación", "Lo que genera el sistema al registrar el acta: los "
          "listados aprobados y la autorización de publicación.")
    A.clic(page.locator(f"[data-listado=beneficiaria] a:has-text('{folio}')"), 900)
    page.wait_for_load_state("networkidle")
    A.estado_exp("Aprobada", 2400)


def _publicacion(A):
    page = A.page
    folio = A.folio
    A.tarjeta_hu("HU-3.1")
    A.dia("2026-07-08 10:00")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.nota("Los listados autorizados esperan su <b>publicación</b> en la bandeja de la Dirección.", 300, "HU-3.1")
    A.resaltar(page.locator("[data-prueba=panel-por-publicar]"), 2400)
    A.clic(page.locator("[data-prueba=panel-por-publicar] a").first, 900)
    page.wait_for_url("**/contrato/publicacion/**")
    A.clic(page.locator("button:has-text('Publicar los listados')"), 1000)
    expect(page.locator("[data-prueba=publicada]")).to_contain_text("AC-")
    A.nota("Publicados con su acuse; los avisos a cada persona salen <b>por conducto de la Delegación</b>.", 300, "HU-3.1")
    A.resaltar(page.locator("[data-prueba=publicada]"), 2600)
    A.resaltar(page.locator("[data-prueba=avisos-enviados]"), 2600)
    A.salir()
    A.volver_a(f"{A.base}/")
    if page.locator("[data-prueba=enlace-resultados]").count():
        A.clic(page.locator("[data-prueba=enlace-resultados]"), 900)
    else:
        A.volver_a(f"{A.base}/resultados/")
    A.nota("La página pública de resultados, <b>sin iniciar sesión</b>.", 300, "HU-3.1")
    A.resaltar(page.locator("[data-prueba=indice-publico]"), 2200)
    A.clic(page.locator("a:has-text('Ver listados')").first, 900)
    if page.locator("[data-listado=beneficiaria]").count():
        A.resaltar(page.locator("[data-listado=beneficiaria]"), 2400)
    if page.locator("#folio").count():
        A.escribir("#folio", folio, 30)
        A.clic(page.locator("button:has-text('Buscar')"), 900)
        A.resaltar(page.locator("tr[data-folio]"), 2600)

    A.dia("2026-07-09 10:00")
    A.entrar("del_valle", "la Delegación Valle de Bravo")
    A.abrir(folio)
    A.siguiente_paso("Notificar a la persona beneficiaria")
    page.wait_for_url("**/contrato/notificaciones/**")
    A.nota("La Delegación registra cómo y cuándo <b>notificó</b> al ejido su resultado: desde aquí corren los plazos.",
           300, "HU-3.1")
    fila = page.locator("tr[data-tipo=resultados]")
    if fila.locator("summary").count():
        A.clic(fila.locator("summary"), 400)
    fila.locator("select").first.select_option("personal")
    A.esperar(300)
    A.escribir(fila.locator("textarea"), "Se notificó al presidente del comisariado en la ventanilla de la Delegación.", 12)
    A.clic(fila.locator("button:has-text('Registrar notificación')"), 900)
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Notificación registrada")
    A.resaltar(page.locator("#mensajes .alert-success"), 2400)


def _contrato(A):
    from contrato import contratos
    from pruebas import vista_documentos as vd

    page = A.page
    folio = A.folio
    A.tarjeta_hu("HU-3.2")
    A.dia("2026-07-09 12:00")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.abrir(folio)
    A.siguiente_paso("Elaborar el contrato")
    A.nota("Sin un <b>modelo de contrato validado</b> por la Unidad Jurídica no se elabora ninguno.", 300, "HU-3.2")
    A.resaltar(page.locator("[data-prueba=sin-modelo-validado]"), 2600)
    A.clic(page.locator("[data-prueba=sin-modelo-validado] a:has-text('Modelos de contrato')"), 900)
    A.elegir("#base_ejercicio", "Servicios Ambientales")
    A.clic(page.locator("button:has-text('Crear plantilla base')"), 900)
    expect(page.locator("[data-prueba=estado-version]")).to_contain_text("Por validar")
    A.nota("La Dirección parte de la plantilla del <b>Contrato de Adhesión</b> y guarda su versión.", 300, "HU-3.2")
    texto = page.locator("#id_texto").input_value().replace(contratos.MARCA_BORRADOR, "").strip()
    A.apuntar(page.locator("#id_texto"), 300)
    page.fill("#id_texto", texto)
    A.esperar(500)
    A.clic(page.locator("button:has-text('Guardar versión nueva')"), 900)
    A.resaltar(page.locator("[data-prueba=versiones]"), 2200)

    A.dia("2026-07-09 13:00")
    A.entrar("juridica", "la Unidad Jurídica")
    A.nota("La Unidad Jurídica <b>valida</b> el modelo.", 300, "HU-3.2")
    A.resaltar(page.locator("[data-prueba=panel-modelos-por-validar]"), 2000)
    A.clic(page.locator("[data-prueba=panel-modelos-por-validar] a").first, 900)
    A.clic(page.locator("#id_decision_0"), 300)
    A.escribir("#id_observaciones", "Cláusulas conformes con las Reglas de Operación de PSAHEM.", 14)
    A.clic(page.locator("button:has-text('Registrar la revisión')"), 900)
    expect(page.locator("[data-prueba=estado-version]")).to_contain_text("Validada")
    A.resaltar(page.locator("[data-prueba=estado-version]"), 2000)

    A.dia("2026-07-10 10:00")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.abrir(folio)
    A.siguiente_paso("Elaborar el contrato")
    A.nota("Con el modelo validado se <b>elabora el contrato</b> del ejido y se <b>envía a la Delegación</b>.", 300,
           "HU-3.2")
    antes = vd.marca()
    A.clic(page.locator("button:has-text('Elaborar el contrato')"), 900)
    expect(page.locator("[data-prueba=estado-contrato]")).to_contain_text("Elaborado")
    A.clic(page.locator("button:has-text('Enviar a la Delegación')"), 900)
    expect(page.locator("[data-prueba=envio-contrato]")).to_contain_text("AC-")
    A.resaltar(page.locator("[data-prueba=envio-contrato]"), 2600)
    A.ver(vd.nuevos(antes)[:2], "Contrato de Adhesión", "El contrato que genera el sistema con los datos del ejido, del "
          "predio y del monto, y el acuse del envío a la Delegación.", paginas=1)

    A.tarjeta_hu("HU-3.3")
    A.dia("2026-07-14 11:00", "El contrato se firma dentro de los 10 días hábiles posteriores a la publicación.")
    A.entrar("del_valle", "la Delegación Valle de Bravo")
    A.abrir(folio)
    A.siguiente_paso("Registrar la firma del contrato")
    A.nota("La firma con su <b>fecha y el plazo</b>; el presidente del comisariado firma con su <b>e.firma</b>.", 300,
           "HU-3.3")
    A.resaltar(page.locator("[data-prueba=fechas-firma]"), 2600)
    form = page.locator("#form-firma")
    radios = form.locator("input[name=firmante]")
    for i in range(radios.count()):
        r = radios.nth(i)
        etiqueta = page.locator(f"label[for='{r.get_attribute('id')}']").inner_text()
        if re.search("(?i)comisariado|presidente|representante", etiqueta):
            A.clic(r, 300)
            break
    nombre = form.locator("[name=firmante_nombre]")
    if nombre.count() and not nombre.input_value():
        A.escribir(nombre, "Ernesto Domínguez Peralta", 22)
    tipos = form.locator("input[name=tipo_firma]")
    for i in range(tipos.count()):
        r = tipos.nth(i)
        etiqueta = page.locator(f"label[for='{r.get_attribute('id')}']").inner_text()
        if re.search("(?i)e\\.?firma|electr", etiqueta):
            A.clic(r, 300)
            break
    A.apuntar(form.locator("[name=archivo]"), 200)
    form.locator("[name=archivo]").set_input_files(str(DATOS / "complementarios/contrato_firmado_PSAHEM.pdf"))
    A.esperar(500)
    A.resaltar(page.locator("[data-prueba=firmante-esperado]"), 2600)
    form.locator("[name=certificado_efirma]").set_input_files(A.presidente[0])
    A.esperar(400)
    form.locator("[name=llave_efirma]").set_input_files(A.presidente[1])
    A.esperar(400)
    A.escribir(form.locator("[name=contrasena_efirma]"), CONTRASENA_EFIRMA, 40)
    A.nota("Se <b>verifican las firmas y el sello</b> del contrato firmado: sin esto no se recibe.", 300, "HU-3.3")
    for caja in form.locator("input[type=checkbox][id^=id_v_]").all():
        A.clic(caja, 150)
    A.clic(page.locator("button:has-text('Registrar la firma')"), 1000)
    expect(page.locator("[data-prueba=firma-contrato]")).to_contain_text("Contrato firmado")
    A.nota("Contrato firmado en plazo, con la serie del certificado y la AC que lo emitió.", 300, "HU-3.3")
    A.resaltar(page.locator("[data-prueba=firma-contrato]"), 4000)
    A.estado_exp("Contrato firmado", 1800)
    A.ver([("Contrato firmado", A.archivo("complementarios/contrato_firmado_PSAHEM.pdf"))], "El contrato firmado que se sube",
          "Documento de prueba de complementarios/: el Contrato de Adhesión con las firmas del comisariado y el sello.",
          sup="Documento de prueba", ms=6000)


def _pagar_ministracion(A, n, fechas, primera):
    """Instrucción del Comité, solicitud de la Dirección, revisión de Finanzas, remisión a la Fiduciaria, cheque y
    entrega. ``fechas``: instrucción, solicitud, revisión, remisión, cheque, entrega, cobro."""
    from pruebas import vista_documentos as vd

    page = A.page
    folio = A.folio
    hu = (lambda c: c) if primera else (lambda c: None)
    # -- Instrucción de pago del Comité (sesión de seguimiento) --
    A.dia(fechas[0])
    A.entrar("comite", "la Secretaría Técnica del Comité Técnico del FIPASAHEM")
    if primera:
        A.marca("Instrucción de pago del Comité (sesión de seguimiento)", RESPONSABLE["HU-2.4"], UNIDAD["HU-2.4"])
        A.nota("En PSAHEM cada pago lo <b>instruye el Comité</b> a la Fiduciaria en una <b>sesión de seguimiento</b> "
               f"(módulo de HU-2.4, responsable {RESPONSABLE['HU-2.4']}).", 300)
    else:
        A.nota("Para la segunda ministración, el Comité vuelve a <b>instruir el pago</b> en una sesión de seguimiento.", 300)
    A.menu("Sesiones del Comité", 900)
    A.clic(page.locator("a:has-text('Nueva sesión de seguimiento')"), 900)
    page.wait_for_url("**/sesiones/nueva/**")
    if page.locator("#id_ejercicio").count():
        A.elegir("#id_ejercicio", "Servicios Ambientales")
    fecha_sesion = (date.fromisoformat(fechas[0][:10]) + timedelta(days=6)).isoformat()
    A.apuntar(page.locator("#id_fecha_hora"), 200)
    page.fill("#id_fecha_hora", f"{fecha_sesion}T10:00")
    A.escribir("#id_lugar", "Sala de juntas del FIPASAHEM, Metepec", 12)
    A.escribir("#id_orden_del_dia", f"Quórum\nInstrucción de pago de la ministración {n}", 10)
    A.clic(page.locator("button:has-text('Crear sesión')"), 900)
    expect(page.locator("[data-prueba=estado-sesion]")).to_be_visible()
    page.fill("input[name=nombre]", f"Solicitudes de pago de la ministración {n}")
    page.set_input_files("input[name=archivo]", A.pdf_prueba(f"pagos_m{n}.pdf", f"Solicitudes de pago · ministración {n}"))
    A.clic(page.locator("button:has-text('Agregar documento')"), 700)
    A.clic(page.locator("button:has-text('Enviar convocatoria')"), 800)
    A.elegir("#id_tipo", "Instrucción de pago")
    A.escribir("#id_descripcion", f"Instruir a la Fiduciaria el pago de la ministración {n} "
               f"({'70' if n == 1 else '30'} %) del Ejido Monte Alto.", 8)
    A.elegir("#id_expedientes", re.escape(folio))
    A.escribir("#id_ministracion", str(n), 40)
    A.clic(page.locator("button:has-text('Registrar acuerdo')"), 900)
    expect(page.locator("#tabla-acuerdos")).to_contain_text(f"Ministración {n}")
    A.resaltar(page.locator("#tabla-acuerdos"), 3000)

    # -- Solicitud de la Dirección (HU-5.1) --
    if primera:
        A.tarjeta_hu("HU-5.1")
    A.dia(fechas[1])
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.abrir(folio)
    A.siguiente_paso(f"Solicitar la ministración {n}")
    A.nota(f"La solicitud de la ministración {n} reúne <b>todos sus soportes</b>: contrato firmado, oficio de la "
           "Delegación, instrucción del Comité" + (" y verificación en campo." if n == 2 else "."), 300, hu("HU-5.1"))
    soportes = page.locator(f"[data-prueba=soportes-m{n}]")
    if not soportes.count():
        soportes = page.locator(f"[data-prueba=solicitud-m{n}]")
    expect(soportes.locator(".badge.text-bg-danger")).to_have_count(0)
    A.resaltar(soportes, 4000)
    antes = vd.marca()
    A.clic(page.locator(f"[data-prueba=form-envio-m{n}] button"), 900)
    A.nota("Enviada a <b>Administración y Finanzas</b> con su fecha y hora.", 300, hu("HU-5.1"))
    A.resaltar(page.locator(f"[data-prueba=solicitud-m{n}]"), 2600)
    if primera:
        A.ver(vd.nuevos(antes)[:2], "Solicitud de pago de la ministración 1", "Lo que genera el sistema al enviar la "
              "solicitud: el acuse con sus soportes.")

    # -- Revisión de Finanzas y remisión de la Secretaría Técnica (HU-5.2) --
    if primera:
        A.tarjeta_hu("HU-5.2")
    A.dia(fechas[2])
    A.entrar("finanzas", "Administración y Finanzas")
    A.abrir(folio)
    A.siguiente_paso(f"Revisar la solicitud de pago de la ministración {n}")
    A.nota("Finanzas revisa y <b>acepta</b> la solicitud; en PSAHEM no paga por depósito: lo hace la Fiduciaria con "
           "<b>cheque</b>.", 300, hu("HU-5.2"))
    A.clic(page.locator(f"[data-prueba=form-revision-m{n}] button:has-text('Aceptar')"), 900)
    expect(page.locator(f"[data-prueba=revision-m{n}]")).to_contain_text("Aceptada")
    A.resaltar(page.locator(f"[data-prueba=revision-m{n}]"), 2400)
    A.dia(fechas[3])
    A.entrar("comite", "la Secretaría Técnica del Comité Técnico del FIPASAHEM")
    A.abrir(folio)
    A.siguiente_paso("Solicitar el pago a la Fiduciaria")
    A.nota("La Secretaría Técnica <b>remite el pago a la Fiduciaria</b> dentro de sus 5 días hábiles; queda la fecha de "
           "remisión.", 300, hu("HU-5.2"))
    A.resaltar(page.locator("[data-prueba=plazo-remision]"), 2200)
    A.escribir("#id_oficio", f"ST-FIPASAHEM/{n:03d}/2026", 30)
    A.clic(page.locator(f"[data-prueba=form-remision-m{n}] button:has-text('Solicitar el pago')"), 900)
    expect(page.locator(f"[data-prueba=remision-m{n}]")).to_contain_text("en plazo")
    A.resaltar(page.locator(f"[data-prueba=remision-m{n}]"), 2600)

    # -- Cheque de la Fiduciaria y entrega de la Delegación (HU-5.3) --
    if primera:
        A.tarjeta_hu("HU-5.3")
    A.dia(fechas[4])
    A.entrar("fiduciaria", "la Fiduciaria del FIPASAHEM")
    A.abrir(folio)
    A.siguiente_paso("Emitir el cheque")
    A.nota("La Fiduciaria <b>emite el cheque</b> de la ministración a nombre de la persona beneficiaria…", 300, hu("HU-5.3"))
    A.escribir("#id_numero", f"CHQ-FIPASAHEM-{n:04d}", 30)
    A.apuntar(page.locator("#id_fecha_emision"), 200)
    page.fill("#id_fecha_emision", fechas[4][:10])
    A.clic(page.locator(f"[data-prueba=form-emision-m{n}] button:has-text('Emitir el cheque')"), 900)
    expect(page.locator(f"[data-prueba=cheque-m{n}]")).to_contain_text(f"CHQ-FIPASAHEM-{n:04d}")
    A.resaltar(page.locator(f"[data-prueba=cheque-m{n}]"), 2600)
    A.nota("…y lo <b>envía a la Delegación</b>, con la fecha y la hora del envío.", 300, hu("HU-5.3"))
    A.clic(page.locator("button:has-text('Enviar el cheque a la Delegación')"), 900)
    expect(page.locator("[data-prueba=envio-cheque]").last).to_contain_text("Enviado a")
    A.resaltar(page.locator("[data-prueba=envio-cheque]").last, 2400)

    A.dia(fechas[5])
    A.entrar("del_valle", "la Delegación Valle de Bravo")
    A.abrir(folio)
    A.siguiente_paso("Registrar la entrega del cheque")
    A.nota("La Delegación <b>entrega el cheque</b> al presidente del comisariado: desde hoy tiene 3 meses para cobrarlo.",
           300, hu("HU-5.3"))
    A.escribir("#id_recibe_nombre", "Ernesto Domínguez Peralta (presidente del comisariado)", 14)
    A.clic(page.locator(f"[data-prueba=form-entrega-m{n}] button:has-text('Registrar la entrega')"), 900)
    expect(page.locator("[data-prueba=entrega-cheque]").last).to_contain_text("Entregado el")
    A.resaltar(page.locator("[data-prueba=entrega-cheque]").last, 2200)
    A.resaltar(page.locator("[data-prueba=cobro-cheque]").last, 2600)

    A.dia(fechas[6])
    A.entrar("del_valle", "la Delegación Valle de Bravo")
    A.abrir(folio)
    A.pestana("pagos")
    forma = page.locator(f"[data-prueba=form-cobro-m{n}]")
    if forma.count():
        A.nota("Cobrado el cheque, se registra la <b>fecha del cobro</b>.", 300, hu("HU-5.3"))
        A.apuntar(forma.locator("input").last, 200)
        forma.locator("input[type=date]").fill(fechas[6][:10])
        A.clic(forma.locator("button:has-text('Registrar que fue cobrado')"), 900)
        A.resaltar(page.locator("[data-prueba=cobro-cheque]").last, 2600)
    else:
        print("AVISO: no apareció el formulario de cobro de la ministración", n)
    A.estado_exp(".", 1800)


def _pago_1(A):
    page = A.page
    A.dia("2026-07-15 10:00")
    A.entrar("del_valle", "la Delegación Valle de Bravo")
    A.marca("Oficio de solicitud de pago de la Delegación", RESPONSABLE["HU-5.1"], UNIDAD["HU-3.3"])
    A.nota("Para pedir la primera ministración, la Delegación emite su <b>oficio de solicitud de pago</b>; PSAHEM no pide "
           "comprobante de cuenta porque paga con cheque.", 300, "HU-5.1")
    A.resaltar(page.locator("[data-prueba=panel-oficios-por-emitir]"), 2200)
    A.clic(page.locator(f"[data-prueba=panel-oficios-por-emitir] a:has-text('{A.folio}')"), 900)
    A.clic(page.locator("[data-prueba=oficio-pago] button:has-text('Emitir el oficio')"), 900)
    expect(page.locator("[data-prueba=oficio-pago]")).to_contain_text("OFP-PSA-2026-")
    A.resaltar(page.locator("[data-prueba=oficio-pago]"), 2600)
    _pagar_ministracion(A, 1, ["2026-07-15 12:00", "2026-07-16 10:00", "2026-07-17 10:00", "2026-07-20 10:00",
                               "2026-07-22 10:00", "2026-07-27 10:00", "2026-08-20 10:00"], primera=True)


def _ejecucion(A):
    from pruebas import vista_documentos as vd
    from nucleo.models import Expediente

    page = A.page
    folio = A.folio
    A.tarjeta_hu("HU-4.1")
    A.dia("2026-10-14 10:00", "Concluidas las obras de conservación, el ejido entrega su Informe Final.")
    A.entrar("del_valle", "la Delegación Valle de Bravo")
    A.abrir(folio)
    A.pestana("ejecucion")
    A.nota("El presidente del comisariado entrega <b>en persona</b> el Informe Final de actividades; la ventanilla lo "
           "registra con quién entrega, quién recibe, fecha, hora y <b>acuse</b>.", 300, "HU-4.1")
    A.ver([("Informe Final de actividades", A.archivo("04_informe_final_revision_satelital_y_verif/"
                                                       "informe_final_actividades_PSAHEM.pdf"))],
          "El Informe Final que se entrega", "Documento de prueba de la carpeta 04_informe_final_revision_satelital_y_verif/.",
          sup="Documento de prueba", ms=6000, paginas=2)
    fe = page.locator("#form-entrega")
    A.elegir(fe.locator("[name=tipo]"), "(?i)informe final")
    if fe.locator("[name=fecha_hecho]").count():
        fe.locator("[name=fecha_hecho]").fill("2026-10-13")
    A.apuntar(fe.locator("[name=archivo]"), 200)
    fe.locator("[name=archivo]").set_input_files(
        str(DATOS / "04_informe_final_revision_satelital_y_verif/informe_final_actividades_PSAHEM.pdf"))
    A.esperar(400)
    A.escribir(fe.locator("[name=persona_entrega]"), "Ernesto Domínguez Peralta", 22)
    if fe.locator("[name=descripcion]").count():
        A.escribir(fe.locator("[name=descripcion]"), "Obras de conservación de suelo y agua concluidas en las 50 ha.", 10)
    antes = vd.marca()
    A.clic(fe.locator("button[type=submit]"), 900)
    expect(page.locator(".alert-success")).to_contain_text(re.compile("entrega registrada", re.I))
    A.resaltar(page.locator("[data-prueba=comprobaciones]"), 3200)
    A.ver(vd.nuevos(antes)[:1], "Acuse de la entrega", "El acuse que genera el sistema al recibir el Informe Final en la "
          "ventanilla, con la fecha y la hora.")

    A.tarjeta_hu("HU-4.2")
    A.dia("2026-10-15 10:00")
    A.entrar("del_valle", "la Delegación Valle de Bravo")
    A.abrir(folio)
    A.pestana("ejecucion")
    if page.locator("[data-prueba=boton-revision-satelital]").count():
        A.nota("Antes de ir a campo, una <b>revisión satelital</b> preliminar del polígono con la Calculadora forestal "
               "(solo informativa).", 300, "HU-4.2")
        A.clic(page.locator("[data-prueba=boton-revision-satelital]"), 1200)
        page.wait_for_load_state("networkidle")
        A.resaltar(page.locator("[data-prueba=resultado-satelital]").first, 4200)
    else:
        print("AVISO: la revisión satelital no está disponible en este entorno")
    A.dia("2026-10-19 17:00", "La Delegación verifica en campo las obras del predio.")
    A.entrar("del_valle", "la Delegación Valle de Bravo")
    A.abrir(folio)
    A.pestana("ejecucion")
    exp = Expediente.objects.get(folio=folio)
    A.nota("Se registra el resultado con la <b>minuta de verificación</b>: superficie verificada y su ajuste. Las reglas "
           "de PSAHEM no fijan días para entregarla: la pantalla lo dice.", 300, "HU-4.2")
    A.resaltar(page.locator("[data-prueba=plazo-entrega-verificacion]"), 2000)
    fv = page.locator("#form-verificacion")
    A.elegir(fv.locator("[name=tipo_documento]"), "(?i)minuta|verificaci|.")
    A.apuntar(fv.locator("[name=archivo]"), 200)
    fv.locator("[name=archivo]").set_input_files(
        str(DATOS / "04_informe_final_revision_satelital_y_verif/minuta_verificacion_campo_PSAHEM.pdf"))
    A.esperar(400)
    fv.locator("[name=fecha_visita]").fill("2026-10-19")
    if fv.locator("[name=tecnico]").count():
        A.elegir(fv.locator("[name=tecnico]"), "Verónica Estrada|.")
    sup = fv.locator("[name=superficie_verificada]")
    if sup.count():
        aprobada = getattr(getattr(exp, "dictamen_tecnico", None), "superficie_factible_ha", None) or 50
        A.escribir(sup, str(aprobada), 50)
    A.escribir(fv.locator("[name=observaciones]"), "Brechas cortafuego y zanjas trinchera en buen estado; sin incidencias.", 10)
    antes = vd.marca()
    A.clic(fv.locator("button[type=submit]"), 1000)
    expect(page.locator(".alert-success")).to_contain_text("Verificación registrada")
    A.resaltar(page.locator("[data-prueba=verificacion]").first, 4200)
    A.estado_exp("Verificada", 1600)
    A.ver([("Minuta de verificación en campo", A.archivo("04_informe_final_revision_satelital_y_verif/"
                                                          "minuta_verificacion_campo_PSAHEM.pdf"))]
          + vd.nuevos(antes)[:1], "Minuta y acuse de la verificación", "La minuta de prueba que se sube y el acuse que "
          "genera el sistema con la superficie verificada y su ajuste.")


def _pago_2(A):
    A.marca("Segunda ministración (30 %)", "Omar · Cin", "Comité, Dirección, Finanzas, Fiduciaria y Delegación")
    A.tarjeta("<div class='cuerpo grande'><p>Con la verificación en campo registrada se paga la <b>segunda ministración "
              "(30 %)</b>, por el mismo camino que la primera:</p><ol style='font-size:21px'>"
              "<li>El Comité instruye el pago en una sesión de seguimiento.</li>"
              "<li>La Dirección la solicita con sus soportes, ahora con la verificación (HU-5.1 · Omar).</li>"
              "<li>Finanzas la acepta y la Secretaría Técnica la remite a la Fiduciaria (HU-5.2 · Cin).</li>"
              "<li>La Fiduciaria emite el cheque y la Delegación lo entrega (HU-5.3 · Cin).</li></ol></div>",
              9000, sup="Módulo 5 · Pagos", titulo="Segunda ministración (30 %)")
    _pagar_ministracion(A, 2, ["2026-10-21 10:00", "2026-10-22 10:00", "2026-10-23 10:00", "2026-10-26 10:00",
                               "2026-10-28 10:00", "2026-11-03 10:00", "2026-11-10 10:00"], primera=False)


def _cierre(A):
    from pruebas import vista_documentos as vd

    page = A.page
    folio = A.folio
    A.tarjeta_hu("HU-6.3")
    A.dia("2026-11-25 10:00")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.abrir(folio)
    A.pestana("ejecucion")
    if page.locator("#form-concluir").count():
        A.nota("Verificado el cumplimiento y pagadas las dos ministraciones, se dan por <b>concluidas las actividades</b>.",
               300, "HU-6.3")
        A.clic(page.locator("#form-concluir button"), 900)
    A.pestana("seguimiento")
    A.nota("Los <b>resultados finales</b> del expediente: aprobado, verificado y pagado coinciden.", 300, "HU-6.3")
    A.resaltar(page.locator("[data-prueba=resultados-expediente]"), 4200)
    A.clic(page.locator("[data-prueba=cerrar-expediente]"), 900)
    expect(page.locator("[data-prueba=expediente-cerrado]")).to_be_visible()
    A.resaltar(page.locator("[data-prueba=expediente-cerrado]"), 2200)
    A.estado_exp("Ejercicio cerrado", 1600)

    A.dia("2026-11-26 10:00")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.menu("Cierre del ejercicio", 900)
    A.clic(page.locator("[data-programa=PSA] a.btn"), 900)
    A.nota("El cierre del ejercicio de PSAHEM: una fila por persona beneficiaria; se <b>publica el padrón</b>…", 300,
           "HU-6.3")
    A.resaltar(page.locator(f"tr[data-folio='{folio}']"), 2600)
    antes = vd.marca()
    A.clic(page.locator("[data-prueba=publicar-padron]"), 900)
    A.resaltar(page.locator("[data-prueba=padron-publicado]"), 2200)
    A.dia("2026-11-27 10:00")
    page.reload()
    page.wait_for_load_state("networkidle")
    A.nota("…y se <b>envía el informe anual</b> al Comité, con la fecha y la hora.", 300, "HU-6.3")
    A.clic(page.locator("[data-prueba=enviar-informe]"), 900)
    A.resaltar(page.locator("[data-prueba=informe-enviado]"), 2600)
    A.ver(vd.nuevos(antes)[:3], "Padrón e informe anual", "Lo que genera el sistema al cerrar: el acuse de la publicación "
          "del padrón y el informe anual de PSAHEM que se envía al Comité.")

    # La Secretaría Técnica ya convocó la sesión de seguimiento en la que se presenta el informe (como en el sprint 3).
    from nucleo.models import Expediente
    from pruebas.e2e.test_recorrido_hu_2_4 import _sesion
    _sesion(A.usuarios, Expediente.objects.get(folio=folio).ejercicio)

    A.dia("2026-11-30 10:00")
    A.entrar("comite", "la Secretaría Técnica del Comité Técnico del FIPASAHEM")
    panel = page.locator("[data-prueba=panel-informes-por-recibir]")
    if panel.count():
        A.nota("La Secretaría Técnica registra la <b>recepción del informe anual</b> en la sesión del Comité.", 300, "HU-6.3")
        A.resaltar(panel, 2000)
        A.clic(panel.locator("a").first, 900)
        forma = page.locator("[data-prueba=form-recepcion]")
        if forma.locator("#id_sesion option").count() > 1:
            forma.locator("#id_sesion").select_option(index=1)
            A.escribir(forma.locator("#id_observaciones"), "Se presenta en la sesión de seguimiento.", 14)
            A.clic(forma.locator("button[type=submit]"), 900)
            A.resaltar(page.locator("[data-prueba=informe-recepcion]"), 2600)
        else:
            print("AVISO: no hay sesión para registrar la recepción del informe")
    A.salir()
    A.volver_a(f"{A.base}/padron/")
    A.nota("Cualquier persona consulta el <b>padrón</b> sin iniciar sesión; nunca muestra CURP, domicilio ni cuentas.",
           300, "HU-6.3")
    filas = page.locator("text=Ver el padrón")
    if filas.count():
        A.clic(filas.first, 900)
    A.resaltar(page.locator("[data-prueba=padron-filas]"), 3600)


def _trazabilidad(A):
    page = A.page
    A.marca("Bitácora y trazabilidad", RESPONSABLE["traza"], "Todas las unidades")
    A.dia("2026-11-30 12:00")
    A.entrar("dir_drff", "la Dirección de Restauración y Fomento Forestal")
    A.volver_a(f"{A.base}/recepcion/expediente/{A.folio}/")
    A.nota("La <b>bitácora</b> cuenta toda la historia del expediente: cada estado, con la unidad, la fecha y la hora "
           f"(trazabilidad, responsable {RESPONSABLE['traza']}).", 300)
    A.pestana("bitacora")
    A.resaltar(page.locator("#tabla-bitacora"), 5000)
    page.mouse.wheel(0, 700)
    A.esperar(2500)
    A.pestana("trazabilidad")
    A.nota("La <b>trazabilidad</b>: quién hizo cada cambio, con fecha, hora y los valores anteriores y nuevos. Es el "
           "último criterio de todas las historias.", 300)
    A.resaltar(page.locator("#tabla-trazabilidad"), 5000)


def _final(A):
    A.marca("Resumen")
    A.tarjeta("<div class='cuerpo'><ul class='grande'>"
              "<li>Una solicitud de PSAHEM recorrió <b>todo su trámite</b> en la plataforma, de marzo a noviembre de 2026: "
              "15 historias de usuario de los módulos 1 a 6.</li>"
              "<li>Lo propio del programa: núcleo agrario con su comisariado, puntos de priorización en el dictamen, "
              "Comité Técnico del FIPASAHEM, e.firma en el acuse y en el contrato, y <b>dos cheques de la Fiduciaria</b>, "
              "cada uno con su instrucción de pago.</li>"
              "<li>Cada paso deja su <b>acuse</b>, su fecha y hora, y su rastro en la bitácora y la trazabilidad.</li></ul>"
              "<p style='font-size:22px;margin-top:24px'><b>Gracias.</b></p></div>"
              "<div class='meta'><span>Equipo: Joshua, Omar, Cin y Angel</span><span>Datos de prueba ficticios</span></div>",
              11000, titulo="Resumen del recorrido")
