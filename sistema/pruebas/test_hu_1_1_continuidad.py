"""HU-1.1 · U50 (P-111, RU-35): buscar el registro anterior, recuperar sus datos y volver a comprobarlo al guardar."""
import re
import uuid

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from nucleo.models import Ejercicio, Estado, Expediente
from recepcion import continuidad, servicios
from recepcion.demo_antecedentes import _ej_cerrado

from .test_hu_1_1_duplicados import guia  # noqa: F401

pytestmark = pytest.mark.django_db
CON_REFRENDO = ["CC", "PS", "RHF", "PSA", "PEG"]
# Lo que siempre se captura de nuevo: consentimientos, firma, cita, documentos y observaciones de la ventanilla.
NO_SE_RECUPERA = re.compile(r"^(doc_|firma_|visita_|clave_envio|ejercicio$|declaratoria|f502_aviso|observaciones$"
                            r"|poligono_|_grupos|f502_dom_colonia_select$)")


def _pasar_a(exp, anio, estado="ejercicio_cerrado", folio=None):
    """Convierte el expediente en uno del ejercicio ``anio`` (con sus catálogos de ese año)."""
    ej = _ej_cerrado(exp.programa, anio)
    Expediente.objects.filter(pk=exp.pk).update(
        ejercicio=ej, folio=folio or exp.folio.replace("2026", str(anio)), estado=Estado.objects.get(clave=estado),
        fecha_recepcion=exp.fecha_recepcion.replace(year=anio),
        tipo_persona=ej.tipos_persona.get(clave=exp.tipo_persona.clave),
        modalidad=ej.modalidades.filter(clave=exp.modalidad.clave).first() if exp.modalidad else None)
    return Expediente.objects.get(pk=exp.pk)


@pytest.fixture
def anterior(guia):  # noqa: F811
    """``anterior("CC")`` → (expediente de 2025 con la captura completa de la guía, envío para repetirla)."""
    def _crear(programa="CC", anio=2025, **kw):
        exp, envio = guia(programa)
        return _pasar_a(exp, anio, **kw), envio
    return _crear


def _refrendo(envio, exp, **cambios):
    if exp.programa.clave == "PEG":
        cambios.setdefault("con_archivo", ["doc_archivo_PEG-REQ-18"])  # el escrito de ratificación
    return envio.repetir(ajax=True, es_refrendo="on", folio_predio=exp.folio, **cambios)


def _buscar(client, ejercicio, texto, **mas):
    r = client.post(reverse("recepcion:antecedentes_registro"),
                    {"ejercicio": ejercicio.pk, "es_refrendo": "on", "buscar_antecedente": texto, **mas})
    return r, r.content.decode()


# ------------------------------------------------------------------ buscar
def test_hu_1_1_buscar_el_registro_anterior_sin_conocer_el_folio(anterior, client, usuarios, cc):
    exp, _ = anterior()
    client.force_login(usuarios["del_amecameca"])
    for texto in (exp.folio.lower(), exp.solicitante.curp.lower(), exp.solicitante.nombre[:12], exp.predio.nombre):
        r, html = _buscar(client, cc, texto)
        assert r.status_code == 200 and html.count('data-prueba="antecedente"') == 1, texto
        for dato in (exp.folio, "2025", exp.predio.nombre, exp.predio.municipio.nombre, exp.estado.nombre, "Procede"):
            assert dato in html, (texto, dato)
    _, html = _buscar(client, cc, "ZZZZ no existe")
    assert 'data-prueba="sin-antecedentes"' in html and 'data-prueba="antecedente"' not in html
    _, html = _buscar(client, cc, "ab")
    assert "al menos 4" in html
    # Los datos personales viajan en el cuerpo, nunca en la dirección.
    assert client.get(reverse("recepcion:antecedentes_registro"), {"buscar_antecedente": "x"}).status_code == 405


def test_hu_1_1_buscar_respeta_programa_anio_y_delegacion(anterior, client, usuarios, cc, guia):  # noqa: F811
    exp, envio = anterior()
    actual = Expediente.objects.get(folio=envio.repetir(ajax=True, nombre_predio="Predio de este año").json()["folio"])
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    client.force_login(usuarios["del_amecameca"])
    _, html = _buscar(client, cc, exp.solicitante.curp)
    assert exp.folio in html and actual.folio not in html
    assert 'data-prueba="sin-antecedentes"' in _buscar(client, peg, exp.folio)[1]
    client.force_login(usuarios["del_toluca"])
    _, html = _buscar(client, cc, exp.folio)
    assert 'data-prueba="sin-antecedentes"' in html and exp.predio.nombre not in html
    client.force_login(usuarios["dir_drff"])
    assert _buscar(client, cc, exp.folio)[0].status_code == 403


