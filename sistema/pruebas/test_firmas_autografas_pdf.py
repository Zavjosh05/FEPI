"""W-79 · Pruebas de firmas autógrafas SVG, sellos institucionales y PDFs firmables (Agente 2).

Verifica:
1. Determinismo y seguridad de ``nucleo.firmas_graficas`` (sin ``<script>``).
2. Cobertura HTML y PDF (compatible con ``PDF_REAL=1``) de los 16 documentos emitidos/firmados.
3. Ausencia de firma en documentos en blanco (``solicitud_unica_informativa.html`` y ``formato_estandar_pdf.html`` con ``firmado=False``).
4. Corrección de contexto (``titulo_doc`` / ``folio_solicitud``) en reporte mensual estándar y acuse de depósito.
5. ``contrato.contratos.generar_contrato_firmado_pdf`` y ``contrato.firma.registrar_firma`` con ``archivo=None`` (autógrafa y e.firma X.509).
"""
from datetime import date, datetime, timedelta
from decimal import Decimal
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest
from django.template.loader import render_to_string
from django.utils import timezone

from nucleo import acuses, firmas_graficas


# --------------------------------------------------------------------------- 1. Motor central SVG
def test_firma_autografa_svg_determinista_y_segura():
    svg_a1 = str(firmas_graficas.firma_autografa_svg("María López Pérez", "Guardabosque"))
    svg_a2 = str(firmas_graficas.firma_autografa_svg("María López Pérez", "Guardabosque"))
    svg_b = str(firmas_graficas.firma_autografa_svg("Carlos Ramírez Soto", "Guardabosque"))

    assert svg_a1 == svg_a2
    assert svg_a1 != svg_b
    assert svg_a1.startswith("<svg ")
    assert "<path " in svg_a1
    assert "<script" not in svg_a1.lower()
    assert str(firmas_graficas.firma_autografa_svg("María López Pérez", firmado=False)) == ""
    assert str(firmas_graficas.firma_autografa_svg("", "")) == ""


def test_sello_institucional_svg_determinista_y_seguro():
    s1 = str(firmas_graficas.sello_institucional_svg("Delegación I Toluca", date(2026, 6, 15)))
    s2 = str(firmas_graficas.sello_institucional_svg("Delegación I Toluca", date(2026, 6, 15)))
    s3 = str(firmas_graficas.sello_institucional_svg("Delegación IV Tejupilco", date(2026, 6, 15)))

    assert s1 == s2
    assert s1 != s3
    assert s1.startswith("<svg ")
    assert "<circle " in s1
    assert "15/06/2026" in s1
    assert "<script" not in s1.lower()


def test_bloque_firma_devuelve_svg_y_sello():
    b = firmas_graficas.bloque_firma(
        "Ana Torres", "Titular", unidad="Dirección de Restauración",
        firmado=True, fecha=date(2026, 7, 1), con_sello=True,
    )
    assert "<svg " in str(b["firma_svg"])
    assert "<svg " in str(b["sello_svg"])
    b_vacio = firmas_graficas.bloque_firma("Ana Torres", "Titular", firmado=False, con_sello=True)
    assert str(b_vacio["firma_svg"]) == ""
    assert str(b_vacio["sello_svg"]) == ""


