"""Firma electrónica local con e.firma X.509 (.cer, .key y contraseña · RSA-SHA256) y sello de integridad
verificable del sistema PROBOSQUE para acuses, dictámenes y contratos (nota de revisión R-6).

Opera 100 % local (sin servicios externos, conforme a la restricción de conectividad de las Delegaciones):
1. Con e.firma (``.cer``, ``.key`` y contraseña):
   - Lee el certificado X.509 (DER o PEM), valida su vigencia y extrae número de serie real, titular y RFC/CURP.
   - Descifra en memoria la llave privada (DER PKCS#8 o PEM) con la contraseña, SIN guardar jamás la llave
     privada ni la contraseña (regla 5 de AGENTS.md).
   - Comprueba matemáticamente que la llave privada corresponde a la llave pública del certificado.
   - Firma la cadena original con RSA-SHA256 (PKCS#1 v1.5) y guarda la firma en Base64 junto con el certificado
     público PEM (``certificado_pem``).
   - La verificación comprueba la firma con la llave pública del certificado X.509 (independiente de ``SECRET_KEY``).
   - La consulta en línea del estado de revocación ante el SAT (OCSP/CRL) requiere conectividad y queda documentada
     como supuesto fuera de alcance en modo local.
2. Sin e.firma (acuses internos automáticos del sistema):
   - Genera un sello de integridad HMAC-SHA256 del servidor, claramente rotulado como «Sello de integridad del
     sistema (no constituye e.firma)».
"""
import base64
from datetime import datetime, timedelta, timezone as dt_timezone
import hashlib
import hmac
import json

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

EXTENSIONES_CERTIFICADO = (".cer", ".pem", ".crt")
EXTENSIONES_LLAVE = (".key", ".pem")

# OIDs estándar en certificados e.firma (FIEL) del SAT
OID_RFC = NameOID.X500_UNIQUE_IDENTIFIER  # 2.5.4.45 (RFC en SAT)
OID_CURP = NameOID.SERIAL_NUMBER          # 2.5.4.5  (CURP en SAT)


def _leer_bytes(archivo, etiqueta, extensiones):
    if archivo is None:
        return b""
    if isinstance(archivo, (bytes, bytearray)):
        contenido = bytes(archivo)
    else:
        nombre = getattr(archivo, "name", "") or ""
        if extensiones and nombre and not nombre.lower().endswith(extensiones):
            lista = ", ".join(extensiones)
            raise ValidationError(f"El archivo de {etiqueta} debe tener extensión {lista}.")
        archivo.seek(0)
        contenido = archivo.read()
        archivo.seek(0)
    if not contenido:
        raise ValidationError(f"El archivo de {etiqueta} está vacío.")
    return contenido


def validar_certificado_efirma(archivo_cer):
    """Lee y valida que ``archivo_cer`` sea un certificado X.509 válido (DER o PEM) y devuelve sus bytes."""
    contenido = _leer_bytes(archivo_cer, "certificado (.cer)", EXTENSIONES_CERTIFICADO)
    if contenido:
        cargar_certificado_x509(contenido)
    return contenido


def cargar_certificado_x509(contenido_cer):
    """Carga un certificado X.509 en formato DER (estándar SAT .cer) o PEM."""
    if not contenido_cer:
        raise ValidationError("Falta el archivo de certificado público (.cer).")
    try:
        if b"-----BEGIN CERTIFICATE-----" in contenido_cer:
            return x509.load_pem_x509_certificate(contenido_cer)
        return x509.load_der_x509_certificate(contenido_cer)
    except Exception:
        try:
            return x509.load_pem_x509_certificate(contenido_cer)
        except Exception as exc:
            raise ValidationError(
                "El archivo proporcionado no es un certificado X.509 válido (.cer DER o .pem)."
            ) from exc


