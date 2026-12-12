"""U14.b · HU-8.4 · Ningún enlace propio lleva a «No existe el expediente» ni a «Prohibido» (RU-03, RU-04).

Recorre, cuenta por cuenta, la bandeja, el menú y las páginas que se enlazan desde ahí (un nivel más), y abre cada
enlace interno que se ofrece. Un folio que la cuenta no puede abrir se muestra como texto con la unidad que lo atiende,
sin ampliar permisos ni revelar más de lo que ya se veía."""
import re
from datetime import date
from urllib.parse import urlsplit

import pytest
from django.urls import NoReverseMatch, reverse

from dictamen.models import SesionComite
from nucleo import extensiones, reloj
from nucleo.models import Usuario
from seguimiento import incumplimientos

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_6_3 import _concluida

pytestmark = pytest.mark.django_db

HREF = re.compile(r'href="(/[^"#]*)')
# Descargas, archivos y salidas: no son páginas de navegación.
OMITIR = re.compile(r"/salir|/logout|/admin/|/static/|/media/|/archivo|/descargar|/pdf|\.pdf|\.zip|\.csv|\.kml|\.geojson"
                    r"|exportar|formato=|/acuse/|/imprimir|/calculadora")
EXPEDIENTE = re.compile(r"^/recepcion/expediente/[^/]+/")
LIMITE_PAGINAS = 60


def _enlaces(html):
    return {h.replace("&amp;", "&") for h in HREF.findall(html) if not OMITIR.search(h)}


def _inicio(usuario):
    paginas = [reverse("nucleo:bandeja")]
    for m in extensiones.MENU:
        try:
            paginas.append(reverse(m["url"]))
        except NoReverseMatch:
            pass
    return paginas


def _rotos(client, usuario):
    """Enlaces ofrecidos a la cuenta que terminan en 403 o 404, con la página que los ofrece."""
    client.force_login(usuario)
    vistas, cola, rotos, abiertos = {}, list(_inicio(usuario)), [], set()
    nivel = {u: 0 for u in cola}
    while cola and len(vistas) < LIMITE_PAGINAS:
        url = cola.pop(0)
        if url in vistas:
            continue
        r = client.get(url)
        vistas[url] = r.status_code
        if r.status_code != 200 or "text/html" not in r.get("Content-Type", ""):
            continue
        for h in sorted(_enlaces(r.content.decode())):
            if EXPEDIENTE.match(h) or h in abiertos:
                destino = urlsplit(h).path
                if destino in abiertos:
                    continue
                abiertos.add(destino)
                codigo = client.get(h).status_code
                if codigo in (403, 404):
                    rotos.append(f"{usuario.username}: {url} → {h} ({codigo})")
                continue
            if h not in nivel and nivel[url] < 1:
                nivel[h] = nivel[url] + 1
                cola.append(h)
            elif h not in vistas and nivel.get(h, 9) > 1:
                abiertos.add(h)
                codigo = client.get(h).status_code
                if codigo in (403, 404):
                    rotos.append(f"{usuario.username}: {url} → {h} ({codigo})")
    for url, codigo in vistas.items():
        if codigo in (403, 404) and nivel.get(url, 0) > 0:
            rotos.append(f"{usuario.username}: … → {url} ({codigo})")
    return rotos


def _cuatro_programas(pagada, peg_contratado, entregado, usuarios):
    _concluida(pagada, usuarios)                            # CC verificado y concluido
    with reloj.en("2026-09-01 10:00"):
        otro = pagada("PS")
        incumplimientos.avisar_omision(usuarios["dir_drff"], otro, "Falta la evidencia.", date(2026, 9, 15))
    peg_contratado()
    psa, _ = entregado()                                    # PSAHEM con el cheque entregado
    return psa


def test_u14_b_ningun_enlace_ofrecido_termina_en_403_o_404(pagada, peg_contratado, entregado, usuarios, client):
    _cuatro_programas(pagada, peg_contratado, entregado, usuarios)
    rotos = []
    for u in Usuario.objects.filter(cuenta_externa__isnull=True).exclude(username="admin").order_by("username"):
        rotos += _rotos(client, u)
    assert not rotos, f"{len(rotos)} enlaces rotos:\n" + "\n".join(rotos[:60])


def test_u14_b_el_folio_sin_acceso_dice_quien_lo_atiende_y_cada_direccion_ve_sus_sesiones(pagada, peg_contratado, entregado,
                                                                                          usuarios, client):
    psa = _cuatro_programas(pagada, peg_contratado, entregado, usuarios)
    sesion = SesionComite.objects.filter(ejercicio__programa__clave="PSA").first()
    client.force_login(usuarios["comite"])
    html = client.get(reverse("dictamen:sesion", args=[sesion.pk]) + "?pestana=dictamenes").content.decode()
    assert psa.folio in html and 'data-prueba="folio-sin-acceso"' in html
    assert f'href="/recepcion/expediente/{psa.folio}/' not in html
    client.force_login(usuarios["dir_dpf"])                   # solo PEG
    lista = client.get(reverse("dictamen:sesiones")).content.decode()
    for s in SesionComite.objects.select_related("ejercicio__programa"):
        enlace = f'href="{reverse("dictamen:sesion", args=[s.pk])}"'
        assert (enlace in lista) == (s.ejercicio.programa.clave == "PEG"), s
