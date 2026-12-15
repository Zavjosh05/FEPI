"""Riel visual de las seis etapas del trámite para el encabezado del expediente.

Función pura sobre el estado actual del expediente (sin consultas a la base de datos): devuelve las seis etapas
(Recepción, Dictamen, Contrato, Pagos, Ejecución y Cierre) con su situación visual (hecha, actual, alterno,
detenida o pendiente) y su marca.
"""

ETAPAS = (
    (1, "Recepción"),
    (2, "Dictamen"),
    (3, "Contrato"),
    (4, "Pagos"),
    (5, "Ejecución"),
    (6, "Cierre"),
)

# La espera por recurso es una salida del dictamen, no otra etapa del trámite.
ESPERA_COMITE = "lista_espera"
GRUPOS_BANDEJA = ETAPAS[:2] + ((ESPERA_COMITE, "En espera"),) + ETAPAS[2:]
ORDEN_GRUPO = {grupo: indice for indice, (grupo, _) in enumerate(GRUPOS_BANDEJA)}

# Mapa (clave_estado -> (grupo, situacion_en_esa_etapa))
# Cuando etapa_actual == 7, las seis etapas están concluidas.
_MAPA_ESTADOS = {
    "recibida": (1, "actual"),
    "visita_programada": (1, "actual"),
    "visita_realizada": (1, "actual"),
    "enviada_direccion": (1, "actual"),
    "faltantes": (1, "alterno"),
    "desechada": (1, "detenida"),
    "validada": (2, "actual"),
    "dictaminada": (2, "actual"),
    "lista_espera": (ESPERA_COMITE, "alterno"),
    "no_factible": (2, "detenida"),
    "aprobada": (3, "actual"),
    "publicada": (3, "actual"),
    "notificada": (3, "actual"),
    "contrato_elaborado": (3, "actual"),
    "contrato_en_delegacion": (3, "actual"),
    "vale_entregado": (3, "actual"),
    "sin_firma_en_plazo": (3, "alterno"),
    "recurso_liberado": (3, "detenida"),
    "baja": (3, "detenida"),
    "contratada": (4, "actual"),
    "planta_entregada": (4, "actual"),
    "ministracion_solicitada": (4, "actual"),
    "remitida_fiduciaria": (4, "actual"),
    "cheque_emitido": (4, "actual"),
    "cheque_enviado": (4, "actual"),
    "pagada": (5, "actual"),
    "cheque_entregado": (5, "actual"),
    "en_ejecucion": (5, "actual"),
    "comprobacion_enviada": (5, "actual"),
    "verificada": (5, "actual"),
    "reporte_entregado": (5, "actual"),
    "reportes_evaluados": (5, "actual"),
    "caso_fortuito": (5, "alterno"),
    "suspendida": (5, "alterno"),
    "omisiones_por_subsanar": (5, "alterno"),
    "sustitucion": (5, "alterno"),
    "prorroga_solicitada": (5, "alterno"),
    "cancelada": (5, "detenida"),
    "en_devolucion": (5, "detenida"),
    "concluida": (6, "actual"),
    "reintegrada": (6, "alterno"),
    "ejercicio_cerrado": (7, "hecha"),
}

_MARCAS = {
    "hecha": "✓",
    "actual": "●",
    "alterno": "◆",
    "detenida": "✕",
    "pendiente": "·",
}


def riel_etapas(estado):
    """Lista de seis diccionarios {numero, nombre, clase, marca} para el riel del expediente."""
    clave = getattr(estado, "clave", estado)
    paso, situacion = _MAPA_ESTADOS.get(clave, (1, "actual"))
    salida = []
    for num, nombre in ETAPAS:
        if paso == ESPERA_COMITE:
            est = "hecha" if num <= 2 else "pendiente"
        elif paso > 6 or num < paso:
            est = "hecha"
        elif num == paso:
            est = situacion
        else:
            est = "pendiente"
        salida.append({
            "numero": num,
            "nombre": nombre,
            "estado": est,
            "clase": f"etapa-{est}",
            "marca": _MARCAS[est],
        })
    return salida


def etapa_de(estado):
    """Grupo de bandeja (etapa de 1 a 6 o espera del Comité) y su situación."""
    clave = getattr(estado, "clave", estado)
    paso, situacion = _MAPA_ESTADOS.get(clave, (1, "actual"))
    if paso != ESPERA_COMITE and paso > 6:
        return 6, "hecha"
    return paso, situacion


def nombre_etapa(numero):
    return dict(GRUPOS_BANDEJA).get(numero, "")


def estados_de_etapa(numero):
    """Claves de estado que caen en la etapa ``numero`` (el ejercicio cerrado cuenta en Cierre)."""
    return [clave for clave in _MAPA_ESTADOS if etapa_de(clave)[0] == numero]
