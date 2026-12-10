"""Recorrido Playwright del Paso 14 (Punto 10): visor reutilizable de archivos (PDF, imagen zoom/giro, polígono Leaflet + coordenadas) y permiso 403."""
from decimal import Decimal
import json
import struct
import zlib

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from playwright.sync_api import expect

from nucleo.demo import cuadro_en_municipio
from nucleo.models import Documento, Ejercicio, Municipio, TipoDocumento, Usuario
from recepcion import servicios

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def _png_minimo():
    """Genera un PNG válido 2x2 sin dependencias externas."""
    def _chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0)
    raw = b"\x00\xff\x00\x00\x00\xff\x00\x00\x00\x00\xff\x00\xff\xff\x00"
    idat = zlib.compress(raw)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def test_hu_1_1_visor_pdf_imagen_poligono_y_permiso_403(datos_e2e, page, live_server, entrar, client, tmp_path):
    """Abre PDF, imagen (con zoom y giro) y polígono (mapa + tabla de coordenadas) antes y después de enviar;
    una persona sin permiso recibe HTTP 403 en nucleo:documento."""
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.filter(vigente=True, seleccionable=True).first()
    del_ame = Usuario.objects.get(username="del_amecameca")
    del_valle = Usuario.objects.get(username="del_valle")

    # Archivos de prueba locales
    ruta_pdf = tmp_path / "identificacion.pdf"
    ruta_pdf.write_bytes(b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n")
    ruta_png = tmp_path / "comprobante.png"
    ruta_png.write_bytes(_png_minimo())
    geom = cuadro_en_municipio(mun, 5)
    ruta_geo = tmp_path / "predio.geojson"
    ruta_geo.write_text(json.dumps({
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "properties": {}, "geometry": json.loads(geom.geojson)}],
    }))

    # 1) Antes de enviar: en el formulario de registro, abrir PDF, imagen (zoom y giro) y polígono (mapa + tabla)
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={cc.pk}")
    page.wait_for_selector("#tabla-documentos-registro")

    # PDF local
    inp_pdf = page.locator("input[name='doc_archivo_CC-REQ-06']")
    inp_pdf.set_input_files(str(ruta_pdf))
    fila_pdf = page.locator("tr[data-req-clave='CC-REQ-06']")
    fila_pdf.locator("[data-prueba='boton-ver-archivo']").click()
    expect(page.locator("[data-prueba='modal-visor']")).to_be_visible()
    expect(page.locator("[data-prueba='visor-pdf']")).to_be_visible()
    assert page.locator("[data-prueba='visor-pdf']").get_attribute("src").startswith("blob:")
    page.locator("#modal-visor-archivos .btn-close").click()
    expect(page.locator("[data-prueba='modal-visor']")).to_be_hidden()

    # Imagen local con zoom y giro
    inp_img = page.locator("input[name='doc_archivo_CC-REQ-07']")
    inp_img.set_input_files(str(ruta_png))
    fila_img = page.locator("tr[data-req-clave='CC-REQ-07']")
    fila_img.locator("[data-prueba='boton-ver-archivo']").click()
    expect(page.locator("[data-prueba='visor-imagen']")).to_be_visible()
    page.locator("[data-prueba='visor-zoom-mas']").click()
    page.locator("[data-prueba='visor-girar-der']").click()
    expect(page.locator("[data-prueba='visor-estado-img']")).to_contain_text("125 % · 90°")
    page.locator("#modal-visor-archivos .btn-close").click()
    expect(page.locator("[data-prueba='modal-visor']")).to_be_hidden()

    # Polígono local: mapa Leaflet + tabla de coordenadas
    inp_pol = page.locator("input[name='poligono_predio_archivo']")
    inp_pol.set_input_files(str(ruta_geo))
    fila_pol = page.locator("[data-prueba='fila-poligono-documentos']")
    fila_pol.locator("[data-prueba='boton-ver-archivo']").click()
    expect(page.locator("[data-prueba='visor-mapa']")).to_be_visible()
    expect(page.locator("[data-prueba='visor-tabla-coordenadas'] tbody tr")).not_to_have_count(0)
    page.locator("#modal-visor-archivos .btn-close").click()
    expect(page.locator("[data-prueba='modal-visor']")).to_be_hidden()

    # 2) Después de enviar: en la pestaña Documentos del expediente, abrir un documento PDF guardado y un GeoJSON
    exp = servicios.registrar_solicitud(
        del_ame,
        servicios.DatosSolicitud(
            ejercicio=cc,
            municipio=mun,
            nombre_predio="Predio Visor",
            tipo_persona=tp,
            modalidad=mod,
            solicitante_nombre="Ana Visor",
            solicitante_tipo="fisica",
            localidad="Amecameca",
            superficie_solicitada_ha=Decimal("5.0000"),
            poligono_predio_archivo=SimpleUploadedFile("predio_srv.geojson", ruta_geo.read_bytes(), content_type="application/geo+json"),
        ),
    )
    doc_pdf = Documento.objects.create(
        expediente=exp,
        tipo=TipoDocumento.REQUISITO,
        nombre="Identificación oficial.pdf",
        archivo=SimpleUploadedFile("ine_srv.pdf", ruta_pdf.read_bytes(), content_type="application/pdf"),
        registrado_por=del_ame,
        unidad=del_ame.unidad,
    )

    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=documentos")
    page.wait_for_selector("#tabla-documentos")
    btn_doc = page.locator(f"#tabla-documentos [data-prueba='ver-documento'][data-visor-url='{reverse('nucleo:documento', args=[doc_pdf.pk])}']")
    btn_doc.click()
    expect(page.locator("[data-prueba='visor-pdf']")).to_be_visible()
    assert reverse("nucleo:documento", args=[doc_pdf.pk]) in (page.locator("[data-prueba='visor-pdf']").get_attribute("src") or "")
    page.locator("#modal-visor-archivos .btn-close").click()

    # 3) Permiso 403 para usuario de otra Delegación (del_valle no puede ver documentos de Amecameca)
    client.force_login(del_valle)
    resp_403 = client.get(reverse("nucleo:documento", args=[doc_pdf.pk]))
    assert resp_403.status_code == 403


