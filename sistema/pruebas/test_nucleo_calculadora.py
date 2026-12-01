"""Calculadora forestal enlazada desde el sistema: la sirve Nginx en /calculadora/ (docs/calculadora) y la pantalla de
entrada y el menú llevan a ella sin pedir sesión."""
from pathlib import Path

import pytest

pytestmark = pytest.mark.django_db
SISTEMA = Path(__file__).resolve().parents[1]


def test_la_entrada_y_el_menu_enlazan_la_calculadora(client, usuarios, contrasena):
    html = client.get("/entrar/").content.decode()
    assert 'data-prueba="enlace-calculadora"' in html and 'href="/calculadora/"' in html
    client.login(username="del_amecameca", password=contrasena)
    html = client.get("/bandeja/").content.decode()
    assert 'data-prueba="menu-calculadora"' in html and 'href="/calculadora/"' in html


def test_nginx_sirve_la_pagina_de_la_calculadora_desde_docs():
    conf = (SISTEMA / "docker" / "nginx.conf").read_text(encoding="utf-8")
    assert "location /calculadora/" in conf and "alias /srv/docs/calculadora/;" in conf
    assert "../docs:/srv/docs:ro" in (SISTEMA / "docker-compose.yml").read_text(encoding="utf-8")
    docs = SISTEMA.parent / "docs"
    if docs.exists():                                  # en el contenedor de pruebas solo está montado sistema/
        assert (docs / "calculadora" / "index.html").exists()
