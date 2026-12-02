"""Ejercicios de años futuros: el programa de un año nuevo a partir de las reglas de un año anterior.

Cada programa se opera por ejercicio (programa + año) con sus propias reglas. Mientras no se publiquen las Reglas de
Operación del año nuevo, ``generar_ejercicio`` crea su ejercicio copiando el del año anterior: tipos de persona,
modalidades, requisitos (con sus tipos de persona y modalidades), plazos, formatos, montos y ministraciones. Cada fecha se
recorre al año nuevo (mismo día y mes; el 29 de febrero pasa al 28), también el inicio y el fin del programa y las del
calendario de la Convocatoria, y el ejercicio queda marcado como proyectado (``generado_de`` y ``vigencia_supuesta``) y
**en preparación** (``vigente=False``): no aparece en el registro de solicitudes hasta que se active.

Cuando se publiquen las ROP del año nuevo, su archivo ``reglas/<CLAVE>_<AAAA>.json`` se carga encima (``cargar_reglas``)
y sustituye lo proyectado. Mientras tanto, los plazos y montos se ajustan en la administración.
"""
import re
from datetime import date

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Ejercicio, Formato, Ministracion, Modalidad, MontoApoyo, Plazo, Programa, Requisito, TipoPersona

FECHA = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")


def mover_fecha(fecha, anios):
    """La misma fecha ``anios`` años después (el 29 de febrero pasa al 28 si el año nuevo no es bisiesto)."""
    if fecha is None:
        return None
    try:
        return fecha.replace(year=fecha.year + anios)
    except ValueError:
        return fecha.replace(year=fecha.year + anios, day=28)


def _mover_texto(texto, anio_origen, anios):
    """Recorre las fechas AAAA-MM-DD de un texto y cambia el año de origen por el nuevo («hasta el 27 de marzo de 2026»)."""
    if not isinstance(texto, str) or not texto:
        return texto

    def fecha(m):
        return mover_fecha(date(int(m.group(1)), int(m.group(2)), int(m.group(3))), anios).isoformat()

    texto = FECHA.sub(fecha, texto)
    return re.sub(rf"\b{anio_origen}\b", str(anio_origen + anios), texto)


def _mover_datos(valor, anios):
    """Recorre las fechas AAAA-MM-DD de una estructura JSON (no toca el resto del texto: cita las ROP de su año)."""
    if isinstance(valor, dict):
        return {k: _mover_datos(v, anios) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_mover_datos(v, anios) for v in valor]
    if isinstance(valor, str) and FECHA.fullmatch(valor):
        y, m, d = map(int, valor.split("-"))
        return mover_fecha(date(y, m, d), anios).isoformat()
    return valor


def ejercicio_base(programa, anio):
    """El ejercicio con reglas más reciente del programa anterior a ``anio``."""
    return (Ejercicio.objects.filter(programa=programa, anio__lt=anio, reglas_cargadas__isnull=False)
            .order_by("-anio").first())


