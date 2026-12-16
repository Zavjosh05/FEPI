import mimetypes
import secrets
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash, views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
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
        from convocatorias.models import Convocatoria, EstadoConvocatoria, ResultadoEjercicio

        convs = {
            c.programa.clave: c
            for c in Convocatoria.objects.filter(estado=EstadoConvocatoria.PUBLICADA)
            .select_related("programa")
            .order_by("anio")
        }
        contexto["programas_entrada"] = [
            {"clave": mostrada, "clave_url": clave, "nombre": nombre, "ejercicio": ejercicios.get(clave),
             "convocatoria": convs.get(clave),
             "en_vigor": ejercicios[clave].en_vigor(hoy) if clave in ejercicios else None,
             "por_iniciar": clave in ejercicios and bool(ejercicios[clave].fecha_inicio)
             and hoy < ejercicios[clave].fecha_inicio}
            for clave, mostrada, nombre in PROGRAMAS_ENTRADA]
        contexto["convocatorias_abiertas"] = sum(
            1 for c in convs.values()
            if not c.motivo_sin_recepcion(hoy)
        )
        contexto["anios_historico"] = ResultadoEjercicio.objects.values("anio").distinct().count()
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
    """Vista móvil del técnico de campo: solo sus visitas asignadas (HU-8.4 / HU-8.6)."""
    from recepcion import campo as srv_campo
    from recepcion.models import EstadoVisita

    visitas = list(srv_campo.visitas_de_tecnico(request.user))  # por cita, la más próxima primero
    cerradas = [v for v in visitas if v.estado != EstadoVisita.ASIGNADA]
    return render(request, "nucleo/campo_inicio.html", {
        "por_hacer": [v for v in visitas if v.estado == EstadoVisita.ASIGNADA], "cerradas": cerradas[::-1],
        "reasignadas": srv_campo.visitas_reasignadas_de(request.user),
        "cola": srv_campo.estado_cola(request.user),
        "disponibles": srv_campo.visitas_disponibles(request.user),
        "hoy_iso": timezone.localdate().isoformat(),
    })


@exigir_permiso("ver_mis_visitas")
def vista_campo_visita(request, pk):
    """Pantalla móvil para levantar polígono, coordenadas UTM 14N, fotos y cerrar visita (HU-8.6 · Paso 19)."""
    from recepcion import campo as srv_campo, formularios_dinamicos
    from recepcion.models import ResultadoVisita

    from recepcion.models import MotivoCorreccion, RespuestaCampo, TipoCobertura

    visita = srv_campo.obtener_visita_tecnico(request.user, pk)
    exp = visita.expediente
    cfg_vis = formularios_dinamicos.config_visita_campo(exp.ejercicio)
    valores = {
        "vertices_json": "[]",
        "fecha_realizada": timezone.localdate().isoformat(),
        "resultado": "",
        "observaciones": "",
        "motivo_correccion_tipo": visita.motivo_correccion_tipo,
        "motivo_correccion": visita.motivo_correccion,
        "densidad_pct": "",
        "edad_estimada_anios": "",
        "tipo_cobertura": "",
    }
    criterios_campo = srv_campo.criterios_de_campo(exp) if visita.estado == "asignada" else []
    confirmaciones = {}
    errores_campo = {}
    errores_generales = []

    if request.method == "POST":
        for clave in valores:
            if clave in request.POST:
                valores[clave] = request.POST.get(clave, "")
        confirmaciones = {c["clave"]: request.POST.get(f"conf-{c['clave']}", "") for c in criterios_campo}
        fotos = request.FILES.getlist("fotos")
        desc_foto = (request.POST.get("fotos_descripcion") or "").strip()
        fotos_meta = [{"descripcion": desc_foto} for _ in fotos]
        try:
            res = srv_campo.cerrar_visita_campo(
                request.user,
                visita,
                fecha_realizada=request.POST.get("fecha_realizada"),
                resultado=request.POST.get("resultado") or ResultadoVisita.COINCIDE,
                vertices_json=request.POST.get("vertices_json"),
                observaciones=request.POST.get("observaciones", ""),
                fotos=fotos,
                fotos_meta=fotos_meta,
                motivo_correccion_tipo=request.POST.get("motivo_correccion_tipo"),
                motivo_correccion=request.POST.get("motivo_correccion"),
                confirmaciones=confirmaciones if criterios_campo else None,
                densidad_pct=request.POST.get("densidad_pct", ""),
                edad_estimada_anios=request.POST.get("edad_estimada_anios", ""),
                tipo_cobertura=request.POST.get("tipo_cobertura", ""),
            )
            const = res.get("constancia")
            if const:
                messages.success(
                    request,
                    f"Visita cerrada. Constancia {const.folio}, GeoJSON, KML y Shapefile (.zip) adjuntados al expediente.",
                )
            else:
                messages.warning(request, "Visita registrada como «No verificado».")
            return redirect("nucleo:campo_visita", pk=visita.pk)
        except PermissionDenied as exc:
            errores_generales = [str(exc)]
        except ValidationError as exc:
            if hasattr(exc, "error_dict"):
                errores_campo = {campo: [str(m) for e in lista for m in e.messages]
                                 for campo, lista in exc.error_dict.items()}
            else:
                errores_generales = list(exc.messages)
        # B-12: un solo aviso flotante; el detalle va junto al mapa o junto al campo
        messages.error(request, "No se pudo cerrar la visita: revise los avisos marcados en el formulario.")

    coordenadas, archivos = [], {"poligono": [], "fotos": []}
    if visita.estado != "asignada":
        from recepcion import exportar_poligono

        archivos = srv_campo.archivos_de_visita(visita)
        if visita.poligono_id:
            coordenadas = exportar_poligono.tabla_coordenadas(visita.poligono.geom)
    return render(request, "nucleo/campo_visita.html", {
        "visita": visita,
        "exp": exp,
        "coordenadas": coordenadas,
        "archivos": archivos,
        "hoy_iso": timezone.localdate().isoformat(),
        "resultados_choices": ResultadoVisita.choices,
        "umbral_pct": cfg_vis.get("umbral_diferencia_superficie_pct", 10),
        "valores": valores,
        "errores_campo": errores_campo,
        "errores_generales": errores_generales,
        "pide_motivo": visita.estado == "asignada" and srv_campo.requiere_motivo_correccion(visita),
        "motivos_correccion": MotivoCorreccion.choices,
        "criterios_campo": [{**c, "respuesta": confirmaciones.get(c["clave"], "")} for c in criterios_campo],
        "respuestas_campo": RespuestaCampo.choices,
        "tipos_cobertura": TipoCobertura.choices,
        "confirmaciones_cerrada": _confirmaciones_cerrada(visita),
    })


