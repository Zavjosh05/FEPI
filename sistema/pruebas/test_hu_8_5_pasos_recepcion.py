"""HU-8.5 y HU-1.3 · U19.b y U29 (RU-07, PX-02): qué toca en recepción y en la visita, y a quién se espera."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from nucleo.demo import completar_requisitos, visita_y_poligono, cuadro_en_municipio
from nucleo.models import Ejercicio, Municipio, Tecnico
from nucleo.pasos import pasos_expediente
from recepcion import campo, servicios
from recepcion.pasos import estado_visita

pytestmark = pytest.mark.django_db


@pytest.fixture
def listo(nueva_solicitud, usuarios):
    """CC con los requisitos completos y la visita sin programar."""
    exp = nueva_solicitud()
    completar_requisitos(usuarios["del_amecameca"], exp, con_visita=False)
    exp.refresh_from_db()
    return exp


def _etapa(client, usuario, exp):
    client.force_login(usuario)
    html = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=ubicacion").content.decode()
    i = html.index('data-prueba="etapa-visita"')
    return html[html.index(">", i) + 1:html.index("<", i)], html


def test_hu_8_5_la_visita_dice_si_esta_pendiente_en_cola_asignada_o_verificada(listo, usuarios, client):
    u, cita = usuarios["del_amecameca"], timezone.localdate() + timedelta(days=5)
    assert estado_visita(listo)[0] == "pendiente"
    assert _etapa(client, u, listo)[0] == "Pendiente de programar"
    paso, = pasos_expediente(u, listo)
    assert paso["texto"] == "Programar la visita de campo" and paso["permitido"]

    campo.publicar_en_cola(u, listo, fecha=cita, lugar="Presidencia municipal")
    listo.refresh_from_db()
    assert estado_visita(listo)[0] == "en_cola"
    etapa, html = _etapa(client, u, listo)
    espera, = pasos_expediente(u, listo)
    assert etapa == "En la cola de técnicos" and not espera["permitido"] and not espera["url"]
    assert espera["plazo"] == cita and "Ningún técnico la ha tomado" in espera["bloqueo"]
    assert 'data-prueba="paso-en-espera"' in html and 'data-prueba="siguiente-paso"' not in html

    tec = Tecnico.objects.get(clave="TEC-AME-01")
    listo.visitas_campo.update(tecnico=tec, en_cola=False)
    espera, = pasos_expediente(u, listo)
    assert estado_visita(listo)[0] == "asignada" and espera["actor"] == tec.nombre
    assert f"{cita:%d/%m/%Y}" in espera["bloqueo"] and "Presidencia municipal" in espera["bloqueo"]
    listo.visitas_campo.update(fecha_programada=timezone.localdate() - timedelta(days=1))
    assert "falta su resultado" in pasos_expediente(u, listo)[0]["bloqueo"]


def test_hu_8_5_con_la_visita_verificada_toca_enviar(listo, usuarios, client):
    u = usuarios["del_amecameca"]
    visita_y_poligono(u, listo, cuadro_en_municipio(listo.predio.municipio, 5))
    listo.refresh_from_db()
    assert estado_visita(listo)[0] == "verificada" and _etapa(client, u, listo)[0] == "Verificada"
    paso, = pasos_expediente(u, listo)
    assert paso["texto"] == "Enviar a la Dirección" and paso["permitido"]


def test_hu_8_5_requisitos_y_visita_avanzan_a_la_vez(nueva_solicitud, usuarios, client):
    """Los dos trabajos se muestran juntos: uno no esconde al otro."""
    exp = nueva_solicitud()
    u = usuarios["del_amecameca"]
    textos = [p["texto"] for p in pasos_expediente(u, exp)]
    assert textos == ["Revisar requisitos", "Adjuntar el terreno declarado"]  # CC pide antes el plano
    servicios.subir_terreno_declarado(u, exp, _geojson(exp))
    campo.publicar_en_cola(u, exp, fecha=timezone.localdate() + timedelta(days=3), lugar="Centro")
    client.force_login(u)
    fila, = client.get(reverse("nucleo:bandeja"), {"alcance": "actuar"}).context["expedientes"]
    assert fila.pk == exp.pk and "Revisar requisitos" in fila.tarea_actual
    assert not client.get(reverse("nucleo:bandeja"), {"alcance": "espera"}).context["total"]
    exp.refresh_from_db()
    accion, espera = pasos_expediente(u, exp)
    assert accion["texto"] == "Revisar requisitos" and accion["permitido"] and not espera["permitido"]


def _geojson(exp):
    from django.core.files.uploadedfile import SimpleUploadedFile

    return SimpleUploadedFile("t.geojson", cuadro_en_municipio(exp.predio.municipio, 5).geojson.encode())


def test_hu_8_5_peg_no_muestra_visita(usuarios, catalogos, client):
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    u = usuarios["del_amecameca"]
    exp = servicios.registrar_solicitud(u, servicios.DatosSolicitud(
        ejercicio=peg, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Ejido San Juan",
        tipo_persona=peg.tipos_persona.get(clave="nucleo_agrario"), solicitante_nombre="Ejido San Juan",
        solicitante_tipo="nucleo_agrario", beneficiaria_nombre="Pedro Guardabosque"))
    assert estado_visita(exp)[0] == "no_aplica"
    assert [p["texto"] for p in pasos_expediente(u, exp)] == ["Revisar requisitos"]


def test_hu_8_5_cada_accion_abre_su_pantalla(listo, usuarios, client):
    u = usuarios["del_amecameca"]
    client.force_login(u)
    for paso in pasos_expediente(u, listo):
        assert client.get(paso["url"]).status_code == 200
        assert 'data-prueba="form-asignar-visita"' in client.get(paso["url"]).content.decode()
    assert pasos_expediente(usuarios["del_toluca"], listo) == []
