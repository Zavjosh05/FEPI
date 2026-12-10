"""B-05 (W-51) · HU-8.5 / HU-8.6: cola de asignación para técnicos de campo y demás actores.

La Delegación publica la visita en la cola; el técnico la ve con su distancia (cabecera de su municipio base contra la
del predio), la toma con bloqueo, la puede devolver; «No disponible» o el tope ocultan la cola; la titular ve la
disponibilidad; verificadores, Dirección y Jurídica también toman de su cola.
"""
from datetime import date, timedelta

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from nucleo import asignacion
from nucleo.demo import cuadro_en_municipio
from nucleo.models import ClaveRol, EtapaAsignacion, Estado, Evento, Municipio, RolUsuario, Tecnico, Usuario
from recepcion import campo, servicios
from recepcion.models import EstadoVisita, VisitaCampo

pytestmark = pytest.mark.django_db


def _con_terreno(nueva_solicitud, usuarios, municipio="Amecameca", nombre="Predio Cola"):
    exp = nueva_solicitud(municipio=municipio, nombre=nombre)
    servicios.subir_terreno_declarado(
        usuarios["del_amecameca"], exp,
        SimpleUploadedFile("terreno.geojson", cuadro_en_municipio(exp.predio.municipio, 3).geojson.encode()),
    )
    return exp


def _tecnico(usuarios, username="tec_amecameca"):
    tec = Tecnico.objects.get(usuario=usuarios[username])
    tec.municipio_base = Municipio.objects.get(nombre="Amecameca")
    tec.disponible = True
    tec.save()
    return tec


def _segundo_tecnico(usuarios):
    """Cuenta de prueba para TEC-AME-02 (la demostración solo liga TEC-AME-01)."""
    u = Usuario.objects.create_user("tec_ame_dos", password="x", unidad=usuarios["del_amecameca"].unidad)
    RolUsuario.objects.create(usuario=u, rol=ClaveRol.TECNICO_CAMPO)
    tec = Tecnico.objects.get(clave="TEC-AME-02")
    tec.usuario = u
    tec.municipio_base = Municipio.objects.get(nombre="Tlalmanalco")
    tec.save()
    return u, tec


def _municipio_lejano():
    """Municipio de la Delegación Amecameca más lejano de Amecameca (para probar el orden por distancia)."""
    ame = Municipio.objects.get(nombre="Amecameca")
    otros = [m for m in Municipio.objects.filter(delegacion=ame.delegacion).exclude(pk=ame.pk)]
    return max(otros, key=lambda m: campo.distancia_km(ame, m) or 0)


def test_hu_8_5_cola_publicada_aparece_con_distancia_y_orden(client, nueva_solicitud, usuarios):
    """La visita publicada aparece a tec_amecameca con su distancia; la más cercana primero, luego por fecha."""
    tec = _tecnico(usuarios)
    lejano = _municipio_lejano()
    exp_lejos = _con_terreno(nueva_solicitud, usuarios, municipio=lejano.nombre, nombre="Predio Lejano")
    exp_cerca = _con_terreno(nueva_solicitud, usuarios, nombre="Predio Cercano")
    hoy = timezone.localdate()
    v_lejos = campo.publicar_en_cola(usuarios["del_amecameca"], exp_lejos, fecha=hoy + timedelta(days=1), lugar="Plaza")
    v_cerca = campo.publicar_en_cola(usuarios["del_amecameca"], exp_cerca, fecha=hoy + timedelta(days=9), lugar="Plaza")
    assert v_cerca.tecnico is None and v_cerca.en_cola
    assert Evento.objects.filter(expediente=exp_cerca, tipo="visita_en_cola").exists()

    lista = campo.visitas_disponibles(usuarios["tec_amecameca"])
    assert [v.pk for v in lista] == [v_cerca.pk, v_lejos.pk]
    assert lista[0].distancia_km == 0 and lista[1].distancia_km > 0

    client.force_login(usuarios["tec_amecameca"])
    html = client.get(reverse("nucleo:campo_inicio")).content.decode()
    assert f'data-prueba="visita-disponible-{v_cerca.pk}"' in html
    assert f"A {lista[1].distancia_km} km" in html
    assert tec.municipio_base.nombre in html


