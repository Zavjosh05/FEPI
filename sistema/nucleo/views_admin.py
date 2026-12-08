"""Administración de usuarios, roles y departamentos (HU-8.4, Paso 01).

Solo accesible para usuarios con rol ``administrador`` (o superusuario). Todo cambio queda registrado en
la trazabilidad (``django-simple-history``) con usuario, fecha, hora y valores anteriores y nuevos.
"""
import secrets
import string

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import ClaveRol, Municipio, Programa, RolUsuario, Tecnico, TipoTecnico, TipoUnidad, Unidad, Usuario
from .permisos import exigir_administrador
from .trazabilidad import con_usuario, registra_usuario, renglones

ALFABETO_TEMPORAL = string.ascii_letters + string.digits


def _generar_contrasena_temporal(longitud=12):
    while True:
        clave = "".join(secrets.choice(ALFABETO_TEMPORAL) for _ in range(longitud))
        if any(c.islower() for c in clave) and any(c.isupper() for c in clave) and any(c.isdigit() for c in clave):
            return clave


def _validar_roles(roles):
    validos = set(ClaveRol.values)
    limpios = [r for r in dict.fromkeys(roles or []) if r in validos]
    if not limpios:
        raise ValidationError("Debe asignar al menos un rol al usuario.")
    return limpios


def _sincronizar_tecnico_usuario(actor, usuario, tecnico_id=None):
    """Vincula o desvincula un registro del catálogo ``Tecnico`` con la cuenta del usuario."""
    with con_usuario(actor):
        if tecnico_id:
            elegido = Tecnico.objects.filter(pk=tecnico_id).first()
            if elegido is None:
                raise ValidationError("El perfil técnico seleccionado no existe.")
            Tecnico.objects.filter(usuario=usuario).exclude(pk=elegido.pk).update(usuario=None)
            if elegido.usuario_id != usuario.pk:
                elegido.usuario = usuario
                elegido._change_reason = f"Vinculado con cuenta {usuario.username}"
                elegido.save()
            return elegido
        # Si tiene rol tecnico_campo en una Delegación y no se eligió uno existente, crear su perfil técnico.
        if usuario.tiene_rol(ClaveRol.TECNICO_CAMPO) and usuario.unidad and usuario.unidad.es_delegacion:
            existente = usuario.perfiles_tecnico.first()
            if existente is None:
                clave = f"TEC-USR-{usuario.pk:04d}"
                perfil, _ = Tecnico.objects.get_or_create(
                    clave=clave,
                    defaults={
                        "tipo": TipoTecnico.DELEGACION,
                        "nombre": usuario.get_full_name() or usuario.username,
                        "delegacion": usuario.unidad,
                        "usuario": usuario,
                        "cargo": usuario.cargo or "Técnico de campo",
                        "activo": True,
                        "vigente": True,
                    },
                )
                if perfil.usuario_id != usuario.pk:
                    perfil.usuario = usuario
                    perfil.save()
                perfil.programas.set(Programa.objects.filter(usa_poligono=True))
                return perfil
        return None


@registra_usuario
def crear_usuario(
    actor, *, username, first_name="", last_name="", email="", unidad=None, cargo="",
    rfc="", curp="", roles=None, password="", tecnico_id=None, debe_cambiar_contrasena=False,
):
    username = (username or "").strip()
    if not username:
        raise ValidationError("El nombre de usuario es obligatorio.")
    if Usuario.objects.filter(username__iexact=username).exists():
        raise ValidationError(f"Ya existe un usuario con el nombre «{username}».")
    if not password or len(password) < 8:
        raise ValidationError("La contraseña debe tener al menos 8 caracteres.")
    roles_limpios = _validar_roles(roles)

    with transaction.atomic():
        usuario = Usuario(
            username=username,
            first_name=(first_name or "").strip(),
            last_name=(last_name or "").strip(),
            email=(email or "").strip(),
            unidad=unidad,
            cargo=(cargo or "").strip(),
            rfc=(rfc or "").strip().upper(),
            curp=(curp or "").strip().upper(),
            debe_cambiar_contrasena=bool(debe_cambiar_contrasena),
            is_active=True,
        )
        usuario.set_password(password)
        usuario._change_reason = "Alta de usuario desde administración"
        usuario.save()
        for rol in roles_limpios:
            r = RolUsuario(usuario=usuario, rol=rol, asignado_por=actor)
            r._change_reason = f"Asignación inicial de rol {rol}"
            r.save()
        _sincronizar_tecnico_usuario(actor, usuario, tecnico_id=tecnico_id)
    return usuario


