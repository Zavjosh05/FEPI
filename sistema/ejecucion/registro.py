"""Registro del módulo M4 (Ejecución y verificación) en los puntos de extensión del núcleo.

Pestaña «Ejecución» del expediente, menú «Ejecución y verificación», paneles de bandeja, siguiente paso, la sección «Mis
envíos» del portal, las fuentes de soporte de pago que llena cada historia (HU-4.1: ``entregable``; HU-4.2:
``verificacion_campo``; HU-4.3: ``evaluacion_reportes``), la evaluación de reportes de PEG (bandejas de la Delegación, de la Dirección
de Protección Forestal y del CASPEG) y el ajuste del monto a lo verificado (HU-4.2, ``extensiones.AJUSTES_MONTO``), igual que
``contrato/registro.py`` y ``pagos/registro.py``.
"""
from django.urls import reverse
from django.utils import timezone

from nucleo import extensiones, plazos
from nucleo.models import TipoUnidad

HISTORIAS = [
    ("HU-4.1", "Envío de comprobaciones", "registra cada comprobación (informe, bitácora, solicitud o Plan de auditoría) con su acuse, en la Delegación o desde el portal"),
    ("HU-4.2", "Verificación en campo", "registra el resultado con la superficie verificada y su ajuste, y las incidencias con su tipo y documento, dentro del plazo de entrega"),
    ("HU-4.3", "Evaluación de reportes", "PEG: evaluación por Guardabosque y por periodo, e identifica quién no entregó su reporte"),
]
HISTORIAS_CONSTRUIDAS = {"HU-4.1", "HU-4.2", "HU-4.3"}
USOS_DE_PLAZO = ['fecha_limite_conclusion', 'entrega_comprobacion', 'reporte_mensual']


def historias_pendientes():
    return [h for h in HISTORIAS if h[0] not in HISTORIAS_CONSTRUIDAS]


def contexto_pestana(request, exp):
    from .vistas.comun import contexto_ejecucion

    return contexto_ejecucion(request, exp)


def _pestana(exp):
    return reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=ejecucion"


def siguiente_paso(usuario, exp):
    """Siguiente paso de M4 en el expediente."""
    from . import comprobaciones, reportes

    if reportes.config(exp):
        return _pasos_reportes(usuario, exp)
    if usuario.tipo_unidad == TipoUnidad.DELEGACION and usuario.unidad_id == exp.delegacion_id:
        pendiente = comprobaciones.por_revisar(usuario).filter(expediente=exp).order_by("enviada_en").first()
        if pendiente is not None:
            return {"texto": f"Revisar lo recibido por el portal: {pendiente.nombre.lower()}", "url": _pestana(exp),
                    "ayuda": f"Llegó el {timezone.localtime(pendiente.enviada_en):%d/%m/%Y} con el acuse {pendiente.acuse.folio if pendiente.acuse else ''}."}
    from . import verificacion

    if exp.estado.clave == "comprobacion_enviada" and verificacion.config(exp):
        return _verificacion(usuario, exp, verificacion.config(exp))
    if usuario.tipo_unidad == TipoUnidad.DIRECCION and exp.estado.clave in verificacion.ESTADOS_PARA_CONCLUIR:
        v = verificacion.vigente(exp)
        if v is not None and v.resultado != "incumplimiento" and not verificacion.ministraciones_pendientes(exp):
            return {"texto": "Dar por concluidas las actividades", "url": _pestana(exp),
                    "ayuda": "Verificado el cumplimiento y pagadas las ministraciones."}
    return None


def _espera(actor, texto, motivo, plazo=None):
    return {"texto": texto, "actor": actor, "permitido": False, "url": None,
            "bloqueo": motivo, "ayuda": motivo, "plazo": plazo}


def _verificacion(usuario, exp, cfg):
    from . import verificacion

    unidad = TipoUnidad(cfg["registra"])
    campo = unidad == TipoUnidad.DELEGACION
    texto = "Registrar el resultado de la verificación en campo" if campo else "Revisar el entregable y registrar el resultado"
    v = plazos.vencimiento(exp, "entrega_comprobacion")
    limite = v.vencimiento if v else None
    if usuario.tipo_unidad != unidad:
        return _espera(unidad.label, texto, "Falta la verificación en campo." if campo else
                       "Falta la revisión del entregable por la Dirección.", limite)
    if verificacion.puede_registrar(usuario, exp)[0]:
        return {"texto": texto, "actor": unidad.label, "url": _pestana(exp), "plazo": limite,
                "ayuda": f"Entrega del documento de verificación: {v.texto}." if v else exp.estado.descripcion}


