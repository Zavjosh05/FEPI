"""HU-4.1 · Envío de comprobaciones desde el portal de personas beneficiarias (mismo servicio que la ventanilla).
Las rutas cuelgan de ``/portal/envios/`` para que ``SoloPortalMiddleware`` las deje pasar. Con la consulta sin cuenta
(folio + código) se ven los envíos y sus acuses, pero no se envía: el acuse lleva el nombre de quien envía."""
import calendar
import hashlib
import os
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from nucleo import archivos, montos, plazos
from nucleo.models import Documento, Evento, TipoDocumento
from nucleo.trazabilidad import registra_usuario
from pagos import pagos as pagos_servicio
from pagos.models import Pago
from portal import cuentas
from portal.views import _expediente_permitido

from .. import comprobaciones, obligaciones, reportes
from ..formularios.comprobaciones import EnvioForm
from ..models import Comprobacion, MedioEnvio, ResultadoRevision
from .comun import mensajes_error, responder_archivo

_MESES_ES = (
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)


def _sesion_expediente(request, folio, mensaje_permiso):
    """Valida que la sesión externa activa sea dueña del expediente ``folio``."""
    if not cuentas.es_externo(request.user):
        raise PermissionDenied(mensaje_permiso)
    exp = cuentas.expedientes_de(request.user).filter(folio=folio).first()
    if exp is None:
        raise Http404("No existe el expediente o no es suyo.")
    return exp


def _piloto_o_vigencia_pruebas():
    """True cuando está activo PILOTO_SIN_FECHAS o vigencia_pruebas_activa (permite recorrer los 12 meses de PEG)."""
    if reportes.piloto_sin_fechas():
        return True
    fn = getattr(plazos, "vigencia_pruebas_activa", None)
    if callable(fn):
        return bool(fn())
    fijo = getattr(settings, "VIGENCIA_PRUEBAS", None)
    if fijo is not None:
        return bool(fijo)
    return os.environ.get("VIGENCIA_PRUEBAS", "0") == "1"


def _periodos_ejercicio(exp):
    """Los 12 periodos mensuales del ejercicio (desde ``ejercicio.datos['periodos_reportes']``)."""
    crudos = [p for p in (exp.ejercicio.datos or {}).get("periodos_reportes", []) if isinstance(p, dict) and p.get("clave")]
    if crudos:
        return crudos
    anio = exp.ejercicio.anio
    salida = []
    for mes in range(1, 13):
        ultimo = calendar.monthrange(anio, mes)[1]
        salida.append({
            "clave": f"{anio}-{mes:02d}",
            "nombre": f"{_MESES_ES[mes - 1]} {anio}",
            "inicio": f"{anio}-{mes:02d}-01",
            "fin": f"{anio}-{mes:02d}-{ultimo:02d}",
        })
    return salida


