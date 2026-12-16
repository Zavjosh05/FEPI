"""W-79 · Motor central de firmas autógrafas y sellos institucionales en SVG inline.

Genera trazos caligráficos vectoriales deterministas (compatibles con WeasyPrint, sin fuentes externas ni ``<script>``)
para que cada persona (beneficiaria, integrante de Comisariado o persona servidora pública) firme siempre de forma
consistente y distinguible en todos los PDFs emitidos o firmados por el sistema.

No requiere Django para operar (puede importarse desde ``herramientas/``).
"""
from __future__ import annotations

import hashlib
import math
import random
from datetime import date, datetime
from xml.sax.saxutils import escape

try:
    from django.utils.safestring import mark_safe
except ImportError:  # pragma: no cover - uso fuera de Django (scripts en herramientas/)
    def mark_safe(s):  # type: ignore[misc]
        return str(s)


def _texto_limpio(valor) -> str:
    if valor is None:
        return ""
    if hasattr(valor, "get_full_name") and callable(valor.get_full_name):
        nombre = (valor.get_full_name() or "").strip()
        if nombre:
            return nombre
        return (getattr(valor, "username", "") or "").strip()
    return str(valor).strip()


def _rng_desde(clave: str) -> random.Random:
    digest = hashlib.sha256(clave.encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:16], "big"))


def _formatear_fecha_sello(fecha) -> str:
    if not fecha:
        return ""
    if isinstance(fecha, (datetime, date)):
        return fecha.strftime("%d/%m/%Y")
    return str(fecha).strip()


def _partir_linea_sello(texto: str, max_chars: int = 18) -> list[str]:
    palabras = [p for p in str(texto or "").strip().upper().split() if p]
    if not palabras:
        return ["PROBOSQUE"]
    lineas: list[str] = []
    actual = ""
    for palabra in palabras:
        candidato = f"{actual} {palabra}".strip()
        if len(candidato) <= max_chars or not actual:
            actual = candidato
        else:
            lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas[:3]


