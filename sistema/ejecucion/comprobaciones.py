"""HU-4.1 · Envío de comprobaciones.

- ``tipos_de_envio``: lo que pide el programa (``datos/ejecucion.json``: avisos de término, de caso fortuito y de cambio de
  polígono, Informe Final, Bitácora o solicitud de auditoría de MFS, reportes mensuales y acuses de depósito de PEG), con el
  fundamento de las ROP; en MFS, solo los del régimen de pago del expediente (estudio técnico o certificación FSC).
- ``registrar_envio``: **un solo servicio para los dos medios**. La persona beneficiaria (o el Guardabosque) lo envía desde el
  portal con su cuenta (solo a sus expedientes, ``portal.models.AccesoExpediente``) o la Delegación del expediente registra la
  misma entrega recibida en ventanilla, con quién la entregó y quién la recibió. Cada envío deja la fecha y la hora, el acuse
  en PDF, el renglón de la bitácora, el hito que corresponda (``conclusion_actividades``, ``siniestro`` con la fecha del
  siniestro, ``informe_final``, ``entrega_entregable``, ``reporte_mensual``…) y el cambio de estado que pide el flujo
  (``comprobacion_enviada`` o ``caso_fortuito``). Si el tipo tiene plazo (``nucleo.plazos``) queda dicho si llegó en plazo;
  fuera de plazo se registra igual y queda señalado.
- Si la primera comprobación que cambia el estado llega con el expediente aún en ``pagada``, ``cheque_entregado`` o
  ``planta_entregada``, el sistema registra antes el inicio de la ejecución (``en_ejecucion``, sin persona en la bitácora).
  Lo que llega por el portal cambia el estado como lo haría el sistema (``por_sistema``): la cuenta externa no tiene unidad.
- ``fuente_entregable``: soporte ``entregable`` de ``pagos.solicitudes.FUENTES`` (segunda ministración de MFS: la Bitácora en
  estudio técnico, la solicitud o el Plan de auditoría en FSC; ROP MFS 7.2, líneas 6871 y 6885).
- ``marcar_revisada``: la Delegación deja constancia de que revisó lo que llegó por el portal (panel de su bandeja).
"""
import hashlib
from datetime import date, datetime, time
from functools import lru_cache

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from nucleo import archivos, montos, plazos
from nucleo.acuses import emitir_acuse
from nucleo.catalogos import leer_json
from nucleo.models import Evento, TipoUnidad, Transicion, expedientes_visibles
from nucleo.trazabilidad import registra_usuario
from portal import cuentas

from .models import Comprobacion, MedioEnvio


# ----------------------------------------------------------------------------- datos
@lru_cache(maxsize=2)
def _datos(ruta):
    return leer_json(ruta)


def datos_ejecucion():
    return _datos(str(settings.DATOS_DIR / "ejecucion.json"))


def regimen(expediente):
    return montos.regimen_de_pago(expediente, montos.superficie_aprobada(expediente))


def tipos_de_envio(expediente):
    """Tipos que el programa del expediente admite: ``[{"clave", "nombre", "fundamento", ...}]``."""
    d = datos_ejecucion()
    r = regimen(expediente)
    lista = []
    for propio in d["programas"].get(expediente.programa.clave, {}).get("envios", []):
        t = {**d["tipos_envio"][propio["tipo"]], **propio, "clave": propio["tipo"]}
        if t.get("regimenes") and r not in t["regimenes"]:
            continue
        lista.append(t)
    return lista


def tipo_de_envio(expediente, clave):
    t = next((x for x in tipos_de_envio(expediente) if x["clave"] == clave), None)
    if t is None:
        raise ValidationError(f"{expediente.programa.nombre} no recibe «{clave}» como comprobación.")
    return t


def _periodos_completos_activos():
    from .reportes import piloto_sin_fechas

    if piloto_sin_fechas():
        return True
    vigencia = getattr(plazos, "vigencia_pruebas_activa", None)
    return bool(vigencia and vigencia())


def periodos(expediente):
    """Meses cubiertos por el contrato, incluidos los futuros para el calendario y las ministraciones.
    En modo piloto o vigencia de pruebas expone los 12 meses del ejercicio aunque el contrato se haya firmado
    avanzado el año."""
    contrato = getattr(expediente, "contrato", None)
    if not contrato or not contrato.firmado:
        return []
    todos = [p for p in (expediente.ejercicio.datos or {}).get("periodos_reportes", []) if isinstance(p, dict)]
    if _periodos_completos_activos():
        return todos
    desde = timezone.localtime(contrato.firmado_en).date()
    return [p for p in todos if date.fromisoformat(p["fin"]) >= desde]