def test_hu_8_5_tomar_visita_desaparece_para_los_demas_y_deja_historial(client, nueva_solicitud, usuarios):
    tec = _tecnico(usuarios)
    u2, tec2 = _segundo_tecnico(usuarios)
    exp = _con_terreno(nueva_solicitud, usuarios)
    hoy = timezone.localdate()
    visita = campo.publicar_en_cola(usuarios["del_amecameca"], exp, fecha=hoy + timedelta(days=3), lugar="Plaza")
    assert [v.pk for v in campo.visitas_disponibles(u2)] == [visita.pk]

    client.force_login(usuarios["tec_amecameca"])
    r = client.post(reverse("nucleo:campo_tomar", args=[visita.pk]), {
        "fecha_programada": (hoy + timedelta(days=4)).isoformat(), "lugar_reunion": "Cabecera de Amecameca"})
    assert r.status_code == 302 and r.url == reverse("nucleo:campo_visita", args=[visita.pk])
    visita.refresh_from_db()
    assert visita.tecnico == tec and not visita.en_cola and visita.tomada_en is not None
    assert visita.fecha_programada == hoy + timedelta(days=4) and visita.lugar_reunion == "Cabecera de Amecameca"
    assert campo.visitas_disponibles(u2) == []
    ev = Evento.objects.get(expediente=exp, tipo="visita_tomada")
    assert ev.usuario == usuarios["tec_amecameca"] and "Ajustó la cita" in ev.descripcion
    assert visita.history.filter(history_change_reason__startswith="Visita tomada de la cola").exists()

    # La segunda persona llega tarde: «Ya la tomó otra persona»
    with pytest.raises(ValidationError, match="Ya la tomó otra persona"):
        campo.tomar_visita(u2, visita.pk)
    client.force_login(u2)
    r = client.post(reverse("nucleo:campo_tomar", args=[visita.pk]), follow=True)
    assert "Ya la tomó otra persona" in r.content.decode()


def test_hu_8_5_tomar_usa_bloqueo_de_fila(nueva_solicitud, usuarios, monkeypatch):
    """La toma bloquea la fila de la visita (select_for_update) para que dos tomas simultáneas no ganen ambas."""
    _tecnico(usuarios)
    exp = _con_terreno(nueva_solicitud, usuarios)
    visita = campo.publicar_en_cola(usuarios["del_amecameca"], exp, fecha=timezone.localdate(), lugar="Plaza")
    llamadas = []
    original = VisitaCampo.objects.select_for_update

    def espia(*args, **kwargs):
        llamadas.append(True)
        return original(*args, **kwargs)

    monkeypatch.setattr(VisitaCampo.objects, "select_for_update", espia)
    campo.tomar_visita(usuarios["tec_amecameca"], visita.pk)
    assert llamadas


def test_hu_8_5_no_disponible_y_tope_ocultan_la_cola(client, nueva_solicitud, usuarios):
    tec = _tecnico(usuarios)
    exp = _con_terreno(nueva_solicitud, usuarios)
    campo.publicar_en_cola(usuarios["del_amecameca"], exp, fecha=timezone.localdate(), lugar="Plaza")
    client.force_login(usuarios["tec_amecameca"])
    client.post(reverse("nucleo:campo_disponibilidad"), {"disponible": "0"})
    tec.refresh_from_db()
    assert tec.disponible is False
    assert tec.history.filter(history_change_reason="No disponible para visitas").exists()
    assert campo.visitas_disponibles(usuarios["tec_amecameca"]) == []
    html = client.get(reverse("nucleo:campo_inicio")).content.decode()
    assert 'data-prueba="cola-oculta"' in html and 'data-prueba="visitas-disponibles"' not in html
    with pytest.raises(ValidationError):
        campo.tomar_visita(usuarios["tec_amecameca"], exp.visitas_campo.get().pk)

    client.post(reverse("nucleo:campo_disponibilidad"), {"disponible": "1"})
    assert len(campo.visitas_disponibles(usuarios["tec_amecameca"])) == 1
    tec.refresh_from_db()
    tec.tope_visitas = 1
    tec.save()
    otro = _con_terreno(nueva_solicitud, usuarios, nombre="Predio Abierto")
    servicios.asignar_tecnico(usuarios["del_amecameca"], otro, tec, timezone.localdate(), "Plaza")
    assert campo.estado_cola(usuarios["tec_amecameca"])["visible"] is False
    assert campo.visitas_disponibles(usuarios["tec_amecameca"]) == []


def test_hu_8_5_liberar_devuelve_la_visita_a_la_cola(client, nueva_solicitud, usuarios):
    _tecnico(usuarios)
    exp = _con_terreno(nueva_solicitud, usuarios)
    visita = campo.publicar_en_cola(usuarios["del_amecameca"], exp, fecha=timezone.localdate(), lugar="Plaza")
    campo.tomar_visita(usuarios["tec_amecameca"], visita.pk)
    client.force_login(usuarios["tec_amecameca"])
    html = client.get(reverse("nucleo:campo_inicio")).content.decode()
    assert f'data-prueba="liberar-visita-{visita.pk}"' in html
    client.post(reverse("nucleo:campo_liberar", args=[visita.pk]), {"motivo": "Sin vehículo esa semana"})
    visita.refresh_from_db()
    assert visita.tecnico is None and visita.en_cola and visita.estado == EstadoVisita.ASIGNADA
    assert Evento.objects.filter(expediente=exp, tipo="visita_liberada").exists()
    with pytest.raises(PermissionDenied):
        campo.liberar_visita(usuarios["tec_valle"], visita.pk)