@registra_usuario
def _capturar_reporte_peg_piloto(
    usuario,
    exp,
    periodo_dict,
    *,
    actividades=(),
    resumen="",
    lugares="",
    fechas_actividades="",
    archivo=None,
    fotos=(),
):
    """Adaptador local en modo piloto/pruebas cuando ``obligaciones.calendario_obligaciones`` aún recorta meses previos
    a la firma del contrato: permite capturar cualquiera de los 12 meses del ejercicio con las mismas validaciones."""
    puede, motivo_no = comprobaciones.puede_enviar(exp)
    if not puede:
        raise ValidationError(motivo_no)
    clave = periodo_dict["clave"]
    cerrada = comprobaciones.evaluacion_enviada(exp, clave)
    if cerrada is not None:
        raise ValidationError(comprobaciones.mensaje_periodo_cerrado(cerrada))

    previo = (
        exp.comprobaciones.filter(tipo="reporte_mensual", periodo=clave)
        .order_by("-enviada_en", "-id")
        .first()
    )
    if previo is not None and previo.revision_resultado and previo.revision_resultado != ResultadoRevision.DEVUELTO:
        raise ValidationError("Este periodo ya fue revisado y aprobado; no puede modificarse.")

    resumen = (resumen or "").strip()
    lugares = (lugares or "").strip()
    fechas_actividades = (fechas_actividades or "").strip()
    if not resumen and archivo is None:
        raise ValidationError("Escriba el resumen de actividades realizadas o adjunte el reporte firmado.")

    catalogo_act = {a["clave"]: a["etiqueta"] for a in obligaciones.actividades_peg()}
    acts_claves = [a for a in (actividades or ()) if a in catalogo_act]
    acts_nombres = [catalogo_act[a] for a in acts_claves]

    fotos_validas = []
    for idx, f in enumerate(fotos or (), start=1):
        if f is None or not getattr(f, "name", ""):
            continue
        if getattr(f, "size", 0) > obligaciones.MAX_BYTES_FOTO:
            raise ValidationError(f"La foto #{idx} excede el límite de 5 MB.")
        archivos.exigir_formato(f, obligaciones.EXTENSIONES_FOTO, f"Foto del reporte #{idx}")
        fotos_validas.append(f)

    ahora = timezone.now()
    hoy = timezone.localtime(ahora).date()
    nombre_periodo = periodo_dict.get("nombre") or clave

    if archivo is not None and getattr(archivo, "name", ""):
        archivos.exigir_formato(archivo, comprobaciones.datos_ejecucion()["extensiones_archivo"], "El archivo del reporte")
        archivo.seek(0)
        pdf_bytes = archivo.read()
        nombre_arch = archivo.name.rsplit("/", 1)[-1]
    else:
        pdf_bytes = obligaciones._generar_pdf_reporte_estandar(
            exp, nombre_periodo, acts_nombres, resumen, lugares, fechas_actividades, usuario, ahora,
        )
        nombre_arch = f"reporte_{exp.folio}_{clave}.pdf"

    payload_datos = {
        "actividades": acts_claves,
        "actividades_etiquetas": acts_nombres,
        "resumen": resumen,
        "lugares": lugares,
        "fechas_actividades": fechas_actividades,
        "fotos_count": len(fotos_validas),
        "generado_desde_formulario": archivo is None,
    }
    tipo_envio = comprobaciones.tipo_de_envio(exp, "reporte_mensual")
    vence = obligaciones.fecha_limite_periodo(periodo_dict)
    en_plazo = hoy <= vence
    plazo_texto = f"Fecha límite operativa de entrega (supuesto R-18, D-105) · {vence:%d/%m/%Y}"
    cuenta = getattr(usuario, "cuenta_externa", None)
    persona = cuenta.persona.nombre if cuenta else exp.beneficiaria.nombre
    es_actualizacion = previo is not None and not previo.revision_resultado

    with transaction.atomic():
        if es_actualizacion:
            previo = Comprobacion.objects.select_for_update().get(pk=previo.pk)
            if previo.revision_resultado or previo.revisada_en:
                raise ValidationError("La Delegación ya lo revisó mientras usted lo editaba. Consulte el resultado.")
            anteriores = previo.versiones
            numero = len(anteriores) + 1
            previo.descripcion = resumen or previo.descripcion
            previo.datos = {**(previo.datos or {}), **payload_datos, "version": numero, "actualizada_en": ahora.isoformat()}
            previo.archivo.save(nombre_arch, ContentFile(pdf_bytes), save=False)
            previo.huella = hashlib.sha256(pdf_bytes).hexdigest()
            previo.vence = vence
            previo.en_plazo = en_plazo
            previo.plazo_texto = plazo_texto
            previo.acuse = comprobaciones.acuse_de_actualizacion(
                previo, exp, tipo_envio, usuario, True, nombre_periodo, anteriores[0], numero, ahora,
            )
            previo._change_reason = f"Reporte actualizado del periodo {nombre_periodo}"
            previo.save()
            comp = previo
            plazo = f", {comp.situacion_plazo}" if comp.en_plazo is not None else ""
            Evento.registrar(
                exp, None, "reporte_actualizado",
                f"Reporte de {nombre_periodo} actualizado (versión {numero}{plazo}).",
                acuse=comp.acuse, datos={"comprobacion": comp.pk, "periodo": clave, "version": numero},
            )
        else:
            comp = Comprobacion(
                expediente=exp,
                tipo="reporte_mensual",
                nombre=tipo_envio["nombre"][:200],
                fundamento=tipo_envio.get("fundamento", "")[:400],
                medio=MedioEnvio.PORTAL,
                enviada_en=ahora,
                enviada_por=usuario,
                persona_entrega=persona[:250],
                recibida_por=None,
                descripcion=resumen,
                periodo=clave,
                plazo_uso=tipo_envio.get("plazo") or "",
                estado_al_enviar=exp.estado.clave,
                vence=vence,
                en_plazo=en_plazo,
                plazo_texto=plazo_texto,
                huella=hashlib.sha256(pdf_bytes).hexdigest(),
                datos=payload_datos,
            )
            comp.archivo.save(f"reporte_mensual_{nombre_arch}", ContentFile(pdf_bytes), save=False)
            comp.save()
            if tipo_envio.get("hito"):
                plazos.registrar_hito(
                    exp, tipo_envio["hito"], usuario, ahora,
                    referencia=tipo_envio["nombre"][:90],
                    datos={"comprobacion": comp.pk, "periodo": clave, "medio": MedioEnvio.PORTAL},
                )
            comp.acuse = comprobaciones._acuse(comp, exp, tipo_envio, usuario, True, persona, nombre_periodo)
            comp.save(update_fields=["acuse"])
            Evento.registrar(
                exp, usuario, "comprobacion",
                f"{tipo_envio['nombre']} enviado desde el portal el {comprobaciones._fmt(ahora)} ({comp.situacion_plazo}).",
                acuse=comp.acuse, datos={"comprobacion": comp.pk, "tipo": "reporte_mensual", "medio": MedioEnvio.PORTAL},
            )

        for idx, f in enumerate(fotos_validas, start=1):
            f.seek(0)
            Documento.objects.create(
                expediente=exp,
                tipo=TipoDocumento.REPORTE,
                nombre=f"Foto reporte {nombre_periodo} ({idx}) · {f.name}",
                archivo=f,
                registrado_por=usuario,
                unidad=exp.delegacion,
                datos={"comprobacion_id": comp.pk, "periodo": clave},
            )
    return comp


