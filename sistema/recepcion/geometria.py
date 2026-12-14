"""Lectura y revisión de polígonos (HU-1.3): GeoJSON, KML, Shapefile en zip o dibujo en el mapa."""
import json
import tempfile
import zipfile
from decimal import Decimal
from pathlib import Path

from django.contrib.gis.gdal import DataSource, GDALException, OGRGeometry, SpatialReference
from django.contrib.gis.geos import GEOSException, GEOSGeometry, MultiPolygon, Polygon
from django.core.exceptions import ValidationError

SRID_TRABAJO = 32614  # UTM 14N: superficie en hectáreas
EXTENSIONES = {".geojson": "geojson", ".json": "geojson", ".kml": "kml", ".zip": "shp"}


def _a_multipoligono(geoms):
    poligonos = []
    for g in geoms:
        if isinstance(g, Polygon):
            poligonos.append(g)
        elif isinstance(g, MultiPolygon):
            poligonos.extend(list(g))
        elif g.geom_type == "GeometryCollection":
            poligonos.extend(p for p in g if isinstance(p, Polygon))
    if not poligonos:
        raise ValidationError("El archivo no contiene ningún polígono (solo puntos o líneas).")
    return MultiPolygon(poligonos, srid=4326)


def _de_ogr(geom_ogr, srs):
    geom_ogr.coord_dim = 2
    if srs is not None:
        geom_ogr.srs = srs
        if srs.srid != 4326:
            geom_ogr.transform(4326)
    geos = geom_ogr.geos
    geos.srid = 4326
    return geos


def leer_archivo(archivo):
    """Lee un archivo subido y devuelve (MultiPolygon en EPSG:4326, origen)."""
    nombre = Path(archivo.name).name
    ext = Path(nombre).suffix.lower()
    if ext not in EXTENSIONES:
        raise ValidationError("Formato no admitido. Use GeoJSON (.geojson/.json), KML (.kml) o Shapefile en .zip.")
    origen = EXTENSIONES[ext]
    with tempfile.TemporaryDirectory() as tmp:
        ruta = Path(tmp) / nombre
        with open(ruta, "wb") as f:
            for parte in archivo.chunks():
                f.write(parte)
        if origen == "shp":
            try:
                with zipfile.ZipFile(ruta) as z:
                    shp = [n for n in z.namelist() if n.lower().endswith(".shp") and not n.startswith("__MACOSX")]
            except zipfile.BadZipFile:
                raise ValidationError("El archivo .zip está dañado.")
            if not shp:
                raise ValidationError("El .zip no trae ningún archivo .shp.")
            ruta_gdal = f"/vsizip/{ruta.as_posix()}/{shp[0]}"
        else:
            ruta_gdal = str(ruta)
        geoms = _leer_capas(ruta_gdal, origen)
    return _a_multipoligono(geoms), origen


def _leer_capas(ruta_gdal, origen):
    """Liberar fuente, capas y elementos de GDAL antes de retirar los temporales en Windows."""
    try:
        fuente = DataSource(ruta_gdal)
    except GDALException:
        raise ValidationError("No se pudo leer el archivo como capa geográfica.")
    geoms = []
    for capa in fuente:
        srs = capa.srs
        for elemento in capa:
            g = elemento.geom.clone()
            if srs is None and origen == "shp" and abs(g.extent[0]) > 180:
                g.srs = SpatialReference(SRID_TRABAJO)
                g.transform(4326)
                geos = g.geos
                geos.srid = 4326
                geoms.append(geos)
                continue
            geoms.append(_de_ogr(g, srs))
    return geoms


