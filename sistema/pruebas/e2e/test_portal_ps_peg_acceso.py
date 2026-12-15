"""HU-4.1 · W-69. Ayuda, distinción entre los códigos y activación desde el navegador."""
import pytest
from playwright.sync_api import expect

from pruebas.fixtures_m3 import aprobadas, en_delegacion, modelo_validado, notificadas  # noqa: F401
from pruebas.fixtures_m4 import CONTRASENA_PORTAL, CURPS
from pruebas.test_portal import _activar, firmado  # noqa: F401


@pytest.mark.parametrize("programa", ["PS", "PEG"])
def test_hu_4_1_identificar_el_codigo_del_acuse(datos_e2e, page, live_server, firmado, programa, captura):
    exp = firmado(programa, curp=CURPS.get(programa))
    _, acceso, consulta = _activar(exp)
    page.goto(f"{live_server.url}/portal/entrar/")
    page.get_by_text("¿Perdió el acuse u olvidó su contraseña?").click()
    expect(page.locator("details")).to_contain_text("no restablece su contraseña")
    if programa == "PS":
        captura("01_ayuda_portal")
    page.get_by_role("link", name="Primer acceso", exact=True).click()

    def enviar(codigo):
        page.fill("#curp", exp.beneficiaria.curp)
        page.fill("#codigo", codigo)
        page.fill("#contrasena", CONTRASENA_PORTAL)
        page.fill("#confirmacion", CONTRASENA_PORTAL)
        page.get_by_role("button", name="Activar mi cuenta").click()

    enviar(consulta)
    expect(page.locator(".alert-danger")).to_contain_text("Ese es el código de consulta")
    if programa == "PS":
        # Solo se captura el formulario vacío, nunca los códigos ni la CURP.
        for campo in ("curp", "codigo", "contrasena", "confirmacion"):
            expect(page.locator("#" + campo)).to_have_value("")
        captura("02_distinguir_codigos")
    enviar(acceso.replace("-", ""))
    expect(page.locator('[data-prueba="mis-expedientes"]')).to_contain_text(exp.folio)
