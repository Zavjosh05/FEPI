"""HU-2.3 · Acciones de la sesión de aprobación: propuesta de listados, ajuste del Comité y acta."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from django.db.models import Count

from nucleo.models import Expediente

from .. import aprobacion
from .. import sesiones as servicio_sesiones
from ..formularios.aprobacion import ActaForm, AjusteForm, PropuestaForm
from ..models import ResolucionSesion, ResultadoListado
from .comun import mensajes_error
from .sesiones import _sesion


def contexto_sesion(request, sesion):
    from .. import documentos as srv_docs

    resoluciones = list(sesion.resoluciones.select_related(
        "expediente__predio", "expediente__solicitante", "expediente__persona_beneficiaria",
        "expediente__dictamen_tecnico", "expediente__dictamen_juridico",
    ))
    for r in resoluciones:
        dt = getattr(r.expediente, "dictamen_tecnico", None)
        dj = getattr(r.expediente, "dictamen_juridico", None)
        r.fundamentacion_tecnica = srv_docs.fundamentacion_tecnica(dt)["resumen_linea"] if dt else ""
        r.fundamentacion_juridica = srv_docs.fundamentacion_juridica(dj)["resumen_linea"] if dj else ""
    totales = Expediente.objects.filter(ejercicio=sesion.ejercicio).aggregate(
        registradas=Count("pk"), solicitantes=Count("solicitante", distinct=True))
    return {
        **totales,
        "en_sesion": len(resoluciones),
        "balance": aprobacion.balance(sesion, resoluciones),
        "plantilla_tipo": "dictamen/aprobacion/_listados.html",
        "listados": [(valor, etiqueta, [x for x in resoluciones if x.resultado == valor])
                     for valor, etiqueta in ResultadoListado.choices],
        "hay_resoluciones": bool(resoluciones), "form_propuesta": PropuestaForm(initial={"presupuesto": sesion.presupuesto}),
        "form_acta": ActaForm(integrantes=servicio_sesiones.integrantes_sesion(sesion)),
        "integrantes_acta": servicio_sesiones.integrantes_sesion(sesion),
        "quorum_minimo": (servicio_sesiones.calcular_quorum(sesion, []) or {}).get("minimo"),
        "detalle_acta": (sesion.integrantes or {}).get("acta_detalle", {}), "monto_ha": aprobacion.monto_por_hectarea(sesion.ejercicio),
        "resultados_listado": ResultadoListado.choices,
    }


def _intentar(request, accion, exito):
    try:
        resultado = accion()
    except (ValidationError, PermissionDenied) as e:
        for m in mensajes_error(e):
            messages.error(request, m)
        return None
    messages.success(request, exito(resultado) if callable(exito) else exito)
    return resultado


@login_required
@require_POST
def proponer(request, pk):
    sesion = _sesion(request, pk)
    form = PropuestaForm(request.POST)
    if not form.is_valid():
        for err in form.non_field_errors():
            messages.error(request, err)
        for campo, errs in form.errors.items():
            if campo != "__all__":
                for err in errs:
                    messages.error(request, err)
        return redirect("dictamen:sesion", pk)
    presupuesto = form.cleaned_data.get("presupuesto")
    _intentar(request, lambda: aprobacion.proponer_listados(
        request.user, sesion, presupuesto, sin_tope=form.cleaned_data["confirmar_sin_presupuesto"]),
              lambda r: f"Propuesta de listados generada ({len(r)} solicitudes dictaminadas).")
    return redirect("dictamen:sesion", pk)


@login_required
@require_POST
def ajustar(request, pk, resolucion):
    sesion = _sesion(request, pk)
    r = get_object_or_404(ResolucionSesion, pk=resolucion, sesion=sesion)
    form = AjusteForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Indique el listado, el lugar y el motivo del ajuste.")
    else:
        d = form.cleaned_data
        _intentar(request, lambda: aprobacion.ajustar(request.user, r, d["resultado"], d.get("orden"), d["motivo"]),
                  f"Ajuste del Comité registrado para {r.expediente.folio}.")
    return redirect("dictamen:sesion", pk)


@login_required
@require_POST
def acta(request, pk):
    sesion = _sesion(request, pk)
    form = ActaForm(request.POST, integrantes=servicio_sesiones.integrantes_sesion(sesion))
    if not form.is_valid():
        for campo, errs in form.errors.items():
            etiqueta = form.fields[campo].label if campo in form.fields else ""
            for err in errs:
                messages.error(request, f"{etiqueta}: {err}" if etiqueta else err)
        return redirect("dictamen:sesion", pk)
    d = form.cleaned_data
    no_aprobado = d["sentido"] == "no_aprobado"
    _intentar(request, lambda: aprobacion.registrar_acta(
        request.user, sesion, d.get("autoriza_publicacion", False), d.get("observaciones", ""), **form.para_servicio(),
    ), lambda a: f"Acta registrada (acuse {a.folio}); " + (
        "los listados no se aprobaron y las solicitudes siguen dictaminadas." if no_aprobado
        else "los expedientes pasaron a sus listados."))
    return redirect("dictamen:sesion", pk)
