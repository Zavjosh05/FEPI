"""Pruebas del Paso 19 (HU-8.6 · Punto 13): interfaz móvil del técnico de campo, GeoJSON/KML/SHP y Constancia PDF."""
from datetime import date
import json
import struct
import zipfile
import zlib

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from nucleo.demo import cuadro_en_municipio
from nucleo.models import Municipio, Tecnico, TipoDocumento
from recepcion import campo as srv_campo, geometria, servicios
from recepcion.models import ResultadoVisita

pytestmark = pytest.mark.django_db


def _png_valido(nombre="evidencia.png"):
    def _chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00\x00\xff\x00\x00\x00\x00\xff\x00\xff\xff\x00")
    data = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")
    return SimpleUploadedFile(nombre, data, content_type="image/png")


def _asignar_visita_a_tec_amecameca(nueva_solicitud, usuarios):
    exp = nueva_solicitud(nombre="Predio Campo Movil")
    tec_u = usuarios["tec_amecameca"]
    tec = Tecnico.objects.get(usuario=tec_u)
    tec.programas.add(exp.programa)
    visita = servicios.asignar_tecnico(
        usuarios["del_amecameca"], exp, tec, date(2026, 3, 25), "Cabecera Amecameca",
        permitir_sin_terreno=True,
    )
    return exp, visita, tec_u


def test_hu_8_6_tecnico_solo_ve_sus_visitas(client, nueva_solicitud, usuarios):
    """El técnico de campo solo ve sus visitas asignadas; otro técnico recibe 403."""
    exp, visita, tec_ame = _asignar_visita_a_tec_amecameca(nueva_solicitud, usuarios)
    tec_valle = usuarios["tec_valle"]

    client.force_login(tec_ame)
    r_lista = client.get(reverse("nucleo:campo_inicio"))
    assert r_lista.status_code == 200 and exp.folio in r_lista.content.decode()
    assert client.get(reverse("nucleo:campo_visita", args=[visita.pk])).status_code == 200

    client.force_login(tec_valle)
    html_valle = client.get(reverse("nucleo:campo_inicio")).content.decode()
    assert exp.folio not in html_valle
    assert client.get(reverse("nucleo:campo_visita", args=[visita.pk])).status_code == 403
    with pytest.raises(PermissionDenied):
        srv_campo.obtener_visita_tecnico(tec_valle, visita.pk)


def test_hu_8_6_cierre_genera_geojson_kml_shp_y_constancia_con_coordenadas_y_fotos(nueva_solicitud, usuarios):
    """Al cerrar la visita se generan GeoJSON, KML y SHP (.zip) válidos con la superficie correcta,
    Poligono.vigente, fotos adjuntas y Constancia PDF con tabla de coordenadas (decimal + UTM 14N)."""
    exp, visita, tec_u = _asignar_visita_a_tec_amecameca(nueva_solicitud, usuarios)
    mun = exp.predio.municipio
    geom = cuadro_en_municipio(mun, 6)
    anillo = list(geom[0].coords[0])[:-1]
    vertices = [{"lat": y, "lon": x} for x, y in anillo]

    res = srv_campo.cerrar_visita_campo(
        tec_u,
        visita,
        fecha_realizada=date(2026, 3, 25),
        resultado=ResultadoVisita.COINCIDE,
        vertices_json=json.dumps(vertices),
        observaciones="Linderos confirmados con GPS en sitio.",
        fotos=[_png_valido("lindero_norte.png"), _png_valido("acceso.png")],
        fotos_meta=[
            {"descripcion": "Lindero norte", "lat": 19.1234, "lon": -98.7654},
            {"descripcion": "Acceso principal", "lat": 19.1239, "lon": -98.7650},
        ],
    )
    assert len(res["documentos_poligono"]) == 3
    assert len(res["fotos"]) == 2
    assert len(res["coordenadas"]) == 4

    # Comprobar cada uno de los 3 formatos re-leyéndolos con geometria.leer_archivo
    por_fmt = {d.datos["formato"]: d for d in res["documentos_poligono"]}
    assert set(por_fmt.keys()) == {"geojson", "kml", "shp"}
    for fmt, doc in por_fmt.items():
        doc.archivo.open("rb")
        contenido = doc.archivo.read()
        doc.archivo.close()
        ext = ".zip" if fmt == "shp" else f".{fmt}"
        geom_leida, origen = geometria.leer_archivo(SimpleUploadedFile(f"test{ext}", contenido))
        assert abs(float(geometria.superficie_ha(geom_leida)) - 6.0) < 0.1
        if fmt == "shp":
            import io
            with zipfile.ZipFile(io.BytesIO(contenido)) as zf:
                exts_zip = {n.split(".")[-1] for n in zf.namelist()}
                assert {"shp", "shx", "dbf", "prj"}.issubset(exts_zip)

    # Polígono vigente en expediente y Constancia con coordenadas UTM 14N y fotos
    pol_vig = servicios.poligono_vigente(exp)
    assert pol_vig is not None and abs(float(pol_vig.superficie_ha) - 6.0) < 0.1
    const = res["constancia"]
    assert const is not None
    detalle_txt = json.dumps(const.contenido, ensure_ascii=False)
    assert "UTM 14N" in detalle_txt
    assert "FOTO-1" in detalle_txt and "Lindero norte" in detalle_txt


def test_hu_8_6_rechaza_poligono_invalido_o_bajo_el_minimo(nueva_solicitud, usuarios):
    """Rechaza un polígono con autocruce y un polígono con superficie menor al mínimo del programa (1 ha en CC)."""
    exp, visita, tec_u = _asignar_visita_a_tec_amecameca(nueva_solicitud, usuarios)
    mun = exp.predio.municipio

    # 1) Polígono con autocruce (forma de moño)
    m = list(cuadro_en_municipio(mun, 5)[0].coords[0])
    (x0, y0), (x1, y1) = m[0], m[2]
    verts_cruce = [{"lat": y0, "lon": x0}, {"lat": y1, "lon": x1}, {"lat": y0, "lon": x1}, {"lat": y1, "lon": x0}]
    with pytest.raises(ValidationError):
        srv_campo.cerrar_visita_campo(
            tec_u, visita, fecha_realizada=date(2026, 3, 25),
            resultado=ResultadoVisita.COINCIDE, vertices_json=json.dumps(verts_cruce),
        )

    # 2) Polígono menor al mínimo (0.2 ha < 1 ha en CC)
    geom_chico = cuadro_en_municipio(mun, 0.2)
    verts_chico = [{"lat": y, "lon": x} for x, y in list(geom_chico[0].coords[0])[:-1]]
    with pytest.raises(ValidationError, match="menor al mínimo"):
        srv_campo.cerrar_visita_campo(
            tec_u, visita, fecha_realizada=date(2026, 3, 25),
            resultado=ResultadoVisita.COINCIDE, vertices_json=json.dumps(verts_chico),
        )