def test_hu_1_1_varios_antecedentes_se_evaluan_por_separado(anterior, client, usuarios, cc):
    """El más reciente no decide por los demás: cada coincidencia dice si procede y solo esa se puede elegir."""
    exp, envio = anterior()
    otro = Expediente.objects.get(folio=envio.repetir(ajax=True, nombre_predio="Predio cancelado").json()["folio"])
    otro = _pasar_a(otro, 2025, estado="cancelada")
    client.force_login(usuarios["del_amecameca"])
    _, html = _buscar(client, cc, exp.solicitante.curp)
    assert html.count('data-prueba="antecedente"') == 2 and html.count('data-prueba="ver-antecedente"') == 1
    fila = html[html.index(otro.folio):]
    assert "No procede" in fila[:fila.find('data-prueba="antecedente"')] if 'data-prueba="antecedente"' in fila else "No procede" in fila


# ------------------------------------------------------------------ recuperar
@pytest.mark.parametrize("programa", CON_REFRENDO)
def test_hu_1_1_se_recupera_toda_la_captura_reutilizable(anterior, programa):
    exp, envio = anterior(programa)
    ej = Ejercicio.objects.get(programa__clave=programa, anio=2026)
    captura = continuidad.captura_de(exp, ej)
    esperado = {k: v for k, v in envio.datos.items() if v not in ("", None) and not NO_SE_RECUPERA.match(k)}
    distintos = {}
    for k, v in esperado.items():
        hay = captura.valores.get(k)
        if k in ("tipo_persona", "modalidad", "municipio"):
            ok = str(hay) == str(v)
        elif k == "superficie_solicitada_ha" or k.endswith("_ha"):
            ok = hay is not None and float(hay) == float(v)
        else:
            lista = lambda x: [str(i) for i in (x if isinstance(x, list) else [x])]  # noqa: E731
            ok = lista(hay) == lista(v)
        if not ok:
            distintos[k] = (v, hay)
    assert not distintos
    assert not [k for k in captura.valores if NO_SE_RECUPERA.match(k)]


def test_hu_1_1_la_vista_previa_dice_que_se_reemplaza_y_recuperar_llena_el_formulario(anterior, client, usuarios, cc):
    exp, _ = anterior()
    client.force_login(usuarios["del_amecameca"])
    base = {"ejercicio": cc.pk, "es_refrendo": "on", "folio_elegido": exp.folio, "nombre_predio": "Escrito a mano"}
    html = client.post(reverse("recepcion:antecedente_vista"), base).content.decode()
    assert exp.folio in html and exp.solicitante.nombre in html
    assert "Escrito a mano" in html and html.count('data-prueba="reemplaza"') == 1
    assert 'data-prueba="recuperar-antecedente"' in html and "declaratoria" in html

    html = client.post(reverse("recepcion:campos_registro"), {
        "ejercicio": cc.pk, "es_refrendo": "on", "recuperar_folio": exp.folio, "nombre_predio": "Escrito a mano",
    }).content.decode()
    assert 'data-prueba="antecedente-recuperado"' in html and "Escrito a mano" not in html
    for nombre, valor in (("folio_predio", exp.folio), ("nombre_predio", exp.predio.nombre),
                          ("solicitante_nombre", exp.solicitante.nombre), ("curp", exp.solicitante.curp),
                          ("f502_nombres", exp.datos_solicitud["fo_pb_502"]["nombres"])):
        campo = re.search(rf'<input[^>]*name="{nombre}"[^>]*>', html).group(0)
        assert f'value="{valor}"' in campo, campo
    assert re.search(r'name="es_refrendo"[^>]*checked', html)
    assert not re.search(r'name="declaratoria_aceptada"[^>]*checked', html)
    # La documentación legal vigente del año anterior se propone como «Obra en PROBOSQUE» con su enlace.
    assert re.search(r'name="doc_archivo_pb_CC-REQ-\d+"[^>]*checked', html)
    assert f"Cumplido con expediente anterior <strong>{exp.folio}</strong> (2025)" in html


