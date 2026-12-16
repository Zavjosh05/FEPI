"""Expediente digital organizado por etapas, hojas de identificación, formatos estándar y ZIP (HU-8.8 · W-79)."""
import io
from datetime import timedelta
from pathlib import Path
import re
import unicodedata
import zipfile

from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from convocatorias.documentos_formato import formato_de_programa
from nucleo.acuses import _pdf
from nucleo.models import TipoDocumento


ETIQUETAS_REQUISITO = {
    # Identificación, domicilio y CURP
    "CC-REQ-06": "INE", "PS-REQ-06": "INE", "RHF-REQ-06": "INE", "PSA-REQ-06": "INE", "MFS-REQ-06": "INE", "PEG-REQ-07": "INE",
    "CC-REQ-07": "Comprobante de domicilio", "PS-REQ-07": "Comprobante de domicilio", "RHF-REQ-07": "Comprobante de domicilio",
    "PSA-REQ-07": "Comprobante de domicilio", "MFS-REQ-07": "Comprobante de domicilio", "PEG-REQ-08": "Comprobante de domicilio",
    "CC-REQ-08": "CURP", "PS-REQ-08": "CURP", "RHF-REQ-08": "CURP", "PSA-REQ-08": "CURP", "MFS-REQ-08": "CURP", "PEG-REQ-06": "CURP",
    # Propiedad y posesión
    "CC-REQ-09": "Carpeta básica", "PS-REQ-09": "Carpeta básica", "RHF-REQ-09": "Carpeta básica", "PSA-REQ-09": "Carpeta básica",
    "MFS-REQ-14": "Carpeta básica",
    "CC-REQ-10": "Propiedad o posesión", "PS-REQ-10": "Propiedad o posesión", "RHF-REQ-10": "Propiedad o posesión",
    "PSA-REQ-10": "Propiedad o posesión", "MFS-REQ-15": "Propiedad o posesión",
    "CC-REQ-11": "Usufructo o arrendamiento", "PS-REQ-11": "Usufructo o arrendamiento",
    "RHF-REQ-11": "Usufructo o arrendamiento", "PSA-REQ-11": "Usufructo o arrendamiento",
    "CC-REQ-12": "Constancia de posesión", "PS-REQ-12": "Constancia de posesión", "RHF-REQ-12": "Constancia de posesión",
    "CC-REQ-14": "Constancia de superficie", "PS-REQ-13": "Constancia de superficie", "RHF-REQ-13": "Constancia de superficie",
    # Terreno, plano o polígono
    "CC-REQ-13": "Terreno", "PSA-REQ-12": "Terreno", "MFS-REQ-17": "Terreno", "MFS-REQ-24": "Croquis de industria",
    # Actas, representación y constitución
    "CC-REQ-15": "Acta de elección Comisariado", "PS-REQ-15": "Acta de elección Comisariado",
    "RHF-REQ-15": "Acta de elección Comisariado", "PSA-REQ-13": "Acta de elección Comisariado",
    "MFS-REQ-16": "Acta de elección Comisariado", "PEG-REQ-04": "Acta de elección Comisariado",
    "CC-REQ-16": "Acta de asamblea", "PS-REQ-16": "Acta de asamblea", "RHF-REQ-17": "Acta de asamblea",
    "PSA-REQ-14": "Acta de asamblea", "MFS-REQ-20": "Acta de asamblea", "PEG-REQ-03": "Acta de asamblea",
    "CC-REQ-17": "Representación legal", "CC-REQ-27": "Representación legal", "PS-REQ-17": "Representación legal",
    "RHF-REQ-19": "Representación legal", "PSA-REQ-15": "Representación legal", "PSA-REQ-20": "Representación legal",
    "MFS-REQ-19": "Representación legal",
    "CC-REQ-18": "Acta constitutiva", "PS-REQ-18": "Acta constitutiva", "RHF-REQ-21": "Acta constitutiva",
    "PSA-REQ-16": "Acta constitutiva", "MFS-REQ-18": "Acta constitutiva",
    "CC-REQ-04": "Carta poder", "PS-REQ-04": "Carta poder", "RHF-REQ-04": "Carta poder", "PSA-REQ-04": "Carta poder",
    # Específicos por programa
    "CC-REQ-19": "Registro de plantación", "PS-REQ-14": "Registro de plantación",
    "CC-REQ-22": "Convenio con propietarios", "PSA-REQ-18": "Convenio con propietarios",
    "RHF-REQ-22": "PTRFI", "RHF-REQ-23": "PTRFI actualizado",
    "MFS-REQ-09": "RFC",
    "PEG-REQ-02": "Acta designación Guardabosque", "PEG-REQ-10": "Comprobante de estudios",
    "PEG-REQ-11": "Certificado médico", "PEG-REQ-12": "Antecedentes no penales",
    "PEG-REQ-17": "Fotografía Guardabosque", "PEG-REQ-18": "Escrito de ratificación",
}

ETIQUETAS_TIPO_DOCUMENTO = {
    TipoDocumento.POLIGONO: "Terreno",
    TipoDocumento.CONSTANCIA_VISITA: "Constancia de visita técnica",
    TipoDocumento.MINUTA: "Minuta",
    TipoDocumento.CONSTANCIA_VALIDACION: "Constancia de validación",
    TipoDocumento.OFICIO_PAGO: "Oficio de pago",
    TipoDocumento.COMPROBANTE_CUENTA: "Comprobante de cuenta bancaria",
    TipoDocumento.REPORTE: "Reporte de actividades",
    TipoDocumento.ACTA_VERIFICACION: "Acta de verificación",
    TipoDocumento.EVIDENCIA_FOTO: "Evidencia fotográfica",
    TipoDocumento.CONSTANCIA_CONCLUSION: "Constancia de conclusión",
}

MESES_ES = {
    "01": "Enero", "02": "Febrero", "03": "Marzo", "04": "Abril",
    "05": "Mayo", "06": "Junio", "07": "Julio", "08": "Agosto",
    "09": "Septiembre", "10": "Octubre", "11": "Noviembre", "12": "Diciembre",
}

