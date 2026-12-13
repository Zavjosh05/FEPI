"""HU-1.1 · U49 (P-110, RU-34): un reenvío no abre otro expediente y en PEG no hay dos altas del mismo Guardabosque."""
import threading
import uuid
from datetime import date

import pytest
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import Client

from nucleo.models import (
    Acuse, Documento, Ejercicio, Estado, Evento, Expediente, Municipio, Notificacion, Persona, Predio, Usuario,
)
from recepcion import servicios

from .e2e import _guia

pytestmark = pytest.mark.django_db
PROGRAMAS = ["CC", "MFS", "PS", "RHF", "PSA", "PEG"]
GUARDABOSQUE = "SARM800101HMCNZR09"


def _conteos():
    return {m.__name__: m.objects.count() for m in (Expediente, Acuse, Documento, Persona, Predio, Evento, Notificacion)}


class _Envio:
    """El último envío del registro que hizo la guía, para repetirlo tal cual."""

    def __init__(self, usuario, datos):
        self.usuario = usuario
        self.datos = {k: v for k, v in datos.items() if not hasattr(v, "read")}
        self.archivos = {}
        for k, v in datos.items():
            if hasattr(v, "read"):
                v.seek(0)
                self.archivos[k] = (v.name, v.read())
                v.seek(0)

    def repetir(self, usuario=None, ajax=False, sin_archivo=None, con_archivo=None, **cambios):
        c = Client()
        c.force_login(Usuario.objects.get(username=usuario or self.usuario))
        archivos = {k: SimpleUploadedFile(n, b) for k, (n, b) in self.archivos.items()
                    if k not in ([sin_archivo] if isinstance(sin_archivo, str) else sin_archivo or ())}
        archivos |= {k: SimpleUploadedFile(f"{k}.pdf", b"%PDF-1.4 prueba") for k in con_archivo or ()}
        extra = {"HTTP_X_REGISTRO_AJAX": "1"} if ajax else {}
        r = c.post("/recepcion/registrar/", {**self.datos, **archivos, **cambios}, HTTP_HOST="localhost", **extra)
        r.cliente = c
        return r


@pytest.fixture
def guia(catalogos, monkeypatch):
    """``guia("CC")`` registra la guía del programa y devuelve ``(expediente, envío)``."""
    envios = []

    class ClienteQueAnota(Client):
        def force_login(self, user, *a, **kw):
            self.cuenta = user.username
            return super().force_login(user, *a, **kw)

        def post(self, path, data=None, *a, **kw):
            if path == "/recepcion/registrar/":
                if clave_envio:
                    data = {**data, "clave_envio": clave_envio[0]}
                envios.append(_Envio(self.cuenta, data))
            return super().post(path, data, *a, **kw)

    clave_envio = []
    monkeypatch.setattr(_guia, "Client", ClienteQueAnota)

    def _registrar(programa, clave=None):
        clave_envio[:] = [clave] if clave else []
        return _guia.registrar(programa), envios[-1]
    return _registrar


# ------------------------------------------------------------------ U49.a · la identidad del envío
@pytest.mark.parametrize("con_clave", [True, False], ids=["clave", "sin_clave"])
@pytest.mark.parametrize("programa", PROGRAMAS)
def test_hu_1_1_repetir_el_envio_devuelve_el_mismo_folio(guia, programa, con_clave):
    """Los seis programas: el segundo envío lleva al expediente original y no agrega nada. Sin la clave (una página
    abierta antes del cambio) el envío idéntico de la misma cuenta se reconoce por su contenido."""
    exp, envio = guia(programa, str(uuid.uuid4()) if con_clave else None)
    antes = _conteos()
    r = envio.repetir()
    assert r.status_code == 302 and r.url.rstrip("/").endswith(exp.folio)
    assert _conteos() == antes
    pagina = r.cliente.get(r.url, HTTP_HOST="localhost").content.decode()
    assert f"ya estaba registrada con el folio {exp.folio}" in pagina
    r = envio.repetir(ajax=True)
    assert r.json()["ok"] is True and r.json()["folio"] == exp.folio
    assert _conteos() == antes