def cargar_llave_privada(contenido_key, contrasena):
    """Descifra en memoria una llave privada PKCS#8 DER (estándar SAT .key) o PEM; nunca guarda llave ni contraseña."""
    if not contenido_key:
        raise ValidationError("Falta el archivo de llave privada (.key) de la e.firma.")
    if not (contrasena or ""):
        raise ValidationError("Capture la contraseña de la llave privada (.key) de la e.firma.")
    pwd = contrasena.encode("utf-8")
    errores = []
    for cargador in (serialization.load_der_private_key, serialization.load_pem_private_key):
        try:
            llave = cargador(contenido_key, password=pwd)
            if not isinstance(llave, rsa.RSAPrivateKey):
                raise ValidationError("La llave privada (.key) debe ser de tipo RSA (estándar e.firma SAT).")
            return llave
        except ValidationError:
            raise
        except Exception as exc:
            errores.append(exc)
    raise ValidationError(
        "No se pudo abrir la llave privada (.key): verifique que el archivo y la contraseña de la e.firma sean correctos."
    ) from errores[-1]


def validar_vigencia_certificado(cert, momento=None):
    """Comprueba que el certificado X.509 esté vigente en ``momento`` (o en la fecha y hora actuales)."""
    ref = momento or timezone.now()
    if timezone.is_naive(ref):
        ref = ref.replace(tzinfo=dt_timezone.utc)
    else:
        ref = ref.astimezone(dt_timezone.utc)
    inicio = cert.not_valid_before_utc
    fin = cert.not_valid_after_utc
    if ref < inicio or ref > fin:
        raise ValidationError(
            f"El certificado X.509 no está vigente (vigencia del "
            f"{timezone.localtime(inicio):%d/%m/%Y} al {timezone.localtime(fin):%d/%m/%Y})."
        )


def verificar_correspondencia_llave_certificado(cert, llave_privada):
    """Comprueba matemáticamente que la llave privada (.key) corresponde al certificado público (.cer)."""
    pub_cert = cert.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    pub_llave = llave_privada.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    if not hmac.compare_digest(pub_cert, pub_llave):
        raise ValidationError("La llave privada (.key) no corresponde al certificado público (.cer) proporcionado.")


