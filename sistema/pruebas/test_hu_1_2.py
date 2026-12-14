"""HU-1.2 · Revisión del expediente."""
import re

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from nucleo.demo import completar_requisitos
from recepcion import servicios
from recepcion.models import EstadoRevision

from .conftest import historia

pytestmark = pytest.mark.django_db


def _claves(exp):
    return set(exp.revisiones.values_list("requisito__clave", flat=True))


def _generados(exp):
    from convocatorias.documentos_formato import claves_generadas_sistema

    return claves_generadas_sistema(exp.programa.clave) & _claves(exp)


def test_hu_1_2_criterios_del_modelo(modelo):
    criterios = historia(modelo, "HU-1.2")["criterios"]
    assert len(criterios) == 3 and "trazabilidad" in criterios[2]


def test_hu_1_2_requisitos_segun_programa_tipo_de_persona_y_modalidad(nueva_solicitud, cc):
    """Criterio 1 (parte 1): la lista de requisitos sale de las reglas para el tipo de persona y la modalidad."""
    fisica = nueva_solicitud(tipo="fisica", modalidad="reforestacion")
    nucleo = nueva_solicitud(tipo="nucleo_agrario", modalidad="plantacion_maderable", nombre="Ejido")
    esperados_fisica = {r.clave for r in cc.requisitos.all()
                        if (not r.tipos_persona.exists() or r.tipos_persona.filter(clave="fisica").exists())
                        and (not r.modalidades.exists() or r.modalidades.filter(clave="reforestacion").exists())}
    assert _claves(fisica) == esperados_fisica
    assert "CC-REQ-09" in _claves(nucleo) and "CC-REQ-09" not in _claves(fisica)      # carpeta básica: núcleo agrario
    assert "CC-REQ-19" in _claves(nucleo) and "CC-REQ-19" not in _claves(fisica)      # registro de plantación: modalidad
    assert "CC-REQ-10" in _claves(fisica) and "CC-REQ-10" not in _claves(nucleo)


def test_hu_1_2_cada_requisito_queda_entregado_o_faltante(nueva_solicitud, usuarios, pdf):
    """Criterio 1: cada requisito está revisado como entregado (con su archivo digitalizado), faltante o, si es condicional, no aplica."""
    exp = nueva_solicitud()
    # U09: los documentos que genera el sistema (Solicitud Única, FO-PB-502, declaratoria) ya quedan entregados.
    generados = _generados(exp)
    assert exp.revisiones.exclude(requisito__clave__in=generados).exclude(estado=EstadoRevision.PENDIENTE).count() == 0
    completar_requisitos(usuarios["del_amecameca"], exp, faltar=("CC-REQ-08",))
    estados = dict(exp.revisiones.values_list("requisito__clave", "estado"))
    assert EstadoRevision.PENDIENTE not in estados.values()
    assert estados["CC-REQ-08"] == EstadoRevision.FALTANTE
    entregados = exp.revisiones.filter(estado=EstadoRevision.ENTREGADO, requisito__requiere_documento=True)
    assert entregados.exists() and all(r.documento and r.documento.archivo for r in entregados)
    assert exp.eventos.filter(tipo="revision_requisito").count() == exp.revisiones.count()


def test_hu_1_2_requisito_obligatorio_no_puede_marcarse_no_aplica(nueva_solicitud, usuarios):
    exp = nueva_solicitud()
    curp = exp.revisiones.get(requisito__clave="CC-REQ-08")
    with pytest.raises(ValidationError):
        servicios.revisar_requisito(usuarios["del_amecameca"], curp, EstadoRevision.NO_APLICA)


def test_hu_1_2_entregado_requiere_archivo_digitalizado(nueva_solicitud, usuarios):
    exp = nueva_solicitud()
    r = exp.revisiones.get(requisito__clave="CC-REQ-08")
    with pytest.raises(ValidationError):
        servicios.revisar_requisito(usuarios["del_amecameca"], r, EstadoRevision.ENTREGADO)


def test_hu_1_2_no_se_envia_con_faltantes_ni_sin_revisar(nueva_solicitud, usuarios):
    exp = nueva_solicitud()
    with pytest.raises(ValidationError, match="sin revisar"):
        servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    completar_requisitos(usuarios["del_amecameca"], exp, faltar=("CC-REQ-05",))
    with pytest.raises(ValidationError, match="faltantes"):
        servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    exp.refresh_from_db()
    assert exp.estado.clave == "recibida"


