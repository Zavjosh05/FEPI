"""Servicios de administración de programas y convocatorias (HU-8.3, Paso 02)."""
from datetime import date
import json

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import transaction

from nucleo.ejercicios import generar_ejercicio
from nucleo import archivos
from nucleo.models import Ejercicio, Programa
from nucleo.trazabilidad import con_usuario, registra_usuario

from .models import (
    BloqueConvocatoria,
    CampoExtra,
    Convocatoria,
    DocumentoConvocatoria,
    EstadoConvocatoria,
    ProgramaHistorico,
    TipoCampoExtra,
    TipoDocumentoConvocatoria,
)

# Archivos que se pueden adjuntar a una convocatoria (formatos oficiales y reglas).
EXTENSIONES_DOCUMENTO_CONVOCATORIA = (".pdf", ".docx", ".xlsx", ".jpg", ".jpeg", ".png")
_FECHAS_CONVOCATORIA = ("fecha_publicacion", "apertura_recepcion", "cierre_recepcion", "fecha_resultados")
_NOMBRES_FECHA = {
    "fecha_publicacion": "publicación", "apertura_recepcion": "apertura de recepción",
    "cierre_recepcion": "cierre de recepción", "fecha_resultados": "resultados",
}


def _archivo_reglas_de(clave):
    ruta = settings.REGLAS_DIR / f"{clave}.json"
    return ruta if ruta.exists() else None


def leer_reglas_json(programa, ejercicio=None):
    """Devuelve el diccionario de reglas del programa (desde ``reglas/<CLAVE>.json`` o ``ejercicio.datos``)."""
    ruta = _archivo_reglas_de(programa.clave)
    if ruta is not None:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    if ejercicio is not None and ejercicio.datos:
        return ejercicio.datos
    return {}


def programa_tiene_reglas(programa, ejercicio=None):
    if ejercicio is not None and ejercicio.tiene_reglas:
        return True
    if _archivo_reglas_de(programa.clave) is not None:
        return True
    return Ejercicio.objects.filter(programa=programa, reglas_cargadas__isnull=False).exists()


def _parse_fecha(valor):
    if not valor:
        return None
    if isinstance(valor, date):
        return valor
    try:
        return date.fromisoformat(str(valor)[:10])
    except ValueError:
        return None


def _texto(valor, maximo, etiqueta, obligatorio=False):
    """Texto recortado; error claro si falta o pasa del largo de su columna (en vez de un error de base de datos)."""
    texto = (valor or "").strip()
    if obligatorio and not texto:
        raise ValidationError(f"{etiqueta} es obligatorio.")
    if len(texto) > maximo:
        raise ValidationError(f"{etiqueta} no puede exceder {maximo} caracteres.")
    return texto


def _orden(valor, etiqueta="El orden"):
    texto = str(valor if valor is not None else "").strip()
    if not texto:
        return 0
    if not texto.isdigit():
        raise ValidationError(f"{etiqueta} debe ser un número entero de 0 en adelante.")
    return int(texto)


def _fecha_capturada(valor, nombre):
    """Fecha de un formulario: vacía es None; mal escrita es error (antes se guardaba vacía sin avisar)."""
    if valor in (None, ""):
        return None
    fecha = _parse_fecha(valor)
    if fecha is None:
        raise ValidationError(f"La fecha de {_NOMBRES_FECHA.get(nombre, nombre)} no es válida: escríbala como AAAA-MM-DD.")
    return fecha


