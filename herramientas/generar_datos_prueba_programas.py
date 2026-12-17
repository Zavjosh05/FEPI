"""Genera la carpeta ``datos_prueba_programas/`` en la raíz del repositorio: por cada uno de los seis programas
(CC, MFS, PS, RHF, PSA y PEG) una guía de llenado en PDF (``GUIA_DE_LLENADO_<CLAVE>.pdf``) y sus archivos (documentos
PDF/JPG, polígonos GeoJSON/KML/Shapefile y archivos inválidos) acomodados en carpetas numeradas en el orden en que se
usan; además, la firma electrónica X.509 de prueba común a todos.

El orden del registro sale del formulario que pinta el sistema (``herramientas/formulario_registro.json``, de
``revisar_formulario_registro.py``), y ese mismo script comprueba la guía registrando una solicitud con sus valores.

Uso (con la imagen de pruebas, que trae WeasyPrint, cryptography y pypdf)::

    docker run --rm -v "$(pwd):/repo" -w /repo --entrypoint python probosque-sistema-pruebas:0.1 \
        herramientas/generar_datos_prueba_programas.py [--renovar-efirma]
"""
import importlib.util
import io
import json
import math
import struct
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SISTEMA = RAIZ / "sistema"
SALIDA = RAIZ / "datos_prueba_programas"

_MOD_VARIACIONES = None
_MOD_CASOS = None
_MOD_DOCS_PRUEBA = None
_MOD_FIRMAS_GRAFICAS = None


def _documentos_prueba():
    global _MOD_DOCS_PRUEBA
    if _MOD_DOCS_PRUEBA is None:
        ruta = SISTEMA / "nucleo" / "documentos_prueba.py"
        spec = importlib.util.spec_from_file_location("nucleo_documentos_prueba", ruta)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _MOD_DOCS_PRUEBA = mod
    return _MOD_DOCS_PRUEBA


def _firmas_graficas():
    global _MOD_FIRMAS_GRAFICAS
    if _MOD_FIRMAS_GRAFICAS is None:
        ruta = SISTEMA / "nucleo" / "firmas_graficas.py"
        spec = importlib.util.spec_from_file_location("nucleo_firmas_graficas", ruta)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _MOD_FIRMAS_GRAFICAS = mod
    return _MOD_FIRMAS_GRAFICAS


def pdf_firmado(titulo, lineas, firmantes, con_sello=False):
    """W-79 (3.3) · Genera un PDF de prueba con trazos de firma autógrafa (rúbrica) y sello opcional."""
    import hashlib
    import random

    dp = _documentos_prueba()
    semilla = hashlib.sha256((titulo + "|" + "|".join(str(x) for x in lineas)).encode("utf-8")).hexdigest()
    rng = random.Random(semilla)
    pag = dp.Pagina(rng, escaneo=False)
    pag.membrete("PROBOSQUE · DOCUMENTO DE PRUEBA", "Sistema de programas forestales 2026", derecha=("EJEMPLO FICTICIO", "SIN VALIDEZ OFICIAL"))
    pag.titulo(titulo, tam=12)
    for linea in lineas:
        pag.parrafo(str(linea), tam=9.5, despues=5)
    personas = [(str(n), str(c)) for n, c in (firmantes or []) if str(n).strip()]
    if not personas:
        personas = [("Persona beneficiaria", "Firma de conformidad")]
    sello_txt = ("PROBOSQUE", "ESTADO DE MEXICO", "PRUEBA 2026") if con_sello else None
    pag.firmas(personas, firmadas=True, sello=sello_txt)
    return dp._armar([pag], titulo, "Documento de prueba generado para demostración · Sin validez oficial.")


def _firmantes_info(info, fname=""):
    sol = info.get("solicitante") or {}
    if isinstance(sol.get("guardabosque"), dict) and sol["guardabosque"].get("nombre_completo"):
        persona = sol["guardabosque"]["nombre_completo"]
        cargo_p = "Persona Guardabosque"
    else:
        persona = sol.get("nombre_completo") or sol.get("nombre") or info.get("predio") or "Persona beneficiaria"
        cargo_p = "Persona beneficiaria / solicitante"
    nombre_archivo = (fname or "").lower()
    if "contrato_firmado" in nombre_archivo:
        return [
            (persona, cargo_p),
            (f"Delegación {info.get('municipio', 'PROBOSQUE')}", "Por PROBOSQUE"),
        ], True
    if "informe_final" in nombre_archivo or "fo_pb_509" in nombre_archivo or "aviso_termino" in nombre_archivo:
        return [(persona, cargo_p), (info.get("predio", "Núcleo / Predio"), "Vo. Bo. / Recepción")], True
    if "minuta" in nombre_archivo or "bitacora" in nombre_archivo or "propuesta" in nombre_archivo or "fo_pb_520" in nombre_archivo:
        tecnico = (info.get("tecnico_sugerido") or "Personal técnico forestal").split("(")[0].strip()[:60]
        return [(persona, cargo_p), (tecnico, "Prestador / Personal técnico")], True
    return [(persona, cargo_p)], False

# Un ejemplo distinto por periodo. El calendario del contrato determina cuáles se entregan.
REPORTES_PEG = [
    ("enero", "Reconocimiento de senderos y actualización del croquis de vigilancia.", "Se identificaron tres accesos y dos puntos de reunión."),
    ("febrero", "Inspección de señalización preventiva en los accesos del ejido.", "Se reportaron dos señales deterioradas para su reposición."),
    ("marzo", "Recorridos preventivos en la temporada seca.", "Se ubicaron cuatro zonas con acumulación de material seco."),
    ("abril", "Orientación a visitantes sobre el cuidado del bosque.", "Se atendieron cinco grupos en los accesos principales."),
    ("mayo", "Revisión de brechas y registro de obstáculos.", "Se informó al comisariado de dos tramos que requieren atención."),
    ("junio", "Reconocimiento de escurrimientos al inicio de las lluvias.", "Se registraron dos cruces con erosión incipiente."),
    ("julio", "Vigilancia de las áreas de reforestación y revisión de cercos.", "Se notificó un tramo de cerco que requiere reparación."),
    ("agosto", "Monitoreo visual de sanidad forestal junto a los afluentes.", "Se remitieron tres observaciones al personal técnico."),
    ("septiembre", "Recorridos de seguimiento por senderos afectados por la lluvia.", "Se actualizó el croquis de dos rutas de paso."),
    ("octubre", "Verificación de los sitios de restauración del suelo.", "Se documentó el estado de cuatro barreras de retención."),
    ("noviembre", "Revisión de puntos con residuos en las zonas de uso común.", "Se coordinó una jornada de limpieza en dos accesos."),
    ("diciembre", "Recorrido de cierre y cotejo de la bitácora anual.", "Se entregó al comisariado el resumen de los doce meses."),
]


ACUSES_PEG = {n: f"acuse_deposito_ministracion_{n}_PEG.pdf" for n in range(1, 5)}

MESES_ES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
            "diciembre")


def meses_por_ministracion_peg():
    """Reparto de meses por ministración de PEG del sistema (``datos/ejecucion.json``, D-170), para que la guía no se quede
    con un reparto anterior."""
    datos = json.loads((SISTEMA / "datos" / "ejecucion.json").read_text(encoding="utf-8"))
    cfg = datos["reportes"]["programas"]["PEG"]["meses_por_ministracion"]
    return {int(n): cfg[n] for n in sorted(cfg, key=int)}


def _texto_meses_peg():
    cantidades = list(meses_por_ministracion_peg().values())
    if len(set(cantidades)) == 1:
        return f"{cantidades[0]} meses"
    return ", ".join(str(c) for c in cantidades[:-1]) + f" y {cantidades[-1]} meses, en ese orden"


def meses_de_cada_pago_peg(mes_firma):
    """Texto de los meses que cubre cada pago si el contrato se firma en ``mes_firma`` (1 a 12): los reportes empiezan el
    mes de la firma y cada ministración toma los siguientes según el reparto del sistema."""
    restantes = list(range(mes_firma, 13))
    textos = {}
    for n, cantidad in meses_por_ministracion_peg().items():
        tramo, restantes = restantes[:cantidad], restantes[cantidad:]
        if not tramo:
            textos[n] = "Sin meses (el pago se detiene)"
        elif len(tramo) == 1:
            textos[n] = MESES_ES[tramo[0] - 1].capitalize()
        elif len(tramo) == 2:
            textos[n] = f"{MESES_ES[tramo[0] - 1].capitalize()} y {MESES_ES[tramo[1] - 1]}"
        else:
            textos[n] = f"{MESES_ES[tramo[0] - 1].capitalize()} a {MESES_ES[tramo[-1] - 1]}"
    return textos
INFORME_PEG = "evidencia_informe_nucleo_PEG.pdf"


def soportes_peg(info, reglas):
    # El primer acuse se conserva en complementarios para los recorridos existentes.
    from decimal import Decimal

    datos = [f"Núcleo agrario: {info['predio']} ({info['municipio']})",
             f"Guardabosque: {info['solicitante']['guardabosque']['nombre_completo']}"]
    prueba = "Ejemplo ficticio para pruebas del PEG 2026. Sin validez oficial."
    archivos = {}
    for n, archivo in ACUSES_PEG.items():
        if n == 1:
            continue
        monto = Decimal(str(reglas["montos"][0]["monto"])) * reglas["ministraciones"][n - 1]["porcentaje"] / 100
        guardabosque = info["solicitante"]["guardabosque"]["nombre_completo"]
        archivos[archivo] = pdf_firmado(
            f"PEG 2026 - Acuse de depósito de la ministración {n}",
            [*datos, f"Referencia: DEP-PEG-2026-{n:04d}", f"Importe recibido: ${monto:,.2f} MXN",
             "Confirmo la recepción del depósito en mi cuenta bancaria.", prueba],
            [(guardabosque, "Persona Guardabosque"), ("PROBOSQUE", "Recepción de acuse")],
            con_sello=True,
        )
    guardabosque = info["solicitante"]["guardabosque"]["nombre_completo"]
    archivos[INFORME_PEG] = pdf_firmado(
        "PEG 2026 - Constancia de informe al núcleo agrario",
        [*datos, "El comisariado recibió el informe de actividades del ejercicio 2026 y la bitácora de recorridos.",
         "Se comunicaron las acciones de vigilancia, prevención de incendios y conservación del bosque.", prueba],
        [(guardabosque, "Persona Guardabosque"), (f"Comisariado · {info['predio']}", "Recepción y Vo. Bo.")],
        con_sello=True,
    )
    return archivos


def reporte_peg(info, numero, mes, actividad, resultado):
    from html import escape
    from weasyprint import HTML

    fg = _firmas_graficas()
    persona_raw = info["solicitante"]["guardabosque"]["nombre_completo"]
    nucleo_raw = info["predio"]
    persona = escape(persona_raw)
    nucleo = escape(nucleo_raw)
    firma_gb = fg.firma_autografa_svg(persona_raw, "Persona Guardabosque", ancho=165, alto=48)
    firma_com = fg.firma_autografa_svg(f"Comisariado de {nucleo_raw}", "Visto bueno · Comisariado", ancho=165, alto=48)
    sello_com = fg.sello_institucional_svg(nucleo_raw, f"2026-{numero:02d}", "COMISARIADO · PEG", "#2b4d38", 72)
    return HTML(string=f"""<!doctype html><html lang="es"><meta charset="utf-8">
    <style>
      @page {{ size: A4; margin: 22mm 20mm; }}
      body {{ font: 11.5pt/1.45 sans-serif; color: #193934 }}
      header {{ border-top: 6pt solid #16604d; padding-top: 12pt; font-size: 10pt; letter-spacing: 1pt }}
      h1 {{ margin: 22pt 0 0; font-size: 22pt }} h2 {{ margin: 0 0 18pt; color: #16604d }}
      section {{ background: #edf5f1; padding: 14pt }} h3 {{ margin: 18pt 0 3pt; font-size: 12.5pt }}
      p {{ margin: 0 }}
      .firmas {{ width: 100%; border-collapse: collapse; margin-top: 32pt; break-inside: avoid; }}
      .firmas td {{ width: 50%; text-align: center; vertical-align: bottom; padding: 6pt 10pt; }}
      .linea {{ border-top: 1pt solid #193934; width: 85%; margin: 4pt auto; }}
      .nom {{ font-size: 9.5pt; font-weight: bold; }}
      .cargo {{ font-size: 8.5pt; color: #476861; }}
      footer {{ margin-top: 18pt; padding-top: 8pt; border-top: 1pt solid #94aea6; font-size: 8.5pt; color: #567 }}
    </style>
    <header>PROGRAMA ESTATAL DE GUARDABOSQUES · PEG 2026</header>
    <h1>Reporte mensual de actividades</h1><h2>{mes.capitalize()} 2026 · 2026-{numero:02d}</h2>
    <section><b>Guardabosque</b> · {persona}<br><b>Núcleo agrario</b> · {nucleo}<br>
    <b>Municipio</b> · {escape(info["municipio"])}</section>
    <h3>Actividad realizada</h3><p>{actividad}</p>
    <h3>Resultado del recorrido</h3><p>{resultado}</p>
    <h3>Registro del mes</h3><p>Bitácora PEG-2026-{numero:02d} · {6 + numero % 5} recorridos de vigilancia.</p>
    <table class="firmas"><tr>
      <td><div>{firma_gb}</div><div class="linea"></div><div class="nom">{persona}</div><div class="cargo">Persona Guardabosque</div></td>
      <td><div>{firma_com}{sello_com}</div><div class="linea"></div><div class="nom">Comisariado · {nucleo}</div><div class="cargo">Visto bueno del núcleo agrario</div></td>
    </tr></table>
    <footer>Datos ficticios para el portal de demostración. Sin validez oficial.</footer>
    </html>""").write_pdf()


def _casos_guia():
    """``herramientas/casos_guia.py``: los diez casos desde el registro de cada programa (G-32)."""
    global _MOD_CASOS
    if _MOD_CASOS is None:
        ruta = Path(__file__).resolve().parent / "casos_guia.py"
        spec = importlib.util.spec_from_file_location("casos_guia", ruta)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _MOD_CASOS = mod
    return _MOD_CASOS


def _variaciones():
    global _MOD_VARIACIONES
    if _MOD_VARIACIONES is None:
        ruta = Path(__file__).resolve().parent / "variaciones_guias.py"
        spec = importlib.util.spec_from_file_location("variaciones_guias", ruta)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _MOD_VARIACIONES = mod
    return _MOD_VARIACIONES

_ALFABETO_CURP = "0123456789ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"


def curp_con_dv(base17: str) -> str:
    """Completa una CURP de 17 caracteres con su dígito verificador RENAPO oficial (módulo 10)."""
    base = base17.strip().upper()[:17]
    suma = sum(_ALFABETO_CURP.index(c) * (18 - i) for i, c in enumerate(base))
    dv = (10 - (suma % 10)) % 10
    return f"{base}{dv}"


def pdf_simple(titulo, lineas):
    """Genera un PDF válido (PDF-1.4) legible con título y líneas de texto."""
    def esc(t):
        return (
            t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            .encode("latin-1", "replace").decode("latin-1")
        )

    cmds = [
        "BT",
        "/F1 14 Tf",
        "55 740 Td",
        f"({esc(titulo)}) Tj",
        "/F1 10 Tf",
        "0 -26 Td",
    ]
    for linea in lineas:
        cmds.append(f"({esc(linea)}) Tj")
        cmds.append("0 -16 Td")
    cmds.append("ET")
    stream = "\n".join(cmds).encode("latin-1", "replace")
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    pos = []
    for i, o in enumerate(objs, 1):
        pos.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for p in pos:
        out += f"{p:010d} 00000 n \n".encode()
    out += f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def jpg_160x200():
    """Genera una imagen JPEG baseline válida de 160x200 px (requisito PEG-REQ-17)."""
    # Encabezado JPEG mínimo válido (SOI + APP0 + DQT + SOF0 160x200 + DHT + SOS + EOI)
    soi = b"\xff\xd8"
    app0 = b"\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    dqt = b"\xff\xdb\x00\x43\x00" + bytes([16] * 64)
    # SOF0: precision=8, height=200 (0x00C8), width=160 (0x00A0), 1 component (Y)
    sof0 = b"\xff\xc0\x00\x0b\x08\x00\xc8\x00\xa0\x01\x01\x11\x00"
    # DHT DC table 0 & AC table 0 (minimal valid Huffman tables)
    dht_dc = b"\xff\xc4\x00\x14\x00" + bytes([1] + [0] * 15) + b"\x00"
    dht_ac = b"\xff\xc4\x00\x14\x10" + bytes([1] + [0] * 15) + b"\x00"
    sos = b"\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00"
    # 20x25 = 500 blocks of 8x8 -> each block is DC=0 (1 bit '0') + EOB (1 bit '0') = 2 zero bits -> 125 zero bytes
    scan = b"\x00" * 125
    eoi = b"\xff\xd9"
    return soi + app0 + dqt + sof0 + dht_dc + dht_ac + sos + scan + eoi


def centro_municipio(nombre_mun):
    """Obtiene un punto interior confiable del municipio desde sistema/datos/municipios_edomex.geojson."""
    capa = json.loads((SISTEMA / "datos" / "municipios_edomex.geojson").read_text(encoding="utf-8"))
    for f in capa["features"]:
        if f["properties"]["nombre"].lower() == nombre_mun.lower():
            g = f["geometry"]
            anillo = g["coordinates"][0][0] if g["type"] == "MultiPolygon" else g["coordinates"][0]
            xs = [p[0] for p in anillo]
            ys = [p[1] for p in anillo]
            return (sum(xs) / len(xs), sum(ys) / len(ys))
    raise KeyError(f"Municipio no encontrado: {nombre_mun}")


def cuadro_lonlat(lon, lat, hectareas, dx_m=0.0, dy_m=0.0):
    """Polígono cuadrado en lon/lat (WGS84) con superficie aproximada en hectáreas."""
    lado_m = math.sqrt(hectareas * 10000.0)
    m_por_deg_lat = 110700.0
    m_por_deg_lon = 111320.0 * math.cos(math.radians(lat))
    cx = lon + dx_m / m_por_deg_lon
    cy = lat + dy_m / m_por_deg_lat
    hx = (lado_m / 2.0) / m_por_deg_lon
    hy = (lado_m / 2.0) / m_por_deg_lat
    return [
        [round(cx - hx, 6), round(cy - hy, 6)],
        [round(cx + hx, 6), round(cy - hy, 6)],
        [round(cx + hx, 6), round(cy + hy, 6)],
        [round(cx - hx, 6), round(cy + hy, 6)],
        [round(cx - hx, 6), round(cy - hy, 6)],
    ]


def escribir_geojson(ruta, anillo, nombre):
    fc = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {"nombre": nombre},
            "geometry": {"type": "Polygon", "coordinates": [anillo]},
        }],
    }
    ruta.write_text(json.dumps(fc, indent=2, ensure_ascii=False), encoding="utf-8")


def escribir_kml(ruta, anillo, nombre):
    coords = " ".join(f"{x},{y},0" for x, y in anillo)
    kml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>\n'
        f'  <Placemark><name>{nombre}</name><Polygon><outerBoundaryIs><LinearRing>'
        f'<coordinates>{coords}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>\n'
        '</Document></kml>\n'
    )
    ruta.write_text(kml, encoding="utf-8")


def escribir_shapefile_zip(ruta, anillo_lonlat):
    """Empaqueta un Shapefile válido en EPSG:4326 (shp, shx, dbf, prj) dentro de .zip."""
    anillo = list(anillo_lonlat)
    area2 = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anillo, anillo[1:]))
    if area2 > 0:
        anillo = anillo[::-1]  # exterior horario
    xs = [p[0] for p in anillo]
    ys = [p[1] for p in anillo]
    caja = struct.pack("<4d", min(xs), min(ys), max(xs), max(ys))
    contenido = struct.pack("<i", 5) + caja + struct.pack("<2i", 1, len(anillo)) + struct.pack("<i", 0)
    contenido += b"".join(struct.pack("<2d", x, y) for x, y in anillo)
    palabras = len(contenido) // 2

    def enc(lp):
        return (
            struct.pack(">7i", 9994, 0, 0, 0, 0, 0, lp)
            + struct.pack("<2i", 1000, 5)
            + caja
            + struct.pack("<4d", 0, 0, 0, 0)
        )

    shp = enc(50 + 4 + palabras) + struct.pack(">2i", 1, palabras) + contenido
    shx = enc(50 + 4) + struct.pack(">2i", 50, palabras)
    dbf = struct.pack("<4BIHH20x", 3, 126, 1, 1, 1, 32 + 32 + 1, 1 + 4)
    dbf += b"ID".ljust(11, bytes(1)) + b"N" + bytes(4) + bytes([4, 0]) + bytes(14) + bytes([0x0D])
    dbf += b"    1" + bytes([0x1A])
    prj = (
        'GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137,298.257223563]],'
        'PRIMEM["Greenwich",0],UNIT["Degree",0.017453292519943295]]'
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("predio.shp", shp)
        z.writestr("predio.shx", shx)
        z.writestr("predio.dbf", dbf)
        z.writestr("predio.prj", prj)
    ruta.write_bytes(buf.getvalue())


def escribir_geojson_multiparte(ruta, anillos, nombre):
    fc = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {"nombre": nombre},
            "geometry": {"type": "MultiPolygon", "coordinates": [[a] for a in anillos]},
        }],
    }
    ruta.write_text(json.dumps(fc, indent=2, ensure_ascii=False), encoding="utf-8")


def utm_14n(lat, lon):
    """(este, norte) en UTM zona 14N (WGS84, EPSG:32614) con la proyección transversa de Mercator completa
    (Snyder, 1987). P-87: la fórmula lineal anterior se desviaba unos 2.4 km en el norte."""
    a, f, k0, lon0 = 6378137.0, 1 / 298.257223563, 0.9996, math.radians(-99.0)
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    fi, la = math.radians(lat), math.radians(lon)
    n = a / math.sqrt(1 - e2 * math.sin(fi) ** 2)
    t = math.tan(fi) ** 2
    c = ep2 * math.cos(fi) ** 2
    aa = math.cos(fi) * (la - lon0)
    m = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * fi
             - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * fi)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * fi)
             - (35 * e2 ** 3 / 3072) * math.sin(6 * fi))
    este = 500000.0 + k0 * n * (aa + (1 - t + c) * aa ** 3 / 6 + (5 - 18 * t + t ** 2 + 72 * c - 58 * ep2) * aa ** 5 / 120)
    norte = k0 * (m + n * math.tan(fi) * (aa ** 2 / 2 + (5 - t + 9 * c + 4 * c ** 2) * aa ** 4 / 24
                                          + (61 - 58 * t + t ** 2 + 600 * c - 330 * ep2) * aa ** 6 / 720))
    return este, norte


def puntos_visita_csv(anillo, predio, municipio):
    """Genera tabla CSV con los vértices WGS84 y su referencia UTM 14N para la visita técnica."""
    lineas = ["vertice,predio,municipio,latitud_wgs84,longitud_wgs84,referencia_utm_14n"]
    for idx, (lon, lat) in enumerate(anillo[:-1], 1):
        este, norte = utm_14n(lat, lon)
        lineas.append(f"V{idx},{predio},{municipio},{lat:.6f},{lon:.6f},\"14N E:{este:.1f} N:{norte:.1f}\"")
    return ("\n".join(lineas) + "\n").encode("utf-8")


def _curp_error_dv(curp: str) -> str:
    if not curp or len(curp) != 18 or not curp[-1].isdigit():
        return "XXXX800101HMCXXX09"
    return curp[:-1] + str((int(curp[-1]) + 1) % 10)


def _mapa_casillas_formato():
    """Devuelve {clave_programa: {clave_requisito: numero_casilla}} desde sistema/datos/formatos_documentos.json."""
    ruta_fd = SISTEMA / "datos" / "formatos_documentos.json"
    if not ruta_fd.exists():
        return {}
    fd = json.loads(ruta_fd.read_text(encoding="utf-8"))
    salida = {}
    for fv in fd.get("formatos", {}).values():
        for cas in fv.get("casillas", []):
            num = str(cas.get("numero", "")).strip().replace(" ", "").replace(")", "")
            for prog, rcs in (cas.get("requisitos") or {}).items():
                for rc in rcs:
                    salida.setdefault(prog, {})[rc] = num
    return salida


