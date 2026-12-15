"""B-06 (W-51) · HU-2.1 / HU-8.6: criterios del dictamen técnico que se confirman en la visita de campo.

El criterio compuesto de CC (8.1.1.1, tabla) se parte en tres preguntas operativas; el técnico las responde en la
sección «3. Confirmaciones de campo» de /campo/ y el dictamen las toma: «Sí» → Cumple con la evidencia de la visita;
«No», «No se pudo verificar» o sin respuesta → queda manual con la nota de lo visto en campo (decisión del 10-dic):
la Dirección lo responde y, si marca «No cumple», el dictamen no puede ser factible.
"""
from datetime import date
from decimal import Decimal
import json

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from dictamen import tecnico
from nucleo.demo import cuadro_en_municipio
from nucleo.models import Tecnico
from recepcion import servicios
from recepcion.models import EstadoVisita, ResultadoVisita, VisitaCampo

from .fixtures_m2 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db

CLAVES_CC = ["elegibilidad-2a", "elegibilidad-2b", "elegibilidad-2c"]


def _items(exp):
    return {i["clave"]: i for i in tecnico.lista_verificacion(exp.ejercicio, exp.modalidad, expediente=exp)}


def _visita(exp):
    return VisitaCampo.objects.filter(expediente=exp, estado=EstadoVisita.REALIZADA).latest("pk")


def test_hu_2_1_cc_parte_el_criterio_compuesto_en_tres_preguntas(cc):
    items = {i["clave"]: i for i in tecnico.lista_verificacion(cc)}
    assert "elegibilidad-2" not in items
    for clave in CLAVES_CC:
        assert items[clave]["confirmar_en_campo"] is True
        assert items[clave]["texto"].startswith("¿")
        assert "densidad mínima 60 %" in items[clave]["texto_reglas"]
    assert "plantación forestal comercial" in items["elegibilidad-2a"]["texto"]
    assert items["elegibilidad-2b"]["dato"] == "densidad_pct"
    assert "4 años o más" in items["elegibilidad-2c"]["texto"]


def test_hu_2_1_visita_confirmada_deja_los_tres_criterios_en_cumple(validada, usuarios, client, contrasena):
    exp = validada()
    items = _items(exp)
    for clave in CLAVES_CC:
        assert items[clave]["auto_resuelto"] and items[clave]["auto_respuesta"] == "si"
        assert "Confirmado en la visita del" in items[clave]["auto_evidencia"]
    assert "72.5 %" in items["elegibilidad-2b"]["auto_evidencia"]
    client.login(username="dir_drff", password=contrasena)
    html = client.get(f"/dictamen/tecnico/{exp.folio}/").content.decode()
    assert "Cumple (confirmado en la visita)" in html
    assert 'data-prueba="texto-reglas-elegibilidad-2b"' in html and "Texto de las Reglas" in html
    assert "No aplica a esta solicitud" in html and 'data-prueba="ayuda-no-aplica"' in html
    d = tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Cumple en campo")
    fila = next(i for i in d.verificacion if i["clave"] == "elegibilidad-2b")
    assert fila["respuesta"] == "si" and "Confirmado en la visita" in fila["nota"]


def test_hu_2_1_no_en_densidad_queda_manual_para_la_direccion(validada, usuarios):
    exp = validada()
    visita = _visita(exp)
    visita.confirmaciones = {**visita.confirmaciones, "elegibilidad-2b": "no"}
    visita.save()
    item = _items(exp)["elegibilidad-2b"]
    assert not item.get("auto_resuelto") and "respondió «No»" in item["nota_auto"] and "respóndalo usted" in item["nota_auto"]
    with pytest.raises(ValidationError, match="no puede ser factible"):
        tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Intento factible",
                           verificacion={"elegibilidad-2b": {"respuesta": "no", "nota": "Densidad de 41 %"}})
    d = tecnico.dictaminar(usuarios["dir_drff"], exp, "no_factible", "La densidad no alcanza el mínimo")
    assert d.resultado == "no_factible"


@pytest.mark.parametrize("respuesta", ["no_verificado", None])
def test_hu_2_1_sin_confirmar_o_no_verificado_queda_manual(validada, respuesta):
    exp = validada()
    visita = _visita(exp)
    conf = dict(visita.confirmaciones)
    if respuesta is None:
        conf.pop("elegibilidad-2c")
    else:
        conf["elegibilidad-2c"] = respuesta
    visita.confirmaciones = conf
    visita.save()
    item = _items(exp)["elegibilidad-2c"]
    assert not item.get("auto_resuelto") and "respóndalo usted" in item["nota_auto"]


