"""HU-8.9 (Paso 23 · Punto 24 · DEC-7): bloqueo de etapas cerradas y solicitud/autorización de correcciones.

Reglas:
1. Cada etapa del trámite tiene estados en los que está abierta de forma normal; fuera de ellos queda cerrada.
2. En una etapa cerrada no se puede editar salvo que exista una ``SolicitudCorreccion`` en estado ``autorizada``
   y dentro de su vigencia para esa etapa exacta.
3. Quien solicita la corrección indica qué cambiar y por qué; la solicitud llega al **titular** de la unidad
   responsable de esa etapa (DEC-7, D-75).
4. El titular autoriza (abre SOLO esa etapa hasta guardar o hasta ``vigente_hasta``) o rechaza con motivo obligatorio.
5. Al guardar la corrección se consume la autorización (``usada``) y los pasos posteriores que dependen de esa etapa
   quedan marcados «por revisar» hasta ser reconfirmados. Todo queda en ``Evento`` y ``django-simple-history``.
"""
from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .models import (
    EstadoCorreccion, EtapaCorreccion, Evento, SolicitudCorreccion, TipoUnidad, Unidad, puede_ver_expediente,
)
from .trazabilidad import registra_usuario

# Configuración declarativa de etapas cerrables y sus dependencias posteriores
ETAPAS_CONFIG = {
    EtapaCorreccion.REQUISITOS: {
        "orden": 10,
        "estados_abiertos": {"recibida", "visita_programada", "visita_realizada", "faltantes"},
        "tipo_unidad": TipoUnidad.DELEGACION,
        "dependientes": [
            EtapaCorreccion.VALIDACION,
            EtapaCorreccion.DICTAMEN_TECNICO,
            EtapaCorreccion.DICTAMEN_JURIDICO,
        ],
        "pestana": "requisitos",
    },
    EtapaCorreccion.UBICACION: {
        "orden": 15,
        "estados_abiertos": {"recibida", "visita_programada", "visita_realizada", "enviada_direccion", "faltantes", "validada"},
        "tipo_unidad": TipoUnidad.DELEGACION,
        "dependientes": [
            EtapaCorreccion.DICTAMEN_TECNICO,
            EtapaCorreccion.CONTRATO,
            EtapaCorreccion.VERIFICACION,
        ],
        "pestana": "ubicacion",
    },
    EtapaCorreccion.VALIDACION: {
        "orden": 20,
        "estados_abiertos": {"enviada_direccion"},
        "tipo_unidad": TipoUnidad.DIRECCION,
        "dependientes": [
            EtapaCorreccion.DICTAMEN_TECNICO,
            EtapaCorreccion.DICTAMEN_JURIDICO,
        ],
        "pestana": "validacion",
    },
    EtapaCorreccion.DICTAMEN_TECNICO: {
        "orden": 30,
        "estados_abiertos": {"validada"},
        "tipo_unidad": TipoUnidad.DIRECCION,
        "dependientes": [EtapaCorreccion.CONTRATO],
        "pestana": "dictamenes",
    },
    EtapaCorreccion.DICTAMEN_JURIDICO: {
        "orden": 35,
        "estados_abiertos": {"validada"},
        "tipo_unidad": TipoUnidad.JURIDICA,
        "dependientes": [EtapaCorreccion.CONTRATO],
        "pestana": "dictamenes",
    },
    EtapaCorreccion.CONTRATO: {
        "orden": 50,
        "estados_abiertos": {"notificada", "contrato_elaborado", "contrato_en_delegacion"},
        "tipo_unidad": TipoUnidad.JURIDICA,
        "dependientes": [EtapaCorreccion.VERIFICACION],
        "pestana": "contrato",
    },
    EtapaCorreccion.VERIFICACION: {
        "orden": 70,
        "estados_abiertos": {"comprobacion_enviada"},
        "tipo_unidad": TipoUnidad.DIRECCION,
        "dependientes": [],
        "pestana": "ejecucion",
    },
}