# Metadatos nuevos del Paso 31 (§6.2, §6.3 y §6.4 de TAREA_AUDITORIA_MEJORAS.md)
DATOS_PASO_31 = {
    "CC": {
        "usuarios_nuevos": {"tecnico": "tec_amecameca", "verificador": "ver_amecameca", "titular": "tit_amecameca"},
        "grupos_prioritarios": ["mujeres_indigenas", "mujeres_cuidadoras"],
        "faltante_tramo7": ("CC-REQ-10", "Casilla 4 · Documento que acredita propiedad o legal posesión"),
        "delegacion_ajena": "del_toluca",
        "municipio_otra_delegacion": "Toluca",
        "superficie_bajo_minimo": 0.8,
        "superficie_numeral": "ROP CC 8.1.1.1 (mínimo 1 ha)",
        "antecedentes": {
            "procede": {
                "caso": "Refrendo de beneficiaria 2025 que concluyó sus actividades con documentación legal de 2024 (<= 3 años).",
                "regla": "ROP CC 8.1.1.2 / refrendo vigente; documentación de 2024 obra en PROBOSQUE.",
                "resultado_esperado": "Procede refrendo y conserva documentos legales vigentes en PROBOSQUE.",
            },
            "no_procede": {
                "caso": "Beneficiaria 2025 con incumplimiento registrado o con documentación legal de 2022 (> 3 años).",
                "regla": "ROP CC 8.1.1.3 / vigencia documental máxima de 3 años.",
                "resultado_esperado": "No procede el refrendo o exige renovar documentación vencida.",
            },
        },
        "tramos_propios": {
            2: "Entra con `del_toluca`: Amecameca no aparece en «Municipio»; en «¿El predio está en otro municipio?» escribe Amecameca → Delegación Amecameca con dirección, teléfono y horario.",
            3: "Captura `0.8` ha (mínimo 1 ha, ROP CC 8.1.1.1) → error inmediato y foco en superficie.",
            6: "Marca 2 grupos del catálogo de 7 del FO-PB-501-A (`mujeres_indigenas` y `mujeres_cuidadoras`) y deja número interior vacío → FO-PB-502 imprime «S/N».",
            7: "Omite la casilla 4 (propiedad o posesión, `CC-REQ-10`) → Aviso de faltantes con 5 días hábiles, sin acuse.",
            8: "Entrega el archivo de `01_registro/faltante/` → Acuse de recepción con cita de visita y un solo folio.",
            12: "Marca preferencias de CC (reforestación y refrendo) como cumple / no cumple / no aplica.",
            14: "FO-PB-520-B estándar, 1ª ministración (70 %), verificación por `ver_amecameca`, Informe Final FO-PB-509-A por portal (1er envío devuelto con comentario y corregido), 2ª ministración (30 %).",
            15: "Expediente ZIP con índice, estadísticas reales y antecedentes 2025 (procede con docs 2024; no procede incumplida o docs 2022).",
        },
    },
    "MFS": {
        "usuarios_nuevos": {"tecnico": "tec_amecameca", "verificador": "ver_amecameca", "titular": "tit_amecameca"},
        "grupos_prioritarios": ["mujeres_cuidadoras_menores", "mujeres_privadas_libertad"],
        "faltante_tramo7": ("MFS-REQ-17", "Casilla 8 · Shapefile (.zip) del predio (obligatorio en ETF)"),
        "delegacion_ajena": "del_toluca",
        "municipio_otra_delegacion": "Toluca",
        "superficie_bajo_minimo": 90.0,
        "superficie_numeral": "ROP MFS 7.2 A ETF 3 (rango > 95 a 250 ha)",
        "antecedentes": {
            "procede": {
                "caso": "Mantenimiento de certificación FSC (concepto 13) con certificado forestal previo vigente.",
                "regla": "ROP MFS 7.2 concepto 13 (mantenimiento FSC).",
                "resultado_esperado": "Procede solicitud de mantenimiento FSC.",
            },
            "no_procede": {
                "caso": "MFS no tiene refrendo; núcleo agrario que ya recibió ETF 3 en 2025 solicita nuevamente el mismo concepto.",
                "regla": "ROP MFS 8.1.1.3 inciso c) (inelegible para el mismo concepto ya apoyado).",
                "resultado_esperado": "Bloqueo de inelegibilidad citando numeral 8.1.1.3 c).",
            },
        },
        "tramos_propios": {
            2: "Entra con `del_toluca`: Amecameca no aparece en «Municipio»; en «¿El predio está en otro municipio?» escribe Amecameca → Delegación Amecameca con dirección, teléfono y horario.",
            3: "Captura `90` ha para ETF 3 (rango > 95 a 250 ha) → error aunque supere el mínimo general de 7 ha.",
            6: "Marca «Mujeres cuidadoras» y «Mujeres privadas de su libertad» como casillas separadas del catálogo de 8 del FO-PB-501-B.",
            7: "Omite el Shapefile obligatorio de ETF (`MFS-REQ-17`, casilla 8) → Aviso de faltantes (5 días hábiles), sin acuse.",
            8: "Entrega el Shapefile `.zip` desde `01_registro/faltante/` → Acuse de recepción con cita de visita.",
            12: "Criterios de puntaje MFS (cuadros A/B, 8.1.1.3 a) con marcador del valor esperado.",
            14: "Bitácora/entregable ETF (8.1.7 m) con 1er envío devuelto con comentario y corregido; ministraciones 70 % y 30 %.",
            15: "MFS no tiene refrendo (bloqueo 8.1.1.3 c para mismo ETF 3 de 2025) y caso procedente de mantenimiento FSC (concepto 13).",
        },
    },
    "PS": {
        "usuarios_nuevos": {"tecnico": "tec_amecameca", "verificador": "ver_amecameca", "titular": "tit_amecameca"},
        "grupos_prioritarios": ["mujeres_indigenas", "repatriadas"],
        "faltante_tramo7": ("PS-REQ-06", "Casilla 1 · Identificación oficial vigente"),
        "delegacion_ajena": "del_toluca",
        "municipio_otra_delegacion": "Toluca",
        "superficie_bajo_minimo": 0.7,
        "superficie_numeral": "ROP PS 7.2 Concepto I (mínimo 1 ha; mantenimiento admite 0.5 ha)",
        "antecedentes": {
            "procede": {
                "caso": "Concepto II · Mantenimiento de plantación comercial apoyada en 2024 (dentro de 3 años).",
                "regla": "ROP PS 7.2 Concepto II / 8.1.1.2 fr. IX.",
                "resultado_esperado": "Procede mantenimiento de plantación apoyada en 2024.",
            },
            "no_procede": {
                "caso": "Plantación apoyada en 2022 que rebasa el límite de 3 años de seguimiento.",
                "regla": "ROP PS 7.2 Concepto II (máximo 3 años).",
                "resultado_esperado": "No procede mantenimiento por rebasar 3 años.",
            },
        },
        "tramos_propios": {
            2: "Entra con `del_toluca`: Tlalmanalco no aparece en «Municipio»; en «¿El predio está en otro municipio?» escribe Tlalmanalco → Delegación Amecameca con dirección, teléfono y horario.",
            3: "Captura `0.7` ha en Concepto I → error porque Concepto I exige 1 ha (aunque Concepto II admite 0.5 ha).",
            4: "Prueba variante con 1 ha y `pruebas_negativas/poligono_1ha_tres_partes.geojson` → rechazo (máximo 2 polígonos para <= 1 ha, 7.2 criterio general 2).",
            7: "Omite la identificación oficial (`PS-REQ-06`, casilla 1) → Aviso de faltantes, sin acuse.",
            14: "Vale de planta y salida en `vivero`; verificación por `ver_amecameca` con 3.6 de 4 ha (90 %) y ajuste proporcional (mínimo 70 %, 7.2 criterio general 10).",
            15: "Procede Concepto II sobre plantación 2024; no procede plantación 2022 (> 3 años).",
        },
    },
    "RHF": {
        "usuarios_nuevos": {"tecnico": "tec_amecameca", "verificador": "ver_amecameca", "titular": "tit_amecameca"},
        "grupos_prioritarios": ["mujeres_indigenas", "repatriadas"],
        "faltante_tramo7": ("RHF-REQ-17", "Casilla 5 · Acta de asamblea de incorporación (separada de casilla 6)"),
        "delegacion_ajena": "del_toluca",
        "municipio_otra_delegacion": "Toluca",
        "superficie_bajo_minimo": 0.4,
        "superficie_numeral": "ROP RHF 8.1.1.1 (mínimo 0.5 ha)",
        "antecedentes": {
            "procede": {
                "caso": "Preservación de reforestaciones establecidas en 2024 con superficie y PTRFI sin cambios.",
                "regla": "ROP RHF refrendo simplificado con PTRFI y superficie sin cambios.",
                "resultado_esperado": "Procede refrendo simplificado.",
            },
            "no_procede": {
                "caso": "Solicitud de preservación con superficie distinta a la del PTRFI anterior.",
                "regla": "ROP RHF refrendo exige conservar superficie del PTRFI previo.",
                "resultado_esperado": "No procede refrendo simplificado por cambio de superficie.",
            },
        },
        "tramos_propios": {
            2: "Entra con `del_toluca`: Amecameca no aparece en «Municipio»; en «¿El predio está en otro municipio?» escribe Amecameca → Delegación Amecameca con dirección, teléfono y horario.",
            3: "Captura `0.4` ha (mínimo 0.5 ha, ROP RHF 8.1.1.1) → error inmediato.",
            4: "Sube `pruebas_negativas/poligono_parte_02ha.geojson` (una parte de 0.20 ha) → rechazo (cada polígono >= 0.25 ha, 8.1.1.1 c).",
            7: "Omite el acta de incorporación (`RHF-REQ-17`, casilla 5), manteniendo separada el acta de elección (casilla 6).",
            9: "El técnico registra observación de cobertura arbórea > 49 % en una fracción y el dictamen lo señala (8.1.1.1 a).",
            14: "Vale de planta (15 días hábiles), salida en `vivero` y verificación por `ver_amecameca` con ajuste mínimo de 70 %.",
            15: "Procede preservación 2024 con igual PTRFI/superficie; no procede con superficie distinta.",
        },
    },
    "PSA": {
        "usuarios_nuevos": {"tecnico": "tec_valle", "verificador": "ver_valle", "titular": "tit_valle"},
        "grupos_prioritarios": ["mujeres_indigenas", "mujeres_cuidadoras"],
        "faltante_tramo7": ("PSA-REQ-13", "Casilla 6 · Acta de elección del órgano de representación"),
        "delegacion_ajena": "del_amecameca",
        "municipio_otra_delegacion": "Amecameca",
        "superficie_bajo_minimo": 15.0,
        "superficie_numeral": "ROP PSAHEM 8.1.1.1 (mínimo 20 ha; máximo 400 ha o 450 ha con FSC)",
        "antecedentes": {
            "procede": {
                "caso": "Refrendo con el mismo polígono apoyado en 2025; caso adicional: fondos concurrentes CONAFOR con año de convenio.",
                "regla": "ROP PSAHEM refrendo mismo polígono y fondos concurrentes CONAFOR.",
                "resultado_esperado": "Procede refrendo conservando polígono 2025.",
            },
            "no_procede": {
                "caso": "Intento de refrendo con polígono distinto al apoyado en 2025.",
                "regla": "ROP PSAHEM refrendo exige mismo polígono.",
                "resultado_esperado": "No procede refrendo por cambio de polígono.",
            },
        },
        "tramos_propios": {
            2: "Entra con `del_amecameca`: Valle de Bravo no aparece en «Municipio»; en «¿El predio está en otro municipio?» escribe Valle de Bravo → Delegación Valle de Bravo con dirección, teléfono y horario.",
            3: "Prueba `15` ha (mínimo 20 ha → error), `420` ha sin FSC (máximo 400 ha → error) y `420` ha con certificado FSC casilla 11 (máximo 450 ha → se acepta).",
            7: "Omite el acta de elección del órgano de representación (`PSA-REQ-13`, casilla 6) → Aviso de faltantes, sin acuse.",
            12: "Criterios de selección PSAHEM con puntaje numérico y marcador del valor esperado.",
            13: "Cola del Comité Técnico FIPASAHEM respeta estrictamente el orden por puntaje ROP.",
            14: "Revisión satelital preliminar, pago por cheque (`comite` remite, `fiduciaria` emite, `del_valle` entrega) e informe final con comprobación de gastos (8.1.7 fr. XVII).",
            15: "Procede refrendo con mismo polígono 2025 (y variante CONAFOR); no procede con polígono distinto.",
        },
    },
    "PEG": {
        "usuarios_nuevos": {"tecnico": "— (no aplica)", "verificador": "— (no aplica)", "titular": "tit_amecameca"},
        "grupos_prioritarios": [],
        "faltante_tramo7": ("PEG-REQ-04", "Casilla 2 · Acta de asamblea vigente del órgano de representación"),
        "delegacion_ajena": "del_toluca",
        "municipio_otra_delegacion": "Toluca",
        "superficie_bajo_minimo": None,
        "superficie_numeral": "No aplica (PEG no maneja superficie ni polígono)",
        "antecedentes": {
            "procede": {
                "caso": "Ratificación de Guardabosque con escrito del órgano de representación vigente (8.1.2 k).",
                "regla": "ROP PEG 8.1.2 k) (ratificación con órgano vigente).",
                "resultado_esperado": "Procede ratificación del Guardabosque.",
            },
            "no_procede": {
                "caso": "El órgano de representación cambió o venció antes de la recepción (8.1.1.2 / 8.2).",
                "regla": "ROP PEG 8.1.1.2 y 8.2.",
                "resultado_esperado": "No procede ratificación y un órgano vencido bloquea el registro.",
            },
        },
        "tramos_propios": {
            2: "Entra con `del_toluca`: Amecameca no aparece en «Municipio»; en «¿El predio está en otro municipio?» escribe Amecameca → Delegación Amecameca con dirección, teléfono y horario.",
            3: "No aplica en PEG (sin superficie). Prueba variante negativa: órgano de representación vencido (`2022-01-01` a `2025-01-01`, ROP 8.1.1.2) → bloquea el registro.",
            4: "No aplica polígono en PEG; prueba archivo con extensión `.txt`, `documento_vacio.pdf`, `pdf_falso.pdf` y fotografía distinta a `.jpg` 160×200 px.",
            5: "No hay FO-PB-502: prueba la CURP del Guardabosque. Con la correcta, «Llenar con la CURP» llena su fecha de nacimiento, sexo y entidad, que dan los criterios g) mujer e i) joven.",
            6: "No hay grupos prioritarios del FO-PB-501-A (solicita el núcleo agrario) ni FO-PB-502: deja vacío el número interior del domicilio del Guardabosque y se acepta.",
            7: "Omite el acta del órgano de representación (`PEG-REQ-04`) → Aviso de faltantes, sin acuse.",
            9: "No aplica en PEG (sin visita técnica de campo ni polígono; pasa directo de recepción completa a envío a `dir_dpf`).",
            12: "Criterios de selección PEG (8.1.2 a–i) con puntaje y cálculo automático de mujer/joven.",
            13: "Programación y sesión de aprobación del CASPEG.",
            14: "Reportes mensuales por portal (`/portal/envios/<folio>/reporte/`) desde el mes de firma (quinto día hábil siguiente, formato estándar), un reporte devuelto con comentario y corregido, 1 mes sin reporte → señalamiento de suspensión (8.1.9.1), 3 meses seguidos → propuesta de cancelación (8.1.9.2 f), evaluación de `dir_dpf` y validación CASPEG.",
            15: "Procede ratificación con órgano vigente (8.1.2 k); no procede si el órgano cambió (8.2).",
        },
    },
}

ESQUELETO_15_TRAMOS = [
    (1, "Ficha pública de la convocatoria e histórico, sin sesión", "Sin sesión", "`/` y `/historico/`", "Convocatoria 2026 resaltada, enlaces oficiales activos, histórico secundario, muestra 2026 marcada."),
    (2, "Registro en una Delegación que no corresponde", "Delegación ajena", "`/recepcion/registrar/`", "El municipio no aparece en la lista de la ventanilla; el buscador «¿El predio está en otro municipio?» da el nombre, la dirección, el teléfono y el horario de la Delegación correcta, sin permitir registrar."),
    (3, "Registro con superficie bajo el mínimo (o vigencia vencida en PEG)", "Ventanilla", "`/recepcion/registrar/`", "Error inmediato junto al campo con el mínimo (o máximo) y su numeral ROP; el campo sigue en rojo al salir de él y el error se quita al capturar una superficie dentro del rango. Al intentar registrar: aviso flotante y foco en el campo."),
    (4, "Archivo de formato equivocado / vacío / falso y polígono inválido", "Ventanilla", "`/recepcion/registrar/`", "Rechazo junto al campo; todos los demás datos y archivos seleccionados se conservan intactos."),
    (5, "CURP con dígito verificador erróneo; después la CURP correcta", "Ventanilla", "`/recepcion/registrar/`", "Al salir del campo: «El dígito verificador de la CURP es incorrecto». Con la correcta: sugerencia de fecha, sexo y entidad; «Usar sugerencia» llena solo lo vacío del FO-PB-502 (la entidad, por su clave: «Estado de México (MC)»). Si el nombre del FO-PB-502 no corresponde a la CURP (prueba primero otro nombre), aviso no bloqueante de iniciales que desaparece al corregir el nombre."),
    (6, "Varios grupos prioritarios y sin número interior", "Ventanilla", "`/recepcion/registrar/`", "Se aceptan varios grupos («Ninguno» excluyente) y número interior vacío; el FO-PB-502 imprime «S/N»."),
    (7, "Registro con un archivo obligatorio faltante (decisión R-1)", "Ventanilla", "`/recepcion/registrar/`", "Aviso de faltantes con plazo de 5 días hábiles y envío por correo; sin acuse de recepción."),
    (8, "Entrega del archivo faltante desde `01_registro/faltante/`", "Ventanilla", "Pestaña «Requisitos»", "Primero intenta entregarlo con `pruebas_negativas/pdf_falso.pdf`: aviso en la fila, el requisito sigue «Faltante» y no hay acuse. Después, el archivo de `01_registro/faltante/`: emisión automática del acuse de recepción con cita de visita técnica y un solo folio visible (sin `PRED-`)."),
    (9, "Visita técnica desde la vista móvil del técnico (`/campo/`)", "`tec_<delegación>`", "`/campo/`", "Puntos WGS84/UTM 14N, fotos, polígono en GeoJSON/KML/SHP vigente y Constancia de visita técnica PDF (no en PEG)."),
    (10, "Validación de la Dirección con un documento rechazado", "Dirección", "Pantalla «Validar»", "Comentario obligatorio en el rechazado; sin campo de comentario en aprobados; notificación solo del rechazo."),
    (11, "Solicitud y autorización de corrección de etapa cerrada (HU-8.9)", "Operador y `tit_<unidad>`", "Expediente y Bandeja", "Con la solicitud ya validada, cambiar un requisito se rechaza («esta etapa está cerrada y requiere autorización del titular»); titular rechaza una vez con motivo y autoriza la segunda abriendo solo esa etapa, que se vuelve a cerrar al guardar."),
    (12, "Dictamen técnico y dictamen jurídico", "Dirección y `juridica`", "Pestaña «Dictámenes»", "Lista filtrada al perfil, tres tipos de criterio (puntaje/preferencia/informativo) y fundamentación en pantalla y PDF."),
    (13, "Programación en sesiones del Comité y sesión de aprobación (HU-8.10)", "`comite`", "`/dictamen/sesiones/programacion/`", "Puntuación desglosada, capacidad, reparto equitativo sin invertir prioridad ROP y acta de aprobación."),
    (14, "Contrato, pagos, verificación (`/verificacion/`) y reportes (HU-8.11)", "Delegación, `ver_*`, Dirección, Portal", "M3, M4 y M5", "Ejecución, verificación o reportes mensuales por portal, monitoreo con semáforo y notificaciones acotadas."),
    (15, "Expediente digital completo (ZIP), cierre, estadísticas y antecedentes", "Dirección y Ventanilla", "Ícono «Expediente», `/historico/` y Registro", "ZIP con índice PDF, cifras reales en `/historico/` reemplazando dummy 2026 y validación de antecedentes."),
]


CASOS = {
    "CC": {
        "nombre": "Capturando Carbono",
        "formato": "FO-PB-501-A + FO-PB-502",
        "usa_rfn": False,
        "usa_poligono": True,
        "usuario_ventanilla": "del_amecameca",
        "usuario_direccion": "dir_drff",
        "municipio": "Amecameca",
        "tipo_persona": "fisica",
        "modalidad": "reforestacion",
        "superficie_ha": 10.0,
        "predio": "Paraje Los Pinos de Nexapa",
        "localidad": "San Pedro Nexapa",
        "solicitante": {
            "nombre": "Carlos Alberto Mendoza Soto",
            "nombres": "Carlos Alberto", "primer_apellido": "Mendoza", "segundo_apellido": "Soto",
            "curp": curp_con_dv("MESC840620HMCNDR0"), "rfc": "MESC8406204A1",
            "fecha_nacimiento": "1984-06-20", "sexo": "H", "estado_civil": "casado",
            "grado_estudios": "bachillerato", "tipo_identificacion": "INE",
            "folio_identificacion": "IDMEX84062001", "telefono": "5979781020",
            "correo": "carlos.mendoza@example.com",
            "calidad_juridica": "propietario",
            "domicilio": {"calle": "Av. Hidalgo", "num_ext": "45", "colonia": "Amecameca Centro", "cp": "56900"},
            "fo_pb_502": {
                "f502_telefono_fijo": "5979781020", "f502_celular": "5512345678",
                "f502_correo": "carlos.mendoza@example.com",
                "f502_notificacion_persona": "Laura Mendoza Soto",
            },
            "segunda_beneficiaria": {"nombre": "Laura", "primer_apellido": "Mendoza", "segundo_apellido": "Soto"},
        },
        "campos_programa": {
            "pmf_vigente": "no", "predio_certificado": "no",
            "sup_reforestacion_ha": 10.0, "anio_establecimiento": 2019,
        },
        "tecnico_sugerido": "Ing. Carlos Alberto Morales Reyes (Delegación Amecameca — CC NO usa RFN)",
        "docs_etapas_posteriores": [
            ("contrato_firmado_CC.pdf", "Contrato de Adhesión firmado — Capturando Carbono"),
            ("comprobante_cuenta_bancaria_CC.pdf", "Estado de cuenta con CLABE interbancaria — CC"),
            ("propuesta_actividades_FO_PB_520_B.pdf", "FO-PB-520-B Propuesta de actividades CC"),
            ("informe_final_FO_PB_509_A.pdf", "FO-PB-509-A Informe Final de Actividades CC"),
            ("minuta_verificacion_campo_CC.pdf", "Minuta de verificación en campo — CC"),
        ],
    },
    "MFS": {
        "nombre": "Manejo Forestal Sustentable",
        "formato": "FO-PB-501-B + FO-PB-502",
        "usa_rfn": True,
        "usa_poligono": True,
        "usuario_ventanilla": "del_amecameca",
        "usuario_direccion": "dir_drff",
        "municipio": "Amecameca",
        "tipo_persona": "nucleo_agrario",
        "modalidad": "etf_pmf_maderable_95_250",
        "superficie_ha": 120.0,
        "predio": "Ejido Bosque Los Volcanes",
        "localidad": "San Antonio Zoyatzingo",
        "solicitante": {
            "nombre": "Ejido San Antonio Zoyatzingo",
            "nombres": "Roberto", "primer_apellido": "Martínez", "segundo_apellido": "Cruz",
            "curp": curp_con_dv("MACR780315HMCRTN0"), "rfc": "ESZ900101AB2",
            "fecha_nacimiento": "1978-03-15", "sexo": "H", "estado_civil": "casado",
            "grado_estudios": "secundaria", "tipo_identificacion": "INE",
            "folio_identificacion": "IDMEX78031502", "telefono": "5979782040",
            "correo": "ejido.zoyatzingo@example.com",
            "calidad_juridica": "ejido",
            "domicilio": {"calle": "Plaza Ejidal", "num_ext": "S/N", "colonia": "Centro", "cp": "56910"},
            "fo_pb_502": {
                "f502_telefono_fijo": "5979782040", "f502_celular": "5523456789",
                "f502_correo": "ejido.zoyatzingo@example.com",
                "f502_notificacion_persona": "Lucía Gómez Nava",
            },
            "comisariado": {
                "presidente": "Roberto Martínez Cruz",
                "presidente_curp": curp_con_dv("MACR780315HMCRTN0"),
                "secretario": "Lucía Gómez Nava",
                "secretario_curp": curp_con_dv("GONL810722MMCMNV0"),
                "tesorero": "Pedro Sánchez Díaz",
                "tesorero_curp": curp_con_dv("SADP751109HMCNDZ0"),
            },
            "segunda_beneficiaria": {
                "cargo": "secretario",
                "nombre": "Lucía", "primer_apellido": "Gómez", "segundo_apellido": "Nava",
            },
        },
        "campos_programa": {
            "recursos_aprovechar": "maderables",
            "prestador_rfn": "Ing. Raúl Antonio Ortega Villalobos — RFN-L3-PF-V2-0145-2021 (Libro 3, Persona Física, Vol. II, Núm. 0145, Año 2021)",
        },
        "tecnico_sugerido": "Ing. Raúl Antonio Ortega Villalobos (RFN-L3-PF-V2-0145-2021) o técnico de Delegación",
        "docs_etapas_posteriores": [
            ("contrato_adhesion_firmado_MFS.pdf", "Contrato de Adhesión firmado — MFS"),
            ("contrato_servicios_tecnicos_PSF_MFS.pdf", "Contrato de Prestación de Servicios Técnicos (RFN vigente)"),
            ("carta_compromiso_prestador_MFS.pdf", "Carta compromiso bajo protesta de decir verdad (RFN vigente)"),
            ("comprobante_cuenta_mancomunada_MFS.pdf", "Cuenta bancaria mancomunada del Núcleo Agrario"),
            ("bitacora_autorizacion_PMF_MFS.pdf", "Copia de Bitácora para autorización del PMF (2ª ministración)"),
            ("revision_entregable_MFS.pdf", "Constancia de revisión de entregable MFS"),
        ],
    },
    "PS": {
        "nombre": "Plantaciones Sustentables",
        "formato": "FO-PB-501-A + FO-PB-502",
        "usa_rfn": False,
        "usa_poligono": True,
        "usuario_ventanilla": "del_amecameca",
        "usuario_direccion": "dir_drff",
        "municipio": "Tlalmanalco",
        "tipo_persona": "fisica",
        "modalidad": "plantacion_forestal_comercial",
        "superficie_ha": 4.0,
        "predio": "Rancho Plantación Los Pinos",
        "localidad": "San Rafael",
        "solicitante": {
            "nombre": "María Guadalupe Ramírez Flores",
            "nombres": "María Guadalupe", "primer_apellido": "Ramírez", "segundo_apellido": "Flores",
            "curp": curp_con_dv("RAFG881105MMCMLD0"), "rfc": "RAFG8811059K3",
            "fecha_nacimiento": "1988-11-05", "sexo": "M", "estado_civil": "soltero",
            "grado_estudios": "licenciatura", "tipo_identificacion": "INE",
            "folio_identificacion": "IDMEX88110503", "telefono": "5979773050",
            "correo": "guadalupe.ramirez@example.com",
            "calidad_juridica": "propietario",
            "domicilio": {"calle": "Calle Pino", "num_ext": "18", "colonia": "San Rafael", "cp": "56740"},
            "fo_pb_502": {
                "f502_telefono_fijo": "5979773050", "f502_celular": "5534567890",
                "f502_correo": "guadalupe.ramirez@example.com",
                "f502_notificacion_persona": "Jorge Ramírez Flores",
            },
            "segunda_beneficiaria": {"nombre": "Jorge", "primer_apellido": "Ramírez", "segundo_apellido": "Flores"},
        },
        "campos_programa": {
            "pmf_vigente": "no", "predio_certificado": "no", "otro_programa_apoyo": "no",
            "ps_maderable_ha": 4.0,
        },
        "tecnico_sugerido": "Ing. Carlos Alberto Morales Reyes (Delegación Amecameca — PS NO usa RFN)",
        "docs_etapas_posteriores": [
            ("contrato_firmado_PS.pdf", "Contrato de Adhesión firmado — Plantaciones Sustentables"),
            ("comprobante_cuenta_bancaria_PS.pdf", "Estado de cuenta bancario — PS"),
            ("carta_compromiso_vale_planta_PS.pdf", "Carta compromiso para Vale de Planta anticipado (opcional)"),
            ("formato_verificacion_campo_PS.pdf", "Formato de verificación en campo — PS (sobrevivencia y superficie)"),
        ],
    },
    "RHF": {
        "nombre": "Restauración Hidrológico-Forestal",
        "formato": "FO-PB-501-A + FO-PB-502",
        "usa_rfn": True,
        "usa_poligono": True,
        "usuario_ventanilla": "del_amecameca",
        "usuario_direccion": "dir_drff",
        "municipio": "Amecameca",
        "tipo_persona": "nucleo_agrario",
        "modalidad": "rfi_modalidad_dos",
        "superficie_ha": 8.0,
        "predio": "Microcuenca Barranca Honda",
        "localidad": "Santiago Cuauhtenco",
        "solicitante": {
            "nombre": "Comunidad Agraria Santiago Cuauhtenco",
            "nombres": "Miguel Ángel", "primer_apellido": "Castillo", "segundo_apellido": "Herrera",
            "curp": curp_con_dv("CAHM720918HMCSRN0"), "rfc": "CAS850410CD4",
            "fecha_nacimiento": "1972-09-18", "sexo": "H", "estado_civil": "casado",
            "grado_estudios": "secundaria", "tipo_identificacion": "INE",
            "folio_identificacion": "IDMEX72091804", "telefono": "5979784060",
            "correo": "comunidad.cuauhtenco@example.com",
            "calidad_juridica": "comunidad",
            "domicilio": {"calle": "Av. Reforma", "num_ext": "7", "colonia": "Cuauhtenco", "cp": "56905"},
            "fo_pb_502": {
                "f502_telefono_fijo": "5979784060", "f502_celular": "5545678901",
                "f502_correo": "comunidad.cuauhtenco@example.com",
                "f502_notificacion_persona": "Rosa María Juárez Vega",
            },
            "comisariado": {
                "presidente": "Miguel Ángel Castillo Herrera",
                "presidente_curp": curp_con_dv("CAHM720918HMCSRN0"),
                "secretario": "Rosa María Juárez Vega",
                "secretario_curp": curp_con_dv("JUVR790512MMCRVG0"),
                "tesorero": "Antonio Morales León",
                "tesorero_curp": curp_con_dv("MOLA740228HMCRLN0"),
            },
            "segunda_beneficiaria": {
                "cargo": "tesorero",
                "nombre": "Antonio", "primer_apellido": "Morales", "segundo_apellido": "León",
            },
        },
        "campos_programa": {
            "pmf_vigente": "no", "predio_certificado": "no",
            "rhf_mod_dos_ha": 8.0,
            "prestador_rfn": "Ing. Mariana Leticia Peñaloza Guzmán — RFN-L3-PF-V4-0412-2023 (opcional PTRFI)",
        },
        "tecnico_sugerido": "Ing. Luis Fernando Aguilar Soto (Delegación) o Prestador RFN (PTRFI)",
        "docs_etapas_posteriores": [
            ("contrato_firmado_RHF.pdf", "Contrato de Adhesión firmado — RHF"),
            ("comprobante_cuenta_mancomunada_RHF.pdf", "Cuenta bancaria mancomunada — RHF"),
            ("ptrfi_proyecto_tecnico_RHF.pdf", "Proyecto Técnico de Restauración Forestal Integral (PTRFI)"),
            ("formato_verificacion_campo_RHF.pdf", "Formato de verificación de conclusión de actividades — RHF"),
        ],
    },
    "PSA": {
        "nombre": "Pago por Servicios Ambientales Hidrológicos (PSAHEM)",
        "formato": "FO-PB-501-A + FO-PB-502",
        "usa_rfn": True,
        "usa_poligono": True,
        "usuario_ventanilla": "del_valle",
        "usuario_direccion": "dir_drff",
        "municipio": "Valle de Bravo",
        "tipo_persona": "nucleo_agrario",
        "modalidad": "cuenca_alta",
        "superficie_ha": 50.0,
        "predio": "Bosque Hidrológico Monte Alto",
        "localidad": "Avándaro",
        "solicitante": {
            "nombre": "Ejido Monte Alto Valle de Bravo",
            "nombres": "Ernesto", "primer_apellido": "Domínguez", "segundo_apellido": "Peralta",
            "curp": curp_con_dv("DOPE760812HMCMRN0"), "rfc": "EMA800520EF5",
            "fecha_nacimiento": "1976-08-12", "sexo": "H", "estado_civil": "casado",
            "grado_estudios": "bachillerato", "tipo_identificacion": "INE",
            "folio_identificacion": "IDMEX76081205", "telefono": "7262625070",
            "correo": "ejido.montealto@example.com",
            "calidad_juridica": "ejido",
            "domicilio": {"calle": "Camino Real", "num_ext": "22", "colonia": "Avándaro", "cp": "51200"},
            "fo_pb_502": {
                "f502_telefono_fijo": "7262625070", "f502_celular": "7225678901",
                "f502_correo": "ejido.montealto@example.com",
                "f502_notificacion_persona": "Silvia Reyes Carbajal",
            },
            "comisariado": {
                "presidente": "Ernesto Domínguez Peralta",
                "presidente_curp": curp_con_dv("DOPE760812HMCMRN0"),
                "secretario": "Silvia Reyes Carbajal",
                "secretario_curp": curp_con_dv("RECS800403MMCYCR0"),
                "tesorero": "Héctor Luna Esquivel",
                "tesorero_curp": curp_con_dv("LUEH771019HMCNLQ0"),
            },
            "segunda_beneficiaria": {
                "cargo": "secretario",
                "nombre": "Silvia", "primer_apellido": "Reyes", "segundo_apellido": "Carbajal",
            },
        },
        "campos_programa": {
            "pmf_vigente": "si", "predio_certificado": "no",
            "psa_fondos_concurrentes": "no",
            "prestador_rfn": "Ing. Fernando Esteban Chávez Pineda — RFN-L2-PF-V1-0098-2020 (opcional)",
        },
        "tecnico_sugerido": "Ing. Verónica Estrada Salazar (Delegación Valle de Bravo) o Asesor Técnico RFN",
        "docs_etapas_posteriores": [
            ("contrato_firmado_PSAHEM.pdf", "Contrato de Adhesión y FO-PB-520-A firmados — PSAHEM"),
            ("informe_final_actividades_PSAHEM.pdf", "Informe final de actividades y comprobación de gastos — PSAHEM"),
            ("minuta_verificacion_campo_PSAHEM.pdf", "Minuta de verificación en campo firmada — PSAHEM"),
        ],
    },
    "PEG": {
        "nombre": "Programa Estatal de Guardabosques (PEG)",
        "formato": "SOLICITUD-PEG (sin FO-PB-502)",
        "usa_rfn": False,
        "usa_poligono": False,
        "usuario_ventanilla": "del_amecameca",
        "usuario_direccion": "dir_dpf",
        "municipio": "Amecameca",
        "tipo_persona": "nucleo_agrario",
        "modalidad": "apoyo_monetario_guardabosque",
        "superficie_ha": None,
        "predio": "Ejido San Juan Grande",
        "localidad": "San Juan Grande",
        "solicitante": {
            "nombre": "Ejido San Juan Grande",
            "calidad_juridica": "ejido",
            "comisariado": {
                "presidente": "Francisco Javier Nava Ortiz",
                "presidente_curp": curp_con_dv("NAOF730614HMCNVR0"),
                "secretario": "Teresa Mendoza Ríos",
                "secretario_curp": curp_con_dv("MERT790821MMCNDR0"),
                "tesorero": "Guillermo Paredes Salas",
                "tesorero_curp": curp_con_dv("PASG760110HMCRDS0"),
            },
            "vigencia_organo": {"inicio": "2024-06-01", "fin": "2027-05-31"},
            "guardabosque": {
                "nombre_completo": "Margarito Sánchez Ruiz",
                "nombres": "Margarito", "primer_apellido": "Sánchez", "segundo_apellido": "Ruiz",
                "curp": curp_con_dv("SARM850415HMCNZR0"),
                "fecha_nacimiento": "1985-04-15", "sexo": "H", "estado_civil": "casado",
                "grado_estudios": "secundaria", "tipo_identificacion": "INE",
                "folio_identificacion": "IDMEX85041509", "telefono": "5979789012",
                "correo": "guardabosque.sanjuangrande@example.com",
                "domicilio": {"calle": "Calle Bosque", "num_ext": "10", "colonia": "San Juan Grande", "cp": "56900"},
            },
        },
        "campos_programa": {
            "criterios_seleccion": ["8.1.2 a) Pueblo originario", "8.1.2 b) Sin otro apoyo PROBOSQUE", "8.1.2 f) Bosque de Agua"],
        },
        "tecnico_sugerido": "PEG NO usa polígono ni RFN ni verificación de campo (opera con reportes mensuales evaluados por DPF y CASPEG)",
        "docs_etapas_posteriores": [
            ("contrato_firmado_PEG.pdf", "Contrato de Adhesión firmado — Guardabosque y Comisariado"),
            ("credencial_guardabosque_PEG.pdf", "Credencial gratuita de Guardabosque entregada"),
            ("comprobante_cuenta_guardabosque_PEG.pdf", "Estado de cuenta bancaria a nombre del Guardabosque"),
            *[(f"reporte_mensual_{mes}_PEG.pdf", f"Reporte mensual de actividades · {mes.capitalize()} 2026")
              for mes, _, _ in REPORTES_PEG],
            (ACUSES_PEG[1], "Acuse de recibo del depósito firmado por el Guardabosque"),
            *[(ACUSES_PEG[n], f"Acuse del depósito de la ministración {n}") for n in (2, 3, 4)],
            (INFORME_PEG, "Evidencia del informe de actividades al núcleo agrario"),
        ],
    },
}