PROGRAMAS_CON_DECLARATORIA = {"CC", "PS", "RHF", "PEG"}


def etiqueta_requisito(clave_programa, requisito):
    """Nombre explícito y corto de un requisito (p. ej. «INE», «Terreno», «CURP»)."""
    clave = getattr(requisito, "clave", "") or ""
    if clave in ETIQUETAS_REQUISITO:
        return ETIQUETAS_REQUISITO[clave]
    _, cfg = formato_de_programa(clave_programa)
    for cas in cfg.get("casillas", []):
        reqs = (cas.get("requisitos") or {}).get((clave_programa or "").upper(), [])
        if clave in reqs:
            titulo = (cas.get("titulo") or "").split("(")[0].split(":")[0].strip()
            if titulo:
                return titulo[:45].rstrip(" .,;")
    titulo_req = (getattr(requisito, "titulo", "") or clave).split("(")[0].split(":")[0].strip()
    return titulo_req[:45].rstrip(" .,;") or clave


def etiqueta_documento(doc):
    """Nombre explícito del documento (NOMBREDOC) según su requisito o tipo."""
    if getattr(doc, "requisito_id", None) and doc.requisito is not None:
        clave_prog = doc.expediente.programa.clave if getattr(doc, "expediente_id", None) else ""
        return etiqueta_requisito(clave_prog, doc.requisito)
    if doc.tipo == TipoDocumento.DICTAMEN:
        nom = (doc.nombre or "").lower()
        if "técnico" in nom or "tecnico" in nom or (doc.nombre or "").startswith("DT-"):
            return "Dictamen técnico"
        if "jurídico" in nom or "juridico" in nom or (doc.nombre or "").startswith("DJ-"):
            return "Dictamen jurídico"
        return "Dictamen"
    if doc.tipo == TipoDocumento.FORMALIZACION:
        # W-79 (4.2 bug 1): nunca etiquetar un Documento(FORMALIZACION) como «Contrato firmado»
        # (ese rótulo es exclusivo de Contrato.archivo_firmado).
        datos_doc = getattr(doc, "datos", None) or {}
        clave = (
            getattr(doc, "clave", "")
            or datos_doc.get("clave", "")
            or datos_doc.get("elemento", "")
            or ""
        ).lower()
        nom = (getattr(doc, "nombre", "") or "").lower()
        if clave == "contrato_servicios" or "servicios" in nom or "pstf" in nom or "contrato" in nom:
            return "Contrato de servicios técnicos (PSTF)"
        if clave == "carta_compromiso" or "carta" in nom:
            return "Carta compromiso (PSTF)"
        if clave == "credencial" or "credencial" in nom:
            return "Credencial de Guardabosque"
        return "Documento de formalización"
    if doc.tipo in ETIQUETAS_TIPO_DOCUMENTO:
        return ETIQUETAS_TIPO_DOCUMENTO[doc.tipo]
    return doc.get_tipo_display()


def nombre_explicito_documento(doc):
    """Formato explícito ``NOMBREDOC-NUMSOLICITUD`` (p. ej. ``INE-CC-2026-AME-0001``)."""
    etiqueta = etiqueta_documento(doc)
    folio = doc.expediente.folio if getattr(doc, "expediente_id", None) else ""
    return f"{etiqueta}-{folio}" if folio else etiqueta


def _slug_nombre_doc(texto):
    limpio = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    limpio = re.sub(r"[^A-Za-z0-9]+", "_", limpio).strip("_")
    return limpio or "Documento"


def nombre_archivo_documento(doc):
    """Nombre de archivo explícito ``NOMBREDOC-NUMSOLICITUD.<ext>`` para descargas y ZIP."""
    etiqueta = _slug_nombre_doc(etiqueta_documento(doc))
    folio = doc.expediente.folio if getattr(doc, "expediente_id", None) else ""
    ext = Path(doc.archivo.name).suffix.lower() if getattr(doc, "archivo", None) and doc.archivo.name else ".pdf"
    if not ext:
        ext = ".pdf"
    base = f"{etiqueta}-{folio}" if folio else etiqueta
    return f"{base}{ext}"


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

# Título de la etapa 7 según lo que entrega el programa: reportes mensuales (PEG), entregables que condicionan la
# segunda ministración (MFS) o verificación en campo (CC, PS, RHF y PSAHEM).
NOMBRE_EJECUCION = {
    "PEG": "Ejecución y reportes mensuales",
    "MFS": "Ejecución y entregables",
}
NOMBRE_EJECUCION_OMISION = "Ejecución y verificación en campo"


def _entrega_planta(expediente):
    from contrato import planta

    return planta.aplica(expediente)[0]


def etapas_para_programa(expediente):
    """Carpetas del expediente que corresponden a su programa, numeradas en orden."""
    programa = expediente.programa
    renglones = []
    for clave, nombre in ETAPAS_EXPEDIENTE:
        if clave == "02_Visita_tecnica" and not programa.usa_poligono:
            continue
        texto = nombre.split(". ", 1)[1]
        if clave == "06_Pagos_y_Planta" and not _entrega_planta(expediente):
            texto = "Pagos"
        elif clave == "07_Ejecucion_y_Verificacion":
            texto = NOMBRE_EJECUCION.get(programa.clave, NOMBRE_EJECUCION_OMISION)
        numero = len(renglones) + 1
        sufijo = clave.split("_", 1)[1]
        if clave == "06_Pagos_y_Planta" and texto == "Pagos":
            sufijo = "Pagos"
        renglones.append({"clave": clave, "carpeta": f"{numero:02d}_{sufijo}", "nombre": f"{numero}. {texto}"})
    return renglones


