"""HU-2.1 y HU-2.2 · Documento formal (PDF) del dictamen técnico y del dictamen jurídico.

Al registrar un dictamen, el sistema expide su documento: folio propio (DT-… o DJ-…), datos de la solicitud, el análisis o
la revisión que sustenta el resultado, el resultado con su motivo y las firmas. El PDF se guarda como ``Documento`` de tipo
«dictamen» del expediente (pestaña «Documentos y acuses») y el dictamen guarda su folio, el documento y la huella SHA-256.
"""
import hashlib

from django.core.files.base import ContentFile
from django.template.loader import render_to_string
from django.utils import timezone

from nucleo import firma_electronica
from nucleo.models import Consecutivo, Documento, TipoDocumento
from recepcion.models import ResultadoValidacion, UbicacionMunicipio

from .comun import datos_dictamen


def _pdf(html):
    """Pasa por el único punto del núcleo que convierte HTML en PDF (``nucleo.acuses._pdf``)."""
    from nucleo import acuses

    return acuses._pdf(html)


def nuevo_folio(clase, expediente):
    conf = datos_dictamen()["documentos"][clase]
    prog, anio = expediente.programa.clave, expediente.ejercicio.anio
    n = Consecutivo.siguiente(f"dictamen-{clase}-{prog}-{anio}")
    return f"{conf['prefijo']}-{prog}-{anio}-{n:04d}"


def croquis_svg(geom, ancho=200, alto=170):
    """Croquis del polígono en SVG (proyección simple lon/lat con corrección por latitud), para el PDF."""
    import math

    if geom is None or geom.empty:
        return ""
    xmin, ymin, xmax, ymax = geom.extent
    k = math.cos(math.radians((ymin + ymax) / 2))
    dx, dy = max((xmax - xmin) * k, 1e-9), max(ymax - ymin, 1e-9)
    escala = min((ancho - 20) / dx, (alto - 30) / dy)
    caminos = []
    for poligono in geom:
        for anillo in poligono:
            puntos = " ".join(f"{10 + (x - xmin) * k * escala:.1f},{alto - 20 - (y - ymin) * escala:.1f}" for x, y in anillo.coords)
            caminos.append(f"M {puntos} Z")
    metros = dx * 111320 if dx else 0
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" width="100%">'
            f'<rect width="{ancho}" height="{alto}" fill="#f7faf7"/>'
            f'<path d="{" ".join(caminos)}" fill="#7fb08a" fill-opacity=".55" stroke="#1f5130" stroke-width="1.4"/>'
            f'<text x="6" y="{alto - 6}" font-size="8" fill="#555">Croquis del polígono vigente · ancho ≈ {metros:,.0f} m</text>'
            f'<text x="{ancho - 12}" y="14" font-size="10" fill="#1f5130" font-weight="bold">N</text></svg>')


def _contexto(dictamen, clase, folio):
    exp = dictamen.expediente
    validacion = exp.validaciones.filter(resultado=ResultadoValidacion.VALIDADO).order_by("-fecha_hora").first()
    sello = firma_electronica.firmar_registro(
        folio=folio,
        expediente_folio=exp.folio,
        tipo=f"dictamen_{clase}",
        fecha_hora=dictamen.fecha_hora,
        usuario=dictamen.usuario,
        payload_datos={"folio": folio, "expediente": exp.folio, "resultado": dictamen.resultado, "motivo": dictamen.motivo},
    )
    return {
        "dictamen": dictamen, "exp": exp, "conf": datos_dictamen()["documentos"][clase], "folio": folio,
        "fecha_local": timezone.localtime(dictamen.fecha_hora), "unidad": dictamen.usuario.unidad,
        "validacion": validacion, "sello": sello,
    }


def _adjuntar(dictamen, clase, folio, html):
    """Genera el PDF, lo adjunta al expediente y guarda folio, documento y huella en el dictamen."""
    conf = datos_dictamen()["documentos"][clase]
    contenido = _pdf(html)
    exp = dictamen.expediente
    doc = Documento(expediente=exp, tipo=TipoDocumento.DICTAMEN, nombre=f"{folio} · {conf['titulo']} ({dictamen.get_resultado_display().lower()})",
                    fecha_entrega=dictamen.fecha_hora, registrado_por=dictamen.usuario, unidad=dictamen.usuario.unidad)
    doc.archivo.save(f"{folio}.pdf", ContentFile(contenido), save=False)
    doc._change_reason = f"{conf['titulo']} expedido"
    doc.save()
    dictamen.folio = folio
    dictamen.documento = doc
    dictamen.huella = hashlib.sha256(contenido).hexdigest()
    dictamen._change_reason = f"Se expide el documento {folio}"
    dictamen.save(update_fields=["folio", "documento", "huella"])
    return doc


