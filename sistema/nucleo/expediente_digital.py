"""Expediente digital organizado por etapas, hojas de identificación, formatos estándar y ZIP (HU-8.8 · Paso 21)."""
import io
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
        nom = (doc.nombre or "").lower()
        if "contrato" in nom:
            return "Contrato firmado"
        return "Formalización"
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
    """Carpetas del expediente que corresponden a su programa, numeradas en orden.

    Cada renglón es ``{"clave", "carpeta", "nombre"}``: ``clave`` es la etapa fija (``ETAPAS_EXPEDIENTE``) con la que
    se clasifica cada archivo; ``carpeta`` y ``nombre`` son los que se muestran y los del ZIP. PEG no tiene visita
    técnica ni polígono; «y Vale de Planta» solo va en los programas que entregan planta con Vale (PS y RHF salvo la
    Modalidad uno de Restauración Forestal Integral)."""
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
        # PEG no tiene visita técnica al predio (no usa polígono).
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
        # Solo el Guardabosque entrega reportes mensuales (ROP PEG 8.1.7 l).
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
        # Informe final: CC 7.2 y PSAHEM 8.1.7 fr. XVII (tipos_envio «informe_final» de datos/ejecucion.json).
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


def _etapa_de_comprobacion(comprobacion):
    """Carpeta de un envío de M4: el acuse de recibo del depósito va con los pagos; el aviso de caso fortuito, con las
    incidencias; reportes, informes, avisos de término, bitácoras y solicitudes de auditoría, con la ejecución."""
    if comprobacion.tipo == "acuse_deposito":
        return "06_Pagos_y_Planta"
    if comprobacion.tipo == "caso_fortuito":
        return "08_Seguimiento_y_Cierre"
    return "07_Ejecucion_y_Verificacion"


def _nombre_archivo_comprobacion(comprobacion):
    ext = Path(comprobacion.archivo.name).suffix.lower() or ".pdf"
    partes = [_slug_nombre_doc(comprobacion.nombre)]
    if comprobacion.periodo:
        partes.append(comprobacion.periodo)
    partes.append(comprobacion.expediente.folio)
    return "-".join(partes) + ext


def arbol_expediente(expediente, *, para_portal=False):
    """Construye el árbol por etapas de los acuses, documentos y envíos (M4) del expediente, solo con las carpetas
    que corresponden a su programa (``etapas_para_programa``)."""
    etapas = etapas_para_programa(expediente)
    grupos = {e["clave"]: {"carpeta": e["carpeta"], "nombre": e["nombre"], "elementos": []} for e in etapas}
    cl_prog = expediente.programa.clave

    def _grupo(clave):
        # Una etapa que el programa no tiene (p. ej., la visita técnica en PEG) no pierde lo que llegue a ella.
        return grupos.get(clave) or grupos["01_Recepcion"]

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
        _grupo(etapa)["elementos"].append({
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

    qs_docs = expediente.documentos.select_related("registrado_por", "unidad", "requisito", "expediente__ejercicio__programa").order_by("fecha_entrega", "id")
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
        _grupo(etapa)["elementos"].append({
            "clase": "documento",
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
            "tipo_visor": "",
            "casilla": casilla,
            "url_identificacion": url_id,
            "obj": d,
        })

    qs_comp = (expediente.comprobaciones.exclude(archivo="").select_related("enviada_por", "revision_unidad")
               .order_by("enviada_en", "id"))
    for c in qs_comp:
        url_ver = (
            reverse("ejecucion_portal:archivo", args=[expediente.folio, c.pk])
            if para_portal
            else reverse("ejecucion:archivo", args=[c.pk])
        )
        titulo = c.nombre + (f" · {c.periodo}" if c.periodo else "")
        _grupo(_etapa_de_comprobacion(c))["elementos"].append({
            "clase": "comprobacion",
            "id": c.pk,
            "folio": c.acuse.folio if c.acuse_id else "",
            "titulo": titulo,
            "tipo_etiqueta": "Envío de la persona beneficiaria",
            "fecha_local": timezone.localtime(c.enviada_en),
            "autor": str(c.enviada_por) if c.enviada_por_id else (c.persona_entrega or ""),
            "unidad": "",
            "url_ver": url_ver,
            "url_descarga": url_ver + "?descargar=1",
            "nombre_archivo": _nombre_archivo_comprobacion(c),
            "tipo_visor": "",
            "casilla": "",
            "url_identificacion": "",
            "obj": c,
        })

    if not para_portal:
        qs_verif = (expediente.verificaciones.exclude(archivo="")
                    .select_related("registrada_por", "unidad", "acuse")
                    .order_by("registrada_en", "id"))
        for v in qs_verif:
            url_ver = reverse("ejecucion:verificacion_archivo", args=[v.pk])
            ext = Path(v.archivo.name).suffix.lower() or ".pdf"
            nombre_arch = f"{_slug_nombre_doc(v.nombre_documento)}-{expediente.folio}{ext}"
            _grupo("07_Ejecucion_y_Verificacion")["elementos"].append({
                "clase": "verificacion",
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
                "tipo_visor": "pdf" if ext == ".pdf" else "",
                "casilla": "",
                "url_identificacion": "",
                "obj": v,
            })

    if not para_portal:
        url_sol = reverse("recepcion:solicitud_generada_pdf", args=[expediente.folio])
        grupos["01_Recepcion"]["elementos"].append({
            "clase": "solicitud_pdf",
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
                if el["clase"] == "solicitud_pdf":
                    from recepcion.solicitud_pdf import contexto_solicitud_pdf

                    html_sol = render_to_string(
                        "recepcion/pdf/solicitud_generada.html",
                        contexto_solicitud_pdf(expediente),
                    )
                    zf.writestr(f"{carpeta}/{idx:02d}_{el['nombre_archivo']}", _pdf(html_sol))
                    continue
                obj = el["obj"]
                if not obj or not obj.archivo:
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
