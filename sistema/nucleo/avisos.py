"""Avisos de plazo de M4 y M6 (S3-02d): antes de vencer (5 días hábiles o menos) y al vencer, sin ejecutar nada (P-08).

``datos/sistema.json`` → ``avisos_de_plazo.avisos``: cada aviso nombra un uso de plazo (``nucleo.plazos``), los estados
del expediente en que importa y las unidades a las que se avisa. ``revisar(hoy)`` (lo corre ``manage.py revisar_plazos``)
deja un renglón en la bitácora una sola vez por expediente, uso, situación y fecha de vencimiento; ``por_vencer(usuario)``
alimenta el panel «Plazos de ejecución y seguimiento» de la bandeja de cada unidad. Las historias que registran los eventos (siniestro,
fallecimiento de la persona titular, aviso de omisión, reportes entregados) no tocan este servicio: basta su hito.
"""
from dataclasses import replace

from django.db.models import Prefetch
from django.urls import reverse
from django.utils import timezone

from . import dias_habiles, plazos
from .catalogos import datos_sistema
from .models import Evento, Expediente, expedientes_visibles

SITUACIONES = ("por vencer", "vencido")


def configuracion():
    return datos_sistema().get("avisos_de_plazo", {}).get("avisos", [])


def _con_datos(qs):
    from ejecucion.models import Comprobacion

    # Solo importa si ya se recibió una entrega del periodo. No se necesitan los archivos ni sus versiones.
    envios = Comprobacion.objects.only("expediente_id", "tipo", "periodo").order_by()
    return qs.select_related("ejercicio__programa", "estado", "delegacion", "modalidad", "contrato").prefetch_related(
        Prefetch("comprobaciones", queryset=envios, to_attr="envios_de_plazo"))


def _abiertos(exp, uso, hoy):
    """Al entregar se cierra el aviso original. Las correcciones siguen su propio flujo en el portal."""
    v = plazos.vencimiento(exp, uso)
    if v is None:
        return
    if uso in ("reporte_mensual", "entrega_comprobacion"):
        from ejecucion import comprobaciones, obligaciones

        cfg = obligaciones.config_obligacion(exp)
        if cfg:
            entregados = {envio.periodo for envio in exp.envios_de_plazo if envio.tipo == cfg["tipo"]}
            if cfg.get("periodicidad") == "mensual" and uso == "reporte_mensual":
                # El primer mes futuro no sustituye los meses vencidos que aún faltan (U22).
                for mes in comprobaciones.periodos_disponibles(exp, hoy):
                    if mes["clave"] not in entregados:
                        nombre = f"{v.nombre} · {mes.get('nombre') or mes['clave']}"
                        yield replace(v, vencimiento=obligaciones.fecha_limite_periodo(mes),
                                      config={**v.config, "nombre": nombre, "unidad": "dias_habiles"})
                return
            if uso == "entrega_comprobacion" and entregados:
                return
    if v.tiene_fecha:
        yield v


def revisar(hoy=None):
    """Señala en la bitácora los plazos por vencer o vencidos de los avisos configurados. Devuelve cuántos señaló."""
    hoy = hoy or timezone.localdate()
    with dias_habiles.inhabiles_en_memoria():
        return _revisar(hoy)


def _revisar(hoy):
    n = 0
    for aviso in configuracion():
        candidatos = Expediente.objects.filter(estado__clave__in=aviso["estados"], estado__final=False)
        for exp in _con_datos(candidatos):
            for v in _abiertos(exp, aviso["uso"], hoy):
                situacion = v.estado(hoy)
                if situacion not in SITUACIONES:
                    continue
                datos = {"uso": aviso["uso"], "situacion": situacion, "vence": v.vencimiento.isoformat()}
                if exp.eventos.filter(tipo="aviso_plazo", datos__uso=datos["uso"], datos__situacion=situacion,
                                      datos__vence=datos["vence"]).exists():
                    continue
                verbo = "vence" if situacion == "por vencer" else "venció"
                Evento.registrar(exp, None, "aviso_plazo",
                                 f"{v.nombre}: {verbo} el {v.vencimiento:%d/%m/%Y} ({v.texto_plazo} desde {v.nombre_evento}). "
                                 "Solo aviso: la unidad decide qué sigue.", datos=datos)
                n += 1
    return n


def plazos_visibles(usuario, hoy=None, *, expediente=None):
    """Plazos abiertos dirigidos a la cuenta, en orden de vencimiento (HU-8.5)."""
    tipo = usuario.tipo_unidad
    if tipo is None:
        return []
    hoy = hoy or timezone.localdate()
    visibles = expedientes_visibles(usuario)
    if expediente is not None:
        visibles = visibles.filter(pk=expediente.pk)
    es_jefe = getattr(usuario, "es_titular", False) or getattr(usuario, "es_administrador", False)
    from .asignacion import con_asignacion_actual

    avisos_unidad = [a for a in configuracion() if tipo in a.get("unidades", [])]
    if not avisos_unidad:
        return []
    estados_interes = {est for a in avisos_unidad for est in a.get("estados", [])}
    candidatos_todos = list(
        _con_datos(con_asignacion_actual(visibles.filter(estado__clave__in=estados_interes, estado__final=False), usuario))
    )
    if not candidatos_todos:
        return []
    por_estado = {}
    for exp in candidatos_todos:
        por_estado.setdefault(exp.estado.clave, []).append(exp)

    filas = []
    with dias_habiles.inhabiles_en_memoria():
        for aviso in avisos_unidad:
            for est in aviso.get("estados", []):
                for exp in por_estado.get(est, ()):
                    if not es_jefe:
                        resp_id = exp.responsable_actual_id
                        if resp_id is not None and resp_id != usuario.pk:
                            continue
                    for v in _abiertos(exp, aviso["uso"], hoy):
                        indicador = v.indicador(hoy)
                        filas.append({"expediente": exp, "vencimiento": v, "indicador": indicador,
                                      "situacion": indicador.situacion})
    filas.sort(key=lambda f: (f["vencimiento"].vencimiento, f["expediente"].folio))
    return filas


def por_vencer(usuario, hoy=None):
    """Solo los plazos que requieren aviso, incluidos los ya vencidos."""
    return [f for f in plazos_visibles(usuario, hoy) if f["situacion"] in SITUACIONES]


def panel_por_vencer(request):
    filas = getattr(request, "_avisos_plazo_cache", None)
    if filas is None:
        filas = por_vencer(request.user)
    if not filas:
        return None
    vencidos = sum(f["situacion"] == "vencido" for f in filas)
    return {"plantilla": "nucleo/_panel_por_vencer.html", "contexto": {
        "vencidos": vencidos, "proximos": len(filas) - vencidos, "total": len(filas),
        "filas": [{"url": reverse("recepcion:expediente", args=[f["expediente"].folio]), "folio": f["expediente"].folio,
                   "nombre": f["vencimiento"].nombre, "indicador": f["indicador"]} for f in filas]}}