def prellenar_desde_reglas(programa, anio=2026):
    """Lee ``reglas/<CLAVE>.json`` y devuelve los campos sugeridos con el numeral de cada dato."""
    ejercicio = Ejercicio.objects.filter(programa=programa, anio=anio).first()
    reglas = leer_reglas_json(programa, ejercicio)
    if not reglas:
        raise ValidationError(
            f"El programa {programa.clave} no tiene archivo de reglas cargado (reglas/{programa.clave}.json)."
        )

    # Resumen
    definicion = reglas.get("definicion") or {}
    if isinstance(definicion, dict):
        resumen = definicion.get("texto") or definicion.get("objetivo") or programa.descripcion or programa.nombre
        num_def = definicion.get("numeral") or ""
        if num_def:
            resumen = f"{resumen} (ROP {num_def})."
    else:
        resumen = str(definicion or programa.descripcion or programa.nombre)

    # Quién puede solicitar
    pob = reglas.get("poblacion_objetivo") or {}
    lineas_puede = []
    if isinstance(pob, dict) and pob.get("texto"):
        num = f" (ROP {pob['numeral']})" if pob.get("numeral") else ""
        lineas_puede.append(f"{pob['texto']}{num}")
    elif isinstance(pob, str) and pob:
        lineas_puede.append(pob)
    tipos = reglas.get("tipos_persona") or []
    if tipos:
        nombres = ", ".join(t.get("nombre", "") for t in tipos if t.get("nombre"))
        if nombres:
            lineas_puede.append(f"Tipos de persona admitidos: {nombres}.")
    quien_puede = "\n".join(lineas_puede)

    # Quién no puede (inelegibles)
    inelegibles = reglas.get("inelegibles") or []
    lineas_no = []
    for item in inelegibles:
        if isinstance(item, dict):
            texto = item.get("texto", "").strip()
            num = item.get("numeral", "").strip()
            if texto:
                lineas_no.append(f"- {texto}" + (f" (ROP {num})" if num else ""))
        elif item:
            lineas_no.append(f"- {item}")
    quien_no_puede = "\n".join(lineas_no)

    # Qué apoya y montos
    montos = reglas.get("montos") or []
    lineas_montos = []
    for m in montos:
        if not isinstance(m, dict):
            continue
        concepto = m.get("concepto", "").strip()
        monto = m.get("monto")
        unidad = m.get("unidad", "").strip()
        num = m.get("numeral", "").strip()
        if monto is not None:
            try:
                monto_txt = f"${float(monto):,.2f}"
            except (TypeError, ValueError):
                monto_txt = str(monto)
            renglon = f"- {concepto}: {monto_txt} {unidad}".strip()
        else:
            renglon = f"- {concepto}"
        if num:
            renglon += f" (ROP {num})"
        lineas_montos.append(renglon)
    que_apoya = "\n".join(lineas_montos)

    # Superficie
    sup = reglas.get("superficie") or {}
    partes_sup = []
    if isinstance(sup, dict):
        if sup.get("minima_ha") is not None:
            partes_sup.append(f"Mínima: {sup['minima_ha']} ha")
        if sup.get("maxima_ha") is not None:
            partes_sup.append(f"Máxima: {sup['maxima_ha']} ha")
        if sup.get("nota"):
            partes_sup.append(str(sup["nota"]))
        if sup.get("numeral"):
            partes_sup.append(f"(ROP {sup['numeral']})")
    if not partes_sup:
        superficie_texto = "No aplica superficie (programa sin polígono)." if not programa.usa_poligono else ""
    else:
        superficie_texto = ". ".join(partes_sup)

    # Obligaciones principales y causas de cancelación
    obligs = reglas.get("obligaciones") or []
    lineas_ob = []
    for ob in obligs[:6]:
        if isinstance(ob, dict) and ob.get("texto"):
            num = f" (ROP {ob['numeral']})" if ob.get("numeral") else ""
            lineas_ob.append(f"- {ob['texto']}{num}")
    lineas_ob.append("El trámite es gratuito. Este programa es público, ajeno a cualquier partido político.")
    obligaciones = "\n".join(lineas_ob)

    # Fechas del calendario de convocatoria
    fecha_pub = apertura = cierre = fecha_res = None
    for ev in reglas.get("calendario_convocatoria") or []:
        if not isinstance(ev, dict):
            continue
        nombre_ev = (ev.get("evento") or "").lower()
        ini = _parse_fecha(ev.get("inicio"))
        fin = _parse_fecha(ev.get("fin"))
        if "publicación de la convocatoria" in nombre_ev and ini and not fecha_pub:
            fecha_pub = ini
        elif ("recepción" in nombre_ev or "ventanilla" in nombre_ev) and ini:
            apertura = apertura or ini
            cierre = cierre or fin or ini
        elif "resultados" in nombre_ev and ini:
            fecha_res = fecha_res or fin or ini
    if not apertura and ejercicio and ejercicio.fecha_inicio:
        apertura = ejercicio.fecha_inicio
    if not cierre and ejercicio and ejercicio.fecha_fin:
        cierre = ejercicio.fecha_fin

    return {
        "titulo": f"Convocatoria {anio} · {programa.nombre}",
        "resumen": resumen,
        "quien_puede": quien_puede,
        "quien_no_puede": quien_no_puede,
        "que_apoya": que_apoya,
        "superficie_texto": superficie_texto,
        "obligaciones": obligaciones,
        "fecha_publicacion": fecha_pub,
        "apertura_recepcion": apertura,
        "cierre_recepcion": cierre,
        "fecha_resultados": fecha_res,
    }


