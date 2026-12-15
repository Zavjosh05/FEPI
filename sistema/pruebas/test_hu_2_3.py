"""HU-2.3 · Sesión de aprobación."""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client
from django.utils import timezone

from dictamen import aprobacion, sesiones
from dictamen.models import ResultadoListado, SesionComite, TipoSesion

from .conftest import historia
from .fixtures_m2 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db


@pytest.fixture
def sesion(cc, usuarios):
    def _crear(dias=6, caracter="ordinaria", documentos=1):
        s = sesiones.crear_sesion(usuarios["comite"], cc, TipoSesion.APROBACION, fecha_sesion(dias), "Sala de juntas",
                                  "Quórum\nListado preliminar\nAprobación de listados\nAutorización de publicación",
                                  caracter=caracter)
        for i in range(documentos):
            sesiones.agregar_documento(usuarios["comite"], s, documento_sesion(f"doc{i}.pdf"), f"Documento {i}")
        return s
    return _crear


def test_hu_2_3_criterios_y_necesidades_vienen_del_modelo(modelo):
    hu = historia(modelo, "HU-2.3")
    assert len(hu["criterios"]) == 4 and "autorización de publicación" in hu["criterios"][1]
    assert "dos vistas separadas" in hu["criterios"][2] and "trazabilidad" in hu["criterios"][3]


def test_hu_2_3_existe_convocatoria_con_orden_del_dia_documentos_y_fecha_hora_de_envio(sesion, usuarios):
    """Criterio 1: existe la convocatoria con orden del día y documentos, y la fecha y la hora de su envío."""
    s = sesion()
    acuse = sesiones.enviar_convocatoria(usuarios["comite"], s)
    s.refresh_from_db()
    assert s.convocatoria_enviada and s.estado == "convocada" and s.acuse_convocatoria == acuse
    assert len(s.puntos) == 4 and s.documentos.count() == 1
    renglones = dict(acuse.contenido["renglones"])
    assert renglones["Fecha y hora del envío"] and "3 días hábiles" in renglones["Anticipación requerida"]
    assert acuse.expediente is None and acuse.archivo.open("rb").read(4) == b"%PDF"
    assert any("CONAFOR" in d["texto"] for d in acuse.contenido["detalle"])   # integrantes de CC.json


def test_hu_2_3_convocatoria_sin_anticipacion_o_sin_documentos_se_rechaza(sesion, usuarios):
    with pytest.raises(ValidationError, match="documentos"):
        sesiones.enviar_convocatoria(usuarios["comite"], sesion(documentos=0))
    tarde = sesion(dias=1)
    with pytest.raises(ValidationError, match="3 días hábiles"):
        sesiones.enviar_convocatoria(usuarios["comite"], tarde)
    extraordinaria = sesion(dias=2, caracter="extraordinaria")   # 24 horas (plazo de los datos)
    assert sesiones.enviar_convocatoria(usuarios["comite"], extraordinaria)


