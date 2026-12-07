"""Recorridos de Playwright, uno por historia, con capturas en documentacion/3_sprints/sprint_1/capturas/."""
import json
import re

import pytest
from playwright.sync_api import expect

from nucleo.demo import cargar_demo, completar_requisitos, cuadro_en_municipio
from nucleo.models import Ejercicio, Expediente, Municipio, Usuario
from recepcion import servicios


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
    page.check("#id_f502_sin_telfijo")
    page.fill("input[name=f502_telefono_celular]", "5979781122")
    page.fill("input[name=f502_correo]", "teresa.aguilar@example.com")
    page.check("#id_f502_sin_red")
    page.fill("input[name=f502_dom_calle]", "Hidalgo")
    page.fill("input[name=f502_dom_num_ext]", "14")
    page.check("#id_f502_sin_numint")
    page.fill("input[name=f502_dom_entre_calle]", "Juárez")
    page.fill("input[name=f502_dom_y_calle]", "Morelos")
    page.fill("input[name=f502_dom_referencia]", "Junto al parque")
    page.fill("input[name=f502_dom_colonia]", "Centro")
    page.fill("input[name=f502_dom_localidad]", "Tepetlixpa")
    page.fill("input[name=f502_dom_municipio]", "Tepetlixpa")
    page.fill("input[name=f502_dom_cp]", "56880")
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
    _elegir(page, "#id_municipio", "^Toluca")
    expect(page.locator("#delegacion-municipio")).to_contain_text("Delegación Regional Forestal Toluca")
    captura("hu_1_1_03_registro_municipio_de_otra_delegacion")
    page.click("[data-prueba=boton-registrar-solicitud]")
    expect(page.locator("[data-prueba=error-municipio]")).to_contain_text("Delegación Regional Forestal Toluca")
    captura("hu_1_1_04_registro_rechazado")

    for inp in page.locator("#tabla-documentos-registro tr.req-obligatorio input[type=file]").all():
        inp.set_input_files(str(doc_pdf))
    if page.locator("#fdoc_reg_CC-REQ-07").count():
        page.fill("#fdoc_reg_CC-REQ-07", hoy_iso)
    _elegir(page, "#id_municipio", "^Tepetlixpa")
    expect(page.locator("#delegacion-municipio")).to_contain_text("lo atiende esta Delegación")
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
    """P-43 / Z-02: tras el reemplazo HTMX del formulario al cambiar de programa, el mapa Leaflet conserva
    la clase leaflet-container, vuelve a dibujar el contorno del municipio y conserva el texto informativo."""
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/")

    _elegir(page, "#id_municipio", "^Amecameca")
    mapa = page.locator("#mapa-municipio-registro")
    info = page.locator("#mapa-municipio-info")
    expect(mapa).to_have_class(re.compile(r"\bleaflet-container\b"))
    expect(info).to_contain_text("Municipio marcado: Amecameca")
    expect(mapa.locator(".leaflet-overlay-pane svg path")).to_have_count(1)

    for clave_programa in ("MFS", "PEG"):
        ejercicio = Ejercicio.objects.get(programa__clave=clave_programa, anio=2026)
        page.wait_for_function(
            "() => { const s = document.querySelector('#id_ejercicio');"
            " return !!(s && s['htmx-internal-data'] && s['htmx-internal-data'].initHash); }"
        )
        with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
            page.select_option("#id_ejercicio", str(ejercicio.pk))
        expect(mapa).to_have_class(re.compile(r"\bleaflet-container\b"))
        expect(info).to_contain_text("Municipio marcado: Amecameca")
        expect(mapa.locator(".leaflet-overlay-pane svg path")).to_have_count(1)
        assert page.evaluate(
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
    page.check("#id_f502_sin_telfijo")
    page.fill("input[name=f502_telefono_celular]", "5979781122")
    page.fill("input[name=f502_correo]", "teresa.conserva@example.com")
    page.check("#id_f502_sin_red")
    page.fill("input[name=f502_dom_calle]", "Hidalgo")
    page.fill("input[name=f502_dom_num_ext]", "14")
    page.check("#id_f502_sin_numint")
    page.fill("input[name=f502_dom_entre_calle]", "Juárez")
    page.fill("input[name=f502_dom_y_calle]", "Morelos")
    page.fill("input[name=f502_dom_referencia]", "Junto al parque")
    page.fill("input[name=f502_dom_colonia]", "Centro")
    page.fill("input[name=f502_dom_localidad]", "Amecameca")
    page.fill("input[name=f502_dom_municipio]", "Amecameca")
    page.fill("input[name=f502_dom_cp]", "56900")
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
    conservados_htmx = page.evaluate(
        "() => Array.from(document.querySelectorAll('#tabla-documentos-registro tr.req-obligatorio input[type=file]'))"
        ".every(i => i.files && i.files.length === 1 && i.files[0].name === 'requisito_conservado.pdf')"
    )
    assert conservados_htmx is True

    # 2. Se elige municipio correcto y un certificado e.firma autofirmado (inválido).
    _elegir(page, "#id_municipio", "^Amecameca")
    expect(page.locator("#delegacion-municipio")).to_contain_text("lo atiende esta Delegación")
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

    alerta = page.locator("[data-prueba=error-registro]")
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
    _elegir(page, "#id_tipo_persona", "^Persona física")
    _elegir(page, "#id_modalidad", r"^ETF 1\.")
    fila = page.locator('tr[data-req-clave="MFS-REQ-17"]')
    campo = fila.locator('input[name="doc_archivo_MFS-REQ-17"]')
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
    expect(page.locator("[data-prueba=panel-envio]")).to_contain_text("1 entregados")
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


def test_hu_1_3_recorrido_ubicacion_del_predio(datos_e2e, page, live_server, entrar, captura, tmp_path):
    exp = _solicitud()
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=ubicacion")
    page.wait_for_selector("#mapa[data-listo='1']")
    captura("hu_1_3_01_ubicacion_sin_poligono")

    ruta = tmp_path / "poligono_campo.geojson"
    ruta.write_text(json.dumps({"type": "FeatureCollection", "features": [{
        "type": "Feature", "properties": {"nombre": "Predio La Joya"},
        "geometry": json.loads(cuadro_en_municipio(exp.predio.municipio, 12).geojson)}]}))
    page.set_input_files("#id_archivo", str(ruta))
    # Al elegir el archivo se ve en el mapa (vista previa) antes de registrarlo
    expect(page.locator("[data-prueba=vista-previa-poligono]")).to_contain_text("aún sin registrar")
    expect(page.locator("[data-prueba=vista-previa-poligono]")).to_contain_text("12.00 ha, dentro del municipio")
    assert page.evaluate("() => { let n = 0; window.mapaPoligono.eachLayer(l => { if (l.getTooltip && l.getTooltip() "
                         "&& String(l.getTooltip().getContent()).includes('sin registrar')) n++; }); return n; }") >= 1
    assert not exp.poligonos.exists()
    captura("hu_1_3_02a_vista_previa_del_archivo")
    page.fill("#id_responsable", "Ing. Carlos Ortega")
    page.click("button:has-text('Registrar polígono')")
    page.wait_for_selector("#mapa[data-listo='1']")
    expect(page.locator("[data-prueba=poligono-vigente]")).to_contain_text("ha")
    captura("hu_1_3_02_poligono_cargado")

    # Respaldo: dibujar el nuevo polígono en el mapa con Leaflet-Geoman (cambio de lugar).
    page.click(".leaflet-pm-icon-polygon")
    caja = page.locator("#mapa").bounding_box()
    x0, y0 = caja["x"] + caja["width"] * 0.15, caja["y"] + caja["height"] * 0.2
    puntos = [(x0, y0), (x0 + 90, y0), (x0 + 90, y0 + 70), (x0, y0 + 70)]
    for x, y in puntos:
        page.mouse.click(x, y)
    page.mouse.click(*puntos[0])
    page.wait_for_function("document.querySelector('#form-poligono input[name=dibujo]').value.length > 0")
    expect(page.locator("[data-prueba=sin-rfn-programa]")).to_be_visible()
    page.fill("#id_responsable", "Ing. Patricia Hernández Gómez")
    page.fill("#id_motivo_cambio", "La persona solicitante propuso otra área del predio.")
    captura("hu_1_3_03_dibujo_en_el_mapa")
    page.click("button:has-text('Registrar polígono')")
    page.wait_for_selector("#mapa[data-listo='1']")
    expect(page.locator("#historial-poligonos tbody tr")).to_have_count(2)
    expect(page.locator("#historial-poligonos")).to_contain_text("Anterior")
    captura("hu_1_3_04_historial_anterior_y_nuevo")
    assert exp.poligonos.count() == 2 and exp.poligonos.filter(vigente=True).count() == 1


def test_hu_1_3_registro_rechazado_avisa_con_notificacion_flotante_y_conserva_el_dibujo(
        datos_e2e, page, live_server, entrar):
    """P-48: si falta quien levantó el polígono, el aviso sale como notificación flotante visible donde esté la
    persona y junto al formulario; el dibujo sigue en el mapa y basta completar el dato para registrarlo."""
    exp = _solicitud()
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=ubicacion")
    page.wait_for_selector("#mapa[data-listo='1']")
    page.click(".leaflet-pm-icon-polygon")
    caja = page.locator("#mapa").bounding_box()
    x0, y0 = caja["x"] + caja["width"] * 0.4, caja["y"] + caja["height"] * 0.4
    puntos = [(x0, y0), (x0 + 60, y0), (x0 + 60, y0 + 50), (x0, y0 + 50)]
    for x, y in puntos:
        page.mouse.click(x, y)
    page.mouse.click(*puntos[0])
    page.wait_for_function("document.querySelector('#form-poligono input[name=dibujo]').value.length > 0")
    page.click("button:has-text('Registrar polígono')")
    page.wait_for_selector("#mapa[data-listo='1']")

    flotante = page.locator("#mensajes .alert-danger")
    expect(flotante).to_contain_text("El polígono no se registró")
    expect(flotante).to_be_in_viewport()
    assert page.evaluate("getComputedStyle(document.getElementById('mensajes')).position") == "fixed"
    expect(page.locator("[data-prueba=errores-poligono]")).to_contain_text("Seleccione un técnico del catálogo")
    expect(page.locator("[data-prueba=errores-poligono]")).to_be_in_viewport()
    assert page.evaluate("document.querySelector('#form-poligono input[name=dibujo]').value.length") > 0
    assert not exp.poligonos.exists()
    # el aviso flotante se cierra con su botón
    flotante.locator(".btn-close").click()
    expect(page.locator("#mensajes .alert-danger")).to_have_count(0)

    page.fill("#id_responsable", "Ing. Carlos Ortega")
    page.click("button:has-text('Registrar polígono')")
    page.wait_for_selector("#mapa[data-listo='1']")
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Polígono registrado")
    expect(page.locator("#mensajes .alert-success")).to_be_in_viewport()
    expect(page.locator("[data-prueba=poligono-vigente]")).to_contain_text("ha")
    assert exp.poligonos.filter(vigente=True, origen="dibujo").count() == 1


def test_hu_1_3_si_el_envio_falla_se_conservan_los_archivos_elegidos(datos_e2e, page, live_server, entrar, tmp_path):
    """D-68: si el servidor rechaza el envío, la página vuelve con el aviso y el formulario conserva el archivo
    elegido (y lo capturado), en el caso que redirige (terreno declarado con geometría inválida) y en el que vuelve a
    pintar el formulario (polígono sin quien lo levantó). Un archivo que no es del tipo pedido ni se envía."""
    exp = _solicitud()
    entrar("del_amecameca")
    url = f"{live_server.url}/recepcion/expediente/{exp.folio}/?pestana=ubicacion"
    page.goto(url)
    page.wait_for_selector("#mapa[data-listo='1']")

    # 1) Terreno declarado con autocruce: el servidor lo rechaza y redirige; el archivo vuelve a su campo.
    autocruce = tmp_path / "terreno_autocruce.geojson"
    m = json.loads(cuadro_en_municipio(exp.predio.municipio, 3).geojson)["coordinates"][0][0]
    (x0, y0), (x1, y1) = m[0], m[2]
    autocruce.write_text(json.dumps({"type": "Polygon", "coordinates": [[[x0, y0], [x1, y1], [x1, y0], [x0, y1], [x0, y0]]]}))
    form_terreno = page.locator("form[action$='/terreno/']")
    form_terreno.locator("input[type=file]").set_input_files(str(autocruce))
    form_terreno.locator("button[type=submit]").click()
    page.wait_for_selector("#mapa[data-listo='1']")
    expect(page.locator("#mensajes .alert-danger")).to_be_visible()
    expect(page.locator("[data-prueba=datos-conservados]")).to_contain_text("Se conservaron los datos y los archivos")
    form_terreno = page.locator("form[action$='/terreno/']")
    assert form_terreno.locator("input[type=file]").evaluate("el => el.files.length ? el.files[0].name : ''") == "terreno_autocruce.geojson"
    expect(form_terreno.locator(".input-group span.form-control")).to_have_text("terreno_autocruce.geojson")

    # 2) Polígono por archivo sin quien lo levantó: la pestaña vuelve con el aviso y el archivo sigue elegido.
    bueno = tmp_path / "poligono_campo.geojson"
    bueno.write_text(cuadro_en_municipio(exp.predio.municipio, 3).geojson)
    page.set_input_files("#id_archivo", str(bueno))
    page.click("button:has-text('Registrar polígono')")
    page.wait_for_selector("#mapa[data-listo='1']")
    expect(page.locator("[data-prueba=errores-poligono]")).to_be_visible()
    assert page.locator("#id_archivo").evaluate("el => el.files.length ? el.files[0].name : ''") == "poligono_campo.geojson"
    page.fill("#id_responsable", "Ing. Carlos Ortega")
    page.click("button:has-text('Registrar polígono')")
    page.wait_for_selector("#mapa[data-listo='1']")
    expect(page.locator("#mensajes .alert-success")).to_contain_text("Polígono registrado")
    assert exp.poligonos.filter(origen="geojson").count() == 1
    # tras un envío exitoso no se restaura nada
    expect(page.locator("[data-prueba=datos-conservados]")).to_have_count(0)

    # 3) Un PDF renombrado a .geojson se quita al elegirlo: ni llega al servidor.
    falso = tmp_path / "terreno.geojson"
    falso.write_bytes(b"%PDF-1.4 %%EOF")
    form_terreno = page.locator("form[action$='/terreno/']")
    form_terreno.locator("input[type=file]").set_input_files(str(falso))
    expect(form_terreno.locator("[data-prueba=aviso-archivo]")).to_contain_text("su contenido no es un GeoJSON válido")
    assert form_terreno.locator("input[type=file]").evaluate("el => el.files.length") == 0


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
    page.check(f"input[name=faltante][value='{plano.pk}']")
    page.check(f"input[name=faltante][value='{ine.pk}']")
    page.fill(f"#obs-{plano.pk}", "El plano no trae la coordenada de un vértice del predio.")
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
