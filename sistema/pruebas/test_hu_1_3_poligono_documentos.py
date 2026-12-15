"""Pruebas del Paso 13 (Punto 14 · DEC-4): polígono del predio en «Documentos» y pestaña «Ubicación» sin carga de archivos."""
from decimal import Decimal
import json

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from nucleo.demo import cuadro_en_municipio
from nucleo.models import Ejercicio, Municipio, TipoDocumento
from recepcion import geometria, servicios

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("recepcion_en_marzo")]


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
    """Con el terreno ya entregado, Ubicación no pide archivos: muestra el mapa, el polígono vigente y el historial
    (B-03: sin dibujo; el polígono se levanta en /campo/). La carga del terreno solo aparece si falta (U07)."""
    exp = nueva_solicitud()
    servicios.subir_terreno_declarado(
        usuarios["del_amecameca"], exp, _geojson_file(cuadro_en_municipio(exp.predio.municipio, 5), "terreno.geojson"))
    client.force_login(usuarios["del_amecameca"])
    resp = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=ubicacion")
    assert resp.status_code == 200
    html = resp.content.decode()
    assert 'id="mapa"' in html
    assert 'id="historial-poligonos"' in html
    # No hay formulario de subida de terreno ni de polígono: B-03 deja la pestaña de consulta y asignación
    assert f"/recepcion/expediente/{exp.folio}/terreno/" not in html
    assert 'id="form-poligono"' not in html and 'name="dibujo"' not in html


# ----------------------------------------------------------------------------- U10 · RU-26 primera visita de MFS
def _zip_guia_mfs():
    """El mismo ZIP MFS-REQ-17 de la guía de MFS (montado en /datos_prueba_programas en el contenedor de pruebas)."""
    from pathlib import Path

    from django.conf import settings

    nombre = "MFS/01_registro/07_casilla_8_MFS-REQ-17.zip"
    for base in (Path("/datos_prueba_programas"), Path(settings.BASE_DIR).parent / "datos_prueba_programas"):
        if (base / nombre).exists():
            return (base / nombre).read_bytes()
    raise AssertionError(f"No se encontró {nombre}")


def _registrar_mfs_etf_con_zip(usuarios, nombre):
    """Registro de MFS-ETF con la sección Documentos: el ZIP de la casilla 8 entregado y el resto marcado faltante."""
    from convocatorias.documentos_formato import claves_generadas_sistema, claves_sin_archivo_registro
    from recepcion.models import EstadoRevision

    ej = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    tp = ej.tipos_persona.get(clave="nucleo_agrario")
    mod = ej.modalidades.filter(nombre__startswith="ETF 3").first()
    contenido = _zip_guia_mfs()
    geom, _ = geometria.leer_archivo(SimpleUploadedFile("base.zip", contenido))
    auto = claves_generadas_sistema("MFS") | claves_sin_archivo_registro("MFS")
    docs = {}
    for req in servicios.requisitos_aplicables(ej, tp, mod):
        if req.clave == "MFS-REQ-17":
            docs[req.clave] = {"archivo": SimpleUploadedFile("MFS-REQ-17.zip", contenido,
                                                             content_type="application/zip")}
        elif req.clave not in auto and req.requiere_documento:
            docs[req.clave] = {"estado": EstadoRevision.FALTANTE, "observaciones": "Lo entrega en ventanilla"}
    exp = servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
        ejercicio=ej, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio=nombre,
        tipo_persona=tp, modalidad=mod, solicitante_nombre="Ejido de prueba MFS", solicitante_tipo="nucleo_agrario",
        localidad="Amecameca", superficie_solicitada_ha=geometria.superficie_ha(geom),
        documentos_registro=docs, exigir_documentos=True,
    ))
    return exp, geom


def _tecnico_mfs(usuarios):
    from nucleo.models import Tecnico

    tec_u = usuarios["tec_amecameca"]
    tec = Tecnico.objects.get(usuario=tec_u)
    tec.programas.add(Ejercicio.objects.get(programa__clave="MFS", anio=2026).programa)
    return tec, tec_u


