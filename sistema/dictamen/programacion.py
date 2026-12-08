"""HU-8.10 (Paso 27 · Punto 27 · DEC-6): programación ponderada de expedientes en sesiones del Comité.

Reglas:
1. Puntuación 0..100 configurable en ``datos/dictamen.json → programacion_sesiones``:
   - Prioridad normativa ROP (40 %): puntaje normalizado en PSAHEM/PEG/MFS; preferencias y modalidad/refrendo en CC/PS/RHF.
   - Urgencia por antigüedad y plazo (30 %): días hábiles desde dictaminación y cercanía a la fecha límite del programa
     (<= 5 días hábiles sube al máximo 100).
   - Importancia del programa (15 %): tabla editable por programa.
   - Tamaño (15 %): superficie o monto normalizado dentro del lote.
2. **Restricción inviolable de las ROP**: dentro de un mismo programa y ejercicio, ningún expediente dictaminado con
   mayor prioridad normativa ROP queda programado en una sesión posterior a otro de menor prioridad ROP.
3. Reparto equitativo respetando la capacidad de cada sesión abierta (de la más próxima a la más lejana).
4. Si un expediente no cabe en ninguna sesión abierta antes de su fecha límite, se reporta en «En riesgo de vencer»
   (aviso a la Secretaría Técnica para convocar sesión extraordinaria, sin alterar el estado).
5. Movimiento manual entre sesiones: exige motivo obligatorio, valida capacidad y restricción ROP, y deja trazabilidad.
"""
import math
from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from nucleo import dias_habiles, montos
from nucleo.models import Evento, Expediente, TipoUnidad
from nucleo.trazabilidad import registra_usuario

from . import aprobacion, tecnico
from .comun import datos_dictamen, exigir_unidad, resultado_combinado
from .models import EstadoSesion, ProgramacionSesion, SesionComite, TipoSesion

DOS_DEC = Decimal("0.01")


def config_programacion(pesos_override=None):
    cfg = dict(datos_dictamen().get("programacion_sesiones") or {})
    pesos = dict(cfg.get("pesos") or {
        "prioridad_rop": 40,
        "urgencia_plazo": 30,
        "importancia_programa": 15,
        "tamano": 15,
    })
    if pesos_override:
        pesos.update(pesos_override)
    cfg["pesos"] = pesos
    return cfg


def capacidad_sesion(sesion):
    if sesion.capacidad is not None and sesion.capacidad > 0:
        return int(sesion.capacidad)
    cfg = config_programacion()
    por_prog = cfg.get("capacidad_por_programa") or {}
    clave = sesion.ejercicio.programa.clave
    return int(por_prog.get(clave, cfg.get("capacidad_por_omision", 30)))


def fecha_limite_sesion(expediente, *, plazos_por_ej=None):
    """Fecha límite normativa de las ROP para que el expediente llegue a sesión del Comité."""
    claves = ("publicacion_resultados", "dictaminacion_tecnica_juridica", "evaluacion_y_dictaminacion")
    for clave in claves:
        if plazos_por_ej is not None:
            plazo = plazos_por_ej.get((expediente.ejercicio_id, clave))
        else:
            plazo = expediente.ejercicio.plazo(clave)
        if plazo is None:
            continue
        if plazo.es_calculable:
            return dias_habiles.vencimiento_de_plazo(plazo, expediente.fecha_recepcion)
        if plazo.fecha_fin:
            return plazo.fecha_fin
    limite, _ = tecnico.fecha_limite_dictamen(expediente)
    return limite


def clave_prioridad_rop(expediente):
    """Nivel de prioridad normativa ROP (menor tupla = mayor prioridad), sin incluir fecha de desempate."""
    prior = datos_dictamen().get("priorizacion", {})
    clave = expediente.programa.clave
    es_fact = resultado_combinado(expediente)[0] == "factible"
    bloque_fact = 0 if es_fact else 1
    if clave in set(prior.get("puntaje_programas", ["PSA", "PEG", "MFS"])):
        return (bloque_fact, -tecnico.puntaje_expediente(expediente))
    criterios = prior.get(clave, [])
    cumplidos = set(aprobacion.criterios_priorizacion(expediente))
    tupla_crit = tuple(0 if c["criterio"] in cumplidos else 1 for c in criterios)
    prefs = tecnico.preferencias_cumplidas(expediente)
    return (bloque_fact,) + tupla_crit + (-prefs,)


