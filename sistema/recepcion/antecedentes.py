"""Búsqueda y evaluación de antecedentes de años anteriores (Paso 07, Punto 2).

Las reglas de cada programa se leen de ``datos/formularios_programas.json → reglas_seguimiento`` y citan
el numeral de las ROP 2026 en cada resultado positivo o negativo.
"""
from datetime import date
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from nucleo import plazos
from nucleo.catalogos import datos_formularios
from nucleo.models import Documento, Expediente, TipoDocumento
from nucleo.montos import ORDEN_APROBADA, SIN_APOYO

ESTADOS_CONCLUIDOS = {"concluida", "ejercicio_cerrado", "verificada", "pagada", "cheque_entregado"}
# Sin apoyo otorgado: rechazadas, en espera o cuyo recurso se liberó antes de recibirlo. No son antecedente de refrendo.
ESTADOS_SIN_APOYO = SIN_APOYO | {"sin_firma_en_plazo"}
ESTADOS_INCUMPLIMIENTO = {"cancelada", "en_devolucion", "reintegrada", "suspendida", "omisiones_por_subsanar"}


def reglas_seguimiento_de(clave_programa):
    cfg = datos_formularios().get("reglas_seguimiento", {})
    return cfg.get((clave_programa or "").upper(), {"permite": False, "numeral": "ROP 2026"})


def _esta_en_incumplidas(curp="", nombre=""):
    from dictamen.models import PersonaIncumplida

    q = Q()
    curp = (curp or "").strip().upper()
    nombre = (nombre or "").strip()
    if curp:
        q |= Q(curp__iexact=curp)
    if nombre:
        q |= Q(nombre__iexact=nombre)
    if not q:
        return False
    return PersonaIncumplida.objects.filter(q, activa=True).exists()


def _fecha_doc_legal(exp):
    """Obtiene la fecha más reciente de la documentación legal que obra en PROBOSQUE del expediente."""
    datos = exp.datos_solicitud or {}
    raw = datos.get("fecha_documentacion_legal")
    if raw:
        try:
            return date.fromisoformat(str(raw)[:10])
        except ValueError:
            pass
    rev = (
        exp.revisiones.filter(requisito__es_documento_legal=True, fecha_documento__isnull=False)
        .order_by("-fecha_documento")
        .first()
    )
    if rev and rev.fecha_documento:
        return rev.fecha_documento
    doc = (
        exp.documentos.filter(tipo=TipoDocumento.REQUISITO, requisito__es_documento_legal=True)
        .order_by("-fecha_entrega")
        .first()
    )
    if doc:
        return timezone.localtime(doc.fecha_entrega).date()
    return timezone.localtime(exp.fecha_recepcion).date() if exp.fecha_recepcion else None


def buscar_antecedentes(programa, *, predio=None, curp="", nombre_predio="", municipio=None, anio_actual=2026):
    """Busca solicitudes de ejercicios anteriores del mismo programa por predio o CURP del titular."""
    filtro = Q()
    if predio is not None:
        filtro |= Q(predio=predio)
    curp = (curp or "").strip().upper()
    if curp:
        filtro |= Q(solicitante__curp__iexact=curp) | Q(persona_beneficiaria__curp__iexact=curp)
    nombre_predio = (nombre_predio or "").strip()
    if nombre_predio and municipio is not None:
        filtro |= Q(predio__nombre__iexact=nombre_predio, predio__municipio=municipio)
    if not filtro:
        return []

    return describir(
        Expediente.objects.filter(ejercicio__programa=programa, ejercicio__anio__lt=anio_actual).filter(filtro))