def fundamentacion_tecnica(dictamen):
    """Construye la sección estructurada «Fundamentación de la factibilidad» del dictamen técnico (Paso 26 · Punto 25)."""
    analisis = dictamen.analisis or {}
    verif = dictamen.verificacion or []
    incumplidos = []
    cumplidos = []
    for item in verif:
        if item.get("informativo"):
            continue
        entrada = {
            "clave": item.get("clave", ""),
            "numeral": item.get("numeral", ""),
            "texto": item.get("texto", ""),
            "nota": item.get("nota", ""),
        }
        if item.get("respuesta") == "no":
            incumplidos.append(entrada)
        elif item.get("respuesta") == "si":
            cumplidos.append(entrada)
    autos = []
    # PEG y demás programas sin polígono: la fundamentación no menciona polígono ni superficie (14-dic-2026)
    if dictamen.expediente.programa.usa_poligono:
        if analisis.get("tiene_poligono"):
            sup_txt = f"Superficie del polígono: {analisis.get('superficie_ha', 0):.4f} ha"
            if analisis.get("superficie_en_rango") is True:
                sup_txt += " (dentro del rango de las ROP)"
            elif analisis.get("superficie_en_rango") is False:
                sup_txt += " (fuera del rango permitido por las ROP)"
            autos.append(sup_txt + ".")
            if analisis.get("ubicacion_municipio") == "dentro":
                autos.append(f"Ubicación: dentro del municipio {analisis.get('municipio', '')}.")
            elif analisis.get("aviso_municipio"):
                autos.append(f"Ubicación: {analisis['aviso_municipio']}.")
            traslapes = analisis.get("traslapes") or []
            if traslapes:
                folios_t = ", ".join(f"{t['folio']} ({t['superficie_ha']:.2f} ha)" for t in traslapes)
                autos.append(f"Traslapes detectados: {folios_t}.")
            else:
                autos.append("Traslapes con otros expedientes del ejercicio: ninguno.")
        else:
            autos.append("Sin polígono vigente registrado.")
        if analisis.get("visita_verificada"):
            vi = analisis.get("visita_campo") or {}
            autos.append(
                f"Visita técnica de campo: verificada por {vi.get('tecnico', 'técnico asignado')}"
                + (f" ({vi['fecha_realizada']})" if vi.get("fecha_realizada") else "")
                + "."
            )
        else:
            autos.append("Visita técnica de campo: sin visita verificada.")
    es_factible = dictamen.resultado == "factible"
    partes_resumen = []
    if incumplidos:
        det_inc = "; ".join(
            f"{c['numeral'] or c['clave']}: {c['nota'] or c['texto'][:60]}" for c in incumplidos[:3]
        )
        partes_resumen.append(f"No cumple ({len(incumplidos)}): {det_inc}")
    elif es_factible:
        partes_resumen.append(f"Cumple {len(cumplidos)} criterio(s) verificados")
    if dictamen.motivo:
        partes_resumen.append(f"Motivo: {dictamen.motivo}")
    return {
        "es_factible": es_factible,
        "sentido": dictamen.get_resultado_display(),
        "incumplidos": incumplidos,
        "cumplidos_principales": cumplidos[:6],
        "total_cumplidos": len(cumplidos),
        "resultados_automaticos": autos,
        "motivo": dictamen.motivo,
        "resumen_linea": " · ".join(partes_resumen),
    }


def fundamentacion_juridica(dictamen):
    """Construye la sección estructurada «Fundamentación de la procedencia» del dictamen jurídico (Paso 26 · Punto 25)."""
    docs = dictamen.documentacion or []
    invalidos = [
        {"clave": d.get("clave", ""), "texto": d.get("texto", ""), "observacion": d.get("observacion", "")}
        for d in docs
        if d.get("aplica") is not False and not d.get("valido")
    ]
    validos_n = sum(1 for d in docs if d.get("aplica") is not False and d.get("valido"))
    prop = getattr(dictamen, "propiedad", None)
    if prop is not None:
        if prop.acreditada:
            prop_txt = f"Propiedad o legal posesión acreditada ({prop.nombre_documento})."
        else:
            prop_txt = "Propiedad o legal posesión no acreditada: " + "; ".join(prop.motivos or ["revisar documentación"]) + "."
    else:
        prop_txt = "Sin revisión de propiedad requerida."
    bloqueantes = [
        c for c in (dictamen.cotejo or [])
        if c.get("bloqueante", True) and not c.get("homonimia_descartada")
    ]
    es_procedente = dictamen.resultado == "procedente"
    partes_resumen = []
    if invalidos:
        partes_resumen.append("Documentos no válidos: " + ", ".join(d["clave"] for d in invalidos[:4]))
    if prop is not None and not prop.acreditada:
        partes_resumen.append(prop_txt)
    if bloqueantes:
        partes_resumen.append(f"Coincidencia en catálogo ({len(bloqueantes)}): {bloqueantes[0].get('catalogo', '')}")
    if es_procedente and not partes_resumen:
        partes_resumen.append(f"{validos_n} documento(s) legal(es) válido(s); sin coincidencias en catálogos")
    if dictamen.motivo:
        partes_resumen.append(f"Motivo: {dictamen.motivo}")
    return {
        "es_procedente": es_procedente,
        "sentido": dictamen.get_resultado_display(),
        "documentos_invalidos": invalidos,
        "documentos_validos_n": validos_n,
        "propiedad_resumen": prop_txt,
        "cotejo_bloqueantes": bloqueantes,
        "motivo": dictamen.motivo,
        "resumen_linea": " · ".join(partes_resumen),
    }


