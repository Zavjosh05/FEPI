"""Recorrido Playwright del Punto 11 (Paso 10, hallazgo AU-13): sugerencias de la CURP en el registro.

La CURP con dígito verificador erróneo muestra su error; con la CURP válida aparecen la sugerencia y, si el nombre
del FO-PB-502 no corresponde, el aviso de iniciales (no bloquea). «Usar sugerencia» llena solo lo vacío y elige la
entidad de nacimiento por su clave en la lista.
"""
import re

import pytest
from playwright.sync_api import expect

from nucleo.models import Ejercicio

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]

ALFABETO = "0123456789ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"


def _curp_con_dv(base17):
    suma = sum(ALFABETO.index(c) * (18 - i) for i, c in enumerate(base17))
    return f"{base17}{(10 - (suma % 10)) % 10}"


def _elegir(page, selector, patron):
    valor = page.locator(selector).evaluate(
        "(s, rx) => { const re = new RegExp(rx, 'i');"
        " const o = [...s.options].find(o => o.value && re.test(o.text.trim())); return o ? o.value : null; }",
        patron,
    )
    assert valor, f"No hay opción «{patron}» en {selector}"
    page.select_option(selector, valor)


def test_hu_1_1_recorrido_curp_error_sugerencia_e_iniciales(datos_e2e, page, live_server, entrar):
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={cc.pk}")
    page.wait_for_selector("#formulario-registro")
    with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
        _elegir(page, "#id_tipo_persona", "^Persona física")

    curp = _curp_con_dv("MESC840620HMCNDR0")  # Mendoza Soto Carlos, 20-jun-1984, hombre, Estado de México
    erronea = curp[:-1] + str((int(curp[-1]) + 1) % 10)
    panel = page.locator("#id_curp ~ [data-curp-panel='1']")

    # 1. Dígito verificador erróneo: error visible junto al campo.
    page.fill("#id_curp", erronea)
    page.locator("#id_curp").blur()
    expect(panel).to_contain_text("dígito verificador de la CURP es incorrecto")

    # 2. CURP válida con un nombre que no corresponde: sugerencia y aviso de iniciales (no bloqueante).
    page.fill("input[name=f502_nombres]", "Pedro")
    page.fill("input[name=f502_primer_apellido]", "González")
    page.fill("input[name=f502_segundo_apellido]", "López")
    page.fill("#id_curp", curp)
    expect(page.locator("input[name=f502_fecha_nacimiento]")).to_have_value("1984-06-20")
    expect(page.locator("select[name=f502_sexo]")).to_have_value("H")
    expect(page.locator("select[name=f502_entidad_nacimiento]")).to_have_value("MC")
    page.locator("#id_curp").blur()
    expect(panel).to_contain_text("Sugerencia CURP: nac. 1984-06-20")
    expect(panel.locator("[data-prueba=aviso-iniciales-curp]")).to_contain_text("MESC")

    # 3. Al corregir el nombre, el aviso desaparece sin volver a tocar la CURP.
    page.fill("input[name=f502_nombres]", "Carlos Alberto")
    page.fill("input[name=f502_primer_apellido]", "Mendoza")
    page.locator("input[name=f502_primer_apellido]").blur()
    page.fill("input[name=f502_segundo_apellido]", "Soto")
    page.locator("input[name=f502_segundo_apellido]").blur()
    expect(panel.locator("[data-prueba=aviso-iniciales-curp]")).to_have_count(0)

    # 4. «Llenar con la CURP» explica qué llena, llena solo lo vacío y muestra respuesta visible.
    btn = panel.locator("[data-usar-sugerencia-curp='1']")
    expect(btn).to_have_text("Llenar con la CURP")
    expect(panel.locator("[data-prueba=ayuda-llenar-curp]")).to_contain_text("la persona solicitante")
    page.fill("input[name=f502_fecha_nacimiento]", "")
    page.select_option("select[name=f502_entidad_nacimiento]", "")
    page.select_option("select[name=f502_sexo]", "")
    btn.click()
    expect(page.locator("input[name=f502_fecha_nacimiento]")).to_have_value("1984-06-20")
    expect(page.locator("select[name=f502_sexo]")).to_have_value("H")
    expect(page.locator("select[name=f502_entidad_nacimiento]")).to_have_value("MC")
    expect(page.locator("input[name=f502_nacionalidad]")).to_have_value(re.compile("Mexicana"))
    expect(panel.locator("[data-prueba=resultado-llenar-curp]")).to_contain_text(
        "Se llenaron: fecha de nacimiento, sexo, entidad de nacimiento"
    )

    # Lo capturado a mano no se sobrescribe y al pulsar de nuevo avisa que no había campos vacíos.
    page.select_option("select[name=f502_entidad_nacimiento]", "DF")
    btn.click()
    expect(page.locator("select[name=f502_entidad_nacimiento]")).to_have_value("DF")
    expect(panel.locator("[data-prueba=resultado-llenar-curp]")).to_contain_text("No había campos vacíos que llenar")

    # Cambiar la CURP invalida lo sugerido, sin borrar el dato corregido a mano.
    page.fill("#id_curp", erronea)
    expect(page.locator("input[name=f502_fecha_nacimiento]")).to_have_value("")
    expect(page.locator("select[name=f502_sexo]")).to_have_value("")
    expect(page.locator("select[name=f502_entidad_nacimiento]")).to_have_value("DF")
    page.fill("#id_curp", _curp_con_dv("LORM990822MMCLRN0"))
    expect(page.locator("input[name=f502_fecha_nacimiento]")).to_have_value("1999-08-22")
    expect(page.locator("select[name=f502_sexo]")).to_have_value("M")
    expect(page.locator("select[name=f502_entidad_nacimiento]")).to_have_value("DF")


