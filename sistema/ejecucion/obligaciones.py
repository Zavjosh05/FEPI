"""HU-8.11 (Paso 28 · Punto 28 · I-3): motor genérico de obligaciones periódicas, captura/corrección
de reportes en el portal y tablero de monitoreo con semáforo y avisos automáticos.

Configurado por programa en ``sistema/datos/ejecucion.json → obligaciones_periodicas``.
Arranca con PEG (reportes mensuales con límite el quinto día hábil del mes siguiente) y los
informes finales de CC y PSAHEM; extensible a cualquier programa nuevo sin modificar código.
"""
import hashlib
from datetime import date

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone

from nucleo import acuses, archivos, dias_habiles, plazos
from nucleo.models import Documento, Evento, Expediente, TipoDocumento, TipoUnidad, expedientes_visibles
from nucleo.trazabilidad import registra_usuario
from portal import cuentas

from . import comprobaciones
from .models import Comprobacion, MedioEnvio, ResultadoRevision

EXTENSIONES_FOTO = (".jpg", ".jpeg", ".png")
MAX_BYTES_FOTO = 5 * 1024 * 1024


def datos_obligaciones():
    return comprobaciones.datos_ejecucion().get("obligaciones_periodicas") or {}


def actividades_peg():
    return datos_obligaciones().get("actividades_peg") or []


def config_obligacion(expediente):
    return (datos_obligaciones().get("programas") or {}).get(expediente.programa.clave)


def fecha_limite_periodo(periodo_dict, dias_habiles_siguiente=None):
    """Calendario mensual PEG (D-105). El último día hábil configurado aún admite entrega en plazo."""
    if dias_habiles_siguiente is None:
        cfg = datos_obligaciones()["programas"]["PEG"]
        dias_habiles_siguiente = cfg["dias_habiles_mes_siguiente"]
    fin_mes = date.fromisoformat(periodo_dict["fin"])
    return dias_habiles.sumar_dias_habiles(fin_mes, int(dias_habiles_siguiente))


def _estado_periodo_mensual(expediente, periodo_dict, cfg, hoy, cerradas=None):
    clave = periodo_dict["clave"]
    inicio = date.fromisoformat(periodo_dict["inicio"])
    limite = fecha_limite_periodo(periodo_dict)
    envio = (
        expediente.comprobaciones.filter(tipo=cfg["tipo"], periodo=clave)
        .order_by("-enviada_en", "-id")
        .first()
    )
    if envio is not None:
        rev = envio.revision_resultado or ""
        if rev == ResultadoRevision.DEVUELTO:
            estado, etiqueta, color = "devuelto", "Devuelto para corregir", "warning"
            puede_capturar = True
        elif rev:
            estado, etiqueta, color = "entregado", envio.get_resultado_display(), "success"
            puede_capturar = False
        else:
            estado, etiqueta, color = "entregado", "Entregado (en revisión)", "info"
            puede_capturar = True  # permite actualizar mientras aún no es revisado
    elif not comprobaciones.periodo_iniciado(periodo_dict, hoy):
        estado, etiqueta, color = "proximo", "Próximo", "secondary"
        puede_capturar = False
    elif hoy > limite:
        estado, etiqueta, color = "vencido", "Vencido sin entregar", "danger"
        puede_capturar = True
    else:
        estado, etiqueta, color = "por_entregar", "Por entregar", "primary"
        puede_capturar = True
    cerrada = (cerradas or {}).get(clave)
    if cerrada is not None and puede_capturar:
        # HU-4.3: con la evaluación del periodo enviada al CASPEG ya no se entrega ni se corrige. El estado no cambia: la
        # falta se sigue contando en el monitoreo.
        etiqueta = f"{etiqueta} · evaluado «{cerrada.get_resultado_display()}» y enviado al CASPEG"
        puede_capturar = False

    return {
        "clave": clave,
        "nombre": periodo_dict.get("nombre") or clave,
        "inicio": inicio,
        "fin": date.fromisoformat(periodo_dict["fin"]),
        "fecha_limite": limite,
        "estado": estado,
        "etiqueta": etiqueta,
        "color": color,
        "envio": envio,
        "puede_capturar": puede_capturar,
        "observaciones": envio.revision_observaciones if envio else "",
    }