def leer_geojson_texto(texto):
    """Geometría GeoJSON (Geometry, Feature o FeatureCollection) dibujada en el mapa."""
    try:
        datos = json.loads(texto)
    except (TypeError, json.JSONDecodeError):
        raise ValidationError("El dibujo no es un GeoJSON válido.")
    if datos.get("type") == "FeatureCollection":
        geometrias = [f["geometry"] for f in datos.get("features", []) if f.get("geometry")]
    elif datos.get("type") == "Feature":
        geometrias = [datos["geometry"]]
    else:
        geometrias = [datos]
    geoms = []
    for g in geometrias:
        try:
            geos = GEOSGeometry(json.dumps(g), srid=4326)
        except (GEOSException, ValueError, GDALException):
            raise ValidationError("El dibujo no es un GeoJSON válido.")
        geoms.append(geos)
    return _a_multipoligono(geoms)


def revisar_validez(geom):
    if geom.empty:
        raise ValidationError("El polígono está vacío.")
    if not geom.valid:
        raise ValidationError(f"La geometría no es válida ({geom.valid_reason}). Corrija el polígono "
                              "(por ejemplo, lados que se cruzan) y vuelva a cargarlo.")
    xmin, ymin, xmax, ymax = geom.extent
    if not (-180 <= xmin <= 180 and -180 <= xmax <= 180 and -90 <= ymin <= 90 and -90 <= ymax <= 90):
        raise ValidationError("Las coordenadas del polígono están fuera de rango geográfico válido (WGS84).")
    if superficie_ha(geom) <= Decimal("0"):
        raise ValidationError("La superficie del polígono debe ser mayor a cero hectáreas.")


def superficie_ha(geom):
    utm = geom.transform(SRID_TRABAJO, clone=True)
    return Decimal(utm.area / 10000).quantize(Decimal("0.0001"))


def municipios_que_intersecta(geom):
    """Nombres de los municipios del Estado de México que intersectan con la geometría."""
    from nucleo.models import Municipio

    return list(Municipio.objects.filter(geom__intersects=geom).order_by("nombre").values_list("nombre", flat=True))


def ubicacion_en_municipio(geom, municipio):
    """('dentro'|'parcial'|'fuera', aviso). Identifica en qué municipio cae cuando está fuera o parcial."""
    mun = municipio.geom
    if mun.contains(geom):
        return "dentro", ""
    if not mun.intersects(geom):
        detectados = municipios_que_intersecta(geom)
        donde = (
            f" (se ubica en {', '.join(detectados)})"
            if detectados else " (se ubica fuera del Estado de México)"
        )
        return "fuera", (
            f"El polígono está fuera del municipio de {municipio.nombre}{donde}. "
            "Revise el archivo o el municipio del predio."
        )
    fuera = geom.difference(mun)
    pct = 100 * superficie_ha(fuera) / max(superficie_ha(geom), Decimal("0.0001")) if not fuera.empty else 0
    if pct < Decimal("0.5"):
        # Diferencias por la simplificación del límite municipal (tolerancia de ~40 m).
        return "dentro", ""
    otros = [m for m in municipios_que_intersecta(geom) if m != municipio.nombre]
    extra = f" (comparte área con {', '.join(otros)})" if otros else ""
    return "parcial", f"El {pct:.1f} % del polígono queda fuera del municipio de {municipio.nombre}{extra}."


def validar_ubicacion_delegacion(geom, municipio):
    """Valida que el polígono esté en el municipio declarado y no invada municipios de otra Delegación (Paso 04).

    Devuelve ``(ubicacion, aviso)`` si es aceptable o lanza ``ValidationError`` indicando la Delegación correspondiente.
    """
    from nucleo.models import Municipio as MunModel

    ubicacion, aviso = ubicacion_en_municipio(geom, municipio)
    if ubicacion == "fuera":
        detectados = list(
            MunModel.objects.filter(geom__intersects=geom).select_related("delegacion").order_by("nombre")
        )
        dels = sorted({m.delegacion.nombre for m in detectados if m.delegacion_id})
        extra_del = (
            f" Corresponde a {', '.join(dels)}."
            if dels else ""
        )
        raise ValidationError(f"{aviso}{extra_del}")
    if ubicacion == "parcial" and municipio.delegacion_id:
        otros = list(
            MunModel.objects.filter(geom__intersects=geom)
            .exclude(pk=municipio.pk)
            .select_related("delegacion")
            .order_by("nombre")
        )
        otra_del = [m for m in otros if m.delegacion_id and m.delegacion_id != municipio.delegacion_id]
        if otra_del:
            nombres_mun = ", ".join(m.nombre for m in otra_del)
            nombres_del = ", ".join(sorted({m.delegacion.nombre for m in otra_del}))
            raise ValidationError(
                f"El polígono se extiende fuera de la jurisdicción de {municipio.delegacion.nombre} "
                f"(invade {nombres_mun}, que corresponde a {nombres_del}). "
                "Corrija el polígono o presente la solicitud en la Delegación que corresponda."
            )
    return ubicacion, aviso