def describir(expedientes):
    """Los datos de cada expediente anterior que usan las reglas de seguimiento, del más reciente al más antiguo."""
    qs = (
        Expediente.objects.filter(pk__in=list(expedientes.values_list("pk", flat=True)))
        .select_related("ejercicio__programa", "predio__municipio", "solicitante", "persona_beneficiaria", "estado", "modalidad")
        .prefetch_related("documentos__requisito", "poligonos", "revisiones__requisito", "solicitudes_pago__pago")
        .order_by("-ejercicio__anio", "-id")
    )
    resultados = []
    for exp in qs:
        est = exp.estado.clave
        fecha_legal = _fecha_doc_legal(exp)
        pol = exp.poligonos.filter(vigente=True).first() or exp.poligonos.first()
        # La vigencia es de cada documento: su fecha de expedición; si no se capturó, la de la documentación legal del
        # expediente y, en último caso, la de entrega.
        fechas_doc = {r.requisito_id: r.fecha_documento for r in exp.revisiones.all()}
        fecha_general = (exp.datos_solicitud or {}).get("fecha_documentacion_legal")
        docs_legales = [
            {
                "requisito_clave": d.requisito.clave if d.requisito_id else "",
                "documento": d,
                "fecha": (fechas_doc.get(d.requisito_id) or (fecha_legal if fecha_general else None)
                          or timezone.localtime(d.fecha_entrega).date()),
                "expediente_folio": exp.folio,
                "anio": exp.ejercicio.anio,
            }
            for d in exp.documentos.all()
            if d.requisito_id and d.requisito.es_documento_legal
        ]
        resultados.append({
            "expediente": exp,
            "folio": exp.folio,
            "anio": exp.ejercicio.anio,
            "concepto": exp.modalidad.nombre if exp.modalidad_id else "",
            "modalidad_clave": exp.modalidad.clave if exp.modalidad_id else "",
            "superficie_ha": exp.superficie_solicitada_ha,
            "estado_clave": est,
            "estado_nombre": exp.estado.nombre,
            "concluyo": est in ESTADOS_CONCLUIDOS,
            "incumplio": est in ESTADOS_INCUMPLIMIENTO,
            "fue_beneficiaria": exp.estado.orden >= ORDEN_APROBADA and est not in ESTADOS_SIN_APOYO,
            "recibio_pago": any(getattr(s, "pago", None) is not None for s in exp.solicitudes_pago.all()),
            "en_incumplidas": _esta_en_incumplidas(exp.solicitante.curp, exp.solicitante.nombre),
            "fecha_doc_legal": fecha_legal,
            "poligono_geom": pol.geom if pol else None,
            "docs_legales": docs_legales,
        })
    return resultados


def documentos_en_probosque_vigentes(antecedentes, *, fecha_referencia=None, max_anios=3):
    """Mapea ``req_clave -> info`` para documentos legales de expedientes previos con antigüedad <= ``max_anios``.

    ``max_anios=None``: las reglas no fijan antigüedad (PEG 8.1.2 k)."""
    hoy = fecha_referencia or timezone.localdate()
    if max_anios is None or plazos.modo_atemporal_activo():
        limite = date.min
    else:
        try:
            limite = hoy.replace(year=hoy.year - max_anios)
        except ValueError:
            limite = hoy.replace(year=hoy.year - max_anios, day=28)

    vigentes = {}
    for ant in antecedentes:
        for item in ant.get("docs_legales", []):
            clave = item["requisito_clave"]
            if clave and clave not in vigentes and item["fecha"] >= limite:
                vigentes[clave] = {
                    "documento_id": item["documento"].pk,
                    "documento_nombre": item["documento"].nombre,
                    "expediente_folio": item["expediente_folio"],
                    "anio": item["anio"],
                    "fecha": item["fecha"],
                }
    return vigentes


def _doc_vigente(fecha_doc, fecha_ref, max_anios=3):
    if fecha_doc is None or plazos.modo_atemporal_activo():
        return True
    try:
        limite = fecha_ref.replace(year=fecha_ref.year - max_anios)
    except ValueError:
        limite = fecha_ref.replace(year=fecha_ref.year - max_anios, day=28)
    return fecha_doc >= limite


