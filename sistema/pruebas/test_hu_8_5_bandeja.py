"""HU-8.5 · Después de tomar o asignar se recupera la misma lista dentro de la sesión."""
from django.urls import reverse


def test_hu_8_5_paginacion_y_regreso_por_sesion(client, usuarios, nueva_solicitud, monkeypatch):
    from nucleo import asignacion

    cfg = {**asignacion.config_asignacion(), "paginacion_bandeja": 1}
    monkeypatch.setattr(asignacion, "config_asignacion", lambda: cfg)
    nueva_solicitud(nombre="Prueba Reservada Uno")
    dos = nueva_solicitud(nombre="Prueba Reservada Dos")
    nueva_solicitud(nombre="Otro predio")
    client.force_login(usuarios["del_amecameca"])
    ruta = reverse("nucleo:bandeja")
    r = client.post(ruta, {"q": "Reservada", "programa": "CC", "orden": "antiguos", "alcance": "todos"},
                    HTTP_HX_REQUEST="true", HTTP_HX_TARGET="tabla-bandeja")
    assert r.context["total"] == 2
    url = r.headers["HX-Replace-Url"]
    assert "Reservada" not in url and "q=" not in url and b"q=Reservada" not in r.content
    pagina = client.get(url + "&pagina=2")
    assert [e.pk for e in pagina.context["expedientes"]] == [dos.pk]
    volver = {"vista": pagina.context["vista"], "pagina": "2"}
    r = client.post(reverse("nucleo:tomar_expediente", args=[dos.folio]), volver)
    assert "Reservada" not in r.url and "q=" not in r.url
    respuesta = client.get(r.url)
    assert respuesta.context["pagina"].number == 2 and respuesta.context["total"] == 2
    assert respuesta.context["expedientes"][0].asignacion_actual.responsable == usuarios["del_amecameca"]
    assert respuesta.context["filtros"]["q"] == "Reservada"
    # El mismo enlace no revela el texto en otra sesión.
    client.logout()
    client.force_login(usuarios["tit_amecameca"])
    assert client.get(r.url).context["filtros"]["q"] == ""


def test_hu_8_5_asignacion_sin_vista_vuelve_a_bandeja(client, usuarios, nueva_solicitud):
    exp = nueva_solicitud()
    client.force_login(usuarios["tit_amecameca"])
    r = client.post(reverse("nucleo:asignar_expediente", args=[exp.folio]),
                    {"modo": "automatica", "vista": "caducada", "next": "otra-pantalla/"})
    assert r.url == reverse("nucleo:bandeja")
    assert exp.asignaciones.get(vigente=True).unidad == usuarios["tit_amecameca"].unidad


def test_hu_8_5_pestanas_simples_paginan_sin_escribir_en_sesion(client, usuarios, nueva_solicitud, monkeypatch):
    from nucleo import asignacion

    cfg = {**asignacion.config_asignacion(), "paginacion_bandeja": 1}
    monkeypatch.setattr(asignacion, "config_asignacion", lambda: cfg)
    nueva_solicitud()
    nueva_solicitud()
    client.force_login(usuarios["del_amecameca"])
    ruta = reverse("nucleo:bandeja")
    for alcance in ("bandeja", "todos"):
        inicial = client.get(ruta, {"alcance": alcance} if alcance == "todos" else {})
        assert inicial.context["pagina"].has_next()
        segunda = client.get(ruta, {"vista": inicial.context["vista"], "pagina": "2"})
        assert segunda.context["filtros"]["alcance"] == alcance
        assert segunda.context["pagina"].number == 2
        assert "vistas_bandeja" not in client.session
    exp = segunda.context["expedientes"][0]
    volver = {"vista": segunda.context["vista"], "pagina": "2"}
    r = client.post(reverse("nucleo:tomar_expediente", args=[exp.folio]), volver, follow=True)
    assert r.context["pagina"].number == 2 and r.context["filtros"]["alcance"] == "todos"
    assert "vistas_bandeja" not in client.session
    assert client.get(ruta, {"vista": "unidad"}).context["filtros"]["alcance"] == "mios"