def test_hu_1_4_visor_en_validar_y_requisitos_generados(datos_e2e, page, live_server, entrar):
    """A-09: en la pantalla Validar de la Dirección, los archivos entregados y generados abren en el visor modal."""
    from nucleo.demo import completar_requisitos

    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.filter(vigente=True, seleccionable=True).first()
    del_ame = Usuario.objects.get(username="del_amecameca")

    exp = servicios.registrar_solicitud(
        del_ame,
        servicios.DatosSolicitud(
            ejercicio=cc, municipio=mun, nombre_predio="Predio Visor Validar",
            tipo_persona=tp, modalidad=mod, solicitante_nombre="Carlos Visor",
            solicitante_tipo="fisica", localidad="Amecameca",
            superficie_solicitada_ha=Decimal("5.0000"),
        ),
    )
    completar_requisitos(del_ame, exp)
    servicios.enviar_a_direccion(del_ame, exp)

    entrar("dir_drff")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/validar/")
    page.wait_for_selector("#tabla-validacion")

    # Abrir un documento generado por el sistema (CC-REQ-02) en el visor
    fila_gen = page.locator("tr[data-clave='CC-REQ-02']")
    expect(fila_gen).to_contain_text("Generado por el sistema")
    fila_gen.locator("[data-prueba='ver-generado-validacion']").click()
    expect(page.locator("[data-prueba='modal-visor']")).to_be_visible()
    expect(page.locator("[data-prueba='visor-pdf']")).to_be_visible()
    page.locator("#modal-visor-archivos .btn-close").click()
    expect(page.locator("[data-prueba='modal-visor']")).to_be_hidden()

    # Abrir un archivo entregado (CC-REQ-06) en el visor
    fila_ine = page.locator("tr[data-clave='CC-REQ-06']")
    fila_ine.locator("[data-prueba='ver-archivo-validacion']").click()
    expect(page.locator("[data-prueba='modal-visor']")).to_be_visible()
    expect(page.locator("[data-prueba='visor-pdf']")).to_be_visible()
    page.locator("#modal-visor-archivos .btn-close").click()
    expect(page.locator("[data-prueba='modal-visor']")).to_be_hidden()
