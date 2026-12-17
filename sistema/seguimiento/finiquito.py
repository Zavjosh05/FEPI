"""HU-6.3 · Constancia de finiquito del expediente (D-174).

Último documento del expediente: se genera cuando el área responsable ya cerró el expediente (``CierreExpediente``) y hace constar,
en la forma de un acta de finiquito:

- las partes (PROBOSQUE, por su Delegación y su área responsable, y la persona beneficiaria), el contrato y el programa;
- los resultados finales (aprobado, verificado, pagado, reintegrado y liberado);
- si la persona **cumplió** o **no cumplió** con el programa, y con qué tipo de cierre;
- las **obligaciones pendientes** (avisos de omisión sin subsanar, señalamientos sin atender, requerimientos de devolución sin
  depositar, ministraciones por pagar y diferencias de los resultados), o que no queda ninguna;
- lugar, fecha y hora, cláusulas de finiquito y las firmas de las partes, con dos testigos.

No guarda nada: el PDF se calcula en cada descarga con los datos del cierre, así que no requiere migraciones.
"""
from django.template.loader import render_to_string
from django.utils import timezone

from ejecucion import verificacion
from nucleo import acuses

from . import cierre as srv
from .models import EstadoRequerimiento

TIPO_CUMPLE = "con_resultados"


def disponible(expediente):
    """Solo al final: cuando el expediente ya tiene su cierre."""
    return getattr(expediente, "cierre", None) is not None


def obligaciones_pendientes(expediente):
    """Lista de textos con lo que la persona beneficiaria aún debe atender (vacía si no hay nada pendiente)."""
    pendientes = []
    for aviso in expediente.avisos_omision.filter(subsanada_en__isnull=True).order_by("creado_en"):
        pendientes.append(f"Aviso de omisión sin subsanar ({aviso.omisiones.strip()[:200]}); vence el "
                          f"{aviso.vence:%d/%m/%Y}.")
    for s in expediente.senalamientos.filter(atendido_en__isnull=True).order_by("creado_en"):
        pendientes.append(f"Señalamiento sin atender: {s.descripcion.strip()[:200]}")
    for req in expediente.requerimientos.filter(estado__in=(EstadoRequerimiento.POR_EMITIR, EstadoRequerimiento.EMITIDO)):
        pendientes.append(f"Requerimiento de devolución sin depositar ({req.get_estado_display()}): {req.motivo}.")
    c = getattr(expediente, "cierre", None)
    if c is None or c.tipo == TIPO_CUMPLE:
        faltan = verificacion.ministraciones_pendientes(expediente)
        if faltan:
            pendientes.append(f"Ministración {faltan[0]} por pagar.")
    for d in srv.comprobar_expediente(expediente):
        pendientes.append(f"{d['nombre']}: {d['detalle']}")
    return pendientes


def obligaciones_contrato(expediente, cumplio, pendientes):
    """Listado final de las obligaciones del contrato de la persona beneficiaria (y del núcleo agrario en PEG), las mismas del
    anexo de derechos y obligaciones del contrato (``reglas/<CLAVE>.json``), con su situación al cierre:

    - «Cumplida»: cierre con resultados y sin obligaciones pendientes;
    - «Cumplida, con pendientes del apartado IV»: cierre con resultados pero con algo por atender;
    - «No cumplida»: el apoyo se canceló o terminó sin concluir las actividades."""
    from contrato.clausulas import datos_contrato

    reglas = expediente.ejercicio.datos or {}
    if cumplio and not pendientes:
        situacion, clase = "Cumplida", "ok"
    elif cumplio:
        situacion, clase = "Cumplida, con pendientes del apartado IV", "pend"
    else:
        situacion, clase = "No cumplida", "no"
    obligado = "Persona Guardabosque" if expediente.programa.clave == "PEG" else "Persona beneficiaria"
    filas = [{"parte": obligado, "numeral": o.get("numeral", ""), "texto": o.get("texto", ""), "situacion": situacion,
              "clase": clase} for o in reglas.get("obligaciones", [])]
    if expediente.programa.clave == "PEG":
        nucleo = datos_contrato()["partes"].get("nucleo_peg") or {}
        filas += [{"parte": nucleo.get("nombre", "Núcleo agrario"), "numeral": o.get("numeral", ""), "texto": o.get("texto", ""),
                   "situacion": situacion, "clase": clase} for o in nucleo.get("obligaciones", [])]
    return filas


def graduacion(expediente, cumplio, pendientes):
    """Graduación de la persona beneficiaria (numeral 8.2 de las reglas de cada programa, ``datos/seguimiento.json``) con su
    situación al cierre: concluida si el expediente se cerró con resultados y sin obligaciones pendientes; en PEG, además, se
    completa con el acuerdo del CASPEG que cierra el programa en el ejercicio. ``None`` si el programa no la trae."""
    cfg = (srv.datos_cierre().get("graduacion") or {}).get("programas", {}).get(expediente.programa.clave)
    if not cfg:
        return None
    if not cumplio:
        situacion, clase = "No procede: el apoyo se canceló o terminó sin concluir las actividades comprometidas.", "no"
    elif pendientes:
        situacion, clase = "Pendiente: quedan las obligaciones del apartado IV por atender.", "pend"
    elif cfg.get("requiere_acuerdo_comite"):
        situacion, clase = ("Proceso cumplido; la graduación se completa cuando el CASPEG sesione y acuerde el cierre del PEG "
                            "en el ejercicio."), "pend"
    else:
        situacion, clase = "Concluida: la persona beneficiaria se gradúa del programa.", "ok"
    return {**cfg, "situacion": situacion, "clase": clase, "concluida": clase == "ok"}


def contexto(expediente, usuario=None, momento=None):
    c = expediente.cierre
    fila = srv.resultado_expediente(expediente)
    pendientes = obligaciones_pendientes(expediente)
    cumplio = c.tipo == TIPO_CUMPLE
    contrato = getattr(expediente, "contrato", None)
    delegacion = expediente.delegacion
    municipio = getattr(getattr(delegacion, "municipio", None), "nombre", "") or expediente.predio.municipio.nombre
    lugar = ", ".join(p for p in (delegacion.sede or delegacion.nombre, municipio, "Estado de México") if p)
    return {
        "exp": expediente, "programa": expediente.programa, "ejercicio": expediente.ejercicio, "cierre": c, "fila": fila,
        "beneficiaria": expediente.beneficiaria, "contrato": contrato, "delegacion": delegacion,
        "cerrado_por": c.cerrado_por, "area": getattr(c.cerrado_por, "unidad", None),
        "cumplio": cumplio, "pendientes": pendientes, "tipo_cierre": srv.datos_cierre()["cierre_expediente"]["tipos"][c.tipo],
        "fundamento": srv.datos_cierre()["cierre_expediente"]["fundamento"], "lugar": lugar,
        "fecha_cierre": timezone.localtime(c.cerrado_en), "emitido": timezone.localtime(momento or timezone.now()),
        "usuario": usuario, "obligaciones": obligaciones_contrato(expediente, cumplio, pendientes), "graduacion": graduacion(expediente, cumplio, pendientes),
    }


def generar_pdf(expediente, usuario=None, momento=None):
    html = render_to_string("seguimiento/cierre/finiquito_pdf.html", contexto(expediente, usuario, momento))
    return acuses._pdf(html)


def nombre_archivo(expediente):
    return f"Constancia_de_finiquito-{expediente.folio}.pdf"
