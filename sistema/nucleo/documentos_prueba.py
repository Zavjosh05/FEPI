"""Documentos de prueba con apariencia real (inventados, sin validez oficial).

Arma en milisegundos, sin WeasyPrint ni otras bibliotecas, los PDF que una persona entregaría en un trámite
(identificación, comprobante de domicilio, escritura, acta de asamblea, plano, estado de cuenta, informe final…) con
los datos inventados del expediente: nombre, CURP, predio, municipio, superficie, programa y fechas. Todos llevan la
marca de agua «DOCUMENTO DE PRUEBA · SIN VALIDEZ» y una nota al pie; ninguno usa escudos, logotipos ni el diseño de un
documento oficial verdadero, y los bancos, notarías y organismos que aparecen son ficticios.

Los usan la demostración (``nucleo.demo``), el generador de datos, los recorridos de navegador, los videos y las
carpetas ``documentacion/3_sprints/sprint_N/datos_prueba/documentos``. El resultado depende solo de los datos: los
mismos datos dan el mismo PDF, y datos distintos dan PDF distintos (cada uno con su propia huella SHA-256).

Uso::

    from nucleo import documentos_prueba as dp
    contenido = dp.pdf("identificacion", persona="Teresa Aguilar Montes", municipio="Amecameca")
    contenido = dp.para_requisito("Comprobante de domicilio (recibo de luz…)", **datos)

Este módulo no importa Django: se puede usar desde los scripts de ``documentacion/``.
"""
import hashlib
import math
import random
import re
import unicodedata
import zlib
from datetime import date, timedelta

ANCHO, ALTO = 612, 792  # carta, en puntos
MARGEN = 56
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]

# Anchos de Helvetica y Helvetica-Bold (AFM estándar, milésimas de em) para los caracteres 32 a 126.
_H = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278] + [556] * 10 + [
    278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667,
    778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556,
    556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584]
_HB = [278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278] + [556] * 10 + [
    333, 333, 584, 584, 584, 611, 975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778, 667,
    778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556, 333, 556, 611, 556, 611, 556, 333, 611,
    611, 278, 278, 556, 278, 889, 611, 611, 611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584]
FUENTES = {"R": "Helvetica", "B": "Helvetica-Bold", "I": "Helvetica-Oblique", "M": "Courier", "MB": "Courier-Bold"}

TINTA = (0.08, 0.16, 0.48)       # azul de pluma
TINTA_SELLO = (0.45, 0.18, 0.55)  # morado de sello
GRIS = (0.42, 0.42, 0.42)
NEGRO = (0.1, 0.1, 0.1)
VERDE = (0.12, 0.30, 0.17)


# --------------------------------------------------------------------------------------------------- texto y medidas
def _base(c):
    return unicodedata.normalize("NFD", c)[0] if ord(c) > 126 else c


def ancho(texto, tam, fuente="R"):
    if fuente.startswith("M"):
        return len(texto) * 0.6 * tam
    tabla = _HB if fuente == "B" else _H
    total = 0
    for c in texto:
        b = _base(c)
        total += tabla[ord(b) - 32] if 32 <= ord(b) <= 126 else 556
    return total * tam / 1000


def _cadena(texto):
    datos = texto.replace("—", "-").replace("–", "-").replace("“", '"').replace("”", '"').replace("’", "'") \
        .replace("«", '"').replace("»", '"').replace("…", "...").replace("·", "-").replace("✓", "x")
    salida = []
    for b in datos.encode("cp1252", "replace"):
        c = chr(b)
        if c in "()\\":
            salida.append("\\" + c)
        elif 32 <= b <= 126:
            salida.append(c)
        else:
            salida.append(f"\\{b:03o}")
    return "(" + "".join(salida) + ")"


def partir(texto, ancho_max, tam, fuente="R"):
    """Parte un texto en renglones que caben en ``ancho_max`` puntos."""
    renglones = []
    for parrafo in str(texto).split("\n"):
        actual = ""
        for palabra in parrafo.split(" "):
            prueba = (actual + " " + palabra).strip()
            if ancho(prueba, tam, fuente) <= ancho_max or not actual:
                actual = prueba
            else:
                renglones.append(actual)
                actual = palabra
        renglones.append(actual)
    return renglones


def fecha_larga(f):
    return f"{f.day} de {MESES[f.month - 1]} de {f.year}"


def pesos(valor):
    return f"${valor:,.2f}"


# ------------------------------------------------------------------------------------------------------ una página
class Pagina:
    """Una página carta. Las coordenadas son desde la esquina superior izquierda, en puntos."""

    def __init__(self, rng, escaneo=True):
        self.ops = []
        self.rng = rng
        self.escaneo = escaneo
        self.y = MARGEN

    # primitivas
    def color(self, rgb, trazo=False):
        self.ops.append("%.3f %.3f %.3f %s" % (*rgb, "RG" if trazo else "rg"))

    def rect(self, x, y, w, h, relleno=None, borde=None, grosor=0.6):
        if relleno:
            self.color(relleno)
        if borde:
            self.color(borde, True)
            self.ops.append(f"{grosor:.2f} w")
        op = "B" if relleno and borde else ("f" if relleno else "S")
        self.ops.append(f"{x:.2f} {ALTO - y - h:.2f} {w:.2f} {h:.2f} re {op}")

    def linea(self, x1, y1, x2, y2, grosor=0.6, rgb=NEGRO, punteada=False):
        self.color(rgb, True)
        self.ops.append(f"{grosor:.2f} w" + (" [2 2] 0 d" if punteada else " [] 0 d"))
        self.ops.append(f"{x1:.2f} {ALTO - y1:.2f} m {x2:.2f} {ALTO - y2:.2f} l S")
        if punteada:
            self.ops.append("[] 0 d")

    def poligono(self, puntos, relleno=None, borde=NEGRO, grosor=0.8):
        if relleno:
            self.color(relleno)
        if borde:
            self.color(borde, True)
            self.ops.append(f"{grosor:.2f} w")
        x, y = puntos[0]
        camino = [f"{x:.2f} {ALTO - y:.2f} m"] + [f"{px:.2f} {ALTO - py:.2f} l" for px, py in puntos[1:]] + ["h"]
        op = "B" if relleno and borde else ("f" if relleno else "S")
        self.ops.append(" ".join(camino) + " " + op)

    def circulo(self, cx, cy, r, relleno=None, borde=NEGRO, grosor=0.8):
        k = 0.5523 * r
        cy = ALTO - cy
        if relleno:
            self.color(relleno)
        if borde:
            self.color(borde, True)
            self.ops.append(f"{grosor:.2f} w")
        p = (f"{cx + r:.2f} {cy:.2f} m {cx + r:.2f} {cy + k:.2f} {cx + k:.2f} {cy + r:.2f} {cx:.2f} {cy + r:.2f} c "
             f"{cx - k:.2f} {cy + r:.2f} {cx - r:.2f} {cy + k:.2f} {cx - r:.2f} {cy:.2f} c "
             f"{cx - r:.2f} {cy - k:.2f} {cx - k:.2f} {cy - r:.2f} {cx:.2f} {cy - r:.2f} c "
             f"{cx + k:.2f} {cy - r:.2f} {cx + r:.2f} {cy - k:.2f} {cx + r:.2f} {cy:.2f} c h")
        op = "B" if relleno and borde else ("f" if relleno else "S")
        self.ops.append(p + " " + op)

    def texto(self, x, y, t, tam=10, fuente="R", rgb=NEGRO, alinear="izq"):
        t = str(t)
        if alinear == "centro":
            x -= ancho(t, tam, fuente) / 2
        elif alinear == "der":
            x -= ancho(t, tam, fuente)
        self.color(rgb)
        self.ops.append(f"BT /{fuente} {tam:.2f} Tf {x:.2f} {ALTO - y:.2f} Td {_cadena(t)} Tj ET")

    def texto_girado(self, x, y, t, tam, grados, fuente="B", rgb=(0.8, 0.1, 0.1), alfa="GS1"):
        a = math.radians(grados)
        c, s = math.cos(a), math.sin(a)
        w = ancho(t, tam, fuente)
        x0 = x - c * w / 2
        y0 = (ALTO - y) - s * w / 2
        self.color(rgb)
        self.ops.append(f"q /{alfa} gs BT /{fuente} {tam:.2f} Tf {c:.4f} {s:.4f} {-s:.4f} {c:.4f} {x0:.2f} {y0:.2f} Tm "
                        f"{_cadena(t)} Tj ET Q")

    def bloque(self, x, y, ancho_max, t, tam=10, fuente="R", rgb=NEGRO, interlineado=1.38, alinear="izq"):
        """Texto partido en renglones; regresa la «y» debajo del último."""
        for renglon in partir(t, ancho_max, tam, fuente):
            xx = x + (ancho_max / 2 if alinear == "centro" else 0)
            self.texto(xx, y + tam, renglon, tam, fuente, rgb, alinear)
            y += tam * interlineado
        return y

    # piezas compuestas (avanzan self.y)
    def membrete(self, emisor, sub="", derecha=(), color=VERDE, banda=True):
        y = 40
        if banda:
            self.rect(MARGEN, y, ANCHO - 2 * MARGEN, 3, relleno=color)
        self.texto(MARGEN, y + 22, emisor, 12.5, "B", color)
        if sub:
            self.bloque(MARGEN, y + 27, 300, sub, 8, "R", GRIS, 1.3)
        for i, r in enumerate(derecha):
            self.texto(ANCHO - MARGEN, y + 18 + i * 11, r, 8, "B" if i == 0 else "R", GRIS if i else NEGRO, "der")
        self.y = max(y + 60, y + 30 + 11 * len(derecha))
        self.linea(MARGEN, self.y - 6, ANCHO - MARGEN, self.y - 6, 0.4, (0.7, 0.7, 0.7))
        self.y += 8

    def titulo(self, t, tam=13, sub=None):
        self.y = self.bloque(MARGEN, self.y, ANCHO - 2 * MARGEN, t.upper(), tam, "B", NEGRO, 1.3, "centro")
        if sub:
            self.y = self.bloque(MARGEN, self.y, ANCHO - 2 * MARGEN, sub, 9, "R", GRIS, 1.3, "centro")
        self.y += 8

    def parrafo(self, t, tam=10, sangria=0, fuente="R", despues=7, rgb=NEGRO):
        self.y = self.bloque(MARGEN + sangria, self.y, ANCHO - 2 * MARGEN - sangria, t, tam, fuente, rgb) + despues

    def subtitulo(self, t, tam=10.5):
        self.y += 4
        self.texto(MARGEN, self.y + tam, t.upper(), tam, "B", VERDE)
        self.y += tam + 8

    def lugar_fecha(self, lugar, f):
        self.texto(ANCHO - MARGEN, self.y + 10, f"{lugar}, Estado de México, a {fecha_larga(f)}.", 10, "R", NEGRO, "der")
        self.y += 30

    def campos(self, pares, columnas=2, tam=9.5, mano=False, alto=30):
        """Casillas de formulario: etiqueta pequeña arriba y valor (a máquina o «a mano» en azul)."""
        w = (ANCHO - 2 * MARGEN) / columnas
        for i, (etiqueta, valor) in enumerate(pares):
            col, fila = i % columnas, i // columnas
            x, y = MARGEN + col * w, self.y + fila * alto
            self.rect(x, y, w - 6, alto - 4, borde=(0.55, 0.55, 0.55), grosor=0.5)
            self.texto(x + 4, y + 8.5, etiqueta.upper(), 6.3, "B", GRIS)
            fuente, rgb = ("MB", TINTA) if mano else ("R", NEGRO)
            valor = str(valor)
            while ancho(valor, tam, fuente) > w - 16 and len(valor) > 4:
                valor = valor[:-2]
            self.texto(x + 5, y + 21, valor, tam, fuente, rgb)
        self.y += math.ceil(len(pares) / columnas) * alto + 6

    def casillas(self, opciones, marcada, tam=9):
        x = MARGEN
        for o in opciones:
            self.rect(x, self.y, 9, 9, borde=NEGRO, grosor=0.6)
            if o == marcada:
                self.linea(x + 1.5, self.y + 4.5, x + 4, self.y + 8, 1.4, TINTA)
                self.linea(x + 4, self.y + 8, x + 9.5, self.y - 1, 1.4, TINTA)
            self.texto(x + 13, self.y + 8, o, tam)
            x += 22 + ancho(o, tam)
        self.y += 18

    def tabla(self, encabezados, filas, anchos=None, tam=8.5, alto=15, encabezado_rgb=(0.86, 0.90, 0.86), alinear=None):
        total = ANCHO - 2 * MARGEN
        anchos = anchos or [total / len(encabezados)] * len(encabezados)
        escala = total / sum(anchos)
        anchos = [a * escala for a in anchos]
        alinear = alinear or ["izq"] * len(encabezados)
        x0 = MARGEN

        def renglon(valores, fuente, relleno):
            x = x0
            if relleno:
                self.rect(x0, self.y, total, alto, relleno=relleno)
            for v, a, al in zip(valores, anchos, alinear):
                v = str(v)
                while ancho(v, tam, fuente) > a - 6 and len(v) > 3:
                    v = v[:-2]
                xx = x + 3 if al == "izq" else (x + a - 3 if al == "der" else x + a / 2)
                self.texto(xx, self.y + alto - 4.5, v, tam, fuente, NEGRO, al)
                x += a
            self.linea(x0, self.y + alto, x0 + total, self.y + alto, 0.3, (0.6, 0.6, 0.6))
            self.y += alto

        self.linea(x0, self.y, x0 + total, self.y, 0.6)
        renglon(encabezados, "B", encabezado_rgb)
        for i, f in enumerate(filas):
            renglon(f, "R", (0.965, 0.965, 0.955) if i % 2 else None)
        self.linea(x0, self.y, x0 + total, self.y, 0.6)
        self.y += 10

    def rubrica(self, x, y, semilla, escala=1.0, rgb=TINTA):
        """Una firma a mano: trazos curvos que dependen del nombre."""
        r = random.Random(semilla)
        puntos = [(x, y)]
        for _ in range(r.randint(5, 8)):
            px, py = puntos[-1]
            puntos.append((px + r.uniform(10, 22) * escala, y + r.uniform(-13, 9) * escala))
        self.color(rgb, True)
        self.ops.append(f"{0.9 * escala + 0.3:.2f} w 1 J 1 j")
        camino = [f"{puntos[0][0]:.2f} {ALTO - puntos[0][1]:.2f} m"]
        for (ax, ay), (bx, by) in zip(puntos, puntos[1:]):
            c1 = (ax + (bx - ax) * 0.3, ay - r.uniform(6, 16) * escala)
            c2 = (ax + (bx - ax) * 0.7, by + r.uniform(6, 16) * escala)
            camino.append(f"{c1[0]:.2f} {ALTO - c1[1]:.2f} {c2[0]:.2f} {ALTO - c2[1]:.2f} {bx:.2f} {ALTO - by:.2f} c")
        self.ops.append(" ".join(camino) + " S")
        ux, uy = puntos[-1]
        self.ops.append(f"{x - 4:.2f} {ALTO - y - 6 * escala:.2f} m {ux + 6:.2f} {ALTO - uy + 2:.2f} l S 0 J 0 j")

    def firmas(self, personas, firmadas=True, sello=None):
        """Renglones de firma: rúbrica, línea, nombre y cargo. Hasta tres por renglón."""
        self.y += 34
        por_renglon = min(3, len(personas)) or 1
        w = (ANCHO - 2 * MARGEN) / por_renglon
        for i, (nombre, cargo) in enumerate(personas):
            col = i % por_renglon
            if i and col == 0:
                self.y += 82
            cx = MARGEN + w * col + w / 2
            if firmadas:
                self.rubrica(cx - 40, self.y - 8, nombre)
            self.linea(cx - w / 2 + 18, self.y, cx + w / 2 - 18, self.y, 0.6)
            self.bloque(cx - w / 2 + 10, self.y + 3, w - 20, nombre, 8.8, "B", NEGRO, 1.25, "centro")
            self.bloque(cx - w / 2 + 10, self.y + 15, w - 20, cargo, 7.8, "R", GRIS, 1.25, "centro")
        if sello:
            self.sello(MARGEN + w / 2 + 48, self.y - 16, sello)
        self.y += 50

    def sello(self, cx, cy, renglones, rgb=TINTA_SELLO, r=34):
        giro = self.rng.uniform(-14, 14)
        self.ops.append("q /GS2 gs")
        self.circulo(cx, cy, r, borde=rgb, grosor=1.6)
        self.circulo(cx, cy, r - 5, borde=rgb, grosor=0.6)
        n = len(renglones)
        for i, t in enumerate(renglones):
            tam = 6.2 if len(t) > 16 else 7
            dy = (i - (n - 1) / 2) * 8.5
            a = math.radians(giro)
            self.color(rgb)
            w = ancho(t, tam, "B")
            x0 = cx - math.cos(a) * w / 2 - math.sin(a) * dy
            y0 = (ALTO - cy) - math.sin(a) * w / 2 - math.cos(a) * dy - 2
            self.ops.append(f"BT /B {tam} Tf {math.cos(a):.4f} {math.sin(a):.4f} {-math.sin(a):.4f} {math.cos(a):.4f} "
                            f"{x0:.2f} {y0:.2f} Tm {_cadena(t)} Tj ET")
        self.ops.append("Q")

    def sello_recibido(self, x, y, fecha, unidad):
        self.ops.append("q /GS2 gs")
        self.rect(x, y, 150, 56, borde=(0.15, 0.3, 0.6), grosor=1.4)
        self.texto(x + 75, y + 15, "RECIBIDO", 12, "B", (0.15, 0.3, 0.6), "centro")
        self.texto(x + 75, y + 30, fecha.strftime("%d/%m/%Y").upper(), 10, "MB", (0.15, 0.3, 0.6), "centro")
        self.texto(x + 75, y + 45, unidad, 6.5, "B", (0.15, 0.3, 0.6), "centro")
        self.ops.append("Q")
        self.rubrica(x + 95, y + 40, unidad + str(fecha), 0.5, (0.15, 0.3, 0.6))

    def foto_paisaje(self, x, y, w, h, semilla, leyenda=None):
        """Una «fotografía» de campo dibujada: cielo, lomas y árboles."""
        r = random.Random(semilla)
        for i in range(6):
            t = i / 6
            self.rect(x, y + h * 0.55 * t, w, h * 0.55 / 6 + 0.5, relleno=(0.62 + 0.2 * t, 0.75 + 0.12 * t, 0.9))
        lomas = [(x, y + h * 0.62)]
        for i in range(1, 7):
            lomas.append((x + w * i / 6, y + h * r.uniform(0.38, 0.62)))
        lomas += [(x + w, y + h), (x, y + h)]
        self.poligono(lomas, relleno=(0.45, 0.55, 0.36), borde=None)
        self.rect(x, y + h * 0.78, w, h * 0.22, relleno=(0.55, 0.46, 0.32))
        for _ in range(r.randint(7, 13)):
            tx = x + r.uniform(0.05, 0.95) * w
            base = y + h * r.uniform(0.72, 0.95)
            alto = h * r.uniform(0.18, 0.34)
            verde = (0.1 + r.uniform(0, 0.08), 0.32 + r.uniform(0, 0.12), 0.16)
            self.poligono([(tx, base - alto), (tx - alto * 0.28, base), (tx + alto * 0.28, base)], relleno=verde,
                          borde=None)
            self.rect(tx - 1.2, base, 2.4, h * 0.03, relleno=(0.35, 0.22, 0.12))
        self.rect(x, y, w, h, borde=(0.3, 0.3, 0.3), grosor=0.8)
        if leyenda:
            self.bloque(x, y + h + 3, w, leyenda, 7.5, "I", GRIS, 1.25, "centro")

    def foto_persona(self, x, y, w, h, fondo=(0.86, 0.9, 0.95)):
        self.rect(x, y, w, h, relleno=fondo, borde=(0.5, 0.5, 0.5), grosor=0.6)
        gris = (0.42, 0.45, 0.5)
        self.circulo(x + w / 2, y + h * 0.4, w * 0.2, relleno=gris, borde=None)
        self.poligono([(x + w * 0.12, y + h), (x + w * 0.2, y + h * 0.72), (x + w * 0.5, y + h * 0.64),
                       (x + w * 0.8, y + h * 0.72), (x + w * 0.88, y + h)], relleno=gris, borde=None)

    def pie(self, t):
        self.linea(MARGEN, ALTO - 44, ANCHO - MARGEN, ALTO - 44, 0.3, (0.7, 0.7, 0.7))
        self.texto(MARGEN, ALTO - 32, t, 6.8, "I", GRIS)

    def contenido(self, numero, total, aviso):
        cuerpo = list(self.ops)
        if numero is not None and total > 1:
            cuerpo.append(f"BT /R 7 Tf 0.4 0.4 0.4 rg {ANCHO - MARGEN - 40:.2f} 32 Td (Hoja {numero} de {total}) Tj ET")
        marca = []
        w = Pagina(self.rng)
        w.texto_girado(ANCHO / 2, ALTO / 2, "DOCUMENTO DE PRUEBA - SIN VALIDEZ", 40, 38)
        w.pie(aviso)
        marca = w.ops
        if self.escaneo:
            a = math.radians(self.rng.uniform(-0.5, 0.5))
            dx, dy = self.rng.uniform(-3, 3), self.rng.uniform(-3, 3)
            fondo = "0.985 0.978 0.955 rg 0 0 %d %d re f" % (ANCHO, ALTO)
            giro = f"{math.cos(a):.5f} {math.sin(a):.5f} {-math.sin(a):.5f} {math.cos(a):.5f} {dx:.2f} {dy:.2f} cm"
            return "\n".join([fondo, "q", giro] + cuerpo + ["Q"] + marca)
        return "\n".join(cuerpo + marca)