@registra_usuario
def actualizar_usuario(
    actor, objetivo, *, first_name="", last_name="", email="", unidad=None, motivo_cambio_unidad="",
    cargo="", rfc="", curp="", roles=None, tecnico_id=None,
):
    roles_limpios = _validar_roles(roles)
    motivo_cambio_unidad = (motivo_cambio_unidad or "").strip()
    unidad_anterior = objetivo.unidad
    cambio_unidad = (unidad_anterior.pk if unidad_anterior else None) != (unidad.pk if unidad else None)
    if cambio_unidad and not motivo_cambio_unidad:
        raise ValidationError("Debe escribir el motivo del cambio de unidad.")

    with transaction.atomic():
        objetivo.first_name = (first_name or "").strip()
        objetivo.last_name = (last_name or "").strip()
        objetivo.email = (email or "").strip()
        objetivo.unidad = unidad
        objetivo.cargo = (cargo or "").strip()
        objetivo.rfc = (rfc or "").strip().upper()
        objetivo.curp = (curp or "").strip().upper()
        if cambio_unidad:
            objetivo.motivo_cambio_unidad = motivo_cambio_unidad
            objetivo._change_reason = f"Cambio de unidad: {motivo_cambio_unidad}"[:100]
        else:
            objetivo._change_reason = "Actualización de datos de usuario"
        objetivo.save()

        actuales = {r.rol: r for r in objetivo.roles.all()}
        deseados = set(roles_limpios)
        for rol_clave, reg in actuales.items():
            if rol_clave not in deseados:
                reg._change_reason = f"Retiro de rol {rol_clave}"
                reg.delete()
        for rol_clave in roles_limpios:
            if rol_clave not in actuales:
                reg = RolUsuario(usuario=objetivo, rol=rol_clave, asignado_por=actor)
                reg._change_reason = f"Asignación de rol {rol_clave}"
                reg.save()

        if tecnico_id is not None:
            _sincronizar_tecnico_usuario(actor, objetivo, tecnico_id=tecnico_id or None)
    return objetivo


@registra_usuario
def cambiar_estado_activo_usuario(actor, objetivo, activo, motivo=""):
    activo = bool(activo)
    if not activo and actor.pk == objetivo.pk:
        raise ValidationError("No puede desactivar su propia cuenta.")
    motivo = (motivo or "").strip()
    objetivo.is_active = activo
    objetivo._change_reason = (motivo or ("Reactivación de usuario" if activo else "Desactivación de usuario"))[:100]
    objetivo.save()
    return objetivo


def eliminar_usuario(actor, objetivo):
    """Por trazabilidad, los usuarios nunca se eliminan físicamente; deben desactivarse."""
    raise ValidationError(
        "No se puede eliminar un usuario con historial; debe desactivarse para conservar la trazabilidad."
    )


@registra_usuario
def restablecer_contrasena_usuario(actor, objetivo):
    temporal = _generar_contrasena_temporal()
    objetivo.set_password(temporal)
    objetivo.debe_cambiar_contrasena = True
    objetivo._change_reason = "Restablecimiento de contraseña temporal de un solo uso"
    objetivo.save()
    return temporal


