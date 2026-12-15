"""HU-2.3 / HU-2.4 · Deshacer una sesión de demostración y autorizar la publicación después del acta (14-dic-2026).

Decisiones de Joshua: solo se deshacen las sesiones de demostración; la publicación que el acta no autorizó se autoriza
con el acuerdo «Autorización de publicación» de una sesión de seguimiento o, en la demostración, con un botón."""
import pytest
from django.core.exceptions import ValidationError

from contrato import publicacion
from dictamen import aprobacion, deshacer, juridico, seguimiento, sesiones, tecnico
from dictamen.models import SesionComite, TipoSesion
from nucleo.models import Hito

from .fixtures_m2 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db

TODOS = None


def _peg_dictaminada(usuarios, peg, nombre):
    exp = registrar_peg(usuarios, peg, nombre=nombre)
    tecnico.dictaminar(usuarios["dir_dpf"], exp, "factible", "Cumple los criterios")
    juridico.dictaminar(usuarios["juridica"], exp, "procedente", "En orden",
                        propiedad=propiedad_en_regla(exp, tipo_documento="carpeta_basica"))
    exp.refresh_from_db()
    return exp


def _demo(usuarios, peg, tipo=TipoSesion.APROBACION):
    s = sesiones.crear_sesion(usuarios["comite"], peg, tipo, None, "Sala", "Quórum\nAprobación", inmediata=True)
    return sesiones.preparar_inmediata(usuarios["comite"], s)


def _acta(usuarios, s, autoriza):
    todos = [x["clave"] for x in sesiones.integrantes_sesion(s)]
    return aprobacion.registrar_acta(usuarios["comite"], s, autoriza, asistentes=todos,
                                     votacion={"sentido": "unanimidad"})


@pytest.fixture
def demostracion(settings):
    settings.SESION_INMEDIATA_DEMO = True


def test_deshacer_el_acta_de_demostracion_regresa_los_folios_y_deja_constancia(peg, usuarios, demostracion, client,
                                                                                 contrasena):
    exp = _peg_dictaminada(usuarios, peg, "Ejido Deshacer")
    s = _demo(usuarios, peg)
    acta = _acta(usuarios, s, True)
    exp.refresh_from_db()
    assert exp.estado.clave == "aprobada" and Hito.objects.filter(expediente=exp, clave="aprobacion_comite").exists()

    with pytest.raises(ValidationError, match="motivo"):
        deshacer.deshacer_acta(usuarios["comite"], s, "  ")
    acuse = deshacer.deshacer_acta(usuarios["comite"], s, "Se capturó mal la asistencia")
    s.refresh_from_db()
    exp.refresh_from_db()
    assert exp.estado.clave == "dictaminada" and s.estado == "convocada" and not s.autoriza_publicacion
    assert s.acuse_acta is None and s.acta_fecha is None and s.resoluciones.count() == 1
    assert not Hito.objects.filter(expediente=exp, clave="aprobacion_comite").exists()
    assert dict(acuse.contenido["renglones"])["Acta que se anula"] == acta.folio
    assert s.integrantes["actas_anuladas"][0]["motivo"] == "Se capturó mal la asistencia"
    evento = exp.eventos.filter(tipo="acta_comite_anulada").get()
    assert evento.motivo == "Se capturó mal la asistencia" and evento.acuse_id == acuse.pk

    # La lista de espera y las demás siguen cerradas en la tabla de transiciones: deshacer no es un paso del trámite.
    assert not exp.transiciones_posibles(usuarios["comite"]).filter(destino__clave="dictaminada").exists()
    # Se puede registrar el acta otra vez (con «No aprobado» no cuenta el acta anulada) y, ya sin acta, eliminarla.
    todos = [x["clave"] for x in sesiones.integrantes_sesion(s)]
    aprobacion.registrar_acta(usuarios["comite"], s, False, asistentes=todos, votacion={"sentido": "no_aprobado"})
    s.refresh_from_db()
    assert deshacer.resoluciones_con_acta(s) == []
    deshacer.deshacer_acta(usuarios["comite"], s, "Otra vez")
    client.login(username="comite", password=contrasena)
    html = client.get(f"/dictamen/sesiones/{s.pk}/").content.decode()
    assert 'data-prueba="boton-eliminar-sesion"' in html
    r = client.post(f"/dictamen/sesiones/{s.pk}/eliminar/", {"motivo": "Ya no se necesita"})
    assert r.status_code == 302 and not SesionComite.objects.filter(pk=s.pk).exists()
    assert exp.eventos.filter(tipo="sesion_eliminada").exists()


def test_una_sesion_real_no_se_deshace(peg, usuarios, demostracion):
    exp = _peg_dictaminada(usuarios, peg, "Ejido Real")
    s = _demo(usuarios, peg)
    _acta(usuarios, s, True)
    SesionComite.objects.filter(pk=s.pk).update(demostrativa=False)
    s.refresh_from_db()
    assert deshacer.bloqueos(s) == ["Solo se deshacen las sesiones de demostración."]
    with pytest.raises(ValidationError, match="demostración"):
        deshacer.deshacer_acta(usuarios["comite"], s, "Error")
    with pytest.raises(ValidationError, match="demostración"):
        deshacer.eliminar_sesion(usuarios["comite"], s, "Error")
    exp.refresh_from_db()
    assert exp.estado.clave == "aprobada"