@registra_usuario
def guardar_programa(
    actor, programa=None, *, clave, nombre, usa_poligono=True, descripcion="", activo=True, nombres_historicos=None,
):
    clave = (clave or "").strip().upper()
    nombre = (nombre or "").strip()
    if not clave or not nombre:
        raise ValidationError("La clave y el nombre del programa son obligatorios.")
    if len(clave) > 20:
        raise ValidationError("La clave del programa no puede exceder 20 caracteres.")
    if len(nombre) > 200:
        raise ValidationError("El nombre del programa no puede exceder 200 caracteres.")
    dup = Programa.objects.filter(clave=clave)
    if programa is not None:
        dup = dup.exclude(pk=programa.pk)
    if dup.exists():
        raise ValidationError(f"Ya existe un programa con la clave «{clave}».")
    if programa is not None and clave != programa.clave and (
        programa.ejercicios.exists() or programa.convocatorias.exists() or _archivo_reglas_de(programa.clave)
    ):
        raise ValidationError(
            f"La clave «{programa.clave}» no se puede cambiar: el programa ya tiene ejercicios, convocatorias o reglas "
            f"(reglas/{programa.clave}.json) ligados a ella. Cambie solo el nombre o la descripción."
        )

    with transaction.atomic():
        if programa is None:
            programa = Programa(
                clave=clave, nombre=nombre, usa_poligono=bool(usa_poligono),
                descripcion=(descripcion or "").strip(), activo=bool(activo),
            )
            programa._change_reason = "Alta de programa"
            programa.save()
        else:
            programa.clave = clave
            programa.nombre = nombre
            programa.usa_poligono = bool(usa_poligono)
            programa.descripcion = (descripcion or "").strip()
            programa.activo = bool(activo)
            programa._change_reason = "Edición de programa"
            programa.save()
        if nombres_historicos is not None:
            for item in nombres_historicos:
                nom = (item.get("nombre") or "").strip()
                if nom:
                    ProgramaHistorico.objects.get_or_create(
                        programa=programa,
                        nombre=nom,
                        defaults={"anios": (item.get("anios") or "").strip(), "nota": (item.get("nota") or "").strip()},
                    )
    return programa


@registra_usuario
def eliminar_o_desactivar_programa(actor, programa):
    """Si el programa tiene ejercicios registrados solo se desactiva; si no tiene ejercicios ni convocatorias, se elimina."""
    if programa.ejercicios.exists() or programa.convocatorias.exists():
        programa.activo = False
        programa._change_reason = "Desactivación de programa con historial"
        programa.save()
        return "desactivado"
    programa.delete()
    return "eliminado"


def convocatoria_de(ejercicio):
    return (Convocatoria.objects.filter(programa_id=ejercicio.programa_id, anio=ejercicio.anio)
            .select_related("ejercicio").first())


def motivo_sin_recepcion(ejercicio, fecha=None):
    """Por qué la convocatoria del ejercicio no recibe solicitudes ese día (W-63); vacío si las recibe o si el ejercicio
    todavía no tiene convocatoria registrada. Solo detiene solicitudes nuevas: las ya recibidas siguen su trámite."""
    convocatoria = convocatoria_de(ejercicio)
    return convocatoria.motivo_sin_recepcion(fecha) if convocatoria else ""


def validar_reglas_para_recepcion(convocatoria):
    """Un programa sin reglas cargadas puede publicar convocatoria informativa, pero NO abrir recepción en el sistema."""
    if (
        convocatoria.estado == EstadoConvocatoria.PUBLICADA
        and convocatoria.abre_recepcion
        and not programa_tiene_reglas(convocatoria.programa, convocatoria.ejercicio)
    ):
        raise ValidationError(
            f"El programa «{convocatoria.programa.clave}» no tiene reglas cargadas (reglas/{convocatoria.programa.clave}.json). "
            "Puede publicar la convocatoria solo como informativa (desmarque «Abrir recepción en el sistema»), "
            "pero no abrir la recepción hasta cargar sus reglas."
        )