def test_hu_1_1_la_clave_del_envio_se_conserva_al_corregir(guia, client, usuarios, cc):
    """La clave nace con el formulario, sobrevive al cambio de perfil y a un error, y cada registro nuevo trae otra."""
    import re

    def clave_de(html):
        claves = re.findall(r'name="clave_envio" value="([0-9a-f-]{36})"', html)
        assert len(claves) == 1
        return claves[0]

    client.force_login(usuarios["del_amecameca"])
    primera = clave_de(client.get("/recepcion/registrar/").content.decode())
    assert primera != clave_de(client.get(f"/recepcion/registrar/?clave_envio={primera}").content.decode())
    html = client.post("/recepcion/registrar/campos/", {"ejercicio": cc.pk, "clave_envio": primera}).content.decode()
    assert clave_de(html) == primera
    html = client.post("/recepcion/registrar/", {"ejercicio": cc.pk, "clave_envio": primera}).content.decode()
    assert clave_de(html) == primera and not Expediente.objects.exists()

    # Con error no queda registro; corregido, se registra una vez; repetido, devuelve el mismo folio.
    exp, envio = guia("CC")
    total = Expediente.objects.count()
    mala = envio.repetir(ajax=True, clave_envio=primera, superficie_solicitada_ha="0", nombre_predio="Predio corregido", coincidencia_motivo="Otro predio")
    assert mala.status_code == 422 and Expediente.objects.count() == total
    buena = envio.repetir(ajax=True, clave_envio=primera, nombre_predio="Predio corregido", coincidencia_motivo="Otro predio").json()
    otra_vez = envio.repetir(ajax=True, clave_envio=primera, nombre_predio="Predio corregido", coincidencia_motivo="Otro predio").json()
    assert buena["ok"] and buena["folio"] == otra_vez["folio"] != exp.folio
    assert Expediente.objects.count() == total + 1


def test_hu_1_1_la_misma_clave_con_otros_datos_pide_revisar(guia):
    clave = str(uuid.uuid4())
    exp, envio = guia("CC", clave)
    antes = _conteos()
    r = envio.repetir(ajax=True, nombre_predio="Otro predio")
    assert r.status_code == 422 and exp.folio in str(r.json()["non_field_errors"])
    sin_archivo = next(k for k in envio.archivos if k.startswith("doc_archivo_"))
    assert envio.repetir(ajax=True, sin_archivo=sin_archivo).status_code == 422
    assert _conteos() == antes


def test_hu_1_1_la_clave_de_otra_cuenta_no_muestra_su_expediente(guia):
    exp, envio = guia("CC", str(uuid.uuid4()))
    antes = _conteos()
    r = envio.repetir(usuario="del_toluca", ajax=True)
    assert r.status_code == 422 and exp.folio not in r.content.decode()
    assert _conteos() == antes


def test_hu_1_1_una_segunda_captura_distinta_si_se_registra(guia):
    """Otro predio de la misma persona, en un formulario nuevo, es otra solicitud si se dice en qué se distingue (A10)."""
    exp, envio = guia("CC", str(uuid.uuid4()))
    r = envio.repetir(clave_envio=str(uuid.uuid4()), nombre_predio="Segundo predio de la misma persona",
                      coincidencia_motivo="Otro predio")
    assert r.status_code == 302 and not r.url.rstrip("/").endswith(exp.folio)
    assert Expediente.objects.count() == 2


