"""Pruebas del Paso 12 (Punto 4): estructura exacta de documentos de FO-PB-501-A y FO-PB-501-B."""
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from nucleo.models import Ejercicio, Municipio
from recepcion import servicios
from recepcion.models import EstadoRevision

pytestmark = pytest.mark.django_db


def _pdf(nombre="doc.pdf"):
    return SimpleUploadedFile(nombre, b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n", content_type="application/pdf")


@pytest.mark.parametrize(
    "tipo_clave,activas_esperadas,inactivas_esperadas",
    [
        ("fisica", ["1", "2", "4", "10"], ["5", "6", "7", "8", "9", "11"]),
        ("nucleo_agrario", ["1", "2", "4", "5", "6", "10"], ["7", "8", "9", "11"]),
        ("juridica_colectiva", ["1", "2", "4", "7", "10"], ["5", "6", "8", "9", "11"]),
    ],
)
def test_hu_1_1_documentos_formato_a_por_tipo_persona(
    client, catalogos, usuarios, cc, tipo_clave, activas_esperadas, inactivas_esperadas,
):
    client.force_login(usuarios["del_amecameca"])
    tp = cc.tipos_persona.get(clave=tipo_clave)
    resp = client.get(
        reverse("recepcion:registrar"),
        {"ejercicio": cc.pk, "tipo_persona": tp.pk},
    )
    assert resp.status_code == 200
    html = resp.content.decode()
    assert 'data-formato="FO-PB-501-A"' in html
    for num in activas_esperadas:
        assert f'data-casilla-numero="{num}" data-casilla-activa="1"' in html
    for num in inactivas_esperadas:
        assert f'data-casilla-numero="{num}" data-casilla-activa="0"' in html


def test_hu_1_1_documentos_formato_a_fisica(client, catalogos, usuarios, cc):
    client.force_login(usuarios["del_amecameca"])
    tp = cc.tipos_persona.get(clave="fisica")
    resp = client.get(reverse("recepcion:registrar"), {"ejercicio": cc.pk, "tipo_persona": tp.pk})
    html = resp.content.decode()
    assert 'data-casilla-numero="5" data-casilla-activa="0"' in html
    assert "Solo para núcleos agrarios" in html
    assert 'data-casilla-numero="6" data-casilla-activa="0"' in html


def test_hu_1_1_documentos_formato_a_nucleo_agrario(client, catalogos, usuarios, cc):
    client.force_login(usuarios["del_amecameca"])
    tp = cc.tipos_persona.get(clave="nucleo_agrario")
    resp = client.get(reverse("recepcion:registrar"), {"ejercicio": cc.pk, "tipo_persona": tp.pk})
    html = resp.content.decode()
    assert 'data-casilla-numero="5" data-casilla-activa="1"' in html
    assert 'data-casilla-numero="6" data-casilla-activa="1"' in html
    assert 'data-casilla-numero="7" data-casilla-activa="0"' in html


def test_hu_1_1_documentos_formato_a_juridica_colectiva(client, catalogos, usuarios, cc):
    client.force_login(usuarios["del_amecameca"])
    tp = cc.tipos_persona.get(clave="juridica_colectiva")
    resp = client.get(reverse("recepcion:registrar"), {"ejercicio": cc.pk, "tipo_persona": tp.pk})
    html = resp.content.decode()
    assert 'data-casilla-numero="7" data-casilla-activa="1"' in html
    assert 'data-casilla-numero="5" data-casilla-activa="0"' in html


def test_hu_1_1_documentos_formato_b_etf(client, catalogos, usuarios):
    client.force_login(usuarios["del_amecameca"])
    ej_mfs = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    tp = ej_mfs.tipos_persona.get(clave="fisica")
    mod_etf = ej_mfs.modalidades.filter(vigente=True, seleccionable=True).first()
    resp = client.get(
        reverse("recepcion:registrar"),
        {"ejercicio": ej_mfs.pk, "tipo_persona": tp.pk, "modalidad": mod_etf.pk},
    )
    html = resp.content.decode()
    assert 'data-formato="FO-PB-501-B"' in html
    assert 'data-casilla-numero="8" data-casilla-activa="1"' in html
    assert 'data-casilla-numero="10a" data-casilla-activa="0"' in html
    assert 'data-casilla-numero="10b" data-casilla-activa="0"' in html
    assert 'data-casilla-numero="10c" data-casilla-activa="0"' in html


def test_hu_1_1_documentos_formato_b_cadena_custodia(client, catalogos, usuarios):
    client.force_login(usuarios["del_amecameca"])
    ej_mfs = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    tp = ej_mfs.tipos_persona.get(clave="fisica")
    mod_cad = next(
        m for m in ej_mfs.modalidades.filter(vigente=True, seleccionable=True)
        if "cadena" in m.nombre.lower() and "mantenimiento" not in m.nombre.lower()
    )
    resp = client.get(
        reverse("recepcion:registrar"),
        {"ejercicio": ej_mfs.pk, "tipo_persona": tp.pk, "modalidad": mod_cad.pk},
    )
    html = resp.content.decode()
    assert 'data-casilla-numero="8" data-casilla-activa="0"' in html
    assert 'data-casilla-numero="10a" data-casilla-activa="1"' in html
    assert 'data-casilla-numero="10b" data-casilla-activa="1"' in html
    assert 'data-casilla-numero="10c" data-casilla-activa="1"' in html


def test_hu_1_1_no_pide_lo_que_genera_el_sistema(client, catalogos, usuarios, cc):
    client.force_login(usuarios["del_amecameca"])
    tp = cc.tipos_persona.get(clave="fisica")
    resp = client.get(reverse("recepcion:registrar"), {"ejercicio": cc.pk, "tipo_persona": tp.pk})
    html = resp.content.decode()
    assert 'data-prueba="documentos-generados-sistema"' in html
    assert "FO-PB-501" in html
    assert "FO-PB-502" in html
    for clave_no_subir in ("CC-REQ-01", "CC-REQ-02", "CC-REQ-03", "CC-REQ-05", "CC-REQ-20"):
        assert f'name="doc_archivo_{clave_no_subir}"' not in html


def test_hu_1_1_casillas_separadas_del_formato(client, catalogos, usuarios, cc):
    client.force_login(usuarios["del_amecameca"])
    tp_na = cc.tipos_persona.get(clave="nucleo_agrario")
    html_a = client.get(
        reverse("recepcion:registrar"),
        {"ejercicio": cc.pk, "tipo_persona": tp_na.pk},
    ).content.decode()
    assert 'data-casilla-numero="5"' in html_a
    assert 'data-casilla-numero="6"' in html_a

    ej_mfs = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    tp_mfs = ej_mfs.tipos_persona.get(clave="fisica")
    html_b = client.get(
        reverse("recepcion:registrar"),
        {"ejercicio": ej_mfs.pk, "tipo_persona": tp_mfs.pk},
    ).content.decode()
    for inciso in ("10a", "10b", "10c", "11a", "12a", "13a"):
        assert f'data-casilla-numero="{inciso}"' in html_b


def test_hu_1_1_servidor_ignora_casilla_desactivada_y_no_exige_generados(
    catalogos, usuarios, cc,
):
    mun = Municipio.objects.get(nombre="Amecameca")
    tp_fis = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.filter(vigente=True, seleccionable=True).first()
    docs = {
        "CC-REQ-06": {"estado": "entregado", "archivo": _pdf("ine.pdf")},
        "CC-REQ-07": {"estado": "entregado", "archivo": _pdf("dom.pdf")},
        "CC-REQ-08": {"estado": "entregado", "archivo": _pdf("curp.pdf")},
        "CC-REQ-10": {"estado": "entregado", "archivo": _pdf("prop.pdf")},
        "CC-REQ-13": {"estado": "entregado", "archivo": _pdf("croquis.pdf")},
        "CC-REQ-21": {"estado": "entregado", "archivo": _pdf("propuesta.pdf")},
        "CC-REQ-17": {"estado": "entregado", "archivo": _pdf("rep_indebido.pdf")},
    }
    exp = servicios.registrar_solicitud(
        usuarios["del_amecameca"],
        servicios.DatosSolicitud(
            ejercicio=cc,
            municipio=mun,
            nombre_predio="Predio Formato A",
            tipo_persona=tp_fis,
            modalidad=mod,
            solicitante_nombre="Rosa Martínez",
            solicitante_tipo="fisica",
            localidad="Amecameca",
            superficie_solicitada_ha=Decimal("5.0000"),
            con_representante_legal=False,
            documentos_registro=docs,
            exigir_documentos=True,
        ),
    )
    assert exp.acuses.filter(tipo="recepcion").exists()
    assert exp.revisiones.get(requisito__clave="CC-REQ-02").estado == EstadoRevision.ENTREGADO
    assert exp.revisiones.get(requisito__clave="CC-REQ-05").estado == EstadoRevision.ENTREGADO
    rev_rep = exp.revisiones.get(requisito__clave="CC-REQ-17")
    assert rev_rep.estado == EstadoRevision.NO_APLICA
    assert rev_rep.documento_id is None

    docs_incompletos = dict(docs)
    docs_incompletos.pop("CC-REQ-06")
    with pytest.raises(ValidationError) as exc:
        servicios.registrar_solicitud(
            usuarios["del_amecameca"],
            servicios.DatosSolicitud(
                ejercicio=cc,
                municipio=mun,
                nombre_predio="Predio Incompleto",
                tipo_persona=tp_fis,
                modalidad=mod,
                solicitante_nombre="Rosa Martínez",
                solicitante_tipo="fisica",
                localidad="Amecameca",
                superficie_solicitada_ha=Decimal("5.0000"),
                con_representante_legal=False,
                documentos_registro=docs_incompletos,
                exigir_documentos=True,
            ),
        )
    assert "CC-REQ-06" in " ".join(exc.value.messages)