# ------------------------------------------------------------------------------------------------------ el archivo
def _armar(paginas, titulo, aviso):
    objetos = []

    def nuevo(contenido):
        objetos.append(contenido)
        return len(objetos)

    catalogo = nuevo(None)
    raiz_paginas = nuevo(None)
    fuentes = {k: nuevo(f"<< /Type /Font /Subtype /Type1 /BaseFont /{v} /Encoding /WinAnsiEncoding >>".encode())
               for k, v in FUENTES.items()}
    gs1 = nuevo(b"<< /Type /ExtGState /ca 0.13 /CA 0.13 >>")
    gs2 = nuevo(b"<< /Type /ExtGState /ca 0.78 /CA 0.78 >>")
    recursos = ("<< /Font << " + " ".join(f"/{k} {n} 0 R" for k, n in fuentes.items()) +
                f" >> /ExtGState << /GS1 {gs1} 0 R /GS2 {gs2} 0 R >> >>")
    hijos = []
    for i, p in enumerate(paginas, 1):
        flujo = zlib.compress(p.contenido(i, len(paginas), aviso).encode("latin-1"), 9)
        c = nuevo(b"<< /Length " + str(len(flujo)).encode() + b" /Filter /FlateDecode >>\nstream\n" + flujo +
                  b"\nendstream")
        hijos.append(nuevo(f"<< /Type /Page /Parent {raiz_paginas} 0 R /MediaBox [0 0 {ANCHO} {ALTO}] "
                           f"/Contents {c} 0 R /Resources {recursos} >>".encode()))
    info = nuevo(f"<< /Title {_cadena(titulo)} /Producer (PROBOSQUE - documentos de prueba) >>".encode())
    objetos[catalogo - 1] = f"<< /Type /Catalog /Pages {raiz_paginas} 0 R >>".encode()
    objetos[raiz_paginas - 1] = ("<< /Type /Pages /Kids [" + " ".join(f"{h} 0 R" for h in hijos) +
                                 f"] /Count {len(hijos)} >>").encode()
    salida = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    posiciones = []
    for i, obj in enumerate(objetos, 1):
        posiciones.append(len(salida))
        salida += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    for p in posiciones:
        salida += f"{p:010d} 00000 n \n".encode()
    salida += (f"trailer << /Size {len(objetos) + 1} /Root {catalogo} 0 R /Info {info} 0 R >>\n"
               f"startxref\n{xref}\n%%EOF\n").encode()
    return bytes(salida)


# --------------------------------------------------------------------------------------------- datos inventados
NOMBRES = ["María Elena", "José Luis", "Guadalupe", "Juan Carlos", "Rosa María", "Francisco", "Leticia", "Miguel Ángel",
           "Patricia", "Arturo", "Verónica", "Raúl", "Alejandra", "Fernando", "Silvia", "Héctor", "Claudia", "Ricardo",
           "Adriana", "Sergio", "Norma", "Eduardo", "Gabriela", "Javier", "Irma", "Rubén", "Martha", "Alfredo"]
APELLIDOS = ["García", "Hernández", "Martínez", "López", "González", "Rodríguez", "Sánchez", "Ramírez", "Cruz", "Flores",
             "Gómez", "Morales", "Vázquez", "Jiménez", "Reyes", "Díaz", "Torres", "Gutiérrez", "Ruiz", "Mendoza",
             "Aguilar", "Ortiz", "Castillo", "Romero", "Álvarez", "Juárez", "Chávez", "Ramos", "Domínguez", "Vega",
             "Rosales", "Contreras", "Becerril", "Sandoval", "Velázquez", "Nava", "Salazar", "Medina", "Ávila", "Rojas"]
CALLES = ["Hidalgo", "Morelos", "Benito Juárez", "Allende", "Independencia", "Libertad", "Guerrero", "Zaragoza",
          "Aldama", "Iturbide", "del Monte", "de los Pinos", "Cuauhtémoc", "Nicolás Bravo", "16 de Septiembre"]

EJEMPLO = dict(
    persona="Teresa Aguilar Montes", curp="AUMT780214MMCGNR03", rfc="AUMT780214AB1", telefono="5550000001",
    correo="teresa.prueba@example.com", domicilio="Calle Hidalgo 14", localidad="San Diego Huehuecalco",
    municipio="Amecameca", predio="Predio Las Palomas", superficie=12, programa="Capturando Carbono",
    clave_programa="CC", anio=2026, modalidad="Reforestación (de cuatro o más años)", tipo_persona="fisica",
    escritura="4521", folio="", delegacion="Amecameca", fecha=date(2026, 2, 12),
)
EJEMPLO_NUCLEO = dict(EJEMPLO, persona="Ejido Juchitepec", tipo_persona="nucleo_agrario", curp="", rfc="EJU350620QX4",
                      municipio="Juchitepec", localidad="Juchitepec", predio="Ejido Juchitepec, paraje Las Cruces",
                      superficie=6, correo="", domicilio="Domicilio conocido")


def _semilla(*partes):
    return int(hashlib.sha256("|".join(str(p) for p in partes).encode()).hexdigest()[:12], 16)