def test_hu_1_1_repetir_un_registro_con_faltantes_no_repite_el_aviso(guia, django_capture_on_commit_callbacks):
    _, envio = guia("CC")
    clave, faltante = str(uuid.uuid4()), next(k for k in envio.archivos if k.startswith("doc_archivo_"))
    cambios = {"clave_envio": clave, "nombre_predio": "Predio con faltante", "sin_archivo": faltante,
               "coincidencia_motivo": "Otro predio",
               faltante.replace("archivo", "estado"): "faltante"}
    mail.outbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        folio = envio.repetir(ajax=True, **cambios).json()["folio"]
    antes, correos = _conteos(), len(mail.outbox)
    exp = Expediente.objects.get(folio=folio)
    assert correos == 1 and exp.acuses.filter(tipo="aviso_faltantes_ventanilla").count() == 1
    with django_capture_on_commit_callbacks(execute=True):
        assert envio.repetir(ajax=True, **cambios).json()["folio"] == folio
    assert _conteos() == antes and len(mail.outbox) == correos


def test_hu_1_1_trazabilidad_del_envio(guia):
    """El evento del registro guarda la clave y la huella del envío, sin datos personales."""
    clave = str(uuid.uuid4())
    exp, _ = guia("CC", clave)
    evento = exp.eventos.get(tipo="registro")
    assert evento.usuario.username == exp.registrado_por.username and evento.fecha_hora
    assert evento.datos["envio"]["clave"] == clave and len(evento.datos["envio"]["huella"]) == 64
    assert set(evento.datos["envio"]) == {"clave", "huella"}


# ------------------------------------------------------------------ U49.b · PEG, un alta por Guardabosque y ejercicio
def _datos_peg(**kw):
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    base = dict(
        ejercicio=peg, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Ejido San Juan",
        tipo_persona=peg.tipos_persona.get(clave="nucleo_agrario"),
        modalidad=peg.modalidades.get(clave="apoyo_monetario_guardabosque"), solicitante_nombre="Ejido San Juan",
        solicitante_tipo="nucleo_agrario", beneficiaria_nombre="Margarito Sánchez Ruiz", beneficiaria_curp=GUARDABOSQUE,
    )
    base.update(kw)
    return servicios.DatosSolicitud(**base)


def test_hu_1_1_peg_no_admite_dos_altas_del_mismo_guardabosque(usuarios):
    """Otro núcleo, otra cuenta u otra Delegación: la CURP se coteja sin importar mayúsculas ni espacios, y solo quien
    puede ver la solicitud recibe su folio."""
    exp = servicios.registrar_solicitud(usuarios["del_amecameca"], _datos_peg())
    antes = _conteos()
    with pytest.raises(ValidationError) as misma:
        servicios.registrar_solicitud(usuarios["del_amecameca"], _datos_peg(
            nombre_predio="Ejido Dos", solicitante_nombre="Ejido Dos", beneficiaria_curp=" sarm800101 hmcnzr09 "))
    assert exp.folio in str(misma.value) and GUARDABOSQUE not in str(misma.value)
    with pytest.raises(ValidationError) as ajena:
        servicios.registrar_solicitud(usuarios["del_toluca"], _datos_peg(
            municipio=Municipio.objects.get(nombre="Temoaya"), nombre_predio="Ejido Santa Ana",
            solicitante_nombre="Ejido Santa Ana"))
    for dato in (exp.folio, GUARDABOSQUE, "San Juan", "Amecameca"):
        assert dato not in str(ajena.value)
    assert "otra Delegación" in str(ajena.value) and _conteos() == antes


def test_hu_1_1_peg_el_error_se_muestra_en_la_curp_del_guardabosque(guia):
    exp, envio = guia("PEG", str(uuid.uuid4()))
    antes = _conteos()
    r = envio.repetir(ajax=True, clave_envio=str(uuid.uuid4()))
    assert r.status_code == 422 and exp.folio in str(r.json()["field_errors"]["beneficiaria_curp"])
    assert _conteos() == antes


