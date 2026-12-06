"""Apoyo de pruebas (P-45): en qué hojas del PDF queda cada parte de un documento.

Se maqueta el HTML con WeasyPrint (el mismo que usa ``nucleo.acuses._render_pdf``) y se recorren las cajas de cada
hoja. ``hojas_del_resultado`` corre un relleno de altura creciente antes de un apartado para que este pase por todas
las posiciones de la hoja, y dice en qué hojas quedó el título del apartado, el recuadro del resultado y el sello.
"""
from weasyprint import HTML


def _hojas(documento, coincide):
    hojas = set()
    for n, hoja in enumerate(documento.pages, start=1):
        for caja in hoja._page_box.descendants():
            elemento = getattr(caja, "element", None)
            if elemento is not None and coincide(elemento):
                hojas.add(n)
    return hojas


def _clase(nombre):
    return lambda e: nombre in (e.get("class") or "").split()


def hojas_del_resultado(html, titulo="V. Dictamen", rellenos=range(0, 1000, 25)):
    """[(relleno en px, hojas del título, hojas del recuadro «resultado», hojas del sello)] para cada relleno."""
    marca = f"<h2>{titulo}</h2>"
    assert html.count(marca) == 1, f"el documento no trae una sola vez el apartado «{titulo}»"
    salida = []
    for alto in rellenos:
        documento = HTML(string=html.replace(marca, f'<div style="height:{alto}px"></div>{marca}')).render()
        es_titulo = lambda e: e.tag == "h2" and titulo in "".join(e.itertext())  # noqa: E731
        salida.append((alto, _hojas(documento, es_titulo), _hojas(documento, _clase("resultado")),
                       _hojas(documento, _clase("sello"))))
    return salida