def nombre_inventado(rng):
    return f"{rng.choice(NOMBRES)} {rng.choice(APELLIDOS)} {rng.choice(APELLIDOS)}"


def curp_inventada(nombre, rng, sexo=None):
    partes = [_base(c) for c in nombre.upper()]
    p = "".join(partes).split()
    while len(p) < 3:
        p.append("X")
    nom, ap1, ap2 = p[0], p[-2], p[-1]
    vocal = next((c for c in ap1[1:] if c in "AEIOU"), "X")
    nac = date(1950, 1, 1) + timedelta(days=rng.randint(0, 17000))
    sexo = sexo or rng.choice("HM")

    def cons(s):
        return next((c for c in s[1:] if c.isalpha() and c not in "AEIOU"), "X")
    return (f"{ap1[0]}{vocal}{ap2[0]}{nom[0]}{nac:%y%m%d}{sexo}MC{cons(ap1)}{cons(ap2)}{cons(nom)}"
            f"{rng.choice('0A')}{rng.randint(0, 9)}")


def completar(datos):
    """Llena lo que falte con los datos de ejemplo y deriva lo demás (fechas, representantes, cuentas)."""
    d = dict(EJEMPLO)
    nucleo = datos.get("tipo_persona") == "nucleo_agrario" or str(datos.get("persona", "")).lower().startswith(
        ("ejido", "comunidad", "bienes comunales"))
    if nucleo:
        d.update(EJEMPLO_NUCLEO)
    d.update({k: v for k, v in datos.items() if v not in (None, "")})
    d["nucleo"] = nucleo
    rng = random.Random(_semilla(d["persona"], d["predio"]))
    if not d.get("curp") and not nucleo:
        d["curp"] = curp_inventada(d["persona"], rng)
    if nucleo:
        d.setdefault("comisariado", [(nombre_inventado(rng), "Presidente del Comisariado"),
                                     (nombre_inventado(rng), "Secretario del Comisariado"),
                                     (nombre_inventado(rng), "Tesorera del Comisariado")])
        d.setdefault("representante_nombre", d["comisariado"][0][0])
    else:
        d.setdefault("representante_nombre", d["persona"])
    d.setdefault("segunda", nombre_inventado(rng))
    d.setdefault("cuenta", f"{rng.randint(10, 99)}{rng.randint(10**8, 10**9 - 1)}")
    d.setdefault("clabe", f"999180{rng.randint(10**11, 10**12 - 1)}")
    d.setdefault("calle", f"{rng.choice(CALLES)} {rng.randint(2, 280)}")
    if d.get("domicilio") in (None, "", "Domicilio conocido") and not nucleo:
        d["domicilio"] = "Calle " + d["calle"]
    d.setdefault("cp", f"5{rng.randint(4600, 6999)}")
    d.setdefault("tecnico", "Ing. " + nombre_inventado(rng))
    d.setdefault("titular_delegacion", "C. Titular de la Delegación Regional Forestal " + str(d.get("delegacion")))
    try:
        d["superficie"] = float(d["superficie"])
    except (TypeError, ValueError):
        d["superficie"] = 5.0
    if not isinstance(d.get("fecha"), date):
        d["fecha"] = EJEMPLO["fecha"]
    return d, rng


AVISO = ("Documento ficticio, generado para probar el sistema de programas de PROBOSQUE. Datos inventados; "
         "sin validez oficial.")


def _hoja(rng, escaneo=True):
    return Pagina(rng, escaneo)


def _carta(rng, d, asunto, cuerpo, firmantes=None, destinatario=None, sello=None, recibido=False):
    """Escrito libre dirigido a PROBOSQUE: lugar y fecha, destinatario, asunto, cuerpo y firma."""
    p = _hoja(rng)
    p.y = 70
    p.lugar_fecha(d["municipio"], d["fecha"])
    p.texto(ANCHO - MARGEN, p.y, f"ASUNTO: {asunto}", 9.5, "B", NEGRO, "der")
    p.y += 26
    for r in (destinatario or [d["titular_delegacion"], "Protectora de Bosques del Estado de México", "P r e s e n t e"]):
        p.texto(MARGEN, p.y + 10, r, 10, "B")
        p.y += 13
    p.y += 14
    for parr in cuerpo:
        p.parrafo(parr, 10.5, despues=9)
    p.parrafo("Sin otro particular, agradezco la atención a la presente.", 10.5)
    p.y += 6
    p.texto(ANCHO / 2, p.y + 10, "A T E N T A M E N T E", 10, "B", NEGRO, "centro")
    p.y += 10
    p.firmas(firmantes or [(d["representante_nombre"], "Persona solicitante" if not d["nucleo"] else
                            "Presidente del Comisariado")], sello=sello)
    if recibido:
        p.sello_recibido(MARGEN, p.y + 10, d["fecha"] + timedelta(days=1), "DELEGACIÓN " + str(d["delegacion"]).upper())
    return [p]


# --------------------------------------------------------------------------------------------- tipos de documento
def _solicitud_unica(d, rng):
    p = _hoja(rng)
    p.membrete("PROTECTORA DE BOSQUES DEL ESTADO DE MÉXICO", "Solicitud Única de apoyo de los programas de PROBOSQUE",
               ["FO-PB-501-A", f"Ejercicio fiscal {d['anio']}", "Formato de muestra"])
    p.titulo("Solicitud única", 14, f"Programa: {d['programa']} ({d['clave_programa']})")
    p.subtitulo("1. Datos de la persona solicitante")
    p.casillas(["Persona física", "Persona jurídico colectiva", "Núcleo agrario"],
               "Núcleo agrario" if d["nucleo"] else "Persona física")
    p.campos([("Nombre o razón social", d["persona"]), ("CURP", d.get("curp") or "No aplica"),
              ("RFC", d.get("rfc", "")), ("Teléfono", d.get("telefono", "")),
              ("Domicilio", d["domicilio"]), ("Localidad y municipio", f"{d['localidad']}, {d['municipio']}")], 2,
             mano=True)
    p.subtitulo("2. Datos del predio")
    p.campos([("Nombre del predio", d["predio"]), ("Superficie solicitada (ha)", f"{d['superficie']:.2f}"),
              ("Municipio", d["municipio"]), ("Localidad", d["localidad"]),
              ("Modalidad", d["modalidad"]), ("Régimen de propiedad", "Ejidal" if d["nucleo"] else "Privada")], 2,
             mano=True)
    p.subtitulo("3. Segunda persona beneficiaria")
    p.campos([("Nombre", d["segunda"]), ("Parentesco o cargo", "Secretario del Comisariado" if d["nucleo"] else "Hija")],
             2, mano=True)
    p.subtitulo("4. Declaración")
    p.parrafo("Bajo protesta de decir verdad, manifiesto que los datos asentados son ciertos, que conozco las Reglas de "
              f"Operación del programa {d['programa']} {d['anio']} y que acepto sujetarme a ellas.", 9.5)
    p.firmas([(d["representante_nombre"], "Nombre y firma de la persona solicitante")])
    return [p]


def _registro_informacion(d, rng):
    p = _hoja(rng)
    p.membrete("PROTECTORA DE BOSQUES DEL ESTADO DE MÉXICO", "Registro de Información de la persona solicitante y/o "
               "beneficiaria", ["FO-PB-502", f"Ejercicio {d['anio']}", "Formato de muestra"])
    p.titulo("Registro de información")
    p.subtitulo("Datos generales")
    nac = d.get("curp", "")[4:10]
    p.campos([("Nombre completo", d["persona"]), ("CURP", d.get("curp") or "No aplica"),
              ("Fecha de nacimiento", f"{nac[4:6]}/{nac[2:4]}/19{nac[0:2]}" if nac.isdigit() else "No aplica"),
              ("Sexo", {"H": "Hombre", "M": "Mujer"}.get(d.get("curp", "x")[10:11], "No aplica")),
              ("Estado civil", rng.choice(["Casada(o)", "Soltera(o)", "Unión libre"])),
              ("Ocupación", rng.choice(["Agricultora", "Productor forestal", "Comerciante", "Hogar"])),
              ("Teléfono", d.get("telefono", "")), ("Correo electrónico", d.get("correo") or "No tiene")], 2, mano=True)
    p.subtitulo("Domicilio")
    p.campos([("Calle y número", d["domicilio"]), ("Código postal", d["cp"]), ("Localidad", d["localidad"]),
              ("Municipio", d["municipio"])], 2, mano=True)
    p.subtitulo("Datos socioeconómicos")
    p.campos([("¿Pertenece a un pueblo indígena?", "No"), ("Personas en el hogar", rng.randint(2, 7)),
              ("Ingreso mensual aproximado", pesos(rng.choice([4500, 6200, 8000, 9800]))),
              ("¿Ha recibido apoyos de PROBOSQUE?", rng.choice(["Sí, 2024", "No"]))], 2, mano=True)
    p.parrafo("Aviso de privacidad: los datos personales recabados se protegerán conforme a la ley de la materia y se "
              "usarán solo para el trámite del programa.", 8, rgb=GRIS)
    p.firmas([(d["representante_nombre"], "Firma de la persona solicitante")])
    return [p]


def _identificacion(d, rng):
    p = _hoja(rng)
    p.y = 70
    p.titulo("Copia simple de identificación oficial", 11, "Anverso y reverso")
    for lado in range(2):
        x, y, w, h = 120, p.y + lado * 250, 372, 232
        p.rect(x, y, w, h, relleno=(0.93, 0.95, 0.94), borde=(0.4, 0.4, 0.4), grosor=1)
        if lado == 0:
            p.rect(x, y, w, 30, relleno=(0.55, 0.65, 0.6))
            p.texto(x + 12, y + 20, "IDENTIFICACIÓN OFICIAL", 11, "B", (1, 1, 1))
            p.texto(x + w - 12, y + 20, "MUESTRA", 9, "B", (1, 1, 1), "der")
            p.foto_persona(x + 14, y + 44, 92, 116)
            campos = [("NOMBRE", d["representante_nombre"].upper()), ("DOMICILIO", f"{d['domicilio']}".upper()),
                      ("", f"{d['localidad']}, {d['municipio']}, MÉX.".upper()),
                      ("CLAVE", (d.get("curp") or curp_inventada(d["representante_nombre"], rng)).upper()),
                      ("VIGENCIA", f"{d['anio'] - 3} - {d['anio'] + 7}")]
            yy = y + 52
            for et, v in campos:
                if et:
                    p.texto(x + 120, yy, et, 6.5, "B", GRIS)
                    yy += 10
                p.bloque(x + 120, yy - 8, w - 135, v, 9, "B", NEGRO, 1.2)
                yy += 22
            p.rubrica(x + 22, y + h - 40, d["representante_nombre"], 0.7)
            p.linea(x + 14, y + h - 30, x + 106, y + h - 30, 0.4)
            p.texto(x + 60, y + h - 20, "FIRMA", 6, "B", GRIS, "centro")
        else:
            for i in range(60):
                bw = rng.choice([1, 1.5, 2.5])
                p.rect(x + 20 + i * 5.2, y + 24, bw, 44, relleno=NEGRO)
            p.bloque(x + 20, y + 90, w - 40, "Este documento es una muestra generada para pruebas de software. No "
                     "corresponde a ninguna persona ni a una credencial verdadera.", 8.5, "R", GRIS)
            p.texto(x + 20, y + 150, f"Lugar de expedición: {d['municipio']}, México", 8.5)
            p.texto(x + 20, y + 166, f"Folio: {rng.randint(10**9, 10**10 - 1)}", 8.5, "M")
            p.foto_persona(x + w - 76, y + 130, 56, 70, (0.95, 0.95, 0.95))
    return [p]


def _curp(d, rng):
    p = _hoja(rng, escaneo=False)
    p.membrete("CONSTANCIA DE LA CLAVE ÚNICA DE REGISTRO DE POBLACIÓN", "Impresión de muestra para pruebas",
               [f"Impreso el {d['fecha']:%d/%m/%Y}"], color=(0.35, 0.35, 0.45))
    curp = d.get("curp") or curp_inventada(d["representante_nombre"], rng)
    p.y += 10
    p.rect(MARGEN, p.y, ANCHO - 2 * MARGEN, 70, relleno=(0.95, 0.95, 0.97), borde=(0.6, 0.6, 0.7))
    p.texto(ANCHO / 2, p.y + 22, "Clave:", 9, "B", GRIS, "centro")
    p.texto(ANCHO / 2, p.y + 50, curp, 22, "MB", NEGRO, "centro")
    p.y += 86
    nac = curp[4:10]
    p.campos([("Nombre", d["representante_nombre"]), ("Sexo", {"H": "Hombre", "M": "Mujer"}.get(curp[10:11], "")),
              ("Fecha de nacimiento", f"{nac[4:6]}/{nac[2:4]}/19{nac[0:2]}"), ("Nacionalidad", "Mexicana"),
              ("Entidad de registro", "México"), ("Estatus", "Registro de muestra")], 2)
    p.parrafo("La presente constancia es un ejemplo con datos inventados. Para un trámite real se presenta la "
              "constancia descargada del portal oficial.", 9, rgb=GRIS)
    for i in range(3):
        p.rect(MARGEN + i * 7, p.y + 10, 4, 50, relleno=(0.2, 0.2, 0.2))
    p.texto(MARGEN + 30, p.y + 40, f"Folio de impresión {rng.randint(10**7, 10**8 - 1)}", 8, "M", GRIS)
    return [p]


