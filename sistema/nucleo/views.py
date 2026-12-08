import mimetypes
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash, views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.clickjacking import xframe_options_sameorigin

from . import firma_electronica
from .models import (Acuse, Documento, Ejercicio, Estado, Programa, bandeja, expedientes_visibles,
                     puede_ver_expediente)
from .permisos import exigir_permiso
from .trazabilidad import con_usuario


class FormularioEntrarPersonal(AuthenticationForm):
    """La entrada del personal no admite cuentas del portal: las personas beneficiarias entran por /portal/."""

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if hasattr(user, "cuenta_externa"):
            raise ValidationError("Las personas beneficiarias entran por el portal.", code="externo")


# Programas de la pantalla de entrada: (clave en la base, clave que se muestra, nombre corto).
PROGRAMAS_ENTRADA = [("CC", "CC", "Capturando Carbono"), ("MFS", "MFS", "Manejo Forestal"), ("PS", "PS", "Plantaciones"),
                     ("RHF", "RHF", "Restauración"), ("PSA", "PSAHEM", "Servicios Ambientales"),
                     ("PEG", "PEG", "Guardabosques")]


class Entrar(auth_views.LoginView):
    template_name = "nucleo/entrar.html"
    redirect_authenticated_user = True
    authentication_form = FormularioEntrarPersonal

    def get_success_url(self):
        siguiente = self.get_redirect_url()
        if siguiente:
            return siguiente
        u = self.request.user
        if getattr(u, "debe_cambiar_contrasena", False):
            return reverse("nucleo:cambiar_contrasena")
        if getattr(u, "es_solo_tecnico", False):
            return reverse("nucleo:campo_inicio")
        if getattr(u, "es_solo_verificador", False):
            return reverse("nucleo:verificacion_inicio")
        return reverse("nucleo:bandeja")

    def get_context_data(self, **kwargs):
        """Cada programa con el periodo de su ejercicio vigente (D-47): del inicio al fin y si hoy está en vigor."""
        contexto = super().get_context_data(**kwargs)
        hoy = timezone.localdate()
        # Si un programa tiene varios ejercicios vigentes, se muestra el que está en vigor hoy; si ninguno, el más reciente.
        ejercicios = {}
        for e in Ejercicio.objects.filter(vigente=True).select_related("programa").order_by("anio"):
            actual = ejercicios.get(e.programa.clave)
            if actual is None or actual.en_vigor(hoy) is not True:
                ejercicios[e.programa.clave] = e
        contexto["programas_entrada"] = [
            {"clave": mostrada, "nombre": nombre, "ejercicio": ejercicios.get(clave),
             "en_vigor": ejercicios[clave].en_vigor(hoy) if clave in ejercicios else None,
             "por_iniciar": clave in ejercicios and bool(ejercicios[clave].fecha_inicio)
             and hoy < ejercicios[clave].fecha_inicio}
            for clave, mostrada, nombre in PROGRAMAS_ENTRADA]
        return contexto


def salud(request):
    return HttpResponse("ok", content_type="text/plain")


def inicio(request):
    if request.user.is_authenticated:
        if getattr(request.user, "es_solo_tecnico", False):
            return redirect("nucleo:campo_inicio")
        if getattr(request.user, "es_solo_verificador", False):
            return redirect("nucleo:verificacion_inicio")
        return redirect("nucleo:bandeja")
    from convocatorias.views import portada_convocatorias
    return portada_convocatorias(request)


@login_required
def cambiar_contrasena(request):
    """Cambio obligatorio al iniciar sesión con contraseña temporal (HU-8.4)."""
    if request.method == "POST":
        nueva = request.POST.get("nueva", "")
        confirmar = request.POST.get("confirmar", "")
        if len(nueva) < 8:
            messages.error(request, "La nueva contraseña debe tener al menos 8 caracteres.")
        elif nueva != confirmar:
            messages.error(request, "Las contraseñas no coinciden.")
        else:
            with con_usuario(request.user):
                request.user.set_password(nueva)
                request.user.debe_cambiar_contrasena = False
                request.user._change_reason = "Cambio de contraseña por el usuario"
                request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, "Contraseña actualizada correctamente.")
            return redirect("nucleo:inicio")
    return render(request, "nucleo/cambiar_contrasena.html", {
        "obligatorio": getattr(request.user, "debe_cambiar_contrasena", False),
    })


