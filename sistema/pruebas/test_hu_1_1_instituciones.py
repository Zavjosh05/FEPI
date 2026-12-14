"""HU-1.1 y HU-8.1 · U08 (RU-01, A4): instituciones, organizaciones y dependencias entregan el expediente completo."""
import uuid

import pytest

from nucleo.models import Ejercicio, Expediente
from recepcion import servicios
from recepcion.models import EstadoRevision

from .test_hu_1_1_duplicados import guia  # noqa: F401

pytestmark = pytest.mark.django_db
INST, DEP = "institucion_educativa_o_osc", "dependencia_publica"
# (convenio de la institución, representación de la dependencia, lo que no se pide a una dependencia propietaria)
PERFIL = {"CC": ("CC-REQ-22", "CC-REQ-27", {"CC-REQ-04", "CC-REQ-11", "CC-REQ-12", "CC-REQ-17", "CC-REQ-18"}),
          "PSA": ("PSA-REQ-18", "PSA-REQ-20", {"PSA-REQ-04", "PSA-REQ-11", "PSA-REQ-15", "PSA-REQ-16"})}


def _ej(programa):
    return Ejercicio.objects.get(programa__clave=programa, anio=2026)


def _claves(ej, tipo, modalidad):
    return {r.clave for r in servicios.requisitos_aplicables(ej, ej.tipos_persona.get(clave=tipo), modalidad)}


def test_hu_1_1_los_92_cruces_piden_un_expediente_completo(catalogos):
    from nucleo import reglas

    cruces = 0
    for programa in ("CC", "PSA", "MFS", "PS", "RHF", "PEG"):
        ej = _ej(programa)
        for tipo in reglas.tipos_persona_seleccionables(ej):
            for modalidad in ej.modalidades.filter(vigente=True, seleccionable=True):
                cruces += 1
                assert len(_claves(ej, tipo.clave, modalidad)) >= 10, (programa, tipo.clave, modalidad.clave)
    assert cruces == 92


@pytest.mark.parametrize("programa", ["CC", "PSA"])
def test_hu_1_1_el_perfil_institucional_parte_del_de_persona_juridica(catalogos, programa):
    convenio, representacion, fuera = PERFIL[programa]
    ej = _ej(programa)
    for modalidad in ej.modalidades.filter(vigente=True, seleccionable=True):
        juridica = _claves(ej, "juridica_colectiva", modalidad)
        assert convenio not in juridica and representacion not in juridica
        assert _claves(ej, INST, modalidad) == juridica | {convenio}
        assert _claves(ej, DEP, modalidad) == (juridica - fuera) | {representacion}
    texto = ej.requisitos.get(clave=representacion).texto
    assert "fundamento de sus facultades" in texto and "poder suficiente" in texto


@pytest.mark.parametrize("programa", ["CC", "PSA"])
def test_hu_8_1_la_ficha_muestra_los_documentos_de_cada_institucion(catalogos, client, programa):
    html = client.get(f"/convocatorias/{programa.lower()}/?perfil={DEP}").content.decode()
    assert f'value="{DEP}" selected' in html and f'value="{INST}"' in html
    assert "nombramiento vigente de quien firma" in html
    assert "La dependencia acredita a quien firma" in html  # el acta constitutiva no es de este perfil
    html = client.get(f"/convocatorias/{programa.lower()}/?perfil={INST}").content.decode()
    assert "administra directamente el terreno, o convenio" in html and "acta constitutiva, estatutos" in html
    # Un programa cuyas reglas no los prevén no ofrece esos perfiles.
    html = client.get(f"/convocatorias/ps/?perfil={DEP}").content.decode()
    assert f'value="{DEP}"' not in html and 'value="fisica" selected' in html


@pytest.mark.parametrize("tipo", [INST, DEP])
@pytest.mark.parametrize("programa", ["CC", "PSA"])
def test_hu_1_1_registro_de_una_institucion_queda_listo_para_la_direccion(guia, programa, tipo):  # noqa: F811
    _, envio = guia(programa)
    ej = _ej(programa)
    convenio, representacion, _ = PERFIL[programa]
    propios = {INST: ([convenio] if programa == "CC" else []) + [{"CC": "CC-REQ-18", "PSA": "PSA-REQ-16"}[programa]],
               DEP: [representacion]}[tipo]
    if programa == "PSA":  # su guía es de un núcleo agrario, que acredita la propiedad con otro documento
        propios.append("PSA-REQ-10")
    curp = envio.datos.get("curp") or envio.datos["com_presidente_curp"]
    nuevo = dict(
        clave_envio=str(uuid.uuid4()), tipo_persona=ej.tipos_persona.get(clave=tipo).pk, curp="", rfc="",
        solicitante_nombre="Institución de Prueba", calidad_juridica="otro", calidad_juridica_otro="Titular",
        representante=envio.datos["solicitante_nombre"], representante_curp=curp,
        nombre_predio="Parque de Prueba", coincidencia_motivo="Otra persona y otro predio")
    r = envio.repetir(ajax=True, **nuevo)
    faltan = set(r.json().get("field_errors", {}))
    assert r.status_code == 422 and faltan == {f"doc_archivo_{c}" for c in propios}, r.json()
    r = envio.repetir(ajax=True, con_archivo=[f"doc_archivo_{c}" for c in propios], **nuevo)
    assert r.status_code == 200, r.json()
    exp = Expediente.objects.get(folio=r.json()["folio"])
    assert exp.acuses.filter(tipo="recepcion").exists()
    entregados = set(exp.revisiones.filter(estado=EstadoRevision.ENTREGADO).values_list("requisito__clave", flat=True))
    assert set(propios) <= entregados
    # Solo queda la visita de campo, que es igual para todos los perfiles.
    pendientes = servicios.problemas_para_enviar(exp)
    assert len(pendientes) == 1 and "visita técnica" in pendientes[0]
    evaluadas = servicios.evaluar_para_validacion(exp)
    assert sorted(e.revision.pk for e in evaluadas) == sorted(exp.revisiones.values_list("pk", flat=True))
    assert all(e.valida for e in evaluadas)


def test_hu_1_1_sin_requisitos_configurados_no_se_emite_acuse(guia):  # noqa: F811
    exp, envio = guia("CC")
    exp.ejercicio.requisitos.update(vigente=False)
    total = Expediente.objects.count()
    r = envio.repetir(ajax=True, clave_envio=str(uuid.uuid4()), coincidencia_motivo="Otra")
    assert r.status_code == 422 and "no tiene documentos configurados" in str(r.json()["field_errors"]["tipo_persona"])
    assert Expediente.objects.count() == total