def _periodo_de_pago_local(exp, pago):
    """Periodo asociado a un pago PEG cuando el modelo aún no tiene ``Pago.periodo``."""
    p_attr = getattr(pago, "periodo", "") or getattr(pago.solicitud, "periodo", "")
    if p_attr:
        return p_attr
    cubiertos = reportes.periodos_de_ministracion(exp, pago.solicitud.ministracion)
    if cubiertos:
        return cubiertos[-1]["clave"]
    periodos_ej = _periodos_ejercicio(exp)
    idx = pago.solicitud.ministracion - 1
    if 0 <= idx < len(periodos_ej):
        return periodos_ej[idx]["clave"]
    return ""


@require_POST
def capturar_reporte(request, folio):
    """HU-8.11: captura o actualiza un reporte periódico desde el portal de la persona beneficiaria."""
    exp = _sesion_expediente(request, folio, "Para capturar un reporte entre con su cuenta del portal.")
    periodo = (request.POST.get("periodo") or "").strip()
    actividades = request.POST.getlist("actividades")
    resumen = request.POST.get("resumen", "")
    lugares = request.POST.get("lugares", "")
    fechas_act = request.POST.get("fechas_actividades", "")
    archivo = request.FILES.get("archivo")
    fotos = request.FILES.getlist("fotos")
    try:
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
        except ValidationError as err_orig:
            texto_err = " ".join(mensajes_error(err_orig)).lower()
            p_dict = (
                next((p for p in _periodos_ejercicio(exp) if p["clave"] == periodo), None)
                if exp.programa.clave == "PEG" and _piloto_o_vigencia_pruebas()
                else None
            )
            if p_dict is not None and "calendario de obligaciones" in texto_err:
                comp = _capturar_reporte_peg_piloto(
                    request.user,
                    exp,
                    p_dict,
                    actividades=actividades,
                    resumen=resumen,
                    lugares=lugares,
                    fechas_actividades=fechas_act,
                    archivo=archivo,
                    fotos=fotos,
                )
            else:
                raise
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
    exp = _sesion_expediente(
        request, folio, "Para enviar entre con su cuenta del portal (o entréguelo en la Delegación).",
    )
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