PESTANA_A_ETAPA = {
    "requisitos": EtapaCorreccion.REQUISITOS,
    "ubicacion": EtapaCorreccion.UBICACION,
    "validacion": EtapaCorreccion.VALIDACION,
    "dictamenes": EtapaCorreccion.DICTAMEN_TECNICO,
    "contrato": EtapaCorreccion.CONTRATO,
    "ejecucion": EtapaCorreccion.VERIFICACION,
}


def unidad_responsable_etapa(expediente, etapa):
    """Devuelve la Unidad responsable de la etapa (a cuyo titular llega la solicitud, DEC-7)."""
    cfg = ETAPAS_CONFIG.get(etapa)
    if cfg is None:
        raise ValidationError(f"Etapa de corrección no reconocida: {etapa}.")
    tipo = cfg["tipo_unidad"]
    if tipo == TipoUnidad.DELEGACION:
        return expediente.delegacion
    if tipo == TipoUnidad.DIRECCION:
        u = expediente.programa.unidades_responsables.filter(tipo=TipoUnidad.DIRECCION).first()
        if u is not None:
            return u
    u = Unidad.objects.filter(tipo=tipo, activa=True).first()
    return u or expediente.delegacion


def etapa_abierta_normalmente(expediente, etapa):
    """True si el estado actual del expediente permite editar esta etapa sin autorización extraordinaria."""
    cfg = ETAPAS_CONFIG.get(etapa)
    if cfg is None:
        return False
    return expediente.estado.clave in cfg["estados_abiertos"]


def etapa_cerrada(expediente, etapa):
    """True si la etapa ya quedó cerrada (no se puede editar sin autorización del titular)."""
    if etapa not in ETAPAS_CONFIG:
        return False
    if etapa_abierta_normalmente(expediente, etapa):
        return False
    # Solo se considera «cerrada» (y no futura sin abrir) si el expediente ya llegó al menos a su fase o está en estado final.
    orden_actual = expediente.estado.orden
    if expediente.estado.final:
        return True
    if etapa == EtapaCorreccion.REQUISITOS:
        return True  # en cuanto sale de recibida/visita/faltantes, requisitos está cerrada
    if etapa == EtapaCorreccion.UBICACION:
        return orden_actual >= 40
    if etapa == EtapaCorreccion.VALIDACION:
        return orden_actual >= 30
    if etapa in (EtapaCorreccion.DICTAMEN_TECNICO, EtapaCorreccion.DICTAMEN_JURIDICO):
        return orden_actual >= 40
    if etapa == EtapaCorreccion.CONTRATO:
        return orden_actual >= 60
    if etapa == EtapaCorreccion.VERIFICACION:
        return orden_actual >= 80
    return False


def autorizacion_vigente(expediente, etapa, ahora=None):
    """Devuelve la ``SolicitudCorreccion`` autorizada y vigente para ``(expediente, etapa)``, o None.
    Si había una autorizada cuyo plazo expiró, la marca como ``vencida``."""
    ahora = ahora or timezone.now()
    qs = SolicitudCorreccion.objects.filter(
        expediente=expediente, etapa=etapa, estado=EstadoCorreccion.AUTORIZADA,
    ).order_by("-resuelta_en", "-id")
    for sol in qs:
        if sol.vigente_hasta is not None and sol.vigente_hasta < ahora:
            sol.estado = EstadoCorreccion.VENCIDA
            sol._change_reason = "Vigencia de la autorización expirada"
            sol.save(update_fields=["estado"])
            continue
        return sol
    return None


def solicitud_pendiente(expediente, etapa):
    return SolicitudCorreccion.objects.filter(
        expediente=expediente, etapa=etapa, estado=EstadoCorreccion.PENDIENTE,
    ).order_by("-solicitada_en", "-id").first()