def test_hu_1_1_recorrido_curp_peg_presidente_y_guardabosque(datos_e2e, page, live_server, entrar):
    """A-02 (P-68): en PEG, la CURP del Presidente no muestra botón ni altera al Guardabosque;
    la CURP del Guardabosque sí llena la sección 3 con respuesta visible."""
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={peg.pk}")
    page.wait_for_selector("#formulario-registro")

    curp_pres = _curp_con_dv("GOPA700315HMCZRN0")  # Gómez Paredes Arturo, 1970-03-15, H, MC
    curp_gb = _curp_con_dv("LORM990822MMCLRN0")    # López Ramírez María, 1999-08-22, M, MC

    # 1. CURP del Presidente del Comisariado: valida y avisa iniciales, pero SIN botón y sin tocar sección 3.
    page.fill("input[name=com_presidente_nombre]", "Juan")
    page.fill("input[name=com_presidente_primer_apellido]", "Pérez")
    page.fill("input[name=com_presidente_curp]", curp_pres)
    page.locator("input[name=com_presidente_curp]").blur()
    panel_pres = page.locator("input[name=com_presidente_curp] ~ [data-curp-panel='1']")
    expect(panel_pres).to_contain_text("CURP válida: nac. 1970-03-15")
    expect(panel_pres.locator("[data-prueba=aviso-iniciales-curp]")).to_contain_text("GOPA")
    expect(panel_pres.locator("[data-usar-sugerencia-curp='1']")).to_have_count(0)
    expect(page.locator("input[name=f502_fecha_nacimiento]")).to_have_value("")
    expect(page.locator("select[name=f502_sexo]")).to_have_value("")

    # 2. CURP del Guardabosque: muestra «Llenar con la CURP», llena la sección 3 y responde.
    page.fill("#id_beneficiaria_curp", curp_gb)
    page.locator("#id_beneficiaria_curp").blur()
    panel_gb = page.locator("#id_beneficiaria_curp ~ [data-curp-panel='1']")
    btn_gb = panel_gb.locator("[data-usar-sugerencia-curp='1']")
    expect(btn_gb).to_have_text("Llenar con la CURP")
    expect(panel_gb.locator("[data-prueba=ayuda-llenar-curp]")).to_contain_text("la persona Guardabosque")
    expect(page.locator("input[name=f502_fecha_nacimiento]")).to_have_value("1999-08-22")
    expect(page.locator("select[name=f502_sexo]")).to_have_value("M")
    expect(page.locator("select[name=f502_entidad_nacimiento]")).to_have_value("MC")
    expect(panel_gb.locator("[data-prueba=resultado-llenar-curp]")).to_contain_text(
        "Se llenaron: fecha de nacimiento, sexo, entidad de nacimiento"
    )
    # Al volver a pulsar con todo lleno, informa que no había campos vacíos.
    btn_gb.click()
    expect(panel_gb.locator("[data-prueba=resultado-llenar-curp]")).to_contain_text("No había campos vacíos que llenar")


def test_hu_1_1_recorrido_curp_mfs_comisariado_sin_boton(datos_e2e, page, live_server, entrar):
    """A-02 (P-68): en MFS con núcleo agrario, Presidente/Secretario/Tesorero no muestran botón
    y nunca sobreescriben los campos del FO-PB-502."""
    mfs = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    entrar("del_amecameca")
    page.goto(f"{live_server.url}/recepcion/registrar/?ejercicio={mfs.pk}")
    page.wait_for_selector("#formulario-registro")
    with page.expect_response(lambda r: "/registrar/campos/" in r.url and r.status == 200):
        _elegir(page, "#id_tipo_persona", "^Núcleo agrario")

    for cargo, base17 in [
        ("presidente", "GOPA700315HMCZRN0"),
        ("secretario", "HELM810510MMCHRN0"),
        ("tesorero", "SARC751120HMCSRN0"),
    ]:
        curp_c = _curp_con_dv(base17)
        inp = page.locator(f"input[name=com_{cargo}_curp]")
        inp.fill(curp_c)
        inp.blur()
        panel_c = page.locator(f"input[name=com_{cargo}_curp] ~ [data-curp-panel='1']")
        expect(panel_c).to_contain_text("CURP válida:")
        expect(panel_c.locator("[data-usar-sugerencia-curp='1']")).to_have_count(0)

    expect(page.locator("input[name=f502_fecha_nacimiento]")).to_have_value("")
    expect(page.locator("select[name=f502_sexo]")).to_have_value("")
    expect(page.locator("select[name=f502_entidad_nacimiento]")).to_have_value("")