@exigir_permiso("ver_mis_visitas")
def vista_campo_tecnico(request):
    """Vista inicial del técnico de campo: solo sus visitas asignadas (HU-8.4 / HU-8.6)."""
    from recepcion.models import VisitaCampo

    qs = VisitaCampo.objects.select_related(
        "expediente__ejercicio__programa", "expediente__predio__municipio",
        "expediente__solicitante", "expediente__estado", "tecnico",
    ).order_by("fecha_programada", "-id")
    if not request.user.es_administrador:
        qs = qs.filter(tecnico__usuario=request.user)
    return render(request, "nucleo/campo_inicio.html", {"visitas": qs})


@exigir_permiso("ver_mis_verificaciones")
def vista_verificador(request):
    """Vista inicial del verificador de cumplimiento: solo las verificaciones de su unidad/asignación (HU-8.4 / HU-8.7)."""
    qs = expedientes_visibles(request.user).filter(
        estado__clave__in=("en_ejecucion", "comprobacion_enviada", "verificada"),
    ).order_by("estado__orden", "fecha_recepcion")
    return render(request, "nucleo/verificacion_inicio.html", {"expedientes": qs})


@login_required
def ver_bandeja(request):
    """Bandeja de la unidad: expedientes cuyo estado le toca atender (con filtros por HTMX)."""
    alcance = request.GET.get("alcance", "bandeja")
    programa = request.GET.get("programa", "")
    estado = request.GET.get("estado", "")
    q = request.GET.get("q", "").strip()

    def filtrar(qs):
        if programa:
            qs = qs.filter(ejercicio__programa__clave=programa)
        if estado:
            qs = qs.filter(estado__clave=estado)
        if q:
            qs = qs.filter(Q(folio__icontains=q) | Q(predio__nombre__icontains=q) | Q(solicitante__nombre__icontains=q)
                           | Q(predio__municipio__nombre__icontains=q))
        return qs

    por_atender, todos = filtrar(bandeja(request.user)), filtrar(expedientes_visibles(request.user))
    qs = por_atender if alcance == "bandeja" else todos
    contexto = {
        "expedientes": qs.order_by("estado__orden", "fecha_recepcion")[:300],
        "total": qs.count(),
        "total_por_atender": por_atender.count(),
        "total_todos": todos.count(),
        "programas": Programa.objects.filter(ejercicios__expedientes__in=expedientes_visibles(request.user)).distinct(),
        "estados": Estado.objects.all(),
        "filtros": {"programa": programa, "estado": estado, "q": q, "alcance": alcance},
    }
    from .extensiones import PANELES_BANDEJA

    contexto["paneles"] = [p for p in (f(request) for f in PANELES_BANDEJA) if p]
    # Resumen de la propuesta 4: los plazos por vencer y el número de avisos van en las tarjetas de arriba.
    contexto["por_vencer"] = next((p["contexto"] for p in contexto["paneles"]
                                   if p["plantilla"] == "nucleo/_panel_por_vencer.html"), None)
    if request.headers.get("HX-Request") and request.headers.get("HX-Target") == "tabla-bandeja":
        return render(request, "nucleo/_tabla_bandeja.html", {**contexto, "oob": True})
    if request.user.unidad is None and not request.user.is_superuser:
        messages.warning(request, "Su usuario no tiene unidad asignada; pida al administrador que la registre.")
    return render(request, "nucleo/bandeja.html", contexto)


def _entregar_archivo(archivo, nombre_descarga, adjunto=False):
    """Entrega el archivo (vía Nginx en producción). ``adjunto``: se descarga en vez de abrirse (P-18)."""
    ruta = archivo.name
    if settings.USAR_X_ACCEL:
        respuesta = HttpResponse()
        respuesta["X-Accel-Redirect"] = f"/protegido/{ruta}"
        respuesta["Content-Type"] = mimetypes.guess_type(ruta)[0] or "application/octet-stream"
        respuesta["Content-Disposition"] = f'{"attachment" if adjunto else "inline"}; filename="{nombre_descarga}"'
        return respuesta
    return FileResponse(archivo.open("rb"), filename=nombre_descarga, as_attachment=adjunto)


