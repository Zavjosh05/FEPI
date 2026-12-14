"""D-68: el formato de los archivos se valida igual en todo el sistema (extensión, archivo no vacío y contenido que
corresponde a la extensión), en el servidor y, con ``accept``, también en el navegador al elegir el archivo."""
import importlib
import io
import json
import zipfile

import pytest
from django import forms
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile

from nucleo import archivos
from nucleo.demo import _jpg_demo, cuadro_en_municipio, pdf_prueba

PDF = pdf_prueba("prueba.pdf")
GEOJSON = json.dumps({"type": "Polygon", "coordinates": [[[-98.75, 19.12], [-98.74, 19.12], [-98.74, 19.13], [-98.75, 19.12]]]})


def _zip(nombres):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in nombres:
            z.writestr(n, b"x")
    return buf.getvalue()


@pytest.mark.parametrize("nombre, contenido", [
    ("acta.pdf", PDF), ("foto.jpg", _jpg_demo()), ("foto.jpeg", _jpg_demo()), ("plano.png", b"\x89PNG\r\n\x1a\n...."),
    ("predio.geojson", GEOJSON.encode()), ("predio.json", GEOJSON.encode()),
    ("predio.kml", b'<?xml version="1.0"?><kml xmlns="http://www.opengis.net/kml/2.2"></kml>'),
    ("predio.zip", _zip(["predio.shp", "predio.shx", "predio.dbf"])),
])
def test_nucleo_un_archivo_con_el_contenido_de_su_extension_pasa(nombre, contenido):
    exts = archivos.DOCUMENTOS + archivos.GEOGRAFICOS
    assert archivos.exigir_formato(SimpleUploadedFile(nombre, contenido), exts, "Prueba") == contenido


@pytest.mark.parametrize("nombre, contenido, motivo", [
    ("acta.jpg", PDF, "su contenido no es una imagen JPG"),
    ("acta.pdf", b"texto cualquiera", "su contenido no es un PDF"),
    ("plano.png", _jpg_demo(), "su contenido no es una imagen PNG"),
    ("predio.kml", PDF, "su contenido no es un KML"),
    ("predio.geojson", b"no es json", "su contenido no es un GeoJSON"),
    ("predio.geojson", b'{"type": "Point", "coordinates": [0, 0]}', "no contiene un polígono GeoJSON"),
    ("predio.zip", PDF, "su contenido no es un archivo .zip"),
])
def test_nucleo_un_archivo_renombrado_se_rechaza_y_dice_que_se_esperaba(nombre, contenido, motivo):
    exts = archivos.DOCUMENTOS + archivos.GEOGRAFICOS
    with pytest.raises(ValidationError) as e:
        archivos.exigir_formato(SimpleUploadedFile(nombre, contenido), exts, "Documento")
    texto = " ".join(e.value.messages)
    assert f"«{nombre}» no corresponde a lo solicitado" in texto and motivo in texto
    assert "debe ser PDF, JPG, PNG, GeoJSON, KML o .zip" in texto


def test_nucleo_extension_no_admitida_y_archivo_vacio_se_rechazan():
    with pytest.raises(ValidationError, match="tiene extensión «.exe»; debe ser PDF, JPG o PNG"):
        archivos.exigir_formato(SimpleUploadedFile("acta.exe", b"MZ"), archivos.DOCUMENTOS, "Acta")
    with pytest.raises(ValidationError, match="está vacío"):
        archivos.exigir_formato(SimpleUploadedFile("acta.pdf", b""), archivos.DOCUMENTOS, "Acta")


FORMULARIOS = [
    ("contrato.formularios.firma", "FirmaForm", ["archivo"]),
    ("contrato.formularios.planta", "ValeForm", ["carta_compromiso"]),
    ("dictamen.formularios.sesiones", "DocumentoSesionForm", ["archivo"]),
    ("ejecucion.formularios.comprobaciones", "EnvioForm", ["archivo"]),
    ("ejecucion.formularios.verificacion", None, ["archivo", "incidencia_1_archivo", "incidencia_2_archivo"]),
    ("pagos.formularios.solicitudes", "ComprobanteForm", ["archivo"]),
    ("seguimiento.formularios.incumplimientos", "DepositoForm", ["archivo"]),
    ("recepcion.forms", "TerrenoDeclaradoForm", ["archivo"]),
    ("recepcion.forms", "ResultadoVisitaForm", ["minuta"]),
]


