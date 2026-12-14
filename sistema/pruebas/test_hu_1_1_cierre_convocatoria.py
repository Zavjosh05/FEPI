"""HU-1.1 · La ventanilla respeta el cierre de la convocatoria (W-63, HU-8.1): no registra solicitudes nuevas cuando cerró,
Guardabosques sigue abierto porque sus reglas no ponen fecha límite, y las ya recibidas continúan su trámite."""
from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from convocatorias.models import Convocatoria, EstadoConvocatoria
from nucleo.models import Ejercicio, Expediente
from recepcion import servicios as recepcion
from recepcion.forms import RegistroSolicitudForm

from .fixtures_m2 import peg, registrar_peg  # noqa: F401

pytestmark = pytest.mark.django_db


def _convocatoria(ejercicio, **kw):
    hoy = timezone.localdate()
    datos = {"titulo": "Convocatoria de prueba", "estado": EstadoConvocatoria.PUBLICADA, "ejercicio": ejercicio,
             "apertura_recepcion": hoy - timedelta(days=30), "cierre_recepcion": hoy + timedelta(days=5), **kw}
    return Convocatoria.objects.update_or_create(programa=ejercicio.programa, anio=ejercicio.anio, defaults=datos)[0]


def test_hu_1_1_registra_hasta_el_dia_del_cierre(cc, nueva_solicitud):
    _convocatoria(cc, cierre_recepcion=timezone.localdate())
    assert nueva_solicitud().folio


@pytest.mark.parametrize("cambio, motivo", [
    ({"cierre": -1}, "la recepción cerró el"),
    ({"apertura": 1}, "la recepción abre el"),
    ({"estado": EstadoConvocatoria.CERRADA}, "Cerrada"),
    ({"estado": EstadoConvocatoria.RESULTADOS}, "Resultados publicados"),
    ({"estado": EstadoConvocatoria.ARCHIVADA}, "Archivada"),
    ({"estado": EstadoConvocatoria.BORRADOR}, "aún no se publica"),
    ({"abre_recepcion": False}, "informativa"),
])
def test_hu_1_1_no_registra_si_la_convocatoria_no_recibe(cc, nueva_solicitud, cambio, motivo):
    hoy = timezone.localdate()
    datos = {k: v for k, v in cambio.items() if k in ("estado", "abre_recepcion")}
    if "cierre" in cambio:
        datos["cierre_recepcion"] = hoy + timedelta(days=cambio["cierre"])
    if "apertura" in cambio:
        datos["apertura_recepcion"] = hoy + timedelta(days=cambio["apertura"])
    _convocatoria(cc, **datos)
    with pytest.raises(ValidationError, match=motivo):
        nueva_solicitud()
    assert not Expediente.objects.filter(ejercicio=cc).exists()


def test_hu_1_1_el_formulario_dice_que_programa_cerro_y_por_que(cc, usuarios, client):
    ayer = timezone.localdate() - timedelta(days=1)
    _convocatoria(cc, cierre_recepcion=ayer)
    form = RegistroSolicitudForm(delegacion=usuarios["del_amecameca"].unidad)
    assert cc not in form.fields["ejercicio"].queryset
    assert f"{cc.programa.nombre} 2026: la recepción cerró el {ayer:%d/%m/%Y}" in form.fields["ejercicio"].help_text
    client.force_login(usuarios["del_amecameca"])
    assert f"la recepción cerró el {ayer:%d/%m/%Y}" in client.get(reverse("recepcion:registrar")).content.decode()


def test_hu_1_1_el_formulario_muestra_el_cierre_de_la_convocatoria(cc, usuarios):
    conv = _convocatoria(cc)
    form = RegistroSolicitudForm(initial={"ejercicio": cc.pk}, delegacion=usuarios["del_amecameca"].unidad)
    assert f"hasta el {conv.cierre_recepcion:%d/%m/%Y}, cierre de su convocatoria" in form.fields["ejercicio"].help_text


def test_hu_1_1_con_todas_cerradas_la_pantalla_abre_y_lo_explica(cc, usuarios, client):
    for e in Ejercicio.objects.filter(anio=2026):
        _convocatoria(e, estado=EstadoConvocatoria.CERRADA)
    client.force_login(usuarios["del_amecameca"])
    r = client.get(reverse("recepcion:registrar"))
    assert r.status_code == 200 and "No reciben solicitudes" in r.content.decode()


def test_hu_1_1_guardabosques_sigue_abierto_aunque_pase_la_fecha(peg, usuarios, client):
    """PEG: la recepción es permanente en sus reglas; una fecha capturada en su convocatoria no la cierra."""
    conv = _convocatoria(peg, cierre_recepcion=timezone.localdate() - timedelta(days=1))
    assert conv.recepcion_permanente and conv.cierre_vigente is None
    assert conv.estado_publico()["etiqueta"] == "Recepción permanente"
    assert registrar_peg(usuarios, peg).folio
    assert "de forma permanente" in client.get(reverse("convocatorias:ficha", args=["PEG"])).content.decode()
    conv.estado = EstadoConvocatoria.CERRADA          # solo la cierra quien administra la convocatoria
    conv.save()
    assert "Cerrada" in conv.motivo_sin_recepcion()


def test_hu_1_1_las_recibidas_siguen_su_tramite_con_la_convocatoria_cerrada(cc, usuarios, nueva_solicitud):
    from nucleo.demo import completar_requisitos

    _convocatoria(cc)
    exp = nueva_solicitud()
    _convocatoria(cc, estado=EstadoConvocatoria.CERRADA)
    completar_requisitos(usuarios["del_amecameca"], exp)
    recepcion.enviar_a_direccion(usuarios["del_amecameca"], exp)
    recepcion.validar_expediente(usuarios["dir_drff"], exp)
    exp.refresh_from_db()
    assert exp.estado.clave == "validada"


def test_hu_1_1_una_segunda_convocatoria_vuelve_a_recibir(cc, usuarios, nueva_solicitud):
    """Convocatoria base séptima: con recurso disponible puede haber una segunda. Se reabre la misma con otra fecha."""
    from convocatorias.servicios import guardar_convocatoria

    conv = _convocatoria(cc, estado=EstadoConvocatoria.RESULTADOS, cierre_recepcion=timezone.localdate() - timedelta(days=1))
    with pytest.raises(ValidationError, match="no recibe solicitudes nuevas"):
        nueva_solicitud()
    guardar_convocatoria(usuarios["admin"], conv, programa=cc.programa, anio=cc.anio, titulo=conv.titulo,
                         estado=EstadoConvocatoria.PUBLICADA,
                         cierre_recepcion=(timezone.localdate() + timedelta(days=10)).isoformat())
    assert nueva_solicitud().folio
