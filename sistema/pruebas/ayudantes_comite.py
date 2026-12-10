"""B-10 (W-51) · Acta del Comité en los recorridos: asistentes en lista y votación con opciones fijas."""


def llenar_acta(page, sentido="unanimidad"):
    """Agrega a todos los integrantes a la lista de asistencia y elige el sentido de la votación."""
    page.click("[data-prueba=agregar-todos]")
    page.check(f"input[name=sentido][value={sentido}]")