def _comprobante_domicilio(d, rng):
    p = _hoja(rng)
    azul = (0.05, 0.32, 0.55)
    p.membrete("AGUA Y SANEAMIENTO REGIÓN VOLCANES", "Organismo ficticio para pruebas · Aviso-recibo de servicio",
               [f"Cuenta {rng.randint(100000, 999999)}", f"Periodo: {MESES[(d['fecha'].month - 3) % 12]} - "
                f"{MESES[(d['fecha'].month - 2) % 12]} {d['fecha'].year}"], color=azul)
    p.campos([("Titular", d["representante_nombre"]), ("Domicilio del servicio", d["domicilio"]),
              ("Localidad", d["localidad"]), ("Municipio y C.P.", f"{d['municipio']}, C.P. {d['cp']}"),
              ("Tarifa", "Doméstica"), ("Fecha límite de pago", f"{d['fecha'] + timedelta(days=12):%d/%m/%Y}")], 2)
    p.subtitulo("Consumo de los últimos seis periodos (m³)")
    consumos = [rng.randint(9, 24) for _ in range(6)]
    x0, base = MARGEN + 20, p.y + 110
    for i, c in enumerate(consumos):
        h = c * 4
        p.rect(x0 + i * 52, base - h, 30, h, relleno=azul if i == 5 else (0.6, 0.72, 0.82))
        p.texto(x0 + i * 52 + 15, base - h - 4, c, 8, "B", NEGRO, "centro")
        p.texto(x0 + i * 52 + 15, base + 11, MESES[(d["fecha"].month - 12 + i * 2) % 12][:3], 7.5, "R", GRIS, "centro")
    p.y = base + 26
    cargo = consumos[-1] * 18.4
    filas = [("Servicio de agua potable", pesos(cargo)), ("Drenaje y saneamiento", pesos(cargo * 0.18)),
             ("Redondeo", pesos(0.42))]
    p.tabla(["Concepto", "Importe"], filas, [4, 1], alinear=["izq", "der"])
    p.rect(ANCHO - MARGEN - 200, p.y, 200, 28, relleno=azul)
    p.texto(ANCHO - MARGEN - 190, p.y + 18, "TOTAL A PAGAR", 10, "B", (1, 1, 1))
    p.texto(ANCHO - MARGEN - 10, p.y + 18, pesos(cargo * 1.18 + 0.42), 12, "B", (1, 1, 1), "der")
    p.y += 50
    for i in range(48):
        p.rect(MARGEN + i * 4.2, p.y, rng.choice([1, 2]), 34, relleno=NEGRO)
    p.texto(MARGEN, p.y + 46, f"Referencia de pago {rng.randint(10**11, 10**12 - 1)}", 8, "M")
    return [p]


def _acreditacion_propiedad(d, rng):
    if d["nucleo"]:
        p = _hoja(rng)
        p.membrete("CARPETA BÁSICA DEL NÚCLEO AGRARIO", "Extracto de la resolución y del plano definitivo (muestra)",
                   [d["persona"].upper(), f"Municipio de {d['municipio']}"])
        p.titulo("Resolución sobre dotación de tierras", 12)
        p.parrafo(f"VISTO para resolver el expediente relativo a la dotación de tierras promovida por vecinos del "
                  f"poblado de {d['localidad']}, municipio de {d['municipio']}, Estado de México, y RESULTANDO que se "
                  f"cumplieron los trámites de ley, se resuelve dotar al núcleo de población denominado "
                  f"{d['persona']} con una superficie total de {d['superficie'] * 61:,.2f} hectáreas de terrenos de "
                  "monte y agostadero, que se tomarán íntegramente de las fincas afectables señaladas en el plano "
                  "definitivo.", 10)
        p.parrafo("PRIMERO.- Es procedente la dotación solicitada. SEGUNDO.- Se dota al poblado de referencia con la "
                  "superficie señalada, conforme al plano aprobado. TERCERO.- Publíquese e inscríbase en el registro "
                  "correspondiente.", 10)
        p.tabla(["Concepto", "Superficie (ha)"], [("Uso común (monte)", f"{d['superficie'] * 48:,.2f}"),
                                                    ("Parcelada", f"{d['superficie'] * 11:,.2f}"),
                                                    ("Asentamiento humano", f"{d['superficie'] * 2:,.2f}"),
                                                    ("Total", f"{d['superficie'] * 61:,.2f}")], [3, 1],
                alinear=["izq", "der"])
        p.parrafo(f"Copia cotejada con su original. {d['municipio']}, Estado de México.", 9, rgb=GRIS)
        p.firmas([(d["comisariado"][0][0], "Presidente del Comisariado Ejidal"),
                  (d["comisariado"][1][0], "Secretario del Comisariado Ejidal")],
                 sello=["COMISARIADO EJIDAL", d["persona"].upper()[:22], d["municipio"].upper()])
        return [p]
    notario = nombre_inventado(rng)
    numero = d.get("escritura") or str(rng.randint(1000, 9999))
    paginas = []
    p = _hoja(rng)
    p.membrete(f"NOTARÍA PÚBLICA NÚMERO {rng.randint(150, 199)} (FICTICIA)", f"Lic. {notario}, notario de muestra",
               [f"ESCRITURA {numero}", f"VOLUMEN {rng.randint(300, 900)}", f"FOLIO {rng.randint(10, 400)}"],
               color=(0.25, 0.2, 0.15))
    p.titulo("Escritura pública de compraventa", 12, "Testimonio, primer extracto")
    texto = (f"En {d['municipio']}, Estado de México, a {fecha_larga(date(d['anio'] - rng.randint(6, 25), rng.randint(1, 12), rng.randint(1, 28)))}, "
             f"ante mí, Licenciado {notario}, titular de esta notaría, comparecen por una parte el señor "
             f"{nombre_inventado(rng)}, a quien en lo sucesivo se le denominará «la parte vendedora», y por la otra "
             f"{d['representante_nombre']}, a quien se le denominará «la parte compradora», para formalizar el "
             f"contrato de compraventa del inmueble denominado «{d['predio']}», ubicado en la localidad de "
             f"{d['localidad']}, municipio de {d['municipio']}, con superficie de {d['superficie']:.4f} hectáreas, al "
             "tenor de los antecedentes y cláusulas siguientes:")
    p.parrafo(texto, 10.5)
    p.subtitulo("Antecedentes")
    p.parrafo("I.- Declara la parte vendedora ser legítima propietaria del inmueble descrito, según consta en el "
              "instrumento inscrito en el registro público bajo la partida "
              f"{rng.randint(100, 999)}, volumen {rng.randint(10, 99)}, libro primero, sección primera.", 10)
    p.parrafo("II.- El inmueble tiene las siguientes medidas y colindancias:", 10)
    lado = math.sqrt(d["superficie"] * 10000)
    p.tabla(["Rumbo", "Medida (m)", "Colinda con"], [
        ("Norte", f"{lado * rng.uniform(0.9, 1.1):.2f}", f"Predio de {nombre_inventado(rng)}"),
        ("Sur", f"{lado * rng.uniform(0.9, 1.1):.2f}", "Camino vecinal"),
        ("Oriente", f"{lado * rng.uniform(0.9, 1.1):.2f}", "Barranca"),
        ("Poniente", f"{lado * rng.uniform(0.9, 1.1):.2f}", f"Predio de {nombre_inventado(rng)}")], [1, 1, 3])
    p.subtitulo("Cláusulas")
    p.parrafo(f"PRIMERA.- La parte vendedora vende a {d['representante_nombre']} el inmueble descrito, libre de todo "
              f"gravamen. SEGUNDA.- El precio de la operación es de {pesos(d['superficie'] * rng.randint(60, 140) * 1000)}, "
              "que la parte vendedora declara haber recibido a su entera satisfacción.", 10)
    paginas.append(p)
    q = _hoja(rng)
    q.y = 70
    q.parrafo("TERCERA.- La parte compradora toma posesión material del inmueble en este acto. CUARTA.- Los gastos, "
              "derechos e impuestos que se causen serán por cuenta de la parte compradora. QUINTA.- Para la "
              "interpretación y cumplimiento del presente, las partes se someten a los tribunales competentes.", 10)
    q.parrafo("YO, EL NOTARIO, CERTIFICO: que conozco a los comparecientes, que les leí y expliqué el valor y las "
              "consecuencias legales de este instrumento, y que lo otorgaron firmando de conformidad.", 10)
    q.firmas([(f"Lic. {notario}", "Notario público (ficticio)")],
             sello=["NOTARÍA PÚBLICA", "MUESTRA", d["municipio"].upper()])
    q.parrafo("Inscrito en el registro público de la propiedad con el folio real electrónico "
              f"{rng.randint(10000, 99999)} el {fecha_larga(date(d['anio'] - 2, 5, 14))}.", 9, rgb=GRIS)
    paginas.append(q)
    return paginas


def _acta_asamblea(d, rng):
    p = _hoja(rng)
    nucleo = d["persona"] if d["nucleo"] else f"Ejido {d['localidad']}"
    comis = d.get("comisariado") or [(nombre_inventado(rng), "Presidente del Comisariado"),
                                     (nombre_inventado(rng), "Secretario del Comisariado"),
                                     (nombre_inventado(rng), "Tesorera del Comisariado")]
    p.membrete(nucleo.upper(), f"Municipio de {d['municipio']}, Estado de México",
               ["ACTA DE ASAMBLEA", "Asamblea general extraordinaria"], color=(0.3, 0.22, 0.12))
    p.titulo("Acta de asamblea general de ejidatarios")
    asistentes = rng.randint(58, 140)
    p.parrafo(f"En el poblado de {d['localidad']}, municipio de {d['municipio']}, siendo las "
              f"{rng.choice(['10:00', '11:00', '12:00'])} horas del día {fecha_larga(d['fecha'] - timedelta(days=20))}, "
              f"reunidos en el salón ejidal, previa segunda convocatoria, se celebró la asamblea general con la "
              f"asistencia de {asistentes} ejidatarios de un total de {asistentes + rng.randint(10, 40)}, por lo que "
              "se declaró legalmente instalada, bajo el siguiente:", 10)
    p.subtitulo("Orden del día")
    for i, t in enumerate(["Lista de asistencia y declaración del quórum.", "Lectura del acta anterior.",
                           f"Consentimiento para incorporar {d['superficie']:.2f} ha del predio «{d['predio']}» al "
                           f"programa {d['programa']} {d['anio']}.", "Designación de la persona representante ante "
                           "PROBOSQUE.", "Asuntos generales y clausura."], 1):
        p.parrafo(f"{i}. {t}", 10, sangria=12, despues=3)
    p.subtitulo("Acuerdos")
    p.parrafo(f"PRIMERO.- La asamblea aprueba por mayoría de {asistentes - rng.randint(0, 6)} votos incorporar la "
              f"superficie señalada al programa y cumplir con las obligaciones de sus Reglas de Operación. "
              f"SEGUNDO.- Se designa a {comis[0][0]} como representante para todos los trámites del programa.", 10)
    p.parrafo("No habiendo otro asunto que tratar, se cierra la presente acta, firmando al calce quienes en ella "
              "intervinieron.", 10)
    p.firmas(comis, sello=["COMISARIADO EJIDAL", nucleo.upper()[:22], d["municipio"].upper()])
    return [p]


def _plano(d, rng):
    p = _hoja(rng, escaneo=False)
    p.membrete("PLANO DE LOCALIZACIÓN DEL PREDIO", f"{d['predio']} · {d['localidad']}, {d['municipio']}",
               [f"Superficie: {d['superficie']:.4f} ha", "Proyección UTM zona 14 N (WGS 84)"], color=(0.15, 0.3, 0.35))
    x, y, w, h = MARGEN, p.y, ANCHO - 2 * MARGEN, 380
    p.rect(x, y, w, h, relleno=(0.96, 0.97, 0.94), borde=NEGRO, grosor=1)
    for i in range(1, 6):
        p.linea(x + w * i / 6, y, x + w * i / 6, y + h, 0.25, (0.75, 0.75, 0.75), True)
        p.linea(x, y + h * i / 6, x + w, y + h * i / 6, 0.25, (0.75, 0.75, 0.75), True)
    for _ in range(4):
        cx, cy = x + rng.uniform(40, w - 40), y + rng.uniform(40, h - 40)
        for k in range(4):
            r = 18 + k * 16 + rng.uniform(-4, 4)
            p.circulo(cx, cy, r, borde=(0.78, 0.66, 0.5), grosor=0.4)
    vertices = d.get("vertices")
    centro = d.get("centro_utm") or (rng.uniform(529000, 538000), rng.uniform(2108000, 2116000))
    if not vertices:
        lado = math.sqrt(d["superficie"] * 10000)
        n = rng.randint(5, 7)
        vertices = []
        for i in range(n):
            a = 2 * math.pi * i / n + rng.uniform(-0.2, 0.2)
            rr = lado * 0.62 * rng.uniform(0.82, 1.15)
            vertices.append((centro[0] + rr * math.cos(a), centro[1] + rr * math.sin(a)))
    xs, ys = [v[0] for v in vertices], [v[1] for v in vertices]
    esc = min((w - 120) / (max(xs) - min(xs) or 1), (h - 120) / (max(ys) - min(ys) or 1))
    cx0, cy0 = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    pts = [(x + w / 2 + (vx - cx0) * esc, y + h / 2 - (vy - cy0) * esc) for vx, vy in vertices]
    p.poligono(pts, relleno=(0.73, 0.86, 0.68), borde=(0.05, 0.35, 0.1), grosor=1.8)
    for i, (px, py) in enumerate(pts, 1):
        p.circulo(px, py, 3, relleno=(0.8, 0.1, 0.1), borde=None)
        p.texto(px + 5, py - 4, f"V{i}", 8, "B", (0.6, 0.05, 0.05))
    p.texto(x + w / 2, y + h / 2, d["predio"][:34], 9, "B", (0.05, 0.3, 0.1), "centro")
    nx, ny = x + w - 34, y + 22
    p.poligono([(nx, ny), (nx - 8, ny + 26), (nx, ny + 20), (nx + 8, ny + 26)], relleno=NEGRO)
    p.texto(nx, ny - 4, "N", 10, "B", NEGRO, "centro")
    metros = 10 ** round(math.log10(max(1, 120 / esc)))
    p.rect(x + 18, y + h - 26, metros * esc, 5, relleno=NEGRO)
    p.texto(x + 18, y + h - 10, f"0          {metros:,.0f} m", 7.5)
    p.y = y + h + 14
    filas = [(f"V{i}", f"{vx:,.2f}", f"{vy:,.2f}") for i, (vx, vy) in enumerate(vertices, 1)]
    p.tabla(["Vértice", "X (m)", "Y (m)"], filas, [1, 2, 2], tam=8, alto=13, alinear=["izq", "der", "der"])
    p.texto(MARGEN, p.y + 6, f"Elaboró: {d['tecnico']} · Levantamiento con GPS · {d['fecha']:%d/%m/%Y}", 8, "R", GRIS)
    return [p]


