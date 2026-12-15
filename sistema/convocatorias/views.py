"""Vistas públicas de convocatorias vigentes (HU-8.1, Paso 05). Accesibles sin iniciar sesión y sin JS."""
import json

from django.conf import settings
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from django.utils import timezone

from nucleo import acuses
from nucleo.catalogos import leer_json
from nucleo.models import Municipio, TipoUnidad, Unidad
from recepcion import formularios_dinamicos

from . import demo as conv_demo, documentos_formato
from .models import Convocatoria, EstadoConvocatoria

FORMATOS_SOLICITUD_INFORMATIVA = ("FO-PB-501-A", "FO-PB-501-B")
LEYENDA_SOLICITUD_UNICA_INFORMATIVA = (
    "Solo informativo. Este formato no se llena ni se entrega: la Delegación Regional Forestal "
    "captura estos datos en el sistema al recibir su solicitud. Úselo para saber qué datos y documentos llevar."
)


def _listado_incumplidos_url():
    ruta = settings.DATOS_DIR / "convocatorias_2026.json"
    if ruta.exists():
        with open(ruta, encoding="utf-8") as f:
            return json.load(f).get("listado_incumplidos_url", "")
    return ""


def _asegurar_convocatorias():
    if not Convocatoria.objects.exists():
        conv_demo.cargar_convocatorias_demo()


def _delegaciones_con_buscador(municipio_q=""):
    q = (municipio_q or "").strip()
    delegaciones = list(
        Unidad.objects.filter(tipo=TipoUnidad.DELEGACION, activa=True)
        .prefetch_related("municipios")
        .order_by("nombre")
    )
    resultado_municipio = None
    if q:
        resultado_municipio = (
            Municipio.objects.select_related("delegacion")
            .filter(nombre__icontains=q)
            .order_by("nombre")[:10]
        )
    return delegaciones, list(resultado_municipio) if resultado_municipio is not None else []


def portada_convocatorias(request):
    """Página pública principal (/ y /convocatorias/): convocatorias vigentes resaltadas arriba."""
    _asegurar_convocatorias()
    hoy = timezone.localdate()
    visibles = list(
        Convocatoria.objects.filter(
            estado__in=(EstadoConvocatoria.PUBLICADA, EstadoConvocatoria.CERRADA, EstadoConvocatoria.RESULTADOS),
            programa__activo=True,
        )
        .select_related("programa", "ejercicio")
        .prefetch_related("documentos", "programa__nombres_historicos")
        .order_by("-anio", "programa__clave")
    )
    anio_vigente = max((c.anio for c in visibles), default=hoy.year)
    tarjetas = []
    for c in visibles:
        if c.anio != anio_vigente:
            continue
        tarjetas.append({
            "convocatoria": c,
            "estado": c.estado_publico(hoy),
            "historicos": list(c.programa.nombres_historicos.all()),
        })
    municipio_q = request.GET.get("municipio", "").strip()
    delegaciones, coincidencias_mun = _delegaciones_con_buscador(municipio_q)

    return render(request, "convocatorias/publicas/lista.html", {
        "anio_vigente": anio_vigente,
        "tarjetas": tarjetas,
        "hoy": hoy,
        "delegaciones": delegaciones,
        "municipio_q": municipio_q,
        "coincidencias_mun": coincidencias_mun,
        "listado_incumplidos_url": _listado_incumplidos_url(),
    })


