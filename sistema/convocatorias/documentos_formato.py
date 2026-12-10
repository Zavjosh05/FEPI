"""Evaluación de casillas de la sección IV de FO-PB-501-A, FO-PB-501-B y PEG según el perfil (Pasos 05 y 12)."""
from functools import lru_cache
import json

from django.conf import settings


@lru_cache(maxsize=1)
def tabla_formatos_documentos():
    ruta = settings.DATOS_DIR / "formatos_documentos.json"
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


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


def claves_sin_archivo_registro(clave_programa):
    """Conjunto de claves que no se piden como archivo en el registro (condiciones o etapas posteriores)."""
    clave = (clave_programa or "").upper()
    tabla = tabla_formatos_documentos()
    return set((tabla.get("requisitos_sin_archivo_registro") or {}).get(clave, []))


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
        elif raw.get("solo_representante") and not con_representante_legal:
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
