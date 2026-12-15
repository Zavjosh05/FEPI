"""B-01 (W-51) · HU-8.6 / HU-1.3: el técnico usa el polígono que entrega la persona en /campo/.

Terreno declarado como base, importación de GeoJSON, KML, Shapefile .zip y CSV de puntos (grados decimales o UTM 14N),
y errores junto al mapa que dicen qué vértice falla.
"""
from datetime import date
from decimal import Decimal
import json

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from nucleo.models import Tecnico
from recepcion import campo as srv_campo, exportar_poligono, geometria, servicios
from .ayudantes_campo import respuestas_campo
from recepcion.models import ResultadoVisita

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("recepcion_en_marzo")]

# Mismo contenido que datos_prueba_programas/CC/02_visita_tecnica/puntos_visita_tecnica_amecameca.csv
CSV_PUNTOS_AMECAMECA = (
    "vertice,predio,municipio,latitud_wgs84,longitud_wgs84,referencia_utm_14n\n"
    'V1,Paraje Los Pinos de Nexapa,Amecameca,19.119914,-98.745027,"14N E:526816.7 N:2114115.3"\n'
    'V2,Paraje Los Pinos de Nexapa,Amecameca,19.119914,-98.742021,"14N E:527132.8 N:2114115.8"\n'
    'V3,Paraje Los Pinos de Nexapa,Amecameca,19.122770,-98.742021,"14N E:527132.4 N:2114431.8"\n'
    'V4,Paraje Los Pinos de Nexapa,Amecameca,19.122770,-98.745027,"14N E:526816.2 N:2114431.3"\n'
)

# Mismo polígono que datos_prueba_programas/CC/02_visita_tecnica/terreno_declarado_amecameca.geojson
GEOJSON_TERRENO_AMECAMECA = json.dumps({
    "type": "FeatureCollection",
    "features": [{
        "type": "Feature",
        "properties": {"nombre": "Paraje Los Pinos de Nexapa (terreno declarado)"},
        "geometry": {"type": "Polygon", "coordinates": [[
            [-98.745027, 19.119914], [-98.742021, 19.119914], [-98.742021, 19.12277],
            [-98.745027, 19.12277], [-98.745027, 19.119914],
        ]]},
    }],
})


def _visita(nueva_solicitud, usuarios, con_terreno=False):
    exp = nueva_solicitud(nombre="Paraje Los Pinos de Nexapa", superficie_solicitada_ha=Decimal("10"))
    tec_u = usuarios["tec_amecameca"]
    tec = Tecnico.objects.get(usuario=tec_u)
    tec.programas.add(exp.programa)
    doc = None
    if con_terreno:
        doc = servicios.subir_terreno_declarado(
            usuarios["del_amecameca"], exp,
            SimpleUploadedFile("terreno_declarado_amecameca.geojson", GEOJSON_TERRENO_AMECAMECA.encode(),
                               content_type="application/geo+json"),
        )
    visita = servicios.asignar_tecnico(
        usuarios["del_amecameca"], exp, tec, date(2026, 3, 25), "Cabecera Amecameca",
        documento_terreno=doc, permitir_sin_terreno=not con_terreno,
    )
    return exp, visita, tec_u


def test_hu_8_6_terreno_declarado_llena_la_tabla_de_vertices(client, nueva_solicitud, usuarios):
    """Con el terreno declarado geográfico cargado en el registro, el botón devuelve sus cuatro vértices."""
    exp, visita, tec_u = _visita(nueva_solicitud, usuarios, con_terreno=True)
    client.force_login(tec_u)
    html = client.get(reverse("nucleo:campo_visita", args=[visita.pk])).content.decode()
    assert 'data-prueba="btn-usar-terreno"' in html
    assert 'data-prueba="input-importar-poligono"' in html
    assert 'data-prueba="btn-agregar-coordenada"' in html

    r = client.get(reverse("nucleo:campo_terreno", args=[visita.pk]))
    assert r.status_code == 200
    vertices = r.json()["vertices"]
    assert len(vertices) == 4
    assert vertices[0] == {"lat": 19.119914, "lon": -98.745027}


