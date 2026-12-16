"""W-77 · Parte 1: cada script de prueba (``.bat``) deja completo lo de su etapa y nada de las siguientes (etapas 01 a 07).

Los diez casos de cada programa (``nucleo/casos_inicio``) se cargan con ``cargar_inicio`` y suben con ``avanzar`` etapa por
etapa, de la carga a la notificación del resultado. Después de cada etapa se revisa, caso por caso, lo que debe existir
(visita, validación, dictámenes llenos, resolución del Comité, publicación y notificación con su fecha) y que no exista nada
de las etapas posteriores (validación antes de tiempo, dictámenes, Comité, publicación, contrato, planta, pagos,
comprobaciones ni verificación). También se revisa que la notificación no se pueda saltar: el reenvío tras un aviso de
faltantes exige la notificación, y las pantallas no registran una notificación sin su fecha y hora.
"""
from datetime import timedelta

import pytest
from django.apps import apps
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from nucleo import escenario
from nucleo.casos_inicio import PROGRAMAS, casos

pytestmark = pytest.mark.django_db

CON_CASOS = [c for c in PROGRAMAS if casos(c)]
# Etapas 01 a 07 y lo que cada una agrega; después, lo que corresponde a etapas posteriores (Parte 2).
ETAPAS = ("cargar", "visita", "validada", "dictaminada", "comite", "publicada", "notificada")
DE_LA_ETAPA = {
    "visita": ("recepcion.VisitaCampo",),
    "validada": ("recepcion.Validacion",),
    "dictaminada": ("dictamen.DictamenTecnico", "dictamen.DictamenJuridico"),
    "comite": ("dictamen.ResolucionSesion",),
    "publicada": ("contrato.ResultadoPublicado",),
    "contrato": ("contrato.Contrato", "contrato.ValePlanta", "pagos.SolicitudPago", "ejecucion.Comprobacion",
                 "ejecucion.Verificacion"),
}
ORDEN = ("visita", "validada", "dictaminada", "comite", "publicada", "notificada", "contrato")


@pytest.fixture
def sistema_de_prueba(catalogos, settings):
    settings.SESION_INMEDIATA_DEMO = True
    settings.PILOTO_SIN_FECHAS = True


def _hay(modelo, exp):
    return apps.get_model(modelo).objects.filter(expediente=exp).exists()


def _posteriores(etapa):
    """Modelos de las etapas que vienen después de ``etapa``."""
    desde = 0 if etapa == "cargar" else ORDEN.index(etapa) + 1
    return [m for e in ORDEN[desde:] for m in DE_LA_ETAPA.get(e, ())]


def _resultados(exp):
    return exp.notificaciones.filter(tipo="resultados")


def _revisar(etapa, exp, caso):
    """Lista de problemas del expediente después de ``etapa``: lo que falta de su etapa y lo que se adelantó."""
    from dictamen import tecnico

    problemas = [f"se adelantó {m}" for m in _posteriores(etapa) if _hay(m, exp)]
    llego = ETAPAS.index(etapa)
    if not exp.acuses.filter(tipo="recepcion").exists() or not exp.revisiones.exists():
        problemas.append("sin acuse de recepción o requisitos")
    if llego >= ETAPAS.index("visita") and exp.programa.usa_poligono and not _hay("recepcion.VisitaCampo", exp):
        problemas.append("sin visita de campo")
    if llego >= ETAPAS.index("validada"):
        if not _hay("recepcion.Validacion", exp):
            problemas.append("sin validación")
        for v in exp.validaciones.filter(resultado="faltantes"):
            if v.notificacion_id and not v.notificado_en:
                problemas.append("aviso de faltantes sin notificar")
    if llego >= ETAPAS.index("dictaminada"):
        d = getattr(exp, "dictamen_tecnico", None)
        if d is None or not hasattr(exp, "dictamen_juridico"):
            problemas.append("sin los dos dictámenes")
        else:
            sin = [i["clave"] for i in d.verificacion if not (i.get("respuesta") or "").strip()
                   and (not i.get("informativo") or (i["clave"].startswith("priorizacion-")
                                                     and i.get("clasificacion") != "informativo"))]
            if sin:
                problemas.append(f"dictamen técnico con criterios sin respuesta: {sin}")
            capturables = [i["clave"] for i in tecnico.lista_verificacion(exp.ejercicio, exp.modalidad, expediente=exp)]
            if etapa == "dictaminada" and sorted(capturables) != sorted(i["clave"] for i in d.verificacion):
                problemas.append("la lista guardada no es la del expediente")
    if llego >= ETAPAS.index("comite") and not _hay("dictamen.ResolucionSesion", exp):
        problemas.append("sin resolución del Comité")
    if llego >= ETAPAS.index("publicada") and not (_hay("contrato.ResultadoPublicado", exp) and _resultados(exp).exists()):
        problemas.append("sin publicación o sin aviso de resultados")
    if etapa == "publicada" and _resultados(exp).filter(notificada_en__isnull=False).exists():
        problemas.append("se adelantó la notificación del resultado")
    if etapa == "notificada" and _resultados(exp).filter(notificada_en__isnull=True).exists():
        problemas.append("aviso de resultados sin notificar")
    if caso.faltante and etapa == "validada" and exp.estado.clave != "faltantes":
        problemas.append(f"el caso con faltante debía quedar en «faltantes», está en «{exp.estado.clave}»")
    return problemas


