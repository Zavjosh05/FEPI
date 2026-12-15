"""HU-5.1 · Lectura local y registro del número asociado a cada comprobante bancario."""
import base64
import re
import unicodedata
from itertools import islice

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import transaction
from django.utils.crypto import salted_hmac
from PIL import Image
from pypdf import PdfReader

from . import solicitudes

# Límites técnicos de la sugerencia. Un archivo no legible se puede adjuntar de todos modos.
MAX_BYTES = 10 * 1024 * 1024
_ETIQUETA = re.compile(
    r"\b(?:(?:numero|num|nro|no|n)[.°º]?\s*(?:de\s*)?(?:cuenta|cta)\.?|"
    r"(?:cuenta|cta)\.?(?:\s+bancaria)?(?:\s+(?:numero|num|no)\.?)?|account\s*number)"
    r"[ \t]*[:#=.-]?[ \t]*\n?[ \t]*([0-9][0-9 \t-]*[0-9])"
    r"(?!\w|[ \t-]*(?:[0-9*•/]|xx|[.,][0-9]))"
)
_CLAVES = {"numerodecuenta", "numerocuenta", "nocuenta", "numcuenta", "cuenta", "cuentabancaria", "accountnumber"}


def _simple(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c))


def normalizar(valor):
    return re.sub(r"[ \t-]", "", valor)


def _fuentes(archivo):
    if archivo.name.lower().endswith(".pdf"):
        pdf = PdfReader(archivo)
        if pdf.is_encrypted:
            return
        yield from (pdf.metadata or {}).items()
        for pagina in islice(pdf.pages, 3):
            yield "", pagina.extract_text()
    else:
        with Image.open(archivo, formats=["JPEG", "PNG"]) as imagen:
            yield from imagen.info.items()
            yield "descripcion", imagen.getexif().get(270, "")  # ImageDescription


def detectar(archivo):
    """Devuelve una sola cuenta inequívoca. No deduce la cuenta a partir de la CLABE."""
    if archivo.size > MAX_BYTES:
        return ""
    numeros = set()
    posicion = archivo.tell()
    try:
        archivo.seek(0)
        for clave, valor in _fuentes(archivo):
            if not isinstance(valor, str):
                continue
            clave = re.sub("[^a-z]", "", _simple(str(clave)))
            if clave in _CLAVES:
                valor = "Cuenta: " + valor
            elif clave not in {"", "title", "subject", "keywords", "description", "descripcion", "comment"}:
                continue
            for coincidencia in _ETIQUETA.finditer(_simple(valor)):
                numero = normalizar(coincidencia[1])
                if 6 <= len(numero) <= 17:
                    numeros.add(numero)
    except Exception:
        # Un PDF incompleto o metadatos no estándar no deben impedir la captura manual.
        return ""
    finally:
        archivo.seek(posicion)
    return numeros.pop() if len(numeros) == 1 else ""


def _cifrador(documento, secreto):
    clave = salted_hmac("pagos.cuenta.v1", str(documento.pk), secret=secreto, algorithm="sha256")
    return Fernet(base64.urlsafe_b64encode(clave.digest()))


def leer_numero(documento):
    cifrado = documento.datos.get("cuenta_cifrada")
    if cifrado:
        for secreto in [settings.SECRET_KEY, *settings.SECRET_KEY_FALLBACKS]:
            try:
                return _cifrador(documento, secreto).decrypt(cifrado.encode()).decode()
            except InvalidToken:
                continue
    return ""


@transaction.atomic
def guardar_comprobante(usuario, expediente, archivo, descripcion, numero):
    """El número viaja con la versión del soporte. No se copia a solicitudes, eventos ni acuses."""
    documento = solicitudes.adjuntar_comprobante(usuario, expediente, archivo, descripcion)
    if numero:
        documento.datos["cuenta_cifrada"] = _cifrador(documento, settings.SECRET_KEY).encrypt(numero.encode()).decode()
        documento.save(update_fields=["datos"])
    return documento
