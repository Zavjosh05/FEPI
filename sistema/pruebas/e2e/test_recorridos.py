"""Recorridos de Playwright, uno por historia, con capturas en documentacion/3_sprints/sprint_1/capturas/."""
import json
import re

import pytest
from playwright.sync_api import expect

from nucleo.demo import cargar_demo, completar_requisitos, cuadro_en_municipio
from nucleo.models import Ejercicio, Expediente, Municipio, Usuario
from recepcion import servicios
from ..ayudantes_campo import responder_en_pagina


def _solicitud(usuario="del_amecameca", municipio="Amecameca", refrendo=False, nombre="Predio La Joya"):
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    datos = servicios.DatosSolicitud(
        ejercicio=cc, municipio=Municipio.objects.get(nombre=municipio), nombre_predio=nombre,
        tipo_persona=cc.tipos_persona.get(clave="fisica"), modalidad=cc.modalidades.get(clave="reforestacion"),
        solicitante_nombre="Silvia Romero Ávila", solicitante_tipo="fisica", es_refrendo=refrendo,
    )
    return servicios.registrar_solicitud(Usuario.objects.get(username=usuario), datos)


def _elegir(page, selector, patron):
    """Elige la opción cuyo texto coincide con la expresión regular (select_option pide texto exacto)."""
    sel = page.locator(selector)
    actual = sel.input_value()
    usa_htmx = bool(sel.get_attribute("hx-post"))
    opciones = page.locator(f"{selector} option").all()
    for o in opciones:
        if re.search(patron, o.inner_text()):
            nuevo = o.get_attribute("value")
            if usa_htmx and nuevo != actual:
                with page.expect_response(lambda r: "/registrar/campos/" in r.url):
                    page.select_option(selector, nuevo)
            else:
                page.select_option(selector, nuevo)
            return
    raise AssertionError(f"No hay opción {patron} en {selector}")