@registra_usuario
def guardar_departamento(
    actor, unidad=None, *, clave, nombre, tipo, sede="", domicilio="", telefono="",
    programas_ids=None, activa=True, municipios_ids=None,
):
    clave = (clave or "").strip().upper()
    nombre = (nombre or "").strip()
    sede = (sede or "").strip()
    domicilio = (domicilio or "").strip()
    telefono = (telefono or "").strip()
    if not clave or not nombre:
        raise ValidationError("La clave y el nombre del departamento son obligatorios.")
    if len(clave) > 30:
        raise ValidationError("La clave del departamento no puede exceder 30 caracteres.")
    if len(nombre) > 200:
        raise ValidationError("El nombre del departamento no puede exceder 200 caracteres.")
    if len(sede) > 120 or len(domicilio) > 300 or len(telefono) > 60:
        raise ValidationError("Sede, domicilio o teléfono exceden la longitud máxima permitida.")
    if tipo not in set(TipoUnidad.values):
        raise ValidationError("Tipo de unidad no válido.")
    dup = Unidad.objects.filter(clave=clave)
    if unidad is not None:
        dup = dup.exclude(pk=unidad.pk)
    if dup.exists():
        raise ValidationError(f"Ya existe un departamento con la clave «{clave}».")

    with transaction.atomic():
        if unidad is None:
            unidad = Unidad(
                clave=clave, nombre=nombre, tipo=tipo, sede=(sede or "").strip(),
                domicilio=(domicilio or "").strip(), telefono=(telefono or "").strip(),
                activa=bool(activa),
            )
            unidad._change_reason = "Alta de departamento desde administración"
            unidad.save()
        else:
            unidad.clave = clave
            unidad.nombre = nombre
            unidad.tipo = tipo
            unidad.sede = (sede or "").strip()
            unidad.domicilio = (domicilio or "").strip()
            unidad.telefono = (telefono or "").strip()
            unidad.activa = bool(activa)
            unidad._change_reason = "Actualización de departamento desde administración"
            unidad.save()
        if programas_ids is not None:
            unidad.programas.set(Programa.objects.filter(pk__in=programas_ids))
        if unidad.tipo == TipoUnidad.DELEGACION and municipios_ids is not None:
            Municipio.objects.filter(pk__in=municipios_ids).update(delegacion=unidad)
    return unidad


# ----------------------------------------------------------------------------- vistas
@exigir_administrador
def inicio_admin(request):
    return redirect("administracion:usuarios")


@exigir_administrador
def lista_usuarios(request):
    unidad_id = request.GET.get("unidad", "").strip()
    rol = request.GET.get("rol", "").strip()
    activo = request.GET.get("activo", "").strip()
    q = request.GET.get("q", "").strip()

    qs = Usuario.objects.filter(cuenta_externa__isnull=True).select_related("unidad").prefetch_related("roles").order_by("username")
    if unidad_id.isdigit():
        qs = qs.filter(unidad_id=int(unidad_id))
    if rol in set(ClaveRol.values):
        qs = qs.filter(roles__rol=rol).distinct()
    if activo == "1":
        qs = qs.filter(is_active=True)
    elif activo == "0":
        qs = qs.filter(is_active=False)
    if q:
        qs = qs.filter(
            Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q)
            | Q(email__icontains=q) | Q(cargo__icontains=q)
        )

    return render(request, "nucleo/admin/usuarios_lista.html", {
        "usuarios": qs,
        "unidades": Unidad.objects.order_by("tipo", "nombre"),
        "roles_catalogo": ClaveRol.choices,
        "filtros": {"unidad": unidad_id, "rol": rol, "activo": activo, "q": q},
    })


@exigir_administrador
def nuevo_usuario(request):
    unidades = Unidad.objects.filter(activa=True).order_by("tipo", "nombre")
    tecnicos = Tecnico.objects.filter(tipo=TipoTecnico.DELEGACION, activo=True).select_related("delegacion", "usuario")
    datos = {}
    roles_sel = [ClaveRol.OPERADOR]
    if request.method == "POST":
        datos = request.POST
        roles_sel = request.POST.getlist("roles")
        unidad_id = request.POST.get("unidad", "").strip()
        unidad = Unidad.objects.filter(pk=int(unidad_id)).first() if unidad_id.isdigit() else None
        tecnico_id = request.POST.get("tecnico", "").strip()
        tecnico_id = int(tecnico_id) if tecnico_id.isdigit() else None
        try:
            u = crear_usuario(
                request.user,
                username=request.POST.get("username", ""),
                first_name=request.POST.get("first_name", ""),
                last_name=request.POST.get("last_name", ""),
                email=request.POST.get("email", ""),
                unidad=unidad,
                cargo=request.POST.get("cargo", ""),
                rfc=request.POST.get("rfc", ""),
                curp=request.POST.get("curp", ""),
                roles=roles_sel,
                password=request.POST.get("password", ""),
                tecnico_id=tecnico_id,
                debe_cambiar_contrasena=request.POST.get("debe_cambiar_contrasena") == "1",
            )
            messages.success(request, f"Usuario «{u.username}» creado correctamente.")
            return redirect("administracion:usuario_editar", pk=u.pk)
        except ValidationError as e:
            for msg in e.messages:
                messages.error(request, msg)

    return render(request, "nucleo/admin/usuario_form.html", {
        "modo": "nuevo",
        "objetivo": None,
        "datos": datos,
        "roles_sel": roles_sel,
        "unidades": unidades,
        "roles_catalogo": ClaveRol.choices,
        "tecnicos": tecnicos,
    })