def puede_editar_etapa(usuario, expediente, etapa):
    """True si el usuario puede editar la etapa (abierta normalmente o con autorización vigente para esa etapa)."""
    if not puede_ver_expediente(usuario, expediente):
        return False
    if etapa_abierta_normalmente(expediente, etapa):
        return True
    return autorizacion_vigente(expediente, etapa) is not None


def puede_resolver_correccion(usuario, solicitud):
    """Solo el titular de la unidad responsable de la etapa (o un administrador) puede resolver (DEC-7)."""
    if not usuario or not usuario.is_authenticated:
        return False
    if getattr(usuario, "es_administrador", False) or usuario.is_superuser:
        return True
    return bool(
        getattr(usuario, "es_titular", False)
        and usuario.unidad_id
        and usuario.unidad_id == solicitud.unidad_responsable_id
    )


@registra_usuario
def solicitar_correccion(usuario, expediente, etapa, que_cambiar, motivo):
    """Crea una solicitud de corrección sobre una etapa cerrada, dirigida al titular de la unidad responsable."""
    if not puede_ver_expediente(usuario, expediente):
        raise PermissionDenied("El expediente no pertenece a su unidad.")
    if etapa not in EtapaCorreccion.values:
        raise ValidationError("Seleccione una etapa válida del expediente.")
    if not etapa_cerrada(expediente, etapa):
        raise ValidationError("Esta etapa no está cerrada; no necesita solicitud de corrección.")
    que_cambiar = (que_cambiar or "").strip()
    motivo = (motivo or "").strip()
    if not que_cambiar:
        raise ValidationError("Indique qué necesita cambiar en la etapa cerrada.")
    if not motivo:
        raise ValidationError("Indique el motivo de la corrección solicitada.")
    if solicitud_pendiente(expediente, etapa) is not None:
        raise ValidationError("Ya existe una solicitud de corrección pendiente de autorización para esta etapa.")
    if autorizacion_vigente(expediente, etapa) is not None:
        raise ValidationError("Esta etapa ya cuenta con una autorización de corrección vigente.")
    unidad = unidad_responsable_etapa(expediente, etapa)
    with transaction.atomic():
        sol = SolicitudCorreccion.objects.create(
            expediente=expediente,
            etapa=etapa,
            unidad_responsable=unidad,
            solicitante=usuario,
            que_cambiar=que_cambiar,
            motivo=motivo,
            estado=EstadoCorreccion.PENDIENTE,
        )
        Evento.registrar(
            expediente,
            usuario,
            "correccion_solicitada",
            f"Solicitud de corrección en «{sol.get_etapa_display()}» enviada al titular de {unidad.nombre}: "
            f"{que_cambiar} (motivo: {motivo}).",
            datos={"solicitud_correccion": sol.pk, "etapa": etapa, "unidad_responsable": unidad.clave},
        )
    return sol