@require_POST
def confirmar_pago(request, folio, pago_id):
    """Confirma la recepción de un pago enviado y sube el acuse de recibo del depósito desde el portal."""
    exp = _sesion_expediente(request, folio, "Para confirmar la recepción de un pago entre con su cuenta del portal.")
    pago = Pago.objects.select_related("solicitud__expediente").filter(
        pk=pago_id, solicitud__expediente=exp,
    ).first()
    if pago is None:
        raise Http404("No existe el pago o no pertenece a este expediente.")
    if not pago.es_pago_directo:
        messages.error(request, "Este pago todavía no ha sido enviado por Administración y Finanzas.")
        return redirect("portal:expediente", folio)

    archivo = request.FILES.get("archivo")
    observaciones = (request.POST.get("observaciones") or "").strip()
    fecha_raw = (request.POST.get("fecha_recepcion") or "").strip()
    periodo = (request.POST.get("periodo") or "").strip() or getattr(pago, "periodo", "") or ""

    if archivo is None or not getattr(archivo, "name", ""):
        messages.error(request, "Adjunte el acuse de recibo del depósito en formato PDF, JPG o PNG.")
        return redirect("portal:expediente", folio)

    try:
        archivos.exigir_formato(
            archivo, tuple(comprobaciones.datos_ejecucion()["extensiones_archivo"]), "El acuse de depósito",
        )
        archivo.seek(0)
        fecha_recepcion = None
        if fecha_raw:
            try:
                fecha_recepcion = date.fromisoformat(fecha_raw)
            except ValueError:
                raise ValidationError("La fecha de recepción no tiene un formato válido.")

        fn_confirmar = getattr(pagos_servicio, "confirmar_recepcion_pago", None)
        folio_acuse = ""
        if callable(fn_confirmar):
            resultado = fn_confirmar(
                request.user,
                pago,
                archivo=archivo,
                fecha_recepcion=fecha_recepcion,
                observaciones=observaciones,
                medio="portal",
            )
            if resultado is not None:
                if hasattr(resultado, "tipo") and getattr(resultado, "acuse", None) is not None:
                    folio_acuse = resultado.acuse.folio
                elif getattr(resultado, "acuse_recepcion", None) is not None and getattr(resultado.acuse_recepcion, "acuse", None) is not None:
                    folio_acuse = resultado.acuse_recepcion.acuse.folio
            if not folio_acuse:
                pago.refresh_from_db()
                ac_rec = getattr(pago, "acuse_recepcion", None)
                if ac_rec is not None and getattr(ac_rec, "acuse", None) is not None:
                    folio_acuse = ac_rec.acuse.folio
        else:
            previo = _buscar_acuse_deposito_pago(exp, pago)
            if previo is not None and previo.revision_resultado != ResultadoRevision.DEVUELTO:
                raise ValidationError("La recepción de este pago ya fue confirmada.")
            fecha_deposito = fecha_recepcion or pago.fecha_pago or timezone.localdate()
            periodo_pago = periodo or _periodo_de_pago_local(exp, pago)
            descripcion = (
                f"Confirmación de recepción del pago (ministración {pago.solicitud.ministracion}, "
                f"ref. {pago.referencia})."
                + (f" {observaciones}" if observaciones else "")
            )
            comp = comprobaciones.registrar_envio(
                request.user,
                exp,
                "acuse_deposito",
                archivo=archivo,
                descripcion=descripcion,
                fecha_hecho=fecha_deposito,
            )
            comp.datos = {
                **(comp.datos or {}),
                "pago_id": pago.pk,
                "solicitud_id": pago.solicitud_id,
                "ministracion": pago.solicitud.ministracion,
                "periodo": periodo_pago,
                "referencia": pago.referencia,
                "observaciones_recepcion": observaciones,
            }
            comp.save(update_fields=["datos"])
            folio_acuse = comp.acuse.folio if comp.acuse else ""
    except (ValidationError, PermissionDenied) as e:
        for m in mensajes_error(e):
            messages.error(request, m)
    else:
        messages.success(
            request,
            f"Recepción del pago confirmada (ministración {pago.solicitud.ministracion})."
            + (f" Acuse {folio_acuse}." if folio_acuse else ""),
        )
    return redirect("portal:expediente", folio)


def archivo(request, folio, pk):
    exp = _expediente_permitido(request, folio)
    c = exp.comprobaciones.filter(pk=pk).first()
    if c is None or not c.archivo:
        raise Http404("No existe el documento.")
    return responder_archivo(request, c.archivo)


def _buscar_acuse_deposito_pago(exp, pago, acuses_deposito=None, periodo=""):
    """Encuentra el ``Comprobacion(tipo='acuse_deposito')`` más reciente vinculado a ``pago``."""
    directo = getattr(pago, "acuse_recepcion", None)
    if directo is not None:
        return directo
    lista = (
        acuses_deposito
        if acuses_deposito is not None
        else list(exp.comprobaciones.filter(tipo="acuse_deposito").select_related("acuse").order_by("-enviada_en", "-pk"))
    )
    for c in lista:
        if (c.datos or {}).get("pago_id") == pago.pk:
            return c
    for c in lista:
        d = c.datos or {}
        if not d.get("pago_id") and d.get("ministracion") == pago.solicitud.ministracion:
            return c
    if periodo:
        for c in lista:
            d = c.datos or {}
            if not d.get("pago_id") and d.get("periodo") == periodo:
                return c
    return None


