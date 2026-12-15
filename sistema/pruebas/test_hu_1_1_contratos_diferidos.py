"""HU-1.1 · W-70 A1. La firma posterior al acuerdo es independiente del cotejo de ventanilla."""
import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from contrato.firma import formalizacion_propia
from nucleo import reloj
from nucleo.models import Ejercicio, Expediente
from recepcion import servicios
from recepcion.models import EstadoRevision, RevisionRequisito
from recepcion.solicitud_pdf import contexto_solicitud_pdf

from .e2e import _guia

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("programa,clave", [("MFS", "MFS-REQ-30"), ("PEG", "PEG-REQ-14")])
def test_hu_1_1_contrato_futuro_fuera_del_registro_y_la_revision(catalogos, usuarios, programa, clave):
    with reloj.en("2026-06-01 10:00"):
        cliente, datos, archivos = _guia.preparar(programa)
        respuesta = cliente.post("/recepcion/registrar/campos/", datos, HTTP_HOST="localhost")
        assert respuesta.status_code == 200
        html = respuesta.content.decode()
        assert f"doc_archivo_{clave}" not in html
        if programa == "MFS":
            assert "din_psf_nombre" in html and "din_psf_rfn" in html

        # Una pestaña antigua no debe crear un requisito, un archivo ni un aviso de faltante.
        datos[f"doc_estado_{clave}"] = "faltante"
        archivos[f"doc_archivo_{clave}"] = SimpleUploadedFile("contrato.pdf", b"%PDF-1.4")
        respuesta = cliente.post("/recepcion/registrar/", {**datos, **archivos}, HTTP_HOST="localhost")
        assert respuesta.status_code == 302
        exp = Expediente.objects.get(ejercicio__programa__clave=programa)
        assert exp.acuses.filter(tipo="recepcion").exists()
        assert not exp.acuses.filter(tipo="aviso_faltantes_ventanilla").exists()
        assert not exp.revisiones.filter(requisito__clave=clave).exists()
        assert not exp.documentos.filter(requisito__clave=clave).exists()

        # Simular una revisión antigua. Se conserva en la base, fuera del cotejo y del PDF actualizado.
        previa = RevisionRequisito.objects.create(
            expediente=exp, requisito=exp.ejercicio.requisitos.get(clave=clave),
            estado=EstadoRevision.ENTREGADO if programa == "PEG" else EstadoRevision.FALTANTE,
        )
        assert clave not in {r["clave"] for r in contexto_solicitud_pdf(exp)["checklist"]["filas"]}
        assert clave not in {r["clave"] for r in servicios.detalle_requisitos(exp)}
        assert previa.pk not in {e.revision.pk for e in servicios.evaluar_para_validacion(exp)}
        assert not any(clave in p for p in servicios.problemas_para_enviar(exp))
        with pytest.raises(ValidationError, match="formalizar"):
            servicios.revisar_requisito(usuarios["del_amecameca"], previa, EstadoRevision.FALTANTE)
        assert exp.revisiones.filter(pk=previa.pk, estado=previa.estado).exists()

        if programa == "MFS":
            assert "contrato_servicios_tecnicos" in {e["clave"] for e in formalizacion_propia(exp)["elementos"]}
            exp.modalidad = exp.ejercicio.modalidades.get(clave="fsc_certificacion_manejo_grupal")
            assert not formalizacion_propia(exp)["elementos"]


@pytest.mark.parametrize("programa,modalidad", [("CC", "reforestacion"), ("PS", "plantacion_forestal_comercial")])
def test_hu_1_1_se_conservan_los_contratos_que_acreditan_posesion(catalogos, programa, modalidad):
    ej = Ejercicio.objects.get(programa__clave=programa, anio=2026)
    reqs = servicios.requisitos_aplicables(
        ej, ej.tipos_persona.get(clave="fisica"), ej.modalidades.get(clave=modalidad),
    )
    assert {f"{programa}-REQ-10", f"{programa}-REQ-11"} <= set(reqs.values_list("clave", flat=True))