def _campos_declarados(modulo, clase):
    mod = importlib.import_module(modulo)
    clases = [getattr(mod, clase)] if clase else [
        c for c in vars(mod).values() if isinstance(c, type) and issubclass(c, forms.Form) and c.__module__ == modulo]
    campos = {}
    for c in clases:
        campos.update(c.base_fields)
    return campos


@pytest.mark.parametrize("modulo, clase, nombres", FORMULARIOS)
def test_nucleo_cada_campo_de_documento_valida_su_formato_y_declara_accept(modulo, clase, nombres):
    campos = _campos_declarados(modulo, clase)
    for n in nombres:
        campo = campos[n]
        assert any(isinstance(v, archivos.ValidadorArchivo) for v in campo.validators), f"{modulo}.{n} sin validador"
        extensiones = ".pdf,.jpg,.jpeg,.png"
        if clase == "TerrenoDeclaradoForm":
            extensiones += ",.geojson,.json,.kml,.zip"
        assert campo.widget.attrs.get("accept") == extensiones


def test_nucleo_los_campos_geograficos_y_de_efirma_declaran_accept():
    from contrato.formularios.firma import FirmaForm
    from recepcion.forms import PoligonoForm, ResultadoVisitaForm, TerrenoDeclaradoForm

    assert PoligonoForm.base_fields["archivo"].widget.attrs["accept"] == ".geojson,.json,.kml,.zip"
    assert ResultadoVisitaForm.base_fields["archivo_poligono"].widget.attrs["accept"] == ".geojson,.json,.kml,.zip"
    assert TerrenoDeclaradoForm.base_fields["archivo"].widget.attrs["accept"] == ".pdf,.jpg,.jpeg,.png,.geojson,.json,.kml,.zip"
    assert FirmaForm.base_fields["certificado_efirma"].widget.attrs["accept"] == ".cer,.pem,.crt"
    assert FirmaForm.base_fields["llave_efirma"].widget.attrs["accept"] == ".key,.pem"


def test_nucleo_los_documentos_de_sesion_del_comite_ya_se_validan(catalogos, usuarios):
    """Antes ``dictamen.sesiones.agregar_documento`` guardaba cualquier archivo."""
    from dictamen import sesiones
    from dictamen.models import EstadoSesion, SesionComite

    sesion = SesionComite(estado=EstadoSesion.PREPARACION)   # el formato se revisa antes de guardar nada
    st = usuarios["comite"]
    with pytest.raises(ValidationError, match="no corresponde a lo solicitado"):
        sesiones.agregar_documento(st, sesion, ContentFile(b"hola", name="listado.pdf"))
    with pytest.raises(ValidationError, match="debe ser PDF, JPG o PNG"):
        sesiones.agregar_documento(st, sesion, ContentFile(b"MZ", name="listado.exe"))


def test_nucleo_un_requisito_con_un_pdf_renombrado_se_rechaza(cc):
    from nucleo.models import Requisito
    from recepcion import formularios_dinamicos

    req = Requisito.objects.get(ejercicio=cc, clave="CC-REQ-13")
    with pytest.raises(ValidationError, match="no corresponde a lo solicitado"):
        formularios_dinamicos.validar_archivo_requisito(cc, req, SimpleUploadedFile("croquis.jpg", PDF))
    formularios_dinamicos.validar_archivo_requisito(cc, req, SimpleUploadedFile("croquis.pdf", PDF))


def test_nucleo_la_fila_del_requisito_declara_sus_formatos(client, nueva_solicitud, contrasena):
    exp = nueva_solicitud()
    client.login(username="del_amecameca", password=contrasena)
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=requisitos").content.decode()
    assert 'accept=".pdf,.jpg,.jpeg,.png,.geojson,.kml,.zip"' in html   # CC-REQ-13: croquis, plano o polígono


def test_nucleo_las_paginas_cargan_el_script_que_conserva_lo_capturado(client, contrasena, catalogos):
    client.login(username="del_amecameca", password=contrasena)
    assert "js/conservar_formularios.js" in client.get("/bandeja/").content.decode()
    from pathlib import Path

    from django.conf import settings

    portal = (Path(settings.BASE_DIR) / "portal" / "templates" / "portal" / "base.html").read_text(encoding="utf-8")
    assert "js/conservar_formularios.js" in portal
    js = (Path(settings.BASE_DIR) / "estaticos" / "js" / "conservar_formularios.js").read_text(encoding="utf-8")
    assert 'el.type === "password"' in js and ".key" in js   # nunca guarda contraseñas ni llaves privadas
