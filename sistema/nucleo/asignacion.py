"""Servicio de asignación de expedientes (HU-8.5 · Paso 18).

Soporta asignación manual por el titular, asignación automática equitativa (por menor carga abierta
y desempate por quien lleva más tiempo sin recibir uno, respetando Delegación y ``Tecnico.programas``)
y toma de cola por personal elegible. Todo cambio queda en ``HistoricalRecords`` y en ``Evento``.
"""
from datetime import datetime, timezone as dt_tz
from functools import lru_cache
import json

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Case, CharField, Count, Max, OuterRef, Q, Subquery, Value, When
from django.utils import timezone

from .models import (
    Asignacion,
    ClaveRol,
    EtapaAsignacion,
    Evento,
    Expediente,
    Tecnico,
    TipoTecnico,
    Unidad,
    Usuario,
    puede_ver_expediente,
)
from .trazabilidad import registra_usuario

EPOCH = datetime(1970, 1, 1, tzinfo=dt_tz.utc)

# Las etapas son independientes. Al volver a una etapa se recupera su responsable,
# pero su asignación no debe contar mientras el expediente esté en otra.
ETAPAS_POR_UNIDAD = {
    "delegacion": {
        EtapaAsignacion.RECEPCION: ("recibida", "faltantes", "visita_realizada"),
        EtapaAsignacion.VISITA: ("visita_programada",),
        EtapaAsignacion.VERIFICACION: ("en_ejecucion", "comprobacion_enviada"),
    },
    "direccion": {
        EtapaAsignacion.VALIDACION: ("enviada_direccion",),
        EtapaAsignacion.DICTAMEN_TECNICO: ("validada",),
        EtapaAsignacion.REVISION_REPORTES: ("reporte_entregado",),
    },
    "juridica": {EtapaAsignacion.DICTAMEN_JURIDICO: ("validada",)},
}


@lru_cache(maxsize=1)
def config_asignacion():
    ruta = settings.DATOS_DIR / "asignacion.json"
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def modo_asignacion(unidad, etapa):
    cfg = config_asignacion()
    tipo = unidad.tipo if unidad else ""
    return (cfg.get("por_tipo_unidad") or {}).get(tipo, {}).get(etapa) or cfg.get("modo_por_omision", "automatica_equitativa")


def _programas_con_visita():
    from ejecucion.verificacion import programas_con_visita  # configuración del módulo M4

    return programas_con_visita()


def _etapa_actual(unidad, prefijo=""):
    """La etapa asignable en esta unidad o NULL si solo se consulta el expediente."""
    casos = []
    for etapa, estados in ETAPAS_POR_UNIDAD.get(unidad.tipo if unidad else None, {}).items():
        condicion = Q(**{prefijo + "estado__clave__in": estados})
        if etapa in (EtapaAsignacion.DICTAMEN_TECNICO, EtapaAsignacion.DICTAMEN_JURIDICO):
            condicion &= Q(**{prefijo + etapa.value + "__isnull": True})
        elif etapa == EtapaAsignacion.VERIFICACION:
            condicion &= Q(**{prefijo + "ejercicio__programa__clave__in": _programas_con_visita()})
        casos.append(When(condicion, then=Value(etapa.value)))
    return Case(*casos, output_field=CharField())


def con_asignacion_actual(qs, usuario):
    """Una misma clave (expediente, etapa y unidad) para fila, filtros, contadores y avisos."""
    actual = Asignacion.objects.filter(
        expediente_id=OuterRef("pk"), etapa=OuterRef("etapa_actual"), unidad_id=usuario.unidad_id, vigente=True,
    ).order_by()
    return qs.annotate(
        etapa_actual=_etapa_actual(usuario.unidad),
        responsable_actual_id=Subquery(actual.values("responsable_id")[:1]),
    )


def etapa_de_expediente(expediente, usuario=None):
    if usuario is None:
        # Sin unidad, para consultar una asignación por el estado. En dictamen se prefiere el técnico.
        return next((etapa for etapas in ETAPAS_POR_UNIDAD.values() for etapa, estados in etapas.items()
                     if expediente.estado.clave in estados), None)
    return (Expediente.objects.filter(pk=expediente.pk).annotate(etapa=_etapa_actual(usuario.unidad))
            .values_list("etapa", flat=True).first())


