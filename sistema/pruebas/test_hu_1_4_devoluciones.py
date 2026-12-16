"""HU-1.4 · U11 (RU-27, A5): una observación de la Dirección se resuelve con un documento nuevo o una aclaración aceptada."""
import pytest
from django.core.exceptions import ValidationError

from nucleo.demo import completar_requisitos
from recepcion import servicios
from recepcion.models import EstadoRevision, ResolucionRespuesta, RespuestaObservacion, TipoRespuesta

pytestmark = pytest.mark.django_db
OBS = "El plano no se lee: no se distingue la coordenada."
ACLARA = "La coordenada está en la página 2, segundo párrafo."


@pytest.fixture
def devuelto(nueva_solicitud, usuarios):
    """Expediente devuelto por el plano CC-REQ-13: ``(expediente, revisión, documento devuelto)``."""
    exp = nueva_solicitud()
    completar_requisitos(usuarios["del_amecameca"], exp)
    servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    plano = exp.revisiones.get(requisito__clave="CC-REQ-13")
    servicios.validar_expediente(usuarios["dir_drff"], exp, [plano.pk], observaciones_requisitos={plano.pk: OBS})
    exp.refresh_from_db()
    servicios.registrar_notificacion(usuarios["del_amecameca"], servicios.aviso_vigente(exp))   # W-77: antes de reenviar
    plano.refresh_from_db()
    return exp, plano, plano.documento


def _copia(doc, nombre="otro_nombre.pdf"):
    from django.core.files.uploadedfile import SimpleUploadedFile

    with doc.archivo.open("rb") as f:
        return SimpleUploadedFile(nombre, f.read())


def test_hu_1_4_ni_el_estado_ni_la_misma_copia_resuelven_la_observacion(devuelto, usuarios):
    exp, plano, doc = devuelto
    u = usuarios["del_amecameca"]
    with pytest.raises(ValidationError, match="Adjunte el documento corregido"):
        servicios.revisar_requisito(u, plano, EstadoRevision.ENTREGADO)
    plano.refresh_from_db()
    with pytest.raises(ValidationError, match="mismo archivo que devolvió"):
        servicios.revisar_requisito(u, plano, EstadoRevision.ENTREGADO, archivo=_copia(doc))
    plano.refresh_from_db()
    assert plano.estado == EstadoRevision.FALTANTE and plano.documento == doc
    assert not RespuestaObservacion.objects.exists()
    with pytest.raises(ValidationError, match="CC-REQ-13"):
        servicios.enviar_a_direccion(u, exp)


def test_hu_1_4_documento_nuevo_conserva_el_devuelto(devuelto, usuarios, pdf):
    exp, plano, doc = devuelto
    u, d = usuarios["del_amecameca"], usuarios["dir_drff"]
    servicios.revisar_requisito(u, plano, EstadoRevision.ENTREGADO, archivo=pdf("plano_legible.pdf"))
    resp = RespuestaObservacion.objects.get()
    assert resp.tipo == TipoRespuesta.DOCUMENTO and resp.documento_anterior == doc and resp.documento == plano.documento
    assert resp.observacion.observacion == OBS  # la observación original no cambia
    acuse = servicios.enviar_a_direccion(u, exp)
    fila = next(f for f in acuse.contenido["detalle"] if f["clave"] == "CC-REQ-13")
    assert "Atiende la observación: documento nuevo" in fila["estado"]
    exp.refresh_from_db()
    servicios.validar_expediente(d, exp)
    resp.refresh_from_db()
    assert resp.resolucion == ResolucionRespuesta.ACEPTADA and resp.resuelta_por == d and resp.resuelta_en
    assert doc.archivo.storage.exists(doc.archivo.name)


def test_hu_1_4_la_aclaracion_la_acepta_la_direccion_con_motivo(devuelto, usuarios):
    exp, plano, doc = devuelto
    u, d = usuarios["del_amecameca"], usuarios["dir_drff"]
    servicios.revisar_requisito(u, plano, EstadoRevision.ENTREGADO, aclaracion=ACLARA)
    resp = RespuestaObservacion.objects.get()
    assert resp.tipo == TipoRespuesta.ACLARACION and resp.texto == ACLARA and resp.documento == doc
    servicios.enviar_a_direccion(u, exp)
    exp.refresh_from_db()
    with pytest.raises(ValidationError, match="por qué acepta la aclaración"):
        servicios.validar_expediente(d, exp)
    exp.refresh_from_db()
    assert exp.estado.clave == "enviada_direccion"
    servicios.validar_expediente(d, exp, aceptaciones={plano.pk: "Se confirma la coordenada en la página 2."})
    resp.refresh_from_db()
    exp.refresh_from_db()
    assert exp.estado.clave == "validada" and resp.resolucion == ResolucionRespuesta.ACEPTADA
    assert resp.motivo_resolucion == "Se confirma la coordenada en la página 2."