@exigir_administrador
def editar_usuario(request, pk):
    objetivo = get_object_or_404(Usuario.objects.select_related("unidad").prefetch_related("roles"), pk=pk)
    unidades = Unidad.objects.order_by("tipo", "nombre")
    tecnicos = Tecnico.objects.filter(tipo=TipoTecnico.DELEGACION, activo=True).select_related("delegacion", "usuario")
    roles_sel = list(objetivo.roles.values_list("rol", flat=True)) or list(objetivo.roles_efectivos())
    tecnico_actual = objetivo.perfiles_tecnico.first()

    if request.method == "POST":
        roles_sel = request.POST.getlist("roles")
        unidad_id = request.POST.get("unidad", "").strip()
        unidad = Unidad.objects.filter(pk=int(unidad_id)).first() if unidad_id.isdigit() else None
        tecnico_raw = request.POST.get("tecnico", "").strip()
        tecnico_id = int(tecnico_raw) if tecnico_raw.isdigit() else 0
        try:
            actualizar_usuario(
                request.user,
                objetivo,
                first_name=request.POST.get("first_name", ""),
                last_name=request.POST.get("last_name", ""),
                email=request.POST.get("email", ""),
                unidad=unidad,
                motivo_cambio_unidad=request.POST.get("motivo_cambio_unidad", ""),
                cargo=request.POST.get("cargo", ""),
                rfc=request.POST.get("rfc", ""),
                curp=request.POST.get("curp", ""),
                roles=roles_sel,
                tecnico_id=tecnico_id,
            )
            messages.success(request, f"Cambios guardados para «{objetivo.username}».")
            return redirect("administracion:usuario_editar", pk=objetivo.pk)
        except ValidationError as e:
            for msg in e.messages:
                messages.error(request, msg)

    historial = renglones("Usuario", objetivo.history.all()) + renglones(
        "Rol de usuario", RolUsuario.history.filter(usuario_id=objetivo.pk)
    )
    historial.sort(key=lambda f: f["fecha_hora"], reverse=True)
    contrasena_temporal = request.session.pop(f"contrasena_temporal_{objetivo.pk}", None)

    return render(request, "nucleo/admin/usuario_form.html", {
        "modo": "editar",
        "objetivo": objetivo,
        "datos": request.POST if request.method == "POST" else None,
        "roles_sel": roles_sel,
        "unidades": unidades,
        "roles_catalogo": ClaveRol.choices,
        "tecnicos": tecnicos,
        "tecnico_actual": tecnico_actual,
        "historial": historial,
        "contrasena_temporal": contrasena_temporal,
    })


@exigir_administrador
@require_POST
def desactivar_usuario(request, pk):
    objetivo = get_object_or_404(Usuario, pk=pk)
    nuevo_estado = not objetivo.is_active
    motivo = request.POST.get("motivo", "").strip()
    try:
        cambiar_estado_activo_usuario(request.user, objetivo, nuevo_estado, motivo=motivo)
        accion = "reactivado" if nuevo_estado else "desactivado"
        messages.success(request, f"Usuario «{objetivo.username}» {accion}.")
    except ValidationError as e:
        for msg in e.messages:
            messages.error(request, msg)
    return redirect("administracion:usuario_editar", pk=objetivo.pk)


