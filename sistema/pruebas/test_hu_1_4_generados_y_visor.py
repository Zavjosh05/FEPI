"""HU-1.2 y HU-1.4 (A-09, P-70): documentos generados por el sistema, requisitos ya entregados, no aplica ocultos y visor."""
from decimal import Decimal
import re

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from nucleo.demo import completar_requisitos
from nucleo.models import Ejercicio, Municipio, Usuario
from recepcion import servicios
from recepcion.models import EstadoRevision

pytestmark = pytest.mark.django_db


def _pdf(nombre="doc.pdf"):
    return SimpleUploadedFile(nombre, b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n", content_type="application/pdf")


def test_hu_1_2_peg_req_01_generado_por_sistema_y_guarda_sin_archivo(client, catalogos, usuarios, contrasena):
    """P-70 / A-09: PEG-REQ-01 aparece como generado por el sistema, se guarda sin archivo y no muestra Revisar ni file input."""
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = peg.tipos_persona.get(clave="nucleo_agrario")
    mod = peg.modalidades.filter(vigente=True, seleccionable=True).first()
    del_ame = usuarios["del_amecameca"]

    exp = servicios.registrar_solicitud(
        del_ame,
        servicios.DatosSolicitud(
            ejercicio=peg, municipio=mun, nombre_predio="Ejido PEG Visor",
            tipo_persona=tp, modalidad=mod, solicitante_nombre="Ejido San Pedro",
            solicitante_tipo="nucleo_agrario", localidad="Amecameca",
            superficie_solicitada_ha=Decimal("10.0000"),
            beneficiaria_nombre="Juan Guardabosque",
            correo="ejido@ejemplo.mx",
        ),
    )
    rev_01 = exp.revisiones.get(requisito__clave="PEG-REQ-01")
    # P-70: revisar_requisito guarda ENTREGADO sin pedir archivo digitalizado
    servicios.revisar_requisito(del_ame, rev_01, EstadoRevision.ENTREGADO)
    rev_01.refresh_from_db()
    assert rev_01.estado == EstadoRevision.ENTREGADO and rev_01.documento is None

    # En la pestaña Requisitos aparece «Generado por el sistema» con botón Ver (visor) y sin botón Revisar ni input file
    client.login(username="del_amecameca", password=contrasena)
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=requisitos").content.decode()
    bloque = re.search(r'<tbody id="req-' + str(rev_01.pk) + r'"[\s\S]*?</tbody>', html)
    assert bloque is not None
    txt = bloque.group(0)
    assert "Generado por el sistema" in txt
    assert 'data-prueba="ver-generado"' in txt
    assert "Revisar" not in txt
    assert 'type="file"' not in txt

    # El PDF generado abre con HTTP 200 y empieza con %PDF
    url_pdf = reverse("recepcion:solicitud_generada_pdf", args=[exp.folio])
    resp_pdf = client.get(url_pdf)
    assert resp_pdf.status_code == 200 and resp_pdf.content.startswith(b"%PDF")


def test_hu_1_2_requisitos_entregados_no_vuelven_a_pedir_archivo_y_no_aplica_ocultos(client, nueva_solicitud, usuarios, contrasena):
    """A-09: requisitos ya entregados en ventanilla no muestran botón Revisar; requisitos «no_aplica» no se listan."""
    exp = nueva_solicitud()
    del_ame = usuarios["del_amecameca"]
    ine = exp.revisiones.get(requisito__clave="CC-REQ-06")
    servicios.revisar_requisito(del_ame, ine, EstadoRevision.ENTREGADO, archivo=_pdf("ine.pdf"))

    # Marcar un condicional como no_aplica
    cond = next(
        (r for r in exp.revisiones.select_related("requisito")
         if r.requisito.es_condicional and r.requisito.clave != "CC-REQ-06"),
        None,
    )
    if cond is not None:
        servicios.revisar_requisito(del_ame, cond, EstadoRevision.NO_APLICA)

    client.login(username="del_amecameca", password=contrasena)
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=requisitos").content.decode()

    # El entregado tiene botón Ver archivo del visor y NO tiene botón Revisar ni input file
    bloque_ine = re.search(r'<tbody id="req-' + str(ine.pk) + r'"[\s\S]*?</tbody>', html)
    assert bloque_ine is not None
    txt_ine = bloque_ine.group(0)
    assert 'data-prueba="ver-archivo-requisito"' in txt_ine
    assert 'data-visor-url=' in txt_ine
    assert "Revisar" not in txt_ine
    assert 'type="file"' not in txt_ine

    # El marcado no_aplica no aparece en la tabla
    if cond is not None:
        assert f'id="req-{cond.pk}"' not in html


def test_hu_1_4_validar_muestra_generados_y_visor_sin_no_aplica(client, nueva_solicitud, usuarios, contrasena):
    """A-09: en Validar los documentos generados aparecen sin checkbox y todos los archivos se abren con el visor."""
    exp = nueva_solicitud()
    del_ame = usuarios["del_amecameca"]
    completar_requisitos(del_ame, exp)
    servicios.enviar_a_direccion(del_ame, exp)

    client.login(username="dir_drff", password=contrasena)
    html = client.get(f"/recepcion/expediente/{exp.folio}/validar/").content.decode()

    # CC-REQ-02 (Solicitud Única) y CC-REQ-05 (FO-PB-502) son generados por el sistema
    for clave in ("CC-REQ-02", "CC-REQ-05"):
        m = re.search(r'<tr[^>]*data-clave="' + clave + r'"[\s\S]*?</tr>', html)
        assert m is not None, f"Falta fila {clave} en Validar"
        fila = m.group(0)
        assert "Generado por el sistema" in fila
        assert 'data-prueba="ver-generado-validacion"' in fila
        assert 'name="faltante"' not in fila

    # CC-REQ-06 (entregado con archivo) abre en el visor (sin target="_blank")
    m_ine = re.search(r'<tr[^>]*data-clave="CC-REQ-06"[\s\S]*?</tr>', html)
    assert m_ine is not None
    assert 'data-prueba="ver-archivo-validacion"' in m_ine.group(0)
    assert 'target="_blank"' not in m_ine.group(0)

    # Ningún requisito marcado no_aplica aparece en la tabla de Validar
    for rev_na in exp.revisiones.filter(estado=EstadoRevision.NO_APLICA):
        assert f'data-clave="{rev_na.requisito.clave}"' not in html
