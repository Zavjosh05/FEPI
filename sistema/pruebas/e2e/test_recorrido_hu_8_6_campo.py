"""Recorrido Playwright móvil del Paso 19 (HU-8.6): técnico de campo marca vértices en mapa y ve tabla UTM 14N."""
from datetime import date

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from playwright.sync_api import expect

from nucleo.demo import cuadro_en_municipio
from nucleo.models import Ejercicio, Municipio, Tecnico, Usuario
from recepcion import servicios
from ..ayudantes_campo import responder_en_pagina

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


@pytest.mark.usefixtures("recepcion_en_marzo")   # fechas fijas de marzo (W-69 parte 2)
def test_hu_8_6_recorrido_movil_tecnico_campo(datos_e2e, page, live_server, contrasena):
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.filter(vigente=True, seleccionable=True).first()
    del_u = Usuario.objects.get(username="del_amecameca")
    tec_u = Usuario.objects.get(username="tec_amecameca")
    tec = Tecnico.objects.get(usuario=tec_u)
    tec.programas.add(cc.programa)

    from decimal import Decimal
    exp = servicios.registrar_solicitud(
        del_u,
        servicios.DatosSolicitud(
            ejercicio=cc, municipio=mun, nombre_predio="Predio Movil GPS",
            tipo_persona=tp, modalidad=mod, solicitante_nombre="Mario Campo",
            solicitante_tipo="fisica", localidad="Amecameca", superficie_solicitada_ha=Decimal("5.0000"),
            visita_tecnico=tec, visita_fecha=date(2026, 3, 25), visita_lugar="Cabecera Amecameca",
            poligono_predio_archivo=SimpleUploadedFile("predio.geojson", cuadro_en_municipio(mun, 5).geojson.encode()),
        ),
    )
    visita = exp.visitas_campo.first()

    # Viewport móvil (390 × 844) y login directo del técnico de campo (redirige a /campo/)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{live_server.url}/entrar/")
    page.fill("input[name='username']", "tec_amecameca")
    page.fill("input[name='password']", contrasena)
    page.click("button[type='submit']")
    page.wait_for_url("**/campo/**")
    expect(page.locator("[data-prueba='lista-visitas-campo']")).to_contain_text(exp.folio)

    page.click(f"[data-prueba='abrir-visita-{visita.pk}']")
    page.wait_for_selector("#mapa-campo[data-listo='1']")
    expect(page.locator("[data-prueba='btn-agregar-gps']")).to_be_visible()

    # Tocar 4 vértices en el mapa: debe llenar tabla con coordenadas WGS84 + UTM 14N y calcular superficie
    page.locator("#mapa-campo").scroll_into_view_if_needed()
    caja = page.locator("#mapa-campo").bounding_box()
    x0, y0 = caja["x"] + caja["width"] * 0.3, caja["y"] + caja["height"] * 0.3
    for dx, dy in [(0, 0), (80, 0), (80, 70), (0, 70)]:
        page.mouse.click(x0 + dx, y0 + dy)

    expect(page.locator("[data-prueba='tabla-vertices-campo'] tbody tr")).to_have_count(4)
    expect(page.locator("[data-prueba='tabla-vertices-campo']")).to_contain_text("E ")
    expect(page.locator("[data-prueba='resumen-superficie-campo']")).to_contain_text("Superficie calculada:")


