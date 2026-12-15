"""Bandeja de tareas y regreso al folio siguiente sin guardar información de la persona en la URL."""
from django.db.models import Exists, OuterRef, Q
from django.urls import reverse

from .models import Evento, TipoUnidad
from .etapas import ESPERA_COMITE


# Eventos de entrega entre puestos, incluidos los que no cambian el estado del expediente.
ENTREGAS = {
    "envio": "Expediente enviado a la Dirección",
    "aviso_faltantes": "Aviso de faltantes enviado a la Delegación",
    "validacion": "Expediente validado para dictamen",
    "dictamen_tecnico": "Dictamen técnico registrado",
    "dictamen_juridico": "Dictamen jurídico registrado",
    "dictaminada": "Dictámenes completos para el Comité",
    "acta_comite": "Acuerdo del Comité registrado",
    "publicacion_resultados": "Resultados publicados para notificación",
    "contrato_enviado": "Contrato enviado a la Delegación",
    "contrato_firmado": "Contrato firmado",
    "vale_entregado": "Vale entregado para surtir en vivero",
    "planta_entregada": "Entrega de planta completada",
    "solicitud_pago": "Solicitud enviada a Administración y Finanzas",
    "solicitud_pago_devuelta": "Solicitud de pago devuelta a la Dirección",
    "remision_fiduciaria": "Solicitud remitida a la Fiduciaria",
    "cheque_enviado": "Cheque enviado a la Delegación",
    "cheque_entregado": "Entrega del cheque registrada",
    "pago_ministracion": "Pago registrado para notificación",
    "evaluacion_enviada": "Evaluación enviada al CASPEG",
    "comprobacion_devuelta": "Comprobación devuelta para corregir",
    "verificacion_estado": "Verificación registrada para revisión",
}


def envios_propios(usuario):
    return Evento.objects.filter(usuario=usuario, unidad_id=usuario.unidad_id, tipo__in=ENTREGAS)


def _pendientes():
    from recepcion.models import EstadoRevision, RevisionRequisito

    return Exists(RevisionRequisito.objects.filter(
        expediente_id=OuterRef("pk"), estado__in=[EstadoRevision.PENDIENTE, EstadoRevision.FALTANTE]))


def tras_firma(usuario, visibles):
    """Tareas de la Delegación que coexisten con el turno de Dirección o Vivero.

    Consultar una vez los datos de los contratos del listado filtrado. El expediente
    y sus paneles usan las mismas reglas de planta y de soportes de la primera ministración.
    """
    if usuario.tipo_unidad != TipoUnidad.DELEGACION or usuario.es_solo_tecnico or usuario.es_solo_verificador:
        return {}

    from contrato import planta
    from contrato.models import ValePlanta
    from pagos import solicitudes
    from .models import Documento, Expediente, MontoApoyo, TipoDocumento

    documentos = Documento.objects.filter(expediente_id=OuterRef("pk"))
    montos_modalidad = MontoApoyo.objects.filter(
        ejercicio_id=OuterRef("ejercicio_id"), modalidad_id=OuterRef("modalidad_id"),
    )
    contratos = (Expediente.objects.filter(
        pk__in=visibles.values("pk"), estado__clave__in=("contratada", "vale_entregado", "planta_entregada"),
        contrato__firmado_en__isnull=False,
    ).select_related("estado", "ejercicio__programa", "modalidad").only(
        "pk", "estado__clave", "ejercicio__programa__clave", "modalidad__clave",
    ).annotate(
        tiene_vale=Exists(ValePlanta.objects.filter(expediente_id=OuterRef("pk"))),
        tiene_oficio=Exists(documentos.filter(tipo=TipoDocumento.OFICIO_PAGO)),
        tiene_cuenta=Exists(documentos.filter(tipo=TipoDocumento.COMPROBANTE_CUENTA)),
        tiene_monto_modalidad=Exists(montos_modalidad.filter(monto__isnull=False)),
        modalidad_sin_dinero=Exists(montos_modalidad.filter(monto__isnull=True)),
    ))
    pendientes = {}
    for exp in contratos:
        acciones = []
        if exp.estado.clave == "contratada" and not exp.tiene_vale and planta.aplica(exp)[0]:
            acciones.append("Entregar el Vale de Planta")
        sin_dinero = exp.modalidad_sin_dinero and not exp.tiene_monto_modalidad
        if not sin_dinero:
            if solicitudes.pide_oficio(exp.programa):
                if not exp.tiene_oficio:
                    acciones.append("Emitir el oficio de solicitud de pago")
            elif not exp.tiene_cuenta and any(solicitudes.fuente_de(s["clave"]) == "comprobante_cuenta"
                                              for s in solicitudes.soportes_requeridos(exp, 1)):
                acciones.append("Recibir el comprobante de la cuenta bancaria")
        if acciones:
            pendientes[exp.pk] = " · ".join(acciones)
    return pendientes


