"""Pruebas del Paso 18 (HU-8.5 · Punto 18): asignación de expedientes, reparto equitativo, filtros y avisos dirigidos."""
from datetime import timedelta

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone

from nucleo import asignacion as srv_asig, avisos as srv_avisos
from nucleo.models import (
    Asignacion,
    ClaveRol,
    EtapaAsignacion,
    Municipio,
    RolUsuario,
    Tecnico,
    TipoTecnico,
    Unidad,
    Usuario,
)
from recepcion import servicios as rec_servicios

pytestmark = pytest.mark.django_db


def _crear_operador(username, unidad, rol=ClaveRol.OPERADOR):
    u = Usuario.objects.create_user(
        username=username, password="Password123!", unidad=unidad,
        first_name=username.capitalize(), last_name="Prueba",
    )
    RolUsuario.objects.get_or_create(usuario=u, rol=rol)
    return u


def test_hu_8_5_reparto_equitativo_3_personas_10_expedientes(nueva_solicitud, usuarios):
    """Reparto equitativo con 3 personas y 10 expedientes: asigna 4, 3 y 3 y desempata por antigüedad."""
    tit = usuarios["tit_amecameca"]
    uni = tit.unidad
    u1 = _crear_operador("op_eq_1", uni)
    u2 = _crear_operador("op_eq_2", uni)
    u3 = _crear_operador("op_eq_3", uni)
    candidatos = [u1, u2, u3]

    exps = [nueva_solicitud(nombre=f"Predio Equidad {i}") for i in range(10)]
    conteo = {u1.pk: 0, u2.pk: 0, u3.pk: 0}
    orden_asignacion = []
    for exp in exps:
        asig = srv_asig.asignar_automatica_equitativa(
            tit, exp, EtapaAsignacion.RECEPCION, unidad=uni, candidatos=candidatos,
        )
        conteo[asig.responsable_id] += 1
        orden_asignacion.append(asig.responsable_id)

    assert sorted(conteo.values()) == [3, 3, 4]
    # Las 3 primeras asignaciones fueron a 3 personas distintas (round-robin por antigüedad)
    assert len(set(orden_asignacion[:3])) == 3


def test_hu_8_5_visita_respeta_programas_y_delegacion_del_tecnico(nueva_solicitud, usuarios):
    """En etapa de visita, la asignación automática respeta Tecnico.programas y la Delegación."""
    exp = nueva_solicitud(nombre="Predio Prog Tecnico")
    tit = usuarios["tit_amecameca"]
    uni_ame = tit.unidad
    uni_valle = usuarios["del_valle"].unidad

    u_ok = _crear_operador("tec_ok_cc", uni_ame, rol=ClaveRol.TECNICO_CAMPO)
    t_ok = Tecnico.objects.create(
        clave="TEC-EQ-OK", tipo=TipoTecnico.DELEGACION, nombre="Ing. Habilitado CC",
        delegacion=uni_ame, usuario=u_ok, activo=True, vigente=True,
    )
    t_ok.programas.add(exp.programa)

    u_sin_prog = _crear_operador("tec_sin_cc", uni_ame, rol=ClaveRol.TECNICO_CAMPO)
    t_sin = Tecnico.objects.create(
        clave="TEC-EQ-NO", tipo=TipoTecnico.DELEGACION, nombre="Ing. Solo MFS",
        delegacion=uni_ame, usuario=u_sin_prog, activo=True, vigente=True,
    )
    from nucleo.models import Programa
    t_sin.programas.add(Programa.objects.get(clave="MFS"))

    u_otra_del = _crear_operador("tec_otra_del", uni_valle, rol=ClaveRol.TECNICO_CAMPO)
    t_otra = Tecnico.objects.create(
        clave="TEC-EQ-VAL", tipo=TipoTecnico.DELEGACION, nombre="Ing. Valle",
        delegacion=uni_valle, usuario=u_otra_del, activo=True, vigente=True,
    )
    t_otra.programas.add(exp.programa)

    asig = srv_asig.asignar_automatica_equitativa(
        tit, exp, EtapaAsignacion.VISITA, unidad=uni_ame, candidatos=[u_sin_prog, u_otra_del, u_ok],
    )
    assert asig.responsable == u_ok


