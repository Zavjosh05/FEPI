"""HU-2.3 · El cupo del núcleo es independiente de la inscripción de cada Guardabosque."""
from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError

from dictamen import aprobacion, juridico, seleccion_peg, sesiones, tecnico
from dictamen.models import ResultadoListado, TipoSesion
from .fixtures_m2 import documento_sesion, fecha_sesion, peg, propiedad_en_regla, registrar_peg

pytestmark = pytest.mark.django_db


def test_hu_2_3_nucleo_propuesta_ajuste_acta_y_sustitucion(usuarios, peg):
    comite = usuarios["comite"]
    uno = registrar_peg(usuarios, peg)
    dos = registrar_peg(usuarios, peg, nombre="Otro paraje", solicitante="Ejido de San Juan",
                        beneficiaria="Juana Colín Esquivel", beneficiaria_curp="COEJ850315MMCLSN02")
    for exp, clave in [(uno, "15-01"), (dos, "15 01")]:
        exp.datos_solicitud = {"predio_extra": {"peg_clave_ran": clave}}
        exp.save(update_fields=["datos_solicitud"])
        tecnico.dictaminar(usuarios["dir_dpf"], exp, "factible", "Revisión completa.")
        juridico.dictaminar(usuarios["juridica"], exp, "procedente", "Cumple.", propiedad=propiedad_en_regla(exp))
    fecha = fecha_sesion(10)
    sesion = sesiones.crear_sesion(comite, peg, TipoSesion.APROBACION, fecha, "Sala", "Aprobación del padrón")
    sesiones.agregar_documento(comite, sesion, documento_sesion("lista.pdf"), "Listado")
    sesiones.enviar_convocatoria(comite, sesion, momento=fecha - timedelta(days=21))
    filas = aprobacion.proponer_listados(comite, sesion)
    titular = filas.get(resultado=ResultadoListado.BENEFICIARIA)
    espera = filas.get(resultado=ResultadoListado.LISTA_ESPERA)
    assert "núcleo agrario" in str(espera.criterios)
    with pytest.raises(ValidationError, match="núcleo agrario"):
        aprobacion.ajustar(comite, espera, ResultadoListado.BENEFICIARIA, 2, "Revisión de la sesión")
    # Una propuesta previa sin el control tampoco puede convertirse en acta.
    filas.filter(pk=espera.pk).update(resultado=ResultadoListado.BENEFICIARIA, orden=2)
    argumentos = dict(momento=fecha, quorum_verificado=True, asistentes="Presidencia y vocales", votacion="Unanimidad")
    with pytest.raises(ValidationError, match="núcleo agrario"):
        aprobacion.registrar_acta(comite, sesion, True, **argumentos)
    filas.filter(pk=espera.pk).update(resultado=ResultadoListado.LISTA_ESPERA, orden=1)
    aprobacion.registrar_acta(comite, sesion, True, **argumentos)
    lista = [{"expediente": espera.expediente}]
    assert not seleccion_peg.candidatos_de_espera(peg, lista)
    assert seleccion_peg.candidatos_de_espera(peg, lista, [titular.expediente]) == lista


def test_hu_2_3_nucleo_sin_clave_y_homonimos(usuarios, peg):
    exp = registrar_peg(usuarios, peg)
    reservados = seleccion_peg.Nucleos()
    assert reservados.reservar(exp)
    exp.solicitante.nombre = "EJIDO San Juán."
    assert not reservados.reservar(exp)
    distintos = seleccion_peg.Nucleos()
    exp.solicitante.rfc = ""
    for clave in ("1501", "1502"):
        exp.datos_solicitud = {"predio_extra": {"peg_clave_ran": clave}}
        assert distintos.reservar(exp)