@exigir_administrador
@require_POST
def eliminar_usuario_vista(request, pk):
    objetivo = get_object_or_404(Usuario, pk=pk)
    try:
        eliminar_usuario(request.user, objetivo)
    except ValidationError as e:
        return HttpResponseBadRequest(" ".join(e.messages))
    return redirect("administracion:usuarios")


@exigir_administrador
@require_POST
def restablecer_contrasena(request, pk):
    objetivo = get_object_or_404(Usuario, pk=pk)
    temporal = restablecer_contrasena_usuario(request.user, objetivo)
    request.session[f"contrasena_temporal_{objetivo.pk}"] = temporal
    messages.warning(
        request,
        f"Se generó una contraseña temporal de un solo uso para «{objetivo.username}». "
        "Entréguela por un canal seguro; deberá cambiarla al entrar.",
    )
    return redirect("administracion:usuario_editar", pk=objetivo.pk)


@exigir_administrador
def lista_departamentos(request):
    unidades = (
        Unidad.objects.annotate(
            total_usuarios=Count("usuarios", distinct=True),
            total_municipios=Count("municipios", distinct=True),
        )
        .order_by("tipo", "nombre")
    )
    return render(request, "nucleo/admin/departamentos_lista.html", {
        "unidades": unidades,
    })


@exigir_administrador
def nuevo_departamento(request):
    programas = Programa.objects.order_by("clave")
    if request.method == "POST":
        try:
            u = guardar_departamento(
                request.user,
                clave=request.POST.get("clave", ""),
                nombre=request.POST.get("nombre", ""),
                tipo=request.POST.get("tipo", ""),
                sede=request.POST.get("sede", ""),
                domicilio=request.POST.get("domicilio", ""),
                telefono=request.POST.get("telefono", ""),
                programas_ids=[int(x) for x in request.POST.getlist("programas") if x.isdigit()],
                activa=request.POST.get("activa", "1") == "1",
            )
            messages.success(request, f"Departamento «{u.nombre}» creado.")
            return redirect("administracion:departamento_editar", pk=u.pk)
        except ValidationError as e:
            for msg in e.messages:
                messages.error(request, msg)
    return render(request, "nucleo/admin/departamento_form.html", {
        "modo": "nuevo",
        "unidad": None,
        "tipos": TipoUnidad.choices,
        "programas": programas,
        "municipios_propios": [],
        "todos_municipios": Municipio.objects.select_related("delegacion").order_by("nombre"),
    })


@exigir_administrador
def editar_departamento(request, pk):
    unidad = get_object_or_404(Unidad, pk=pk)
    programas = Programa.objects.order_by("clave")
    if request.method == "POST":
        try:
            muns = [int(x) for x in request.POST.getlist("municipios") if x.isdigit()] if unidad.es_delegacion else None
            guardar_departamento(
                request.user,
                unidad=unidad,
                clave=request.POST.get("clave", unidad.clave),
                nombre=request.POST.get("nombre", ""),
                tipo=request.POST.get("tipo", unidad.tipo),
                sede=request.POST.get("sede", ""),
                domicilio=request.POST.get("domicilio", ""),
                telefono=request.POST.get("telefono", ""),
                programas_ids=[int(x) for x in request.POST.getlist("programas") if x.isdigit()],
                activa=request.POST.get("activa") == "1",
                municipios_ids=muns,
            )
            messages.success(request, f"Departamento «{unidad.nombre}» actualizado.")
            return redirect("administracion:departamento_editar", pk=unidad.pk)
        except ValidationError as e:
            for msg in e.messages:
                messages.error(request, msg)

    historial = renglones("Unidad", unidad.history.all())
    historial.sort(key=lambda f: f["fecha_hora"], reverse=True)
    return render(request, "nucleo/admin/departamento_form.html", {
        "modo": "editar",
        "unidad": unidad,
        "tipos": TipoUnidad.choices,
        "programas": programas,
        "programas_sel": set(unidad.programas.values_list("pk", flat=True)),
        "municipios_propios": list(unidad.municipios.order_by("nombre")),
        "municipios_propios_ids": set(unidad.municipios.values_list("pk", flat=True)),
        "todos_municipios": Municipio.objects.select_related("delegacion").order_by("nombre"),
        "historial": historial,
    })
