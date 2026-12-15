"""Contexto completo para el PDF del documento de solicitud de cada programa (datos del formulario y checklist).

Separa el documento de solicitud (todos los datos capturados en el registro y la lista de verificación de
documentos presentados) del acuse de recepción (constancia breve de cumplimiento documental y sello).
"""
from pathlib import Path

from django.utils import timezone

from convocatorias.documentos_formato import formato_de_programa, texto_requisito_para_persona, tipo_documento_generado
from nucleo.expediente_digital import casilla_de_requisito
from nucleo.models import TipoDocumento

from . import continuidad, formularios_dinamicos
from .models import EstadoRevision
from .servicios import revisiones_de_recepcion


class FormatoSolicitudNoDisponible(Exception):
    """El programa y su formato deben coincidir antes de entregar el PDF o incluirlo en el ZIP."""


PLANTILLAS_SOLICITUD = {
    "FO-PB-501-A": "recepcion/pdf/solicitud_501_a.html",
    "FO-PB-501-B": "recepcion/pdf/solicitud_501_b.html",
    "SOLICITUD-PEG": "recepcion/pdf/solicitud_peg.html",
}


def _mapa_catalogo(clave_cat):
    return {
        str(item["clave"]): item["etiqueta"]
        for item in (formularios_dinamicos.catalogos_generales().get(clave_cat) or [])
        if isinstance(item, dict) and "clave" in item
    }


def _etiqueta_opcion(campo, valor):
    if valor is None or valor == "":
        return ""
    if isinstance(valor, bool):
        return "Sí" if valor else "No"
    if campo and campo.get("tipo") == "boolean":
        return "Sí" if str(valor).lower() in ("true", "1", "on", "si", "sí") else "No"
    if campo and campo.get("opciones"):
        mapa = {str(k): str(v) for k, v in campo["opciones"]}
        if str(valor) in mapa:
            return mapa[str(valor)]
    return str(valor)


def _nombre_archivo_doc(doc):
    if doc is None:
        return ""
    if doc.nombre and " · " in doc.nombre:
        return doc.nombre.split(" · ", 1)[1].strip()
    if doc.archivo:
        return Path(doc.archivo.name).name
    return doc.nombre or ""


def _filas_f502(f502):
    """Devuelve ``(datos_personales, domicilio)`` con todas las entradas capturadas de FO-PB-502."""
    if not isinstance(f502, dict):
        return [], []
    sexos = _mapa_catalogo("sexos")
    entidades = _mapa_catalogo("entidades_federativas")
    estados_civiles = _mapa_catalogo("estados_civiles")
    grados = _mapa_catalogo("grados_estudio")
    tipos_id = _mapa_catalogo("tipos_identificacion")

    def _val(k, mapa=None):
        v = f502.get(k)
        if v is None or v == "":
            return ""
        if isinstance(v, bool):
            return "Sí" if v else "No"
        s = str(v).strip()
        if mapa and s in mapa:
            return mapa[s]
        return s

    personales_spec = [
        ("Nombre(s)", _val("nombres")),
        ("Primer apellido", _val("primer_apellido")),
        ("Segundo apellido", _val("segundo_apellido")),
        ("Fecha de nacimiento", _val("fecha_nacimiento")),
        ("Sexo", _val("sexo", sexos)),
        ("Entidad de nacimiento", _val("entidad_nacimiento", entidades)),
        ("Nacionalidad", _val("nacionalidad")),
        ("Estado civil", _val("estado_civil", estados_civiles)),
        ("Grado de estudios", _val("grado_estudios", grados)),
        ("Tipo de identificación", _val("tipo_identificacion", tipos_id)),
        ("Folio de identificación", _val("folio_identificacion")),
        ("Teléfono fijo", _val("telefono_fijo")),
        ("Teléfono celular", _val("telefono_celular")),
        ("Correo electrónico", _val("correo")),
        ("Red social", _val("red_social")),
        ("Aviso de privacidad aceptado", "Sí" if f502.get("aviso_privacidad_aceptado") else ""),
    ]
    personales = [(k, v) for k, v in personales_spec if v]

    tiene_dom = any(
        (f502.get(k) or "").strip()
        for k in ("dom_calle", "dom_num_ext", "dom_colonia", "dom_cp", "dom_localidad", "dom_municipio")
    )
    domicilio = []
    if tiene_dom:
        dom_spec = [
            ("Calle", _val("dom_calle")),
            ("Número exterior", _val("dom_num_ext")),
            ("Número interior", _val("dom_num_int") or "S/N"),
            ("Entre calle", _val("dom_entre_calle")),
            ("Y calle", _val("dom_y_calle")),
            ("Referencia", _val("dom_referencia")),
            ("Colonia", _val("dom_colonia")),
            ("Código postal", _val("dom_cp")),
            ("Localidad", _val("dom_localidad")),
            ("Municipio", _val("dom_municipio")),
            ("Entidad federativa", _val("dom_entidad")),
        ]
        domicilio = [(k, v) for k, v in dom_spec if v]
    return personales, domicilio