def solicitud_unica_informativa_pdf(request, clave):
    """Genera el PDF en blanco (solo informativo) de FO-PB-501-A o FO-PB-501-B sin requerir sesión (T-04)."""
    _asegurar_convocatorias()
    qs = (
        Convocatoria.objects.filter(
            programa__clave__iexact=clave,
            programa__activo=True,
            estado__in=(EstadoConvocatoria.PUBLICADA, EstadoConvocatoria.CERRADA, EstadoConvocatoria.RESULTADOS),
        )
        .select_related("programa", "ejercicio")
    )
    conv = qs.order_by("-anio").first()
    if conv is None:
        raise Http404("Convocatoria no encontrada.")

    clave_prog = conv.programa.clave.upper()
    fmt_clave, cfg_fmt = documentos_formato.formato_de_programa(clave_prog)
    if fmt_clave not in FORMATOS_SOLICITUD_INFORMATIVA:
        raise Http404("Este programa no utiliza el formato Solicitud Única FO-PB-501-A o FO-PB-501-B.")

    cfg_prog = formularios_dinamicos.config_programa(clave_prog)
    catalogos = formularios_dinamicos.catalogos_generales()
    grupos = catalogos.get(cfg_prog.get("catalogo_grupos", "grupos_prioritarios"), [])
    calidades = catalogos.get("calidades_juridicas", [])

    modalidades = []
    if conv.ejercicio_id:
        modalidades = list(conv.ejercicio.modalidades.filter(vigente=True).order_by("id"))

    perfil_pdf = request.GET.get("perfil", "").strip()
    if perfil_pdf not in perfiles_de(conv):
        perfil_pdf = ""

    # Casillas de la sección IV de datos/formatos_documentos.json que corresponden a este programa
    casillas_formato = []
    for raw in cfg_fmt.get("casillas", []):
        progs_casilla = raw.get("programas")
        if progs_casilla and clave_prog not in progs_casilla:
            continue
        tipos = raw.get("tipos_persona") or ["todos"]
        if raw.get("generado_sistema"):
            alcance = "Generado por el sistema al registrar"
        elif raw.get("solo_representante"):
            alcance = "Solo si solicita mediante representante legal"
        elif raw.get("solo_refrendo"):
            alcance = "Solo en refrendo o mantenimiento"
        elif "todos" in tipos:
            alcance = "Opcional" if raw.get("opcional") else "Todos los perfiles"
        else:
            etiquetas_tp = {
                "fisica": "Persona física",
                "nucleo_agrario": "Núcleo agrario",
                "juridica_colectiva": "Persona jurídico colectiva",
            }
            alcance = ", ".join(etiquetas_tp.get(t, t) for t in tipos)
        claves_req = (raw.get("requisitos") or {}).get(clave_prog, [])
        detalle_persona = ""
        if perfil_pdf:
            detalle_persona = documentos_formato.texto_casilla_para_persona(claves_req, perfil_pdf)
        else:
            detalles_distintos = []
            for p_cl in PERFILES_FICHA:
                txt_p = documentos_formato.texto_casilla_para_persona(claves_req, p_cl)
                if txt_p and txt_p not in detalles_distintos:
                    detalles_distintos.append(txt_p)
            if detalles_distintos:
                detalle_persona = " ".join(detalles_distintos)
        casillas_formato.append({
            "numero": raw["numero"],
            "titulo": raw["titulo"],
            "detalle_persona": detalle_persona,
            "alcance": alcance,
            "generado_sistema": bool(raw.get("generado_sistema")),
        })

    secciones_especificas = []
    for sec in cfg_prog.get("secciones", []):
        campos_limpios = [
            c for c in sec.get("campos", [])
            if c.get("tipo") != "tecnico_rfn"
        ]
        secciones_especificas.append({
            "titulo": sec.get("titulo", ""),
            "descripcion": sec.get("descripcion", ""),
            "campos": campos_limpios,
        })

    html = render_to_string("convocatorias/pdf/solicitud_unica_informativa.html", {
        "titulo_doc": f"Solicitud Única · {fmt_clave}",
        "clave_formato": fmt_clave,
        "version_sistema": True,
        "unidad_emisora": f"{conv.programa.clave} · {conv.programa.nombre} ({conv.anio})",
        "pie_pagina": f"Solo informativo · {fmt_clave} ({conv.programa.clave} {conv.anio})",
        "convocatoria": conv,
        "programa": conv.programa,
        "anio": conv.anio,
        "formato_clave": fmt_clave,
        "formato_titulo": cfg_fmt.get("nombre", fmt_clave),
        "leyenda_informativa": LEYENDA_SOLICITUD_UNICA_INFORMATIVA,
        "cfg_prog": cfg_prog,
        "grupos_prioritarios": grupos,
        "calidades_juridicas": calidades,
        "campos_predio": cfg_prog.get("campos_predio", []),
        "modalidades": modalidades,
        "secciones_especificas": secciones_especificas,
        "casillas_formato": casillas_formato,
    })
    pdf = acuses._pdf(html)
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="Solicitud_Unica_{fmt_clave}_{clave_prog}_informativo.pdf"'
    return resp


