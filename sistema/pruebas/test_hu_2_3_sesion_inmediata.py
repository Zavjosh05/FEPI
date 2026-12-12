"""HU-2.3 / HU-8.10 · B-10 (W-51, S-3): sesión inmediata, solo en la demostración."""
import pytest
from django.core.exceptions import ValidationError

from dictamen import juridico, sesiones, tecnico
from dictamen.models import SesionComite, TipoSesion

from .fixtures_m2 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db


def _peg_dictaminada(usuarios, peg):
    exp = registrar_peg(usuarios, peg, nombre="Ejido Sesión Inmediata")
    tecnico.dictaminar(usuarios["dir_dpf"], exp, "factible", "Cumple los criterios")
    juridico.dictaminar(usuarios["juridica"], exp, "procedente", "En orden",
                        propiedad=propiedad_en_regla(exp, tipo_documento="carpeta_basica"))
    exp.refresh_from_db()
    assert exp.estado.clave == "dictaminada"
    return exp


def test_hu_2_3_sesion_inmediata_de_peg_pasa_de_nueva_a_celebrada(peg, usuarios, client, contrasena, settings):
    """Con la demostración activa, una sesión inmediata de PEG pasa de nueva a celebrada en una sola visita a la
    pantalla y el folio queda «Aprobada»; la sesión, el acta y su PDF quedan marcados."""
    settings.SESION_INMEDIATA_DEMO = True
    exp = _peg_dictaminada(usuarios, peg)
    client.login(username="comite", password=contrasena)
    html = client.get("/dictamen/sesiones/nueva/").content.decode()
    assert 'data-prueba="sesion-inmediata"' in html and "Sesión inmediata (solo demostración)" in html
    r = client.post("/dictamen/sesiones/nueva/", {"ejercicio": peg.pk, "tipo": "aprobacion", "caracter": "ordinaria",
                                                  "lugar": "Sala", "orden_del_dia": "Quórum\nAprobación",
                                                  "inmediata": "on"})
    assert r.status_code == 302, r.content.decode()[-2000:]
    s = SesionComite.objects.get()
    assert s.demostrativa and s.estado == "convocada" and s.resoluciones.count() == 1
    assert {d.nombre for d in s.documentos.all()} == {"Orden del día", "Listado propuesto"}
    assert dict(s.acuse_convocatoria.contenido["renglones"])["Aviso"] == sesiones.MARCA_DEMOSTRATIVA
    html = client.get(r["Location"]).content.decode()
    assert 'data-prueba="sesion-demostrativa"' in html
    todos = [x["clave"] for x in sesiones.integrantes_sesion(s)]
    r = client.post(f"/dictamen/sesiones/{s.pk}/acta/", {"asistente": todos, "sentido": "unanimidad",
                                                          "autoriza_publicacion": "on"})
    assert r.status_code == 302
    s.refresh_from_db()
    exp.refresh_from_db()
    assert s.estado == "celebrada" and exp.estado.clave == "aprobada"
    assert dict(s.acuse_acta.contenido["renglones"])["Aviso"] == sesiones.MARCA_DEMOSTRATIVA
    assert "Sesión demostrativa: no cumple la anticipación de las Reglas" in client.get(r["Location"]).content.decode()


def test_hu_2_3_sin_demostracion_no_existe_la_sesion_inmediata(peg, usuarios, client, contrasena, settings):
    settings.SESION_INMEDIATA_DEMO = False
    client.login(username="comite", password=contrasena)
    html = client.get("/dictamen/sesiones/nueva/").content.decode()
    assert 'name="inmediata"' not in html and "Sesión inmediata" not in html
    r = client.post("/dictamen/sesiones/nueva/", {"ejercicio": peg.pk, "tipo": "aprobacion", "caracter": "ordinaria",
                                                  "lugar": "Sala", "orden_del_dia": "Quórum", "inmediata": "on"})
    assert r.status_code == 403 and not SesionComite.objects.exists()
    with pytest.raises(ValidationError, match="solo existe en la demostración"):
        sesiones.crear_sesion(usuarios["comite"], peg, TipoSesion.APROBACION, None, "Sala", "Quórum", inmediata=True)


def test_hu_2_3_demostracion_activa_por_entorno_o_por_sistema_json(settings, monkeypatch):
    settings.SESION_INMEDIATA_DEMO = None
    monkeypatch.setenv("CARGAR_DEMO", "1")
    assert sesiones.demostracion_activa()
    monkeypatch.setenv("CARGAR_DEMO", "0")
    assert not sesiones.demostracion_activa()  # datos/sistema.json no la activa


def test_hu_2_3_errores_de_nueva_sesion_en_aviso_flotante_sin_recuadro_rojo(cc, usuarios, client, contrasena):
    """B-12: sin fecha (y sin sesión inmediata) el error sale junto al campo y en el aviso flotante."""
    client.login(username="comite", password=contrasena)
    r = client.post("/dictamen/sesiones/nueva/", {"ejercicio": cc.pk, "tipo": "aprobacion", "caracter": "ordinaria",
                                                  "lugar": "Sala", "orden_del_dia": "Quórum"})
    html = r.content.decode()
    assert r.status_code == 200 and "Indique la fecha y hora de la sesión." in html
    assert 'class="alert alert-danger">' not in html.split('id="mensajes"')[0]
    assert not SesionComite.objects.exists()


def test_hu_2_3_la_fecha_es_obligatoria_cuando_no_hay_sesion_inmediata(usuarios, client, contrasena, settings):
    """RU-13: el asterisco y el atributo salen en la pantalla; el servidor conserva sus condiciones."""
    client.login(username="comite", password=contrasena)
    settings.SESION_INMEDIATA_DEMO = False
    form = client.get("/dictamen/sesiones/nueva/").context["form"]
    assert form["fecha_hora"].field.required
    settings.SESION_INMEDIATA_DEMO = True  # con la demostración depende de la casilla: lo decide la pantalla y lo valida clean()
    assert not client.get("/dictamen/sesiones/nueva/").context["form"]["fecha_hora"].field.required


def test_hu_2_4_la_sesion_inmediata_de_seguimiento_ignora_el_recurso(peg, usuarios, client, contrasena, settings):
    settings.SESION_INMEDIATA_DEMO = True
    client.login(username="comite", password=contrasena)
    r = client.post("/dictamen/sesiones/nueva/", {"ejercicio": peg.pk, "tipo": "seguimiento", "caracter": "ordinaria",
                                                  "lugar": "Sala", "orden_del_dia": "Acuerdos", "inmediata": "on",
                                                  "presupuesto": "1000"})
    s = SesionComite.objects.get()
    assert r.status_code == 302 and s.presupuesto is None and not s.resoluciones.exists()