def test_hu_8_5_delegacion_publica_desde_ubicacion_y_titular_ve_disponibilidad(client, nueva_solicitud, usuarios):
    _tecnico(usuarios)
    exp = _con_terreno(nueva_solicitud, usuarios)
    client.force_login(usuarios["del_amecameca"])
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=ubicacion").content.decode()
    assert 'data-prueba="modo-cola"' in html
    r = client.post(reverse("nucleo:programar_visita", args=[exp.folio]), {
        "modo": "cola", "fecha_programada": timezone.localdate().isoformat(), "lugar_reunion": "Plaza principal"})
    assert r.status_code == 302
    visita = exp.visitas_campo.get()
    assert visita.en_cola and visita.tecnico is None
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=ubicacion").content.decode()
    assert 'data-prueba="visita-en-cola"' in html

    client.force_login(usuarios["tit_amecameca"])
    html = client.get(reverse("nucleo:bandeja")).content.decode()
    bloque = html.split('data-prueba="disponibilidad-tecnicos"', 1)[1][:3000]
    assert "Morales Reyes" in bloque and "Disponible" in bloque


def test_hu_8_5_verificador_toma_de_la_cola_cuando_la_etapa_esta_en_cola(client, nueva_solicitud, usuarios, monkeypatch):
    exp = nueva_solicitud(nombre="Predio En Ejecución")
    exp.estado = Estado.objects.get(clave="en_ejecucion")
    exp.save()
    ver = usuarios["ver_amecameca"]
    assert asignacion.verificaciones_disponibles(ver) == []  # por omisión la etapa es automática

    cfg = dict(asignacion.config_asignacion())
    cfg["por_tipo_unidad"] = {**cfg["por_tipo_unidad"], "delegacion": {
        **cfg["por_tipo_unidad"]["delegacion"], "verificacion": "cola"}}
    monkeypatch.setattr(asignacion, "config_asignacion", lambda: cfg)
    assert [e.pk for e in asignacion.verificaciones_disponibles(ver)] == [exp.pk]
    client.force_login(ver)
    html = client.get(reverse("nucleo:verificacion_inicio")).content.decode()
    assert f'data-prueba="tomar-verificacion-{exp.folio}"' in html
    r = client.post(reverse("nucleo:verificacion_tomar", args=[exp.folio]))
    assert r.status_code == 302
    asig = asignacion.asignacion_vigente(exp, EtapaAsignacion.VERIFICACION)
    assert asig.responsable == ver
    assert asignacion.verificaciones_disponibles(ver) == []


def test_hu_8_5_direccion_toma_de_su_bandeja_y_el_segundo_llega_tarde(nueva_solicitud, usuarios):
    """Dirección y Jurídica toman de la bandeja (ordenada por plazo); con bloqueo, el segundo recibe el aviso."""
    exp = nueva_solicitud(nombre="Predio Dirección")
    exp.estado = Estado.objects.get(clave="enviada_direccion")
    exp.save()
    u1 = usuarios["dir_drff"]
    u2 = usuarios["tit_drff"]
    asignacion.tomar_de_cola(u1, exp, EtapaAsignacion.VALIDACION)
    with pytest.raises(ValidationError, match="Ya la tomó otra persona"):
        asignacion.tomar_de_cola(u2, exp, EtapaAsignacion.VALIDACION)


def test_hu_8_5_municipio_base_de_los_tecnicos_de_demostracion(usuarios):
    """Cada técnico de la Delegación en tecnicos.json tiene su municipio base cargado."""
    sin_base = Tecnico.objects.filter(tipo="delegacion", municipio_base__isnull=True).values_list("clave", flat=True)
    assert list(sin_base) == []


def test_hu_8_5_sin_tope_por_omision(nueva_solicitud, usuarios):
    """Decisión del 10-dic: por omisión el técnico no tiene tope de visitas abiertas; se puede poner uno por persona."""
    from recepcion import campo

    tec = campo.tecnico_de(usuarios["tec_amecameca"])
    assert campo.tope_visitas(tec) is None
    estado = campo.estado_cola(usuarios["tec_amecameca"])
    assert estado["tope"] is None and estado["visible"]
    tec.tope_visitas = 3
    assert campo.tope_visitas(tec) == 3

