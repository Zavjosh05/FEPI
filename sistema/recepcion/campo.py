"""Servicio de la interfaz móvil del técnico de campo (HU-8.6 · Paso 19)."""
from datetime import date
import json

from django.contrib.gis.geos import MultiPolygon, Polygon
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from nucleo import archivos, reglas
from nucleo.acuses import emitir_acuse
from nucleo.models import Documento, Evento, TipoDocumento
from nucleo.trazabilidad import registra_usuario

from . import exportar_poligono, formularios_dinamicos, geometria, servicios
from .models import EstadoVisita, ResultadoVisita, VisitaCampo

EXTENSIONES_FOTO = (".jpg", ".jpeg", ".png")
MAX_BYTES_FOTO = 5 * 1024 * 1024  # 5 MB por foto (almacenamiento limitado)


def visitas_de_tecnico(usuario):
    """Visitas de campo asignadas exclusivamente a ``usuario`` (o todas si es administrador)."""
    qs = VisitaCampo.objects.select_related(
        "expediente__ejercicio__programa",
        "expediente__predio__municipio",
        "expediente__solicitante",
        "expediente__estado",
        "expediente__delegacion",
        "tecnico",
        "poligono",
        "documento_terreno",
    ).order_by("fecha_programada", "-id")
    if getattr(usuario, "es_administrador", False):
        return qs
    return qs.filter(tecnico__usuario=usuario)


def obtener_visita_tecnico(usuario, pk):
    visita = VisitaCampo.objects.select_related(
        "expediente__ejercicio__programa",
        "expediente__predio__municipio",
        "expediente__solicitante",
        "expediente__estado",
        "expediente__delegacion",
        "tecnico__usuario",
        "poligono",
        "documento_terreno",
    ).filter(pk=pk).first()
    if visita is None:
        raise PermissionDenied("No existe la visita o no tiene permiso para consultarla.")
    es_suyo = visita.tecnico and visita.tecnico.usuario_id == usuario.pk
    es_admin = getattr(usuario, "es_administrador", False)
    if not (es_suyo or es_admin):
        raise PermissionDenied("Esta visita técnica está asignada a otro técnico de campo.")
    return visita


def construir_poligono_desde_vertices(vertices):
    """Construye un MultiPolygon WGS84 a partir de una lista de vértices ``[{"lat": ..., "lon": ...}]`` o ``[[lat, lon]]``."""
    if not isinstance(vertices, list) or len(vertices) < 3:
        raise ValidationError("Capture al menos 3 vértices para cerrar el polígono del predio.")
    puntos = []
    for idx, v in enumerate(vertices, start=1):
        try:
            if isinstance(v, dict):
                lat = float(v["lat"])
                lon = float(v["lon"])
            else:
                lat = float(v[0])
                lon = float(v[1])
        except (KeyError, IndexError, TypeError, ValueError):
            raise ValidationError(f"Coordenada inválida en el vértice {idx}.")
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValidationError(f"Coordenada fuera de rango geográfico en el vértice {idx}.")
        puntos.append((lon, lat))
    if puntos[0] != puntos[-1]:
        puntos.append(puntos[0])
    try:
        poly = Polygon(puntos, srid=4326)
    except Exception as exc:
        raise ValidationError(f"No se pudo construir el polígono con los vértices capturados: {exc}")
    return MultiPolygon(poly, srid=4326)