@pytest.mark.pdf_real
def test_hu_2_3_existe_acta_con_listados_aprobados_y_autorizacion_de_publicacion(sesion, dictaminada, usuarios):
    """Criterio 2: existe un acta con los listados aprobados y la autorización de publicación."""
    a = dictaminada(nombre="Predio Reforestado", ha=5)
    b = dictaminada(nombre="Predio Plantación", municipio="Tlalmanalco", modalidad="plantacion_maderable", ha=5)
    c = dictaminada(nombre="Predio Tarde", municipio="Ozumba", ha=5)
    d = dictaminada(nombre="Predio No Procedente", municipio="Ayapango", juridico_resultado="no_procedente")
    s = sesion()
    sesiones.enviar_convocatoria(usuarios["comite"], s)
    aprobacion.proponer_listados(usuarios["comite"], s, Decimal("20500"))   # alcanza para dos de 5 ha a $2,000/ha
    res = {r.expediente_id: r for r in s.resoluciones.all()}
    # Priorización: reforestaciones primero (8.1.2 fr. I), desempate por fecha de registro
    assert (res[a.pk].resultado, res[a.pk].orden) == (ResultadoListado.BENEFICIARIA, 1)
    assert (res[c.pk].resultado, res[c.pk].orden) == (ResultadoListado.BENEFICIARIA, 2)
    assert (res[b.pk].resultado, res[b.pk].orden) == (ResultadoListado.LISTA_ESPERA, 1)
    b.refresh_from_db()
    assert b.estado.clave == "dictaminada"  # la propuesta aún no es un acuerdo
    assert res[d.pk].resultado == ResultadoListado.NO_FACTIBLE
    acta = aprobacion.registrar_acta(
        usuarios["comite"], s, True, "Unanimidad", momento=despues_de(s),
        quorum_verificado=True, asistentes="Presidencia, Secretaría Técnica y Vocales", votacion="Unanimidad",
    )
    s.refresh_from_db()
    assert s.estado == "celebrada" and s.autoriza_publicacion and s.acuse_acta == acta
    assert "Sí" in dict(acta.contenido["renglones"])["Autorización de publicación"]
    assert acta.archivo.open("rb").read(4) == b"%PDF" and len(acta.huella) == 64   # el acta, con el PDF verdadero
    assert any("$10,000.00" in x["texto"] for x in acta.contenido["detalle"])   # monto con separador de miles
    listados = {x["clave"] for x in acta.contenido["detalle"]}
    assert listados == {"Lista de Personas Beneficiarias", "Lista de espera", "Lista de solicitudes No factibles"}
    for exp, estado in [(a, "aprobada"), (c, "aprobada"), (b, "lista_espera"), (d, "no_factible")]:
        exp.refresh_from_db()
        assert exp.estado.clave == estado
    assert b.estado.flujo_alterno == "C" and d.estado.flujo_alterno == "B"


def test_hu_2_3_ajuste_del_orden_deja_constancia(sesion, dictaminada, usuarios):
    a = dictaminada(nombre="Primero", ha=5)
    b = dictaminada(nombre="Segundo", municipio="Tlalmanalco", ha=5)
    s = sesion()
    aprobacion.proponer_listados(usuarios["comite"], s)
    rb = s.resoluciones.get(expediente=b)
    with pytest.raises(ValidationError, match="motivo"):
        aprobacion.ajustar(usuarios["comite"], rb, "beneficiaria", 1, "")
    aprobacion.ajustar(usuarios["comite"], rb, "beneficiaria", 1, "Predio en Área Natural Protegida (8.1.2 fr. V)")
    rb.refresh_from_db()
    ra = s.resoluciones.get(expediente=a)
    assert (rb.orden, ra.orden) == (1, 2) and rb.ajustada and rb.orden_propuesto == 2
    assert rb.history.first().history_change_reason.startswith("Ajuste del Comité")
    assert b.eventos.filter(tipo="ajuste_comite").exists()


def test_hu_2_3_ajustado_solo_en_la_fila_que_el_comite_movio(sesion, dictaminada, usuarios, client, contrasena):
    a = dictaminada(nombre="Primero", ha=5)
    b = dictaminada(nombre="Segundo", municipio="Tlalmanalco", ha=5)
    c = dictaminada(nombre="Tercero", municipio="Ozumba", ha=5)
    s = sesion()
    aprobacion.proponer_listados(usuarios["comite"], s)
    aprobacion.ajustar(usuarios["comite"], s.resoluciones.get(expediente=c), "beneficiaria", 1, "Zona prioritaria")
    por_exp = {r.expediente_id: r for r in s.resoluciones.all()}
    assert [por_exp[x.pk].orden for x in (c, a, b)] == [1, 2, 3]      # a y b solo se recorrieron
    assert por_exp[c.pk].ajustada and por_exp[c.pk].motivo_ajuste == "Zona prioritaria"
    assert not por_exp[a.pk].ajustada and not por_exp[b.pk].ajustada
    assert por_exp[a.pk].motivo_ajuste == "" and por_exp[b.pk].motivo_ajuste == ""
    client.login(username="comite", password=contrasena)
    html = client.get(f"/dictamen/sesiones/{s.pk}/").content.decode()
    assert html.count("ajustado</span>") == 1 and html.count("Constancia:") == 1


