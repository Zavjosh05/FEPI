"""W-71, C1 · Recorrido del Guardabosque en el portal: confirmar el depósito, descargar su acuse, corregirlo cuando la
Delegación lo observa y ver la recepción verificada (HU-4.1 y HU-5.2, ROP PEG 10.1 fr. XV)."""
from playwright.sync_api import expect

from nucleo.demo import pdf_prueba
from pagos import pagos
from pruebas.fixtures_m2 import peg  # noqa: F401
from pruebas.fixtures_m3 import aprobadas, contratadas, delegado_de, en_delegacion, modelo_validado, notificadas  # noqa: F401
from pruebas.fixtures_m4 import CONTRASENA_PORTAL
from pruebas.test_peg_pagos_cierre import guardabosque  # noqa: F401
from pruebas.test_portal_peg_depositos import _pagar_ministracion


def test_c1_recorrido_confirmar_descargar_y_corregir_el_acuse_del_deposito(datos_e2e, guardabosque, usuarios, page,
                                                                           live_server, captura, tmp_path):
    exp = guardabosque
    _pagar_ministracion(usuarios, exp, 1)
    deleg = delegado_de(usuarios, exp)

    page.goto(f"{live_server.url}/portal/entrar/")
    page.fill("#curp", exp.portal["curp"])
    page.fill("#contrasena", CONTRASENA_PORTAL)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/portal/expediente/{exp.folio}/")

    toca = page.locator('[data-prueba="lo-que-le-toca"]')
    expect(toca.locator('[data-pendiente="deposito:1"]')).to_contain_text("Confirmar que recibió el depósito")
    toca.locator('[data-prueba="confirmar-deposito"]').click()
    m1 = page.locator("#deposito-m1")
    expect(m1).to_have_attribute("data-estado-deposito", "enviado")
    captura("01_deposito_por_confirmar")
    m1.get_by_role("button", name="Confirmar recepción").click()

    m1 = page.locator("#deposito-m1")
    expect(m1).to_have_attribute("data-estado-deposito", "recibido_por_verificar")
    expect(page.locator(".alert-success")).to_contain_text("ministración 1 confirmada")
    enlace = m1.locator('[data-prueba="acuse-deposito"]')
    folio = enlace.inner_text()
    assert page.request.get(live_server.url + enlace.get_attribute("href")).status == 200
    descarga = m1.locator('[data-prueba="descargar-acuse-deposito"]')
    assert page.request.get(live_server.url + descarga.get_attribute("href")).status == 200
    captura("02_acuse_del_deposito")

    pagos.verificar_recepcion_pago(deleg, exp.solicitudes_pago.get(ministracion=1).pago, resultado="devuelto",
                                   observaciones="Falta la firma del Guardabosque.")
    page.reload()
    expect(page.locator('[data-pendiente="deposito:1"]')).to_contain_text("Falta la firma del Guardabosque.")
    m1 = page.locator("#deposito-m1")
    expect(m1.locator('[data-prueba="motivo-observacion"]')).to_contain_text("Falta la firma")
    firmado = tmp_path / "acuse_firmado.pdf"
    firmado.write_bytes(pdf_prueba("Acuse firmado del depósito"))
    m1.locator("input[type=file]").set_input_files(str(firmado))
    captura("03_corregir_acuse_observado")
    m1.get_by_role("button", name="Enviar acuse corregido").click()

    m1 = page.locator("#deposito-m1")
    expect(m1).to_have_attribute("data-estado-deposito", "recibido_por_verificar")
    expect(m1.locator('[data-prueba="acuses-anteriores"]')).to_contain_text("Acuses anteriores (1)")
    m1.locator('[data-prueba="acuses-anteriores"] summary').click()
    expect(m1.locator('[data-prueba="acuses-anteriores"]')).to_contain_text(folio)

    pagos.verificar_recepcion_pago(deleg, exp.solicitudes_pago.get(ministracion=1).pago, resultado="revisado")
    page.reload()
    m1 = page.locator("#deposito-m1")
    expect(m1).to_have_attribute("data-estado-deposito", "verificado")
    expect(m1.locator("form")).to_have_count(0)
    expect(page.locator('[data-pendiente="deposito:1"]')).to_have_count(0)
    captura("04_recepcion_verificada")