def periodo_iniciado(periodo, hoy):
    from .reportes import piloto_sin_fechas

    return date.fromisoformat(periodo["inicio"]) <= hoy or piloto_sin_fechas()


def periodos_disponibles(expediente, hoy=None):
    """El piloto permite adelantar meses contratados, nunca anteriores a la firma."""
    hoy = hoy or timezone.localdate()
    return [p for p in periodos(expediente) if periodo_iniciado(p, hoy)]


def evaluacion_enviada(expediente, periodo):
    """PEG (HU-4.3): la evaluación del periodo que la Dirección ya envió al CASPEG, si la hay. Con ella el periodo queda
    cerrado: «no se cambia», así que tampoco recibe reportes (uno tardío quedaba sin poder revisarse)."""
    if not periodo:
        return None
    return expediente.evaluaciones_periodo.filter(periodo=periodo, envio__isnull=False).first()


def mensaje_periodo_cerrado(evaluacion):
    return (f"La evaluación de {evaluacion.nombre_periodo} ya se envió al CASPEG («{evaluacion.get_resultado_display()}»): "
            "ese periodo ya no recibe reportes.")


def puede_enviar(expediente):
    """(True, "") o (False, motivo): se comprueba desde la firma del contrato y mientras el apoyo siga vigente."""
    if not getattr(getattr(expediente, "contrato", None), "firmado", False):
        return False, "Las comprobaciones se envían una vez firmado el contrato."
    if expediente.estado.final or expediente.estado.clave in datos_ejecucion()["estados_sin_envios"]:
        return False, f"El expediente está «{expediente.estado}»: ya no recibe comprobaciones."
    return True, ""


# ----------------------------------------------------------------------------- consultas
def comprobaciones_visibles(usuario):
    return Comprobacion.objects.filter(expediente__in=expedientes_visibles(usuario)).select_related(
        "expediente__ejercicio__programa", "expediente__solicitante", "expediente__predio", "acuse", "enviada_por",
        "recibida_por")


def por_revisar(usuario):
    """Delegación: lo que llegó por el portal a sus expedientes y todavía no revisa."""
    if usuario.tipo_unidad != TipoUnidad.DELEGACION:
        return Comprobacion.objects.none()
    # Los reportes y los acuses de depósito de los Guardabosques se revisan con su resultado (HU-4.3, ``reportes.revisar``).
    tipos = sorted({t for c in datos_ejecucion()["reportes"]["programas"].values() for t in c["tipos_revisables"]})
    return comprobaciones_visibles(usuario).filter(medio=MedioEnvio.PORTAL, revisada_en__isnull=True).exclude(tipo__in=tipos)


def fuente_entregable(expediente, numero):
    """Soporte «entregable» de la segunda ministración de MFS (``pagos.solicitudes.FUENTES``)."""
    r = regimen(expediente)
    tipos = [t for t in tipos_de_envio(expediente) if r in t.get("entregable_de", [])]
    c = expediente.comprobaciones.filter(tipo__in=[t["clave"] for t in tipos]).order_by("enviada_en", "id").first()
    if c is None:
        nombres = " o ".join(t["nombre"][:1].lower() + t["nombre"][1:] for t in tipos) or "el entregable"
        return (False, f"Todavía no se entrega la {nombres} (envío de comprobaciones); hasta entonces la ministración "
                       "no se puede solicitar.", "", "")
    medio = "por el portal" if c.por_portal else "en la Delegación"
    return (True, f"{c.nombre}: entregada {medio} el {timezone.localtime(c.enviada_en):%d/%m/%Y %H:%M} h.",
            c.acuse.folio if c.acuse else f"Comprobación {c.pk}", reverse("ejecucion:archivo", args=[c.pk]))


# ----------------------------------------------------------------------------- registro
def _medio(usuario, expediente):
    if cuentas.es_externo(usuario):
        if not cuentas.expedientes_de(usuario).filter(pk=expediente.pk).exists():
            raise PermissionDenied("El expediente no es suyo.")
        return MedioEnvio.PORTAL
    if usuario.tipo_unidad == TipoUnidad.DELEGACION and usuario.unidad_id == expediente.delegacion_id:
        return MedioEnvio.VENTANILLA
    raise PermissionDenied("La comprobación la envía la persona beneficiaria desde el portal o la registra la Delegación "
                           "del expediente cuando se entrega en persona.")