def grupos(usuario, por_atender, todos):
    """Separar trabajo, cola y espera sobre los folios visibles sin unir tablas de uno a muchos."""
    # La unidad con visita programada supervisa la cita. El levantamiento queda a cargo del técnico.
    turnos = por_atender.filter(estado__final=False).exclude(estado__clave="visita_programada")
    libres = turnos.filter(etapa_actual__isnull=False, responsable_actual_id__isnull=True)
    propios = turnos.filter(Q(etapa_actual__isnull=True) | Q(responsable_actual_id=usuario.pk))
    # La visita es una asignación del técnico, pero ventanilla sigue revisando los documentos.
    if usuario.tipo_unidad == TipoUnidad.DELEGACION:
        propios = propios | todos.filter(_pendientes(), estado__clave="visita_programada")
    espera = todos.filter(estado__final=False).exclude(pk__in=(propios | libres).values("pk"))
    enviados = todos.filter(Exists(envios_propios(usuario).filter(expediente_id=OuterRef("pk"))))
    return {"actuar": propios, "cola": libres, "espera": espera, "enviados": enviados}


def datos_lista(qs, alcance, por_atender):
    """El resumen de cada fila se obtiene dentro de la consulta de la lista, nunca con pasos_expediente por fila."""
    from recepcion.models import EstadoVisita, VisitaCampo
    from pagos.models import SolicitudPago

    if alcance in ("todos", "enviados", "mios"):
        qs = qs.annotate(turno_unidad=Exists(por_atender.filter(pk=OuterRef("pk"))))
    return qs.annotate(
        faltan_requisitos=_pendientes(),
        falta_tecnico=Exists(VisitaCampo.objects.filter(
            expediente_id=OuterRef("pk"), estado=EstadoVisita.ASIGNADA, en_cola=True)),
        pago_aceptado=Exists(SolicitudPago.objects.filter(expediente_id=OuterRef("pk"), estado="aceptada")),
    )


def lugares_espera(expedientes):
    """Lugar aprobado en el acta de cada folio en espera de la página, sin numerar de nuevo al filtrar."""
    from dictamen.models import EstadoSesion, ResolucionSesion, ResultadoListado, TipoSesion

    ids = [e.pk for e in expedientes if e.estado.clave == ESPERA_COMITE]
    if not ids:
        return {}
    resoluciones = ResolucionSesion.objects.filter(
        expediente_id__in=ids, sesion__tipo=TipoSesion.APROBACION, sesion__estado=EstadoSesion.CELEBRADA,
        resultado=ResultadoListado.LISTA_ESPERA,
    ).order_by("sesion__fecha_hora", "pk")
    return dict(resoluciones.values_list("expediente_id", "orden"))


def texto_espera(lugar):
    posicion = f" · Lugar {lugar} en el acta" if lugar else ""
    return f"Lista de espera del Comité{posicion}"


