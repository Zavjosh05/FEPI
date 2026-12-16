"""D-157 · Los avisos con medio «Correo electrónico» salen de verdad y ninguna pantalla dice «enviado» si no salió."""
import re
from datetime import timedelta
from pathlib import Path

import pytest
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.urls import reverse
from django.utils import timezone

from contrato import publicacion
from nucleo import correo
from recepcion import servicios

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db
DESTINO = "persona@example.com"
CONSOLA = "django.core.mail.backends.console.EmailBackend"


@pytest.fixture
def aviso(aprobadas, usuarios):
    """Resultado publicado de una solicitud de CC con correo, por notificar en la Delegación."""
    sesion, (exp,) = aprobadas("CC", cuantas=1)
    exp.solicitante.correo = DESTINO
    exp.solicitante.save(update_fields=["correo"])
    publicacion.publicar(usuarios["dir_drff"], sesion)
    return exp.notificaciones.get(tipo="resultados")


def _entregar(client, usuarios, n, **datos):
    client.force_login(usuarios["del_amecameca"])
    return client.post(reverse("contrato:notificacion_entregar", args=[n.pk]),
                       {f"n{n.pk}-medio": "correo", f"n{n.pk}-fecha_hora": "", f"n{n.pk}-observaciones": "", **datos},
                       follow=True)


def test_hu_3_1_notificar_por_correo_envia_el_aviso_con_su_pdf_y_deja_constancia(client, aviso, usuarios, mailoutbox):
    client.force_login(usuarios["del_amecameca"])
    html = client.get(reverse("contrato:notificaciones")).content.decode()
    assert f"el sistema envía el aviso a <strong>{DESTINO}</strong>" in html
    html = _entregar(client, usuarios, aviso).content.decode()
    assert f"Correo enviado a {DESTINO}" in html
    (m,) = mailoutbox
    assert m.to == [DESTINO] and aviso.expediente.folio in m.subject and not m.cc and not m.bcc
    assert aviso.expediente.predio.nombre in m.body and "Resultado: " in m.body
    assert m.body.count(aviso.expediente.folio) == 2        # el asunto y el renglón «Folio»
    assert "Notifica:" not in m.body                        # el trámite entre la Dirección y la Delegación no va
    nombre, contenido, tipo = m.attachments[0]
    assert nombre == f"{aviso.acuse_envio.folio}.pdf" and contenido[:4] == b"%PDF" and tipo == "application/pdf"
    aviso.refresh_from_db()
    assert aviso.medio == "correo" and aviso.notificada_por == usuarios["del_amecameca"]
    assert aviso.datos["correo"] == DESTINO and aviso.datos["correo_enviado"] is True
    assert dict(aviso.acuse_notificacion.contenido["renglones"])["Correo electrónico"] == DESTINO
    aviso.expediente.refresh_from_db()
    assert aviso.expediente.estado.clave == "notificada"
    _entregar(client, usuarios, aviso)                      # repetir el envío no manda otro correo
    assert len(mailoutbox) == 1


@pytest.mark.parametrize("caso, motivo", [
    ("sin_servidor", correo.SIN_SERVIDOR), ("sin_correo", correo.SIN_CORREO), ("falla", correo.RECHAZADO)])
