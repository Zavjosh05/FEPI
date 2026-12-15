"""HU-8.5 · Bandeja por programa (W-68): pestañas con «Todos», riel de etapas, conteo por etapa y orden por etapa."""
from django.urls import reverse

from nucleo import etapas
from nucleo.models import Ejercicio, Estado, Expediente


def _a_otro_programa(exp, clave):
    Expediente.objects.filter(pk=exp.pk).update(ejercicio=Ejercicio.objects.get(programa__clave=clave, anio=2026))


def _a_estado(exp, clave):
    Expediente.objects.filter(pk=exp.pk).update(estado=Estado.objects.get(clave=clave))


def test_hu_8_5_etapa_de_cada_estado():
    assert etapas.etapa_de("recibida") == (1, "actual")
    assert etapas.etapa_de("faltantes") == (1, "alterno")
    assert etapas.etapa_de("no_factible") == (2, "detenida")
    assert etapas.etapa_de("contrato_en_delegacion") == (3, "actual")
    assert etapas.etapa_de("ejercicio_cerrado") == (6, "hecha")
    assert "faltantes" in etapas.estados_de_etapa(1) and "pagada" in etapas.estados_de_etapa(5)
    assert etapas.nombre_etapa(4) == "Pagos"
    assert "lista_espera" not in etapas.estados_de_etapa(2)
    assert etapas.nombre_etapa(etapas.etapa_de("lista_espera")[0]) == "En espera"
    assert [p["estado"] for p in etapas.riel_etapas("lista_espera")] == ["hecha"] * 2 + ["pendiente"] * 4


def test_hu_8_5_pestanas_por_programa_y_todos(client, usuarios, nueva_solicitud):
    cc = nueva_solicitud(nombre="Predio Pestaña CC")
    ps = nueva_solicitud(nombre="Predio Pestaña PS")
    _a_otro_programa(ps, "PS")
    client.force_login(usuarios["del_amecameca"])
    ruta = reverse("nucleo:bandeja")

    r = client.get(ruta)
    html = r.content.decode()
    assert r.context["filtros"]["programa"] == "todos"
    assert 'data-prueba="pestanas-programa"' in html and 'id="programa-todos"' in html
    pestanas = {p["clave"]: p["pendientes"] for p in r.context["pestanas_programa"]}
    assert pestanas["CC"] >= 1 and pestanas["PS"] >= 1
    assert r.context["pendientes_todos"] == sum(pestanas.values())
    assert cc.folio in html and ps.folio in html

    r = client.post(ruta, {"programa": "PS", "alcance": "bandeja"}, HTTP_HX_REQUEST="true", HTTP_HX_TARGET="tabla-bandeja")
    html = r.content.decode()
    assert ps.folio in html and cc.folio not in html
    assert "PS · " in html and 'id="cuenta-prog-PS" hx-swap-oob="true"' in html
    # La pestaña se recuerda al volver a la bandeja; una clave inválida no rompe la lista.
    assert client.get(ruta).context["filtros"]["programa"] == "PS"
    assert client.get(ruta, {"programa": "invalido"}).context["filtros"]["programa"] == "PS"
    r = client.post(ruta, {"programa": "todos", "alcance": "bandeja"})
    assert cc.folio in r.content.decode() and ps.folio in r.content.decode()