def _enriquecer_fila_peg(fila, periodos_map):
    """Agrega etiquetas y clases de presentación uniformes para el tablero de 12 meses."""
    row = dict(fila)
    clave = row.get("periodo", "")
    p_dict = periodos_map.get(clave)
    if "fecha_limite" not in row and p_dict is not None:
        row["fecha_limite"] = obligaciones.fecha_limite_periodo(p_dict)
    reporte = row.get("reporte")
    if row.get("acuse_reporte") is None and reporte is not None:
        row["acuse_reporte"] = getattr(reporte, "acuse", None)
    evaluacion = row.get("evaluacion")
    row.setdefault("bloqueado_caspeg", bool(evaluacion and getattr(evaluacion, "envio_id", None)))

    rev_raw = row.get("revision_reporte")
    if hasattr(rev_raw, "revision_resultado"):
        rev_estado = rev_raw.revision_resultado or ""
    else:
        rev_estado = str(rev_raw or "")
    row["revision_estado"] = rev_estado

    validado = row.get("validado_caspeg")
    row["acuerdo_caspeg_numero"] = getattr(validado, "numero", "") if validado else ""

    if validado:
        if evaluacion is not None and getattr(evaluacion, "resultado", "") not in ("", "cumple"):
            row["eval_etiqueta"], row["eval_color"] = "No cumple", "danger"
        else:
            row["eval_etiqueta"], row["eval_color"] = "Validado CASPEG", "success"
    elif evaluacion is not None:
        res_ev = getattr(evaluacion, "resultado", "")
        if res_ev == "no_cumple":
            row["eval_etiqueta"], row["eval_color"] = "No cumple", "danger"
        elif res_ev == "no_entrego":
            row["eval_etiqueta"], row["eval_color"] = "No entregó", "danger"
        elif row["bloqueado_caspeg"]:
            row["eval_etiqueta"], row["eval_color"] = "Evaluado DPF (en CASPEG)", "primary"
        else:
            row["eval_etiqueta"], row["eval_color"] = "Evaluado DPF", "info"
    elif rev_estado == ResultadoRevision.DEVUELTO:
        row["eval_etiqueta"], row["eval_color"] = "Devuelto Delegación", "warning"
    elif rev_estado:
        row["eval_etiqueta"], row["eval_color"] = "Revisado Delegación", "info"
    elif reporte is not None:
        row["eval_etiqueta"], row["eval_color"] = "En revisión Delegación", "secondary"
    else:
        row["eval_etiqueta"], row["eval_color"] = "Pendiente", "light text-dark border"

    estado_rec = row.get("recepcion_estado") or ("enviado" if row.get("enviado") else "pendiente_envio")
    row["recepcion_estado"] = estado_rec
    etiquetas_rec = {
        "pendiente_envio": ("Sin envío", "light text-dark border"),
        "enviado": ("Pendiente de confirmar recepción", "warning"),
        "recibido_por_verificar": ("Confirmado", "info"),
        "verificado": ("Verificado", "success"),
        "observado": ("Observado", "danger"),
    }
    row["recepcion_etiqueta"], row["recepcion_color"] = etiquetas_rec.get(
        estado_rec, ("Pendiente de confirmar recepción", "warning"),
    )

    ac_rec = row.get("acuse_recepcion")
    row["acuse_recepcion_folio"] = ""
    row["acuse_recepcion_comp_pk"] = None
    row["acuse_recepcion_obs"] = ""
    if ac_rec is not None:
        if hasattr(ac_rec, "acuse"):
            row["acuse_recepcion_folio"] = ac_rec.acuse.folio if ac_rec.acuse else ""
            row["acuse_recepcion_comp_pk"] = ac_rec.pk if getattr(ac_rec, "archivo", None) else None
            row["acuse_recepcion_obs"] = getattr(ac_rec, "revision_observaciones", "") or ""
        elif hasattr(ac_rec, "folio"):
            row["acuse_recepcion_folio"] = ac_rec.folio
    return row