@transaction.atomic
def generar_ejercicio(programa, anio, desde=None, vigente=False):
    """Crea el ejercicio ``anio`` del programa copiando las reglas de ``desde`` (por omisión, el más reciente anterior).

    ``programa`` es un ``Programa`` o su clave. Si el año ya existe sin reglas (lo crea la carga de catálogos para el
    ejercicio vigente), se llena; si ya tiene reglas, no se toca."""
    if isinstance(programa, str):
        programa = Programa.objects.get(clave=programa)
    anio = int(anio)
    origen = (Ejercicio.objects.get(programa=programa, anio=int(desde)) if desde else ejercicio_base(programa, anio))
    if origen is None or not origen.tiene_reglas:
        raise ValidationError(f"{programa.clave} no tiene un ejercicio anterior a {anio} con reglas cargadas para copiar.")
    if origen.anio == anio:
        raise ValidationError("El año nuevo debe ser distinto del de origen.")
    nuevo, creado = Ejercicio.objects.select_for_update().get_or_create(programa=programa, anio=anio, defaults={"vigente": vigente})
    if not creado and nuevo.tiene_reglas:
        raise ValidationError(f"{nuevo} ya tiene reglas (cargadas el {timezone.localtime(nuevo.reglas_cargadas):%d/%m/%Y}): "
                              "no se generan encima.")
    anios = anio - origen.anio
    datos = _mover_datos(origen.datos, anios)
    datos["generado"] = {"desde": origen.anio, "en": timezone.now().isoformat(timespec="seconds"),
                         "nota": f"Reglas de {origen} proyectadas a {anio}: fechas recorridas {anios} año(s). Revisar contra "
                                 f"las Reglas de Operación {anio} cuando se publiquen."}
    datos["ejercicio"] = anio
    nuevo.vigente = vigente
    nuevo.fuente = f"Proyección de {origen} ({origen.fuente})"[:2000]
    nuevo.archivo_reglas = ""
    nuevo.datos = datos
    nuevo.fecha_inicio = mover_fecha(origen.fecha_inicio, anios) or date(anio, 1, 1)
    nuevo.fecha_fin = mover_fecha(origen.fecha_fin, anios) or date(anio, 12, 31)
    nuevo.vigencia_supuesta = True
    nuevo.generado_de = origen
    nuevo.reglas_cargadas = timezone.now()
    nuevo.save()

    tipos = {t.pk: TipoPersona.objects.create(ejercicio=nuevo, clave=t.clave, nombre=t.nombre, fundamento=t.fundamento,
                                              orden=t.orden)
             for t in origen.tipos_persona.filter(vigente=True)}
    modalidades = {m.pk: Modalidad.objects.create(
        ejercicio=nuevo, clave=m.clave, nombre=m.nombre, descripcion=m.descripcion, fundamento=m.fundamento,
        seleccionable=m.seleccionable, orden=m.orden) for m in origen.modalidades.filter(vigente=True)}
    for r in origen.requisitos.filter(vigente=True).prefetch_related("tipos_persona", "modalidades"):
        copia = Requisito.objects.create(
            ejercicio=nuevo, clave=r.clave, texto=r.texto, aplica_en_refrendo=r.aplica_en_refrendo,
            es_documento_legal=r.es_documento_legal, requiere_documento=r.requiere_documento, opcional=r.opcional,
            condicion=r.condicion, nota_refrendo=r.nota_refrendo, formato=r.formato, fundamento=r.fundamento,
            linea_rop=r.linea_rop, orden=r.orden)
        copia.tipos_persona.set([tipos[t.pk] for t in r.tipos_persona.all()])
        copia.modalidades.set([modalidades[m.pk] for m in r.modalidades.all()])
    for p in origen.plazos.all():
        Plazo.objects.create(
            ejercicio=nuevo, clave=p.clave, descripcion=_mover_texto(p.descripcion, origen.anio, anios),
            cantidad=p.cantidad, unidad=p.unidad, fecha_fin=mover_fecha(p.fecha_fin, anios),
            corre_desde=_mover_texto(p.corre_desde, origen.anio, anios), responsable=p.responsable,
            fundamento=p.fundamento, linea_rop=p.linea_rop, datos=_mover_datos(p.datos, anios))
    for f in origen.formatos.all():
        Formato.objects.create(ejercicio=nuevo, clave=f.clave, nombre=f.nombre, uso=f.uso, linea_rop=f.linea_rop, orden=f.orden)
    for m in origen.montos.all():
        MontoApoyo.objects.create(ejercicio=nuevo, concepto=m.concepto, monto=m.monto, unidad=m.unidad,
                                  modalidad=modalidades.get(m.modalidad_id), fundamento=m.fundamento,
                                  datos=_mover_datos(m.datos, anios))
    for m in origen.ministraciones.all():
        Ministracion.objects.create(ejercicio=nuevo, numero=m.numero, porcentaje=m.porcentaje, regimen=m.regimen,
                                    condicion=m.condicion, fundamento=m.fundamento, supuesto=m.supuesto)
    return nuevo