def test_hu_1_1_peg_admite_homonimos_y_otros_papeles(usuarios):
    """No hay unicidad por nombre, por núcleo ni por la CURP de la persona cobeneficiaria."""
    u = usuarios["del_amecameca"]
    servicios.registrar_solicitud(u, _datos_peg())
    homonimo = servicios.registrar_solicitud(u, _datos_peg(beneficiaria_curp="COEJ850315MMCLSN02"))
    Expediente.objects.filter(pk=homonimo.pk).update(
        datos_solicitud={"programa_extra": {"peg_cobeneficiaria_curp": "FONB780921HMCLVR01"}})
    otro = servicios.registrar_solicitud(u, _datos_peg(
        nombre_predio="Ejido Tres", solicitante_nombre="Ejido Tres", beneficiaria_nombre="Bernardo Flores Nava",
        beneficiaria_curp="FONB780921HMCLVR01"))
    assert otro.pk


@pytest.mark.parametrize("estado, con_acuerdo", [
    ("desechada", True), ("no_factible", True), ("baja", True), ("recurso_liberado", True),
    ("recibida", False), ("lista_espera", False), ("ejercicio_cerrado", False), ("cancelada", False),
])
def test_hu_1_1_peg_otra_solicitud_del_anio_necesita_acuerdo_del_caspeg(usuarios, estado, con_acuerdo):
    """A10: ningún estado libera por sí solo. El acuerdo tampoco abre una segunda alta si la primera sigue activa."""
    u = usuarios["del_amecameca"]
    exp = servicios.registrar_solicitud(u, _datos_peg())
    assert Estado.objects.filter(clave=estado).exists(), estado
    Expediente.objects.filter(pk=exp.pk).update(estado=Estado.objects.get(clave=estado))
    with pytest.raises(ValidationError, match=exp.folio) as e:
        servicios.registrar_solicitud(u, _datos_peg())
    assert e.value.code == ("reingreso_acuerdo" if con_acuerdo else "beneficiaria_curp")
    acuerdo = {"reingreso_acuerdo": "CASPEG-05/2026 del 10/11/2026", "reingreso_causa": "Entregó el acta inscrita en el RAN"}
    if not con_acuerdo:
        with pytest.raises(ValidationError, match="solicitud activa"):
            servicios.registrar_solicitud(u, _datos_peg(**acuerdo))
        return
    nueva = servicios.registrar_solicitud(u, _datos_peg(**acuerdo))
    guardado = nueva.eventos.get(tipo="registro").datos["reingreso"]
    assert guardado == {"folio": exp.folio, "estado": estado, "acuerdo": acuerdo["reingreso_acuerdo"],
                        "causa": acuerdo["reingreso_causa"]}
    exp.refresh_from_db()
    assert exp.estado.clave == estado  # el fallo anterior no cambia


def test_hu_1_1_peg_el_acuerdo_no_vale_para_una_persona_incumplida(usuarios):
    from dictamen.models import PersonaIncumplida

    u = usuarios["del_amecameca"]
    exp = servicios.registrar_solicitud(u, _datos_peg())
    Expediente.objects.filter(pk=exp.pk).update(estado=Estado.objects.get(clave="baja"))
    PersonaIncumplida.objects.create(nombre=exp.persona_beneficiaria.nombre, curp=GUARDABOSQUE, activa=True)
    with pytest.raises(ValidationError, match="Incumplidas"):
        servicios.registrar_solicitud(u, _datos_peg(reingreso_acuerdo="CASPEG-05/2026", reingreso_causa="Atendida"))