def _confirmaciones_cerrada(visita):
    """B-06 · Respuestas de campo de una visita cerrada, para mostrarlas en /campo/."""
    from dictamen.tecnico import criterios_confirmar_en_campo
    from recepcion.models import RespuestaCampo

    if visita.estado == "asignada" or not visita.confirmaciones:
        return []
    etiquetas = dict(RespuestaCampo.choices)
    return [{"texto": c["texto"], "respuesta": etiquetas.get(visita.confirmaciones.get(c["clave"]), "Sin respuesta")}
            for c in criterios_confirmar_en_campo(visita.expediente)]


@login_required
def programar_visita_vista(request, folio):
    """B-03 · Asigna la visita de campo (o pide la corrección del polígono con su motivo) desde «Ubicación»."""
    from nucleo.models import Expediente
    from recepcion import campo as srv_campo
    from recepcion.forms import AsignarTecnicoForm

    exp = get_object_or_404(Expediente, folio=folio)
    if not puede_ver_expediente(request.user, exp):
        raise Http404
    destino = reverse("recepcion:expediente", args=[folio]) + "?pestana=ubicacion"
    if request.method != "POST":
        return redirect(destino)
    if request.POST.get("modo") == "cola":
        # B-05: publicar en la cola de técnicos; la fecha y el lugar son una propuesta que el técnico confirma
        from datetime import date as _date

        try:
            fecha = _date.fromisoformat((request.POST.get("fecha_programada") or "").strip())
        except ValueError:
            fecha = None
        try:
            srv_campo.publicar_en_cola(
                request.user, exp, fecha=fecha, lugar=request.POST.get("lugar_reunion", ""),
                motivo_correccion_tipo=request.POST.get("motivo_correccion_tipo", ""),
                motivo_correccion=request.POST.get("motivo_correccion", ""),
            )
        except (ValidationError, PermissionDenied) as exc:
            for m in (exc.messages if hasattr(exc, "messages") else [str(exc)]):
                messages.error(request, m)
        else:
            messages.success(request, "Visita publicada en la cola de técnicos de la Delegación.")
        return redirect(destino)
    form = AsignarTecnicoForm(request.POST, expediente=exp)
    if not form.is_valid():
        for errores in form.errors.values():
            for m in errores:
                messages.error(request, m)
        return redirect(destino)
    d = form.cleaned_data
    try:
        visita = srv_campo.programar_visita(
            request.user, exp, tecnico=d["tecnico"], fecha=d["fecha_programada"], lugar=d["lugar_reunion"],
            motivo_correccion_tipo=request.POST.get("motivo_correccion_tipo", ""),
            motivo_correccion=request.POST.get("motivo_correccion", ""),
        )
    except (ValidationError, PermissionDenied) as exc:
        for m in (exc.messages if hasattr(exc, "messages") else [str(exc)]):
            messages.error(request, m)
    else:
        if visita.motivo_correccion_tipo:
            messages.success(request, f"Corrección del polígono solicitada: visita asignada a {visita.tecnico.nombre} "
                                      f"para el {visita.fecha_programada:%d/%m/%Y}.")
        else:
            messages.success(request, f"Visita de campo asignada a {visita.tecnico.nombre} para el "
                                      f"{visita.fecha_programada:%d/%m/%Y}.")
    return redirect(destino)


@exigir_permiso("ver_mis_visitas")
def campo_tomar_visita(request, pk):
    """B-05 · El técnico toma una visita de la cola (confirma o ajusta la fecha y el lugar propuestos)."""
    from recepcion import campo as srv_campo

    if request.method != "POST":
        return redirect("nucleo:campo_inicio")
    try:
        visita = srv_campo.tomar_visita(
            request.user, pk, fecha=request.POST.get("fecha_programada", ""), lugar=request.POST.get("lugar_reunion", ""),
        )
    except (ValidationError, PermissionDenied) as exc:
        for m in (exc.messages if hasattr(exc, "messages") else [str(exc)]):
            messages.error(request, m)
        return redirect("nucleo:campo_inicio")
    messages.success(request, f"Tomó la visita de {visita.expediente.folio} para el {visita.fecha_programada:%d/%m/%Y}.")
    return redirect("nucleo:campo_visita", pk=visita.pk)


@exigir_permiso("ver_mis_visitas")
def campo_liberar_visita(request, pk):
    """B-05 · El técnico devuelve a la cola una visita que tomó y no ha realizado."""
    from recepcion import campo as srv_campo

    if request.method == "POST":
        try:
            srv_campo.liberar_visita(request.user, pk, request.POST.get("motivo", ""))
        except (ValidationError, PermissionDenied) as exc:
            for m in (exc.messages if hasattr(exc, "messages") else [str(exc)]):
                messages.error(request, m)
        else:
            messages.success(request, "La visita volvió a la cola de técnicos.")
    return redirect("nucleo:campo_inicio")