def _pide_descarga(request):
    return request.GET.get("descargar") in ("1", "si", "sí")


@login_required
@xframe_options_sameorigin
def descargar_documento(request, pk):
    doc = get_object_or_404(Documento, pk=pk)
    if not puede_ver_expediente(request.user, doc.expediente):
        raise PermissionDenied("No tiene permiso para consultar este documento.")
    return _entregar_archivo(doc.archivo, Path(doc.archivo.name).name, adjunto=_pide_descarga(request))


@login_required
@xframe_options_sameorigin
def descargar_acuse(request, folio):
    acuse = get_object_or_404(Acuse, folio=folio)
    if acuse.expediente_id is None:
        # Acuses de sesiones del Comité: los consulta el personal de PROBOSQUE con unidad asignada.
        permitido = request.user.is_superuser or request.user.unidad_id is not None
    else:
        permitido = puede_ver_expediente(request.user, acuse.expediente)
    if not permitido or not acuse.archivo:
        raise Http404
    return _entregar_archivo(acuse.archivo, f"{acuse.folio}.pdf", adjunto=_pide_descarga(request))


@login_required
def imprimir_acuse(request, folio):
    """Vista limpia para mandar a imprimir el acuse generado con su sello de integridad del sistema."""
    acuse = get_object_or_404(Acuse.objects.select_related("expediente__ejercicio__programa",
                                                           "expediente__predio__municipio",
                                                           "expediente__solicitante", "emitido_por", "unidad"),
                              folio=folio)
    if acuse.expediente_id is None:
        permitido = request.user.is_superuser or request.user.unidad_id is not None
    else:
        permitido = puede_ver_expediente(request.user, acuse.expediente)
    if not permitido:
        raise Http404
    contenido = acuse.contenido or {}
    return render(request, "nucleo/acuse_imprimir.html", {
        "acuse": acuse,
        "renglones": contenido.get("renglones", []),
        "detalle": contenido.get("detalle", []),
        "nota": contenido.get("nota", ""),
        "fecha_local": timezone.localtime(acuse.fecha_hora),
        "fecha_firma_local": timezone.localtime(acuse.fecha_firma) if acuse.fecha_firma else None,
        "verificacion": firma_electronica.verificar_sello_acuse(acuse),
        "codigo_verificacion": firma_electronica.codigo_verificacion(acuse),
        "auto_imprimir": request.GET.get("auto") in ("1", "si"),
    })


def verificar_acuse(request, folio):
    """Verificación del sello de integridad y huella SHA-256 de un acuse (M-16).

    - Con sesión iniciada y permiso sobre el expediente: muestra el detalle completo del sello.
    - Sin sesión: exige el parámetro ``?codigo=<código de verificación>`` impreso en el acuse (no adivinable)
      y muestra únicamente validez, folio y fecha/hora, sin exponer datos personales ni cadena original.
    """
    import hmac

    acuse = get_object_or_404(Acuse.objects.select_related("expediente__ejercicio__programa", "emitido_por", "unidad"),
                              folio=folio)
    vista_minima = True
    if request.user.is_authenticated:
        if acuse.expediente_id is None:
            permitido = request.user.is_superuser or request.user.unidad_id is not None
        else:
            permitido = puede_ver_expediente(request.user, acuse.expediente)
        if not permitido:
            raise Http404
        vista_minima = False
    else:
        codigo_enviado = (request.GET.get("codigo") or "").strip().upper()
        codigo_real = firma_electronica.codigo_verificacion(acuse)
        if not codigo_enviado or not codigo_real or not hmac.compare_digest(codigo_enviado, codigo_real):
            raise Http404
    return render(request, "nucleo/acuse_verificar.html", {
        "acuse": acuse,
        "verificacion": firma_electronica.verificar_sello_acuse(acuse),
        "codigo_verificacion": firma_electronica.codigo_verificacion(acuse),
        "vista_minima": vista_minima,
    })