@registra_usuario
def resolver_correccion(titular, solicitud, aprobar, motivo="", horas_vigencia=24):
    """El titular de la unidad responsable autoriza o rechaza (con motivo obligatorio) una solicitud de corrección."""
    if not puede_resolver_correccion(titular, solicitud):
        raise PermissionDenied(
            f"Solo el titular de {solicitud.unidad_responsable.nombre} puede autorizar o rechazar esta corrección."
        )
    solicitud.refresh_from_db()
    if solicitud.estado != EstadoCorreccion.PENDIENTE:
        raise ValidationError(f"La solicitud ya fue resuelta ({solicitud.get_estado_display()}).")
    motivo = (motivo or "").strip()
    if not aprobar and not motivo:
        raise ValidationError("Indique el motivo del rechazo de la solicitud de corrección.")
    ahora = timezone.now()
    with transaction.atomic():
        solicitud.resuelta_por = titular
        solicitud.resuelta_en = ahora
        solicitud.motivo_resolucion = motivo if not aprobar else motivo
        if aprobar:
            solicitud.estado = EstadoCorreccion.AUTORIZADA
            solicitud.vigente_hasta = ahora + timedelta(hours=horas_vigencia)
            solicitud._change_reason = f"Autorizada por {titular.username}"
            solicitud.save()
            Evento.registrar(
                solicitud.expediente,
                titular,
                "correccion_autorizada",
                f"Corrección autorizada en «{solicitud.get_etapa_display()}» hasta "
                f"{timezone.localtime(solicitud.vigente_hasta):%d/%m/%Y %H:%M} h."
                + (f" Nota: {motivo}" if motivo else ""),
                datos={"solicitud_correccion": solicitud.pk, "etapa": solicitud.etapa},
            )
        else:
            solicitud.estado = EstadoCorreccion.RECHAZADA
            solicitud.vigente_hasta = None
            solicitud._change_reason = f"Rechazada por {titular.username}: {motivo}"[:100]
            solicitud.save()
            Evento.registrar(
                solicitud.expediente,
                titular,
                "correccion_rechazada",
                f"Corrección rechazada en «{solicitud.get_etapa_display()}»: {motivo}",
                motivo=motivo,
                datos={"solicitud_correccion": solicitud.pk, "etapa": solicitud.etapa},
            )
    return solicitud


def _dependientes_existentes(expediente, etapa):
    """Devuelve las etapas dependientes posteriores que ya fueron emitidas o registradas en el expediente."""
    dependientes = ETAPAS_CONFIG.get(etapa, {}).get("dependientes", [])
    resultado = []
    for dep in dependientes:
        if dep == EtapaCorreccion.VALIDACION and expediente.validaciones.exists():
            resultado.append(dep)
        elif dep == EtapaCorreccion.DICTAMEN_TECNICO and (
            getattr(expediente, "dictamen_tecnico", None) is not None
        ):
            resultado.append(dep)
        elif dep == EtapaCorreccion.DICTAMEN_JURIDICO and (
            getattr(expediente, "dictamen_juridico", None) is not None
        ):
            resultado.append(dep)
        elif dep == EtapaCorreccion.CONTRATO and getattr(expediente, "contrato", None) is not None:
            resultado.append(dep)
        elif dep == EtapaCorreccion.VERIFICACION and expediente.verificaciones.exists():
            resultado.append(dep)
    return resultado


@registra_usuario
def consumir_autorizacion(usuario, expediente, etapa, descripcion_cambio=""):
    """Al guardar el cambio en una etapa reabierta por autorización, cierra la autorización (``usada``)
    y marca los pasos posteriores dependientes como «por revisar»."""
    sol = autorizacion_vigente(expediente, etapa)
    if sol is None:
        return None
    ahora = timezone.now()
    deps = _dependientes_existentes(expediente, etapa)
    marcados = [
        {
            "etapa": str(dep),
            "etiqueta": EtapaCorreccion(dep).label,
            "estado": "por_revisar",
            "reconfirmado_en": None,
            "reconfirmado_por": "",
        }
        for dep in deps
    ]
    with transaction.atomic():
        sol.estado = EstadoCorreccion.USADA
        sol.aplicada_en = ahora
        sol.aplicada_por = usuario
        sol.pasos_por_revisar = marcados
        sol._change_reason = f"Corrección aplicada en {sol.get_etapa_display()}"
        sol.save()
        etiquetas = ", ".join(m["etiqueta"] for m in marcados)
        desc = f"Corrección aplicada en «{sol.get_etapa_display()}»"
        if descripcion_cambio:
            desc += f" ({descripcion_cambio})"
        if etiquetas:
            desc += f". Pasos posteriores marcados «por revisar»: {etiquetas}."
        else:
            desc += "."
        Evento.registrar(
            expediente,
            usuario,
            "correccion_aplicada",
            desc,
            datos={
                "solicitud_correccion": sol.pk,
                "etapa": etapa,
                "pasos_por_revisar": [m["etapa"] for m in marcados],
            },
        )
    return sol


