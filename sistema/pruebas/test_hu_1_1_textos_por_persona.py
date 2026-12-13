"""Pruebas de A-08 (HU-1.1, HU-8.1): texto de cada requisito según el tipo de persona."""
import json
import re

import pytest
from django.conf import settings
from django.urls import reverse

from convocatorias import documentos_formato
from nucleo.demo import completar_requisitos
from recepcion import servicios

pytestmark = pytest.mark.django_db


def test_hu_1_1_catalogo_textos_persona_tiene_numeral_linea_y_cubre_mixtos():
    """Cada entrada de datos/textos_requisitos_persona.json lleva numeral y línea de las ROP y cubre los requisitos mixtos."""
    ruta = settings.DATOS_DIR / "textos_requisitos_persona.json"
    assert ruta.exists()
    data = json.loads(ruta.read_text(encoding="utf-8"))
    reqs = data.get("requisitos") or {}
    assert reqs

    for clave, entry in reqs.items():
        assert entry.get("numeral"), f"{clave}: falta numeral"
        assert isinstance(entry.get("linea"), int) and entry["linea"] > 0, f"{clave}: falta línea válida"
        por_persona = entry.get("por_persona") or {}
        assert por_persona, f"{clave}: sin textos por persona"
        for tp, texto in por_persona.items():
            if not texto and tp == "dependencia_publica":
                continue  # U08: vacío = ese requisito no es de una dependencia
            assert re.search(r"8\.1\.(1\.[12]|2)", texto), f"{clave}/{tp}: el texto debe citar el numeral de las ROP"

    # Requisitos mixtos clave de los seis programas deben estar cubiertos
    for clave_mixta in (
        "CC-REQ-10", "CC-REQ-17",
        "MFS-REQ-18", "MFS-REQ-19",
        "PS-REQ-10", "PS-REQ-17",
        "RHF-REQ-10", "RHF-REQ-19",
        "PSA-REQ-10", "PSA-REQ-15",
        "PEG-REQ-02",
    ):
        assert clave_mixta in reqs, f"Falta requisito mixto {clave_mixta}"


def test_hu_1_1_cc_punto_4_en_registro_y_ficha_cambia_segun_persona(client, cc, usuarios):
    """En CC, con persona física el punto 4 no menciona núcleo agrario, Comisariado ni Secretaría del Ayuntamiento;
    con núcleo agrario no menciona escritura ni compraventa."""
    client.force_login(usuarios["del_amecameca"])

    # 1. Registro: persona física
    tp_fis = cc.tipos_persona.get(clave="fisica")
    html_fis = client.post(reverse("recepcion:campos_registro"), {
        "ejercicio": str(cc.pk), "tipo_persona": str(tp_fis.pk),
    }).content.decode()
    m_fis = re.search(r'<tr[^>]*data-req-clave="CC-REQ-10"[^>]*>.*?</tr>', html_fis, re.S)
    assert m_fis, "No apareció CC-REQ-10 en persona física"
    fila_fis = m_fis.group(0).lower()
    assert "escritura pública" in fila_fis
    assert "núcleo agrario" not in fila_fis
    assert "comisariado" not in fila_fis
    assert "secretaría del ayuntamiento" not in fila_fis

    # 2. Registro: núcleo agrario
    tp_na = cc.tipos_persona.get(clave="nucleo_agrario")
    html_na = client.post(reverse("recepcion:campos_registro"), {
        "ejercicio": str(cc.pk), "tipo_persona": str(tp_na.pk),
    }).content.decode()
    m_na = re.search(r'<tr[^>]*data-req-clave="CC-REQ-09"[^>]*>.*?</tr>', html_na, re.S)
    assert m_na, "No apareció CC-REQ-09 en núcleo agrario"
    fila_na = m_na.group(0).lower()
    assert "carpeta básica" in fila_na
    assert "escritura" not in fila_na
    assert "compraventa" not in fila_na

    # 3. Ficha pública con filtro por perfil (sin JS y con datos para JS)
    html_ficha_fis = client.get(reverse("convocatorias:ficha", args=["CC"]), {"perfil": "fisica"}).content.decode()
    m_c4_fis = re.search(r'<li[^>]*data-casilla="4"[^>]*>.*?</li>', html_ficha_fis, re.S)
    assert m_c4_fis
    detalle_c4_fis = re.search(r'data-casilla-detalle>(.*?)</div>', m_c4_fis.group(0), re.S).group(1).lower()
    assert "escritura pública" in detalle_c4_fis
    assert "núcleo agrario" not in detalle_c4_fis
    assert "comisariado" not in detalle_c4_fis
    assert "secretaría del ayuntamiento" not in detalle_c4_fis

    html_ficha_na = client.get(reverse("convocatorias:ficha", args=["CC"]), {"perfil": "nucleo_agrario"}).content.decode()
    m_c4_na = re.search(r'<li[^>]*data-casilla="4"[^>]*>.*?</li>', html_ficha_na, re.S)
    assert m_c4_na
    detalle_c4_na = re.search(r'data-casilla-detalle>(.*?)</div>', m_c4_na.group(0), re.S).group(1).lower()
    assert "carpeta básica" in detalle_c4_na
    assert "escritura" not in detalle_c4_na
    assert "compraventa" not in detalle_c4_na

    # 4. PDF informativo de la Solicitud Única admite perfil y usa el texto por persona
    resp_pdf = client.get(reverse("convocatorias:solicitud_unica_pdf", args=["CC"]), {"perfil": "fisica"})
    assert resp_pdf.status_code == 200
    assert resp_pdf["Content-Type"] == "application/pdf"
    assert resp_pdf.content.startswith(b"%PDF-")


def test_hu_1_1_pestana_requisitos_y_validar_usan_texto_por_persona(client, cc, usuarios, nueva_solicitud):
    """La pestaña «Requisitos» y la pantalla «Validar» muestran el texto redactado para el tipo de persona del expediente."""
    exp = nueva_solicitud(tipo="fisica")
    client.force_login(usuarios["del_amecameca"])

    html_req = client.get(reverse("recepcion:expediente", args=[exp.folio]), {"pestana": "requisitos"}).content.decode()
    m_req = re.search(r'<tbody[^>]*data-clave="CC-REQ-10"[^>]*>.*?</tbody>', html_req, re.S)
    assert m_req
    bloque_req = m_req.group(0).lower()
    assert "persona física:" in bloque_req
    assert "secretaría del ayuntamiento" not in bloque_req

    # Enviar a Dirección y comprobar pantalla Validar
    completar_requisitos(usuarios["del_amecameca"], exp)
    servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    client.force_login(usuarios["dir_drff"])
    html_val = client.get(reverse("recepcion:validar", args=[exp.folio])).content.decode()
    m_val = re.search(r'<tr[^>]*data-clave="CC-REQ-10"[^>]*>.*?</tr>', html_val, re.S)
    assert m_val
    fila_val = m_val.group(0).lower()
    assert "persona física:" in fila_val
    assert "secretaría del ayuntamiento" not in fila_val

    # Fallback: un requisito sin entrada en textos_requisitos_persona.json devuelve el texto original de las Reglas
    req_sin = exp.ejercicio.requisitos.get(clave="CC-REQ-06")
    assert documentos_formato.texto_requisito_para_persona(req_sin, "fisica") == req_sin.texto