def puntaje_para_pdf(dictamen):
    """Desglose del puntaje de selección guardado en el dictamen (PEG y PSAHEM, 8.1.2) para su documento: una fila por
    criterio con su texto, numeral, si cumple, puntos y máximo, y de dónde salió la respuesta. ``None`` si el programa no
    califica por puntaje."""
    puntaje = (dictamen.analisis or {}).get("puntaje")
    if not isinstance(puntaje, dict) or "total" not in puntaje:
        return None
    priorizacion = [i for i in (dictamen.verificacion or []) if str(i.get("clave", "")).startswith("priorizacion-")]
    por_clave = {i["clave"]: i for i in priorizacion}
    filas = []
    for n, d in enumerate(puntaje.get("detalle") or [], 1):
        criterio = str(d.get("criterio") or "")
        # PEG guarda el inciso («8.1.2 a)») y PSAHEM el texto: se completa con el criterio de la lista de verificación.
        item = por_clave.get(f"priorizacion-{n}") if criterio.startswith("8.1.2") else None
        texto = (item or {}).get("texto") or criterio
        numeral = criterio if criterio.startswith("8.1.2") else ""
        puntos, maximo = int(d.get("puntos") or 0), int(d.get("maximo") or 0)
        cumple = d.get("cumple")
        if cumple is None:
            cumple = puntos > 0
        filas.append({"numeral": numeral, "texto": texto, "cumple": bool(cumple), "puntos": puntos, "maximo": maximo,
                      "origen": d.get("origen") or ""})
    return {"total": int(puntaje["total"]), "maximo": sum(f["maximo"] for f in filas), "filas": filas}


def html_tecnico(dictamen, folio, plazo=None):
    analisis = dictamen.analisis or {}
    poligono = None
    if analisis.get("poligono_id"):
        poligono = dictamen.expediente.poligonos.filter(pk=analisis["poligono_id"]).first()
    contexto = _contexto(dictamen, "tecnico", folio)
    contexto.update({
        "analisis": analisis, "verificacion": dictamen.verificacion, "plazo": plazo, "poligono": poligono,
        "ubicacion_texto": dict(UbicacionMunicipio.choices).get(analisis.get("ubicacion_municipio"), "—"),
        "croquis": croquis_svg(poligono.geom) if poligono is not None else "",
        "fundamentacion": fundamentacion_tecnica(dictamen),
        "puntaje": puntaje_para_pdf(dictamen),
    })
    return render_to_string("dictamen/pdf/dictamen_tecnico.html", contexto)


def emitir_tecnico(dictamen, plazo=None):
    folio = nuevo_folio("tecnico", dictamen.expediente)
    return _adjuntar(dictamen, "tecnico", folio, html_tecnico(dictamen, folio, plazo))


def _fundamento_propiedad(expediente):
    from .juridico import config_propiedad

    return config_propiedad(expediente)["fundamento"]


def _pide_superficie_propiedad(expediente):
    from .juridico import config_propiedad

    return config_propiedad(expediente)["pide_superficie"]


def html_juridico(dictamen, folio):
    contexto = _contexto(dictamen, "juridico", folio)
    contexto.update({
        "documentacion": dictamen.documentacion, "propiedad": getattr(dictamen, "propiedad", None),
        # B-09: fundamento del programa del expediente (en PEG, 8.1.1.2 a) fr. II)
        "fundamento_propiedad": "Fundamento: " + _fundamento_propiedad(dictamen.expediente) + ".",
        "pide_superficie": _pide_superficie_propiedad(dictamen.expediente),
        "fundamentacion": fundamentacion_juridica(dictamen),
    })
    return render_to_string("dictamen/pdf/dictamen_juridico.html", contexto)


def emitir_juridico(dictamen):
    folio = nuevo_folio("juridico", dictamen.expediente)
    return _adjuntar(dictamen, "juridico", folio, html_juridico(dictamen, folio))
