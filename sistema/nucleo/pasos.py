"""Acciones de un expediente y tareas que aún corresponden a otra unidad (HU-8.5, U29)."""
from . import extensiones
from .etapas import ESPERA_COMITE
from .models import TipoUnidad, puede_ver_expediente


def _normalizar(paso, usuario, exp):
    """Los módulos validan el permiso específico. Una espera nunca conserva el destino de la acción."""
    destino = paso.get("url")
    bloqueo = paso.get("bloqueo", "")
    permitido = bool(destino and paso.get("permitido", True) and not bloqueo)
    return {
        "texto": paso["texto"],
        "actor": paso.get("actor") or (usuario.unidad.nombre if usuario.unidad_id else "Administración"),
        "ayuda": paso.get("ayuda") or exp.estado.descripcion or exp.estado.nombre,
        "plazo": paso.get("plazo"),
        "permitido": permitido,
        "url": destino if permitido else None,
        "bloqueo": "" if permitido else (bloqueo or "Esta acción no está disponible para tu cuenta."),
    }


def pasos_expediente(usuario, expediente):
    """Todas las acciones autorizadas, en orden de registro, seguidas de las esperas sin enlace."""
    if not puede_ver_expediente(usuario, expediente) or usuario.es_solo_tecnico or usuario.es_solo_verificador:
        return []
    acciones, esperas = [], []
    for funcion in extensiones.SIGUIENTES_PASOS:
        respuesta = funcion(usuario, expediente)
        if not respuesta:
            continue
        for paso in [respuesta] if isinstance(respuesta, dict) else respuesta:
            fila = _normalizar(paso, usuario, expediente)
            (acciones if fila["permitido"] else esperas).append(fila)

    # En el relevo de ventanilla la unidad anterior aún puede consultar el expediente.
    estado = expediente.estado
    if estado.clave == ESPERA_COMITE:
        from .tareas import lugares_espera, texto_espera

        lugar = lugares_espera([expediente]).get(expediente.pk)
        esperas.append(_normalizar({
            "texto": texto_espera(lugar), "actor": "En espera",
            "bloqueo": "Para continuar se necesita recurso disponible y un acuerdo de reasignación en el orden de la lista.",
        }, usuario, expediente))
    if not acciones and not esperas and estado.clave in (
        "recibida", "visita_programada", "visita_realizada", "enviada_direccion", "faltantes",
    ):
        for tipo in estado.tipos_bandeja:
            if tipo != usuario.tipo_unidad:
                esperas.append(_normalizar({
                    "texto": estado.nombre, "actor": TipoUnidad(tipo).label,
                    "bloqueo": "Pendiente de atención por esta unidad.",
                }, usuario, expediente))
    return acciones + esperas


def siguiente_paso(usuario, expediente):
    """Compatibilidad con el botón principal de recepción. Las esperas solas no producen un botón."""
    pasos = pasos_expediente(usuario, expediente)
    if pasos and pasos[0]["permitido"]:
        return {**pasos[0], "otros": pasos[1:]}
    return None
