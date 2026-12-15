"""Pantallas del portal de personas beneficiarias: entrada propia (separada de la del personal), primer acceso con el
código del acuse, «Mis expedientes», detalle de un expediente propio y consulta sin cuenta con folio + código."""
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from nucleo import extensiones, montos, plazos
from nucleo.etapas import riel_etapas
from nucleo.models import Acuse

from . import cuentas

SESION_CONSULTA = "portal_consulta"


def _expediente_permitido(request, folio):
    """El expediente si es de la cuenta externa o si se abrió con folio + código en esta sesión; si no, 404."""
    if cuentas.es_externo(request.user):
        exp = cuentas.expedientes_de(request.user).filter(folio=folio).first()
    else:
        exp = None
        if request.session.get(SESION_CONSULTA) == folio:
            from nucleo.models import Expediente
            exp = Expediente.objects.filter(folio=folio).first()
    if exp is None:
        raise Http404("No existe el expediente o no es suyo.")
    return exp


def inicio(request):
    if not cuentas.es_externo(request.user):
        return redirect("portal:entrar")
    return render(request, "portal/inicio.html", {"expedientes": cuentas.expedientes_de(request.user)})


def entrar(request):
    error = ""
    if request.method == "POST":
        curp = request.POST.get("curp", "").strip().upper()
        u = authenticate(request, username=curp, password=request.POST.get("contrasena", ""))
        if u is not None and hasattr(u, "cuenta_externa"):
            login(request, u)
            return redirect("portal:inicio")
        error = "La CURP o la contraseña no son correctas (el personal de PROBOSQUE entra por su propia pantalla)."
    return render(request, "portal/entrar.html", {"error": error})


def primer_acceso(request):
    error = ""
    if request.method == "POST":
        if request.POST.get("contrasena") != request.POST.get("confirmacion"):
            error = "Las dos contraseñas no coinciden."
        else:
            try:
                u = cuentas.primer_acceso(request.POST.get("curp"), request.POST.get("codigo"), request.POST.get("contrasena", ""))
            except ValidationError as e:
                error = " ".join(e.messages)
            else:
                login(request, u, backend="django.contrib.auth.backends.ModelBackend")
                messages.success(request, "Su cuenta quedó activa. La próxima vez entre con su CURP y su contraseña.")
                return redirect("portal:inicio")
    return render(request, "portal/primer_acceso.html", {"error": error})


def consulta(request):
    error = ""
    if request.method == "POST":
        exp = cuentas.consultar(request.POST.get("folio"), request.POST.get("codigo"))
        if exp is None:
            error = "El folio o el código no coinciden."
        else:
            request.session[SESION_CONSULTA] = exp.folio
            return redirect("portal:expediente", exp.folio)
    return render(request, "portal/consulta.html", {"error": error})


# Plazos que ya no aplican una vez firmado el contrato (RU-12): los de la recepción y los de la firma. La persona solo
# ve los que siguen abiertos. U23 define el criterio general de los plazos; este es el mínimo para el portal.
PLAZOS_HASTA_LA_FIRMA = {"faltantes_ventanilla", "faltantes_direccion", "notificacion_faltantes",
                         "firma_programada", "firma_liberacion", "cita_firma"}


def plazos_abiertos(exp, cerrados=()):
    firmado = getattr(getattr(exp, "contrato", None), "firmado", False)
    return [v for u, v in plazos.vencimientos(exp).items()
            if v is not None and v.tiene_fecha and u not in cerrados and not (firmado and u in PLAZOS_HASTA_LA_FIRMA)]