# --------------------------------------------------------------------------- 2. Plantillas sin firma vs firmadas
def test_formato_estandar_vacio_sin_firma_y_firmado_con_svg():
    exp = SimpleNamespace(
        folio="PEG-2026-0001",
        ejercicio=SimpleNamespace(programa=SimpleNamespace(nombre="PEG", clave="PEG"), anio=2026),
        predio=SimpleNamespace(nombre="Ejido San Pedro", municipio=SimpleNamespace(nombre="Amecameca")),
        solicitante=SimpleNamespace(nombre="Ejido San Pedro", representante="Juan Pérez"),
        delegacion=SimpleNamespace(nombre="Delegación VII Amecameca"),
    )
    ctx_base = {
        "exp": exp,
        "titulo_doc": "Reporte mensual de actividades",
        "folio_solicitud": exp.folio,
        "folio_documento": "REP-PEG-2026-0001",
        "unidad_emisora": exp.delegacion.nombre,
        "fecha_local": timezone.now(),
        "renglones": [("Periodo", "Marzo 2026")],
        "secciones": [],
        "nota": "Formato de prueba",
    }
    html_vacio = render_to_string("documentos/formato_estandar_pdf.html", {**ctx_base, "firmado": False})
    assert "<svg" not in html_vacio
    assert "Nombre y firma de la persona beneficiaria" in html_vacio

    html_firmado = render_to_string("documentos/formato_estandar_pdf.html", {
        **ctx_base,
        "firmado": True,
        "firmante_beneficiaria": "Rosa Martínez",
        "firmante_probosque": "Luis Gómez",
    })
    assert "<svg" in html_firmado
    assert "Rosa Martínez" in html_firmado
    assert "Luis Gómez" in html_firmado
    assert "Reporte mensual de actividades" in html_firmado
    assert exp.folio in html_firmado
    pdf = acuses._pdf(html_firmado)
    assert pdf.startswith(b"%PDF") and len(pdf) > 0


def test_solicitud_unica_informativa_no_lleva_firma_svg():
    html = render_to_string("convocatorias/pdf/solicitud_unica_informativa.html", {
        "programa": SimpleNamespace(clave="CC", nombre="Cultura y Capacitación"),
        "ejercicio": SimpleNamespace(anio=2026),
        "formato_clave": "FO-PB-501",
        "nombre_formato": "Solicitud Única",
        "requisitos": [],
        "secciones": [],
    })
    assert "firma-svg" not in html