def firma_autografa_svg(
    nombre,
    cargo: str = "",
    *,
    semilla: str | None = None,
    ancho: int = 180,
    alto: int = 54,
    tinta: str = "#14264f",
    firmado: bool = True,
):
    """Genera un ``<svg>`` inline determinista con firma autógrafa estilizada.

    - Mismo ``semilla or nombre`` → exactamente el mismo SVG.
    - Nombres distintos → trazos distintos (inicial estilizada + 5 a 8 curvas Bézier cúbicas + rúbrica inferior).
    - Si ``firmado=False`` o no hay nombre ni cargo, devuelve cadena vacía.
    """
    if not firmado:
        return mark_safe("")
    nombre_txt = _texto_limpio(nombre)
    cargo_txt = _texto_limpio(cargo)
    etiqueta = nombre_txt or cargo_txt
    if not etiqueta:
        return mark_safe("")

    clave = (semilla or f"{nombre_txt}|{cargo_txt}" if semilla is None else str(semilla)).strip() or etiqueta
    rng = _rng_desde(clave)

    w = max(90, int(ancho))
    h = max(32, int(alto))
    base_y = h * 0.64
    inclinacion = rng.uniform(-0.18, 0.24)
    grosor_principal = rng.uniform(1.45, 2.05)
    grosor_rubrica = max(1.0, grosor_principal * 0.72)

    # 1) Trazo inicial estilizado (bucle caligráfico basado en la inicial del nombre)
    x0 = w * rng.uniform(0.08, 0.14)
    y0 = base_y + rng.uniform(-h * 0.08, h * 0.08)
    alto_ini = h * rng.uniform(0.32, 0.46)
    ancho_ini = w * rng.uniform(0.08, 0.14)
    ix1 = x0 + ancho_ini * 0.35 + inclinacion * 10
    iy1 = max(4.0, y0 - alto_ini)
    ix2 = x0 + ancho_ini * 1.05 + inclinacion * 8
    iy2 = min(h - 6.0, y0 + h * rng.uniform(-0.05, 0.12))
    inicial_d = (
        f"M {x0:.1f},{y0:.1f} "
        f"C {x0 - ancho_ini * 0.35:.1f},{iy1:.1f} "
        f"{ix1 + ancho_ini * 0.5:.1f},{iy1 - 2:.1f} "
        f"{ix1:.1f},{iy1 + alto_ini * 0.42:.1f} "
        f"C {ix1 - ancho_ini * 0.25:.1f},{iy2 + 4:.1f} "
        f"{ix2 - ancho_ini * 0.2:.1f},{iy2:.1f} "
        f"{ix2:.1f},{base_y + rng.uniform(-4, 4):.1f}"
    )

    # 2) Cuerpo cursivo fluido: 5 a 8 curvas Bézier cúbicas enlazadas
    num_segmentos = rng.randint(5, 8)
    x_fin_objetivo = w * rng.uniform(0.76, 0.90)
    paso = (x_fin_objetivo - ix2) / num_segmentos
    cur_x = ix2
    cur_y = base_y + rng.uniform(-4.0, 4.0)
    partes = [f"M {cur_x:.1f},{cur_y:.1f}"]
    for i in range(num_segmentos):
        nx = cur_x + paso * rng.uniform(0.82, 1.18)
        # Alterna crestas ascendentes y descendentes para aspecto cursivo natural
        es_pico_alto = (i % 2 == 0) or rng.random() < 0.35
        amp = h * rng.uniform(0.16, 0.34 if es_pico_alto else 0.20)
        signo = -1.0 if es_pico_alto else 1.0
        ny = max(6.0, min(h - 9.0, base_y + rng.uniform(-h * 0.14, h * 0.10)))
        c1x = cur_x + (nx - cur_x) * rng.uniform(0.22, 0.42) + inclinacion * 7
        c1y = max(3.0, min(h - 5.0, cur_y + signo * amp))
        c2x = cur_x + (nx - cur_x) * rng.uniform(0.58, 0.82) + inclinacion * 5
        c2y = max(3.0, min(h - 5.0, ny - signo * amp * rng.uniform(0.35, 0.75)))
        partes.append(f"C {c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {nx:.1f},{ny:.1f}")
        cur_x, cur_y = nx, ny
    cuerpo_d = " ".join(partes)

    # 3) Trazo inferior de rúbrica
    rx1 = max(6.0, x0 + w * rng.uniform(0.02, 0.12))
    rx2 = min(w - 6.0, cur_x + w * rng.uniform(-0.04, 0.08))
    ry1 = min(h - 4.0, base_y + h * rng.uniform(0.16, 0.26))
    ry2 = min(h - 4.0, base_y + h * rng.uniform(0.06, 0.18))
    rmx = (rx1 + rx2) / 2.0
    rmy = min(h - 2.0, max(ry1, ry2) + rng.uniform(2.0, 6.0))
    rubrica_d = f"M {rx1:.1f},{ry1:.1f} Q {rmx:.1f},{rmy:.1f} {rx2:.1f},{ry2:.1f}"

    # 4) Opcional: trazo breve de tilde/cruce en la parte superior
    extra_path = ""
    if rng.random() < 0.65:
        tx = x0 + (cur_x - x0) * rng.uniform(0.30, 0.72)
        ty = max(5.0, base_y - h * rng.uniform(0.28, 0.40))
        tl = w * rng.uniform(0.05, 0.10)
        extra_path = (
            f'<path d="M {tx:.1f},{ty:.1f} Q {tx + tl * 0.5:.1f},{ty - 2.2:.1f} {tx + tl:.1f},{ty - 0.8:.1f}" '
            f'fill="none" stroke="{escape(tinta)}" stroke-width="{grosor_rubrica:.2f}" '
            f'stroke-linecap="round" opacity="0.92"/>'
        )

    aria = escape(f"Firma autógrafa de {etiqueta}")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" class="firma-svg" role="img" aria-label="{aria}">'
        f'<path d="{inicial_d}" fill="none" stroke="{escape(tinta)}" '
        f'stroke-width="{grosor_principal + 0.15:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="{cuerpo_d}" fill="none" stroke="{escape(tinta)}" '
        f'stroke-width="{grosor_principal:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="{rubrica_d}" fill="none" stroke="{escape(tinta)}" '
        f'stroke-width="{grosor_rubrica:.2f}" stroke-linecap="round" opacity="0.88"/>'
        f'{extra_path}'
        f'</svg>'
    )
    return mark_safe(svg)


