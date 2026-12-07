"""P-48: los avisos del sistema (mensajes de Django) salen en un contenedor flotante, en el sistema y en el portal."""
from pathlib import Path

from django.conf import settings


def test_nucleo_los_avisos_salen_en_el_contenedor_flotante(client, nueva_solicitud, contrasena):
    exp = nueva_solicitud()
    client.login(username="del_amecameca", password=contrasena)
    r = client.post(f"/recepcion/expediente/{exp.folio}/poligono/", {
        "levantado_por": "delegacion", "fecha_levantamiento": "2026-03-10"})
    html = r.content.decode()
    contenedor = html.split('<div id="mensajes"', 1)[1].split("</div>\n  </div>", 1)[0]
    assert 'data-prueba="mensajes-flotantes"' in contenedor and 'aria-live="polite"' in contenedor
    assert 'class="alert alert-danger' in contenedor and 'role="alert"' in contenedor
    assert "El polígono no se registró" in contenedor
    assert "js/mensajes.js" in html


def test_nucleo_el_portal_usa_el_mismo_contenedor_flotante():
    plantilla = (Path(settings.BASE_DIR) / "portal" / "templates" / "portal" / "base.html").read_text(encoding="utf-8")
    assert '<div id="mensajes" aria-live="polite" data-prueba="mensajes-flotantes">' in plantilla
    assert "js/mensajes.js" in plantilla


def test_nucleo_el_contenedor_de_avisos_es_fijo_y_los_errores_no_se_ocultan_solos():
    estaticos = Path(settings.BASE_DIR) / "estaticos"
    css = (estaticos / "css" / "probosque.css").read_text(encoding="utf-8")
    bloque = css.split("#mensajes {", 1)[1].split("}", 1)[0]
    assert "position: fixed" in bloque and "z-index" in bloque
    js = (estaticos / "js" / "mensajes.js").read_text(encoding="utf-8")
    assert 'classList.contains("alert-success") || aviso.classList.contains("alert-info")' in js