def test_hu_2_3_no_factible_no_pasa_a_listados_de_apoyo(sesion, dictaminada, usuarios):
    d = dictaminada(tecnico_resultado="no_factible")
    s = sesion()
    aprobacion.proponer_listados(usuarios["comite"], s)
    with pytest.raises(ValidationError):
        aprobacion.ajustar(usuarios["comite"], s.resoluciones.get(expediente=d), "beneficiaria", 1, "Caso especial")


def test_hu_2_3_el_acta_no_se_registra_antes_de_la_sesion(sesion, dictaminada, usuarios):
    dictaminada()
    s = sesion()
    sesiones.enviar_convocatoria(usuarios["comite"], s)
    aprobacion.proponer_listados(usuarios["comite"], s)
    with pytest.raises(ValidationError, match="antes de la sesión"):
        aprobacion.registrar_acta(usuarios["comite"], s, True, quorum_verificado=True, asistentes="Comité", votacion="Unanimidad")
    with pytest.raises(ValidationError, match="antes de la sesión"):
        aprobacion.registrar_acta(usuarios["comite"], s, True, momento=s.fecha_hora - timedelta(minutes=1),
                                  quorum_verificado=True, asistentes="Comité", votacion="Unanimidad")
    s.refresh_from_db()
    assert s.estado == "convocada" and s.acuse_acta_id is None
    # Una sesión ya celebrada (convocada con su anticipación en una fecha pasada) sí admite el acta.
    pasada = sesion(dias=6)
    envio = pasada.fecha_hora - timedelta(days=15)
    sesiones.enviar_convocatoria(usuarios["comite"], pasada, momento=envio)
    pasada.refresh_from_db()
    assert pasada.convocatoria_enviada == envio
    tarde = sesion(dias=6)
    with pytest.raises(ValidationError, match="anticipación"):
        sesiones.enviar_convocatoria(usuarios["comite"], tarde, momento=tarde.fecha_hora - timedelta(days=1))


def test_hu_2_3_acta_requiere_convocatoria_y_la_hace_la_secretaria_tecnica(sesion, dictaminada, usuarios):
    dictaminada()
    s = sesion()
    aprobacion.proponer_listados(usuarios["comite"], s)
    with pytest.raises(ValidationError, match="convocatoria"):
        aprobacion.registrar_acta(usuarios["comite"], s, True, quorum_verificado=True, asistentes="Comité", votacion="Unanimidad")
    with pytest.raises(PermissionDenied):
        aprobacion.registrar_acta(usuarios["dir_drff"], s, True, quorum_verificado=True, asistentes="Comité", votacion="Unanimidad")


def test_hu_2_3_pantallas_de_la_sesion(sesion, dictaminada, client, contrasena):
    dictaminada()
    client.login(username="comite", password=contrasena)
    assert "Bandeja de Secretaría Técnica del Comité" in client.get("/bandeja/").content.decode()
    r = client.post("/dictamen/sesiones/nueva/", {
        "ejercicio": client.get("/dictamen/sesiones/nueva/").context["form"].fields["ejercicio"].queryset.get(programa__clave="CC").pk,
        "tipo": "aprobacion", "caracter": "ordinaria",
        "fecha_hora": timezone.localtime(fecha_sesion(8)).strftime("%Y-%m-%dT%H:%M"), "lugar": "Sala",
        "orden_del_dia": "Quórum\nAprobación"})
    assert r.status_code == 302
    url = r["Location"]
    client.post(url + "documento/", {"archivo": documento_sesion(), "nombre": "Listado"})
    client.post(url + "convocar/")
    client.post(url + "proponer/", {"presupuesto": "", "confirmar_sin_presupuesto": "on"})
    r = client.get(url)
    assert "Lista de Personas Beneficiarias" in r.content.decode()
    # La sesión es dentro de 8 días hábiles: el acta no se registra todavía.
    s = SesionComite.objects.get()
    datos_acta = {"asistente": [x["clave"] for x in sesiones.integrantes_sesion(s)], "sentido": "unanimidad",
                  "autoriza_publicacion": "on"}
    client.post(url + "acta/", datos_acta)
    assert "Acta registrada" not in client.get(url).content.decode()
    SesionComite.objects.update(fecha_hora=timezone.now() - timedelta(hours=3))   # la sesión ya se celebró
    client.post(url + "acta/", datos_acta)
    assert "Acta registrada" in client.get(url).content.decode()


