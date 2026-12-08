"""Pruebas de nucleo/curp.py y sugerencias de CURP sin sobrescribir (Paso 10, Punto 11)."""
from datetime import date

import pytest

from nucleo import curp


def _hacer_curp(prefijo17):
    return prefijo17 + curp.calcular_digito_verificador(prefijo17)


def test_nucleo_curp_casos_validos_siglo_1900_y_2000_sexo_x_y_ne():
    # Siglo 1900 (carácter 17 dígito '0')
    c_1900 = _hacer_curp("MERL820418MMCNDR0")
    info_1900 = curp.extraer_datos(c_1900)
    assert info_1900["valida"] is True
    assert info_1900["fecha_nacimiento"] == date(1982, 4, 18)
    assert info_1900["sexo"] == "M"
    assert info_1900["entidad_clave"] == "MC"
    assert info_1900["entidad_nombre"] == "Estado de México"
    assert info_1900["nacionalidad"] == "Mexicana"

    # Siglo 2000 (carácter 17 letra 'A'), sexo X y nacido en el extranjero (NE)
    c_2000 = _hacer_curp("GOMJ050910XNEVLR" + "A")
    info_2000 = curp.extraer_datos(c_2000)
    assert info_2000["valida"] is True
    assert info_2000["fecha_nacimiento"] == date(2005, 9, 10)
    assert info_2000["sexo"] == "X"
    assert info_2000["entidad_clave"] == "NE"
    assert info_2000["entidad_nombre"] == "Nacido en el extranjero"
    assert info_2000["nacionalidad"] == ""


def test_nucleo_curp_digito_verificador_erroneo():
    c_ok = _hacer_curp("MERL820418MMCNDR0")
    dv_malo = "0" if c_ok[-1] != "0" else "1"
    c_mal = c_ok[:17] + dv_malo
    info = curp.extraer_datos(c_mal)
    assert info["valida"] is False
    assert any("dígito verificador" in e.lower() for e in info["errores"])


def test_nucleo_curp_iniciales_maria_jose_preposiciones_y_altisonantes():
    # MARIA omitible en nombre compuesto + preposición DE LA
    assert curp.iniciales_esperadas("María Elena", "De la Cruz", "Rojas") == "CURE"
    assert curp.iniciales_esperadas("José Antonio", "Pérez", "López") == "PELA"
    # Palabra altisonante (BACA -> BXCA)
    assert curp.iniciales_esperadas("Ana", "Baca", "Castro") == "BXCA"

    # Aviso no bloqueante cuando no coinciden las iniciales
    c_ok = _hacer_curp("MERL820418MMCNDR0")
    assert curp.comprobar_iniciales(c_ok, "Laura", "Mendoza", "Ruiz") == ""
    aviso = curp.comprobar_iniciales(c_ok, "Pedro", "González", "López")
    assert "no coinciden" in aviso.lower()


def test_nucleo_curp_sugerencia_nunca_sobrescribe_lo_capturado():
    c_ok = _hacer_curp("MERL820418MMCNDR0")
    ya_escrito = {"fecha_nacimiento": "1990-01-01", "sexo": "", "entidad_nacimiento": "", "nacionalidad": ""}
    resultado, info = curp.aplicar_sugerencias_sin_sobrescribir(ya_escrito, c_ok)
    assert info["valida"] is True
    # Conserva fecha que ya escribió la persona, llena solo los campos vacíos
    assert resultado["fecha_nacimiento"] == "1990-01-01"
    assert resultado["sexo"] == "M"
    assert resultado["entidad_nacimiento"] == "Estado de México"
    assert resultado["nacionalidad"] == "Mexicana"