@exigir_permiso("ver_mis_visitas")
def campo_disponibilidad(request):
    """B-05 · «Disponible / No disponible» del técnico para la cola de visitas."""
    from recepcion import campo as srv_campo

    if request.method == "POST":
        try:
            tec = srv_campo.cambiar_disponibilidad(request.user, request.POST.get("disponible") == "1")
        except PermissionDenied as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Quedó como «Disponible»." if tec.disponible else "Quedó como «No disponible».")
    return redirect("nucleo:campo_inicio")


def _respuesta_json(datos, estado=200):
    from django.http import JsonResponse

    return JsonResponse(datos, status=estado, json_dumps_params={"ensure_ascii": False})


@exigir_permiso("ver_mis_visitas")
def campo_poligonos_json(request, pk):
    """B-01/B-04 · Capas del mapa de /campo/ (municipio, terreno declarado y polígono levantado) para el técnico de la
    visita, aunque el expediente ya no le sea visible por otra vía."""
    import json as _json

    from recepcion import campo as srv_campo, geometria, servicios as srv_recepcion

    visita = srv_campo.obtener_visita_tecnico(request.user, pk)
    exp = visita.expediente
    municipio = exp.predio.municipio
    geom_decl, doc_decl = srv_recepcion.geometria_terreno_declarado(exp)
    terreno = None
    if geom_decl is not None:
        terreno = {"type": "Feature", "geometry": _json.loads(geom_decl.geojson),
                   "properties": {"nombre": doc_decl.nombre if doc_decl else "Terreno declarado",
                                  "superficie_ha": float(geometria.superficie_ha(geom_decl))}}
    levantado = None
    if visita.poligono_id:
        levantado = {"type": "Feature", "geometry": _json.loads(visita.poligono.geom.geojson),
                     "properties": {"superficie_ha": float(visita.poligono.superficie_ha)}}
    return _respuesta_json({
        "municipio": {"type": "Feature", "geometry": _json.loads(municipio.geom.geojson),
                      "properties": {"nombre": municipio.nombre}},
        "terreno_declarado": terreno,
        "levantado": levantado,
    })


@exigir_permiso("ver_mis_visitas")
def campo_terreno_json(request, pk):
    """B-01 · Vértices del terreno declarado por la persona para usarlos como base del levantamiento."""
    from recepcion import campo as srv_campo

    visita = srv_campo.obtener_visita_tecnico(request.user, pk)
    try:
        vertices, doc = srv_campo.terreno_declarado_vertices(visita)
    except ValidationError as exc:
        return _respuesta_json({"error": " ".join(exc.messages)}, 400)
    return _respuesta_json({"vertices": vertices, "nombre": doc.nombre if doc else ""})


@exigir_permiso("ver_mis_visitas")
def campo_importar_vertices(request, pk):
    """B-01 · Lee un GeoJSON, KML, Shapefile .zip o CSV de puntos y devuelve sus vértices (no guarda nada)."""
    from recepcion import campo as srv_campo

    if request.method != "POST":
        return _respuesta_json({"error": "Use el botón «Importar archivo»."}, 405)
    visita = srv_campo.obtener_visita_tecnico(request.user, pk)
    if visita.estado != "asignada":
        return _respuesta_json({"error": "Esta visita técnica ya fue cerrada."}, 400)
    archivo = request.FILES.get("archivo")
    if archivo is None:
        return _respuesta_json({"error": "Elija el archivo con el polígono o los puntos."}, 400)
    try:
        vertices = srv_campo.vertices_desde_archivo(archivo)
    except ValidationError as exc:
        return _respuesta_json({"error": " ".join(exc.messages)}, 400)
    return _respuesta_json({"vertices": vertices, "nombre": archivo.name})


@exigir_permiso("ver_mis_verificaciones")
def vista_verificador(request):
    """Vista móvil del verificador de cumplimiento: solo las verificaciones asignadas (HU-8.4 / HU-8.7)."""
    from ejecucion import verificador_campo

    from . import asignacion as srv_asig

    return render(request, "nucleo/verificacion_inicio.html", {
        "expedientes": verificador_campo.expedientes_de_verificador(request.user),
        "disponibles": srv_asig.verificaciones_disponibles(request.user),
    })


@exigir_permiso("ver_mis_verificaciones")
def tomar_verificacion_vista(request, folio):
    """B-05 · El verificador toma una verificación de la cola de su Delegación."""
    from nucleo.models import Expediente

    from . import asignacion as srv_asig

    if request.method == "POST":
        exp = get_object_or_404(Expediente, folio=folio)
        try:
            srv_asig.tomar_verificacion(request.user, exp)
        except (ValidationError, PermissionDenied) as exc:
            for m in (exc.messages if hasattr(exc, "messages") else [str(exc)]):
                messages.error(request, m)
        else:
            messages.success(request, f"Tomó la verificación de {exp.folio}.")
            return redirect("nucleo:verificacion_detalle", folio=exp.folio)
    return redirect("nucleo:verificacion_inicio")


