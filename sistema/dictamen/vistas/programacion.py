"""HU-8.10 (Paso 27): vista «Programación de sesiones» para la Secretaría Técnica del Comité."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from nucleo.models import Ejercicio, Expediente, TipoUnidad

from .. import programacion as srv_prog
from .. import sesiones as sesiones_srv
from ..models import EstadoSesion, ProgramacionSesion, SesionComite, TipoSesion
from .comun import mensajes_error


@login_required
def cola(request):
    if request.user.tipo_unidad not in (TipoUnidad.SECRETARIA_COMITE, TipoUnidad.DIRECCION, TipoUnidad.JURIDICA) and not request.user.is_superuser:
        raise PermissionDenied("La programación de sesiones es para la Secretaría Técnica y áreas dictaminadoras.")
    ejercicios = list(Ejercicio.objects.filter(reglas_cargadas__isnull=False).select_related("programa").order_by("programa__clave", "-anio"))
    ej_id = request.GET.get("ejercicio")
    ejercicio = next((e for e in ejercicios if str(e.pk) == str(ej_id)), ejercicios[0] if ejercicios else None)

    sesiones_info = []
    filas_cola = []
    riesgos = []
    if ejercicio is not None:
        sesiones = list(
            SesionComite.objects.filter(ejercicio=ejercicio, tipo=TipoSesion.APROBACION)
            .exclude(estado=EstadoSesion.CELEBRADA)
            .order_by("fecha_hora", "pk")
        )
        for s in sesiones:
            ocup = s.programaciones.filter(vigente=True).count()
            cap = srv_prog.capacidad_sesion(s)
            sesiones_info.append({"sesion": s, "ocupados": ocup, "capacidad": cap})

        exps = list(
            Expediente.objects.filter(ejercicio=ejercicio, estado__clave="dictaminada")
            .select_related("predio__municipio", "solicitante", "modalidad", "dictamen_tecnico", "dictamen_juridico")
        )
        max_tam = max((srv_prog._tamano_expediente(e) for e in exps), default=1.0)
        progs = {
            p.expediente_id: p
            for p in ProgramacionSesion.objects.filter(expediente__in=exps, vigente=True).select_related("sesion")
        }
        for exp in exps:
            info = srv_prog.puntuar_expediente(exp, max_tamano=max_tam)
            filas_cola.append({
                "expediente": exp,
                "puntuacion": info["puntuacion"],
                "desglose": info["desglose"],
                "fecha_limite": info["fecha_limite"],
                "clave_rop": info["clave_rop"],
                "programacion": progs.get(exp.pk),
            })
        filas_cola.sort(key=lambda f: (f["clave_rop"], -f["puntuacion"], f["expediente"].fecha_recepcion, f["expediente"].pk))
        riesgos = srv_prog.en_riesgo_de_vencer(ejercicio=ejercicio)

    return render(request, "dictamen/programacion/cola.html", {
        "ejercicios": ejercicios,
        "ejercicio": ejercicio,
        "sesiones_info": sesiones_info,
        "filas_cola": filas_cola,
        "riesgos": riesgos,
        "es_st": sesiones_srv.puede_preparar(request.user),
    })


@login_required
@require_POST
def ejecutar_programacion(request):
    ej_id = (request.POST.get("ejercicio") or "").strip()
    if not ej_id.isdigit():
        messages.error(request, "Seleccione un ejercicio válido para ejecutar la programación.")
        return redirect("/dictamen/sesiones/programacion/")
    ej = get_object_or_404(Ejercicio, pk=int(ej_id))
    try:
        res = srv_prog.programar_expedientes(request.user, ej)
    except (ValidationError, PermissionDenied) as e:
        for m in mensajes_error(e):
            messages.error(request, m)
    else:
        messages.success(
            request,
            f"Programación ejecutada para {ej}: {len(res['programados'])} expediente(s) asignado(s)"
            + (f" y {len(res['en_riesgo'])} en riesgo de vencer." if res["en_riesgo"] else "."),
        )
    return redirect(f"/dictamen/sesiones/programacion/?ejercicio={ej.pk}")


@login_required
@require_POST
def mover_programacion(request, pk):
    prog = get_object_or_404(ProgramacionSesion.objects.select_related("expediente__ejercicio", "sesion"), pk=pk, vigente=True)
    dest_id = (request.POST.get("sesion_destino") or "").strip()
    if not dest_id.isdigit():
        messages.error(request, "Seleccione una sesión destino válida.")
        return redirect(f"/dictamen/sesiones/programacion/?ejercicio={prog.expediente.ejercicio_id}")
    dest = get_object_or_404(SesionComite, pk=int(dest_id))
    motivo = request.POST.get("motivo", "")
    try:
        srv_prog.mover_expediente_sesion(request.user, prog, dest, motivo)
    except (ValidationError, PermissionDenied) as e:
        for m in mensajes_error(e):
            messages.error(request, m)
    else:
        messages.success(request, f"Expediente {prog.expediente.folio} movido a la sesión {dest.numero}.")
    return redirect(f"/dictamen/sesiones/programacion/?ejercicio={prog.expediente.ejercicio_id}")