def _leer_archivo(archivo):
    if archivo is None or not getattr(archivo, "name", ""):
        return None, ""
    nombre = archivo.name.rsplit("/", 1)[-1]
    if not nombre.lower().endswith(tuple(datos_ejecucion()["extensiones_archivo"])):
        raise ValidationError("El documento debe ser PDF, JPG o PNG.")
    archivo.seek(0)
    contenido = archivo.read()
    if not contenido:
        raise ValidationError("El archivo está vacío.")
    archivos.exigir_formato(archivo, tuple(datos_ejecucion()["extensiones_archivo"]), "El documento")   # D-68
    return contenido, nombre


def _momento_de(fecha):
    return timezone.make_aware(datetime.combine(fecha, time(12, 0)))


def _fmt(valor):
    return f"{timezone.localtime(valor):%d/%m/%Y %H:%M:%S} h"


@registra_usuario
@transaction.atomic
def registrar_envio(usuario, expediente, tipo, archivo=None, descripcion="", fecha_hecho=None, periodo="",
                    persona_entrega="", momento=None):
    """Registra el envío (portal) o la entrega (ventanilla) con su acuse. Devuelve la ``Comprobacion``."""
    medio = _medio(usuario, expediente)
    expediente.refresh_from_db()
    puede, motivo = puede_enviar(expediente)
    if not puede:
        raise ValidationError(motivo)
    t = tipo_de_envio(expediente, tipo)
    ahora = momento or timezone.now()
    hoy = timezone.localtime(ahora).date()
    if isinstance(fecha_hecho, str) and fecha_hecho:
        fecha_hecho = date.fromisoformat(fecha_hecho)
    if t.get("fecha_hecho"):
        if not fecha_hecho:
            raise ValidationError(f"Falta la fecha: {t['fecha_hecho'].lower()}.")
        if fecha_hecho > hoy:
            raise ValidationError("La fecha del hecho no puede ser posterior al envío.")
        if tipo == "aviso_termino":
            contrato = getattr(expediente, "contrato", None)
            if contrato is not None and contrato.firmado_en and fecha_hecho < timezone.localtime(contrato.firmado_en).date():
                raise ValidationError(
                    f"La fecha de conclusión de actividades no puede ser anterior a la firma del contrato "
                    f"({timezone.localtime(contrato.firmado_en):%d/%m/%Y})."
                )
    else:
        fecha_hecho = None
    nombre_periodo = ""
    if t.get("pide_periodo"):
        disponibles = {p["clave"]: p for p in periodos(expediente)}
        if periodo not in disponibles:
            raise ValidationError("Elija un periodo desde el mes de la firma del contrato.")
        if not periodo_iniciado(disponibles[periodo], hoy):
            raise ValidationError("No se puede reportar un periodo que todavía no empieza.")
        nombre_periodo = disponibles[periodo].get("nombre", periodo)
        from . import reportes  # HU-4.3: un reporte devuelto para corregir se puede volver a enviar

        # Dos envíos simultáneos no deben obtener dos acuses del mismo mes.
        type(expediente).objects.select_for_update().get(pk=expediente.pk)
        if t.get("un_envio_por_periodo") and reportes.hay_envio_vigente(expediente, tipo, periodo):
            raise ValidationError(f"Ya se entregó el {t['nombre'].lower()} de {nombre_periodo}.")
        cerrada = evaluacion_enviada(expediente, periodo)
        if cerrada is not None:
            raise ValidationError(mensaje_periodo_cerrado(cerrada))
    else:
        periodo = ""
    contenido, nombre_archivo = _leer_archivo(archivo)
    if contenido is None and t.get("requiere_archivo"):
        raise ValidationError(f"Falta el documento de «{t['nombre']}».")
    portal = medio == MedioEnvio.PORTAL
    cuenta = getattr(usuario, "cuenta_externa", None) if portal else None
    # Desde el portal envía el titular de la cuenta (la persona beneficiaria o el prestador con RFN).
    persona = (persona_entrega or "").strip() or (cuenta.persona.nombre if cuenta else expediente.beneficiaria.nombre)
    estado_previo = expediente.estado.clave
    with transaction.atomic():
        c = Comprobacion(
            expediente=expediente, tipo=tipo, nombre=t["nombre"][:200], fundamento=t.get("fundamento", "")[:400],
            medio=medio, enviada_en=ahora, enviada_por=usuario, persona_entrega=persona[:250],
            recibida_por=None if portal else usuario, descripcion=(descripcion or "").strip(), fecha_hecho=fecha_hecho,
            periodo=periodo, plazo_uso=t.get("plazo") or "", estado_al_enviar=estado_previo)
        if contenido is not None:
            c.huella = hashlib.sha256(contenido).hexdigest()
            c.archivo.save(f"{tipo}_{nombre_archivo}", ContentFile(contenido), save=False)
        c.save()
        if t.get("hito"):
            fecha_hito = _momento_de(fecha_hecho) if t.get("hito_en_fecha_hecho") and fecha_hecho else ahora
            plazos.registrar_hito(expediente, t["hito"], usuario, fecha_hito, referencia=f"{t['nombre'][:90]}",
                                  datos={"comprobacion": c.pk, "periodo": periodo, "medio": medio})
        calificar_plazo(c, expediente, t, hoy)
        c.acuse = _acuse(c, expediente, t, usuario, portal, persona, nombre_periodo)
        c.save()
        Evento.registrar(expediente, usuario, "comprobacion",
                         f"{t['nombre']} {'enviado desde el portal' if portal else 'entregado en la Delegación'} el "
                         f"{_fmt(ahora)}" + (f" ({c.situacion_plazo})" if c.en_plazo is not None else "") + ".",
                         acuse=c.acuse, datos={"comprobacion": c.pk, "tipo": tipo, "medio": medio})
        _cambiar_estado(c, expediente, t, usuario, portal)
    return c