def traslape_pct(nuevo, anterior):
    """Porcentaje del polígono anterior que cubre el nuevo (en UTM)."""
    a = anterior.transform(SRID_TRABAJO, clone=True)
    n = nuevo.transform(SRID_TRABAJO, clone=True)
    if a.area == 0:
        return Decimal("0")
    inter = a.intersection(n).area
    union = a.union(n).area
    return Decimal(100 * inter / union).quantize(Decimal("0.01"))


def validar_reglas_geometricas(ejercicio, tipo_persona, geom, superficie_total_ha=None):
    """Valida reglas geométricas propias del programa desde reglas/<CLAVE>.json (M-17).

    - RHF (8.1.1.1 inciso c): cada polígono del MultiPolygon debe tener al menos ``poligono_minimo_ha`` (0.25 ha).
    - PS (7.2 criterio general 2): para persona física, superficies <= 1 ha admiten máximo 2 polígonos y
      superficies > 1 ha máximo 5 polígonos (no aplica a núcleos agrarios ni personas jurídico colectivas).

    Devuelve lista de mensajes de incumplimiento (vacía si cumple).
    """
    errores = []
    if geom is None or geom.empty:
        return errores
    sup_cfg = (ejercicio.datos or {}).get("superficie") or {}
    partes = list(geom) if isinstance(geom, MultiPolygon) else [geom]
    total_ha = superficie_total_ha if superficie_total_ha is not None else superficie_ha(geom)

    min_parte = sup_cfg.get("poligono_minimo_ha")
    if min_parte is not None:
        umbral = Decimal(str(min_parte))
        menores = []
        for idx, p in enumerate(partes, 1):
            ha_p = superficie_ha(p)
            if ha_p < umbral:
                menores.append(f"polígono #{idx} ({ha_p:.4f} ha)")
        if menores:
            errores.append(
                f"Cada polígono debe tener al menos {umbral} ha ({sup_cfg.get('numeral', 'ROP')}): "
                + ", ".join(menores) + "."
            )

    tp_clave = getattr(tipo_persona, "clave", tipo_persona) or ""
    regla_max = sup_cfg.get("poligonos_maximos")
    if isinstance(regla_max, dict):
        excepciones = set(regla_max.get("excepto_tipos_persona") or [])
        if tp_clave and tp_clave not in excepciones:
            hasta_ha = Decimal(str(regla_max.get("hasta_ha", 1)))
            max_hasta = int(regla_max.get("maximo_hasta", 0))
            max_mas = int(regla_max.get("maximo_mas_de", 0))
            max_pol = max_hasta if Decimal(str(total_ha)) <= hasta_ha else max_mas
            if max_pol > 0 and len(partes) > max_pol:
                numeral = regla_max.get("numeral") or sup_cfg.get("numeral", "ROP")
                errores.append(
                    f"En {ejercicio.programa.nombre} ({tp_clave}, {Decimal(str(total_ha)):.2f} ha) se permiten "
                    f"como máximo {max_pol} polígonos y se cargaron {len(partes)} (ROP {numeral})."
                )
    return errores