FORMATOS_ESTANDAR = {
    "minuta": {
        "titulo": "Minuta de reunión o visita técnica",
        "clave_formato": "MINUTA-PB",
        "programas": ["CC", "MFS", "PS", "RHF", "PSA"],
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
        "programas": ["PEG"],
        "version_sistema": True,
        "secciones": [
            {"titulo": "1. Actividades realizadas en el periodo", "columnas": ["Actividad", "Avance", "Observaciones"], "filas": [["Recorridos, vigilancia y conservación forestal", "En seguimiento", "Sin incidencias reportadas"]]},
        ],
    },
    "FO-PB-520-B": {
        "titulo": "Propuesta de actividades para mantener o incrementar almacenes de carbono",
        "clave_formato": "FO-PB-520-B",
        "programas": ["CC"],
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
        "programas": ["CC", "PSA"],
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


def formato_aplica(clave_formato, clave_programa):
    """True si el formato estándar corresponde al programa (sin ``programas`` aplica a todos)."""
    cfg = FORMATOS_ESTANDAR.get(clave_formato)
    if cfg is None:
        return False
    programas = cfg.get("programas")
    return programas is None or (clave_programa or "").upper() in programas


def formatos_para_programa(clave_programa):
    """Formatos estándar del programa, en el orden de ``FORMATOS_ESTANDAR``."""
    return {clave: cfg for clave, cfg in FORMATOS_ESTANDAR.items() if formato_aplica(clave, clave_programa)}


def casilla_de_requisito(clave_programa, clave_requisito):
    """Devuelve ``(nombre_formato, numero_casilla)`` si el requisito pertenece a una casilla de FO-PB-501-A/B/PEG."""
    nombre_fmt, cfg = formato_de_programa(clave_programa)
    for cas in cfg.get("casillas", []):
        reqs = (cas.get("requisitos") or {}).get(clave_programa.upper(), [])
        if clave_requisito in reqs:
            return nombre_fmt, cas.get("etiqueta") or cas["numero"]
    return nombre_fmt, ""


def _etapa_de_acuse(acuse, *, tipo_comprobacion=None):
    """Clasifica un Acuse en su etapa correspondiente (W-79 · bugs 2 a 6 corregidos)."""
    t = (acuse.tipo or "").strip().lower()
    # Reglas específicas primero para evitar colisiones con palabras genéricas
    if t == "alta_portal":
        return "05_Formalizacion_y_Contrato"
    if t == "remision_fiduciaria":
        return "06_Pagos_y_Planta"
    if t == "notificacion_pago":
        return "06_Pagos_y_Planta"
    if t in ("notificacion_omision", "notificacion_devolucion"):
        return "08_Seguimiento_y_Cierre"
    if t in ("acta_verificacion", "verificacion_por_aclarar"):
        return "07_Ejecucion_y_Verificacion"
    if t == "comprobacion":
        tipo_c = tipo_comprobacion
        if tipo_c is None and getattr(acuse, "pk", None):
            from ejecucion.models import Comprobacion

            tipo_c = Comprobacion.objects.filter(acuse_id=acuse.pk).values_list("tipo", flat=True).first()
        if tipo_c == "acuse_deposito":
            return "06_Pagos_y_Planta"
        if tipo_c == "caso_fortuito":
            return "08_Seguimiento_y_Cierre"
        return "07_Ejecucion_y_Verificacion"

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


def _etapa_de_comprobacion(comprobacion):
    """Carpeta de un envío de M4: acuse de depósito en pagos; caso fortuito en seguimiento; resto en ejecución."""
    if comprobacion.tipo == "acuse_deposito":
        return "06_Pagos_y_Planta"
    if comprobacion.tipo == "caso_fortuito":
        return "08_Seguimiento_y_Cierre"
    return "07_Ejecucion_y_Verificacion"


def _titulo_comprobacion(comprobacion):
    """Etiqueta inequívoca del archivo entregado (distinta de su acuse)."""
    periodo = (comprobacion.periodo or "").strip()
    if comprobacion.tipo == "reporte_mensual" and periodo:
        mes_txt = ""
        m = re.match(r"^(\d{4})-(\d{2})$", periodo)
        if m and m.group(2) in MESES_ES:
            mes_txt = f" ({MESES_ES[m.group(2)]})"
        return f"Reporte mensual · {periodo}{mes_txt}"
    if periodo:
        return f"{comprobacion.nombre} · {periodo}"
    return comprobacion.nombre


def _nombre_archivo_comprobacion(comprobacion):
    ext = Path(comprobacion.archivo.name).suffix.lower() or ".pdf"
    partes = [_slug_nombre_doc(comprobacion.nombre)]
    if comprobacion.periodo:
        partes.append(comprobacion.periodo.strip())
    partes.append(comprobacion.expediente.folio)
    return "-".join(partes) + ext


def _tipo_visor_ext(ext: str) -> str:
    e = (ext or "").lower()
    if e == ".pdf":
        return "pdf"
    if e in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        return "imagen"
    return ""


def arbol_expediente(expediente, *, para_portal=False):
    """Construye el árbol por etapas de todos los acuses y documentos sustantivos del expediente (W-79 Sección 4)."""
    etapas = etapas_para_programa(expediente)
    grupos = {e["clave"]: {"clave": e["clave"], "carpeta": e["carpeta"], "nombre": e["nombre"], "elementos": []} for e in etapas}
    cl_prog = expediente.programa.clave

    def _grupo(clave):
        return grupos.get(clave) or grupos["01_Recepcion"]

    # Precargar mapa acuse_id -> comprobacion.tipo para clasificar Acuse(tipo='comprobacion') sin N+1
    comp_por_acuse = dict(
        expediente.comprobaciones.exclude(acuse_id__isnull=True).values_list("acuse_id", "tipo")
    )

    # 1) Acuses del expediente
    qs_acuses = expediente.acuses.select_related("emitido_por", "unidad").order_by("fecha_hora", "id")
    if para_portal:
        qs_acuses = qs_acuses.exclude(tipo="alta_portal")
    acuse_folios_vistos = set()
    huellas_acta_verif = set()
    for a in qs_acuses:
        acuse_folios_vistos.add(a.folio)
        if (a.tipo or "").lower() == "acta_verificacion" and getattr(a, "huella", ""):
            huellas_acta_verif.add(a.huella)
        etapa = _etapa_de_acuse(a, tipo_comprobacion=comp_por_acuse.get(a.pk))
        url_ver = (
            reverse("portal:acuse", args=[expediente.folio, a.folio])
            if para_portal
            else reverse("nucleo:acuse", args=[a.folio])
        )
        _grupo(etapa)["elementos"].append({
            "clase": "acuse",
            "categoria": "Acuse",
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

    # 2) Documentos (requisitos, dictámenes, formalización, oficios, etc.)
    qs_docs = expediente.documentos.select_related(
        "registrado_por", "unidad", "requisito", "expediente__ejercicio__programa"
    ).order_by("fecha_entrega", "id")
    tiene_doc_poligono = False
    for d in qs_docs:
        if d.tipo == TipoDocumento.POLIGONO:
            tiene_doc_poligono = True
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
        ext = Path(d.archivo.name).suffix.lower() if d.archivo and d.archivo.name else ".pdf"
        _grupo(etapa)["elementos"].append({
            "clase": "documento",
            "categoria": "Documento",
            "id": d.pk,
            "folio": "",
            "titulo": nombre_explicito_documento(d),
            "tipo_etiqueta": d.get_tipo_display(),
            "fecha_local": timezone.localtime(d.fecha_entrega),
            "autor": str(d.registrado_por),
            "unidad": str(d.unidad) if d.unidad_id else "",
            "url_ver": url_ver,
            "url_descarga": url_ver + "?descargar=1",
            "nombre_archivo": nombre_archivo_documento(d),
            "tipo_visor": _tipo_visor_ext(ext),
            "casilla": casilla,
            "url_identificacion": url_id,
            "obj": d,
        })

    # 3) Etapa 01 · Solicitud Única PDF, FO-PB-502 y Declaratoria al vuelo (interna y portal)
    url_sol = (
        reverse("portal:solicitud_pdf", args=[expediente.folio])
        if para_portal
        else reverse("recepcion:solicitud_generada_pdf", args=[expediente.folio])
    )
    grupos["01_Recepcion"]["elementos"].append({
        "clase": "solicitud_pdf",
        "categoria": "Documento",
        "id": f"sol-{expediente.pk}",
        "folio": expediente.folio,
        "titulo": f"Solicitud {cl_prog}-{expediente.folio}",
        "tipo_etiqueta": "Documento de solicitud (PDF)",
        "fecha_local": timezone.localtime(expediente.fecha_recepcion),
        "autor": str(expediente.registrado_por),
        "unidad": str(expediente.delegacion) if expediente.delegacion_id else "",
        "url_ver": url_sol,
        "url_descarga": url_sol + "?descargar=1",
        "nombre_archivo": f"Solicitud_{cl_prog}-{expediente.folio}.pdf",
        "tipo_visor": "pdf",
        "casilla": "",
        "url_identificacion": "",
        "obj": None,
    })

    if cl_prog != "PEG":
        url_502 = (
            reverse("portal:fo_pb_502_pdf", args=[expediente.folio])
            if para_portal
            else reverse("recepcion:fo_pb_502_pdf", args=[expediente.folio])
        )
        grupos["01_Recepcion"]["elementos"].append({
            "clase": "fo_pb_502_pdf",
            "categoria": "Documento",
            "id": f"f502-{expediente.pk}",
            "folio": expediente.folio,
            "titulo": f"FO-PB-502 · Registro de información-{expediente.folio}",
            "tipo_etiqueta": "Formato FO-PB-502 (PDF)",
            "fecha_local": timezone.localtime(expediente.fecha_recepcion),
            "autor": str(expediente.registrado_por),
            "unidad": str(expediente.delegacion) if expediente.delegacion_id else "",
            "url_ver": url_502,
            "url_descarga": url_502 + "?descargar=1",
            "nombre_archivo": f"FO-PB-502-{expediente.folio}.pdf",
            "tipo_visor": "pdf",
            "casilla": "",
            "url_identificacion": "",
            "obj": None,
        })

    if cl_prog in PROGRAMAS_CON_DECLARATORIA:
        url_decl_base = url_sol
        grupos["01_Recepcion"]["elementos"].append({
            "clase": "declaratoria_pdf",
            "categoria": "Documento",
            "id": f"decl-{expediente.pk}",
            "folio": expediente.folio,
            "titulo": f"Declaratoria bajo protesta-{expediente.folio}",
            "tipo_etiqueta": "Declaratoria bajo protesta (PDF)",
            "fecha_local": timezone.localtime(expediente.fecha_recepcion),
            "autor": str(expediente.registrado_por),
            "unidad": str(expediente.delegacion) if expediente.delegacion_id else "",
            "url_ver": url_decl_base + "?solo_declaratoria=1",
            "url_descarga": url_decl_base + "?solo_declaratoria=1&descargar=1",
            "nombre_archivo": f"Declaratoria-{expediente.folio}.pdf",
            "tipo_visor": "pdf",
            "casilla": "",
            "url_identificacion": "",
            "obj": None,
        })

    # 4) Etapa 02 · VisitaCampo.minuta y Poligono.archivo (solo interna, omitido en PEG)
    if not para_portal and expediente.programa.usa_poligono:
        for v in expediente.visitas_campo.exclude(minuta="").select_related("registrada_por").order_by("registrada_en", "id"):
            ext = Path(v.minuta.name).suffix.lower() or ".pdf"
            url_min = reverse("recepcion:minuta_visita", args=[expediente.folio, v.pk])
            fecha_v = v.registrada_en or expediente.fecha_recepcion
            _grupo("02_Visita_tecnica")["elementos"].append({
                "clase": "minuta_visita",
                "categoria": "Documento",
                "id": v.pk,
                "folio": "",
                "titulo": f"Minuta de visita técnica-{expediente.folio}",
                "tipo_etiqueta": "Minuta de visita de campo",
                "fecha_local": timezone.localtime(fecha_v),
                "autor": str(v.registrada_por) if v.registrada_por_id else "",
                "unidad": str(expediente.delegacion) if expediente.delegacion_id else "",
                "url_ver": url_min,
                "url_descarga": url_min + "?descargar=1",
                "nombre_archivo": f"Minuta_visita_tecnica-{expediente.folio}{ext}",
                "tipo_visor": _tipo_visor_ext(ext),
                "casilla": "",
                "url_identificacion": "",
                "obj": v,
            })

        if not tiene_doc_poligono:
            for p in expediente.poligonos.exclude(archivo="").select_related("registrado_por").order_by("registrado_en", "id"):
                ext = Path(p.archivo.name).suffix.lower() or ".geojson"
                url_pol = reverse("recepcion:archivo_poligono", args=[expediente.folio, p.pk])
                _grupo("02_Visita_tecnica")["elementos"].append({
                    "clase": "poligono_archivo",
                    "categoria": "Documento",
                    "id": p.pk,
                    "folio": "",
                    "titulo": f"Polígono del predio ({p.superficie_ha} ha)-{expediente.folio}",
                    "tipo_etiqueta": "Archivo de polígono",
                    "fecha_local": timezone.localtime(p.registrado_en),
                    "autor": str(p.registrado_por),
                    "unidad": str(expediente.delegacion) if expediente.delegacion_id else "",
                    "url_ver": url_pol,
                    "url_descarga": url_pol + "?descargar=1",
                    "nombre_archivo": f"Poligono-{expediente.folio}{ext}",
                    "tipo_visor": _tipo_visor_ext(ext),
                    "casilla": "",
                    "url_identificacion": "",
                    "obj": p,
                })

    # 5) Etapa 04 · Acuse(acta_comite) de la sesión que resolvió el expediente (solo interna)
    if not para_portal:
        for res in expediente.resoluciones_comite.select_related("sesion__acuse_acta__emitido_por", "sesion__acuse_acta__unidad"):
            acta = getattr(res.sesion, "acuse_acta", None)
            if acta is None or acta.folio in acuse_folios_vistos:
                continue
            acuse_folios_vistos.add(acta.folio)
            url_acta = reverse("nucleo:acuse", args=[acta.folio])
            _grupo("04_Dictamen_y_Comite")["elementos"].append({
                "clase": "acta_comite",
                "categoria": "Acuse",
                "id": acta.pk,
                "folio": acta.folio,
                "titulo": f"{acta.folio} · {acta.titulo}",
                "tipo_etiqueta": "Acta de sesión del Comité (Acuse PDF)",
                "fecha_local": timezone.localtime(acta.fecha_hora),
                "autor": str(acta.emitido_por),
                "unidad": str(acta.unidad) if acta.unidad_id else "",
                "url_ver": url_acta,
                "url_descarga": url_acta + "?descargar=1",
                "nombre_archivo": f"Acta_comite-{acta.folio}-{expediente.folio}.pdf",
                "tipo_visor": "pdf",
                "casilla": "",
                "url_identificacion": "",
                "obj": acta,
            })

    # 6) Etapa 05 · Contrato elaborado (interna), Contrato firmado (interna + portal) y Adendums (interna + portal)
    contrato = getattr(expediente, "contrato", None)
    if contrato is not None:
        etiqueta_inst = "Convenio" if contrato.tipo == "convenio_concertacion" else "Contrato"
        if not para_portal and contrato.archivo:
            url_cto = reverse("contrato:contrato_pdf", args=[expediente.folio])
            _grupo("05_Formalizacion_y_Contrato")["elementos"].append({
                "clase": "contrato",
                "categoria": "Documento",
                "id": contrato.pk,
                "folio": contrato.folio or "",
                "titulo": f"{etiqueta_inst} elaborado · {contrato.folio}-{expediente.folio}",
                "tipo_etiqueta": f"{etiqueta_inst} elaborado (PDF)",
                "fecha_local": timezone.localtime(contrato.elaborado_en or expediente.fecha_recepcion),
                "autor": str(contrato.elaborado_por) if contrato.elaborado_por_id else "",
                "unidad": "",
                "url_ver": url_cto,
                "url_descarga": url_cto + "?descargar=1",
                "nombre_archivo": f"{etiqueta_inst}_elaborado-{expediente.folio}.pdf",
                "tipo_visor": "pdf",
                "casilla": "",
                "url_identificacion": "",
                "obj": contrato,
            })
        if contrato.archivo_firmado:
            ext_f = Path(contrato.archivo_firmado.name).suffix.lower() or ".pdf"
            url_firm = (
                reverse("portal:contrato_firmado", args=[expediente.folio])
                if para_portal
                else reverse("contrato:firma_archivo", args=[expediente.folio, "contrato"])
            )
            _grupo("05_Formalizacion_y_Contrato")["elementos"].append({
                "clase": "contrato_firmado",
                "categoria": "Documento",
                "id": contrato.pk,
                "folio": contrato.folio or "",
                "titulo": f"{etiqueta_inst} firmado · {contrato.folio}-{expediente.folio}",
                "tipo_etiqueta": f"{etiqueta_inst} firmado",
                "fecha_local": timezone.localtime(contrato.firmado_en or contrato.elaborado_en or expediente.fecha_recepcion),
                "autor": contrato.firmante_nombre or str(contrato.firma_registrada_por or ""),
                "unidad": str(expediente.delegacion) if expediente.delegacion_id else "",
                "url_ver": url_firm,
                "url_descarga": url_firm + "?descargar=1",
                "nombre_archivo": f"{etiqueta_inst}_firmado-{expediente.folio}{ext_f}",
                "tipo_visor": _tipo_visor_ext(ext_f),
                "casilla": "",
                "url_identificacion": "",
                "obj": contrato,
            })
        for ad in contrato.adendums.exclude(archivo="").select_related("creado_por").order_by("creado_en", "id"):
            ext_a = Path(ad.archivo.name).suffix.lower() or ".pdf"
            url_ad = (
                reverse("portal:adendum_archivo", args=[expediente.folio, ad.pk])
                if para_portal
                else reverse("seguimiento:archivo_adendum", args=[ad.pk])
            )
            _grupo("05_Formalizacion_y_Contrato")["elementos"].append({
                "clase": "adendum",
                "categoria": "Documento",
                "id": ad.pk,
                "folio": "",
                "titulo": f"Adendum de ampliación-{expediente.folio}",
                "tipo_etiqueta": "Adendum al contrato",
                "fecha_local": timezone.localtime(ad.creado_en),
                "autor": str(ad.creado_por),
                "unidad": "",
                "url_ver": url_ad,
                "url_descarga": url_ad + "?descargar=1",
                "nombre_archivo": f"Adendum-{ad.pk}-{expediente.folio}{ext_a}",
                "tipo_visor": _tipo_visor_ext(ext_a),
                "casilla": "",
                "url_identificacion": "",
                "obj": ad,
            })

    # 7) Etapa 06 · ValePlanta.archivo y carta_compromiso (interna + portal)
    for vale in expediente.vales.select_related("entregado_por", "vivero").order_by("entregado_en", "id"):
        if vale.archivo:
            url_v = (
                reverse("portal:vale_pdf", args=[expediente.folio, vale.pk])
                if para_portal
                else reverse("contrato:vale_pdf", args=[vale.folio])
            )
            _grupo("06_Pagos_y_Planta")["elementos"].append({
                "clase": "vale",
                "categoria": "Documento",
                "id": vale.pk,
                "folio": vale.folio,
                "titulo": f"Vale de salida de planta · {vale.folio}-{expediente.folio}",
                "tipo_etiqueta": "Vale de Planta (PDF)",
                "fecha_local": timezone.localtime(vale.entregado_en),
                "autor": str(vale.entregado_por),
                "unidad": str(expediente.delegacion) if expediente.delegacion_id else "",
                "url_ver": url_v,
                "url_descarga": url_v + "?descargar=1",
                "nombre_archivo": f"Vale_planta-{vale.folio}-{expediente.folio}.pdf",
                "tipo_visor": "pdf",
                "casilla": "",
                "url_identificacion": "",
                "obj": vale,
            })
        if vale.carta_compromiso:
            ext_c = Path(vale.carta_compromiso.name).suffix.lower() or ".pdf"
            url_cc = (
                reverse("portal:vale_carta", args=[expediente.folio, vale.pk])
                if para_portal
                else reverse("contrato:vale_carta", args=[vale.folio])
            )
            _grupo("06_Pagos_y_Planta")["elementos"].append({
                "clase": "carta_compromiso",
                "categoria": "Documento",
                "id": vale.pk,
                "folio": vale.folio,
                "titulo": f"Carta compromiso de vale anticipado · {vale.folio}-{expediente.folio}",
                "tipo_etiqueta": "Carta compromiso (vale anticipado)",
                "fecha_local": timezone.localtime(vale.entregado_en),
                "autor": str(vale.entregado_por),
                "unidad": str(expediente.delegacion) if expediente.delegacion_id else "",
                "url_ver": url_cc,
                "url_descarga": url_cc + "?descargar=1",
                "nombre_archivo": f"Carta_compromiso_vale-{vale.folio}-{expediente.folio}{ext_c}",
                "tipo_visor": _tipo_visor_ext(ext_c),
                "casilla": "",
                "url_identificacion": "",
                "obj": vale,
            })

    # 8) Etapa 07 · Comprobaciones (reportes mensuales PEG, informes finales, bitácoras, avisos, acuses de depósito)
    qs_comp = (
        expediente.comprobaciones.exclude(archivo="")
        .select_related("enviada_por", "revision_unidad", "acuse")
        .order_by("enviada_en", "id")
    )
    for c in qs_comp:
        url_ver = (
            reverse("ejecucion_portal:archivo", args=[expediente.folio, c.pk])
            if para_portal
            else reverse("ejecucion:archivo", args=[c.pk])
        )
        ext = Path(c.archivo.name).suffix.lower() or ".pdf"
        _grupo(_etapa_de_comprobacion(c))["elementos"].append({
            "clase": "comprobacion",
            "categoria": "Documento",
            "id": c.pk,
            "folio": c.acuse.folio if c.acuse_id else "",
            "titulo": _titulo_comprobacion(c),
            "tipo_etiqueta": "Documento entregado (ejecución)",
            "fecha_local": timezone.localtime(c.enviada_en),
            "autor": str(c.enviada_por) if c.enviada_por_id else (c.persona_entrega or ""),
            "unidad": "",
            "url_ver": url_ver,
            "url_descarga": url_ver + "?descargar=1",
            "nombre_archivo": _nombre_archivo_comprobacion(c),
            "tipo_visor": _tipo_visor_ext(ext),
            "casilla": "",
            "url_identificacion": "",
            "obj": c,
        })

    # 9) Etapa 07 · Verificaciones (interna y portal) + Incidencias (solo interna) + Revisión satelital (solo interna)
    qs_verif = (
        expediente.verificaciones.exclude(archivo="")
        .select_related("registrada_por", "unidad", "acuse")
        .order_by("registrada_en", "id")
    )
    for v in qs_verif:
        url_ver = (
            reverse("portal:verificacion_archivo", args=[expediente.folio, v.pk])
            if para_portal
            else reverse("ejecucion:verificacion_archivo", args=[v.pk])
        )
        ext = Path(v.archivo.name).suffix.lower() or ".pdf"
        nombre_arch = f"{_slug_nombre_doc(v.nombre_documento)}-{expediente.folio}{ext}"
        duplicado_en_acuse = bool(v.huella and v.huella in huellas_acta_verif)
        _grupo("07_Ejecucion_y_Verificacion")["elementos"].append({
            "clase": "verificacion",
            "categoria": "Documento",
            "id": v.pk,
            "folio": v.acuse.folio if v.acuse_id else "",
            "titulo": f"{v.nombre_documento}-{expediente.folio}",
            "tipo_etiqueta": "Documento de verificación",
            "fecha_local": timezone.localtime(v.registrada_en),
            "autor": str(v.registrada_por),
            "unidad": str(v.unidad) if v.unidad_id else "",
            "url_ver": url_ver,
            "url_descarga": url_ver + "?descargar=1",
            "nombre_archivo": nombre_arch,
            "tipo_visor": _tipo_visor_ext(ext),
            "casilla": "",
            "url_identificacion": "",
            "duplicado_zip": duplicado_en_acuse,
            "obj": v,
        })

        if not para_portal:
            for inc in v.incidencias.exclude(archivo="").order_by("registrada_en", "id"):
                ext_i = Path(inc.archivo.name).suffix.lower() or ".pdf"
                url_inc = reverse("ejecucion:incidencia_archivo", args=[inc.pk])
                _grupo("07_Ejecucion_y_Verificacion")["elementos"].append({
                    "clase": "incidencia",
                    "categoria": "Documento",
                    "id": inc.pk,
                    "folio": "",
                    "titulo": f"Incidencia de verificación ({inc.tipo})-{expediente.folio}",
                    "tipo_etiqueta": "Documento de incidencia",
                    "fecha_local": timezone.localtime(inc.registrada_en),
                    "autor": str(v.registrada_por),
                    "unidad": str(v.unidad) if v.unidad_id else "",
                    "url_ver": url_inc,
                    "url_descarga": url_inc + "?descargar=1",
                    "nombre_archivo": f"Incidencia_{_slug_nombre_doc(inc.tipo)}-{expediente.folio}{ext_i}",
                    "tipo_visor": _tipo_visor_ext(ext_i),
                    "casilla": "",
                    "url_identificacion": "",
                    "obj": inc,
                })

    if not para_portal:
        rev_sat = (
            expediente.revisiones_satelitales.select_related("registrada_por")
            .order_by("-registrada_en", "-pk")
            .first()
        )
        if rev_sat is not None:
            url_sat = reverse("nucleo:revision_satelital_pdf", args=[expediente.folio])
            _grupo("07_Ejecucion_y_Verificacion")["elementos"].append({
                "clase": "satelital_pdf",
                "categoria": "Documento",
                "id": f"sat-{rev_sat.pk}",
                "folio": "",
                "titulo": f"Ficha de revisión satelital ({rev_sat.get_resultado_display()})-{expediente.folio}",
                "tipo_etiqueta": "Ficha de revisión satelital (PDF)",
                "fecha_local": timezone.localtime(rev_sat.registrada_en),
                "autor": str(rev_sat.registrada_por),
                "unidad": str(expediente.delegacion) if expediente.delegacion_id else "",
                "url_ver": url_sat,
                "url_descarga": url_sat + "?descargar=1",
                "nombre_archivo": f"Revision_satelital-{expediente.folio}.pdf",
                "tipo_visor": "pdf",
                "casilla": "",
                "url_identificacion": "",
                "obj": rev_sat,
            })

    # 10) Etapa 08 · SolicitudPersona (interna + portal), Prorroga (solo interna) y Requerimiento.deposito_archivo (solo interna)
    for sol in expediente.solicitudes_seguimiento.exclude(archivo="").select_related("presentada_por").order_by("presentada_en", "id"):
        ext_s = Path(sol.archivo.name).suffix.lower() or ".pdf"
        url_sp = (
            reverse("portal:solicitud_persona_archivo", args=[expediente.folio, sol.pk])
            if para_portal
            else reverse("seguimiento:archivo_solicitud", args=[sol.pk])
        )
        _grupo("08_Seguimiento_y_Cierre")["elementos"].append({
            "clase": "solicitud_persona",
            "categoria": "Documento",
            "id": sol.pk,
            "folio": "",
            "titulo": f"{sol.nombre}-{expediente.folio}",
            "tipo_etiqueta": "Solicitud de seguimiento",
            "fecha_local": timezone.localtime(sol.presentada_en),
            "autor": sol.persona_presenta or str(sol.presentada_por),
            "unidad": "",
            "url_ver": url_sp,
            "url_descarga": url_sp + "?descargar=1",
            "nombre_archivo": f"{_slug_nombre_doc(sol.nombre)}-{expediente.folio}{ext_s}",
            "tipo_visor": _tipo_visor_ext(ext_s),
            "casilla": "",
            "url_identificacion": "",
            "obj": sol,
        })

    if not para_portal:
        for pr in expediente.prorrogas.exclude(archivo="").select_related("solicitada_por").order_by("solicitada_en", "id"):
            ext_p = Path(pr.archivo.name).suffix.lower() or ".pdf"
            url_pr = reverse("seguimiento:archivo_prorroga", args=[pr.pk])
            _grupo("08_Seguimiento_y_Cierre")["elementos"].append({
                "clase": "prorroga",
                "categoria": "Documento",
                "id": pr.pk,
                "folio": "",
                "titulo": f"Solicitud de prórroga-{expediente.folio}",
                "tipo_etiqueta": "Prórroga",
                "fecha_local": timezone.localtime(pr.solicitada_en),
                "autor": str(pr.solicitada_por),
                "unidad": "",
                "url_ver": url_pr,
                "url_descarga": url_pr + "?descargar=1",
                "nombre_archivo": f"Prorroga-{pr.pk}-{expediente.folio}{ext_p}",
                "tipo_visor": _tipo_visor_ext(ext_p),
                "casilla": "",
                "url_identificacion": "",
                "obj": pr,
            })

        for req in expediente.requerimientos.exclude(deposito_archivo="").select_related("emitido_por").order_by("emitido_en", "id"):
            ext_r = Path(req.deposito_archivo.name).suffix.lower() or ".pdf"
            url_dep = reverse("seguimiento:archivo_deposito", args=[req.pk])
            fecha_r = req.emitido_en or expediente.fecha_recepcion
            _grupo("08_Seguimiento_y_Cierre")["elementos"].append({
                "clase": "deposito_reintegro",
                "categoria": "Documento",
                "id": req.pk,
                "folio": "",
                "titulo": f"Comprobante de reintegro-{expediente.folio}",
                "tipo_etiqueta": "Comprobante de depósito de reintegro",
                "fecha_local": timezone.localtime(fecha_r),
                "autor": str(req.emitido_por) if req.emitido_por_id else "",
                "unidad": "",
                "url_ver": url_dep,
                "url_descarga": url_dep + "?descargar=1",
                "nombre_archivo": f"Comprobante_reintegro-{req.pk}-{expediente.folio}{ext_r}",
                "tipo_visor": _tipo_visor_ext(ext_r),
                "casilla": "",
                "url_identificacion": "",
                "obj": req,
            })

    # 11) D-174 · Constancia de finiquito y cumplimiento: último documento del expediente, al quedar cerrado.
    from seguimiento import finiquito

    if finiquito.disponible(expediente):
        url_fin = (reverse("portal:finiquito_pdf", args=[expediente.folio]) if para_portal
                   else reverse("seguimiento:finiquito_pdf", args=[expediente.folio]))
        _grupo("08_Seguimiento_y_Cierre")["elementos"].append({
            "clase": "finiquito_pdf",
            "categoria": "Documento generado",
            "id": expediente.cierre.pk,
            "folio": "",
            "titulo": f"Constancia de finiquito y cumplimiento-{expediente.folio}",
            "tipo_etiqueta": "Constancia de finiquito",
            # Va al final de la carpeta: después de todo lo demás del cierre.
            "fecha_local": timezone.localtime(expediente.cierre.cerrado_en) + timedelta(seconds=1),
            "autor": str(expediente.cierre.cerrado_por) if expediente.cierre.cerrado_por_id else "",
            "unidad": "",
            "url_ver": url_fin,
            "url_descarga": url_fin + "?descargar=1",
            "nombre_archivo": finiquito.nombre_archivo(expediente),
            "tipo_visor": "pdf",
            "casilla": "",
            "url_identificacion": "",
            "obj": None,
        })

    salida = []
    for etapa in etapas:
        g = grupos[etapa["clave"]]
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
        "firmado": False,
    })


def generar_formato_estandar_pdf(expediente, clave_formato, usuario=None, *, datos=None):
    return _pdf(render_formato_estandar_html(expediente, clave_formato, usuario=usuario, datos=datos))


def _campo_archivo_de(clase, obj):
    """Devuelve el FieldFile correspondiente a la clase de elemento del árbol."""
    if obj is None:
        return None
    if clase == "contrato_firmado":
        return getattr(obj, "archivo_firmado", None)
    if clase == "carta_compromiso":
        return getattr(obj, "carta_compromiso", None)
    if clase == "minuta_visita":
        return getattr(obj, "minuta", None)
    if clase == "deposito_reintegro":
        return getattr(obj, "deposito_archivo", None)
    return getattr(obj, "archivo", None)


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
                clase = el["clase"]
                nombre_seguro = f"{idx:02d}_{el['nombre_archivo'].replace('/', '_')}"

                if clase == "solicitud_pdf":
                    from recepcion.solicitud_pdf import contexto_solicitud_pdf

                    html_sol = render_to_string(
                        "recepcion/pdf/solicitud_generada.html",
                        contexto_solicitud_pdf(expediente),
                    )
                    zf.writestr(f"{carpeta}/{nombre_seguro}", _pdf(html_sol))
                    continue

                if clase == "declaratoria_pdf":
                    from recepcion.solicitud_pdf import contexto_solicitud_pdf

                    html_decl = render_to_string(
                        "recepcion/pdf/solicitud_generada.html",
                        contexto_solicitud_pdf(expediente, solo_declaratoria=True),
                    )
                    zf.writestr(f"{carpeta}/{nombre_seguro}", _pdf(html_decl))
                    continue

                if clase == "fo_pb_502_pdf":
                    f502 = (expediente.datos_solicitud or {}).get("fo_pb_502") or {}
                    html_502 = render_to_string("recepcion/pdf/fo_pb_502.html", {
                        "exp": expediente,
                        "f502": f502,
                        "numero_interior": (f502.get("dom_num_int") or "").strip() or "S/N",
                        "fecha_local": timezone.localtime(expediente.fecha_recepcion),
                    })
                    zf.writestr(f"{carpeta}/{nombre_seguro}", _pdf(html_502))
                    continue

                if clase == "satelital_pdf":
                    from ejecucion import satelital

                    if el["obj"] is not None:
                        zf.writestr(f"{carpeta}/{nombre_seguro}", satelital.generar_ficha_satelital_pdf(el["obj"]))
                    continue

                if clase == "finiquito_pdf":
                    from seguimiento import finiquito

                    zf.writestr(f"{carpeta}/{nombre_seguro}", finiquito.generar_pdf(expediente))
                    continue

                if clase == "verificacion" and el.get("duplicado_zip"):
                    continue

                obj = el["obj"]
                campo_archivo = _campo_archivo_de(clase, obj)
                if not campo_archivo:
                    continue
                try:
                    campo_archivo.open("rb")
                    contenido = campo_archivo.read()
                    campo_archivo.close()
                except Exception:
                    continue
                zf.writestr(f"{carpeta}/{nombre_seguro}", contenido)
                if clase == "documento":
                    hoja_pdf = generar_hoja_identificacion_pdf(obj)
                    zf.writestr(f"{carpeta}/{idx:02d}_HOJA_IDENTIFICACION_{obj.pk}.pdf", hoja_pdf)
    return buf.getvalue()