def _filas_dinamicas(exp, cfg, datos):
    """Traduce ``predio_extra`` y ``programa_extra`` a etiquetas en español usando ``formularios_programas.json``."""
    predio_extra = dict(datos.get("predio_extra") or {})
    programa_extra = dict(datos.get("programa_extra") or {})

    def_predio = {c["clave"]: c for c in (cfg.get("campos_predio") or [])}
    filas_predio = []
    vistos_predio = set()
    for c in cfg.get("campos_predio") or []:
        k = c["clave"]
        if k in predio_extra and predio_extra[k] not in ("", None):
            filas_predio.append((c["etiqueta"], _etiqueta_opcion(c, predio_extra[k])))
            vistos_predio.add(k)
    etiquetas_extra = {
        "folios_refrendo_anteriores": "Folio(s) de refrendo anterior(es)",
    }
    for k, v in predio_extra.items():
        if k not in vistos_predio and v not in ("", None):
            etiq = etiquetas_extra.get(k) or def_predio.get(k, {}).get("etiqueta") or k.replace("_", " ").capitalize()
            filas_predio.append((etiq, _etiqueta_opcion(def_predio.get(k), v)))

    secciones_prog = []
    prestador = []
    vistos_prog = set()
    for sec in cfg.get("secciones") or []:
        filas = []
        for c in sec.get("campos") or []:
            k = c["clave"]
            if k not in programa_extra:
                continue
            val = programa_extra[k]
            if c.get("tipo") == "tecnico_rfn" and programa_extra.get("psf_nombre"):
                # El id del selector es interno. La solicitud lleva los datos y el RFN capturados.
                vistos_prog.add(k)
            elif c.get("tipo") == "boolean":
                filas.append((c["etiqueta"], "Sí" if val else "No"))
                vistos_prog.add(k)
            elif val not in ("", None):
                destino = prestador if c.get("solo_modalidades_rfn") else filas
                destino.append((c["etiqueta"], _etiqueta_opcion(c, val)))
                vistos_prog.add(k)
        if filas:
            # El encabezado III de MFS ya se imprime aunque no haya datos adicionales en FSC.
            titulo = "" if cfg.get("formato") == "FO-PB-501-B" else sec.get("titulo") or "Datos del programa"
            secciones_prog.append({"titulo": titulo, "filas": filas})

    if programa_extra.get("psf_rfn") and "psf_rfn" not in vistos_prog:
        prestador.append(("Registro Forestal Nacional", programa_extra["psf_rfn"]))
        vistos_prog.add("psf_rfn")
    if prestador:
        secciones_prog.append({"titulo": "Prestador de Servicios Forestales propuesto", "filas": prestador})

    restantes = []
    for k, v in programa_extra.items():
        if k not in vistos_prog and v not in ("", None):
            restantes.append((k.replace("_", " ").capitalize(), _etiqueta_opcion(None, v)))
    if restantes:
        secciones_prog.append({"titulo": "Otros datos capturados del programa", "filas": restantes})

    auto_peg = datos.get("peg_criterios_automaticos")
    if isinstance(auto_peg, dict) and auto_peg:
        filas_auto = []
        if "es_mujer" in auto_peg:
            filas_auto.append(("8.1.2 g) Mujer (cálculo automático)", "Sí" if auto_peg.get("es_mujer") else "No"))
        if "es_joven" in auto_peg:
            edad = auto_peg.get("edad")
            et = ("Sí" if auto_peg.get("es_joven") else "No") + (f" ({edad} años)" if edad is not None else "")
            filas_auto.append(("8.1.2 i) Joven de 18 a 29 años (cálculo automático)", et))
        if filas_auto:
            secciones_prog.append({"titulo": "Criterios calculados automáticamente (PEG)", "filas": filas_auto})

    return filas_predio, secciones_prog