def test_hu_8_5_reasignacion_exige_motivo_y_deja_trazabilidad(nueva_solicitud, usuarios):
    """Solo titular/admin asigna; reasignar exige motivo, desactiva la anterior y deja evento + historial."""
    exp = nueva_solicitud(nombre="Predio Reasignacion")
    tit = usuarios["tit_amecameca"]
    op1 = _crear_operador("op_reasig_1", tit.unidad)
    op2 = _crear_operador("op_reasig_2", tit.unidad)

    # Un operador normal no puede asignar manualmente
    with pytest.raises(PermissionDenied):
        srv_asig.asignar_manual(op1, exp, EtapaAsignacion.RECEPCION, op2)

    a1 = srv_asig.asignar_manual(tit, exp, EtapaAsignacion.RECEPCION, op1)
    assert a1.vigente is True

    # Reasignar sin motivo falla
    with pytest.raises(ValidationError, match="motivo"):
        srv_asig.asignar_manual(tit, exp, EtapaAsignacion.RECEPCION, op2, motivo="   ")

    a2 = srv_asig.asignar_manual(
        tit, exp, EtapaAsignacion.RECEPCION, op2, motivo="Incapacidad temporal del primer operador",
    )
    a1.refresh_from_db()
    assert a1.vigente is False and a2.vigente is True
    assert a2.responsable == op2
    assert a2.history.count() >= 1
    assert exp.eventos.filter(tipo="reasignacion_expediente").exists()


def test_hu_8_5_bandeja_mis_pendientes_filtros_y_tomar_cola(client, nueva_solicitud, usuarios):
    """Una persona solo ve lo asignado a ella en «Mis pendientes»; filtros combinables en URL y tomar de cola."""
    tit = usuarios["tit_amecameca"]
    op1 = _crear_operador("op_band_1", tit.unidad)
    op2 = _crear_operador("op_band_2", tit.unidad)

    exp1 = nueva_solicitud(nombre="Predio Uno Band", refrendo=True)
    exp2 = nueva_solicitud(nombre="Predio Dos Band", refrendo=False)
    exp3 = nueva_solicitud(nombre="Predio Cola Libre")

    srv_asig.asignar_manual(tit, exp1, EtapaAsignacion.RECEPCION, op1)
    srv_asig.asignar_manual(tit, exp2, EtapaAsignacion.RECEPCION, op2)

    # op1 en «Mis pendientes» solo ve exp1, NO exp2 ni exp3
    client.force_login(op1)
    html_op1 = client.get(reverse("nucleo:bandeja"), {"alcance": "mios"}).content.decode()
    assert exp1.folio in html_op1
    assert exp2.folio not in html_op1
    assert exp3.folio not in html_op1

    # op1 puede tomar exp3 de la cola
    r_tomar = client.post(reverse("nucleo:tomar_expediente", args=[exp3.folio]))
    assert r_tomar.status_code == 302
    assert srv_asig.asignacion_vigente(exp3, EtapaAsignacion.RECEPCION).responsable == op1

    # Titular ve «Sin asignar», carga de la unidad y filtros combinables
    client.force_login(tit)
    mun = Municipio.objects.get(nombre="Amecameca")
    html_tit = client.get(reverse("nucleo:bandeja"), {
        "alcance": "unidad",
        "programa": "CC",
        "municipio": str(mun.pk),
        "prioridad": "refrendo",
        "asignado_a": str(op1.pk),
        "orden": "recientes",
    }).content.decode()
    assert exp1.folio in html_tit
    assert exp2.folio not in html_tit
    assert 'data-prueba="carga-unidad"' in html_tit


def test_hu_8_5_avisos_plazo_dirigidos_a_persona_asignada(nueva_solicitud, usuarios):
    """Los avisos de plazo se dirigen a la persona asignada al expediente, no a otro operador de la unidad."""
    tit = usuarios["tit_amecameca"]
    op1 = _crear_operador("op_aviso_1", tit.unidad)
    op2 = _crear_operador("op_aviso_2", tit.unidad)

    exp = nueva_solicitud(nombre="Predio Aviso Dirigido")
    # Simular que está en faltantes con aviso próximo a vencer
    from nucleo.demo import completar_requisitos
    completar_requisitos(usuarios["del_amecameca"], exp)
    rec_servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    rev0 = exp.revisiones.first()
    rec_servicios.validar_expediente(
        usuarios["dir_drff"], exp, faltantes_ids=[rev0.pk],
        observaciones_requisitos={rev0.pk: "Falta firma legible"},
    )
    exp.refresh_from_db()
    srv_asig.asignar_manual(tit, exp, EtapaAsignacion.RECEPCION, op1)

    hoy_futuro = timezone.localdate() + timedelta(days=4)
    avisos_op1 = srv_avisos.por_vencer(op1, hoy=hoy_futuro)
    avisos_op2 = srv_avisos.por_vencer(op2, hoy=hoy_futuro)
    avisos_tit = srv_avisos.por_vencer(tit, hoy=hoy_futuro)

    # op2 NO debe recibir el aviso de un expediente asignado a op1
    assert all(a["expediente"].pk != exp.pk for a in avisos_op2)
    # Si el plazo está en ventana por vencer, op1 y el titular sí lo ven
    if avisos_tit:
        assert any(a["expediente"].pk == exp.pk for a in avisos_op1)