def test_hu_1_4_una_aclaracion_rechazada_abre_otra_observacion(devuelto, usuarios, pdf):
    exp, plano, _ = devuelto
    u, d = usuarios["del_amecameca"], usuarios["dir_drff"]
    servicios.revisar_requisito(u, plano, EstadoRevision.ENTREGADO, aclaracion=ACLARA)
    servicios.enviar_a_direccion(u, exp)
    exp.refresh_from_db()
    servicios.validar_expediente(d, exp, [plano.pk], observaciones_requisitos={plano.pk: "La página 2 tampoco se lee."})
    primera = RespuestaObservacion.objects.get()
    assert primera.resolucion == ResolucionRespuesta.RECHAZADA and primera.motivo_resolucion == "La página 2 tampoco se lee."
    exp.refresh_from_db()
    plano.refresh_from_db()
    assert plano.observacion_por_resolver.observacion == "La página 2 tampoco se lee."
    servicios.registrar_notificacion(u, servicios.aviso_vigente(exp))
    servicios.revisar_requisito(u, plano, EstadoRevision.ENTREGADO, archivo=pdf("plano_final.pdf"))
    assert RespuestaObservacion.objects.count() == 2
    servicios.enviar_a_direccion(u, exp)
    exp.refresh_from_db()
    servicios.validar_expediente(d, exp)
    assert list(RespuestaObservacion.objects.order_by("id").values_list("resolucion", flat=True)) == ["rechazada", "aceptada"]


def test_hu_1_4_un_documento_que_nunca_llego_no_se_aclara(nueva_solicitud, usuarios):
    """La aclaración supone un documento válido y legible que ya prueba el hecho."""
    exp = nueva_solicitud()
    completar_requisitos(usuarios["del_amecameca"], exp)
    servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    plano = exp.revisiones.get(requisito__clave="CC-REQ-13")
    plano.documento = None
    plano.save()
    servicios.validar_expediente(usuarios["dir_drff"], exp)
    plano.refresh_from_db()
    with pytest.raises(ValidationError, match="Adjunte el archivo"):
        servicios.revisar_requisito(usuarios["del_amecameca"], plano, EstadoRevision.ENTREGADO, aclaracion=ACLARA)


def test_hu_1_4_trazabilidad_de_la_respuesta(devuelto, usuarios, pdf):
    exp, plano, doc = devuelto
    u = usuarios["del_amecameca"]
    servicios.revisar_requisito(u, plano, EstadoRevision.ENTREGADO, aclaracion=ACLARA)
    plano.refresh_from_db()
    servicios.revisar_requisito(u, plano, EstadoRevision.ENTREGADO, archivo=pdf("plano_mejor.pdf"))  # cambia de idea
    resp = RespuestaObservacion.objects.get()
    assert resp.documento_anterior == doc and resp.tipo == TipoRespuesta.DOCUMENTO
    tipos = list(resp.history.order_by("history_date").values_list("tipo", "history_user__username"))
    assert tipos == [("aclaracion", "del_amecameca"), ("documento", "del_amecameca")]
    datos = exp.eventos.filter(tipo="revision_requisito", datos__has_key="respuesta").order_by("id")
    assert [(e.usuario.username, e.datos["respuesta"], e.datos["observacion"]) for e in datos] == [
        ("del_amecameca", "aclaracion", OBS), ("del_amecameca", "documento", OBS)]


def test_hu_1_4_pantallas_de_la_delegacion_y_de_la_direccion(client, devuelto, usuarios):
    exp, plano, doc = devuelto
    base = f"/recepcion/expediente/{exp.folio}/"
    client.force_login(usuarios["del_amecameca"])
    html = client.get(base + "?pestana=requisitos").content.decode()
    assert 'name="aclaracion"' in html and html.count('name="aclaracion"') == 1 and OBS in html
    from django.urls import reverse

    url = reverse("recepcion:revisar_requisito", args=[exp.folio, plano.pk])
    assert "Adjunte el documento corregido" in client.post(url, {"estado": "entregado"}).content.decode()
    html = client.post(url, {"estado": "entregado", "aclaracion": ACLARA}).content.decode()
    assert 'data-prueba="respuesta-observacion"' in html and ACLARA in html
    servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    client.force_login(usuarios["dir_drff"])
    html = client.get(base + "validar/").content.decode()
    bloque = html[html.index('data-prueba="respuesta-por-resolver"'):]
    assert OBS in bloque and ACLARA in bloque and f"/{doc.pk}/" in bloque
    r = client.post(base + "validar/", {"accion": "validar"})
    assert "por qué acepta la aclaración" in r.content.decode()
    r = client.post(base + "validar/", {"accion": "validar", f"aceptacion_{plano.pk}": "Coincide con la página 2."}, follow=True)
    html = r.content.decode()
    assert 'data-prueba="resolucion-observacion"' in html and "Coincide con la página 2." in html


def test_hu_1_4_sin_devoluciones_no_se_consultan_respuestas(nueva_solicitud, usuarios, django_assert_num_queries):
    """Con miles de expedientes, buscar respuestas en cada validación detenía la carga de volumen."""
    exp = nueva_solicitud()
    with django_assert_num_queries(1):
        assert servicios.respuestas_por_resolver(exp) == {}
