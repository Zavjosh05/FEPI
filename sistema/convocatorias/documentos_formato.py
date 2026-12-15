"""Evaluación de casillas de la sección IV de FO-PB-501-A, FO-PB-501-B y PEG según el perfil (Pasos 05 y 12)."""
from functools import lru_cache
import json

from django.conf import settings


@lru_cache(maxsize=1)
def tabla_formatos_documentos():
    ruta = settings.DATOS_DIR / "formatos_documentos.json"
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def textos_requisitos_por_persona():
    """Carga ``datos/textos_requisitos_persona.json`` (A-08)."""
    ruta = settings.DATOS_DIR / "textos_requisitos_persona.json"
    if not ruta.exists():
        return {}
    with open(ruta, encoding="utf-8") as f:
        return (json.load(f) or {}).get("requisitos") or {}


def normalizar_tipo_persona_clave(tipo_persona):
    tp = (getattr(tipo_persona, "clave", tipo_persona) or "fisica").lower()
    if "nucleo" in tp or "ejido" in tp or "comunidad" in tp:
        return "nucleo_agrario"
    if "juridic" in tp or "moral" in tp or "sociedad" in tp or "institucion" in tp or "dependencia" in tp:
        return "juridica_colectiva"
    return "fisica"


def _texto_por_persona(entrada, tipo_persona):
    """El texto del perfil exacto (institución, dependencia) o, si no lo hay, el de su grupo."""
    por = entrada.get("por_persona") or {}
    exacta = str(getattr(tipo_persona, "clave", tipo_persona) or "").lower()
    return por[exacta] if exacta in por else por.get(normalizar_tipo_persona_clave(tipo_persona))


def texto_requisito_para_persona(requisito_o_clave, tipo_persona, texto_default=""):
    """Devuelve el texto del requisito redactado para el tipo de persona o el texto de las Reglas si no hay propio (A-08)."""
    clave = getattr(requisito_o_clave, "clave", requisito_o_clave) or ""
    fallback = texto_default or getattr(requisito_o_clave, "texto", "") or ""
    entrada = textos_requisitos_por_persona().get(clave)
    if not entrada:
        return fallback
    return _texto_por_persona(entrada, tipo_persona) or fallback


def texto_casilla_para_persona(claves_requisitos, tipo_persona):
    """Combina los textos por persona de los requisitos de una casilla (para ficha pública y PDF informativo, A-08)."""
    tp_norm = normalizar_tipo_persona_clave(tipo_persona)
    tabla = textos_requisitos_por_persona()
    textos = []
    for rk in claves_requisitos or []:
        entrada = tabla.get(rk)
        if not entrada:
            continue
        t = _texto_por_persona(entrada, tipo_persona)
        if t and t not in textos:
            textos.append(t)
    # Si la casilla agrupa un requisito exclusivo de núcleo agrario (p. ej. CC-REQ-09) y uno de físicas/jurídicas
    # (CC-REQ-10), preferimos el primero específico del perfil para no duplicar textos.
    if tp_norm == "nucleo_agrario" and len(textos) > 1:
        return textos[0]
    return " ".join(textos)


def formato_de_programa(clave_programa):
    clave = (clave_programa or "").upper()
    tabla = tabla_formatos_documentos()
    for nombre_fmt, cfg in tabla.get("formatos", {}).items():
        if clave in cfg.get("programas", []):
            return nombre_fmt, cfg
    return "FO-PB-501-A", tabla["formatos"]["FO-PB-501-A"]


def claves_generadas_sistema(clave_programa):
    """Conjunto de claves de requisito que genera automáticamente el sistema (FO-PB-501, FO-PB-502, declaratoria)."""
    clave = (clave_programa or "").upper()
    tabla = tabla_formatos_documentos()
    res = set()
    for g in tabla.get("documentos_generados_sistema", []):
        res.update((g.get("requisitos") or {}).get(clave, []))
    return res


def tipo_documento_generado(clave_programa, clave_requisito):
    """Si ``clave_requisito`` lo genera el sistema, devuelve su clave (``FO-PB-501``, ``FO-PB-502`` o ``DECLARATORIA``); si no, ``None``."""
    clave = (clave_programa or "").upper()
    tabla = tabla_formatos_documentos()
    for g in tabla.get("documentos_generados_sistema", []):
        if clave_requisito in ((g.get("requisitos") or {}).get(clave) or []):
            return g.get("clave")
    return None


def claves_sin_archivo_registro(clave_programa):
    """Condiciones que sí se acreditan en ventanilla aunque no requieran adjunto."""
    clave = (clave_programa or "").upper()
    tabla = tabla_formatos_documentos()
    return set((tabla.get("requisitos_sin_archivo_registro") or {}).get(clave, []))


def claves_diferidas_registro(clave_programa):
    """Documentos de formalización que la ventanilla no recibe ni da por acreditados."""
    por_programa = tabla_formatos_documentos().get("requisitos_de_formalizacion", {})
    return set(por_programa.get(clave_programa.upper(), []))


