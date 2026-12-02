"""D-49 · Los avisos de la bandeja se pliegan: cerrados por omisión, se abren con un clic o con «Abrir todos» y el
navegador recuerda cuáles quedaron abiertos."""
from playwright.sync_api import expect

from pruebas.fixtures_m3 import aprobadas  # noqa: F401


def test_bandeja_avisos_plegables(datos_e2e, aprobadas, browser, live_server, contrasena):  # noqa: F811
    sesion, _ = aprobadas("PS")
    # Navegador nuevo, sin la preferencia «todos abiertos» que usan los demás recorridos.
    contexto = browser.new_context(viewport={"width": 1366, "height": 900}, locale="es-MX")
    page = contexto.new_page()
    page.goto(f"{live_server.url}/entrar/")
    page.fill("#id_username", "dir_drff")
    page.fill("#id_password", contrasena)
    page.click("button[type=submit]")
    page.wait_for_url("**/bandeja/**")

    panel = page.locator("[data-prueba=panel-por-publicar]")
    enlace = panel.locator("a", has_text=f"Sesión {sesion.numero}")
    expect(panel.locator("summary")).to_contain_text("Listados autorizados por publicar")
    expect(panel).not_to_have_attribute("open", "")
    expect(enlace).to_be_hidden()

    panel.locator("summary").click()
    expect(enlace).to_be_visible()
    page.reload()
    expect(page.locator("[data-prueba=panel-por-publicar] a", has_text=f"Sesión {sesion.numero}")).to_be_visible()

    boton = page.locator("[data-prueba=alternar-avisos]")
    if page.locator("details.aviso-bandeja").count() > 1:
        expect(boton).to_have_text("Abrir todos")
        boton.click()
    expect(page.locator("details.aviso-bandeja:not([open])")).to_have_count(0)
    expect(boton).to_have_text("Cerrar todos")
    boton.click()
    expect(page.locator("details.aviso-bandeja[open]")).to_have_count(0)
    expect(boton).to_have_text("Abrir todos")
    contexto.close()