def test_hu_2_3_no_factible_solo_por_acuerdo_del_comite(validada, dictaminada, usuarios):
    """Las ROP (CC 9.4.3 fr. I) dejan al Comité aprobar la Lista de No factibles: ya no hay atajo validada -> no_factible."""
    from nucleo.models import TransicionNoPermitida

    exp = validada()
    for usuario in ("dir_drff", "juridica"):
        with pytest.raises(TransicionNoPermitida):
            exp.cambiar_estado("no_factible", usuarios[usuario], motivo="x")
    d = dictaminada(tecnico_resultado="no_factible", municipio="Tlalmanalco")
    with pytest.raises(TransicionNoPermitida):
        d.cambiar_estado("no_factible", usuarios["dir_drff"], motivo="x")


def _acta_con_listados(sesion, dictaminada, validada, usuarios):
    a = dictaminada(nombre="Predio Reforestado", ha=5)
    b = dictaminada(nombre="Predio Plantación", municipio="Tlalmanalco", modalidad="plantacion_maderable", ha=5)
    c = dictaminada(nombre="Predio Tarde", municipio="Ozumba", ha=5)
    en_dictamen = validada(nombre="Predio En Dictamen", municipio="Ayapango")
    s = sesion()
    sesiones.enviar_convocatoria(usuarios["comite"], s)
    aprobacion.proponer_listados(usuarios["comite"], s, Decimal("20500"))
    aprobacion.registrar_acta(
        usuarios["comite"], s, True, "Unanimidad", momento=despues_de(s),
        quorum_verificado=True, asistentes="Presidencia, Secretaría Técnica y Vocales", votacion="Unanimidad",
    )
    return a, b, c, en_dictamen, s


def test_hu_2_3_candidatos_y_beneficiarios_en_dos_vistas(sesion, dictaminada, validada, usuarios, client, contrasena, cc):
    """Criterio 3: candidatos y personas beneficiarias se consultan en dos vistas separadas."""
    from dictamen import listados
    from nucleo.models import expedientes_visibles

    a, b, c, en_dictamen, s = _acta_con_listados(sesion, dictaminada, validada, usuarios)
    visibles = expedientes_visibles(usuarios["comite"])
    candidatos = {f["folio"]: f for f in listados.candidatos(cc, visibles)}
    assert set(candidatos) == {b.folio, en_dictamen.folio}
    assert candidatos[b.folio]["situacion"] == "lista_espera" and candidatos[b.folio]["lugar"] == 1
    assert candidatos[en_dictamen.folio]["situacion"] == "en_dictamen"
    vigentes, bajas = listados.beneficiarios(cc, visibles)
    assert {f["folio"] for f in vigentes} == {a.folio, c.folio} and bajas == []
    assert all(f["via"].startswith(f"Acta de la sesión {s.numero}") for f in vigentes)
    assert listados.totales(vigentes)["monto"] == Decimal("20000.00")
    client.login(username="comite", password=contrasena)
    espera = client.get("/bandeja/", {"alcance": "espera", "etapa": "lista_espera"})
    fila, = espera.context["expedientes"]
    assert fila.pk == b.pk and fila.lugar_espera == 1
    assert "Lugar 1 en el acta" in fila.tarea_actual
    detalle = client.get(fila.abrir_desde_lista)
    assert "Lista de espera del Comité · Lugar 1 en el acta" in detalle.content.decode()
    assert "acuerdo de reasignación" in detalle.content.decode()
    html = client.get(f"/dictamen/candidatos/?ejercicio={cc.pk}").content.decode()
    assert b.folio in html and en_dictamen.folio in html and a.folio not in html
    html = client.get(f"/dictamen/candidatos/?ejercicio={cc.pk}&situacion=lista_espera").content.decode()
    assert b.folio in html and en_dictamen.folio not in html
    html = client.get(f"/dictamen/beneficiarios/?ejercicio={cc.pk}").content.decode()
    assert a.folio in html and c.folio in html and b.folio not in html and "$20,000.00" in html
    r = client.get(f"/dictamen/beneficiarios/?ejercicio={cc.pk}&formato=csv")
    assert r["Content-Type"].startswith("text/csv") and a.folio in r.content.decode("utf-8-sig")
    # La Delegación ve solo lo suyo; la Jurídica también consulta.
    client.login(username="del_toluca", password=contrasena)
    assert a.folio not in client.get(f"/dictamen/beneficiarios/?ejercicio={cc.pk}").content.decode()
    client.login(username="juridica", password=contrasena)
    assert client.get("/dictamen/candidatos/").status_code == 200


