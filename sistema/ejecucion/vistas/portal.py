"""HU-4.1 · Envío de comprobaciones desde el portal de personas beneficiarias (mismo servicio que la ventanilla).
Las rutas cuelgan de ``/portal/envios/`` para que ``SoloPortalMiddleware`` las deje pasar. Con la consulta sin cuenta
(folio + código) se ven los envíos y sus acuses, pero no se envía: el acuse lleva el nombre de quien envía."""
from datetime import date

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.http import require_POST

from portal import cuentas
from portal.views import _expediente_permitido

from .. import comprobaciones, obligaciones, reportes
from ..formularios.comprobaciones import EnvioForm
from .comun import mensajes_error, responder_archivo


@require_POST
def capturar_reporte(request, folio):
    """HU-8.11: captura o actualiza un reporte periódico desde el portal de la persona beneficiaria."""
    if not cuentas.es_externo(request.user):
        raise PermissionDenied("Para capturar un reporte entre con su cuenta del portal.")
    exp = cuentas.expedientes_de(request.user).filter(folio=folio).first()
    if exp is None:
        raise Http404("No existe el expediente o no es suyo.")
    periodo = request.POST.get("periodo", "")
    actividades = request.POST.getlist("actividades")
    resumen = request.POST.get("resumen", "")
    lugares = request.POST.get("lugares", "")
    fechas_act = request.POST.get("fechas_actividades", "")
    archivo = request.FILES.get("archivo")
    fotos = request.FILES.getlist("fotos")
    try:
        comp = obligaciones.capturar_o_actualizar_reporte(
            request.user,
            exp,
            periodo,
            actividades=actividades,
            resumen=resumen,
            lugares=lugares,
            fechas_actividades=fechas_act,
            archivo=archivo,
            fotos=fotos,
        )
    except (ValidationError, PermissionDenied) as e:
        for m in mensajes_error(e):
            messages.error(request, m)
    else:
        messages.success(
            request,
            (f"Reporte actualizado (versión {comp.version}, " if comp.version > 1 else "Reporte registrado (")
            + comp.nombre + (f" · {comp.periodo}" if comp.periodo else "")
            + f"). Acuse {comp.acuse.folio}.",
        )
    return redirect("portal:expediente", folio)


@require_POST
def enviar(request, folio):
    if not cuentas.es_externo(request.user):
        raise PermissionDenied("Para enviar entre con su cuenta del portal (o entréguelo en la Delegación).")
    exp = cuentas.expedientes_de(request.user).filter(folio=folio).first()
    if exp is None:
        raise Http404("No existe el expediente o no es suyo.")
    form = EnvioForm(request.POST, request.FILES, tipos=comprobaciones.tipos_de_envio(exp),
                     periodos=_periodos_para_envio(exp))
    if form.is_valid():
        d = form.cleaned_data
        try:
            c = comprobaciones.registrar_envio(request.user, exp, d["tipo"], d.get("archivo"), d.get("descripcion", ""),
                                               d.get("fecha_hecho"), d.get("periodo", ""))
        except (ValidationError, PermissionDenied) as e:
            for m in mensajes_error(e):
                messages.error(request, m)
        else:
            messages.success(request, f"Envío registrado: {c.nombre}, con el acuse {c.acuse.folio}"
                                      + (f" ({c.situacion_plazo})." if c.en_plazo is not None else "."))
    else:
        messages.error(request, "Revise los datos del envío.")
    return redirect("portal:expediente", folio)


# ----------------------------------------------------------------------------- PEG · depósitos (W-71, C1)
ESTADOS_DEPOSITO = {
    "pendiente_envio": ("secondary", "Sin depósito todavía"),
    "enviado": ("warning", "Depósito enviado · confirme que lo recibió"),
    "recibido_por_verificar": ("info", "Recepción confirmada · la Delegación la verifica"),
    "verificado": ("success", "Recepción verificada"),
    "observado": ("danger", "Acuse observado · corríjalo"),
}
CONFIRMABLES = ("enviado", "observado")


def _prefijo_deposito(pago):
    return f"dep{pago.pk}"


