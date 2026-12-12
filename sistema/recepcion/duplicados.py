"""HU-1.1 · Un envío, un expediente (U49, P-110, RU-34).

- **Reintento del mismo envío.** El formulario nace con una clave (``clave_envio``) que se conserva al corregir y al
  cambiar de perfil. El evento «registro» del expediente guarda esa clave y la huella de lo enviado; si la clave vuelve a
  llegar, se devuelve el expediente original en lugar de crear otro.
- **Segunda captura de la misma persona.** Solo se impide donde el programa lo configura (``alta_unica`` en
  ``datos/formularios_programas.json``): en PEG, un alta activa por Guardabosque y ejercicio en todas las Delegaciones.

Las dos revisiones se repiten dentro de la transacción del registro con la fila del ejercicio bloqueada
(``bloquear_ejercicio``): dos envíos simultáneos se atienden uno después del otro.
"""
import hashlib
import json
import re
import uuid

from django.core.exceptions import ValidationError

from nucleo.models import Ejercicio, Evento, Expediente, expedientes_visibles

from . import formularios_dinamicos

CAMPOS_FUERA_DE_HUELLA = ("csrfmiddlewaretoken", "clave_envio")
CODIGO_PERSONA_REPETIDA = "persona_repetida"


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


def exigir_persona_sin_otra_alta(usuario, ejercicio, beneficiaria_curp):
    """PEG: la persona Guardabosque no puede tener dos solicitudes activas en el mismo ejercicio.

    Es un control por persona, aparte del límite de una persona por núcleo agrario al seleccionar (ROP 8.1.2 k)."""
    regla = formularios_dinamicos.config_programa(ejercicio).get("alta_unica")
    curp = normalizar_curp(beneficiaria_curp)
    if not regla or not curp:
        return
    previa = (Expediente.objects.filter(ejercicio=ejercicio, persona_beneficiaria__curp__iexact=curp)
              .exclude(estado__clave__in=regla["estados_que_liberan"]).order_by("id").first())
    if previa is None:
        return
    if expedientes_visibles(usuario).filter(pk=previa.pk).exists():
        detalle = f"Ya tiene la solicitud {previa.folio}. Ábrala desde la bandeja para continuarla."
    else:
        detalle = ("Ya tiene una solicitud registrada en otra Delegación. No se registra de nuevo: pida a la "
                   "Dirección responsable del programa que indique cómo continuarla.")
    raise ValidationError(
        f"{regla['etiqueta']} solo puede tener una solicitud activa en {ejercicio.anio}. {detalle}",
        code=CODIGO_PERSONA_REPETIDA,
    )
