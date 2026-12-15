"""Plan del 15-dic · Parte 1: archivos, carpetas, formatos y secciones filtrados por programa.

Matriz de los seis programas (CC, PS, RHF, PSAHEM, MFS y PEG): el expediente digital, su ZIP, los formatos estándar, las
pestañas del expediente y la ficha pública solo muestran lo que corresponde al programa del expediente (HU-8.8, HU-8.1).
"""
import io
import zipfile

import pytest
from django.urls import reverse

from ejecucion import comprobaciones
from nucleo import expediente_digital as ed
from nucleo import reloj

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db

FIRMA_PEG = "2026-06-16 10:00"   # firma de los contratos (en PEG, el primer mes que reportan es junio)

# programa → (¿carpeta de visita técnica?, nombre de la etapa 6, nombre de la etapa 7, formatos estándar propios)
ESPERADO = {
    "CC": (True, "Pagos", "Ejecución y verificación en campo",
           {"minuta", "FO-PB-520-B", "FO-PB-509-A", "constancia_validacion", "constancia_conclusion"}),
    "PS": (True, "Pagos y Vale de Planta", "Ejecución y verificación en campo",
           {"minuta", "constancia_validacion", "constancia_conclusion"}),
    "RHF": (True, "Pagos y Vale de Planta", "Ejecución y verificación en campo",       # modalidad dos: sí lleva vale
            {"minuta", "constancia_validacion", "constancia_conclusion"}),
    "PSA": (True, "Pagos", "Ejecución y verificación en campo",
            {"minuta", "FO-PB-509-A", "constancia_validacion", "constancia_conclusion"}),
    "MFS": (True, "Pagos", "Ejecución y entregables",
            {"minuta", "constancia_validacion", "constancia_conclusion"}),
    "PEG": (False, "Pagos", "Ejecución y reportes mensuales",
            {"reporte", "constancia_validacion", "constancia_conclusion"}),
}


def _contratada(contratadas, programa):
    # Con reloj fijo: con la hora real, la firma del fixture puede quedar segundos antes del envío del contrato.
    with reloj.en(FIRMA_PEG):
        return contratadas(programa)[1][0]


@pytest.mark.parametrize("programa", list(ESPERADO))
def test_archivos_por_programa_carpetas_y_formatos_del_expediente_digital(programa, contratadas, usuarios, client):
    con_visita, pagos, ejecucion, formatos = ESPERADO[programa]
    exp = _contratada(contratadas, programa)

    etapas = ed.etapas_para_programa(exp)
    claves = [e["clave"] for e in etapas]
    assert ("02_Visita_tecnica" in claves) is con_visita
    nombres = {e["clave"]: e["nombre"].split(". ", 1)[1] for e in etapas}
    assert nombres["06_Pagos_y_Planta"] == pagos and nombres["07_Ejecucion_y_Verificacion"] == ejecucion
    # Carpetas numeradas sin saltos: 1. Recepción, 2. …
    assert [e["nombre"].split(".")[0] for e in etapas] == [str(i) for i in range(1, len(etapas) + 1)]
    assert [e["carpeta"][:2] for e in etapas] == [f"{i:02d}" for i in range(1, len(etapas) + 1)]
    assert set(ed.formatos_para_programa(programa)) == formatos

    client.force_login(delegado_de(usuarios, exp))
    html = client.get(reverse("nucleo:expediente_digital", args=[exp.folio])).content.decode()
    for clave, cfg in ed.FORMATOS_ESTANDAR.items():
        url = reverse("nucleo:formato_estandar_pdf", args=[exp.folio, clave])
        if clave in formatos:
            assert url in html, f"{programa}: falta el formato {clave}"
            assert client.get(url).status_code == 200
        else:
            assert url not in html, f"{programa}: sobra el formato {clave}"
            assert client.get(url).status_code == 404
    assert ("Visita técnica y polígono" in html) is con_visita
    assert ("Vale de Planta" in html) is (pagos == "Pagos y Vale de Planta")
    assert ejecucion in html

    resp = client.get(reverse("nucleo:expediente_digital_zip", args=[exp.folio]))
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        carpetas = {n.split("/", 1)[0] for n in zf.namelist() if "/" in n}
    assert carpetas <= {e["carpeta"] for e in etapas}
    assert any(c.endswith("Recepcion") for c in carpetas)
    assert ("02_Visita_tecnica" in carpetas) is False or con_visita


