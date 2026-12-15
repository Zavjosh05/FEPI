"""Pantallas comunes de las sesiones del Comité: lista, alta, detalle, documentos y convocatoria."""
from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from nucleo.models import Programa, TipoUnidad
from nucleo.views import _entregar_archivo

from .. import sesiones as servicio
from ..formularios.sesiones import DocumentoSesionForm, SesionForm
from ..models import EstadoSesion, SesionComite, TipoSesion
from .comun import mensajes_error

CONSULTAN = (TipoUnidad.SECRETARIA_COMITE, TipoUnidad.DIRECCION, TipoUnidad.JURIDICA)


def _consulta(request):
    if request.user.tipo_unidad not in CONSULTAN and not request.user.is_superuser:
        raise PermissionDenied("Las sesiones las consulta el Comité, el área responsable y la Unidad Jurídica.")


def _sesion(request, pk):
    _consulta(request)
    return get_object_or_404(SesionComite.objects.select_related("ejercicio__programa"), pk=pk)


@login_required
def lista(request):
    _consulta(request)
    sesiones = SesionComite.objects.select_related("ejercicio__programa")
    if request.user.tipo_unidad == TipoUnidad.DIRECCION:
        # Cada Dirección ve las sesiones de sus programas (U14.b, RU-03): las demás enlazaban folios que no abre.
        sesiones = sesiones.filter(ejercicio__programa__in=request.user.unidad.programas.all())
    programas = Programa.objects.filter(ejercicios__sesiones__in=sesiones).distinct().order_by("clave")
    filtros = {campo: request.GET.get(campo, "")[:64] for campo in ("programa", "tipo", "estado")}
    ahora = timezone.now()
    if filtros["programa"]:
        sesiones = sesiones.filter(ejercicio__programa__clave=filtros["programa"])
    if filtros["tipo"]:
        sesiones = sesiones.filter(tipo=filtros["tipo"])
    if filtros["estado"] == "acta_pendiente":
        sesiones = sesiones.filter(estado=EstadoSesion.CONVOCADA, fecha_hora__lt=ahora, acta_fecha__isnull=True)
    elif filtros["estado"]:
        sesiones = sesiones.filter(estado=filtros["estado"])
    return render(request, "dictamen/sesiones/lista.html", {
        "sesiones": sesiones, "ahora": ahora, "filtros": filtros, "programas": programas,
        "tipos": TipoSesion.choices, "estados": EstadoSesion.choices,
        "puede_crear": servicio.puede_preparar(request.user),
    })


@login_required
def nueva(request):
    if not servicio.puede_preparar(request.user):
        raise PermissionDenied("La Secretaría Técnica prepara las sesiones.")
    demostracion = servicio.demostracion_activa()
    form = SesionForm(request.POST or None, demostracion=demostracion,
                      initial={"tipo": request.GET.get("tipo", TipoSesion.APROBACION), "ejercicio": request.GET.get("ejercicio")})
    if request.method == "POST" and "inmediata" in request.POST and not demostracion:
        # B-10 (S-3): sin demostración el servidor rechaza la sesión inmediata aunque llegue en la petición
        raise PermissionDenied("La sesión inmediata solo existe en la demostración.")
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            sesion = servicio.crear_sesion(request.user, d["ejercicio"], d["tipo"], d.get("fecha_hora"), d["lugar"],
                                           d["orden_del_dia"], d["caracter"], capacidad=d.get("capacidad"),
                                           inmediata=d.get("inmediata", False))
            if sesion.demostrativa:
                servicio.preparar_inmediata(request.user, sesion, d.get("presupuesto"))
        except (ValidationError, PermissionDenied) as e:
            for m in mensajes_error(e):
                messages.error(request, m)
        else:
            if sesion.demostrativa:
                messages.success(request, f"Sesión {sesion.numero} convocada en este momento ({servicio.MARCA_DEMOSTRATIVA}). "
                                          "Revise los listados y registre el acta.")
            else:
                messages.success(request, f"Sesión {sesion.numero} creada. Adjunte los documentos y envíe la convocatoria.")
            return redirect("dictamen:sesion", sesion.pk)
    if request.method == "POST" and form.errors:
        # B-12: los errores van en el aviso flotante (con foco en el primer campo), no en un recuadro rojo arriba
        for err in form.non_field_errors():
            messages.error(request, err)
        if not form.non_field_errors():
            messages.error(request, "Revise los campos marcados.")
    ejercicios = form.fields["ejercicio"].queryset.prefetch_related("plazos")
    avisos = {ej.pk: servicio.avisos_convocatoria(ej) for ej in ejercicios}
    return render(request, "dictamen/sesiones/nueva.html", {
        "form": form, "demostracion": demostracion, "avisos_convocatoria": avisos,
    })


