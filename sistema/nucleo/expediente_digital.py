"""Expediente digital organizado por etapas, hojas de identificación, formatos estándar y ZIP (HU-8.8 · Paso 21)."""
import io
from pathlib import Path
import zipfile

from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from convocatorias.documentos_formato import formato_de_programa
from nucleo.acuses import _pdf
from nucleo.models import TipoDocumento

ETAPAS_EXPEDIENTE = [
    ("01_Recepcion", "1. Recepción y solicitud"),
    ("02_Visita_tecnica", "2. Visita técnica y polígono"),
    ("03_Validacion", "3. Validación de la Dirección"),
    ("04_Dictamen_y_Comite", "4. Dictamen técnico, jurídico y Comité"),
    ("05_Formalizacion_y_Contrato", "5. Resultados y Contrato de Adhesión"),
    ("06_Pagos_y_Planta", "6. Pagos y Vale de Planta"),
    ("07_Ejecucion_y_Verificacion", "7. Ejecución, reportes y verificación"),
    ("08_Seguimiento_y_Cierre", "8. Seguimiento, incidencias y cierre"),
]

FORMATOS_ESTANDAR = {
    "minuta": {
        "titulo": "Minuta de reunión o visita técnica",
        "clave_formato": "MINUTA-PB",
        "version_sistema": True,
        "secciones": [
            {"titulo": "1. Asistentes", "columnas": ["Nombre", "Cargo / Calidad", "Unidad / Comunidad"], "filas": [["—", "Personal de PROBOSQUE / Persona solicitante", "—"]]},
            {"titulo": "2. Asuntos tratados", "texto": "Revisión técnica de los alcances del apoyo y condiciones del predio."},
            {"titulo": "3. Acuerdos y compromisos", "columnas": ["Compromiso", "Responsable", "Fecha compromiso"], "filas": [["Seguimiento conforme a las Reglas de Operación 2026", "Delegación / Persona beneficiaria", "Según calendario"]]},
        ],
    },
    "reporte": {
        "titulo": "Reporte periódico de actividades",
        "clave_formato": "REPORTE-PB",
        "version_sistema": True,
        "secciones": [
            {"titulo": "1. Actividades realizadas en el periodo", "columnas": ["Actividad", "Avance", "Observaciones"], "filas": [["Recorridos, vigilancia y conservación forestal", "En seguimiento", "Sin incidencias reportadas"]]},
        ],
    },
    "FO-PB-520-B": {
        "titulo": "Propuesta de actividades para mantener o incrementar almacenes de carbono",
        "clave_formato": "FO-PB-520-B",
        "version_sistema": True,
        "secciones": [
            {"titulo": "1. Actividades propuestas", "columnas": ["Actividad", "Superficie / Meta", "Periodo"], "filas": [
                ["Conservación y vigilancia de cobertura forestal", "Según superficie aprobada", "Ejercicio 2026"],
                ["Brechas cortafuego y sanidad forestal", "Conforme a dictamen técnico", "Ejercicio 2026"],
            ]},
        ],
    },
    "FO-PB-509-A": {
        "titulo": "Informe Final de Actividades",
        "clave_formato": "FO-PB-509-A",
        "version_sistema": True,
        "secciones": [
            {"titulo": "1. Resumen de cumplimiento de metas", "columnas": ["Concepto", "Comprometido", "Realizado"], "filas": [
                ["Actividades de conservación / restauración", "100 % del contrato", "Sujeto a verificación en campo"],
            ]},
        ],
    },
    "constancia_validacion": {
        "titulo": "Constancia de validación del expediente",
        "clave_formato": "CONST-VAL",
        "version_sistema": True,
        "secciones": [
            {"titulo": "Resultado de validación", "texto": "La Dirección ejecutora verificó la integración documental completa conforme a las Reglas de Operación 2026."},
        ],
    },
    "constancia_conclusion": {
        "titulo": "Constancia de conclusión y finiquito del apoyo",
        "clave_formato": "CONST-CONC",
        "version_sistema": True,
        "secciones": [
            {"titulo": "Conclusión de actividades", "texto": "Se hace constar la conclusión de las actividades comprometidas y el cierre administrativo del apoyo en el ejercicio 2026."},
        ],
    },
}


def casilla_de_requisito(clave_programa, clave_requisito):
    """Devuelve ``(nombre_formato, numero_casilla)`` si el requisito pertenece a una casilla de FO-PB-501-A/B/PEG."""
    nombre_fmt, cfg = formato_de_programa(clave_programa)
    for cas in cfg.get("casillas", []):
        reqs = (cas.get("requisitos") or {}).get(clave_programa.upper(), [])
        if clave_requisito in reqs:
            return nombre_fmt, cas.get("etiqueta") or cas["numero"]
    return nombre_fmt, ""