def calendario_obligaciones(expediente, hoy=None):
    """Genera los periodos de obligaciones periódicas del expediente desde la firma del contrato."""
    cfg = config_obligacion(expediente)
    if cfg is None:
        return []
    contrato = getattr(expediente, "contrato", None)
    if contrato is None or not contrato.firmado:
        return []
    hoy = hoy or timezone.localdate()
    periodicidad = cfg.get("periodicidad", "unica")

    if periodicidad == "mensual":
        cerradas = {e.periodo: e for e in expediente.evaluaciones_periodo.filter(envio__isnull=False)}
        return [_estado_periodo_mensual(expediente, p, cfg, hoy, cerradas) for p in comprobaciones.periodos(expediente)]

    # Periodicidad única (p. ej. Informe Final en CC / PSAHEM)
    venc = plazos.vencimiento(expediente, "entrega_comprobacion")
    limite = venc.vencimiento if (venc and venc.tiene_fecha) else None
    envio = expediente.comprobaciones.filter(tipo=cfg["tipo"]).order_by("-enviada_en", "-id").first()
    if envio is not None:
        if envio.revision_resultado == ResultadoRevision.DEVUELTO:
            estado, etiqueta, color, puede_cap = "devuelto", "Devuelto para corregir", "warning", True
        elif envio.revisada_en:
            estado, etiqueta, color, puede_cap = "entregado", "Entregado y revisado", "success", False
        else:
            estado, etiqueta, color, puede_cap = "entregado", "Entregado", "info", True
    elif limite is not None and hoy > limite:
        estado, etiqueta, color, puede_cap = "vencido", "Vencido sin entregar", "danger", True
    else:
        estado, etiqueta, color, puede_cap = "por_entregar", "Por entregar", "primary", True

    return [{
        "clave": "unico",
        "nombre": cfg["nombre"],
        "inicio": timezone.localtime(contrato.firmado_en).date(),
        "fin": limite,
        "fecha_limite": limite,
        "estado": estado,
        "etiqueta": etiqueta,
        "color": color,
        "envio": envio,
        "puede_capturar": puede_cap,
        "observaciones": envio.revision_observaciones if envio else "",
    }]


def _generar_pdf_reporte_estandar(expediente, periodo_nombre, actividades_nombres, resumen, lugares, fechas_act, usuario, ahora):
    """Genera el PDF estándar del reporte (Paso 21) cuando la persona captura desde el formulario sin subir PDF firmado."""
    renglones = [
        ("Programa", str(expediente.ejercicio)),
        ("Persona beneficiaria", expediente.beneficiaria.nombre),
        ("Predio y municipio", f"{expediente.predio.nombre}, {expediente.predio.municipio.nombre}"),
        ("Periodo reportado", periodo_nombre),
        ("Actividades realizadas", ", ".join(actividades_nombres) if actividades_nombres else "Actividades comprometidas"),
        ("Fechas", fechas_act or "—"),
        ("Lugares / parajes", lugares or "—"),
        ("Resumen de actividades", resumen),
        ("Capturado por", f"{usuario.get_full_name() or usuario.username} ({timezone.localtime(ahora):%d/%m/%Y %H:%M} h)"),
    ]
    from nucleo import firmas_graficas

    fecha_local = timezone.localtime(ahora)
    titulo_doc = f"Reporte de actividades — {periodo_nombre}"
    folio_doc = f"REP-{expediente.folio}-{periodo_nombre.replace(' ', '_')[:20]}"
    beneficiaria_nombre = expediente.beneficiaria.nombre
    firmas_formato = [
        firmas_graficas.bloque_firma(
            beneficiaria_nombre,
            "Persona Guardabosque" if expediente.programa.clave == "PEG" else "Persona beneficiaria",
            firmado=True,
            fecha=fecha_local,
        )
    ]
    if expediente.programa.clave == "PEG":
        com_nombre = (expediente.solicitante.representante or expediente.solicitante.nombre).strip()
        firmas_formato.append(
            firmas_graficas.bloque_firma(
                com_nombre,
                "Visto bueno · Comisariado del núcleo agrario",
                unidad=expediente.solicitante.nombre,
                firmado=True,
                fecha=fecha_local,
            )
        )
    firmas_formato.append(
        firmas_graficas.bloque_firma(
            expediente.delegacion.nombre,
            "Recepción · Delegación Regional",
            unidad=expediente.delegacion.nombre,
            firmado=True,
            fecha=fecha_local,
            con_sello=True,
        )
    )
    html = render_to_string("documentos/formato_estandar_pdf.html", {
        "exp": expediente,
        "titulo_doc": titulo_doc,
        "folio_solicitud": expediente.folio,
        "folio_documento": folio_doc,
        "unidad_emisora": expediente.delegacion.nombre,
        "fecha_local": fecha_local,
        "renglones": renglones,
        "secciones": [],
        "nota": "Formato estándar del sistema PROBOSQUE generado desde el portal de personas beneficiarias (versión del sistema).",
        "leyenda_version_sistema": "Versión del sistema (formato estándar PROBOSQUE)",
        "clave_formato": "REP-MENSUAL-ESTANDAR",
        "version_sistema": True,
        "firmado": True,
        "firmas_formato": firmas_formato,
    })
    return acuses._pdf(html)