# Variante de CC (pedido del 10-dic-2026): persona jurídico colectiva (moral), que actúa por su representante legal.
# Comparte reglas, ejercicio, flujo y pasos de CC; sale en su propia carpeta. ``programa`` dice de qué programa es.
CASOS["CC_PERSONA_MORAL"] = {
    **CASOS["CC"],
    "programa": "CC",
    "variante": "persona jurídico colectiva (moral) con representante legal",
    "nombre": "Capturando Carbono · persona moral",
    "tipo_persona": "juridica_colectiva",
    "con_representante_legal": True,
    "predio": "Predio La Cañada del Ocotal",
    "solicitante": {
        "nombre": "Reforestadora Sierra Nevada, S.A. de C.V.", "rfc": "RSN150310AB1",
        "telefono": "5979784410", "correo": "contacto.sierranevada@example.com",
        "calidad_juridica": "sociedad",
        "representante": {
            "nombre": "Lucía Ramírez Gómez", "curp": curp_con_dv("RAGL780915MMCMMC0"),
            "nombres": "Lucía", "primer_apellido": "Ramírez", "segundo_apellido": "Gómez",
            "fecha_nacimiento": "1978-09-15", "sexo": "M", "estado_civil": "casado",
            "grado_estudios": "bachillerato", "tipo_identificacion": "INE", "folio_identificacion": "IDMEX78091501",
            "domicilio": {"calle": "Av. Hidalgo", "num_ext": "120", "colonia": "Amecameca Centro", "cp": "56900"},
        },
        "fo_pb_502": {
            "f502_telefono_fijo": "5979784410", "f502_celular": "5523456789",
            "f502_correo": "contacto.sierranevada@example.com",
            "f502_notificacion_persona": "Jorge Ramírez Gómez",
        },
        "segunda_beneficiaria": {"nombre": "Jorge", "primer_apellido": "Ramírez", "segundo_apellido": "Gómez"},
    },
}


def _prog(clave):
    """Programa del caso (``CC_PERSONA_MORAL`` → ``CC``)."""
    return CASOS.get(clave, {}).get("programa", clave)


# ---------------------------------------------------------------------------------------------------------------------
# Flujo completo por programa (G-10): pasos con los expedientes de la demostración (``cargar_demo``) para seguir el
# trámite después del Comité sin esperar plazos reales. Estados tal como quedan después de una carga nueva
# (``docker compose down -v`` y ``docker compose up --build``). Cada renglón: (etapa, usuario, predio, folio, qué hacer,
# estado esperado al terminar).
# ---------------------------------------------------------------------------------------------------------------------
FLUJO_DEMO = {
    "CC": [
        ("Comité (consulta)", "comite", "Sesiones SO-CC-2026-01 y SO-CC-2026-02", "—",
         "Menú «Dictamen y Comité» → «Sesiones del Comité»: revisa convocatoria, listados, acta y acuerdos de una sesión ya celebrada.",
         "Sin cambio"),
        ("Publicación", "dir_drff", "Predio Agua Blanca y Las Trojes", "CC-2026-TOL-0005 · CC-2026-VAL-0011",
         "Menú «Publicación y contrato» → «Publicación»: abre la sesión, indica dónde se publica y pulsa «Publicar los listados». Después busca el folio en `/contrato/resultados/` sin sesión.",
         "Resultados publicados · por notificar"),
        ("Notificación", "del_amecameca", "Potrero Viejo", "CC-2026-AME-0012",
         "Menú «Publicación y contrato» → «Notificaciones» → «Registrar notificación» (medio, fecha y hora).",
         "Persona beneficiaria notificada"),
        ("Modelo de contrato", "juridica", "Plantilla base de CC", "—",
         "Menú «Publicación y contrato» → «Modelos»: abre la plantilla base de CC y pulsa «Registrar la revisión» para validarla (antes, `dir_drff` quita la marca «BORRADOR» con «Guardar versión nueva»).",
         "Modelo validado"),
        ("Contrato", "dir_drff", "Potrero Viejo", "CC-2026-AME-0012",
         "Pestaña «Contrato» → «Elaborar el contrato» con el modelo validado y después «Enviar a la Delegación».",
         "Contrato en la Delegación · por firmar"),
        ("Firma", "del_amecameca", "Potrero Viejo", "CC-2026-AME-0012",
         "Menú «Publicación y contrato» → «Firmas» → «Registrar la firma»: firma autógrafa digitalizada con `documentos/contrato_firmado_CC.pdf` y todos los puntos de verificación marcados. Descarga el acuse «Acceso al portal».",
         "Contrato firmado · en ejecución"),
        ("Oficio y cuenta", "del_amecameca", "Predio Santa Cruz", "CC-2026-AME-0016",
         "Pestaña «Pagos»: «Emitir el oficio de solicitud de pago» y sube `documentos/comprobante_cuenta_bancaria_CC.pdf` como comprobante de la cuenta.",
         "Contrato firmado · en ejecución (con oficio y cuenta)"),
        ("Solicitud de pago", "dir_drff", "Predio Santa Cruz", "CC-2026-AME-0016",
         "Pestaña «Pagos»: revisa la lista de soportes y pulsa «Enviar la solicitud a Administración y Finanzas».",
         "Ministración solicitada"),
        ("Pago", "finanzas", "Predio Las Palomas", "CC-2026-TOL-0014",
         "Menú «Pagos» → «Revisión de pagos»: «Aceptar la solicitud» y «Registrar el pago» (transferencia, referencia, fecha e importe igual al solicitado).",
         "Ministración pagada"),
        ("Comprobación en ventanilla", "del_toluca", "Predio Las Palomas", "CC-2026-TOL-0014",
         "Pestaña «Ejecución» → «Registrar una entrega recibida en ventanilla»: Informe Final con `documentos/informe_final_FO_PB_509_A.pdf`. Si el primer envío solo registra el inicio de actividades, registra la entrega otra vez.",
         "Comprobación enviada · por verificar"),
        ("Revisión satelital", "del_toluca", "Predio Las Palomas", "CC-2026-TOL-0014",
         "Pestaña «Ejecución» → «Ejecutar revisión satelital». Sin los rásters de la Calculadora la tarjeta dice «Revisión satelital no disponible»: es lo esperado.",
         "Sin cambio (la revisión nunca cambia el estado)"),
        ("Verificación en campo", "del_toluca", "Predio Las Palomas", "CC-2026-TOL-0014",
         "Pestaña «Ejecución» → «Verificación en campo»: documento `documentos/minuta_verificacion_campo_CC.pdf`, fecha, técnico de la Delegación y superficie verificada; «Registrar el resultado con su acuse». La tarjeta liga la última revisión satelital.",
         "Verificada"),
        ("Conclusión", "dir_drff", "Predio Las Palomas", "CC-2026-TOL-0014",
         "Si ya no queda ministración por pagar, «Dar por concluidas las actividades»; si queda la segunda, solicítala (pago proporcional a lo verificado).",
         "Actividades concluidas (o Ministración solicitada)"),
        ("Cierre del expediente", "dir_drff", "Predio La Ciénega", "CC-2026-AME-0013",
         "Pestaña «Seguimiento» → «Cerrar el expediente».",
         "Ejercicio cerrado"),
        ("Alterno A · faltantes", "del_valle", "Rancho El Capulín", "CC-2026-VAL-0004",
         "Pestaña «Validación»: «Registrar notificación a la persona solicitante»; marca lo faltante como entregado en «Requisitos» y «Reenviar a la Dirección con los faltantes».",
         "En revisión de la Dirección"),
        ("Alterno B · no factible", "juridica", "Cerro de la Cruz", "CC-2026-VAL-0010",
         "Consulta: la persona está en el Listado de Incumplidas (menú «Incumplidas») y el expediente quedó no factible.",
         "No factible (sin cambio)"),
    ],
    "MFS": [
        ("Registro (demostración)", "del_toluca", "Predio Agua Fría", "MFS-2026-TOL-0004",
         "Pestañas «Requisitos» y «Ubicación»: compara con tu solicitud nueva (visita de campo y envío a la Dirección).",
         "Solicitud recibida"),
        ("Oficio y cuenta", "del_valle", "Predio El Mirador", "MFS-2026-VAL-0003",
         "Pestaña «Pagos»: «Emitir el oficio de solicitud de pago» y sube `documentos/comprobante_cuenta_mancomunada_MFS.pdf`.",
         "Contrato firmado · en ejecución (con oficio y cuenta)"),
        ("Solicitud y pago", "dir_drff → finanzas", "Predio El Mirador", "MFS-2026-VAL-0003",
         "`dir_drff` envía la solicitud a Administración y Finanzas; `finanzas` la acepta y registra el pago por transferencia.",
         "Ministración pagada"),
        ("Acceso del prestador", "del_amecameca", "Bosque Los Volcanes (ETF)", "MFS-2026-AME-0001",
         "Pestaña «Ejecución» → «Dar acceso con su acuse» al prestador forestal (nombre, CURP y RFN del catálogo, por ejemplo RFN-L3-PF-V2-0145-2021).",
         "Sin cambio (acuse con código de primer acceso)"),
        ("Entregable ETF", "del_amecameca", "Bosque Los Volcanes (ETF)", "MFS-2026-AME-0001",
         "Pestaña «Ejecución» → registra en ventanilla la Copia de la Bitácora con `documentos/bitacora_autorizacion_PMF_MFS.pdf` (o la envía el prestador por el portal).",
         "Comprobación enviada · por verificar"),
        ("Revisión del entregable", "dir_drff", "Bosque Los Volcanes (ETF)", "MFS-2026-AME-0001",
         "Pestaña «Ejecución»: en MFS no hay visita ni revisión satelital; el área revisa el entregable y registra el resultado con `documentos/revision_entregable_MFS.pdf`.",
         "Verificada"),
        ("Segunda ministración", "dir_drff → finanzas", "Bosque Los Volcanes (ETF)", "MFS-2026-AME-0001",
         "Solicita la segunda ministración (soporte: Bitácora) y págala; después «Dar por concluidas las actividades».",
         "Actividades concluidas"),
        ("Prórroga por causa externa", "dir_drff", "Aserradero La Cumbre (FSC)", "MFS-2026-TOL-0002",
         "Pestaña «Seguimiento» → «Resolver la prórroga»: autorizada con plazo nuevo y adendum firmado (sube cualquier PDF de `documentos/`), o negada con motivo.",
         "Actividades en ejecución"),
    ],
    "PS": [
        ("Notificación y cita a firma", "del_toluca", "Rancho La Huerta", "PS-2026-TOL-0002",
         "Menú «Publicación y contrato» → «Notificaciones» → «Registrar notificación»; la pantalla muestra el plazo de la cita a firma.",
         "Persona beneficiaria notificada"),
        ("Firma", "del_amecameca", "Plantación Los Pinos", "PS-2026-AME-0001",
         "Menú «Publicación y contrato» → «Firmas» → «Registrar la firma» con `documentos/contrato_firmado_PS.pdf`. Al cargar la demostración queda a un día hábil de vencer: si ya venció, el sistema no la recibe (es lo esperado).",
         "Contrato firmado · en ejecución"),
        ("Sin firma en plazo", "dir_drff", "Cañada Seca", "PS-2026-VAL-0005",
         "Pestaña «Contrato» → «Liberar el recurso» con motivo.",
         "Recurso liberado"),
        ("Vale de Planta", "del_amecameca", "Plantación Los Pinos (ya firmada)", "PS-2026-AME-0001",
         "Menú «Publicación y contrato» → «Vales» → «Entregar el vale» (planta propuesta, vivero, fecha). Vigencia: 30 días naturales.",
         "Vale de Planta entregado · por surtir"),
        ("Salida de planta", "vivero", "Mirador de los Pinos", "PS-2026-AME-0003",
         "Menú «Publicación y contrato» → «Planta»: «Validar el vale» con su folio y «Entregar planta» por lo que falta (sin pasar lo autorizado).",
         "Planta entregada"),
        ("Vale vencido (negativa)", "vivero", "Ladera Verde", "PS-2026-TOL-0004",
         "Intenta «Validar el vale»: un vale vencido no es válido. En PS las reglas no prevén reposición.",
         "Sin cambio"),
        ("Pago", "finanzas", "Plantación El Cedro", "PS-2026-AME-0006",
         "Menú «Pagos» → «Revisión de pagos»: acepta la solicitud y registra el pago (70 %).",
         "Ministración pagada"),
        ("Revisión satelital y verificación", "del_toluca", "Plantación La Mesa", "PS-2026-TOL-0007",
         "Pestaña «Ejecución»: revisa la verificación con ajuste ya registrada (superficie y sobrevivencia) y ejecuta una revisión satelital para comparar.",
         "Verificada (sin cambio)"),
        ("Segunda ministración proporcional", "dir_drff", "Plantación La Mesa", "PS-2026-TOL-0007",
         "Pestaña «Pagos»: solicita la segunda ministración; el importe es la superficie verificada por el monto por hectárea menos lo ya ministrado.",
         "Ministración solicitada"),
    ],
    "RHF": [
        ("Lista de espera y reasignación", "dir_drff → comite", "Cerro La Mina", "RHF-2026-VAL-0011",
         "Menú «Seguimiento y cierre» → «Seguimiento»: con recurso liberado, «Proponer al Comité la reasignación»; `comite` registra el acuerdo en una sesión de seguimiento y el área lo cumple.",
         "Aprobada (al cumplir el acuerdo)"),
        ("Contrato", "dir_drff", "Paraje El Rocío", "RHF-2026-TOL-0010",
         "Pestaña «Contrato» → «Elaborar el contrato» con el modelo de RHF ya validado y «Enviar a la Delegación».",
         "Contrato en la Delegación · por firmar"),
        ("Envío del contrato", "dir_drff", "Barranca Honda", "RHF-2026-AME-0001",
         "Pestaña «Contrato» → «Enviar a la Delegación».",
         "Contrato en la Delegación · por firmar"),
        ("Firma", "del_amecameca", "Barranca Honda", "RHF-2026-AME-0001",
         "Menú «Publicación y contrato» → «Firmas» → «Registrar la firma» con `documentos/contrato_firmado_RHF.pdf`; en núcleo agrario marca Presidencia, Secretaría, Tesorería y sello.",
         "Contrato firmado · en ejecución"),
        ("Vale de Planta", "del_amecameca", "Cañada Verde", "RHF-2026-AME-0006",
         "Menú «Publicación y contrato» → «Vales» → «Entregar el vale». Vigencia: 15 días hábiles.",
         "Vale de Planta entregado · por surtir"),
        ("Salida de planta", "vivero", "Arroyo Claro", "RHF-2026-AME-0003",
         "Menú «Publicación y contrato» → «Planta»: valida el vale y registra la salida.",
         "Planta entregada"),
        ("Reposición del vale", "del_valle", "Cerro Gordo", "RHF-2026-VAL-0004",
         "«Reponer el vale»: cubre solo lo no entregado y pide confirmar que el vivero tiene planta.",
         "Vale de Planta entregado · por surtir"),
        ("Verificación con caso fortuito", "del_valle → dir_drff", "Manantial Alto", "RHF-2026-VAL-0007",
         "Pestaña «Ejecución»: revisa la verificación con incidencia; en «Seguimiento», la Dirección propone al Comité el caso fortuito.",
         "Verificada (sin cambio hasta el acuerdo)"),
        ("Incumplimiento y reintegro (consulta)", "juridica · finanzas", "Loma del Aire", "RHF-2026-AME-0009",
         "Pestaña «Seguimiento»: revisa aviso de omisiones, cancelación, requerimiento con valor de la planta y depósito ya registrados.",
         "Ejercicio cerrado (sin cambio)"),
        ("Cierre del ejercicio", "dir_drff → comite", "RHF 2026", "—",
         "Menú «Seguimiento y cierre» → «Cierre del ejercicio» → «Ver resultados finales»; «Publicar el padrón» y «Enviar el informe anual al Comité»; `comite` registra la recepción.",
         "Padrón publicado e informe recibido"),
    ],
    "PSA": [
        ("Publicación", "dir_drff", "Monte La Loma y Bosque El Zarco", "PSA-2026-VAL-0002 · PSA-2026-TOL-0001",
         "Menú «Publicación y contrato» → «Publicación» → «Publicar los listados».",
         "Resultados publicados · por notificar"),
        ("Revisión de la solicitud de pago", "finanzas", "Rancho El Pedregal", "PSA-2026-TOL-0003",
         "Menú «Pagos» → «Revisión de pagos» → «Aceptar la solicitud» (PSAHEM paga con cheque; no hay comprobante de cuenta).",
         "Ministración solicitada (aceptada)"),
        ("Remisión a la Fiduciaria", "comite", "Rancho El Pedregal", "PSA-2026-TOL-0003",
         "Pestaña «Pagos» → «Solicitar el pago a la Fiduciaria» (requiere el acuerdo «Instrucción de pago a la Fiduciaria»); plazo de 5 días hábiles.",
         "Remitida a la Fiduciaria"),
        ("Emisión del cheque", "fiduciaria", "Bosque Los Cedros", "PSA-2026-TOL-0005",
         "Menú «Pagos» → «Cheques» → «Emitir el cheque» (número único, importe igual al solicitado, fecha).",
         "Cheque emitido"),
        ("Envío del cheque", "fiduciaria", "Paraje Las Ánimas", "PSA-2026-VAL-0006",
         "«Enviar el cheque a la Delegación».",
         "Cheque en la Delegación · por entregar"),
        ("Entrega del cheque", "del_toluca", "Monte Alto", "PSA-2026-TOL-0007",
         "Menú «Pagos» → «Cheques» → «Registrar la entrega» (quién recibe, fecha y hora).",
         "Cheque entregado"),
        ("Cobro del cheque", "del_toluca", "Loma Verde", "PSA-2026-TOL-0009",
         "«Registrar que fue cobrado» con la fecha del cobro (plazo de 3 meses desde la entrega).",
         "Cheque entregado (cobrado)"),
        ("Informe final, revisión satelital y verificación", "del_valle", "Cerro del Venado", "PSA-2026-VAL-0008",
         "Pestaña «Ejecución»: registra en ventanilla el Informe Final con `documentos/informe_final_actividades_PSAHEM.pdf`, ejecuta la revisión satelital y registra la verificación con `documentos/minuta_verificacion_campo_PSAHEM.pdf`.",
         "Verificada"),
    ],
    "PEG": [
        ("Registro (demostración)", "del_valle", "Ejido San Lorenzo", "PEG-2026-VAL-0004",
         "Pestaña «Requisitos»: compara con tu solicitud nueva (PEG no tiene pestaña «Ubicación»).",
         "Solicitud recibida"),
        ("Solicitud de pago", "dir_dpf", "Ejido Santa Ana", "PEG-2026-TOL-0003",
         "Pestaña «Pagos»: en PEG no hay oficio de la Delegación; la Dirección de Protección Forestal envía la solicitud a Administración y Finanzas.",
         "Ministración solicitada"),
        ("Pago por depósito", "finanzas", "Ejido Santa Ana", "PEG-2026-TOL-0003",
         "Acepta la solicitud y registra el pago por depósito.",
         "Ministración pagada"),
        ("Reporte mensual por el portal", "Guardabosque", "Ejido San Juan", "PEG-2026-AME-0001",
         "`/portal/entrar/` con la cuenta del Guardabosque de la demostración (ver «Datos de demostración» del manual): «Mis envíos a la Delegación» → reporte mensual con `documentos/reporte_mensual_junio_PEG.pdf`.",
         "Reporte mensual entregado · por evaluar"),
        ("Revisión del reporte", "del_amecameca", "Ejido San Juan", "PEG-2026-AME-0001",
         "Menú «Ejecución y verificación» → «Evaluación de reportes» → «Registrar la revisión».",
         "Sin cambio (revisado)"),
        ("Evaluación y envío al CASPEG", "dir_dpf", "Ejidos San Juan, San Bartolo y Santa Ana", "—",
         "Tabla por periodo: «Guardar la evaluación» (cumple o no cumple con motivo) y «Enviar la evaluación de <periodo> al CASPEG».",
         "Reportes evaluados · por validar en el CASPEG"),
        ("Validación del CASPEG", "comite", "Periodo evaluado", "—",
         "Sesión de seguimiento → «Registrar acuerdo» de tipo «Validación de la evaluación de reportes mensuales (por periodo)».",
         "Actividades en ejecución (la siguiente ministración ya se puede solicitar)"),
        ("Cierre del ejercicio", "dir_dpf → comite", "PEG 2026", "—",
         "Menú «Seguimiento y cierre» → «Cierre del ejercicio»: resultados finales, padrón (muestra el núcleo agrario, no el nombre del Guardabosque) e informe anual.",
         "Padrón publicado e informe recibido"),
    ],
}