def test_hu_8_6_terreno_que_no_es_geografico_avisa_sin_romper(client, nueva_solicitud, usuarios):
    exp, visita, tec_u = _visita(nueva_solicitud, usuarios)
    client.force_login(tec_u)
    r = client.get(reverse("nucleo:campo_terreno", args=[visita.pk]))
    assert r.status_code == 400
    assert "no entregó terreno declarado" in r.json()["error"]


def test_hu_8_6_csv_de_puntos_importado_cierra_la_visita_con_la_superficie_esperada(client, nueva_solicitud, usuarios):
    """El CSV de los datos de prueba se importa y la visita se cierra con la superficie del terreno declarado."""
    exp, visita, tec_u = _visita(nueva_solicitud, usuarios)
    client.force_login(tec_u)
    r = client.post(
        reverse("nucleo:campo_importar", args=[visita.pk]),
        {"archivo": SimpleUploadedFile("puntos_visita_tecnica_amecameca.csv", CSV_PUNTOS_AMECAMECA.encode(),
                                       content_type="text/csv")},
    )
    assert r.status_code == 200, r.content
    vertices = r.json()["vertices"]
    assert len(vertices) == 4

    esperado = geometria.superficie_ha(geometria.leer_geojson_texto(GEOJSON_TERRENO_AMECAMECA))
    resp = client.post(reverse("nucleo:campo_visita", args=[visita.pk]), {
        "vertices_json": json.dumps(vertices),
        "fecha_realizada": "2026-03-25",
        "resultado": ResultadoVisita.COINCIDE, **respuestas_campo(exp),
        "observaciones": "Vértices importados del CSV de puntos.",
    })
    assert resp.status_code == 302, resp.content.decode()[:2000]
    visita.refresh_from_db()
    assert visita.poligono is not None
    assert visita.poligono.superficie_ha == esperado
    assert visita.constancia is not None


def test_hu_8_6_csv_en_utm_14n_y_con_punto_y_coma():
    """UTM 14N calculado con GDAL (la columna «referencia_utm_14n» del CSV de datos de prueba está desfasada, P-87)."""
    from django.contrib.gis.geos import Point

    renglones = ["este;norte"]
    for lat, lon in ((19.119914, -98.745027), (19.119914, -98.742021), (19.12277, -98.742021), (19.12277, -98.745027)):
        p = Point(lon, lat, srid=4326)
        p.transform(32614)
        renglones.append(f"{p.x:.2f};{p.y:.2f}")
    texto = "\n".join(renglones) + "\n"
    vertices = srv_campo.vertices_desde_archivo(SimpleUploadedFile("puntos_utm.csv", texto.encode()))
    assert len(vertices) == 4
    assert abs(vertices[0]["lat"] - 19.119914) < 0.000001
    assert abs(vertices[0]["lon"] - -98.745027) < 0.000001


@pytest.mark.parametrize("formato", ["geojson", "kml", "shp"])
def test_hu_8_6_importa_geojson_kml_y_shapefile(formato):
    geom = geometria.leer_geojson_texto(GEOJSON_TERRENO_AMECAMECA)
    if formato == "geojson":
        archivo = SimpleUploadedFile("terreno.geojson", exportar_poligono.exportar_geojson(geom, {}))
    elif formato == "kml":
        archivo = SimpleUploadedFile("terreno.kml", exportar_poligono.exportar_kml(geom, nombre="Terreno"))
    else:
        archivo = SimpleUploadedFile("terreno.zip", exportar_poligono.exportar_shapefile_zip(geom, nombre_base="terreno"))
    vertices = srv_campo.vertices_desde_archivo(archivo)
    assert len(vertices) == 4
    assert {round(v["lat"], 5) for v in vertices} == {19.11991, 19.12277}


