"""B-10 (W-51) · Acta del Comité en los recorridos: asistentes en lista y votación con opciones fijas."""
from playwright.sync_api import expect


def llenar_acta(page, sentido="unanimidad"):
    """Agrega a todos los integrantes a la lista de asistencia y elige el sentido de la votación.

    P-90: «Agregar a todos» funciona con ``acta_comite.js``, que se carga al final de la página; si el clic llega antes,
    no agrega a nadie y el acta se rechaza («Agregue a la lista…»). Se espera a que el script marque la lista como lista
    y se comprueba que quedó al menos una persona."""
    expect(page.locator("[data-prueba=lista-asistentes][data-listo='1']")).to_have_count(1)
    page.click("[data-prueba=agregar-todos]")
    expect(page.locator("[data-prueba=lista-asistentes] li.asistente:not([hidden])").first).to_be_visible()
    page.check(f"input[name=sentido][value={sentido}]")