@registra_usuario
def cerrar_visita_campo(
    usuario,
    visita,
    *,
    fecha_realizada=None,
    resultado=ResultadoVisita.COINCIDE,
    geom=None,
    vertices_json=None,
    observaciones="",
    fotos=None,
    fotos_meta=None,
):
    """Cierra la visita técnica desde la interfaz móvil `/campo/` (HU-8.6 · Paso 19).

    - Si ``resultado`` es verificado: valida geometría, municipio/Delegación y superficie mínima;
      registra ``Poligono.vigente``, guarda los 3 archivos generados (GeoJSON, KML, SHP .zip),
      adjunta las fotos de evidencia y emite la Constancia de visita técnica (PDF con tabla de
      coordenadas decimal + UTM 14N y registro de fotos).
    - Si ``resultado`` es «No verificado»: exige motivo en observaciones y registra fotos si hubo.
    """
    visita = obtener_visita_tecnico(usuario, visita.pk)
    exp = visita.expediente
    if visita.estado != EstadoVisita.ASIGNADA:
        raise ValidationError("Esta visita técnica ya fue cerrada anteriormente.")
    if resultado not in ResultadoVisita.values:
        raise ValidationError("Seleccione un resultado válido para la visita.")

    if isinstance(fecha_realizada, str) and fecha_realizada.strip():
        try:
            fecha_realizada = date.fromisoformat(fecha_realizada.strip())
        except ValueError:
            raise ValidationError("La fecha de realización no es válida.")
    fecha_realizada = fecha_realizada or timezone.localdate()

    # Validar fotos de evidencia antes de tocar la BD
    fotos_listas = []
    meta_lista = fotos_meta or []
    for idx, f in enumerate(fotos or []):
        if f is None or not getattr(f, "name", ""):
            continue
        if getattr(f, "size", 0) > MAX_BYTES_FOTO:
            raise ValidationError(f"La foto «{f.name}» excede el tamaño máximo de 5 MB.")
        archivos.exigir_formato(f, EXTENSIONES_FOTO, f"Evidencia fotográfica #{idx + 1}")
        meta = meta_lista[idx] if idx < len(meta_lista) and isinstance(meta_lista[idx], dict) else {}
        fotos_listas.append((f, meta))

    if resultado == ResultadoVisita.NO_VERIFICADO:
        with transaction.atomic():
            visita = servicios.registrar_resultado_visita(
                usuario, visita, fecha_realizada, resultado, observaciones=observaciones,
            )
            for idx, (f, meta) in enumerate(fotos_listas, start=1):
                f.seek(0)
                Documento.objects.create(
                    expediente=exp,
                    tipo=TipoDocumento.OTRO,
                    nombre=f"Evidencia visita #{visita.pk} ({idx}) · {f.name}",
                    archivo=f,
                    registrado_por=usuario,
                    unidad=usuario.unidad or exp.delegacion,
                    datos={
                        "evidencia_visita": visita.pk,
                        "descripcion": (meta.get("descripcion") or "").strip()[:300],
                        "lat": meta.get("lat"),
                        "lon": meta.get("lon"),
                        "tomada_en": meta.get("tomada_en") or timezone.now().isoformat(),
                    },
                )
        return {"visita": visita, "documentos_poligono": [], "fotos": len(fotos_listas), "constancia": None}

    # Construir y validar geometría
    if geom is None and vertices_json:
        try:
            verts = json.loads(vertices_json) if isinstance(vertices_json, str) else vertices_json
        except (TypeError, ValueError):
            raise ValidationError("El formato de los vértices del polígono no es válido.")
        geom = construir_poligono_desde_vertices(verts)
    if geom is None:
        raise ValidationError("Capture o cierre el polígono del predio en el mapa antes de concluir la visita.")

    geometria.revisar_validez(geom)
    geometria.validar_ubicacion_delegacion(geom, exp.predio.municipio)
    sup_ha = geometria.superficie_ha(geom)

    # Validar superficie mínima del programa / concepto (Paso 11 + Paso 19)
    rango = reglas.rango_superficie(exp.ejercicio, exp.modalidad, condiciones=reglas.condiciones(exp))
    min_ha = rango.get("minima_ha")
    excl = bool(rango.get("minima_exclusiva"))
    if min_ha is not None and (sup_ha <= min_ha if excl else sup_ha < min_ha):
        num_txt = f" (ROP {rango['numeral']})" if rango.get("numeral") else ""
        op_txt = "mayor a" if excl else "de al menos"
        raise ValidationError(
            f"La superficie levantada en campo ({sup_ha} ha) es menor al mínimo permitido "
            f"({op_txt} {min_ha} ha{num_txt})."
        )

    # Generar los 3 formatos del polígono y la tabla de coordenadas
    props = {
        "folio": exp.folio,
        "predio": exp.predio.nombre,
        "municipio": exp.predio.municipio.nombre,
        "programa": exp.ejercicio.programa.clave,
        "superficie_ha": float(sup_ha),
        "tecnico": visita.tecnico.nombre,
        "fecha": fecha_realizada.isoformat(),
    }
    base_nom = f"{exp.folio}_campo"
    bytes_geojson = exportar_poligono.exportar_geojson(geom, props)
    bytes_kml = exportar_poligono.exportar_kml(geom, nombre=f"{exp.folio} · {exp.predio.nombre}")
    bytes_shp = exportar_poligono.exportar_shapefile_zip(geom, nombre_base=base_nom)
    coords = exportar_poligono.tabla_coordenadas(geom)

    with transaction.atomic():
        visita = servicios.registrar_resultado_visita(
            usuario,
            visita,
            fecha_realizada,
            resultado,
            geom=geom,
            origen="geojson",
            archivo_poligono=ContentFile(bytes_geojson, name=f"{base_nom}.geojson"),
            observaciones=observaciones,
        )
        # Guardar los tres archivos generados (GeoJSON, KML y SHP .zip) como documentos del expediente
        docs_pol = []
        for etiqueta, nom_arch, contenido, fmt in (
            ("Polígono levantado en campo (GeoJSON)", f"{base_nom}.geojson", bytes_geojson, "geojson"),
            ("Polígono levantado en campo (KML)", f"{base_nom}.kml", bytes_kml, "kml"),
            ("Polígono levantado en campo (Shapefile .zip)", f"{base_nom}_shp.zip", bytes_shp, "shp"),
        ):
            docs_pol.append(Documento.objects.create(
                expediente=exp,
                tipo=TipoDocumento.POLIGONO,
                nombre=etiqueta,
                archivo=ContentFile(contenido, name=nom_arch),
                registrado_por=usuario,
                unidad=usuario.unidad or exp.delegacion,
                datos={
                    "visita_id": visita.pk,
                    "formato": fmt,
                    "superficie_ha": float(sup_ha),
                    "vertices": len(coords),
                },
            ))

        # Guardar fotos de evidencia
        fotos_docs = []
        for idx, (f, meta) in enumerate(fotos_listas, start=1):
            f.seek(0)
            desc = (meta.get("descripcion") or f"Foto de campo #{idx}").strip()[:300]
            fotos_docs.append(Documento.objects.create(
                expediente=exp,
                tipo=TipoDocumento.OTRO,
                nombre=f"Evidencia fotográfica #{idx} · {desc[:60]}",
                archivo=f,
                registrado_por=usuario,
                unidad=usuario.unidad or exp.delegacion,
                datos={
                    "evidencia_visita": visita.pk,
                    "descripcion": desc,
                    "lat": meta.get("lat"),
                    "lon": meta.get("lon"),
                    "tomada_en": meta.get("tomada_en") or timezone.now().isoformat(),
                },
            ))

        # Emitir Constancia de visita técnica enriquecida con tabla de coordenadas (decimal + UTM 14N) y fotos
        detalle_coords = [
            {
                "clave": f"V{c['vertice']}",
                "texto": f"Lat {c['lat']}°, Lon {c['lon']}°",
                "estado": f"UTM 14N: E {c['utm_este']} / N {c['utm_norte']}",
            }
            for c in coords
        ]
        for idx, fd in enumerate(fotos_docs, start=1):
            d_meta = fd.datos or {}
            gps_txt = f" ({d_meta['lat']}, {d_meta['lon']})" if d_meta.get("lat") and d_meta.get("lon") else ""
            detalle_coords.append({
                "clave": f"FOTO-{idx}",
                "texto": d_meta.get("descripcion") or fd.nombre,
                "estado": f"Evidencia adjunta{gps_txt}",
            })
        renglones_const = [
            ("Folio de solicitud", exp.folio),
            ("Programa", str(exp.ejercicio)),
            ("Predio y municipio", f"{exp.predio.nombre} ({exp.predio.municipio.nombre})"),
            ("Técnico de campo", visita.tecnico.nombre),
            ("Fecha de la visita", f"{fecha_realizada:%d/%m/%Y}"),
            ("Lugar de reunión", visita.lugar_reunion),
            ("Resultado", visita.get_resultado_display()),
            ("Superficie levantada (UTM 14N)", f"{sup_ha} ha"),
            ("Superficie solicitada", f"{exp.superficie_solicitada_ha or '—'} ha"),
            ("Diferencia de superficie", f"{visita.diferencia_superficie_pct} %" if visita.diferencia_superficie_pct is not None else "—"),
            ("Archivos generados", "GeoJSON, KML y Shapefile (.zip UTM 14N)"),
            ("Evidencia fotográfica", f"{len(fotos_docs)} fotografía(s) adjunta(s)"),
        ]
        if visita.observaciones:
            renglones_const.append(("Observaciones de campo", visita.observaciones))

        constancia = emitir_acuse(
            exp,
            "constancia_visita_campo",
            "Constancia de visita técnica de campo",
            usuario,
            renglones_const,
            destinatario=exp.solicitante.nombre,
            detalle=detalle_coords,
            encabezado_detalle=["Vértice / Evidencia", "Coordenadas WGS84 / Descripción", "UTM 14N / Estado"],
            nota=(
                "Documento generado automáticamente al concluir la visita técnica de campo con los vértices "
                "levantados, el polígono vigente en GeoJSON, KML y Shapefile (.zip) y la evidencia fotográfica."
            ),
        )
        Evento.registrar(
            exp,
            usuario,
            "constancia_visita_campo",
            f"Constancia de visita técnica {constancia.folio} generada con {len(coords)} vértices, "
            f"3 formatos de polígono y {len(fotos_docs)} foto(s) de evidencia.",
            acuse=constancia,
            datos={"constancia": constancia.folio, "vertices": len(coords), "fotos": len(fotos_docs)},
        )
    return {
        "visita": visita,
        "documentos_poligono": docs_pol,
        "fotos": fotos_docs,
        "coordenadas": coords,
        "constancia": constancia,
    }