def test_archivos_por_programa_rhf_modalidad_uno_no_lleva_vale(contratadas, usuarios, monkeypatch):
    from contrato import planta

    exp = _contratada(contratadas, "RHF")
    exp.modalidad = exp.ejercicio.modalidades.get(clave="rfi_modalidad_uno")
    assert planta.aplica(exp)[0] is False
    nombres = {e["clave"]: e["nombre"] for e in ed.etapas_para_programa(exp)}
    assert nombres["06_Pagos_y_Planta"].endswith(". Pagos")


def test_archivos_por_programa_reportes_de_peg_en_su_carpeta_y_en_el_zip(contratadas, usuarios, client, pdf):
    exp = _contratada(contratadas, "PEG")
    with reloj.en("2026-07-02 10:00"):
        reporte = comprobaciones.registrar_envio(delegado_de(usuarios, exp), exp, "reporte_mensual",
                                                 pdf("reporte_junio.pdf"), periodo="2026-06")
    arbol = ed.arbol_expediente(exp)
    ejecucion = next(g for g in arbol if g["nombre"].endswith("Ejecución y reportes mensuales"))
    elementos = [e for e in ejecucion["elementos"] if e["clase"] == "comprobacion"]
    assert len(elementos) == 1 and elementos[0]["id"] == reporte.pk
    assert "2026-06" in elementos[0]["titulo"] and elementos[0]["nombre_archivo"].endswith(f"2026-06-{exp.folio}.pdf")
    assert elementos[0]["url_ver"] == reverse("ejecucion:archivo", args=[reporte.pk])
    # En el portal el mismo archivo se abre por la ruta del portal.
    portal = next(g for g in ed.arbol_expediente(exp, para_portal=True) if g["carpeta"] == ejecucion["carpeta"])
    assert any(e.get("url_ver") == reverse("ejecucion_portal:archivo", args=[exp.folio, reporte.pk])
               for e in portal["elementos"])

    client.force_login(delegado_de(usuarios, exp))
    resp = client.get(reverse("nucleo:expediente_digital_zip", args=[exp.folio]))
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        nombres = zf.namelist()
    assert any(n.startswith(ejecucion["carpeta"] + "/") and n.endswith(elementos[0]["nombre_archivo"]) for n in nombres)
    assert not any(n.startswith("02_Visita_tecnica/") for n in nombres)


def test_archivos_por_programa_peg_sin_fo_pb_502_ni_representante_y_con_nucleo_agrario(contratadas, usuarios, client):
    exp = _contratada(contratadas, "PEG")
    client.force_login(delegado_de(usuarios, exp))
    assert client.get(reverse("recepcion:fo_pb_502_pdf", args=[exp.folio])).status_code == 404
    html = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=solicitud").content.decode()
    assert "Con representante legal" not in html
    assert 'data-prueba="etiqueta-predio">Núcleo agrario<' in html
    assert "Refrendo" in html                       # PEG sí admite ratificación (refrendo)


def test_archivos_por_programa_mfs_sin_refrendo_y_cc_con_fo_pb_502(contratadas, usuarios, client):
    mfs = _contratada(contratadas, "MFS")
    client.force_login(delegado_de(usuarios, mfs))
    html = client.get(reverse("recepcion:expediente", args=[mfs.folio]) + "?pestana=solicitud").content.decode()
    assert ">Refrendo<" not in html and "Con representante legal" in html
    assert 'data-prueba="etiqueta-predio">Predio<' in html
    cc = _contratada(contratadas, "CC")
    client.force_login(delegado_de(usuarios, cc))
    assert client.get(reverse("recepcion:fo_pb_502_pdf", args=[cc.folio])).status_code == 200


@pytest.mark.parametrize("programa,con_planta", [("CC", False), ("MFS", False), ("PSA", False), ("PEG", False),
                                                 ("PS", True), ("RHF", True)])
def test_archivos_por_programa_entrega_de_planta_solo_con_vale(programa, con_planta, contratadas, usuarios, client):
    exp = _contratada(contratadas, programa)
    client.force_login(delegado_de(usuarios, exp))
    html = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=contrato").content.decode()
    assert ("Entrega de planta" in html) is con_planta
    if not con_planta:
        assert "Vigencia del Vale de Planta" not in html and "Sin plazos configurados" not in html


