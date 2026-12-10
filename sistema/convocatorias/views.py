"""Vistas públicas de convocatorias vigentes (HU-8.1, Paso 05). Accesibles sin iniciar sesión y sin JS."""
import json

from django.conf import settings
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from nucleo.models import Municipio, TipoUnidad, Unidad

from . import demo as conv_demo, documentos_formato
from .models import Convocatoria, EstadoConvocatoria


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