def _pasos_reportes(usuario, exp):
    """Una espera de un mes no oculta el siguiente. Las revisiones recibidas tienen prioridad."""
    from . import comprobaciones, reportes

    tipo = usuario.tipo_unidad
    if tipo not in (TipoUnidad.DELEGACION, TipoUnidad.DIRECCION, TipoUnidad.SECRETARIA_COMITE):
        return []
    pasos = []
    if tipo == TipoUnidad.DELEGACION:
        for c in reportes.por_revisar(usuario).filter(expediente=exp):
            pasos.append({"texto": f"Revisar el reporte recibido: {c.nombre.lower()} {c.periodo}".strip(),
                          "url": _pestana(exp), "actor": TipoUnidad.DELEGACION.label,
                          "ayuda": f"Recibido el {timezone.localtime(c.enviada_en):%d/%m/%Y}. Registre su revisión."})
    if not comprobaciones.puede_enviar(exp)[0]:
        return pasos
    for s in reportes.historial(exp):
        if s["validacion"] is None:
            paso = _paso_periodo(usuario, exp, s)
            if paso:
                pasos.append(paso)
    return pasos


def _paso_periodo(usuario, exp, s):
    from . import reportes

    tipo = usuario.tipo_unidad
    periodo = s["periodo"]
    mes, limite = periodo["nombre"], reportes.fecha_limite_periodo(periodo)
    abierto = timezone.localdate() <= limite
    texto = f"Reporte de {mes}"
    if s["envio"] is not None:
        if tipo == TipoUnidad.SECRETARIA_COMITE:
            return {"texto": f"Validar la evaluación de {mes}", "url": reverse("dictamen:sesiones"),
                    "actor": "CASPEG", "ayuda": "Registre el acuerdo de validación en una sesión de seguimiento."}
        return _espera("CASPEG", texto, f"Falta el acuerdo del CASPEG para la evaluación de {mes}.")
    if tipo == TipoUnidad.SECRETARIA_COMITE:
        return None
    if tipo == TipoUnidad.DELEGACION:
        if s["estado"] == reportes.POR_REVISAR:
            return None  # Ya se incluyó el control de revisión en _pasos_reportes.
        if s["evaluacion"] is not None or s["estado"] == reportes.POR_EVALUAR:
            return _espera(TipoUnidad.DIRECCION.label, texto,
                           f"La Dirección debe completar la evaluación de {mes} y enviarla al CASPEG.")
        return {"texto": f"Recibir el reporte de {mes}", "url": _pestana(exp), "plazo": limite,
                "actor": TipoUnidad.DELEGACION.label,
                "ayuda": f"La persona lo envía por el portal o lo entrega aquí. El plazo "
                         f"{'termina' if abierto else 'terminó'} el {limite:%d/%m/%Y}."}
    if s["estado"] == reportes.POR_REVISAR:
        return _espera(TipoUnidad.DELEGACION.label, texto, f"La Delegación debe revisar el reporte de {mes}.")
    if s["estado"] == reportes.POR_EVALUAR:
        if reportes.puede_evaluar(usuario, exp):
            return {"texto": f"Evaluar el reporte de {mes}", "url": _pestana(exp),
                    "actor": TipoUnidad.DIRECCION.label, "ayuda": "Indique si cumple y registre el motivo."}
        return None
    if abierto and s["evaluacion"] is None:
        return _espera("Guardabosque", texto, f"Falta entregar el reporte de {mes}. El plazo termina el {limite:%d/%m/%Y}.", limite)
    if abierto and not reportes.permite_adelantar():
        return _espera(TipoUnidad.DIRECCION.label, texto,
                       f"La evaluación de {mes} se envía al terminar el plazo de entrega, el {limite:%d/%m/%Y}.", limite)

    # La pantalla y el servicio envían el periodo completo, aunque se llegue desde un folio.
    filas = reportes.filas_sin_enviar(reportes.tabla_del_periodo(exp.ejercicio, periodo["clave"], usuario), abierto)
    if not any(f["expediente"].pk == exp.pk for f in filas):
        return None
    for estado, unidad, verbo in ((reportes.POR_REVISAR, TipoUnidad.DELEGACION, "revisar"),
                                  (reportes.POR_EVALUAR, TipoUnidad.DIRECCION, "evaluar")):
        if any(f["estado"] == estado for f in filas):
            return _espera(unidad.label, texto, f"Hay reportes de {mes} por {verbo} antes del envío conjunto.")
    tabla = reverse("ejecucion:reportes", query={"ejercicio": exp.ejercicio_id, "periodo": periodo["clave"]})
    return {"texto": f"Enviar la evaluación de {mes} al CASPEG", "url": tabla, "actor": TipoUnidad.DIRECCION.label,
            "ayuda": ("En el piloto se pueden adelantar las evaluaciones listas." if abierto else
                      f"El plazo terminó el {limite:%d/%m/%Y}. El envío incluye a todos los Guardabosques del mes.")}