def test_hu_8_6_importar_rechaza_formatos_no_admitidos_y_varios_poligonos(client, nueva_solicitud, usuarios):
    exp, visita, tec_u = _visita(nueva_solicitud, usuarios)
    client.force_login(tec_u)
    r = client.post(reverse("nucleo:campo_importar", args=[visita.pk]),
                    {"archivo": SimpleUploadedFile("croquis.pdf", b"%PDF-1.4")})
    assert r.status_code == 400 and "Formato no admitido" in r.json()["error"]

    dos = json.loads(GEOJSON_TERRENO_AMECAMECA)
    otro = json.loads(json.dumps(dos["features"][0]))
    otro["geometry"]["coordinates"] = [[[x + 0.01, y] for x, y in otro["geometry"]["coordinates"][0]]]
    dos["features"].append(otro)
    with pytest.raises(ValidationError, match="2 polígonos"):
        srv_campo.vertices_desde_archivo(SimpleUploadedFile("dos.geojson", json.dumps(dos).encode()))


def test_hu_8_6_otro_tecnico_no_puede_leer_ni_importar(client, nueva_solicitud, usuarios):
    exp, visita, tec_u = _visita(nueva_solicitud, usuarios, con_terreno=True)
    client.force_login(usuarios["tec_valle"])
    assert client.get(reverse("nucleo:campo_terreno", args=[visita.pk])).status_code == 403
    assert client.get(reverse("nucleo:campo_poligonos", args=[visita.pk])).status_code == 403


def test_hu_8_6_errores_dicen_que_vertice_falla():
    """Lados que se cruzan y vértices repetidos se nombran por vértice."""
    cruzados = [
        {"lat": 19.1199, "lon": -98.7450}, {"lat": 19.1228, "lon": -98.7420},
        {"lat": 19.1199, "lon": -98.7420}, {"lat": 19.1228, "lon": -98.7450},
    ]
    problemas = srv_campo.diagnosticar_vertices(cruzados)
    assert any("V1–V2" in p and "V3–V4" in p and "se cruzan" in p for p in problemas), problemas

    repetido = [
        {"lat": 19.1199, "lon": -98.7450}, {"lat": 19.1199, "lon": -98.7420},
        {"lat": 19.1199, "lon": -98.7450}, {"lat": 19.1228, "lon": -98.7450},
    ]
    assert any("V3 repite" in p and "V1" in p for p in srv_campo.diagnosticar_vertices(repetido))

    # El vértice de cierre igual al primero no se considera repetido
    cerrado = [*cruzados[:1], {"lat": 19.1199, "lon": -98.7420}, {"lat": 19.1228, "lon": -98.7420},
               {"lat": 19.1228, "lon": -98.7450}, cruzados[0]]
    assert srv_campo.diagnosticar_vertices(cerrado) == []


def test_hu_8_6_error_junto_al_mapa_y_vertices_conservados(client, nueva_solicitud, usuarios):
    """Si el cierre falla, el error sale junto al mapa con el vértice y la tabla conserva lo capturado."""
    exp, visita, tec_u = _visita(nueva_solicitud, usuarios)
    client.force_login(tec_u)
    fuera = [
        {"lat": 19.119914, "lon": -98.745027}, {"lat": 19.119914, "lon": -98.742021},
        {"lat": 19.122770, "lon": -98.742021}, {"lat": 19.6, "lon": -99.9},
    ]
    resp = client.post(reverse("nucleo:campo_visita", args=[visita.pk]), {
        "vertices_json": json.dumps(fuera),
        "fecha_realizada": "2026-03-25",
        "resultado": ResultadoVisita.COINCIDE, **respuestas_campo(exp),
    })
    assert resp.status_code == 200
    html = resp.content.decode()
    inicio = html.index('data-prueba="errores-campo"')
    bloque = html[inicio:inicio + 1500]
    assert "El vértice V4" in bloque and "fuera del municipio de Amecameca" in bloque
    assert "-99.9" in html  # los vértices vuelven en el campo oculto
    visita.refresh_from_db()
    assert visita.estado == "asignada"