def test_hu_2_1_peg_no_tiene_confirmaciones_de_campo(peg, usuarios):
    exp = registrar_peg(usuarios, peg, nombre="Guardabosque Confirmaciones")
    from recepcion import campo

    assert campo.criterios_de_campo(exp) == []
    assert not any(i.get("confirmar_en_campo") for i in _items(exp).values())


def _visita_en_campo(nueva_solicitud, usuarios):
    exp = nueva_solicitud(nombre="Predio Confirmaciones", superficie_solicitada_ha=Decimal("10"))
    tec = Tecnico.objects.get(usuario=usuarios["tec_amecameca"])
    tec.programas.add(exp.programa)
    visita = servicios.asignar_tecnico(usuarios["del_amecameca"], exp, tec, date(2026, 3, 25), "Cabecera",
                                       permitir_sin_terreno=True)
    return exp, visita


def _avisos(html):
    import re

    return re.findall(r'class="errores-junto[^"]*"[^>]*>\s*(.*?)\s*</div>', html, re.S)


def _vertices(exp):
    anillo = cuadro_en_municipio(exp.predio.municipio, 3).coords[0][0][:-1]
    return json.dumps([[lat, lon] for lon, lat in anillo])


@pytest.mark.usefixtures("recepcion_en_marzo")   # fechas fijas de marzo (W-69 parte 2)
def test_hu_8_6_campo_pide_las_confirmaciones_y_las_guarda_en_la_constancia(client, nueva_solicitud, usuarios):
    exp, visita = _visita_en_campo(nueva_solicitud, usuarios)
    client.force_login(usuarios["tec_amecameca"])
    url = reverse("nucleo:campo_visita", args=[visita.pk])
    html = client.get(url).content.decode()
    assert "3. Confirmaciones de campo" in html and "4. Resultado de la visita técnica" in html
    for clave in CLAVES_CC:
        assert f'name="conf-{clave}"' in html
    base = {"vertices_json": _vertices(exp), "fecha_realizada": "2026-03-25", "resultado": ResultadoVisita.COINCIDE}

    # Sin responder: aviso junto a la sección y la visita sigue abierta
    r = client.post(url, base)
    assert r.status_code == 200
    html = r.content.decode()
    assert 'data-prueba="error-confirmaciones"' in html and "Responda «Sí», «No» o «No se pudo verificar»" in html
    visita.refresh_from_db()
    assert visita.estado == EstadoVisita.ASIGNADA

    # «Sí» en densidad sin el dato medido: lo pide junto al campo
    from recepcion import campo

    claves = [c["clave"] for c in campo.criterios_de_campo(exp)]
    assert set(CLAVES_CC) <= set(claves) and "elegibilidad-3" in claves  # reforestación: no es bosque natural
    respuestas = {f"conf-{c}": "si" for c in claves}
    r = client.post(url, {**base, **respuestas, "tipo_cobertura": "plantacion_maderable", "edad_estimada_anios": "6"})
    assert "Escriba la densidad o cobertura que midió" in r.content.decode()

    r = client.post(url, {**base, **respuestas, "conf-elegibilidad-2b": "no", "densidad_pct": "41",
                          "edad_estimada_anios": "6", "tipo_cobertura": "plantacion_maderable"})
    assert r.status_code == 302, _avisos(r.content.decode())
    visita.refresh_from_db()
    assert visita.confirmaciones == {**{c: "si" for c in claves}, "elegibilidad-2b": "no"}
    assert visita.densidad_pct == Decimal("41") and visita.edad_estimada_anios == 6
    assert visita.history.filter(history_change_reason="Confirmaciones de campo (B-06)").exists()
    renglones = dict(visita.constancia.contenido["renglones"])
    assert renglones["Densidad o cobertura medida"] == "41 %"
    assert renglones["Tipo de cobertura"] == "Plantación comercial maderable"
    assert any(k.startswith("Confirmación: ¿La densidad") and v == "No" for k, v in renglones.items())
    html = client.get(url).content.decode()
    assert 'data-prueba="confirmaciones-cerrada"' in html
    item = _items(exp)["elegibilidad-2b"]
    assert not item.get("auto_resuelto") and "41 %" in item["nota_auto"]
