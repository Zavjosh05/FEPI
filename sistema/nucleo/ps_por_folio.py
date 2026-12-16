"""Avance de un solo folio de Plantaciones Sustentables (PS) en la demostración, etapa por etapa.

Es el equivalente de ``nucleo.peg_ministraciones`` para PS: toma un folio del ejercicio vigente (del escenario de prueba
o registrado a mano en pantalla) y lo lleva hasta la etapa elegida sin tocar los demás expedientes de PS. Las etapas
propias de PS quedan separadas para revisarlas en pantalla:

- ``visita``, ``validada`` y ``dictaminada``: visita de campo con polígono, validación y dictámenes (solo los casos del
  escenario; un folio capturado a mano hace esas etapas en pantalla);
- ``notificada``, ``contrato`` y ``firmada``: después del Comité y la publicación, que son de todo el listado y se corren
  con ``PS/05_comite.bat`` y ``PS/06_publicar.bat``;
- ``vale``: Vale de Planta emitido sin surtir (para probar el vivero a mano);
- ``planta``: vale surtido y salida del vivero;
- ``m1``: primera ministración pagada;
- ``aviso``: aviso de término entregado, sin verificar;
- ``verificada``: verificación en campo con superficie y sobrevivencia;
- ``m2``: ministraciones restantes pagadas, sin cerrar;
- ``cierre``: expediente en «Ejercicio cerrado».

Usa únicamente los pasos de ``nucleo.escenario`` (que a su vez usan los servicios del sistema), respeta lo que ya se hizo
en pantalla y se puede repetir: lo que ya está hecho se omite.

``mover_grupo`` lleva varios folios (o ``todos`` los de PS del ejercicio) a la misma etapa, uno por uno y cada uno en su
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

DESTINOS = ("visita", "validada", "dictaminada", "notificada", "contrato", "firmada", "vale", "planta", "m1", "aviso",
            "verificada", "m2", "cierre")
DESCRIPCION = {
    "visita": "visita de campo y polígono",
    "validada": "expediente validado por la Dirección",
    "dictaminada": "dictámenes técnico y jurídico",
    "notificada": "resultado y cita de firma notificados",
    "contrato": "contrato elaborado y enviado a la Delegación",
    "firmada": "contrato firmado",
    "vale": "Vale de Planta emitido sin surtir",
    "planta": "vale surtido y salida del vivero",
    "m1": "primera ministración pagada",
    "aviso": "aviso de término entregado",
    "verificada": "verificación en campo registrada",
    "m2": "ministraciones restantes pagadas, sin cerrar",
    "cierre": "expediente cerrado",
}
# Estados en los que el folio todavía espera el Comité o la publicación (pasos de todo el listado de PS).
ANTES_DEL_COMITE = ("recibida", "visita_realizada", "enviada_direccion", "validada", "dictaminada")
ESPERA_PUBLICACION = ("aprobada",)
# Estados de los que el folio ya no sigue el trámite.
DETENIDOS = ("no_factible", "desechada", "lista_espera", "sin_firma_en_plazo")


@dataclass
class ResultadoMovimiento:
    expediente: Expediente
    pasos: list[str]
    resumen: dict


def expedientes_ps():
    """Expedientes de PS del ejercicio vigente (del escenario y capturados a mano)."""
    return (
        Expediente.objects.filter(ejercicio__anio=escenario.ANIO, ejercicio__programa__clave="PS")
        .select_related("estado", "solicitante", "persona_beneficiaria", "delegacion", "ejercicio__programa")
        .order_by("id")
    )


def resolver_expediente(folio, *, bloquear=False):
    buscado = (folio or "").strip()
    if not buscado:
        raise ValidationError("Indica el folio de PS. Usa «listar» para consultar los disponibles.")
    qs = expedientes_ps()
    if bloquear:
        qs = qs.select_for_update(of=("self",))
    try:
        return qs.get(folio__iexact=buscado)
    except Expediente.DoesNotExist:
        raise ValidationError(f"No se encontró el folio en PS del ejercicio {escenario.ANIO}.") from None


def resumen(exp):
    """Situación de las etapas propias de PS: contrato, vale y planta, ministraciones, aviso y verificación."""
    from ejecucion import verificacion
    from nucleo import montos

    contrato = getattr(exp, "contrato", None)
    firmado = bool(contrato and contrato.firmado)
    vale = exp.vales.order_by("-id").first()
    monto = montos.monto_si_aprobado(exp)
    pagadas = set(exp.solicitudes_pago.filter(estado="pagada").values_list("ministracion", flat=True))
    ministraciones = [
        {"numero": m.numero, "importe": m.importe, "pagada": m.numero in pagadas}
        for m in (monto.ministraciones if monto else [])
    ]
    v = verificacion.vigente(exp)
    aviso = exp.comprobaciones.filter(tipo__in=escenario.ENTREGAS).order_by("-id").first()
    return {
        "estado": exp.estado.nombre,
        "estado_clave": exp.estado.clave,
        "modalidad": exp.modalidad.nombre if getattr(exp, "modalidad", None) else "",
        "firma": timezone.localtime(contrato.firmado_en).strftime("%d/%m/%Y") if firmado else "Sin firma",
        "vale": (f"{vale.folio} · {vale.situacion()}" if vale else "Sin vale"),
        "sin_recurso": bool(monto is not None and not monto.ministraciones),
        "ministraciones": ministraciones,
        "total_aprobado": sum((m["importe"] for m in ministraciones), Decimal("0")),
        "total_pagado": sum((m["importe"] for m in ministraciones if m["pagada"]), Decimal("0")),
        "aviso": aviso.nombre if aviso else "Sin entregar",
        "verificacion": (v.get_resultado_display() if v else "Sin verificar"),
    }


def listar_ps():
    """Resumen compacto de los folios de PS disponibles en la base."""
    salida = []
    for exp in expedientes_ps():
        r = resumen(exp)
        salida.append({"folio": exp.folio, **r,
                       "pagadas": [m["numero"] for m in r["ministraciones"] if m["pagada"]]})
    return salida


def estado_registro(folio):
    exp = resolver_expediente(folio)
    return ResultadoMovimiento(exp, [], resumen(exp))


def _pagar_restantes(u, exp):
    """Con la verificación registrada, paga las ministraciones que falten sin cerrar el expediente."""
    from ejecucion import verificacion

    if exp.estado.clave in escenario.SIN_CIERRE or verificacion.vigente(exp) is None:
        return []
    pasos = []
    for n in verificacion.ministraciones_pendientes(exp):
        pasos += escenario._ministrar(u, escenario._recargar(exp), n)
    return pasos


PASOS = {
    "visita": escenario._visita,
    "validada": escenario._validar,
    "dictaminada": escenario._dictaminar,
    "notificada": escenario._notificar,
    "contrato": escenario._contrato,
    "firmada": escenario._firma,
    "vale": escenario._vale_emitido,
    "planta": escenario._planta,
    "m1": escenario._pago,
    "aviso": escenario._comprobacion,
    "verificada": escenario._verificada,
    "m2": _pagar_restantes,
    "cierre": escenario._cerrar,
}


def _revisar_comite(exp, hasta):
    """Las etapas posteriores al dictamen piden que el folio ya haya pasado por el Comité y la publicación."""
    clave = exp.estado.clave
    if clave in ANTES_DEL_COMITE:
        if clave == "dictaminada":
            raise ValidationError(
                f"{exp.folio} está dictaminado y espera al Comité de Evaluación. El Comité y la publicación son de todo "
                "el listado de PS: corre PS/05_comite.bat y PS/06_publicar.bat y vuelve a mover este folio.")
        raise ValidationError(
            f"{exp.folio} está en «{exp.estado.nombre}» y no llegó al dictamen. Si se registró a mano, haz en pantalla "
            "la visita, la validación y los dictámenes; luego corre PS/05_comite.bat y PS/06_publicar.bat.")
    if clave in ESPERA_PUBLICACION:
        raise ValidationError(
            f"{exp.folio} ya fue aprobado por el Comité y espera la publicación de resultados, que es de todo el "
            "listado de PS: corre PS/06_publicar.bat y vuelve a mover este folio.")


@transaction.atomic
def mover_registro(folio, hasta):
    """Lleva un folio de PS hasta ``hasta`` en la demostración, sin tocar los demás expedientes."""
    if os.environ.get("CARGAR_DEMO") != "1" or not plazos.modo_atemporal_activo():
        raise ValidationError("El avance por folio requiere la demostración y la vigencia de pruebas activas.")
    hasta = str(hasta).strip().lower()
    if hasta not in DESTINOS:
        raise ValidationError(f"Etapa de PS no válida: {hasta}. Son {', '.join(DESTINOS)}.")

    exp = resolver_expediente(folio, bloquear=True)
    if exp.estado.clave == "ejercicio_cerrado":
        return ResultadoMovimiento(exp, [], resumen(exp))
    if exp.estado.clave in escenario.SIN_CIERRE or exp.estado.clave in DETENIDOS:
        raise ValidationError(f"{exp.folio} está en «{exp.estado.nombre}» y no puede avanzar.")
    u, pasos = escenario._usuarios(), []
    objetivo = DESTINOS.index(hasta)
    for i, etapa in enumerate(DESTINOS[:objetivo + 1]):
        exp = escenario._recargar(exp)
        if etapa == "notificada":
            _revisar_comite(exp, hasta)
        pasos += PASOS[etapa](u, exp) or []
        exp = escenario._recargar(exp)
        if etapa == "validada" and exp.estado.clave == "faltantes" and i < objetivo:
            # El caso con faltante entrega su otra copia y se valida en la misma corrida (como en escenario.avanzar).
            pasos += PASOS[etapa](u, exp) or []
            exp = escenario._recargar(exp)
        if exp.estado.clave in DETENIDOS or (
                exp.estado.clave in escenario.SIN_CIERRE and exp.estado.clave != "ejercicio_cerrado"):
            pasos.append(f"{exp.folio}: se detiene en «{exp.estado.nombre}».")
            break
    return ResultadoMovimiento(exp, pasos, resumen(exp))


TODOS = "todos"


def folios_de(seleccion):
    """Folios a mover: los indicados (sin repetir, en el orden dado) o, con «todos», los de PS del ejercicio por registro."""
    elegidos = []
    for parte in seleccion or []:
        for f in str(parte).replace(",", " ").split():
            if f.lower() == TODOS:
                return list(expedientes_ps().values_list("folio", flat=True))
            if f.upper() not in (e.upper() for e in elegidos):
                elegidos.append(f)
    if not elegidos:
        raise ValidationError("Indica uno o varios folios de PS, o «todos». Usa «listar» para consultar los disponibles.")
    return elegidos


def mover_grupo(seleccion, hasta):
    """Lleva varios folios a ``hasta``. Devuelve ``[(folio, ResultadoMovimiento | None, motivo)]``, uno por folio."""
    if os.environ.get("CARGAR_DEMO") != "1" or not plazos.modo_atemporal_activo():
        raise ValidationError("El avance por folio requiere la demostración y la vigencia de pruebas activas.")
    salida = []
    for folio in folios_de(seleccion):
        try:
            salida.append((folio, mover_registro(folio, hasta), ""))
        except ValidationError as e:
            salida.append((folio, None, "; ".join(e.messages)))
    return salida
