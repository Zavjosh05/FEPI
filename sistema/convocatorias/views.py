"""Vistas públicas de convocatorias vigentes (HU-8.1, Paso 05). Accesibles sin iniciar sesión y sin JS."""
import json

from django.conf import settings
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from django.utils import timezone

from nucleo import acuses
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
        casillas_formato.append({
            "numero": raw["numero"],
            "titulo": raw["titulo"],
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


def _casillas_con_combinaciones(clave_programa, *, perfil, rep_legal, modalidad=""):
    """Evalúa las casillas del formato para el perfil actual y las seis combinaciones perfil×representante (T-03)."""
    fmt_clave, fmt_nombre, casillas, generados = documentos_formato.evaluar_casillas_formato(
        clave_programa,
        tipo_persona=perfil,
        con_representante_legal=rep_legal,
        modalidad=modalidad,
    )
    aplica_por_num = {c["numero"]: [] for c in casillas}
    razones_por_num = {c["numero"]: {} for c in casillas}
    for p in PERFILES_FICHA:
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
                if c["activa"]:
                    aplica_por_num[num].append(combo)
                elif c["razon_desactivada"]:
                    razones_por_num[num][combo] = c["razon_desactivada"]

    for c in casillas:
        num = c["numero"]
        c["aplica_en"] = " ".join(aplica_por_num[num])
        c["razones_json"] = json.dumps(razones_por_num[num], ensure_ascii=False)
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
    if perfil not in PERFILES_FICHA:
        perfil = "fisica"
    rep_legal = request.GET.get("rep", "") == "1"
    concepto = request.GET.get("concepto", "").strip()
    municipio_q = request.GET.get("municipio", "").strip()

    fmt_clave, fmt_nombre, casillas, generados = _casillas_con_combinaciones(
        conv.programa.clave,
        perfil=perfil,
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
        "rep_legal": rep_legal,
        "concepto": concepto,
        "formato_clave": fmt_clave,
        "formato_nombre": fmt_nombre,
        "tiene_solicitud_unica_pdf": fmt_clave in FORMATOS_SOLICITUD_INFORMATIVA,
        "leyenda_solicitud_informativa": LEYENDA_SOLICITUD_UNICA_INFORMATIVA,
        "casillas": casillas,
        "num_no_aplican": num_no_aplican,
        "generados_sistema": generados,
        "delegaciones": delegaciones,
        "municipio_q": municipio_q,
        "coincidencias_mun": coincidencias_mun,
        "bloques_normales": bloques_normales,
        "faqs": faqs,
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
        casillas_formato.append({
            "numero": raw["numero"],
            "titulo": raw["titulo"],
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
