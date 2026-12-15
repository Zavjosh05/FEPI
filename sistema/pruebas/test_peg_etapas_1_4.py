"""W-69, parte 3 (PEG), etapas 01 a 04: lo que se comprueba mejor sin navegador.

El recorrido por pantalla, con el mismo folio, está en ``e2e/test_recorrido_peg_etapas_1_4.py``.

Registro con un documento faltante en ventanilla (HU-1.1). Las reglas de PEG no dan plazo para que el núcleo agrario lo
complete. La documentación debe estar completa al presentar la solicitud y PROBOSQUE tiene 10 días naturales para
notificar (8.1.1.2 b, fr. XII; Convocatoria base cuarta; R-18). ``datos/sistema.json`` deja ``faltantes_ventanilla`` de PEG
«sin plazo en las reglas». El aviso decía «5 días hábiles» y, pasado ese plazo, el sistema ya no emitía el acuse al completar.
El expediente no se podía enviar a la Dirección.
"""
import pytest

from nucleo import plazos, reloj
from nucleo.models import Expediente
from pruebas.e2e import _guia
from recepcion import servicios
from recepcion.models import EstadoRevision

FALTANTE = "PEG-REQ-04"   # Acta de asamblea vigente del órgano de representación (la de la guía, «faltante_tramo7»)


def _registrar_con_faltante():
    cliente, datos, archivos = _guia.preparar("PEG")
    datos[f"doc_estado_{FALTANTE}"] = "faltante"
    archivos.pop(f"doc_archivo_{FALTANTE}")
    antes = set(Expediente.objects.values_list("pk", flat=True))
    r = cliente.post("/recepcion/registrar/", {**datos, **archivos}, HTTP_HOST="localhost")
    assert r.status_code == 302, r.content.decode()[:2000]
    return Expediente.objects.exclude(pk__in=antes).get()


def _texto(acuse):
    c = acuse.contenido
    return " ".join([" ".join(r) for r in c["renglones"]] + [c.get("nota", "")])


@pytest.mark.django_db
def test_hu_1_1_peg_faltante_en_ventanilla_sin_plazo_de_cinco_dias(catalogos, usuarios):
    deleg = usuarios["del_amecameca"]
    with reloj.en("2026-06-01 10:00") as rel:
        exp = _registrar_con_faltante()
        assert exp.programa.clave == "PEG" and exp.estado.clave == "recibida"
        assert not exp.acuses.filter(tipo="recepcion").exists()
        aviso = exp.acuses.get(tipo="aviso_faltantes_ventanilla")
        texto = _texto(aviso)
        assert plazos.SIN_PLAZO in texto and "5 días hábiles" not in texto, texto
        assert "desechada" not in texto
        assert exp.eventos.filter(tipo="registro").get().descripcion.count("5 días hábiles") == 0
        assert servicios.plazo_recepcion(exp) is None

        # Ocho días hábiles después (más de los cinco de los otros programas) se entrega el acta de asamblea.
        rel.ir_a("2026-06-11 10:00")
        revision = exp.revisiones.get(requisito__clave=FALTANTE)
        archivo = _guia.preparar("PEG")[2][f"doc_archivo_{FALTANTE}"]
        servicios.revisar_requisito(deleg, revision, EstadoRevision.ENTREGADO, archivo=archivo)
        acuse = exp.acuses.get(tipo="recepcion")
        assert "5 días hábiles" not in _texto(acuse)
        assert servicios.problemas_para_enviar(exp) == []
        servicios.enviar_a_direccion(deleg, exp)
        exp.refresh_from_db()
        assert exp.estado.clave == "enviada_direccion"


@pytest.mark.django_db
def test_hu_1_1_otro_programa_conserva_los_cinco_dias_habiles(catalogos, usuarios):
    """El cambio es solo para el programa sin plazo: CC sigue con sus 5 días hábiles desde la recepción."""
    with reloj.en("2026-06-01 10:00"):
        exp = Expediente.objects.get(pk=_guia.registrar("CC").pk)
        limite, venc = servicios._limite_faltantes_ventanilla(exp)
        assert limite.isoformat() == "2026-06-08" and venc.tiene_fecha
