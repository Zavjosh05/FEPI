"""Pruebas de estructura de documentos del registro en los seis programas (Paso 12 + A-07: S-9, S-10, S-11)."""
from datetime import date
from decimal import Decimal
import re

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


def _jpg_160x200(nombre="foto.jpg"):
    # Cabecera JPEG mínima válida con marcador SOF0 declarando 160x200 px
    sof0 = b"\xff\xc0\x00\x11\x08\x00\xc8\x00\xa0\x03\x01\x11\x00\x02\x11\x00\x03\x11\x00"
    return SimpleUploadedFile(nombre, b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00" + sof0 + b"\xff\xd9", content_type="image/jpeg")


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
    """A-07: conserva la numeración oficial de las casillas activas y NO pinta filas grises de las inactivas."""
    client.force_login(usuarios["del_amecameca"])
    tp = cc.tipos_persona.get(clave=tipo_clave)
    resp = client.get(
        reverse("recepcion:registrar"),
        {"ejercicio": cc.pk, "tipo_persona": tp.pk},
    )
    assert resp.status_code == 200
    html = resp.content.decode()
    assert 'data-formato="FO-PB-501-A"' in html
    assert 'data-casilla-activa="0"' not in html
    assert "No aplica a este perfil" not in html
    assert '<option value="no_aplica"' not in html
    for num in activas_esperadas:
        assert f'data-casilla-numero="{num}"' in html
    for num in inactivas_esperadas:
        assert f'data-casilla-numero="{num}"' not in html


def test_hu_1_1_documentos_formato_a_fisica(client, catalogos, usuarios, cc):
    client.force_login(usuarios["del_amecameca"])
    tp = cc.tipos_persona.get(clave="fisica")
    html = client.get(reverse("recepcion:registrar"), {"ejercicio": cc.pk, "tipo_persona": tp.pk}).content.decode()
    assert 'data-casilla-numero="5"' not in html
    assert 'data-casilla-numero="6"' not in html
    assert 'data-casilla-activa="0"' not in html


def test_hu_1_1_documentos_formato_a_nucleo_agrario(client, catalogos, usuarios, cc):
    client.force_login(usuarios["del_amecameca"])
    tp = cc.tipos_persona.get(clave="nucleo_agrario")
    html = client.get(reverse("recepcion:registrar"), {"ejercicio": cc.pk, "tipo_persona": tp.pk}).content.decode()
    assert 'data-casilla-numero="5"' in html
    assert 'data-casilla-numero="6"' in html
    assert 'data-casilla-numero="7"' not in html


def test_hu_1_1_documentos_formato_a_juridica_colectiva(client, catalogos, usuarios, cc):
    client.force_login(usuarios["del_amecameca"])
    tp = cc.tipos_persona.get(clave="juridica_colectiva")
    html = client.get(reverse("recepcion:registrar"), {"ejercicio": cc.pk, "tipo_persona": tp.pk}).content.decode()
    assert 'data-casilla-numero="7"' in html
    assert 'data-casilla-numero="5"' not in html


def test_hu_1_1_documentos_formato_b_etf(client, catalogos, usuarios):
    client.force_login(usuarios["del_amecameca"])
    ej_mfs = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    tp = ej_mfs.tipos_persona.get(clave="fisica")
    mod_etf = ej_mfs.modalidades.filter(vigente=True, seleccionable=True).first()
    html = client.get(
        reverse("recepcion:registrar"),
        {"ejercicio": ej_mfs.pk, "tipo_persona": tp.pk, "modalidad": mod_etf.pk},
    ).content.decode()
    assert 'data-formato="FO-PB-501-B"' in html
    assert 'data-casilla-numero="8"' in html
    assert 'data-casilla-numero="10a"' not in html
    assert 'data-casilla-numero="10b"' not in html
    assert 'data-casilla-numero="10c"' not in html
    assert 'data-casilla-activa="0"' not in html


def test_hu_1_1_documentos_formato_b_cadena_custodia(client, catalogos, usuarios):
    client.force_login(usuarios["del_amecameca"])
    ej_mfs = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    tp = ej_mfs.tipos_persona.get(clave="fisica")
    mod_cad = next(
        m for m in ej_mfs.modalidades.filter(vigente=True, seleccionable=True)
        if "cadena" in m.nombre.lower() and "mantenimiento" not in m.nombre.lower()
    )
    html = client.get(
        reverse("recepcion:registrar"),
        {"ejercicio": ej_mfs.pk, "tipo_persona": tp.pk, "modalidad": mod_cad.pk},
    ).content.decode()
    assert 'data-casilla-numero="8"' not in html
    assert 'data-casilla-numero="10a"' in html
    assert 'data-casilla-numero="10b"' in html
    assert 'data-casilla-numero="10c"' in html


def test_hu_1_1_no_pide_lo_que_genera_el_sistema(client, catalogos, usuarios, cc):
    client.force_login(usuarios["del_amecameca"])
    tp = cc.tipos_persona.get(clave="fisica")
    html = client.get(reverse("recepcion:registrar"), {"ejercicio": cc.pk, "tipo_persona": tp.pk}).content.decode()
    assert 'data-prueba="documentos-generados-sistema"' in html
    assert "FO-PB-501" in html
    assert "FO-PB-502" in html
    for clave_no_subir in ("CC-REQ-01", "CC-REQ-02", "CC-REQ-03", "CC-REQ-05", "CC-REQ-20"):
        assert f'name="doc_archivo_{clave_no_subir}"' not in html


def test_hu_1_1_casillas_subnumeradas_y_sin_filas_grises_en_seis_programas(client, catalogos, usuarios):
    """A-07 (S-10): en los seis programas no hay filas grises ni dos filas con el mismo número de casilla."""
    client.force_login(usuarios["del_amecameca"])
    for clave in ("CC", "MFS", "PS", "RHF", "PSA", "PEG"):
        ej = Ejercicio.objects.get(programa__clave=clave, anio=2026)
        tp = ej.tipos_persona.filter(clave="nucleo_agrario").first() or ej.tipos_persona.first()
        html = client.get(
            reverse("recepcion:registrar"),
            {"ejercicio": ej.pk, "tipo_persona": tp.pk},
        ).content.decode()
        assert 'data-casilla-activa="0"' not in html, f"{clave} aún muestra filas inactivas"
        assert "No aplica a este perfil" not in html, f"{clave} aún muestra texto No aplica a este perfil"
        assert '<option value="no_aplica"' not in html, f"{clave} aún muestra opción No aplica"
        etiquetas = re.findall(r'data-casilla-etiqueta="([^"]+)"', html)
        assert etiquetas, f"{clave} sin casillas activas"
        assert len(etiquetas) == len(set(etiquetas)), f"{clave} tiene etiquetas de casilla repetidas: {etiquetas}"


def test_hu_1_1_peg_casilla_1_obligatoria_con_archivo_probosque_req_01_y_foto_obligatoria(client, catalogos, usuarios):
    """A-07 (S-9, S-10, S-11): PEG-REQ-02 obligatoria con Obra en PROBOSQUE fuera de refrendo,
    PEG-REQ-01 en generados, subnumeración 3.1/3.2..7.3 y PEG-REQ-17 obligatoria."""
    client.force_login(usuarios["del_amecameca"])
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    html = client.get(reverse("recepcion:registrar"), {"ejercicio": peg.pk}).content.decode()

    # PEG-REQ-01 aparece en «Documentos que genera el sistema» con su clave
    assert "PEG-REQ-01" in html
    assert "Solicitud Única" in html
    assert "la genera el sistema; no se sube" in html
    assert 'name="doc_archivo_PEG-REQ-01"' not in html

    # Subnumeración en PEG: 3.1/3.2, 5.1/5.2, 6.1/6.2, 7.1/7.2/7.3
    for sub in ("3.1", "3.2", "5.1", "5.2", "6.1", "6.2", "7.1", "7.2", "7.3"):
        assert f'data-casilla-etiqueta="{sub}"' in html, f"Falta subnumeración {sub} en PEG"

    # PEG-REQ-02 es obligatoria, ofrece «Obra en PROBOSQUE» incluso fuera de refrendo y no tiene opción No aplica
    assert 'data-req-clave="PEG-REQ-02"' in html
    assert 'name="doc_archivo_pb_PEG-REQ-02"' in html
    assert "Ya obra en PROBOSQUE (no se sube). Fecha del documento:" in html
    assert 'data-prueba="ayuda-obra-en-probosque"' in html
    assert 'class="req-obligatorio" data-req-clave="PEG-REQ-02"' in html

    # PEG-REQ-17 (fotografía) es obligatoria (S-11)
    assert 'class="req-obligatorio" data-req-clave="PEG-REQ-17"' in html

    # Servidor: PEG-REQ-02 acepta «Obra en PROBOSQUE» con fecha fuera de refrendo, y rechaza «No aplica»
    from django.utils import timezone

    hoy = timezone.localdate()
    mun = Municipio.objects.get(nombre="Amecameca")
    tp_na = peg.tipos_persona.get(clave="nucleo_agrario")
    docs_ok = {
        "PEG-REQ-02": {"estado": "entregado", "en_archivo_probosque": True, "fecha_documento": date(2025, 6, 15)},
        "PEG-REQ-03": {"estado": "entregado", "archivo": _pdf("acta.pdf")},
        "PEG-REQ-04": {"estado": "entregado", "archivo": _pdf("carta.pdf")},
        "PEG-REQ-06": {"estado": "entregado", "archivo": _pdf("compromiso.pdf")},
        "PEG-REQ-07": {"estado": "entregado", "archivo": _pdf("cert.pdf")},
        "PEG-REQ-08": {"estado": "entregado", "archivo": _pdf("penales.pdf"), "fecha_documento": hoy},
        "PEG-REQ-10": {"estado": "entregado", "archivo": _pdf("medico.pdf"), "fecha_documento": hoy},
        "PEG-REQ-11": {"estado": "entregado", "archivo": _pdf("nac.pdf")},
        "PEG-REQ-12": {"estado": "entregado", "archivo": _pdf("dom.pdf"), "fecha_documento": hoy},
        "PEG-REQ-15": {"estado": "entregado", "archivo": _pdf("curp.pdf")},
        "PEG-REQ-16": {"estado": "entregado", "archivo": _pdf("ine.pdf")},
        "PEG-REQ-17": {"estado": "entregado", "archivo": _jpg_160x200("foto.jpg")},
    }
    exp = servicios.registrar_solicitud(
        usuarios["del_amecameca"],
        servicios.DatosSolicitud(
            ejercicio=peg, municipio=mun, nombre_predio="Ejido Obra PROBOSQUE",
            tipo_persona=tp_na, solicitante_nombre="Ejido San Pedro", solicitante_tipo="nucleo_agrario",
            beneficiaria_nombre="Juan Guardabosque", es_refrendo=False,
            documentos_registro=docs_ok, exigir_documentos=True,
        ),
    )
    rev02 = exp.revisiones.get(requisito__clave="PEG-REQ-02")
    assert rev02.estado == EstadoRevision.ENTREGADO
    assert rev02.en_archivo_probosque is True
    assert rev02.fecha_documento == date(2025, 6, 15)
    # Validación automática también la da por válida
    ev02 = next(e for e in servicios.evaluar_para_validacion(exp) if e.revision.requisito.clave == "PEG-REQ-02")
    assert ev02.valida is True

    # Rechaza «no_aplica» en PEG-REQ-02 y en PEG-REQ-17
    for clave_oblig in ("PEG-REQ-02", "PEG-REQ-17"):
        docs_mal = dict(docs_ok)
        docs_mal[clave_oblig] = {"estado": "no_aplica"}
        with pytest.raises(ValidationError) as exc:
            servicios.registrar_solicitud(
                usuarios["del_amecameca"],
                servicios.DatosSolicitud(
                    ejercicio=peg, municipio=mun, nombre_predio=f"Ejido Mal {clave_oblig}",
                    tipo_persona=tp_na, solicitante_nombre="Ejido San Pedro", solicitante_tipo="nucleo_agrario",
                    beneficiaria_nombre="Juan Guardabosque", es_refrendo=False,
                    documentos_registro=docs_mal, exigir_documentos=True,
                ),
            )
        assert clave_oblig in " ".join(exc.value.messages)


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
