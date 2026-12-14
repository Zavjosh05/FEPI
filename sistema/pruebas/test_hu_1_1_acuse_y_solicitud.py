"""HU-1.1: separación del acuse de recepción (cumplimiento documental) y el documento de solicitud por programa."""
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template.loader import render_to_string
from django.urls import reverse

from nucleo.escenario import curp_ficticia
from nucleo.models import Ejercicio, Municipio
from recepcion import servicios
from recepcion.models import EstadoRevision
from recepcion.solicitud_pdf import contexto_solicitud_pdf

pytestmark = pytest.mark.django_db


def _pdf(nombre="doc.pdf"):
    return SimpleUploadedFile(nombre, b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n", content_type="application/pdf")


def test_hu_1_1_acuse_certifica_cumplimiento_documental_separado_de_la_solicitud(nueva_solicitud, usuarios):
    exp = nueva_solicitud(nombre="Predio Acuse Separado")
    acuse = exp.acuses.get(tipo="recepcion")
    renglones = dict(acuse.contenido["renglones"])

    assert "Cumplimiento documental" in renglones
    assert "Cumplió con todos los documentos obligatorios" in renglones["Cumplimiento documental"]
    assert "Documento de solicitud" in renglones
    assert "documento separado" in renglones["Documento de solicitud"].lower()
    assert acuse.contenido["detalle"] == []
    assert "cumplió con la entrega completa de la documentación obligatoria" in acuse.contenido["nota"]


def test_hu_1_1_documento_solicitud_contiene_todos_los_datos_y_checklist(client, catalogos, usuarios, contrasena):
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    del_ame = usuarios["del_amecameca"]

    exp = servicios.registrar_solicitud(
        del_ame,
        servicios.DatosSolicitud(
            ejercicio=cc,
            municipio=mun,
            nombre_predio="Paraje Los Pinos Completos",
            tipo_persona=tp,
            modalidad=mod,
            solicitante_nombre="Laura Gómez Ramírez",
            solicitante_tipo="fisica",
            localidad="San Pedro Nexapa",
            superficie_solicitada_ha=Decimal("10.0000"),
            curp=curp_ficticia("Laura", "Gómez", "Ramírez", "1985-04-15", "M"),
            rfc="GORL850415AB1",
            telefono="5979781020",
            correo="laura.gomez@example.com",
            observaciones="Entrega completa en ventanilla.",
            datos_solicitud={
                "formato": "FO-PB-501-A",
                "calidad_juridica": "propietario",
                "grupos_prioritarios": ["mujeres_indigenas", "mujeres_cuidadoras"],
                "declaratoria_aceptada": True,
                "segunda_beneficiaria": {
                    "nombre": "Carlos",
                    "primer_apellido": "Gómez",
                    "segundo_apellido": "Ramírez",
                    "curp": curp_ficticia("Carlos", "Gómez", "Ramírez", "1980-01-01", "H"),
                },
                "fo_pb_502": {
                    "nombres": "Laura",
                    "primer_apellido": "Gómez",
                    "segundo_apellido": "Ramírez",
                    "fecha_nacimiento": "1985-04-15",
                    "sexo": "M",
                    "entidad_nacimiento": "MC",
                    "nacionalidad": "Mexicana",
                    "estado_civil": "casado",
                    "grado_estudios": "bachillerato",
                    "tipo_identificacion": "INE",
                    "folio_identificacion": "IDMEX85041501",
                    "telefono_celular": "5512345678",
                    "correo": "laura.gomez@example.com",
                    "dom_calle": "Av. Hidalgo",
                    "dom_num_ext": "45",
                    "dom_num_int": "",
                    "dom_colonia": "Amecameca Centro",
                    "dom_cp": "56900",
                    "dom_localidad": "San Pedro Nexapa",
                    "dom_municipio": "Amecameca",
                    "dom_entidad": "Estado de México",
                    "aviso_privacidad_aceptado": True,
                },
                "predio_extra": {"pmf_vigente": "no", "predio_certificado": "no"},
                "programa_extra": {"sup_reforestacion_ha": "10.0", "anio_establecimiento": "2019"},
            },
        ),
    )

    rev_ine = exp.revisiones.get(requisito__clave="CC-REQ-06")
    servicios.revisar_requisito(del_ame, rev_ine, EstadoRevision.ENTREGADO, archivo=_pdf("ine_laura.pdf"))
    servicios.subir_terreno_declarado(del_ame, exp, _pdf("croquis_pinos.pdf"), descripcion="Croquis del predio")

    ctx = contexto_solicitud_pdf(exp)
    html = render_to_string("recepcion/pdf/solicitud_generada.html", ctx)

    # Todos los datos capturados aparecen con etiqueta legible
    for esperado in (
        "FO-PB-501-A",
        "Paraje Los Pinos Completos",
        "Laura Gómez Ramírez",
        "Propietario(a)",
        "Grupos de mujeres y/o pueblos indígenas",
        "Carlos Gómez Ramírez",
        "IDMEX85041501",
        "Av. Hidalgo",
        "56900",
        "Reforestación (ha)",
        "Año de establecimiento",
        "2019",
        "Checklist de documentos presentados",
        "CC-REQ-06",
        "ine_laura.pdf",
        "TERRENO",
        "croquis_pinos.pdf",
        "&#9745;",
        "Sí, aceptada al capturar la solicitud.",
    ):
        assert esperado in html, f"Falta «{esperado}» en el HTML del documento de solicitud"

    client.login(username="del_amecameca", password=contrasena)
    resp = client.get(reverse("recepcion:solicitud_generada_pdf", args=[exp.folio]))
    assert resp.status_code == 200 and resp.content.startswith(b"%PDF")
    assert f"Solicitud_CC-{exp.folio}.pdf" in resp["Content-Disposition"]


def test_hu_1_1_documento_solicitud_peg_incluye_comisariado_guardabosque_y_criterios(catalogos, usuarios):
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = peg.tipos_persona.get(clave="nucleo_agrario")
    mod = peg.modalidades.filter(vigente=True, seleccionable=True).first()
    del_ame = usuarios["del_amecameca"]

    exp = servicios.registrar_solicitud(
        del_ame,
        servicios.DatosSolicitud(
            ejercicio=peg,
            municipio=mun,
            nombre_predio="Ejido San Juan Grande",
            tipo_persona=tp,
            modalidad=mod,
            solicitante_nombre="Ejido San Juan Grande",
            solicitante_tipo="nucleo_agrario",
            localidad="San Juan Grande",
            correo="ejido@example.com",
            beneficiaria_nombre="Margarito Sánchez Ruiz",
            beneficiaria_curp=curp_ficticia("Margarito", "Sánchez", "Ruiz", "1985-04-15", "H"),
            beneficiaria_telefono="5979789012",
            datos_solicitud={
                "formato": "SOLICITUD-PEG",
                "declaratoria_aceptada": True,
                "comisariado": {
                    "presidente_nombre": "Francisco",
                    "presidente_primer_apellido": "Nava",
                    "presidente_segundo_apellido": "Ortiz",
                    "presidente_curp": curp_ficticia("Francisco", "Nava", "Ortiz", "1973-06-14", "H"),
                    "secretario_nombre": "Teresa",
                    "secretario_primer_apellido": "Mendoza",
                    "secretario_segundo_apellido": "Ríos",
                    "secretario_curp": curp_ficticia("Teresa", "Mendoza", "Ríos", "1979-08-21", "M"),
                    "tesorero_nombre": "Guillermo",
                    "tesorero_primer_apellido": "Paredes",
                    "tesorero_segundo_apellido": "Salas",
                    "tesorero_curp": curp_ficticia("Guillermo", "Paredes", "Salas", "1976-01-10", "H"),
                },
                "predio_extra": {
                    "vigencia_representacion_inicio": "2024-06-01",
                    "vigencia_representacion_fin": "2027-05-31",
                },
                "programa_extra": {
                    "peg_criterio_indigena": True,
                    "peg_criterio_bosque_agua": True,
                    "peg_registrar_cobeneficiaria": True,
                    "peg_cobeneficiaria_nombre": "Elena Sánchez Ruiz",
                },
            },
        ),
    )

    html = render_to_string("recepcion/pdf/solicitud_generada.html", contexto_solicitud_pdf(exp))
    for esperado in (
        "SOLICITUD-PEG",
        "Margarito Sánchez Ruiz",
        "Francisco Nava Ortiz",
        "Teresa Mendoza Ríos",
        "Guillermo Paredes Salas",
        "2027-05-31",
        "8.1.2 a) Pertenece a comunidad o pueblo originario",
        "Elena Sánchez Ruiz",
        "PEG-REQ-01",
    ):
        assert esperado in html, f"Falta «{esperado}» en la solicitud PEG"


def test_hu_1_1_expediente_muestra_acuse_y_solicitud_por_separado(client, nueva_solicitud, contrasena):
    exp = nueva_solicitud(nombre="Predio Botones Separados")
    client.login(username="del_amecameca", password=contrasena)

    html_sol = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=solicitud").content.decode()
    assert 'data-prueba="solicitud-generada-pdf"' in html_sol
    assert 'data-prueba="acuse-recepcion"' in html_sol

    html_docs = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=documentos").content.decode()
    assert 'data-prueba="documento-solicitud-separado"' in html_docs
    assert 'data-prueba="ver-solicitud-generada"' in html_docs
    assert 'data-prueba="ver-acuse"' in html_docs
    assert f"Solicitud CC-{exp.folio}" in html_docs


def test_hu_1_1_documentos_expediente_llevan_nombre_explicito_nombredoc_numsolicitud(client, nueva_solicitud, usuarios, contrasena):
    """Los documentos del expediente muestran y descargan con el nombre explícito NOMBREDOC-NUMSOLICITUD."""
    import io
    import zipfile

    del_ame = usuarios["del_amecameca"]
    exp = nueva_solicitud(nombre="Predio Nombres Explicitos")
    rev_ine = exp.revisiones.get(requisito__clave="CC-REQ-06")
    servicios.revisar_requisito(del_ame, rev_ine, EstadoRevision.ENTREGADO, archivo=_pdf("scan_123.pdf"))
    doc_ine = rev_ine.documento
    doc_terreno = servicios.subir_terreno_declarado(del_ame, exp, _pdf("plano_raw.pdf"), descripcion="Croquis")

    assert doc_ine.nombre == f"INE-{exp.folio}"
    assert doc_terreno.nombre == f"Terreno-{exp.folio}"

    client.login(username="del_amecameca", password=contrasena)
    html_docs = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=documentos").content.decode()
    assert f"INE-{exp.folio}" in html_docs
    assert f"Terreno-{exp.folio}" in html_docs

    resp_ine = client.get(reverse("nucleo:documento", args=[doc_ine.pk]) + "?descargar=1")
    assert resp_ine.status_code == 200 and f"INE-{exp.folio}.pdf" in resp_ine["Content-Disposition"]

    resp_terreno = client.get(reverse("nucleo:documento", args=[doc_terreno.pk]) + "?descargar=1")
    assert resp_terreno.status_code == 200 and f"Terreno-{exp.folio}.pdf" in resp_terreno["Content-Disposition"]

    html_ed = client.get(reverse("nucleo:expediente_digital", args=[exp.folio])).content.decode()
    assert f"INE-{exp.folio}" in html_ed
    assert f"Terreno-{exp.folio}" in html_ed
    assert f"Solicitud CC-{exp.folio}" in html_ed

    resp_zip = client.get(reverse("nucleo:expediente_digital_zip", args=[exp.folio]))
    assert resp_zip.status_code == 200
    with zipfile.ZipFile(io.BytesIO(resp_zip.content)) as zf:
        nombres = zf.namelist()
        assert any(f"INE-{exp.folio}.pdf" in n for n in nombres)
        assert any(f"Terreno-{exp.folio}.pdf" in n for n in nombres)
        assert any(f"Solicitud_CC-{exp.folio}.pdf" in n for n in nombres)


def test_hu_2_3_comite_genera_acuse_pdf_individual_en_el_expediente(client, nueva_solicitud, usuarios, contrasena, settings):
    """Al aprobar el acta del Comité se genera un acuse PDF individual ligado al expediente."""
    from dictamen import aprobacion, juridico, sesiones, tecnico
    from dictamen.demo import propiedad_en_regla, verificacion_revisada
    from dictamen.models import TipoSesion
    from nucleo.demo import completar_requisitos

    settings.SESION_INMEDIATA_DEMO = True
    exp = nueva_solicitud(nombre="Predio Acuse Comite PDF")
    completar_requisitos(usuarios["del_amecameca"], exp)
    servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    servicios.validar_expediente(usuarios["dir_drff"], exp)
    exp.refresh_from_db()
    tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Cumple criterios.", verificacion_revisada(exp))
    exp.refresh_from_db()
    juridico.dictaminar(usuarios["juridica"], exp, "procedente", "En regla.", propiedad=propiedad_en_regla(exp))
    exp.refresh_from_db()

    st = usuarios["comite"]
    sesion = sesiones.crear_sesion(st, exp.ejercicio, TipoSesion.APROBACION, None, "Sala", "Orden", inmediata=True)
    sesiones.preparar_inmediata(st, sesion)
    acta = aprobacion.registrar_acta(st, sesion, True, "Aprobado en sesión.", quorum_verificado=True,
                                     asistentes="Integrantes del Comité", votacion={"sentido": "unanimidad"})
    assert acta.archivo and acta.archivo.open("rb").read().startswith(b"%PDF")

    acuse_exp = exp.acuses.get(tipo="resolucion_comite")
    assert acuse_exp.archivo and acuse_exp.archivo.open("rb").read().startswith(b"%PDF")
    renglones = dict(acuse_exp.contenido["renglones"])
    assert renglones["Acta de la sesión"] == acta.folio
    assert renglones["Sesión"] == sesion.numero

    client.login(username="del_amecameca", password=contrasena)
    resp_pdf = client.get(reverse("nucleo:acuse", args=[acuse_exp.folio]))
    assert resp_pdf.status_code == 200 and b"".join(resp_pdf.streaming_content).startswith(b"%PDF")

    html_docs = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=documentos").content.decode()
    assert acuse_exp.folio in html_docs
    assert "Acuse de resolución del Comité" in html_docs

    html_ed = client.get(reverse("nucleo:expediente_digital", args=[exp.folio])).content.decode()
    assert acuse_exp.folio in html_ed