def pasos_por_revisar_de(expediente):
    """Lista de pasos posteriores del expediente pendientes de reconfirmar tras una corrección."""
    pendientes = []
    vistas = set()
    for sol in expediente.solicitudes_correccion.filter(estado=EstadoCorreccion.USADA).order_by("-aplicada_en", "-id"):
        for item in sol.pasos_por_revisar or []:
            if item.get("estado") == "por_revisar" and item.get("etapa") not in vistas:
                vistas.add(item["etapa"])
                pendientes.append({
                    "solicitud_id": sol.pk,
                    "etapa": item["etapa"],
                    "etiqueta": item.get("etiqueta") or item["etapa"],
                    "origen_etapa": sol.get_etapa_display(),
                    "aplicada_en": sol.aplicada_en,
                    "pestana": ETAPAS_CONFIG.get(item["etapa"], {}).get("pestana", "solicitud"),
                })
    return pendientes


@registra_usuario
def reconfirmar_paso(usuario, expediente, etapa, nota=""):
    """Marca como reconfirmado un paso posterior que estaba «por revisar» tras una corrección anterior."""
    if not puede_ver_expediente(usuario, expediente):
        raise PermissionDenied("El expediente no pertenece a su unidad.")
    ahora = timezone.now()
    actualizadas = 0
    with transaction.atomic():
        for sol in expediente.solicitudes_correccion.filter(estado=EstadoCorreccion.USADA):
            cambio = False
            nueva_lista = []
            for item in sol.pasos_por_revisar or []:
                if item.get("etapa") == etapa and item.get("estado") == "por_revisar":
                    item = dict(item)
                    item["estado"] = "reconfirmado"
                    item["reconfirmado_en"] = ahora.isoformat()
                    item["reconfirmado_por"] = usuario.username
                    item["nota"] = (nota or "").strip()[:300]
                    cambio = True
                nueva_lista.append(item)
            if cambio:
                sol.pasos_por_revisar = nueva_lista
                sol._change_reason = f"Paso «{etapa}» reconfirmado"
                sol.save(update_fields=["pasos_por_revisar"])
                actualizadas += 1
        if actualizadas:
            etiqueta = EtapaCorreccion(etapa).label if etapa in EtapaCorreccion.values else etapa
            Evento.registrar(
                expediente,
                usuario,
                "paso_reconfirmado",
                f"Paso «{etiqueta}» reconfirmado tras corrección anterior."
                + (f" Nota: {nota.strip()}" if (nota or "").strip() else ""),
                datos={"etapa": etapa},
            )
    return actualizadas


def pendientes_para_titular(usuario):
    """Solicitudes de corrección pendientes que puede resolver ``usuario``."""
    if not usuario or not usuario.is_authenticated:
        return SolicitudCorreccion.objects.none()
    qs = SolicitudCorreccion.objects.filter(estado=EstadoCorreccion.PENDIENTE).select_related(
        "expediente__ejercicio__programa", "expediente__predio", "solicitante", "unidad_responsable",
    )
    if getattr(usuario, "es_administrador", False) or usuario.is_superuser:
        return qs
    if getattr(usuario, "es_titular", False) and usuario.unidad_id:
        return qs.filter(unidad_responsable_id=usuario.unidad_id)
    return SolicitudCorreccion.objects.none()


def panel_correcciones_pendientes(request):
    """Panel de bandeja para titulares de unidad con solicitudes de corrección por autorizar (HU-8.9)."""
    qs = pendientes_para_titular(request.user)
    lista = list(qs[:10])
    if not lista:
        return None
    return {
        "plantilla": "nucleo/_panel_correcciones.html",
        "contexto": {
            "total_correcciones": qs.count(),
            "solicitudes_correccion": lista,
        },
    }