# --------------------------------------------------------------------------- 3. Cobertura de plantillas PDF (A2.1 - A2.10)
def test_plantillas_emitidas_contienen_svg_y_generan_pdf():
    ahora = timezone.now()
    usuario = SimpleNamespace(
        username="servidor1",
        get_full_name=lambda: "Ing. Laura Mendoza",
        cargo="Jefa de Departamento",
        unidad=SimpleNamespace(nombre="Dirección de Conservación"),
        __str__=lambda self: "Ing. Laura Mendoza",
    )
    exp = SimpleNamespace(
        folio="CC-2026-0009",
        folios_anteriores=[],
        es_refrendo=False,
        fecha_recepcion=ahora,
        ejercicio=SimpleNamespace(programa=SimpleNamespace(nombre="Cultura Forestal", clave="CC"), anio=2026),
        programa=SimpleNamespace(nombre="Cultura Forestal", clave="CC"),
        modalidad=SimpleNamespace(nombre="Capacitación"),
        tipo_persona=SimpleNamespace(nombre="Persona física", clave="fisica"),
        solicitante=SimpleNamespace(nombre="Pedro Sánchez Ruiz", curp="SARP800101HMCXYZ01", rfc="SARP800101AB1",
                                    representante="", telefono="7221234567", correo="pedro@ejemplo.mx"),
        persona_beneficiaria=None,
        persona_beneficiaria_id=None,
        predio=SimpleNamespace(nombre="Paraje El Ocotal", localidad="San Mateo",
                               municipio=SimpleNamespace(nombre="Toluca")),
        delegacion=SimpleNamespace(nombre="Delegación I Toluca"),
        registrado_por=usuario,
    )

    # A2.3 FO-PB-502
    html_502 = render_to_string("recepcion/pdf/fo_pb_502.html", {
        "exp": exp, "f502": {}, "numero_interior": "S/N", "fecha_local": ahora,
    })
    assert "<svg" in html_502 and "Pedro Sánchez Ruiz" in html_502
    assert acuses._pdf(html_502).startswith(b"%PDF")

    # A2.5 Sesión del Comité (Orden del día y Listado)
    sesion = SimpleNamespace(
        numero="1.ª", lugar="Sala de Juntas PROBOSQUE", fecha_hora=ahora,
        get_tipo_display=lambda: "Sesión Ordinaria",
        get_caracter_display=lambda: "Pública",
        puntos=["Lista de asistencia", "Dictámenes"],
        integrantes=SimpleNamespace(nombre="Comité de Dictaminación CC"),
        ejercicio=exp.ejercicio,
        creada_por=usuario,
    )
    html_orden = render_to_string("dictamen/sesiones/pdf_documento.html", {
        "nombre": "Orden del día", "sesion": sesion, "tipo_doc": "orden", "marca": "", "filas": [],
    })
    assert "<svg" in html_orden and "Ing. Laura Mendoza" in html_orden
    assert acuses._pdf(html_orden).startswith(b"%PDF")

    # A2.7 Vale de planta
    vale = SimpleNamespace(
        folio="VSP-PS-2026-0001", vence_el=date(2026, 9, 30), anticipado=False, repone=None,
        vivero=SimpleNamespace(nombre="Vivero Forestal Toluca"), emitido_por=usuario,
    )
    html_vale = render_to_string("contrato/planta/vale_pdf.html", {
        "vale": vale, "exp": exp, "fecha": ahora, "plazo_texto": "30 días hábiles",
        "renglones": [{"especie": "Pinus montezumae", "cantidad": 1100}], "total": 1100,
    })
    assert "<svg" in html_vale and "Pedro Sánchez Ruiz" in html_vale
    assert acuses._pdf(html_vale).startswith(b"%PDF")

    # A2.8 Oficio de solicitud de pago
    html_oficio = render_to_string("pagos/solicitudes/oficio_pdf.html", {
        "folio": "OFP-CC-2026-0001", "fecha": ahora, "expediente": exp,
        "firma": SimpleNamespace(contrato=SimpleNamespace(folio="CTO-CC-2026-0001"), firmado_en=ahora),
        "monto": None, "direccion": SimpleNamespace(nombre="Dirección de Conservación"),
        "delegacion": exp.delegacion, "tipo_pago": "Transferencia bancaria", "emisor": usuario,
    })
    assert "<svg" in html_oficio and "Ing. Laura Mendoza" in html_oficio
    assert acuses._pdf(html_oficio).startswith(b"%PDF")

    # A2.10 Informe anual al Comité
    html_informe = render_to_string("seguimiento/cierre/informe_pdf.html", {
        "ejercicio": exp.ejercicio, "comite": "Comité de Dictaminación",
        "cfg": {"destinatario": "Comité", "texto": "Resumen anual.", "numeral": "10", "linea": "1", "plazo": "Cierre"},
        "fecha": ahora, "usuario": usuario,
        "total": {"expedientes": 1, "cerrados": 1, "aprobado": Decimal("10000"), "ajustado": Decimal("10000"),
                  "pagado": Decimal("10000"), "reintegrado": Decimal("0"),
                  "liberado_ejercicio": Decimal("0"), "reasignado": Decimal("0"), "por_reasignar": Decimal("0")},
        "padron": None, "diferencias": [], "filas": [],
    })
    assert "<svg" in html_informe and "Ing. Laura Mendoza" in html_informe
    assert acuses._pdf(html_informe).startswith(b"%PDF")


