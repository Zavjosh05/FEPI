"""HU-2.3 · Recorrido de la sesión de aprobación con capturas."""
from datetime import timedelta

from django.utils import timezone
from playwright.sync_api import expect

from dictamen import juridico, tecnico
from dictamen.models import SesionComite
from nucleo.demo import pdf_prueba
from nucleo.models import Ejercicio, Usuario
from pruebas.fixtures_m2 import propiedad_en_regla, fecha_sesion, registrar_validada
from ..ayudantes_comite import llenar_acta


def test_hu_2_3_recorrido_sesion_de_aprobacion(datos_e2e, page, live_server, entrar, captura, tmp_path):
    u = {x.username: x for x in Usuario.objects.all()}
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    casos = [("Amecameca", "Los Ocotes", "reforestacion", "factible"),
             ("Tlalmanalco", "El Mirador", "plantacion_maderable", "factible"),
             ("Ozumba", "El Tecolote", "reforestacion", "factible"),
             ("Ayapango", "Cerro Gordo", "reforestacion", "no_factible")]
    for municipio, nombre, modalidad, resultado in casos:
        exp = registrar_validada(u, cc, municipio=municipio, nombre=nombre, modalidad=modalidad, ha=5,
                                 solicitante=f"Titular de {nombre}")
        tecnico.dictaminar(u["dir_drff"], exp, resultado,
                           "Cumple los criterios técnicos" if resultado == "factible" else "Densidad menor a la mínima")
        juridico.dictaminar(u["juridica"], exp, "procedente", "Documentación vigente", propiedad=propiedad_en_regla(exp))

    entrar("comite")
    expect(page.locator("#tabla-bandeja")).to_contain_text("Los Ocotes")
    captura("hu_2_3_01_bandeja_secretaria_tecnica")
    page.goto(f"{live_server.url}/dictamen/sesiones/nueva/?tipo=aprobacion")
    aviso = page.locator("#aviso-convocatoria")
    for programa, plazo in (("PEG", "5 días hábiles"), ("PSA", "FIPASAHEM"), ("CC", "3 días hábiles")):
        ejercicio = Ejercicio.objects.get(programa__clave=programa, anio=2026)
        page.select_option("#id_ejercicio", str(ejercicio.pk))
        expect(aviso).to_contain_text(plazo)
    page.select_option("#id_caracter", "extraordinaria")
    expect(aviso).to_contain_text("24 horas")
    page.select_option("#id_caracter", "ordinaria")
    page.fill("#id_fecha_hora", timezone.localtime(fecha_sesion(6)).strftime("%Y-%m-%dT%H:%M"))
    page.fill("#id_lugar", "Sala de juntas de PROBOSQUE, Metepec")
    page.fill("#id_orden_del_dia", "Lista de asistencia y quórum\nPresentación del listado preliminar\n"
                                   "Aprobación de listados\nAutorización de publicación")
    captura("hu_2_3_02_nueva_sesion")
    page.click("button:has-text('Crear sesión')")
    archivo = tmp_path / "listado_preliminar.pdf"
    archivo.write_bytes(pdf_prueba("Listado preliminar"))
    page.fill("input[name=nombre]", "Listado preliminar de solicitudes")
    page.set_input_files("input[name=archivo]", str(archivo))
    page.click("button:has-text('Agregar documento')")
    page.click("button:has-text('Enviar convocatoria')")
    expect(page.locator("[data-prueba=convocatoria]")).to_contain_text("Enviada el")
    captura("hu_2_3_03_convocatoria_enviada_con_acuse")
    page.fill("#id_presupuesto", "20500")
    page.click("button:has-text('Generar propuesta')")
    expect(page.locator("[data-listado=lista_espera]")).to_contain_text("El Mirador")
    captura("hu_2_3_04_listados_propuestos")
    # Liberar primero el importe de una solicitud de 5 ha para sustituirla dentro del presupuesto.
    anterior = page.locator("[data-listado=beneficiaria] tr[data-folio]").last
    anterior.locator("select[name=resultado]").select_option("lista_espera")
    anterior.locator("input[name=orden]").fill("2")
    anterior.locator("input[name=motivo]").fill("Sustitución acordada por prioridad de conservación")
    anterior.locator("button:has-text('Ajustar')").click()
    espera = page.locator("[data-listado=lista_espera] tr[data-folio]")
    expect(espera).to_have_count(2)
    fila = espera.filter(has_text="El Mirador")
    fila.locator("select[name=resultado]").select_option("beneficiaria")
    fila.locator("input[name=orden]").fill("1")
    fila.locator("input[name=motivo]").fill("Predio en Área Natural Protegida (8.1.2 fr. V)")
    fila.locator("button:has-text('Ajustar')").click()
    expect(page.locator("[data-listado=beneficiaria]")).to_contain_text("Constancia")
    captura("hu_2_3_05_ajuste_del_comite_con_constancia")
    llenar_acta(page)
    page.check("#id_autoriza_publicacion")
    page.click("button:has-text('Registrar acta')")
    expect(page.locator(".alert-danger")).to_contain_text("antes de la sesión")   # la sesión aún no llega
    SesionComite.objects.update(fecha_hora=timezone.now() - timedelta(hours=3))   # ya se celebró
    page.reload()
    llenar_acta(page)
    page.check("#id_autoriza_publicacion")
    page.click("button:has-text('Registrar acta')")
    expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")
    captura("hu_2_3_06_acta_y_autorizacion_de_publicacion")


def test_hu_2_3_la_fecha_y_el_recurso_siguen_al_tipo_de_sesion(datos_e2e, usuarios, page, live_server, entrar, settings):
    settings.SESION_INMEDIATA_DEMO = True
    entrar("comite")
    page.goto(f"{live_server.url}/dictamen/sesiones/nueva/")
    fecha, recurso, inmediata = (page.locator(s) for s in ("#id_fecha_hora", "#id_presupuesto", "#id_inmediata"))
    etiqueta = page.locator("label[for=id_fecha_hora]")

    # Sesión ordinaria: fecha obligatoria y sin recurso.
    expect(recurso).to_be_disabled()
    expect(etiqueta).to_contain_text("*")
    assert fecha.get_attribute("required") is not None
    fecha.fill("2026-08-20T10:00")

    # Inmediata de aprobación: la fecha es la del momento y se puede indicar el recurso.
    inmediata.focus()
    page.keyboard.press("Space")
    expect(fecha).to_be_disabled()
    expect(etiqueta).not_to_contain_text("*")
    expect(recurso).to_be_enabled()
    recurso.fill("250000")

    # Inmediata de seguimiento: no arma listados, así que no usa el recurso.
    page.select_option("#id_tipo", "seguimiento")
    expect(recurso).to_be_disabled()

    # Al volver atrás se conserva lo escrito.
    page.select_option("#id_tipo", "aprobacion")
    expect(recurso).to_have_value("250000")
    inmediata.uncheck()
    expect(fecha).to_be_enabled()
    expect(fecha).to_have_value("2026-08-20T10:00")