@registra_usuario
def guardar_convocatoria(actor, convocatoria=None, *, programa, anio, titulo, estado, abre_recepcion=True, **campos):
    titulo = _texto(titulo, 250, "El título de la convocatoria", obligatorio=True)
    try:
        anio = int(anio)
    except (TypeError, ValueError):
        raise ValidationError("El año de la convocatoria debe ser numérico.")
    if not 2000 <= anio <= 2100:
        raise ValidationError("El año de la convocatoria debe estar entre 2000 y 2100.")
    if estado not in set(EstadoConvocatoria.values):
        raise ValidationError("Estado de convocatoria no válido.")
    repetida = Convocatoria.objects.filter(programa=programa, anio=anio)
    if convocatoria is not None:
        repetida = repetida.exclude(pk=convocatoria.pk)
    if repetida.exists():
        raise ValidationError(
            f"Ya existe una convocatoria de {programa.clave} para {anio}: edítela o duplíquela en lugar de crear otra."
        )
    fechas = {f: _fecha_capturada(campos[f], f) for f in _FECHAS_CONVOCATORIA if f in campos}
    apertura = fechas.get("apertura_recepcion", getattr(convocatoria, "apertura_recepcion", None))
    cierre = fechas.get("cierre_recepcion", getattr(convocatoria, "cierre_recepcion", None))
    if apertura and cierre and cierre < apertura:
        raise ValidationError("La fecha de cierre de recepción no puede ser anterior a la de apertura.")

    ejercicio = Ejercicio.objects.filter(programa=programa, anio=anio).first()
    with transaction.atomic():
        if convocatoria is None:
            convocatoria = Convocatoria(
                programa=programa, ejercicio=ejercicio, anio=anio, titulo=titulo,
                estado=estado, abre_recepcion=bool(abre_recepcion), creada_por=actor,
            )
            convocatoria._change_reason = "Alta de convocatoria"
        else:
            convocatoria.programa = programa
            convocatoria.ejercicio = ejercicio or convocatoria.ejercicio
            convocatoria.anio = anio
            convocatoria.titulo = titulo
            convocatoria.estado = estado
            convocatoria.abre_recepcion = bool(abre_recepcion)
            convocatoria._change_reason = "Actualización de convocatoria"

        for campo in (
            "fecha_publicacion", "apertura_recepcion", "cierre_recepcion", "fecha_resultados",
            "fechas_demostracion", "resumen", "quien_puede", "quien_no_puede", "que_apoya",
            "superficie_texto", "obligaciones", "donde_entrega", "contacto",
        ):
            if campo in campos:
                val = campos[campo]
                if campo in _FECHAS_CONVOCATORIA:
                    val = fechas[campo]
                setattr(convocatoria, campo, val)

        validar_reglas_para_recepcion(convocatoria)
        convocatoria.save()
    return convocatoria


@registra_usuario
def cambiar_estado_convocatoria(actor, convocatoria, nuevo_estado):
    if nuevo_estado not in set(EstadoConvocatoria.values):
        raise ValidationError("Estado de convocatoria no válido.")
    convocatoria.estado = nuevo_estado
    validar_reglas_para_recepcion(convocatoria)
    convocatoria._change_reason = f"Cambio de estado a {nuevo_estado}"
    convocatoria.save()
    return convocatoria


@registra_usuario
def eliminar_o_archivar_convocatoria(actor, convocatoria):
    """Una convocatoria sin solicitudes se borra; con solicitudes solo se archiva."""
    if convocatoria.tiene_solicitudes:
        convocatoria.estado = EstadoConvocatoria.ARCHIVADA
        convocatoria._change_reason = "Archivada (cuenta con solicitudes registradas)"
        convocatoria.save()
        return "archivada"
    convocatoria.delete()
    return "eliminada"


