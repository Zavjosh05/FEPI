"""Servicio de la interfaz del verificador de cumplimiento (HU-8.7 · Paso 20).

- Muestra solo las verificaciones asignadas al verificador (HU-8.5) con lo comprometido por la persona beneficiaria.
- Permite capturar lista de comprobación (cumplido / parcial / no cumplido / no aplica), superficie verificada
  (directa o desde el componente de mapa del Paso 19), sobrevivencia y fotos de evidencia.
- Genera el PDF «Acta de verificación en campo» y alimenta directamente HU-4.2 (``ejecucion.verificacion``).
"""
from datetime import date
from decimal import Decimal, InvalidOperation
import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from nucleo import archivos, montos
from nucleo.acuses import emitir_acuse
from nucleo.models import Asignacion, Documento, EtapaAsignacion, Evento, Expediente, TipoDocumento, expedientes_visibles
from nucleo.trazabilidad import registra_usuario
from recepcion import campo as srv_campo, exportar_poligono, geometria

from . import verificacion

ESTADOS_COMPROBACION = (
    ("cumplido", "Cumplido"),
    ("parcial", "Parcial"),
    ("no_cumplido", "No cumplido"),
    ("no_aplica", "No aplica"),
)
EXTENSIONES_FOTO = (".jpg", ".jpeg", ".png")
MAX_BYTES_FOTO = 5 * 1024 * 1024

COMPROMISOS_POR_PROGRAMA = {
    "CC": [
        {"clave": "superficie_comprometida", "titulo": "Superficie comprometida en conservación o captura de carbono"},
        {"clave": "fo_pb_520_b", "titulo": "Actividades comprometidas en el formato FO-PB-520-B (manejo, brechas y sanidad)"},
        {"clave": "vigilancia", "titulo": "Vigilancia y protección contra incendios, plagas o tala ilegal"},
    ],
    "RHF": [
        {"clave": "ptrfi", "titulo": "Obras y acciones del Proyecto Técnico de Restauración Forestal Integral (PTRFI)"},
        {"clave": "superficie_restaurada", "titulo": "Superficie restaurada y densidad de plantación"},
        {"clave": "sobrevivencia", "titulo": "Porcentaje de sobrevivencia conforme a las Reglas de Operación"},
    ],
    "PS": [
        {"clave": "concepto_plantacion", "titulo": "Establecimiento o mantenimiento conforme al concepto aprobado"},
        {"clave": "superficie_plantada", "titulo": "Superficie trabajada y delimitación del polígono"},
        {"clave": "sobrevivencia", "titulo": "Sobrevivencia y estado fitosanitario de la plantación"},
    ],
    "PSA": [
        {"clave": "cobertura_hidrologica", "titulo": "Conservación de la cobertura forestal en la cuenca aprobada"},
        {"clave": "actividades_contrato", "titulo": "Cumplimiento de acciones de protección pactadas en el Contrato de Adhesión"},
    ],
    "MFS": [
        {"clave": "entregable_tecnico", "titulo": "Entrega y validez técnica del estudio, bitácora o certificado FSC comprometido"},
        {"clave": "actividades_contrato", "titulo": "Cumplimiento de las metas establecidas en el Contrato de Adhesión"},
    ],
}


def expedientes_de_verificador(usuario):
    """Expedientes asignados a ``usuario`` para verificación en campo (o todos los de verificación si es admin)."""
    qs = expedientes_visibles(usuario).filter(
        estado__clave__in=("en_ejecucion", "comprobacion_enviada", "verificada"),
    ).exclude(ejercicio__programa__clave="PEG").order_by("estado__orden", "fecha_recepcion")
    if getattr(usuario, "es_administrador", False) or getattr(usuario, "es_titular", False):
        return qs
    return qs.filter(
        asignaciones__vigente=True,
        asignaciones__etapa=EtapaAsignacion.VERIFICACION,
        asignaciones__responsable=usuario,
    ).distinct()