def test_hu_1_1_la_documentacion_se_revisa_requisito_por_requisito(anterior):
    """Un documento de hace más de tres años no arrastra a los demás ni se propone como vigente."""
    from datetime import date

    exp, _ = anterior("RHF")
    rhf = Ejercicio.objects.get(programa__clave="RHF", anio=2026)
    legales = list(exp.revisiones.filter(requisito__es_documento_legal=True, documento__isnull=False))
    assert len(legales) >= 2
    viejo = legales[0]
    viejo.fecha_documento = date(2020, 1, 10)
    viejo.save()
    antecedente = continuidad.elegido(exp.registrado_por, rhf, exp.folio)
    vigentes = continuidad.documentos_vigentes(antecedente)
    assert viejo.requisito.clave not in vigentes
    assert {r.requisito.clave for r in legales[1:]} <= set(vigentes)
    avisos = " ".join(continuidad.captura_de(exp, rhf, antecedente=antecedente).avisos)
    assert viejo.requisito.clave in avisos and "10/01/2020" in avisos


def test_hu_1_1_peg_un_organo_vencido_no_se_recupera(anterior, client, usuarios):
    exp, _ = anterior("PEG")
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    datos = exp.datos_solicitud
    datos["predio_extra"]["vigencia_representacion_fin"] = "2025-12-31"
    Expediente.objects.filter(pk=exp.pk).update(datos_solicitud=datos)
    exp.refresh_from_db()
    captura = continuidad.captura_de(exp, peg)
    assert "din_vigencia_representacion_fin" not in captura.valores
    assert any("vigencia" in a.lower() and "31/12/2025" in a for a in captura.avisos)
    client.force_login(usuarios["del_amecameca"])
    _, html = _buscar(client, peg, exp.folio)
    assert "No procede" in html and 'data-prueba="ver-antecedente"' not in html


# ------------------------------------------------------------------ comprobar al guardar
def test_hu_1_1_el_refrendo_enlaza_el_folio_anterior_sin_cambiarlo(anterior):
    exp, envio = anterior()
    foto = lambda: (  # noqa: E731
        Expediente.objects.values().get(pk=exp.pk), list(exp.acuses.values()), list(exp.documentos.values()),
        list(exp.revisiones.values()), exp.eventos.count())
    antes = foto()
    r = _refrendo(envio, exp)
    assert r.status_code == 200, r.content.decode()
    nuevo = Expediente.objects.get(folio=r.json()["folio"])
    assert nuevo.es_refrendo and nuevo.predio_id == exp.predio_id and nuevo.folios_anteriores == [exp.folio]
    assert nuevo.datos_solicitud["antecedente"] == {"origen": "sistema", "folio": exp.folio, "anio": 2025}
    assert nuevo.eventos.get(tipo="registro").datos["antecedente"]["folio"] == exp.folio
    assert foto() == antes
    assert _refrendo(envio, exp).json()["folio"] == nuevo.folio  # un reintento no abre otro


def test_hu_1_1_un_folio_del_mismo_ejercicio_no_es_antecedente(guia):  # noqa: F811
    """P-111: CC sin ejercicios anteriores aceptaba como refrendo un folio del propio 2026."""
    exp, envio = guia("CC")
    total = Expediente.objects.count()
    r = _refrendo(envio, exp)
    assert r.status_code == 422 and "folio_predio" in r.json()["field_errors"]
    assert "2026" in str(r.json()["field_errors"]["folio_predio"]) and Expediente.objects.count() == total


def _datos(exp, ejercicio, **cambios):
    """Los datos de un refrendo de ``exp`` como los arma la ventanilla, para comprobar solo el cotejo."""
    ben = exp.persona_beneficiaria
    datos = servicios.DatosSolicitud(
        ejercicio=ejercicio, municipio=exp.predio.municipio, nombre_predio=exp.predio.nombre,
        tipo_persona=ejercicio.tipos_persona.get(clave=exp.tipo_persona.clave),
        modalidad=ejercicio.modalidades.get(clave=exp.modalidad.clave), solicitante_nombre=exp.solicitante.nombre,
        solicitante_tipo=exp.solicitante.tipo, curp=exp.solicitante.curp, rfc=exp.solicitante.rfc,
        superficie_solicitada_ha=exp.superficie_solicitada_ha, es_refrendo=True, validar_formato_estricto=True,
        beneficiaria_nombre=ben.nombre if ben else "", beneficiaria_curp=ben.curp if ben else "",
        datos_solicitud={**exp.datos_solicitud, "predio_extra": {
            **exp.datos_solicitud["predio_extra"], "folios_refrendo_anteriores": exp.folio}})
    for k, v in cambios.items():
        setattr(datos, k, v)
    return datos


