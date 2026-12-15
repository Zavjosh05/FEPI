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

    from convocatorias.views import _casillas_de_otro_programa

    generales = ("fisica", "nucleo_agrario", "juridica_colectiva")
    # U08; plan del 15-dic, parte 1: PEG solo recibe solicitudes de núcleos agrarios.
    perfiles = {"CC": (*generales, "institucion_educativa_o_osc", "dependencia_publica"), "PEG": ("nucleo_agrario",)}
    for clave in ("CC", "MFS", "PEG"):
        html = client.get(reverse("convocatorias:ficha", args=[clave])).content.decode()
        # Verificar cada casilla contra el cálculo directo de documentos_formato.py
        _, _, base_casillas, _ = documentos_formato.evaluar_casillas_formato(clave, tipo_persona="fisica")
        ajenas = _casillas_de_otro_programa(clave)
        for c in base_casillas:
            if c["numero"] in ajenas:      # casilla exclusiva de otro programa: no se lista
                assert f'data-casilla="{c["numero"]}"' not in html
                continue
            esperados = []
            for p in perfiles.get(clave, generales):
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


@pytest.mark.django_db
def test_hu_8_1_solicitud_unica_informativa_en_pdf(client, catalogos):
    from convocatorias.views import LEYENDA_SOLICITUD_UNICA_INFORMATIVA
    from pruebas.conftest import pdf_real_forzado

    esperados = {
        "CC": "FO-PB-501-A",
        "PS": "FO-PB-501-A",
        "RHF": "FO-PB-501-A",
        "PSA": "FO-PB-501-A",
        "MFS": "FO-PB-501-B",
    }
    for clave, fmt in esperados.items():
        # El botón y la leyenda aparecen en la ficha sin sesión
        html_ficha = client.get(reverse("convocatorias:ficha", args=[clave])).content.decode()
        url_pdf = reverse("convocatorias:solicitud_unica_pdf", args=[clave])
        assert 'data-prueba="btn-solicitud-unica-pdf"' in html_ficha
        assert url_pdf in html_ficha
        assert LEYENDA_SOLICITUD_UNICA_INFORMATIVA in html_ficha

        # El PDF responde sin sesión, es application/pdf y empieza con %PDF-
        resp = client.get(url_pdf)
        assert resp.status_code == 200
        assert resp["Content-Type"].startswith("application/pdf")
        assert resp.content.startswith(b"%PDF-")

        if pdf_real_forzado():
            import pypdfium2 as pdfium

            doc = pdfium.PdfDocument(resp.content)
            assert len(doc) >= 1
            textos_pagina = []
            for idx in range(len(doc)):
                tp = doc[idx].get_textpage()
                txt = tp.get_text_bounded()
                textos_pagina.append(txt)
                assert "solo informativo" in txt.lower(), f"{clave} pág. {idx + 1} sin marca 'Solo informativo'"
            texto_total = " ".join(" ".join(textos_pagina).split())
            assert fmt in texto_total
            assert LEYENDA_SOLICITUD_UNICA_INFORMATIVA in texto_total
            # Sin datos personales ni folios reales
            assert f"{clave}-2026-" not in texto_total
            doc.close()
        else:
            crudo = resp.content.decode("latin-1", errors="ignore")
            assert fmt in crudo
            assert "Solo informativo" in crudo

    # Para PEG no se muestra el botón y la ruta del PDF informativo devuelve 404
    html_peg = client.get(reverse("convocatorias:ficha", args=["PEG"])).content.decode()
    assert 'data-prueba="btn-solicitud-unica-pdf"' not in html_peg
    assert client.get(reverse("convocatorias:solicitud_unica_pdf", args=["PEG"])).status_code == 404