def test_hu_2_3_trazabilidad(sesion, dictaminada, validada, usuarios):
    """Criterio 4: los listados del acta y los ajustes quedan en el historial con su usuario."""
    a, b, c, en_dictamen, s = _acta_con_listados(sesion, dictaminada, validada, usuarios)
    r = s.resoluciones.get(expediente=a)
    assert r.history.get(history_type="+").history_user == usuarios["comite"]
    assert s.history.filter(estado="celebrada", history_user=usuarios["comite"]).exists()
    a.refresh_from_db()
    assert a.history.filter(estado__clave="aprobada", history_user=usuarios["comite"]).exists()


# ----------------------------------------------------------------------------- B-10 (W-51)
def _lista_para_acta(sesion, dictaminada, usuarios):
    dictaminada(nombre="Predio Acta B-10")
    sesiones.enviar_convocatoria(usuarios["comite"], sesion)
    aprobacion.proponer_listados(usuarios["comite"], sesion)
    return [x["clave"] for x in sesiones.integrantes_sesion(sesion)]


def test_hu_2_3_asistentes_en_lista_y_quorum_calculado(sesion, dictaminada, usuarios):
    """B-10: los asistentes se eligen de los integrantes de la sesión y el quórum se calcula con la lista."""
    s = sesion()
    todos = _lista_para_acta(s, dictaminada, usuarios)
    integrantes = sesiones.integrantes_sesion(s)
    caracteres = {x["caracter"] for x in integrantes}
    assert {"Presidencia", "Secretaría Técnica", "Vocal"} <= caracteres
    con_voto = [x["clave"] for x in integrantes if x["voto"]]
    # Solo la Presidencia y un vocal: no hay quórum (CC 9.4.2: mitad más uno)
    q = sesiones.calcular_quorum(s, ["presidencia", "vocal-1"])
    assert not q["hay"] and q["minimo"] == len(con_voto) // 2 + 1
    momento = despues_de(s)
    with pytest.raises(ValidationError, match="No hay quórum"):
        aprobacion.registrar_acta(usuarios["comite"], s, True, momento=momento, asistentes=["presidencia", "vocal-1"],
                                  votacion={"sentido": "unanimidad"})
    # Sin la Secretaría Técnica tampoco, aunque voten todos
    q = sesiones.calcular_quorum(s, con_voto)
    assert not q["hay"] and "Secretaría Técnica" in q["texto"]
    # Con la Contraloría que pide la regla de CC (9.4.2) y todos los demás, hay quórum
    q = sesiones.calcular_quorum(s, todos)
    assert q["hay"], q
    acuse = aprobacion.registrar_acta(usuarios["comite"], s, True, momento=momento, asistentes=todos,
                                      votacion={"sentido": "unanimidad"})
    renglones = dict(acuse.contenido["renglones"])
    assert renglones["Quórum legal"].startswith("Sí:") and "Presidencia: " in renglones["Asistentes registrados"]
    assert renglones["Sentido de la votación"] == "Aprobado por unanimidad"
    s.refresh_from_db()
    assert s.integrantes["acta_detalle"]["votacion_detalle"] == {"sentido": "unanimidad"}