PERFILES_FICHA = ("fisica", "nucleo_agrario", "juridica_colectiva")
NOMBRES_PERFIL = {
    "fisica": "Persona física", "nucleo_agrario": "Núcleo agrario (ejido o comunidad)",
    "juridica_colectiva": "Persona jurídico colectiva (sociedad)",
    "institucion_educativa_o_osc": "Institución educativa u organización sin fines de lucro",
    "dependencia_publica": "Dependencia pública propietaria del predio",
}


def perfiles_de(convocatoria):
    """Los perfiles de la ficha: los tres generales y los institucionales que admiten las reglas del programa (U08).

    Con ejercicio, solo los tipos de persona que el programa admite: PEG solo recibe solicitudes de núcleos agrarios
    (la persona Guardabosque no es un perfil de la ficha: la designa el núcleo)."""
    propios = set()
    if convocatoria.ejercicio_id:
        propios = set(convocatoria.ejercicio.tipos_persona.filter(vigente=True).values_list("clave", flat=True))
    perfiles = tuple(c for c in NOMBRES_PERFIL if c in PERFILES_FICHA or c in propios)
    if propios:
        perfiles = tuple(c for c in perfiles if c in propios) or perfiles
    return perfiles


# MFS: conceptos de apoyo con documentos propios en la Solicitud Única FO-PB-501-B (casillas 8 a 13). El valor se
# evalúa con ``documentos_formato.grupo_concepto_mfs``; sin concepto se muestran los de los Estudios Técnicos Forestales.
CONCEPTOS_FICHA_MFS = (
    ("etf", "Estudios Técnicos Forestales (ETF 1 a 10)"),
    ("fsc_certificacion_manejo_grupal", "FSC 11. Certificación de manejo forestal grupal"),
    ("fsc_certificacion_cadena_custodia", "FSC 12. Certificación de cadena de custodia"),
    ("fsc_mantenimiento_manejo_grupal", "FSC 13. Mantenimiento de la certificación de manejo grupal"),
    ("fsc_mantenimiento_cadena_custodia", "FSC 14. Mantenimiento de la certificación de cadena de custodia"),
    ("fsc_declaracion_servicios_ecosistemicos", "FSC 15. Declaración de servicios ecosistémicos"),
)


def _casillas_de_otro_programa(clave_programa):
    """Números de las casillas del formato que pertenecen solo a otros programas (``programas`` en la casilla)."""
    _, cfg = documentos_formato.formato_de_programa(clave_programa)
    clave = (clave_programa or "").upper()
    return {raw["numero"] for raw in cfg.get("casillas", [])
            if raw.get("programas") and clave not in raw["programas"]}

_APARTADOS_CRITERIOS_MFS = {
    "todos": "Criterios generales",
    "etf": "Estudios Técnicos Forestales (ETF)",
    "fsc_certificacion_manejo_grupal": "Certificación FSC · Manejo forestal grupal",
    "fsc_certificacion_cadena_custodia": "Certificación FSC · Cadena de custodia",
    "fsc_mantenimiento_manejo_grupal": "Mantenimiento FSC · Manejo forestal grupal",
    "fsc_mantenimiento_cadena_custodia": "Mantenimiento FSC · Cadena de custodia",
    "fsc_declaracion_servicios_ecosistemicos": "Declaración de servicios ecosistémicos (FSC)",
}
_PROGRAMAS_DESEMPATE_FECHA = {"CC", "PS", "RHF"}


def _formatear_puntaje_criterio(criterio):
    """Convierte el campo ``puntaje`` de reglas/<CLAVE>.json a texto legible."""
    p = criterio.get("puntaje")
    if p is None:
        return ""
    if isinstance(p, dict):
        partes = []
        if "si" in p:
            partes.append(f"Sí: {p['si']} pts")
        if "no" in p:
            partes.append(f"No: {p['no']} pts")
        for k, v in p.items():
            if k not in ("si", "no"):
                partes.append(f"{k}: {v} pts")
        return " · ".join(partes)
    if criterio.get("opciones"):
        return f"Hasta {p} pts"
    return f"{p} pts"