PARTICULARIDADES = {
    "CC": [
        "Formatos FO-PB-501-A (v15) y FO-PB-502 (v14); persona física en este caso.",
        "Usa polígono, visita técnica de campo y revisión satelital. No admite prestadores externos con RFN.",
        "Pago por transferencia: 100 % en una ministración hasta 5 ha; 70 y 30 % arriba de 5 ha.",
        "Sin Vale de Planta. Comprobación: aviso de término e Informe Final (FO-PB-509-A); verificación con minuta.",
    ],
    "MFS": [
        "Formatos FO-PB-501-B (v6, con 8 grupos prioritarios) y FO-PB-502; núcleo agrario con Comisariado completo.",
        "El polígono del estudio es el Shapefile `.zip` de `MFS-REQ-17`; la visita puede hacerla personal de la Delegación o un prestador con RFN vigente.",
        "En la firma (solo ETF) se piden el contrato de servicios técnicos y la carta compromiso del prestador.",
        "No hay verificación en campo ni revisión satelital en la ejecución: el área revisa la Bitácora (ETF) o la solicitud o plan de auditoría (FSC).",
        "Único programa con prórroga por causa externa (adendum).",
    ],
    "PS": [
        "Formatos FO-PB-501-A y FO-PB-502; no exige croquis obligatorio y permite programar la visita con o sin polígono inicial (U07).",
        "Persona física: hasta 2 polígonos si es de hasta 1 ha; 5 en los demás casos. No admite prestadores externos con RFN.",
        "Vale de Planta con vigencia de 30 días naturales; sin reposición. La notificación incluye la cita a firma.",
        "Verificación con sobrevivencia; segunda ministración proporcional a lo verificado.",
    ],
    "RHF": [
        "Formatos FO-PB-501-A y FO-PB-502; núcleo agrario con Comisariado completo.",
        "Cada polígono debe tener al menos 0.25 ha; la visita puede hacerla personal de la Delegación o un prestador con RFN vigente.",
        "Vale de Planta con vigencia de 15 días hábiles y reposición; en Modalidad uno no hay planta.",
        "Verificación con sobrevivencia; segunda ministración proporcional a lo verificado.",
    ],
    "PSA": [
        "Formatos FO-PB-501-A y FO-PB-502; Delegación Valle de Bravo (`del_valle`).",
        "Puntos de priorización en el dictamen técnico; el Comité ordena por puntaje.",
        "Pago con cheque de la Fiduciaria, cada ministración con la instrucción de pago del Comité; sin comprobante de cuenta.",
        "Verificación con minuta; la visita puede hacerla personal de la Delegación o un prestador con RFN vigente.",
    ],
    "PEG": [
        "Formato propio SOLICITUD-PEG (sin FO-PB-502); el correo de contacto es obligatorio para el aviso de faltantes.",
        "Lo lleva la Dirección de Protección Forestal (`dir_dpf`) y lo aprueba el CASPEG.",
        "Sin polígono, sin visita técnica, sin revisión satelital y sin verificación en campo.",
        "Fotografía del Guardabosque en `.jpg` de 160 × 200 px; cuatro ministraciones del 25 % (supuesto) por depósito.",
        "La ejecución son reportes mensuales: revisión de la Delegación, evaluación de `dir_dpf` y validación del CASPEG.",
    ],
}


# ---------------------------------------------------------------------------------------------------------------------
# Guía de llenado por programa (G-11). El orden del registro sale del formulario que pinta el sistema
# (``herramientas/formulario_registro.json``, de ``revisar_formulario_registro.py``); los archivos de cada programa se
# acomodan en carpetas numeradas por paso y la guía se entrega en PDF (``GUIA_DE_LLENADO_<CLAVE>.pdf``).
# ---------------------------------------------------------------------------------------------------------------------
FORMULARIO_JSON = RAIZ / "herramientas" / "formulario_registro.json"

# Texto con que empieza la opción del programa, el tipo de persona y la modalidad de cada caso en el formulario.
EJERCICIO_TXT = {
    "CC": "Capturando Carbono 2026", "MFS": "Manejo Forestal Sustentable 2026", "PS": "Plantaciones Sustentables 2026",
    "RHF": "Restauración Hidrológico-Forestal 2026", "PSA": "Pago por Servicios Ambientales Hidrológicos",
    "PEG": "Programa Estatal de Guardabosques 2026",
}
MODALIDAD_TXT = {
    "CC": "Reforestación", "MFS": "ETF 3.", "PS": "Concepto I.", "RHF": "Restauración Forestal Integral, Modalidad dos",
    "PSA": "Cuenca Alta", "PEG": "Apoyo monetario",
}
PARTICULARIDADES["CC_PERSONA_MORAL"] = [
    "Persona jurídico colectiva (moral): en «Nombre de la persona solicitante» va la razón social y el RFC es el de la "
    "sociedad; la CURP que se pide es la de la persona representante legal (no hay CURP de la sociedad).",
    "Se marca «Se solicita por medio de representante legal». Además de lo de persona física se entregan el acta "
    "constitutiva (CC-REQ-18) y el poder notarial vigente de la representante (CC-REQ-17); la identificación (CC-REQ-06) "
    "y la CURP (CC-REQ-08) son de la representante.",
    "El FO-PB-502 se llena con los datos de la representante legal, que es quien firma la solicitud y el contrato.",
    *PARTICULARIDADES["CC"][1:],
]
for _v, _i in list(CASOS.items()):
    if _i.get("programa", _v) != _v:
        for _tabla in (DATOS_PASO_31, FLUJO_DEMO, EJERCICIO_TXT, MODALIDAD_TXT, PARTICULARIDADES):
            _tabla.setdefault(_v, _tabla[_i["programa"]])
DATOS_PASO_31["CC_PERSONA_MORAL"] = {**DATOS_PASO_31["CC"], "tramos_propios": {
    **DATOS_PASO_31["CC"]["tramos_propios"],
    5: "La CURP con dígito erróneo se prueba en «CURP del representante legal» (la sociedad no tiene CURP).",
    14: "FO-PB-520-B estándar; firma la representante legal; 1ª ministración (70 %); sin cuenta del portal (la sociedad no "
        "tiene CURP): el aviso de término y el Informe Final FO-PB-509-A los registra la Delegación como entregas en "
        "ventanilla; verificación por `ver_amecameca`; 2ª ministración (30 %).",
}}
PRESTADOR_RFN = {  # din_prestador_selector: catálogo RFN (sistema/datos/tecnicos.json)
    "MFS": {"rfn": "RFN-L3-PF-V2-0145-2021", "nombre": "Ing. Raúl Antonio Ortega Villalobos", "libro": "3",
            "tipo": "Persona Física", "volumen": "II", "numero": "0145", "anio": "2021",
            "domicilio": "Av. Hidalgo 214, Col. Centro, Amecameca, Estado de México, C.P. 56900",
            "telefono": "5979781234", "correo": "raul.ortega@example.com"},
}
SELECTS_DE_LA_BASE = {"ejercicio", "tipo_persona", "modalidad", "municipio", "din_prestador_selector", "visita_tecnico",
                      "f502_dom_colonia_select"}  # la colonia sale del código postal (A-03)
# Técnico del catálogo ligado a cada cuenta de campo de la demostración (nucleo/demo.py). La visita se asigna a él para
# que la vea la cuenta con que se sigue la guía.
# Programas con visita de campo cuyo terreno declarado no llega por un requisito (``requisitos_terreno`` vacío en
# sistema/datos/formularios_programas.json): la guía sube el «Polígono del predio» en el registro (P-89).
PROGRAMAS_TERRENO_EN_REGISTRO = {"PS"}
TECNICO_DE_CUENTA = {"tec_amecameca": "Ing. Carlos Alberto Morales Reyes", "tec_valle": "Ing. Roberto Carlos Castañeda López"}
SIN_DATO = {"f502_red_social": "f502_sin_red_social",
            "f502_segundo_apellido": "f502_sin_segundo_apellido", "f502_telefono_fijo": "f502_sin_telefono_fijo"}


def _partir_nombre(completo):
    """«Nombre(s) Apellido1 Apellido2» → (nombres, apellido 1, apellido 2)."""
    p = completo.split()
    return " ".join(p[:-2]), p[-2], p[-1]


def valores_registro(clave, info):
    """Valor de cada campo del registro del caso de prueba (por nombre del campo del formulario)."""
    s = info["solicitante"]
    nucleo = info["tipo_persona"] == "nucleo_agrario"
    moral = info["tipo_persona"] == "juridica_colectiva"
    v = {
        "ejercicio": EJERCICIO_TXT[clave],
        "tipo_persona": "Núcleo agrario" if nucleo else ("Persona jurídico colectiva" if moral else "Persona física"),
        "modalidad": MODALIDAD_TXT[clave], "es_refrendo": False,
        "con_representante_legal": bool(info.get("con_representante_legal")),
        "calidad_juridica": "nucleo_agrario" if nucleo else s.get("calidad_juridica"), "grupo_prioritario": "ninguno",
        "solicitante_nombre": s["nombre"], "rfc": s.get("rfc"),
        # PEG: el contacto del núcleo es el del Guardabosque designado (el correo es obligatorio para el aviso)
        "telefono": s.get("telefono") or s.get("guardabosque", {}).get("telefono"),
        "correo": s.get("correo") or s.get("guardabosque", {}).get("correo"),
        "curp": None if nucleo or moral else s.get("curp"),
        "municipio": info["municipio"], "nombre_predio": info["predio"], "localidad": info["localidad"],
        "superficie_solicitada_ha": info["superficie_ha"], "declaratoria_aceptada": True,
    }
    com = s.get("comisariado")
    if com:
        v["representante"] = com["presidente"]
        for cargo in ("presidente", "secretario", "tesorero"):
            nom, ap1, ap2 = _partir_nombre(com[cargo])
            v.update({f"com_{cargo}_nombre": nom, f"com_{cargo}_primer_apellido": ap1,
                      f"com_{cargo}_segundo_apellido": ap2, f"com_{cargo}_curp": com[f"{cargo}_curp"]})
    seg = s.get("segunda_beneficiaria")
    if seg:
        v.update({"seg_ben_cargo": seg.get("cargo"), "seg_ben_nombre": seg["nombre"],
                  "seg_ben_primer_apellido": seg["primer_apellido"], "seg_ben_segundo_apellido": seg["segundo_apellido"]})
    rep = s.get("representante")
    if rep:  # persona moral: nombre y CURP de la representante legal
        v.update({"representante": rep["nombre"], "representante_curp": rep["curp"]})
    persona = s.get("guardabosque") or rep or s  # FO-PB-502: la persona solicitante (o quien preside el núcleo); en PEG, el Guardabosque
    if persona.get("fecha_nacimiento"):
        f502 = s.get("fo_pb_502", {})
        dom = persona.get("domicilio", {})
        v.update({
            "f502_nombres": persona.get("nombres"), "f502_primer_apellido": persona.get("primer_apellido"),
            "f502_segundo_apellido": persona.get("segundo_apellido"), "f502_fecha_nacimiento": persona["fecha_nacimiento"],
            "f502_sexo": persona["sexo"], "f502_estado_civil": persona.get("estado_civil"),
            "f502_grado_estudios": persona.get("grado_estudios"), "f502_tipo_identificacion": persona.get("tipo_identificacion"),
            "f502_folio_identificacion": persona.get("folio_identificacion"), "f502_nacionalidad": "Mexicana",
            "f502_entidad_nacimiento": "MC",
            "f502_telefono_fijo": f502.get("f502_telefono_fijo"), "f502_telefono_celular": f502.get("f502_celular"),
            "f502_correo": f502.get("f502_correo"), "f502_sin_red_social": True,
            "f502_dom_calle": dom.get("calle"), "f502_dom_num_ext": dom.get("num_ext"), "f502_sin_num_int": True,
            **_colonia_registro(dom), "f502_dom_entre_calle": "Benito Juárez", "f502_dom_y_calle": "Morelos",
            "f502_dom_referencia": "Frente a la plaza principal", "f502_dom_localidad": info["localidad"],
            "f502_dom_municipio": info["municipio"], "f502_dom_entidad": "Estado de México", "f502_dom_cp": dom.get("cp"),
            "f502_aviso_privacidad": True,
        })
    gb = s.get("guardabosque")
    if gb:  # PEG: Guardabosque designado, domicilio en un solo renglón, vigencia del órgano y criterios 8.1.2
        v.update({"beneficiaria_nombre": gb["nombre_completo"], "beneficiaria_curp": gb["curp"],
                  "beneficiaria_telefono": gb["telefono"],
                  "f502_dom_calle": f"{gb['domicilio']['calle']} {gb['domicilio']['num_ext']}",
                  "din_vigencia_representacion_inicio": s["vigencia_organo"]["inicio"],
                  "din_vigencia_representacion_fin": s["vigencia_organo"]["fin"],
                  "din_peg_criterio_indigena": True, "din_peg_criterio_sin_otro_apoyo": True,
                  "din_peg_criterio_bosque_agua": True})
    for k, valor in info["campos_programa"].items():
        if not isinstance(valor, list) and k != "prestador_rfn":
            v[f"din_{k}"] = valor
    psf = PRESTADOR_RFN.get(_prog(clave))
    if psf:
        v.update({"din_prestador_selector": f"[RFN {psf['rfn']}]", "din_psf_nombre": psf["nombre"],
                  "din_psf_rfn_libro": psf["libro"], "din_psf_rfn_tipo": psf["tipo"], "din_psf_rfn_volumen": psf["volumen"],
                  "din_psf_rfn_numero": psf["numero"], "din_psf_rfn_anio": psf["anio"], "din_psf_domicilio": psf["domicilio"],
                  "din_psf_telefono": psf["telefono"], "din_psf_correo": psf["correo"]})
    return {k: x for k, x in v.items() if x not in (None, "")}


def _colonia_registro(dom):
    """A-03 (W-51): la colonia es una lista que se llena con el código postal (catálogo SEPOMEX local). Si la colonia del
    caso está en la lista del CP se elige; si no, «Otra (escribir)» y se escribe."""
    ruta = SISTEMA / "datos" / "asentamientos_edomex.json"
    codigos = json.loads(ruta.read_text(encoding="utf-8")).get("codigos", {}) if ruta.exists() else {}
    colonia = dom.get("colonia")
    if colonia and colonia in (codigos.get(str(dom.get("cp")), {}).get("colonias") or []):
        return {"f502_dom_colonia_select": colonia, "f502_dom_colonia": None}
    return {"f502_dom_colonia_select": "__otra__", "f502_dom_colonia": colonia}


def _texto_opcion(campo, valor):
    """Cómo se ve la opción elegida en la pantalla."""
    for o in campo.get("opciones", []):
        if o.get("v") == str(valor) or (campo["name"] in SELECTS_DE_LA_BASE and o["t"].startswith(str(valor))):
            return o["t"]
    if campo["name"] in SELECTS_DE_LA_BASE:
        return str(valor)
    raise ValueError(f"El valor «{valor}» no es una opción de {campo['name']} ({[o.get('v') for o in campo['opciones']]})")


def _ext_requisito(rc):
    return {"PEG-REQ-17": ".jpg", "MFS-REQ-17": ".zip"}.get(rc, ".pdf")


def archivos_registro(secciones, clave=None):
    """[(clave del requisito, nombre del archivo, obligatorio)] en el orden en que el formulario pide los archivos,
    con el número e inciso de casilla de la sección IV del formato del programa (§6.1)."""
    obligatorio = {r["clave"]: r["obligatorio"] for s in secciones for r in s["requisitos"]}
    casillas = _mapa_casillas_formato().get(_prog(clave), {}) if clave else {}
    salida = []
    for s in secciones:
        for c in s["campos"]:
            if c["name"].startswith("doc_archivo_") and not c["name"].startswith("doc_archivo_pb_"):
                rc = c["requisito"]
                n = len(salida) + 1
                cas = casillas.get(rc)
                pref = f"{n:02d}_casilla_{cas}_" if cas else f"{n:02d}_"
                salida.append((rc, f"{pref}{rc}{'' if obligatorio[rc] else '_opcional'}{_ext_requisito(rc)}", obligatorio[rc]))
    return salida


def llenado_registro(clave, info, secciones):
    """Pasos del registro en el orden de la pantalla: [{seccion, name, etiqueta, mostrar, enviar, archivo, ...}].

    ``mostrar`` es lo que la guía dice que se capture; ``enviar`` es el valor que manda el formulario (lo usa
    ``revisar_formulario_registro.py`` para comprobar la guía contra el registro real)."""
    valores = valores_registro(clave, info)
    extra31 = DATOS_PASO_31[clave]
    grupos_elegidos = set(extra31.get("grupos_prioritarios", []))
    obligatorio = {r["clave"]: r["obligatorio"] for s in secciones for r in s["requisitos"]}
    archivo_de = {rc: f"01_registro/{nombre}" for rc, nombre, _ in archivos_registro(secciones, clave)}
    estado_de = {}
    pasos = []
    for s in secciones:
        for c in s["campos"]:
            nombre, tipo = c["name"], c["tipo"]
            etiqueta = c["etiqueta"]
            if nombre.startswith("seg_ben_") and "beneficiaria" not in etiqueta:
                etiqueta = f"Segunda persona beneficiaria — {etiqueta}"
            elif nombre.startswith("beneficiaria_") and "Guardabosque" not in etiqueta:
                etiqueta = f"Guardabosque designado — {etiqueta}"
            if len(etiqueta) > 140:  # la declaratoria: basta su título
                etiqueta = etiqueta.split(":")[0].strip() + ": (texto completo en la pantalla)"
            paso = {"seccion": s["titulo"], "name": nombre, "etiqueta": etiqueta, "obligatorio": c["obligatorio"]}
            if nombre == "grupos_prioritarios" and tipo == "checkbox":
                val_cb = c.get("value") or ""
                if val_cb in grupos_elegidos:
                    paso.update(enviar=val_cb, mostrar=f"Marcar ({etiqueta})")
                else:
                    paso.update(enviar=None, mostrar="Sin marcar")
            elif nombre == "f502_dom_num_int":
                paso.update(enviar=None, opcional=True, mostrar="Dejar vacío (opcional; FO-PB-502 imprime «S/N»)")
            elif nombre == "poligono_predio_archivo":
                mun = info["municipio"].lower().replace(" ", "_")
                if _prog(clave) in PROGRAMAS_TERRENO_EN_REGISTRO:
                    # PS no tiene requisito de croquis o plano: sin este archivo la visita no se puede asignar (P-89).
                    ruta_terreno = f"02_visita_tecnica/terreno_declarado_{mun}.geojson"
                    paso.update(enviar=ruta_terreno, mostrar=f"Subir {ruta_terreno} (sin él no se puede asignar la visita de campo)")
                else:
                    paso.update(enviar=None, opcional=True,
                                mostrar=f"Opcional en ventanilla (o sube 02_visita_tecnica/poligono_valido_{mun}.geojson para vista previa)")
            elif nombre in ("visita_tecnico", "visita_fecha", "visita_lugar"):
                paso.update(enviar=None, opcional=True, mostrar={
                    "visita_tecnico": f"Opcional: {info['tecnico_sugerido'][:80]}",
                    "visita_fecha": "Opcional: fecha de cita de visita (si queda vacía el acuse imprime «Fecha por confirmar»)",
                    "visita_lugar": f"Opcional: Cabecera municipal de {info['municipio']}",
                }[nombre])
            elif nombre.startswith("doc_estado_"):
                rc = nombre.removeprefix("doc_estado_")
                opciones = [o["v"] for o in c["opciones"]]
                # Los opcionales no se entregan: desde A-07 (W-51) su lista trae un valor vacío («sin entregar») en lugar
                # de «No aplica»; antes la guía subía todos, incluso el contrato de usufructo de una persona propietaria.
                if obligatorio[rc]:
                    estado = "entregado"
                elif "" in opciones:
                    estado = ""
                else:
                    estado = "no_aplica" if "no_aplica" in opciones else "entregado"
                estado_de[rc] = estado
                paso.update(requisito=rc, enviar=estado, mostrar=_texto_opcion(c, estado))
            elif nombre.startswith("doc_archivo_pb_") or nombre.startswith("doc_obs_"):
                continue
            elif nombre.startswith("doc_archivo_"):
                rc = nombre.removeprefix("doc_archivo_")
                paso["requisito"] = rc
                if estado_de.get(rc) == "entregado":
                    paso.update(enviar=archivo_de[rc], archivo=archivo_de[rc], mostrar=archivo_de[rc])
                else:
                    paso.update(enviar=None, mostrar=f"No se sube (queda en {archivo_de[rc]} por si quieres probarlo)")
            elif nombre.startswith("doc_fecha_"):
                rc = nombre.removeprefix("doc_fecha_")
                paso["requisito"] = rc
                if "PROBOSQUE" in (c.get("etiqueta") or ""):
                    # D-149: es la fecha de «Ya obra en PROBOSQUE»; se habilita solo con esa casilla y la guía sube el archivo.
                    paso.update(enviar=None, mostrar="Dejar vacío (solo se usa si en lugar de subir el archivo marcas "
                                                     "«Ya obra en PROBOSQUE»)")
                elif estado_de.get(rc) == "entregado":
                    paso.update(enviar="{hoy}", mostrar="Fecha de hoy (el documento no puede tener más de 3 meses)")
                else:
                    paso.update(enviar=None, mostrar="")
            elif nombre.startswith("firma_"):
                paso.update(enviar=None, opcional=True, mostrar={
                    "firma_firmante_nombre": "Opcional. Déjalo como aparece (la persona servidora pública que recibe)",
                    "firma_rfc_curp": "Opcional. Se llena solo al leer el certificado",
                    "firma_cer": "Opcional: ../firma_electronica/certificado_prueba_probosque.cer",
                    "firma_key": "Opcional: ../firma_electronica/llave_privada_prueba_probosque.key",
                    "firma_contrasena": "Opcional: Probosque2026 (sin e.firma el acuse lleva el sello de integridad)",
                }.get(nombre, "Opcional"))
            else:
                valor = valores.get(nombre)
                if valor is None or valor is False:
                    if tipo == "checkbox":
                        paso.update(enviar=None, mostrar="Sin marcar")
                    else:
                        paso.update(enviar=None, mostrar="Dejar vacío")
                elif tipo == "checkbox":
                    paso.update(enviar="on", mostrar="Marcar")
                elif tipo == "select":
                    paso.update(enviar=str(valor), mostrar=_texto_opcion(c, valor))
                elif tipo == "date":  # el navegador la muestra como dd/mm/aaaa
                    a, m, d = str(valor).split("-")
                    paso.update(enviar=str(valor), mostrar=f"{d}/{m}/{a}")
                else:
                    paso.update(enviar=str(valor), mostrar=str(valor))
            pasos.append(paso)
    marcados = {p["name"] for p in pasos if p.get("enviar") == "on"}
    for p in pasos:  # campos con su casilla «Sin …» (red social, número interior, segundo apellido, teléfono fijo)
        casilla = SIN_DATO.get(p["name"])
        if casilla in marcados and p.get("enviar") is None:
            p.update(obligatorio=False, mostrar="Dejar vacío (se marca la casilla «Sin …»)")
    faltan = [p["name"] for p in pasos if p["obligatorio"] and p.get("enviar") is None and not p.get("opcional")
              and not p["name"].startswith("doc_") and p["mostrar"] in ("Dejar vacío", "Sin marcar")]
    if faltan:
        raise ValueError(f"{clave}: la guía deja vacíos campos obligatorios: {faltan}")
    return pasos


def _slug(texto):
    import unicodedata

    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return "_".join("".join(ch if ch.isalnum() else " " for ch in t).split())[:40]


def _en_linea(texto):
    """Texto de las tablas de flujo (con `código` y **negritas**) a HTML."""
    import html as _html
    import re

    t = _html.escape(texto, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)


ESTILO_GUIA = """
@page { size: Letter; margin: 1.6cm 1.5cm 1.7cm 1.5cm;
  @bottom-center { content: "Guía de llenado · página " counter(page) " de " counter(pages); font-size: 7.5pt; color: #666; } }
html { font-family: "DejaVu Sans", sans-serif; font-size: 8.8pt; line-height: 1.38; color: #1c1c1c; }
h1 { font-size: 17pt; color: #173429; margin: 0 0 .2em; }
.sub { color: #555; margin-bottom: .8em; }
h2 { font-size: 12.5pt; color: #173429; border-bottom: 1.5px solid #2A6F4B; padding-bottom: 2px; margin-top: 1.3em; break-after: avoid; }
h3 { font-size: 10pt; color: #2A6F4B; margin: 1em 0 .3em; break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: .3em 0 .8em; font-size: 8pt; }
th { background: #173429; color: #fff; text-align: left; padding: 3px 5px; }
td { border-bottom: 1px solid #ddd; padding: 3px 5px; vertical-align: top; }
tr { break-inside: avoid; }
td.n { width: 1.6em; color: #666; text-align: right; }
td.v { font-weight: bold; }
td.vacio { color: #888; font-weight: normal; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 7.6pt; background: #eef3ef; padding: 0 2px; }
code.folio { white-space: nowrap; font-size: 7pt; }
.caja { border: 1px solid #c8d5cb; background: #f5faf6; padding: 6px 9px; margin: .5em 0; break-inside: avoid; }
.aviso { border-left: 3px solid #c99a2e; background: #fdf7e8; padding: 5px 9px; margin: .5em 0; break-inside: avoid; }
ol, ul { margin: .3em 0 .6em 1.3em; padding: 0; } li { margin: .15em 0; }
"""


def _tabla(encabezados, renglones, clases=None, anchos=None):
    import html as _html

    cab = "".join(f"<th{f' style=width:{anchos[i]}' if anchos else ''}>{_html.escape(h)}</th>" for i, h in enumerate(encabezados))
    cuerpo = []
    for r in renglones:
        celdas = []
        for i, celda in enumerate(r):
            clase = (clases or {}).get(i, "")
            if isinstance(celda, tuple):  # (html, clase)
                celda, clase = celda
            celdas.append(f"<td class='{clase}'>{celda}</td>")
        cuerpo.append("<tr>" + "".join(celdas) + "</tr>")
    return f"<table><thead><tr>{cab}</tr></thead><tbody>{''.join(cuerpo)}</tbody></table>"