@registra_usuario
def capturar_o_actualizar_reporte(
    usuario,
    expediente,
    periodo,
    actividades=(),
    *,
    resumen="",
    lugares="",
    fechas_actividades="",
    archivo=None,
    fotos=(),
    momento=None,
):
    """Captura o actualiza un reporte periódico desde el portal o en Delegación (HU-8.11).

    - Si ya existe un reporte del periodo **sin revisar**, lo actualiza in-place conservando historial. La versión nueva
      lleva su propio acuse (archivo, huella, fecha y plazo); los anteriores no cambian (RU-29).
    - Si el reporte previo fue **devuelto para corregir**, registra un nuevo envío corregido.
    - Si ya fue revisado como aprobado/revisado, rechaza modificaciones.
    - Si no se adjunta archivo firmado, genera automáticamente el PDF estándar del sistema (Paso 21).
    """
    cfg = config_obligacion(expediente)
    if cfg is None:
        raise ValidationError(f"El programa {expediente.programa.nombre} no tiene obligaciones periódicas configuradas.")
    if cuentas.es_externo(usuario):
        if not cuentas.expedientes_de(usuario).filter(pk=expediente.pk).exists():
            raise PermissionDenied("Solo puede capturar reportes de sus propios expedientes.")
        medio = MedioEnvio.PORTAL
    elif usuario.tipo_unidad == TipoUnidad.DELEGACION and usuario.unidad_id == expediente.delegacion_id:
        medio = MedioEnvio.VENTANILLA
    else:
        raise PermissionDenied("Solo la persona beneficiaria o la Delegación del expediente pueden registrar reportes.")

    puede, motivo_no = comprobaciones.puede_enviar(expediente)
    if not puede:
        raise ValidationError(motivo_no)

    ahora = momento or timezone.now()
    hoy = timezone.localtime(ahora).date()
    cal = calendario_obligaciones(expediente, hoy=hoy)
    periodo_str = (periodo or "").strip() or ("unico" if cfg.get("periodicidad") == "unica" else "")
    fila = next((f for f in cal if f["clave"] == periodo_str), None)
    if fila is None:
        raise ValidationError("El periodo indicado no corresponde al calendario de obligaciones de este expediente.")
    cerrada = comprobaciones.evaluacion_enviada(expediente, "" if periodo_str == "unico" else periodo_str)
    if cerrada is not None:
        raise ValidationError(comprobaciones.mensaje_periodo_cerrado(cerrada))
    if not fila["puede_capturar"]:
        raise ValidationError("Este periodo ya fue revisado y aprobado o todavía no inicia; no puede modificarse.")

    resumen = (resumen or "").strip()
    lugares = (lugares or "").strip()
    fechas_actividades = (fechas_actividades or "").strip()
    if not resumen and archivo is None:
        raise ValidationError("Escriba el resumen de actividades realizadas o adjunte el reporte firmado.")

    catalogo_act = {a["clave"]: a["etiqueta"] for a in actividades_peg()}
    acts_claves = [a for a in (actividades or ()) if a in catalogo_act]
    acts_nombres = [catalogo_act[a] for a in acts_claves]

    # Validar fotos de evidencia (D-68)
    fotos_validas = []
    for idx, f in enumerate(fotos or (), start=1):
        if f is None or not getattr(f, "name", ""):
            continue
        if getattr(f, "size", 0) > MAX_BYTES_FOTO:
            raise ValidationError(f"La foto #{idx} excede el límite de 5 MB.")
        archivos.exigir_formato(f, EXTENSIONES_FOTO, f"Foto del reporte #{idx}")
        fotos_validas.append(f)

    if archivo is not None and getattr(archivo, "name", ""):
        archivos.exigir_formato(archivo, comprobaciones.datos_ejecucion()["extensiones_archivo"], "El archivo del reporte")
        archivo.seek(0)
        pdf_bytes = archivo.read()
        nombre_arch = archivo.name
    else:
        pdf_bytes = _generar_pdf_reporte_estandar(
            expediente, fila["nombre"], acts_nombres, resumen, lugares, fechas_actividades, usuario, ahora,
        )
        nombre_arch = f"reporte_{expediente.folio}_{periodo_str}.pdf"

    payload_datos = {
        "actividades": acts_claves,
        "actividades_etiquetas": acts_nombres,
        "resumen": resumen,
        "lugares": lugares,
        "fechas_actividades": fechas_actividades,
        "fotos_count": len(fotos_validas),
        "generado_desde_formulario": archivo is None,
    }

    previo = fila["envio"]
    es_actualizacion = previo is not None and not previo.revision_resultado

    with transaction.atomic():
        if es_actualizacion:
            # La Delegación pudo revisarlo mientras se editaba: lo revisado ya no se reemplaza.
            previo = Comprobacion.objects.select_for_update().get(pk=previo.pk)
            if previo.revision_resultado or previo.revisada_en:
                raise ValidationError("La Delegación ya lo revisó mientras usted lo editaba. Consulte el resultado.")
            anteriores = previo.versiones
            numero = len(anteriores) + 1
            previo.descripcion = resumen or previo.descripcion
            previo.datos = {**(previo.datos or {}), **payload_datos, "version": numero,
                            "actualizada_en": ahora.isoformat()}
            previo.archivo.save(nombre_arch, ContentFile(pdf_bytes), save=False)
            previo.huella = hashlib.sha256(pdf_bytes).hexdigest()
            tipo_envio = comprobaciones.tipo_de_envio(expediente, previo.tipo)
            comprobaciones.calificar_plazo(previo, expediente, tipo_envio, hoy)
            previo.acuse = comprobaciones.acuse_de_actualizacion(
                previo, expediente, tipo_envio, usuario, medio == MedioEnvio.PORTAL,
                fila["nombre"] if previo.periodo else "", anteriores[0], numero, ahora)
            previo._change_reason = f"Reporte actualizado del periodo {fila['nombre']}"
            previo.save()
            comp = previo
            plazo = f", {comp.situacion_plazo}" if comp.en_plazo is not None else ""
            Evento.registrar(
                expediente,
                None if medio == MedioEnvio.PORTAL else usuario,
                "reporte_actualizado",
                f"Reporte de {fila['nombre']} actualizado (versión {numero}{plazo}).",
                acuse=comp.acuse, datos={"comprobacion": comp.pk, "periodo": periodo_str, "version": numero},
            )
        else:
            periodo_arg = "" if periodo_str == "unico" else periodo_str
            comp = comprobaciones.registrar_envio(
                usuario,
                expediente,
                cfg["tipo"],
                archivo=ContentFile(pdf_bytes, name=nombre_arch),
                descripcion=resumen,
                periodo=periodo_arg,
                momento=ahora,
            )
            comp.datos = {**(comp.datos or {}), **payload_datos}  # el plazo ya se calificó antes de emitir el acuse
            comp.save(update_fields=["datos"])

        for idx, f in enumerate(fotos_validas, start=1):
            f.seek(0)
            Documento.objects.create(
                expediente=expediente,
                tipo=TipoDocumento.REPORTE,
                nombre=f"Foto reporte {fila['nombre']} ({idx}) · {f.name}",
                archivo=f,
                registrado_por=usuario,
                unidad=getattr(usuario, "unidad", None) or expediente.delegacion,
                datos={"comprobacion_id": comp.pk, "periodo": periodo_str},
            )
    return comp