def _criterios_priorizacion_de(clave_programa):
    """Lee ``criterios_seleccion`` directo desde ``sistema/reglas/<CLAVE>.json`` (T-05, regla 6)."""
    clave = (clave_programa or "").upper()
    ruta = settings.REGLAS_DIR / f"{clave}.json"
    if not ruta.exists():
        return {
            "tiene_reglas": False,
            "criterios": [],
            "grupos": [],
            "total": 0,
            "tiene_puntaje": False,
            "nota_desempate": "",
        }
    reglas = leer_json(ruta)
    crudos = reglas.get("criterios_seleccion") or []
    items = []
    for c in crudos:
        puntaje_txt = _formatear_puntaje_criterio(c)
        opciones = [
            {"texto": o.get("opcion", ""), "puntos": o.get("puntos")}
            for o in (c.get("opciones") or [])
            if isinstance(o, dict) and o.get("opcion")
        ]
        items.append({
            "texto": c.get("texto", ""),
            "numeral": c.get("numeral", ""),
            "puntaje_texto": puntaje_txt,
            "tiene_puntaje": bool(puntaje_txt),
            "opciones": opciones,
            "concepto": c.get("concepto") or "",
        })

    grupos = []
    if len(items) > 25 and any(it["concepto"] for it in items):
        por_apartado = {}
        for it in items:
            key = it["concepto"] or "todos"
            por_apartado.setdefault(key, []).append(it)
        for key, lista in por_apartado.items():
            grupos.append({
                "clave": key,
                "titulo": _APARTADOS_CRITERIOS_MFS.get(key, key.replace("_", " ").capitalize()),
                "items": lista,
                "con_puntaje": sum(1 for x in lista if x["tiene_puntaje"]),
            })

    tiene_puntaje = any(it["tiene_puntaje"] for it in items)
    if clave in _PROGRAMAS_DESEMPATE_FECHA or not tiene_puntaje:
        nota_desempate = (
            "Sin tabla de puntos en las reglas: en caso de empate se atiende el orden de fecha y hora de registro "
            "de la solicitud, conforme a las Reglas de Operación."
        )
    else:
        nota_desempate = (
            "Las solicitudes factibles se ordenan de mayor a menor puntaje conforme a las Reglas de Operación; "
            "en caso de empate se atiende el orden de registro."
        )

    return {
        "tiene_reglas": True,
        "criterios": items,
        "grupos": grupos,
        "total": len(items),
        "tiene_puntaje": tiene_puntaje,
        "nota_desempate": nota_desempate,
    }


def _casillas_con_combinaciones(clave_programa, *, perfil, rep_legal, modalidad="", perfiles=PERFILES_FICHA):
    """Evalúa las casillas del formato para el perfil actual y cada combinación perfil×representante (T-03)."""
    fmt_clave, fmt_nombre, casillas, generados = documentos_formato.evaluar_casillas_formato(
        clave_programa,
        tipo_persona=perfil,
        con_representante_legal=rep_legal,
        modalidad=modalidad,
    )
    # Como en el PDF informativo: las casillas exclusivas de otro programa no se listan (ni cuentan como «no aplica»).
    ajenas = _casillas_de_otro_programa(clave_programa)
    casillas = [c for c in casillas if c["numero"] not in ajenas]
    aplica_por_num = {c["numero"]: [] for c in casillas}
    razones_por_num = {c["numero"]: {} for c in casillas}
    for p in perfiles:
        for rep_val, rep_flag in ((False, "0"), (True, "1")):
            combo = f"{p}-{rep_flag}"
            _, _, ev, _ = documentos_formato.evaluar_casillas_formato(
                clave_programa,
                tipo_persona=p,
                con_representante_legal=rep_val,
                modalidad=modalidad,
            )
            for c in ev:
                num = c["numero"]
                if num in ajenas:
                    continue
                if c["activa"]:
                    aplica_por_num[num].append(combo)
                elif c["razon_desactivada"]:
                    razones_por_num[num][combo] = c["razon_desactivada"]

    for c in casillas:
        num = c["numero"]
        c["aplica_en"] = " ".join(aplica_por_num[num])
        c["razones_json"] = json.dumps(razones_por_num[num], ensure_ascii=False)
        detalles_p = {
            p: documentos_formato.texto_casilla_para_persona(c.get("requisitos") or [], p)
            for p in perfiles
        }
        c["detalle_actual"] = detalles_p.get(perfil, "")
        c["detalles_json"] = json.dumps(detalles_p, ensure_ascii=False)
    return fmt_clave, fmt_nombre, casillas, generados