def _nivel_rop_normalizado(expediente):
    """Score 0..100 de importancia según las ROP."""
    prior = datos_dictamen().get("priorizacion", {})
    clave = expediente.programa.clave
    if clave in set(prior.get("puntaje_programas", ["PSA", "PEG", "MFS"])):
        pts = tecnico.puntaje_expediente(expediente)
        max_pts = 42 if clave == "PEG" else 100
        return min(100.0, max(0.0, 100.0 * pts / max_pts))
    score = 0.0
    if clave == "CC":
        if expediente.modalidad_id and expediente.modalidad.clave == "reforestacion":
            score += 50.0
        if expediente.es_refrendo:
            score += 30.0
        prefs = tecnico.preferencias_cumplidas(expediente)
        score += min(20.0, prefs * 4.0)
        return min(100.0, score)
    prefs = tecnico.preferencias_cumplidas(expediente)
    if expediente.es_refrendo:
        score += 40.0
    score += min(60.0, prefs * 15.0)
    return min(100.0, score)


def _fecha_dictaminacion(expediente):
    fechas = []
    dt = getattr(expediente, "dictamen_tecnico", None)
    dj = getattr(expediente, "dictamen_juridico", None)
    if dt is not None:
        fechas.append(timezone.localtime(dt.fecha_hora).date())
    if dj is not None:
        fechas.append(timezone.localtime(dj.fecha_hora).date())
    return max(fechas) if fechas else timezone.localtime(expediente.fecha_recepcion).date()


def _urgencia_normalizada(expediente, hoy, umbral_dias):
    limite = fecha_limite_sesion(expediente)
    if limite is not None:
        if hoy >= limite:
            return 100.0, limite
        restantes = dias_habiles.dias_habiles_entre(hoy, limite)
        if restantes <= umbral_dias:
            return 100.0, limite
        # A menos días hábiles restantes (sobre ventana de 45 días), mayor urgencia (10..95)
        score_plazo = max(10.0, min(95.0, 100.0 * (1.0 - (restantes - umbral_dias) / 45.0)))
    else:
        score_plazo = 30.0
    desde = _fecha_dictaminacion(expediente)
    antiguedad = dias_habiles.dias_habiles_entre(desde, hoy) if hoy > desde else 0
    bono_ant = min(25.0, antiguedad * 2.5)
    return min(98.0, score_plazo * 0.8 + bono_ant), limite


def _tamano_expediente(expediente):
    dt = getattr(expediente, "dictamen_tecnico", None)
    sup = (dt.superficie_factible_ha if dt and dt.superficie_factible_ha else None) or expediente.superficie_solicitada_ha
    if sup is not None and Decimal(sup) > 0:
        return float(sup)
    m = montos.monto_si_aprobado(expediente)
    if m and m.total:
        return float(m.total)
    return 1.0


def puntuar_expediente(expediente, *, hoy=None, max_tamano=None, pesos=None, cfg=None):
    """Calcula la puntuación ponderada (0..100) y el desglose de un expediente dictaminado."""
    hoy = hoy or timezone.localdate()
    cfg = cfg or config_programacion(pesos_override=pesos)
    w = cfg["pesos"]
    suma_w = float(sum(w.values()) or 100)
    umbral = int(cfg.get("umbral_urgencia_dias_habiles", 5))

    s_rop = _nivel_rop_normalizado(expediente)
    s_urg, limite = _urgencia_normalizada(expediente, hoy, umbral)
    imp_map = cfg.get("importancia_programa") or {}
    s_prog = float(imp_map.get(expediente.programa.clave, 100))
    tam = _tamano_expediente(expediente)
    denom_tam = float(max_tamano) if (max_tamano and float(max_tamano) > 0) else max(tam, 1.0)
    s_tam = min(100.0, max(0.0, 100.0 * tam / denom_tam))

    a_rop = round(s_rop * float(w.get("prioridad_rop", 40)) / suma_w, 2)
    a_urg = round(s_urg * float(w.get("urgencia_plazo", 30)) / suma_w, 2)
    a_prog = round(s_prog * float(w.get("importancia_programa", 15)) / suma_w, 2)
    a_tam = round(s_tam * float(w.get("tamano", 15)) / suma_w, 2)
    total = Decimal(str(a_rop + a_urg + a_prog + a_tam)).quantize(DOS_DEC, rounding=ROUND_HALF_UP)

    return {
        "puntuacion": total,
        "fecha_limite": limite,
        "clave_rop": clave_prioridad_rop(expediente),
        "desglose": {
            "prioridad_rop": a_rop,
            "urgencia_plazo": a_urg,
            "importancia_programa": a_prog,
            "tamano": a_tam,
            "pesos": dict(w),
            "fecha_limite": limite.isoformat() if limite else None,
        },
    }