def test_no_se_deshace_si_ya_se_publico_o_un_folio_avanzo(peg, usuarios, demostracion):
    exp = _peg_dictaminada(usuarios, peg, "Ejido Publicado")
    s = _demo(usuarios, peg)
    _acta(usuarios, s, True)
    publicacion.publicar(usuarios["dir_dpf"], s)
    s.refresh_from_db()
    problemas = deshacer.bloqueos(s)
    assert "Los listados de esta sesión ya se publicaron." in problemas
    assert any(exp.folio in p and "avanzó" in p for p in problemas)
    with pytest.raises(ValidationError):
        deshacer.deshacer_acta(usuarios["comite"], s, "Error")


def test_solo_la_secretaria_tecnica_deshace(peg, usuarios, demostracion):
    from django.core.exceptions import PermissionDenied

    _peg_dictaminada(usuarios, peg, "Ejido Permiso")
    s = _demo(usuarios, peg)
    _acta(usuarios, s, True)
    with pytest.raises(PermissionDenied):
        deshacer.deshacer_acta(usuarios["dir_dpf"], s, "Error")


def test_autorizar_la_publicacion_en_la_demostracion_con_el_boton(peg, usuarios, demostracion, client, contrasena):
    _peg_dictaminada(usuarios, peg, "Ejido Botón")
    s = _demo(usuarios, peg)
    _acta(usuarios, s, False)
    with pytest.raises(ValidationError, match="no autorizó"):
        publicacion.publicar(usuarios["dir_dpf"], s)
    client.login(username="comite", password=contrasena)
    assert 'data-prueba="autorizar-publicacion-demo"' in client.get(f"/dictamen/sesiones/{s.pk}/").content.decode()
    r = client.post(f"/dictamen/sesiones/{s.pk}/autorizar-publicacion/", {"motivo": "El Comité sí la autorizó"})
    assert r.status_code == 302
    s.refresh_from_db()
    assert s.autoriza_publicacion and s.integrantes["autorizacion_posterior"]["motivo"] == "El Comité sí la autorizó"
    assert publicacion.publicar(usuarios["dir_dpf"], s) is not None


def test_en_una_sesion_real_el_boton_no_autoriza(peg, usuarios, demostracion):
    _peg_dictaminada(usuarios, peg, "Ejido Sin Botón")
    s = _demo(usuarios, peg)
    _acta(usuarios, s, False)
    SesionComite.objects.filter(pk=s.pk).update(demostrativa=False)
    s.refresh_from_db()
    with pytest.raises(ValidationError, match="sesión de seguimiento"):
        deshacer.autorizar_publicacion_demo(usuarios["comite"], s, "Motivo")


def test_el_acuerdo_de_seguimiento_autoriza_la_publicacion_de_un_acta_real(peg, usuarios, demostracion, client,
                                                                            contrasena):
    exp = _peg_dictaminada(usuarios, peg, "Ejido Acuerdo")
    s = _demo(usuarios, peg)
    acta = _acta(usuarios, s, False)
    SesionComite.objects.filter(pk=s.pk).update(demostrativa=False)   # se comporta como un acta real
    s.refresh_from_db()
    seg = _demo(usuarios, peg, TipoSesion.SEGUIMIENTO)

    client.login(username="comite", password=contrasena)
    html = client.get(f"/dictamen/sesiones/{seg.pk}/").content.decode()
    assert 'data-prueba="campo-sesion-autorizada"' in html and s.numero in html
    with pytest.raises(ValidationError, match="sesión de aprobación"):
        seguimiento.registrar_acuerdo(usuarios["comite"], seg, "autorizacion_publicacion", "Se autoriza", [])
    r = client.post(f"/dictamen/sesiones/{seg.pk}/acuerdo/", {
        "tipo": "autorizacion_publicacion", "descripcion": "Se autoriza publicar los listados", "sesion_autorizada": s.pk})
    assert r.status_code == 302
    a = seg.acuerdos.get()
    s.refresh_from_db()
    assert a.sesion_autorizada == s and list(a.expedientes.all()) == [exp]
    assert s.autoriza_publicacion and s.acuse_acta == acta   # el acta original no cambia
    assert "Acuerdo" in s.integrantes["autorizacion_posterior"]["via"]
    assert exp.eventos.filter(tipo="autorizacion_publicacion").exists()
    html = client.get(f"/dictamen/sesiones/{s.pk}/").content.decode()
    assert 'data-prueba="autorizacion-posterior"' in html
    assert publicacion.publicar(usuarios["dir_dpf"], s) is not None
    # Una sesión ya autorizada no se vuelve a autorizar.
    with pytest.raises(ValidationError, match="ya autoriza"):
        seguimiento.registrar_acuerdo(usuarios["comite"], seg, "autorizacion_publicacion", "Otra", [],
                                      sesion_autorizada=s)
