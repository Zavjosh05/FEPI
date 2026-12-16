from django.conf import settings


def _seccion_menu(destino, tipo):
    """U28 · Dentro del módulo, distinguir operaciones de las pantallas de consulta del puesto."""
    from .models import TipoUnidad as T

    # Los listados nunca requieren una decisión de la persona que los abre. En las demás
    # pantallas compartidas, solo el puesto que las tramita las encuentra en «Trabajo».
    puestos = {
        "dictamen:listado": (), "dictamen:candidatos": (), "dictamen:beneficiarios": (),
        "dictamen:sesiones": (T.SECRETARIA_COMITE,), "dictamen:programacion_sesiones": (T.SECRETARIA_COMITE,),
        "dictamen:incumplidas": (T.JURIDICA,),
        "contrato:publicaciones": (T.DIRECCION,), "contrato:notificaciones": (T.DELEGACION,),
        "contrato:contratos": (T.DIRECCION,), "contrato:firmas": (T.DELEGACION,),
        "contrato:vales": (T.DELEGACION,), "ejecucion:monitoreo": (),
        "pagos:solicitudes": (T.DELEGACION, T.DIRECCION),
    }
    return "Consultas" if not tipo or (destino in puestos and tipo not in puestos[destino]) else "Trabajo"


def armar_menu(usuario, unidad, url_activa=""):
    """Entradas de la barra superior para una persona: enlaces sueltos y grupos por módulo.

    Cada entrada es ``{"nombre", "url", "nombre_url", "activo"}`` o, si es un grupo con varios enlaces,
    ``{"nombre", "grupo": True, "activo", "hijos": [...]}``. Un grupo que a esta unidad le deja un solo enlace se
    muestra como enlace simple. Los grupos van en el orden de ``extensiones.GRUPOS_MENU``.
    """
    from django.urls import reverse

    from .extensiones import GRUPOS_MENU, MENU

    if unidad is None and not (usuario is not None and usuario.is_authenticated and usuario.is_superuser):
        return []
    tipo = getattr(unidad, "tipo", None)
    sueltos, grupos = [], {g: [] for g in GRUPOS_MENU}
    for m in MENU:
        if not (m.get("tipos") is None or tipo in m["tipos"] or (usuario.is_superuser and unidad is None and not m.get("estricto"))):
            continue
        if m.get("aplica") and not m["aplica"](unidad):
            continue
        nombre_url = m["url"].split(":")[-1]
        entrada = {"nombre": m["nombre"], "url": reverse(m["url"]), "nombre_url": nombre_url,
                   "seccion": _seccion_menu(m["url"], tipo),
                   "activo": nombre_url == url_activa, "corto": m.get("corto", m["nombre"])}
        if m.get("grupo") in grupos:
            grupos[m["grupo"]].append(entrada)
        else:
            sueltos.append(entrada)
    menu = []
    for nombre, hijos in grupos.items():
        if len(hijos) == 1:
            menu.append({**hijos[0], "nombre": hijos[0]["corto"]})
        elif hijos:
            hijos.sort(key=lambda h: h["seccion"] == "Consultas")
            menu.append({"nombre": nombre, "grupo": True, "hijos": hijos, "activo": any(h["activo"] for h in hijos)})
    return menu + sueltos


def sistema(request):
    """Variables comunes de las plantillas."""
    from .plazos import modo_atemporal_activo

    usuario = getattr(request, "user", None)
    unidad = getattr(usuario, "unidad", None) if usuario and usuario.is_authenticated else None
    url_activa = request.resolver_match.url_name if getattr(request, "resolver_match", None) else ""
    return {
        "demostracion_atemporal": modo_atemporal_activo(),
        "menu_extra": armar_menu(usuario, unidad, url_activa),
        "unidad_actual": unidad,
        "MAPA_TESELAS_URL": settings.MAPA_TESELAS_URL,
        "CALCULADORA_URL": settings.CALCULADORA_URL,
    }
