"""HU-1.1 · Un envío, un expediente (U49, P-110, RU-34).

- **Reintento del mismo envío.** El formulario nace con una clave (``clave_envio``) que se conserva al corregir y al
  cambiar de perfil. El evento «registro» del expediente guarda esa clave y la huella de lo enviado; si la clave vuelve a
  llegar, se devuelve el expediente original en lugar de crear otro.
- **Segunda captura de la misma persona.** Solo se impide donde el programa lo configura (``alta_unica`` en
  ``datos/formularios_programas.json``): en PEG, un alta activa por Guardabosque y ejercicio en todas las Delegaciones.
- **Otra solicitud de la misma persona o predio.** No se impide: la ventanilla ve la coincidencia y escribe en qué se
  distingue (``revisar_coincidencias``, A10).

Las dos revisiones se repiten dentro de la transacción del registro con la fila del ejercicio bloqueada
(``bloquear_ejercicio``): dos envíos simultáneos se atienden uno después del otro.
"""
import hashlib
import json
import re
import uuid

from django.core.exceptions import ValidationError
from django.db.models import Q

from nucleo.models import Ejercicio, Evento, Expediente, expedientes_visibles

from . import formularios_dinamicos

CAMPOS_FUERA_DE_HUELLA = ("csrfmiddlewaretoken", "clave_envio")
SIN_TRAMITE_ACTIVO = ("desechada", "no_factible", "baja", "recurso_liberado", "cancelada", "reintegrada")


def clave_valida(clave):
    """La clave en su forma canónica, o "" si no es un UUID."""
    try:
        return str(uuid.UUID(str(clave or "").strip()))
    except ValueError:
        return ""


def identidad_de_envio(post, archivos, usuario):
    """``(clave, huella)`` de un envío del registro.

    La huella resume los datos y el contenido de los archivos, sin los datos de firma. Un formulario sin clave (página
    abierta antes de actualizar el sistema) se identifica por la cuenta y su huella."""
    campos = sorted(
        (k, post.getlist(k)) for k in post if k not in CAMPOS_FUERA_DE_HUELLA and not k.startswith("firma_")
    )
    h = hashlib.sha256(json.dumps(campos, ensure_ascii=False).encode("utf-8"))
    for nombre in sorted(k for k in archivos if not k.startswith("firma_")):
        archivo = archivos[nombre]
        contenido = hashlib.sha256()
        for parte in archivo.chunks():
            contenido.update(parte)
        archivo.seek(0)
        h.update(f"|{nombre}:{contenido.hexdigest()}".encode("utf-8"))
    huella = h.hexdigest()
    clave = clave_valida(post.get("clave_envio"))
    return clave or str(uuid.uuid5(uuid.NAMESPACE_OID, f"{usuario.pk}:{huella}")), huella


def bloquear_ejercicio(ejercicio):
    """Pone en fila los registros del mismo programa y año. Se llama dentro de la transacción del registro."""
    Ejercicio.objects.select_for_update(no_key=True).get(pk=ejercicio.pk)


def expediente_del_envio(usuario, clave, huella):
    """El expediente que ya creó este envío, o None. Rechaza la clave usada por otra cuenta o con otros datos."""
    if not clave:
        return None
    evento = (Evento.objects.filter(tipo="registro", datos__envio__clave=clave)
              .select_related("expediente").order_by("id").first())
    if evento is None:
        return None
    if evento.usuario_id != usuario.pk:
        raise ValidationError("Este formulario ya se usó. Abra «Registrar solicitud» para empezar uno nuevo.")
    if evento.datos["envio"].get("huella") != huella:
        raise ValidationError(
            f"Con este formulario ya se registró la solicitud {evento.expediente.folio}, y lo que envía ahora es "
            f"distinto. Para corregirla, abra ese folio desde la bandeja. Si es otra solicitud, abra «Registrar "
            f"solicitud» para empezar una nueva."
        )
    return evento.expediente


def normalizar_curp(curp):
    return re.sub(r"[\s-]+", "", curp or "").upper()