@pytest.mark.parametrize("programa", ["CC", "PS", "RHF", "PSA", "MFS"])
def test_hu_1_1_otra_solicitud_de_la_misma_persona_dice_en_que_se_distingue(guia, programa):
    """A10: no hay límite anual por persona; la coincidencia se muestra y la decisión queda en el historial."""
    exp, envio = guia(programa)
    antes = _conteos()
    r = envio.repetir(ajax=True, nombre_predio="Predio Dos")
    error = str(r.json()["field_errors"]["coincidencia_motivo"])
    assert r.status_code == 422 and exp.folio in error and exp.predio.nombre in error and _conteos() == antes
    r = envio.repetir(ajax=True, nombre_predio="Predio Dos", coincidencia_motivo="Es otro predio, sin traslape")
    assert r.status_code == 200, r.json()
    nueva = Expediente.objects.get(folio=r.json()["folio"])
    assert nueva.eventos.get(tipo="registro").datos["segunda_solicitud"] == {
        "folios": [exp.folio], "motivo": "Es otro predio, sin traslape"}


def test_hu_1_1_una_solicitud_terminada_no_cuenta_como_coincidencia(guia):
    exp, envio = guia("CC")
    Expediente.objects.filter(pk=exp.pk).update(estado=Estado.objects.get(clave="desechada"))
    assert envio.repetir(ajax=True, nombre_predio="Predio Dos").status_code == 200


def test_hu_1_1_peg_la_ratificacion_de_otro_anio_no_se_bloquea(usuarios):
    u = usuarios["del_amecameca"]
    exp = servicios.registrar_solicitud(u, _datos_peg())
    anterior, _ = Ejercicio.objects.get_or_create(
        programa=exp.programa, anio=2025,
        defaults={"vigente": False, "fecha_inicio": date(2025, 1, 20), "fecha_fin": date(2025, 12, 31)})
    Expediente.objects.filter(pk=exp.pk).update(ejercicio=anterior)
    assert servicios.registrar_solicitud(u, _datos_peg(es_refrendo=True, predio_existente=exp.predio)).pk != exp.pk


# ------------------------------------------------------------------ dos transacciones a la vez
def _a_la_vez(*tareas):
    barrera, salidas = threading.Barrier(len(tareas)), []

    def _correr(tarea):
        try:
            barrera.wait(timeout=30)
            salidas.append(tarea())
        except Exception as e:  # noqa: BLE001 - se revisa en la prueba
            salidas.append(e)
        finally:
            connection.close()
    hilos = [threading.Thread(target=_correr, args=(t,)) for t in tareas]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(timeout=120)
    return salidas


@pytest.mark.navegador  # vacía la base al terminar: corre con los recorridos, al final
@pytest.mark.django_db(transaction=True)
def test_hu_1_1_dos_envios_simultaneos_dan_un_folio(guia):
    _, envio = guia("CC")
    total, clave = Expediente.objects.count(), str(uuid.uuid4())
    salidas = _a_la_vez(*[lambda: envio.repetir(ajax=True, clave_envio=clave, nombre_predio="Predio doble",
                                              coincidencia_motivo="Otro predio").json()] * 2)
    assert [s["ok"] for s in salidas] == [True, True] and len({s["folio"] for s in salidas}) == 1
    assert Expediente.objects.count() == total + 1
    assert Acuse.objects.filter(expediente__folio=salidas[0]["folio"]).count() == 1


@pytest.mark.navegador
@pytest.mark.django_db(transaction=True)
def test_hu_1_1_peg_dos_altas_simultaneas_del_mismo_guardabosque(usuarios):
    """Dos capturas independientes, en dos Delegaciones, que se envían en el mismo instante."""
    temoaya = Municipio.objects.get(nombre="Temoaya")
    salidas = _a_la_vez(
        lambda: servicios.registrar_solicitud(usuarios["del_amecameca"], _datos_peg()),
        lambda: servicios.registrar_solicitud(usuarios["del_toluca"], _datos_peg(
            municipio=temoaya, nombre_predio="Ejido Santa Ana", solicitante_nombre="Ejido Santa Ana")),
    )
    assert sorted(type(s).__name__ for s in salidas) == ["Expediente", "ValidationError"]
    assert Expediente.objects.filter(persona_beneficiaria__curp=GUARDABOSQUE).count() == 1
