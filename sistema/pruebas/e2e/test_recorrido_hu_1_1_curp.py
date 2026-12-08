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

    # 4. «Usar sugerencia» llena fecha, sexo y entidad (por su clave) sin sobrescribir lo ya capturado.
    page.fill("input[name=f502_fecha_nacimiento]", "")
    page.select_option("select[name=f502_entidad_nacimiento]", "")
    page.select_option("select[name=f502_sexo]", "")
    panel.locator("[data-usar-sugerencia-curp='1']").click()
    expect(page.locator("input[name=f502_fecha_nacimiento]")).to_have_value("1984-06-20")
    expect(page.locator("select[name=f502_sexo]")).to_have_value("H")
    expect(page.locator("select[name=f502_entidad_nacimiento]")).to_have_value("MC")
    expect(page.locator("input[name=f502_nacionalidad]")).to_have_value(re.compile("Mexicana"))

    # Lo capturado a mano no se sobrescribe.
    page.select_option("select[name=f502_entidad_nacimiento]", "DF")
    panel.locator("[data-usar-sugerencia-curp='1']").click()
    expect(page.locator("select[name=f502_entidad_nacimiento]")).to_have_value("DF")