def evaluar_seguimiento(
    ejercicio,
    antecedentes,
    *,
    modalidad=None,
    superficie_ha=None,
    poligono_geom=None,
    organo_vigente=True,
    organo_cambio=False,
    tiene_certificado_fsc_previo=False,
    fondos_concurrentes=False,
    anio_convenio=None,
    anio_plantacion=None,
    ptrfi_sin_cambios=True,
    fecha_referencia=None,
    curp="",
    nombre_solicitante="",
):
    """Evalúa si procede refrendo / mantenimiento / preservación / ratificación según las ROP del programa."""
    clave = ejercicio.programa.clave.upper()
    cfg = reglas_seguimiento_de(clave)
    numeral = cfg.get("numeral", "ROP 2026")
    hoy = fecha_referencia or timezone.localdate()
    anio_actual = ejercicio.anio
    folios = [a["folio"] for a in antecedentes]
    docs_prob = documentos_en_probosque_vigentes(
        antecedentes, fecha_referencia=hoy, max_anios=cfg.get("vigencia_doc_legal_anios"),
    )

    def _res(procede, motivo, *, bloquea=False, num=None, causa=""):
        return {
            "causa": causa,
            "procede": procede,
            "bloquea_solicitud": bloquea,
            "etiqueta": cfg.get("etiqueta", "Seguimiento"),
            "motivo": motivo,
            "numeral": num or numeral,
            "folios_anteriores": folios,
            "docs_en_probosque": docs_prob if procede else {},
        }

    # Verificación común: Listado de Personas Beneficiarias Incumplidas
    if _esta_en_incumplidas(curp, nombre_solicitante) or any(a.get("en_incumplidas") for a in antecedentes):
        return _res(
            False,
            f"No procede el seguimiento: la persona aparece en el Listado de Personas Beneficiarias Incumplidas (ROP {numeral}).",
            bloquea=True,
        )

    mod_clave = (getattr(modalidad, "clave", modalidad) or "").lower()
    mod_nombre = (getattr(modalidad, "nombre", "") or str(modalidad or "")).lower()

    # Conceptos a los que se limita el seguimiento (RHF: Preservación y RFI Modalidad dos; PS: mantenimiento).
    modalidades = cfg.get("modalidades")
    if modalidades and mod_clave and mod_clave not in modalidades:
        return _res(False, f"No procede: en {clave} el seguimiento no aplica a «{getattr(modalidad, 'nombre', mod_clave)}» "
                           f"(ROP {clave} {numeral}).")

    # MFS: NO hay refrendo; mismo concepto es inelegible (8.1.1.3 c); sí procede mantenimiento FSC (conceptos 13/14)
    if clave == "MFS":
        es_mant_fsc = "mantenimiento" in mod_clave or "mantenimiento" in mod_nombre
        if es_mant_fsc:
            if tiene_certificado_fsc_previo:
                return _res(
                    True,
                    "Procede mantenimiento a la certificación FSC con certificado previo vigente (ROP MFS conceptos 13 y 14).",
                    num="conceptos 13 y 14",
                )
            return _res(
                False,
                "No procede mantenimiento a la certificación FSC sin acreditar el certificado previo (ROP MFS conceptos 13 y 14).",
                num="conceptos 13 y 14",
            )
        for ant in antecedentes:
            # Una solicitud rechazada no es un beneficio: solo cuenta el apoyo otorgado o ya pagado (8.1.1.3 c).
            if not (ant["fue_beneficiaria"] or ant["recibio_pago"]):
                continue
            if ant["modalidad_clave"] and mod_clave and ant["modalidad_clave"].lower() == mod_clave:
                return _res(
                    False,
                    f"No procede: MFS no tiene refrendo y quien ya fue beneficiario del mismo concepto "
                    f"({ant['concepto'] or mod_clave}, folio {ant['folio']}) es inelegible (ROP MFS {numeral}).",
                    bloquea=True,
                )
        return _res(
            False,
            f"MFS no cuenta con refrendo: toda solicitud se registra como nueva (ROP MFS {numeral}).",
        )

    # Los demás programas continúan un apoyo recibido: una solicitud desechada, no factible, en espera, dada de baja o sin
    # concluir su trámite no es antecedente. Los fondos concurrentes de PSAHEM se acreditan con el convenio.
    if antecedentes and not antecedentes[0]["fue_beneficiaria"] and not (clave == "PSA" and fondos_concurrentes and anio_convenio):
        ant = antecedentes[0]
        return _res(False, f"No procede: la solicitud {ant['folio']} de {ant['anio']} quedó «{ant['estado_nombre']}» y no "
                           f"recibió el apoyo (ROP {clave} {numeral}).")

    # PSAHEM: fondos concurrentes CONAFOR o refrendo del año inmediato anterior con mismo polígono y doc <= 3 años
    if clave == "PSA":
        if fondos_concurrentes and anio_convenio:
            return _res(
                True,
                f"Procede en modalidad de fondos concurrentes CONAFOR (convenio {anio_convenio}, ROP PSAHEM {numeral}).",
            )
        if not antecedentes:
            return _res(False, f"No existen antecedentes de {anio_actual - 1} para refrendo de PSAHEM (ROP {numeral}).")
        ant = antecedentes[0]
        if ant["incumplio"]:
            return _res(False, f"No procede el refrendo: el antecedente {ant['folio']} registró incumplimiento (ROP PSAHEM {numeral}).")
        if ant["anio"] != anio_actual - 1:
            return _res(False, f"No procede el refrendo: debe haber sido beneficiado en {anio_actual - 1}, no en {ant['anio']} (ROP PSAHEM {numeral}).")
        if not _doc_vigente(ant["fecha_doc_legal"], hoy, 3):
            return _res(False, f"No procede reutilizar documentación legal: supera la antigüedad máxima de 3 años (ROP PSAHEM {numeral}).",
                        causa="documentos")
        if poligono_geom is not None and ant.get("poligono_geom") is not None:
            from . import geometria
            tras = geometria.traslape_pct(poligono_geom, ant["poligono_geom"])
            umbral = Decimal(str(cfg.get("umbral_traslape_poligono_pct", 80)))
            if tras < umbral:
                return _res(
                    False,
                    f"No procede el refrendo de PSAHEM: el polígono es distinto al apoyado en {ant['anio']} "
                    f"(traslape {tras} %, mínimo {umbral} %; ROP PSAHEM {numeral}).",
                )
        return _res(True, f"Procede refrendo de PSAHEM del folio {ant['folio']} ({ant['anio']}) con el mismo polígono (ROP {numeral}).")

    # CC: beneficiaria del año inmediato anterior, concluida, doc legal <= 3 años
    if clave == "CC":
        if not antecedentes:
            return _res(False, f"No existen antecedentes de {anio_actual - 1} para refrendo de CC (ROP {numeral}).")
        ant = antecedentes[0]
        if ant["incumplio"] or not ant["concluyo"]:
            return _res(
                False,
                f"No procede el refrendo de CC: el antecedente {ant['folio']} ({ant['estado_nombre']}) no concluyó las actividades comprometidas (ROP CC {numeral}).",
            )
        if ant["anio"] != anio_actual - 1:
            return _res(
                False,
                f"No procede el refrendo de CC: requiere haber sido beneficiaria del ejercicio inmediato anterior ({anio_actual - 1}) (ROP CC {numeral}).",
            )
        if not _doc_vigente(ant["fecha_doc_legal"], hoy, 3):
            return _res(
                False,
                f"No procede el refrendo de CC con documentación en archivo: su documentación legal ({ant['fecha_doc_legal']:%d/%m/%Y}) rebasa los 3 años de antigüedad (ROP CC {numeral}).",
                causa="documentos",
            )
        return _res(
            True,
            f"Procede refrendo de CC (folio {ant['folio']}, concluido en {ant['anio']}; requiere nuevo Dictamen Jurídico, ROP CC {numeral}).",
        )

    # RHF: simplificado solo si reforestación <= 3 años y superficie/PTRFI sin cambios
    if clave == "RHF":
        if not antecedentes:
            return _res(False, f"No existen antecedentes previos para refrendo simplificado de RHF (ROP {numeral}).")
        ant = antecedentes[0]
        if ant["incumplio"]:
            return _res(False, f"No procede: el antecedente {ant['folio']} presentó incumplimiento (ROP RHF {numeral}).")
        if (anio_actual - ant["anio"]) > cfg.get("max_anios_previos", 3):
            return _res(False, f"No procede: el antecedente es de {ant['anio']} y rebasa 3 años previos (ROP RHF {numeral}).")
        if not ptrfi_sin_cambios:
            return _res(False, f"No procede refrendo simplificado de RHF: el PTRFI presenta cambios respecto al anterior (ROP RHF {numeral}).")
        if superficie_ha is not None and ant["superficie_ha"] is not None:
            if abs(Decimal(str(superficie_ha)) - Decimal(str(ant["superficie_ha"]))) > Decimal("0.01"):
                return _res(
                    False,
                    f"No procede refrendo simplificado de RHF: la superficie ({superficie_ha} ha) difiere de la del PTRFI anterior "
                    f"({ant['superficie_ha']} ha; ROP RHF {numeral}).",
                )
        return _res(
            True,
            f"Procede refrendo simplificado de RHF sobre el antecedente {ant['folio']} ({ant['anio']}) sin cambios en superficie ni PTRFI (ROP RHF {numeral}).",
        )

    # PS: mantenimiento (Concepto II y III) hasta 3 años anteriores (2023-2025)
    if clave == "PS":
        anio_ref = int(anio_plantacion) if anio_plantacion else (antecedentes[0]["anio"] if antecedentes else None)
        if anio_ref is None:
            return _res(False, f"No hay antecedente de plantación apoyada en los últimos 3 años (ROP PS {numeral}).")
        if antecedentes and antecedentes[0]["incumplio"]:
            return _res(False, f"No procede mantenimiento en PS: el antecedente {antecedentes[0]['folio']} incumplió (ROP PS {numeral}).")
        if (anio_actual - anio_ref) > cfg.get("max_anios_previos", 3):
            return _res(
                False,
                f"No procede mantenimiento en PS: la plantación de {anio_ref} rebasa el máximo de 3 años anteriores (ROP PS {numeral}).",
            )
        return _res(True, f"Procede mantenimiento en PS para plantación establecida en {anio_ref} (ROP PS {numeral}).")

    # PEG: ratificación con escrito del órgano vigente; si cambió el órgano o está vencido, no procede
    if clave == "PEG":
        if not organo_vigente:
            return _res(
                False,
                "No procede: el órgano de representación del núcleo agrario se encuentra vencido a la fecha de recepción (ROP PEG 8.1.1.2).",
                bloquea=True,
                num="8.1.1.2",
            )
        if organo_cambio:
            return _res(
                False,
                "No procede la ratificación de Guardabosque: el órgano de representación cambió y deja de ser Guardabosque ratificado (ROP PEG 8.2).",
                num="8.2",
            )
        if not antecedentes:
            return _res(False, f"No existe antecedente previo del Guardabosque para ratificación (ROP PEG {numeral}).")
        ant = antecedentes[0]
        if ant["incumplio"]:
            return _res(False, f"No procede ratificación: el antecedente {ant['folio']} tuvo incumplimiento (ROP PEG {numeral}).")
        if ant["anio"] != anio_actual - 1:
            return _res(False, f"No procede la ratificación: es para el año siguiente a la participación ({anio_actual - 1}), "
                               f"y {ant['folio']} es de {ant['anio']} (ROP PEG 8.1.2 k).", num="8.1.2 k)")
        return _res(
            True,
            f"Procede ratificación del Guardabosque con escrito del órgano vigente (antecedente {ant['folio']}; ROP PEG {numeral}).",
        )

    return _res(False, f"Seguimiento no configurado para {clave}.")