def _carta_poder(d, rng):
    apoderado = d.get("segunda") or nombre_inventado(rng)
    return _carta(rng, d, "Carta poder", [
        f"Por medio de la presente, yo, {d['representante_nombre']}, otorgo poder amplio, cumplido y bastante a "
        f"{apoderado} para que en mi nombre y representación realice ante la Protectora de Bosques del Estado de México "
        f"los trámites relacionados con la solicitud del programa {d['programa']} {d['anio']} para el predio "
        f"«{d['predio']}», ubicado en {d['localidad']}, municipio de {d['municipio']}.",
        "El apoderado podrá entregar y recibir documentos, firmar acuses y atender las notificaciones que se le hagan, "
        "sin que esto incluya el cobro de los apoyos.",
    ], firmantes=[(d["representante_nombre"], "Otorga el poder"), (apoderado, "Acepta el poder"),
                  (nombre_inventado(rng), "Testigo"), (nombre_inventado(rng), "Testigo")])


def _constancia_posesion(d, rng):
    autoridad = nombre_inventado(rng)
    return _carta(rng, d, "Constancia de posesión", [
        f"El que suscribe, Delegado Municipal de la localidad de {d['localidad']}, municipio de {d['municipio']}, HACE "
        f"CONSTAR que {d['representante_nombre']} tiene la posesión pacífica, continua y pública del predio "
        f"denominado «{d['predio']}», con una superficie aproximada de {d['superficie']:.2f} hectáreas, desde hace "
        f"más de {rng.randint(8, 30)} años, sin que a la fecha exista conflicto alguno sobre el mismo.",
        "Se extiende la presente a petición de la persona interesada, para los fines legales que le convengan.",
    ], firmantes=[(autoridad, f"Delegado Municipal de {d['localidad']}")],
        destinatario=["A quien corresponda", "P r e s e n t e"], sello=["DELEGACIÓN MUNICIPAL", d["localidad"].upper()[:20],
                                                                        d["municipio"].upper()])


def _no_litigio(d, rng):
    return _carta(rng, d, "Declaratoria de no litigio", [
        f"{d['representante_nombre']}, en mi carácter de {'representante del núcleo agrario ' + d['persona'] if d['nucleo'] else 'propietaria del predio'}, "
        f"BAJO PROTESTA DE DECIR VERDAD declaro que el predio «{d['predio']}», ubicado en {d['localidad']}, municipio "
        f"de {d['municipio']}, con superficie de {d['superficie']:.2f} hectáreas, no se encuentra en litigio ni sujeto "
        "a condicionante alguna que impida su incorporación al programa.",
        "Asimismo, manifiesto que conozco las sanciones en que incurren quienes declaran con falsedad ante una "
        "autoridad.",
    ])


def _acta_constitutiva(d, rng):
    p = _hoja(rng)
    razon = d["persona"] if not d["nucleo"] else f"Sociedad Forestal {d['localidad']}"
    p.membrete(f"NOTARÍA PÚBLICA NÚMERO {rng.randint(100, 149)} (FICTICIA)", "Acta constitutiva (extracto de muestra)",
               [f"ESCRITURA {rng.randint(10000, 40000)}"], color=(0.25, 0.2, 0.15))
    p.titulo("Constitución de sociedad", 12, razon)
    p.parrafo(f"Comparecen los señores {nombre_inventado(rng)}, {nombre_inventado(rng)} y {d['representante_nombre']} "
              f"con el objeto de constituir una sociedad denominada «{razon}», con domicilio en {d['municipio']}, "
              "Estado de México, cuyo objeto social es el aprovechamiento sustentable, la conservación y la "
              "restauración de terrenos forestales.", 10.5)
    p.tabla(["Socio", "Acciones", "Porcentaje"], [(d["representante_nombre"], 400, "40 %"),
                                                   (nombre_inventado(rng), 300, "30 %"),
                                                   (nombre_inventado(rng), 300, "30 %")], [3, 1, 1])
    p.parrafo(f"Se designa como administrador único a {d['representante_nombre']}, con facultades para pleitos y "
              "cobranzas, actos de administración y para suscribir títulos de crédito.", 10.5)
    p.firmas([(f"Lic. {nombre_inventado(rng)}", "Notario público (ficticio)")], sello=["NOTARÍA PÚBLICA", "MUESTRA"])
    return [p]


def _documento_bancario(d, rng):
    p = _hoja(rng, escaneo=False)
    rojo = (0.62, 0.1, 0.16)
    p.membrete("BANCO DE PRUEBAS, S.A.", "Institución ficticia para pruebas de software · Estado de cuenta",
               ["Cuenta de cheques", f"Periodo: 01/{d['fecha']:%m/%Y} al 28/{d['fecha']:%m/%Y}"], color=rojo)
    p.campos([("Titular", d["persona"]), ("RFC", d.get("rfc") or "XAXX010101000"),
              ("Número de cuenta", d["cuenta"]), ("CLABE interbancaria", d["clabe"]),
              ("Sucursal", f"{rng.randint(100, 999)} {d['municipio']}"), ("Moneda", "Pesos mexicanos")], 2)
    saldo = rng.randint(800, 9000) + rng.random()
    filas = [(f"01/{d['fecha']:%m}", "Saldo inicial", "", "", pesos(saldo))]
    for i in range(rng.randint(6, 9)):
        dia = 2 + i * 3
        if rng.random() < 0.4:
            m = rng.randint(500, 4000)
            saldo += m
            filas.append((f"{dia:02d}/{d['fecha']:%m}", rng.choice(["Depósito en efectivo", "Transferencia SPEI recibida"]),
                          "", pesos(m), pesos(saldo)))
        else:
            m = min(saldo - 50, rng.randint(100, 1500))
            saldo -= m
            filas.append((f"{dia:02d}/{d['fecha']:%m}", rng.choice(["Pago con tarjeta", "Retiro en cajero", "Comisión"]),
                          pesos(m), "", pesos(saldo)))
    p.subtitulo("Detalle de movimientos")
    p.tabla(["Fecha", "Concepto", "Cargos", "Abonos", "Saldo"], filas, [1, 3.2, 1.3, 1.3, 1.4],
            alinear=["izq", "izq", "der", "der", "der"])
    p.rect(ANCHO - MARGEN - 210, p.y, 210, 26, relleno=(0.95, 0.9, 0.9), borde=rojo)
    p.texto(ANCHO - MARGEN - 200, p.y + 17, "Saldo al corte", 9.5, "B", rojo)
    p.texto(ANCHO - MARGEN - 10, p.y + 17, pesos(saldo), 11, "B", NEGRO, "der")
    p.y += 44
    p.parrafo("Este estado de cuenta es una muestra con datos inventados. El banco, la cuenta y la CLABE no existen.",
              8, rgb=GRIS)
    return [p]


def _carta_compromiso(d, rng):
    return _carta(rng, d, "Carta compromiso", [
        f"Quien suscribe, {d['representante_nombre']}, persona solicitante del programa {d['programa']} {d['anio']}, me "
        f"comprometo a establecer, proteger y dar mantenimiento a la planta que se me entregue para el predio "
        f"«{d['predio']}» ({d['superficie']:.2f} ha), a realizar las actividades señaladas en mi solicitud y a permitir "
        "las visitas de verificación del personal de PROBOSQUE.",
        "Me comprometo también a reportar cualquier siniestro (incendio, helada, plaga o pastoreo) dentro de los cinco "
        "días hábiles siguientes y a conservar la superficie con uso forestal.",
    ])


def _certificado(d, rng, que="Certificado de manejo forestal"):
    p = _hoja(rng, escaneo=False)
    p.rect(30, 30, ANCHO - 60, ALTO - 84, borde=(0.55, 0.45, 0.15), grosor=3)
    p.rect(38, 38, ANCHO - 76, ALTO - 100, borde=(0.55, 0.45, 0.15), grosor=0.8)
    p.y = 90
    p.texto(ANCHO / 2, p.y, "ORGANISMO CERTIFICADOR DE PRUEBAS, A.C. (FICTICIO)", 11, "B", (0.45, 0.35, 0.1), "centro")
    p.y += 50
    p.titulo(que, 20)
    p.y += 10
    p.parrafo("Se otorga a", 11, fuente="I")
    p.y = p.bloque(MARGEN, p.y, ANCHO - 2 * MARGEN, d["persona"], 20, "B", NEGRO, 1.2, "centro") + 16
    p.y = p.bloque(MARGEN + 30, p.y, ANCHO - 2 * MARGEN - 60,
                   f"por cumplir los criterios de buen manejo en el predio «{d['predio']}», municipio de "
                   f"{d['municipio']}, Estado de México, con una superficie de {d['superficie']:.2f} hectáreas.",
                   11, "R", NEGRO, 1.45, "centro") + 24
    p.campos([("Número de certificado", f"OCP-{rng.randint(1000, 9999)}-{d['anio'] - 1}"),
              ("Vigencia", f"{d['anio'] - 1} - {d['anio'] + 4}")], 2)
    p.firmas([(nombre_inventado(rng), "Dirección de certificación"), (nombre_inventado(rng), "Auditoría de campo")],
             sello=["CERTIFICADOR", "DE PRUEBAS", "FICTICIO"])
    return [p]


def _oficio_autorizacion(d, rng, que="Autorización de aprovechamiento forestal maderable"):
    p = _hoja(rng)
    p.membrete("AUTORIDAD AMBIENTAL DE MUESTRA", "Oficina de representación ficticia en el Estado de México",
               [f"Oficio núm. OA/{rng.randint(100, 999)}/{d['anio'] - 1}", f"Expediente {rng.randint(1000, 9999)}"],
               color=(0.3, 0.3, 0.3))
    p.y += 6
    p.lugar_fecha("Toluca de Lerdo", date(d["anio"] - 1, rng.randint(1, 12), rng.randint(1, 28)))
    p.texto(MARGEN, p.y, d["persona"], 10, "B")
    p.texto(MARGEN, p.y + 13, f"{d['localidad']}, {d['municipio']}, Estado de México", 10)
    p.y += 40
    p.texto(ANCHO - MARGEN, p.y, f"ASUNTO: {que}", 9.5, "B", NEGRO, "der")
    p.y += 24
    vol = d["superficie"] * rng.uniform(40, 90)
    p.parrafo(f"En atención a su solicitud, y una vez analizado el programa de manejo forestal presentado para el predio "
              f"«{d['predio']}», esta oficina RESUELVE autorizar el aprovechamiento de un volumen total de "
              f"{vol:,.3f} m³ rollo total árbol en una superficie de {d['superficie']:.2f} hectáreas, distribuido en "
              "las anualidades siguientes:", 10.5)
    p.tabla(["Anualidad", "Superficie (ha)", "Volumen (m³ VTA)"],
            [(d["anio"] - 1 + i, f"{d['superficie'] / 3:.2f}", f"{vol / 3:,.3f}") for i in range(3)], [1, 1, 1],
            alinear=["izq", "der", "der"])
    p.parrafo("La presente autorización queda sujeta al cumplimiento de las medidas de prevención y mitigación del "
              "programa de manejo y de las condicionantes del anexo.", 10.5)
    p.firmas([(nombre_inventado(rng), "Titular de la oficina (muestra)")], sello=["AUTORIDAD", "DE MUESTRA"])
    return [p]


def _acta_nacimiento(d, rng):
    p = _hoja(rng)
    p.membrete("REGISTRO CIVIL · EXTRACTO DE ACTA DE NACIMIENTO", "Copia de muestra para pruebas de software",
               [f"Acta {rng.randint(100, 2000)}", f"Libro {rng.randint(1, 9)}"], color=(0.35, 0.3, 0.5))
    curp = d.get("curp") or curp_inventada(d["representante_nombre"], rng)
    nac = curp[4:10]
    p.campos([("Nombre", d["representante_nombre"]), ("CURP", curp),
              ("Fecha de nacimiento", f"{nac[4:6]}/{nac[2:4]}/19{nac[0:2]}"), ("Lugar de nacimiento",
                                                                              f"{d['municipio']}, México"),
              ("Sexo", {"H": "Hombre", "M": "Mujer"}.get(curp[10:11], "")), ("Nacionalidad", "Mexicana")], 2)
    p.subtitulo("Datos de los padres")
    p.campos([("Madre", nombre_inventado(rng)), ("Nacionalidad", "Mexicana"), ("Padre", nombre_inventado(rng)),
              ("Nacionalidad", "Mexicana")], 2)
    p.parrafo("Se certifica que los datos son copia fiel de los asentados en el libro correspondiente (muestra).", 9,
              rgb=GRIS)
    p.firmas([(nombre_inventado(rng), "Oficial del Registro Civil (muestra)")], sello=["REGISTRO CIVIL", "MUESTRA"])
    return [p]