def test_hu_1_2_expediente_digital_en_la_direccion_con_fecha_y_hora(nueva_solicitud, usuarios):
    """Criterio 2: el expediente digital está en la Dirección, con la fecha y la hora del envío."""
    exp = nueva_solicitud()
    completar_requisitos(usuarios["del_amecameca"], exp)
    acuse = servicios.enviar_a_direccion(usuarios["del_amecameca"], exp)
    exp.refresh_from_db()
    assert exp.estado.clave == "enviada_direccion"
    assert exp.estado.tipo_unidad_bandeja == "direccion"
    assert exp.enviado_direccion is not None
    from nucleo.models import bandeja
    assert exp in bandeja(usuarios["dir_drff"]) and exp not in bandeja(usuarios["del_amecameca"])
    assert acuse.tipo == "envio_direccion" and acuse.archivo.open("rb").read(4) == b"%PDF"
    assert dict(acuse.contenido["renglones"])["Fecha y hora del envío"]
    ev = exp.eventos.get(tipo="envio")
    assert ev.acuse == acuse and ev.estado_destino.clave == "enviada_direccion"


def test_hu_1_2_revision_por_htmx_devuelve_la_fila(client, nueva_solicitud, contrasena, pdf):
    exp = nueva_solicitud()
    r = exp.revisiones.get(requisito__clave="CC-REQ-08")
    client.login(username="del_amecameca", password=contrasena)
    resp = client.post(f"/recepcion/expediente/{exp.folio}/requisito/{r.pk}/",
                       {"estado": "entregado", "archivo": pdf("curp.pdf")}, HTTP_HX_REQUEST="true")
    assert resp.status_code == 200 and resp["HX-Trigger"] == "requisitos-actualizados"
    assert f'id="req-{r.pk}"' in resp.content.decode()
    r.refresh_from_db()
    assert r.estado == "entregado" and r.documento is not None


def test_hu_1_2_requisito_que_no_es_documento_se_cumple_sin_archivo(nueva_solicitud, usuarios, cc):
    """Ajuste: los requisitos que son condiciones (datos/sistema.json) no exigen archivo."""
    req = cc.requisitos.get(clave="CC-REQ-01")
    assert req.requiere_documento is False and cc.requisitos.get(clave="CC-REQ-08").requiere_documento
    exp = nueva_solicitud()
    r = exp.revisiones.get(requisito=req)
    servicios.revisar_requisito(usuarios["del_amecameca"], r, EstadoRevision.ENTREGADO)
    r.refresh_from_db()
    assert r.estado == EstadoRevision.ENTREGADO and r.documento is None
    completar_requisitos(usuarios["del_amecameca"], exp)
    assert servicios.problemas_para_enviar(exp) == []
    evaluadas = servicios.evaluar_para_validacion(exp)
    assert r.pk in {e.revision.pk for e in evaluadas}
    assert all(e.valida for e in evaluadas)


def test_hu_1_2_trazabilidad(nueva_solicitud, usuarios, pdf):
    """Criterio 3: cada revisión de requisito y cada cambio quedan en el historial con el usuario y el valor anterior."""
    exp = nueva_solicitud()
    curp = exp.revisiones.get(requisito__clave="CC-REQ-08")
    servicios.revisar_requisito(usuarios["del_amecameca"], curp, EstadoRevision.FALTANTE, observaciones="No la trajo")
    servicios.revisar_requisito(usuarios["del_amecameca"], curp, EstadoRevision.ENTREGADO, archivo=pdf("curp.pdf"))
    estados = list(curp.history.order_by("history_date", "history_id").values_list("estado", "history_user__username"))
    assert estados == [("pendiente", "del_amecameca"), ("faltante", "del_amecameca"), ("entregado", "del_amecameca")]
    from nucleo.trazabilidad import historial_expediente
    cambio = next(f for f in historial_expediente(exp) if f["registro"] == "Revisión de requisito"
                  and any(c["antes"] == "Faltante" and c["despues"] == "Entregado" for c in f["cambios"]))
    assert cambio["usuario"] == usuarios["del_amecameca"]