def plan_de_carpetas(clave, info, secciones, descripciones_variaciones=None):
    """Carpetas del programa en el orden en que se usan (Paso 31 · §6.1):
    00_convocatoria/, 01_registro/ (+ 01_registro/faltante/), 02_visita_tecnica/ (salvo PEG),
    NN_<etapa>/, complementarios/, variaciones/, antecedentes/ y pruebas_negativas/."""
    import re

    mun = info["municipio"].lower().replace(" ", "_")
    extra31 = DATOS_PASO_31[clave]
    rc_falt, desc_falt = extra31["faltante_tramo7"]
    reg_docs = archivos_registro(secciones, clave)
    nombre_falt = next((n for rc, n, _ in reg_docs if rc == rc_falt), f"faltante_{rc_falt}.pdf")

    carpetas = [
        ("00_convocatoria", "Tramo 1 · Ficha pública de la convocatoria 2026 y enlaces oficiales",
         [(f"ficha_convocatoria_{clave}.pdf", f"Referencia de la ficha pública de {_prog(clave)} (/convocatorias/{_prog(clave)}/)")]),
        ("01_registro", "Tramos 2–7 · Documentos de la sección IV del formato, numerados como las casillas",
         [(nombre, f"{rc}{'' if oblig else ' (condicional u opcional)'}") for rc, nombre, oblig in reg_docs]),
        ("01_registro/faltante", "Tramo 8 · Documento obligatorio que se entrega después del aviso de faltantes",
         [(f"entrega_faltante_{nombre_falt}", f"{desc_falt} ({rc_falt})")]),
    ]
    if info["usa_poligono"]:
        carpetas.append(
            ("02_visita_tecnica", "Tramo 9 · Visita técnica desde /campo/: puntos, fotos, polígonos (GeoJSON/KML/SHP) y constancia",
             [(f"puntos_visita_tecnica_{mun}.csv", "Tabla de vértices WGS84 y UTM 14N para captura en /campo/"),
              ("foto_evidencia_campo.jpg", "Foto de evidencia de la visita técnica de campo"),
              (f"terreno_declarado_{mun}.geojson", "Polígono del terreno declarado (para cargar en Documentos / vista previa)"),
              (f"poligono_valido_{mun}.geojson", "Polígono del predio en GeoJSON"),
              (f"poligono_valido_{mun}.kml", "El mismo polígono en KML"),
              (f"poligono_valido_{mun}.zip", "El mismo polígono en Shapefile (.zip)"),
              (f"poligono_tecnico_coincide_{mun}.geojson", "Polígono levantado en campo (coincide: unos 4 % menos)"),
              (f"constancia_visita_esperada_{clave}.pdf", "Referencia de la Constancia de visita técnica de campo"),
              (f"minuta_visita_tecnica_{clave}.pdf", "Minuta de la visita técnica de campo (soporte adicional)")]),
        )
    descripcion = dict(info["docs_etapas_posteriores"])
    usados = {}
    for i, (etapa, *_resto) in enumerate(FLUJO_DEMO[clave], 1):
        que = _resto[3]
        for archivo in re.findall(r"documentos/([\w.\-]+\.\w+)", que):
            if clave == "PEG" and archivo.startswith("reporte_mensual_"):
                for mes, _, _ in REPORTES_PEG:
                    usados[f"reporte_mensual_{mes}_PEG.pdf"] = (i, etapa)
            else:
                usados.setdefault(archivo, (i, etapa))
    por_paso = {}
    for archivo, (i, etapa) in usados.items():
        por_paso.setdefault((i, etapa), []).append(archivo)
    secuencia_num = 3 if info["usa_poligono"] else 2
    for (i, etapa), archivos in sorted(por_paso.items()):
        carpetas.append((f"{secuencia_num:02d}_{_slug(etapa)}", f"Etapa posterior · {etapa}",
                         [(a, descripcion.get(a, a)) for a in archivos]))
        secuencia_num += 1
    sobrantes = [(a, d) for a, d in info["docs_etapas_posteriores"] if a not in usados]
    if sobrantes:
        carpetas.append(("complementarios", "Documentos de etapas posteriores para seguir con tu propio folio", sobrantes))
    if descripciones_variaciones:
        carpetas.append((
            "variaciones",
            "Archivos adicionales para probar otras variaciones de perfil, modalidad, refrendo y etapas del programa",
            descripciones_variaciones,
        ))
    carpetas.append(("antecedentes", "Tramo 15 · Casos de seguimiento de años anteriores (procede y no procede)",
                     [(f"antecedentes_{clave}.json", "Datos estructurados de los casos procede y no procede"),
                      (f"guia_antecedentes_{clave}.pdf", "Resumen de comprobación de antecedentes 2023–2025")]))
    negativos = [
        ("archivo_extension_no_permitida.txt", "Extensión que el sistema no admite"),
        ("documento_vacio.pdf", "PDF de 0 bytes (debe rechazarse)"),
        ("pdf_falso.pdf", "Texto plano con extensión .pdf (debe rechazarse por firma mágica)"),
        ("foto_sin_coordenadas.jpg", "Foto JPEG sin EXIF GPS (se acepta en campo marcando «sin coordenadas»)"),
        ("texto_largo.txt", "Texto de 10 000 caracteres para campo de texto (error de longitud, nunca 500)"),
    ]
    if info["usa_poligono"]:
        negativos += [
            ("poligono_otra_delegacion.geojson", f"Polígono ubicado en otra Delegación ({extra31['municipio_otra_delegacion']}: bloqueo por jurisdicción)"),
            ("poligono_fuera_municipio_toluca.geojson", "Polígono fuera del municipio del predio"),
            ("poligono_invalido_autocruce.geojson", "Polígono con autocruce (geometría inválida)"),
            (f"poligono_tecnico_con_diferencias_{mun}.geojson", "Visita con diferencias (~25 % menos, supera umbral de 10 %)"),
            (f"poligono_cambio_lugar_{mun}.geojson", "Polígono desplazado ~700 m (cambio de lugar)"),
        ]
        if clave == "PS":
            negativos.append(("poligono_1ha_tres_partes.geojson", "1 ha dividida en 3 polígonos (máximo 2 para <= 1 ha, ROP 7.2 crit. 2)"))
        if clave == "RHF":
            negativos.append(("poligono_parte_02ha.geojson", "Polígono con una parte de 0.20 ha (mínimo 0.25 ha por parte, ROP 8.1.1.1 c)"))
    carpetas.append(("pruebas_negativas", "Archivos que el sistema debe rechazar o señalar (§6.3)", negativos))
    ruta = {a: f"{carpeta}/{a}" for carpeta, _, archivos in carpetas for a, _ in archivos}
    return carpetas, ruta


def _reescribir_rutas(texto, ruta):
    import re

    texto = re.sub(r"documentos/([\w.\-]+\.\w+)", lambda m: ruta.get(m.group(1), m.group(0)), texto)
    return texto.replace("`documentos/`", "`complementarios/`")


def _c(clave, campo, valor, obligatorio=True, archivo=False, nota=""):
    """Un renglón de la tabla de un paso: ``clave`` es el nombre del campo para el recorrido automático."""
    return {"clave": clave, "campo": campo, "obligatorio": obligatorio, "valor": valor, "archivo": archivo, "nota": nota}


def operacion_de(clave, info):
    """C-03 (W-51): del registro al cierre con **el mismo folio**, pantalla por pantalla y campo por campo.

    Cada paso es ``{id, quien, donde, campos, boton, resultado}``. Los valores ``{hoy}`` y ``{manana}`` son la fecha del
    día en que se prueba; ``{folio}`` es el folio que dio el registro. El recorrido automático
    ``sistema/pruebas/e2e/test_guia_<clave>.py`` lee estos mismos valores de ``datos_captura.json``.
    Devuelve ``None`` para los programas cuya guía aún no se detalla así."""
    if clave == "PEG":
        return _operacion_peg(info)
    if clave == "PS":
        return _operacion_ps(info)
    if _prog(clave) != "CC":
        return None
    s = info["solicitante"]
    deleg, direc, tec = info["usuario_ventanilla"], info["usuario_direccion"], "tec_amecameca"
    pasos = [
        {"id": "visita_asignar", "quien": deleg, "donde": "Expediente de tu folio → pestaña «Ubicación» → «Asignar técnico del catálogo para visita de campo»",
         "campos": [
             _c("modo", "¿Quién hará la visita?", "Elegir a un técnico"),
             _c("tecnico", "Técnico del catálogo", TECNICO_DE_CUENTA[tec], nota=f"es quien entra con {tec}"),
             _c("fecha_programada", "Fecha programada", "{manana}"),
             _c("lugar_reunion", "Lugar de reunión", "Cabecera municipal de Amecameca"),
         ],
         "boton": "Asignar visita de campo",
         "resultado": "La tarjeta dice el técnico y la fecha; la visita aparece en «Visitas técnicas de campo por realizar» de la bandeja."},
        {"id": "visita_campo", "quien": tec, "donde": "Entra directo a /campo/ → la tarjeta de tu folio → «Abrir visita y levantar polígono»",
         "campos": [
             _c("importar", "Importar archivo (GeoJSON, KML, SHP .zip o CSV de puntos)", "02_visita_tecnica/puntos_visita_tecnica_amecameca.csv",
                archivo=True, nota="la tabla de vértices se llena con 4 puntos"),
             _c("confirmaciones", "Confirmaciones de campo", "Sí en cada una", nota="y las mediciones que pida: densidad 72.5 %, edad 6 años, cobertura «Plantación maderable»"),
             _c("resultado", "Resultado *", "Verificado: coincide con el terreno declarado"),
         ],
         "boton": "Cerrar visita y generar constancia + GeoJSON/KML/SHP",
         "resultado": "«Visita cerrada»; quedan la constancia de visita técnica y el polígono en GeoJSON, KML y SHP (unas 9.99 ha)."},
        {"id": "enviar_direccion", "quien": deleg, "donde": "Expediente → pestaña «Requisitos»", "campos": [],
         "boton": "Enviar expediente digital a la Dirección",
         "resultado": "Estado «En revisión de la Dirección» y acuse de envío en «Documentos y acuses»."},
        {"id": "validar", "quien": direc, "donde": "Bandeja → tu folio → «Validar expediente»", "campos": [],
         "boton": "Validar expediente",
         "resultado": "Estado «Validado · en dictamen». (Variante opcional: marcar un requisito como «Faltante» con su observación y «Emitir aviso de faltantes»; la Delegación registra la notificación, lo entrega y reenvía.)"},
        {"id": "dictamen_tecnico", "quien": direc, "donde": "Expediente → pestaña «Dictámenes» → «Elaborar dictamen técnico»",
         "campos": [
             _c("criterios", "Lista de verificación", "«Cumple» en los criterios que no vienen resueltos", nota="los resueltos con la base o en campo traen su nota"),
             _c("resultado", "Resultado del dictamen técnico", "Factible"),
             _c("superficie_factible_ha", "Superficie factible (ha)", "9.5", nota="no mayor que el polígono levantado"),
             _c("motivo", "Motivo", "Reforestación con densidad suficiente."),
         ],
         "boton": "Registrar dictamen técnico",
         "resultado": "Resumen «Factible» y PDF DT-CC-2026-…; el estado sigue «Validado · en dictamen» hasta el jurídico."},
        {"id": "dictamen_juridico", "quien": "juridica", "donde": "Expediente → pestaña «Dictámenes» → «Elaborar dictamen jurídico»",
         "campos": [
             _c("documentos", "¿Válido? de cada documento legal", "Sí en todos"),
             _c("tipo_documento", "Tipo de documento (renglón de propiedad)", "Escritura pública",
                nota="CC-REQ-10 admite varios tipos; si viene uno precargado, cámbialo a este"),
             _c("titular_coincide", "¿Está a nombre del titular?", "Sí"),
             _c("superficie_documento_ha", "Superficie que ampara (ha)", "10"),
             _c("hay_conflicto", "Hay conflicto de propiedad, posesión o representación", "Sin marcar", obligatorio=False),
             _c("resultado", "Resultado del dictamen jurídico", "Procedente"),
             _c("motivo", "Motivo", "Documentación legal vigente."),
         ],
         "boton": "Registrar dictamen jurídico",
         "resultado": "Cotejo «Sin coincidencias», resumen «Procedente», PDF DJ-CC-2026-… y estado «Dictaminada»."},
        {"id": "comite_sesion", "quien": "comite", "donde": "Menú «Dictamen y Comité» → «Sesiones del Comité» → «Nueva sesión de aprobación»",
         "campos": [
             _c("ejercicio", "Programa y ejercicio", "Capturando Carbono 2026"),
             _c("caracter", "Carácter", "Ordinaria"),
             _c("inmediata", "Sesión inmediata (solo demostración)", "Marcar"),
             _c("presupuesto", "Presupuesto disponible", "5000000", nota="alcanza para tu folio y los de la demostración"),
             _c("lugar", "Lugar o plataforma digital", "Sala de juntas de PROBOSQUE, Metepec"),
             _c("orden_del_dia", "Orden del día (un punto por renglón)", "Lista de asistencia y quórum\nAprobación de listados\nAutorización de publicación"),
         ],
         "boton": "Crear sesión",
         "resultado": "La sesión dice «Sesión demostrativa», trae el orden del día y el listado propuesto en PDF, la convocatoria enviada y tu folio en «Personas beneficiarias»."},
        {"id": "comite_acta", "quien": "comite", "donde": "La misma sesión → «Acta de la sesión»",
         "campos": [
             _c("asistentes", "Lista de asistencia", "«Agregar a todos»", nota="el quórum se calcula solo"),
             _c("sentido", "Sentido de la votación", "Aprobado por unanimidad"),
             _c("autoriza_publicacion", "Se autoriza la publicación de los listados", "Marcar"),
         ],
         "boton": "Registrar acta con los listados aprobados",
         "resultado": "«Acta registrada», «Autorización de publicación: Sí» y tu folio en estado «Aprobada»."},
        {"id": "publicacion", "quien": direc, "donde": "Bandeja → panel «Por publicar» → la sesión", "campos": [],
         "boton": "Publicar los listados",
         "resultado": "Acuse AC-… de la publicación; tu folio aparece en /contrato/resultados/ (sin sesión) y pasa a «Resultados publicados»."},
        {"id": "notificacion", "quien": deleg, "donde": "Expediente → botón «Notificar a la persona beneficiaria»",
         "campos": [
             _c("medio", "Medio (renglón «Resultados»)", "En persona, en la Delegación o en el predio",
                nota="la «Cita a firma del contrato» es otro renglón: regístrala igual cuando la entregues"),
             _c("observaciones", "Observaciones", "Se entregó en la ventanilla de la Delegación.", obligatorio=False),
         ],
         "boton": "Registrar notificación",
         "resultado": "«Notificación registrada» y estado «Persona beneficiaria notificada»."},
        {"id": "modelo_contrato", "quien": f"{direc} y juridica", "donde": "Expediente → «Elaborar el contrato»: si dice que no hay modelo validado, «Modelos de contrato»",
         "campos": [
             _c("programa", f"{direc}: renglón del modelo", "CC 2026", nota="«Abrir» la plantilla base de Capturando Carbono (trae la marca «BORRADOR – modelo por validar»)"),
             _c("base_ejercicio", f"{direc}: si no hay renglón de CC 2026, «Crear plantilla base» con", "Capturando Carbono 2026", obligatorio=False),
             _c("texto", f"{direc}: Cambiar el texto", "Borra la línea «BORRADOR – modelo por validar»", nota="«Guardar versión nueva»"),
             _c("decision", "juridica: el mismo modelo (panel «Modelos de contrato por validar» de su bandeja) · Decisión", "Validar"),
             _c("observaciones", "juridica: Observaciones", "Cláusulas conformes con las Reglas de Operación."),
         ],
         "boton": "Registrar la revisión",
         "resultado": "La versión del modelo queda «Validada»; el modelo deja de decir «BORRADOR»."},
        {"id": "contrato", "quien": direc, "donde": "Expediente → «Elaborar el contrato»",
         "campos": [
             _c("lugar_celebracion", "Lugar de celebración", f"{info['municipio']}, Estado de México",
                nota="viene «Ciudad de México»: cámbialo por la localidad donde se firmará"),
             _c("fecha_hora_celebracion", "Fecha y hora de celebración", "{ahora}", nota="viene llena; déjala"),
         ],
         "boton": "Elaborar el contrato; después, en la pestaña «Contrato», «Enviar a la Delegación»",
         "resultado": "Contrato «Elaborado» y acuse AC-… del envío; estado «Contrato en la Delegación · por firmar»."},
        {"id": "firma", "quien": deleg, "donde": "Expediente → «Registrar la firma del contrato»",
         "campos": [
             _c("firmante_nombre", "Nombre de quien firma", s["nombre"]),
             _c("verificacion", "Puntos de verificación", "Marcar todos"),
             _c("archivo", "Contrato firmado (PDF)", "03_firma/contrato_firmado_CC.pdf", archivo=True),
         ],
         "boton": "Registrar la firma",
         "resultado": "«Contrato firmado»; en «Documentos y acuses» aparece el acuse «Acceso al portal de personas beneficiarias» con dos códigos (acceso y consulta)."},
        {"id": "oficio_cuenta", "quien": deleg, "donde": "Bandeja → aviso «Contratos firmados por emitir el oficio de solicitud de pago» → tu folio (pestaña «Pagos»)",
         "campos": [_c("comprobante", "Comprobante de la cuenta bancaria", "04_oficio_y_cuenta/comprobante_cuenta_bancaria_CC.pdf", archivo=True)],
         "boton": "«Emitir el oficio de solicitud de pago»; después sube el comprobante (el número de cuenta se llena solo) y «Guardar»",
         "resultado": "Oficio OFP-CC-2026-… y «Recibido el …» en el comprobante."},
        {"id": "solicitud_m1", "quien": direc, "donde": "Expediente → «Solicitar la ministración 1»", "campos": [],
         "boton": "Enviar la solicitud a Administración y Finanzas",
         "resultado": "«Enviada a Administración y Finanzas el …»; estado «Ministración solicitada»."},
        {"id": "pago_m1", "quien": "finanzas", "donde": "Expediente → «Revisar la solicitud de pago de la ministración 1»",
         "campos": [
             _c("aceptar", "Revisión", "«Aceptar la solicitud»", nota="después aparecen la referencia y la fecha"),
             _c("referencia", "Referencia", "SPEI-CC-2026-0001"),
             _c("fecha_pago", "Fecha del pago", "{hoy}"),
         ],
         "boton": "Registrar el pago",
         "resultado": "Ministración 1 «Pagada»; estado «Ministración pagada»."},
        {"id": "portal", "quien": "Persona beneficiaria (sin usuario del sistema)", "donde": "/portal/entrar/ → «Primer acceso»",
         "campos": [
             _c("curp", "CURP", s.get("curp", "")),
             _c("codigo", "Código de acceso", "El primero del acuse «Acceso al portal»", nota="pestaña «Documentos y acuses» del expediente"),
             _c("contrasena", "Contraseña y confirmación", "Bosque-Seguro-2026"),
             _c("aviso_termino", "Envío 1 · Tipo", "Aviso de término de actividades", nota="fecha del hecho: hoy; descripción: «Concluimos la reforestación del predio.»"),
             _c("informe_final", "Envío 2 · Tipo y archivo", "Informe Final · 05_comprobacion_en_ventanilla/informe_final_FO_PB_509_A.pdf", archivo=True),
         ],
         "boton": "Enviar a la Delegación (una vez por envío)",
         "resultado": "Dos envíos en la lista y estado «Comprobación enviada»."},
        {"id": "verificacion", "quien": deleg, "donde": "Expediente → pestaña «Ejecución»",
         "campos": [
             _c("revisar", "Envíos del portal", "«Marcar como revisado» en los dos"),
             _c("tipo_documento", "Verificación · Documento del resultado", "Minuta de verificación en campo"),
             _c("archivo", "Verificación · Archivo", "06_verificacion_en_campo/minuta_verificacion_campo_CC.pdf", archivo=True),
             _c("fecha_visita", "Fecha de la visita", "{hoy}"),
             _c("superficie_verificada", "Superficie verificada (ha)", "9.5"),
         ],
         "boton": "Registrar el resultado con su acuse",
         "resultado": "«Verificación registrada», «9.5 ha de 9.5» y estado «Verificada»."},
        {"id": "solicitud_m2", "quien": direc, "donde": "Expediente → «Solicitar la ministración 2»", "campos": [],
         "boton": "Enviar la solicitud a Administración y Finanzas",
         "resultado": "Soporte «Verificación en campo: Completo» y solicitud enviada."},
        {"id": "pago_m2", "quien": "finanzas", "donde": "Expediente → «Revisar la solicitud de pago de la ministración 2»",
         "campos": [
             _c("aceptar", "Revisión", "«Aceptar la solicitud»", nota="después aparecen la referencia y la fecha"),
             _c("referencia", "Referencia", "SPEI-CC-2026-0002"),
             _c("fecha_pago", "Fecha del pago", "{hoy}"),
         ],
         "boton": "Registrar el pago",
         "resultado": "Ministración 2 «Pagada»."},
        {"id": "cierre", "quien": direc, "donde": "Expediente → pestaña «Seguimiento»", "campos": [],
         "boton": "Cerrar el expediente",
         "resultado": "«Cerrado con resultados finales el …» con su acuse y estado «Ejercicio cerrado». Con eso la persona aparece en el padrón (/padron/) cuando se publica."},
    ]
    return _ajustar_persona_moral(pasos, info) if info["tipo_persona"] == "juridica_colectiva" else pasos


def _ajustar_persona_moral(pasos, info):
    """CC con persona moral: firma su representante legal y, como la sociedad no tiene CURP, no hay cuenta del portal
    (el acuse «Acceso al portal» solo da folio y código de consulta): el aviso de término y el Informe Final los
    registra la Delegación como entregas recibidas en ventanilla."""
    s, rep = info["solicitante"], info["solicitante"]["representante"]
    deleg = info["usuario_ventanilla"]
    for p in pasos:
        for c in p["campos"]:
            if p["id"] == "firma" and c["clave"] == "firmante_nombre":
                c.update(valor=rep["nombre"], nota=f"representante legal de {s['nombre']}")
        if p["id"] == "firma":
            p["resultado"] = ("«Contrato firmado»; en «Documentos y acuses» aparece el acuse «Acceso al portal de personas "
                              "beneficiarias» solo con el folio y el código de consulta (sin CURP no hay cuenta).")
            if p["id"] == "verificacion" and c["clave"] == "revisar":
                c.update(campo="Entregas de ventanilla", valor="No se marcan: solo se revisa lo que llega por el portal")
    n = next(n for n, p in enumerate(pasos) if p["id"] == "portal")
    pasos[n] = {
        "id": "entrega_ventanilla", "quien": deleg,
        "donde": "Expediente → pestaña «Ejecución» → «Registrar una entrega recibida en ventanilla»",
        "campos": [
            _c("aviso_termino", "Entrega 1 · Qué envía", "Aviso de término de actividades",
               nota="fecha del hecho: hoy; descripción: «Concluimos la reforestación del predio.»"),
            _c("informe_final", "Entrega 2 · Qué envía y archivo",
               "Informe Final · 05_comprobacion_en_ventanilla/informe_final_FO_PB_509_A.pdf", archivo=True),
            _c("persona_entrega", "Quién lo entrega", f"{rep['nombre']} (representante legal)"),
        ],
        "boton": "Registrar la entrega con su acuse (una vez por entrega)",
        "resultado": "Dos entregas con su acuse y estado «Comprobación enviada». La sociedad no tiene CURP: el sistema no le "
                     "crea cuenta del portal y el acuse «Acceso al portal» solo trae el folio y el código de consulta.",
    }
    return pasos

