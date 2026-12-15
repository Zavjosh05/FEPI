"""HU-5.1 · La Delegación coteja el número sugerido antes de guardar el comprobante."""
from playwright.sync_api import expect

from nucleo.demo import pdf_prueba
from nucleo.documentos_prueba import pdf
from pruebas.fixtures_m3 import aprobadas, contratadas, delegado_de, en_delegacion, modelo_validado, notificadas  # noqa: F401


def test_hu_5_1_precarga_correccion_y_consulta(datos_e2e, contratadas, usuarios, page, live_server, entrar, tmp_path):
    _, (exp,) = contratadas("PS")
    entrar(delegado_de(usuarios, exp).username)
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=pagos")
    archivo = tmp_path / "cuenta.pdf"
    archivo.write_bytes(pdf("documento_bancario", cuenta="00123456789"))
    otro = tmp_path / "otro.pdf"
    otro.write_bytes(pdf_prueba("Comprobante sin número"))
    form = page.locator("#form-comprobante")
    entrada = form.locator("input[type=file]")
    numero = form.locator("[name=numero_cuenta]")
    entrada.set_input_files(archivo)
    expect(numero).to_have_value("00123456789")
    entrada.set_input_files(otro)
    expect(numero).to_have_value("")
    expect(form).to_contain_text("No se identificó una cuenta única")
    entrada.set_input_files(archivo)
    expect(numero).to_have_value("00123456789")
    numero.fill("000222333")
    form.get_by_role("button", name="Guardar", exact=True).click()
    fila = page.locator("[data-ver-cuenta]")
    expect(fila).to_contain_text("•••• 2333")
    assert "000222333" not in page.content()
    fila.get_by_role("button", name="Mostrar número").click()
    expect(fila).to_contain_text("000222333")
    fila.get_by_role("button", name="Ocultar número").click()
    expect(fila).to_contain_text("•••• 2333")
