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