def _operacion_ps(info):
    """C-03 · PS con un solo folio: como CC hasta la firma; después, el Vale de Planta (Delegación) y su salida en el
    vivero, la ministración 1 (70 %), el aviso de término por el portal, la verificación con superficie y sobrevivencia,
    la ministración 2 (30 %) y el cierre. La planta propuesta es 1,100 piezas por ha × 3.8 ha factibles = 4,180."""
    s = info["solicitante"]
    deleg, direc, tec = info["usuario_ventanilla"], info["usuario_direccion"], "tec_amecameca"
    vivero = "Vivero Forestal de demostración (personal con usuario)"
    return [
        {"id": "visita_asignar", "quien": deleg, "donde": "Expediente de tu folio → pestaña «Ubicación» → «Asignar técnico del catálogo para visita de campo»",
         "campos": [
             _c("modo", "¿Quién hará la visita?", "Elegir a un técnico"),
             _c("tecnico", "Técnico del catálogo", TECNICO_DE_CUENTA[tec], nota=f"es quien entra con {tec}"),
             _c("fecha_programada", "Fecha programada", "{manana}"),
             _c("lugar_reunion", "Lugar de reunión", "Cabecera municipal de Tlalmanalco"),
         ],
         "boton": "Asignar visita de campo",
         "resultado": "La tarjeta dice el técnico y la fecha; la visita aparece en «Visitas técnicas de campo por realizar» de la bandeja."},
        {"id": "visita_campo", "quien": tec, "donde": "Entra directo a /campo/ → la tarjeta de tu folio → «Abrir visita y levantar polígono»",
         "campos": [
             _c("importar", "Importar archivo (GeoJSON, KML, SHP .zip o CSV de puntos)", "02_visita_tecnica/puntos_visita_tecnica_tlalmanalco.csv",
                archivo=True, nota="la tabla de vértices se llena con 4 puntos"),
             _c("confirmaciones", "Confirmaciones de campo", "Sí en cada una", nota="y las mediciones que pida, con valores que cumplan"),
             _c("tipo_cobertura", "Tipo de cobertura", "Terreno agropecuario o sin cobertura forestal",
                nota="se pide al contestar las confirmaciones; sin él la visita no se cierra"),
             _c("resultado", "Resultado *", "Verificado: coincide con el terreno declarado"),
         ],
         "boton": "Cerrar visita y generar constancia + GeoJSON/KML/SHP",
         "resultado": "«Visita cerrada»; quedan la constancia de visita técnica y el polígono en GeoJSON, KML y SHP (unas 4 ha)."},
        {"id": "enviar_direccion", "quien": deleg, "donde": "Expediente → pestaña «Requisitos»", "campos": [],
         "boton": "Enviar expediente digital a la Dirección",
         "resultado": "Estado «En revisión de la Dirección» y acuse de envío en «Documentos y acuses»."},
        {"id": "validar", "quien": direc, "donde": "Bandeja → tu folio → «Validar expediente»", "campos": [],
         "boton": "Validar expediente",
         "resultado": "Estado «Validado · en dictamen»."},
        {"id": "dictamen_tecnico", "quien": direc, "donde": "Expediente → pestaña «Dictámenes» → «Elaborar dictamen técnico»",
         "campos": [
             _c("criterios", "Lista de verificación", "«Cumple» en los criterios que no vienen resueltos", nota="los resueltos con la base o en campo traen su nota"),
             _c("resultado", "Resultado del dictamen técnico", "Factible"),
             _c("superficie_factible_ha", "Superficie factible (ha)", "3.8", nota="no mayor que el polígono levantado; con ella se calcula la planta"),
             _c("motivo", "Motivo", "Terreno apto para la plantación maderable."),
         ],
         "boton": "Registrar dictamen técnico",
         "resultado": "Resumen «Factible» y PDF DT-PS-2026-…; el estado sigue «Validado · en dictamen» hasta el jurídico."},
        {"id": "dictamen_juridico", "quien": "juridica", "donde": "Expediente → pestaña «Dictámenes» → «Elaborar dictamen jurídico»",
         "campos": [
             _c("documentos", "¿Válido? de cada documento legal", "Sí en todos"),
             _c("tipo_documento", "Tipo de documento (renglón de propiedad)", "Escritura pública",
                nota="si viene uno precargado, cámbialo a este"),
             _c("titular_coincide", "¿Está a nombre del titular?", "Sí"),
             _c("superficie_documento_ha", "Superficie que ampara (ha)", "4"),
             _c("hay_conflicto", "Hay conflicto de propiedad, posesión o representación", "Sin marcar", obligatorio=False),
             _c("resultado", "Resultado del dictamen jurídico", "Procedente"),
             _c("motivo", "Motivo", "Documentación legal vigente."),
         ],
         "boton": "Registrar dictamen jurídico",
         "resultado": "Cotejo «Sin coincidencias», resumen «Procedente», PDF DJ-PS-2026-… y estado «Dictaminada»."},
        {"id": "comite_sesion", "quien": "comite", "donde": "Menú «Dictamen y Comité» → «Sesiones del Comité» → «Nueva sesión de aprobación»",
         "campos": [
             _c("ejercicio", "Programa y ejercicio", "Plantaciones Sustentables 2026"),
             _c("caracter", "Carácter", "Ordinaria"),
             _c("inmediata", "Sesión inmediata (solo demostración)", "Marcar"),
             _c("presupuesto", "Presupuesto disponible", "5000000", nota="alcanza para tu folio y los de la demostración"),
             _c("lugar", "Lugar o plataforma digital", "Sala de juntas de PROBOSQUE, Metepec"),
             _c("orden_del_dia", "Orden del día (un punto por renglón)", "Lista de asistencia y quórum\nAprobación de listados\nAutorización de publicación"),
         ],
         "boton": "Crear sesión",
         "resultado": "La sesión dice «Sesión demostrativa», trae el orden del día y el listado propuesto en PDF y tu folio en «Personas beneficiarias»."},
        {"id": "comite_acta", "quien": "comite", "donde": "La misma sesión → «Acta de la sesión»",
         "campos": [
             _c("asistentes", "Lista de asistencia", "«Agregar a todos»", nota="el quórum se calcula solo"),
             _c("sentido", "Sentido de la votación", "Aprobado por unanimidad"),
             _c("autoriza_publicacion", "Se autoriza la publicación de los listados", "Marcar"),
         ],
         "boton": "Registrar acta con los listados aprobados",
         "resultado": "«Acta registrada», «Autorización de publicación: Sí» y tu folio en estado «Aprobada»."},
        {"id": "publicacion", "quien": direc, "donde": "Bandeja → panel «Por publicar» → la sesión", "campos": [],
         "boton": "Publicar los listados",
         "resultado": "Acuse AC-… de la publicación; tu folio aparece en /contrato/resultados/ (sin sesión) y pasa a «Resultados publicados»."},
        {"id": "notificacion", "quien": deleg, "donde": "Expediente → botón «Notificar a la persona beneficiaria»",
         "campos": [
             _c("medio", "Medio (renglón «Resultados»)", "En persona, en la Delegación o en el predio",
                nota="la «Cita a firma del contrato» es otro renglón: regístrala igual cuando la entregues"),
             _c("observaciones", "Observaciones", "Se entregó en la ventanilla de la Delegación.", obligatorio=False),
         ],
         "boton": "Registrar notificación",
         "resultado": "«Notificación registrada» y estado «Persona beneficiaria notificada»."},
        {"id": "modelo_contrato", "quien": f"{direc} y juridica", "donde": "Expediente → «Elaborar el contrato»: si dice que no hay modelo validado, «Modelos de contrato»",
         "campos": [
             _c("programa", f"{direc}: renglón del modelo", "PS 2026", nota="si existe, «Abrir» la plantilla base (trae la marca «BORRADOR – modelo por validar»)"),
             _c("base_ejercicio", f"{direc}: si no hay renglón de PS 2026, «Crear plantilla base» con", "Plantaciones Sustentables 2026", obligatorio=False),
             _c("texto", f"{direc}: Cambiar el texto", "Borra la línea «BORRADOR – modelo por validar»", nota="«Guardar versión nueva»"),
             _c("decision", "juridica: el mismo modelo (panel «Modelos de contrato por validar» de su bandeja) · Decisión", "Validar"),
             _c("observaciones", "juridica: Observaciones", "Cláusulas conformes con las Reglas de Operación."),
         ],
         "boton": "Registrar la revisión",
         "resultado": "La versión del modelo queda «Validada»; el modelo deja de decir «BORRADOR»."},
        {"id": "contrato", "quien": direc, "donde": "Expediente → «Elaborar el contrato»",
         "campos": [
             _c("lugar_celebracion", "Lugar de celebración", f"{info['municipio']}, Estado de México",
                nota="viene «Ciudad de México»: cámbialo por la localidad donde se firmará"),
             _c("fecha_hora_celebracion", "Fecha y hora de celebración", "{ahora}", nota="viene llena; déjala"),
         ],
         "boton": "Elaborar el contrato; después, en la pestaña «Contrato», «Enviar a la Delegación»",
         "resultado": "Contrato «Elaborado» y acuse AC-… del envío; estado «Contrato en la Delegación · por firmar»."},
        {"id": "firma", "quien": deleg, "donde": "Expediente → «Registrar la firma del contrato»",
         "campos": [
             _c("firmante_nombre", "Nombre de quien firma", s["nombre"]),
             _c("verificacion", "Puntos de verificación", "Marcar todos"),
             _c("archivo", "Contrato firmado (PDF)", "03_firma/contrato_firmado_PS.pdf", archivo=True),
         ],
         "boton": "Registrar la firma",
         "resultado": "«Contrato firmado»; en «Documentos y acuses» aparece el acuse «Acceso al portal de personas beneficiarias» con dos códigos (acceso y consulta)."},
        {"id": "vale_planta", "quien": deleg, "donde": "Bandeja → panel «Vales de Planta por entregar» → tu folio",
         "campos": [
             _c("propuesta", "Planta propuesta", "4180", nota="1,100 piezas por ha × 3.8 ha factibles; solo se revisa"),
             _c("vivero", "Vivero", vivero, nota="cámbialo: viene elegido otro vivero"),
             _c("pino_patula", "Pino patula (piezas)", "3000"),
             _c("oyamel", "Oyamel (piezas)", "1180"),
         ],
         "boton": "Entregar el vale",
         "resultado": "Vale VP-PS-2026-… con su vigencia («hasta el …»); estado «Vale de Planta entregado · por surtir»."},
        {"id": "salida_planta", "quien": "vivero", "donde": "Bandeja → panel «Vales por surtir» → «Abrir la salida de planta»",
         "campos": [
             _c("folio_vale", "Folio del vale", "El VP-PS-2026-… que dio el paso anterior", nota="«Validar el vale»"),
             _c("salida_1", "Salida 1 · Especie y cantidad", "Pino patula · 3000"),
             _c("salida_2", "Salida 2 · Especie y cantidad", "Oyamel · 1180"),
         ],
         "boton": "Registrar la salida (una vez por especie)",
         "resultado": "Las dos salidas en la lista y estado «Planta entregada»."},
        {"id": "oficio_cuenta", "quien": deleg, "donde": "Bandeja → aviso «Contratos firmados por emitir el oficio de solicitud de pago» → tu folio (pestaña «Pagos»)",
         "campos": [_c("comprobante", "Comprobante de la cuenta bancaria", "complementarios/comprobante_cuenta_bancaria_PS.pdf", archivo=True)],
         "boton": "«Emitir el oficio de solicitud de pago»; después sube el comprobante (el número de cuenta se llena solo) y «Guardar»",
         "resultado": "Oficio OFP-PS-2026-… y «Recibido el …» en el comprobante."},
        {"id": "solicitud_m1", "quien": direc, "donde": "Expediente → «Solicitar la ministración 1»", "campos": [],
         "boton": "Enviar la solicitud a Administración y Finanzas",
         "resultado": "«Enviada a Administración y Finanzas el …»; estado «Ministración solicitada»."},
        {"id": "pago_m1", "quien": "finanzas", "donde": "Expediente → «Revisar la solicitud de pago de la ministración 1»",
         "campos": [
             _c("aceptar", "Revisión", "«Aceptar la solicitud»", nota="después aparecen la referencia y la fecha"),
             _c("referencia", "Referencia", "SPEI-PS-2026-0001"),
             _c("fecha_pago", "Fecha del pago", "{hoy}"),
         ],
         "boton": "Registrar el pago",
         "resultado": "Ministración 1 (70 %) «Pagada»; estado «Ministración pagada»."},
        {"id": "portal", "quien": "Persona beneficiaria (sin usuario del sistema)", "donde": "/portal/entrar/ → «Primer acceso»",
         "campos": [
             _c("curp", "CURP", s.get("curp", "")),
             _c("codigo", "Código de acceso", "El primero del acuse «Acceso al portal»", nota="pestaña «Documentos y acuses» del expediente"),
             _c("contrasena", "Contraseña y confirmación", "Bosque-Seguro-2026"),
             _c("aviso_termino", "Envío · Tipo", "Aviso de término de actividades", nota="fecha del hecho: hoy; descripción: «Concluimos la plantación del predio.»"),
         ],
         "boton": "Enviar a la Delegación",
         "resultado": "«Envío registrado» con su acuse; aparece en «Mis envíos a la Delegación»."},
        {"id": "verificacion", "quien": deleg, "donde": "Expediente → pestaña «Ejecución»",
         "campos": [
             _c("revisar", "Envío del portal", "«Marcar como revisado»"),
             _c("tipo_documento", "Verificación · Documento del resultado", "Formato de verificación de conclusión de actividades en campo"),
             _c("archivo", "Verificación · Archivo", "complementarios/formato_verificacion_campo_PS.pdf", archivo=True),
             _c("fecha_visita", "Fecha de la visita", "{hoy}"),
             _c("superficie_verificada", "Superficie verificada (ha)", "3.8"),
             _c("sobrevivencia", "Sobrevivencia (%)", "85"),
         ],
         "boton": "Registrar el resultado con su acuse",
         "resultado": "«Verificación registrada», «3.8 ha de 3.8» y estado «Verificada»."},
        {"id": "solicitud_m2", "quien": direc, "donde": "Expediente → «Solicitar la ministración 2»", "campos": [],
         "boton": "Enviar la solicitud a Administración y Finanzas",
         "resultado": "Soporte «Verificación en campo: Completo» y solicitud enviada."},
        {"id": "pago_m2", "quien": "finanzas", "donde": "Expediente → «Revisar la solicitud de pago de la ministración 2»",
         "campos": [
             _c("aceptar", "Revisión", "«Aceptar la solicitud»", nota="después aparecen la referencia y la fecha"),
             _c("referencia", "Referencia", "SPEI-PS-2026-0002"),
             _c("fecha_pago", "Fecha del pago", "{hoy}"),
         ],
         "boton": "Registrar el pago",
         "resultado": "Ministración 2 (30 %) «Pagada»."},
        {"id": "cierre", "quien": direc, "donde": "Expediente → pestaña «Seguimiento»", "campos": [],
         "boton": "Cerrar el expediente",
         "resultado": "«Cerrado con resultados finales el …» con su acuse y estado «Ejercicio cerrado». Con eso la persona aparece en el padrón (/padron/) cuando se publica."},
    ]


def _operacion_peg(info):
    """C-03 · PEG con un solo folio: sin visita de campo ni superficie; tras la firma, el Guardabosque reporta su primer
    mes por el portal, la Delegación lo revisa, la Dirección de Protección Forestal lo evalúa y lo envía al CASPEG, que lo
    valida en una sesión inmediata de seguimiento; con eso se paga la ministración 1. Usa el modo piloto (D-146)."""
    deleg, direc = info["usuario_ventanilla"], info["usuario_direccion"]
    return [
        {"id": "enviar_direccion", "quien": deleg, "donde": "Expediente de tu folio → pestaña «Requisitos»", "campos": [],
         "boton": "Enviar expediente digital a la Dirección",
         "resultado": "Estado «En revisión de la Dirección» (PEG no lleva visita de campo)."},
        {"id": "validar", "quien": direc, "donde": "Bandeja → tu folio → «Validar expediente»", "campos": [],
         "boton": "Validar expediente", "resultado": "Estado «Validado · en dictamen»."},
        {"id": "dictamen_tecnico", "quien": direc, "donde": "Expediente → pestaña «Dictámenes» → «Elaborar dictamen técnico»",
         "campos": [
             _c("criterios", "Lista de verificación", "«Cumple» en los criterios que no vienen resueltos"),
             _c("resultado", "Resultado del dictamen técnico", "Factible", nota="PEG no pide superficie"),
             _c("motivo", "Motivo", "El núcleo agrario cumple los criterios de elegibilidad."),
         ],
         "boton": "Registrar dictamen técnico", "resultado": "Resumen «Factible» y PDF DT-PEG-2026-…."},
        {"id": "dictamen_juridico", "quien": "juridica", "donde": "Expediente → pestaña «Dictámenes» → «Elaborar dictamen jurídico»",
         "campos": [
             _c("documentos", "¿Válido? de cada documento legal", "Sí en todos"),
             _c("titular_coincide", "¿Está a nombre del titular?", "Sí", nota="si la pantalla lo pide"),
             _c("resultado", "Resultado del dictamen jurídico", "Procedente"),
             _c("motivo", "Motivo", "Documentación legal vigente."),
         ],
         "boton": "Registrar dictamen jurídico", "resultado": "Resumen «Procedente» y estado «Dictaminada»."},
        {"id": "comite_sesion", "quien": "comite", "donde": "Menú «Dictamen y Comité» → «Sesiones del Comité» → «Nueva sesión de aprobación»",
         "campos": [
             _c("ejercicio", "Programa y ejercicio", "Guardabosques"),
             _c("caracter", "Carácter", "Ordinaria"),
             _c("inmediata", "Sesión inmediata (solo demostración)", "Marcar"),
             _c("presupuesto", "Presupuesto disponible", "5000000"),
             _c("lugar", "Lugar o plataforma digital", "Sala de juntas de PROBOSQUE, Metepec"),
             _c("orden_del_dia", "Orden del día (un punto por renglón)", "Lista de asistencia y quórum\nAprobación de listados\nAutorización de publicación"),
         ],
         "boton": "Crear sesión", "resultado": "«Sesión demostrativa» con tu folio en «Personas beneficiarias»."},
        {"id": "comite_acta", "quien": "comite", "donde": "La misma sesión → «Acta de la sesión»",
         "campos": [
             _c("asistentes", "Lista de asistencia", "«Agregar a todos»"),
             _c("sentido", "Sentido de la votación", "Aprobado por unanimidad"),
             _c("autoriza_publicacion", "Se autoriza la publicación de los listados", "Marcar"),
         ],
         "boton": "Registrar acta con los listados aprobados", "resultado": "«Acta registrada» y tu folio «Aprobada»."},
        {"id": "publicacion", "quien": direc, "donde": "Bandeja → panel «Por publicar» → la sesión", "campos": [],
         "boton": "Publicar los listados", "resultado": "Acuse AC-… de la publicación."},
        {"id": "notificacion", "quien": deleg, "donde": "Expediente → botón «Notificar a la persona beneficiaria»",
         "campos": [
             _c("medio", "Medio (renglón «Resultados»)", "En persona, en la Delegación o en el predio",
                nota="la «Cita a firma del contrato» es otro renglón: regístrala igual cuando la entregues"),
             _c("observaciones", "Observaciones", "Se entregó en la ventanilla de la Delegación.", obligatorio=False),
         ],
         "boton": "Registrar notificación", "resultado": "«Notificación registrada»."},
        {"id": "modelo_contrato", "quien": f"{direc} y juridica", "donde": "Expediente → «Elaborar el contrato»: si dice que no hay modelo validado, «Modelos de contrato»",
         "campos": [
             _c("programa", f"{direc}: renglón del modelo", "PEG 2026", nota="«Abrir» la plantilla base (trae la marca «BORRADOR – modelo por validar»)"),
             _c("base_ejercicio", f"{direc}: si no hay renglón de PEG 2026, «Crear plantilla base» con", "Guardabosques", obligatorio=False),
             _c("texto", f"{direc}: Cambiar el texto", "Borra la línea «BORRADOR – modelo por validar»", nota="«Guardar versión nueva»"),
             _c("decision", "juridica: el mismo modelo · Decisión", "Validar"),
             _c("observaciones", "juridica: Observaciones", "Cláusulas conformes con las Reglas de Operación."),
         ],
         "boton": "Registrar la revisión", "resultado": "La versión del modelo queda «Validada»."},
        {"id": "contrato", "quien": direc, "donde": "Expediente → «Elaborar el contrato»",
         "campos": [
             _c("lugar_celebracion", "Lugar de celebración", f"{info['municipio']}, Estado de México",
                nota="viene «Ciudad de México»: cámbialo por la localidad donde se firmará"),
             _c("fecha_hora_celebracion", "Fecha y hora de celebración", "{ahora}", nota="viene llena; déjala"),
         ],
         "boton": "Elaborar el contrato; después, en la pestaña «Contrato», «Enviar a la Delegación»", "resultado": "Contrato «Elaborado» y acuse del envío."},
        {"id": "firma", "quien": deleg, "donde": "Expediente → «Registrar la firma del contrato»",
         "campos": [
             _c("firmante_nombre", "Nombre de quien firma", "Francisco Javier Nava Ortiz", nota="presidente del comisariado"),
             _c("verificacion", "Puntos de verificación", "Marcar todos"),
             _c("archivo", "Contrato firmado (PDF)", "complementarios/contrato_firmado_PEG.pdf", archivo=True),
             _c("credencial_archivo", "Credencial del Guardabosque entregada", "complementarios/credencial_guardabosque_PEG.pdf", archivo=True),
             _c("credencial_folio", "Folio de la credencial", "CRED-PEG-2026-0001"),
         ],
         "boton": "Registrar la firma",
         "resultado": "«Contrato firmado» y, en «Documentos y acuses», el acuse «Acceso al portal de personas beneficiarias» con la CURP de la cuenta y su código."},
        {"id": "oficio_cuenta", "quien": deleg, "donde": "Expediente → pestaña «Pagos» (PEG paga por depósito: no lleva oficio)",
         "campos": [_c("comprobante", "Comprobante de la cuenta bancaria", "complementarios/comprobante_cuenta_guardabosque_PEG.pdf", archivo=True)],
         "boton": "Guardar el comprobante", "resultado": "«Recibido el …» en el comprobante de la cuenta."},
        {"id": "portal_reporte", "quien": "Guardabosque (sin usuario del sistema)", "donde": "/portal/entrar/ → «Primer acceso» → tu folio",
         "campos": [
             _c("curp", "CURP", "La del acuse «Acceso al portal»"),
             _c("codigo", "Código de acceso", "El del mismo acuse"),
             _c("contrasena", "Contraseña y confirmación", "Bosque-Seguro-2026"),
             _c("tipo", "Lo que le toca", "«Adjuntar archivo» en el reporte del primer mes",
                nota="abre el formulario del calendario de reportes; ahí también se puede llenar en lugar de adjuntar"),
             _c("periodo", "Periodo a reportar", "El primero de la lista (ya viene elegido)", nota="modo piloto: no hace falta esperar a que empiece"),
             _c("archivo", "Formato firmado (ejemplo de junio)", "02_reporte_mensual_por_el_portal/reporte_mensual_junio_PEG.pdf",
                archivo=True, nota="Usa el PDF del mes seleccionado. Hay uno para cada mes de enero a diciembre."),
         ],
         "boton": "Guardar y enviar reporte", "resultado": "«Reporte registrado» y el reporte aparece en la lista de envíos."},
        {"id": "revision_reporte", "quien": deleg, "donde": "Bandeja → panel «Reportes por revisar» → el periodo",
         "campos": [_c("revision", "Revisión del reporte de tu folio", "Revisado")],
         "boton": "Guardar", "resultado": "«revisado»; el renglón queda «Por evaluar»."},
        {"id": "evaluacion", "quien": direc, "donde": "Bandeja → panel «Periodos por evaluar» → el periodo",
         "campos": [_c("evaluacion", "Evaluación del renglón de tu folio", "Cumple", nota="«Guardar la evaluación»")],
         "boton": "Enviar la evaluación al CASPEG",
         "resultado": "«enviada al CASPEG»; en el modo piloto solo va tu folio (quien no ha reportado no queda «No entregó»)."},
        {"id": "caspeg", "quien": "comite", "donde": "«Sesiones del Comité» → «Nueva sesión de seguimiento» y luego su sección de acuerdos",
         "campos": [
             _c("ejercicio", "Programa y ejercicio", "Guardabosques"),
             _c("inmediata", "Sesión inmediata (solo demostración)", "Marcar"),
             _c("lugar", "Lugar o plataforma digital", "Sala de juntas de PROBOSQUE, Metepec"),
             _c("orden_del_dia", "Orden del día", "Lista de asistencia y quórum\nValidación de la evaluación de reportes"),
             _c("tipo", "Acuerdo · Tipo de acuerdo", "Validación"),
             _c("descripcion", "Acuerdo", "Se valida la evaluación de reportes del periodo."),
             _c("expedientes", "Expedientes a los que aplica", "Tu folio"),
             _c("periodo", "Periodo de reportes (PEG)", "La clave del periodo reportado (aaaa-mm)"),
         ],
         "boton": "Registrar acuerdo", "resultado": "El acuerdo aparece en la tabla de acuerdos; la evaluación queda «Validada»."},
        {"id": "solicitud_m1", "quien": direc, "donde": "Expediente → «Solicitar la ministración 1»", "campos": [],
         "boton": "Enviar la solicitud a Administración y Finanzas",
         "resultado": "Soporte «Evaluación de reportes» completo y solicitud enviada."},
        {"id": "pago_m1", "quien": "finanzas", "donde": "Expediente → «Revisar la solicitud de pago de la ministración 1»",
         "campos": [
             _c("aceptar", "Revisión", "«Aceptar la solicitud»", nota="después aparecen la referencia y la fecha"),
             _c("referencia", "Referencia", "SPEI-PEG-2026-0001"),
             _c("fecha_pago", "Fecha del pago", "{hoy}"),
         ],
         "boton": "Registrar el pago", "resultado": "Ministración 1 «Pagada».",
         "fin": ("Para terminar la prueba corta, confirma la recepción en el portal del Guardabosque. Adjunta "
                 "complementarios/acuse_deposito_ministracion_1_PEG.pdf o genera la constancia. Verifica el envío "
                 "y la recepción en Delegación. Para los depósitos 2 a 4 sigue la tabla del recorrido anual.")},
    ]


def _valor_visible(valor):
    return {"{hoy}": "La fecha de hoy", "{manana}": "La fecha de mañana",
            "{ahora}": "La fecha y hora actuales"}.get(valor, valor)


def _html_operacion(op, ruta):
    """C-03: los pasos 2 en adelante con el mismo folio, una tabla por pantalla."""
    import html as _html

    e = _html.escape
    hasta = "el cierre" if op and op[-1]["id"] == "cierre" else "la ministración 1"
    h = [f"<h2>Pasos 2 en adelante · El mismo folio hasta {hasta}</h2>",
         "<p>Todo se hace con <strong>el folio que te dio el registro</strong>. Cada paso dice quién entra, a qué pantalla va, "
         "qué captura en cada campo y qué debe ver al terminar. Entre un paso y otro sal con «Salir» y entra con el usuario "
         "siguiente. El Comité usa la <strong>sesión inmediata</strong> de la demostración, así que nada espera a una fecha.</p>"]
    for n, p in enumerate(op, 2):
        h.append(f"<h3>Paso {n} · <code>{e(p['quien'])}</code></h3>")
        h.append(f"<p class='donde'><strong>Dónde:</strong> {_en_linea(e(p['donde']))}</p>")
        if p["campos"]:
            renglones = []
            for c in p["campos"]:
                valor = _valor_visible(c["valor"])
                valor = f"<code>{e(ruta.get(Path(valor).name, valor))}</code>" if c.get("archivo") else e(valor)
                if c.get("nota"):
                    valor += f"<br><span class='nota'>{e(c['nota'])}</span>"
                renglones.append([e(c["campo"]), "Sí" if c["obligatorio"] else "Opcional", valor])
            h.append(_tabla(["Campo", "Obligatorio", "Qué capturar o subir"], renglones))
        h.append(f"<p><strong>Botón:</strong> «{e(p['boton'])}» → <strong>Debe pasar:</strong> {e(p['resultado'])}</p>")
        if p.get("fin"):
            h.append(f"<p><strong>Fin de la guía.</strong> {e(p['fin'])}</p>")
    return "\n".join(h)