def _serie_certificado(cert):
    """Formatea el número de serie real del certificado X.509 (ASCII de 20 dígitos SAT si aplica, o hexadecimal)."""
    n = cert.serial_number
    longitud = max(1, (n.bit_length() + 7) // 8)
    crudo = n.to_bytes(longitud, "big")
    if len(crudo) >= 10 and all(32 <= b <= 126 for b in crudo):
        texto = crudo.decode("ascii").strip()
        if texto.isalnum():
            return texto[:64]
    return format(n, "X")[:64]


def _attr_subject(subject, oid):
    vals = subject.get_attributes_for_oid(oid)
    return (vals[0].value or "").strip() if vals else ""


def extraer_datos_certificado(cert):
    """Extrae número de serie real, titular (CN), RFC/CURP, vigencia y PEM público de un certificado X.509."""
    subject = cert.subject
    titular = _attr_subject(subject, NameOID.COMMON_NAME)
    rfc_raw = _attr_subject(subject, OID_RFC)
    curp_raw = _attr_subject(subject, OID_CURP)
    # En e.firma SAT el atributo 2.5.4.45 puede traer "RFC / RFC_REP"
    rfc = rfc_raw.split("/")[0].strip().upper() if rfc_raw else ""
    curp = curp_raw.split("/")[0].strip().upper() if curp_raw else ""
    identificador = rfc or curp
    if rfc and curp and rfc != curp and len(f"{rfc}/{curp}") <= 20:
        identificador = rfc
    return {
        "serie": _serie_certificado(cert),
        "titular": titular[:250],
        "rfc": rfc[:13],
        "curp": curp[:18],
        "rfc_curp": identificador[:20],
        "vigente_desde": cert.not_valid_before_utc,
        "vigente_hasta": cert.not_valid_after_utc,
        "pem": cert.public_bytes(serialization.Encoding.PEM).decode("ascii"),
    }


def firmar_con_efirma(cadena_original, archivo_cer, archivo_key, contrasena, *, momento=None):
    """Firma ``cadena_original`` con e.firma real (RSA-SHA256) y descarta inmediatamente llave y contraseña."""
    contenido_cer = _leer_bytes(archivo_cer, "certificado (.cer)", EXTENSIONES_CERTIFICADO)
    contenido_key = _leer_bytes(archivo_key, "llave privada (.key)", EXTENSIONES_LLAVE)
    cert = cargar_certificado_x509(contenido_cer)
    validar_vigencia_certificado(cert, momento=momento)
    llave = cargar_llave_privada(contenido_key, contrasena)
    verificar_correspondencia_llave_certificado(cert, llave)
    firma_bytes = llave.sign(
        cadena_original.encode("utf-8"),
        padding.PKCS1v15(),
        hashes.SHA256(),
    )
    del llave
    del contrasena
    datos_cert = extraer_datos_certificado(cert)
    return {
        "es_efirma": True,
        "sello_digital": base64.b64encode(firma_bytes).decode("ascii"),
        "certificado_serie": datos_cert["serie"],
        "certificado_pem": datos_cert["pem"],
        "firmante_nombre": datos_cert["titular"],
        "firmante_rfc_curp": datos_cert["rfc_curp"],
        "vigente_desde": datos_cert["vigente_desde"],
        "vigente_hasta": datos_cert["vigente_hasta"],
    }


def verificar_firma_x509(cadena_original, sello_b64, certificado_pem):
    """Verifica criptográficamente una firma RSA-SHA256 con la llave pública del certificado X.509 (sin SECRET_KEY)."""
    if not (cadena_original and sello_b64 and certificado_pem):
        return False, None
    try:
        cert = x509.load_pem_x509_certificate(certificado_pem.encode("ascii"))
        firma_bytes = base64.b64decode(sello_b64.encode("ascii"), validate=True)
        cert.public_key().verify(
            firma_bytes,
            cadena_original.encode("utf-8"),
            padding.PKCS1v15(),
            hashes.SHA256(),
        )
        return True, extraer_datos_certificado(cert)
    except (InvalidSignature, ValueError, TypeError):
        return False, None
    except Exception:
        return False, None


def codigo_verificacion(acuse):
    """Código no adivinable (16 caracteres hex en mayúsculas) derivado de la firma/sello para verificación
    externa (M-16 / N-04). Se calcula antes de renderizar el PDF para imprimirse en su pie."""
    base = (acuse.sello_digital or acuse.cadena_original or acuse.huella or "").strip()
    if not base:
        return ""
    return hmac.new(
        f"{settings.SECRET_KEY}:codigo-acuse".encode("utf-8"),
        f"{acuse.folio}|{base}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:16].upper()


def generar_certificado_serie(usuario=None, serie_manual=""):
    """Identificador interno del sello de integridad del sistema (cuando no se firma con e.firma X.509)."""
    if serie_manual and serie_manual.strip():
        return serie_manual.strip()[:64]
    identidad = getattr(usuario, "username", "sistema") if usuario else "sistema"
    unidad = getattr(getattr(usuario, "unidad", None), "clave", "PROBOSQUE") if usuario else "PROBOSQUE"
    semilla = f"PROBOSQUE-SELLO-2026|{unidad}|{identidad}".encode("utf-8")
    digest = hashlib.sha256(semilla).hexdigest().upper()
    return f"PBQ2026{digest[:13]}"


def huella_datos(payload):
    """Huella SHA-256 determinista del contenido estructurado que se firma o sella."""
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
    """Sello de integridad interno HMAC-SHA256 (respaldo cuando no se adjunta e.firma X.509)."""
    clave = f"{settings.SECRET_KEY}:{certificado_serie}".encode("utf-8")
    return hmac.new(clave, cadena_original.encode("utf-8"), hashlib.sha256).hexdigest().upper()


def firmar_registro(folio, expediente_folio, tipo, fecha_hora, usuario, payload_datos, *,
                    firmante_nombre="", firmante_rfc_curp="", archivo_cer=None, archivo_key=None,
                    contrasena_efirma="", serie_manual="", exigir_efirma=False):
    """Firma un acuse, dictamen o contrato:
    - Con e.firma (``.cer``, ``.key`` y contraseña) o con ``exigir_efirma=True``: firma real RSA-SHA256 X.509.
    - Sin e.firma y ``exigir_efirma=False``: sello de integridad HMAC-SHA256 del sistema (no constituye e.firma).
    """
    quiere_efirma = bool(exigir_efirma or archivo_cer is not None or archivo_key is not None or contrasena_efirma)
    nombre = (firmante_nombre or (str(usuario) if usuario else "Sistema PROBOSQUE")).strip()
    unidad_obj = getattr(usuario, "unidad", None) if usuario else None
    unidad_nombre = unidad_obj.nombre if unidad_obj else "PROBOSQUE"
    huella = huella_datos(payload_datos)

    if quiere_efirma:
        # Si el certificado tiene titular CN, la cadena original se construye con el titular real del certificado.
        contenido_cer = _leer_bytes(archivo_cer, "certificado (.cer)", EXTENSIONES_CERTIFICADO)
        if not contenido_cer:
            raise ValidationError("Para firmar con e.firma debe adjuntar el certificado público (.cer).")
        cert_tmp = cargar_certificado_x509(contenido_cer)
        datos_cert_tmp = extraer_datos_certificado(cert_tmp)
        nombre_efirma = datos_cert_tmp["titular"] or nombre
        cadena = construir_cadena_original(folio, expediente_folio, tipo, fecha_hora, nombre_efirma, unidad_nombre, huella)
        res = firmar_con_efirma(cadena, contenido_cer, archivo_key, contrasena_efirma, momento=fecha_hora)
        return {
            "firmado_electronicamente": True,
            "es_efirma": True,
            "cadena_original": cadena,
            "sello_digital": res["sello_digital"],
            "certificado_serie": res["certificado_serie"],
            "certificado_pem": res["certificado_pem"],
            "firmante_nombre": (res["firmante_nombre"] or nombre)[:250],
            "firmante_rfc_curp": (res["firmante_rfc_curp"] or firmante_rfc_curp or "").strip().upper()[:20],
            "fecha_firma": fecha_hora,
            "huella_datos": huella,
        }

    serie = generar_certificado_serie(usuario=usuario, serie_manual=serie_manual)
    cadena = construir_cadena_original(folio, expediente_folio, tipo, fecha_hora, nombre, unidad_nombre, huella)
    sello = generar_sello_digital(cadena, serie)
    return {
        "firmado_electronicamente": True,
        "es_efirma": False,
        "cadena_original": cadena,
        "sello_digital": sello,
        "certificado_serie": serie,
        "certificado_pem": "",
        "firmante_nombre": nombre[:250],
        "firmante_rfc_curp": (firmante_rfc_curp or "").strip().upper()[:20],
        "fecha_firma": fecha_hora,
        "huella_datos": huella,
    }


def verificar_sello_acuse(acuse):
    """Verifica un acuse:
    - Si tiene ``certificado_pem``: verifica la firma RSA-SHA256 con la llave pública X.509 (sin SECRET_KEY).
    - En caso contrario: verifica el sello de integridad HMAC-SHA256 del sistema.
    """
    if not acuse.firmado_electronicamente or not acuse.sello_digital or not acuse.cadena_original:
        return {
            "valido": False,
            "es_efirma": False,
            "sello_coincide": False,
            "huella_coincide": False,
            "certificado": None,
            "motivo": "Este acuse no cuenta con firma electrónica ni sello de integridad registrado.",
        }
    es_efirma = bool(getattr(acuse, "certificado_pem", ""))
    datos_cert = None
    if es_efirma:
        sello_ok, datos_cert = verificar_firma_x509(acuse.cadena_original, acuse.sello_digital, acuse.certificado_pem)
    else:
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
        motivo = (
            "Firma electrónica (e.firma X.509 · RSA-SHA256) verificada con la llave pública del certificado "
            "y archivo PDF íntegro (revocación SAT en línea no consultada en modo local)."
            if es_efirma else
            "Sello de integridad del sistema (HMAC-SHA256) y archivo PDF íntegros y verificados."
        )
    elif not sello_ok:
        motivo = (
            "La firma electrónica RSA-SHA256 no coincide con la cadena original y la llave pública del certificado."
            if es_efirma else
            "El sello de integridad no coincide con la cadena original registrada."
        )
    else:
        motivo = "La huella SHA-256 del archivo PDF no coincide con la registrada."
    return {
        "valido": valido,
        "es_efirma": es_efirma,
        "sello_coincide": sello_ok,
        "huella_coincide": huella_ok,
        "certificado": datos_cert,
        "motivo": motivo,
    }


def verificar_sello_contrato(firma):
    """Verifica la firma electrónica X.509 (RSA-SHA256) de una FirmaContrato usando la llave pública del certificado."""
    if not firma.sello_digital or not firma.cadena_original:
        return {
            "valido": False, "es_efirma": False, "certificado": None,
            "motivo": "La firma del contrato es autógrafa (sin firma electrónica).",
        }
    if getattr(firma, "certificado_pem", ""):
        ok, datos_cert = verificar_firma_x509(firma.cadena_original, firma.sello_digital, firma.certificado_pem)
        return {
            "valido": ok,
            "es_efirma": True,
            "certificado": datos_cert,
            "motivo": (
                "Firma electrónica (e.firma X.509 · RSA-SHA256) del contrato verificada con la llave pública del certificado."
                if ok else "La firma electrónica del contrato no coincide con la llave pública del certificado."
            ),
        }
    esperado = generar_sello_digital(firma.cadena_original, firma.certificado_serie)
    ok = hmac.compare_digest(esperado, firma.sello_digital)
    return {
        "valido": ok,
        "es_efirma": False,
        "certificado": None,
        "motivo": (
            "Sello de integridad del contrato verificado (HMAC-SHA256)."
            if ok else "El sello de integridad del contrato no coincide."
        ),
    }


def generar_efirma_prueba(nombre, rfc="PEPR8504154A1", curp="PEPR850415HMCRRN07", contrasena="Probosque2026",
                          *, dias_vigencia=365, vencido=False, serie_sat=None):
    """Genera un par X.509 RSA-2048 de prueba (.cer DER + .key PKCS#8 DER cifrada) compatible con e.firma SAT.

    Pensado exclusivamente para pruebas locales y ``datos_prueba_programas/``.
    Devuelve ``(cer_der_bytes, key_der_bytes, serie_str)``.
    """
    llave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    atributos = [
        x509.NameAttribute(NameOID.COUNTRY_NAME, "MX"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "PROBOSQUE PRUEBA LOCAL"),
        x509.NameAttribute(NameOID.COMMON_NAME, nombre),
    ]
    if rfc:
        atributos.append(x509.NameAttribute(OID_RFC, rfc.upper()))
    if curp:
        atributos.append(x509.NameAttribute(OID_CURP, curp.upper()))
    sujeto = x509.Name(atributos)
    ahora_utc = datetime.now(dt_timezone.utc)
    if vencido:
        inicio = ahora_utc - timedelta(days=400)
        fin = ahora_utc - timedelta(days=10)
    else:
        inicio = ahora_utc - timedelta(days=1)
        fin = ahora_utc + timedelta(days=dias_vigencia)
    if serie_sat:
        serial_num = int.from_bytes(serie_sat.encode("ascii"), "big")
    else:
        serial_num = int.from_bytes(b"30001000000500003416", "big")
    cert = (
        x509.CertificateBuilder()
        .subject_name(sujeto)
        .issuer_name(sujeto)
        .public_key(llave.public_key())
        .serial_number(serial_num)
        .not_valid_before(inicio)
        .not_valid_after(fin)
        .sign(llave, hashes.SHA256())
    )
    cer_der = cert.public_bytes(serialization.Encoding.DER)
    key_der = llave.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(contrasena.encode("utf-8")),
    )
    return cer_der, key_der, _serie_certificado(cert)
