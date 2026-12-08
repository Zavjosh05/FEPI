"""Emisión de acuses en PDF (WeasyPrint) con folio, fecha y hora."""
import hashlib

from django.core.files.base import ContentFile
from django.template.loader import render_to_string
from django.utils import timezone

from . import firma_electronica
from .models import Acuse


def _render_pdf(html):
    from weasyprint import HTML  # importación diferida: WeasyPrint tarda en cargar

    return HTML(string=html).write_pdf()


def _pdf(html):
    """Único punto donde el sistema convierte HTML en PDF (acuses, contratos, vales, oficios). Las pruebas que no
    comprueban el documento sustituyen `_render_pdf` (ver «Cómo probar» en el README)."""
    return _render_pdf(html)


def emitir_acuse(expediente, tipo, titulo, usuario, renglones, destinatario="", detalle=None, nota="", referencia="",
                 encabezado_detalle=None, datos_firma=None):
    """Crea el Acuse, sella con sello de integridad verificable del sistema, genera su PDF y lo guarda.

    ``renglones``: lista de pares (etiqueta, valor) del cuerpo del acuse.
    ``detalle``: lista opcional de dicts {"clave", "texto", "estado"} (requisitos, faltantes…).
    ``expediente`` puede ser None (acuses de una sesión del Comité); entonces ``referencia`` la nombra.
    ``datos_firma``: dict opcional (firmante_nombre, firmante_rfc_curp, archivo_cer, serie_manual).
    """
    ahora = timezone.now()
    contenido_json = {"renglones": [[str(a), str(b)] for a, b in renglones], "detalle": detalle or [], "nota": nota}
    acuse = Acuse(
        expediente=expediente, tipo=tipo, titulo=titulo, fecha_hora=ahora, emitido_por=usuario,
        unidad=getattr(usuario, "unidad", None), destinatario=destinatario[:250], referencia=referencia[:120],
        contenido=contenido_json,
    )
    acuse.save()  # asigna el folio
    firma_kw = datos_firma or {}
    identidades = firma_kw.get("identidades_permitidas")
    rol_esperado = firma_kw.get("rol_esperado") or (
        f"el servidor público que emite el acuse ({usuario})" if usuario else "el servidor público emisor"
    )
    if identidades is None and usuario is not None:
        identidades = [{
            "nombre": str(usuario),
            "rfc": getattr(usuario, "rfc", ""),
            "curp": getattr(usuario, "curp", ""),
        }]
    sello = firma_electronica.firmar_registro(
        folio=acuse.folio,
        expediente_folio=expediente.folio if expediente else referencia,
        tipo=tipo,
        fecha_hora=ahora,
        usuario=usuario,
        payload_datos=contenido_json,
        firmante_nombre=firma_kw.get("firmante_nombre", ""),
        firmante_rfc_curp=firma_kw.get("firmante_rfc_curp", ""),
        archivo_cer=firma_kw.get("archivo_cer"),
        archivo_key=firma_kw.get("archivo_key"),
        contrasena_efirma=firma_kw.get("contrasena_efirma", ""),
        serie_manual=firma_kw.get("serie_manual", ""),
        exigir_efirma=bool(firma_kw.get("exigir_efirma")),
        autoridades=firma_kw.get("autoridades"),
        identidades_permitidas=identidades,
        rol_esperado=rol_esperado,
    )
    acuse.firmado_electronicamente = sello["firmado_electronicamente"]
    acuse.cadena_original = sello["cadena_original"]
    acuse.sello_digital = sello["sello_digital"]
    acuse.certificado_serie = sello["certificado_serie"]
    acuse.certificado_pem = sello["certificado_pem"]
    acuse.firmante_nombre = sello["firmante_nombre"]
    acuse.firmante_rfc_curp = sello["firmante_rfc_curp"]
    acuse.fecha_firma = sello["fecha_firma"]
    # N-04: el código de verificación se deriva de la firma/sello (ya calculado) para imprimirse en el pie del PDF.
    codigo_verif = firma_electronica.codigo_verificacion(acuse)
    # En el PDF las claves (CC-REQ-06) no se parten en el guion: guion que no separa (U+2011).
    detalle_pdf = [{**d, "clave": str(d.get("clave", "")).replace("-", "\u2011")} for d in (detalle or [])]
    html = render_to_string("nucleo/acuse_pdf.html", {
        "acuse": acuse, "expediente": expediente, "renglones": renglones, "detalle": detalle_pdf,
        "nota": nota, "fecha_local": timezone.localtime(ahora), "codigo_verificacion": codigo_verif,
        "emisor_certificado": sello.get("certificado_emisor", ""),
        "encabezado_detalle": encabezado_detalle or ["Clave", "Requisito o concepto", "Estado"],
        "titulo_doc": acuse.titulo,
        "folio_solicitud": expediente.folio if expediente else acuse.referencia,
        "unidad_emisora": acuse.unidad.nombre if acuse.unidad_id else "",
        "pie_pagina": f"Acuse {acuse.folio}",
    })
    contenido = _pdf(html)
    acuse.huella = hashlib.sha256(contenido).hexdigest()
    acuse.archivo.save(f"{acuse.folio}.pdf", ContentFile(contenido), save=False)
    acuse.save(update_fields=[
        "archivo", "huella", "firmado_electronicamente", "cadena_original",
        "sello_digital", "certificado_serie", "certificado_pem",
        "firmante_nombre", "firmante_rfc_curp", "fecha_firma",
    ])
    return acuse