def html_guia(clave, info, secciones, carpetas, ruta):
    """HTML de ``GUIA_DE_LLENADO_<CLAVE>.pdf``: carpetas, registro en el orden de la pantalla y el resto del trámite."""
    import html as _html

    e = _html.escape
    deleg, direc = info["usuario_ventanilla"], info["usuario_direccion"]
    peg, poligono = clave == "PEG", info["usa_poligono"]
    mun = info["municipio"].lower().replace(" ", "_")
    comite_txt = "CASPEG" if peg else ("Comité Técnico (FIPASAHEM)" if clave == "PSA" else "Comité del programa")
    anticipacion = "5 días hábiles (1 día si es extraordinaria)" if peg else "3 días hábiles (24 horas si es extraordinaria)"
    extra31 = DATOS_PASO_31[clave]
    u_nuevos = extra31["usuarios_nuevos"]
    h = [f"<h1>Guía de llenado · {e(_prog(clave))} ({e(info['nombre'])})</h1>",
         f"<div class='sub'>Formato {e(info['formato'])} · ventanilla <code>{deleg}</code> · titular <code>{e(u_nuevos['titular'])}</code> · "
         f"técnico <code>{e(u_nuevos['tecnico'])}</code> · verificador <code>{e(u_nuevos['verificador'])}</code> · "
         f"Instancia Ejecutora <code>{direc}</code> · municipio {e(info['municipio'])}</div>",
         "<div class='caja'><strong>Cómo usar esta guía (flujo completo de 15 tramos y variaciones).</strong> Este caso recorre toda la funcionalidad del programa, "
         "incluidos los caminos de error (otra Delegación, superficie bajo el mínimo, archivos inválidos, CURP errónea y documento obligatorio faltante), "
         "y al final detalla <strong>cómo llenar los datos en las diferentes variaciones</strong> de perfil, modalidad y refrendo usando la carpeta <code>variaciones/</code>. "
         "Cada carpeta lleva el número del paso y los documentos de <code>01_registro/</code> van numerados como las casillas de la sección IV del formato.</div>",
         "<h2>Antes de empezar</h2><ol>",
         "<li>Levanta el sistema desde <code>sistema/</code> (en Windows, con <code>wsl</code> delante): <code>docker compose down -v</code> y luego "
         "<code>docker compose up --build</code>.</li>",
         "<li>Sin iniciar sesión abre <strong>http://localhost:8080/</strong> (convocatorias vigentes) y <strong>/historico/</strong>. Luego entra en "
         "<strong>http://localhost:8080/entrar/</strong> con la contraseña de demostración <strong>Probosque2026</strong> (solo pruebas locales).</li>",
         "<li>Revisa en todo momento que solo sea visible el <strong>folio de solicitud</strong> (nunca <code>PRED-</code>) y que el ícono «Expediente» reúna todos los documentos.</li></ol>",
         "<h2>Flujo completo en 15 tramos (con errores y variantes propias de " + e(_prog(clave)) + ")</h2>"]
    if info.get("variante"):
        h.insert(2, f"<div class='caja'><strong>Caso: {e(info['variante'])}.</strong> "
                    + " ".join(_en_linea(e(x)) for x in PARTICULARIDADES[clave][:3]) + "</div>")
    tramos_rows = []
    for num, titulo_t, rol_t, donde_t, esperado_t in ESQUELETO_15_TRAMOS:
        nota_p = extra31["tramos_propios"].get(num)
        det = _en_linea(esperado_t) + (f"<br><strong>En {e(_prog(clave))}:</strong> {_en_linea(nota_p)}" if nota_p else "")
        if not info.get("usa_poligono"):
            titulo_t = titulo_t.replace(" y polígono inválido", "")   # PEG: sin polígono (14-dic-2026)
        tramos_rows.append([str(num), f"<strong>{e(titulo_t)}</strong>", _en_linea(rol_t), _en_linea(donde_t), det])
    h.append(_tabla(["#", "Tramo", "Usuario", "Pantalla", "Qué hacer y resultado esperado"], tramos_rows, {0: "n"}, ["4%", "22%", "13%", "15%", "46%"]))
    revisa_auto = ["que la Delegación ajena no ve el municipio y el buscador da la correcta (tramo 2)"]
    if info.get("usa_poligono"):
        revisa_auto.append("el error inmediato de superficie" + (" y el máximo de 400 ha sin FSC" if clave == "PSA" else "") + " (tramo 3)")
    revisa_auto.append("el aviso de la CURP con dígito erróneo (tramo 5)")
    if clave != "PEG":
        revisa_auto.append("varios grupos prioritarios y el «S/N» del número interior en el FO-PB-502 (tramo 6)")
    revisa_auto += ["el faltante sin acuse (tramo 7)", "el PDF falso rechazado y el acuse al entregar el faltante (tramo 8)"]
    if info.get("usa_poligono"):
        revisa_auto.append("la visita en la vista móvil del técnico con su constancia (tramo 9)")
    revisa_auto += ["la validación con comentario solo en lo rechazado (tramo 10)", "el bloqueo de la etapa cerrada y la autorización del titular (tramo 11)",
                    "los dictámenes y la cola del Comité (tramos 12 y 13)", "el expediente digital y su ZIP con índice (tramo 15)"]
    if info.get("variante"):
        h += ["<h2>Comprobación automática de este flujo</h2>",
              "<p>Esta variante no tiene recorrido de navegador propio. Su registro (pasos 1 a 7 con los archivos de "
              "<code>01_registro/</code>) se comprueba con <code>herramientas/revisar_formulario_registro.py</code> "
              "(<code>MODO=validar</code>), que registra la solicitud con estos mismos valores y archivos y espera el acuse. "
              f"Lo que sigue después del registro es el flujo de {e(_prog(clave))}, que recorre "
              f"<code>sistema/pruebas/e2e/test_flujo_completo_{_prog(clave).lower()}.py</code> con persona física.</p>"]
    else:
        h += ["<h2>Comprobación automática de este flujo</h2>",
          f"<p>El recorrido de navegador <code>sistema/pruebas/e2e/test_flujo_completo_{clave.lower()}.py</code> repite este caso "
          "en cada batería de pruebas (revisado en la segunda auditoría, <code>W-49</code>) y comprueba: " + "; ".join(revisa_auto) + ". "
          "Los tramos 11 a 13 se hacen con los servicios del sistema y el navegador solo abre sus pantallas; el 14 solo abre la "
          "pantalla de verificación o de monitoreo.</p>",
          "<p>Lo demás se revisa a mano con esta guía: los archivos de formato equivocado y los polígonos inválidos del tramo 4, "
          "las variantes propias del programa, el contrato, los pagos y los reportes del tramo 14 y los antecedentes del tramo 15. "
          "Esas reglas también tienen sus pruebas unitarias en <code>sistema/pruebas/</code>.</p>"]
    if peg:
        h += ["<h2>Contrato y 12 reportes mensuales de PEG</h2>",
              "<p><strong>Contrato firmado.</strong> Abre <code>complementarios/contrato_firmado_PEG.pdf</code>. "
              "Se adjunta al formalizar en Delegación, junto con la credencial del Guardabosque.</p>",
              "<p><strong>Reportes de enero a diciembre.</strong> En <code>02_reporte_mensual_por_el_portal/</code> "
              "hay un PDF por mes. Selecciona el periodo en el portal y adjunta el archivo del mismo mes. "
              "Si el contrato comienza después de enero, usa solo los periodos habilitados desde la firma.</p>"]
        h += ["<div style='break-inside: avoid'><h2>Recorrido anual de PEG · hasta cuatro ministraciones</h2>",
              "<p>El caso de prueba reparte el monto en cuatro partes iguales. Cada mes requiere su propio reporte y "
              f"cada pago cubre {_texto_meses_peg()}, contados desde el "
              "mes de la firma (reparto de <code>sistema/datos/ejecucion.json</code>). Delegación revisa, "
              "<code>dir_dpf</code> evalúa y el CASPEG valida cada periodo del grupo antes de solicitar el depósito. "
              "Los grupos y porcentajes son supuestos de la demostración.</p>",
              _tabla(["Pago", "Firma en enero", "Firma en junio", "Acuse opcional en complementarios/"],
                     [[str(n), meses_de_cada_pago_peg(1)[n], meses_de_cada_pago_peg(6)[n], f"<code>{ACUSES_PEG[n]}</code>"]
                      for n in meses_por_ministracion_peg()]),
              "<p>Después de cada pago, entra al portal como Guardabosque y elige <strong>Confirmar recepción</strong>. "
              "Indica la fecha real de recepción y adjunta el acuse o deja que el portal lo genere. Si hay observaciones, "
              "envía el acuse corregido. Delegación verifica el envío y la recepción antes del siguiente pago.</p>",
              f"<p>Para cerrar, registra <code>{ruta[INFORME_PEG]}</code> como evidencia del informe al núcleo agrario "
              "y comprueba los cuatro depósitos verificados.</p>",
              "<p class='aviso'><strong>Demostración y calendario real.</strong> La tabla es la del calendario real "
              "(<code>VIGENCIA_PRUEBAS=0</code>): con firma tardía los últimos pagos quedan sin meses y el trámite se queda "
              "pagado, sin cerrar, hasta que se defina cómo repartir los grupos sin meses (C2.1). En la demostración de "
              "Docker el modo atemporal está encendido por omisión: el contrato cubre los 12 meses del ejercicio aunque la "
              "firma sea en diciembre, los cuatro pagos son enero a marzo, abril a junio, julio a septiembre y octubre a "
              "diciembre, y el caso llega a «Ejercicio cerrado» con su constancia de finiquito.</p></div>"]
    h += ["<h2>Carpetas de este programa</h2>",
          _tabla(["Carpeta", "Para qué se usa", "Archivos"],
                 [(f"<code>{c}/</code>", e(para), "<br>".join(f"<code>{e(a)}</code>" for a, _ in archivos)) for c, para, archivos in carpetas]),
          "<p>La firma electrónica de prueba (<code>.cer</code>, <code>.key</code>, contraseña <strong>Probosque2026</strong>) está en "
          "<code>../firma_electronica/</code>, común a los seis programas.</p>"]
    if not info.get("variante"):     # G-32 y G-44: los diez casos que suben juntos con los .bat
        h.append(_casos_guia().html_casos(clave, en_linea=_en_linea, tabla=_tabla))

    # Paso 1: registro en el orden de la pantalla
    h.append(f"<h2>Paso 1 · Registro de la solicitud (<code>{deleg}</code> → Bandeja → «Registrar solicitud»)</h2>")
    h.append("<p>El formulario se muestra en cinco pasos: <strong>1</strong> sección 1, <strong>2</strong> secciones 2 y 3, "
             "<strong>3</strong> secciones 4 y 5, <strong>4</strong> sección 6 y <strong>5</strong> sección 7. Avanza con «Siguiente» o "
             "pulsa «Ver todo en una página». Cambiar de paso no borra lo capturado.</p>")
    if clave == "PEG":  # C-03, punto 8 (A-09): la Solicitud Única la genera el sistema
        h.append("<div class='aviso'><strong>PEG-REQ-01 (Solicitud Única) no se sube:</strong> la genera el sistema con los "
                 "datos del registro y aparece en «Requisitos» como documento generado.</div>")
    reqs_texto = {}
    reglas = json.loads((SISTEMA / "reglas" / f"{_prog(clave)}.json").read_text(encoding="utf-8"))
    for r in reglas.get("requisitos", []):
        reqs_texto[r["clave"]] = r["texto"]
    pasos = llenado_registro(clave, info, secciones)
    seccion_actual, renglones, n = None, [], 0

    def cerrar():
        if seccion_actual is None:
            return
        if seccion_actual.startswith("6."):
            h.append(_tabla(["#", "Requisito", "Estatus", "Archivo y fecha"], renglones, {0: "n"}, ["4%", "52%", "11%", "33%"]))
        else:
            h.append(_tabla(["#", "Campo (como aparece en la pantalla)", "Qué capturar"], renglones, {0: "n"}, ["4%", "50%", "46%"]))

    docs = {}
    for p in pasos:
        if p["seccion"] != seccion_actual:
            cerrar()
            seccion_actual, renglones, n = p["seccion"], [], 0
            h.append(f"<h3>{e(seccion_actual)}</h3>")
            if seccion_actual.startswith("6."):
                h.append("<p>Cada renglón: elige el estatus y, si dice «Entregado», sube el archivo indicado de "
                         "<code>01_registro/</code>. Los requisitos sin archivo («Cumple») se comprueban con lo capturado.</p>")
        if p["seccion"].startswith("6."):
            rc = p.get("requisito")
            if not rc:
                n += 1
                renglones.append([str(n), f"<strong>{e(p['etiqueta'])}</strong>", ("Opcional", "vacio"), e(p["mostrar"])])
                continue
            d = docs.setdefault(rc, {"estatus": "", "archivo": []})
            if p["name"].startswith("doc_estado_"):
                n += 1
                d["estatus"] = p["mostrar"]
                texto = reqs_texto.get(rc, "")
                renglones.append([str(n), f"<strong>{e(rc)}</strong> {e(texto[:150])}{'…' if len(texto) > 150 else ''}",
                                  (e(d["estatus"]), "v"), ""])
                d["renglon"] = renglones[-1]
            elif p["mostrar"]:
                d["archivo"].append(f"<code>{e(p['mostrar'])}</code>" if p.get("archivo") else e(p["mostrar"]))
                d["renglon"][3] = "<br>".join(d["archivo"])
            continue
        n += 1
        vacio = p["mostrar"] in ("Dejar vacío", "Sin marcar", "—") or p.get("opcional")
        clave_id = (p["name"] in ("curp", "rfc") or p["name"].endswith("_curp")) and p.get("enviar")
        valor = f"<code>{e(p['mostrar'])}</code>" if clave_id else e(p["mostrar"])
        renglones.append([str(n), e(p["etiqueta"]) + (" <span style='color:#a33'>*</span>" if p["obligatorio"] else ""),
                          (valor, "vacio" if vacio else "v")])
    cerrar()
    h.append("<div class='caja'>Al terminar pulsa <strong>«Registrar solicitud y generar acuse»</strong> y anota el folio. "
             "<strong>Estado esperado:</strong> Solicitud recibida, con acuse de recepción. En la pantalla del expediente prueba "
             "«Mandar a imprimir acuse» y «Verificar firma electrónica».</div>")
    h.append("<h3>Variante: registro con un documento faltante (decisión R-1)</h3><ol>"
             "<li>Repite el registro con otro nombre de predio y marca un requisito obligatorio como <strong>Faltante</strong> "
             "con su motivo → Solicitud recibida <strong>sin acuse</strong>; se genera el Aviso de documentación faltante "
             "(5 días hábiles) y se envía al correo.</li>"
             "<li>En la pestaña «Requisitos» de esa solicitud: «Revisar» → «Entregado» con su archivo de <code>01_registro/</code> "
             "→ el sistema emite el acuse de recepción.</li></ol>")

    op = operacion_de(clave, info)
    if op:
        h.append(_html_operacion(op, ruta))
    else:
        # Paso 2 en adelante (parte 1)
        renglones = []
        k = 2
        if poligono:
            # W-51 (B-03 a B-06, D-145): la visita y el polígono solo los registra el técnico en /campo/; «Ubicación» es de
            # consulta y asignación. El polígono que entrega la persona en el registro se agrega a la guía en C-03.
            tec_usuario = "tec_amecameca" if deleg == "del_amecameca" else ("tec_valle" if deleg == "del_valle" else "tec_<delegación>")
            renglones += [
                [str(k), f"<code>{deleg}</code>", "Pestaña «Ubicación» → «Asignar técnico del catálogo para visita de campo»",
                 f"Elige «Elegir a un técnico» y en la lista {e(TECNICO_DE_CUENTA.get(tec_usuario, info['tecnico_sugerido']))} (es el que "
                 f"entra con <code>{tec_usuario}</code>), o «Publicar en la cola de técnicos». Fecha "
                 "propuesta y lugar de reunión", "Solicitud recibida (visita asignada o en la cola)"],
                [str(k + 1), f"<code>{tec_usuario}</code>", "<code>/campo/</code>",
                 "Si la visita está en la cola, «Tomar visita» (la lista va de la más cercana a la más lejana). Abre la visita; "
                 f"en el mapa, «Importar archivo» con <code>{ruta[f'puntos_visita_tecnica_{mun}.csv']}</code> (o «Usar el terreno "
                 "declarado como base», si la persona lo entregó). En «Confirmaciones de campo» responde «Sí» con la densidad, la "
                 "edad o el tipo de cobertura que se piden; resultado <strong>Verificado: coincide</strong> y «Cerrar visita»",
                 "Visita realizada: constancia, GeoJSON, KML y SHP en la visita; el polígono queda vigente"],
            ]
            k += 2
        renglones += [
            [str(k), f"<code>{deleg}</code>", "Pestaña «Requisitos»", "«Enviar expediente digital a la Dirección»", "En revisión de la Dirección"],
            [str(k + 1), f"<code>{direc}</code>", "Pestaña «Validación» → «Abrir pantalla de validación»",
             "Variante con faltantes: marca un requisito como «Faltante» con su observación y «Emitir aviso de faltantes»", "Aviso de faltantes"],
            [str(k + 2), f"<code>{deleg}</code>", "Pestaña «Validación»",
             "«Registrar notificación a la persona solicitante»; en «Requisitos» marca lo faltante como entregado y «Reenviar a la Dirección con los faltantes»",
             "En revisión de la Dirección"],
            [str(k + 3), f"<code>{direc}</code>", "Pantalla de validación", "Sin faltantes: «Validar expediente»", "Validado · en dictamen"],
            [str(k + 4), f"<code>{direc}</code>", "Pestaña «Dictámenes» → «Elaborar dictamen técnico»",
             f"Lista de verificación{' y puntos de priorización' if clave == 'PSA' else (' y puntaje 8.1.2' if peg else '')}; resultado "
             + ("«Factible» (PEG no pide superficie)" if peg else f"«Factible» con su superficie{' (no mayor que la del polígono levantado)' if poligono else ''}")
             + ". Abre el PDF <code>DT-…</code>",
             "Validado · en dictamen (falta el jurídico)"],
            [str(k + 5), "<code>juridica</code>", "Pestaña «Dictámenes» → «Elaborar dictamen jurídico»",
             "Marca válidos los documentos legales; en el renglón del documento de propiedad, «Tipo de documento» (viene "
             "precargado), «¿Está a nombre del titular?» Sí"
             + (" y la superficie que ampara" if poligono else " (PEG no pide hectáreas)")
             + "; sin conflicto y cotejo sin coincidencias; resultado «Procedente». Abre el PDF <code>DJ-…</code>",
             "Dictaminada"],
            [str(k + 6), "<code>comite</code>", "Menú «Dictamen y Comité» → «Sesiones del Comité» → «Nueva sesión»",
             f"Sesión de aprobación del {comite_txt} con la casilla «Sesión inmediata (solo demostración)»: el sistema arma los "
             "listados, genera el orden del día y el listado propuesto y envía la convocatoria en ese momento. Sin la casilla, "
             f"la convocatoria exige {anticipacion} de anticipación",
             "Dictaminada (en la propuesta de listados); la sesión dice «Sesión demostrativa»"],
            [str(k + 7), "<code>comite</code>", "La misma sesión → «Acta de la sesión»",
             "«Agregar a todos» en la lista de asistentes (el quórum se calcula con ella), «Aprobado por unanimidad», "
             "autoriza la publicación y «Registrar acta con los listados aprobados»", "Aprobada (persona beneficiaria)"],
        ]
        h.append("<h2>Pasos 2 en adelante · Recepción, dictamen y Comité con tu folio</h2>")
        h.append(_tabla(["#", "Quién", "Dónde", "Qué hacer", "Estado esperado"], renglones, {0: "n"}))
        h.append("<div class='aviso'><strong>Por qué la parte 2 usa la demostración.</strong> Con la sesión inmediata tu folio "
                 "llega a «Aprobada» sin esperar, pero los plazos de firma y de pago corren con la fecha real. Para no esperar, la "
                 "parte 2 sigue el trámite con expedientes que la demostración deja en cada etapa; puedes seguir con tu propio "
                 "folio en el mismo orden.</div>")

        # Parte 2
        h.append("<h2>Parte 2 · Del Comité al cierre con expedientes de la demostración</h2>"
                 "<p>Busca cada expediente por su predio en la bandeja del usuario indicado (los folios son los de una carga nueva).</p>")
        renglones = []
        for i, (etapa, usuario, predio, folio, que, estado) in enumerate(FLUJO_DEMO[clave], 1):
            exp = e(predio) + ("" if folio == "—" else "<br>" + " ".join(f"<code class='folio'>{e(f.strip())}</code>" for f in folio.split("·")))
            renglones.append([str(i), e(etapa), f"<code>{e(usuario)}</code>", exp, _en_linea(_reescribir_rutas(que, ruta)), e(estado)])
        h.append(_tabla(["#", "Etapa", "Quién", "Expediente", "Qué hacer", "Estado esperado"], renglones, {0: "n"}))

    # Sección de variaciones de perfil, modalidad, refrendo y etapas
    h.append(_variaciones().html_variaciones(clave, info, ruta, en_linea=_en_linea, tabla=_tabla))

    # Pruebas negativas ampliadas (§6.3)
    curp_base = info["solicitante"].get("curp") or info["solicitante"].get("guardabosque", {}).get("curp") or ""
    neg = [
        f"Sube <code>pruebas_negativas/archivo_extension_no_permitida.txt</code>, <code>documento_vacio.pdf</code> (0 bytes) o <code>pdf_falso.pdf</code> → el sistema rechaza el archivo y conserva los demás datos.",
        f"Captura la CURP con dígito verificador erróneo (<code>{e(_curp_error_dv(curp_base))}</code>) → error de CURP; al poner la correcta ofrece sugerencias de fecha, sexo y entidad sin sobrescribir.",
        "Pega el contenido de <code>pruebas_negativas/texto_largo.txt</code> (10 000 caracteres) en un campo de texto → error de longitud, nunca error 500.",
        f"Intenta registrar entrando con <code>{e(extra31['delegacion_ajena'])}</code> para {e(info['municipio'])} → el municipio no aparece en la lista y el buscador «¿El predio está en otro municipio?» da la Delegación correcta.",
        "Envía a la Dirección con un requisito faltante o sin constancia de visita (salvo PEG) → el botón no se habilita.",
        "En validación, marca un faltante sin comentario → comentario obligatorio; en aprobados el campo de comentario no aparece.",
        "Intenta editar requisitos" + (" o polígono" if info["usa_poligono"] else "") + " en una etapa cerrada sin autorización de <code>" + e(u_nuevos["titular"]) + "</code> → bloqueo (HU-8.9).",
        "Dictamen jurídico procedente con documento legal «No válido» o acta sin quórum → el sistema lo impide.",
    ]
    if extra31["superficie_bajo_minimo"] is not None:
        neg.insert(0, f"Captura superficie <code>{extra31['superficie_bajo_minimo']}</code> ha → error inmediato con el mínimo y su numeral ({e(extra31['superficie_numeral'])}).")
    if poligono:
        neg += [
            "Sube <code>pruebas_negativas/poligono_otra_delegacion.geojson</code>, <code>poligono_fuera_municipio_toluca.geojson</code> o <code>poligono_invalido_autocruce.geojson</code> → rechazo por jurisdicción o geometría.",
            "Sube <code>pruebas_negativas/foto_sin_coordenadas.jpg</code> desde <code>/campo/</code> → se acepta pero la Constancia de visita marca «sin coordenadas».",
            "Intenta el dictamen técnico antes de la visita verificada → el sistema lo impide.",
            f"Registra una visita «Verificado con diferencias» con <code>pruebas_negativas/poligono_tecnico_con_diferencias_{mun}.geojson</code> (~25 % menos) → supera umbral 10 % y el dictamen lo señala.",
            f"Sube <code>pruebas_negativas/poligono_cambio_lugar_{mun}.geojson</code> → se trata como cambio de lugar.",
        ]
        if clave == "PS":
            neg.append("Variante 1 ha con <code>pruebas_negativas/poligono_1ha_tres_partes.geojson</code> → rechazo (máximo 2 polígonos para <= 1 ha).")
        if clave == "RHF":
            neg.append("Sube <code>pruebas_negativas/poligono_parte_02ha.geojson</code> → rechazo (parte de 0.20 ha < mínimo 0.25 ha).")
    if peg:
        neg += [
            "Captura vigencia del órgano de representación vencida (2022-01-01 a 2025-01-01) → bloquea el registro (ROP 8.1.1.2).",
            "Omite el Tesorero(a) del Comisariado o su CURP → el sistema bloquea el registro.",
            "En <code>PEG-REQ-17</code> sube un PDF o una foto distinta de 160 × 200 px → solo admite <code>.jpg</code> 160 × 200 px.",
        ]
    h.append("<h2>Pruebas negativas</h2><ol>" + "".join(f"<li>{t}</li>" for t in neg) + "</ol>")
    h.append("<h3>Firma electrónica (e.firma) de prueba</h3><ul>"
             "<li>Contraseña errónea → el sistema rechaza la firma.</li>"
             "<li><code>../firma_electronica/certificado_autofirmado_invalido.cer</code> + <code>llave_privada_autofirmado_invalido.key</code> "
             "→ rechaza el certificado (no lo emitió una AC de confianza).</li>"
             "<li>El par del beneficiario (<code>certificado_beneficiario_CC.cer</code>) al registrar como servidor público → rechaza por no "
             "coincidir el RFC/CURP.</li>"
             "<li>En la firma del contrato (HU-3.3) la persona titular escribe su propia contraseña; para CC sirve "
             "<code>certificado_beneficiario_CC.cer</code> + <code>llave_privada_beneficiario_CC.key</code>.</li></ul>")
    h.append("<h2>Lo particular de este programa</h2><ul>" + "".join(f"<li>{_en_linea(t)}</li>" for t in PARTICULARIDADES[clave]) + "</ul>")
    h.append("<div style='break-inside: avoid'><h2>Qué anotar si algo falla</h2><ul><li>Programa, número de paso de esta guía, usuario y folio.</li>"
             "<li>El estado antes y después, y el mensaje exacto de la pantalla.</li>"
             "<li>Una captura de pantalla y, si aplica, el archivo de esta carpeta que usaste.</li>"
             "<li>Si el problema es de un plazo (vencido o por vencer), la fecha de carga de la demostración.</li></ul></div>")
    return (f"<!doctype html><html lang='es'><head><meta charset='utf-8'><title>Guía de llenado {clave}</title>"
            f"<style>{ESTILO_GUIA}</style></head><body>{''.join(h)}</body></html>")


def datos_captura(clave, info, secciones, ruta=None):
    """``datos_captura.json``: el registro en el orden de la pantalla, más variantes negativas y antecedentes (§6.1 y §6.3)."""
    extra31 = DATOS_PASO_31[clave]
    curp_base = info["solicitante"].get("curp") or info["solicitante"].get("guardabosque", {}).get("curp") or ""
    salida = {
        "programa": clave,
        "nombre": info["nombre"],
        "usuario_ventanilla": info["usuario_ventanilla"],
        "usuarios_nuevos": extra31["usuarios_nuevos"],
        "faltante_tramo7": {"clave": extra31["faltante_tramo7"][0], "descripcion": extra31["faltante_tramo7"][1]},
        "pruebas_negativas": {
            "delegacion_ajena": extra31["delegacion_ajena"],
            "superficie_bajo_minimo": extra31["superficie_bajo_minimo"],
            "superficie_numeral": extra31["superficie_numeral"],
            "curp_digito_erroneo": _curp_error_dv(curp_base),
            "texto_largo_archivo": "pruebas_negativas/texto_largo.txt",
        },
        "antecedentes": extra31["antecedentes"],
        "variaciones": _variaciones().resumen_json(clave, info, ruta=ruta),
        "registro": [],
        # C-03/C-04: del registro al cierre con el mismo folio; lo sigue sistema/pruebas/e2e/test_guia_<clave>.py
        "operacion": operacion_de(clave, info) or [],
    }
    if clave == "PEG":
        salida["acuses_deposito"] = {str(n): ruta[nombre] for n, nombre in ACUSES_PEG.items()}
        salida["evidencia_informe_nucleo"] = ruta[INFORME_PEG]
        salida["reportes_mensuales"] = {
            f"2026-{numero:02d}": ruta[f"reporte_mensual_{mes}_PEG.pdf"]
            for numero, (mes, _, _) in enumerate(REPORTES_PEG, 1)
        }
    for p in llenado_registro(clave, info, secciones):
        if not salida["registro"] or salida["registro"][-1]["seccion"] != p["seccion"]:
            salida["registro"].append({"seccion": p["seccion"], "campos": []})
        salida["registro"][-1]["campos"].append({k: p[k] for k in ("name", "etiqueta", "mostrar", "enviar") if k in p})
    if not info.get("variante"):
        salida["casos_inicio"] = _casos_guia().datos_casos(clave)   # G-32
    return salida