def test_hu_1_1_recorrido_registro_de_la_solicitud(datos_e2e, page, live_server, entrar, captura, tmp_path):
    cargar_demo()
    page.goto(f"{live_server.url}/entrar/")
    captura("hu_1_1_01_inicio_de_sesion")
    entrar("del_amecameca")
    expect(page.locator("[data-prueba=unidad]")).to_contain_text("Amecameca")
    captura("hu_1_1_02_bandeja_delegacion")

    page.click("text=Registrar solicitud >> nth=0")
    page.wait_for_url("**/recepcion/registrar/")
    # Al cambiar de programa se conserva la captura y solo se refrescan los campos.
    iniciales = Expediente.objects.count()
    correo = "ventanilla@example.invalid"
    page.fill("#id_correo", correo)
    for programa in ("PEG", "CC"):
        ejercicio = Ejercicio.objects.get(programa__clave=programa, anio=2026)
        # Se espera a que htmx procese el formulario recién cambiado: si se elige antes, el cambio no llega a la petición.
        page.wait_for_function("() => { const s = document.querySelector('#id_ejercicio');"
                               " return !!(s && s['htmx-internal-data'] && s['htmx-internal-data'].initHash); }")
        with page.expect_response(lambda respuesta: "/registrar/campos/" in respuesta.url) as recarga:
            page.select_option("#id_ejercicio", str(ejercicio.pk))
        assert recarga.value.status == 200 and recarga.value.request.method == "POST"
        assert recarga.value.url == f"{live_server.url}/recepcion/registrar/campos/"
        expect(page.locator("[data-prueba=persona-beneficiaria]")).to_have_count(int(programa == "PEG"))
        expect(page.locator("#id_correo")).to_have_value(correo)
    assert Expediente.objects.count() == iniciales
    _elegir(page, "#id_tipo_persona", "Persona física")
    _elegir(page, "#id_modalidad", "Reforestación")
    page.select_option("#id_calidad_juridica", "propietario")
    page.fill("#id_nombre_predio", "Predio Tepetlixpa Alto")
    page.fill("#id_localidad", "Tepetlixpa Centro")
    page.fill("#id_superficie_solicitada_ha", "4.5")
    page.fill("#id_solicitante_nombre", "Teresa Aguilar Montiel")
    page.fill("#id_curp", "AUMT750210MMCGNR08")
    page.fill("#id_telefono", "5979781122")
    page.fill("input[name=seg_ben_nombre]", "Carlos")
    page.fill("input[name=seg_ben_primer_apellido]", "Aguilar")
    page.fill("input[name=f502_nombres]", "Teresa")
    page.fill("input[name=f502_primer_apellido]", "Aguilar")
    page.fill("input[name=f502_segundo_apellido]", "Montiel")
    page.fill("input[name=f502_fecha_nacimiento]", "1975-02-10")
    page.select_option("select[name=f502_sexo]", "M")
    page.select_option("select[name=f502_estado_civil]", "casado")
    page.select_option("select[name=f502_grado_estudios]", "bachillerato")
    page.select_option("select[name=f502_entidad_nacimiento]", "MC")
    page.select_option("select[name=f502_tipo_identificacion]", "INE")
    page.fill("input[name=f502_folio_identificacion]", "INE-750210")
    page.fill("input[name=f502_telefono_celular]", "5979781122")
    page.fill("input[name=f502_correo]", "teresa.aguilar@example.com")
    page.fill("input[name=f502_dom_calle]", "Hidalgo")
    page.fill("input[name=f502_dom_num_ext]", "14")
    page.fill("input[name=f502_dom_entre_calle]", "Juárez")
    page.fill("input[name=f502_dom_y_calle]", "Morelos")
    page.fill("input[name=f502_dom_referencia]", "Junto al parque")
    with page.expect_response(lambda r: "/registrar/colonias/" in r.url and r.status == 200):
        page.fill("input[name=f502_dom_cp]", "56880")
    page.select_option("#id_f502_dom_colonia_select", "Tepetlixpa")
    page.fill("input[name=f502_dom_localidad]", "Tepetlixpa")
    page.fill("input[name=f502_dom_municipio]", "Tepetlixpa")
    page.check("#id_f502_aviso")
    page.fill("input[name=din_sup_reforestacion_ha]", "4.5")
    page.fill("input[name=din_anio_establecimiento]", "2020")
    page.check("#id_declaratoria")
    from django.utils import timezone
    hoy_iso = timezone.localdate().isoformat()
    if page.locator("#fdoc_reg_CC-REQ-07").count():
        page.fill("#fdoc_reg_CC-REQ-07", hoy_iso)
    doc_pdf = tmp_path / "requisito.pdf"
    from nucleo.demo import _pdf_demo
    doc_pdf.write_bytes(_pdf_demo("Documento obligatorio"))
    for inp in page.locator("#tabla-documentos-registro tr.req-obligatorio input[type=file]").all():
        inp.set_input_files(str(doc_pdf))
    # A-05 (P-73): la lista solo muestra los municipios de la Delegación; el buscador indica la DRF de otro municipio.
    opciones_mun = page.locator("#id_municipio").evaluate("s => [...s.options].map(o => o.text.trim())")
    assert "Toluca" not in opciones_mun
    page.click("[data-prueba=enlace-otro-municipio]")
    with page.expect_response(lambda r: "/registrar/buscar-delegacion/" in r.url and r.status == 200):
        page.fill("#id_buscar_otro_municipio", "Toluca")
    expect(page.locator("#resultado-otro-municipio")).to_contain_text("Delegación Regional Forestal Toluca")
    captura("hu_1_1_03_registro_municipio_de_otra_delegacion")
    captura("hu_1_1_04_registro_rechazado")

    _elegir(page, "#id_municipio", "^Tepetlixpa")
    expect(page.locator("#delegacion-municipio")).to_contain_text("Delegación Regional Forestal Amecameca")
    expect(page.locator("[data-prueba=boton-registrar-solicitud]")).to_be_enabled()
    for inp in page.locator("#tabla-documentos-registro tr.req-obligatorio input[type=file]").all():
        inp.set_input_files(str(doc_pdf))
    if page.locator("#fdoc_reg_CC-REQ-07").count():
        page.fill("#fdoc_reg_CC-REQ-07", hoy_iso)
    page.click("[data-prueba=boton-registrar-solicitud]")
    page.wait_for_url("**/recepcion/expediente/**")
    expect(page.locator(".alert-success")).to_contain_text("Acuse")
    expect(page.locator("[data-prueba=acuse-recepcion]")).to_be_visible()
    expect(page.locator("[data-prueba=imprimir-acuse-recepcion]")).to_be_visible()
    captura("hu_1_1_05_solicitud_registrada_con_acuse")
    exp = Expediente.objects.get(predio__nombre="Predio Tepetlixpa Alto")
    assert exp.acuses.filter(tipo="recepcion").exists()

    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{live_server.url}/bandeja/")
    captura("hu_1_1_06_bandeja_movil")


