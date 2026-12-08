"""Exportación de polígonos a GeoJSON, KML y Shapefile (.zip UTM 14N) y tabla de coordenadas (HU-8.6 · Paso 19)."""
import io
import json
import struct
import zipfile
from xml.sax.saxutils import escape as xml_escape

from django.contrib.gis.gdal import SpatialReference
from django.contrib.gis.geos import MultiPolygon, Polygon

SRID_WGS84 = 4326
SRID_UTM14N = 32614


def _asegurar_multipoligono(geom):
    if isinstance(geom, Polygon):
        mp = MultiPolygon(geom)
    elif isinstance(geom, MultiPolygon):
        mp = geom.clone()
    else:
        raise ValueError("Se requiere una geometría Polygon o MultiPolygon.")
    if not mp.srid:
        mp.srid = SRID_WGS84
    if mp.srid != SRID_WGS84:
        mp = mp.transform(SRID_WGS84, clone=True)
    return mp


def exportar_geojson(geom, propiedades=None):
    """Devuelve bytes UTF-8 de un FeatureCollection GeoJSON válido en WGS84."""
    mp = _asegurar_multipoligono(geom)
    payload = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": dict(propiedades or {}),
            "geometry": json.loads(mp.geojson),
        }],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def exportar_kml(geom, nombre="Polígono del predio"):
    """Devuelve bytes UTF-8 de un documento KML válido en WGS84."""
    mp = _asegurar_multipoligono(geom)
    bloques = []
    for poly in mp:
        ext = " ".join(f"{x:.7f},{y:.7f},0" for x, y in poly.coords[0])
        bloques.append(
            f"<Polygon><outerBoundaryIs><LinearRing><coordinates>{ext}</coordinates></LinearRing></outerBoundaryIs></Polygon>"
        )
    geom_xml = f"<MultiGeometry>{''.join(bloques)}</MultiGeometry>" if len(bloques) > 1 else bloques[0]
    kml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<kml xmlns="http://www.opengis.net/kml/2.2">\n'
        f"  <Document><Placemark><name>{xml_escape(str(nombre))}</name>{geom_xml}</Placemark></Document>\n"
        "</kml>\n"
    )
    return kml.encode("utf-8")


def _area_con_signo(anillo):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anillo, anillo[1:])) / 2.0


def exportar_shapefile_zip(geom, nombre_base="predio"):
    """Genera un archivo .zip con Shapefile ESRI (.shp, .shx, .dbf, .prj) en UTM 14N (EPSG:32614)."""
    mp = _asegurar_multipoligono(geom)
    mp_utm = mp.transform(SRID_UTM14N, clone=True)

    partes = []
    todos_pts = []
    for poly in mp_utm:
        anillo = list(poly.coords[0])
        if anillo[0] != anillo[-1]:
            anillo.append(anillo[0])
        # El estándar ESRI Shapefile exige el anillo exterior en sentido horario (área firmada negativa).
        if _area_con_signo(anillo) > 0:
            anillo = anillo[::-1]
        partes.append(len(todos_pts))
        todos_pts.extend(anillo)

    xs = [p[0] for p in todos_pts]
    ys = [p[1] for p in todos_pts]
    caja = struct.pack("<4d", min(xs), min(ys), max(xs), max(ys))
    contenido = (
        struct.pack("<i", 5)  # ShapeType 5 = Polygon
        + caja
        + struct.pack("<2i", len(partes), len(todos_pts))
        + b"".join(struct.pack("<i", idx) for idx in partes)
        + b"".join(struct.pack("<2d", x, y) for x, y in todos_pts)
    )
    palabras = len(contenido) // 2

    def _encabezado(longitud_palabras):
        return (
            struct.pack(">7i", 9994, 0, 0, 0, 0, 0, longitud_palabras)
            + struct.pack("<2i", 1000, 5)
            + caja
            + struct.pack("<4d", 0.0, 0.0, 0.0, 0.0)
        )

    shp = _encabezado(50 + 4 + palabras) + struct.pack(">2i", 1, palabras) + contenido
    shx = _encabezado(50 + 4) + struct.pack(">2i", 50, palabras)
    dbf = (
        struct.pack("<4BIHH20x", 3, 126, 1, 1, 1, 32 + 32 + 1, 1 + 4)
        + b"ID".ljust(11, b"\x00") + b"N" + b"\x00" * 4 + bytes([4, 0]) + b"\x00" * 14 + b"\x0d"
        + b"    1" + b"\x1a"
    )
    prj = SpatialReference(SRID_UTM14N).wkt

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{nombre_base}.shp", shp)
        zf.writestr(f"{nombre_base}.shx", shx)
        zf.writestr(f"{nombre_base}.dbf", dbf)
        zf.writestr(f"{nombre_base}.prj", prj)
    return buf.getvalue()


def tabla_coordenadas(geom):
    """Lista de vértices únicos (sin repetir el cierre) en grados decimales WGS84 y UTM zona 14N."""
    mp = _asegurar_multipoligono(geom)
    mp_utm = mp.transform(SRID_UTM14N, clone=True)
    filas = []
    num = 1
    for poly_w, poly_u in zip(mp, mp_utm):
        anillo_w = list(poly_w.coords[0])
        anillo_u = list(poly_u.coords[0])
        # Quitar el último vértice si repite al primero (cierre)
        if len(anillo_w) > 1 and anillo_w[0] == anillo_w[-1]:
            anillo_w = anillo_w[:-1]
            anillo_u = anillo_u[:-1]
        for (lon, lat), (este, norte) in zip(anillo_w, anillo_u):
            filas.append({
                "vertice": num,
                "lat": round(float(lat), 6),
                "lon": round(float(lon), 6),
                "utm_este": round(float(este), 2),
                "utm_norte": round(float(norte), 2),
                "zona": "14N",
            })
            num += 1
    return filas