def grupo_concepto_mfs(modalidad_clave_o_nombre):
    texto = (modalidad_clave_o_nombre or "").lower()
    if not texto:
        return "etf"
    if "servicios_ecosistemicos" in texto or "ecosistémico" in texto or "ecosistemico" in texto:
        return "servicios_ecosistemicos"
    if "mantenimiento" in texto and "cadena" in texto:
        return "mantenimiento_cadena"
    if "mantenimiento" in texto and ("fsc" in texto or "grupal" in texto or "certificaci" in texto):
        return "mantenimiento_fsc_grupal"
    if "cadena" in texto and "custodia" in texto:
        return "cadena_custodia"
    if "fsc" in texto or "certificaci" in texto:
        return "fsc_grupal"
    return "etf"


def evaluar_casillas_formato(
    clave_programa,
    *,
    tipo_persona="fisica",
    con_representante_legal=False,
    modalidad="",
    es_refrendo=False,
):
    """Devuelve ``(nombre_formato, titulo_formato, casillas_evaluadas, generados_sistema)``.

    Cada casilla conserva su número e inciso original del formato oficial y trae ``activa`` (bool) y
    ``razon_desactivada`` (str) cuando no aplica al perfil elegido. Las casillas marcadas como
    ``generado_sistema`` se muestran en la lista separada de documentos generados por el sistema.
    """
    clave = (clave_programa or "").upper()
    nombre_fmt, cfg = formato_de_programa(clave)
    tabla = tabla_formatos_documentos()
    tp = (getattr(tipo_persona, "clave", tipo_persona) or "fisica").lower()
    if "nucleo" in tp or "ejido" in tp or "comunidad" in tp:
        tp_norm = "nucleo_agrario"
    elif "juridic" in tp or "moral" in tp or "sociedad" in tp or "institucion" in tp or "dependencia" in tp:
        tp_norm = "juridica_colectiva"
    else:
        tp_norm = "fisica"

    mod_txt = ""
    if modalidad:
        mod_txt = f"{getattr(modalidad, 'clave', '')} {getattr(modalidad, 'nombre', modalidad)}".strip()
    grupo_mfs = grupo_concepto_mfs(mod_txt) if clave == "MFS" else ""

    casillas = []
    for raw in cfg.get("casillas", []):
        if raw.get("generado_sistema"):
            continue
        activa = True
        razon = ""
        progs_casilla = raw.get("programas")
        if progs_casilla and clave not in progs_casilla:
            activa = False
            razon = raw.get("razon_inactiva") or f"No aplica para {clave}"
        elif tp in raw.get("excepto", []):
            activa = False
            razon = raw.get("razon_excepto") or raw.get("razon_inactiva") or "No aplica para este tipo de persona"
        elif raw.get("solo_representante") and not con_representante_legal and tp not in raw.get("siempre_para", []):
            activa = False
            razon = raw.get("razon_inactiva") or "Solo cuando se solicita mediante representante legal"
        elif raw.get("solo_refrendo") and not es_refrendo:
            activa = False
            razon = raw.get("razon_inactiva") or "Solo aplica en refrendo o ratificación"
        else:
            tipos = raw.get("tipos_persona") or ["todos"]
            if "todos" not in tipos and tp_norm not in tipos:
                activa = False
                razon = raw.get("razon_inactiva") or "No aplica para este tipo de persona"
            elif raw.get("concepto_grupo") and grupo_mfs and raw["concepto_grupo"] != grupo_mfs:
                activa = False
                razon = raw.get("razon_inactiva") or "No aplica para el concepto seleccionado"

        casillas.append({
            "numero": raw["numero"],
            "etiqueta": raw.get("etiqueta") or raw["numero"],
            "titulo": raw["titulo"],
            "opcional": bool(raw.get("opcional")),
            "es_poligono": bool(raw.get("es_poligono")),
            "es_documento_legal": bool(raw.get("es_documento_legal")),
            "activa": activa,
            "razon_desactivada": razon,
            "requisitos": (raw.get("requisitos") or {}).get(clave, []),
        })

    generados = []
    for g in tabla.get("documentos_generados_sistema", []):
        if clave not in g.get("programas", []):
            continue
        nombre_doc = (g.get("nombres_por_programa") or {}).get(clave) or g["nombre"]
        generados.append({
            **g,
            "nombre": nombre_doc,
            "claves_requisito": list((g.get("requisitos") or {}).get(clave, [])),
        })
    return nombre_fmt, cfg.get("nombre", nombre_fmt), casillas, generados


def clasificar_requisitos_registro(
    clave_programa,
    *,
    tipo_persona="fisica",
    con_representante_legal=False,
    modalidad="",
    es_refrendo=False,
):
    """Clasifica las claves de requisito para la validación del servidor en el registro (Paso 12)."""
    _, _, casillas, _ = evaluar_casillas_formato(
        clave_programa,
        tipo_persona=tipo_persona,
        con_representante_legal=con_representante_legal,
        modalidad=modalidad,
        es_refrendo=es_refrendo,
    )
    activos = set()
    opcionales = set()
    desactivados = set()
    for c in casillas:
        if c["activa"]:
            activos.update(c["requisitos"])
            if c["opcional"]:
                opcionales.update(c["requisitos"])
        else:
            desactivados.update(c["requisitos"])
    # Si un requisito figura en una casilla activa y otra inactiva, prevalece la activa.
    desactivados -= activos
    return {
        "generados_sistema": claves_generadas_sistema(clave_programa),
        "sin_archivo": claves_sin_archivo_registro(clave_programa),
        "activos": activos,
        "opcionales": opcionales,
        "desactivados": desactivados,
    }