def _depositos(exp, con_cuenta, comprobaciones_exp):
    """Una fila por ministración de PEG (C1.1): sus meses, el importe, el depósito y el estado de su recepción, con el
    acuse vigente y las versiones anteriores. Usa ``pagos.resumen_mensual_peg``, el contrato de datos de pagos (C2).
    Devuelve las filas y los identificadores de los acuses de depósito ya ligados a un pago."""
    from pagos import pagos as servicio_pagos
    from pagos.formularios.pagos import ConfirmarRecepcionForm

    filas = servicio_pagos.resumen_mensual_peg(exp)
    if not filas:
        return [], set()
    por_pago = {}
    for ev in exp.eventos.filter(tipo="recepcion_pago_confirmada").order_by("fecha_hora", "pk"):
        if ev.datos.get("pago") and ev.datos.get("comprobacion"):
            por_pago.setdefault(ev.datos["pago"], []).append(ev.datos["comprobacion"])
    comps = {c.pk: c for c in comprobaciones_exp}
    ligados, depositos, por_numero = set(), [], {}
    for f in filas:
        d = por_numero.get(f["numero"])
        if d is None:
            pago, estado = f["pago"], f["recepcion_estado"]
            vigente = f["acuse_recepcion"]
            anteriores = [comps[pk] for pk in (por_pago.get(pago.pk, []) if pago else [])
                          if pk in comps and (vigente is None or pk != vigente.pk)]
            ligados |= {c.pk for c in anteriores} | ({vigente.pk} if vigente else set())
            puede = bool(con_cuenta and pago is not None and estado in CONFIRMABLES)
            color, etiqueta = ESTADOS_DEPOSITO.get(estado, ("secondary", f["recepcion_etiqueta"]))
            d = por_numero[f["numero"]] = {
                "numero": f["numero"], "meses": [], "pago": pago, "estado": estado, "color": color,
                "etiqueta": etiqueta, "importe": pago.importe if pago else f["importe"],
                "acuse_recepcion": vigente, "anteriores": anteriores,
                "observaciones": vigente.revision_observaciones if (vigente and estado == "observado") else "",
                "puede_confirmar": puede,
                "form": ConfirmarRecepcionForm(prefix=_prefijo_deposito(pago)) if puede else None,
            }
            depositos.append(d)
        d["meses"].append(f["etiqueta"])
    return depositos, ligados


def _pendientes_deposito(depositos, con_cuenta):
    """«Lo que le toca» (C1.3): confirmar cada depósito enviado y corregir el acuse observado, con su motivo."""
    pendientes = []
    for d in depositos:
        if d["estado"] not in CONFIRMABLES:
            continue
        observado = d["estado"] == "observado"
        pendientes.append({
            "clave": f"deposito:{d['numero']}", "estado": "devuelto" if observado else "por_entregar",
            "color": "warning", "fecha_limite": None, "tipo": "acuse_deposito", "periodo": "",
            "texto": (f"Corregir el acuse del depósito de la ministración {d['numero']}" if observado
                      else f"Confirmar que recibió el depósito de la ministración {d['numero']}"),
            "observaciones": d["observaciones"],
            "siguiente": ("Suba el acuse firmado de nuevo o genere la constancia; el anterior se conserva."
                          if observado else "Indique la fecha en que lo recibió; puede adjuntar el acuse firmado."),
            "llenar": False, "adjuntar": False, "formulario": "deposito",
            "confirmar": con_cuenta, "ancla": f"deposito-m{d['numero']}",
        })
    return pendientes


@require_POST
def confirmar_deposito(request, folio, pk):
    """C1.2: la persona Guardabosque confirma desde su cuenta que recibió el depósito de una ministración (o corrige el
    acuse observado). Llama a ``pagos.confirmar_recepcion_pago`` (C2): sin archivo, genera la constancia del sistema."""
    from pagos import pagos as servicio_pagos
    from pagos.formularios.pagos import ConfirmarRecepcionForm
    from pagos.models import Pago

    if not cuentas.es_externo(request.user):
        raise PermissionDenied("Para confirmar el depósito entre con su cuenta del portal (o acúdalo en la Delegación).")
    exp = cuentas.expedientes_de(request.user).filter(folio=folio).first()
    if exp is None:
        raise Http404("No existe el expediente o no es suyo.")
    pago = Pago.objects.filter(pk=pk, solicitud__expediente=exp).select_related("solicitud").first()
    if pago is None:
        raise Http404("No existe el depósito en este expediente.")
    destino = reverse("portal:expediente", args=[folio]) + f"#deposito-m{pago.ministracion}"
    form = ConfirmarRecepcionForm(request.POST, request.FILES, prefix=_prefijo_deposito(pago))
    if not form.is_valid():
        for campo, errores in form.errors.items():
            messages.error(request, f"{form.fields[campo].label}: {' '.join(errores)}")
        return redirect(destino)
    d = form.cleaned_data
    try:
        with transaction.atomic():
            # Un segundo envío (doble clic u otra pestaña) espera al primero y encuentra la recepción ya confirmada.
            Pago.objects.select_for_update().filter(pk=pago.pk).first()
            actual = Pago.objects.select_related("acuse_recepcion").get(pk=pago.pk)
            if actual.recepcion_estado not in CONFIRMABLES:
                raise ValidationError(
                    "La recepción de este depósito ya fue verificada." if actual.recepcion_estado == "verificado"
                    else "La recepción de este depósito ya está confirmada; la Delegación la está verificando.")
            actual = servicio_pagos.confirmar_recepcion_pago(
                request.user, actual, archivo=d.get("archivo"), fecha_recepcion=d.get("fecha_recepcion"),
                observaciones=d.get("observaciones", ""), medio="portal")
    except (ValidationError, PermissionDenied) as e:
        for m in mensajes_error(e):
            messages.error(request, m)
    else:
        acuse = actual.acuse_recepcion.acuse if actual.acuse_recepcion else None
        messages.success(request, f"Recepción del depósito de la ministración {actual.ministracion} confirmada"
                                  + (f", con el acuse {acuse.folio}." if acuse else "."))
    return redirect(destino)


