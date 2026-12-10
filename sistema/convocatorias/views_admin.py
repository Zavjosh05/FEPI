"""Vistas de administración de programas y convocatorias (HU-8.3, Paso 02)."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from nucleo.models import Programa
from nucleo.permisos import exigir_administrador
from nucleo.trazabilidad import renglones

from . import servicios
from .models import (
    Convocatoria,
    EstadoConvocatoria,
    TipoCampoExtra,
    TipoDocumentoConvocatoria,
)


# ----------------------------------------------------------------------------- programas
def _programa_capturado(post, programa=None):
    """Copia en memoria (sin guardar) con lo que se capturó, para volver a mostrarlo cuando hay un error."""
    from types import SimpleNamespace

    datos = {
        "clave": post.get("clave", "").strip(), "nombre": post.get("nombre", "").strip(),
        "descripcion": post.get("descripcion", "").strip(),
        "usa_poligono": post.get("usa_poligono") == "1", "activo": post.get("activo") == "1",
    }
    if programa is None:
        return SimpleNamespace(**datos)
    programa.refresh_from_db()
    for campo, valor in datos.items():
        setattr(programa, campo, valor)
    return programa


@exigir_administrador
def lista_programas(request):
    programas = Programa.objects.annotate(
        total_ejercicios=Count("ejercicios", distinct=True),
        total_convocatorias=Count("convocatorias", distinct=True),
    ).prefetch_related("nombres_historicos").order_by("clave")
    return render(request, "convocatorias/admin/programas_lista.html", {"programas": programas})


@exigir_administrador
def nuevo_programa(request):
    if request.method == "POST":
        hist_nombre = request.POST.get("historico_nombre", "").strip()
        hist_anios = request.POST.get("historico_anios", "").strip()
        historicos = [{"nombre": hist_nombre, "anios": hist_anios}] if hist_nombre else []
        try:
            p = servicios.guardar_programa(
                request.user,
                clave=request.POST.get("clave", ""),
                nombre=request.POST.get("nombre", ""),
                usa_poligono=request.POST.get("usa_poligono") == "1",
                descripcion=request.POST.get("descripcion", ""),
                activo=request.POST.get("activo", "1") == "1",
                nombres_historicos=historicos,
            )
            messages.success(request, f"Programa «{p.clave} · {p.nombre}» creado.")
            return redirect("admin_convocatorias:programa_editar", pk=p.pk)
        except ValidationError as e:
            for msg in e.messages:
                messages.error(request, msg)
            # Lo capturado se conserva en pantalla para corregirlo (no se guarda nada).
            return render(request, "convocatorias/admin/programa_form.html", {
                "modo": "nuevo", "programa": _programa_capturado(request.POST),
            })
    return render(request, "convocatorias/admin/programa_form.html", {"modo": "nuevo", "programa": None})


@exigir_administrador
def editar_programa(request, pk):
    programa = get_object_or_404(Programa.objects.prefetch_related("nombres_historicos", "ejercicios"), pk=pk)
    if request.method == "POST":
        hist_nombre = request.POST.get("historico_nombre", "").strip()
        hist_anios = request.POST.get("historico_anios", "").strip()
        historicos = [{"nombre": hist_nombre, "anios": hist_anios}] if hist_nombre else None
        try:
            servicios.guardar_programa(
                request.user,
                programa=programa,
                clave=request.POST.get("clave", programa.clave),
                nombre=request.POST.get("nombre", ""),
                usa_poligono=request.POST.get("usa_poligono") == "1",
                descripcion=request.POST.get("descripcion", ""),
                activo=request.POST.get("activo") == "1",
                nombres_historicos=historicos,
            )
            messages.success(request, f"Programa «{programa.clave}» actualizado.")
            return redirect("admin_convocatorias:programa_editar", pk=programa.pk)
        except ValidationError as e:
            for msg in e.messages:
                messages.error(request, msg)
            programa = _programa_capturado(request.POST, programa)
    historial = renglones("Programa", programa.history.all())
    historial.sort(key=lambda f: f["fecha_hora"], reverse=True)
    return render(request, "convocatorias/admin/programa_form.html", {
        "modo": "editar",
        "programa": programa,
        "historial": historial,
        "tiene_reglas": servicios.programa_tiene_reglas(programa),
    })


@exigir_administrador
@require_POST
def eliminar_programa(request, pk):
    programa = get_object_or_404(Programa, pk=pk)
    resultado = servicios.eliminar_o_desactivar_programa(request.user, programa)
    if resultado == "eliminado":
        messages.success(request, f"Programa «{programa.clave}» eliminado.")
        return redirect("admin_convocatorias:programas")
    messages.warning(
        request,
        f"El programa «{programa.clave}» tiene ejercicios o convocatorias registrados, por lo que solo se desactivó.",
    )
    return redirect("admin_convocatorias:programa_editar", pk=programa.pk)


# ----------------------------------------------------------------------------- convocatorias
@exigir_administrador
def lista_convocatorias(request):
    anio = request.GET.get("anio", "").strip()
    estado = request.GET.get("estado", "").strip()
    qs = Convocatoria.objects.select_related("programa", "ejercicio").order_by("-anio", "programa__clave")
    if anio.isdigit():
        qs = qs.filter(anio=int(anio))
    if estado in set(EstadoConvocatoria.values):
        qs = qs.filter(estado=estado)
    return render(request, "convocatorias/admin/convocatorias_lista.html", {
        "convocatorias": qs,
        "estados": EstadoConvocatoria.choices,
        "filtros": {"anio": anio, "estado": estado},
    })


_CAMPOS_FORMULARIO = (
    "programa", "anio", "titulo", "fecha_publicacion", "apertura_recepcion", "cierre_recepcion", "fecha_resultados",
    "resumen", "quien_puede", "quien_no_puede", "que_apoya", "superficie_texto", "obligaciones", "donde_entrega",
    "contacto",
)


def _extraer_campos_convocatoria(post):
    return {
        "fecha_publicacion": post.get("fecha_publicacion", ""),
        "apertura_recepcion": post.get("apertura_recepcion", ""),
        "cierre_recepcion": post.get("cierre_recepcion", ""),
        "fecha_resultados": post.get("fecha_resultados", ""),
        "fechas_demostracion": post.get("fechas_demostracion") == "1",
        "resumen": post.get("resumen", ""),
        "quien_puede": post.get("quien_puede", ""),
        "quien_no_puede": post.get("quien_no_puede", ""),
        "que_apoya": post.get("que_apoya", ""),
        "superficie_texto": post.get("superficie_texto", ""),
        "obligaciones": post.get("obligaciones", ""),
        "donde_entrega": post.get("donde_entrega", ""),
        "contacto": post.get("contacto", ""),
    }


@exigir_administrador
def nueva_convocatoria(request):
    programas = Programa.objects.filter(activo=True).order_by("clave")
    datos = {
        "programa": "", "anio": "", "titulo": "",
        "fecha_publicacion": "", "apertura_recepcion": "", "cierre_recepcion": "", "fecha_resultados": "",
        "resumen": "", "quien_puede": "", "quien_no_puede": "", "que_apoya": "",
        "superficie_texto": "", "obligaciones": "", "donde_entrega": "", "contacto": "",
    }
    if request.GET.get("prellenar") == "1" and request.GET.get("programa", "").isdigit():
        prog = get_object_or_404(Programa, pk=int(request.GET["programa"]))
        anio = int(request.GET.get("anio", "2026")) if request.GET.get("anio", "").isdigit() else 2026
        try:
            datos.update(servicios.prellenar_desde_reglas(prog, anio))
            datos["programa"] = str(prog.pk)
            datos["anio"] = str(anio)
            messages.info(request, f"Borrador prellenado desde las reglas oficiales de {prog.clave} {anio}.")
        except ValidationError as e:
            for msg in e.messages:
                messages.warning(request, msg)

    if request.method == "POST":
        for k in list(datos.keys()):
            if k in request.POST:
                datos[k] = request.POST.get(k, "")
        prog_raw = (request.POST.get("programa") or "").strip()
        prog = Programa.objects.filter(pk=int(prog_raw)).first() if prog_raw.isdigit() else None
        if prog is None:
            messages.error(request, "Seleccione un programa válido para la convocatoria.")
        else:
            try:
                conv = servicios.guardar_convocatoria(
                    request.user,
                    programa=prog,
                    anio=request.POST.get("anio", "2026"),
                    titulo=request.POST.get("titulo", ""),
                    estado=request.POST.get("estado", EstadoConvocatoria.BORRADOR),
                    abre_recepcion=request.POST.get("abre_recepcion") == "1",
                    **_extraer_campos_convocatoria(request.POST),
                )
                messages.success(request, f"Convocatoria «{conv.titulo}» creada.")
                return redirect("admin_convocatorias:convocatoria_editar", pk=conv.pk)
            except ValidationError as e:
                for msg in e.messages:
                    messages.error(request, msg)

    return render(request, "convocatorias/admin/convocatoria_form.html", {
        "modo": "nuevo",
        "convocatoria": None,
        "datos": datos,
        "programas": programas,
        "estados": EstadoConvocatoria.choices,
    })


@exigir_administrador
def editar_convocatoria(request, pk):
    conv = get_object_or_404(
        Convocatoria.objects.select_related("programa", "ejercicio").prefetch_related("documentos", "bloques", "campos_extra"),
        pk=pk,
    )
    programas = Programa.objects.order_by("clave")

    if request.method == "POST":
        accion = request.POST.get("_accion", "guardar")
        if accion == "prellenar":
            try:
                pre = servicios.prellenar_desde_reglas(conv.programa, conv.anio)
                servicios.guardar_convocatoria(
                    request.user,
                    convocatoria=conv,
                    programa=conv.programa,
                    anio=conv.anio,
                    titulo=conv.titulo or pre["titulo"],
                    estado=conv.estado,
                    abre_recepcion=conv.abre_recepcion,
                    **{k: v for k, v in pre.items() if k != "titulo"},
                )
                messages.success(request, "Campos prellenados desde las reglas oficiales con su numeral.")
            except ValidationError as e:
                for msg in e.messages:
                    messages.error(request, msg)
            return redirect("admin_convocatorias:convocatoria_editar", pk=conv.pk)

        if accion in ("agregar_bloque", "agregar_documento", "agregar_campo_extra"):
            try:
                if accion == "agregar_bloque":
                    b = servicios.agregar_bloque(
                        request.user, conv,
                        titulo=request.POST.get("bloque_titulo", ""),
                        contenido=request.POST.get("bloque_contenido", ""),
                        es_faq=request.POST.get("bloque_es_faq") == "1",
                        orden=request.POST.get("bloque_orden", "0"),
                    )
                    messages.success(request, f"Bloque «{b.titulo}» agregado.")
                elif accion == "agregar_documento":
                    d = servicios.agregar_documento(
                        request.user, conv,
                        tipo=request.POST.get("doc_tipo", TipoDocumentoConvocatoria.OTRO),
                        titulo=request.POST.get("doc_titulo", ""),
                        url_oficial=request.POST.get("doc_url", ""),
                        archivo=request.FILES.get("doc_archivo"),
                        formato=request.POST.get("doc_formato", ""),
                        tamano=request.POST.get("doc_tamano", ""),
                        orden=request.POST.get("doc_orden", "0"),
                    )
                    messages.success(request, f"Documento «{d.titulo}» agregado.")
                else:
                    ce = servicios.guardar_campo_extra(
                        request.user, conv,
                        clave=request.POST.get("extra_clave", ""),
                        etiqueta=request.POST.get("extra_etiqueta", ""),
                        tipo=request.POST.get("extra_tipo", TipoCampoExtra.TEXTO),
                        valor=request.POST.get("extra_valor", ""),
                    )
                    messages.success(request, f"Campo extra «{ce.etiqueta}» guardado.")
            except ValidationError as e:
                for msg in e.messages:
                    messages.error(request, msg)
            return redirect("admin_convocatorias:convocatoria_editar", pk=conv.pk)

        try:
            servicios.guardar_convocatoria(
                request.user,
                convocatoria=conv,
                programa=conv.programa,
                anio=request.POST.get("anio", conv.anio),
                titulo=request.POST.get("titulo", ""),
                estado=request.POST.get("estado", conv.estado),
                abre_recepcion=request.POST.get("abre_recepcion") == "1",
                **_extraer_campos_convocatoria(request.POST),
            )
            messages.success(request, "Convocatoria guardada.")
            return redirect("admin_convocatorias:convocatoria_editar", pk=conv.pk)
        except ValidationError as e:
            for msg in e.messages:
                messages.error(request, msg)

    historial = renglones("Convocatoria", conv.history.all())
    historial.sort(key=lambda f: f["fecha_hora"], reverse=True)
    return render(request, "convocatorias/admin/convocatoria_form.html", {
        "modo": "editar",
        "convocatoria": conv,
        # La plantilla también lee «datos» (default:datos.x): con None, un error al guardar daba HTTP 500 (AU-18).
        "datos": {k: request.POST.get(k, "") for k in _CAMPOS_FORMULARIO},
        "programas": programas,
        "estados": EstadoConvocatoria.choices,
        "tipos_doc": TipoDocumentoConvocatoria.choices,
        "tipos_extra": TipoCampoExtra.choices,
        "historial": historial,
        "tiene_reglas": servicios.programa_tiene_reglas(conv.programa, conv.ejercicio),
    })


@exigir_administrador
@require_POST
def cambiar_estado(request, pk, nuevo_estado):
    conv = get_object_or_404(Convocatoria, pk=pk)
    try:
        servicios.cambiar_estado_convocatoria(request.user, conv, nuevo_estado)
        messages.success(request, f"Convocatoria actualizada a «{conv.get_estado_display()}».")
    except ValidationError as e:
        for msg in e.messages:
            messages.error(request, msg)
    return redirect("admin_convocatorias:convocatoria_editar", pk=conv.pk)


@exigir_administrador
@require_POST
def eliminar_convocatoria(request, pk):
    conv = get_object_or_404(Convocatoria, pk=pk)
    resultado = servicios.eliminar_o_archivar_convocatoria(request.user, conv)
    if resultado == "eliminada":
        messages.success(request, "Convocatoria eliminada (no tenía solicitudes registradas).")
        return redirect("admin_convocatorias:convocatorias")
    messages.warning(
        request,
        "La convocatoria tiene solicitudes registradas: se archivó en lugar de borrarse para conservar el historial.",
    )
    return redirect("admin_convocatorias:convocatoria_editar", pk=conv.pk)


@exigir_administrador
@require_POST
def duplicar_convocatoria(request, pk):
    conv = get_object_or_404(Convocatoria, pk=pk)
    try:
        nueva = servicios.duplicar_siguiente_anio(request.user, conv)
        messages.success(request, f"Convocatoria duplicada para {nueva.anio} en borrador.")
        return redirect("admin_convocatorias:convocatoria_editar", pk=nueva.pk)
    except ValidationError as e:
        for msg in e.messages:
            messages.error(request, msg)
    return redirect("admin_convocatorias:convocatoria_editar", pk=conv.pk)


@exigir_administrador
def vista_previa_convocatoria(request, pk):
    conv = get_object_or_404(
        Convocatoria.objects.select_related("programa", "ejercicio").prefetch_related("documentos", "bloques", "campos_extra"),
        pk=pk,
    )
    return render(request, "convocatorias/admin/vista_previa.html", {
        "convocatoria": conv,
        "estado_info": conv.estado_publico(),
        "es_vista_previa": True,
    })