def test_hu_1_1_el_mapa_del_registro_se_conserva_al_cambiar_de_programa(datos_e2e, page, live_server, entrar):
    """P-43 / Z-02 / ME-02: tras el reemplazo HTMX del formulario al cambiar de programa, el mapa Leaflet conserva
    la clase leaflet-container, vuelve a dibujar el contorno del municipio y conserva el texto informativo en
    programas con polígono; en PEG no se muestra el mapa y al regresar a CC reaparece."""
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/")

    _elegir(page, "#id_municipio", "^Amecameca")
    mapa = page.locator("#mapa-municipio-registro")
    info = page.locator("#mapa-municipio-info")
    expect(mapa).to_have_class(re.compile(r"\bleaflet-container\b"))
    expect(info).to_contain_text("Municipio marcado: Amecameca")
    expect(mapa.locator(".leaflet-overlay-pane svg path")).to_have_count(1)

    def _cambiar_programa(clave_programa):
        ejercicio = Ejercicio.objects.get(programa__clave=clave_programa, anio=2026)
        page.wait_for_function(
            "() => { const s = document.querySelector('#id_ejercicio');"
            " return !!(s && s['htmx-internal-data'] && s['htmx-internal-data'].initHash); }"
        )
        with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
            page.select_option("#id_ejercicio", str(ejercicio.pk))

    for clave_programa in ("MFS", "PS"):
        _cambiar_programa(clave_programa)
        expect(mapa).to_have_class(re.compile(r"\bleaflet-container\b"))
        expect(info).to_contain_text("Municipio marcado: Amecameca")
        expect(mapa.locator(".leaflet-overlay-pane svg path")).to_have_count(1)
        page.wait_for_function(
            "() => { const d = document.getElementById('mapa-municipio-registro');"
            " return !!(d && d._mapaRegistro && d._mapaRegistro.getZoom() > 8); }"
        )

    # ME-02: en PEG no se pinta el mapa, pero el selector de municipio permanece
    _cambiar_programa("PEG")
    expect(mapa).to_have_count(0)
    expect(page.locator("#id_municipio")).to_have_count(1)

    # Al volver a CC, el mapa reaparece con leaflet-container y el contorno de Amecameca
    _cambiar_programa("CC")
    expect(mapa).to_have_class(re.compile(r"\bleaflet-container\b"))
    expect(info).to_contain_text("Municipio marcado: Amecameca")
    expect(mapa.locator(".leaflet-overlay-pane svg path")).to_have_count(1)
    page.wait_for_function(
        "() => { const d = document.getElementById('mapa-municipio-registro');"
        " return !!(d && d._mapaRegistro && d._mapaRegistro.getZoom() > 8); }"
    )


