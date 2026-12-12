"""Calculadora forestal enlazada desde el sistema: la sirve Nginx en /calculadora/ (docs/calculadora) y la pantalla de
entrada y el menú llevan a ella sin pedir sesión."""
from pathlib import Path

import pytest

pytestmark = pytest.mark.django_db
SISTEMA = Path(__file__).resolve().parents[1]


def test_la_entrada_y_el_menu_enlazan_la_calculadora(client, usuarios, contrasena):
    html = client.get("/entrar/").content.decode()
    assert 'data-prueba="enlace-calculadora"' in html and 'href="/calculadora/"' in html
    assert html.count('href="/calculadora/"') == 1
    assert 'data-prueba="menu-calculadora"' not in html
    client.login(username="del_amecameca", password=contrasena)
    html = client.get("/bandeja/").content.decode()
    assert 'data-prueba="menu-calculadora"' in html and 'href="/calculadora/"' in html
    assert 'data-prueba="pie-convocatorias"' in html and 'data-prueba="pie-historico"' in html


def test_nginx_sirve_la_pagina_de_la_calculadora_desde_docs():
    conf = (SISTEMA / "docker" / "nginx.conf").read_text(encoding="utf-8")
    assert "location /calculadora/" in conf and "alias /srv/docs/calculadora/;" in conf
    assert "../docs:/srv/docs:ro" in (SISTEMA / "docker-compose.yml").read_text(encoding="utf-8")
    docs = SISTEMA.parent / "docs"
    if docs.exists():                                  # en el contenedor de pruebas solo está montado sistema/
        assert (docs / "calculadora" / "index.html").exists()


def test_nginx_busca_la_direccion_de_web_en_cada_peticion():
    """P-46: tras `docker compose up --build` el contenedor web cambia de dirección; Nginx no debe fijarla al arrancar."""
    conf = (SISTEMA / "docker" / "nginx.conf").read_text(encoding="utf-8")
    assert "resolver 127.0.0.11" in conf                       # DNS interno de Docker
    assert "set $django http://web:8000;" in conf and "proxy_pass $django;" in conf
    sin_comentarios = "\n".join(linea.split("#")[0] for linea in conf.splitlines())
    assert "upstream" not in sin_comentarios and "proxy_pass http://" not in sin_comentarios


def test_nginx_declara_la_codificacion_de_la_calculadora():
    """RU-20: la cabecera de la página lleva su juego de caracteres; solo en /calculadora/, sin tocar los archivos."""
    conf = (SISTEMA / "docker" / "nginx.conf").read_text(encoding="utf-8")
    bloque = conf.split("location /calculadora/ {", 1)[1].split("}", 1)[0]
    assert "charset utf-8;" in bloque and conf.count("charset utf-8;") == 1
