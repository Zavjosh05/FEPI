"""W-79 · Parte 3 (Sección 4): pruebas del Expediente Digital íntegro, pestaña unificada, ZIP y portal."""
import io
import zipfile
from types import SimpleNamespace

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from contrato.models import Adendum
from ejecucion import comprobaciones
from ejecucion.models import Incidencia, ResultadoSatelital, ResultadoVerificacion, RevisionSatelital, Verificacion
from nucleo import expediente_digital as ed
from nucleo import reloj
from nucleo.models import TipoDocumento
from portal import cuentas as portal_cuentas
from seguimiento.models import MedioSolicitud, Prorroga, SolicitudPersona

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db

FIRMA_REF = "2026-06-16 10:00"
PROGRAMAS = ("CC", "MFS", "PS", "RHF", "PSA", "PEG")
CON_DECLARATORIA = {"CC", "PS", "RHF", "PEG"}


def _contratada(contratadas, programa):
    with reloj.en(FIRMA_REF):
        return contratadas(programa)[1][0]


def _clases_en_etapa(arbol, clave_etapa):
    for g in arbol:
        if g["clave"] == clave_etapa:
            return {e["clase"] for e in g["elementos"]}
    return set()


@pytest.mark.parametrize("programa", PROGRAMAS)
def test_expediente_digital_completo_matriz_programas_arbol_zip_y_pestana(programa, contratadas, usuarios, client):
    """Cada programa incluye sus documentos sustantivos en árbol, ZIP y pestaña Documentos y acuses."""
    exp = _contratada(contratadas, programa)
    arbol = ed.arbol_expediente(exp, para_portal=False)

    for grupo in arbol:
        for elem in grupo["elementos"]:
            assert elem.get("categoria") in ("Acuse", "Documento")

    clases_01 = _clases_en_etapa(arbol, "01_Recepcion")
    assert "solicitud_pdf" in clases_01
    assert ("fo_pb_502_pdf" in clases_01) is (programa != "PEG")
    assert ("declaratoria_pdf" in clases_01) is (programa in CON_DECLARATORIA)

    clases_05 = _clases_en_etapa(arbol, "05_Formalizacion_y_Contrato")
    assert "contrato" in clases_05
    if getattr(exp, "contrato", None) and exp.contrato.archivo_firmado:
        assert "contrato_firmado" in clases_05

    # ZIP completo contiene índice y documentos sustantivos
    client.force_login(delegado_de(usuarios, exp))
    r_zip = client.get(reverse("nucleo:expediente_digital_zip", args=[exp.folio]))
    assert r_zip.status_code == 200 and r_zip["Content-Type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(r_zip.content)) as zf:
        nombres = zf.namelist()
        assert "00_INDICE_EXPEDIENTE.pdf" in nombres
        assert any(n.startswith("01_Recepcion/") and "Solicitud" in n for n in nombres)
        if programa != "PEG":
            assert any(n.startswith("01_Recepcion/") and "FO-PB-502" in n for n in nombres)
        else:
            assert not any("FO-PB-502" in n for n in nombres)
        if programa in CON_DECLARATORIA:
            assert any(n.startswith("01_Recepcion/") and "Declaratoria" in n for n in nombres)
        assert any("Formalizacion_y_Contrato/" in n and "Contrato" in n for n in nombres)

    # Pestaña unificada Documentos y acuses
    r_tab = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=documentos")
    assert r_tab.status_code == 200
    html_tab = r_tab.content.decode()
    assert 'id="tabla-documentos"' in html_tab
    assert 'id="tabla-acuses"' in html_tab
    assert 'data-prueba="enlace-expediente-digital-pestana"' in html_tab
    assert 'data-prueba="descargar-zip-pestana"' in html_tab
    assert 'data-prueba="doc-unificado-solicitud_pdf"' in html_tab
    assert 'data-prueba="doc-unificado-contrato"' in html_tab


def test_reclasificacion_siete_bugs_etapas_y_etiquetas(contratadas, usuarios, pdf):
    """Verifica los 7 fixes de clasificación de etapas y etiquetas de documentos de formalización."""
    exp = _contratada(contratadas, "PEG")
    del_u = delegado_de(usuarios, exp)

    # 1) Etiqueta de FORMALIZACION no etiqueta erróneamente como "Contrato firmado"
    for clave, esperado in (
        ("contrato_servicios", "Contrato de servicios técnicos (PSTF)"),
        ("carta_compromiso", "Carta compromiso (PSTF)"),
        ("credencial", "Credencial de Guardabosque"),
        ("otra_clave", "Documento de formalización"),
    ):
        doc_fake = SimpleNamespace(tipo=TipoDocumento.FORMALIZACION, datos={"clave": clave}, requisito_id=None)
        etq = ed.etiqueta_documento(doc_fake)
        assert etq == esperado
        assert etq != "Contrato firmado"

    # 2-6) Reclasificación de acuses a su etapa correcta
    casos_acuse = {
        "alta_portal": "05_Formalizacion_y_Contrato",
        "remision_fiduciaria": "06_Pagos_y_Planta",
        "notificacion_pago": "06_Pagos_y_Planta",
        "notificacion_omision": "08_Seguimiento_y_Cierre",
        "notificacion_devolucion": "08_Seguimiento_y_Cierre",
        "acta_verificacion": "07_Ejecucion_y_Verificacion",
        "verificacion_por_aclarar": "07_Ejecucion_y_Verificacion",
    }
    for tipo_ac, etapa_esp in casos_acuse.items():
        ac_fake = SimpleNamespace(tipo=tipo_ac)
        assert ed._etapa_de_acuse(ac_fake) == etapa_esp

    # 7) Acuse(tipo="comprobacion") ruteado según Comprobacion.tipo
    assert ed._etapa_de_acuse(SimpleNamespace(tipo="comprobacion"), tipo_comprobacion="acuse_deposito") == "06_Pagos_y_Planta"
    assert ed._etapa_de_acuse(SimpleNamespace(tipo="comprobacion"), tipo_comprobacion="caso_fortuito") == "08_Seguimiento_y_Cierre"
    assert ed._etapa_de_acuse(SimpleNamespace(tipo="comprobacion"), tipo_comprobacion="reporte_mensual") == "07_Ejecucion_y_Verificacion"

    # Etiqueta legible de reporte mensual PEG con mes en español
    with reloj.en("2026-07-02 10:00"):
        rep = comprobaciones.registrar_envio(del_u, exp, "reporte_mensual", pdf("rep_jun.pdf"), periodo="2026-06")
    assert ed._titulo_comprobacion(rep) == "Reporte mensual · 2026-06 (Junio)"


def test_nuevas_rutas_internas_y_seguridad_portal(contratadas, usuarios, client, pdf):
    """Las rutas nuevas funcionan con permisos, excluyen documentos internos del portal y bloquean otros folios."""
    exp1 = _contratada(contratadas, "CC")
    exp2 = _contratada(contratadas, "PS")
    del_u1 = delegado_de(usuarios, exp1)
    otro_del = usuarios["del_valle"] if del_u1.username != "del_valle" else usuarios["del_amecameca"]

    # Crear artefactos adicionales en exp1 con todos los campos requeridos por los modelos
    adendum = Adendum.objects.create(
        contrato=exp1.contrato,
        motivo="Ampliación justificada de prueba",
        archivo=SimpleUploadedFile("adendum_cc.pdf", pdf("adendum").read(), content_type="application/pdf"),
        creado_por=del_u1,
    )
    verif = Verificacion.objects.create(
        expediente=exp1,
        tipo_documento="acta_verificacion",
        nombre_documento="Acta de verificación en campo",
        resultado=ResultadoVerificacion.values[0],
        archivo=SimpleUploadedFile("acta_verif.pdf", pdf("verificacion").read(), content_type="application/pdf"),
        registrada_por=del_u1,
    )
    Incidencia.objects.create(
        verificacion=verif,
        tipo="observacion",
        descripcion="Observación interna de prueba",
        archivo=SimpleUploadedFile("incidencia.pdf", pdf("incidencia").read(), content_type="application/pdf"),
    )
    poligono = exp1.poligonos.first()
    if poligono is not None:
        RevisionSatelital.objects.create(
            expediente=exp1,
            poligono=poligono,
            resultado=ResultadoSatelital.values[0],
            motivo="Sin pérdida forestal detectada",
            cifras={"superficie_ha": 12.5},
            registrada_por=del_u1,
        )
    sol_p = SolicitudPersona.objects.create(
        expediente=exp1,
        tipo="desistimiento",
        nombre="Solicitud de desistimiento",
        medio=MedioSolicitud.values[0],
        presentada_por=del_u1,
        persona_presenta="Persona solicitante de prueba",
        motivo="Solicitud de prueba",
        archivo=SimpleUploadedFile("solicitud_persona.pdf", pdf("solicitud").read(), content_type="application/pdf"),
    )
    prorroga = Prorroga.objects.create(
        expediente=exp1,
        causa="Causa externa de prueba",
        solicitada_por=del_u1,
        archivo=SimpleUploadedFile("prorroga.pdf", pdf("prorroga").read(), content_type="application/pdf"),
    )

    # 1) Árbol interno incluye todos los documentos sustantivos
    arbol_int = ed.arbol_expediente(exp1, para_portal=False)
    clases_int = {e["clase"] for g in arbol_int for e in g["elementos"]}
    esperadas = ["adendum", "verificacion", "incidencia", "solicitud_persona", "prorroga"]
    if poligono is not None:
        esperadas.append("satelital_pdf")
    for esperada in esperadas:
        assert esperada in clases_int

    # 2) Rutas internas protegidas (200 autorizado, 403 otra delegación)
    client.force_login(del_u1)
    if poligono is not None:
        assert client.get(reverse("nucleo:revision_satelital_pdf", args=[exp1.folio])).status_code == 200
    assert client.get(reverse("seguimiento:archivo_adendum", args=[adendum.pk])).status_code == 200
    assert client.get(reverse("seguimiento:archivo_prorroga", args=[prorroga.pk])).status_code == 200

    client.force_login(otro_del)
    if poligono is not None:
        assert client.get(reverse("nucleo:revision_satelital_pdf", args=[exp1.folio])).status_code == 403
    assert client.get(reverse("seguimiento:archivo_adendum", args=[adendum.pk])).status_code in (403, 404)
    assert client.get(reverse("seguimiento:archivo_prorroga", args=[prorroga.pk])).status_code in (403, 404)

    # 3) Árbol del portal excluye documentos de uso interno
    arbol_por = ed.arbol_expediente(exp1, para_portal=True)
    clases_por = {e["clase"] for g in arbol_por for e in g["elementos"]}
    for permitida in ("solicitud_pdf", "fo_pb_502_pdf", "declaratoria_pdf", "adendum", "verificacion", "solicitud_persona"):
        assert permitida in clases_por
    for interna in (
        "minuta_visita", "poligono_archivo", "acta_comite", "contrato",
        "incidencia", "satelital_pdf", "prorroga", "deposito_reintegro",
    ):
        assert interna not in clases_por

    # 4) Acceso en portal: 200 para exp1, 404 para exp2
    client.logout()
    sesion = client.session
    sesion["portal_consulta"] = exp1.folio
    sesion.save()

    assert client.get(reverse("portal:solicitud_pdf", args=[exp1.folio])).status_code == 200
    assert client.get(reverse("portal:solicitud_pdf", args=[exp1.folio]) + "?solo_declaratoria=1").status_code == 200
    assert client.get(reverse("portal:fo_pb_502_pdf", args=[exp1.folio])).status_code == 200
    assert client.get(reverse("portal:adendum_archivo", args=[exp1.folio, adendum.pk])).status_code == 200
    assert client.get(reverse("portal:verificacion_archivo", args=[exp1.folio, verif.pk])).status_code == 200
    assert client.get(reverse("portal:solicitud_persona_archivo", args=[exp1.folio, sol_p.pk])).status_code == 200

    # Seguridad: cualquier ruta del portal hacia exp2 devuelve 404
    assert client.get(reverse("portal:solicitud_pdf", args=[exp2.folio])).status_code == 404
    assert client.get(reverse("portal:fo_pb_502_pdf", args=[exp2.folio])).status_code == 404
    assert client.get(reverse("portal:adendum_archivo", args=[exp2.folio, adendum.pk])).status_code == 404
    assert client.get(reverse("portal:verificacion_archivo", args=[exp2.folio, verif.pk])).status_code == 404
    assert client.get(reverse("portal:solicitud_persona_archivo", args=[exp2.folio, sol_p.pk])).status_code == 404

    # ZIP del portal no filtra documentos internos
    r_pzip = client.get(reverse("portal:expediente_digital_zip", args=[exp1.folio]))
    assert r_pzip.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r_pzip.content)) as zf:
        nombres_portal = zf.namelist()
    assert not any("Incidencia" in n or "Satelital" in n or "Prorroga" in n or "Acta_Comite" in n for n in nombres_portal)