@exigir_permiso("ver_mis_verificaciones")
def vista_verificador_detalle(request, folio):
    """Pantalla del verificador para comprobar compromisos, medir superficie en mapa, adjuntar fotos y emitir Acta PDF (HU-8.7)."""
    from ejecucion import verificacion as srv_verif, verificador_campo

    exp = verificador_campo.obtener_expediente_verificador(request.user, folio)
    comp = verificador_campo.compromisos_del_expediente(exp)
    puede_reg, motivo_no = srv_verif.puede_registrar(request.user, exp)

    pendiente = srv_verif.por_aclarar(exp)
    anteriores = {i["clave"]: i for i in pendiente.datos["lista_comprobacion"]} if pendiente else {}
    for it in comp["items"]:
        ck = it["clave"]
        if request.method == "POST":
            it.update(estado=request.POST.get(f"comp_estado_{ck}", ""),
                      cantidad=request.POST.get(f"comp_cant_{ck}", ""),
                      nota=request.POST.get(f"comp_nota_{ck}", ""))
        elif ck in anteriores:
            it.update(anteriores[ck])

    if request.method == "POST":
        try:
            res = verificador_campo.registrar_verificacion_desde_campo(
                request.user,
                exp,
                fecha_visita=request.POST.get("fecha_visita"),
                superficie_verificada=request.POST.get("superficie_verificada"),
                vertices_json=request.POST.get("vertices_json"),
                sobrevivencia=request.POST.get("sobrevivencia"),
                lista_comprobacion=comp["items"],
                aclaracion_de=request.POST.get("aclaracion_de", ""),
                observaciones=request.POST.get("observaciones", ""),
                fotos=request.FILES.getlist("fotos"),
            )
            if res["verificacion"]:
                messages.success(request, f"Acta {res['acta'].folio} generada "
                                 f"({res['verificacion'].get_resultado_display()}).")
            return redirect("nucleo:verificacion_detalle", folio=exp.folio)
        except (ValidationError, PermissionDenied) as exc:
            msgs = exc.messages if hasattr(exc, "messages") else [str(exc)]
            for m in msgs:
                messages.error(request, m)

    return render(request, "nucleo/verificacion_detalle.html", {
        "exp": exp,
        "compromisos": comp,
        "pendiente": pendiente,
        "estados_comprobacion": verificador_campo.ESTADOS_COMPROBACION,
        "puede_registrar": puede_reg,
        "motivo_no": motivo_no,
        "verificacion_vigente": srv_verif.vigente(exp),
        "hoy_iso": timezone.localdate().isoformat(),
    })


_ALCANCES_BANDEJA = ("bandeja", "todos", "mios", "sin_asignar", "unidad", "actuar", "cola", "espera", "enviados")


def _filtros_de_vista(request, clave):
    # Las pestañas simples ya tienen nombre. Los permisos se vuelven a validar en ver_bandeja.
    if clave in _ALCANCES_BANDEJA:
        return {"alcance": clave}
    return request.session.get("vistas_bandeja", {}).get(clave, {})


def _guardar_vista(request, filtros):
    """Conservar solo las últimas consultas de esta sesión. Dos pestañas pueden volver a listas distintas."""
    alcance = filtros["alcance"]
    con_filtros = any(valor for campo, valor in filtros.items()
                      if campo not in ("alcance", "orden") and not (campo == "programa" and valor == "todos"))
    if alcance in _ALCANCES_BANDEJA and filtros["orden"] in ("", "plazo") and not con_filtros:
        return alcance
    vistas = request.session.get("vistas_bandeja", {})
    for clave, datos in vistas.items():
        if datos == filtros:
            return clave
    clave = secrets.token_urlsafe(12)
    vistas[clave] = filtros
    request.session["vistas_bandeja"] = dict(list(vistas.items())[-12:])
    return clave


def _volver_a_bandeja(request):
    """Solo se vuelve a una lista de la sesión actual, nunca a un destino enviado por el formulario."""
    clave = request.POST.get("vista", "")
    if not _filtros_de_vista(request, clave):
        return redirect("nucleo:bandeja")
    pagina = request.POST.get("pagina", "")
    params = {"vista": clave}
    if pagina.isdecimal() and len(pagina) <= 8:
        params["pagina"] = pagina
    return redirect(reverse("nucleo:bandeja", query=params))