def calificar_plazo(c, expediente, t, hoy):
    c.vence = c.en_plazo = None
    if t.get("pide_periodo"):
        from .obligaciones import fecha_limite_periodo

        p = next(p for p in periodos(expediente) if p["clave"] == c.periodo)
        c.vence = fecha_limite_periodo(p)
        c.en_plazo = hoy <= c.vence
        c.plazo_texto = f"Fecha límite operativa de entrega (supuesto R-18, D-105) · {c.vence:%d/%m/%Y}"
        return
    if not t.get("plazo"):
        c.plazo_texto = "Las reglas no dan un plazo para esta entrega."
        return
    v = plazos.vencimiento(expediente, t["plazo"])
    if v is None:
        c.plazo_texto = "El programa no tiene ese plazo."
        return
    c.plazo_texto = f"{v.nombre}: {v.texto}"[:300]
    if v.tiene_fecha:
        c.vence = v.vencimiento
        c.en_plazo = hoy <= v.vencimiento


def acuse_de_actualizacion(c, expediente, t, usuario, portal, nombre_periodo, primera, numero, momento):
    """Acuse de una versión nueva de un envío sin revisar (RU-29). El de la primera entrega queda como se emitió."""
    folio = f", acuse {primera['acuse'].folio}" if primera["acuse"] else ""
    plazo = "" if primera["en_plazo"] is None else ", en plazo" if primera["en_plazo"] else ", fuera de plazo"
    extra = [("Versión", f"{numero} (sustituye a la anterior, que no se había revisado)"),
             ("Primera entrega", f"{_fmt(primera['fecha'])}{plazo}{folio}")]
    return _acuse(c, expediente, t, usuario, portal, expediente.beneficiaria.nombre, nombre_periodo, momento, extra)