def _emitir_cert_x509(nombre, rfc, curp, serie_ascii, ac_cert=None, ac_key=None, autofirmado=False):
    """Genera un par X.509 RSA-2048 (.cer DER + .key PKCS#8 DER cifrada con Probosque2026) con KeyUsage firma."""
    import datetime as dt
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    llave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ahora = dt.datetime.now(dt.timezone.utc)
    sujeto = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "MX"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Estado de Mexico"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "PROBOSQUE Pruebas Locales"),
        x509.NameAttribute(NameOID.COMMON_NAME, nombre),
        x509.NameAttribute(NameOID.X500_UNIQUE_IDENTIFIER, rfc.upper()),
        x509.NameAttribute(NameOID.SERIAL_NUMBER, curp.upper()),
    ])
    emisor = sujeto if (autofirmado or ac_cert is None) else ac_cert.subject
    firmante_key = llave if (autofirmado or ac_key is None) else ac_key
    cert = (
        x509.CertificateBuilder()
        .subject_name(sujeto)
        .issuer_name(emisor)
        .public_key(llave.public_key())
        .serial_number(int.from_bytes(serie_ascii.encode("ascii"), "big"))
        .not_valid_before(ahora - dt.timedelta(days=1))
        .not_valid_after(ahora + dt.timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, content_commitment=True, key_encipherment=False,
                data_encipherment=False, key_agreement=False, key_cert_sign=False, crl_sign=False,
                encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .sign(firmante_key, hashes.SHA256())
    )
    cer_bytes = cert.public_bytes(serialization.Encoding.DER)
    key_bytes = llave.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(b"Probosque2026"),
    )
    return cer_bytes, key_bytes


def generar_efirma_x509_prueba(efirma_dir: Path):
    """Genera una AC de prueba (V-01, solo certificado público instalado en sistema/datos/ac_confianza/) y los
    pares X.509 RSA-2048 emitidos por esa AC (servidor público del_amecameca y beneficiario de CC), más un
    certificado autofirmado para pruebas negativas."""
    import datetime as dt
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    ac_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ahora = dt.datetime.now(dt.timezone.utc)
    ac_sujeto = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "MX"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Estado de Mexico"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "PROBOSQUE Pruebas Locales"),
        x509.NameAttribute(NameOID.COMMON_NAME, "AC DE PRUEBA PROBOSQUE EDOMEX"),
    ])
    ac_cert = (
        x509.CertificateBuilder()
        .subject_name(ac_sujeto)
        .issuer_name(ac_sujeto)
        .public_key(ac_key.public_key())
        .serial_number(int.from_bytes(b"00001000000700000001", "big"))
        .not_valid_before(ahora - dt.timedelta(days=1))
        .not_valid_after(ahora + dt.timedelta(days=1825))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, content_commitment=False, key_encipherment=False,
                data_encipherment=False, key_agreement=False, key_cert_sign=True, crl_sign=True,
                encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .sign(ac_key, hashes.SHA256())
    )
    ac_cer_bytes = ac_cert.public_bytes(serialization.Encoding.DER)
    # W-03 / X-03: una sola copia de la AC de prueba en datos_prueba_programas/firma_electronica/ac_prueba/
    ac_prueba_dir = efirma_dir / "ac_prueba"
    ac_prueba_dir.mkdir(parents=True, exist_ok=True)
    (ac_prueba_dir / "ac_prueba_probosque.cer").write_bytes(ac_cer_bytes)
    copia_raiz = efirma_dir / "ac_prueba_probosque.cer"
    if copia_raiz.exists():
        copia_raiz.unlink()

    # Par 1: servidor público de ventanilla (del_amecameca: Laura Mendoza Ruiz)
    cer_srv, key_srv = _emitir_cert_x509(
        "LAURA MENDOZA RUIZ", "MERL820418AB1", "MERL820418MMCNDR03",
        "00001000000700002026", ac_cert=ac_cert, ac_key=ac_key,
    )
    (efirma_dir / "certificado_prueba_probosque.cer").write_bytes(cer_srv)
    (efirma_dir / "llave_privada_prueba_probosque.key").write_bytes(key_srv)

    # Par 2: persona beneficiaria de prueba de CC (Carlos Alberto Mendoza Soto) para probar firma de contrato
    cer_ben, key_ben = _emitir_cert_x509(
        "CARLOS ALBERTO MENDOZA SOTO", "MESC8406204A1", curp_con_dv("MESC840620HMCNDR0"),
        "00001000000700002027", ac_cert=ac_cert, ac_key=ac_key,
    )
    (efirma_dir / "certificado_beneficiario_CC.cer").write_bytes(cer_ben)
    (efirma_dir / "llave_privada_beneficiario_CC.key").write_bytes(key_ben)

    # Par 3: certificado autofirmado (prueba negativa V-01: debe rechazarse)
    cer_auto, key_auto = _emitir_cert_x509(
        "CERTIFICADO AUTOFIRMADO INVALIDO", "MERL820418AB1", "MERL820418MMCNDR03",
        "00001000000700009999", autofirmado=True,
    )
    (efirma_dir / "certificado_autofirmado_invalido.cer").write_bytes(cer_auto)
    (efirma_dir / "llave_privada_autofirmado_invalido.key").write_bytes(key_auto)
    del ac_key


def _estado_cuenta(clave, info, titulo):
    """HU-5.1 · El número impreso y el metadato coinciden, incluso con ceros iniciales."""
    from pypdf import PdfWriter

    spec = importlib.util.spec_from_file_location("documentos_prueba", SISTEMA / "nucleo" / "documentos_prueba.py")
    documentos = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(documentos)
    solicitante = info["solicitante"]
    titular = solicitante["guardabosque"] if clave == "PEG" else solicitante
    cuenta = {
        "CC": "00123456701", "CC_PERSONA_MORAL": "00123456702", "MFS": "00123456703",
        "PS": "00123456789", "RHF": "00123456705", "PEG": "00123456706",
    }[clave]
    contenido = documentos.pdf(
        "documento_bancario", titulo=titulo, persona=titular.get("nombre_completo") or titular["nombre"],
        rfc=titular.get("rfc") or "XAXX010101000", predio=info["predio"], municipio=info["municipio"],
        cuenta=cuenta, clabe="9990000" + cuenta,
    )
    pdf = PdfWriter(clone_from=io.BytesIO(contenido))
    pdf.add_metadata({"/NumeroCuenta": cuenta})
    salida = io.BytesIO()
    pdf.write(salida)
    return salida.getvalue()


def _contenido_archivos(clave, info, reglas, reqs_en_base=None):
    """Bytes de cada archivo del programa, por nombre (las carpetas las decide ``plan_de_carpetas``)."""
    texto_req = {r["clave"]: r for r in reglas.get("requisitos", [])}
    extra31 = DATOS_PASO_31[clave]
    archivos = {}

    def pdf_requisito(rc):
        r = texto_req.get(rc, {})
        return pdf_simple(f"{_prog(clave)} - {rc}", [
            f"Programa: {info['nombre']}",
            f"Predio / Nucleo: {info['predio']} ({info['municipio']})",
            f"Requisito: {r.get('texto', '')[:95]}",
            f"Fundamento: {r.get('numeral', 'ROP 2026')}",
            "Documento digitalizado de prueba para validacion en ventanilla.",
        ])

    # 00_convocatoria
    archivos[f"ficha_convocatoria_{clave}.pdf"] = pdf_simple(
        f"Ficha de Convocatoria 2026 - {_prog(clave)} ({info['nombre']})",
        [
            f"Ruta publica: http://localhost:8080/convocatorias/{_prog(clave)}/",
            f"Historico publico: http://localhost:8080/historico/",
            f"Formato de solicitud: {info['formato']}",
            f"Delegacion del caso: {info['usuario_ventanilla']} ({info['municipio']})",
            "Comprueba antes de iniciar sesion que la convocatoria 2026 aparece resaltada,",
            "con enlaces oficiales activos y estadisticas 2026 marcadas como muestra.",
        ],
    )

    # antecedentes
    archivos[f"antecedentes_{clave}.json"] = (
        json.dumps({"programa": clave, **extra31["antecedentes"]}, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    archivos[f"guia_antecedentes_{clave}.pdf"] = pdf_simple(
        f"Seguimiento de anios anteriores (2023-2025) - {_prog(clave)}",
        [
            f"PROCEDE: {extra31['antecedentes']['procede']['caso'][:95]}",
            f"  Regla: {extra31['antecedentes']['procede']['regla'][:95]}",
            f"  Esperado: {extra31['antecedentes']['procede']['resultado_esperado'][:95]}",
            f"NO PROCEDE: {extra31['antecedentes']['no_procede']['caso'][:95]}",
            f"  Regla: {extra31['antecedentes']['no_procede']['regla'][:95]}",
            f"  Esperado: {extra31['antecedentes']['no_procede']['resultado_esperado'][:95]}",
        ],
    )

    if clave == "PEG":
        archivos.update(soportes_peg(info, reglas))
        for numero, (mes, actividad, resultado) in enumerate(REPORTES_PEG, 1):
            archivos[f"reporte_mensual_{mes}_PEG.pdf"] = reporte_peg(info, numero, mes, actividad, resultado)

    for fname, desc in info["docs_etapas_posteriores"]:
        if fname in archivos:
            continue
        if fname.startswith("comprobante_cuenta_"):
            archivos[fname] = _estado_cuenta(clave, info, desc)
            continue
        _palabras_firmables = (
            "contrato", "carta_compromiso", "propuesta", "fo_pb_520", "informe_final",
            "fo_pb_509", "aviso_termino", "minuta", "bitacora", "acuse_deposito",
            "evidencia_informe", "acta", "auditoria", "solicitud_",
        )
        if any(k in fname.lower() for k in _palabras_firmables):
            firms, con_sello = _firmantes_info(info, fname)
            archivos[fname] = pdf_firmado(
                desc,
                [f"Programa: {_prog(clave)} - {info['nombre']}",
                 f"Predio / Nucleo: {info['predio']} ({info['municipio']})",
                 "Archivo de prueba firmado para recorrido completo del tramite."],
                firms,
                con_sello=con_sello,
            )
        else:
            archivos[fname] = pdf_simple(desc, [f"Programa: {_prog(clave)} - {info['nombre']}",
                                                f"Predio / Nucleo: {info['predio']} ({info['municipio']})",
                                                "Archivo de prueba para recorrido completo del tramite."])

    # Pruebas negativas comunes (§6.3)
    archivos["archivo_extension_no_permitida.txt"] = (
        f"Este archivo .txt debe ser rechazado por el sistema al intentar subirlo en {_prog(clave)}.\n").encode("utf-8")
    archivos["documento_vacio.pdf"] = b""
    archivos["pdf_falso.pdf"] = b"Esto es texto plano con extension .pdf y sin encabezado %PDF-; debe rechazarse.\n"
    archivos["foto_sin_coordenadas.jpg"] = jpg_160x200()
    archivos["texto_largo.txt"] = (("Prueba de longitud maxima para validar que no hay error 500. " * 200)[:10000]).encode("utf-8")

    if info["usa_poligono"]:
        mun = info["municipio"].lower().replace(" ", "_")
        cx, cy = centro_municipio(info["municipio"])
        tol = centro_municipio("Toluca")
        otra_del = centro_municipio(extra31["municipio_otra_delegacion"])
        ok = cuadro_lonlat(cx, cy, info["superficie_ha"])
        geo = {
            f"poligono_valido_{mun}.geojson": (ok, info["predio"]),
            f"terreno_declarado_{mun}.geojson": (ok, f"{info['predio']} (terreno declarado)"),
            f"poligono_tecnico_coincide_{mun}.geojson": (
                cuadro_lonlat(cx, cy, info["superficie_ha"] * 0.96, dx_m=2, dy_m=1), f"{info['predio']} (levantado en campo, coincide)"),
            f"poligono_tecnico_con_diferencias_{mun}.geojson": (
                cuadro_lonlat(cx, cy, info["superficie_ha"] * 0.75, dx_m=40, dy_m=-30), f"{info['predio']} (levantado en campo, con diferencias)"),
            f"poligono_cambio_lugar_{mun}.geojson": (
                cuadro_lonlat(cx, cy, info["superficie_ha"], dx_m=700, dy_m=300), f"{info['predio']} (cambio)"),
            "poligono_otra_delegacion.geojson": (
                cuadro_lonlat(otra_del[0], otra_del[1], info["superficie_ha"]),
                f"Poligono en {extra31['municipio_otra_delegacion']} (otra Delegacion)",
            ),
            "poligono_fuera_municipio_toluca.geojson": (cuadro_lonlat(tol[0], tol[1], info["superficie_ha"]), "Poligono fuera de municipio"),
            "poligono_invalido_autocruce.geojson": ([ok[0], ok[2], ok[1], ok[3], ok[0]], "Poligono invalido"),
        }
        for fname, (anillo, nombre) in geo.items():
            archivos[fname] = ("geojson", anillo, nombre)
        if clave == "PS":
            # 1 ha dividida en 3 polígonos (~0.33 ha c/u): supera el límite de 2 polígonos para <= 1 ha (ROP 7.2 crit. 2)
            partes_ps = [
                cuadro_lonlat(cx, cy, 0.34, dx_m=-120, dy_m=0),
                cuadro_lonlat(cx, cy, 0.33, dx_m=0, dy_m=0),
                cuadro_lonlat(cx, cy, 0.33, dx_m=120, dy_m=0),
            ]
            archivos["poligono_1ha_tres_partes.geojson"] = ("geojson_multi", partes_ps, "PS 1 ha en 3 partes (excede max 2)")
        if clave == "RHF":
            # Polígono principal + parte de 0.20 ha (< 0.25 ha mínimo por polígono, ROP 8.1.1.1 c)
            partes_rhf = [
                cuadro_lonlat(cx, cy, 2.0, dx_m=-200, dy_m=0),
                cuadro_lonlat(cx, cy, 0.20, dx_m=200, dy_m=0),
            ]
            archivos["poligono_parte_02ha.geojson"] = ("geojson_multi", partes_rhf, "RHF con parte de 0.20 ha (< 0.25 ha)")
        archivos[f"poligono_valido_{mun}.kml"] = ("kml", ok, info["predio"])
        archivos[f"poligono_valido_{mun}.zip"] = ("shp", ok, None)
        archivos[f"puntos_visita_tecnica_{mun}.csv"] = puntos_visita_csv(ok, info["predio"], info["municipio"])
        archivos["foto_evidencia_campo.jpg"] = jpg_160x200()
        archivos[f"constancia_visita_esperada_{clave}.pdf"] = pdf_simple(
            f"Constancia de visita tecnica esperada - {_prog(clave)}",
            [
                f"Programa: {_prog(clave)} - {info['nombre']}",
                f"Predio: {info['predio']} ({info['municipio']})",
                f"Tecnico asignado: {extra31['usuarios_nuevos']['tecnico']} ({info['tecnico_sugerido'][:70]})",
                "Debe incluir encabezado estandar, folio de solicitud, tabla de vertices WGS84/UTM 14N,",
                "superficie levantada y fotos de evidencia (marcando 'sin coordenadas' si falta EXIF GPS).",
            ],
        )
        _firms_min, _ = _firmantes_info(info, f"minuta_visita_tecnica_{clave}.pdf")
        archivos[f"minuta_visita_tecnica_{clave}.pdf"] = pdf_firmado(
            f"Minuta de la visita tecnica de campo - {_prog(clave)}",
            [
                f"Programa: {_prog(clave)} - {info['nombre']}",
                f"Predio / Nucleo: {info['predio']} ({info['municipio']})",
                f"Tecnico: {info['tecnico_sugerido'][:90]}",
                "Resultado: poligono levantado en campo con GPS; ver archivo GeoJSON adjunto.",
                "Archivo de prueba para la visita tecnica de campo (HU-1.3).",
            ],
            _firms_min,
            con_sello=True,
        )
    cont_var, desc_var = _variaciones().archivos_variaciones(
        clave, info, reglas, set(reqs_en_base or ()),
        pdf_simple=pdf_simple, pdf_requisito=pdf_requisito, jpg_160x200=jpg_160x200,
        centro_municipio=centro_municipio, cuadro_lonlat=cuadro_lonlat,
    )
    archivos.update(cont_var)
    return archivos, pdf_requisito, desc_var


def _escribir(ruta, contenido):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(contenido, tuple):
        tipo, anillo, nombre = contenido
        {"geojson": lambda: escribir_geojson(ruta, anillo, nombre),
         "geojson_multi": lambda: escribir_geojson_multiparte(ruta, anillo, nombre),
         "kml": lambda: escribir_kml(ruta, anillo, nombre),
         "shp": lambda: escribir_shapefile_zip(ruta, anillo)}[tipo]()
    else:
        ruta.write_bytes(contenido)


def generar(renovar_efirma=False, programas=None):
    import shutil

    from weasyprint import HTML

    SALIDA.mkdir(parents=True, exist_ok=True)
    efirma_dir = SALIDA / "firma_electronica"
    efirma_dir.mkdir(exist_ok=True)
    if renovar_efirma or not (efirma_dir / "ac_prueba" / "ac_prueba_probosque.cer").exists():
        generar_efirma_x509_prueba(efirma_dir)  # la AC de prueba la monta docker-compose: no se cambia en cada corrida
    formulario = json.loads(FORMULARIO_JSON.read_text(encoding="utf-8"))

    readme = [
        "# Datos de prueba por programa (PROBOSQUE 2026)",
        "",
        "Archivos para probar de principio a fin cada uno de los **seis programas** del sistema. Cada programa tiene su",
        "carpeta con una **guía de llenado en PDF** (`GUIA_DE_LLENADO_<CLAVE>.pdf`) y sus archivos acomodados en el orden en",
        "que se usan: las carpetas llevan el número del paso y, dentro de `01_registro/`, los documentos van numerados en el",
        "orden en que los pide la sección 6 del registro.",
        "",
        "## Cómo empezar",
        "",
        "1. Desde `sistema/` (en Windows, con `wsl` delante): `docker compose down -v` y luego `docker compose up --build`.",
        "2. Abre **http://localhost:8080/entrar/**. Contraseña de demostración de todos los usuarios: **`Probosque2026`**",
        "   (solo para pruebas locales).",
        "3. Abre la guía del programa y síguela de arriba abajo.",
        "",
        "## Guías y carpetas",
        "",
        "| Programa | Guía de llenado | Formato | Ventanilla | ¿Usa polígono? | ¿Admite RFN? |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for clave, info in CASOS.items():
        if programas and clave not in programas:
            continue
        pdir = SALIDA / clave
        if pdir.exists():
            shutil.rmtree(pdir)  # carpeta generada: se rehace completa con el orden nuevo
        secciones = formulario[clave]
        reglas = json.loads((SISTEMA / "reglas" / f"{_prog(clave)}.json").read_text(encoding="utf-8"))
        reg_lista = archivos_registro(secciones, clave)
        reqs_en_base = {rc for rc, _, _ in reg_lista}
        contenidos, pdf_requisito, desc_var = _contenido_archivos(clave, info, reglas, reqs_en_base=reqs_en_base)
        for rc, nombre, _ in reg_lista:
            if rc == "PEG-REQ-17":
                contenidos[nombre] = jpg_160x200()
            elif rc == "MFS-REQ-17":
                cx, cy = centro_municipio(info["municipio"])
                contenidos[nombre] = ("shp", cuadro_lonlat(cx, cy, info["superficie_ha"]), None)
            else:
                contenidos[nombre] = pdf_requisito(rc)
        rc_falt, _ = DATOS_PASO_31[clave]["faltante_tramo7"]
        nombre_falt = next((n for rc, n, _ in reg_lista if rc == rc_falt), f"faltante_{rc_falt}.pdf")
        if nombre_falt in contenidos:
            contenidos[f"entrega_faltante_{nombre_falt}"] = contenidos[nombre_falt]
        else:
            contenidos[f"entrega_faltante_{nombre_falt}"] = pdf_requisito(rc_falt)
        carpetas, ruta = plan_de_carpetas(clave, info, secciones, descripciones_variaciones=desc_var)
        for archivo, destino in ruta.items():
            _escribir(pdir / destino, contenidos[archivo])
        sin_carpeta = set(contenidos) - set(ruta)
        if sin_carpeta:
            raise ValueError(f"{clave}: archivos sin carpeta: {sorted(sin_carpeta)}")
        (pdir / "datos_captura.json").write_text(
            json.dumps(datos_captura(clave, info, secciones, ruta=ruta), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        HTML(string=html_guia(clave, info, secciones, carpetas, ruta)).write_pdf(pdir / f"GUIA_DE_LLENADO_{clave}.pdf")
        readme.append(
            f"| **{clave}** ({info['nombre']}) | [`{clave}/GUIA_DE_LLENADO_{clave}.pdf`]({clave}/GUIA_DE_LLENADO_{clave}.pdf) | "
            f"{info['formato']} | `{info['usuario_ventanilla']}` | {'Sí' if info['usa_poligono'] else 'No'} | "
            f"{'Sí' if info['usa_rfn'] else 'No'} |")
        print(f"{clave}: {len(ruta)} archivos en {len(carpetas)} carpetas y GUIA_DE_LLENADO_{clave}.pdf")

    readme += [
        "",
        "En cada carpeta de programa:",
        "",
        "| Carpeta o archivo | Qué hay |",
        "| --- | --- |",
        "| `GUIA_DE_LLENADO_<CLAVE>.pdf` | El caso completo en 15 tramos, tablas de captura en el orden del formulario, **sección de variaciones** (otros perfiles, modalidades, refrendo, representante legal, vales, FSC, CONAFOR, piloto/calendario) y pruebas negativas |",
        "| `00_convocatoria/` | Referencia de la ficha pública de la convocatoria 2026 del programa |",
        "| `01_registro/` | Documentos de la sección IV del formato, numerados como sus casillas (`_opcional` si es condicional) |",
        "| `01_registro/faltante/` | Documento obligatorio que se entrega en el Tramo 8 tras el aviso de faltantes |",
        "| `02_visita_tecnica/` | Tabla de coordenadas WGS84/UTM 14N, fotos, polígono en GeoJSON/KML/Shapefile y constancia esperada (no en PEG) |",
        "| `NN_<etapa>/` | Archivos de etapas posteriores en el orden del trámite |",
        "| `complementarios/` | Documentos adicionales para seguir con tu propio folio |",
        "| `variaciones/` | Todos los requisitos documentales, polígonos y soportes adicionales necesarios para probar cualquier variación de perfil, modalidad, refrendo o etapa del programa |",
        "| `antecedentes/` | Casos de seguimiento de años anteriores (procede y no procede, 2023–2025) |",
        "| `pruebas_negativas/` | Archivos inválidos: extensión prohibida, `documento_vacio.pdf`, `pdf_falso.pdf`, `foto_sin_coordenadas.jpg`, `texto_largo.txt` (10 000 car.), `poligono_otra_delegacion.geojson` y variantes geométricas |",
        "| `datos_captura.json` | Valores del registro en el orden de la pantalla, usuarios nuevos, variantes negativas (`superficie_bajo_minimo`, `curp_digito_erroneo`) y antecedentes |",
        "",
        "## Catálogo de programas y convocatorias (CRUD)",
        "",
        "[`CRUD_PROGRAMAS/GUIA_CRUD_PROGRAMAS.pdf`](CRUD_PROGRAMAS/GUIA_CRUD_PROGRAMAS.pdf) recorre con `admin` el alta, la edición,",
        "la duplicación y la baja de un programa ficticio sin reglas (PRAI) y de su convocatoria informativa, con sus errores, y",
        "la desactivación de CC, que lo quita de la ventanilla hasta reactivarlo. No necesita archivos. Su recorrido automático",
        "es `sistema/pruebas/e2e/test_flujo_crud_programas.py`.",
        "",
        "## Usuarios nuevos de demostración (contraseña `Probosque2026`)",
        "",
        "| Rol | Usuarios | Pantalla principal |",
        "| --- | --- | --- |",
        "| Técnico de campo | `tec_amecameca`, `tec_valle` | `/campo/` (solo sus visitas asignadas) |",
        "| Verificador en campo | `ver_amecameca`, `ver_valle` | `/verificacion/` (solo sus verificaciones asignadas) |",
        "| Titular de unidad | `tit_amecameca`, `tit_valle`, `tit_toluca`, `tit_drff`, `tit_dpf` | `/bandeja/` (asignación y autorización de correcciones) |",
        "| Administrador | `admin` | `/administracion/usuarios/`, `/administracion/programas/`, `/administracion/convocatorias/` |",
        "",
        "El orden de los campos sale del formulario que pinta el sistema (`herramientas/formulario_registro.json`) y cada guía",
        "se comprueba registrando una solicitud con sus valores y archivos (`herramientas/revisar_formulario_registro.py`).",
        "",
        "## Firma electrónica de prueba (`firma_electronica/`, común a los seis programas)",
        "",
        "- **AC de confianza de prueba** (solo certificado público, montada únicamente en desarrollo y pruebas): [`firma_electronica/ac_prueba/ac_prueba_probosque.cer`](firma_electronica/ac_prueba/ac_prueba_probosque.cer) (`AC DE PRUEBA PROBOSQUE EDOMEX`).",
        "- **Servidor público** (`del_amecameca`, acuses de recepción): [`certificado_prueba_probosque.cer`](firma_electronica/certificado_prueba_probosque.cer) + [`llave_privada_prueba_probosque.key`](firma_electronica/llave_privada_prueba_probosque.key) (`LAURA MENDOZA RUIZ`, RFC `MERL820418AB1`).",
        "- **Persona beneficiaria de CC** (firma de contrato, HU-3.3): [`certificado_beneficiario_CC.cer`](firma_electronica/certificado_beneficiario_CC.cer) + [`llave_privada_beneficiario_CC.key`](firma_electronica/llave_privada_beneficiario_CC.key) (`CARLOS ALBERTO MENDOZA SOTO`).",
        "- **Prueba negativa** (autofirmado, se rechaza): `certificado_autofirmado_invalido.cer` + `llave_privada_autofirmado_invalido.key`.",
        "- Contraseña de todos los `.key`: **`Probosque2026`** (solo pruebas locales).",
        "",
        "## Regenerar",
        "",
        "Con la imagen de pruebas (trae WeasyPrint y `cryptography`), desde la raíz del repositorio:",
        "",
        "```bash",
        "docker run --rm -v \"$(pwd):/repo\" -w /repo --entrypoint python probosque-sistema-pruebas:0.1 \\",
        "    herramientas/generar_datos_prueba_programas.py",
        "```",
        "",
        "La firma electrónica de prueba se conserva; para emitir una AC y certificados nuevos agrega `--renovar-efirma`.",
        "Si cambia el formulario de registro, primero se vuelve a extraer su orden (`MODO=extraer` en",
        "`herramientas/revisar_formulario_registro.py`) y después se comprueba la guía con `MODO=validar`.",
        "",
    ]
    if programas:    # solo algunos programas: el README (que lista los seis) no se toca
        print(f"Programas regenerados: {', '.join(programas)}")
        return
    (SALIDA / "README.md").write_text("\n".join(readme), encoding="utf-8")
    print(f"Carpeta generada en: {SALIDA}")


if __name__ == "__main__":
    import sys

    # ``--programa PS PEG``: regenera solo esas carpetas (para trabajar varios programas a la vez sin pisarse).
    elegidos = sys.argv[sys.argv.index("--programa") + 1:] if "--programa" in sys.argv else None
    elegidos = [x for x in elegidos or [] if not x.startswith("--")] or None
    generar(renovar_efirma="--renovar-efirma" in sys.argv, programas=elegidos)