@login_required
def ver_bandeja(request):
    """Bandeja operativa con pestañas («Mis pendientes», «Sin asignar», «De mi unidad»), filtros combinables
    por sesión, paginación y control de carga por persona (HU-8.5 · Paso 18)."""
    from django.core.paginator import Paginator
    from recepcion import campo as srv_campo_cola

    from . import asignacion as srv_asig, avisos as srv_avisos, etapas as srv_etapas, tareas
    from .models import Asignacion, Municipio, Usuario

    es_jefe = getattr(request.user, "es_titular", False) or getattr(request.user, "es_administrador", False)
    # El texto libre se envía por POST. Los enlaces guardan solo la referencia opaca y la página.
    datos = request.POST if request.method == "POST" else request.GET
    if request.method == "GET" and "vista" in request.GET:
        datos = _filtros_de_vista(request, request.GET["vista"])
    alcance = datos.get("alcance", "bandeja")[:32]
    if alcance not in _ALCANCES_BANDEJA:
        alcance = "bandeja"
    if alcance in ("sin_asignar", "unidad") and not es_jefe:
        alcance = "mios"
    # Una pestaña por programa más «Todos» (W-68, P-160). Sin pestaña elegida se abre la última de la sesión.
    visibles_base = expedientes_visibles(request.user)
    programas = list(Programa.objects.filter(ejercicios__expedientes__in=visibles_base).distinct().order_by("pk"))
    claves_programa = [p.clave for p in programas]
    programa = datos.get("programa", "").strip()[:64]
    if programa != "todos" and programa not in claves_programa:
        programa = request.session.get("bandeja_programa", "") if request.method == "GET" else ""
        if programa != "todos" and programa not in claves_programa:
            programa = "todos"
    elif "programa" in datos:
        request.session["bandeja_programa"] = programa
    # Con un solo programa no hay pestañas: su bandeja se abre directo, sin contar como filtro en la vista guardada.
    programa_guardado = programa
    if len(claves_programa) == 1:
        programa, programa_guardado = claves_programa[0], "todos"
    grupos = {str(numero): numero for numero, _ in srv_etapas.GRUPOS_BANDEJA}
    etapa_filtro = grupos.get(datos.get("etapa", "").strip())
    estado = datos.get("estado", "").strip()[:64]
    municipio = datos.get("municipio", "").strip()[:64]
    plazo = datos.get("plazo", "").strip()[:64]
    prioridad = datos.get("prioridad", "").strip()[:64]
    asignado_a = datos.get("asignado_a", "").strip()[:64]
    orden = datos.get("orden", "").strip()[:64]
    if orden not in ("", "plazo", "recientes", "antiguos", "prioridad", "etapa"):
        orden = ""
    # En la pestaña de un programa, el orden recomendado es por etapa; en «Todos», por plazo (P-164).
    orden_efectivo = orden or ("plazo" if programa == "todos" else "etapa")
    q = datos.get("q", "").strip()[:200]

    plazos_visibles = srv_avisos.plazos_visibles(request.user)
    request._avisos_plazo_cache = [f for f in plazos_visibles if f["situacion"] in srv_avisos.SITUACIONES]
    # Un folio puede tener un plazo vencido y otro próximo. El filtro decide qué fecha se muestra y ordena.
    situacion = {"vencido": "vencido", "por_vencer": "por vencer"}.get(plazo)
    mapa_venc = {}
    for fila in plazos_visibles:
        if not situacion or fila["situacion"] == situacion:
            mapa_venc.setdefault(fila["expediente"].pk, fila)

    def filtrar(qs):
        if estado:
            qs = qs.filter(estado__clave=estado)
        if municipio.isdigit():
            qs = qs.filter(predio__municipio_id=int(municipio))
        if prioridad == "refrendo":
            qs = qs.filter(es_refrendo=True)
        elif prioridad == "normal":
            qs = qs.filter(es_refrendo=False)
        if asignado_a.isdigit():
            qs = qs.filter(responsable_actual_id=int(asignado_a))
        if situacion:
            qs = qs.filter(pk__in=mapa_venc.keys())
        if q:
            qs = qs.filter(Q(folio__icontains=q) | Q(predio__nombre__icontains=q) | Q(solicitante__nombre__icontains=q)
                           | Q(predio__municipio__nombre__icontains=q))
        return qs

    # Incluso quien administra todos los programas consulta la lista sin tener que dictaminarla de nuevo.
    pendientes = bandeja(request.user).exclude(estado__clave=srv_etapas.ESPERA_COMITE)
    por_atender = filtrar(srv_asig.con_asignacion_actual(pendientes, request.user))
    todos = filtrar(srv_asig.con_asignacion_actual(visibles_base, request.user))
    tareas_firma = tareas.tras_firma(request.user, todos)
    if tareas_firma:
        por_atender = por_atender | todos.filter(pk__in=tareas_firma)
    # Pendientes por atender de cada pestaña, con los demás filtros aplicados.
    por_programa = dict(por_atender.values_list("pk", "ejercicio__programa__clave"))
    cuentas_programa = {clave: 0 for clave in claves_programa}
    for clave in por_programa.values():
        cuentas_programa[clave] = cuentas_programa.get(clave, 0) + 1
    if programa != "todos":
        por_atender = por_atender.filter(ejercicio__programa__clave=programa)
        todos = todos.filter(ejercicio__programa__clave=programa)
    mis_pendientes = todos.filter(responsable_actual_id=request.user.pk, estado__final=False)
    sin_asignar = por_atender.filter(
        etapa_actual__isnull=False, responsable_actual_id__isnull=True,
    ) if es_jefe else por_atender.none()
    de_mi_unidad = por_atender if es_jefe else por_atender.none()

    mapa_alcances = {
        "bandeja": por_atender,
        "mios": mis_pendientes,
        "sin_asignar": sin_asignar,
        "unidad": de_mi_unidad,
        "todos": todos,
        **tareas.grupos(request.user, por_atender, todos),
    }
    qs = tareas.datos_lista(mapa_alcances[alcance], alcance, por_atender)

    if orden_efectivo == "recientes":
        lista_ordenada = list(qs.order_by("-fecha_recepcion", "-id"))
    elif orden_efectivo == "antiguos":
        lista_ordenada = list(qs.order_by("fecha_recepcion", "id"))
    elif orden_efectivo == "prioridad":
        lista_ordenada = list(qs.order_by("-es_refrendo", "estado__orden", "fecha_recepcion"))
    elif orden_efectivo == "etapa":
        # Etapa del trámite (Recepción a Cierre), estado en el flujo, plazo más próximo y recepción (P-164).
        from datetime import date as _date
        lejos = _date(9999, 12, 31)
        lista_ordenada = sorted(
            qs.select_related("estado"),
            key=lambda e: (srv_etapas.ORDEN_GRUPO[srv_etapas.etapa_de(e.estado)[0]], e.estado.orden,
                           mapa_venc[e.pk]["indicador"].fecha if e.pk in mapa_venc else lejos, e.fecha_recepcion, e.pk),
        )
    else:
        # Orden por defecto (HU-8.5): plazo más próximo primero, luego etapa y recepción
        from datetime import date as _date
        lejos = _date(9999, 12, 31)
        lista_ordenada = sorted(
            qs.order_by("estado__orden", "fecha_recepcion"),
            key=lambda e: (mapa_venc[e.pk]["indicador"].fecha if e.pk in mapa_venc else lejos, e.estado.orden, e.fecha_recepcion),
        )

    # Conteo por etapa del programa abierto (P-162); el filtro de etapa se aplica después de contar.
    cuentas_etapa = {numero: 0 for numero, _ in srv_etapas.GRUPOS_BANDEJA}
    for e in lista_ordenada:
        cuentas_etapa[srv_etapas.etapa_de(e.estado)[0]] += 1
    total_sin_etapa = len(lista_ordenada)
    if etapa_filtro:
        lista_ordenada = [e for e in lista_ordenada if srv_etapas.etapa_de(e.estado)[0] == etapa_filtro]

    tam_pag = int(srv_asig.config_asignacion().get("paginacion_bandeja", 25))
    seguir = request.GET.get("seguir")
    if seguir:
        regreso = request.session.get("regresos_bandeja", {}).get(seguir)
        if regreso and regreso["vista"] == request.GET.get("vista") and datos:
            destino = tareas.continuar(lista_ordenada, seguir, regreso["fila"], regreso["vista"], tam_pag)
            if destino:
                return redirect(destino)
            messages.info(request, "Llegó al final de los resultados de esta lista.")
        else:
            messages.info(request, "La lista anterior ya no está disponible. Vuelva a seleccionar los filtros.")
    pagina_obj = Paginator(lista_ordenada, tam_pag).get_page(request.GET.get("pagina"))
    exp_pagina = list(pagina_obj.object_list)

    # Anotar la asignación vigente actual en cada expediente de la página
    asigs_pag = {
        (a.expediente_id, a.etapa): a
        for a in Asignacion.objects.filter(
            expediente_id__in=[e.pk for e in exp_pagina], unidad_id=request.user.unidad_id, vigente=True,
        ).select_related("responsable")
    }
    envios = {}
    if alcance == "enviados":
        # Una entrega por folio aunque se haya devuelto y enviado varias veces.
        ultimos = (tareas.envios_propios(request.user).filter(expediente_id__in=[e.pk for e in exp_pagina])
                   .select_related("acuse").order_by("expediente_id", "-fecha_hora", "-pk").distinct("expediente_id"))
        envios = {ev.expediente_id: ev for ev in ultimos}
    lugares_espera = tareas.lugares_espera(exp_pagina)
    for e in exp_pagina:
        e.asignacion_actual = asigs_pag.get((e.pk, e.etapa_actual))
        e.lugar_espera = lugares_espera.get(e.pk)
        e.plazo_visible = mapa_venc.get(e.pk)
        e.grupo_tarea, e.tarea_actual = tareas.tarea_fila(e, request.user, alcance, tareas_firma)
        e.riel = srv_etapas.riel_etapas(e.estado)
        e.etapa_num, e.etapa_situacion = srv_etapas.etapa_de(e.estado)
        e.etapa_nombre = srv_etapas.nombre_etapa(e.etapa_num)
        e.etapa_cuenta = cuentas_etapa[e.etapa_num]
        if e.pk in envios:
            e.ultimo_envio = envios[e.pk]
            e.accion_enviada = tareas.ENTREGAS[e.ultimo_envio.tipo]

    municipios_filtro = Municipio.objects.filter(predios__expedientes__in=visibles_base).distinct().order_by("nombre")
    personal_unidad = (
        Usuario.objects.filter(is_active=True, unidad=request.user.unidad, cuenta_externa__isnull=True).order_by("first_name", "username")
        if request.user.unidad_id
        else Usuario.objects.none()
    )

    contexto = {
        "expedientes": exp_pagina,
        "pagina": pagina_obj,
        "total": len(lista_ordenada),
        "total_por_atender": total_sin_etapa if alcance == "bandeja" else por_atender.count(),
        "total_mios": total_sin_etapa if alcance == "mios" else mis_pendientes.count(),
        "total_sin_asignar": (total_sin_etapa if alcance == "sin_asignar" else sin_asignar.count()) if es_jefe else 0,
        "total_todos": total_sin_etapa if alcance == "todos" else todos.count(),
        "es_jefe": es_jefe,
        "carga_unidad": srv_asig.carga_por_persona(request.user.unidad) if (es_jefe and request.user.unidad_id) else [],
        "disponibilidad_tecnicos": (
            srv_campo_cola.disponibilidad_tecnicos(request.user.unidad)
            if (es_jefe and request.user.unidad_id and request.user.tipo_unidad == "delegacion") else []
        ),
        "personal_unidad": personal_unidad,
        "programas": programas,
        "pestanas_programa": [
            {"clave": p.clave, "nombre": p.nombre, "pendientes": cuentas_programa.get(p.clave, 0)} for p in programas
        ],
        "pendientes_todos": len(por_programa),
        "programa_abierto": next((p for p in programas if p.clave == programa), None),
        "etapas_bandeja": [
            {"numero": n, "nombre": nombre, "cuenta": cuentas_etapa[n]} for n, nombre in srv_etapas.ETAPAS
        ],
        "total_lista_espera": cuentas_etapa[srv_etapas.ESPERA_COMITE],
        "total_sin_etapa": total_sin_etapa,
        "agrupar_por_etapa": orden_efectivo == "etapa",
        "estados": Estado.objects.all(),
        "municipios_filtro": municipios_filtro,
        "filtros": {
            "programa": programa_guardado, "estado": estado, "municipio": municipio,
            "plazo": plazo, "prioridad": prioridad, "asignado_a": asignado_a,
            "orden": orden, "q": q, "alcance": alcance, "etapa": str(etapa_filtro or ""),
        },
    }
    contexto["vista"] = _guardar_vista(request, contexto["filtros"]) if datos or pagina_obj.has_other_pages() else ""
    for indice, e in enumerate(exp_pagina, start=pagina_obj.start_index() - 1):
        e.abrir_desde_lista = tareas.enlace_fila(e, contexto["vista"], pagina_obj.number, indice)
    from .extensiones import PANELES_BANDEJA

    contexto["paneles"] = [p for p in (f(request) for f in PANELES_BANDEJA) if p]
    contexto["lotes"] = tareas.lotes(contexto["paneles"])
    contexto["por_vencer"] = next((p["contexto"] for p in contexto["paneles"]
                                   if p["plantilla"] == "nucleo/_panel_por_vencer.html"), None)
    if request.headers.get("HX-Request") and request.headers.get("HX-Target") == "tabla-bandeja":
        respuesta = render(request, "nucleo/_tabla_bandeja.html", {**contexto, "oob": True})
        if request.method == "POST":
            respuesta["HX-Replace-Url"] = reverse("nucleo:bandeja", query={"vista": contexto["vista"]})
        return respuesta
    if request.user.unidad is None and not request.user.is_superuser:
        messages.warning(request, "Su usuario no tiene unidad asignada; pida al administrador que la registre.")
    return render(request, "nucleo/bandeja.html", contexto)