def _checklist_documentos(exp):
    """Lista completa de verificación de todos los documentos aplicables y archivos subidos del expediente."""
    clave_prog = exp.ejercicio.programa.clave
    filas = []
    revisiones = (
        revisiones_de_recepcion(exp).select_related("requisito", "documento")
        .exclude(estado=EstadoRevision.NO_APLICA)
        .order_by("requisito__orden", "requisito__clave")
    )
    archivos_subidos = 0
    marcados = 0
    for r in revisiones:
        _, casilla = casilla_de_requisito(clave_prog, r.requisito.clave)
        es_gen = bool(tipo_documento_generado(clave_prog, r.requisito.clave))
        entregado = r.estado == EstadoRevision.ENTREGADO
        if entregado:
            marcados += 1
        nombre_arch = _nombre_archivo_doc(r.documento) if r.documento_id else ""
        if nombre_arch:
            archivos_subidos += 1
            soporte = f"Archivo subido: {nombre_arch}"
        elif r.en_archivo_probosque:
            soporte = "Ya obra en archivo de PROBOSQUE"
        elif es_gen:
            soporte = "Generado por el sistema"
        elif entregado:
            soporte = "Acreditado en ventanilla"
        else:
            soporte = r.observaciones or "Pendiente / sin archivo"
        if r.fecha_documento:
            soporte += f" (fecha doc.: {r.fecha_documento:%d/%m/%Y})"
        filas.append({
            "marcado": entregado,
            "casilla": casilla,
            "clave": r.requisito.clave,
            "obligatorio": not r.requisito.es_condicional,
            "descripcion": texto_requisito_para_persona(r.requisito, exp.tipo_persona),
            "estado": r.get_estado_display(),
            "soporte": soporte,
        })

    # Incluir terreno declarado / polígono adjuntado fuera de las filas de requisitos (p. ej. PS o sección Documentos).
    terrenos = exp.documentos.filter(tipo=TipoDocumento.POLIGONO).order_by("fecha_entrega", "id")
    for t in terrenos:
        nombre_arch = _nombre_archivo_doc(t)
        archivos_subidos += 1
        marcados += 1
        filas.append({
            "marcado": True,
            "casilla": "",
            "clave": "TERRENO",
            "obligatorio": False,
            "descripcion": "Polígono / croquis del terreno declarado",
            "estado": "Entregado",
            "soporte": f"Archivo subido: {nombre_arch}" if nombre_arch else t.nombre,
        })

    # Las casillas del formato conservan sus incisos y el orden del catálogo.
    # Al final quedan los requisitos complementarios y el terreno declarado.
    _, formato = formato_de_programa(clave_prog)
    orden = {c.get("etiqueta") or c["numero"]: i for i, c in enumerate(formato["casillas"])}
    filas.sort(key=lambda fila: orden.get(fila["casilla"], len(orden)))
    return {
        "filas": filas,
        "marcados": marcados,
        "total": len(filas),
        "archivos_subidos": archivos_subidos,
    }