def _etapa_de_acuse(acuse):
    t = (acuse.tipo or "").lower()
    if any(k in t for k in ("recepcion", "faltantes_ventanilla")):
        return "01_Recepcion"
    if any(k in t for k in ("visita", "poligono")):
        return "02_Visita_tecnica"
    if any(k in t for k in ("envio_direccion", "validacion", "faltantes")):
        return "03_Validacion"
    if any(k in t for k in ("dictamen", "comite", "sesion", "acta")):
        return "04_Dictamen_y_Comite"
    if any(k in t for k in ("resultado", "notificacion", "contrato", "firma")):
        return "05_Formalizacion_y_Contrato"
    if any(k in t for k in ("pago", "ministracion", "vale", "planta", "cheque")):
        return "06_Pagos_y_Planta"
    if any(k in t for k in ("comprobacion", "verificacion", "reporte", "satelital")):
        return "07_Ejecucion_y_Verificacion"
    return "08_Seguimiento_y_Cierre"


def _etapa_de_documento(doc):
    t = doc.tipo
    if t == TipoDocumento.REQUISITO:
        return "01_Recepcion"
    if t in (TipoDocumento.POLIGONO, TipoDocumento.CONSTANCIA_VISITA, TipoDocumento.MINUTA):
        return "02_Visita_tecnica"
    if t == TipoDocumento.CONSTANCIA_VALIDACION:
        return "03_Validacion"
    if t in (TipoDocumento.DICTAMEN, TipoDocumento.SESION):
        return "04_Dictamen_y_Comite"
    if t == TipoDocumento.FORMALIZACION:
        return "05_Formalizacion_y_Contrato"
    if t in (TipoDocumento.OFICIO_PAGO, TipoDocumento.COMPROBANTE_CUENTA):
        return "06_Pagos_y_Planta"
    if t in (TipoDocumento.REPORTE, TipoDocumento.ACTA_VERIFICACION, TipoDocumento.EVIDENCIA_FOTO):
        return "07_Ejecucion_y_Verificacion"
    if t == TipoDocumento.CONSTANCIA_CONCLUSION:
        return "08_Seguimiento_y_Cierre"
    datos = doc.datos or {}
    if datos.get("evidencia_visita") or datos.get("origen") == "terreno_declarado":
        return "02_Visita_tecnica"
    if datos.get("verificacion_id") or datos.get("origen") == "evidencia_verificacion":
        return "07_Ejecucion_y_Verificacion"
    return "01_Recepcion"


def arbol_expediente(expediente, *, para_portal=False):
    """Construye el árbol por etapas de todos los acuses y documentos del expediente."""
    grupos = {clave: {"carpeta": clave, "nombre": nom, "elementos": []} for clave, nom in ETAPAS_EXPEDIENTE}
    cl_prog = expediente.programa.clave

    qs_acuses = expediente.acuses.select_related("emitido_por", "unidad").order_by("fecha_hora", "id")
    if para_portal:
        qs_acuses = qs_acuses.exclude(tipo="alta_portal")
    for a in qs_acuses:
        etapa = _etapa_de_acuse(a)
        url_ver = (
            reverse("portal:acuse", args=[expediente.folio, a.folio])
            if para_portal
            else reverse("nucleo:acuse", args=[a.folio])
        )
        grupos[etapa]["elementos"].append({
            "clase": "acuse",
            "id": a.pk,
            "folio": a.folio,
            "titulo": f"{a.folio} · {a.titulo}",
            "tipo_etiqueta": "Acuse / Constancia PDF",
            "fecha_local": timezone.localtime(a.fecha_hora),
            "autor": str(a.emitido_por),
            "unidad": str(a.unidad) if a.unidad_id else "",
            "url_ver": url_ver,
            "url_descarga": url_ver + ("?descargar=1" if not para_portal else ""),
            "nombre_archivo": f"{a.folio}.pdf",
            "tipo_visor": "pdf",
            "casilla": "",
            "url_identificacion": "",
            "obj": a,
        })

    qs_docs = expediente.documentos.select_related("registrado_por", "unidad", "requisito").order_by("fecha_entrega", "id")
    for d in qs_docs:
        etapa = _etapa_de_documento(d)
        casilla = ""
        if d.requisito_id:
            _, casilla = casilla_de_requisito(cl_prog, d.requisito.clave)
        url_ver = (
            reverse("portal:documento", args=[expediente.folio, d.pk])
            if para_portal
            else reverse("nucleo:documento", args=[d.pk])
        )
        url_id = (
            ""
            if para_portal
            else reverse("nucleo:documento_identificacion", args=[expediente.folio, d.pk])
        )
        grupos[etapa]["elementos"].append({
            "clase": "documento",
            "id": d.pk,
            "folio": "",
            "titulo": d.nombre,
            "tipo_etiqueta": d.get_tipo_display(),
            "fecha_local": timezone.localtime(d.fecha_entrega),
            "autor": str(d.registrado_por),
            "unidad": str(d.unidad) if d.unidad_id else "",
            "url_ver": url_ver,
            "url_descarga": url_ver + "?descargar=1",
            "nombre_archivo": Path(d.archivo.name).name if d.archivo else f"doc_{d.pk}.pdf",
            "tipo_visor": "",
            "casilla": casilla,
            "url_identificacion": url_id,
            "obj": d,
        })

    salida = []
    for clave, _ in ETAPAS_EXPEDIENTE:
        g = grupos[clave]
        g["elementos"].sort(key=lambda e: e["fecha_local"])
        salida.append(g)
    return salida