def test_hu_1_1_conserva_archivos_y_datos_tras_error_de_registro_y_recarga_htmx(
        datos_e2e, page, live_server, entrar, tmp_path):
    """P-47: al fallar el registro (certificado e.firma autofirmado) o al recargar el formulario con HTMX,
    los archivos adjuntos de requisitos y los datos capturados se conservan sin volver a subirlos."""
    from django.utils import timezone
    from nucleo import firma_electronica
    from nucleo.demo import _pdf_demo

    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/")

    _elegir(page, "#id_tipo_persona", "Persona física")
    _elegir(page, "#id_modalidad", "Reforestación")
    page.select_option("#id_calidad_juridica", "propietario")
    page.fill("#id_nombre_predio", "Predio Conserva Archivos")
    page.fill("#id_localidad", "Amecameca Centro")
    page.fill("#id_superficie_solicitada_ha", "5.0")
    page.fill("#id_solicitante_nombre", "Teresa Aguilar Montiel")
    page.fill("#id_curp", "AUMT750210MMCGNR08")
    page.fill("#id_telefono", "5979781122")
    page.fill("#id_correo", "teresa.conserva@example.com")
    page.fill("input[name=seg_ben_nombre]", "Carlos")
    page.fill("input[name=seg_ben_primer_apellido]", "Aguilar")
    page.fill("input[name=f502_nombres]", "Teresa")
    page.fill("input[name=f502_primer_apellido]", "Aguilar")
    page.fill("input[name=f502_segundo_apellido]", "Montiel")
    page.fill("input[name=f502_fecha_nacimiento]", "1975-02-10")
    page.select_option("select[name=f502_sexo]", "M")
    page.select_option("select[name=f502_estado_civil]", "casado")
    page.select_option("select[name=f502_grado_estudios]", "bachillerato")
    page.select_option("select[name=f502_entidad_nacimiento]", "MC")
    page.select_option("select[name=f502_tipo_identificacion]", "INE")
    page.fill("input[name=f502_folio_identificacion]", "INE-750210")
    page.fill("input[name=f502_telefono_celular]", "5979781122")
    page.fill("input[name=f502_correo]", "teresa.conserva@example.com")
    page.fill("input[name=f502_dom_calle]", "Hidalgo")
    page.fill("input[name=f502_dom_num_ext]", "14")
    page.fill("input[name=f502_dom_entre_calle]", "Juárez")
    page.fill("input[name=f502_dom_y_calle]", "Morelos")
    page.fill("input[name=f502_dom_referencia]", "Junto al parque")
    with page.expect_response(lambda r: "/registrar/colonias/" in r.url and r.status == 200):
        page.fill("input[name=f502_dom_cp]", "56900")
    page.select_option("#id_f502_dom_colonia_select", "Amecameca Centro")
    page.fill("input[name=f502_dom_localidad]", "Amecameca")
    page.fill("input[name=f502_dom_municipio]", "Amecameca")
    page.check("#id_f502_aviso")
    page.fill("input[name=din_sup_reforestacion_ha]", "5.0")
    page.fill("input[name=din_anio_establecimiento]", "2020")
    page.check("#id_declaratoria")

    hoy_iso = timezone.localdate().isoformat()
    if page.locator("#fdoc_reg_CC-REQ-07").count():
        page.fill("#fdoc_reg_CC-REQ-07", hoy_iso)

    doc_pdf = tmp_path / "requisito_conservado.pdf"
    doc_pdf.write_bytes(_pdf_demo("Documento obligatorio conservado"))
    inputs_oblig = page.locator("#tabla-documentos-registro tr.req-obligatorio input[type=file]")
    total_oblig = inputs_oblig.count()
    assert total_oblig > 0
    for inp in inputs_oblig.all():
        inp.set_input_files(str(doc_pdf))

    # 1. Al cambiar representante legal (recarga HTMX) los archivos ya elegidos se conservan.
    page.wait_for_function(
        "() => { const c = document.querySelector('#id_con_representante_legal');"
        " return !!(c && c['htmx-internal-data'] && c['htmx-internal-data'].initHash); }"
    )
    with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
        page.check("#id_con_representante_legal")
    expect(page.locator("#id_representante_curp")).to_be_visible()
    page.wait_for_function(
        "() => { const c = document.querySelector('#id_con_representante_legal');"
        " return !!(c && c['htmx-internal-data'] && c['htmx-internal-data'].initHash); }"
    )
    with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
        page.uncheck("#id_con_representante_legal")
    expect(page.locator("#id_representante_curp")).to_have_count(0)
    page.wait_for_function(
        "() => Array.from(document.querySelectorAll('#tabla-documentos-registro tr.req-obligatorio input[type=file]'))"
        ".every(i => i.files && i.files.length === 1 && i.files[0].name === 'requisito_conservado.pdf')"
    )

    # 2. Se elige municipio correcto y un certificado e.firma autofirmado (inválido).
    _elegir(page, "#id_municipio", "^Amecameca")
    expect(page.locator("#delegacion-municipio")).to_contain_text("Delegación Regional Forestal Amecameca")
    cer_auto, key_auto, _ = firma_electronica.generar_efirma_prueba(
        nombre="LAURA MENDOZA RUIZ", rfc="MERL820418AB1", contrasena="ClaveAuto123", autofirmado=True,
    )
    cer_path = tmp_path / "autofirmado.cer"
    key_path = tmp_path / "autofirmado.key"
    cer_path.write_bytes(cer_auto)
    key_path.write_bytes(key_auto)
    page.locator("#id_firma_cer").set_input_files(str(cer_path))
    page.locator("#id_firma_key").set_input_files(str(key_path))
    page.fill("#id_firma_contrasena", "ClaveAuto123")

    with page.expect_response(lambda r: r.url.endswith("/recepcion/registrar/") and r.status == 422):
        page.click("[data-prueba=boton-registrar-solicitud]")

    alerta = page.locator("#mensajes [data-prueba='aviso-flotante-errores']")
    expect(alerta).to_contain_text("autofirmado")
    expect(alerta).to_contain_text("Sus datos y archivos seleccionados se conservan")

    # Todos los archivos de requisitos y los datos del formulario siguen ahí sin volver a cargarlos.
    conservados_error = page.evaluate(
        "() => Array.from(document.querySelectorAll('#tabla-documentos-registro tr.req-obligatorio input[type=file]'))"
        ".every(i => i.files && i.files.length === 1 && i.files[0].name === 'requisito_conservado.pdf')"
    )
    assert conservados_error is True
    expect(page.locator("#id_nombre_predio")).to_have_value("Predio Conserva Archivos")

    # 3. Se quitan únicamente los archivos de e.firma con el botón «×» y se reenvía SIN volver a subir requisitos.
    page.locator("#id_firma_cer").locator("xpath=..").locator("button[aria-label='Quitar archivo']").click()
    page.locator("#id_firma_key").locator("xpath=..").locator("button[aria-label='Quitar archivo']").click()
    page.fill("#id_firma_contrasena", "")

    page.click("[data-prueba=boton-registrar-solicitud]")
    page.wait_for_url("**/recepcion/expediente/**")
    expect(page.locator(".alert-success")).to_contain_text("Acuse")
    exp = Expediente.objects.get(predio__nombre="Predio Conserva Archivos")
    assert exp.acuses.filter(tipo="recepcion").exists()
    assert exp.revisiones.filter(estado="entregado", documento__isnull=False).count() == total_oblig


