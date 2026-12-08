"""Pruebas del Paso 23 (HU-8.9 · Punto 24 · DEC-7): bloqueo de etapas cerradas y autorización de correcciones."""
import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse

from nucleo import correcciones
from nucleo.demo import completar_requisitos, cuadro_en_municipio
from nucleo.models import EstadoCorreccion, EtapaCorreccion, SolicitudCorreccion
from nucleo.trazabilidad import historial_expediente
from recepcion import servicios as srv_rec
from recepcion.models import EstadoRevision

pytestmark = pytest.mark.django_db


def _enviado_y_validado(nueva_solicitud, usuarios):
    exp = nueva_solicitud()
    deleg = usuarios["del_amecameca"]
    completar_requisitos(deleg, exp)
    srv_rec.enviar_a_direccion(deleg, exp)
    srv_rec.validar_expediente(usuarios["dir_drff"], exp)
    exp.refresh_from_db()
    return exp


def test_hu_8_9_sin_autorizacion_no_se_edita_etapa_cerrada(nueva_solicitud, usuarios, pdf):
    """Una etapa cerrada rechaza ediciones sin autorización vigente del titular."""
    exp = _enviado_y_validado(nueva_solicitud, usuarios)
    rev = exp.revisiones.get(requisito__clave="CC-REQ-08")
    assert correcciones.etapa_cerrada(exp, EtapaCorreccion.REQUISITOS) is True
    with pytest.raises(ValidationError, match="autorización del titular"):
        srv_rec.revisar_requisito(
            usuarios["del_amecameca"], rev, EstadoRevision.ENTREGADO, archivo=pdf("curp_nuevo.pdf"),
        )


def test_hu_8_9_autorizacion_abre_solo_esa_etapa_consume_y_marca_dependientes(nueva_solicitud, usuarios, pdf):
    """Solo el titular de la unidad responsable autoriza (DEC-7); abre solo esa etapa, se cierra al guardar
    y marca los pasos dependientes (validación) como «por revisar»."""
    exp = _enviado_y_validado(nueva_solicitud, usuarios)
    deleg = usuarios["del_amecameca"]
    tit_ame = usuarios["tit_amecameca"]
    tit_valle = usuarios["tit_valle"]
    rev = exp.revisiones.get(requisito__clave="CC-REQ-08")

    sol = correcciones.solicitar_correccion(
        deleg, exp, EtapaCorreccion.REQUISITOS,
        que_cambiar="Sustituir archivo de CURP por versión legible",
        motivo="Se subió el escaneo cortado en ventanilla",
    )
    assert sol.estado == EstadoCorreccion.PENDIENTE
    assert sol.unidad_responsable == exp.delegacion

    # Ni el operador ni el titular de otra Delegación pueden resolver
    with pytest.raises(PermissionDenied):
        correcciones.resolver_correccion(deleg, sol, aprobar=True)
    with pytest.raises(PermissionDenied):
        correcciones.resolver_correccion(tit_valle, sol, aprobar=True)

    # El titular de la Delegación responsable autoriza
    correcciones.resolver_correccion(tit_ame, sol, aprobar=True, motivo="Procede corregir archivo")
    sol.refresh_from_db()
    assert sol.estado == EstadoCorreccion.AUTORIZADA and sol.vigente_hasta is not None

    # Solo se abrió REQUISITOS; otra etapa cerrada (ej. VALIDACION) NO se abrió
    assert correcciones.autorizacion_vigente(exp, EtapaCorreccion.REQUISITOS) is not None
    assert correcciones.autorizacion_vigente(exp, EtapaCorreccion.VALIDACION) is None

    # Al guardar la corrección en requisitos: pasa, se consume la autorización y se marca Validación «por revisar»
    srv_rec.revisar_requisito(deleg, rev, EstadoRevision.ENTREGADO, archivo=pdf("curp_corregida.pdf"))
    sol.refresh_from_db()
    assert sol.estado == EstadoCorreccion.USADA and sol.aplicada_por == deleg
    assert correcciones.autorizacion_vigente(exp, EtapaCorreccion.REQUISITOS) is None

    pendientes = correcciones.pasos_por_revisar_de(exp)
    assert any(p["etapa"] == EtapaCorreccion.VALIDACION for p in pendientes)

    # Intentar editar de nuevo vuelve a quedar bloqueado
    with pytest.raises(ValidationError, match="autorización del titular"):
        srv_rec.revisar_requisito(deleg, rev, EstadoRevision.ENTREGADO, archivo=pdf("curp_tercera.pdf"))

    # Reconfirmar el paso dependiente retira el aviso
    correcciones.reconfirmar_paso(usuarios["dir_drff"], exp, EtapaCorreccion.VALIDACION, nota="Archivo legible verificado")
    assert correcciones.pasos_por_revisar_de(exp) == []