def render_indice_expediente_html(expediente, *, para_portal=False):
    arbol = arbol_expediente(expediente, para_portal=para_portal)
    total = sum(len(g["elementos"]) for g in arbol)
    return render_to_string("documentos/indice_expediente_pdf.html", {
        "exp": expediente,
        "arbol": arbol,
        "total_elementos": total,
        "titulo_doc": "Índice del Expediente Digital",
        "folio_solicitud": expediente.folio,
        "unidad_emisora": expediente.delegacion.nombre,
        "fecha_local": timezone.localtime(timezone.now()),
        "pie_pagina": f"Expediente {expediente.folio} · Índice digital",
    })


def generar_indice_expediente_pdf(expediente, *, para_portal=False):
    return _pdf(render_indice_expediente_html(expediente, para_portal=para_portal))


def render_hoja_identificacion_html(documento):
    exp = documento.expediente
    nombre_fmt, casilla = ("", "")
    if documento.requisito_id and exp:
        nombre_fmt, casilla = casilla_de_requisito(exp.programa.clave, documento.requisito.clave)
    return render_to_string("documentos/hoja_identificacion_pdf.html", {
        "exp": exp,
        "doc": documento,
        "nombre_formato": nombre_fmt,
        "casilla_formato": casilla,
        "nombre_archivo": Path(documento.archivo.name).name if documento.archivo else "—",
        "fecha_entrega_local": timezone.localtime(documento.fecha_entrega),
        "titulo_doc": "Hoja de identificación de archivo digitalizado",
        "folio_solicitud": exp.folio if exp else "",
        "unidad_emisora": documento.unidad.nombre if documento.unidad_id else (exp.delegacion.nombre if exp else ""),
        "fecha_local": timezone.localtime(timezone.now()),
        "pie_pagina": f"Expediente {exp.folio if exp else ''} · Hoja de identificación",
    })


def generar_hoja_identificacion_pdf(documento):
    return _pdf(render_hoja_identificacion_html(documento))


def render_formato_estandar_html(expediente, clave_formato, usuario=None, *, datos=None):
    cfg = FORMATOS_ESTANDAR.get(clave_formato)
    if cfg is None:
        raise ValueError(f"Formato estándar no reconocido: {clave_formato}")
    extras = datos or {}
    renglones = list(extras.get("renglones") or [])
    if expediente.superficie_solicitada_ha:
        renglones.append(("Superficie solicitada", f"{expediente.superficie_solicitada_ha} ha"))
    if usuario is not None:
        renglones.append(("Emitido por", str(usuario)))
    return render_to_string("documentos/formato_estandar_pdf.html", {
        "exp": expediente,
        "titulo_doc": cfg["titulo"],
        "clave_formato": cfg["clave_formato"],
        "version_sistema": cfg.get("version_sistema", True),
        "folio_solicitud": expediente.folio,
        "unidad_emisora": (usuario.unidad.nombre if usuario and usuario.unidad_id else expediente.delegacion.nombre),
        "fecha_local": timezone.localtime(timezone.now()),
        "pie_pagina": f"{cfg['clave_formato']} · {expediente.folio}",
        "renglones": renglones,
        "secciones": extras.get("secciones") or cfg["secciones"],
        "nota": extras.get("nota") or (
            "Formato estándar emitido por el sistema (versión del sistema) mientras PROBOSQUE publica la versión oficial."
        ),
    })


def generar_formato_estandar_pdf(expediente, clave_formato, usuario=None, *, datos=None):
    return _pdf(render_formato_estandar_html(expediente, clave_formato, usuario=usuario, datos=datos))


def exportar_expediente_zip(expediente, *, para_portal=False):
    """Empaqueta el expediente completo en un archivo ZIP con índice PDF, carpetas por etapa y hojas de identificación."""
    arbol = arbol_expediente(expediente, para_portal=para_portal)
    indice_pdf = generar_indice_expediente_pdf(expediente, para_portal=para_portal)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("00_INDICE_EXPEDIENTE.pdf", indice_pdf)
        for etapa in arbol:
            carpeta = etapa["carpeta"]
            for idx, el in enumerate(etapa["elementos"], start=1):
                obj = el["obj"]
                if not obj.archivo:
                    continue
                try:
                    obj.archivo.open("rb")
                    contenido = obj.archivo.read()
                    obj.archivo.close()
                except Exception:
                    continue
                nombre_seguro = f"{idx:02d}_{el['nombre_archivo'].replace('/', '_')}"
                zf.writestr(f"{carpeta}/{nombre_seguro}", contenido)
                if el["clase"] == "documento":
                    hoja_pdf = generar_hoja_identificacion_pdf(obj)
                    zf.writestr(f"{carpeta}/{idx:02d}_HOJA_IDENTIFICACION_{obj.pk}.pdf", hoja_pdf)
    return buf.getvalue()