def analizar_cumplimiento(expediente, hoy=None):
    """Calcula el semáforo y las faltas totales/consecutivas de obligaciones periódicas del expediente."""
    hoy = hoy or timezone.localdate()
    cfg = config_obligacion(expediente) or {}
    cal = calendario_obligaciones(expediente, hoy=hoy)
    vencidos = [f for f in cal if f["estado"] == "vencido"]
    devueltos = [f for f in cal if f["estado"] == "devuelto"]
    racha = 0
    max_racha = 0
    for f in cal:
        if f["estado"] == "vencido":
            racha += 1
            max_racha = max(max_racha, racha)
        elif f["estado"] != "proximo":
            racha = 0
    umbral_susp = int(cfg.get("umbral_suspension_faltas", 0) or 0)
    umbral_canc = int(cfg.get("umbral_cancelacion_consecutivas", 0) or 0)
    alerta_canc = bool(umbral_canc and max_racha >= umbral_canc)
    alerta_susp = bool(umbral_susp and len(vencidos) >= umbral_susp)
    if alerta_canc:
        semaforo, color, etiqueta = "critico", "danger", "Crítico (3+ meses sin reporte: propuesta de cancelación)"
    elif alerta_susp:
        semaforo, color, etiqueta = "atrasado", "danger", f"Atrasado ({len(vencidos)} sin entregar: señalamiento de suspensión)"
    elif devueltos:
        semaforo, color, etiqueta = "por_vencer", "warning", "Con reporte devuelto para corregir"
    else:
        semaforo, color, etiqueta = "al_corriente", "success", "Al corriente"
    return {
        "calendario": cal,
        "faltas_totales": len(vencidos),
        "faltas_consecutivas": max_racha,
        "devueltos": len(devueltos),
        "alerta_suspension": alerta_susp,
        "alerta_cancelacion": alerta_canc,
        "semaforo": semaforo,
        "color": color,
        "etiqueta": etiqueta,
    }


