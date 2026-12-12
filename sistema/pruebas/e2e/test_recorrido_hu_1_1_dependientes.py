"""Recorrido Playwright de A-06 (HU-1.1): campos dependientes deshabilitados, limpiados y reactivados."""
import pytest
from playwright.sync_api import expect

from nucleo.models import Ejercicio

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def test_hu_1_1_recorrido_campos_dependientes_peg_y_ps(datos_e2e, page, live_server, entrar):
    """En PEG la cobeneficiaria se habilita solo al marcar su casilla; en PS «¿Dónde?» solo si responde Sí."""
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={peg.pk}")
    page.wait_for_selector("#formulario-registro")

    chk = page.locator("#din_peg_registrar_cobeneficiaria")
    nom = page.locator("#din_peg_cobeneficiaria_nombre")
    curp = page.locator("#din_peg_cobeneficiaria_curp")

    expect(chk).not_to_be_checked()
    expect(nom).to_be_disabled()
    expect(curp).to_be_disabled()
    # Sin la casilla, los recuadros de la cobeneficiaria ni se muestran (revisión del 10-dic)
    expect(nom).to_be_hidden()
    expect(curp).to_be_hidden()
    # Los criterios y la cobeneficiaria van en bloques separados, cada uno con su subtítulo
    grupos = page.locator("[data-prueba=grupo-campos]")
    expect(grupos).to_have_count(2)
    expect(grupos.nth(1)).to_contain_text("Persona cobeneficiaria")
    # «Obra en PROBOSQUE» explica qué hace y su fecha solo se captura al marcarla
    expect(page.locator("[data-prueba=ayuda-obra-en-probosque]")).to_contain_text("se da por cumplido sin subir archivo")
    fecha_pb = page.locator('input[name="doc_fecha_PEG-REQ-02"]')
    expect(fecha_pb).to_be_disabled()
    page.check("#pb_PEG-REQ-02")
    expect(fecha_pb).to_be_enabled()

    chk.check()
    expect(nom).to_be_visible()
    expect(curp).to_be_visible()
    expect(nom).to_be_enabled()
    expect(curp).to_be_enabled()
    nom.fill("Sofía Torres")
    curp.fill("INVALIDA")
    curp.blur()
    expect(page.locator("#din_peg_cobeneficiaria_curp ~ [data-curp-panel='1']")).to_contain_text("18 caracteres")

    # Al desmarcar, se deshabilitan y limpian
    chk.uncheck()
    expect(nom).to_be_disabled()
    expect(curp).to_be_disabled()
    expect(nom).to_have_value("")
    expect(curp).to_have_value("")
    expect(nom).to_be_hidden()

    # En PS: calidad_juridica_otro y otro_programa_donde
    ps = Ejercicio.objects.get(programa__clave="PS", anio=2026)
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={ps.pk}")
    page.wait_for_selector("#formulario-registro")

    cal_otro = page.locator("#id_calidad_otro")
    expect(cal_otro).to_be_disabled()
    expect(cal_otro).to_be_hidden()  # U25.b: lo condicional aparece solo cuando aplica
    page.select_option("#id_calidad_juridica", "otro")
    expect(cal_otro).to_be_visible()
    expect(cal_otro).to_be_enabled()
    cal_otro.fill("Usufructuario")
    page.select_option("#id_calidad_juridica", "propietario")
    expect(cal_otro).to_be_disabled()
    expect(cal_otro).to_have_value("")

    donde = page.locator("#din_otro_programa_donde")
    expect(donde).to_be_disabled()
    expect(donde).to_be_hidden()
    page.select_option("#din_otro_programa_apoyo", "si")
    expect(page.get_by_label("¿Dónde / qué programa? *")).to_be_visible()
    expect(donde).to_be_enabled()
    donde.fill("CONAFOR")
    page.select_option("#din_otro_programa_apoyo", "no")
    expect(donde).to_be_disabled()
    expect(donde).to_have_value("")