@pytest.mark.parametrize("programa,con_segunda", [("PEG", False), ("CC", True)])
def test_archivos_por_programa_segunda_persona_solo_donde_hay_sustitucion(programa, con_segunda, contratadas, usuarios,
                                                                         client):
    exp = _contratada(contratadas, programa)
    client.force_login(delegado_de(usuarios, exp))
    html = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=seguimiento").content.decode()
    assert 'data-prueba="registrar-solicitud"' in html
    assert ('data-prueba="campo-segunda-persona"' in html) is con_segunda
    assert ('name="segunda_nombre"' in html) is con_segunda
    # El aviso de fallecimiento (fecha) y el desistimiento (firmas) existen en los dos programas.
    assert 'data-prueba="campo-firmas"' in html and 'data-prueba="campo-fecha-hecho"' in html


def test_archivos_por_programa_ficha_publica_por_programa(client, catalogos):
    peg = client.get(reverse("convocatorias:ficha", args=["PEG"])).content.decode()
    assert '<option value="nucleo_agrario" selected>' in peg
    assert 'value="fisica"' not in peg and 'value="juridica_colectiva"' not in peg
    assert 'data-prueba="opcion-representante"' in peg and "d-none\" data-prueba=\"opcion-representante\"" in peg
    assert 'data-prueba="selector-concepto"' not in peg

    cc = client.get(reverse("convocatorias:ficha", args=["CC"])).content.decode()
    # Casillas exclusivas de otro programa (9: RHF; 11: PSAHEM) no se listan, como en el PDF informativo.
    assert 'data-casilla="9"' not in cc and 'data-casilla="11"' not in cc and 'data-casilla="10"' in cc
    assert 'class="col-md-4" data-prueba="opcion-representante"' in cc

    mfs = client.get(reverse("convocatorias:ficha", args=["MFS"])).content.decode()
    assert 'data-prueba="selector-concepto"' in mfs
    assert 'data-casilla="8" data-activa="1"' in mfs and 'data-casilla="10a" data-activa="0"' in mfs
    cadena = client.get(reverse("convocatorias:ficha", args=["MFS"]),
                        {"concepto": "fsc_certificacion_cadena_custodia"}).content.decode()
    assert '<option value="fsc_certificacion_cadena_custodia" selected>' in cadena
    assert 'data-casilla="10a" data-activa="1"' in cadena and 'data-casilla="8" data-activa="0"' in cadena


@pytest.mark.parametrize("programa", list(ESPERADO))
def test_hu_2_2_fundamento_de_refrendo_en_pdf_por_programa(programa, aprobadas):
    from pypdf import PdfReader
    from weasyprint import HTML
    from dictamen import documentos

    with reloj.en(FIRMA_PEG):
        _, (exp,) = aprobadas(programa, cuantas=1)
    # Forzar la bandera solo al imprimir para detectar una cita ajena incluso en datos históricos.
    exp.es_refrendo = True
    dictamen = exp.dictamen_juridico
    dictamen.expediente = exp
    pdf = HTML(string=documentos.html_juridico(dictamen, dictamen.folio)).write_pdf()
    texto = "".join(PdfReader(io.BytesIO(pdf)).pages[0].extract_text().split())
    assert ("Altratarsedeunrefrendo" in texto) == (programa in {"CC", "PSA"})
    assert ("(CC10.1fr.IV)" in texto) == (programa == "CC")
    assert ("(PSAHEM10.1fr.II)" in texto) == (programa == "PSA")


def test_hu_2_3_plazos_de_convocatoria_por_programa_y_caracter(catalogos, usuarios, client):
    client.force_login(usuarios["comite"])
    respuesta = client.get(reverse("dictamen:sesion_nueva"))
    assert b'id="plazos-convocatoria"' in respuesta.content
    avisos = respuesta.context["avisos_convocatoria"]
    ejercicios = respuesta.context["form"].fields["ejercicio"].queryset.filter(anio=2026)
    assert {ej.programa.clave for ej in ejercicios} == set(ESPERADO)
    for ej in ejercicios:
        programa = ej.programa.clave
        ordinaria = avisos[ej.pk]["ordinaria"]
        extra = avisos[ej.pk]["extraordinaria"]
        if programa == "PSA":
            assert ordinaria == extra
            assert "Reglamento Interno" in ordinaria and "FIPASAHEM" in extra
        else:
            assert ordinaria.startswith(programa) and extra.startswith(programa)
            assert ("5 días hábiles" if programa == "PEG" else "3 días hábiles") in ordinaria
            assert ("1 día hábil" if programa == "PEG" else "24 horas") in extra