def _edad(d, rng):
    nac = (d.get("curp") or "")[4:6]
    return d["anio"] - 1900 - int(nac) if nac.isdigit() else rng.randint(24, 60)


def _certificado_medico(d, rng):
    medico = "Dra. " + nombre_inventado(rng)
    p = _hoja(rng)
    p.membrete("CLÍNICA DE PRUEBAS SAN ISIDRO (FICTICIA)", f"{medico} · Cédula profesional {rng.randint(10**6, 10**7)}",
               [f"{d['municipio']}, Méx."], color=(0.1, 0.4, 0.5))
    p.titulo("Certificado médico")
    p.parrafo(f"La que suscribe, médica cirujana legalmente autorizada para ejercer la profesión, CERTIFICA que examinó a "
              f"{d['representante_nombre']}, de {_edad(d, rng)} años de edad, y que al momento del examen se "
              "encuentra clínicamente sana, sin enfermedades infectocontagiosas ni limitaciones físicas que le impidan "
              "realizar recorridos de vigilancia en terrenos forestales.", 10.5)
    p.tabla(["Signo", "Valor"], [("Presión arterial", f"{rng.randint(110, 125)}/{rng.randint(70, 82)} mmHg"),
                                 ("Frecuencia cardiaca", f"{rng.randint(62, 80)} lpm"),
                                 ("Peso y talla", f"{rng.randint(55, 85)} kg · {rng.uniform(1.55, 1.8):.2f} m"),
                                 ("Agudeza visual", "20/20")], [2, 2])
    p.parrafo("Se extiende el presente a solicitud de la persona interesada.", 10.5)
    p.firmas([(medico, "Médica cirujana")], sello=["CLÍNICA", "SAN ISIDRO", "FICTICIA"])
    return [p]


def _no_antecedentes(d, rng):
    p = _hoja(rng, escaneo=False)
    p.membrete("CONSTANCIA DE NO ANTECEDENTES PENALES", "Formato de muestra para pruebas · Sin validez",
               [f"Folio {rng.randint(10**6, 10**7)}", f"Expedida el {d['fecha']:%d/%m/%Y}"], color=(0.2, 0.2, 0.3))
    p.parrafo(f"Después de consultar las bases de datos de muestra, se hace constar que NO se encontraron antecedentes "
              f"penales a nombre de {d['representante_nombre']}, con CURP "
              f"{d.get('curp') or curp_inventada(d['representante_nombre'], rng)}.", 11)
    p.parrafo("Esta constancia tiene una vigencia de 90 días naturales a partir de su expedición.", 10)
    for i in range(30):
        for j in range(30):
            if rng.random() < 0.5:
                p.rect(ANCHO - MARGEN - 100 + i * 3.2, p.y + j * 3.2, 3.2, 3.2, relleno=NEGRO)
    p.texto(MARGEN, p.y + 40, "Verificación: código de muestra", 8, "M", GRIS)
    return [p]


def _fotografia(d, rng):
    p = _hoja(rng, escaneo=False)
    p.y = 80
    p.titulo("Fotografía de la persona guardabosque", 11, d["representante_nombre"])
    p.foto_persona(ANCHO / 2 - 80, p.y + 10, 160, 200, (0.9, 0.93, 0.98))
    p.y += 230
    p.parrafo("Fotografía tamaño infantil de muestra (silueta). Formato solicitado: JPG de 160 × 200 píxeles.", 9,
              rgb=GRIS)
    return [p]


