"""U46 · PEG sin el modo piloto, con el reloj del sistema controlado, y el cruce con la recepción.

La guía corta (``test_guia_peg.py``) sigue en modo piloto y termina en el primer pago (D-147). Aquí el mismo folio de la
guía se firma en enero (cada ministración cubre tres meses, D-170: con una firma posterior no se cubren las cuatro) y
recorre el ejercicio: cada mes el Guardabosque entrega su reporte por el portal, la Delegación lo
revisa (el de enero lo devuelve y se corrige), la Dirección de Protección Forestal lo evalúa y lo envía al CASPEG, el CASPEG
lo valida y, con los periodos de cada ministración validados, se solicitan y pagan las cuatro ministraciones y se cierra.
El cruce con la recepción registra por pantalla a la misma persona otra vez y a otra con un nombre parecido del mismo
núcleo. La ratificación de un año anterior por pantalla ya la recorre ``test_recorrido_hu_1_1_continuidad.py`` (U49).
"""
import pytest
from playwright.sync_api import expect

from ejecucion import reportes
from nucleo import reloj
from nucleo.curp import calcular_digito_verificador
from nucleo.demo import cargar_demo
from nucleo.models import Expediente
from pruebas.e2e._guia import abrir_visible, archivo, captura as datos_guia, paso
from pruebas.e2e._pasos_registro import capturar_por_pantalla, preparar_envio, registrar_por_pantalla
from pruebas.e2e.conftest import ir_a
from pruebas.e2e.test_guia_cc import _elegir_texto, _pagar, _solicitar
from pruebas.e2e.test_guia_peg import CLAVE, DELEG, DIREC, hasta_el_comprobante
from pruebas.e2e.test_guia_ps import _cerrar
from pruebas.e2e.test_recorrido_sprint_2_completo import Recorrido
from pruebas.fixtures_m4 import CONTRASENA_PORTAL, _codigos

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]

# Ministración → periodos que cubre (supuesto R-18 / D-170 de datos/ejecucion.json: tres meses desde la firma en enero)
MINISTRACIONES = {1: ["2026-01", "2026-02", "2026-03"], 2: ["2026-04", "2026-05", "2026-06"],
                  3: ["2026-07", "2026-08", "2026-09"], 4: ["2026-10", "2026-11", "2026-12"]}


def _ejercicio_desde_enero():
    """Ejercicio anual de prueba: la convocatoria real de 2026 abre en marzo, y para cubrir las cuatro ministraciones el
    contrato se firma en enero (igual que ``test_peg_pagos_cierre.py``)."""
    from datetime import date

    from convocatorias.models import Convocatoria
    from nucleo.models import Ejercicio

    peg = Ejercicio.objects.get(programa__clave=CLAVE, anio=2026)
    peg.fecha_inicio = date(2026, 1, 1)
    peg.save(update_fields=["fecha_inicio"])
    Convocatoria.objects.filter(ejercicio=peg).update(apertura_recepcion=peg.fecha_inicio)


def _siguiente_mes(periodo, dia):
    anio, mes = map(int, periodo.split("-"))
    anio, mes = (anio + 1, 1) if mes == 12 else (anio, mes + 1)
    return f"{anio}-{mes:02d}-{dia:02d} 10:00"


