"""Núcleo · notificaciones por conducto de la Delegación (S2-02a). Sirven para faltantes (M1) y para lo
que notifiquen M3 a M6 (resultados, cita a firma, omisiones, devoluciones)."""
from datetime import timedelta

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from nucleo import extensiones, notificaciones
from nucleo.demo import completar_requisitos
from nucleo.models import MedioNotificacion, Notificacion, TipoNotificacion
from recepcion import servicios

pytestmark = pytest.mark.django_db


@pytest.fixture
def con_faltantes(nueva_solicitud, usuarios):
    exp = nueva_solicitud()
    completar_requisitos(usuarios["del_amecameca"], exp)
    servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    plano = exp.revisiones.get(requisito__clave="CC-REQ-13")
    val = servicios.validar_expediente(usuarios["dir_drff"], exp, [plano.pk], observaciones_requisitos={plano.pk: "Plano ilegible"})
    exp.refresh_from_db()
    return exp, val


def test_nucleo_notificacion_del_aviso_de_faltantes_vive_en_el_nucleo(con_faltantes, usuarios):
    exp, val = con_faltantes
    notif = val.notificacion
    assert notif.tipo == TipoNotificacion.FALTANTES and notif.expediente == exp
    assert notif.delegacion == exp.delegacion and notif.enviada_por == usuarios["dir_drff"]
    assert notif.unidad_origen == usuarios["dir_drff"].unidad
    assert notif.acuse_envio == val.acuse and notif.enviada_en == val.fecha_hora
    assert not notif.notificada and val.notificado_en is None
    assert exp.eventos.filter(tipo="notificacion_enviada", acuse=val.acuse).exists()
    assert notif in notificaciones.pendientes_de_notificar(exp.delegacion)


def test_nucleo_registrar_notificacion_con_medio_acuse_y_bitacora(con_faltantes, usuarios):
    exp, val = con_faltantes
    acuse = servicios.registrar_notificacion(usuarios["del_amecameca"], val, medio=MedioNotificacion.TELEFONO)
    notif = Notificacion.objects.get(pk=val.notificacion_id)
    assert notif.notificada_en and notif.notificada_por == usuarios["del_amecameca"]
    assert notif.medio == "telefono" and notif.acuse_notificacion == acuse
    assert acuse.tipo == "notificacion_faltantes" and dict(acuse.contenido["renglones"])["Medio"] == "Teléfono"
    assert exp.eventos.filter(tipo="notificacion", acuse=acuse).exists()
    assert notificaciones.ultima_notificada(exp, "faltantes") == notif
    assert notif not in notificaciones.pendientes_de_notificar(exp.delegacion)
    with pytest.raises(ValidationError):
        servicios.registrar_notificacion(usuarios["del_amecameca"], val)


def test_nucleo_solo_la_delegacion_de_la_notificacion_la_registra(con_faltantes, usuarios):
    _, val = con_faltantes
    for nombre in ("dir_drff", "del_toluca", "comite"):
        with pytest.raises(PermissionDenied):
            notificaciones.registrar_notificacion(usuarios[nombre], val.notificacion)


def test_nucleo_fecha_de_notificacion_no_futura_ni_anterior_al_envio(con_faltantes, usuarios):
    _, val = con_faltantes
    deleg = usuarios["del_amecameca"]
    with pytest.raises(ValidationError):
        notificaciones.registrar_notificacion(deleg, val.notificacion, fecha_hora=timezone.now() + timedelta(days=1))
    with pytest.raises(ValidationError):
        notificaciones.registrar_notificacion(deleg, val.notificacion,
                                              fecha_hora=val.notificacion.enviada_en - timedelta(minutes=1))
    with pytest.raises(ValidationError):
        notificaciones.registrar_notificacion(deleg, val.notificacion, medio="paloma")


def test_nucleo_notificacion_general_para_otros_modulos(con_faltantes, usuarios):
    """Una notificación de otro tipo (cita a firma) emite su propio acuse de envío y avisa a los módulos."""
    exp, _ = con_faltantes
    vistas = []
    extensiones.AL_NOTIFICAR.append(vistas.append)
    try:
        notif = notificaciones.emitir_notificacion(exp, TipoNotificacion.CITA_FIRMA, "Cita a firma del contrato",
                                                   usuarios["dir_drff"], renglones=[("Fecha de la cita", "20/04/2026")])
        assert notif.acuse_envio.tipo == "envio_notificacion_cita_firma"
        assert "por conducto de" in notif.acuse_envio.destinatario
        notificaciones.registrar_notificacion(usuarios["del_amecameca"], notif)
    finally:
        extensiones.AL_NOTIFICAR.remove(vistas.append)
    assert vistas == [notif]
    with pytest.raises(ValidationError):
        notificaciones.emitir_notificacion(exp, "inexistente", "x", usuarios["dir_drff"])
    with pytest.raises(PermissionDenied):
        notificaciones.emitir_notificacion(exp, "otro", "x", usuarios["del_toluca"])


def test_nucleo_politica_notificaciones_solo_negativos_y_positivos_obligatorios(con_faltantes, usuarios, mailoutbox):
    """Paso 29 (Punto 20 · DEC-3): solo se notifican eventos negativos y positivos obligatorios por ROP;
    un evento positivo no obligatorio no genera Notificacion ni correo."""
    exp, _ = con_faltantes
    pol = notificaciones.politica_notificaciones()["eventos"]
    # Todo evento positivo notificable debe citar el numeral de las ROP que lo exige
    for clave, cfg in pol.items():
        if cfg["naturaleza"] == "positivo" and cfg["notificar"]:
            assert cfg.get("numeral_rop", "").strip(), f"Evento positivo '{clave}' debe citar su numeral ROP"

    # Positivos no obligatorios -> no emiten notificación ni correo
    antes = Notificacion.objects.filter(expediente=exp).count()
    mailoutbox.clear()
    for ev_pos in ("reporte_aceptado", "validacion_sin_observaciones", "comprobacion_revisada", "acuse_recepcion_completo"):
        assert notificaciones.debe_notificar(ev_pos)[0] is False
        res = notificaciones.emitir_notificacion(
            exp, TipoNotificacion.OTRO, f"Evento {ev_pos}", usuarios["dir_drff"], evento_clave=ev_pos,
        )
        assert res is None
    assert Notificacion.objects.filter(expediente=exp).count() == antes
    assert len(mailoutbox) == 0

    # Negativos (ej. devolucion_reporte, omisiones) y positivos obligatorios ROP (resultados, cita_firma) -> SÍ emiten
    assert notificaciones.debe_notificar("faltantes_ventanilla")[0] is True
    assert notificaciones.debe_notificar("devolucion_reporte")[0] is True
    assert notificaciones.debe_notificar("resultados")[0] is True
    n_neg = notificaciones.emitir_notificacion(
        exp, TipoNotificacion.OTRO, "Reporte devuelto", usuarios["dir_drff"], evento_clave="devolucion_reporte",
    )
    assert n_neg is not None and Notificacion.objects.filter(pk=n_neg.pk).exists()
    n_obl = notificaciones.emitir_notificacion(
        exp, TipoNotificacion.RESULTADOS, "Publicación de resultados", usuarios["dir_drff"], evento_clave="resultados",
    )
    assert n_obl is not None and Notificacion.objects.filter(pk=n_obl.pk).exists()