def test_hu_1_3_zip_del_registro_es_base_declarada_y_la_primera_visita_no_pide_motivo(client, catalogos, usuarios):
    """U10 (RU-26): el ZIP MFS-REQ-17 queda como terreno declarado, no como polígono vigente. La primera visita se
    asigna sin motivo, el técnico importa la base en campo y la constancia fija el levantamiento oficial. Solo una
    visita posterior, que corrige ese levantamiento verificado, exige motivo."""
    from datetime import date

    from recepcion import campo as srv_campo
    from recepcion.models import ResultadoVisita, TipoCambio

    del_ame = usuarios["del_amecameca"]
    exp, geom = _registrar_mfs_etf_con_zip(usuarios, "Ejido MFS primera visita")
    assert servicios.poligono_vigente(exp) is None
    assert servicios.documento_terreno_de(exp).requisito.clave == "MFS-REQ-17"
    assert servicios.levantamiento_verificado(exp) is None

    client.force_login(del_ame)
    html = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=ubicacion").content.decode()
    assert 'data-prueba="form-asignar-visita"' in html and "Pedir corrección del polígono" not in html

    tec, tec_u = _tecnico_mfs(usuarios)
    visita = srv_campo.programar_visita(del_ame, exp, tecnico=tec, fecha=date(2026, 3, 25), lugar="Comisariado")
    assert visita.motivo_correccion_tipo == "" and not srv_campo.requiere_motivo_correccion(visita)
    client.force_login(tec_u)
    assert client.get(reverse("nucleo:campo_visita", args=[visita.pk])).context["pide_motivo"] is False

    vertices, doc = srv_campo.terreno_declarado_vertices(visita)
    assert doc.requisito.clave == "MFS-REQ-17" and len(vertices) >= 3
    res = srv_campo.cerrar_visita_campo(tec_u, visita, fecha_realizada=date(2026, 3, 25),
                                        resultado=ResultadoVisita.COINCIDE, vertices_json=json.dumps(vertices))
    assert res["constancia"] is not None
    pol = servicios.poligono_vigente(exp)
    assert pol.tipo_cambio == TipoCambio.INICIAL and pol.motivo_cambio == "" and pol.anterior is None
    assert servicios.levantamiento_verificado(exp) == pol

    # Corregir el levantamiento verificado sí exige motivo.
    with pytest.raises(ValidationError):
        srv_campo.programar_visita(del_ame, exp, tecnico=tec, fecha=date(2026, 3, 30), lugar="Comisariado")
    v2 = srv_campo.programar_visita(del_ame, exp, tecnico=tec, fecha=date(2026, 3, 30), lugar="Comisariado",
                                    motivo_correccion_tipo="otro", motivo_correccion="Lindero sur mal ubicado")
    assert srv_campo.requiere_motivo_correccion(v2) and v2.motivo_correccion == "Lindero sur mal ubicado"


def test_hu_1_3_cola_y_expediente_anterior_con_poligono_del_registro(catalogos, usuarios):
    """U10 (RU-26): la cola acepta la primera visita sin motivo. Un expediente registrado antes de U10, con el ZIP
    convertido en polígono vigente sin visita, también se publica sin motivo y el técnico lo sustituye por su
    levantamiento, que conserva el anterior."""
    from datetime import date

    from recepcion import campo as srv_campo
    from recepcion.models import ResultadoVisita, TipoCambio

    del_ame = usuarios["del_amecameca"]
    tec, tec_u = _tecnico_mfs(usuarios)
    exp, geom = _registrar_mfs_etf_con_zip(usuarios, "Ejido MFS cola")
    visita = srv_campo.publicar_en_cola(del_ame, exp, fecha=date(2026, 3, 26), lugar="Comisariado")
    assert visita.motivo_correccion_tipo == "" and visita.documento_terreno.requisito.clave == "MFS-REQ-17"
    tomada = srv_campo.tomar_visita(tec_u, visita.pk)
    assert not srv_campo.requiere_motivo_correccion(tomada)

    # Expediente anterior: así lo dejaba el registro antes de U10 (servicio directo, sin visita).
    viejo, geom_v = _registrar_mfs_etf_con_zip(usuarios, "Ejido MFS anterior")
    previo = servicios.registrar_poligono(del_ame, viejo, geom_v, "shp", "delegacion", "Registro", date(2026, 3, 20))
    assert servicios.levantamiento_verificado(viejo) is None
    v = srv_campo.publicar_en_cola(del_ame, viejo, fecha=date(2026, 3, 27), lugar="Comisariado")
    assert v.motivo_correccion_tipo == ""
    v = srv_campo.tomar_visita(tec_u, v.pk)
    vertices, _ = srv_campo.terreno_declarado_vertices(v)
    srv_campo.cerrar_visita_campo(tec_u, v, fecha_realizada=date(2026, 3, 27), resultado=ResultadoVisita.COINCIDE,
                                  vertices_json=json.dumps(vertices))
    nuevo = servicios.poligono_vigente(viejo)
    assert nuevo.anterior == previo and nuevo.tipo_cambio == TipoCambio.CORRECCION
    assert "primer levantamiento" in nuevo.motivo_cambio.lower()
    assert servicios.levantamiento_verificado(viejo) == nuevo
