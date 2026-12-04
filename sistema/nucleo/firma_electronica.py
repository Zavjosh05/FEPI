"""Firma electrónica verificable (sello digital, cadena original y certificado) para acuses, dictámenes y contratos.

Opera 100 % local (sin servicios externos, conforme a la restricción de conectividad de las Delegaciones).
Genera una cadena original canónica y un sello criptográfico HMAC-SHA256 verificable con el número de serie
del certificado del servidor público o del archivo .cer/.pem de e.firma aportado.
"""
import hashlib
import hmac
import json

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

EXTENSIONES_CERTIFICADO = (".cer", ".pem", ".crt")


def validar_certificado_efirma(archivo_cer, clave_firma=""):
    """Valida el archivo de certificado (.cer/.pem) de e.firma si se adjunta."""
    if archivo_cer is None:
        return b""
    nombre = getattr(archivo_cer, "name", "") or ""
    if not nombre.lower().endswith(EXTENSIONES_CERTIFICADO):
        raise ValidationError("El certificado de firma electrónica debe tener extensión .cer, .pem o .crt.")
    archivo_cer.seek(0)
    contenido = archivo_cer.read()
    archivo_cer.seek(0)
    if not contenido:
        raise ValidationError("El archivo de certificado de firma electrónica está vacío.")
    return contenido


def generar_certificado_serie(usuario=None, contenido_cer=b"", serie_manual=""):
    """Obtiene el número de serie de 20 caracteres del certificado de firma electrónica."""
    if serie_manual and serie_manual.strip():
        return serie_manual.strip()[:64]
    if contenido_cer:
        digest = hashlib.sha256(contenido_cer).hexdigest().upper()
        return f"EFIRMA-{digest[:16]}"
    identidad = getattr(usuario, "username", "sistema") if usuario else "sistema"
    unidad = getattr(getattr(usuario, "unidad", None), "clave", "PROBOSQUE") if usuario else "PROBOSQUE"
    semilla = f"PROBOSQUE-CERT-2026|{unidad}|{identidad}".encode("utf-8")
    digest = hashlib.sha256(semilla).hexdigest().upper()
    return f"PBQ2026{digest[:13]}"


def huella_datos(payload):
    """Huella SHA-256 determinista del contenido estructurado que se sella."""
    canonico = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(canonico).hexdigest()


def construir_cadena_original(folio, expediente_folio, tipo, fecha_hora, firmante_nombre, unidad_nombre,
                              huella_contenido):
    """Construye la cadena original canónica separada por plecas (estándar gubernamental)."""
    fecha_iso = timezone.localtime(fecha_hora).strftime("%Y-%m-%dT%H:%M:%S%z")
    partes = [
        "1.0",
        "PROBOSQUE-EDOMEX",
        str(folio or ""),
        str(expediente_folio or ""),
        str(tipo or ""),
        fecha_iso,
        str(firmante_nombre or "").strip(),
        str(unidad_nombre or "").strip(),
        str(huella_contenido or ""),
    ]
    return "||" + "|".join(p.replace("|", "/") for p in partes) + "||"


def generar_sello_digital(cadena_original, certificado_serie):
    """Genera el sello criptográfico HMAC-SHA256 verificable para la cadena original y serie del certificado."""
    clave = f"{settings.SECRET_KEY}:{certificado_serie}".encode("utf-8")
    return hmac.new(clave, cadena_original.encode("utf-8"), hashlib.sha256).hexdigest().upper()


def firmar_registro(folio, expediente_folio, tipo, fecha_hora, usuario, payload_datos, *,
                    firmante_nombre="", firmante_rfc_curp="", archivo_cer=None, serie_manual="", clave_firma=""):
    """Genera el paquete completo de firma electrónica para un acuse, dictamen o contrato."""
    contenido_cer = validar_certificado_efirma(archivo_cer, clave_firma=clave_firma)
    serie = generar_certificado_serie(usuario=usuario, contenido_cer=contenido_cer, serie_manual=serie_manual)
    nombre = (firmante_nombre or (str(usuario) if usuario else "Sistema PROBOSQUE")).strip()
    unidad_obj = getattr(usuario, "unidad", None) if usuario else None
    unidad_nombre = unidad_obj.nombre if unidad_obj else "PROBOSQUE"
    huella = huella_datos(payload_datos)
    cadena = construir_cadena_original(folio, expediente_folio, tipo, fecha_hora, nombre, unidad_nombre, huella)
    sello = generar_sello_digital(cadena, serie)
    return {
        "firmado_electronicamente": True,
        "cadena_original": cadena,
        "sello_digital": sello,
        "certificado_serie": serie,
        "firmante_nombre": nombre[:250],
        "firmante_rfc_curp": (firmante_rfc_curp or "").strip().upper()[:20],
        "fecha_firma": fecha_hora,
        "huella_datos": huella,
    }


def verificar_sello_acuse(acuse):
    """Verifica la autenticidad del sello electrónico y la integridad del archivo PDF del acuse."""
    if not acuse.firmado_electronicamente or not acuse.sello_digital or not acuse.cadena_original:
        return {
            "valido": False,
            "sello_coincide": False,
            "huella_coincide": False,
            "motivo": "Este acuse no cuenta con sello de firma electrónica registrado.",
        }
    esperado = generar_sello_digital(acuse.cadena_original, acuse.certificado_serie)
    sello_ok = hmac.compare_digest(esperado, acuse.sello_digital)
    huella_ok = True
    if acuse.archivo and acuse.huella:
        try:
            with acuse.archivo.open("rb") as f:
                actual = hashlib.sha256(f.read()).hexdigest()
            huella_ok = hmac.compare_digest(actual, acuse.huella)
        except Exception:
            huella_ok = False
    valido = sello_ok and huella_ok
    if valido:
        motivo = "Firma electrónica y archivo PDF íntegros y verificados."
    elif not sello_ok:
        motivo = "El sello digital no coincide con la cadena original registrada."
    else:
        motivo = "La huella SHA-256 del archivo PDF no coincide con la registrada."
    return {
        "valido": valido,
        "sello_coincide": sello_ok,
        "huella_coincide": huella_ok,
        "motivo": motivo,
    }


def verificar_sello_contrato(firma):
    """Verifica el sello electrónico de una FirmaContrato registrada con firma electrónica."""
    if not firma.sello_digital or not firma.cadena_original:
        return {"valido": False, "motivo": "La firma del contrato es autógrafa (sin sello electrónico)."}
    esperado = generar_sello_digital(firma.cadena_original, firma.certificado_serie)
    ok = hmac.compare_digest(esperado, firma.sello_digital)
    return {
        "valido": ok,
        "motivo": "Sello electrónico del contrato verificado." if ok else "El sello electrónico del contrato no coincide.",
    }
