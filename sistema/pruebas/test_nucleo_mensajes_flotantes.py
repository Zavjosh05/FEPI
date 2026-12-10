"""P-48 y Paso 15: avisos flotantes unificados con errores por campo, enlaces y foco al primer campo con error."""
from pathlib import Path

from django.conf import settings
from django.urls import reverse


def test_nucleo_los_avisos_salen_en_el_contenedor_flotante(client, cc, usuarios, contrasena):
    # W-51: el ejemplo ya no es el registro del polígono en «Ubicación» (lo levanta el técnico en /campo/), sino la
    # nueva sesión del Comité sin fecha (B-12)
    client.login(username="comite", password=contrasena)
    r = client.post("/dictamen/sesiones/nueva/", {"ejercicio": cc.pk, "tipo": "aprobacion", "caracter": "ordinaria",
                                                  "lugar": "Sala", "orden_del_dia": "Quórum"})
    html = r.content.decode()
    contenedor = html.split('<div id="mensajes"', 1)[1].split("</div>\n  </div>", 1)[0]
    assert 'data-prueba="mensajes-flotantes"' in contenedor and 'aria-live="polite"' in contenedor
    assert 'class="alert alert-danger' in contenedor and 'role="alert"' in contenedor
    assert "Revise los campos marcados" in contenedor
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
    assert "aria-invalid" in js and "aria-describedby" in js and "ProbosqueAvisos" in js


def test_nucleo_errores_registro_ajax_devuelven_diccionario_por_campo(client, catalogos, usuarios, cc):
    """Paso 15: el servidor devuelve errores ligados a cada campo ({campo: [mensajes]}) para el aviso flotante."""
    client.force_login(usuarios["del_amecameca"])
    r = client.post(
        reverse("recepcion:registrar"),
        {"ejercicio": cc.pk},
        HTTP_X_REGISTRO_AJAX="1",
    )
    assert r.status_code == 422
    datos = r.json()
    assert datos["ok"] is False
    assert isinstance(datos["field_errors"], dict)
    assert len(datos["field_errors"]) >= 2
    assert "nombre_predio" in datos["field_errors"]
    assert "solicitante_nombre" in datos["field_errors"]


def test_nucleo_a10_sin_recuadro_superior_y_sin_desborde_al_cerrar(client, catalogos, usuarios, cc):
    """A-10: el registro no tiene recuadro rojo superior, el aviso ordena en DOM, tiene «Siguiente error» y no desborda al cerrar."""
    client.force_login(usuarios["del_amecameca"])
    html = client.get(f"{reverse('recepcion:registrar')}?ejercicio={cc.pk}").content.decode()
    assert 'id="errores-registro-contenedor"' not in html
    assert 'data-prueba="error-registro"' not in html

    estaticos = Path(settings.BASE_DIR) / "estaticos"
    css = (estaticos / "css" / "probosque.css").read_text(encoding="utf-8")
    bloque = css.split("#mensajes {", 1)[1].split("}", 1)[0]
    assert "overflow-x: hidden" in bloque
    assert "#mensajes.mensajes-cerrando" in css
    js_msg = (estaticos / "js" / "mensajes.js").read_text(encoding="utf-8")
    assert "ordenarPorPosicionDom" in js_msg and "boton-siguiente-error" in js_msg and "Siguiente error" in js_msg
    assert "mensajes-cerrando" in js_msg
    js_reg = (estaticos / "js" / "registro_formulario.js").read_text(encoding="utf-8")
    assert "mostrarAlertaSuperior" not in js_reg