def test_hu_1_2_sin_comentario_al_aprobar(client, nueva_solicitud, usuarios, contrasena, pdf):
    """Paso 22 (Punto 23): el comentario es obligatorio en faltante/no cumple, se limpia al aprobar y el histórico se conserva."""
    exp = nueva_solicitud()
    curp = exp.revisiones.get(requisito__clave="CC-REQ-08")
    # Faltante sin comentario se rechaza
    with pytest.raises(ValidationError, match="qué falta|no cumple"):
        servicios.revisar_requisito(usuarios["del_amecameca"], curp, EstadoRevision.FALTANTE, observaciones="   ")
    # Faltante con comentario sí se guarda
    servicios.revisar_requisito(usuarios["del_amecameca"], curp, EstadoRevision.FALTANTE, observaciones="Copia ilegible")
    curp.refresh_from_db()
    assert curp.observaciones == "Copia ilegible"
    # Al aprobar (aunque manden texto), el comentario se limpia y el histórico conserva el comentario anterior
    servicios.revisar_requisito(
        usuarios["del_amecameca"], curp, EstadoRevision.ENTREGADO, archivo=pdf("curp.pdf"),
        observaciones="Todo correcto",
    )
    curp.refresh_from_db()
    assert curp.estado == EstadoRevision.ENTREGADO
    assert curp.observaciones == ""
    assert curp.history.filter(estado=EstadoRevision.FALTANTE, observaciones="Copia ilegible").exists()
    # En la plantilla el input de observaciones viene oculto (d-none) en los requisitos pendientes por revisar
    client.login(username="del_amecameca", password=contrasena)
    html_exp = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=requisitos").content.decode()
    assert 'data-comentario-estados="faltante"' in html_exp and 'd-none' in html_exp
    # Un requisito ya entregado con archivo limpia cualquier comentario enviado y no vuelve a pedir archivo (A-09)
    resp = client.post(
        f"/recepcion/expediente/{exp.folio}/requisito/{curp.pk}/",
        {"estado": "entregado", "observaciones": "Nota ignorada"},
        HTTP_HX_REQUEST="true",
    )
    assert resp.status_code == 200
    assert 'type="file"' not in resp.content.decode()
    curp.refresh_from_db()
    assert curp.observaciones == ""


# ----------------------------------------------------------------------------- U09 · RU-02 documentos generados
def _revisar_salvo_generados(usuario, exp):
    """Revisa por pantalla de servicio todo menos los documentos generados y cierra la visita (Paso 17)."""
    from nucleo.demo import archivo_requisito, cuadro_en_municipio, visita_y_poligono

    generados = _generados(exp)
    for r in exp.revisiones.select_related("requisito").exclude(requisito__clave__in=generados):
        if r.requisito.es_condicional:
            servicios.revisar_requisito(usuario, r, EstadoRevision.NO_APLICA)
        elif not r.requisito.requiere_documento:
            servicios.revisar_requisito(usuario, r, EstadoRevision.ENTREGADO)
        else:
            servicios.revisar_requisito(usuario, r, EstadoRevision.ENTREGADO, archivo=archivo_requisito(r))
    visita_y_poligono(usuario, exp, cuadro_en_municipio(exp.predio.municipio, 6.5))
    return generados


def _como_heredado(exp, generados):
    """Estado de los expedientes registrados antes de U09 (y de Los Ocotes en la demostración): las filas generadas
    sin revisar. Se prepara con update(); el registro real lo cubre test_hu_1_2_requisito_generado_no_bloquea_envio."""
    exp.revisiones.filter(requisito__clave__in=generados).update(
        estado=EstadoRevision.PENDIENTE, revisado_por=None, revisado_en=None, observaciones="")


def test_hu_1_2_requisito_generado_no_bloquea_envio(nueva_solicitud, usuarios):
    """U09 (RU-02): una alta nueva deja entregados los documentos que genera el sistema; el expediente sale de la
    Delegación y la Dirección los da por válidos sin pedir archivo."""
    del_ame = usuarios["del_amecameca"]
    exp = nueva_solicitud(nombre="Alta nueva U09")
    generados = _revisar_salvo_generados(del_ame, exp)
    assert generados == {"CC-REQ-02", "CC-REQ-05", "CC-REQ-20"}
    filas = exp.revisiones.filter(requisito__clave__in=generados)
    assert all(r.estado == EstadoRevision.ENTREGADO and r.documento_id is None and r.revisado_por == del_ame
               for r in filas)
    assert servicios.problemas_para_enviar(exp) == []
    servicios.enviar_a_direccion(del_ame, exp)
    evaluacion = {e.revision.requisito.clave: e for e in servicios.evaluar_para_validacion(exp)}
    assert all(evaluacion[c].valida for c in generados)
    servicios.validar_expediente(usuarios["dir_drff"], exp)
    exp.refresh_from_db()
    assert exp.estado.clave == "validada"


