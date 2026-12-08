"""Pruebas del Paso 17 (Punto 16): flujo registro -> acuse con cita de visita -> visita -> constancia de visita (PEG sin visita)."""
from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from nucleo.demo import completar_requisitos, cuadro_en_municipio
from nucleo.models import Ejercicio, Municipio, Tecnico, TipoTecnico
from recepcion import servicios
from recepcion.models import EstadoVisita, ResultadoVisita

pytestmark = pytest.mark.django_db


def test_hu_1_3_flujo_registro_acuse_visita_constancia(catalogos, usuarios, cc):
    """Flujo completo: registro con cita -> estado visita_programada + acuse con cita ->
    visita verificada -> Constancia de visita técnica PDF + estado visita_realizada -> envío a Dirección."""
    del_u = usuarios["del_amecameca"]
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.filter(vigente=True, seleccionable=True).first()
    tec = Tecnico.objects.filter(activo=True, tipo=TipoTecnico.DELEGACION, delegacion=del_u.unidad, programas=cc.programa).first()
    assert tec is not None

    exp = servicios.registrar_solicitud(
        del_u,
        servicios.DatosSolicitud(
            ejercicio=cc,
            municipio=mun,
            nombre_predio="Predio Cita Visita",
            tipo_persona=tp,
            modalidad=mod,
            solicitante_nombre="Elena Torres",
            solicitante_tipo="fisica",
            localidad="Amecameca",
            superficie_solicitada_ha=Decimal("8.0000"),
            visita_tecnico=tec,
            visita_fecha=date(2026, 3, 20),
            visita_lugar="Cabecera municipal Amecameca",
        ),
    )
    assert exp.estado.clave == "visita_programada"
    acuse_rec = exp.acuses.get(tipo="recepcion")
    assert any(
        "Cita de visita técnica" in str(r) and tec.nombre in str(r) and "Cabecera municipal Amecameca" in str(r)
        for r in (acuse_rec.contenido or {}).get("renglones", [])
    )
    visita = exp.visitas_campo.first()
    assert visita is not None and visita.estado == EstadoVisita.ASIGNADA

    # Completar requisitos SIN crear una segunda visita
    completar_requisitos(del_u, exp, con_visita=False)
    # Todavía sin constancia verificada: no puede enviarse
    assert any("Constancia de visita" in p for p in servicios.problemas_para_enviar(exp))

    # Realizar la visita verificada -> emite Constancia de visita técnica PDF y pasa a visita_realizada
    geom = cuadro_en_municipio(mun, 8)
    servicios.registrar_resultado_visita(
        del_u, visita, date(2026, 3, 20), ResultadoVisita.COINCIDE,
        geom=geom, origen="geojson", observaciones="Linderos verificados en sitio.",
    )
    exp.refresh_from_db()
    assert exp.estado.clave == "visita_realizada"
    assert exp.acuses.filter(tipo="constancia_visita").exists()
    assert servicios.problemas_para_enviar(exp) == []

    # Ahora sí envía a la Dirección
    acuse_env = servicios.enviar_a_direccion(del_u, exp)
    exp.refresh_from_db()
    assert exp.estado.clave == "enviada_direccion"
    assert acuse_env is not None


def test_hu_1_3_acuse_sin_tecnico_sale_fecha_por_confirmar(catalogos, usuarios, cc):
    """Si no se asigna técnico al registrar, el acuse sale con «Fecha por confirmar» y queda en cola."""
    del_u = usuarios["del_amecameca"]
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.filter(vigente=True, seleccionable=True).first()
    exp = servicios.registrar_solicitud(
        del_u,
        servicios.DatosSolicitud(
            ejercicio=cc, municipio=mun, nombre_predio="Predio Cola",
            tipo_persona=tp, modalidad=mod, solicitante_nombre="Luis Vega",
            solicitante_tipo="fisica", localidad="Amecameca", superficie_solicitada_ha=Decimal("5.0000"),
        ),
    )
    assert exp.estado.clave == "recibida"
    acuse_rec = exp.acuses.get(tipo="recepcion")
    assert any(
        "Cita de visita técnica" in str(r) and "Fecha por confirmar" in str(r)
        for r in (acuse_rec.contenido or {}).get("renglones", [])
    )


def test_hu_1_2_no_envia_sin_constancia(nueva_solicitud, usuarios):
    """Con exigir_visita_verificada='antes_de_enviar', la Delegación no puede enviar sin constancia de visita."""
    exp = nueva_solicitud()
    del_u = usuarios["del_amecameca"]
    completar_requisitos(del_u, exp, con_visita=False)
    with pytest.raises(ValidationError) as exc:
        servicios.enviar_a_direccion(del_u, exp)
    assert "Constancia de visita" in " ".join(exc.value.messages)


def test_hu_1_3_peg_omite_visita_y_envia_directo(catalogos, usuarios):
    """PEG no usa polígono ni visita técnica: su acuse no pide cita y envía directo a la Dirección."""
    del_u = usuarios["del_amecameca"]
    ej_peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = ej_peg.tipos_persona.get(clave="nucleo_agrario")
    exp = servicios.registrar_solicitud(
        del_u,
        servicios.DatosSolicitud(
            ejercicio=ej_peg, municipio=mun, nombre_predio="Ejido San Juan",
            tipo_persona=tp, solicitante_nombre="Ejido San Juan",
            solicitante_tipo="nucleo_agrario", localidad="Amecameca",
            beneficiaria_nombre="Pedro Guardabosque",
        ),
    )
    acuse_rec = exp.acuses.get(tipo="recepcion")
    assert not any("Cita de visita" in str(r) for r in (acuse_rec.contenido or {}).get("renglones", []))
    completar_requisitos(del_u, exp, con_visita=False)
    assert servicios.problemas_para_enviar(exp) == []
    servicios.enviar_a_direccion(del_u, exp)
    exp.refresh_from_db()
    assert exp.estado.clave == "enviada_direccion"