@pytest.mark.usefixtures("recepcion_en_marzo")   # fechas fijas de marzo (W-69 parte 2)
def test_hu_8_6_recorrido_importar_csv_y_coordenada_utm(datos_e2e, page, live_server, contrasena, tmp_path):
    """B-01 · El técnico importa el CSV de puntos de los datos de prueba, agrega una coordenada en UTM 14N, ve el
    error junto al mapa con el vértice que falla y, al quitarlo, cierra la visita con la superficie esperada."""
    from decimal import Decimal

    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    del_u = Usuario.objects.get(username="del_amecameca")
    tec_u = Usuario.objects.get(username="tec_amecameca")
    tec = Tecnico.objects.get(usuario=tec_u)
    tec.programas.add(cc.programa)
    exp = servicios.registrar_solicitud(
        del_u,
        servicios.DatosSolicitud(
            ejercicio=cc, municipio=mun, nombre_predio="Paraje Los Pinos de Nexapa",
            tipo_persona=cc.tipos_persona.get(clave="fisica"),
            modalidad=cc.modalidades.filter(vigente=True, seleccionable=True).first(),
            solicitante_nombre="Mario Campo", solicitante_tipo="fisica", localidad="Amecameca",
            superficie_solicitada_ha=Decimal("10.0000"),
            visita_tecnico=tec, visita_fecha=date(2026, 3, 25), visita_lugar="Cabecera Amecameca",
            poligono_predio_archivo=SimpleUploadedFile("predio.geojson", cuadro_en_municipio(mun, 10).geojson.encode()),
        ),
    )
    visita = exp.visitas_campo.first()
    csv = tmp_path / "puntos_visita_tecnica_amecameca.csv"
    csv.write_text(
        "vertice,latitud_wgs84,longitud_wgs84\n"
        "V1,19.119914,-98.745027\nV2,19.119914,-98.742021\nV3,19.122770,-98.742021\nV4,19.122770,-98.745027\n",
        encoding="utf-8",
    )

    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{live_server.url}/entrar/")
    page.fill("input[name='username']", "tec_amecameca")
    page.fill("input[name='password']", contrasena)
    page.click("button[type='submit']")
    page.wait_for_url("**/campo/**")
    page.goto(f"{live_server.url}/campo/visita/{visita.pk}/")
    page.wait_for_selector("#mapa-campo[data-listo='1']")

    page.set_input_files("[data-prueba='input-importar-poligono']", str(csv))
    filas = page.locator("[data-prueba='tabla-vertices-campo'] tbody tr")
    expect(filas).to_have_count(4)

    # Coordenada UTM 14N lejos del predio (fuera de Amecameca): el error dice qué vértice falla
    page.select_option("#id_sistema_coord", "utm")
    page.fill("#id_coord_a", "430000")
    page.fill("#id_coord_b", "2160000")
    page.click("[data-prueba='btn-agregar-coordenada']")
    expect(filas).to_have_count(5)
    responder_en_pagina(page)
    page.click("[data-prueba='btn-cerrar-visita']")
    expect(page.locator("[data-prueba='errores-campo']")).to_contain_text("El vértice V5")
    expect(filas).to_have_count(5)  # los vértices capturados se conservan

    filas.nth(4).locator("button").click()
    expect(filas).to_have_count(4)
    responder_en_pagina(page)
    page.click("[data-prueba='btn-cerrar-visita']")
    expect(page.locator("[data-prueba='visita-cerrada']")).to_be_visible()
    visita.refresh_from_db()
    assert visita.poligono is not None
    assert abs(float(visita.poligono.superficie_ha) - 9.9881) < 0.05


def test_hu_1_3_el_boton_de_la_visita_dice_si_publica_o_asigna(datos_e2e, page, live_server, entrar):
    """RU-19: el botón nombra lo que va a pasar según quién hará la visita, sin cambiar lo que se exige del terreno."""
    from decimal import Decimal

    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    exp = servicios.registrar_solicitud(
        Usuario.objects.get(username="del_amecameca"),
        servicios.DatosSolicitud(
            ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Predio en cola",
            tipo_persona=cc.tipos_persona.get(clave="fisica"),
            modalidad=cc.modalidades.filter(vigente=True, seleccionable=True).first(),
            solicitante_nombre="Mario Campo", solicitante_tipo="fisica", localidad="Amecameca",
            superficie_solicitada_ha=Decimal("5.0000"),
        ),
    )
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=ubicacion")
    boton = page.locator("[data-prueba=form-asignar-visita] button[type=submit]")
    expect(boton).to_have_text("Asignar visita de campo")
    page.check("#modo-visita-cola")
    expect(boton).to_have_text("Publicar en la cola")
    page.check("#modo-visita-tecnico")
    expect(boton).to_have_text("Asignar visita de campo")
