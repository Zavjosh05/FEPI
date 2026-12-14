"""HU-8.5 · Un solo folio por todas las acciones de la Delegación tras la firma (U29 a U31)."""
import pytest
from django.urls import reverse
from playwright.sync_api import expect

from contrato import planta
from nucleo import reloj, tareas
from nucleo.models import expedientes_visibles
from pagos import solicitudes

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de

pytestmark = pytest.mark.django_db

OFICIO = "Emitir el oficio de solicitud de pago"
VALE = "Entregar el Vale de Planta"
CUENTA = "Recibir el comprobante de la cuenta bancaria"


def _filas(client, alcance, **filtros):
    respuesta = client.post(reverse("nucleo:bandeja"), {"alcance": alcance, **filtros})
    assert respuesta.status_code == 200
    return respuesta.context["expedientes"]


@pytest.mark.parametrize("programa", ["CC", "MFS", "PS", "RHF", "PSA", "PEG"])
def test_hu_8_5_la_delegacion_encuentra_su_trabajo_tras_firmar(
        programa, client, usuarios, contratadas, catalogo_planta, settings):
    settings.PILOTO_SIN_FECHAS = False
    with reloj.en("2026-06-16 10:00"):
        _, (exp,) = contratadas(programa)
        deleg = delegado_de(usuarios, exp)
        client.force_login(deleg)
        fila, = _filas(client, "todos")
        detalle = client.get(fila.abrir_desde_lista)
        pasos = [detalle.context["siguiente_paso"], *detalle.context["otros_pasos"]]
        acciones = {p["texto"]: p["url"] for p in pasos if p and p["permitido"]}
        esperadas = {CUENTA: 'id="form-comprobante"'} if programa == "PEG" else {OFICIO: "Emitir el oficio"}
        if programa in ("PS", "RHF"):
            esperadas[VALE] = 'id="form-vale"'
        for texto, control in esperadas.items():
            pantalla = client.get(acciones[texto])
            assert pantalla.status_code == 200 and exp.folio in pantalla.content.decode()
            assert control in pantalla.content.decode()

        assert fila.grupo_tarea == "Puedo actuar", (programa, fila.tarea_actual)
        assert not _filas(client, "espera")
        for alcance in ("bandeja", "actuar", "enviados"):
            unica, = _filas(client, alcance, q=exp.folio)
            assert unica.pk == exp.pk and unica.grupo_tarea == "Puedo actuar"
            assert all(t in unica.tarea_actual for t in esperadas)
        assert not _filas(client, "actuar", q="folio inexistente")
        client.force_login(usuarios["del_valle"])
        assert not _filas(client, "actuar", q=exp.folio)


@pytest.mark.parametrize("programa", ["PS", "PSA"])
def test_hu_8_5_tras_emitir_el_oficio_solo_queda_el_vale_si_aplica(
        programa, client, usuarios, contratadas):
    _, (exp,) = contratadas(programa)
    deleg = delegado_de(usuarios, exp)
    solicitudes.emitir_oficio(deleg, exp)
    client.force_login(deleg)
    if programa == "PS":
        fila, = _filas(client, "actuar")
        assert fila.tarea_actual == VALE
        assert not _filas(client, "espera")
    else:
        assert not _filas(client, "actuar")
        fila, = _filas(client, "espera")
        assert fila.pk == exp.pk and fila.grupo_tarea == "En espera"


def test_hu_8_5_el_vale_surtido_no_oculta_el_oficio_pendiente(
        client, usuarios, contratadas, catalogo_planta, django_assert_num_queries):
    vivero, especies = catalogo_planta
    _, (exp,) = contratadas("RHF")
    deleg = delegado_de(usuarios, exp)
    especie = especies["Oyamel"]
    vale = planta.emitir_vale(deleg, exp, vivero, [(especie, 1800)])
    client.force_login(deleg)
    fila, = _filas(client, "actuar")
    assert fila.tarea_actual == OFICIO
    planta.registrar_salida(usuarios["vivero"], vale, especie, 1800)
    _, (otro,) = contratadas("PS")
    with django_assert_num_queries(1):
        pendientes = tareas.tras_firma(deleg, expedientes_visibles(deleg))
    assert pendientes[exp.pk] == OFICIO and VALE in pendientes[otro.pk]
    for cuenta in ("tec_amecameca", "ver_amecameca", "dir_drff"):
        assert not tareas.tras_firma(usuarios[cuenta], expedientes_visibles(deleg))
    assert {f.pk for f in _filas(client, "actuar")} == {exp.pk, otro.pk}


