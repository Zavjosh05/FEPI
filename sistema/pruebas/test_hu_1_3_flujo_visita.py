"""Pruebas del Paso 17 (Punto 16): flujo registro -> acuse con cita de visita -> visita -> constancia de visita (PEG sin visita)."""
from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from nucleo.demo import completar_requisitos, cuadro_en_municipio
from nucleo.models import Ejercicio, Municipio, Tecnico, TipoTecnico
from recepcion import servicios
from .ayudantes_campo import respuestas_campo
from recepcion.models import EstadoVisita, ResultadoVisita

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("recepcion_en_marzo")]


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
            poligono_predio_archivo=SimpleUploadedFile(
                "predio.geojson", cuadro_en_municipio(mun, 8).geojson.encode()),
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


def _primera_visita_cerrada_en_campo(nueva_solicitud, usuarios):
    """Expediente con polígono vigente levantado en /campo/ y una segunda visita asignada para corregirlo."""
    import json

    from recepcion import campo as srv_campo

    exp = nueva_solicitud(nombre="Predio Corrección Campo")
    tec_u = usuarios["tec_amecameca"]
    tec = Tecnico.objects.get(usuario=tec_u)
    tec.programas.add(exp.programa)
    del_u = usuarios["del_amecameca"]
    v1 = servicios.asignar_tecnico(del_u, exp, tec, date(2026, 3, 20), "Cabecera", permitir_sin_terreno=True)
    geom = cuadro_en_municipio(exp.predio.municipio, 6)
    vertices = [{"lat": y, "lon": x} for x, y in list(geom[0].coords[0])[:-1]]
    srv_campo.cerrar_visita_campo(tec_u, v1, fecha_realizada=date(2026, 3, 20), vertices_json=json.dumps(vertices))
    assert servicios.poligono_vigente(exp) is not None
    v2 = servicios.asignar_tecnico(del_u, exp, tec, date(2026, 3, 27), "Cabecera", permitir_sin_terreno=True)
    geom2 = cuadro_en_municipio(exp.predio.municipio, 7)
    vertices2 = [{"lat": y, "lon": x} for x, y in list(geom2[0].coords[0])[:-1]]
    return exp, v2, tec_u, json.dumps(vertices2)


def test_hu_1_3_correccion_desde_campo_exige_motivo_junto_al_campo(client, nueva_solicitud, usuarios):
    """B-02 · Segunda visita sobre un expediente con polígono: sin motivo, el error sale junto al campo."""
    from django.urls import reverse

    from recepcion import campo as srv_campo

    exp, v2, tec_u, vertices2 = _primera_visita_cerrada_en_campo(nueva_solicitud, usuarios)
    with pytest.raises(ValidationError) as err:
        srv_campo.cerrar_visita_campo(tec_u, v2, fecha_realizada=date(2026, 3, 27), vertices_json=vertices2)
    assert "motivo_correccion_tipo" in err.value.message_dict

    client.force_login(tec_u)
    html = client.get(reverse("nucleo:campo_visita", args=[v2.pk])).content.decode()
    assert 'data-prueba="motivo-correccion"' in html and "Cambio de lindero" in html
    resp = client.post(reverse("nucleo:campo_visita", args=[v2.pk]), {
        "vertices_json": vertices2, "fecha_realizada": "2026-03-27", "resultado": ResultadoVisita.COINCIDE, **respuestas_campo(exp),
        "motivo_correccion_tipo": "otro", "motivo_correccion": "",
    })
    html = resp.content.decode()
    assert resp.status_code == 200
    pos_campo = html.index('id="id_motivo_correccion"')
    pos_error = html.index('data-prueba="error-motivo-correccion"')
    assert 0 < pos_error - pos_campo < 1200, "el error debe ir junto al campo, no al final"
    assert "Especifique el motivo de la corrección." in html
    v2.refresh_from_db()
    assert v2.estado == EstadoVisita.ASIGNADA


def test_hu_1_3_correccion_desde_campo_se_cierra_con_su_motivo(nueva_solicitud, usuarios):
    """B-02 · Con motivo, el polígono nuevo sustituye al vigente con ese motivo y la constancia lo anota."""
    from recepcion import campo as srv_campo

    exp, v2, tec_u, vertices2 = _primera_visita_cerrada_en_campo(nueva_solicitud, usuarios)
    res = srv_campo.cerrar_visita_campo(
        tec_u, v2, fecha_realizada=date(2026, 3, 27), vertices_json=vertices2,
        motivo_correccion_tipo="cambio_lindero", motivo_correccion="Se recorrió el lindero oriente.",
    )
    vigente = servicios.poligono_vigente(exp)
    assert vigente.pk == res["visita"].poligono_id
    assert vigente.motivo_cambio == "Cambio de lindero: Se recorrió el lindero oriente."
    assert exp.poligonos.count() == 2
    renglones = [list(r) for r in res["constancia"].contenido["renglones"]]
    assert ["Corrección del polígono", "Cambio de lindero: Se recorrió el lindero oriente."] in renglones
    v2.refresh_from_db()
    assert v2.motivo_correccion_tipo == "cambio_lindero"
    assert v2.constancia_id == res["constancia"].pk


def test_hu_1_3_motivo_precargado_desde_la_solicitud_de_correccion(nueva_solicitud, usuarios):
    """B-02 · Si la corrección la pidió la Delegación o la Dirección, el motivo llega precargado en la visita."""
    from recepcion import campo as srv_campo

    exp, v2, tec_u, vertices2 = _primera_visita_cerrada_en_campo(nueva_solicitud, usuarios)
    v2.motivo_correccion_tipo = "peticion_direccion"
    v2.motivo_correccion = "La Dirección pidió excluir el camino."
    v2.save()
    srv_campo.cerrar_visita_campo(tec_u, v2, fecha_realizada=date(2026, 3, 27), vertices_json=vertices2)
    assert servicios.poligono_vigente(exp).motivo_cambio == "Petición de la Dirección: La Dirección pidió excluir el camino."
