"""Middleware para exigir cambio de contraseña cuando el usuario tiene contraseña temporal (HU-8.4)."""
from django.shortcuts import redirect

PERMITIDAS_CAMBIO = ("/cambiar-contrasena/", "/salir/", "/static/", "/salud/")


class CambioContrasenaObligatorioMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        usuario = getattr(request, "user", None)
        if (
            usuario is not None
            and usuario.is_authenticated
            and getattr(usuario, "debe_cambiar_contrasena", False)
            and not request.path.startswith(PERMITIDAS_CAMBIO)
        ):
            return redirect("nucleo:cambiar_contrasena")
        return self.get_response(request)
