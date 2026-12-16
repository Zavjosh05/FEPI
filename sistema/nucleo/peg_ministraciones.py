"""Script y servicio específico de PEG para mover un registro entre sus cuatro ministraciones y cierre.

Permite elegir un solo folio del Programa Estatal de Guardabosques (PEG) —ya sea del escenario de prueba o registrado a
mano en pantalla— y llevarlo paso a paso a cualquiera de sus cuatro ministraciones (1, 2, 3 o 4) o al cierre del
ejercicio, eligiendo el punto de parada dentro de la ministración destino:

- ``reportes``: llena y valida en CASPEG todos los reportes mensuales de la ministración destino (listo para solicitar
  el pago en pantalla);
- ``solicitud``: completa los soportes (oficio y estado de cuenta), envía la solicitud de pago y Finanzas la acepta
  (listo para registrar el depósito);
- ``enviado``: Finanzas registra el depósito bancario (listo para que el Guardabosque confirme recepción y suba su acuse
  de depósito desde el portal);
- ``verificado``: completa el depósito, confirma la recepción con acuse PDF y verifica el acuse en Delegación.

Usa únicamente los servicios del sistema (sin saltar validaciones ni crear registros por fuera), respeta lo que ya se
capturó a mano en pantalla o en el portal, y nunca modifica otros expedientes de PEG.

``mover_grupo`` lleva varios folios (o ``todos`` los de PEG del ejercicio) al mismo destino, uno por uno y cada uno en su
propia transacción: si uno no puede avanzar, se anota el motivo y los demás siguen.
"""
import os
from dataclasses import dataclass
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from . import escenario, plazos
from .models import Expediente

DESTINOS = ("1", "2", "3", "4", "cierre")
MODOS = ("reportes", "solicitud", "enviado", "verificado")


@dataclass
class ResultadoMovimiento:
    expediente: Expediente
    pasos: list[str]
    filas: list[dict]
    total_aprobado: Decimal
    total_pagado: Decimal


def expedientes_peg():
    """Expedientes de PEG del ejercicio vigente (tanto del escenario como capturados a mano)."""
    return (
        Expediente.objects.filter(ejercicio__anio=escenario.ANIO, ejercicio__programa__clave="PEG")
        .select_related("estado", "solicitante", "persona_beneficiaria", "delegacion", "contrato", "ejercicio__programa")
        .order_by("id")
    )


def _clave_ministracion_actual(exp):
    pagadas = list(
        exp.solicitudes_pago.filter(estado="pagada")
        .order_by("ministracion")
        .values_list("ministracion", flat=True)
    )
    return pagadas


def listar_peg():
    """Resumen compacto de los registros de PEG disponibles en la base."""
    from ejecucion import reportes

    salida = []
    for exp in expedientes_peg():
        contrato = getattr(exp, "contrato", None)
        firmado = bool(contrato and contrato.firmado)
        pagadas = _clave_ministracion_actual(exp)
        n_rep = exp.comprobaciones.filter(tipo="reporte_mensual").count()
        n_meses = len(reportes.periodos(exp)) if firmado else 0
        salida.append({
            "folio": exp.folio,
            "estado": exp.estado.nombre,
            "estado_clave": exp.estado.clave,
            "firmado": firmado,
            "fecha_firma": timezone.localtime(contrato.firmado_en).strftime("%d/%m/%Y") if firmado else "Sin firma",
            "reportes": n_rep,
            "meses": n_meses,
            "ministraciones_pagadas": pagadas,
        })
    return salida


def resolver_expediente(folio, *, bloquear=False):
    buscado = (folio or "").strip()
    if not buscado:
        raise ValidationError("Indica el folio de PEG. Usa «listar» para consultar los disponibles.")
    qs = expedientes_peg()
    if bloquear:
        qs = qs.select_for_update(of=("self",))
    try:
        return qs.get(folio__iexact=buscado)
    except Expediente.DoesNotExist:
        raise ValidationError(f"No se encontró el folio en PEG del ejercicio {escenario.ANIO}.") from None


def _asegurar_contrato_firmado(u, exp):
    """Si el folio está entre notificación y firma pendiente, firma solo ese expediente (sin tocar otros)."""
    contrato = getattr(exp, "contrato", None)
    if contrato and contrato.firmado:
        return []
    pasos = []
    if exp.estado.clave == "aprobada":
        pasos += escenario._notificar(u, exp)
        exp = escenario._recargar(exp)
    if exp.estado.clave in ("notificada", "contrato_elaborado"):
        pasos += escenario._contrato(u, exp)
        exp = escenario._recargar(exp)
    if exp.estado.clave == "contrato_en_delegacion":
        pasos += escenario._firma(u, exp)
        exp = escenario._recargar(exp)
    contrato = getattr(exp, "contrato", None)
    if not (contrato and contrato.firmado):
        raise ValidationError(
            f"El expediente {exp.folio} está en «{exp.estado.nombre}» y aún no tiene contrato firmado. "
            "Complete la aprobación y notificación o elija un folio ya firmado."
        )
    return pasos