def obtener_expediente_verificador(usuario, folio):
    exp = Expediente.objects.select_related(
        "ejercicio__programa", "predio__municipio", "solicitante", "estado", "delegacion", "modalidad",
    ).filter(folio=folio).first()
    if exp is None:
        raise PermissionDenied("Expediente no encontrado o sin acceso.")
    if getattr(usuario, "es_administrador", False) or getattr(usuario, "es_titular", False):
        return exp
    tiene_asig = Asignacion.objects.filter(
        expediente=exp, etapa=EtapaAsignacion.VERIFICACION, vigente=True, responsable=usuario,
    ).exists()
    if not tiene_asig:
        raise PermissionDenied("Esta verificación no está asignada a su usuario.")
    return exp


def compromisos_del_expediente(expediente):
    """Lista de puntos comprometidos según el programa y el monto/superficie aprobada del expediente."""
    clave = expediente.programa.clave
    base = [dict(c) for c in COMPROMISOS_POR_PROGRAMA.get(clave, [
        {"clave": "actividades_contrato", "titulo": "Actividades comprometidas en el Contrato de Adhesión"},
    ])]
    monto = montos.monto_si_aprobado(expediente)
    sup_aprob = monto.superficie_ha if (monto and monto.por_hectarea) else expediente.superficie_solicitada_ha
    return {
        "items": base,
        "superficie_aprobada_ha": sup_aprob,
        "config_verificacion": verificacion.config(expediente) or {},
        "sobrevivencia_minima": verificacion.sobrevivencia_minima(expediente),
    }