def test_hu_3_1_si_el_correo_no_sale_el_aviso_sigue_por_notificar(
        client, aviso, usuarios, mailoutbox, settings, monkeypatch, caso, motivo):
    if caso == "sin_servidor":
        settings.EMAIL_BACKEND = CONSOLA
    elif caso == "sin_correo":
        aviso.expediente.solicitante.correo = ""
        aviso.expediente.solicitante.save(update_fields=["correo"])
    else:
        def _fallar(*a, **k):
            raise OSError(f"550 buzón de {DESTINO} con clave secreta")
        monkeypatch.setattr(EmailMessage, "send", _fallar)
    html = _entregar(client, usuarios, aviso).content.decode()
    assert f"No se envió el correo: {motivo}" in html and "clave secreta" not in html and "Correo enviado" not in html
    aviso.refresh_from_db()
    assert aviso.notificada_en is None and aviso.medio == "" and not mailoutbox
    aviso.expediente.refresh_from_db()
    assert aviso.expediente.estado.clave == "publicada"
    _entregar(client, usuarios, aviso, **{f"n{aviso.pk}-medio": "telefono",  # otro medio sigue disponible, con su fecha (W-77)
                                          f"n{aviso.pk}-fecha_hora": timezone.localtime().strftime("%Y-%m-%dT%H:%M:%S.%f")})
    aviso.refresh_from_db()
    assert aviso.medio == "telefono" and "correo_enviado" not in aviso.datos