def contexto_solicitud_pdf(exp, *, solo_declaratoria=False):
    """Arma el contexto completo para ``recepcion/pdf/solicitud_generada.html``."""
    cfg = formularios_dinamicos.config_programa(exp.ejercicio)
    datos = exp.datos_solicitud or {}
    # Los folios antiguos pueden no guardar la clave. Evitar que el valor por
    # omisión de un programa sin correspondencia produzca una solicitud A.
    clave = exp.ejercicio.programa.clave
    esperado, formato = formato_de_programa(clave)
    formato_clave = datos.get("formato") or cfg.get("formato")
    if (clave not in formato["programas"] or formato_clave != esperado
            or formato_clave not in PLANTILLAS_SOLICITUD):
        raise FormatoSolicitudNoDisponible(
            "No se pudo emitir la solicitud. Solicite a la administración revisar el formato del programa y ejercicio."
        )
    nombre_formato = datos.get("declaratoria_version") or cfg.get("nombre_formato") or formato_clave

    if solo_declaratoria:
        titulo_doc = cfg.get("declaratoria_titulo") or "Declaratoria bajo protesta de decir verdad y de no litigio"
    else:
        titulo_doc = f"Solicitud Única · {exp.ejercicio.programa.nombre}"

    # Calidad jurídica y grupos prioritarios traducidos
    calidades = _mapa_catalogo("calidades_juridicas")
    cal_clave = (datos.get("calidad_juridica") or "").strip()
    calidad_texto = calidades.get(cal_clave, cal_clave)
    if cal_clave == "otro" and (datos.get("calidad_juridica_otro") or "").strip():
        calidad_texto = f"{calidad_texto}: {datos['calidad_juridica_otro'].strip()}"

    grupos_cat = {g["clave"]: g["etiqueta"] for g in formularios_dinamicos.grupos_prioritarios_para(exp.ejercicio)}
    raw_grupos = datos.get("grupos_prioritarios") or (
        [datos["grupo_prioritario"]] if datos.get("grupo_prioritario") else []
    )
    grupos_etiquetas = [grupos_cat.get(g, g) for g in raw_grupos if g]

    # Comisariado y segunda beneficiaria
    com = datos.get("comisariado") or {}
    comisariado_filas = []
    for cargo, etiqueta in (("presidente", "Presidente(a)"), ("secretario", "Secretario(a)"), ("tesorero", "Tesorero(a)")):
        partes = [
            (com.get(f"{cargo}_nombre") or "").strip(),
            (com.get(f"{cargo}_primer_apellido") or "").strip(),
            (com.get(f"{cargo}_segundo_apellido") or "").strip(),
        ]
        nombre_c = " ".join(p for p in partes if p)
        curp_c = (com.get(f"{cargo}_curp") or "").strip()
        if nombre_c or curp_c:
            comisariado_filas.append({"cargo": etiqueta, "nombre": nombre_c or "—", "curp": curp_c})

    seg = datos.get("segunda_beneficiaria") or {}
    seg_partes = [
        (seg.get("nombre") or "").strip(),
        (seg.get("primer_apellido") or "").strip(),
        (seg.get("segundo_apellido") or "").strip(),
    ]
    segunda_nombre = " ".join(p for p in seg_partes if p)
    segunda_info = None
    if segunda_nombre or (seg.get("curp") or "").strip():
        cargos_map = {"presidente": "Presidente(a)", "secretario": "Secretario(a)", "tesorero": "Tesorero(a)"}
        segunda_info = {
            "nombre": segunda_nombre or "—",
            "curp": (seg.get("curp") or "").strip(),
            "cargo": cargos_map.get(seg.get("cargo_comisariado") or "", seg.get("cargo_comisariado") or ""),
        }

    f502_personales, f502_domicilio = _filas_f502(datos.get("fo_pb_502"))
    filas_predio_extra, secciones_programa = _filas_dinamicas(exp, cfg, datos)
    checklist = _checklist_documentos(exp)

    declaratoria_texto = (datos.get("declaratoria_texto") or "").strip() or (cfg.get("declaratoria_texto") or "").strip()
    declaratoria_titulo = cfg.get("declaratoria_titulo") or "Declaratoria bajo protesta de decir verdad y de no litigio"

    return {
        "exp": exp,
        "cfg": cfg,
        "formato_clave": formato_clave,
        "plantilla_solicitud": PLANTILLAS_SOLICITUD[formato_clave],
        "nombre_formato": nombre_formato,
        "titulo_doc": titulo_doc,
        "solo_declaratoria": solo_declaratoria,
        "texto_refrendo": continuidad.texto_antecedente(exp),
        "antecedente": datos.get("antecedente"),
        "reingreso": datos.get("reingreso"),
        "segunda_solicitud": datos.get("segunda_solicitud"),
        "calidad_juridica_texto": calidad_texto,
        "grupos_etiquetas": grupos_etiquetas,
        "representante_curp": (datos.get("representante_curp") or "").strip(),
        "comisariado_filas": comisariado_filas,
        "segunda_info": segunda_info,
        "f502_personales": f502_personales,
        "f502_domicilio": f502_domicilio,
        "filas_predio_extra": filas_predio_extra,
        "secciones_programa": secciones_programa,
        "checklist": checklist,
        "declaratoria_aceptada": bool(datos.get("declaratoria_aceptada")),
        "declaratoria_titulo": declaratoria_titulo,
        "declaratoria_texto": declaratoria_texto,
        "fecha_local": timezone.localtime(exp.fecha_recepcion),
    }