@pytest.mark.parametrize("clave", CON_CASOS)
def test_w77_cada_etapa_deja_lo_suyo_y_nada_de_las_siguientes(sistema_de_prueba, clave):
    assert len(escenario.cargar_inicio([clave])) == 10
    de_caso = {escenario._perfil_de(s): s for s in escenario.casos_inicio(clave)}
    for etapa in ETAPAS:
        if etapa != "cargar":
            avance = escenario.avanzar(etapa, [clave])
            assert avance.problemas == [], f"{clave} · {etapa}: {avance.problemas}"
        hallazgos = {}
        for exp in escenario.expedientes(clave):
            if escenario.es_inicio(exp):
                problemas = _revisar(etapa, exp, de_caso[escenario.perfil(exp)])
                if problemas:
                    hallazgos[exp.folio] = problemas
        assert hallazgos == {}, f"{clave} · después de «{etapa}»"


@pytest.mark.parametrize("hasta", ["dictaminada", "notificada"])
def test_w77_pedir_una_etapa_de_un_jalon_deja_a_los_casos_completos(sistema_de_prueba, hasta):
    """Sin pasar por los scripts intermedios: el caso con faltante entrega otra copia, se valida y se dictamina con los
    demás (antes se quedaba en «faltantes» sin dictámenes)."""
    escenario.cargar_inicio(CON_CASOS)
    avance = escenario.avanzar(hasta, CON_CASOS)
    assert avance.problemas == []
    de_caso = {(c, escenario._perfil_de(s)): s for c in CON_CASOS for s in escenario.casos_inicio(c)}
    hallazgos = {}
    for exp in escenario.expedientes(CON_CASOS):
        if escenario.es_inicio(exp):
            problemas = _revisar(hasta, exp, de_caso[exp.programa.clave, escenario.perfil(exp)])
            if exp.estado.clave != de_caso[exp.programa.clave, escenario.perfil(exp)].estados[hasta]:   # G-44
                problemas.append(f"quedó en «{exp.estado.clave}»")
            if problemas:
                hallazgos[exp.folio] = problemas
    assert hallazgos == {}


def test_w77_el_dictamen_del_escenario_llena_la_priorizacion_y_el_puntaje(sistema_de_prueba):
    """PSAHEM ordena por puntaje (8.1.2): con la priorización respondida el puntaje refleja los criterios, no solo los
    automáticos. En PEG cada criterio se responde con lo que marcó la solicitud."""
    escenario.cargar_inicio(["PSA", "PEG"])
    escenario.avanzar("dictaminada", ["PSA", "PEG"])
    for exp in escenario.expedientes(["PSA", "PEG"]):
        d = exp.dictamen_tecnico
        priorizacion = [i for i in d.verificacion if i["clave"].startswith("priorizacion-")
                        and i.get("clasificacion") != "informativo"]
        assert priorizacion and all(i.get("respuesta") in ("si", "no", "na") for i in priorizacion), exp.folio
        if exp.programa.clave == "PSA":
            assert d.analisis["puntaje"]["total"] > 5, (exp.folio, d.analisis["puntaje"])
    peg = {e.folio: e.dictamen_tecnico.analisis["puntaje"]["total"] for e in escenario.expedientes("PEG")}
    assert len(set(peg.values())) > 1, f"los casos de PEG marcan criterios distintos: {peg}"