@pytest.mark.django_db
def test_hu_8_1_la_ficha_muestra_los_criterios_de_priorizacion(client, catalogos, usuarios):
    from django.conf import settings
    from nucleo.catalogos import leer_json
    from convocatorias import servicios as conv_servicios
    from convocatorias.models import EstadoConvocatoria

    for clave in ("CC", "MFS", "PS", "RHF", "PSA", "PEG"):
        reglas = leer_json(settings.REGLAS_DIR / f"{clave}.json")
        criterios = reglas["criterios_seleccion"]
        html = client.get(reverse("convocatorias:ficha", args=[clave])).content.decode()

        assert "5. ¿Cómo se eligen las solicitudes?" in html
        assert "6. ¿Qué debo respetar?" in html
        assert "7. ¿Dónde y cuándo?" in html
        assert html.count('data-prueba="criterio-priorizacion"') == len(criterios), (
            f"{clave}: número de criterios distinto a reglas/{clave}.json"
        )
        # Al menos el primer numeral oficial aparece tal cual en la ficha
        primer_numeral = criterios[0]["numeral"]
        assert f"ROP {primer_numeral}" in html

        if clave in ("MFS", "PEG", "PSA"):
            assert "pts" in html
        if clave == "MFS":
            assert "<details" in html and 'data-prueba="grupo-criterios-etf"' in html
        if clave in ("CC", "PS", "RHF"):
            assert "fecha y hora de registro" in html

    # Caso sin reglas cargadas (convocatoria informativa como PRAI en la guía del CRUD)
    prai = conv_servicios.guardar_programa(
        usuarios["admin"],
        clave="PRAI",
        nombre="Programa de Restauración de Áreas Incendiadas",
        usa_poligono=False,
        descripcion="Programa ficticio informativo.",
    )
    conv_servicios.guardar_convocatoria(
        usuarios["admin"],
        programa=prai,
        anio=2026,
        titulo="Convocatoria 2026 · PRAI",
        estado=EstadoConvocatoria.PUBLICADA,
        abre_recepcion=False,
    )
    resp_prai = client.get(reverse("convocatorias:ficha", args=["PRAI"]))
    assert resp_prai.status_code == 200
    html_prai = resp_prai.content.decode()
    assert "5. ¿Cómo se eligen las solicitudes?" in html_prai
    assert "Consulte las Reglas de Operación del programa." in html_prai


@pytest.mark.django_db
def test_hu_8_1_formatos_oficiales_en_pdf_sin_docx(client, catalogos):
    """A-11 (S-7): los formatos oficiales se ofrecen en PDF desde estaticos/formatos/2026/, sin enlaces .docx."""
    import json
    from pathlib import Path
    from django.conf import settings

    with open(settings.DATOS_DIR / "convocatorias_2026.json", encoding="utf-8") as f:
        data = json.load(f)

    rutas_locales = set()
    for c in data["convocatorias"]:
        for d in c["documentos"]:
            assert not str(d.get("ruta", "")).lower().endswith(".docx"), f"Aún hay .docx en {c['programa']}: {d}"
            assert str(d.get("formato", "")).upper() != "DOCX"
            if d.get("ruta_local"):
                rutas_locales.add(d["ruta_local"])
                assert d["ruta_local"].endswith(".pdf")
                assert d["formato"] == "PDF"

    assert rutas_locales == {
        "formatos/2026/FO-PB-501-A.pdf",
        "formatos/2026/FO-PB-501-B.pdf",
        "formatos/2026/FO-PB-502.pdf",
        "formatos/2026/Solicitud_PEG.pdf",
    }
    estaticos_dir = Path(settings.BASE_DIR) / "estaticos"
    for rl in rutas_locales:
        archivo = estaticos_dir / rl
        assert archivo.exists(), f"Falta PDF oficial local: {archivo}"
        assert archivo.read_bytes().startswith(b"%PDF-"), f"Archivo no es PDF válido: {archivo}"

    # Ningún enlace en las 6 fichas ni en /historico/ termina en .docx
    for clave in ("CC", "MFS", "PS", "RHF", "PSA", "PEG"):
        html = client.get(reverse("convocatorias:ficha", args=[clave])).content.decode()
        hrefs = re.findall(r'href="([^"]+)"', html)
        assert not any(h.lower().split("?")[0].endswith(".docx") for h in hrefs), f"Enlace .docx en ficha {clave}"
        assert any("/formatos/2026/" in h and h.endswith(".pdf") for h in hrefs), f"Falta PDF local en ficha {clave}"
        assert "Abrir DOCX" not in html
        assert "Abrir PDF" in html

    html_hist = client.get(reverse("historico:indice")).content.decode()
    hrefs_hist = re.findall(r'href="([^"]+)"', html_hist)
    assert not any(h.lower().split("?")[0].endswith(".docx") for h in hrefs_hist), "Enlace .docx en /historico/"
    assert any("/formatos/2026/" in h and h.endswith(".pdf") for h in hrefs_hist)
