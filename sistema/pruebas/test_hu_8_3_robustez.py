"""HU-8.3 · El CRUD de programas y convocatorias no truena con datos malos (Punto 8 y 19, hallazgo AU-17).

Cada envío inválido del administrador debe regresar a la misma pantalla con un mensaje claro (nunca HTTP 500) y no
guardar nada; los enlaces de documentos solo aceptan http(s) y los archivos se revisan como en el resto del sistema.
"""
import pytest
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from convocatorias import servicios
from convocatorias.models import (
    BloqueConvocatoria,
    CampoExtra,
    Convocatoria,
    DocumentoConvocatoria,
    EstadoConvocatoria,
)
from nucleo.models import Programa


def _mensajes(resp):
    return " ".join(str(m) for m in get_messages(resp.wsgi_request))


@pytest.fixture
def conv_cc(usuarios):
    cc = Programa.objects.get(clave="CC")
    return servicios.guardar_convocatoria(
        usuarios["admin"], programa=cc, anio=2026, titulo="Convocatoria 2026 · Capturando Carbono",
        estado=EstadoConvocatoria.BORRADOR, abre_recepcion=True,
    )


@pytest.mark.django_db
def test_hu_8_3_convocatoria_repetida_o_con_datos_fuera_de_rango_da_mensaje_y_no_500(client, usuarios, conv_cc):
    client.force_login(usuarios["admin"])
    url = reverse("admin_convocatorias:convocatoria_nueva")
    base = {"programa": conv_cc.programa.pk, "anio": "2026", "titulo": "Otra CC 2026", "estado": "borrador"}
    casos = [
        (base, "Ya existe una convocatoria de CC para 2026"),
        ({**base, "anio": "-5"}, "entre 2000 y 2100"),
        ({**base, "anio": "2027", "titulo": "T" * 300}, "250 caracteres"),
        ({**base, "anio": "2027", "estado": "inventado"}, "Estado de convocatoria no válido"),
        ({**base, "anio": "2027", "apertura_recepcion": "2027-05-10", "cierre_recepcion": "2027-05-01"},
         "cierre de recepción no puede ser anterior"),
        ({**base, "anio": "2027", "fecha_publicacion": "2027-13-45"}, "fecha de publicación no es válida"),
    ]
    for datos, mensaje in casos:
        resp = client.post(url, datos)
        assert resp.status_code == 200, datos
        assert mensaje in _mensajes(resp), (datos, _mensajes(resp))
    assert Convocatoria.objects.filter(programa=conv_cc.programa).count() == 1

    # Editar el año de otra convocatoria hacia uno ocupado tampoco truena.
    otra = servicios.guardar_convocatoria(
        usuarios["admin"], programa=conv_cc.programa, anio=2027, titulo="CC 2027", estado="borrador",
    )
    resp = client.post(reverse("admin_convocatorias:convocatoria_editar", args=[otra.pk]),
                       {"_accion": "guardar", "anio": "2026", "titulo": "CC 2027", "estado": "borrador"})
    assert resp.status_code == 200
    assert "Ya existe una convocatoria de CC para 2026" in _mensajes(resp)
    otra.refresh_from_db()
    assert otra.anio == 2027