@pytest.mark.django_db(transaction=True)
def test_hu_8_5_emitir_oficio_con_los_avisos_plegados_y_volver_al_vale(
        contratadas, usuarios, catalogo_planta, page, live_server, contrasena):
    """Sesión móvil nueva. Tras emitir el oficio, la misma lista conserva el vale pendiente."""
    _, (exp,) = contratadas("PS")
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{live_server.url}/entrar/")
    page.fill("#id_username", delegado_de(usuarios, exp).username)
    page.fill("#id_password", contrasena)
    page.click("button[type=submit]")
    panel = page.locator("[data-prueba=panel-oficios-por-emitir]")
    expect(panel.locator("summary")).to_be_visible()
    expect(panel.locator("a").first).to_be_hidden()
    with page.expect_response(lambda r: r.request.method == "POST" and "/bandeja/" in r.url):
        page.click("label[for=alcance-actuar]")
    page.wait_for_function("() => !document.querySelector('.htmx-request, .htmx-swapping, .htmx-settling')")
    tabla = page.locator("#tabla-bandeja")
    tarea = tabla.locator("[data-prueba=tarea-folio]")
    expect(tarea).to_contain_text(OFICIO)
    expect(tarea).to_contain_text(VALE)
    tabla.get_by_role("link", name=exp.folio, exact=True).click()
    page.locator(".columna-estado").get_by_role("link", name=OFICIO).click()
    page.get_by_role("button", name=OFICIO).click()
    expect(page.locator("[data-prueba=oficio-pago]")).to_contain_text("OFP-PS-")
    page.get_by_role("link", name="Volver a resultados").click()
    expect(page.locator("#alcance-actuar")).to_be_checked()
    expect(tarea).to_contain_text(VALE)
    expect(tarea).not_to_contain_text(OFICIO)
    tabla.get_by_role("link", name=exp.folio, exact=True).click()
    page.locator(".columna-estado").get_by_role("link", name=VALE).click()
    expect(page.locator("h1")).to_contain_text(exp.folio)
    expect(page.locator("#form-vale")).to_be_visible()


def test_hu_8_5_ps_navidenas_no_pide_oficio_en_bandeja_ni_expediente(
        client, usuarios, contratadas, catalogo_planta, django_assert_num_queries):
    """P-168: PS mantenimiento de plantaciones navideñas solo pide el vale de planta y nunca el oficio de pago."""
    vivero, especies = catalogo_planta
    _, (exp,) = contratadas("PS")
    exp.modalidad = exp.ejercicio.modalidades.get(clave="mantenimiento_navidenas")
    exp.save(update_fields=["modalidad"])
    deleg = delegado_de(usuarios, exp)
    client.force_login(deleg)

    visibles = expedientes_visibles(deleg)
    with django_assert_num_queries(1):
        pendientes = tareas.tras_firma(deleg, visibles)
    assert pendientes == {exp.pk: VALE}
    fila, = _filas(client, "actuar")
    assert fila.pk == exp.pk and fila.tarea_actual == VALE and OFICIO not in fila.tarea_actual

    especie = especies["Oyamel"]
    vale = planta.emitir_vale(deleg, exp, vivero, [(especie, 500)])
    planta.registrar_salida(usuarios["vivero"], vale, especie, 500)
    exp.refresh_from_db()
    assert exp.estado.clave == "planta_entregada"

    visibles = expedientes_visibles(deleg)
    with django_assert_num_queries(1):
        pendientes = tareas.tras_firma(deleg, visibles)
    assert exp.pk not in pendientes
    actuar = _filas(client, "actuar")
    assert not any(f.pk == exp.pk for f in actuar)
    assert not any(f.pk == exp.pk and OFICIO in f.tarea_actual for f in actuar)

    detalle = client.get(reverse("recepcion:expediente", args=[exp.folio]))
    assert detalle.status_code == 200
    pasos = [detalle.context["siguiente_paso"], *detalle.context["otros_pasos"]]
    assert all(p["texto"] != OFICIO for p in pasos if p)
    assert OFICIO not in detalle.content.decode()