def _repartir_cuotas(n_expedientes, capacidades):
    """Reparte ``n_expedientes`` de forma equitativa entre las sesiones sin rebasar ninguna capacidad."""
    m = len(capacidades)
    if m == 0 or n_expedientes == 0:
        return [0] * m
    total_cap = sum(capacidades)
    a_colocar = min(n_expedientes, total_cap)
    cuotas = [0] * m
    restante = a_colocar
    # Reparto equitativo iterativo: las primeras sesiones reciben el techo cuando no divide exacto
    while restante > 0:
        libres = [idx for idx in range(m) if cuotas[idx] < capacidades[idx]]
        if not libres:
            break
        paso = max(1, min(restante // len(libres) or 1, min(capacidades[idx] - cuotas[idx] for idx in libres)))
        for idx in libres:
            if restante <= 0:
                break
            asignar = min(paso, capacidades[idx] - cuotas[idx], restante)
            cuotas[idx] += asignar
            restante -= asignar
    return cuotas


@registra_usuario
def programar_expedientes(usuario, ejercicio, *, hoy=None, pesos=None):
    """Asigna los expedientes dictaminados del ejercicio a las sesiones de aprobación abiertas,
    respetando la restricción inviolable de prioridad ROP, las capacidades y el reparto equitativo."""
    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    hoy = hoy or timezone.localdate()
    cfg = config_programacion(pesos_override=pesos)

    sesiones = list(
        SesionComite.objects.filter(ejercicio=ejercicio, tipo=TipoSesion.APROBACION)
        .exclude(estado=EstadoSesion.CELEBRADA)
        .order_by("fecha_hora", "pk")
    )
    exps = list(
        Expediente.objects.filter(ejercicio=ejercicio, estado__clave="dictaminada")
        .select_related("predio__municipio", "solicitante", "modalidad", "dictamen_tecnico", "dictamen_juridico")
    )
    if not exps:
        return {"programados": [], "en_riesgo": [], "sin_sesion": []}

    max_tam = max((_tamano_expediente(e) for e in exps), default=1.0)
    evaluados = []
    for exp in exps:
        info = puntuar_expediente(exp, hoy=hoy, max_tamano=max_tam, cfg=cfg)
        evaluados.append((exp, info))

    # Orden: 1) prioridad normativa ROP (inviolable), 2) puntuación ponderada descendente, 3) fecha de registro
    evaluados.sort(key=lambda par: (par[1]["clave_rop"], -par[1]["puntuacion"], par[0].fecha_recepcion, par[0].pk))

    if not sesiones:
        en_riesgo = [
            {"expediente": e, "fecha_limite": inf["fecha_limite"], "motivo": "No hay sesiones de aprobación abiertas."}
            for e, inf in evaluados
        ]
        return {"programados": [], "en_riesgo": en_riesgo, "sin_sesion": [e for e, _ in evaluados]}

    capacidades = [capacidad_sesion(s) for s in sesiones]
    cuotas = _repartir_cuotas(len(evaluados), capacidades)

    asignaciones_planeadas = []  # [(exp, info, sesion)]
    sin_sesion = []
    idx_eval = 0
    for ses, cuota in zip(sesiones, cuotas):
        for _ in range(cuota):
            if idx_eval >= len(evaluados):
                break
            exp, info = evaluados[idx_eval]
            asignaciones_planeadas.append((exp, info, ses))
            idx_eval += 1
    while idx_eval < len(evaluados):
        sin_sesion.append(evaluados[idx_eval])
        idx_eval += 1

    # Comprobar si alguno excede su fecha límite normativa
    en_riesgo = []
    for exp, info, ses in asignaciones_planeadas:
        lim = info["fecha_limite"]
        if lim is not None and timezone.localtime(ses.fecha_hora).date() > lim:
            en_riesgo.append({
                "expediente": exp,
                "sesion": ses,
                "fecha_limite": lim,
                "motivo": f"La sesión {ses.numero} ({timezone.localtime(ses.fecha_hora):%d/%m/%Y}) es posterior "
                          f"a la fecha límite normativa ({lim:%d/%m/%Y}); convoque sesión extraordinaria.",
            })
    for exp, info in sin_sesion:
        en_riesgo.append({
            "expediente": exp,
            "sesion": None,
            "fecha_limite": info["fecha_limite"],
            "motivo": "Sin capacidad disponible en sesiones abiertas; convoque sesión extraordinaria.",
        })

    programados = []
    ahora = timezone.now()
    with transaction.atomic():
        # Desactivar programaciones previas vigentes de estos expedientes
        ProgramacionSesion.objects.filter(
            expediente__in=[e for e, _ in evaluados], vigente=True,
        ).update(vigente=False)
        for exp, info, ses in asignaciones_planeadas:
            prog = ProgramacionSesion.objects.create(
                expediente=exp,
                sesion=ses,
                puntuacion=info["puntuacion"],
                desglose=info["desglose"],
                programado_por=usuario,
                programado_en=ahora,
                vigente=True,
            )
            programados.append(prog)
            Evento.registrar(
                exp, usuario, "programacion_sesion",
                f"Expediente programado en sesión {ses.numero} ({timezone.localtime(ses.fecha_hora):%d/%m/%Y}) "
                f"con puntuación {info['puntuacion']} pts.",
                datos={"sesion": ses.pk, "puntuacion": float(info["puntuacion"]), "desglose": info["desglose"]},
            )
    return {
        "programados": programados,
        "en_riesgo": en_riesgo,
        "sin_sesion": [e for e, _ in sin_sesion],
    }


@registra_usuario
def mover_expediente_sesion(usuario, programacion, sesion_destino, motivo):
    """Mueve manualmente un expediente a otra sesión abierta del mismo ejercicio, con motivo obligatorio
    y sin romper la capacidad ni la restricción inviolable de prioridad ROP."""
    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    motivo = (motivo or "").strip()
    if not motivo:
        raise ValidationError("Escriba el motivo para mover el expediente de sesión.")
    if sesion_destino.estado == EstadoSesion.CELEBRADA:
        raise ValidationError("La sesión de destino ya fue celebrada.")
    if sesion_destino.tipo != TipoSesion.APROBACION:
        raise ValidationError("Solo se pueden programar expedientes en sesiones de aprobación.")
    if sesion_destino.ejercicio_id != programacion.expediente.ejercicio_id:
        raise ValidationError("La sesión de destino pertenece a otro programa o ejercicio.")
    if sesion_destino.pk == programacion.sesion_id:
        raise ValidationError("El expediente ya está programado en esa sesión.")

    ocupados = sesion_destino.programaciones.filter(vigente=True).exclude(pk=programacion.pk).count()
    cap = capacidad_sesion(sesion_destino)
    if ocupados >= cap:
        raise ValidationError(f"La sesión {sesion_destino.numero} ya alcanzó su capacidad máxima ({cap} expedientes).")

    # Comprobar la restricción inviolable de las ROP respecto al resto de programaciones vigentes del ejercicio
    mi_clave = clave_prioridad_rop(programacion.expediente)
    otras = (
        ProgramacionSesion.objects.filter(
            expediente__ejercicio=programacion.expediente.ejercicio,
            vigente=True,
        )
        .exclude(pk=programacion.pk)
        .select_related("sesion", "expediente__modalidad", "expediente__dictamen_tecnico", "expediente__dictamen_juridico")
    )
    for otra in otras:
        otra_clave = clave_prioridad_rop(otra.expediente)
        if sesion_destino.fecha_hora > otra.sesion.fecha_hora and mi_clave < otra_clave:
            raise ValidationError(
                f"No se puede mover {programacion.expediente.folio} a una sesión posterior a {otra.sesion.numero}: "
                f"tiene mayor prioridad según las ROP que {otra.expediente.folio}."
            )
        if sesion_destino.fecha_hora < otra.sesion.fecha_hora and mi_clave > otra_clave:
            raise ValidationError(
                f"No se puede mover {programacion.expediente.folio} a una sesión anterior a {otra.sesion.numero}: "
                f"tiene menor prioridad según las ROP que {otra.expediente.folio}."
            )

    anterior = programacion.sesion
    with transaction.atomic():
        programacion.sesion = sesion_destino
        programacion.movido_manualmente = True
        programacion.motivo_movimiento = motivo
        programacion.programado_por = usuario
        programacion.programado_en = timezone.now()
        programacion._change_reason = f"Movido de {anterior.numero} a {sesion_destino.numero}: {motivo}"[:100]
        programacion.save()
        Evento.registrar(
            programacion.expediente,
            usuario,
            "programacion_sesion_movida",
            f"Expediente movido de sesión {anterior.numero} a {sesion_destino.numero}. Motivo: {motivo}",
            motivo=motivo,
            datos={"sesion_anterior": anterior.pk, "sesion_nueva": sesion_destino.pk},
        )
    return programacion


def en_riesgo_de_vencer(ejercicio=None, hoy=None):
    """Expedientes dictaminados cuya fecha límite normativa vence antes de su sesión programada o que no tienen
    sesión abierta con cupo antes de su límite (para el panel «Por vencer» de la Secretaría Técnica)."""
    from nucleo.models import Plazo

    hoy = hoy or timezone.localdate()
    umbral = int(config_programacion().get("umbral_urgencia_dias_habiles", 5))
    qs = Expediente.objects.filter(estado__clave="dictaminada").select_related(
        "ejercicio__programa", "predio", "solicitante", "dictamen_tecnico",
    )
    if ejercicio is not None:
        qs = qs.filter(ejercicio=ejercicio)
    exps = list(qs)
    if not exps:
        return []
    progs = {
        p.expediente_id: p
        for p in ProgramacionSesion.objects.filter(
            expediente_id__in=[e.pk for e in exps], vigente=True,
        ).select_related("sesion")
    }
    ej_ids = {e.ejercicio_id for e in exps}
    claves_plazo = ("publicacion_resultados", "dictaminacion_tecnica_juridica", "evaluacion_y_dictaminacion")
    plazos_por_ej = {
        (p.ejercicio_id, p.clave): p
        for p in Plazo.objects.filter(ejercicio_id__in=ej_ids, clave__in=claves_plazo)
    }
    riesgos = []
    with dias_habiles.inhabiles_en_memoria():
        for exp in exps:
            lim = fecha_limite_sesion(exp, plazos_por_ej=plazos_por_ej)
            prog = progs.get(exp.pk)
            if prog is None:
                if lim is not None and (hoy >= lim or dias_habiles.dias_habiles_entre(hoy, lim) <= umbral):
                    riesgos.append({
                        "expediente": exp,
                        "sesion": None,
                        "fecha_limite": lim,
                        "motivo": f"Sin sesión programada y el límite normativa vence el {lim:%d/%m/%Y}.",
                    })
            elif lim is not None and timezone.localtime(prog.sesion.fecha_hora).date() > lim:
                riesgos.append({
                    "expediente": exp,
                    "sesion": prog.sesion,
                    "fecha_limite": lim,
                    "motivo": f"Sesión {prog.sesion.numero} posterior al límite ({lim:%d/%m/%Y}).",
                })
    return riesgos


def panel_riesgo_sesiones(request):
    """Panel en bandeja de la Secretaría Técnica cuando hay expedientes dictaminados en riesgo de vencer."""
    if request.user.tipo_unidad != TipoUnidad.SECRETARIA_COMITE:
        return None
    riesgos = en_riesgo_de_vencer()
    if not riesgos:
        return None
    return {
        "plantilla": "dictamen/programacion/_panel_riesgo.html",
        "contexto": {
            "total": len(riesgos),
            "riesgos": riesgos[:10],
            "url_programacion": reverse("dictamen:programacion_sesiones"),
        },
    }