def test_hu_1_1_el_refrendo_coteja_titular_y_predio(anterior, cc):
    exp, envio = anterior()
    u, total = exp.registrado_por, Expediente.objects.count()
    assert continuidad.exigir_antecedente(u, _datos(exp, cc))["folio"] == exp.folio
    # Mayúsculas, acentos y espacios no cuentan como otro nombre.
    assert continuidad.exigir_antecedente(u, _datos(exp, cc, nombre_predio=f"  {exp.predio.nombre.upper()} "))
    for cambios, campo in (
        ({"nombre_predio": "Otro predio distinto"}, "nombre_predio"),
        ({"curp": "SARM800101HMCNZR09"}, "solicitante_nombre"),
        ({"curp": "", "rfc": "", "solicitante_nombre": "Otra persona"}, "solicitante_nombre"),
    ):
        with pytest.raises(ValidationError) as e:
            continuidad.exigir_antecedente(u, _datos(exp, cc, **cambios))
        assert e.value.code == campo, cambios
    r = _refrendo(envio, exp, nombre_predio="Otro predio distinto")
    assert r.status_code == 422 and "predio" in str(r.json()["field_errors"]["nombre_predio"])
    assert Expediente.objects.count() == total


@pytest.mark.parametrize("anio, estado", [(2025, "cancelada"), (2024, "ejercicio_cerrado")])
def test_hu_1_1_un_antecedente_que_no_procede_no_se_registra_como_refrendo(anterior, anio, estado):
    """CC pide el ejercicio inmediato anterior y haber concluido (8.1.1.1 X)."""
    exp, envio = anterior("CC", anio=anio, estado=estado)
    total = Expediente.objects.count()
    r = _refrendo(envio, exp)
    assert r.status_code == 422 and "No procede" in str(r.json())
    assert Expediente.objects.count() == total


def test_hu_1_1_peg_la_ratificacion_es_de_la_misma_persona_y_del_mismo_organo(anterior):
    exp, envio = anterior("PEG")
    total = Expediente.objects.count()
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    with pytest.raises(ValidationError, match="misma persona Guardabosque") as e:
        continuidad.exigir_antecedente(exp.registrado_por, _datos(exp, peg, beneficiaria_curp="COEJ850315MMCLSN02"))
    assert e.value.code == "beneficiaria_curp"
    datos = exp.datos_solicitud
    datos["comisariado"]["presidente_curp"] = "FONB780921HMCLVR03"
    Expediente.objects.filter(pk=exp.pk).update(datos_solicitud=datos)
    r = _refrendo(envio, exp)
    assert r.status_code == 422 and "8.2" in str(r.json())
    assert Expediente.objects.count() == total


def test_hu_1_1_peg_ratifica_a_la_misma_persona(anterior):
    exp, envio = anterior("PEG")
    r = _refrendo(envio, exp)
    assert r.status_code == 200, r.content.decode()
    nuevo = Expediente.objects.get(folio=r.json()["folio"])
    assert nuevo.es_refrendo and nuevo.persona_beneficiaria.curp == exp.persona_beneficiaria.curp


def test_hu_1_1_peg_la_documentacion_anterior_vale_sin_antiguedad_maxima(anterior):
    """8.1.2 k: basta el escrito de ratificación; las reglas de PEG no fijan antigüedad a lo que obra en PROBOSQUE."""
    exp, envio = anterior("PEG")
    en_archivo = {"doc_estado_PEG-REQ-03": "entregado", "doc_archivo_pb_PEG-REQ-03": "on",
                  "sin_archivo": "doc_archivo_PEG-REQ-03"}
    r = _refrendo(envio, exp, **en_archivo, **{"doc_fecha_PEG-REQ-03": "2099-01-01"})
    assert r.status_code == 422 and "PEG-REQ-03" in str(r.json()["field_labels"])
    r = _refrendo(envio, exp, **en_archivo, **{"doc_fecha_PEG-REQ-03": "2021-05-10"})
    assert r.status_code == 200, r.json()
    nuevo = Expediente.objects.get(folio=r.json()["folio"])
    revisada = next(e for e in servicios.evaluar_para_validacion(nuevo) if e.revision.requisito.clave == "PEG-REQ-03")
    assert revisada.valida and "no fijan antigüedad" in revisada.motivo