def archivo(request, folio, pk):
    exp = _expediente_permitido(request, folio)
    c = exp.comprobaciones.filter(pk=pk).first()
    if c is None or not c.archivo:
        raise Http404("No existe el documento.")
    return responder_archivo(request, c.archivo)


def _periodos_para_envio(exp, cal_obl=None):
    """Meses que se pueden enviar desde el portal: los iniciados del contrato, sin los ya revisados y aceptados (U22).
    El servidor sigue validando el periodo al registrar el envío."""
    cal_obl = obligaciones.calendario_obligaciones(exp) if cal_obl is None else cal_obl
    cerrados = {f["clave"] for f in cal_obl if f["estado"] == "entregado" and not f["puede_capturar"]}
    # HU-4.3 (PEG): un mes cuya evaluación ya se envió al CASPEG tampoco se ofrece; el servidor lo rechazaría.
    cerrados |= set(exp.evaluaciones_periodo.filter(envio__isnull=False).values_list("periodo", flat=True))
    return [p for p in comprobaciones.periodos_disponibles(exp) if p["clave"] not in cerrados]


def _ultimas_versiones(lista):
    """El envío vigente de cada documento (tipo y periodo): el más reciente. Los anteriores quedan en el historial."""
    vistos, vigentes = set(), []
    for c in sorted(lista, key=lambda c: (c.enviada_en, c.pk), reverse=True):
        if (c.tipo, c.periodo) not in vistos:
            vistos.add((c.tipo, c.periodo))
            vigentes.append(c)
    return vigentes


def _pendientes(exp, cal_obl, cfg_obl, envios, tipos, puede):
    """«Lo que le toca» (U22, PX-10): una entrada por obligación abierta, con su fecha y las dos formas de cumplirla.
    Si no hay nada, ``proximo`` dice cuándo se espera lo siguiente."""
    nombres = {t["clave"]: t["nombre"] for t in tipos}
    pendientes, proximo = [], None
    tipo_obl = (cfg_obl or {}).get("tipo", "")
    mensual = (cfg_obl or {}).get("periodicidad") == "mensual"
    for f in cal_obl:
        if f["estado"] == "proximo":
            proximo = proximo or f
            continue
        if not f["puede_capturar"] or f["estado"] == "entregado":
            continue
        periodo = f["clave"] if mensual else ""
        pendientes.append({
            "clave": f"{tipo_obl}:{periodo}", "estado": f["estado"], "color": f["color"], "fecha_limite": f["fecha_limite"],
            "texto": ("Corregir " if f["estado"] == "devuelto" else "Entregar ") + (
                f"el reporte de {f['nombre'].lower()}" if mensual else f["nombre"]),
            "observaciones": f["observaciones"] if f["estado"] == "devuelto" else "",
            "tipo": tipo_obl, "periodo": periodo, "llenar": mensual and puede,
            "adjuntar": puede and tipo_obl in nombres,
            # U22.b: el reporte periódico se llena o se adjunta en su propio formulario; lo demás, en el general.
            "formulario": "reporte" if mensual else "envio",
        })
    # Otros envíos devueltos (acuse del depósito, evidencias…): corregir el mismo documento.
    for c in envios:
        if c.revision_resultado == "devuelto" and c.tipo != tipo_obl:
            pendientes.append({
                "clave": f"{c.tipo}:{c.periodo}", "estado": "devuelto", "color": "warning", "fecha_limite": None,
                "texto": f"Corregir {nombres.get(c.tipo, c.nombre)}" + (f" ({c.periodo})" if c.periodo else ""),
                "observaciones": c.revision_observaciones, "tipo": c.tipo, "periodo": c.periodo, "llenar": False,
                "adjuntar": puede and c.tipo in nombres, "formulario": "envio",
            })
    orden = {"devuelto": 0, "vencido": 1, "por_entregar": 2}
    pendientes.sort(key=lambda p: (orden.get(p["estado"], 3), p["fecha_limite"] or date.max))
    return pendientes, proximo