@registra_usuario
def registrar_verificacion_desde_campo(
    usuario,
    expediente,
    *,
    fecha_visita=None,
    superficie_verificada=None,
    vertices_json=None,
    sobrevivencia=None,
    lista_comprobacion=None,
    observaciones="",
    fotos=None,
    aclaracion_de="",
):
    """Registra la verificación de campo desde `/verificacion/<folio>/`, emite el PDF «Acta de verificación
    en campo» y alimenta HU-4.2 (``verificacion.registrar_verificacion``)."""
    expediente = obtener_expediente_verificador(usuario, expediente.folio)
    cfg = verificacion.config(expediente)
    if cfg is None:
        raise ValidationError(f"{expediente.programa.nombre} no utiliza verificación en campo.")

    if isinstance(fecha_visita, str) and fecha_visita.strip():
        try:
            fecha_visita = date.fromisoformat(fecha_visita.strip())
        except ValueError:
            raise ValidationError("La fecha de la visita de verificación no es válida.")
    fecha_visita = fecha_visita or timezone.localdate()

    # Evaluar polígono medido en mapa (componente reusado del Paso 19) si se capturó
    coords = []
    sup_mapa = None
    if vertices_json:
        try:
            verts = json.loads(vertices_json) if isinstance(vertices_json, str) else vertices_json
        except (TypeError, ValueError):
            verts = []
        if isinstance(verts, list) and len(verts) >= 3:
            geom = srv_campo.construir_poligono_desde_vertices(verts)
            geometria.revisar_validez(geom)
            sup_mapa = geometria.superficie_ha(geom)
            coords = exportar_poligono.tabla_coordenadas(geom)

    sup_final = None
    if superficie_verificada not in (None, ""):
        try:
            sup_final = Decimal(str(superficie_verificada).replace(",", "."))
        except InvalidOperation:
            raise ValidationError("La superficie verificada debe ser un número válido.")
    elif sup_mapa is not None:
        sup_final = sup_mapa

    sobre_final = None
    if sobrevivencia not in (None, ""):
        try:
            sobre_final = Decimal(str(sobrevivencia).replace(",", "."))
        except InvalidOperation:
            raise ValidationError("La sobrevivencia debe ser un porcentaje válido entre 0 y 100.")

    # Validar lista de comprobación
    validos_est = {c for c, _ in ESTADOS_COMPROBACION}
    etiquetas_est = dict(ESTADOS_COMPROBACION)
    items_comp = []
    for item in (lista_comprobacion or []):
        est = (item.get("estado") or "").strip()
        if est not in validos_est:
            raise ValidationError(f"Estado no válido en la lista de comprobación: {est or 'vacío'}.")
        nota_item = (item.get("nota") or "").strip()[:300]
        if est in ("parcial", "no_cumplido"):
            if not nota_item:
                raise ValidationError(
                    f"Escriba el comentario u observación para «{item.get('titulo') or item.get('clave') or 'compromiso'}» "
                    f"(estado: {etiquetas_est[est]})."
                )
        else:
            nota_item = ""
        items_comp.append({
            "clave": (item.get("clave") or "").strip(),
            "titulo": (item.get("titulo") or "").strip(),
            "estado": est,
            "estado_etiqueta": etiquetas_est[est],
            "cantidad": (item.get("cantidad") or "").strip()[:60],
            "nota": nota_item,
        })

    esperados = {item["clave"] for item in compromisos_del_expediente(expediente)["items"]}
    if len(items_comp) != len(esperados) or {it["clave"] for it in items_comp} != esperados:
        raise ValidationError("Revise todos los compromisos de la lista antes de guardar.")
    discrepancia = verificacion.hay_discrepancia(items_comp)

    # Validar fotos de evidencia (D-68)
    fotos_validas = []
    for idx, f in enumerate(fotos or [], start=1):
        if f is None or not getattr(f, "name", ""):
            continue
        if getattr(f, "size", 0) > MAX_BYTES_FOTO:
            raise ValidationError(f"La foto #{idx} excede el límite de 5 MB.")
        archivos.exigir_formato(f, EXTENSIONES_FOTO, f"Foto de verificación #{idx}")
        fotos_validas.append(f)

    # Generar el PDF «Acta de verificación en campo» (versión estándar con encabezado institucional)
    monto = montos.monto_si_aprobado(expediente)
    sup_aprob = monto.superficie_ha if (monto and monto.por_hectarea) else expediente.superficie_solicitada_ha
    renglones = [
        ("Folio de solicitud", expediente.folio),
        ("Programa", str(expediente.ejercicio)),
        ("Predio y municipio", f"{expediente.predio.nombre} ({expediente.predio.municipio.nombre})"),
        ("Persona beneficiaria", expediente.solicitante.nombre),
        ("Verificador de cumplimiento", usuario.get_full_name() or usuario.username),
        ("Fecha de verificación", f"{fecha_visita:%d/%m/%Y}"),
        ("Superficie aprobada", f"{sup_aprob} ha" if sup_aprob is not None else "—"),
        ("Superficie verificada", f"{sup_final} ha" if sup_final is not None else "—"),
        ("Evidencia fotográfica", f"{len(fotos_validas)} fotografía(s) adjunta(s)"),
    ]
    if sobre_final is not None:
        renglones.append(("Sobrevivencia verificada", f"{sobre_final} %"))
    if observaciones.strip():
        renglones.append(("Observaciones", observaciones.strip()))

    detalle_acta = [
        {
            "clave": it["clave"] or f"C{i}",
            "texto": it["titulo"] + (f" · {it['nota']}" if it["nota"] else ""),
            "estado": it["estado_etiqueta"] + (f" ({it['cantidad']})" if it["cantidad"] else ""),
        }
        for i, it in enumerate(items_comp, start=1)
    ]
    for c in coords:
        detalle_acta.append({
            "clave": f"V{c['vertice']}",
            "texto": f"Lat {c['lat']}°, Lon {c['lon']}°",
            "estado": f"UTM 14N: E {c['utm_este']} / N {c['utm_norte']}",
        })

    docs_prog = verificacion.documentos(expediente)
    tipo_doc = docs_prog[0][0] if docs_prog else "acta_verificacion"

    tipo_acta = "verificacion_por_aclarar" if discrepancia else "acta_verificacion"
    if aclaracion_de:
        pendiente = verificacion.por_aclarar(expediente)
        if not pendiente or pendiente.acuse.folio != aclaracion_de:
            raise ValidationError("El acta cambió. Vuelva a consultar la verificación pendiente.")
        renglones.append(("Acta anterior", aclaracion_de))
    with transaction.atomic():
        acta_acuse = emitir_acuse(
            expediente,
            tipo_acta,
            "Verificación pendiente de aclaración" if discrepancia else "Acta de verificación en campo",
            usuario,
            renglones,
            destinatario=expediente.solicitante.nombre,
            detalle=detalle_acta or None,
            encabezado_detalle=["Concepto / Vértice", "Compromiso / Coordenadas", "Resultado / UTM 14N"],
            nota="Hay compromisos sin cumplir. Este documento no acredita el pago." if discrepancia else (
                "Acta de verificación en campo generada por el sistema (versión estándar del sistema). "
                "Sustenta el ajuste de superficie, la liberación de ministración y el seguimiento de cumplimiento."
            ),
        )
        # Leer los bytes del PDF generado para pasarlo a HU-4.2 (verificacion.registrar_verificacion)
        acta_acuse.archivo.open("rb")
        pdf_bytes = acta_acuse.archivo.read()
        acta_acuse.archivo.close()
        archivo_acta = ContentFile(pdf_bytes, name=f"acta_verificacion_{expediente.folio}.pdf")

        datos_v = {"lista_comprobacion": items_comp, "acta_acuse_folio": acta_acuse.folio}
        if aclaracion_de:
            datos_v["aclaracion_de"] = aclaracion_de
        if coords:
            datos_v["coordenadas_verificadas"] = coords
        verif = verificacion.registrar_verificacion(
            usuario,
            expediente,
            tipo_documento=tipo_doc,
            archivo=archivo_acta,
            fecha_visita=fecha_visita,
            superficie_verificada=sup_final,
            sobrevivencia=sobre_final,
            observaciones=observaciones.strip(),
            datos_campo=datos_v,
        )
        referencia = f"#{verif.pk}" if verif else acta_acuse.folio

        # Guardar fotos de evidencia como documentos del expediente
        fotos_docs = []
        for idx, f in enumerate(fotos_validas, start=1):
            f.seek(0)
            fotos_docs.append(Documento.objects.create(
                expediente=expediente,
                tipo=TipoDocumento.OTRO,
                nombre=f"Evidencia verificación {referencia} ({idx}) · {f.name}",
                archivo=f,
                registrado_por=usuario,
                unidad=usuario.unidad or expediente.delegacion,
                datos={"verificacion_id": verif.pk if verif else None, "acta": acta_acuse.folio,
                       "origen": "evidencia_verificacion"},
            ))

        if discrepancia:
            Evento.registrar(
                expediente, usuario, tipo_acta, "Compromisos pendientes de aclaración. Sin resultado de cumplimiento.",
                acuse=acta_acuse, datos={**datos_v, "fotos": len(fotos_docs), "observaciones": observaciones.strip(),
                                       "superficie": str(sup_final) if sup_final is not None else "",
                                       "sobrevivencia": str(sobre_final) if sobre_final is not None else "",
                                       "fecha_visita": fecha_visita.isoformat()},
            )
            return {"verificacion": None, "acta": acta_acuse, "fotos": fotos_docs, "coordenadas": coords}

        Evento.registrar(
            expediente,
            usuario,
            "acta_verificacion_campo",
            f"Acta de verificación en campo {acta_acuse.folio} emitida ({verif.get_resultado_display()}) con "
            f"{len(items_comp)} compromisos evaluados y {len(fotos_docs)} foto(s) de evidencia.",
            acuse=acta_acuse,
            datos={"verificacion": verif.pk, "acta": acta_acuse.folio, "fotos": len(fotos_docs)},
        )
    return {"verificacion": verif, "acta": acta_acuse, "fotos": fotos_docs, "coordenadas": coords}
