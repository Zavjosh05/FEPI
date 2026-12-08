"""Permisos basados en roles dentro de cada unidad (HU-8.4).

La tabla de acciones por rol vive en ``sistema/datos/permisos.json``. Las vistas nuevas usan
``puede(usuario, accion, expediente=None)`` o los decoradores ``exigir_permiso`` y ``exigir_administrador``.
"""
from functools import lru_cache, wraps
import json

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


@lru_cache(maxsize=1)
def tabla_permisos():
    ruta = settings.DATOS_DIR / "permisos.json"
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def limpiar_cache_permisos():
    tabla_permisos.cache_clear()


def acciones_de_usuario(usuario):
    """Conjunto de claves de acción concedidas al usuario por sus roles activos."""
    if not usuario or not getattr(usuario, "is_authenticated", False) or not getattr(usuario, "is_active", True):
        return set()
    if getattr(usuario, "is_superuser", False):
        return {"*"}
    roles_cfg = tabla_permisos().get("roles", {})
    acciones = set()
    for rol in usuario.roles_efectivos():
        acciones.update(roles_cfg.get(rol, ()))
    return acciones


def puede(usuario, accion, expediente=None):
    """Indica si ``usuario`` tiene permiso para ``accion`` (opcionalmente sobre ``expediente``)."""
    if not usuario or not getattr(usuario, "is_authenticated", False) or not getattr(usuario, "is_active", True):
        return False
    if hasattr(usuario, "cuenta_externa"):
        return False
    acciones = acciones_de_usuario(usuario)
    if "*" not in acciones and accion not in acciones:
        return False
    if expediente is None:
        return True
    from .models import puede_ver_expediente

    if not puede_ver_expediente(usuario, expediente):
        return False
    if accion in {"ejecutar_visita_campo", "registrar_constancia_visita"} and usuario.es_solo_tecnico:
        return expediente.visitas_campo.filter(tecnico__usuario=usuario).exists()
    return True


def exigir_permiso(accion):
    """Decorador de vista: exige sesión y permiso ``accion``; si no cumple, devuelve HTTP 403."""
    def decorador(vista):
        @login_required
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if not puede(request.user, accion):
                raise PermissionDenied("No cuenta con permiso para esta pantalla.")
            return vista(request, *args, **kwargs)
        return envoltura
    return decorador


def exigir_administrador(vista):
    """Decorador de vista: solo personal con rol administrador o superusuario."""
    @login_required
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not getattr(request.user, "es_administrador", False):
            raise PermissionDenied("Solo la administración del sistema puede acceder a esta sección.")
        return vista(request, *args, **kwargs)
    return envoltura