def _resumen_mensual_peg(exp, cal_obl=None, todos_envios=None):
    """Construye los 12 meses de PEG usando ``pagos.pagos.resumen_mensual_peg`` si está disponible, o un adaptador
    local con exactamente el mismo contrato de diccionario por mes."""
    if exp.programa.clave != "PEG":
        return []
    periodos_ej = _periodos_ejercicio(exp)
    periodos_map = {p["clave"]: p for p in periodos_ej}

    fn = getattr(pagos_servicio, "resumen_mensual_peg", None)
    if callable(fn):
        return [_enriquecer_fila_peg(f, periodos_map) for f in fn(exp)]

    from dictamen.models import Acuerdo

    hoy = timezone.localdate()
    piloto = _piloto_o_vigencia_pruebas()
    contrato = getattr(exp, "contrato", None)
    firmado = bool(contrato and contrato.firmado)
    cal = obligaciones.calendario_obligaciones(exp, hoy=hoy) if cal_obl is None else cal_obl
    cal_map = {f["clave"]: f for f in cal}

    envios = list(todos_envios) if todos_envios is not None else list(exp.comprobaciones.select_related("acuse"))
    envios_ordenados = sorted(envios, key=lambda c: (c.enviada_en, c.pk), reverse=True)
    reportes_por_periodo = {}
    acuses_deposito = []
    for c in envios_ordenados:
        if c.tipo == "reporte_mensual" and c.periodo and c.periodo not in reportes_por_periodo:
            reportes_por_periodo[c.periodo] = c
        elif c.tipo == "acuse_deposito":
            acuses_deposito.append(c)

    evals_por_periodo = {
        e.periodo: e
        for e in exp.evaluaciones_periodo.select_related("envio__acuse", "comprobacion")
    }
    acuerdos_por_periodo = {}
    for ac in Acuerdo.objects.filter(tipo="validacion_reportes", expedientes=exp).order_by("registrado", "pk"):
        acuerdos_por_periodo.setdefault(ac.periodo, []).append(ac)

    solicitudes_list = list(
        exp.solicitudes_pago.select_related("pago__acuse", "acuse_envio").order_by("ministracion"),
    )
    sol_por_periodo = {}
    claves_orden = [p["clave"] for p in periodos_ej]
    for sol in solicitudes_list:
        pago_obj = getattr(sol, "pago", None)
        clave_obj = getattr(pago_obj, "periodo", "") or getattr(sol, "periodo", "")
        if not clave_obj:
            cubiertos = reportes.periodos_de_ministracion(exp, sol.ministracion)
            if cubiertos:
                clave_obj = cubiertos[-1]["clave"]
        if not clave_obj and 1 <= sol.ministracion <= len(claves_orden):
            clave_obj = claves_orden[sol.ministracion - 1]
        if clave_obj in sol_por_periodo:
            clave_obj = next((cl for cl in claves_orden if cl not in sol_por_periodo), "")
        if clave_obj:
            sol_por_periodo[clave_obj] = sol

    filas = []
    for numero, p_dict in enumerate(periodos_ej, start=1):
        clave = p_dict["clave"]
        etiqueta = p_dict.get("nombre") or clave
        reporte = reportes_por_periodo.get(clave)
        acuse_reporte = reporte.acuse if reporte is not None else None
        revision_reporte = reporte.revision_resultado if reporte is not None else ""
        ev = evals_por_periodo.get(clave)
        bloqueado_caspeg = bool(ev and ev.envio_id)
        validado = None
        if ev is not None and ev.envio_id is not None:
            for ac in acuerdos_por_periodo.get(clave, ()):
                if ac.registrado >= ev.envio.enviado_en:
                    validado = ac
                    break

        sol = sol_por_periodo.get(clave)
        pago = getattr(sol, "pago", None) if sol is not None else None
        enviado = bool(pago and pago.es_pago_directo)
        acuse_rec = _buscar_acuse_deposito_pago(exp, pago, acuses_deposito, periodo=clave) if pago is not None else None

        if not enviado:
            recepcion_estado = "pendiente_envio"
            puede_confirmar = False
        elif hasattr(pago, "recepcion_estado") and pago.recepcion_estado:
            recepcion_estado = pago.recepcion_estado
            puede_confirmar = recepcion_estado in ("enviado", "observado")
        elif acuse_rec is None:
            recepcion_estado = "enviado"
            puede_confirmar = True
        elif acuse_rec.revision_resultado == ResultadoRevision.DEVUELTO:
            recepcion_estado = "observado"
            puede_confirmar = True
        elif acuse_rec.revision_resultado in (ResultadoRevision.REVISADO, ResultadoRevision.CON_OBSERVACIONES) or acuse_rec.revisada_en:
            recepcion_estado = "verificado"
            puede_confirmar = False
        else:
            recepcion_estado = "recibido_por_verificar"
            puede_confirmar = False

        if not firmado or bloqueado_caspeg:
            puede_subir = False
        elif clave in cal_map:
            puede_subir = bool(cal_map[clave]["puede_capturar"])
        elif piloto:
            puede_subir = not (reporte is not None and revision_reporte and revision_reporte != ResultadoRevision.DEVUELTO)
        else:
            puede_subir = False

        filas.append(_enriquecer_fila_peg({
            "numero": numero,
            "periodo": clave,
            "etiqueta": etiqueta,
            "reporte": reporte,
            "acuse_reporte": acuse_reporte,
            "revision_reporte": revision_reporte,
            "evaluacion": ev,
            "validado_caspeg": validado,
            "solicitud_pago": sol,
            "pago": pago,
            "enviado": enviado,
            "recepcion_estado": recepcion_estado,
            "acuse_recepcion": acuse_rec,
            "puede_subir_reporte": puede_subir,
            "puede_confirmar_recepcion": puede_confirmar,
            "bloqueado_caspeg": bloqueado_caspeg,
            "fecha_limite": obligaciones.fecha_limite_periodo(p_dict),
        }, periodos_map))
    return filas