def _asignaciones_abiertas(unidad):
    return Asignacion.objects.filter(
        unidad=unidad, vigente=True, etapa=_etapa_actual(unidad, "expediente__"), expediente__estado__final=False,
    )


def asignacion_vigente(expediente, etapa=None):
    et = etapa or etapa_de_expediente(expediente)
    return expediente.asignaciones.select_related("responsable", "unidad", "asignada_por").filter(
        etapa=et, vigente=True,
    ).first()


def _validar_etapa_del_programa(expediente, etapa):
    if etapa != EtapaAsignacion.VERIFICACION:
        return
    from ejecucion.verificacion import motivo_sin_visita

    motivo = motivo_sin_visita(expediente)
    if motivo:
        raise ValidationError(motivo)


def _validar_responsable_elegible(expediente, unidad, etapa, responsable):
    if not responsable.is_active:
        raise ValidationError(f"La persona «{responsable}» está inactiva y no puede recibir expedientes.")
    if hasattr(responsable, "cuenta_externa"):
        raise ValidationError("Una cuenta externa del portal no puede recibir asignaciones internas.")
    if unidad is not None and responsable.unidad_id and responsable.unidad_id != unidad.pk:
        raise ValidationError(f"«{responsable}» pertenece a otra unidad ({responsable.unidad}), no a {unidad}.")
    if etapa == EtapaAsignacion.VISITA:
        tec = Tecnico.objects.filter(
            usuario=responsable, activo=True, tipo=TipoTecnico.DELEGACION,
        ).first()
        if tec is not None:
            if tec.delegacion_id and tec.delegacion_id != expediente.delegacion_id:
                raise ValidationError(f"El técnico {tec.nombre} pertenece a otra Delegación.")
            if tec.programas.exists() and not tec.programas.filter(pk=expediente.programa.pk).exists():
                raise ValidationError(
                    f"El técnico {tec.nombre} no está habilitado para el programa {expediente.programa.clave}."
                )


def candidatos_para_etapa(unidad, etapa, *, programa=None):
    """Devuelve usuarios activos elegibles de ``unidad`` para atender ``etapa`` (y ``programa`` en visitas)."""
    if unidad is None:
        return []
    base = Usuario.objects.filter(is_active=True, unidad=unidad, cuenta_externa__isnull=True).order_by("id")
    if etapa == EtapaAsignacion.VISITA:
        tecs = Tecnico.objects.filter(
            activo=True, tipo=TipoTecnico.DELEGACION, delegacion=unidad, usuario__isnull=False, usuario__is_active=True,
        )
        if programa is not None:
            tecs = tecs.filter(programas=programa)
        ids_tec = list(tecs.values_list("usuario_id", flat=True).distinct())
        if ids_tec:
            return list(Usuario.objects.filter(pk__in=ids_tec).order_by("id"))
        roles_vis = list(base.filter(roles__rol=ClaveRol.TECNICO_CAMPO).distinct())
        if roles_vis:
            return roles_vis
    if etapa == EtapaAsignacion.VERIFICACION:
        verifs = list(base.filter(roles__rol=ClaveRol.VERIFICADOR).distinct())
        if verifs:
            return verifs
    return list(base)


def _clave_equidad(usuario, etapa):
    """(expedientes_abiertos_en_etapa, ultima_fecha_asignacion_en_etapa, usuario.pk)."""
    abiertos = _asignaciones_abiertas(usuario.unidad).filter(responsable=usuario, etapa=etapa).count()
    ultima = Asignacion.objects.filter(responsable=usuario, etapa=etapa).aggregate(
        m=Max("fecha_asignacion"),
    )["m"]
    return (abiertos, ultima or EPOCH, usuario.pk)