def seccion_portal(request, exp, con_cuenta):
    """Sección «Mis envíos» y obligaciones periódicas de la pantalla del expediente en el portal. Además entrega al
    portal lo que la persona tiene pendiente y qué plazos ya se cumplieron con estos envíos (U22)."""
    tipos = comprobaciones.tipos_de_envio(exp)
    if not tipos:
        return None
    puede, motivo = comprobaciones.puede_enviar(exp)
    cal_obl = obligaciones.calendario_obligaciones(exp)
    cfg_obl = obligaciones.config_obligacion(exp)
    todos = list(exp.comprobaciones.select_related("acuse"))
    depositos, ligados = _depositos(exp, con_cuenta, todos)
    # C1.1: los acuses de depósito ligados a un pago se ven una sola vez, en su ministración, no en «Mis envíos».
    todos = [c for c in todos if c.pk not in ligados]
    vigentes = _ultimas_versiones(todos)
    if cal_obl and reportes.config(exp):
        acuses = {c.pk: c.acuse for c in vigentes}
        for fila in cal_obl:
            fila["ministracion"] = reportes.ministracion_de_periodo(exp, fila["clave"])
            if fila["envio"]:
                fila["acuse_reporte"] = acuses.get(fila["envio"].pk)
    pendientes, proximo = _pendientes(exp, cal_obl, cfg_obl, vigentes, tipos, con_cuenta and puede)
    if depositos:
        orden = {"devuelto": 0, "vencido": 1, "por_entregar": 2}
        pendientes = sorted(pendientes + _pendientes_deposito(depositos, con_cuenta),
                            key=lambda p: (orden.get(p["estado"], 3), p["fecha_limite"] or date.max))
    # El portal deja de mostrar el plazo general cuando el calendario lo desglosa o ya quedó cumplido.
    cerrados = set()
    if cfg_obl and cfg_obl.get("periodicidad") == "mensual":
        cerrados.add("reporte_mensual")
    elif cal_obl and all(f["estado"] == "entregado" and not f["puede_capturar"] for f in cal_obl):
        cerrados.add("entrega_comprobacion")
    # U22.b: un solo formulario por obligación. Con calendario mensual, el reporte se llena o se adjunta en el formulario
    # del calendario y el general queda para los demás documentos. El servidor sigue aceptando ambas vías.
    if cfg_obl and cfg_obl.get("periodicidad") == "mensual" and cal_obl:
        generales = [t for t in tipos if t["clave"] != cfg_obl.get("tipo")]
    else:
        generales = tipos
    inicial = {}
    if request.GET.get("tipo") in {t["clave"] for t in generales}:
        inicial = {"tipo": request.GET["tipo"], "periodo": request.GET.get("periodo", "")}
    return {"plantilla": "ejecucion/comprobaciones/_portal.html", "pendientes": pendientes, "proximo": proximo,
            "plazos_cerrados": cerrados, "contexto": {
        "comprobaciones": vigentes, "versiones_anteriores": [c for c in todos if c not in vigentes],
        "tipos_envio": generales,
        "tipos_envio_js": {t["clave"]: {"periodo": bool(t.get("pide_periodo")), "fecha_hecho": t.get("fecha_hecho") or ""}
                           for t in generales},
        "puede_enviar": con_cuenta and puede, "motivo_sin_envio": motivo, "con_cuenta": con_cuenta,
        "form_envio": EnvioForm(initial=inicial, tipos=generales, periodos=_periodos_para_envio(exp, cal_obl))
        if con_cuenta and puede and generales else None,
        "reporte_aparte": generales is not tipos,
        "obligacion_cfg": cfg_obl,
        "calendario_obligaciones": cal_obl,
        "periodos_capturables": [f for f in cal_obl if f["puede_capturar"]],
        "periodo_elegido": request.GET.get("periodo", ""),
        "actividades_peg": obligaciones.actividades_peg() if (cfg_obl and cfg_obl.get("periodicidad") == "mensual") else [],
        "depositos": depositos,
    }}