@login_required
@transaction.atomic
def asignar_expediente(request, folio):
    """POST: el titular o administrador asigna/reasigna manualmente o de forma automática equitativa (HU-8.5)."""
    from django.http import HttpResponseNotAllowed
    from . import asignacion as srv_asig
    from .models import Expediente, Usuario

    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    if not (request.user.es_titular or request.user.es_administrador):
        raise PermissionDenied("Solo la persona titular o administradora puede asignar expedientes.")
    # Serializar con «Tomar» y contrastar la asignación que se mostró al abrir la lista.
    exp = get_object_or_404(Expediente.objects.select_for_update(), folio=folio)
    modo = (request.POST.get("modo") or "manual").strip()
    etapa = srv_asig.etapa_de_expediente(exp, request.user)
    motivo = (request.POST.get("motivo") or "").strip()
    try:
        if not etapa or (request.POST.get("etapa") or etapa).strip() != etapa:
            raise ValidationError("La etapa actual no se puede asignar desde su unidad.")
        vigente = srv_asig.asignacion_vigente(exp, etapa)
        version_actual = str(vigente.pk) if vigente else ""
        if request.POST.get("vigente", "") != version_actual or (vigente and modo == "automatica"):
            raise ValidationError("La asignación cambió. Revise la persona responsable antes de continuar.")
        if modo == "automatica":
            asig = srv_asig.asignar_automatica_equitativa(request.user, exp, etapa, unidad=request.user.unidad)
            messages.success(request, f"Expediente {exp.folio} asignado automáticamente a {asig.responsable}.")
        else:
            resp_raw = (request.POST.get("responsable") or "").strip()
            personal = Usuario.objects.filter(unidad=request.user.unidad, is_active=True, cuenta_externa__isnull=True)
            resp = personal.filter(pk=int(resp_raw)).first() if resp_raw.isdecimal() and len(resp_raw) <= 18 else None
            if resp is None:
                raise ValidationError("Seleccione la persona responsable para asignar el expediente.")
            asig = srv_asig.asignar_manual(request.user, exp, etapa, resp, unidad=request.user.unidad, motivo=motivo)
            messages.success(request, f"Expediente {exp.folio} asignado a {asig.responsable}.")
    except (ValidationError, PermissionDenied) as exc:
        msgs = exc.messages if hasattr(exc, "messages") else [str(exc)]
        for m in msgs:
            messages.error(request, m)
    return _volver_a_bandeja(request)


