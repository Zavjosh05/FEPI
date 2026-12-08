"""Pruebas del Paso 13 (Punto 14 · DEC-4): polígono del predio en «Documentos» y pestaña «Ubicación» sin carga de archivos."""
from decimal import Decimal
import json

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from nucleo.demo import cuadro_en_municipio
from nucleo.models import Ejercicio, Municipio, TipoDocumento
from recepcion import servicios

pytestmark = pytest.mark.django_db


def _geojson_file(geom, nombre="predio.geojson"):
    payload = {
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "properties": {"nombre": "Predio"}, "geometry": json.loads(geom.geojson)}],
    }
    return SimpleUploadedFile(nombre, json.dumps(payload).encode("utf-8"), content_type="application/geo+json")


def test_hu_1_1_poligono_en_documentos(client, catalogos, usuarios, cc):
    """La sección Documentos muestra la casilla del polígono (opcional en CC, obligatoria en MFS-ETF),
    valida formato/geometría/superficie mínima/Delegación en la vista previa y lo guarda al registrar."""
    client.force_login(usuarios["del_amecameca"])
    tp_fis = cc.tipos_persona.get(clave="fisica")
    mod_cc = cc.modalidades.filter(vigente=True, seleccionable=True).first()
    mun = Municipio.objects.get(nombre="Amecameca")

    # En CC aparece la casilla opcional de polígono en Documentos
    html_cc = client.get(
        reverse("recepcion:registrar"), {"ejercicio": cc.pk, "tipo_persona": tp_fis.pk},
    ).content.decode()
    assert 'data-prueba="casilla-poligono-documentos"' in html_cc
    assert 'name="poligono_predio_archivo"' in html_cc

    # En MFS-ETF aparece la casilla 8 obligatoria con vista previa
    ej_mfs = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    tp_mfs = ej_mfs.tipos_persona.get(clave="fisica")
    mod_etf = ej_mfs.modalidades.filter(vigente=True, seleccionable=True).first()
    html_mfs = client.get(
        reverse("recepcion:registrar"),
        {"ejercicio": ej_mfs.pk, "tipo_persona": tp_mfs.pk, "modalidad": mod_etf.pk},
    ).content.decode()
    assert 'data-prueba="casilla-poligono-documentos"' in html_mfs
    assert 'name="doc_archivo_MFS-REQ-17"' in html_mfs

    # Vista previa válida (5 ha en Amecameca, mínimo CC = 1 ha)
    url_vp = reverse("recepcion:poligono_vista_previa_registro")
    geom_ok = cuadro_en_municipio(mun, 5)
    r_ok = client.post(url_vp, {
        "archivo": _geojson_file(geom_ok, "valido.geojson"),
        "municipio": mun.pk,
        "ejercicio": cc.pk,
        "modalidad": mod_cc.pk,
    })
    assert r_ok.status_code == 200
    datos_ok = r_ok.json()
    assert datos_ok["ok"] is True
    assert abs(datos_ok["superficie_ha"] - 5.0) < 0.2

    # Vista previa rechazada por superficie menor al mínimo (0.2 ha < 1 ha en CC)
    geom_chico = cuadro_en_municipio(mun, 0.2)
    r_chico = client.post(url_vp, {
        "archivo": _geojson_file(geom_chico, "chico.geojson"),
        "municipio": mun.pk,
        "ejercicio": cc.pk,
        "modalidad": mod_cc.pk,
    })
    assert r_chico.status_code == 400
    assert "menor al mínimo" in " ".join(r_chico.json()["errores"]).lower()

    # Al registrar con el polígono en Documentos se guarda como terreno declarado
    exp = servicios.registrar_solicitud(
        usuarios["del_amecameca"],
        servicios.DatosSolicitud(
            ejercicio=cc,
            municipio=mun,
            nombre_predio="Predio Poligono Docs",
            tipo_persona=tp_fis,
            modalidad=mod_cc,
            solicitante_nombre="Carlos Nava",
            solicitante_tipo="fisica",
            localidad="Amecameca",
            superficie_solicitada_ha=Decimal("5.0000"),
            poligono_predio_archivo=_geojson_file(geom_ok, "predio_docs.geojson"),
        ),
    )
    assert servicios.documento_terreno_de(exp) is not None

    # Y si el polígono subido en Documentos tiene menos del mínimo, el servidor rechaza
    with pytest.raises(ValidationError) as exc:
        servicios.registrar_solicitud(
            usuarios["del_amecameca"],
            servicios.DatosSolicitud(
                ejercicio=cc,
                municipio=mun,
                nombre_predio="Predio Poligono Chico",
                tipo_persona=tp_fis,
                modalidad=mod_cc,
                solicitante_nombre="Carlos Nava",
                solicitante_tipo="fisica",
                localidad="Amecameca",
                superficie_solicitada_ha=Decimal("5.0000"),
                poligono_predio_archivo=_geojson_file(geom_chico, "chico2.geojson"),
            ),
        )
    assert "menor al mínimo" in " ".join(exc.value.messages).lower()


def test_hu_1_3_ubicacion_sin_carga_de_archivos(client, nueva_solicitud, usuarios):
    """La pestaña Ubicación ya no pide subir archivos de terreno ni de polígono del solicitante;
    muestra el mapa, el polígono vigente, el historial y conserva el respaldo de dibujo."""
    exp = nueva_solicitud()
    client.force_login(usuarios["del_amecameca"])
    resp = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=ubicacion")
    assert resp.status_code == 200
    html = resp.content.decode()
    assert 'id="mapa"' in html
    assert 'id="historial-poligonos"' in html
    # No hay formulario de subida de terreno ni input de archivo en #form-poligono
    assert f"/recepcion/expediente/{exp.folio}/terreno/" not in html
    bloque_form_pol = html.split('id="form-poligono"', 1)[1].split("</form>", 1)[0]
    assert 'type="file"' not in bloque_form_pol
    assert 'name="dibujo"' in bloque_form_pol
