"""HU-1.1 · U25.b (RU-33): lo que no se necesita no se muestra y lo condicional se exige donde aplica."""
import re

import pytest
from django.urls import reverse

from nucleo.models import Ejercicio, Expediente
from recepcion import formularios_dinamicos

from .test_hu_1_1_duplicados import guia  # noqa: F401

pytestmark = pytest.mark.django_db

# (programa, campo que decide, valor que lo activa, campo condicional)
CONDICIONALES = [
    *[(p, "din_predio_certificado", "si", "din_tipo_certificado") for p in ("CC", "PS", "RHF", "PSA")],
    ("PS", "din_otro_programa_apoyo", "si", "din_otro_programa_donde"),
    ("PSA", "din_psa_fondos_concurrentes", "si", "din_psa_anio_convenio"),
    ("PSA", "din_psa_fondos_concurrentes", "si", "din_psa_superficie_conafor_ha"),
    ("PEG", "din_peg_registrar_cobeneficiaria", "on", "din_peg_cobeneficiaria_nombre"),
    ("CC", "calidad_juridica", "otro", "calidad_juridica_otro"),
    ("RHF", "din_prestador_ptrfi", "si", "din_psf_nombre"),
    ("RHF", "din_prestador_ptrfi", "si", "din_psf_rfn"),
    ("PSA", "din_asesoria_tecnica", "externo", "din_psf_nombre"),
]


def _html(client, usuarios, programa, **datos):
    ej = Ejercicio.objects.get(programa__clave=programa, anio=2026)
    client.force_login(usuarios["del_amecameca"])
    return client.post(reverse("recepcion:campos_registro"), {"ejercicio": ej.pk, **datos}).content.decode()


def _envoltura(html, campo):
    """La etiqueta de apertura del recuadro que se oculta y el texto de la etiqueta del campo."""
    i = html.index(f'name="{campo}"')
    j = html.rindex("<div", 0, i)
    return html[j:html.index(">", j) + 1], html[j:i]


@pytest.mark.parametrize("programa, control, valor, campo", CONDICIONALES)
def test_hu_1_1_el_campo_condicional_solo_aparece_cuando_aplica(client, usuarios, programa, control, valor, campo):
    div, _ = _envoltura(_html(client, usuarios, programa), campo)
    assert "data-ocultar-dependiente" in div and re.search(r"\shidden\b", div), div
    div, etiqueta = _envoltura(_html(client, usuarios, programa, **{control: valor}), campo)
    assert not re.search(r"\shidden\b", div) and "*" in etiqueta, (div, etiqueta)


@pytest.mark.parametrize("programa, control, valor, campo", CONDICIONALES)
def test_hu_1_1_el_servidor_exige_el_campo_donde_aplica_y_lo_ignora_donde_no(guia, programa, control, valor, campo):  # noqa: F811
    exp, envio = guia(programa)
    total = Expediente.objects.count()
    if programa == "PEG":  # otra persona Guardabosque no hace falta: el error se revisa antes de crear nada
        Expediente.objects.filter(pk=exp.pk).delete()
        total = 0
    r = envio.repetir(ajax=True, nombre_predio="Predio con condicional", **{control: valor, campo: ""})
    assert r.status_code == 422, r.json()
    assert Expediente.objects.count() == total
    r = envio.repetir(ajax=True, nombre_predio="Predio sin condicional", coincidencia_motivo="Otro predio",
                      **{campo: "9876"})
    assert r.status_code == 200, r.json()
    assert "9876" not in str(Expediente.objects.get(folio=r.json()["folio"]).datos_solicitud)


def test_hu_1_1_psahem_el_asesor_externo_acredita_rfn_o_conafor(guia):  # noqa: F811
    """PSAHEM 7.1.2: basta uno de los dos. Sin asesor externo, lo que llegue no se guarda."""
    _, envio = guia("PSA")
    asesor = {"din_asesoria_tecnica": "externo", "din_psf_nombre": "Ing. Laura Ríos Peña",
              "nombre_predio": "Predio con asesor", "coincidencia_motivo": "Otro predio"}
    r = envio.repetir(ajax=True, **asesor)
    assert r.status_code == 422 and "Registro Forestal Nacional (RFN)» o «Inscripción como asesor" in str(r.json())
    r = envio.repetir(ajax=True, **asesor, din_psf_registro_conafor="CONAFOR-SA-1234")
    assert r.status_code == 200, r.json()
    extra = Expediente.objects.get(folio=r.json()["folio"]).datos_solicitud["programa_extra"]
    assert extra["psf_registro_conafor"] == "CONAFOR-SA-1234" and extra["asesoria_tecnica"] == "externo"


@pytest.mark.parametrize("programa, campo", [("MFS", "fsc_entidad_certificadora"), ("PEG", "consejo_vigilancia_presidente"),
                                            ("CC", "registro_plantacion_folio")])
def test_hu_1_1_los_campos_sin_uso_ni_fundamento_ya_no_se_piden(client, usuarios, programa, campo):
    """Ningún numeral ni formato oficial los pide y ningún proceso los lee. Si llegan en el envío, no se guardan."""
    ej = Ejercicio.objects.get(programa__clave=programa, anio=2026)
    for modalidad in ej.modalidades.filter(vigente=True, seleccionable=True):
        assert campo not in _html(client, usuarios, programa, modalidad=modalidad.pk)
        datos = formularios_dinamicos.extraer_datos_post({f"din_{campo}": "dato alterado"}, ej, modalidad=modalidad)
        assert "dato alterado" not in str(datos)


def test_hu_1_1_un_expediente_anterior_conserva_el_dato_que_ya_no_se_pide(guia):  # noqa: F811
    exp, envio = guia("PEG")
    exp.datos_solicitud["predio_extra"]["consejo_vigilancia_presidente"] = "Ofelia Ramos Cruz"
    exp.save()
    from django.test import Client

    from nucleo.models import Usuario

    c = Client()
    c.force_login(Usuario.objects.get(username=envio.usuario))
    html = c.get(f"/recepcion/expediente/{exp.folio}/?pestana=solicitud", HTTP_HOST="localhost").content.decode()
    assert "Ofelia Ramos Cruz" in html
