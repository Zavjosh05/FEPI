"""HU-1.3 y HU-8.6 · U07 (RU-25, P-89, A3): programar la visita cuando la persona no entregó el terreno."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from nucleo.demo import cuadro_en_municipio
from nucleo.models import Ejercicio, Municipio, Tecnico
from recepcion import campo, servicios
from recepcion.models import EstadoVisita

pytestmark = pytest.mark.django_db
# (programa, modalidad, se puede programar sin terreno)
CASOS = [
    ("PS", "plantacion_forestal_comercial", True), ("PS", "mantenimiento_plantaciones", True),
    ("RHF", "rfi_modalidad_dos", True), ("RHF", "bosques_de_agua", True), ("RHF", "preservacion_reforestaciones", True),
    ("CC", "reforestacion", False), ("PSA", "cuenca_alta", False),
    ("MFS", "etf_pmf_maderable_7_95", False), ("MFS", "fsc_certificacion_manejo_grupal", False),
]


def _registrar(usuarios, programa, modalidad, **mas):
    ej = Ejercicio.objects.get(programa__clave=programa, anio=2026)
    base = dict(
        ejercicio=ej, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio=f"Predio {programa} {modalidad}",
        tipo_persona=ej.tipos_persona.get(clave="fisica"), modalidad=ej.modalidades.get(clave=modalidad),
        solicitante_nombre="Luis Vega", solicitante_tipo="fisica", localidad="San Pedro Nexapa",
        superficie_solicitada_ha=Decimal("20"))
    return servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(**{**base, **mas}))


def _tecnico(programa):
    tec = Tecnico.objects.get(clave="TEC-AME-01")
    tec.programas.add(Ejercicio.objects.get(programa__clave=programa, anio=2026).programa)
    return tec


def _terreno(exp):
    return SimpleUploadedFile("terreno.geojson", cuadro_en_municipio(exp.predio.municipio, 20).geojson.encode())


CITA = {"fecha": date(2026, 12, 20), "lugar": "Presidencia municipal"}


@pytest.mark.parametrize("entrada", ["registro", "asignar", "cola"])
@pytest.mark.parametrize("programa, modalidad, procede", CASOS)
def test_hu_1_3_las_tres_entradas_aplican_la_misma_regla(usuarios, programa, modalidad, procede, entrada):
    u, tec = usuarios["del_amecameca"], _tecnico(programa)

    def _programar(exp=None, **mas):
        if entrada == "registro":
            return _registrar(usuarios, programa, modalidad, visita_tecnico=tec, visita_fecha=CITA["fecha"],
                              visita_lugar=CITA["lugar"], **mas).visitas_campo.get()
        if entrada == "asignar":
            return campo.programar_visita(u, exp, tecnico=tec, **CITA)
        return campo.publicar_en_cola(u, exp, **CITA)

    exp = None if entrada == "registro" else _registrar(usuarios, programa, modalidad)
    if procede:
        visita = _programar(exp)
        assert visita.estado == EstadoVisita.ASIGNADA and visita.documento_terreno is None
        assert visita.expediente.estado.clave == "visita_programada"
        return
    with pytest.raises(ValidationError, match="polígono"):
        _programar(exp)
    if exp is not None:  # un folio ya creado se recupera subiendo el archivo en «Ubicación»
        servicios.subir_terreno_declarado(u, exp, _terreno(exp))
        assert _programar(exp).documento_terreno is not None


def test_hu_1_3_sin_localidad_se_piden_referencias(usuarios):
    exp = _registrar(usuarios, "PS", "plantacion_forestal_comercial", localidad="")
    with pytest.raises(ValidationError, match="croquis con referencias"):
        campo.publicar_en_cola(usuarios["del_amecameca"], exp, **CITA)


def test_hu_1_3_la_delegacion_sube_el_terreno_faltante_desde_ubicacion(client, usuarios):
    exp = _registrar(usuarios, "PS", "plantacion_forestal_comercial")
    visita = campo.programar_visita(usuarios["del_amecameca"], exp, tecnico=_tecnico("PS"), **CITA)
    url = reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=ubicacion"
    client.force_login(usuarios["del_amecameca"])
    html = client.get(url).content.decode()
    assert 'data-prueba="form-subir-terreno"' in html and "San Pedro Nexapa" in html
    r = client.post(reverse("recepcion:subir_terreno", args=[exp.folio]), {"archivo": _terreno(exp)}, follow=True)
    html = r.content.decode()
    assert "Cargado en Documentos" in html and 'data-prueba="form-subir-terreno"' not in html
    # La visita ya programada lo recibe; no se vuelve polígono oficial (D-72, D-145).
    visita.refresh_from_db()
    assert visita.documento_terreno is not None and servicios.poligono_vigente(exp) is None
    evento = exp.eventos.get(tipo="terreno_declarado")
    assert evento.usuario == usuarios["del_amecameca"] and evento.fecha_hora <= timezone.now() + timedelta(seconds=1)
    assert visita.history.first().documento_terreno_id and visita.history.last().documento_terreno_id is None


def test_hu_1_3_solo_la_delegacion_del_expediente_ve_la_carga(client, usuarios):
    exp = _registrar(usuarios, "PS", "plantacion_forestal_comercial")
    client.force_login(usuarios["dir_drff"])
    r = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=ubicacion")
    assert 'data-prueba="form-subir-terreno"' not in r.content.decode()
    client.force_login(usuarios["del_toluca"])
    assert client.post(reverse("recepcion:subir_terreno", args=[exp.folio]), {"archivo": _terreno(exp)}).status_code == 404