@registra_usuario
def duplicar_siguiente_anio(actor, convocatoria):
    """Duplica la convocatoria al año siguiente en borrador y genera su Ejercicio proyectado si tiene reglas."""
    siguiente_anio = convocatoria.anio + 1
    if Convocatoria.objects.filter(programa=convocatoria.programa, anio=siguiente_anio).exists():
        raise ValidationError(f"Ya existe una convocatoria de {convocatoria.programa.clave} para {siguiente_anio}.")

    with transaction.atomic():
        nuevo_ej = Ejercicio.objects.filter(programa=convocatoria.programa, anio=siguiente_anio).first()
        if nuevo_ej is None and convocatoria.ejercicio_id and convocatoria.ejercicio.tiene_reglas:
            nuevo_ej = generar_ejercicio(convocatoria.programa, siguiente_anio, desde=convocatoria.anio)

        def mover_anio(f):
            if not f:
                return None
            try:
                return f.replace(year=siguiente_anio)
            except ValueError:
                return f.replace(year=siguiente_anio, day=28)

        nueva = Convocatoria(
            programa=convocatoria.programa,
            ejercicio=nuevo_ej,
            anio=siguiente_anio,
            titulo=convocatoria.titulo.replace(str(convocatoria.anio), str(siguiente_anio)),
            estado=EstadoConvocatoria.BORRADOR,
            abre_recepcion=convocatoria.abre_recepcion,
            fecha_publicacion=mover_anio(convocatoria.fecha_publicacion),
            apertura_recepcion=mover_anio(convocatoria.apertura_recepcion),
            cierre_recepcion=mover_anio(convocatoria.cierre_recepcion),
            fecha_resultados=mover_anio(convocatoria.fecha_resultados),
            fechas_demostracion=False,
            resumen=convocatoria.resumen,
            quien_puede=convocatoria.quien_puede,
            quien_no_puede=convocatoria.quien_no_puede,
            que_apoya=convocatoria.que_apoya,
            superficie_texto=convocatoria.superficie_texto,
            obligaciones=convocatoria.obligaciones,
            donde_entrega=convocatoria.donde_entrega,
            contacto=convocatoria.contacto,
            creada_por=actor,
        )
        nueva._change_reason = f"Duplicada desde {convocatoria.anio}"
        nueva.save()

        for b in convocatoria.bloques.all():
            BloqueConvocatoria.objects.create(
                convocatoria=nueva, titulo=b.titulo, contenido_md=b.contenido_md, es_faq=b.es_faq, orden=b.orden,
            )
        for c in convocatoria.campos_extra.all():
            CampoExtra.objects.create(
                convocatoria=nueva, clave=c.clave, etiqueta=c.etiqueta, tipo=c.tipo, valor=c.valor, orden=c.orden,
            )
        for d in convocatoria.documentos.all():
            DocumentoConvocatoria.objects.create(
                convocatoria=nueva, tipo=d.tipo, titulo=d.titulo, url_oficial=d.url_oficial,
                formato_archivo=d.formato_archivo, tamano_texto=d.tamano_texto, orden=d.orden,
            )
    return nueva


@registra_usuario
def agregar_bloque(actor, convocatoria, *, titulo, contenido, es_faq=False, orden=0):
    """Bloque libre o pregunta frecuente de la ficha pública (el Markdown se escapa al mostrarse)."""
    titulo = _texto(titulo, 200, "El título del bloque", obligatorio=True)
    contenido = (contenido or "").strip()
    if not contenido:
        raise ValidationError("El contenido del bloque es obligatorio.")
    return BloqueConvocatoria.objects.create(
        convocatoria=convocatoria, titulo=titulo, contenido_md=contenido, es_faq=bool(es_faq),
        orden=_orden(orden, "El orden del bloque"),
    )


@registra_usuario
def agregar_documento(actor, convocatoria, *, tipo, titulo, url_oficial="", archivo=None, formato="", tamano="", orden=0):
    """Documento oficial: enlace web (solo http o https, porque se publica como enlace) o archivo revisado."""
    if tipo not in set(TipoDocumentoConvocatoria.values):
        raise ValidationError("Tipo de documento no válido.")
    titulo = _texto(titulo, 250, "El título del documento", obligatorio=True)
    url_oficial = (url_oficial or "").strip()
    if not url_oficial and not archivo:
        raise ValidationError("Indique una URL oficial o adjunte el archivo del documento.")
    if url_oficial:
        if len(url_oficial) > 500:
            raise ValidationError("La URL del documento no puede exceder 500 caracteres.")
        try:
            URLValidator(schemes=["http", "https"])(url_oficial)
        except ValidationError:
            raise ValidationError("La URL del documento debe ser una dirección web completa que empiece con http:// o https://.")
    if archivo:
        archivos.exigir_formato(archivo, EXTENSIONES_DOCUMENTO_CONVOCATORIA, f"Documento «{titulo}»")
    return DocumentoConvocatoria.objects.create(
        convocatoria=convocatoria, tipo=tipo, titulo=titulo, url_oficial=url_oficial, archivo=archivo or None,
        formato_archivo=_texto(formato, 20, "El formato del documento").upper(),
        tamano_texto=_texto(tamano, 40, "El tamaño del documento"),
        orden=_orden(orden, "El orden del documento"),
    )


@registra_usuario
def guardar_campo_extra(actor, convocatoria, *, clave, etiqueta, tipo=TipoCampoExtra.TEXTO, valor=""):
    """Campo adicional de la ficha (se reemplaza si la clave ya existe en la convocatoria)."""
    clave = _texto(clave, 60, "La clave del campo extra", obligatorio=True)
    etiqueta = _texto(etiqueta, 150, "La etiqueta del campo extra", obligatorio=True)
    if tipo not in set(TipoCampoExtra.values):
        raise ValidationError("Tipo de campo no válido.")
    campo, _ = CampoExtra.objects.update_or_create(
        convocatoria=convocatoria, clave=clave,
        defaults={"etiqueta": etiqueta, "tipo": tipo, "valor": (valor or "").strip()},
    )
    return campo