def panel_por_revisar(request):
    from . import comprobaciones

    if request.user.tipo_unidad != TipoUnidad.DELEGACION:
        return None
    pendientes = list(comprobaciones.por_revisar(request.user).order_by("enviada_en")[:50])
    if not pendientes:
        return None
    filas = [{"url": _pestana(c.expediente), "texto": c.expediente.folio,
              "detalle": f"{c.nombre} · {timezone.localtime(c.enviada_en):%d/%m/%Y %H:%M} h"} for c in pendientes[:6]]
    return {"plantilla": "pagos/_panel.html", "contexto": {
        "clave": "panel-comprobaciones-por-revisar", "titulo": "Comprobaciones recibidas por el portal, por revisar",
        "total": len(pendientes), "filas": filas, "enlace": reverse("ejecucion:comprobaciones"),
        "ayuda": "Ya tienen su acuse con la fecha y la hora del envío; revíselas y márquelas como revisadas.",
        "accion": "Abrir las comprobaciones"}}


def panel_reportes_por_revisar(request):
    """HU-4.3 · Delegación: reportes y acuses de depósito de Guardabosques por revisar."""
    from . import reportes

    pendientes = list(reportes.por_revisar(request.user)[:50])
    if not pendientes:
        return None
    filas = [{"url": reverse("ejecucion:reportes"), "texto": c.expediente.folio,
              "detalle": f"{c.nombre}{' ' + c.periodo if c.periodo else ''} · {timezone.localtime(c.enviada_en):%d/%m/%Y %H:%M} h"} for c in pendientes[:6]]
    return {"plantilla": "pagos/_panel.html", "contexto": {
        "clave": "panel-reportes-por-revisar", "titulo": "Reportes de Guardabosques por revisar", "total": len(pendientes),
        "filas": filas, "enlace": reverse("ejecucion:reportes"),
        "ayuda": "Revíselos: revisado, con observaciones o devuelto para corregir.", "accion": "Revisar los reportes"}}


def panel_evaluaciones_por_hacer(request):
    """HU-4.3 · Dirección: periodos terminados con evaluaciones por hacer o por enviar al CASPEG."""
    from . import reportes

    if request.user.tipo_unidad != TipoUnidad.DIRECCION:
        return None
    periodos = reportes.periodos_por_evaluar(request.user)
    if not periodos:
        return None
    filas = [{"url": reverse("ejecucion:reportes") + f"?ejercicio={x['ejercicio'].pk}&periodo={x['periodo']['clave']}",
              "texto": f"{x['periodo']['nombre']} · {x['ejercicio'].programa.nombre}",
              "detalle": f"{x['pendientes']} por revisar o evaluar · {x['por_enviar']} listos para enviar al CASPEG"} for x in periodos[:6]]
    return {"plantilla": "pagos/_panel.html", "contexto": {
        "clave": "panel-evaluaciones-por-hacer", "titulo": "Evaluación de reportes por periodo", "total": len(periodos), "filas": filas,
        "enlace": reverse("ejecucion:reportes"), "ayuda": "Evalúe a cada Guardabosque y envíe la evaluación del periodo al CASPEG.",
        "accion": "Abrir la evaluación"}}


def panel_evaluaciones_por_validar(request):
    """HU-4.3 · Secretaría Técnica del CASPEG: evaluaciones enviadas que aún no valida un acuerdo de seguimiento."""
    from . import reportes

    if request.user.tipo_unidad != TipoUnidad.SECRETARIA_COMITE:
        return None
    pendientes = reportes.envios_por_validar()
    if not pendientes:
        return None
    filas = [{"url": reverse("ejecucion:reportes") + f"?ejercicio={e.ejercicio_id}&periodo={e.periodo}",
              "texto": f"{e.nombre_periodo} · {e.ejercicio.programa.nombre}",
              "detalle": f"{len(sin)} Guardabosque(s) por validar · enviada el {timezone.localtime(e.enviado_en):%d/%m/%Y %H:%M} h"} for e, sin in pendientes[:6]]
    return {"plantilla": "pagos/_panel.html", "contexto": {
        "clave": "panel-evaluaciones-por-validar", "titulo": "Evaluaciones de reportes por validar", "total": len(pendientes), "filas": filas,
        "enlace": reverse("ejecucion:reportes"), "ayuda": "Se validan con un acuerdo de la sesión de seguimiento (periodo y expedientes).",
        "accion": "Ver las evaluaciones"}}