def expediente(request, folio):
    exp = _expediente_permitido(request, folio)
    con_cuenta = cuentas.es_externo(request.user)
    datos = [s for s in (f(request, exp, con_cuenta) for f in extensiones.SECCIONES_PORTAL) if s]
    secciones = [render_to_string(s["plantilla"], {**s["contexto"], "exp": exp}, request=request) for s in datos]
    # «Lo que le toca» (U22, PX-10): lo que cada sección reporta como pendiente, arriba de todo.
    pendientes = [p for s in datos for p in s.get("pendientes", [])]
    proximo = next((s["proximo"] for s in datos if s.get("proximo")), None)
    cerrados = {u for s in datos for u in s.get("plazos_cerrados", ())}
    venc = plazos_abiertos(exp, cerrados)
    monto = montos.monto_si_aprobado(exp)
    es_peg = exp.programa.clave == "PEG"
    usa_superficie = bool(getattr(exp.programa, "usa_superficie", exp.programa.usa_poligono))
    resumen_pagos_peg = next((s["resumen_pagos_peg"] for s in datos if s.get("resumen_pagos_peg")), None)
    return render(request, "portal/expediente.html", {
        "pendientes": pendientes, "proximo": proximo,
        "exp": exp, "monto": monto, "vencimientos": venc,
        "acuses": exp.acuses.exclude(tipo="alta_portal").order_by("fecha_hora"),
        "notificaciones": exp.notificaciones.filter(notificada_en__isnull=False).order_by("notificada_en"),
        "con_cuenta": con_cuenta, "secciones": secciones, "riel_etapas": riel_etapas(exp.estado),
        "es_peg": es_peg,
        "etiqueta_predio": "Predio" if usa_superficie else "Núcleo agrario",
        "resumen_pagos_peg": resumen_pagos_peg,
    })


@xframe_options_sameorigin
def acuse(request, folio, acuse_folio):
    exp = _expediente_permitido(request, folio)
    a = Acuse.objects.filter(expediente=exp, folio=acuse_folio).exclude(tipo="alta_portal").first()
    if a is None or not a.archivo:
        raise Http404("No existe el acuse.")
    return FileResponse(a.archivo.open("rb"), content_type="application/pdf", filename=f"{a.folio}.pdf")


def expediente_digital(request, folio):
    """Expediente digital del portal: solo documentos y acuses del propio expediente (HU-8.8)."""
    from django.urls import reverse
    from nucleo import expediente_digital as ed

    exp = _expediente_permitido(request, folio)
    arbol = ed.arbol_expediente(exp, para_portal=True)
    total = sum(len(g["elementos"]) for g in arbol)
    return render(request, "nucleo/expediente_digital.html", {
        "exp": exp,
        "arbol": arbol,
        "total_elementos": total,
        "para_portal": True,
        "plantilla_base": "portal/base.html",
        "url_zip": reverse("portal:expediente_digital_zip", args=[exp.folio]),
        "formatos_estandar": {},
    })


def expediente_digital_zip(request, folio):
    """Descarga ZIP del expediente propio desde el portal (HU-8.8)."""
    from django.http import HttpResponse
    from nucleo import expediente_digital as ed

    exp = _expediente_permitido(request, folio)
    contenido = ed.exportar_expediente_zip(exp, para_portal=True)
    resp = HttpResponse(contenido, content_type="application/zip")
    resp["Content-Disposition"] = f'attachment; filename="Expediente_{exp.folio}.zip"'
    return resp


@xframe_options_sameorigin
def documento(request, folio, pk):
    """Descarga/visualización de un documento perteneciente al expediente del portal (HU-8.8)."""
    from pathlib import Path
    from nucleo.models import Documento

    exp = _expediente_permitido(request, folio)
    doc = Documento.objects.filter(pk=pk, expediente=exp).first()
    if doc is None or not doc.archivo:
        raise Http404("No existe el documento.")
    adjunto = request.GET.get("descargar") in ("1", "si", "sí")
    return FileResponse(doc.archivo.open("rb"), filename=Path(doc.archivo.name).name, as_attachment=adjunto)


@require_POST
def salir(request):
    request.session.pop(SESION_CONSULTA, None)
    logout(request)
    return redirect("portal:entrar")