def test_hu_3_1_un_correo_ya_enviado_se_registra_con_su_fecha_sin_mandar_otro(client, aviso, usuarios, mailoutbox):
    type(aviso).objects.filter(pk=aviso.pk).update(enviada_en=timezone.now() - timedelta(hours=3))
    cuando = timezone.localtime(timezone.now() - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M")
    html = _entregar(client, usuarios, aviso, **{f"n{aviso.pk}-fecha_hora": cuando}).content.decode()
    aviso.refresh_from_db()
    assert aviso.medio == "correo" and not mailoutbox and "Correo enviado" not in html
    assert "correo_enviado" not in aviso.datos


def test_hu_3_1_si_falla_el_registro_no_se_manda_el_correo(aviso, usuarios, mailoutbox, monkeypatch):
    from nucleo import extensiones

    def _fallar(n):
        raise RuntimeError("falla al registrar")
    monkeypatch.setattr(extensiones, "AL_NOTIFICAR", [_fallar])
    with pytest.raises(RuntimeError):
        publicacion.registrar_entrega(usuarios["del_amecameca"], aviso, "correo", enviar_correo=True)
    assert not mailoutbox


def test_hu_3_1_una_copia_vieja_del_aviso_no_se_registra_dos_veces(aviso, usuarios, mailoutbox):
    """Dos personas abrieron la misma pantalla: la segunda tiene en memoria el aviso todavía pendiente."""
    otra = type(aviso).objects.get(pk=aviso.pk)
    publicacion.registrar_entrega(usuarios["del_amecameca"], aviso, "correo", enviar_correo=True)
    with pytest.raises(ValidationError, match="ya se registró"):
        publicacion.registrar_entrega(usuarios["del_amecameca"], otra, "personal")
    otra.refresh_from_db()
    assert otra.medio == "correo" and len(mailoutbox) == 1


def test_hu_2_4_tras_una_sustitucion_no_se_escribe_a_la_persona_anterior(aviso, peg):
    from nucleo.models import Persona

    exp = aviso.expediente
    nueva = Persona.objects.create(nombre="Persona Sustituta", tipo="fisica")
    assert correo.correo_de(exp) == correo.correo_de(exp, exp.solicitante) == DESTINO
    assert correo.correo_de(exp, nueva) == ""
    nueva.correo = "sustituta@example.com"
    assert correo.correo_de(exp, nueva) == "sustituta@example.com"
    nueva.correo, exp.ejercicio = "", peg              # en PEG el correo es común al ejido y al Guardabosque
    assert correo.correo_de(exp, nueva) == DESTINO


def test_hu_3_1_otra_delegacion_no_manda_el_correo(aviso, usuarios, mailoutbox):
    from django.core.exceptions import PermissionDenied

    with pytest.raises(PermissionDenied):
        publicacion.registrar_entrega(usuarios["del_toluca"], aviso, "correo", enviar_correo=True)
    assert not mailoutbox


def test_hu_1_4_la_delegacion_envia_por_correo_el_aviso_de_la_direccion(client, nueva_solicitud, usuarios, mailoutbox, settings):
    from nucleo.demo import completar_requisitos

    exp = nueva_solicitud()
    exp.solicitante.correo = DESTINO
    exp.solicitante.save(update_fields=["correo"])
    completar_requisitos(usuarios["del_amecameca"], exp)
    servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    plano = exp.revisiones.get(requisito__clave="CC-REQ-13")
    servicios.validar_expediente(usuarios["dir_drff"], exp, [plano.pk], observaciones_requisitos={plano.pk: "No se lee."})
    client.force_login(usuarios["del_amecameca"])
    pestana = f"/recepcion/expediente/{exp.folio}/?pestana=validacion"
    assert f"Enviar el aviso por correo a {DESTINO}" in client.get(pestana).content.decode()
    respaldo, settings.EMAIL_BACKEND = settings.EMAIL_BACKEND, CONSOLA
    assert 'data-prueba="notificar-por-correo"' not in client.get(pestana).content.decode()
    settings.EMAIL_BACKEND = respaldo
    html = client.post(reverse("recepcion:notificar", args=[exp.folio]), {"medio": "correo"}, follow=True).content.decode()
    assert f"Correo enviado a {DESTINO}" in html
    (m,) = mailoutbox
    assert "Fecha límite para entregar:" in m.body and m.attachments[0][1][:4] == b"%PDF"
    val = servicios.aviso_vigente(exp)
    assert val.notificado_en and val.notificacion.medio == "correo"


def test_hu_1_1_sin_servidor_el_aviso_de_faltantes_no_dice_que_se_envio(cc, usuarios, pdf, settings, django_capture_on_commit_callbacks):
    from decimal import Decimal

    from nucleo.models import Municipio
    from .test_hu_1_1 import _docs_con_un_faltante

    settings.EMAIL_BACKEND = CONSOLA
    tp, mod = cc.tipos_persona.get(clave="fisica"), cc.modalidades.get(clave="reforestacion")
    docs, _ = _docs_con_un_faltante(cc, tp, mod, pdf)
    with django_capture_on_commit_callbacks(execute=True):
        exp = servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
            ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Predio sin servidor",
            tipo_persona=tp, modalidad=mod, solicitante_nombre="Persona de Prueba", solicitante_tipo="fisica",
            localidad="Amecameca", superficie_solicitada_ha=Decimal("5"), correo=DESTINO, documentos_registro=docs,
            exigir_documentos=True))
    assert exp._correo_aviso_enviado is False and exp._correo_aviso_error == correo.SIN_SERVIDOR
    n = exp.notificaciones.get()
    assert n.notificada is False and n in publicacion.por_entregar(usuarios["del_amecameca"])


def test_nucleo_el_contenedor_recibe_la_configuracion_de_correo():
    """Lo que la guía de inicio pide poner en ``.env`` llega al sistema por docker-compose.yml."""
    raiz = Path(__file__).resolve().parents[1]
    ejemplo, compose = raiz / ".env.ejemplo", raiz / "docker-compose.yml"
    if not compose.exists() or not ejemplo.exists():
        pytest.skip("docker-compose.yml no está en esta imagen")
    claves = re.findall(r"^((?:EMAIL_|DEFAULT_FROM)\w+)=", ejemplo.read_text(encoding="utf-8"), re.M)
    texto = compose.read_text(encoding="utf-8")
    assert len(claves) == 7 and all(f"  {c}: ${{{c}:-" in texto for c in claves)


@pytest.mark.parametrize("backend, entrega", [
    (CONSOLA, False), ("django.core.mail.backends.dummy.EmailBackend", False),
    ("django.core.mail.backends.filebased.EmailBackend", False), ("django.core.mail.backends.smtp.EmailBackend", True)])
def test_nucleo_distingue_si_hay_servidor(settings, backend, entrega):
    settings.EMAIL_BACKEND = backend
    assert correo.hay_servidor() is entrega