def sello_institucional_svg(
    unidad: str = "PROBOSQUE",
    fecha=None,
    leyenda: str = "ESTADO DE MÉXICO",
    color: str = "#4a2c5a",
    tam: int = 86,
):
    """Genera un sello circular institucional compacto en SVG con ligera rotación determinista."""
    unidad_txt = _texto_limpio(unidad) or "PROBOSQUE"
    leyenda_txt = _texto_limpio(leyenda) or "ESTADO DE MÉXICO"
    fecha_txt = _formatear_fecha_sello(fecha)
    rng = _rng_desde(f"sello|{unidad_txt}|{fecha_txt}|{leyenda_txt}")
    angulo = rng.uniform(-11.0, 11.0)

    size = max(64, int(tam))
    cx = cy = size / 2.0
    r_ext = size * 0.45
    r_int = size * 0.39
    lineas_unidad = _partir_linea_sello(unidad_txt, max_chars=16)

    # Posiciones verticales dentro del círculo
    n = len(lineas_unidad)
    textos_unidad = []
    for i, linea in enumerate(lineas_unidad):
        dy = (i - (n - 1) / 2.0) * 7.8
        font_sz = 5.4 if len(linea) > 13 else 6.2
        textos_unidad.append(
            f'<text x="{cx:.1f}" y="{cy + dy + 2.0:.1f}" text-anchor="middle" '
            f'font-family="DejaVu Sans, sans-serif" font-size="{font_sz:.1f}" '
            f'font-weight="bold" fill="{escape(color)}">{escape(linea)}</text>'
        )

    fecha_svg = ""
    if fecha_txt:
        fecha_svg = (
            f'<text x="{cx:.1f}" y="{cy + r_int * 0.62:.1f}" text-anchor="middle" '
            f'font-family="DejaVu Sans, sans-serif" font-size="5.6" font-weight="bold" '
            f'fill="{escape(color)}">{escape(fecha_txt)}</text>'
        )

    aria = escape(f"Sello institucional {unidad_txt}")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
        f'width="{size}" height="{size}" class="sello-svg" role="img" aria-label="{aria}">'
        f'<g transform="rotate({angulo:.2f} {cx:.1f} {cy:.1f})" opacity="0.82">'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_ext:.1f}" fill="none" stroke="{escape(color)}" stroke-width="1.8"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_int:.1f}" fill="none" stroke="{escape(color)}" stroke-width="0.7" stroke-dasharray="2.2,1.6"/>'
        f'<text x="{cx:.1f}" y="{cy - r_int * 0.50:.1f}" text-anchor="middle" '
        f'font-family="DejaVu Sans, sans-serif" font-size="5.0" font-weight="bold" '
        f'fill="{escape(color)}">{escape(leyenda_txt.upper()[:22])}</text>'
        f'{"".join(textos_unidad)}'
        f'{fecha_svg}'
        f'</g></svg>'
    )
    return mark_safe(svg)


def bloque_firma(
    nombre,
    cargo: str = "",
    *,
    unidad: str = "",
    firmado: bool = True,
    fecha=None,
    con_sello: bool = False,
    leyenda_sello: str = "ESTADO DE MÉXICO",
    tinta: str = "#14264f",
    semilla: str | None = None,
) -> dict:
    """Construye la estructura lista para renderizar una firma en plantillas HTML→PDF."""
    nombre_txt = _texto_limpio(nombre)
    cargo_txt = _texto_limpio(cargo)
    unidad_txt = _texto_limpio(unidad)
    return {
        "nombre": nombre_txt,
        "cargo": cargo_txt,
        "unidad": unidad_txt,
        "firmado": bool(firmado),
        "fecha": fecha,
        "firma_svg": firma_autografa_svg(
            nombre_txt,
            cargo_txt,
            semilla=semilla,
            tinta=tinta,
            firmado=bool(firmado),
        ),
        "sello_svg": sello_institucional_svg(
            unidad=unidad_txt or "PROBOSQUE",
            fecha=fecha,
            leyenda=leyenda_sello,
        ) if (firmado and con_sello) else mark_safe(""),
    }