def test_hu_1_1_avisa_si_el_archivo_del_requisito_no_es_el_solicitado(datos_e2e, page, live_server, entrar):
    """Al elegir el archivo del polígono del terreno (MFS-REQ-17: Shapefile .zip, GeoJSON o KML) se revisa en el
    navegador que sea del tipo pedido: un PDF, un PDF renombrado a .kml o un .zip sin .shp se quitan con un aviso;
    un GeoJSON correcto se conserva sin aviso."""
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/")
    ejercicio = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    page.wait_for_function("() => { const s = document.querySelector('#id_ejercicio');"
                           " return !!(s && s['htmx-internal-data'] && s['htmx-internal-data'].initHash); }")
    with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
        page.select_option("#id_ejercicio", str(ejercicio.pk))
    with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
        _elegir(page, "#id_tipo_persona", "^Persona física")
    with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
        _elegir(page, "#id_modalidad", r"^ETF 1\.")
    fila = page.locator('tr[data-req-clave="MFS-REQ-17"]')
    campo = fila.locator('input[name="doc_archivo_MFS-REQ-17"]')
    expect(fila.locator('input[name="doc_archivo_MFS-REQ-17"][data-archivo="1"]')).to_have_count(1)
    aviso = fila.locator("[data-prueba=aviso-archivo]")
    archivos_en_campo = 'el => el.files.length'

    pdf_falso = b"%PDF-1.4\n%%EOF\n"
    zip_sin_shp = b"PK\x03\x04" + b"croquis.pdf" + bytes(40)
    casos = [
        ({"name": "terreno.pdf", "mimeType": "application/pdf", "buffer": pdf_falso}, "extensión «.pdf»"),
        ({"name": "terreno.kml", "mimeType": "application/vnd.google-earth.kml+xml", "buffer": pdf_falso},
         "su contenido no es un KML"),
        ({"name": "terreno.zip", "mimeType": "application/zip", "buffer": zip_sin_shp},
         "no contiene un Shapefile (.shp)"),
    ]
    for archivo, motivo in casos:
        campo.set_input_files(archivo)
        expect(aviso).to_be_visible()
        expect(aviso).to_contain_text(f"«{archivo['name']}» no corresponde a lo solicitado")
        expect(aviso).to_contain_text(motivo)
        expect(aviso).to_contain_text("GeoJSON (.geojson)")
        assert campo.evaluate(archivos_en_campo) == 0
        expect(fila.locator(".input-group span.form-control")).to_have_text("Ningún archivo seleccionado")

    geojson = json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": {
        "type": "Polygon", "coordinates": [[[-98.75, 19.12], [-98.74, 19.12], [-98.74, 19.13], [-98.75, 19.12]]]}}]})
    campo.set_input_files({"name": "terreno.geojson", "mimeType": "application/geo+json", "buffer": geojson.encode()})
    expect(fila.locator(".input-group span.form-control")).to_have_text("terreno.geojson")
    expect(aviso).to_have_count(0)
    page.wait_for_timeout(300)  # la lectura del contenido es asíncrona: el archivo correcto debe seguir elegido
    assert campo.evaluate(archivos_en_campo) == 1
    expect(aviso).to_have_count(0)


def test_hu_1_2_recorrido_revision_y_envio(datos_e2e, page, live_server, entrar, captura, tmp_path):
    exp = _solicitud()
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=requisitos")
    expect(page.locator("[data-prueba=boton-enviar]")).to_be_disabled()
    captura("hu_1_2_01_requisitos_sin_revisar")

    curp = exp.revisiones.get(requisito__clave="CC-REQ-08")
    fila = page.locator(f"#req-{curp.pk}")
    archivo = tmp_path / "curp.pdf"
    from nucleo.demo import pdf_prueba
    archivo.write_bytes(pdf_prueba("CURP"))
    fila.locator("button:has-text('Revisar')").click()
    fila.locator("select[name=estado]").select_option("entregado")
    fila.locator("input[name=archivo]").set_input_files(str(archivo))
    fila.locator("button:has-text('Guardar')").click()
    expect(page.locator(f"#req-{curp.pk} [data-prueba=estado-req]")).to_have_text("Entregado")
    # U09: la Solicitud Única, el FO-PB-502 y la declaratoria (generados por el sistema) ya cuentan como entregados.
    expect(page.locator("[data-prueba=panel-envio]")).to_contain_text("4 entregados")
    captura("hu_1_2_02_requisito_entregado_htmx")

    completar_requisitos(Usuario.objects.get(username="del_amecameca"), exp)
    page.reload()
    expect(page.locator("[data-prueba=boton-enviar]")).to_be_enabled()
    captura("hu_1_2_03_expediente_completo")
    page.click("[data-prueba=boton-enviar]")
    page.wait_for_url("**pestana=documentos")
    expect(page.locator("#tabla-acuses")).to_contain_text("envío del expediente digital")
    captura("hu_1_2_04_envio_con_acuse")

    entrar("dir_drff")
    expect(page.locator("#tabla-bandeja")).to_contain_text(exp.folio)
    captura("hu_1_2_05_bandeja_direccion")