@registra_usuario
def asignar_manual(actor, expediente, etapa, responsable, *, unidad=None, motivo="", permitir_sin_titular=False):
    """Asigna o reasigna manualmente un expediente en una etapa. Exige motivo al reasignar."""
    if not permitir_sin_titular and not (actor.es_administrador or actor.es_titular):
        raise PermissionDenied("Solo la persona titular de la unidad o el administrador puede asignar expedientes.")
    if not actor.es_administrador and not puede_ver_expediente(actor, expediente):
        raise PermissionDenied("El expediente no pertenece a su unidad.")
    if etapa not in set(EtapaAsignacion.values):
        raise ValidationError(f"Etapa de asignación no válida: {etapa}.")
    _validar_etapa_del_programa(expediente, etapa)
    unidad_eff = unidad or responsable.unidad or actor.unidad or expediente.delegacion
    _validar_responsable_elegible(expediente, unidad_eff, etapa, responsable)

    prev = asignacion_vigente(expediente, etapa)
    motivo_limpio = (motivo or "").strip()
    if prev is not None and prev.responsable_id != responsable.pk and not motivo_limpio:
        raise ValidationError("Indique el motivo para reasignar el expediente a otra persona.")

    with transaction.atomic():
        if prev is not None:
            if prev.responsable_id == responsable.pk:
                return prev
            prev.vigente = False
            prev.motivo_reasignacion = motivo_limpio[:500]
            prev._change_reason = f"Reasignado a {responsable.username}: {motivo_limpio[:60]}"
            prev.save()
        nueva = Asignacion(
            expediente=expediente,
            etapa=etapa,
            unidad=unidad_eff,
            responsable=responsable,
            asignada_por=actor,
            vigente=True,
            motivo_reasignacion=motivo_limpio[:500],
        )
        nueva._change_reason = (
            f"Reasignación ({motivo_limpio[:60]})" if prev else f"Asignación manual a {responsable.username}"
        )
        nueva.save()
        if prev is not None:
            desc = (
                f"Expediente reasignado en etapa «{nueva.get_etapa_display()}» de {prev.responsable} "
                f"a {responsable}. Motivo: {motivo_limpio}."
            )
            tipo_ev = "reasignacion_expediente"
        else:
            desc = f"Expediente asignado en etapa «{nueva.get_etapa_display()}» a {responsable}."
            tipo_ev = "asignacion_expediente"
        Evento.registrar(
            expediente, actor, tipo_ev, desc,
            datos={
                "etapa": etapa,
                "responsable": responsable.username,
                "responsable_anterior": prev.responsable.username if prev else "",
                "motivo": motivo_limpio,
            },
        )
    return nueva


@registra_usuario
def asignar_automatica_equitativa(actor, expediente, etapa, *, unidad=None, candidatos=None):
    """Asigna a quien tenga menos expedientes abiertos en esa etapa; desempata por quien lleva más tiempo sin recibir uno."""
    if etapa not in set(EtapaAsignacion.values):
        raise ValidationError(f"Etapa de asignación no válida: {etapa}.")
    _validar_etapa_del_programa(expediente, etapa)
    unidad_eff = unidad or (actor.unidad if actor and actor.unidad_id else None) or expediente.delegacion
    lista = list(candidatos) if candidatos is not None else candidatos_para_etapa(
        unidad_eff, etapa, programa=expediente.programa,
    )
    # Filtrar solo elegibles para el programa/delegación
    elegibles = []
    for u in lista:
        try:
            _validar_responsable_elegible(expediente, unidad_eff, etapa, u)
            elegibles.append(u)
        except ValidationError:
            continue
    if not elegibles:
        raise ValidationError(
            f"No hay personal elegible en {unidad_eff} para la etapa «{EtapaAsignacion(etapa).label}»."
        )
    elegido = min(elegibles, key=lambda u: _clave_equidad(u, etapa))
    return asignar_manual(
        actor, expediente, etapa, elegido, unidad=unidad_eff,
        motivo="Asignación automática equitativa" if asignacion_vigente(expediente, etapa) else "",
        permitir_sin_titular=True,
    )


@registra_usuario
def tomar_de_cola(usuario, expediente, etapa=None):
    """La persona toma un expediente sin asignar de su unidad."""
    if not puede_ver_expediente(usuario, expediente):
        raise PermissionDenied("El expediente no pertenece a su unidad.")
    with transaction.atomic():
        expediente = Expediente.objects.select_for_update().get(pk=expediente.pk)
        et = etapa_de_expediente(expediente, usuario)
        if not et or (etapa and etapa != et):
            raise ValidationError("La etapa actual no se puede tomar desde su unidad.")
        prev = asignacion_vigente(expediente, et)
        if prev is not None:
            if prev.responsable_id == usuario.pk:
                return prev
            raise ValidationError(f"Ya la tomó otra persona: el expediente está asignado a {prev.responsable}.")
        return asignar_manual(
            usuario, expediente, et, usuario, unidad=usuario.unidad or expediente.delegacion,
            permitir_sin_titular=True,
        )


