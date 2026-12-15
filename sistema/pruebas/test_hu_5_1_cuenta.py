"""HU-5.1 · Lectura local del estado de cuenta y conservación de la versión correcta."""
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image, PngImagePlugin
from pypdf import PdfWriter

from nucleo.documentos_prueba import pdf
from pagos import cuentas, solicitudes
from pruebas.fixtures_m3 import aprobadas, contratadas, delegado_de, en_delegacion, modelo_validado, notificadas  # noqa: F401


def _pdf_metadatos(datos):
    documento = PdfWriter()
    documento.add_blank_page(width=150, height=100)
    documento.add_metadata(datos)
    salida = BytesIO()
    documento.write(salida)
    return SimpleUploadedFile("prueba.pdf", salida.getvalue(), "application/pdf")


def _estado():
    return SimpleUploadedFile("estado.pdf", pdf("documento_bancario", cuenta="00123456789"), "application/pdf")


def test_hu_5_1_lee_metadatos_y_texto_sin_confundir_clabe():
    assert cuentas.detectar(_pdf_metadatos({"/NumeroCuenta": "001-234 56789"})) == "00123456789"
    assert cuentas.detectar(_pdf_metadatos({"/Subject": "CLABE: 999000000000000000"})) == ""
    assert cuentas.detectar(_pdf_metadatos({"/Title": "Cuenta: 12345678", "/NumeroCuenta": "002345678"})) == ""
    assert cuentas.detectar(_pdf_metadatos({"/Subject": "Cuenta: ****5678"})) == ""
    assert cuentas.detectar(_pdf_metadatos({"/Subject": "Cuenta: 00123456-****"})) == ""
    assert cuentas.detectar(_pdf_metadatos({"/Subject": "Cuenta: 00123456 XXXX"})) == ""
    assert cuentas.detectar(_pdf_metadatos({"/NumeroCuenta": "999000000000000000"})) == ""
    assert cuentas.detectar(SimpleUploadedFile("ilegible.pdf", b"%PDF-incompleto")) == ""
    archivo = _estado()
    assert cuentas.detectar(archivo) == "00123456789"
    assert archivo.tell() == 0


def test_hu_5_1_png_con_metadatos_y_foto_sin_texto():
    imagen = Image.new("RGB", (10, 10))
    datos = PngImagePlugin.PngInfo()
    datos.add_text("Número de cuenta", "003456789")
    salida = BytesIO()
    imagen.save(salida, "PNG", pnginfo=datos)
    assert cuentas.detectar(SimpleUploadedFile("estado.png", salida.getvalue())) == "003456789"
    salida = BytesIO()
    imagen.save(salida, "JPEG")
    assert cuentas.detectar(SimpleUploadedFile("foto.jpg", salida.getvalue())) == ""


@pytest.mark.django_db
def test_hu_5_1_acceso_cuenta_cifrada_y_cambio_de_comprobante(contratadas, usuarios, client):
    _, (exp,) = contratadas("PS")
    leer = reverse("pagos:comprobante_leer", args=[exp.folio])
    subir = reverse("pagos:comprobante_subir", args=[exp.folio])
    client.force_login(delegado_de(usuarios, exp))
    sugerencia = client.post(leer, {"archivo": _estado()})
    assert sugerencia.json()["numero"] == "00123456789" and "no-store" in sugerencia["Cache-Control"]
    assert not solicitudes.comprobantes_de(exp).exists()
    client.post(subir, {"archivo": _estado(), "numero_cuenta": "999000000000000000"})
    assert not solicitudes.comprobantes_de(exp).exists()
    assert client.post(subir, {"archivo": _estado(), "descripcion": "Original"}).status_code == 302
    original = solicitudes.comprobantes_de(exp).get()
    assert original.descripcion == "Original" and cuentas.leer_numero(original) == "00123456789"
    assert "00123456789" not in str(original.datos)
    assert original.archivo.read() == _estado().read()
    client.post(subir, {"archivo": _estado(), "numero_cuenta": "000-222 333", "revisada": "1"})
    vigente = solicitudes.comprobantes_de(exp).first()
    assert cuentas.leer_numero(vigente) == "000222333"
    assert cuentas.leer_numero(solicitudes.comprobantes_de(exp).get(pk=original.pk)) == "00123456789"
    assert not exp.eventos.filter(tipo="comprobante_cuenta", descripcion__contains="000222333").exists()
    consultar = reverse("pagos:comprobante_numero", args=[exp.folio, vigente.pk])
    client.force_login(usuarios["finanzas"])
    respuesta = client.post(consultar)
    assert respuesta.json()["numero"] == "000222333" and "no-store" in respuesta["Cache-Control"]
    assert client.post(leer, {"archivo": _estado()}).status_code == 403
    client.force_login(usuarios["juridica"])
    assert client.post(consultar).status_code in (403, 404)


@pytest.mark.django_db
def test_hu_5_1_permite_descartar_sugerencia_y_subir_solo_el_archivo(contratadas, usuarios, client):
    _, (exp,) = contratadas("CC")
    client.force_login(delegado_de(usuarios, exp))
    client.post(reverse("pagos:comprobante_subir", args=[exp.folio]),
                {"archivo": _estado(), "revisada": "1", "numero_cuenta": ""})
    assert cuentas.leer_numero(solicitudes.comprobantes_de(exp).get()) == ""
