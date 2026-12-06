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