def carga_por_persona(unidad, etapa=None):
    """Carga de expedientes abiertos por persona activa en ``unidad`` para el panel del titular."""
    if unidad is None:
        return []
    filtro_asig = Q(asignaciones_responsable__in=_asignaciones_abiertas(unidad))
    if etapa:
        filtro_asig &= Q(asignaciones_responsable__etapa=etapa)
    qs = (
        Usuario.objects.filter(is_active=True, unidad=unidad, cuenta_externa__isnull=True)
        .annotate(
            abiertos=Count("asignaciones_responsable", filter=filtro_asig),
            ultima=Max("asignaciones_responsable__fecha_asignacion"),
        )
        .order_by("-abiertos", "username")
    )
    return list(qs)


# ----------------------------------------------------------------------------- B-05 · cola de verificadores
ESTADOS_COLA_VERIFICACION = ("en_ejecucion", "comprobacion_enviada")


def _es_verificador(usuario):
    return usuario.roles.filter(rol=ClaveRol.VERIFICADOR).exists()


def verificaciones_disponibles(usuario):
    """B-05 · Verificaciones sin asignar de la Delegación del verificador cuando la etapa «verificacion» está en modo
    «cola» (``asignacion.json``). Se ordenan por cercanía si la persona tiene perfil técnico con municipio base
    (distancia entre cabeceras) y después por fecha de recepción."""
    from recepcion import campo

    from .models import Expediente

    if not usuario.unidad_id or not _es_verificador(usuario):
        return []
    if modo_asignacion(usuario.unidad, EtapaAsignacion.VERIFICACION) != "cola":
        return []
    qs = (Expediente.objects.filter(delegacion_id=usuario.unidad_id, estado__clave__in=ESTADOS_COLA_VERIFICACION,
                                     ejercicio__programa__clave__in=_programas_con_visita())
          .exclude(asignaciones__vigente=True, asignaciones__etapa=EtapaAsignacion.VERIFICACION)
          .select_related("ejercicio__programa", "predio__municipio", "solicitante", "estado").distinct())
    base = Tecnico.objects.filter(usuario=usuario).select_related("municipio_base").first()
    lista = list(qs)
    for e in lista:
        e.distancia_km = campo.distancia_km(base.municipio_base, e.predio.municipio) if base else None
    lejos = float("inf")
    lista.sort(key=lambda e: (e.distancia_km if e.distancia_km is not None else lejos, e.fecha_recepcion, e.pk))
    return lista


@registra_usuario
def tomar_verificacion(usuario, expediente):
    """B-05 · El verificador toma una verificación de la cola (bloqueo: solo una persona la gana)."""
    from .models import Expediente

    if not usuario.unidad_id or not _es_verificador(usuario):
        raise PermissionDenied("Solo el personal verificador de la Delegación toma verificaciones de la cola.")
    if modo_asignacion(usuario.unidad, EtapaAsignacion.VERIFICACION) != "cola":
        raise ValidationError("La verificación de esta unidad no está en modo «cola».")
    with transaction.atomic():
        exp = Expediente.objects.select_for_update().get(pk=expediente.pk)
        if (exp.delegacion_id != usuario.unidad_id or exp.estado.clave not in ESTADOS_COLA_VERIFICACION
                or exp.programa.clave not in _programas_con_visita()):
            raise ValidationError("Esta verificación no está disponible para su Delegación.")
        prev = asignacion_vigente(exp, EtapaAsignacion.VERIFICACION)
        if prev is not None:
            if prev.responsable_id == usuario.pk:
                return prev
            raise ValidationError("Ya la tomó otra persona.")
        nueva = Asignacion(expediente=exp, etapa=EtapaAsignacion.VERIFICACION, unidad=usuario.unidad,
                           responsable=usuario, asignada_por=usuario, vigente=True)
        nueva._change_reason = f"Tomada de la cola por {usuario.username}"
        nueva.save()
        Evento.registrar(
            exp, usuario, "asignacion_expediente",
            f"{usuario} tomó la verificación de la cola.",
            datos={"etapa": EtapaAsignacion.VERIFICACION, "responsable": usuario.username, "cola": True},
        )
    return nueva