def _entrar_tecnico(page, live_server, contrasena, usuario="tec_amecameca"):
    page.context.clear_cookies()
    page.goto(f"{live_server.url}/entrar/")
    page.fill("#id_username", usuario)
    page.fill("#id_password", contrasena)
    page.click("button[type=submit]")
    page.wait_for_url("**/campo/**")


def _terreno_y_tecnico(exp):
    """Terreno declarado geográfico cargado y técnico de Amecameca habilitado para el programa."""
    from django.core.files.uploadedfile import SimpleUploadedFile

    from nucleo.demo import cuadro_en_municipio
    from nucleo.models import Tecnico

    servicios.subir_terreno_declarado(
        Usuario.objects.get(username="del_amecameca"), exp,
        SimpleUploadedFile("terreno_declarado.geojson", cuadro_en_municipio(exp.predio.municipio, 4).geojson.encode()),
    )
    tec = Tecnico.objects.get(usuario__username="tec_amecameca")
    tec.programas.add(exp.programa)
    return tec


@pytest.mark.usefixtures("recepcion_en_marzo")   # fechas fijas de marzo (W-69 parte 2)
def test_hu_1_3_recorrido_ubicacion_del_predio(datos_e2e, page, live_server, entrar, captura, contrasena):
    """B-03 (W-51): «Ubicación» es de consulta y asignación; el polígono lo levanta el técnico en /campo/ (partiendo
    del terreno declarado) y la corrección se pide con su motivo, que le llega precargado al técnico."""
    exp = _solicitud()
    tec = _terreno_y_tecnico(exp)
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=ubicacion")
    page.wait_for_selector("#mapa[data-listo='1']")
    expect(page.locator(".leaflet-pm-icon-polygon")).to_have_count(0)
    expect(page.locator("#form-poligono")).to_have_count(0)
    captura("hu_1_3_01_ubicacion_sin_poligono")

    form = page.locator("[data-prueba=form-asignar-visita]")
    form.locator("select[name=tecnico]").select_option(str(tec.pk))
    form.locator("input[name=fecha_programada]").fill("2026-03-20")
    form.locator("input[name=lugar_reunion]").fill("Cabecera municipal de Amecameca")
    form.locator("button[type=submit]").click()
    expect(page.locator("[data-prueba=estado-visita]")).to_contain_text(tec.nombre)
    expect(page.locator("[data-prueba=form-resultado-visita]")).to_have_count(0)
    captura("hu_1_3_02_visita_asignada")
    visita = exp.visitas_campo.get()

    _entrar_tecnico(page, live_server, contrasena)
    page.goto(f"{live_server.url}/campo/visita/{visita.pk}/")
    page.wait_for_selector("#mapa-campo[data-listo='1']")
    page.click("[data-prueba=btn-usar-terreno]")
    expect(page.locator("[data-prueba='tabla-vertices-campo'] tbody tr")).to_have_count(4)
    responder_en_pagina(page)
    page.click("[data-prueba=btn-cerrar-visita]")
    expect(page.locator("[data-prueba=visita-cerrada]")).to_be_visible()

    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=ubicacion")
    page.wait_for_selector("#mapa[data-listo='1']")
    expect(page.locator("[data-prueba=poligono-vigente]")).to_contain_text("ha")
    expect(page.locator("[data-prueba=constancia-visita]")).to_be_visible()
    captura("hu_1_3_03_poligono_levantado_en_campo")

    form = page.locator("[data-prueba=form-pedir-correccion]")
    form.locator("select[name=motivo_correccion_tipo]").select_option("cambio_lindero")
    form.locator("input[name=motivo_correccion]").fill("La persona solicitante recorrió el lindero oriente.")
    form.locator("select[name=tecnico]").select_option(str(tec.pk))
    form.locator("input[name=fecha_programada]").fill("2026-03-27")
    form.locator("input[name=lugar_reunion]").fill("Cabecera municipal de Amecameca")
    form.locator("button[type=submit]").click()
    expect(page.locator("[data-prueba=estado-visita]")).to_contain_text("Cambio de lindero")
    nueva = exp.visitas_campo.order_by("-id").first()

    _entrar_tecnico(page, live_server, contrasena)
    page.goto(f"{live_server.url}/campo/visita/{nueva.pk}/")
    page.wait_for_selector("#mapa-campo[data-listo='1']")
    expect(page.locator("#id_motivo_correccion_tipo")).to_have_value("cambio_lindero")
    page.click("[data-prueba=btn-usar-terreno]")
    expect(page.locator("[data-prueba='tabla-vertices-campo'] tbody tr")).to_have_count(4)
    responder_en_pagina(page)
    page.click("[data-prueba=btn-cerrar-visita]")
    expect(page.locator("[data-prueba=visita-cerrada]")).to_contain_text("Cambio de lindero")

    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=ubicacion")
    page.wait_for_selector("#mapa[data-listo='1']")
    expect(page.locator("#historial-poligonos")).to_contain_text("Anterior")
    expect(page.locator("#historial-poligonos")).to_contain_text("Cambio de lindero")
    captura("hu_1_3_04_historial_anterior_y_nuevo")
    assert exp.poligonos.count() == 2 and exp.poligonos.filter(vigente=True).count() == 1