def _acuse(c, expediente, t, usuario, portal, persona, nombre_periodo, momento=None, version=()):
    renglones = [
        ("Comprobación", t["nombre"]), ("Expediente", f"{expediente.folio} · {expediente.programa.nombre}"),
        ("Persona beneficiaria", expediente.beneficiaria.nombre),
        ("Medio", (MedioEnvio.PORTAL if portal else MedioEnvio.VENTANILLA).label),
        ("Fecha y hora", _fmt(momento or c.enviada_en)), *version,
    ]
    if portal:
        renglones.append(("Envía", f"{persona} (cuenta del portal {usuario.username})"))
    else:
        renglones += [("Entrega", persona),
                      ("Recibe", f"{usuario.get_full_name() or usuario.username}, {usuario.unidad.nombre}")]
    if nombre_periodo:
        renglones.append(("Periodo que reporta", nombre_periodo))
    if c.fecha_hecho:
        renglones.append((t.get("fecha_hecho") or "Fecha", f"{c.fecha_hecho:%d/%m/%Y}"))
    if c.archivo:
        renglones.append(("Documento", f"{c.nombre_archivo} (SHA-256 {c.huella[:16]}…)"))
    if c.descripcion:
        renglones.append(("Descripción", c.descripcion[:500]))
    renglones.append(("Plazo", c.plazo_texto + (f" · {c.situacion_plazo.upper()}" if c.en_plazo is not None else "")))
    if t.get("fundamento"):
        renglones.append(("Fundamento", t["fundamento"]))
    nota = ("Fuera de plazo: se registra igual y queda señalado." if c.en_plazo is False else
            "El mismo registro vale para lo que se envía por el portal y lo que se entrega en la Delegación.")
    titulo = t["nombre"] if t["nombre"].startswith("Acuse") else f"Acuse de {t['nombre']}"  # no «Acuse de Acuse de…»
    if version:
        titulo = f"Acuse de actualización · {t['nombre']}"
        nota = "Identifica la versión que revisará la Delegación. Los acuses anteriores se conservan." + (
            " Fuera de plazo: se registra igual y queda señalado." if c.en_plazo is False else "")
    return emitir_acuse(expediente, "comprobacion", titulo[:189], usuario, renglones,
                        destinatario=expediente.delegacion.nombre, nota=nota, referencia=t["clave"])


def _hay_transicion(expediente, destino):
    from django.db.models import Q

    return Transicion.objects.filter(origen=expediente.estado, destino__clave=destino).filter(
        Q(programa__isnull=True) | Q(programa=expediente.programa)).exists()


def _cambiar_estado(c, expediente, t, usuario, portal):
    destino = t.get("estado_destino")
    if not destino:
        return
    expediente.refresh_from_db()
    medio = "enviado desde el portal" if portal else "entregado en la Delegación"
    if destino == "comprobacion_enviada" and expediente.estado.clave in datos_ejecucion()["estados_previos_a_la_ejecucion"]:
        expediente.cambiar_estado(
            "en_ejecucion", None, por_sistema=True, tipo_evento="inicio_ejecucion",
            descripcion=f"Inicio de la ejecución de las actividades: el sistema lo registra al recibir la primera "
                        f"comprobación ({t['nombre']}, {medio}).", datos={"comprobacion": c.pk})
        expediente.refresh_from_db()
    if not _hay_transicion(expediente, destino):
        return  # el flujo no lo pide desde este estado (por ejemplo, el informe después del aviso de término)
    descripcion = f"{t['nombre']} {medio} el {_fmt(c.enviada_en)} (acuse {c.acuse.folio})."
    if portal:
        expediente.cambiar_estado(destino, None, por_sistema=True, tipo_evento="comprobacion_estado", acuse=c.acuse,
                                  descripcion=descripcion + f" Lo envió {c.persona_entrega} desde su cuenta.",
                                  datos={"comprobacion": c.pk})
    else:
        expediente.cambiar_estado(destino, usuario, tipo_evento="comprobacion_estado", acuse=c.acuse,
                                  descripcion=descripcion, datos={"comprobacion": c.pk})
    c.cambio_estado = destino
    c.save(update_fields=["cambio_estado"])


@registra_usuario
def marcar_revisada(usuario, comprobacion, momento=None):
    """La Delegación del expediente revisa lo que llegó por el portal (queda la fecha, la hora y quién)."""
    exp = comprobacion.expediente
    if usuario.tipo_unidad != TipoUnidad.DELEGACION or usuario.unidad_id != exp.delegacion_id:
        raise PermissionDenied("La revisa la Delegación del expediente.")
    from . import reportes

    if reportes.es_revisable(comprobacion):
        raise ValidationError("Los reportes mensuales y los acuses de depósito se revisan con su resultado: revisado, con "
                              "observaciones o devuelto para corregir.")
    if not comprobacion.por_portal:
        raise ValidationError("Lo entregado en ventanilla ya lo recibió la Delegación.")
    if comprobacion.revisada_en:
        raise ValidationError("Ya se revisó.")
    comprobacion.revisada_por, comprobacion.revisada_en = usuario, momento or timezone.now()
    comprobacion.save(update_fields=["revisada_por", "revisada_en"])
    Evento.registrar(exp, usuario, "comprobacion_revisada",
                     f"{comprobacion.nombre} recibido por el portal: revisado por {usuario.unidad.nombre}.",
                     datos={"comprobacion": comprobacion.pk})
    return comprobacion
