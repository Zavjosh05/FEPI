"""HU-1.1 · U51 (P-111, RU-35): folio anterior que el sistema no tiene, capturado «Por verificar» y sin beneficios."""
import pytest
from django.urls import reverse

from nucleo.catalogos import datos_formularios
from nucleo.models import Ejercicio, Expediente
from recepcion import continuidad

from .test_hu_1_1_continuidad import _pasar_a, anterior  # noqa: F401
from .test_hu_1_1_duplicados import guia  # noqa: F401

pytestmark = pytest.mark.django_db
FOLIO = "PBQ/0047/25 bis"  # un archivo en papel no sigue la máscara actual


def _externo(envio, folio=FOLIO, anio="2025", **cambios):
    datos = {"es_refrendo": "on", "folio_predio": folio, "folio_externo": "on", "folio_externo_anio": anio, **cambios}
    return envio.repetir(ajax=True, **datos)


@pytest.fixture
def sin_historial(guia):  # noqa: F811
    """Una instalación sin años anteriores y el envío de CC para otra persona y otro predio que los de la base."""
    def _crear(programa="CC"):
        exp, envio = guia(programa)
        Expediente.objects.filter(pk=exp.pk).delete()
        return envio
    return _crear


@pytest.mark.parametrize("programa", ["CC", "PEG"])
def test_hu_1_1_el_folio_externo_queda_por_verificar_y_no_da_beneficios(sin_historial, programa):
    envio = sin_historial(programa)
    r = _externo(envio)
    assert r.status_code == 200, r.json()
    exp = Expediente.objects.get(folio=r.json()["folio"])
    esperado = {"origen": "externo", "estado": "por_verificar", "folio": FOLIO, "folio_busqueda": "PBQ004725BIS",
                "anio": 2025, "programa": programa}
    assert exp.datos_solicitud["antecedente"] == esperado
    assert exp.es_refrendo is False and exp.folios_anteriores == [] and exp.folio.startswith(f"{programa}-2026-")
    assert "folios_refrendo_anteriores" not in exp.datos_solicitud["predio_extra"]
    # Trazabilidad: quién lo capturó, cuándo y de dónde viene. El acuse lo dice sin darlo por bueno.
    evento = exp.eventos.get(tipo="registro")
    assert evento.datos["antecedente"] == esperado and evento.usuario == exp.registrado_por and evento.fecha_hora
    acuse = str(exp.acuses.get(tipo="recepcion").contenido)
    assert FOLIO in acuse and "por verificar" in acuse
    pagina = r.cliente.get(f"/recepcion/expediente/{exp.folio}/?pestana=solicitud", HTTP_HOST="localhost").content.decode()
    assert FOLIO in pagina and "Por verificar" in pagina
    # Un reintento no abre otro expediente.
    assert _externo(envio).json()["folio"] == exp.folio


def test_hu_1_1_sin_cotejo_se_pide_toda_la_documentacion(sin_historial):
    """«Obra en PROBOSQUE» es un beneficio del refrendo: con folio externo no dispensa el documento."""
    envio = sin_historial()
    r = _externo(envio, sin_archivo="doc_archivo_CC-REQ-10", **{
        "doc_estado_CC-REQ-10": "entregado", "doc_archivo_pb_CC-REQ-10": "on", "doc_fecha_CC-REQ-10": "2025-03-01"})
    assert r.status_code == 422 and "CC-REQ-10" in str(r.json()["field_labels"])
    assert not Expediente.objects.exists()


@pytest.mark.parametrize("folio, anio, campo, texto", [
    ("", "2025", "folio_predio", "obligatorio"),
    ("//", "2025", "folio_predio", "folio"),
    (FOLIO, "", "folio_externo_anio", "año"),
    (FOLIO, "2026", "folio_externo_anio", "anterior a 2026"),
    (FOLIO, "2030", "folio_externo_anio", "anterior a 2026"),
    (FOLIO, "2024", "folio_externo_anio", "2025"),          # CC pide el año inmediato anterior (8.1.1.1 X)
    ("MFS-2025-AME-0007", "2025", "folio_predio", "programa"),
    ("CC-2024-AME-0007", "2025", "folio_predio", "2024"),
])
def test_hu_1_1_el_folio_externo_se_valida(sin_historial, folio, anio, campo, texto):
    r = _externo(sin_historial(), folio=folio, anio=anio)
    assert r.status_code == 422 and texto in str(r.json()["field_errors"].get(campo)), r.json()
    assert not Expediente.objects.exists()