def test_hu_4_3_guia_peg_anual_sin_piloto_hasta_el_cierre(datos_e2e, page, live_server, entrar, captura, tmp_path, settings):
    settings.PILOTO_SIN_FECHAS = False
    with reloj.en("2026-01-05 10:00") as rel:
        cargar_demo()
        _ejercicio_desde_enero()
        exp = registrar_por_pantalla(CLAVE, page, entrar)
        folio, base = exp.folio, live_server.url
        r = Recorrido(page, live_server, entrar, captura, tmp_path)
        rel.ir_a("2026-01-12 10:00")
        hasta_el_comprobante(r, folio)
        exp = Expediente.objects.get(folio=folio)
        assert [p["clave"] for p in reportes.periodos(exp)] == [p for ps in MINISTRACIONES.values() for p in ps]
        for n, cubiertos in MINISTRACIONES.items():
            assert [p["clave"] for p in reportes.periodos_de_ministracion(exp, n)] == cubiertos
        portal = {"curp": exp.accesos_portal.first().cuenta.usuario.username,
                  "codigo": _codigos(exp.acuses.get(tipo="alta_portal"))[0], "primera": True}

        # Sin piloto, un mes que no ha empezado no se puede entregar: el portal dice cuándo toca.
        _entrar_al_portal(page, base, portal)
        page.click(f"a:has-text('{folio}')")
        expect(page.locator("[data-pendiente='reporte_mensual:2026-02']")).to_have_count(0)
        _salir_del_portal(page)

        for n, cubiertos in MINISTRACIONES.items():
            for periodo in cubiertos:
                rel.ir_a(_siguiente_mes(periodo, 2))
                _reporte_por_portal(r, page, base, portal, folio, periodo)
                rel.ir_a(_siguiente_mes(periodo, 3))
                if periodo == "2026-01":
                    _devolver_y_corregir(r, page, base, portal, folio, periodo, rel)
                _revisar(r, page, base, periodo, "revisado")
                rel.ir_a(_siguiente_mes(periodo, 12))  # pasado el plazo de entrega, aunque se recorra por fin de semana
                _evaluar_y_enviar(r, page, base, folio, periodo)
            rel.ir_a(_siguiente_mes(cubiertos[-1], 13))
            _validar_en_el_caspeg(r, page, folio, cubiertos)
            rel.ir_a(_siguiente_mes(cubiertos[-1], 14))
            r.relevo(DIREC)
            abrir_visible(r, folio, "pagos")
            pagos = page.locator(f"[data-prueba=solicitud-m{n}]")
            expect(pagos.locator("[data-soporte=evaluacion_reportes]")).to_contain_text("Completo")
            if n < 4:  # la siguiente todavía no: sus periodos no se han validado
                siguiente = page.locator(f"[data-prueba=solicitud-m{n + 1}] [data-soporte=evaluacion_reportes]")
                if siguiente.count():
                    expect(siguiente).not_to_contain_text("Completo")
            _solicitar(r, page, DIREC, folio, n)
            rel.ir_a(_siguiente_mes(cubiertos[-1], 18))
            _pagar(r, page, folio, n, {"referencia": f"DEP-PEG-2026-{n:04d}", "fecha_pago": "{hoy}"})

            _confirmar_deposito(r, page, base, portal, folio, n)
        assert exp.comprobaciones.filter(tipo="evidencia_informe_nucleo").exists()

        # La última ministración se pagó el 18 de enero.
        rel.ir_a("2027-01-19 10:00")
        r.relevo(DIREC)
        page.goto(f"{base}/recepcion/expediente/{folio}/?pestana=ejecucion")
        for periodo in (p for ps in MINISTRACIONES.values() for p in ps):
            expect(page.locator(f"[data-prueba=historial-reportes] tr[data-periodo='{periodo}']")).to_contain_text("Validada")
        exp = _cerrar(r, page, folio, exp, DIREC)

    enero = list(exp.comprobaciones.filter(tipo="reporte_mensual", periodo="2026-01").order_by("enviada_en", "id"))
    assert [c.revision_resultado for c in enero] == ["devuelto", "revisado"]
    assert enero[0].revision_observaciones and enero[0].enviada_en < enero[1].enviada_en
    solicitudes = exp.solicitudes_pago.order_by("ministracion")
    assert [(s.ministracion, s.estado) for s in solicitudes] == [(n, "pagada") for n in MINISTRACIONES]
    assert [s.pago.fecha_pago.isoformat() for s in solicitudes] == [
        _siguiente_mes(ps[-1], 18)[:10] for ps in MINISTRACIONES.values()]