def fuentes_trazabilidad(expediente):
    """Registros del módulo M4 en la pestaña «Trazabilidad» (HU-4.1 a HU-4.3)."""
    from .models import Comprobacion, EnvioEvaluacion, EvaluacionPeriodo, Incidencia, RevisionSatelital, Verificacion

    envios = list(EvaluacionPeriodo.objects.filter(expediente=expediente, envio__isnull=False)
                  .values_list("envio_id", flat=True).distinct())
    verificaciones = list(Verificacion.objects.filter(expediente=expediente).values_list("pk", flat=True))
    return [
        ("Comprobación", Comprobacion.history.filter(expediente_id=expediente.pk)),
        ("Revisión satelital preliminar", RevisionSatelital.history.filter(expediente_id=expediente.pk)),
        ("Verificación en campo", Verificacion.history.filter(expediente_id=expediente.pk)),
        ("Incidencia de la verificación", Incidencia.history.filter(verificacion_id__in=verificaciones)),
        ("Evaluación por periodo", EvaluacionPeriodo.history.filter(expediente_id=expediente.pk)),
        ("Envío de la evaluación al CASPEG", EnvioEvaluacion.history.filter(id__in=envios)),
    ]


def _aplica_reportes(unidad):
    if unidad is None or unidad.tipo != TipoUnidad.DIRECCION:
        return True
    return unidad.programas.filter(clave="PEG").exists()


def _aplica_monitoreo(unidad):
    if unidad is None or unidad.tipo != TipoUnidad.DIRECCION:
        return True
    return unidad.programas.filter(clave__in=("PEG", "CC", "PSA")).exists()


def registrar():
    if contexto_pestana in [p["contexto"] for p in extensiones.PESTANAS_EXPEDIENTE]:
        return
    extensiones.PESTANAS_EXPEDIENTE.append({"clave": "ejecucion", "nombre": "Ejecución",
                                            "plantilla": "ejecucion/pestana_ejecucion.html", "contexto": contexto_pestana,
                                            "desde": "contratada"})
    extensiones.SIGUIENTES_PASOS.append(siguiente_paso)
    extensiones.PANELES_BANDEJA.append(panel_por_revisar)
    extensiones.PANELES_BANDEJA.append(panel_reportes_por_revisar)
    extensiones.PANELES_BANDEJA.append(panel_evaluaciones_por_hacer)
    extensiones.PANELES_BANDEJA.append(panel_evaluaciones_por_validar)
    T = TipoUnidad
    extensiones.MENU.append({"nombre": "Ejecución", "url": "ejecucion:comprobaciones", "grupo": "Ejecución y verificación",
                             "tipos": [T.DELEGACION, T.DIRECCION, T.JURIDICA]})
    extensiones.MENU.append({"nombre": "Evaluación de reportes", "url": "ejecucion:reportes", "grupo": "Ejecución y verificación",
                             "tipos": [T.DELEGACION, T.DIRECCION, T.SECRETARIA_COMITE], "aplica": _aplica_reportes})
    extensiones.MENU.append({"nombre": "Monitoreo de reportes", "url": "ejecucion:monitoreo", "grupo": "Ejecución y verificación",
                             "tipos": [T.DELEGACION, T.DIRECCION], "aplica": _aplica_monitoreo})
    from pagos import solicitudes

    from . import comprobaciones
    from .vistas.portal import seccion_portal

    solicitudes.FUENTES["entregable"] = comprobaciones.fuente_entregable  # HU-4.1: segunda ministración de MFS
    from . import verificacion

    solicitudes.FUENTES["verificacion_campo"] = verificacion.fuente_verificacion  # HU-4.2: CC, PS, RHF y PSAHEM
    from . import reportes

    solicitudes.FUENTES["evaluacion_reportes"] = reportes.fuente_evaluacion  # HU-4.3: ministraciones de PEG
    extensiones.AJUSTES_MONTO.append(verificacion.ajustar_monto)  # HU-4.2: pago proporcional a lo verificado
    extensiones.SECCIONES_PORTAL.append(seccion_portal)
    extensiones.DEMOS.append(cargar_demo)
    if fuentes_trazabilidad not in extensiones.TRAZABILIDAD:
        extensiones.TRAZABILIDAD.append(fuentes_trazabilidad)


def cargar_demo():
    from .demo import cargar_demo as cargar

    return cargar()
