"""HU-8.5 · Los pasos no conceden permisos ni se ocultan unos a otros (U29)."""
from decimal import Decimal

import pytest
from django.urls import reverse

from dictamen import juridico, tecnico
from dictamen.demo import propiedad_en_regla
from nucleo import extensiones, pasos
from nucleo.demo import completar_requisitos
from nucleo.models import TipoUnidad
from recepcion import servicios

pytestmark = pytest.mark.django_db


def _abrir(client, usuario, paso, control):
    assert paso["permitido"] and not paso["bloqueo"] and paso["actor"] and paso["ayuda"]
    client.force_login(usuario)
    respuesta = client.get(paso["url"])
    assert respuesta.status_code == 200
    assert control in respuesta.content.decode()


def test_hu_8_5_tres_puestos_antes_y_despues_del_envio(usuarios, nueva_solicitud, client):
    deleg, dirc, jur = (usuarios[u] for u in ("del_amecameca", "dir_drff", "juridica"))
    exp = nueva_solicitud(superficie_solicitada_ha=Decimal("6"))
    _abrir(client, deleg, pasos.siguiente_paso(deleg, exp), 'id="tabla-requisitos"')
    espera, = pasos.pasos_expediente(dirc, exp)
    assert espera["actor"] == TipoUnidad.DELEGACION.label and espera["bloqueo"] and not espera["url"]
    assert pasos.pasos_expediente(jur, exp) == []
    completar_requisitos(deleg, exp)
    servicios.enviar_a_direccion(deleg, exp)
    exp.refresh_from_db()
    espera, = pasos.pasos_expediente(deleg, exp)
    assert espera["actor"] == TipoUnidad.DIRECCION.label and not espera["permitido"] and not espera["url"]
    assert pasos.pasos_expediente(jur, exp) == []
    assert pasos.pasos_expediente(usuarios["dir_dpf"], exp) == []
    _abrir(client, dirc, pasos.siguiente_paso(dirc, exp), 'name="observaciones"')


@pytest.mark.parametrize("primero", ["tecnico", "juridico"])
def test_hu_8_5_dictamenes_simultaneos_solo_se_abre_el_propio(usuarios, nueva_solicitud, client, primero):
    deleg, dirc, jur = (usuarios[u] for u in ("del_amecameca", "dir_drff", "juridica"))
    exp = nueva_solicitud(superficie_solicitada_ha=Decimal("6"))
    completar_requisitos(deleg, exp)
    servicios.enviar_a_direccion(deleg, exp)
    servicios.validar_expediente(dirc, exp)
    exp.refresh_from_db()
    ruta = reverse("recepcion:expediente", args=[exp.folio])
    limite, _ = tecnico.fecha_limite_dictamen(exp)
    for usuario, propio, otro in [(dirc, "tecnico", "juridico"), (jur, "juridico", "tecnico")]:
        accion, espera = pasos.pasos_expediente(usuario, exp)
        assert accion["url"] == reverse("dictamen:" + propio, args=[exp.folio])
        assert accion["actor"] == TipoUnidad(usuario.tipo_unidad).label
        assert espera["bloqueo"] and not espera["permitido"] and not espera["url"]
        assert (accion if propio == "tecnico" else espera)["plazo"] == limite
        _abrir(client, usuario, accion, 'name="resultado"')
        html = client.get(ruta).content.decode()
        assert accion["url"] in html and reverse("dictamen:" + otro, args=[exp.folio]) not in html
        assert 'data-prueba="paso-en-espera"' in html and espera["actor"] in html
    pendientes = pasos.pasos_expediente(deleg, exp)
    assert len(pendientes) == 2 and all(not p["url"] for p in pendientes)
    if primero == "tecnico":
        tecnico.dictaminar(dirc, exp, "factible", "Bien")
        listo, falta = dirc, jur
    else:
        juridico.dictaminar(jur, exp, "procedente", "Bien", propiedad=propiedad_en_regla(exp))
        listo, falta = jur, dirc
    exp.refresh_from_db()
    assert pasos.siguiente_paso(listo, exp) is None
    espera, = pasos.pasos_expediente(listo, exp)
    assert espera["actor"] == TipoUnidad(falta.tipo_unidad).label and not espera["url"]
    client.force_login(listo)
    html = client.get(ruta).content.decode()
    assert 'data-prueba="paso-en-espera"' in html and 'data-prueba="siguiente-paso"' not in html
    _abrir(client, falta, pasos.siguiente_paso(falta, exp), 'name="resultado"')


def test_hu_8_5_dos_modulos_y_un_bloqueo_no_ocultan_acciones(usuarios, nueva_solicitud, client, monkeypatch):
    exp = nueva_solicitud()
    usuario = usuarios["del_amecameca"]
    ruta = reverse("recepcion:expediente", args=[exp.folio])
    uno = {"texto": "Ver documentos", "url": ruta + "?pestana=documentos"}
    dos = {"texto": "Ver trazabilidad", "url": ruta + "?pestana=trazabilidad"}
    bloqueada = {**uno, "texto": "Acción pendiente", "permitido": False, "bloqueo": "Falta la validación"}
    monkeypatch.setattr(extensiones, "SIGUIENTES_PASOS", [
        lambda u, e: [bloqueada, uno], lambda u, e: None, lambda u, e: dos,
    ])
    a, b, espera = pasos.pasos_expediente(usuario, exp)
    assert a["texto"] == uno["texto"] and b["texto"] == dos["texto"]
    assert not espera["url"] and espera["bloqueo"] == "Falta la validación"
    assert pasos.pasos_expediente(usuarios["del_toluca"], exp) == []
    client.force_login(usuario)
    html = client.get(ruta).content.decode()
    assert 'data-prueba="paso-adicional"' in html and "Ver trazabilidad" in html and "Falta la validación" in html
