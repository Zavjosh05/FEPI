"""HU-2.3 · Sesión de aprobación: listados propuestos, ajuste del Comité con constancia, acta y autorización
de publicación. La convocatoria está en sesiones.py (común con las sesiones de seguimiento)."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from nucleo import montos, plazos
from nucleo.acuses import emitir_acuse
from nucleo.models import Evento, Expediente, TipoUnidad
from nucleo.templatetags.moneda import formato_moneda
from nucleo.trazabilidad import registra_usuario

from . import seleccion_peg, tecnico
from .comun import datos_dictamen, exigir_unidad, resultado_combinado
from .models import EstadoSesion, ResolucionSesion, ResultadoListado, SesionComite, TipoSesion

DESTINO = {ResultadoListado.BENEFICIARIA: "aprobada", ResultadoListado.LISTA_ESPERA: "lista_espera",
           ResultadoListado.NO_FACTIBLE: "no_factible"}


def criterios_priorizacion(expediente):
    """Criterios de priorización (datos/dictamen.json y puntaje PSAHEM/PEG, A-05) que cumple el expediente."""
    cumplidos = []
    prior = datos_dictamen().get("priorizacion", {})
    if expediente.programa.clave in set(prior.get("puntaje_programas", ["PSA", "PEG"])):
        pts = tecnico.puntaje_expediente(expediente)
        cumplidos.append(f"Puntaje de selección: {pts} pts (ROP {expediente.programa.clave} 8.1.2)")
    for c in prior.get(expediente.programa.clave, []):
        valor = getattr(expediente, c["campo"], None)
        valor = getattr(valor, "clave", valor)
        if valor in c["valores"]:
            cumplidos.append(c["criterio"])
    return cumplidos


def clave_orden(expediente):
    prior = datos_dictamen().get("priorizacion", {})
    if expediente.programa.clave in set(prior.get("puntaje_programas", ["PSA", "PEG"])):
        return (-tecnico.puntaje_expediente(expediente), expediente.fecha_recepcion, expediente.pk)
    criterios = prior.get(expediente.programa.clave, [])
    cumplidos = set(criterios_priorizacion(expediente))
    return tuple(0 if c["criterio"] in cumplidos else 1 for c in criterios) + (expediente.fecha_recepcion, expediente.pk)


def monto_por_hectarea(ejercicio):
    """Solo para mostrar el monto de referencia en pantalla; el monto de cada solicitud lo calcula
    ``nucleo.montos.monto_aprobado`` según su modalidad."""
    return montos.monto_por_hectarea_referencia(ejercicio)


def candidatas(sesion):
    """HU-8.10: si existen programaciones vigentes para el ejercicio, la sesión solo toma los expedientes
    programados en ella; si aún no se ha ejecutado la programación, toma todas las dictaminadas del ejercicio."""
    from .models import ProgramacionSesion

    qs = (Expediente.objects.filter(ejercicio=sesion.ejercicio, estado__clave="dictaminada")
          .select_related("predio__municipio", "solicitante", "modalidad", "dictamen_tecnico", "dictamen_juridico"))
    if ProgramacionSesion.objects.filter(expediente__ejercicio=sesion.ejercicio, vigente=True).exists():
        return qs.filter(programaciones_sesion__sesion=sesion, programaciones_sesion__vigente=True).distinct()
    return qs


def _bloquear_sesion(sesion):
    """Proponer, ajustar y aprobar comparten el mismo bloqueo, incluso desde pestañas distintas."""
    sesion.refresh_from_db(from_queryset=SesionComite.objects.select_for_update())


def balance(sesion, resoluciones):
    seleccion = [r for r in resoluciones if r.resultado == ResultadoListado.BENEFICIARIA]
    asignado = (None if any(r.monto is None for r in seleccion)
                else sum((r.monto for r in seleccion), Decimal("0")))
    saldo = (sesion.presupuesto - asignado
             if sesion.presupuesto is not None and asignado is not None else None)
    return {"asignado": asignado, "saldo": saldo, "seleccionadas": len(seleccion),
            "factibles": sum(r.resultado_propuesto != ResultadoListado.NO_FACTIBLE for r in resoluciones)}


def _validar_presupuesto(sesion, resoluciones):
    resumen = balance(sesion, resoluciones)
    if sesion.presupuesto is not None:
        if resumen["asignado"] is None:
            raise ValidationError("Hay solicitudes seleccionadas sin monto. Revise la propuesta antes de aprobar.")
        if resumen["saldo"] < 0:
            raise ValidationError(
                f"La selección de {formato_moneda(resumen['asignado'])} excede el presupuesto de la sesión "
                f"en {formato_moneda(-resumen['saldo'])}. Pase primero otra solicitud a la lista de espera.")
    return resumen


@registra_usuario
@transaction.atomic
def proponer_listados(usuario, sesion, presupuesto=None, *, sin_tope=False):
    """Arma la propuesta: factibles en orden de priorización hasta donde alcance el recurso (beneficiarias),
    el resto en lista de espera con su orden, y las no factibles (CC 8.1.2 último párrafo; 9.4.3 fr. I)."""
    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    _bloquear_sesion(sesion)
    if sesion.tipo != TipoSesion.APROBACION:
        raise ValidationError("Los listados se aprueban en una sesión de aprobación.")
    if sesion.estado == EstadoSesion.CELEBRADA:
        raise ValidationError("La sesión ya tiene acta.")
    if presupuesto is not None and (presupuesto < 0 or sin_tope):
        raise ValidationError("Indique un presupuesto válido o confirme la opción sin tope.")
    if presupuesto is not None or sin_tope:
        sesion.presupuesto = presupuesto
        sesion.save(update_fields=["presupuesto"])
    factibles, no_factibles = [], []
    for exp in candidatas(sesion):
        (factibles if resultado_combinado(exp)[0] == "factible" else no_factibles).append(exp)
    factibles.sort(key=clave_orden)
    sesion.resoluciones.all().delete()
    disponible = sesion.presupuesto
    nucleos = seleccion_peg.ocupados(sesion.ejercicio)
    orden = {ResultadoListado.BENEFICIARIA: 0, ResultadoListado.LISTA_ESPERA: 0}
    for exp in factibles:
        superficie = exp.dictamen_tecnico.superficie_factible_ha or exp.superficie_solicitada_ha or Decimal("0")
        monto = montos.monto_aprobado(exp, superficie).total
        criterios = criterios_priorizacion(exp)
        alcanza = disponible is None or (monto is not None and monto <= disponible)
        if alcanza and nucleos is not None and not nucleos.reservar(exp):
            criterios.append("Ya hay una persona seleccionada para el núcleo agrario (ROP PEG 8.1.2 k).")
            alcanza = False
        if alcanza:
            resultado = ResultadoListado.BENEFICIARIA
            if disponible is not None:
                disponible -= monto
        else:
            resultado = ResultadoListado.LISTA_ESPERA
        orden[resultado] += 1
        ResolucionSesion.objects.create(
            sesion=sesion, expediente=exp, resultado=resultado, resultado_propuesto=resultado,
            orden=orden[resultado], orden_propuesto=orden[resultado], monto=monto, criterios=criterios,
        )
    for exp in no_factibles:
        ResolucionSesion.objects.create(sesion=sesion, expediente=exp, resultado=ResultadoListado.NO_FACTIBLE,
                                        resultado_propuesto=ResultadoListado.NO_FACTIBLE)
    return sesion.resoluciones.all()


def _renumerar(sesion, resultado):
    for i, r in enumerate(sesion.resoluciones.filter(resultado=resultado).order_by("orden", "pk"), 1):
        if r.orden != i:
            r.orden = i
            r._change_reason = "Se recorre de lugar por un ajuste del Comité"
            r.save(update_fields=["orden"])


@registra_usuario
@transaction.atomic
def ajustar(usuario, resolucion, resultado, orden, motivo):
    """El Comité cambia el listado o el orden propuesto; queda la constancia (motivo e historial)."""
    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    sesion = resolucion.sesion
    _bloquear_sesion(sesion)
    if sesion.estado == EstadoSesion.CELEBRADA:
        raise ValidationError("La sesión ya tiene acta; los listados no cambian.")
    try:
        resolucion.refresh_from_db()
    except ResolucionSesion.DoesNotExist:
        raise ValidationError("Se rehízo la propuesta. Revise los listados actualizados.")
    if not (motivo or "").strip():
        raise ValidationError("Anote el motivo del ajuste del Comité.")
    if resultado not in ResultadoListado.values:
        raise ValidationError("Listado no reconocido.")
    if resolucion.resultado_propuesto == ResultadoListado.NO_FACTIBLE and resultado != ResultadoListado.NO_FACTIBLE:
        raise ValidationError("Una solicitud no factible o no procedente en sus dictámenes no pasa a los listados de apoyo.")
    if resultado == ResultadoListado.BENEFICIARIA and sesion.ejercicio.programa.clave == "PEG":
        otras = sesion.resoluciones.filter(resultado=resultado).exclude(pk=resolucion.pk).select_related(
            "expediente__solicitante", "expediente__predio")
        seleccion_peg.exigir_cupo(sesion.ejercicio, [resolucion.expediente, *(r.expediente for r in otras)])
    anterior = resolucion.resultado
    resolucion.resultado = resultado
    if resultado == ResultadoListado.BENEFICIARIA and sesion.presupuesto is not None:
        seleccion = sesion.resoluciones.filter(resultado=resultado).exclude(pk=resolucion.pk)
        try:
            _validar_presupuesto(sesion, [resolucion, *seleccion])
        except ValidationError:
            resolucion.resultado = anterior
            raise
    if resultado == ResultadoListado.NO_FACTIBLE:
        resolucion.orden = None
    else:
        # Se inserta en la posición pedida y se recorre el resto del listado.
        otros = list(sesion.resoluciones.filter(resultado=resultado).exclude(pk=resolucion.pk).order_by("orden", "pk"))
        posicion = max(1, min(int(orden or len(otros) + 1), len(otros) + 1))
        otros.insert(posicion - 1, resolucion)
        for i, r in enumerate(otros, 1):
            if r.pk != resolucion.pk and r.orden != i:
                r.orden = i
                r._change_reason = "Se recorre de lugar por un ajuste del Comité"
                r.save(update_fields=["orden"])
        resolucion.orden = posicion
    resolucion.motivo_ajuste = motivo.strip()
    resolucion._change_reason = f"Ajuste del Comité: {motivo.strip()}"[:100]
    resolucion.save()
    if anterior != resultado:
        _renumerar(sesion, anterior)
    Evento.registrar(resolucion.expediente, usuario, "ajuste_comite",
                     f"Sesión {sesion.numero}: el Comité ajustó la propuesta a «{resolucion.get_resultado_display()}»"
                     + (f", lugar {resolucion.orden}" if resolucion.orden else "") + f". Motivo: {motivo.strip()}")
    return resolucion


SENTIDOS_VOTACION = [("unanimidad", "Aprobado por unanimidad"), ("mayoria", "Aprobado por mayoría"),
                     ("no_aprobado", "No aprobado")]


def texto_votacion(votacion):
    """B-10 · Texto del sentido de la votación (opciones fijas; en mayoría, los votos)."""
    if not isinstance(votacion, dict):
        return (votacion or "").strip()
    etiqueta = dict(SENTIDOS_VOTACION).get(votacion.get("sentido"), "")
    if votacion.get("sentido") == "mayoria":
        etiqueta += (f": {votacion.get('a_favor', 0)} a favor, {votacion.get('en_contra', 0)} en contra y "
                     f"{votacion.get('abstenciones', 0)} abstenciones")
    return etiqueta


def _validar_votacion(votacion, votan=None):
    sentido = votacion.get("sentido")
    if sentido not in dict(SENTIDOS_VOTACION):
        raise ValidationError("Elija el sentido de la votación del Comité.")
    if sentido != "mayoria":
        return {"sentido": sentido}
    try:
        votos = {k: int(votacion.get(k) or 0) for k in ("a_favor", "en_contra", "abstenciones")}
    except (TypeError, ValueError):
        raise ValidationError("Los votos a favor, en contra y abstenciones son números enteros.")
    if any(v < 0 for v in votos.values()):
        raise ValidationError("Los votos no pueden ser negativos.")
    if votos["a_favor"] <= votos["en_contra"]:
        raise ValidationError("En una aprobación por mayoría, los votos a favor deben ser más que los votos en contra.")
    if votan is not None and sum(votos.values()) > votan:
        raise ValidationError(f"Hay {sum(votos.values())} votos y solo {votan} integrantes con voto en la lista de asistencia.")
    return {"sentido": sentido, **votos}


@registra_usuario
@transaction.atomic
def registrar_acta(usuario, sesion, autoriza_publicacion, observaciones="", momento=None,
                   asistentes="", quorum_verificado=None, votacion=""):
    """Acta con los listados aprobados, quórum, asistentes, votación (M-14 / N-03) y autorización de publicación; mueve
    cada expediente a su estado.

    No se registra antes de la fecha y hora de la sesión. `momento` (solo servicios, pruebas y demostración)
    es el instante contra el que se compara; por omisión, ahora.

    B-10: ``asistentes`` puede ser la lista de claves de ``sesiones.integrantes_sesion`` (el quórum se calcula con
    ella) y ``votacion`` un dict con ``sentido`` (unanimidad, mayoria o no_aprobado) y, en mayoría, los votos. Con
    «No aprobado» la sesión queda celebrada y las solicitudes siguen dictaminadas para otra sesión."""
    from .sesiones import MARCA_DEMOSTRATIVA, calcular_quorum
    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    _bloquear_sesion(sesion)
    if sesion.tipo != TipoSesion.APROBACION:
        raise ValidationError("El acta con listados es de una sesión de aprobación.")
    if not sesion.convocatoria_enviada:
        raise ValidationError("Primero se envía la convocatoria.")
    if sesion.estado == EstadoSesion.CELEBRADA:
        raise ValidationError("La sesión ya tiene acta.")
    quorum = None
    if isinstance(asistentes, (list, tuple)):
        if not asistentes:
            raise ValidationError("Registre los asistentes de la sesión de aprobación (ROP 9.4).")
        quorum = calcular_quorum(sesion, asistentes)
        if quorum is None:
            raise ValidationError("Las Reglas no traen a los integrantes de este Comité: escriba los asistentes y "
                                  "verifique el quórum según su Reglamento Interno.")
        if not quorum["hay"]:
            raise ValidationError(f"No hay quórum legal: {quorum['texto']} (ROP 9.4).")
        quorum_verificado = True
        asistentes = "; ".join(f"{x['caracter']}: {x['nombre']}" for x in quorum["presentes"])
    if quorum_verificado is not True:
        raise ValidationError("Debe verificar expresamente el quórum legal del Comité antes de registrar el acta (ROP 9.4).")
    if not (asistentes or "").strip():
        raise ValidationError("Registre los asistentes de la sesión de aprobación (ROP 9.4).")
    if isinstance(votacion, dict):
        votacion = _validar_votacion(votacion, quorum["votan"] if quorum else None)
    elif not (votacion or "").strip():
        raise ValidationError("Registre el sentido de la votación del Comité (ROP 9.4).")
    aprobado = not (isinstance(votacion, dict) and votacion["sentido"] == "no_aprobado")
    from nucleo.plazos import modo_atemporal_activo

    ahora = momento or timezone.now()
    if ahora < sesion.fecha_hora and not sesion.demostrativa and not modo_atemporal_activo():
        raise ValidationError(f"El acta no se registra antes de la sesión: está convocada para el "
                              f"{timezone.localtime(sesion.fecha_hora):%d/%m/%Y a las %H:%M} h.")
    resoluciones = list(sesion.resoluciones.select_related("expediente__predio", "expediente__solicitante"))
    if not resoluciones:
        raise ValidationError("No hay listados que aprobar: genere la propuesta.")
    if aprobado:
        resumen = _validar_presupuesto(sesion, resoluciones)
    if aprobado and sesion.ejercicio.programa.clave == "PEG":
        seleccion_peg.exigir_cupo(sesion.ejercicio, (
            r.expediente for r in resoluciones if r.resultado == ResultadoListado.BENEFICIARIA))
    detalle = []
    for resultado in (ResultadoListado.BENEFICIARIA, ResultadoListado.LISTA_ESPERA, ResultadoListado.NO_FACTIBLE):
        for r in sorted((x for x in resoluciones if x.resultado == resultado), key=lambda x: (x.orden or 0, x.pk)):
            texto = f"{r.expediente.folio} · {r.expediente.solicitante.nombre} · {r.expediente.predio.nombre}"
            if resultado == ResultadoListado.NO_FACTIBLE:
                texto += f" — {resultado_combinado(r.expediente)[1]}"
            elif r.monto is not None:
                texto += f" — {formato_moneda(r.monto)}"
            if r.motivo_ajuste:
                texto += f" (ajuste del Comité: {r.motivo_ajuste})"
            detalle.append({"clave": r.get_resultado_display(), "texto": texto[:220],
                            "estado": str(r.orden) if r.orden else "—"})
    renglones_acta = [
        ("Comité", (sesion.integrantes or {}).get("nombre", "")),
        ("Fecha y hora de la sesión", f"{timezone.localtime(sesion.fecha_hora):%d/%m/%Y %H:%M} h"),
        ("Registro del acta", f"{timezone.localtime(ahora):%d/%m/%Y %H:%M:%S} h"),
        ("Quórum legal", (f"Sí: {quorum['texto']} (ROP 9.4)" if quorum else "Verificado (ROP 9.4)")
         if quorum_verificado else "No verificado"),
        *([("Asistentes registrados", asistentes.strip())] if (asistentes or "").strip() else []),
        ("Sentido de la votación", texto_votacion(votacion)),
        *([] if aprobado else [("Listados", "No aprobados: las solicitudes siguen dictaminadas para otra sesión")]),
        *([("Aviso", MARCA_DEMOSTRATIVA)] if sesion.demostrativa else []),
        ("Personas beneficiarias", str(sum(r.resultado == ResultadoListado.BENEFICIARIA for r in resoluciones))),
        ("Lista de espera", str(sum(r.resultado == ResultadoListado.LISTA_ESPERA for r in resoluciones))),
        ("No factibles", str(sum(r.resultado == ResultadoListado.NO_FACTIBLE for r in resoluciones))),
        ("Autorización de publicación",
         "Sí: en las Delegaciones Regionales Forestales y en la página de PROBOSQUE (9.4.3 fr. III)"
         if autoriza_publicacion else "No"),
        ("Observaciones", observaciones or "—"),
    ]
    if aprobado and sesion.presupuesto is not None:
        renglones_acta.extend([
            ("Presupuesto de la sesión", formato_moneda(sesion.presupuesto)),
            ("Monto asignado", formato_moneda(resumen["asignado"])),
            ("Remanente", formato_moneda(resumen["saldo"])),
        ])
    acuse = emitir_acuse(
        None, "acta_comite", f"Acta de la sesión de aprobación {sesion.numero}", usuario,
        renglones_acta,
        destinatario="Integrantes del Comité", referencia=f"Sesión {sesion.numero}", detalle=detalle,
        encabezado_detalle=["Listado", "Solicitud", "Orden"],
    )
    integrantes_datos = dict(sesion.integrantes or {})
    integrantes_datos["acta_detalle"] = {
        "quorum_verificado": bool(quorum_verificado),
        "asistentes": (asistentes or "").strip(),
        "votacion": texto_votacion(votacion),
        **({"votacion_detalle": votacion} if isinstance(votacion, dict) else {}),
        **({"quorum": quorum["texto"]} if quorum else {}),
    }
    sesion.integrantes = integrantes_datos
    sesion.acta_fecha = ahora
    sesion.autoriza_publicacion = bool(autoriza_publicacion)
    sesion.observaciones_acta = observaciones
    sesion.acuse_acta = acuse
    sesion.estado = EstadoSesion.CELEBRADA
    sesion.save()
    for r in (resoluciones if aprobado else []):
        renglones_exp = [
            ("Comité", (sesion.integrantes or {}).get("nombre", "")),
            ("Sesión", sesion.numero),
            ("Acta de la sesión", acuse.folio),
            ("Fecha y hora de la sesión", f"{timezone.localtime(sesion.fecha_hora):%d/%m/%Y %H:%M} h"),
            ("Resultado del Comité", r.get_resultado_display()),
            *([("Orden en el listado", str(r.orden))] if r.orden else []),
            *([("Monto aprobado", formato_moneda(r.monto))]
              if r.monto is not None and r.resultado != ResultadoListado.NO_FACTIBLE else []),
            *([("Motivo", resultado_combinado(r.expediente)[1])]
              if r.resultado == ResultadoListado.NO_FACTIBLE else []),
            *([("Ajuste del Comité", r.motivo_ajuste)] if r.motivo_ajuste else []),
            ("Quórum legal", (f"Sí: {quorum['texto']} (ROP 9.4)" if quorum else "Verificado (ROP 9.4)")
             if quorum_verificado else "No verificado"),
            ("Sentido de la votación", texto_votacion(votacion)),
            ("Autorización de publicación", "Sí" if autoriza_publicacion else "No"),
        ]
        acuse_exp = emitir_acuse(
            r.expediente, "resolucion_comite",
            f"Acuse de resolución del Comité · Sesión {sesion.numero}",
            usuario, renglones_exp,
            destinatario=r.expediente.solicitante.nombre,
            nota=(f"Resolución individual derivada del acta {acuse.folio} de la sesión {sesion.numero}. "
                  + (observaciones or "")).strip(),
        )
        r.expediente.cambiar_estado(
            DESTINO[r.resultado], usuario, tipo_evento="acta_comite", acuse=acuse_exp,
            descripcion=f"Sesión {sesion.numero}: {r.get_resultado_display()}"
            + (f", lugar {r.orden}" if r.orden else ""),
            datos={"sesion": sesion.pk, "orden": r.orden, "acta_sesion": acuse.folio},
        )
        if r.resultado == ResultadoListado.BENEFICIARIA:
            # Evento de arranque de plazos: en PEG la firma corre desde la aprobación del CASPEG (R-18).
            plazos.registrar_hito(r.expediente, "aprobacion_comite", usuario, ahora, referencia=sesion.numero,
                                  datos={"sesion": sesion.pk})
    return acuse
