"""Pruebas de HU-8.1 · Convocatorias vigentes, reglas y formatos antes de iniciar sesión (Paso 05)."""
from datetime import datetime
import re

import pytest
from django.urls import reverse

from convocatorias.models import Convocatoria, DocumentoConvocatoria
from nucleo import reloj


@pytest.mark.django_db
def test_hu_8_1_se_ve_sin_sesion_y_vigentes_antes_que_historico(client, catalogos):
    r_raiz = client.get("/")
    assert r_raiz.status_code == 200
    html = r_raiz.content.decode()
    assert "Convocatorias vigentes" in html
    assert 'data-prueba="enlace-entrar"' in html
    # Todas las 6 convocatorias están visibles
    for clave in ("CC", "MFS", "PS", "RHF", "PSA", "PEG"):
        assert f'data-prueba="tarjeta-convocatoria-{clave}"' in html
    # Convocatorias vigentes aparecen ANTES que el bloque secundario del histórico
    pos_vigentes = html.index('data-prueba="seccion-convocatorias-vigentes"')
    pos_historico = html.index('data-prueba="bloque-historico-secundario"')
    assert pos_vigentes < pos_historico


@pytest.mark.django_db
def test_hu_8_1_estado_cambia_con_reloj_simulado(client, catalogos):
    with reloj.en(datetime(2026, 12, 10, 12, 0)):
        html_abierta = client.get(reverse("convocatorias:lista")).content.decode()
        assert "Recepción abierta hasta el 20/12/2026" in html_abierta
        assert "Fecha de demostración" in html_abierta

    with reloj.en(datetime(2026, 12, 22, 12, 0)):
        html_cerrada = client.get(reverse("convocatorias:lista")).content.decode()
        assert "Recepción abierta hasta el 20/12/2026" not in html_cerrada
        assert "Cerrada" in html_cerrada


@pytest.mark.django_db
def test_hu_8_1_selector_tipo_persona_filtra_documentos_sin_js(client, catalogos):
    url = reverse("convocatorias:ficha", args=["CC"])

    # Persona física sin representante: casillas 5, 6, 7 y 8 desactivadas
    html_fisica = client.get(url, {"perfil": "fisica"}).content.decode()
    assert 'data-casilla="1" data-activa="1"' in html_fisica
    assert 'data-casilla="4" data-activa="1"' in html_fisica
    assert 'data-casilla="5" data-activa="0"' in html_fisica
    assert 'data-casilla="6" data-activa="0"' in html_fisica
    assert 'data-casilla="7" data-activa="0"' in html_fisica
    assert 'data-casilla="8" data-activa="0"' in html_fisica

    # Núcleo agrario con representante legal: casillas 5, 6 y 8 activas; casilla 7 desactivada
    html_nucleo = client.get(url, {"perfil": "nucleo_agrario", "rep": "1"}).content.decode()
    assert 'data-casilla="5" data-activa="1"' in html_nucleo
    assert 'data-casilla="6" data-activa="1"' in html_nucleo
    assert 'data-casilla="8" data-activa="1"' in html_nucleo
    assert 'data-casilla="7" data-activa="0"' in html_nucleo


@pytest.mark.django_db
def test_hu_8_1_enlaces_legibles_no_disponible_y_buscador_delegacion(client, catalogos):
    html_lista = client.get(reverse("convocatorias:lista"), {"municipio": "Amecameca"}).content.decode()
    assert "Delegación Regional Forestal Amecameca" in html_lista
    assert "722 878 9914" in html_lista

    # Marcar un documento como no disponible -> la ficha muestra el aviso sin enlace roto
    conv_cc = Convocatoria.objects.get(programa__clave="CC", anio=2026)
    doc = conv_cc.documentos.first()
    doc.disponible = False
    doc.save(update_fields=["disponible"])

    html_ficha = client.get(reverse("convocatorias:ficha", args=["CC"])).content.decode()
    assert "No disponible temporalmente" in html_ficha
    # Todo enlace <a> tiene texto legible (no vacío)
    for enlace in re.findall(r"<a\b[^>]*>(.*?)</a>", html_ficha, flags=re.S):
        texto = re.sub(r"<[^>]+>", "", enlace).strip()
        assert texto != ""


@pytest.mark.django_db
def test_hu_8_1_entrar_enlaza_convocatorias_fichas_delegaciones_e_historico(client, catalogos):
    html = client.get("/entrar/").content.decode()
    assert 'data-prueba="enlace-rop-barra"' not in html
    assert 'data-prueba="enlace-convocatorias"' in html and 'href="/convocatorias/"' in html
    assert 'data-prueba="enlace-donde-entregar"' in html and 'href="/convocatorias/#donde-entregar"' in html
    assert 'data-prueba="enlace-historico-entrar"' in html and 'href="/historico/"' in html
    for clave in ("CC", "MFS", "PS", "RHF", "PSA", "PEG"):
        assert f'href="/convocatorias/{clave}/"' in html


@pytest.mark.django_db
def test_hu_8_1_el_logo_lleva_a_la_pagina_principal(client, catalogos, usuarios):
    # Sin sesión: el logo lleva a /entrar/ desde las páginas públicas
    for ruta in ("/convocatorias/", "/convocatorias/CC/", "/historico/"):
        html = client.get(ruta).content.decode()
        assert '<a class="navbar-brand" href="/entrar/">' in html

    # Con sesión: el logo sigue llevando a / (que redirige a la bandeja)
    client.force_login(usuarios["del_amecameca"])
    html_auth = client.get("/bandeja/").content.decode()
    assert '<a class="navbar-brand" href="/">' in html_auth
    resp_inicio = client.get("/")
    assert resp_inicio.status_code == 302
    assert "/bandeja/" in resp_inicio["Location"]


@pytest.mark.django_db
def test_hu_8_1_ficha_trae_data_aplica_para_cc_mfs_y_peg(client, catalogos):
    from convocatorias import documentos_formato

    for clave in ("CC", "MFS", "PEG"):
        html = client.get(reverse("convocatorias:ficha", args=[clave])).content.decode()
        # Verificar cada casilla contra el cálculo directo de documentos_formato.py
        _, _, base_casillas, _ = documentos_formato.evaluar_casillas_formato(clave, tipo_persona="fisica")
        for c in base_casillas:
            esperados = []
            for p in ("fisica", "nucleo_agrario", "juridica_colectiva"):
                for rep_val, rep_flag in ((False, "0"), (True, "1")):
                    _, _, ev, _ = documentos_formato.evaluar_casillas_formato(
                        clave, tipo_persona=p, con_representante_legal=rep_val,
                    )
                    match = next(x for x in ev if x["numero"] == c["numero"])
                    if match["activa"]:
                        esperados.append(f"{p}-{rep_flag}")
            atributo = f'data-casilla="{c["numero"]}"'
            aplica_attr = f'data-aplica="{" ".join(esperados)}"'
            assert atributo in html and aplica_attr in html, (
                f"{clave} casilla {c['numero']}: esperaba {aplica_attr}"
            )
