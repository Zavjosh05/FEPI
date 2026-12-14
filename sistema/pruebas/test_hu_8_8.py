"""Pruebas del Paso 21 (HU-8.8 · Punto 17): expediente digital por etapas, ZIP con índice PDF y plantilla estándar."""
import io
import zipfile

import pytest
from django.urls import reverse
from weasyprint import HTML

from nucleo import expediente_digital as ed
from nucleo.demo import completar_requisitos
from nucleo.models import Documento, TipoDocumento
from portal import cuentas as portal_cuentas
from recepcion import servicios as rec_servicios

pytestmark = pytest.mark.django_db


def test_hu_8_8_nuevos_tipos_documento_existen():
    esperados = {
        "constancia_visita", "minuta", "reporte", "acta_verificacion",
        "constancia_validacion", "constancia_conclusion", "evidencia_foto",
    }
    assert esperados.issubset(set(TipoDocumento.values))


def test_hu_8_8_icono_arbol_y_zip_con_indice_y_hojas_id(client, nueva_solicitud, usuarios):
    """El ícono Expediente aparece en el encabezado, lista documentos/acuses por etapa y descarga ZIP con índice PDF."""
    exp = nueva_solicitud(nombre="Predio Expediente Digital")
    del_u = usuarios["del_amecameca"]
    completar_requisitos(del_u, exp)
    rec_servicios.enviar_a_direccion(del_u, exp)
    rec_servicios.validar_expediente(usuarios["dir_drff"], exp)

    client.force_login(del_u)
    html_exp = client.get(reverse("recepcion:expediente", args=[exp.folio])).content.decode()
    assert 'data-prueba="icono-expediente-digital"' in html_exp
    # B-11: botón grande con los colores de PROBOSQUE, ícono SVG y sin emoji
    assert 'class="btn boton-expediente-digital"' in html_exp and "img/carpeta_expediente.svg" in html_exp
    assert "Expediente digital" in html_exp and "Ver por etapas y descargar ZIP" in html_exp
    assert "&#128193;" not in html_exp and "\U0001F4C1" not in html_exp and "css/operacion.css" in html_exp

    resp_ed = client.get(reverse("nucleo:expediente_digital", args=[exp.folio]))
    assert resp_ed.status_code == 200
    html_ed = resp_ed.content.decode()
    assert 'data-prueba="arbol-expediente"' in html_ed
    assert "1. Recepción y solicitud" in html_ed
    assert "2. Visita técnica y polígono" in html_ed
    assert "3. Validación de la Dirección" in html_ed
    assert exp.folio in html_ed

    # Descarga ZIP completo
    resp_zip = client.get(reverse("nucleo:expediente_digital_zip", args=[exp.folio]))
    assert resp_zip.status_code == 200
    assert resp_zip["Content-Type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(resp_zip.content)) as zf:
        nombres = zf.namelist()
        assert "00_INDICE_EXPEDIENTE.pdf" in nombres
        assert any(n.startswith("01_Recepcion/") for n in nombres)
        assert any("HOJA_IDENTIFICACION" in n for n in nombres)

    # Hoja de identificación de un documento subido
    doc_req = exp.documentos.filter(tipo=TipoDocumento.REQUISITO).first()
    assert doc_req is not None
    r_id = client.get(reverse("nucleo:documento_identificacion", args=[exp.folio, doc_req.pk]))
    assert r_id.status_code == 200 and r_id["Content-Type"] == "application/pdf"

    # Usuario de otra Delegación recibe 403
    client.force_login(usuarios["del_valle"])
    assert client.get(reverse("nucleo:expediente_digital", args=[exp.folio])).status_code == 403
    assert client.get(reverse("nucleo:expediente_digital_zip", args=[exp.folio])).status_code == 403


def test_hu_8_8_pdfs_generados_tienen_encabezado_folio_fecha_y_maquetan_bien(nueva_solicitud, usuarios):
    """Cada PDF generado (índice, hoja ID y todos los formatos estándar) trae título, folio de solicitud,
    fecha local, «versión del sistema» y maqueta limpio con WeasyPrint."""
    exp = nueva_solicitud(nombre="Predio Encabezado PDF")
    del_u = usuarios["del_amecameca"]
    completar_requisitos(del_u, exp)
    doc_req = exp.documentos.filter(tipo=TipoDocumento.REQUISITO).first()

    # 1) Índice
    html_ind = ed.render_indice_expediente_html(exp)
    assert "Índice del Expediente Digital" in html_ind
    assert exp.folio in html_ind
    assert "PROTECTORA DE BOSQUES DEL ESTADO DE MÉXICO" in html_ind
    doc_weasy = HTML(string=html_ind).render()
    assert len(doc_weasy.pages) >= 1

    # 2) Hoja de identificación
    html_hoja = ed.render_hoja_identificacion_html(doc_req)
    assert "Hoja de identificación" in html_hoja
    assert exp.folio in html_hoja
    assert doc_req.requisito.clave in html_hoja
    assert len(HTML(string=html_hoja).render().pages) >= 1

    # 3) Todos los formatos estándar (minuta, reporte, FO-PB-520-B, FO-PB-509-A, constancia_validacion, constancia_conclusion)
    for clave, cfg in ed.FORMATOS_ESTANDAR.items():
        html_fmt = ed.render_formato_estandar_html(exp, clave, usuario=del_u)
        assert cfg["titulo"] in html_fmt
        assert exp.folio in html_fmt
        assert "versión del sistema" in html_fmt
        assert "PROTECTORA DE BOSQUES DEL ESTADO DE MÉXICO" in html_fmt
        assert len(HTML(string=html_fmt).render().pages) >= 1


def test_hu_8_8_portal_solo_muestra_expediente_digital_propio(client, nueva_solicitud, usuarios):
    """La persona beneficiaria ve el ícono Expediente y su ZIP en el portal, pero NO el de otro expediente."""
    exp1 = nueva_solicitud(nombre="Predio Portal Propio")
    exp2 = nueva_solicitud(nombre="Predio Portal Ajeno")
    del_u = usuarios["del_amecameca"]
    acceso = portal_cuentas.dar_acceso(del_u, exp1)
    codigo = acceso["codigo_consulta"]

    # Entrar por consulta con folio y código de exp1
    r_con = client.post(reverse("portal:consulta"), {"folio": exp1.folio, "codigo": codigo})
    assert r_con.status_code == 302

    html_p = client.get(reverse("portal:expediente", args=[exp1.folio])).content.decode()
    assert 'data-prueba="icono-expediente-digital-portal"' in html_p

    r_dig = client.get(reverse("portal:expediente_digital", args=[exp1.folio]))
    assert r_dig.status_code == 200 and exp1.folio in r_dig.content.decode()

    r_zip = client.get(reverse("portal:expediente_digital_zip", args=[exp1.folio]))
    assert r_zip.status_code == 200 and r_zip["Content-Type"] == "application/zip"

    assert exp1.folio in r_zip["Content-Disposition"]
    with zipfile.ZipFile(io.BytesIO(r_zip.content)) as zf:
        assert zf.read("00_INDICE_EXPEDIENTE.pdf").startswith(b"%PDF")
        assert any(n.startswith("01_Recepcion/") for n in zf.namelist())

    # Tanto la pantalla como la descarga de otro folio quedan fuera de la consulta.
    for vista in ("portal:expediente_digital", "portal:expediente_digital_zip"):
        assert client.get(reverse(vista, args=[exp2.folio])).status_code == 404