def test_hu_8_5_tareas_regreso_y_siguiente_tras_tomar(client, usuarios, nueva_solicitud):
    a = nueva_solicitud(nombre="Trámite norte")
    b = nueva_solicitud(nombre="Trámite sur")
    client.force_login(usuarios["del_amecameca"])
    ruta = reverse("nucleo:bandeja")
    cola = client.post(ruta, {"q": "Trámite", "alcance": "cola", "orden": "antiguos"})
    filas = cola.context["expedientes"]
    assert [f.pk for f in filas] == [a.pk, b.pk]
    assert all(f.grupo_tarea == "Falta asignar" for f in filas)
    detalle = client.get(filas[0].abrir_desde_lista)
    volver = detalle.context["volver_resultados"]
    siguiente = detalle.context["siguiente_resultado"]
    assert "q=" not in volver + siguiente
    assert client.get(siguiente).url == filas[1].abrir_desde_lista
    client.post(reverse("nucleo:tomar_expediente", args=[a.folio]))
    assert client.get(volver).context["total"] == 1
    assert b.folio in client.get(siguiente).url
    propias = client.get(ruta, {"alcance": "actuar"}).context["expedientes"]
    assert [(f.pk, f.grupo_tarea) for f in propias] == [(a.pk, "Puedo actuar")]
    client.logout()
    client.force_login(usuarios["del_toluca"])
    assert client.get(siguiente).status_code == 200
    assert client.get(volver).context["total"] == 0


def test_hu_8_5_entrega_propia_con_acuse_y_espera(client, usuarios, cc):
    from .fixtures_m2 import registrar_validada

    exp = registrar_validada(usuarios, cc)
    client.force_login(usuarios["del_amecameca"])
    ruta = reverse("nucleo:bandeja")
    enviados = client.get(ruta, {"alcance": "enviados"})
    fila, = enviados.context["expedientes"]
    assert fila.grupo_tarea == "En espera" and fila.ultimo_envio.tipo == "envio"
    acuse = fila.ultimo_envio.acuse.folio
    assert acuse in enviados.content.decode()
    detalle = client.get(fila.abrir_desde_lista)
    assert detalle.context["entrega"].acuse.folio == acuse
    assert client.get(ruta, {"alcance": "espera"}).context["total"] == 1
    client.force_login(usuarios["tit_amecameca"])
    assert not client.get(ruta, {"alcance": "enviados"}).context["total"]


def test_hu_8_5_asignacion_desde_bandeja_respeta_permisos_y_version(client, usuarios, nueva_solicitud):
    from nucleo.models import EtapaAsignacion

    exp = nueva_solicitud()
    titular, personal = usuarios["tit_amecameca"], usuarios["del_amecameca"]
    ruta = reverse("nucleo:asignar_expediente", args=[exp.folio])
    primera = {"modo": "automatica", "etapa": EtapaAsignacion.RECEPCION, "vigente": ""}
    client.force_login(personal)
    assert client.post(ruta, primera).status_code == 403
    assert not exp.asignaciones.exists()
    client.force_login(titular)
    client.post(ruta, {**primera, "etapa": EtapaAsignacion.VISITA})
    assert not exp.asignaciones.exists()
    client.post(ruta, {"responsable": usuarios["del_toluca"].pk})
    assert not exp.asignaciones.exists()
    client.post(ruta, {"responsable": personal.pk, "vigente": ""})
    original = exp.asignaciones.get(vigente=True)
    assert original.responsable == personal

    # Una pestaña vieja no puede repartir de nuevo ni reasignar sin motivo.
    client.post(ruta, primera)
    client.post(ruta, {"responsable": titular.pk, "vigente": original.pk})
    assert exp.asignaciones.get(vigente=True) == original
    cambio = {"responsable": titular.pk, "vigente": original.pk, "motivo": "Cambio de turno"}
    client.post(ruta, cambio)
    nueva = exp.asignaciones.get(vigente=True)
    assert nueva.responsable == titular
    client.post(ruta, {**cambio, "responsable": personal.pk})
    assert exp.asignaciones.get(vigente=True) == nueva
    assert exp.asignaciones.count() == 2