@login_required
def tomar_expediente(request, folio):
    """POST: toma un expediente sin asignar de la cola de la unidad (HU-8.5)."""
    from django.http import HttpResponseNotAllowed
    from . import asignacion as srv_asig
    from .models import Expediente

    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    exp = get_object_or_404(Expediente, folio=folio)
    try:
        asig = srv_asig.tomar_de_cola(request.user, exp, etapa=request.POST.get("etapa"))
        messages.success(request, f"Tomaste el expediente {exp.folio} en etapa «{asig.get_etapa_display()}».")
    except (ValidationError, PermissionDenied) as exc:
        msgs = exc.messages if hasattr(exc, "messages") else [str(exc)]
        for m in msgs:
            messages.error(request, m)
    return _volver_a_bandeja(request)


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
def expediente_digital_vista(request, folio):
    """Árbol por etapa del expediente digital completo con visor y descarga ZIP (HU-8.8 · Paso 21)."""
    from . import expediente_digital as ed
    from .models import Expediente

    exp = get_object_or_404(Expediente.objects.select_related("ejercicio__programa", "predio__municipio", "solicitante", "delegacion", "estado"), folio=folio)
    if not puede_ver_expediente(request.user, exp):
        raise PermissionDenied("No tiene permiso para consultar este expediente digital.")
    arbol = ed.arbol_expediente(exp, para_portal=False)
    total = sum(len(g["elementos"]) for g in arbol)
    return render(request, "nucleo/expediente_digital.html", {
        "exp": exp,
        "arbol": arbol,
        "total_elementos": total,
        "para_portal": False,
        "plantilla_base": "base.html",
        "url_zip": reverse("nucleo:expediente_digital_zip", args=[exp.folio]),
        "formatos_estandar": ed.formatos_para_programa(exp.programa.clave),
    })


@login_required
def expediente_digital_zip(request, folio):
    """Descarga el expediente digital completo en ZIP con índice PDF y hojas de identificación (HU-8.8)."""
    from recepcion.solicitud_pdf import FormatoSolicitudNoDisponible

    from . import expediente_digital as ed
    from .models import Expediente

    exp = get_object_or_404(Expediente, folio=folio)
    if not puede_ver_expediente(request.user, exp):
        raise PermissionDenied("No tiene permiso para descargar este expediente.")
    try:
        contenido = ed.exportar_expediente_zip(exp, para_portal=False)
    except FormatoSolicitudNoDisponible as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain; charset=utf-8")
    resp = HttpResponse(contenido, content_type="application/zip")
    resp["Content-Disposition"] = f'attachment; filename="Expediente_{exp.folio}.zip"'
    return resp


@login_required
@xframe_options_sameorigin
def documento_identificacion_pdf(request, folio, pk):
    """Hoja de identificación en PDF para un archivo subido al expediente (HU-8.8)."""
    from . import expediente_digital as ed

    doc = get_object_or_404(Documento.objects.select_related("expediente", "requisito", "unidad", "registrado_por"), pk=pk, expediente__folio=folio)
    if not puede_ver_expediente(request.user, doc.expediente):
        raise PermissionDenied("No tiene permiso para consultar este documento.")
    pdf_bytes = ed.generar_hoja_identificacion_pdf(doc)
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="Hoja_ID_{doc.pk}.pdf"'
    return resp