def test_hu_1_1_guia_peg_cruce_con_la_recepcion(datos_e2e, page, live_server, entrar):
    cargar_demo()
    exp = registrar_por_pantalla(CLAVE, page, entrar)
    total = Expediente.objects.count()

    # La misma persona Guardabosque otra vez en el ejercicio: la ventanilla la detiene y señala el folio que ya tiene.
    page.goto(f"{live_server.url}/")
    capturar_por_pantalla(page, preparar_envio(CLAVE))
    expect(page.locator("main")).to_contain_text("solo puede tener una solicitud activa en 2026")
    expect(page.locator("main")).to_contain_text(exp.folio)
    assert Expediente.objects.count() == total

    # Otra persona del mismo ejido con un nombre parecido: no se impide, pero la ventanilla dice en qué se distingue.
    otra = preparar_envio(CLAVE)
    curp17 = "SARM850415MMCNZR0"
    otra.datos.update(beneficiaria_nombre="Margarita Sánchez Ruiz", beneficiaria_curp=curp17 + calcular_digito_verificador(curp17),
                      f502_sexo="M")
    page.goto(f"{live_server.url}/")
    capturar_por_pantalla(page, otra)
    expect(page.locator("main")).to_contain_text("Este año ya hay solicitud de esta persona o predio")
    expect(page.locator("main")).to_contain_text(exp.folio)
    assert Expediente.objects.count() == total
    motivo = "Es otra persona: Margarita, no Margarito; el ejido la propone como su Guardabosque."
    page.locator("[name=coincidencia_motivo]").fill(motivo)
    with page.expect_navigation():
        page.click("[data-prueba=boton-registrar-solicitud]")
    nuevo = Expediente.objects.get(folio=page.locator(".folio-titulo").inner_text())
    assert nuevo.pk != exp.pk and Expediente.objects.count() == total + 1
    # El órgano solicitante es el mismo ejido; la persona designada como Guardabosque es otra.
    assert nuevo.solicitante.nombre == exp.solicitante.nombre
    assert nuevo.persona_beneficiaria.curp != exp.persona_beneficiaria.curp
    expect(page.locator("main")).to_contain_text("Margarita Sánchez Ruiz")


# ----------------------------------------------------------------------------------------------------------- relevos
def _entrar_al_portal(page, base, portal):
    page.goto(f"{base}/portal/entrar/")
    if portal["primera"]:
        page.click("a:has-text('Primer acceso')")
        page.fill("#curp", portal["curp"])
        page.fill("#codigo", portal["codigo"])
        page.fill("#contrasena", CONTRASENA_PORTAL)
        page.fill("#confirmacion", CONTRASENA_PORTAL)
        portal["primera"] = False
    else:
        page.fill("#curp", portal["curp"])
        page.fill("#contrasena", CONTRASENA_PORTAL)
    page.click("button[type=submit]")
    expect(page.locator("[data-prueba=mis-expedientes]")).to_be_visible()


def _salir_del_portal(page):
    page.click("button:has-text('Salir')")
    expect(page.locator("#curp")).to_be_visible()


def _confirmar_deposito(r, page, base, portal, folio, n):
    datos = datos_guia(CLAVE)
    page.click("button:has-text('Salir')")
    _entrar_al_portal(page, base, portal)
    page.click(f"a:has-text('{folio}')")
    tarjeta = page.locator(f"#deposito-m{n}")
    tarjeta.locator("input[type=file]").set_input_files(archivo(CLAVE, datos["acuses_deposito"][str(n)]))
    tarjeta.get_by_role("button", name="Confirmar recepción").click()
    expect(tarjeta).to_have_attribute("data-estado-deposito", "recibido_por_verificar")
    if n == 4:
        formulario = page.locator("#form-envio-portal")
        formulario.locator("select[name=tipo]").select_option("evidencia_informe_nucleo")
        formulario.locator("input[type=file]").set_input_files(archivo(CLAVE, datos["evidencia_informe_nucleo"]))
        formulario.locator("textarea").fill("Informe anual presentado al comisariado.")
        formulario.locator("button[type=submit]").click()
        expect(page.locator(".alert-success")).to_be_visible()
    _salir_del_portal(page)
    r.relevo(DELEG)
    abrir_visible(r, folio, "pagos")
    verificar = page.locator(f"[data-prueba=form-verificar-recepcion-m{n}]")
    verificar.locator("select").select_option("revisado")
    verificar.locator("button").click()
    expect(page.locator(f"[data-prueba=recepcion-pago-m{n}]")).to_contain_text("Verificada")


