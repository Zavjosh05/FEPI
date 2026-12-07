"""Validación común del formato de los archivos que se suben al sistema (D-68).

Cada servicio que recibe un archivo ya revisaba su extensión; nadie revisaba que el contenido correspondiera (un PDF
renombrado a ``.jpg`` o un ``.zip`` cualquiera pasaban). Aquí se juntan las dos revisiones para que todos los
formularios digan lo mismo:

- ``exigir_formato(archivo, extensiones, etiqueta)``: la extensión es una de las pedidas, el archivo no está vacío y su
  contenido corresponde a la extensión. Lanza ``ValidationError`` con lo que se esperaba.
- ``ValidadorArchivo(extensiones)``: lo mismo como validador de un ``forms.FileField``.
- ``campo_archivo(label, extensiones, ...)``: ``FileField`` con su validador y su atributo ``accept``; con ``accept``
  el navegador también avisa al elegir el archivo (``estaticos/js/archivos.js``).

La revisión del contenido es por la firma de los primeros bytes (PDF, JPG, PNG, ZIP) o por el texto (KML, GeoJSON);
las reglas de cada documento (vigencia, medidas de la fotografía, polígono dentro del municipio…) siguen en su servicio.
"""
import json
from pathlib import Path

from django import forms
from django.core.exceptions import ValidationError
from django.utils.deconstruct import deconstructible

DOCUMENTOS = (".pdf", ".jpg", ".jpeg", ".png")
GEOGRAFICOS = (".geojson", ".json", ".kml", ".zip")

NOMBRES = {
    ".pdf": "PDF", ".jpg": "JPG", ".jpeg": "JPG", ".png": "PNG", ".geojson": "GeoJSON", ".json": "GeoJSON",
    ".kml": "KML", ".zip": ".zip", ".cer": ".cer", ".crt": ".crt", ".pem": ".pem", ".key": ".key",
}
TIPOS_GEOJSON = {"FeatureCollection", "Feature", "Polygon", "MultiPolygon", "GeometryCollection"}
_LEER_MAX = 25 * 1024 * 1024    # más grande que esto solo se revisa la cabecera


def describir(extensiones):
    """«PDF, JPG o PNG» a partir de las extensiones (sin repetir JPG por .jpeg)."""
    nombres = []
    for e in extensiones:
        n = NOMBRES.get(e.lower(), e.lower())
        if n not in nombres:
            nombres.append(n)
    return nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " o " + nombres[-1]


def accept(extensiones):
    """Valor del atributo ``accept`` de un ``<input type="file">``."""
    return ",".join(dict.fromkeys(e.lower() for e in extensiones))


def _leer(archivo):
    archivo.seek(0)
    try:
        contenido = archivo.read(_LEER_MAX)
    except TypeError:   # objetos tipo archivo que solo ofrecen read() sin tamaño
        contenido = archivo.read()
    archivo.seek(0)
    return contenido or b""


def motivo_contenido(extension, contenido):
    """"" si ``contenido`` corresponde a ``extension``; si no, por qué no (en minúsculas, para unirlo a una frase)."""
    ext = extension.lower()
    if ext == ".pdf":
        return "" if b"%PDF-" in contenido[:1024] else "su contenido no es un PDF"
    if ext in (".jpg", ".jpeg"):
        return "" if contenido.startswith(b"\xff\xd8\xff") else "su contenido no es una imagen JPG"
    if ext == ".png":
        return "" if contenido.startswith(b"\x89PNG") else "su contenido no es una imagen PNG"
    if ext == ".zip":
        return "" if contenido.startswith(b"PK") else "su contenido no es un archivo .zip"
    if ext == ".kml":
        return "" if b"<kml" in contenido[:4096].lower() else "su contenido no es un KML"
    if ext in (".geojson", ".json"):
        try:
            datos = json.loads(contenido.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError):
            return "su contenido no es un GeoJSON válido"
        return "" if isinstance(datos, dict) and datos.get("type") in TIPOS_GEOJSON else "no contiene un polígono GeoJSON"
    return ""   # certificados, llaves y otros: los revisa su propio servicio


def exigir_formato(archivo, extensiones, etiqueta="El archivo"):
    """Revisa extensión, que no esté vacío y que el contenido corresponda. Devuelve el contenido leído (bytes)."""
    if archivo is None or not getattr(archivo, "name", ""):
        raise ValidationError(f"Falta el archivo: {etiqueta}.")
    nombre = archivo.name.rsplit("/", 1)[-1]
    ext = Path(nombre).suffix.lower()
    if ext not in {e.lower() for e in extensiones}:
        raise ValidationError(
            f"{etiqueta}: el archivo «{nombre}» tiene extensión «{ext or 'sin extensión'}»; "
            f"debe ser {describir(extensiones)}."
        )
    if getattr(archivo, "size", 1) == 0:
        raise ValidationError(f"{etiqueta}: el archivo «{nombre}» está vacío.")
    contenido = _leer(archivo)
    if not contenido:
        raise ValidationError(f"{etiqueta}: el archivo «{nombre}» está vacío.")
    motivo = motivo_contenido(ext, contenido)
    if motivo:
        raise ValidationError(
            f"{etiqueta}: el archivo «{nombre}» no corresponde a lo solicitado ({motivo}); debe ser {describir(extensiones)}."
        )
    return contenido


@deconstructible
class ValidadorArchivo:
    """Validador de ``forms.FileField`` con ``exigir_formato``."""

    def __init__(self, extensiones, etiqueta="El archivo"):
        self.extensiones = tuple(extensiones)
        self.etiqueta = etiqueta

    def __call__(self, archivo):
        exigir_formato(archivo, self.extensiones, self.etiqueta)

    def __eq__(self, otro):
        return isinstance(otro, ValidadorArchivo) and otro.extensiones == self.extensiones


def campo_archivo(label, extensiones=DOCUMENTOS, required=False, **kwargs):
    """``forms.FileField`` que valida el formato en el servidor y declara ``accept`` para el navegador."""
    return forms.FileField(
        label=label, required=required, validators=[ValidadorArchivo(extensiones, label)],
        widget=forms.ClearableFileInput(attrs={"accept": accept(extensiones)}), **kwargs,
    )