def test_hu_1_3_cierre_rechazado_avisa_con_notificacion_flotante_y_conserva_los_vertices(
        datos_e2e, page, live_server, contrasena):
    """P-48 en /campo/ (B-03): si el cierre se rechaza, el aviso sale flotante y visible y el detalle va junto al
    mapa; los vértices siguen en la tabla y basta corregirlos para cerrar la visita."""
    from django.utils import timezone

    exp = _solicitud()
    tec = _terreno_y_tecnico(exp)
    visita = servicios.asignar_tecnico(Usuario.objects.get(username="del_amecameca"), exp, tec,
                                       timezone.localdate(), "Cabecera")
    _entrar_tecnico(page, live_server, contrasena)
    page.goto(f"{live_server.url}/campo/visita/{visita.pk}/")
    page.wait_for_selector("#mapa-campo[data-listo='1']")
    page.click("[data-prueba=btn-usar-terreno]")
    filas = page.locator("[data-prueba='tabla-vertices-campo'] tbody tr")
    expect(filas).to_have_count(4)
    # Se cruzan dos lados al intercambiar los vértices V2 y V3
    v2 = [filas.nth(1).locator("input").nth(i).input_value() for i in (0, 1)]
    v3 = [filas.nth(2).locator("input").nth(i).input_value() for i in (0, 1)]
    for i in (0, 1):
        filas.nth(1).locator("input").nth(i).fill(v3[i])
        filas.nth(1).locator("input").nth(i).dispatch_event("change")
        filas.nth(2).locator("input").nth(i).fill(v2[i])
        filas.nth(2).locator("input").nth(i).dispatch_event("change")
    responder_en_pagina(page)
    page.click("[data-prueba=btn-cerrar-visita]")

    flotante = page.locator("#mensajes .alert-danger")
    expect(flotante).to_contain_text("No se pudo cerrar la visita")
    expect(flotante).to_be_in_viewport()
    assert page.evaluate("getComputedStyle(document.getElementById('mensajes')).position") == "fixed"
    expect(page.locator("[data-prueba=errores-campo]")).to_contain_text("se cruzan")
    expect(filas).to_have_count(4)
    assert not exp.poligonos.exists()
    flotante.locator(".btn-close").click()
    expect(page.locator("#mensajes .alert-danger")).to_have_count(0)

    page.click("[data-prueba=btn-usar-terreno]")
    expect(page.locator("[data-prueba=errores-campo]")).to_be_hidden()  # el terreno ya reemplazó los vértices
    responder_en_pagina(page)
    page.click("[data-prueba=btn-cerrar-visita]")
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Visita cerrada")
    expect(page.locator("[data-prueba=visita-cerrada]")).to_be_visible()
    assert exp.poligonos.filter(vigente=True).count() == 1