@login_required
@xframe_options_sameorigin
def formato_estandar_pdf(request, folio, clave):
    """Genera un formato estándar en PDF con encabezado institucional y leyenda «versión del sistema» (HU-8.8)."""
    from . import expediente_digital as ed
    from .models import Expediente

    exp = get_object_or_404(Expediente.objects.select_related("ejercicio__programa", "predio__municipio", "solicitante", "delegacion"), folio=folio)
    if not puede_ver_expediente(request.user, exp):
        raise PermissionDenied("No tiene permiso para consultar este expediente.")
    if clave not in ed.FORMATOS_ESTANDAR:
        raise Http404("Formato estándar no reconocido.")
    if not ed.formato_aplica(clave, exp.programa.clave):
        raise Http404(f"El formato {clave} no corresponde a {exp.programa.nombre}.")
    pdf_bytes = ed.generar_formato_estandar_pdf(exp, clave, usuario=request.user)
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="{clave}_{exp.folio}.pdf"'
    return resp



@login_required
@xframe_options_sameorigin
def revision_satelital_pdf(request, folio):
    """W-79 (4.4) · Ficha PDF al vuelo de la última Revisión Satelital del expediente."""
    from ejecucion import satelital
    from .models import Expediente

    exp = get_object_or_404(Expediente, folio=folio)
    if not puede_ver_expediente(request.user, exp):
        raise PermissionDenied("No tiene permiso para consultar esta revisión satelital.")
    rev = exp.revisiones_satelitales.select_related("poligono", "registrada_por").order_by("-registrada_en", "-pk").first()
    if rev is None:
        raise Http404("El expediente no cuenta con revisión satelital registrada.")
    pdf = satelital.generar_ficha_satelital_pdf(rev)
    disp = "attachment" if request.GET.get("descargar") in ("1", "si", "sí") else "inline"
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'{disp}; filename="Revision_satelital-{exp.folio}.pdf"'
    return resp

@login_required
@xframe_options_sameorigin
def descargar_documento(request, pk):
    from .expediente_digital import nombre_archivo_documento

    doc = get_object_or_404(Documento.objects.select_related("expediente__ejercicio__programa", "requisito"), pk=pk)
    if not puede_ver_expediente(request.user, doc.expediente):
        raise PermissionDenied("No tiene permiso para consultar este documento.")
    return _entregar_archivo(doc.archivo, nombre_archivo_documento(doc), adjunto=_pide_descarga(request))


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


@login_required
def solicitar_correccion_vista(request, folio):
    """POST: solicita autorización al titular de la unidad responsable para corregir una etapa cerrada (HU-8.9)."""
    from django.http import HttpResponseNotAllowed
    from . import correcciones as srv_corr
    from .models import Expediente

    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    exp = get_object_or_404(Expediente, folio=folio)
    etapa = (request.POST.get("etapa") or "").strip()
    que_cambiar = request.POST.get("que_cambiar", "")
    motivo = request.POST.get("motivo", "")
    pestana = (request.POST.get("pestana") or "requisitos").strip()
    try:
        sol = srv_corr.solicitar_correccion(request.user, exp, etapa, que_cambiar, motivo)
    except (ValidationError, PermissionDenied) as exc:
        msgs = exc.messages if hasattr(exc, "messages") else [str(exc)]
        for m in msgs:
            messages.error(request, m)
    else:
        messages.success(
            request,
            f"Solicitud de corrección en «{sol.get_etapa_display()}» enviada al titular de "
            f"{sol.unidad_responsable.nombre}.",
        )
    return redirect(reverse("recepcion:expediente", args=[exp.folio]) + f"?pestana={pestana}")


@login_required
def resolver_correccion_vista(request, pk):
    """POST: el titular de la unidad responsable autoriza o rechaza (con motivo) una corrección (HU-8.9)."""
    from django.http import HttpResponseNotAllowed
    from . import correcciones as srv_corr
    from .models import SolicitudCorreccion

    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    sol = get_object_or_404(SolicitudCorreccion.objects.select_related("expediente", "unidad_responsable"), pk=pk)
    decision = (request.POST.get("decision") or "").strip()
    motivo = request.POST.get("motivo_resolucion", "")
    try:
        if decision not in ("autorizar", "rechazar"):
            raise ValidationError("Elija autorizar o rechazar.")
        srv_corr.resolver_correccion(request.user, sol, aprobar=(decision == "autorizar"), motivo=motivo)
    except (ValidationError, PermissionDenied) as exc:
        msgs = exc.messages if hasattr(exc, "messages") else [str(exc)]
        for m in msgs:
            messages.error(request, m)
    else:
        if decision == "autorizar":
            messages.success(
                request,
                f"Corrección autorizada para {sol.expediente.folio} ({sol.get_etapa_display()}).",
            )
        else:
            messages.info(
                request,
                f"Solicitud de corrección rechazada para {sol.expediente.folio} ({sol.get_etapa_display()}).",
            )
    return redirect(request.POST.get("next") or "nucleo:bandeja")


@login_required
def reconfirmar_paso_vista(request, folio):
    """POST: reconfirma un paso dependiente marcado «por revisar» tras una corrección anterior (HU-8.9)."""
    from django.http import HttpResponseNotAllowed
    from . import correcciones as srv_corr
    from .models import Expediente

    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    exp = get_object_or_404(Expediente, folio=folio)
    etapa = (request.POST.get("etapa") or "").strip()
    nota = request.POST.get("nota", "")
    pestana = (request.POST.get("pestana") or "solicitud").strip()
    try:
        srv_corr.reconfirmar_paso(request.user, exp, etapa, nota=nota)
    except (ValidationError, PermissionDenied) as exc:
        msgs = exc.messages if hasattr(exc, "messages") else [str(exc)]
        for m in msgs:
            messages.error(request, m)
    else:
        messages.success(request, "Paso posterior reconfirmado.")
    return redirect(reverse("recepcion:expediente", args=[exp.folio]) + f"?pestana={pestana}")