def test_hu_2_3_votacion_por_mayoria_con_votos_y_no_aprobado(sesion, dictaminada, usuarios):
    s = sesion()
    todos = _lista_para_acta(s, dictaminada, usuarios)
    momento = despues_de(s)
    with pytest.raises(ValidationError, match="a favor deben ser más"):
        aprobacion.registrar_acta(usuarios["comite"], s, True, momento=momento, asistentes=todos,
                                  votacion={"sentido": "mayoria", "a_favor": 2, "en_contra": 3, "abstenciones": 0})
    with pytest.raises(ValidationError, match="integrantes con voto"):
        aprobacion.registrar_acta(usuarios["comite"], s, True, momento=momento, asistentes=todos,
                                  votacion={"sentido": "mayoria", "a_favor": 40, "en_contra": 0, "abstenciones": 0})
    acuse = aprobacion.registrar_acta(usuarios["comite"], s, True, momento=momento, asistentes=todos,
                                      votacion={"sentido": "mayoria", "a_favor": 5, "en_contra": 2, "abstenciones": 1})
    assert dict(acuse.contenido["renglones"])["Sentido de la votación"] == (
        "Aprobado por mayoría: 5 a favor, 2 en contra y 1 abstenciones")
    assert s.resoluciones.get().expediente.estado.clave == "aprobada"


def test_hu_2_3_no_aprobado_deja_las_solicitudes_dictaminadas(sesion, dictaminada, usuarios):
    s = sesion()
    todos = _lista_para_acta(s, dictaminada, usuarios)
    acuse = aprobacion.registrar_acta(usuarios["comite"], s, False, momento=despues_de(s), asistentes=todos,
                                      votacion={"sentido": "no_aprobado"})
    s.refresh_from_db()
    assert s.estado == "celebrada" and dict(acuse.contenido["renglones"])["Sentido de la votación"] == "No aprobado"
    exp = s.resoluciones.get().expediente
    exp.refresh_from_db()
    assert exp.estado.clave == "dictaminada"


def test_hu_2_3_pantalla_del_acta_y_del_ajuste_con_etiquetas(sesion, dictaminada, usuarios, client, contrasena):
    s = sesion()
    todos = _lista_para_acta(s, dictaminada, usuarios)
    client.login(username="comite", password=contrasena)
    html = client.get(f"/dictamen/sesiones/{s.pk}/").content.decode()
    assert 'data-prueba="ayuda-ajuste"' in html and "1 es el primero" in html
    assert 'data-prueba="lista-asistentes"' in html and 'name="asistente"' in html
    assert "Aprobado por unanimidad" in html and "Aprobado por mayoría" in html and "No aprobado" in html
    assert 'name="votacion"' not in html and 'name="asistentes"' not in html
    SesionComite.objects.filter(pk=s.pk).update(fecha_hora=timezone.now() - timedelta(hours=3))
    r = client.post(f"/dictamen/sesiones/{s.pk}/acta/", {"asistente": todos, "sentido": "mayoria", "a_favor": "6",
                                                          "en_contra": "1", "abstenciones": "0"})
    assert r.status_code == 302
    html = client.get(f"/dictamen/sesiones/{s.pk}/").content.decode()
    assert "Acta registrada" in html and "6 a favor, 1 en contra" in html


def test_hu_2_3_el_sistema_genera_orden_del_dia_y_listado(sesion, dictaminada, usuarios):
    s = sesion(documentos=0)
    dictaminada(nombre="Predio Listado")
    creados = sesiones.generar_documentos(usuarios["comite"], s)
    assert [d.nombre for d in creados] == ["Orden del día", "Listado propuesto"]
    assert s.documentos.count() == 2
    sesiones.generar_documentos(usuarios["comite"], s)  # se reemplazan, no se duplican
    assert s.documentos.count() == 2
    client = Client()
    client.force_login(usuarios["comite"])
    html = client.get(f"/dictamen/sesiones/{s.pk}/").content.decode()
    assert 'data-prueba="ayuda-documentos"' in html and "presentación" in html and "Generar orden del día" in html