@login_required
def detalle(request, pk):
    sesion = _sesion(request, pk)
    es_st = servicio.puede_preparar(request.user)
    texto_plazo, limite = servicio.anticipacion_requerida(sesion)
    contexto = {
        "sesion": sesion, "es_st": es_st, "documentos": sesion.documentos.all(),
        "form_documento": DocumentoSesionForm(), "texto_plazo": texto_plazo, "limite_convocatoria": limite,
    }
    # Lo propio de cada tipo de sesión vive en la vista de su historia (HU-2.3 o HU-2.4).
    if sesion.tipo == TipoSesion.APROBACION:
        from .aprobacion import contexto_sesion
    else:
        from .seguimiento import contexto_sesion
    contexto.update(contexto_sesion(request, sesion))
    if sesion.demostrativa:
        from .. import deshacer

        contexto["bloqueos_deshacer"] = deshacer.bloqueos(sesion)
        contexto["acta_con_listados"] = bool(deshacer.resoluciones_con_acta(sesion))
    return render(request, "dictamen/sesiones/detalle.html", contexto)


def _accion_demostracion(request, pk, funcion, exito):
    from .. import deshacer

    sesion = _sesion(request, pk)
    try:
        resultado = getattr(deshacer, funcion)(request.user, sesion, request.POST.get("motivo", ""))
    except (ValidationError, PermissionDenied) as e:
        for m in mensajes_error(e):
            messages.error(request, m)
        return redirect("dictamen:sesion", pk)
    messages.success(request, exito(sesion, resultado))
    return redirect("dictamen:sesiones") if funcion == "eliminar_sesion" else redirect("dictamen:sesion", pk)


@login_required
@require_POST
def deshacer_acta(request, pk):
    return _accion_demostracion(request, pk, "deshacer_acta",
                                lambda s, a: f"Se deshizo el acta de la sesión {s.numero} (acuse {a.folio}): las "
                                             "solicitudes regresaron a «Dictaminada».")


@login_required
@require_POST
def eliminar(request, pk):
    return _accion_demostracion(request, pk, "eliminar_sesion", lambda s, n: f"Se eliminó la sesión {n}.")


@login_required
@require_POST
def autorizar_publicacion(request, pk):
    return _accion_demostracion(request, pk, "autorizar_publicacion_demo",
                                lambda s, a: f"Quedó autorizada la publicación de la sesión {s.numero} (acuse {a.folio}).")


@login_required
@require_POST
def documento(request, pk):
    sesion = _sesion(request, pk)
    form = DocumentoSesionForm(request.POST, request.FILES)
    if form.is_valid():
        try:
            servicio.agregar_documento(request.user, sesion, form.cleaned_data["archivo"], form.cleaned_data["nombre"])
        except (ValidationError, PermissionDenied) as e:
            for m in mensajes_error(e):
                messages.error(request, m)
        else:
            messages.success(request, "Documento agregado a la sesión.")
    else:
        messages.error(request, "Elija el archivo del documento.")
    return redirect("dictamen:sesion", pk)


@login_required
def descargar_documento(request, pk, doc):
    sesion = _sesion(request, pk)
    documento = sesion.documentos.filter(pk=doc).first()
    if documento is None:
        raise Http404
    return _entregar_archivo(documento.archivo, Path(documento.archivo.name).name)


@login_required
@require_POST
def generar_documentos(request, pk):
    """B-10 · El sistema genera el orden del día y el listado propuesto."""
    sesion = _sesion(request, pk)
    try:
        creados = servicio.generar_documentos(request.user, sesion)
    except (ValidationError, PermissionDenied) as e:
        for m in mensajes_error(e):
            messages.error(request, m)
    else:
        messages.success(request, "Documentos generados: " + ", ".join(d.nombre for d in creados) + ".")
    return redirect("dictamen:sesion", pk)


@login_required
@require_POST
def convocar(request, pk):
    sesion = _sesion(request, pk)
    try:
        acuse = servicio.enviar_convocatoria(request.user, sesion)
    except (ValidationError, PermissionDenied) as e:
        for m in mensajes_error(e):
            messages.error(request, m)
    else:
        messages.success(request, f"Convocatoria enviada. Acuse {acuse.folio}.")
    return redirect("dictamen:sesion", pk)