def test_hu_1_1_peg_la_ratificacion_solo_pide_el_escrito(anterior, client):
    """8.1.2 k: «únicamente presentando un escrito de ratificación». Lo demás ya obra en PROBOSQUE."""
    exp, envio = anterior("PEG")
    docs = {k: "" for k in envio.datos if k.startswith("doc_")}
    archivos = [k for k in envio.archivos if k.startswith("doc_archivo_")]
    r = envio.repetir(ajax=True, es_refrendo="on", folio_predio=exp.folio, sin_archivo=archivos, **docs)
    assert r.status_code == 422 and list(r.json()["field_errors"]) == ["doc_archivo_PEG-REQ-18"], r.json()


@pytest.mark.parametrize("programa, anio, estado", [
    ("PEG", 2024, "ejercicio_cerrado"), ("PEG", 2025, "desechada"), ("PSA", 2025, "desechada"),
    ("RHF", 2025, "no_factible"), ("PS", 2025, "lista_espera"), ("CC", 2025, "desechada"), ("PSA", 2025, "baja"),
])
def test_hu_1_1_una_solicitud_sin_apoyo_no_es_antecedente(anterior, programa, anio, estado):
    exp, envio = anterior(programa, anio=anio, estado=estado)
    ej = Ejercicio.objects.get(programa__clave=programa, anio=2026)
    modalidad = {"RHF": "rfi_modalidad_dos", "PS": "mantenimiento_plantaciones"}.get(programa)
    ev = continuidad.evaluar(ej, continuidad.elegido(exp.registrado_por, ej, exp.folio),
                             modalidad=ej.modalidades.get(clave=modalidad) if modalidad else None)
    assert not continuidad.admite(ev) and exp.folio in ev["motivo"], ev["motivo"]


@pytest.mark.parametrize("estado, bloquea", [("desechada", False), ("no_factible", False), ("ejercicio_cerrado", True)])
def test_hu_1_1_mfs_solo_el_apoyo_recibido_impide_el_mismo_concepto(anterior, estado, bloquea):
    """8.1.1.3 c): es inelegible quien «fue beneficiario», no quien tuvo una solicitud rechazada."""
    _, envio = anterior("MFS", estado=estado)
    r = envio.repetir(ajax=True, clave_envio=str(uuid.uuid4()))
    assert (r.status_code == 422) is bloquea, r.json()
    if bloquea:
        assert "mismo concepto" in str(r.json())


def test_hu_1_1_psahem_compara_el_poligono_adjunto_con_el_anterior(anterior):
    """Glosario de PSAHEM: el refrendo mantiene el mismo polígono. Sin archivo adjunto no hay con qué compararlo."""
    from django.core.files.uploadedfile import SimpleUploadedFile

    from nucleo.demo import cuadro_en_municipio
    from recepcion.models import Poligono

    exp, _ = anterior("PSA")
    psa = Ejercicio.objects.get(programa__clave="PSA", anio=2026)
    municipio = exp.predio.municipio
    Poligono.objects.create(
        expediente=exp, geom=cuadro_en_municipio(municipio, 30), superficie_ha=30, levantado_por="delegacion",
        responsable="Brigada", fecha_levantamiento=exp.fecha_recepcion.date(), origen="dibujo",
        ubicacion_municipio="dentro", registrado_por=exp.registrado_por)

    def _cotejar(**desplazado):
        archivo = SimpleUploadedFile("predio.geojson", cuadro_en_municipio(municipio, 30, **desplazado).geojson.encode())
        return continuidad.exigir_antecedente(
            exp.registrado_por, _datos(exp, psa, poligono_predio_archivo=archivo)), archivo
    ant, archivo = _cotejar()
    assert ant["folio"] == exp.folio and archivo.tell() == 0
    with pytest.raises(ValidationError, match="polígono es distinto"):
        _cotejar(desplazamiento_m=(2500, 2500))


def test_hu_1_1_rhf_el_refrendo_es_de_preservacion_o_modalidad_dos(anterior):
    """RHF 8.1.1.2 i): no aplica a Modalidad uno ni a Bosques de agua."""
    from recepcion import antecedentes

    exp, _ = anterior("RHF")
    ej = Ejercicio.objects.get(programa__clave="RHF", anio=2026)
    ant = continuidad.elegido(exp.registrado_por, ej, exp.folio)
    for clave, procede in (("rfi_modalidad_dos", True), ("preservacion_reforestaciones", True),
                           ("rfi_modalidad_uno", False), ("bosques_de_agua", False)):
        ev = antecedentes.evaluar_seguimiento(ej, [ant], modalidad=ej.modalidades.get(clave=clave))
        assert ev["procede"] is procede, (clave, ev["motivo"])