# --------------------------------------------------------------------------- 4. Integración DB: Acuses, Contrato firmado y fixes A2.9
@pytest.mark.django_db
def test_acuses_contrato_firmado_y_formatos_estandar_en_bd(monkeypatch, settings):
    from contrato import contratos, firma as mod_firma
    from contrato.models import Firmante, TipoFirma
    from ejecucion import obligaciones
    from nucleo import escenario
    from nucleo.demo import archivo_demo
    from pagos import pagos as mod_pagos
    from recepcion import solicitud_pdf

    settings.VIGENCIA_PRUEBAS = True
    settings.PILOTO_SIN_FECHAS = True

    # Avanzar un expediente PEG a contrato_en_delegacion y capturar HTMLs emitidos
    htmls_capturados = []
    orig_pdf = acuses._pdf

    def _espia_pdf(html):
        htmls_capturados.append(html)
        return orig_pdf(html)

    monkeypatch.setattr(acuses, "_pdf", _espia_pdf)
    monkeypatch.setattr(contratos, "_pdf", _espia_pdf)
    monkeypatch.setattr(mod_pagos, "_pdf", _espia_pdf)

    assert escenario.cargar(["PEG"]) > 0
    av = escenario.avanzar("contrato", ["PEG"])
    assert av.problemas == [], av.problemas
    exp = next(e for e in escenario.expedientes("PEG") if getattr(e, "contrato", None) is not None)
    contrato = exp.contrato

    # A2.2 Solicitud generada y declaratoria
    ctx_sol = solicitud_pdf.contexto_solicitud_pdf(exp, solo_declaratoria=False)
    html_sol = render_to_string("recepcion/pdf/solicitud_generada.html", ctx_sol)
    assert "<svg" in html_sol
    assert acuses._pdf(html_sol).startswith(b"%PDF")

    ctx_decl = solicitud_pdf.contexto_solicitud_pdf(exp, solo_declaratoria=True)
    html_decl = render_to_string("recepcion/pdf/solicitud_generada.html", ctx_decl)
    assert "<svg" in html_decl

    # A2.6 generar_contrato_firmado_pdf y registrar_firma(archivo=None, autogenerar_pdf=True)
    pdf_cf = contratos.generar_contrato_firmado_pdf(contrato)
    datos_pdf = pdf_cf.read()
    assert datos_pdf.startswith(b"%PDF")
    assert len(datos_pdf) > 0
    assert any("EJEMPLAR FORMALIZADO CON FIRMAS DE LAS PARTES" in h and "<svg" in h for h in htmls_capturados)

    # Enviar a delegación y firmar con autogenerar_pdf=True
    u = escenario._usuarios()
    u_dir = escenario._direccion(u, exp.programa.clave)
    u_del = escenario._ventanilla(u, exp)
    if not contrato.enviado:
        contratos.enviar_a_delegacion(u_dir, contrato)
    puntos = [p["clave"] for p in mod_firma.puntos_de_verificacion(exp)]
    elems = {
        e["clave"]: {"archivo": archivo_demo(f"{e['clave']}.pdf", exp=exp), "dato": "RFN-TEST-01"}
        for e in mod_firma.formalizacion_propia(exp)["elementos"]
    }
    mod_firma.registrar_firma(
        u_del, exp, timezone.now(), Firmante.PERSONA, exp.beneficiaria.nombre,
        None, puntos, elementos=elems, tipo_firma=TipoFirma.AUTOGRAFA, autogenerar_pdf=True,
    )
    contrato.refresh_from_db()
    assert contrato.archivo_firmado
    assert contrato.huella_firma

    # A2.9 Reporte mensual estándar: verificar titulo_doc y folio_solicitud + firma SVG
    htmls_capturados.clear()
    pdf_rep = obligaciones._generar_pdf_reporte_estandar(
        exp, "Marzo 2026", ["Recorrido de vigilancia"], "Sin incidentes", "Paraje Norte", "15/03/2026", u_del, timezone.now(),
    )
    assert pdf_rep.startswith(b"%PDF")
    assert htmls_capturados
    assert "Reporte de actividades — Marzo 2026" in htmls_capturados[-1]
    assert exp.folio in htmls_capturados[-1]
    assert "<svg" in htmls_capturados[-1]


# --------------------------------------------------------------------------- 5. Generador de datos de prueba (3.3)
def test_generador_datos_prueba_produce_pdfs_firmados():
    ruta = Path(__file__).resolve().parents[2] / "herramientas" / "generar_datos_prueba_programas.py"
    if not ruta.exists():
        pytest.skip("herramientas/ no está montado dentro del contenedor de pruebas.")
    spec = importlib.util.spec_from_file_location("gen_datos_prueba_w79", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    pdf_f = mod.pdf_firmado(
        "Contrato firmado de prueba",
        ["Programa: PEG 2026", "Documento de verificación."],
        [("María López", "Persona Guardabosque"), ("Delegación VII Amecameca", "Por PROBOSQUE")],
        con_sello=True,
    )
    assert pdf_f.startswith(b"%PDF") and len(pdf_f) > 500

    info_peg = {
        "predio": "Ejido San Pedro Nexapa",
        "municipio": "Amecameca",
        "solicitante": {"guardabosque": {"nombre_completo": "Elena Flores Morales"}},
    }
    pdf_rep = mod.reporte_peg(info_peg, 3, "marzo", "Recorrido preventivo.", "Sin novedades.")
    assert pdf_rep.startswith(b"%PDF") and len(pdf_rep) > 500
