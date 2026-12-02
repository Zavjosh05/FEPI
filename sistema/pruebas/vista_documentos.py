"""Apoyo de los videos de demostración (documentacion/3_sprints/sprint_N/video/grabacion): muestra en pantalla los
documentos que se suben y los que genera el sistema.

- ``marca()`` y ``nuevos(desde)``: los acuses y documentos que el sistema guardó después de una marca (con su PDF).
- ``tarjeta_html(documentos)``: las primeras páginas de cada PDF como imágenes, lado a lado, para una tarjeta del video.

Los PDF se convierten a imagen con pypdfium2 (requirements-pruebas.txt). No lo usa ninguna prueba del proyecto.
"""
import base64
import html
import io


def paginas_png(contenido, paginas=1, alto=1000):
    """Las primeras ``paginas`` del PDF como PNG en base64 (``data:`` URI), de ``alto`` píxeles."""
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(contenido)
    salida = []
    for i in range(min(paginas, len(doc))):
        pagina = doc[i]
        escala = alto / pagina.get_height()
        imagen = pagina.render(scale=escala).to_pil()
        buf = io.BytesIO()
        imagen.save(buf, "PNG", optimize=True)
        salida.append("data:image/png;base64," + base64.b64encode(buf.getvalue()).decode())
    doc.close()
    return salida


# Tipos de documento que expide el sistema (los demás los sube una persona).
GENERADOS = {"dictamen", "oficio_pago", "acuse"}


def _propios():
    """Documentos que el sistema guarda en su propio modelo (no como acuse): (modelo, campo, título)."""
    from contrato.models import Contrato, ValePlanta
    from seguimiento.models import CierreEjercicio

    return [(Contrato, "archivo", lambda o: f"Contrato {o.folio}"),
            (ValePlanta, "archivo", lambda o: f"Vale de Planta {o.folio}"),
            (CierreEjercicio, "archivo", lambda o: f"Informe anual {o.ejercicio.programa.clave} {o.ejercicio.anio}")]


def marca():
    """El último acuse y el último documento guardados hasta ahora, y los archivos propios que ya existían."""
    from nucleo.models import Acuse, Documento

    existentes = {(m.__name__, pk, nombre) for m, campo, _ in _propios()
                  for pk, nombre in m.objects.exclude(**{campo: ""}).values_list("pk", campo)}
    return (Acuse.objects.order_by("-id").values_list("id", flat=True).first() or 0,
            Documento.objects.order_by("-id").values_list("id", flat=True).first() or 0,
            existentes)


def nuevos(desde, acuses=True, documentos=True, subidos=False):
    """Los PDF que el sistema guardó después de ``desde`` (de ``marca()``): [(título, bytes)]. Con ``subidos=False`` se
    omiten los documentos que entregó una persona (requisitos y archivos subidos) y quedan los que generó el sistema."""
    from nucleo.models import Acuse, Documento

    salida = []
    for modelo, campo, titulo in _propios():  # contrato, vale o informe: van antes de su acuse
        for obj in modelo.objects.exclude(**{campo: ""}).order_by("pk"):
            archivo = getattr(obj, campo)
            if (modelo.__name__, obj.pk, archivo.name) in desde[2]:
                continue
            with archivo.open("rb") as f:
                contenido = f.read()
            if contenido.startswith(b"%PDF"):
                salida.append((titulo(obj), contenido))
    if acuses:
        for a in Acuse.objects.filter(id__gt=desde[0]).exclude(archivo="").order_by("id"):
            with a.archivo.open("rb") as f:
                salida.append((f"{a.titulo} · {a.folio}", f.read()))
    if documentos:
        for d in Documento.objects.filter(id__gt=desde[1]).exclude(archivo="").order_by("id"):
            if not subidos and d.tipo not in GENERADOS:
                continue
            with d.archivo.open("rb") as f:
                contenido = f.read()
            if contenido.startswith(b"%PDF"):
                salida.append((d.nombre, contenido))
    vistos, unicos = set(), []
    for titulo, contenido in salida:  # un dictamen puede ser a la vez documento y acuse
        if contenido not in vistos:
            vistos.add(contenido)
            unicos.append((titulo, contenido))
    return unicos


def tarjeta_html(documentos, ancho=1280, alto_disponible=540, paginas=1):
    """HTML con las páginas de los ``documentos`` [(título, bytes)] lado a lado, cada una con su título abajo."""
    imagenes = []
    for titulo, contenido in documentos:
        for i, src in enumerate(paginas_png(contenido, paginas)):
            imagenes.append((titulo + (f" (hoja {i + 1})" if paginas > 1 and i else ""), src))
    n = max(1, len(imagenes))
    alto = alto_disponible - 30
    ancho_hoja = min(int(alto * 612 / 792), int((ancho - 92 - 22 * (n - 1)) / n))
    alto = int(ancho_hoja * 792 / 612)
    piezas = "".join(
        f"<figure style='margin:0;width:{ancho_hoja}px'><img src='{src}' style='width:{ancho_hoja}px;height:{alto}px;"
        f"display:block;background:#fff;border:1px solid #b9c2b9;box-shadow:0 6px 18px rgba(0,0,0,.22)'>"
        f"<figcaption style='font-size:14px;color:#333;text-align:center;margin-top:6px;white-space:nowrap;overflow:hidden;"
        f"text-overflow:ellipsis'>{html.escape(t)}</figcaption></figure>"
        for t, src in imagenes)
    return (f"<div style='position:absolute;top:96px;left:0;right:0;bottom:56px;display:flex;gap:22px;"
            f"justify-content:center;align-items:center'>{piezas}</div>")