def exigir_persona_sin_otra_alta(usuario, ejercicio, beneficiaria_curp, *, acuerdo="", causa=""):
    """PEG: la persona Guardabosque no puede tener dos solicitudes en el mismo ejercicio.

    Es un control por persona, aparte del límite de una persona por núcleo agrario al seleccionar (ROP 8.1.2 k). Ningún
    estado libera por sí solo (A10): tras una solicitud rechazada, una baja o un recurso liberado, la nueva se admite con
    el acuerdo del CASPEG que la permite y la causa ya atendida. Devuelve esos datos para el historial, o None."""
    regla = formularios_dinamicos.config_programa(ejercicio).get("alta_unica")
    curp = normalizar_curp(beneficiaria_curp)
    if not regla or not curp:
        return None
    previas = list(Expediente.objects.filter(ejercicio=ejercicio, persona_beneficiaria__curp__iexact=curp)
                   .select_related("estado").order_by("-id"))
    if not previas:
        return None
    con_acuerdo = regla["estados_con_acuerdo"]
    activa = next((p for p in previas if p.estado.clave not in con_acuerdo), None)
    previa = activa or previas[0]
    visible = expedientes_visibles(usuario).filter(pk=previa.pk).exists()
    if activa:
        detalle = (f"Ya tiene la solicitud {previa.folio}. Ábrala desde la bandeja para continuarla." if visible else
                   "Ya tiene una solicitud registrada en otra Delegación. No se registra de nuevo: pida a la "
                   "Dirección responsable del programa que indique cómo continuarla.")
        raise ValidationError(
            f"{regla['etiqueta']} solo puede tener una solicitud activa en {ejercicio.anio}. {detalle}",
            code="beneficiaria_curp",  # el campo del formulario donde se muestra
        )
    from .antecedentes import _esta_en_incumplidas

    if _esta_en_incumplidas(curp):
        raise ValidationError(f"{regla['etiqueta']} aparece en el Listado de Personas Beneficiarias Incumplidas. "
                              "No se registra otra solicitud.", code="beneficiaria_curp")
    acuerdo, causa = " ".join((acuerdo or "").split()), " ".join((causa or "").split())
    if not acuerdo or not causa:
        cual = (f"la solicitud {previa.folio}, que quedó «{previa.estado.nombre}»" if visible else
                "una solicitud en otra Delegación que ya terminó")
        raise ValidationError(
            f"{regla['etiqueta']} ya tuvo este año {cual}. Para registrar otra, capture el acuerdo del CASPEG que la "
            "permite y cómo se atendió la causa.", code="reingreso_causa" if acuerdo else "reingreso_acuerdo")
    return {"folio": previa.folio, "estado": previa.estado.clave, "acuerdo": acuerdo, "causa": causa}


def coincidencias(datos):
    """Solicitudes del mismo programa y año que siguen en trámite y son de la misma persona o del mismo predio."""
    persona = Q()
    for campo, valor in (("curp", datos.curp), ("rfc", datos.rfc)):
        if normalizar_curp(valor):
            persona |= Q(**{f"solicitante__{campo}__iexact": normalizar_curp(valor)})
    filtro = persona | Q(predio__nombre__iexact=(datos.nombre_predio or "").strip(), predio__municipio=datos.municipio)
    if datos.predio_existente is not None:
        filtro |= Q(predio=datos.predio_existente)
    return list(Expediente.objects.filter(filtro, ejercicio=datos.ejercicio)
                .exclude(estado__clave__in=SIN_TRAMITE_ACTIVO)
                .select_related("estado", "predio", "modalidad").order_by("id"))


def revisar_coincidencias(usuario, datos):
    """A10: otra solicitud de la misma persona o predio no se impide, pero la ventanilla dice por qué es distinta.

    Devuelve lo que se guarda en el historial, o None si no hay coincidencias."""
    hay = coincidencias(datos)
    if not hay:
        return None
    motivo = " ".join((datos.coincidencia_motivo or "").split())
    if not motivo:
        visibles = set(expedientes_visibles(usuario).filter(pk__in=[e.pk for e in hay]).values_list("pk", flat=True))
        lineas = [
            f"{e.folio} ({e.predio.nombre}"
            + (f", {e.modalidad.nombre}" if e.modalidad_id else "")
            + (f", {e.superficie_solicitada_ha.normalize():f} ha" if e.superficie_solicitada_ha else "") + ")"
            for e in hay if e.pk in visibles]
        ajenas = len(hay) - len(lineas)
        if ajenas:
            lineas.append(f"{ajenas} en otra Delegación")
        criterio = formularios_dinamicos.config_programa(datos.ejercicio).get("segunda_solicitud", "")
        raise ValidationError(
            f"Este año ya hay solicitud de esta persona o predio: {'; '.join(lineas)}. Si es la misma, ábrala desde la "
            f"bandeja. Si es otra, escriba en qué se distingue. {criterio}".strip(), code="coincidencia_motivo")
    return {"folios": [e.folio for e in hay], "motivo": motivo}