def test_hu_8_5_relevo_devolucion_y_reenvio(client, nueva_solicitud, usuarios, pdf):
    from nucleo.demo import completar_requisitos
    from recepcion.models import EstadoRevision

    exp = nueva_solicitud()
    deleg, direccion = usuarios["del_amecameca"], usuarios["dir_drff"]
    tomar = reverse("nucleo:tomar_expediente", args=[exp.folio])

    def bandeja(actor, alcance, **filtros):
        client.force_login(actor)
        return client.get(reverse("nucleo:bandeja"), {"alcance": alcance, **filtros})

    client.force_login(deleg)
    client.post(tomar)
    assert bandeja(deleg, "mios").context["total_mios"] == 1
    completar_requisitos(deleg, exp)
    rec_servicios.enviar_a_direccion(deleg, exp)
    assert bandeja(deleg, "mios").context["total_mios"] == 0
    assert bandeja(deleg, "todos", asignado_a=deleg.pk).context["total"] == 0
    assert next(u.abiertos for u in srv_asig.carga_por_persona(deleg.unidad) if u == deleg) == 0
    # Una página abierta antes del envío ya no puede tomar la validación.
    client.post(tomar)
    assert not exp.asignaciones.filter(etapa=EtapaAsignacion.VALIDACION).exists()
    libre = bandeja(usuarios["tit_drff"], "sin_asignar")
    assert libre.context["total_sin_asignar"] == 1
    assert libre.context["expedientes"][0].asignacion_actual is None
    assert tomar in bandeja(direccion, "bandeja").content.decode()
    client.post(tomar)
    assert bandeja(usuarios["tit_drff"], "sin_asignar").context["total_sin_asignar"] == 0
    assert bandeja(direccion, "mios").context["expedientes"][0].asignacion_actual.etapa == EtapaAsignacion.VALIDACION

    plano = exp.revisiones.get(requisito__clave="CC-REQ-13")
    aviso = rec_servicios.validar_expediente(direccion, exp, [plano.pk], observaciones_requisitos={plano.pk: "Ilegible"})
    assert bandeja(direccion, "mios").context["total_mios"] == 0
    assert bandeja(deleg, "mios").context["expedientes"][0].asignacion_actual.responsable == deleg
    rec_servicios.registrar_notificacion(deleg, aviso)
    plano.refresh_from_db()
    rec_servicios.revisar_requisito(deleg, plano, EstadoRevision.ENTREGADO, archivo=pdf("plano.pdf"))
    rec_servicios.enviar_a_direccion(deleg, exp)
    assert bandeja(direccion, "mios", asignado_a=direccion.pk).context["total"] == 1
    assert bandeja(deleg, "mios").context["total_mios"] == 0


def test_hu_8_5_dictamenes_independientes_y_fin_de_etapa(client, cc, usuarios):
    from dictamen import juridico, tecnico
    from .fixtures_m2 import propiedad_en_regla, registrar_validada

    exp = registrar_validada(usuarios, cc)
    direccion, uj = usuarios["dir_drff"], usuarios["juridica"]
    url = reverse("nucleo:bandeja")

    def mios(actor):
        client.force_login(actor)
        return client.get(url, {"alcance": "mios"}).context["expedientes"]

    for actor in (direccion, uj):
        client.force_login(actor)
        client.post(reverse("nucleo:tomar_expediente", args=[exp.folio]))
    assert mios(direccion)[0].asignacion_actual.etapa == EtapaAsignacion.DICTAMEN_TECNICO
    assert mios(uj)[0].asignacion_actual.etapa == EtapaAsignacion.DICTAMEN_JURIDICO
    tecnico.dictaminar(direccion, exp, "factible", "Cumple")
    assert not mios(direccion) and mios(uj)[0].asignacion_actual.responsable == uj
    juridico.dictaminar(uj, exp, "procedente", "Vigente", propiedad=propiedad_en_regla(exp))
    assert not mios(uj)
    client.force_login(usuarios["comite"])
    assert reverse("nucleo:tomar_expediente", args=[exp.folio]) not in client.get(url).content.decode()