def tarea_fila(exp, usuario, alcance, tareas_firma):
    """Usar el estado, la etapa, el responsable vigente y las excepciones por módulo ya consultadas."""
    estado = exp.estado.clave
    if estado == ESPERA_COMITE:
        return "En espera", texto_espera(exp.lugar_espera) + " · Pendiente de recurso y acuerdo de reasignación"
    if exp.estado.final:
        return "Consulta", "Consultar el cierre"
    if exp.pk in tareas_firma:
        return "Puedo actuar", tareas_firma[exp.pk]
    if estado == "visita_programada":
        if exp.faltan_requisitos and usuario.tipo_unidad == TipoUnidad.DELEGACION:
            return "Puedo actuar", "Revisar requisitos mientras se realiza la visita"
        return "En espera", "El técnico debe tomar la visita" if exp.falta_tecnico else "Visita a cargo del técnico"
    if exp.responsable_actual_id and exp.responsable_actual_id != usuario.pk:
        return "En espera", "La persona asignada atiende esta etapa"
    if alcance == "espera" or not getattr(exp, "turno_unidad", True):
        actores = [TipoUnidad(t).label for t in exp.estado.tipos_bandeja if t != usuario.tipo_unidad]
        return "En espera", " · ".join(actores) or "Consultar el avance"
    grupo = "Falta asignar" if exp.etapa_actual and not exp.responsable_actual_id else "Puedo actuar"
    if estado in ("recibida", "visita_realizada"):
        if exp.faltan_requisitos:
            return grupo, "Revisar requisitos"
        if estado == "recibida" and exp.ejercicio.programa.usa_poligono:
            return grupo, "Programar la visita"
        return grupo, "Revisar el envío a la Dirección"
    if estado == "validada":
        return grupo, "Dictamen jurídico" if usuario.tipo_unidad == TipoUnidad.JURIDICA else "Dictamen técnico"
    if estado == "ministracion_solicitada" and exp.pago_aceptado:
        return grupo, "Remitir a la Fiduciaria" if exp.ejercicio.programa.clave == "PSA" else "Registrar el pago"
    tareas = {
        "enviada_direccion": "Validar expediente", "faltantes": "Atender el aviso de faltantes",
        "dictaminada": "Llevar a sesión", "aprobada": "Revisar publicación",
        "publicada": "Notificar el resultado", "notificada": "Elaborar el contrato",
        "contrato_elaborado": "Enviar el contrato", "contrato_en_delegacion": "Registrar firma",
        "vale_entregado": "Registrar salida de planta", "ministracion_solicitada": "Revisar solicitud de pago",
        "remitida_fiduciaria": "Emitir cheque", "cheque_emitido": "Enviar cheque",
        "cheque_enviado": "Registrar entrega del cheque", "comprobacion_enviada": "Revisar comprobación",
        "reporte_entregado": "Evaluar reporte", "reportes_evaluados": "Revisar evaluación",
        "concluida": "Revisar cierre",
    }
    return grupo, tareas.get(estado, "Revisar pendientes")


def lotes(paneles):
    """Atajos visibles aun con los avisos plegados. Solo se usan destinos ofrecidos al puesto."""
    enlaces = {}
    for panel in paneles:
        ctx = panel["contexto"]
        for detalle in ctx.get("paneles", [ctx]):
            if detalle.get("enlace") and detalle.get("titulo"):
                enlaces.setdefault(detalle["enlace"], detalle.get("accion") or detalle["titulo"])
        if panel["plantilla"] == "dictamen/aprobacion/_panel_por_sesionar.html":
            for grupo in ctx["grupos"]:
                enlaces[grupo["url"]] = f"Llevar a sesión · {grupo['ejercicio'].programa.clave} ({grupo['n']})"
        if panel["plantilla"] == "contrato/publicacion/_panel_publicar.html":
            enlaces[reverse("contrato:publicaciones")] = "Publicar resultados"
        if panel["plantilla"] == "contrato/publicacion/_panel_notificar.html":
            enlaces[reverse("contrato:notificaciones")] = "Atender notificaciones"
    return enlaces


def enlace_fila(exp, vista, pagina, indice):
    return reverse("recepcion:expediente", args=[exp.folio],
                   query={"vista": vista or "bandeja", "pagina": pagina, "fila": indice})


def continuar(lista, actual, posicion, vista, por_pagina):
    """Si el folio salió al enviarlo, el siguiente ocupa su lugar. No mostrar destinos ya inaccesibles."""
    for indice, exp in enumerate(lista):
        if str(exp.pk) == actual:
            posicion = indice + 1
            break
    if 0 <= posicion < len(lista):
        return enlace_fila(lista[posicion], vista, 1 + posicion // por_pagina, posicion)
    return ""


def contexto_regreso(request, exp):
    """Solo guarda posición y referencia de la consulta. Nunca acepta URL de retorno."""
    from .views import _filtros_de_vista

    clave = str(exp.pk)
    regresos = request.session.get("regresos_bandeja", {})
    vista = request.GET.get("vista", "")
    fila = request.GET.get("fila", "")
    pagina = request.GET.get("pagina", "")
    if (vista and _filtros_de_vista(request, vista) and fila.isdecimal() and len(fila) <= 8
            and pagina.isdecimal() and len(pagina) <= 8):
        regreso = {"vista": vista, "fila": int(fila), "pagina": int(pagina)}
        if regresos.get(clave) != regreso:
            regresos.pop(clave, None)
            regresos[clave] = regreso
            request.session["regresos_bandeja"] = dict(list(regresos.items())[-12:])
    regreso = regresos.get(clave)
    if not regreso or not _filtros_de_vista(request, regreso["vista"]):
        return {}
    consulta = {"vista": regreso["vista"], "pagina": regreso["pagina"]}
    return {
        "volver_resultados": reverse("nucleo:bandeja", query=consulta),
        "siguiente_resultado": reverse("nucleo:bandeja", query={**consulta, "seguir": clave}),
    }