@pytest.mark.django_db
def test_hu_8_3_bloques_documentos_y_campos_extra_invalidos_dan_mensaje_y_no_500(client, usuarios, conv_cc):
    client.force_login(usuarios["admin"])
    url = reverse("admin_convocatorias:convocatoria_editar", args=[conv_cc.pk])
    casos = [
        ({"_accion": "agregar_bloque", "bloque_titulo": "B", "bloque_contenido": "x", "bloque_orden": "abc"}, "orden"),
        ({"_accion": "agregar_bloque", "bloque_titulo": "B", "bloque_contenido": "x", "bloque_orden": "-1"}, "orden"),
        ({"_accion": "agregar_bloque", "bloque_titulo": "B" * 250, "bloque_contenido": "x"}, "200 caracteres"),
        ({"_accion": "agregar_documento", "doc_titulo": "Reglas", "doc_url": "javascript:alert(1)"}, "http"),
        ({"_accion": "agregar_documento", "doc_titulo": "Reglas", "doc_url": "no es una url"}, "http"),
        ({"_accion": "agregar_documento", "doc_titulo": "Reglas", "doc_url": "https://x.mx/a.pdf", "doc_tipo": "otro_x"},
         "Tipo de documento no válido"),
        ({"_accion": "agregar_documento", "doc_titulo": "Reglas", "doc_url": "https://x.mx/a.pdf", "doc_orden": "uno"},
         "orden"),
        ({"_accion": "agregar_documento", "doc_titulo": "Reglas", "doc_url": "https://x.mx/a.pdf", "doc_formato": "F" * 30},
         "20 caracteres"),
        ({"_accion": "agregar_campo_extra", "extra_clave": "c" * 70, "extra_etiqueta": "Etiqueta"}, "60 caracteres"),
        ({"_accion": "agregar_campo_extra", "extra_clave": "dato", "extra_etiqueta": "Dato", "extra_tipo": "raro"},
         "Tipo de campo no válido"),
    ]
    for datos, mensaje in casos:
        resp = client.post(url, datos)
        assert resp.status_code == 302, datos
        assert mensaje in _mensajes(resp), (datos, _mensajes(resp))
    assert not BloqueConvocatoria.objects.filter(convocatoria=conv_cc).exists()
    assert not DocumentoConvocatoria.objects.filter(convocatoria=conv_cc).exists()
    assert not CampoExtra.objects.filter(convocatoria=conv_cc).exists()

    # Un PDF falso se rechaza; uno verdadero se guarda.
    falso = SimpleUploadedFile("reglas.pdf", b"esto no es un PDF", content_type="application/pdf")
    resp = client.post(url, {"_accion": "agregar_documento", "doc_titulo": "Reglas", "doc_archivo": falso})
    assert "no corresponde a lo solicitado" in _mensajes(resp)
    bueno = SimpleUploadedFile("reglas.pdf", b"%PDF-1.4\n%%EOF\n", content_type="application/pdf")
    resp = client.post(url, {"_accion": "agregar_documento", "doc_titulo": "Reglas", "doc_archivo": bueno})
    assert "agregado" in _mensajes(resp)
    assert conv_cc.documentos.count() == 1


@pytest.mark.django_db
def test_hu_8_3_servicios_rechazan_url_no_web_y_orden_no_entero(usuarios, conv_cc):
    with pytest.raises(ValidationError, match="http"):
        servicios.agregar_documento(usuarios["admin"], conv_cc, tipo="otro", titulo="X", url_oficial="ftp://x.mx/a.pdf")
    with pytest.raises(ValidationError, match="orden"):
        servicios.agregar_bloque(usuarios["admin"], conv_cc, titulo="X", contenido="y", orden="2.5")


@pytest.mark.django_db
def test_hu_8_3_programa_con_errores_da_mensaje_y_la_clave_con_historial_no_cambia(client, usuarios):
    client.force_login(usuarios["admin"])
    url = reverse("admin_convocatorias:programa_nuevo")
    casos = [
        ({"clave": "", "nombre": ""}, "obligatorios"),
        ({"clave": "cc", "nombre": "Repetido"}, "Ya existe un programa con la clave «CC»"),
        ({"clave": "X" * 25, "nombre": "Largo"}, "20 caracteres"),
        ({"clave": "PNX", "nombre": "N" * 250}, "200 caracteres"),
    ]
    for datos, mensaje in casos:
        resp = client.post(url, datos)
        assert resp.status_code == 200
        assert mensaje in _mensajes(resp), (datos, _mensajes(resp))
    cc = Programa.objects.get(clave="CC")
    resp = client.post(reverse("admin_convocatorias:programa_editar", args=[cc.pk]),
                       {"clave": "CCX", "nombre": cc.nombre, "activo": "1", "usa_poligono": "1"})
    assert resp.status_code == 200
    assert "no se puede cambiar" in _mensajes(resp)
    cc.refresh_from_db()
    assert cc.clave == "CC"