# ----------------------------------------------------------------------------- la notificación no se salta
def _caso_con_faltante_sin_notificar(usuarios):
    """Caso con faltante de CC con el aviso emitido por la Dirección y la otra copia ya entregada, sin notificar."""
    from django.core.files.base import ContentFile

    from nucleo.demo import archivo_requisito
    from recepcion import servicios
    from recepcion.models import EstadoRevision

    escenario.cargar_inicio(["CC"])
    escenario.avanzar("visita", ["CC"])
    s = next(c for c in escenario.casos_inicio("CC") if c.faltante)
    exp = escenario._expediente_del_caso("CC", s)
    deleg = usuarios[s.delegacion]
    servicios.enviar_a_direccion(deleg, exp)
    revision = exp.revisiones.get(requisito__clave=s.faltante[0])
    servicios.validar_expediente(usuarios["dir_drff"], escenario._recargar(exp), [revision.pk], "Falta un documento.",
                                 observaciones_requisitos={revision.pk: s.faltante[1]})
    revision.refresh_from_db()
    servicios.revisar_requisito(deleg, revision, EstadoRevision.ENTREGADO,
                                archivo=ContentFile(archivo_requisito(revision).read() + b"\n", name="otra_copia.pdf"))
    return escenario._recargar(exp), deleg


def test_w77_no_se_reenvia_a_la_direccion_sin_notificar_el_aviso_de_faltantes(sistema_de_prueba, usuarios):
    from recepcion import servicios

    exp, deleg = _caso_con_faltante_sin_notificar(usuarios)
    assert exp.estado.clave == "faltantes"
    with pytest.raises(ValidationError, match="notificación del aviso de faltantes"):
        servicios.enviar_a_direccion(deleg, exp)
    cuando = timezone.now() - timedelta(seconds=1)
    servicios.registrar_notificacion(deleg, servicios.aviso_vigente(exp), fecha_hora=max(
        cuando, servicios.aviso_vigente(exp).notificacion.enviada_en))
    servicios.enviar_a_direccion(deleg, escenario._recargar(exp))
    assert escenario._recargar(exp).estado.clave == "enviada_direccion"


def test_w77_la_pantalla_del_aviso_pide_fecha_y_hora_de_la_notificacion(sistema_de_prueba, usuarios, client):
    from recepcion import servicios

    exp, deleg = _caso_con_faltante_sin_notificar(usuarios)
    client.force_login(deleg)
    pestana = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=validacion").content.decode()
    assert 'name="fecha_hora"' in pestana and "required" in pestana
    url = reverse("recepcion:notificar", args=[exp.folio])
    html = client.post(url, {"medio": "personal", "fecha_hora": ""}, follow=True).content.decode()
    assert "Escriba la fecha y la hora en que se notificó" in html
    assert not servicios.aviso_vigente(exp).notificado_en
    enviado = timezone.localtime(servicios.aviso_vigente(exp).notificacion.enviada_en)
    html = client.post(url, {"medio": "telefono", "fecha_hora": enviado.strftime("%Y-%m-%dT%H:%M:%S")},
                       follow=True).content.decode()
    aviso = servicios.aviso_vigente(exp)
    assert "Notificación registrada" in html and aviso.notificado_en and aviso.notificacion.medio == "telefono"
    assert abs(aviso.notificado_en - enviado) < timedelta(seconds=1)


def test_w77_la_entrega_del_resultado_no_se_registra_sin_fecha_salvo_el_correo_que_envia_el_sistema():
    from contrato.formularios.publicacion import EntregaForm

    sin_fecha = EntregaForm({"medio": "personal", "fecha_hora": "", "observaciones": ""})
    assert not sin_fecha.is_valid() and "fecha_hora" in sin_fecha.errors
    assert EntregaForm({"medio": "correo", "fecha_hora": "", "observaciones": ""}).is_valid()
    con_fecha = EntregaForm({"medio": "telefono", "fecha_hora": "2026-12-15T10:30:15", "observaciones": ""})
    assert con_fecha.is_valid(), con_fecha.errors
    assert EntregaForm().fields["fecha_hora"].initial is not None     # la pantalla la trae lista para confirmar