def test_hu_1_3_si_el_envio_falla_se_conservan_los_archivos_elegidos(datos_e2e, page, live_server, entrar, tmp_path):
    """D-68 + Paso 13: el polígono del predio se sube en la sección Documentos del registro; un PDF renombrado
    a .geojson se rechaza de inmediato al elegirlo y un GeoJSON válido se conserva si el envío falla."""
    from nucleo.models import Ejercicio

    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={cc.pk}")
    page.wait_for_selector("[data-prueba='fila-poligono-documentos']")
    page.select_option("#id_municipio", str(mun.pk))

    # 1) Un PDF renombrado a .geojson se quita al elegirlo: ni llega al servidor (D-68).
    falso = tmp_path / "terreno.geojson"
    falso.write_bytes(b"%PDF-1.4 %%EOF")
    inp_pol = page.locator("input[name='poligono_predio_archivo']")
    inp_pol.set_input_files(str(falso))
    expect(page.locator("[data-prueba=aviso-archivo]")).to_contain_text("su contenido no es un GeoJSON válido")
    assert inp_pol.evaluate("el => el.files.length") == 0

    # 2) Un GeoJSON válido muestra vista previa en el mapa y se conserva si falla el envío del registro.
    bueno = tmp_path / "poligono_docs.geojson"
    bueno.write_text(json.dumps({
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "properties": {}, "geometry": json.loads(cuadro_en_municipio(mun, 5).geojson)}],
    }))
    inp_pol.set_input_files(str(bueno))
    expect(page.locator("[data-prueba=vista-previa-poligono-registro]")).to_contain_text("5.00 ha")
    page.click("[data-prueba='boton-registrar-solicitud']")
    expect(page.locator("#mensajes [data-prueba='aviso-flotante-errores']")).to_be_visible()
    assert inp_pol.evaluate("el => el.files.length ? el.files[0].name : ''") == "poligono_docs.geojson"


def test_hu_1_4_recorrido_validacion_y_aviso_de_faltantes(datos_e2e, page, live_server, entrar, captura):
    from django.utils import timezone

    deleg = Usuario.objects.get(username="del_amecameca")
    exp = _solicitud(nombre="Predio Los Encinos")
    completar_requisitos(deleg, exp)
    servicios.enviar_a_direccion(deleg, exp)
    hoy = timezone.localdate()
    refrendo = _solicitud(refrendo=True, nombre="Predio Refrendo Las Palomas")
    completar_requisitos(deleg, refrendo, fecha_archivo=hoy.replace(year=hoy.year - 2))
    servicios.enviar_a_direccion(deleg, refrendo)

    entrar("dir_drff")
    captura("hu_1_4_01_bandeja_direccion")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/validar/")
    plano = exp.revisiones.get(requisito__clave="CC-REQ-13")
    ine = exp.revisiones.get(requisito__clave="CC-REQ-06")
    expect(page.locator("button[value=faltantes]")).to_be_hidden()
    page.check(f"input[name=faltante][value='{plano.pk}']")
    page.check(f"input[name=faltante][value='{ine.pk}']")
    page.fill(f"#obs-{plano.pk}", "El plano no trae la coordenada de un vértice del predio.")
    expect(page.locator("#resumen-revision")).to_contain_text("Faltantes marcados · 2")
    expect(page.locator("button[value=validar]")).to_be_hidden()
    page.click("#ir-observacion")
    expect(page.locator(f"#obs-{ine.pk}")).to_be_focused()
    page.fill("#observaciones", "Se piden dos documentos.")
    # Sin la observación del segundo faltante el navegador no deja emitir el aviso (campo obligatorio).
    page.click("button:has-text('Emitir aviso de faltantes')")
    expect(page).to_have_url(f"{live_server.url}/recepcion/expediente/{exp.folio}/validar/")
    page.fill(f"#obs-{ine.pk}", "La identificación oficial está vencida.")
    captura("hu_1_4_02_pantalla_de_validacion")
    page.click("button:has-text('Emitir aviso de faltantes')")
    page.wait_for_url("**pestana=validacion")
    expect(page.locator("[data-prueba=fecha-limite]")).to_be_visible()
    expect(page.locator("[data-prueba=faltantes-con-observacion]")).to_contain_text("La identificación oficial está vencida.")
    expect(page.locator("[data-prueba=faltantes-con-observacion]")).to_contain_text("El plano no trae la coordenada")
    captura("hu_1_4_03_aviso_de_faltantes_con_fecha_limite")

    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=validacion")
    page.click("button:has-text('Registrar notificación')")
    expect(page.locator("[data-prueba=aviso-faltantes]")).to_contain_text("Notificado a la persona solicitante")
    captura("hu_1_4_04_notificacion_por_conducto_de_la_delegacion")

    entrar("dir_drff")
    page.goto(f"{live_server.url}/recepcion/expediente/{refrendo.folio}/validar/")
    expect(page.locator("#tabla-validacion")).to_contain_text("vigente")
    captura("hu_1_4_05_refrendo_documentacion_vigente")
    page.click("button:has-text('Validar expediente')")
    page.wait_for_url("**pestana=validacion")
    expect(page.locator("[data-prueba=estado]")).to_have_text("Validado · en dictamen")
    captura("hu_1_4_06_expediente_validado")
    page.goto(f"{live_server.url}/recepcion/expediente/{refrendo.folio}/?pestana=bitacora")
    captura("hu_1_4_07_bitacora")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=trazabilidad")
    expect(page.locator("#tabla-trazabilidad")).to_contain_text("Observación de la validación")
    captura("hu_1_4_08_trazabilidad")