def _proyecto_tecnico(d, rng, que="Propuesta de actividades"):
    paginas = []
    p = _hoja(rng, escaneo=False)
    p.rect(0, 0, ANCHO, 250, relleno=(0.12, 0.3, 0.17))
    p.texto(MARGEN, 110, que.upper(), 20, "B", (1, 1, 1))
    p.texto(MARGEN, 140, f"{d['predio']}", 14, "R", (0.85, 0.95, 0.85))
    p.texto(MARGEN, 162, f"{d['localidad']}, {d['municipio']}, Estado de México", 11, "R", (0.85, 0.95, 0.85))
    p.texto(MARGEN, 210, f"Programa {d['programa']} · Ejercicio {d['anio']}", 10, "B", (1, 1, 1))
    p.foto_paisaje(MARGEN, 290, ANCHO - 2 * MARGEN, 260, d["predio"], "Vista general del predio (fotografía de muestra)")
    p.y = 600
    p.campos([("Persona solicitante", d["persona"]), ("Superficie (ha)", f"{d['superficie']:.2f}"),
              ("Responsable técnico", d["tecnico"]), ("Fecha", fecha_larga(d["fecha"]))], 2)
    paginas.append(p)
    q = _hoja(rng, escaneo=False)
    q.y = 60
    q.subtitulo("1. Objetivo")
    q.parrafo(f"Mantener e incrementar la cobertura forestal de {d['superficie']:.2f} ha del predio «{d['predio']}» "
              "mediante obras de conservación de suelo, reforestación de enriquecimiento y protección contra "
              "incendios, plagas y pastoreo.", 10)
    q.subtitulo("2. Descripción del predio")
    q.parrafo(f"El predio se ubica a {rng.randint(2400, 3300)} m de altitud, con pendiente media de {rng.randint(8, 35)} % "
              f"y vegetación de {rng.choice(['bosque de pino-encino', 'bosque de oyamel', 'bosque de pino'])}. El suelo "
              f"es de tipo {rng.choice(['andosol', 'luvisol', 'cambisol'])} con erosión laminar en las partes altas.", 10)
    q.subtitulo("3. Actividades y calendario")
    acts = [("Brechas cortafuego (km)", rng.randint(1, 4)), ("Zanja trinchera (piezas)", rng.randint(200, 900)),
            ("Reforestación de enriquecimiento (plantas)", int(d["superficie"] * rng.randint(300, 700))),
            ("Cercado contra pastoreo (m)", rng.randint(200, 1200)), ("Vigilancia y monitoreo (recorridos)", 24)]
    meses = ["E", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
    q.tabla(["Actividad", "Meta"] + meses, [(a, m) + ("",) * 12 for a, m in acts], [5, 1.2] + [0.45] * 12, tam=7.5)
    filas_y = q.y - 10 - 15 * len(acts)
    x_mes = MARGEN + (ANCHO - 2 * MARGEN) * (6.2 / (6.2 + 0.45 * 12))
    w_mes = (ANCHO - 2 * MARGEN - (x_mes - MARGEN)) / 12
    for i in range(len(acts)):
        ini = rng.randint(0, 6)
        q.rect(x_mes + ini * w_mes + 1, filas_y + i * 15 + 4, w_mes * rng.randint(2, 5) - 2, 7, relleno=(0.2, 0.55, 0.3))
    q.subtitulo("4. Presupuesto")
    total = 0
    filas = []
    for a, m in acts:
        imp = m * rng.uniform(8, 40)
        total += imp
        filas.append((a, pesos(imp)))
    filas.append(("Total", pesos(total)))
    q.tabla(["Concepto", "Importe"], filas, [4, 1], alinear=["izq", "der"])
    q.firmas([(d["representante_nombre"], "Persona solicitante"), (d["tecnico"], "Responsable técnico")])
    paginas.append(q)
    return paginas


def _contrato_servicios(d, rng):
    return _carta(rng, d, "Contrato de prestación de servicios técnicos", [
        f"CONTRATO que celebran por una parte {d['persona']}, en lo sucesivo «la persona beneficiaria», y por la otra "
        f"{d['tecnico']}, prestador de servicios técnicos forestales con registro RFN-MEX-{rng.randint(1000, 9999)}, en lo "
        f"sucesivo «el prestador», para la elaboración y ejecución del estudio del predio «{d['predio']}».",
        f"PRIMERA.- El prestador elaborará el estudio técnico y dará asistencia durante el ejercicio {d['anio']}. "
        f"SEGUNDA.- El pago será de {pesos(d['superficie'] * rng.randint(900, 1800))}, cubierto en dos exhibiciones. "
        "TERCERA.- El prestador entregará los informes que PROBOSQUE requiera.",
    ], firmantes=[(d["representante_nombre"], "La persona beneficiaria"), (d["tecnico"], "El prestador")],
        destinatario=["Protectora de Bosques del Estado de México", "P r e s e n t e"])


def _designacion(d, rng):
    return _carta(rng, d, "Designación de segunda persona beneficiaria", [
        f"Por medio del presente designo a {d['segunda']} como segunda persona beneficiaria de la solicitud del predio "
        f"«{d['predio']}» del programa {d['programa']} {d['anio']}, para que, en caso de mi fallecimiento o "
        "imposibilidad física, reciba los apoyos y cumpla las obligaciones del programa.",
    ], firmantes=[(d["representante_nombre"], "Persona solicitante"), (d["segunda"], "Segunda persona beneficiaria")])


def _escrito_libre(d, rng, asunto="Escrito libre", texto=None):
    return _carta(rng, d, asunto[:70], [
        texto or (f"Por medio del presente, {d['representante_nombre']}, persona solicitante del programa "
                  f"{d['programa']} {d['anio']} para el predio «{d['predio']}», municipio de {d['municipio']}, "
                  "presento el documento requerido para integrar mi expediente."),
        "Quedo a sus órdenes para cualquier aclaración en el teléfono " + str(d.get("telefono") or "5550000000") + ".",
    ])


def _contrato_firmado(d, rng):
    paginas = []
    p = _hoja(rng)
    p.membrete("PROTECTORA DE BOSQUES DEL ESTADO DE MÉXICO", f"Programa {d['programa']} · Ejercicio {d['anio']}",
               ["CONTRATO DE ADHESIÓN", f"Folio {d.get('folio') or 'de muestra'}", "Copia firmada"])
    p.titulo("Contrato de adhesión")
    p.parrafo(f"CONTRATO DE ADHESIÓN que celebran por una parte la Protectora de Bosques del Estado de México, en lo "
              f"sucesivo «PROBOSQUE», y por la otra {d['persona']}, en lo sucesivo «la persona beneficiaria», al tenor "
              "de las declaraciones y cláusulas siguientes:", 10.5)
    p.subtitulo("Declaraciones")
    p.parrafo(f"I.- La persona beneficiaria declara ser {'el núcleo agrario' if d['nucleo'] else 'propietaria'} del "
              f"predio «{d['predio']}», ubicado en {d['localidad']}, municipio de {d['municipio']}, con una superficie "
              f"de {d['superficie']:.2f} hectáreas, y que su solicitud fue aprobada por el Comité Técnico.", 10)
    p.parrafo("II.- Ambas partes se reconocen la personalidad con la que comparecen y manifiestan su voluntad de "
              "obligarse en los términos de este contrato.", 10)
    p.subtitulo("Cláusulas")
    monto = d.get("monto") or d["superficie"] * 2400
    for i, t in enumerate([
        f"PRIMERA.- PROBOSQUE otorga un apoyo de {pesos(monto)} para las actividades del programa, que se entregará en "
        "ministraciones conforme a las Reglas de Operación.",
        "SEGUNDA.- La persona beneficiaria se obliga a realizar las actividades aprobadas, a conservar el uso forestal "
        "del predio y a permitir la verificación en campo.",
        "TERCERA.- El incumplimiento de las obligaciones dará lugar a la cancelación del apoyo y, en su caso, al "
        "reintegro de los recursos recibidos."]):
        p.parrafo(t, 10)
    p.rubrica(ANCHO - 70, ALTO - 80, d["persona"] + "rub", 0.5)
    paginas.append(p)
    q = _hoja(rng)
    q.y = 60
    q.parrafo("CUARTA.- La vigencia del presente contrato será la del ejercicio fiscal y concluirá con la entrega y "
              "aprobación del Informe Final de actividades.", 10)
    q.parrafo(f"Leído que fue por las partes, lo firman por duplicado en {d['municipio']}, Estado de México, el "
              f"{fecha_larga(d['fecha'])}.", 10)
    q.firmas([(d["representante_nombre"], "La persona beneficiaria"),
              (nombre_inventado(rng), "Por PROBOSQUE · Delegación Regional"),
              (nombre_inventado(rng), "Testigo")], sello=["PROBOSQUE", "DELEGACIÓN", str(d["delegacion"]).upper()[:18]])
    paginas.append(q)
    return paginas


def _documento_sesion(d, rng, que="Sesión de seguimiento"):
    p = _hoja(rng, escaneo=False)
    numero = rng.randint(2, 9)
    p.membrete("COMITÉ TÉCNICO DE PROBOSQUE", f"{numero}.ª Sesión ordinaria {d['anio']} · {que}",
               ["DOCUMENTO DE LA SESIÓN", f"CT/{d['anio']}/{numero:02d}"])
    p.titulo(que, 13, f"Sala de juntas, Metepec, Estado de México · {fecha_larga(d['fecha'])}")
    p.subtitulo("Orden del día")
    puntos = ["Lista de asistencia y declaración del quórum.", "Lectura y aprobación del orden del día.",
              f"Presentación de {que.lower()}.", "Acuerdos.", "Asuntos generales."]
    for i, t in enumerate(puntos, 1):
        p.parrafo(f"{i}. {t}", 10, sangria=12, despues=3)
    p.subtitulo("Casos que se presentan")
    filas = [(f"{d['clave_programa']}-{d['anio']}-{rng.randint(100, 999)}", nombre_inventado(rng),
              rng.choice(["Amecameca", "Tlalmanalco", "Juchitepec", "Ozumba", "Atlautla"]),
              rng.choice(["Para pago", "Seguimiento", "Para acuerdo"])) for _ in range(6)]
    p.tabla(["Folio", "Persona beneficiaria", "Municipio", "Asunto"], filas, [1.4, 2.6, 1.4, 1.2])
    p.subtitulo("Acuerdos")
    p.parrafo(f"CT-{numero:02d}-01.- Se aprueba lo presentado en el punto 3 y se instruye a las áreas responsables "
              "dar seguimiento en los plazos de las Reglas de Operación.", 10)
    p.firmas([(nombre_inventado(rng), "Presidencia del Comité"), (nombre_inventado(rng), "Secretaría Técnica"),
              (nombre_inventado(rng), "Vocal")])
    return [p]


def _listado(d, rng, que="Listado preliminar de personas beneficiarias"):
    p = _hoja(rng, escaneo=False)
    p.membrete("PROTECTORA DE BOSQUES DEL ESTADO DE MÉXICO", f"Programa {d['programa']} · Ejercicio {d['anio']}",
               [re.split(r" de ", que)[0].upper()[:28], fecha_larga(d["fecha"])])
    p.titulo(que)
    filas = []
    total = 0
    for i in range(1, 19):
        sup = round(rng.uniform(2, 40), 2)
        monto = sup * 2400
        total += monto
        filas.append((i, f"{d['clave_programa']}-{d['anio']}-{rng.randint(100, 999)}", nombre_inventado(rng),
                      rng.choice(["Amecameca", "Tlalmanalco", "Juchitepec", "Ozumba", "Atlautla", "Ecatzingo"]),
                      f"{sup:.2f}", pesos(monto)))
    p.tabla(["#", "Folio", "Persona beneficiaria", "Municipio", "Ha", "Monto"], filas, [0.4, 1.4, 2.8, 1.3, 0.7, 1.2],
            tam=8, alto=14, alinear=["izq", "izq", "izq", "izq", "der", "der"])
    p.texto(ANCHO - MARGEN, p.y + 4, f"Total: {pesos(total)}", 10, "B", NEGRO, "der")
    p.y += 14
    p.firmas([(nombre_inventado(rng), "Secretaría Técnica del Comité")])
    return [p]


def _acta_caso_fortuito(d, rng):
    p = _hoja(rng)
    p.membrete("ACTA CIRCUNSTANCIADA DE HECHOS", f"Siniestro en el predio «{d['predio']}»",
               [f"{d['municipio']}, Méx.", fecha_larga(d["fecha"])], color=(0.5, 0.25, 0.1))
    afect = round(d["superficie"] * rng.uniform(0.08, 0.2), 2)
    p.parrafo(f"En la localidad de {d['localidad']}, municipio de {d['municipio']}, siendo las "
              f"{rng.randint(9, 13)}:00 horas del {fecha_larga(d['fecha'])}, se constituyeron en el predio "
              f"«{d['predio']}» {d['representante_nombre']}, persona beneficiaria, y {d['tecnico']}, personal técnico de "
              "la Delegación, para hacer constar los siguientes:", 10.5)
    p.subtitulo("Hechos")
    p.parrafo(f"Durante la madrugada de los días {(d['fecha'] - timedelta(days=9)).day} y "
              f"{(d['fecha'] - timedelta(days=8)).day} se registró una helada severa que dañó la planta establecida en la "
              f"parte alta del predio. Se recorrió la superficie y se estimó una afectación de {afect} hectáreas, con "
              f"mortandad aproximada de {rng.randint(35, 70)} % de la planta en esa zona.", 10.5)
    p.foto_paisaje(MARGEN, p.y, (ANCHO - 2 * MARGEN) / 2 - 6, 140, d["predio"] + "1", "Zona afectada por la helada")
    p.foto_paisaje(ANCHO / 2 + 6, p.y, (ANCHO - 2 * MARGEN) / 2 - 6, 140, d["predio"] + "2", "Planta dañada")
    p.y += 168
    p.parrafo("Se levanta la presente para los efectos de la verificación del programa, firmando quienes intervinieron.",
              10.5)
    p.firmas([(d["representante_nombre"], "Persona beneficiaria"), (d["tecnico"], "Personal técnico"),
              (nombre_inventado(rng), "Testigo")])
    return [p]


def _comprobante_deposito(d, rng, que="Comprobante de depósito"):
    p = _hoja(rng)
    rojo = (0.62, 0.1, 0.16)
    x, y, w, h = MARGEN + 40, 80, ANCHO - 2 * MARGEN - 80, 300
    p.rect(x, y, w, h, relleno=(0.99, 0.97, 0.95), borde=rojo, grosor=1.2)
    p.rect(x, y, w, 34, relleno=rojo)
    p.texto(x + 14, y + 22, "BANCO DE PRUEBAS, S.A.", 12, "B", (1, 1, 1))
    p.texto(x + w - 14, y + 22, que.upper(), 9, "B", (1, 1, 1), "der")
    monto = d.get("monto") or round(d["superficie"] * rng.uniform(600, 1500), 2)
    p.y = y + 48
    for et, v in [("Fecha de operación", f"{d['fecha']:%d/%m/%Y}  {rng.randint(9, 17)}:{rng.randint(10, 59)}"),
                  ("Sucursal", f"{rng.randint(100, 999)} {d['municipio']}"),
                  ("Cuenta de destino", "FIPASAHEM · Cuenta concentradora (muestra)"),
                  ("Referencia", f"{d.get('folio') or d['clave_programa'] + '-' + str(d['anio'])}"),
                  ("Depositante", d["representante_nombre"]),
                  ("Importe", pesos(monto)),
                  ("Número de autorización", f"{rng.randint(10**7, 10**8 - 1)}")]:
        p.texto(x + 16, p.y + 12, et, 8.5, "R", GRIS)
        p.texto(x + w - 16, p.y + 12, v, 10, "MB" if et in ("Importe", "Número de autorización") else "B", NEGRO, "der")
        p.linea(x + 16, p.y + 17, x + w - 16, p.y + 17, 0.3, (0.8, 0.8, 0.8), True)
        p.y += 26
    p.ops.append("q /GS2 gs")
    p.texto_girado(x + w - 80, y + h - 50, "PAGADO", 26, -14, "B", (0.1, 0.45, 0.2), "GS2")
    p.ops.append("Q")
    p.y = y + h + 20
    p.parrafo("Conserve este comprobante. Operación de muestra en una institución ficticia.", 8.5, rgb=GRIS)
    return [p]


def _aviso_fallecimiento(d, rng):
    familiar = d.get("segunda") or nombre_inventado(rng)
    p = _carta(rng, d, "Aviso de fallecimiento de la persona beneficiaria", [
        f"Por medio del presente, yo, {familiar}, designada como segunda persona beneficiaria en la solicitud del "
        f"predio «{d['predio']}», informo que {d['persona']}, persona beneficiaria del programa {d['programa']} "
        f"{d['anio']}, falleció el {fecha_larga(d['fecha'] - timedelta(days=rng.randint(10, 40)))}.",
        "Adjunto copia del acta de defunción y solicito que se me reconozca como persona beneficiaria para continuar "
        "con las actividades y obligaciones del programa.",
    ], firmantes=[(familiar, "Segunda persona beneficiaria")])
    return p


def _bitacora(d, rng):
    p = _hoja(rng)
    p.membrete("BITÁCORA DEL PROGRAMA DE MANEJO", f"{d['predio']} · {d['municipio']}",
               [f"Ejercicio {d['anio']}", f"Responsable: {d['tecnico']}"], color=(0.15, 0.3, 0.35))
    filas = []
    f = d["fecha"] - timedelta(days=120)
    for _ in range(14):
        f += timedelta(days=rng.randint(4, 10))
        filas.append((f"{f:%d/%m/%Y}", rng.choice(["Marqueo de arbolado", "Derribo y troceo", "Arrime a brecha",
                                                   "Limpia de residuos", "Recorrido de vigilancia",
                                                   "Reforestación en área de corta", "Mantenimiento de brecha"]),
                      f"{rng.uniform(0.2, 2.5):.2f} ha", rng.choice(["Sin novedad", "Concluido", "Avance 50 %",
                                                                    "Lluvia, se suspende"])))
    p.tabla(["Fecha", "Actividad", "Avance", "Observaciones"], filas, [1.2, 2.8, 1, 2], tam=8.5, alto=17)
    p.firmas([(d["tecnico"], "Responsable técnico"), (d["representante_nombre"], "Persona beneficiaria")])
    return [p]


def _desistimiento(d, rng):
    return _carta(rng, d, "Escrito de desistimiento", [
        f"Por así convenir a mis intereses, me desisto de la solicitud del programa {d['programa']} {d['anio']} "
        f"presentada para el predio «{d['predio']}», municipio de {d['municipio']}"
        f"{', con folio ' + d['folio'] if d.get('folio') else ''}.",
        "Manifiesto que no he recibido recurso alguno del programa y que entiendo que el apoyo podrá asignarse a otra "
        "solicitud de la lista de espera.",
    ], recibido=True)


def _prorroga(d, rng):
    return _carta(rng, d, "Solicitud de prórroga", [
        f"En relación con la solicitud del predio «{d['predio']}»{' (folio ' + d['folio'] + ')' if d.get('folio') else ''}, "
        "solicito una prórroga de diez días hábiles para entregar la documentación requerida, debido a que el "
        "documento de la cuenta bancaria está en trámite en la sucursal.",
        "Me comprometo a entregarlo dentro del nuevo plazo.",
    ], recibido=True)


def _informe_final(d, rng, firmado=False):
    paginas = []
    p = _hoja(rng, escaneo=firmado)
    p.membrete("INFORME FINAL DE ACTIVIDADES", f"Programa {d['programa']} · Ejercicio {d['anio']}",
               [d.get("folio") or "Folio de muestra", d["predio"][:34]])
    p.campos([("Persona beneficiaria", d["persona"]), ("Predio", d["predio"]),
              ("Municipio", d["municipio"]), ("Superficie apoyada (ha)", f"{d['superficie']:.2f}"),
              ("Periodo que se informa", f"Enero - {MESES[d['fecha'].month - 1]} {d['anio']}"),
              ("Responsable técnico", d["tecnico"])], 2)
    p.subtitulo("Actividades realizadas")
    plantas = int(d["superficie"] * 1100)
    vivas = int(plantas * rng.uniform(0.72, 0.9))
    filas = [("Plantación (plantas)", f"{plantas:,}", f"{plantas:,}", "100 %"),
             ("Planta viva al cierre", f"{plantas:,}", f"{vivas:,}", f"{vivas / plantas:.0%}".replace("%", " %")),
             ("Cajeteo y deshierbe (ha)", f"{d['superficie']:.2f}", f"{d['superficie']:.2f}", "100 %"),
             ("Brecha cortafuego (km)", "2.0", f"{rng.uniform(1.6, 2.0):.1f}", "90 %"),
             ("Recorridos de vigilancia", "12", str(rng.randint(10, 12)), "92 %")]
    p.tabla(["Actividad", "Programado", "Realizado", "Avance"], filas, [3, 1.2, 1.2, 1],
            alinear=["izq", "der", "der", "der"])
    p.subtitulo("Resultados")
    p.parrafo(f"Se establecieron {plantas:,} plantas en {d['superficie']:.2f} ha con una sobrevivencia estimada de "
              f"{vivas / plantas:.0%}. ".replace("%", " %") +
              "No se presentaron incendios en el periodo; se registró daño menor por pastoreo en el lindero sur, que se "
              "atendió con la reparación del cercado.", 10)
    paginas.append(p)
    q = _hoja(rng, escaneo=firmado)
    q.y = 60
    q.subtitulo("Memoria fotográfica")
    w = (ANCHO - 2 * MARGEN) / 2 - 8
    for i, ley in enumerate(["Planta establecida en el área norte", "Brecha cortafuego", "Cajeteo y deshierbe",
                             "Recorrido de verificación"]):
        q.foto_paisaje(MARGEN + (i % 2) * (w + 16), q.y + (i // 2) * 190, w, 160, d["predio"] + ley, ley)
    q.y += 390
    q.firmas([(d["representante_nombre"], "Persona beneficiaria"), (d["tecnico"], "Responsable técnico")],
             firmadas=firmado)
    if firmado:
        q.sello_recibido(ANCHO - MARGEN - 170, q.y + 10, d["fecha"] + timedelta(days=2),
                         "DELEGACIÓN " + str(d["delegacion"]).upper())
    paginas.append(q)
    return paginas


def _reporte_mensual(d, rng):
    p = _hoja(rng)
    mes = d.get("mes") or MESES[d["fecha"].month - 1]
    p.membrete("PROGRAMA ESTATAL DE GUARDABOSQUES", f"Reporte mensual de actividades · {mes} {d['anio']}",
               [d["persona"][:30], f"Núcleo agrario: {d.get('nucleo_agrario') or 'Ejido ' + d['localidad']}"],
               color=(0.2, 0.35, 0.15))
    filas = []
    for dia in range(1, 29, 2):
        filas.append((f"{dia:02d}", rng.choice(["Recorrido de vigilancia", "Brecha cortafuego", "Detección de plaga",
                                                "Plática a la comunidad", "Apoyo en combate de incendio"]),
                      f"{rng.uniform(3, 14):.1f}", rng.choice(["Sin novedad", "Tala clandestina: se avisó", "Sin novedad",
                                                               "Árboles con descortezador", "Sin novedad"])))
    p.tabla(["Día", "Actividad", "Km", "Observaciones"], filas, [0.6, 3, 0.7, 3], tam=8.5, alto=16,
            alinear=["izq", "izq", "der", "izq"])
    km = sum(float(f[2]) for f in filas)
    p.parrafo(f"Total del mes: {len(filas)} recorridos y {km:.1f} km. Se entregan las coordenadas de los puntos con "
              "novedad en el anexo.", 10)
    p.firmas([(d["persona"], "Guardabosque"), (nombre_inventado(rng), "Presidente del Comisariado")],
             sello=["COMISARIADO", "EJIDAL", d["municipio"].upper()[:16]])
    return [p]


def _solicitud_sustitucion(d, rng):
    nuevo = nombre_inventado(rng)
    return _carta(rng, d, "Solicitud de sustitución de guardabosque", [
        f"Los integrantes del Comisariado del núcleo agrario solicitamos la sustitución de {d['persona']} como "
        f"guardabosque, por cambio de residencia, y proponemos en su lugar a {nuevo}, quien cumple los requisitos de "
        "las Reglas de Operación.",
        "Anexamos su identificación, CURP, comprobante de domicilio y el acta de asamblea en la que se acordó la "
        "propuesta.",
    ], firmantes=d.get("comisariado") or [(nombre_inventado(rng), "Presidente del Comisariado"),
                                          (nombre_inventado(rng), "Secretario del Comisariado")],
        sello=["COMISARIADO", "EJIDAL", d["municipio"].upper()[:16]])


def _formato_verificacion(d, rng):
    p = _hoja(rng)
    p.membrete("PROTECTORA DE BOSQUES DEL ESTADO DE MÉXICO", f"Verificación en campo · {d['programa']} {d['anio']}",
               ["FORMATO DE VERIFICACIÓN", d.get("folio") or "Folio de muestra", f"Delegación {d['delegacion']}"])
    p.titulo("Acta de verificación en campo")
    verificada = round(d["superficie"] * rng.uniform(0.85, 1.0), 2)
    p.campos([("Persona beneficiaria", d["persona"]), ("Predio", d["predio"]), ("Municipio", d["municipio"]),
              ("Fecha de la visita", f"{d['fecha']:%d/%m/%Y}"), ("Superficie apoyada (ha)", f"{d['superficie']:.2f}"),
              ("Superficie verificada (ha)", f"{verificada:.2f}")], 2, mano=True)
    p.subtitulo("Muestreo de sobrevivencia")
    filas = []
    for i in range(1, 7):
        plantadas = rng.randint(45, 60)
        vivas = int(plantadas * rng.uniform(0.7, 0.95))
        filas.append((f"S-{i}", f"{rng.uniform(530000, 538000):,.0f}", f"{rng.uniform(2108000, 2116000):,.0f}", plantadas,
                      vivas, f"{vivas / plantadas:.0%}".replace("%", " %")))
    p.tabla(["Sitio", "X", "Y", "Plantadas", "Vivas", "Sobrevivencia"], filas, [0.8, 1.2, 1.4, 1, 1, 1.2],
            alinear=["izq", "der", "der", "der", "der", "der"])
    p.subtitulo("Observaciones")
    p.parrafo("Se recorrió el predio con la persona beneficiaria. La planta se encuentra en buen estado en general; en la "
              "parte alta hay daño por helada que se documenta en acta aparte. Las obras de conservación de suelo están "
              "concluidas.", 10)
    p.firmas([(d["tecnico"], "Personal técnico de la Delegación"), (d["representante_nombre"], "Persona beneficiaria")])
    return [p]


def _generico(d, rng):
    return _escrito_libre(d, rng)


# clave: (nombre de archivo, título, función)
TIPOS = {
    "solicitud_unica": ("solicitud_unica_FO-PB-501-A", "Solicitud Única (FO-PB-501-A)", _solicitud_unica),
    "registro_informacion": ("registro_de_informacion_FO-PB-502", "Registro de Información (FO-PB-502)",
                             _registro_informacion),
    "identificacion": ("identificacion_oficial", "Identificación oficial", _identificacion),
    "curp": ("curp", "Constancia de CURP", _curp),
    "comprobante_domicilio": ("comprobante_de_domicilio", "Comprobante de domicilio", _comprobante_domicilio),
    "acreditacion_propiedad": ("acreditacion_de_la_propiedad", "Acreditación de la propiedad",
                               _acreditacion_propiedad),
    "acta_asamblea": ("acta_de_asamblea", "Acta de asamblea", _acta_asamblea),
    "plano": ("plano_de_localizacion", "Plano de localización", _plano),
    "carta_poder": ("carta_poder", "Carta poder", _carta_poder),
    "constancia_posesion": ("constancia_de_posesion", "Constancia de posesión", _constancia_posesion),
    "no_litigio": ("declaratoria_de_no_litigio", "Declaratoria de no litigio", _no_litigio),
    "acta_constitutiva": ("acta_constitutiva", "Acta constitutiva", _acta_constitutiva),
    "documento_bancario": ("comprobante_cuenta_bancaria", "Estado de cuenta bancario", _documento_bancario),
    "carta_compromiso": ("carta_compromiso", "Carta compromiso", _carta_compromiso),
    "certificado": ("certificado", "Certificado", _certificado),
    "oficio_autorizacion": ("oficio_de_autorizacion", "Oficio de autorización", _oficio_autorizacion),
    "acta_nacimiento": ("acta_de_nacimiento", "Acta de nacimiento", _acta_nacimiento),
    "certificado_medico": ("certificado_medico", "Certificado médico", _certificado_medico),
    "no_antecedentes": ("constancia_de_no_antecedentes", "Constancia de no antecedentes penales", _no_antecedentes),
    "fotografia": ("fotografia", "Fotografía", _fotografia),
    "proyecto_tecnico": ("propuesta_de_actividades", "Propuesta de actividades", _proyecto_tecnico),
    "contrato_servicios": ("contrato_de_servicios_tecnicos", "Contrato de servicios técnicos", _contrato_servicios),
    "designacion": ("designacion_segunda_persona", "Designación de segunda persona beneficiaria", _designacion),
    "escrito_libre": ("escrito_libre", "Escrito libre", _escrito_libre),
    "contrato_firmado": ("contrato_firmado", "Contrato de adhesión firmado", _contrato_firmado),
    "documento_sesion": ("documento_de_sesion", "Documento de la sesión", _documento_sesion),
    "listado": ("listado", "Listado de personas beneficiarias", _listado),
    "acta_caso_fortuito": ("acta_caso_fortuito", "Acta de caso fortuito", _acta_caso_fortuito),
    "comprobante_deposito": ("comprobante_de_deposito", "Comprobante de depósito", _comprobante_deposito),
    "aviso_fallecimiento": ("aviso_de_fallecimiento", "Aviso de fallecimiento", _aviso_fallecimiento),
    "bitacora": ("bitacora_programa_de_manejo", "Bitácora del programa de manejo", _bitacora),
    "desistimiento": ("escrito_de_desistimiento", "Escrito de desistimiento", _desistimiento),
    "prorroga": ("escrito_de_prorroga", "Escrito de prórroga", _prorroga),
    "informe_final": ("informe_final_de_actividades", "Informe Final de actividades", _informe_final),
    "informe_final_firmado": ("informe_final_firmado", "Informe Final firmado",
                              lambda d, rng: _informe_final(d, rng, True)),
    "formato_verificacion": ("formato_de_verificacion", "Formato de verificación en campo", _formato_verificacion),
    "reporte_mensual": ("reporte_mensual_guardabosque", "Reporte mensual de Guardabosque", _reporte_mensual),
    "solicitud_sustitucion": ("solicitud_de_sustitucion", "Solicitud de sustitución", _solicitud_sustitucion),
    "documento_generico": ("documento_generico", "Documento", _generico),
}

# Tipos que admiten un título propio (el texto del requisito o lo que se pida).
_CON_TITULO = {"certificado": _certificado, "oficio_autorizacion": _oficio_autorizacion,
               "proyecto_tecnico": _proyecto_tecnico, "documento_sesion": _documento_sesion, "listado": _listado,
               "comprobante_deposito": _comprobante_deposito}


def pdf(tipo, titulo=None, **datos):
    """El PDF (bytes) del ``tipo`` de documento con los datos dados (los que falten se toman de ``EJEMPLO``)."""
    if tipo not in TIPOS:
        raise KeyError(f"Tipo de documento de prueba desconocido: {tipo}")
    d, _ = completar(datos)
    rng = random.Random(_semilla(tipo, titulo, sorted((k, str(v)) for k, v in d.items())))
    if titulo and tipo in _CON_TITULO:
        paginas = _CON_TITULO[tipo](d, rng, titulo)
    elif titulo and tipo == "escrito_libre":
        paginas = _escrito_libre(d, rng, titulo)
    else:
        paginas = TIPOS[tipo][2](d, rng)
    return _armar(paginas, titulo or TIPOS[tipo][1], AVISO)


# Del texto de un requisito de las reglas al tipo de documento (el primero que coincide).
_REQUISITOS = [
    (r"documento bancario|cuenta bancaria|estado de cuenta|instituci[oó]n bancaria|contrato bancario|bancari", "documento_bancario"),
    (r"solicitud [uú]nica", "solicitud_unica"),
    (r"registro de informaci[oó]n", "registro_informacion"),
    (r"identificaci[oó]n oficial", "identificacion"),
    (r"\bCURP\b|clave [uú]nica de registro", "curp"),
    (r"comprobante de domicilio|radicar en", "comprobante_domicilio"),
    (r"constancias? de posesi[oó]n", "constancia_posesion"),
    (r"no litigio|no existencia de ning", "no_litigio"),
    (r"acta constitutiva", "acta_constitutiva"),
    (r"acta de asamblea|ratificaci[oó]n", "acta_asamblea"),
    (r"carta poder", "carta_poder"),
    (r"plano|croquis|pol[ií]gono", "plano"),
    (r"certificado m[eé]dico|f[ií]sicamente sano", "certificado_medico"),
    (r"antecedentes penales", "no_antecedentes"),
    (r"acta de nacimiento", "acta_nacimiento"),
    (r"fotograf[ií]a", "fotografia"),
    (r"certificado parcelario|certificado de manejo|cadena de custodia|certificado internacional|FSC", "certificado"),
    (r"contrato de prestaci[oó]n de servicios", "contrato_servicios"),
    (r"contrato de adhesi[oó]n", "contrato_firmado"),
    (r"carta compromiso|carta responsiva|carta firmada", "carta_compromiso"),
    (r"^\s*Ser personas? ", "escrito_libre"),
    (r"oficio de autorizaci[oó]n|autorizaci[oó]n de funcionamiento|aprovechamiento", "oficio_autorizacion"),
    (r"proyecto t[eé]cnico|propuesta de actividades|PTRFI|carta de abastecimiento", "proyecto_tecnico"),
    (r"carpeta b[aá]sica|PHINA|escritura|acreditar la (legal )?propiedad|propiedad o posesi[oó]n|usufructo|"
     r"arrendamiento|comodato|superficie total", "acreditacion_propiedad"),
    (r"segunda persona beneficiaria", "designacion"),
]

# Título propio para los tipos genéricos, según el requisito.
_TITULOS = [
    (r"certificado parcelario", "Certificado parcelario"), (r"cadena de custodia", "Certificado de cadena de custodia"),
    (r"FSC|internacional", "Certificado internacional de manejo"), (r"certificado de manejo", "Certificado de manejo forestal"),
    (r"funcionamiento del centro", "Autorización de funcionamiento del centro de almacenamiento"),
    (r"PTRFI|proyecto t[eé]cnico", "Proyecto técnico de restauración forestal integral"),
    (r"abastecimiento", "Carta de abastecimiento de materia prima"),
]


def tipo_para_requisito(texto):
    for patron, tipo in _REQUISITOS:
        if re.search(patron, texto or "", re.I):
            return tipo
    return "escrito_libre"


def para_requisito(texto, **datos):
    """El documento que una persona entregaría para el requisito de las reglas con ese texto."""
    tipo = tipo_para_requisito(texto)
    titulo = next((t for patron, t in _TITULOS if re.search(patron, texto or "", re.I)), None)
    if tipo == "escrito_libre":
        titulo = "Documento: " + re.split(r"[.:;(]", texto or "Documento")[0][:60]
    return pdf(tipo, titulo, **datos)


def nombre_archivo(tipo):
    return TIPOS[tipo][0] + ".pdf"


def guardar(carpeta, tipos, **datos):
    """Escribe en ``carpeta`` los documentos de los ``tipos`` (lista de claves o de pares (archivo, clave[, título]))."""
    from pathlib import Path

    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    escritos = []
    for t in tipos:
        archivo, clave, titulo = (nombre_archivo(t), t, None) if isinstance(t, str) else (t[0], t[1], (t[2:] or [None])[0])
        (carpeta / archivo).write_bytes(pdf(clave, titulo, **datos))
        escritos.append(archivo)
    return escritos