def _totales_peg(filas, monto=None):
    """Totales del tablero de 12 meses y de avance de pagos del Guardabosques."""
    total_meses = len(filas) or 12
    reportes_n = sum(1 for f in filas if f.get("reporte") is not None)
    acuses_n = sum(1 for f in filas if f.get("acuse_reporte") is not None)
    pagos_enviados = sum(1 for f in filas if f.get("enviado"))
    recepciones_confirmadas = sum(
        1 for f in filas if f.get("recepcion_estado") in ("recibido_por_verificar", "verificado")
    )
    recepciones_verificadas = sum(
        1 for f in filas if f.get("recepcion_estado") == "verificado"
    )
    pendientes_confirmar = sum(
        1 for f in filas if f.get("enviado") and f.get("puede_confirmar_recepcion")
    )
    monto_enviado = sum(
        (f["pago"].importe for f in filas if f.get("enviado") and f.get("pago") is not None),
        Decimal("0.00"),
    )
    total_ministraciones = (
        len(monto.ministraciones) if monto and getattr(monto, "ministraciones", None) else total_meses
    )
    return {
        "total_meses": total_meses,
        "total_ministraciones": total_ministraciones,
        "reportes": reportes_n,
        "acuses_reporte": acuses_n,
        "pagos_enviados": pagos_enviados,
        "recepciones_confirmadas": recepciones_confirmadas,
        "recepciones_verificadas": recepciones_verificadas,
        "pendientes_confirmar": pendientes_confirmar,
        "monto_enviado": monto_enviado,
    }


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