def test_hu_1_1_un_antecedente_conocido_no_admite_folio_externo(anterior, guia):  # noqa: F811
    """Ni con su folio ni con otro: la persona ya tiene registro de ese año en el sistema, aunque no proceda."""
    exp, envio = anterior("CC", estado="cancelada")
    total = Expediente.objects.count()
    r = _externo(envio, folio=exp.folio.lower())
    assert r.status_code == 422 and "está en el sistema" in str(r.json()["field_errors"]["folio_predio"])
    r = _externo(envio)
    assert r.status_code == 422 and exp.folio in str(r.json()["field_errors"]["folio_predio"])
    assert Expediente.objects.count() == total


def test_hu_1_1_historial_parcial_y_completo(anterior, monkeypatch):  # noqa: F811
    """Con otros registros de 2025 cargados se admite el folio que falta; si ese año ya se declaró completo, no."""
    exp, envio = anterior("CC")
    Expediente.objects.filter(pk=exp.pk).update(datos_solicitud={})
    exp.solicitante.__class__.objects.filter(pk=exp.solicitante_id).update(nombre="Otra persona", curp="", rfc="")
    exp.predio.__class__.objects.filter(pk=exp.predio_id).update(nombre="Otro predio")
    original = datos_formularios()

    def con_historial_completo():
        return {**original, "reglas_seguimiento": {**original["reglas_seguimiento"], "CC": {
            **original["reglas_seguimiento"]["CC"], "anios_con_historial_completo": [2025]}}}
    with monkeypatch.context() as m:
        m.setattr("recepcion.antecedentes.datos_formularios", con_historial_completo)
        r = _externo(envio)
        assert r.status_code == 422 and "completo" in str(r.json()["field_errors"]["folio_predio"])
    assert _externo(envio).status_code == 200


def test_hu_1_1_el_folio_externo_respeta_los_conceptos_con_refrendo(catalogos):
    """RHF: el refrendo no aplica a Modalidad uno ni a Bosques de agua, tampoco con un folio externo."""
    rhf = Ejercicio.objects.get(programa__clave="RHF", anio=2026)
    errores = lambda clave: continuidad.errores_folio_externo(  # noqa: E731
        rhf, FOLIO, 2025, modalidad=rhf.modalidades.get(clave=clave))
    assert "modalidad" in errores("rfi_modalidad_uno") and not errores("rfi_modalidad_dos")


def test_hu_1_1_al_cambiar_a_solicitud_nueva_se_ignora_el_folio_externo(sin_historial):
    r = _externo(sin_historial(), es_refrendo="")
    assert r.status_code == 200
    exp = Expediente.objects.get(folio=r.json()["folio"])
    assert "antecedente" not in exp.datos_solicitud and not exp.es_refrendo


def test_hu_1_1_la_pantalla_ofrece_el_folio_externo(client, usuarios, cc):
    client.force_login(usuarios["del_amecameca"])
    ruta = reverse("recepcion:campos_registro")
    html = client.post(ruta, {"ejercicio": cc.pk}).content.decode()
    assert 'name="folio_externo"' not in html
    html = client.post(ruta, {"ejercicio": cc.pk, "es_refrendo": "on"}).content.decode()
    assert 'name="folio_externo"' in html and 'name="folio_externo_anio"' not in html
    assert "Ya obra en PROBOSQUE (refrendo)" in html
    html = client.post(ruta, {"ejercicio": cc.pk, "es_refrendo": "on", "folio_externo": "on", "folio_predio": FOLIO,
                              "folio_externo_anio": "2025"}).content.decode()
    assert 'value="2025"' in html and FOLIO in html and html.count('name="folio_predio"') == 1
    assert "Ya obra en PROBOSQUE (refrendo)" not in html and 'data-prueba="buscar-antecedente"' not in html
    busqueda = client.post(reverse("recepcion:antecedentes_registro"), {
        "ejercicio": cc.pk, "buscar_antecedente": "sin resultados"}).content.decode()
    assert "no está en el sistema" in busqueda


def test_hu_1_1_normalizar_el_folio_para_buscar():
    assert continuidad.folio_de_busqueda(" pbq/0047/25 Bis ") == "PBQ004725BIS"
    assert continuidad.folio_de_busqueda("Ñ-12á") == "N12A"