def test_hu_8_9_rechazo_exige_motivo_y_conserva_bloqueo(nueva_solicitud, usuarios, pdf):
    """El rechazo de una solicitud de corrección requiere motivo obligatorio y mantiene la etapa cerrada."""
    exp = _enviado_y_validado(nueva_solicitud, usuarios)
    deleg = usuarios["del_amecameca"]
    tit_ame = usuarios["tit_amecameca"]
    rev = exp.revisiones.get(requisito__clave="CC-REQ-08")

    sol = correcciones.solicitar_correccion(
        deleg, exp, EtapaCorreccion.REQUISITOS,
        que_cambiar="Cambiar documento", motivo="Prueba rechazo",
    )
    with pytest.raises(ValidationError, match="motivo del rechazo"):
        correcciones.resolver_correccion(tit_ame, sol, aprobar=False, motivo="   ")

    correcciones.resolver_correccion(tit_ame, sol, aprobar=False, motivo="Documento original ya fue validado")
    sol.refresh_from_db()
    assert sol.estado == EstadoCorreccion.RECHAZADA
    assert sol.motivo_resolucion == "Documento original ya fue validado"
    with pytest.raises(ValidationError, match="autorización del titular"):
        srv_rec.revisar_requisito(deleg, rev, EstadoRevision.ENTREGADO, archivo=pdf("no_debe.pdf"))


def test_hu_8_9_flujo_http_panel_titular_y_trazabilidad(client, nueva_solicitud, usuarios, contrasena, pdf):
    """En la interfaz: el expediente muestra «Solicitar corrección», el titular ve el panel en su bandeja
    y toda la secuencia queda registrada en la trazabilidad."""
    exp = _enviado_y_validado(nueva_solicitud, usuarios)
    client.force_login(usuarios["del_amecameca"])
    html_exp = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=requisitos").content.decode()
    assert 'data-prueba="btn-solicitar-correccion"' in html_exp

    resp_sol = client.post(
        reverse("nucleo:solicitar_correccion", args=[exp.folio]),
        {
            "etapa": EtapaCorreccion.REQUISITOS,
            "pestana": "requisitos",
            "que_cambiar": "Actualizar identificación",
            "motivo": "Falta reverso del INE",
        },
        follow=True,
    )
    assert resp_sol.status_code == 200 and "enviada al titular" in resp_sol.content.decode()
    sol = SolicitudCorreccion.objects.get(expediente=exp, etapa=EtapaCorreccion.REQUISITOS)

    # El titular ve el panel en su bandeja y autoriza por POST
    client.force_login(usuarios["tit_amecameca"])
    html_bandeja = client.get(reverse("nucleo:bandeja")).content.decode()
    assert 'data-prueba="panel-correcciones-pendientes"' in html_bandeja and exp.folio in html_bandeja

    resp_res = client.post(
        reverse("nucleo:resolver_correccion", args=[sol.pk]),
        {"decision": "autorizar", "motivo_resolucion": "Autorizado para reponer reverso"},
        follow=True,
    )
    assert resp_res.status_code == 200 and "Corrección autorizada" in resp_res.content.decode()

    # Trazabilidad registra alta y cambio con usuarios y valores
    filas = [f for f in historial_expediente(exp) if f["registro"] == "Solicitud de corrección"]
    assert len(filas) >= 2
    assert any(f["usuario"] == usuarios["del_amecameca"] for f in filas)
    assert any(f["usuario"] == usuarios["tit_amecameca"] for f in filas)