def test_hu_8_5_programa_ordena_por_etapa_con_riel_y_conteo(client, usuarios, nueva_solicitud):
    tarde = nueva_solicitud(nombre="Predio Etapa Contrato")
    pronto = nueva_solicitud(nombre="Predio Etapa Recepción")
    medio = nueva_solicitud(nombre="Predio Etapa Dictamen")
    _a_estado(tarde, "contrato_en_delegacion")
    _a_estado(medio, "dictaminada")
    otro = nueva_solicitud(nombre="Predio Otro Programa")
    _a_otro_programa(otro, "PS")
    client.force_login(usuarios["del_amecameca"])
    ruta = reverse("nucleo:bandeja")

    r = client.post(ruta, {"programa": "CC", "alcance": "todos", "q": "Predio Etapa"})
    folios = [e.folio for e in r.context["expedientes"]]
    assert folios == [pronto.folio, medio.folio, tarde.folio]
    html = r.content.decode()
    assert html.count('data-prueba="separador-etapa"') == 3
    assert "Recepción · 1" in html and "Contrato · 1" in html and "ordenados por etapa" in html
    assert 'class="riel-mini"' in html and "<strong>Contrato</strong>" in html
    cuentas = {et["nombre"]: et["cuenta"] for et in r.context["etapas_bandeja"]}
    assert cuentas == {"Recepción": 1, "Dictamen": 1, "Contrato": 1, "Pagos": 0, "Ejecución": 0, "Cierre": 0}

    # Pulsar una etapa filtra la lista, pero el conteo sigue mostrando todas.
    r = client.post(ruta, {"programa": "CC", "alcance": "todos", "q": "Predio Etapa", "etapa": "3"})
    assert [e.folio for e in r.context["expedientes"]] == [tarde.folio]
    assert r.context["total_sin_etapa"] == 3 and r.context["etapas_bandeja"][0]["cuenta"] == 1

    # En «Todos» no hay separadores (orden por plazo) y otro orden elegido también los quita.
    r = client.post(ruta, {"programa": "todos", "alcance": "todos", "q": "Predio"})
    assert 'data-prueba="separador-etapa"' not in r.content.decode()
    r = client.post(ruta, {"programa": "CC", "alcance": "todos", "q": "Predio Etapa", "orden": "antiguos"})
    assert 'data-prueba="separador-etapa"' not in r.content.decode()


def test_hu_8_5_lista_espera_separa_dictamen_y_otras_esperas(client, usuarios, nueva_solicitud):
    espera = nueva_solicitud(nombre="Predio sin recurso")
    dictamen = nueva_solicitud(nombre="Predio con dictamen")
    aprobado = nueva_solicitud(nombre="Predio aprobado")
    _a_estado(espera, "lista_espera")
    _a_estado(dictamen, "dictaminada")
    _a_estado(aprobado, "aprobada")
    client.force_login(usuarios["del_amecameca"])
    ruta = reverse("nucleo:bandeja")
    filtros = {"programa": "CC", "alcance": "todos"}
    lista = client.post(ruta, filtros)
    assert [e.pk for e in lista.context["expedientes"]] == [dictamen.pk, espera.pk, aprobado.pk]
    assert lista.context["total_lista_espera"] == 1
    assert lista.context["etapas_bandeja"][1]["cuenta"] == 1
    assert "En espera · 1" in lista.content.decode()
    solo_dictamen = client.post(ruta, {**filtros, "etapa": "2"})
    assert [e.pk for e in solo_dictamen.context["expedientes"]] == [dictamen.pk]
    solo_lista = client.post(ruta, {**filtros, "etapa": "lista_espera", "alcance": "espera"},
                             HTTP_HX_REQUEST="true", HTTP_HX_TARGET="tabla-bandeja")
    fila, = solo_lista.context["expedientes"]
    assert fila.pk == espera.pk and fila.grupo_tarea == "En espera"
    assert fila.lugar_espera is None and "Lugar" not in fila.tarea_actual
    assert "Etapa lista_espera" not in solo_lista.content.decode()
    assert [e.pk for e in client.get(solo_lista.headers["HX-Replace-Url"]).context["expedientes"]] == [espera.pk]
    # Al reasignar pasa a Contrato y deja de contar en la lista.
    _a_estado(espera, "aprobada")
    final = client.post(ruta, filtros)
    assert final.context["total_lista_espera"] == 0
    assert final.context["etapas_bandeja"][2]["cuenta"] == 2