def _procesar_ministracion(u, exp, numero, modo):
    """Usa los mismos documentos y validaciones que los hitos de PEG por programa."""
    from ejecucion import reportes
    from pagos import pagos, solicitudes
    from pagos.models import EstadoSolicitud as E

    sol = exp.solicitudes_pago.filter(ministracion=numero).first()
    if sol is not None and sol.estado == E.PAGADA:
        if modo == "verificado" and not sol.pago.recepcion_verificada_en:
            return escenario._ministrar(u, exp, numero)
        return []

    if not reportes.periodos_de_ministracion(exp, numero):
        raise ValidationError(f"La ministración {numero} no tiene periodos asignados. Revise el calendario.")
    pasos = escenario._peg_reportes_ministracion(u, exp, numero)
    if modo == "reportes":
        return pasos
    exp = escenario._recargar(exp)
    if modo == "verificado":
        return pasos + escenario._ministrar(u, exp, numero)

    # Paradas intermedias que permiten continuar desde Finanzas o el portal.
    if sol is None or sol.estado in (E.BORRADOR, E.DEVUELTA):
        pasos += escenario._completar_soportes(u, exp, numero)
        sol = solicitudes.enviar_solicitud(
            u["dir_dpf"], escenario._recargar(exp), numero, "Solicitud de pago de demostración.")
    if sol.estado == E.ENVIADA:
        pagos.revisar_solicitud(u["finanzas"], sol, "aceptada", "Soportes completos.")
        sol.refresh_from_db()
        pasos.append(f"Ministración {numero}: solicitud aceptada por Finanzas")
    if sol.estado != E.ACEPTADA:
        raise ValidationError(f"Revise la solicitud de la ministración {numero} antes de continuar.")
    if modo == "enviado":
        pagos.registrar_pago(u["finanzas"], sol, f"DEP-{sol.pk:06d}", timezone.localdate())
        pasos.append(f"Ministración {numero}: depósito enviado por Finanzas. Falta confirmar en el portal.")
    return pasos


def _resultado(exp, pasos):
    from pagos import pagos

    conc = pagos.conciliar_pagos_peg(exp)
    return ResultadoMovimiento(
        expediente=exp, pasos=pasos, filas=pagos.resumen_mensual_peg(exp),
        total_aprobado=conc["total_aprobado"], total_pagado=conc["total_pagado"],
    )


def estado_registro(folio):
    return _resultado(resolver_expediente(folio), [])


@transaction.atomic
def mover_registro(folio, hasta, modo="verificado"):
    """Avanza un folio de demostración sin cambiar fechas de firma ni plazos del ejercicio."""
    if os.environ.get("CARGAR_DEMO") != "1" or not plazos.modo_atemporal_activo():
        raise ValidationError("El avance por folio requiere la demostración y la vigencia de pruebas activas.")
    hasta, modo = str(hasta).strip().lower(), str(modo).strip().lower()
    if hasta not in DESTINOS or modo not in MODOS:
        raise ValidationError("Destino o punto de parada de PEG no válido.")
    if hasta == "cierre" and modo != "verificado":
        raise ValidationError("El cierre requiere verificar los cuatro depósitos.")

    exp = resolver_expediente(folio, bloquear=True)
    if exp.estado.clave == "ejercicio_cerrado":
        return _resultado(exp, [])
    if exp.estado.clave in escenario.SIN_CIERRE:
        raise ValidationError(f"El expediente está en «{exp.estado.nombre}» y no puede avanzar.")
    u = escenario._usuarios()
    pasos = _asegurar_contrato_firmado(u, exp)
    objetivo = 4 if hasta == "cierre" else int(hasta)
    for n in range(1, objetivo + 1):
        pasos += _procesar_ministracion(u, escenario._recargar(exp), n, modo if n == objetivo else "verificado")
    exp = escenario._recargar(exp)
    if hasta == "cierre":
        pasos += escenario._cerrar_peg(u, exp)
        exp = escenario._recargar(exp)
        if exp.estado.clave != "ejercicio_cerrado":
            raise ValidationError(pasos[-1] if pasos else "No se pudo cerrar el expediente.")
    return _resultado(exp, pasos)


TODOS = "todos"


def folios_de(seleccion):
    """Folios a mover: los indicados (sin repetir, en el orden dado) o, con «todos», los de PEG del ejercicio por registro."""
    elegidos = []
    for parte in seleccion or []:
        for f in str(parte).replace(",", " ").split():
            if f.lower() == TODOS:
                return list(expedientes_peg().values_list("folio", flat=True))
            if f.upper() not in (e.upper() for e in elegidos):
                elegidos.append(f)
    if not elegidos:
        raise ValidationError("Indica uno o varios folios de PEG, o «todos». Usa «listar» para consultar los disponibles.")
    return elegidos


def mover_grupo(seleccion, hasta, modo="verificado"):
    """Lleva varios folios al mismo destino. Devuelve ``[(folio, ResultadoMovimiento | None, motivo)]``, uno por folio."""
    if os.environ.get("CARGAR_DEMO") != "1" or not plazos.modo_atemporal_activo():
        raise ValidationError("El avance por folio requiere la demostración y la vigencia de pruebas activas.")
    salida = []
    for folio in folios_de(seleccion):
        try:
            salida.append((folio, mover_registro(folio, hasta, modo), ""))
        except ValidationError as e:
            salida.append((folio, None, "; ".join(e.messages)))
    return salida