def test_hu_2_3_filtro_acta_pendiente_no_celebra_sesion(client, usuarios, sesion):
    s = sesion()
    sesiones.enviar_convocatoria(usuarios["comite"], s)
    SesionComite.objects.filter(pk=s.pk).update(fecha_hora=timezone.now() - timedelta(hours=1))
    client.force_login(usuarios["comite"])
    filtros = {"programa": "CC", "tipo": "aprobacion", "estado": "acta_pendiente"}
    r = client.get("/dictamen/sesiones/", filtros)
    assert list(r.context["sesiones"]) == [s]
    assert "Fecha pasada · Acta pendiente" in r.content.decode()
    for campo, otro in (("tipo", "seguimiento"), ("programa", "PEG"), ("estado", "celebrada")):
        assert not client.get("/dictamen/sesiones/", {**filtros, campo: otro}).context["sesiones"]
    s.refresh_from_db()
    assert s.estado == "convocada" and not s.acta_fecha


def test_hu_2_3_saldo_ajuste_y_acta_con_tope(sesion, dictaminada, usuarios, client):
    usuario = usuarios["comite"]
    a = dictaminada(nombre="Primero", ha=5)
    b = dictaminada(nombre="Segundo", municipio="Tlalmanalco", ha=5)
    c = dictaminada(nombre="Tercero", municipio="Ozumba", juridico_resultado="no_procedente")
    s = sesion()
    sesiones.enviar_convocatoria(usuario, s)
    aprobacion.proponer_listados(usuario, s, Decimal("10000"))
    client.force_login(usuario)
    url = f"/dictamen/candidatos/?ejercicio={s.ejercicio_id}&situacion=factibles"
    for consulta in (url, url + "&formato=csv"):
        texto = client.get(consulta).content.decode()
        assert a.folio in texto and b.folio in texto and c.folio not in texto
    from django.urls import reverse
    vista = client.get(reverse("dictamen:sesion", args=[s.pk]))
    assert vista.context["registradas"] == 3 and vista.context["balance"]["factibles"] == 2
    assert "Remanente <strong>$0.00" in vista.content.decode()
    espera = s.resoluciones.get(expediente=b)
    with pytest.raises(ValidationError, match="excede el presupuesto"):
        aprobacion.ajustar(usuario, espera, "beneficiaria", 2, "Intento de exceder el tope")
    espera.refresh_from_db()
    assert espera.resultado == "lista_espera" and not espera.motivo_ajuste
    aprobacion.ajustar(usuario, s.resoluciones.get(expediente=a), "lista_espera", 2, "Cambio justificado")
    aprobacion.ajustar(usuario, espera, "beneficiaria", 1, "Sustitución con saldo suficiente")
    # Cambio desde otra pestaña entre la propuesta y el acta.
    SesionComite.objects.filter(pk=s.pk).update(presupuesto=Decimal("9999.99"))
    datos = dict(momento=despues_de(s), quorum_verificado=True, asistentes="Presidencia", votacion="Unanimidad")
    with pytest.raises(ValidationError, match="excede el presupuesto"):
        aprobacion.registrar_acta(usuario, s, True, **datos)
    s.refresh_from_db()
    assert not s.acuse_acta_id and s.estado == "convocada"
    SesionComite.objects.filter(pk=s.pk).update(presupuesto=Decimal("10000"))
    acta = aprobacion.registrar_acta(usuario, s, True, **datos)
    assert dict(acta.contenido["renglones"])["Remanente"] == "$0.00"


def test_hu_2_3_tope_cero_y_confirmacion_sin_tope(sesion, dictaminada, usuarios):
    dictaminada(ha=5)
    s = sesion()
    aprobacion.proponer_listados(usuarios["comite"], s, Decimal("0"))
    assert s.resoluciones.get().resultado == "lista_espera"
    aprobacion.proponer_listados(usuarios["comite"], s, sin_tope=True)
    assert s.presupuesto is None and s.resoluciones.get().resultado == "beneficiaria"