def _pendientes(exp, cal_obl, cfg_obl, envios, tipos, puede, peg_resumen=None):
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

    # PEG: pagos enviados pendientes de confirmar recepción por el Guardabosques.
    acuses_en_tablero = set()
    for fila in (peg_resumen or ()):
        pago = fila.get("pago")
        if not (fila.get("enviado") and pago is not None and fila.get("puede_confirmar_recepcion")):
            continue
        ac_rec = fila.get("acuse_recepcion")
        if ac_rec is not None and hasattr(ac_rec, "pk"):
            acuses_en_tablero.add(ac_rec.pk)
        es_obs = fila.get("recepcion_estado") == "observado"
        mes_ref = f"{fila['etiqueta']} (ministración {pago.solicitud.ministracion})"
        pendientes.append({
            "clave": f"confirmar_pago:{pago.pk}",
            "estado": "devuelto" if es_obs else "pendiente_recepcion",
            "color": "warning" if es_obs else "primary",
            "fecha_limite": None,
            "texto": (
                f"Pago de {mes_ref} observado: corrija y suba su acuse de depósito"
                if es_obs
                else f"Pago de {mes_ref} enviado: confirme recepción y suba su acuse de depósito"
            ),
            "observaciones": fila.get("acuse_recepcion_obs", "") if es_obs else "",
            "tipo": "acuse_deposito",
            "periodo": fila.get("periodo", ""),
            "llenar": False,
            "adjuntar": False,
            "formulario": "pago",
            "enlace_url": "#peg-tablero-12-meses" if puede else "",
            "enlace_texto": "Confirmar recepción",
            "enlace_prueba": "ir-confirmar-pago",
        })

    # Otros envíos devueltos (acuse del depósito sin pago ligado, evidencias…): corregir el mismo documento.
    for c in envios:
        if c.revision_resultado == "devuelto" and c.tipo != tipo_obl and c.pk not in acuses_en_tablero:
            pendientes.append({
                "clave": f"{c.tipo}:{c.periodo}", "estado": "devuelto", "color": "warning", "fecha_limite": None,
                "texto": f"Corregir {nombres.get(c.tipo, c.nombre)}" + (f" ({c.periodo})" if c.periodo else ""),
                "observaciones": c.revision_observaciones, "tipo": c.tipo, "periodo": c.periodo, "llenar": False,
                "adjuntar": puede and c.tipo in nombres, "formulario": "envio",
            })
    orden = {"devuelto": 0, "vencido": 1, "pendiente_recepcion": 2, "por_entregar": 3}
    pendientes.sort(key=lambda p: (orden.get(p["estado"], 4), p["fecha_limite"] or date.max))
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
    vigentes = _ultimas_versiones(todos)
    if cal_obl and reportes.config(exp):
        acuses = {c.pk: c.acuse for c in vigentes}
        for fila in cal_obl:
            fila["ministracion"] = reportes.ministracion_de_periodo(exp, fila["clave"])
            if fila["envio"]:
                fila["acuse_reporte"] = acuses.get(fila["envio"].pk)
    es_peg = exp.programa.clave == "PEG"
    peg_resumen = _resumen_mensual_peg(exp, cal_obl=cal_obl, todos_envios=todos) if es_peg else []
    peg_totales = _totales_peg(peg_resumen, monto=montos.monto_si_aprobado(exp)) if es_peg else None
    pendientes, proximo = _pendientes(exp, cal_obl, cfg_obl, vigentes, tipos, con_cuenta and puede, peg_resumen=peg_resumen)
    # El portal deja de mostrar el plazo general cuando el calendario lo desglosa o ya quedó cumplido.
    cerrados = set()
    if cfg_obl and cfg_obl.get("periodicidad") == "mensual":
        cerrados.add("reporte_mensual")
    elif cal_obl and all(f["estado"] == "entregado" and not f["puede_capturar"] for f in cal_obl):
        cerrados.add("entrega_comprobacion")
    # U22.b: un solo formulario por obligación. Con calendario mensual, el reporte se llena o se adjunta en el formulario
    # del calendario y el general queda para los demás documentos. El servidor sigue aceptando ambas vías.
    if cfg_obl and cfg_obl.get("periodicidad") == "mensual" and (cal_obl or peg_resumen):
        generales = [t for t in tipos if t["clave"] != cfg_obl.get("tipo")]
    else:
        generales = tipos
    inicial = {}
    if request.GET.get("tipo") in {t["clave"] for t in generales}:
        inicial = {"tipo": request.GET["tipo"], "periodo": request.GET.get("periodo", "")}

    periodos_capturables = [f for f in cal_obl if f["puede_capturar"]]
    if es_peg and peg_resumen:
        cal_por_clave = {f["clave"]: f for f in cal_obl}
        capturables_peg = []
        for fila in peg_resumen:
            if not fila.get("puede_subir_reporte"):
                continue
            clave = fila["periodo"]
            if clave in cal_por_clave:
                capturables_peg.append(cal_por_clave[clave])
            else:
                etiqueta_est = (
                    "Devuelto para corregir"
                    if fila.get("revision_estado") == ResultadoRevision.DEVUELTO
                    else "Entregado (en revisión)"
                    if fila.get("reporte") is not None
                    else "Disponible"
                )
                capturables_peg.append({
                    "clave": clave,
                    "nombre": fila["etiqueta"],
                    "etiqueta": etiqueta_est,
                    "puede_capturar": True,
                })
        periodos_capturables = capturables_peg

    return {
        "plantilla": "ejecucion/comprobaciones/_portal.html",
        "pendientes": pendientes,
        "proximo": proximo,
        "plazos_cerrados": cerrados,
        "resumen_pagos_peg": peg_totales,
        "contexto": {
            "comprobaciones": vigentes,
            "versiones_anteriores": [c for c in todos if c not in vigentes],
            "tipos_envio": generales,
            "tipos_envio_js": {
                t["clave"]: {"periodo": bool(t.get("pide_periodo")), "fecha_hecho": t.get("fecha_hecho") or ""}
                for t in generales
            },
            "puede_enviar": con_cuenta and puede,
            "motivo_sin_envio": motivo,
            "con_cuenta": con_cuenta,
            "form_envio": EnvioForm(initial=inicial, tipos=generales, periodos=_periodos_para_envio(exp, cal_obl))
            if con_cuenta and puede and generales else None,
            "reporte_aparte": generales is not tipos,
            "obligacion_cfg": cfg_obl,
            "calendario_obligaciones": cal_obl,
            "periodos_capturables": periodos_capturables,
            "periodo_elegido": request.GET.get("periodo", ""),
            "actividades_peg": obligaciones.actividades_peg() if (cfg_obl and cfg_obl.get("periodicidad") == "mensual") else [],
            "es_peg": es_peg,
            "peg_resumen_mensual": peg_resumen,
            "peg_totales": peg_totales,
        },
    }
