"""HU-5.1 a HU-5.3 · La misma etapa de pago en el encabezado y en la tarjeta de cada ministración."""
from decimal import Decimal

from nucleo.models import TipoUnidad

from . import pagos
from .models import EstadoSolicitud


def etapa(exp, sol):
    """Estado y próximo relevo. La remisión genera un registro de Pago antes de entregar el cheque."""
    def fila(estado, unidad, accion):
        return {"estado": estado, "unidad": unidad, "actor": unidad.label if unidad else "", "accion": accion}

    n = sol.ministracion
    estado = sol.get_estado_display()
    if sol.estado == EstadoSolicitud.ENVIADA:
        return fila(estado, TipoUnidad.ADMIN_FINANZAS, f"Revisar la solicitud de pago de la ministración {n}")
    if sol.estado == EstadoSolicitud.ACEPTADA:
        if pagos.es_fiduciaria(exp):
            return fila(estado, TipoUnidad.SECRETARIA_COMITE, "Solicitar el pago a la Fiduciaria")
        return fila(estado, TipoUnidad.ADMIN_FINANZAS, f"Registrar el pago de la ministración {n}")
    cheque = sol.cheque
    if cheque:
        if cheque.cobrado:
            return fila("Cheque cobrado", None, "")
        if cheque.entregado:
            return fila("Cheque entregado, por cobrar", None, "La Delegación o la Fiduciaria registra el cobro.")
        if cheque.enviado:
            return fila("Cheque en la Delegación", TipoUnidad.DELEGACION, "Registrar la entrega del cheque")
        return fila("Cheque emitido", TipoUnidad.FIDUCIARIA, "Enviar el cheque a la Delegación")
    if sol.estado == EstadoSolicitud.REMITIDA:
        return fila(estado, TipoUnidad.FIDUCIARIA, "Emitir el cheque")
    return fila(estado, None, "")


def por_solicitar(fila):
    sol = fila["solicitud"]
    estado = sol.get_estado_display() if sol else "Sin solicitar"
    if not fila["puede"]:
        return {"estado": estado, "accion": fila["motivo"]}
    if fila["faltan"]:
        return {"estado": estado, "accion": "Complete los soportes pendientes antes de enviar."}
    devuelta = sol and sol.estado == EstadoSolicitud.DEVUELTA
    return {"estado": estado, "actor": TipoUnidad.DIRECCION.label,
            "accion": "Corregir y reenviar la solicitud" if devuelta else "Enviar la solicitud a Administración y Finanzas"}


def resumen(exp, filas):
    """Usar los importes ajustados. Un cheque cuenta al entregarse, tal como en cheques.registrar_entrega."""
    pagado = pendiente = por_cobrar = Decimal("0")
    for fila in filas:
        sol, cheque = fila["solicitud"], fila["cheque"]
        fila["avance"] = etapa(exp, sol) if fila["enviada"] else por_solicitar(fila)
        if fila["pago"]:
            pagado += fila["pago"].importe
        elif cheque and cheque.entregado:
            pagado += cheque.importe
            if not cheque.cobrado:
                por_cobrar += cheque.importe
        else:
            pendiente += sol.importe if fila["enviada"] else fila["importe"]
    return {"pagado": pagado, "pendiente": pendiente, "por_cobrar": por_cobrar}