def test_hu_1_2_requisito_generado_heredado_se_revisa_y_no_bloquea(client, nueva_solicitud, usuarios, contrasena):
    """U09 (RU-02): en un expediente como Los Ocotes la fila generada «Sin revisar» muestra su estado real, se puede
    ver el PDF que genera el sistema y revisar sin archivo; al revisarla el expediente se puede enviar."""
    del_ame = usuarios["del_amecameca"]
    exp = nueva_solicitud(nombre="Los Ocotes")
    generados = _revisar_salvo_generados(del_ame, exp)
    _como_heredado(exp, generados)
    assert "Requisitos sin revisar: " in " ".join(servicios.problemas_para_enviar(exp))
    pendientes = {e.revision.requisito.clave for e in servicios.evaluar_para_validacion(exp) if not e.valida}
    assert pendientes == generados

    client.login(username="del_amecameca", password=contrasena)
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=requisitos").content.decode()
    for clave in sorted(generados):
        rev = exp.revisiones.get(requisito__clave=clave)
        fila = re.search(r'<tbody id="req-' + str(rev.pk) + r'"[\s\S]*?</tbody>', html).group(0)
        assert "Sin revisar" in fila and 'data-prueba="ver-generado"' in fila
        assert "Revisar</button>" in fila and 'type="file"' not in fila
    # El documento existe: el sistema lo genera a partir del expediente.
    assert client.get(reverse("recepcion:fo_pb_502_pdf", args=[exp.folio])).content.startswith(b"%PDF")
    assert client.get(reverse("recepcion:solicitud_generada_pdf", args=[exp.folio])).content.startswith(b"%PDF")

    for clave in sorted(generados):
        rev = exp.revisiones.get(requisito__clave=clave)
        resp = client.post(f"/recepcion/expediente/{exp.folio}/requisito/{rev.pk}/", {"estado": "entregado"},
                           HTTP_HX_REQUEST="true")
        assert resp.status_code == 200
        rev.refresh_from_db()
        assert rev.estado == EstadoRevision.ENTREGADO and rev.documento_id is None
        fila = resp.content.decode()
        assert "Generado por el sistema" in fila and "Revisar</button>" not in fila
    assert servicios.problemas_para_enviar(exp) == []
    servicios.enviar_a_direccion(del_ame, exp)
    evaluadas = servicios.evaluar_para_validacion(exp)
    assert generados <= {e.revision.requisito.clave for e in evaluadas}
    assert all(e.valida for e in evaluadas)


def test_hu_1_2_regularizacion_de_generados_heredados_es_reversible(nueva_solicitud, usuarios, pdf):
    """U09 (RU-02): la migración de datos pasa a «Entregado» solo las filas generadas sin revisar y sin archivo, deja
    historial y se puede revertir y repetir sin duplicar eventos. No toca faltantes explícitos ni otros requisitos."""
    import importlib

    from django.apps import apps

    mig = importlib.import_module("recepcion.migrations.0011_regularizar_requisitos_generados")
    del_ame = usuarios["del_amecameca"]
    exp = nueva_solicitud(nombre="Heredado U09")
    generados = _generados(exp)
    _como_heredado(exp, generados)
    servicios.revisar_requisito(del_ame, exp.revisiones.get(requisito__clave="CC-REQ-20"), EstadoRevision.FALTANTE,
                                observaciones="No firmó la declaratoria")
    sin_tocar = dict(exp.revisiones.exclude(requisito__clave__in=("CC-REQ-02", "CC-REQ-05"))
                     .values_list("requisito__clave", "estado"))

    def estados():
        return dict(exp.revisiones.values_list("requisito__clave", "estado"))

    def eventos():
        return exp.eventos.filter(tipo="regularizacion_requisito")

    mig.regularizar(apps, None)
    assert estados()["CC-REQ-02"] == estados()["CC-REQ-05"] == EstadoRevision.ENTREGADO
    assert {k: v for k, v in estados().items() if k in sin_tocar} == sin_tocar
    assert eventos().count() == 2
    ev = eventos().get(datos__requisito="CC-REQ-05")
    assert "Sin revisar" in ev.descripcion and "Entregado" in ev.descripcion and ev.fecha_hora

    mig.regularizar(apps, None)
    assert eventos().count() == 2

    mig.revertir(apps, None)
    assert estados()["CC-REQ-02"] == estados()["CC-REQ-05"] == EstadoRevision.PENDIENTE
    assert estados()["CC-REQ-20"] == EstadoRevision.FALTANTE and not eventos().exists()

    mig.regularizar(apps, None)
    assert estados()["CC-REQ-02"] == EstadoRevision.ENTREGADO and eventos().count() == 2