@registra_usuario
def evaluar_faltas_y_senalamientos(usuario, expediente, hoy=None):
    """Genera los señalamientos automáticos de HU-6.2 (siempre como propuesta para la unidad, P-08):
    - 1 mes sin reporte en PEG -> señalamiento de suspensión temporal (ROP 8.1.9.1 a).
    - 3 meses seguidos sin reporte en PEG -> propuesta de cancelación/baja (ROP 8.1.8 i / 8.1.9.2 f)."""
    from seguimiento.models import Senalamiento

    res = analizar_cumplimiento(expediente, hoy=hoy)
    cfg = config_obligacion(expediente) or {}
    creados = []
    if res["alerta_suspension"]:
        clave_s = f"obligacion_suspension_{expediente.folio}"
        sen, created = Senalamiento.objects.get_or_create(
            expediente=expediente,
            tipo="reportes_incumplidos",
            clave=clave_s,
            defaults={
                "descripcion": (
                    f"{res['faltas_totales']} periodo(s) vencido(s) sin reporte mensual entregado "
                    f"(señalamiento de suspensión temporal)."
                ),
                "fundamento": cfg.get("fundamento", "ROP PEG 8.1.9.1 a"),
                "datos": {"faltas_totales": res["faltas_totales"]},
            },
        )
        if created:
            creados.append(sen)
            Evento.registrar(
                expediente, usuario, "senalamiento_suspension_reportes",
                f"Señalamiento de suspensión temporal por {res['faltas_totales']} mes(es) sin reporte.",
                datos={"senalamiento": sen.pk, "faltas_totales": res["faltas_totales"]},
            )
    if res["alerta_cancelacion"]:
        clave_c = f"obligacion_cancelacion_3meses_{expediente.folio}"
        sen_c, created_c = Senalamiento.objects.get_or_create(
            expediente=expediente,
            tipo="baja_reportes",
            clave=clave_c,
            defaults={
                "descripcion": (
                    f"{res['faltas_consecutivas']} meses continuos sin presentar reporte mensual "
                    f"(propuesta de cancelación/baja ante el CASPEG)."
                ),
                "fundamento": "ROP PEG 8.1.8 i) y 8.1.9.2 f)",
                "datos": {"faltas_consecutivas": res["faltas_consecutivas"]},
            },
        )
        if created_c:
            creados.append(sen_c)
            Evento.registrar(
                expediente, usuario, "propuesta_cancelacion_reportes",
                f"Propuesta de cancelación generada por {res['faltas_consecutivas']} meses seguidos sin reporte.",
                datos={"senalamiento": sen_c.pk, "faltas_consecutivas": res["faltas_consecutivas"]},
            )
    res["senalamientos_creados"] = creados
    return res


def tablero_monitoreo(usuario, ejercicio, hoy=None):
    """Tablero de monitoreo por programa y persona beneficiaria con semáforo y alertas (HU-8.11)."""
    hoy = hoy or timezone.localdate()
    qs = (
        expedientes_visibles(usuario)
        .filter(ejercicio=ejercicio, contrato__firmado_en__isnull=False)
        .exclude(estado__final=True)
        .select_related("solicitante", "persona_beneficiaria", "predio__municipio", "delegacion", "estado", "contrato")
        .order_by("folio")
    )
    filas = []
    resumen = {"al_corriente": 0, "por_vencer": 0, "atrasado": 0, "critico": 0}
    for exp in qs:
        info = analizar_cumplimiento(exp, hoy=hoy)
        resumen[info["semaforo"]] = resumen.get(info["semaforo"], 0) + 1
        filas.append({"expediente": exp, **info})
    return {"filas": filas, "resumen": resumen, "hoy": hoy}