def ficha_convocatoria(request, clave, anio=None):
    """Ficha pública de una convocatoria con selector de perfil que filtra documentos sin requerir JS."""
    _asegurar_convocatorias()
    hoy = timezone.localdate()
    qs = (
        Convocatoria.objects.filter(
            programa__clave__iexact=clave,
            programa__activo=True,  # un programa desactivado tampoco muestra su ficha (AU-19)
            estado__in=(EstadoConvocatoria.PUBLICADA, EstadoConvocatoria.CERRADA, EstadoConvocatoria.RESULTADOS),
        )
        .select_related("programa", "ejercicio")
        .prefetch_related("documentos", "bloques", "campos_extra", "programa__nombres_historicos")
    )
    if anio is not None:
        conv = get_object_or_404(qs, anio=anio)
    else:
        conv = qs.order_by("-anio").first()
        if conv is None:
            conv = get_object_or_404(qs)

    perfil = request.GET.get("perfil", "fisica").strip() or "fisica"
    perfiles = perfiles_de(conv)
    if perfil not in perfiles:
        perfil = "fisica" if "fisica" in perfiles else perfiles[0]
    cfg_prog = formularios_dinamicos.config_programa(conv.programa.clave)
    permite_rep = cfg_prog.get("permite_representante_legal", True) is not False
    rep_legal = permite_rep and request.GET.get("rep", "") == "1"
    concepto = request.GET.get("concepto", "").strip()
    conceptos = CONCEPTOS_FICHA_MFS if conv.programa.clave == "MFS" else ()
    if conceptos and concepto not in dict(conceptos):
        concepto = ""
    municipio_q = request.GET.get("municipio", "").strip()

    fmt_clave, fmt_nombre, casillas, generados = _casillas_con_combinaciones(
        conv.programa.clave,
        perfil=perfil,
        perfiles=perfiles,
        rep_legal=rep_legal,
        modalidad=concepto,
    )
    num_no_aplican = sum(1 for c in casillas if not c["activa"])
    delegaciones, coincidencias_mun = _delegaciones_con_buscador(municipio_q)
    bloques_normales = [b for b in conv.bloques.all() if not b.es_faq]
    faqs = [b for b in conv.bloques.all() if b.es_faq]

    return render(request, "convocatorias/publicas/ficha.html", {
        "convocatoria": conv,
        "estado": conv.estado_publico(hoy),
        "hoy": hoy,
        "perfil": perfil,
        "perfiles": [(p, NOMBRES_PERFIL[p]) for p in perfiles],
        "rep_legal": rep_legal,
        "permite_representante_legal": permite_rep,
        "concepto": concepto,
        "conceptos": conceptos,
        "formato_clave": fmt_clave,
        "formato_nombre": fmt_nombre,
        "tiene_solicitud_unica_pdf": fmt_clave in FORMATOS_SOLICITUD_INFORMATIVA,
        "leyenda_solicitud_informativa": LEYENDA_SOLICITUD_UNICA_INFORMATIVA,
        "casillas": casillas,
        "num_no_aplican": num_no_aplican,
        "generados_sistema": generados,
        "criterios_priorizacion": _criterios_priorizacion_de(conv.programa.clave),
        "delegaciones": delegaciones,
        "municipio_q": municipio_q,
        "coincidencias_mun": coincidencias_mun,
        "bloques_normales": bloques_normales,
        "faqs": faqs,
        "listado_incumplidos_url": _listado_incumplidos_url(),
    })

