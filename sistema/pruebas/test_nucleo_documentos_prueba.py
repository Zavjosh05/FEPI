"""Documentos de prueba con apariencia real (nucleo.documentos_prueba): PDF válidos, con la marca de prueba, con los
datos del expediente y uno para cada requisito de las reglas."""
import re
import zlib

import pytest

from nucleo import documentos_prueba as dp


def texto_de(contenido):
    """El texto de los flujos del PDF (descomprimidos), para buscar lo que dice."""
    partes = []
    for flujo in re.findall(rb"stream\n(.*?)\nendstream", contenido, re.S):
        try:
            partes.append(zlib.decompress(flujo).decode("latin-1"))
        except zlib.error:
            partes.append(flujo.decode("latin-1"))
    return "\n".join(partes)


@pytest.mark.parametrize("tipo", sorted(dp.TIPOS))
def test_nucleo_documentos_prueba_cada_tipo_es_un_pdf_valido_con_la_marca(tipo):
    contenido = dp.pdf(tipo)
    assert contenido.startswith(b"%PDF-1.4") and contenido.rstrip().endswith(b"%%EOF")
    # La tabla de referencias apunta al inicio de cada objeto.
    xref = int(re.search(rb"startxref\n(\d+)", contenido).group(1))
    assert contenido[xref:xref + 4] == b"xref"
    for n, pos in enumerate(re.findall(rb"(\d{10}) 00000 n", contenido), 1):
        assert contenido[int(pos):].startswith(f"{n} 0 obj".encode())
    texto = texto_de(contenido)
    assert "DOCUMENTO DE PRUEBA - SIN VALIDEZ" in texto
    assert "sin validez oficial" in texto
    assert len(contenido) < 20_000


def test_nucleo_documentos_prueba_mismos_datos_mismo_pdf_y_otros_datos_otro():
    a = dp.pdf("identificacion", persona="Ana López Cruz", municipio="Ozumba")
    assert a == dp.pdf("identificacion", persona="Ana López Cruz", municipio="Ozumba")
    assert a != dp.pdf("identificacion", persona="Ana López Cruz", municipio="Atlautla")
    assert "ANA L" + chr(92) + "323PEZ CRUZ" in texto_de(a)  # «Ó» en WinAnsi, escrita en octal


def test_nucleo_documentos_prueba_cada_requisito_de_las_reglas_tiene_su_documento(cc, db):
    from nucleo.models import Requisito

    requisitos = Requisito.objects.filter(requiere_documento=True)
    assert requisitos.count() > 20
    tipos = {dp.tipo_para_requisito(r.texto) for r in requisitos}
    assert {"solicitud_unica", "identificacion", "curp", "comprobante_domicilio", "plano"} <= tipos
    assert dp.tipo_para_requisito("Entregar copia de la identificación oficial vigente") == "identificacion"
    assert dp.tipo_para_requisito("Al firmar el Contrato de Adhesión: copia del documento bancario") == "documento_bancario"
    for r in requisitos[:40]:
        assert dp.para_requisito(r.texto).startswith(b"%PDF")


def test_nucleo_documentos_prueba_la_demostracion_llena_el_documento_con_el_expediente(nueva_solicitud):
    from nucleo.demo import archivo_requisito, pdf_prueba

    exp = nueva_solicitud()
    revision = next(r for r in exp.revisiones.select_related("requisito") if dp.tipo_para_requisito(r.requisito.texto) == "identificacion")
    archivo = archivo_requisito(revision)
    texto = texto_de(archivo.read())
    assert archivo.name == f"{revision.requisito.clave}.pdf"
    assert exp.solicitante.nombre.upper().split()[0] in texto
    cuenta = texto_de(pdf_prueba("Estado de cuenta", exp))
    assert "BANCO DE PRUEBAS" in cuenta and exp.predio.municipio.nombre in cuenta