def _reporte_por_portal(r, page, base, portal, folio, periodo, version=1):
    if page.locator("button:has-text('Salir')").count():
        page.click("button:has-text('Salir')")
    _entrar_al_portal(page, base, portal)
    page.click(f"a:has-text('{folio}')")
    pendiente = page.locator(f"[data-pendiente='reporte_mensual:{periodo}']")
    pendiente.locator("[data-prueba=adjuntar]").click()
    expect(page.locator("#id_rep_periodo")).to_have_value(periodo)
    documento = archivo(CLAVE, datos_guia(CLAVE)["reportes_mensuales"][periodo])
    page.set_input_files("#id_rep_archivo", documento if version == 1 else r.pdf(f"reporte_{periodo}_v{version}.pdf"))
    page.click("#form-reporte-periodico button[type=submit]")
    expect(page.locator(".alert-success")).to_contain_text("Reporte registrado")
    expect(pendiente).to_have_count(0)
    _salir_del_portal(page)


def _revisar(r, page, base, periodo, resultado, observaciones=""):
    r.relevo(DELEG)
    page.goto(f"{base}/ejecucion/reportes/?periodo={periodo}")
    form = page.locator("[data-prueba=form-revision]").first
    form.locator("select[name=resultado]").select_option(resultado)
    if observaciones:
        form.locator("input[name=observaciones]").fill(observaciones)
    form.locator("button").click()
    expect(page.locator(".alert-success")).to_be_visible()


def _devolver_y_corregir(r, page, base, portal, folio, periodo, rel):
    """La Delegación devuelve el primer envío con sus observaciones; el Guardabosque lo ve en el portal y lo corrige."""
    observaciones = "Falta la firma del Guardabosque en la hoja de actividades."
    _revisar(r, page, base, periodo, "devuelto", observaciones)
    rel.avanzar(days=1)
    page.click("button:has-text('Salir')")
    _entrar_al_portal(page, base, portal)
    page.click(f"a:has-text('{folio}')")
    devuelto = page.locator(f"[data-pendiente='reporte_mensual:{periodo}']")
    expect(devuelto).to_have_attribute("data-estado-pendiente", "devuelto")
    expect(devuelto).to_contain_text(observaciones)
    page.click("button:has-text('Salir')")
    _reporte_por_portal(r, page, base, portal, folio, periodo, version=2)
    rel.avanzar(days=1)


def _evaluar_y_enviar(r, page, base, folio, periodo):
    r.relevo(DIREC)
    page.goto(f"{base}/ejecucion/reportes/?periodo={periodo}")
    fila = page.locator(f"tr[data-prueba=fila-guardabosque][data-folio='{folio}']")
    expect(fila).to_have_attribute("data-estado", "por_evaluar")
    fila.locator("select").select_option("cumple")
    fila.locator("button:has-text('Guardar la evaluación')").click()
    expect(page.locator(".alert-success")).to_contain_text("cumple")
    page.locator("[data-prueba=enviar-al-caspeg] button").click()
    expect(page.locator(".alert-success")).to_contain_text("enviada al CASPEG")


def _validar_en_el_caspeg(r, page, folio, periodos):
    v = paso(CLAVE, "caspeg")
    r.relevo("comite")
    ir_a(page, "Sesiones del Comité")
    page.click("a:has-text('Nueva sesión de seguimiento')")
    _elegir_texto(page.locator("#id_ejercicio"), v["ejercicio"])
    page.check("#id_inmediata")
    page.fill("#id_lugar", v["lugar"])
    page.fill("#id_orden_del_dia", v["orden_del_dia"].replace("\\n", "\n"))
    page.click("button:has-text('Crear sesión')")
    for periodo in periodos:
        form = page.locator("#form-acuerdo")
        _elegir_texto(form.locator("select[name=tipo]"), v["tipo"])
        form.locator("textarea[name=descripcion]").fill(f"{v['descripcion']} Periodo {periodo}.")
        _elegir_texto(form.locator("select[name=expedientes]"), folio)
        form.locator("input[name=periodo]").fill(periodo)
        form.locator("button:has-text('Registrar acuerdo')").click()
        expect(page.locator("#tabla-acuerdos")).to_contain_text(periodo)
