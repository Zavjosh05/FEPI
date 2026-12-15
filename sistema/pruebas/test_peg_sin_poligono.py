"""PEG no lleva polígono ni superficie: el dictamen técnico y los listados no los mencionan (decisión de Joshua, 14-dic-2026)."""
import re
import sys
from pathlib import Path

import pytest
from django.urls import reverse

from dictamen import documentos, tecnico
from dictamen.models import DictamenTecnico

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m2 import registrar_peg

pytestmark = pytest.mark.django_db

PROHIBIDO = re.compile(r"pol[ií]gono|cartogr[aá]fic|superficie factible|superficie solicitada|leaflet", re.I)


def _sin_prohibido(texto):
    m = PROHIBIDO.search(texto)
    assert m is None, texto[max(0, m.start() - 120):m.end() + 60]


def _texto(html):
    sin_codigo = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", html)
    return " ".join(re.sub(r"<[^>]+>", " ", sin_codigo).split())


def test_peg_la_pantalla_del_dictamen_tecnico_no_trae_mapa_ni_superficie(peg, usuarios, client):
    exp = registrar_peg(usuarios, peg, nombre="Guardabosque sin mapa")
    client.force_login(usuarios["dir_dpf"])
    html = client.get(reverse("dictamen:tecnico", args=[exp.folio])).content.decode()
    assert reverse("dictamen:tecnico_mapa", args=[exp.folio]) not in html and "leaflet.js" not in html
    _sin_prohibido(_texto(html))
    assert 'data-prueba="plazo-sin-poligono"' in html


def test_peg_el_pdf_y_la_fundamentacion_del_dictamen_tecnico_no_hablan_de_poligono(peg, usuarios, client):
    exp = registrar_peg(usuarios, peg, nombre="Guardabosque PDF")
    d = tecnico.dictaminar(usuarios["dir_dpf"], exp, "factible", "Cumple los criterios del PEG")
    assert d.superficie_factible_ha is None
    assert documentos.fundamentacion_tecnica(d)["resultados_automaticos"] == []
    texto = _texto(documentos.html_tecnico(d, "DT-PRUEBA"))
    _sin_prohibido(texto)
    assert "Superficie" not in texto
    assert "II. Verificación de los criterios" in texto and "IV. Dictamen" in texto

    # Un dictamen anterior con superficie 0 guardada tampoco la muestra.
    DictamenTecnico.objects.filter(pk=d.pk).update(superficie_factible_ha=0)
    client.force_login(usuarios["dir_dpf"])
    html = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=dictamenes").content.decode()
    pagina = _texto(html)
    assert "Superficie factible" not in pagina and "sin polígono" not in pagina
    html = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=solicitud").content.decode()
    assert "Superficie solicitada" not in _texto(html)


def test_peg_los_listados_no_traen_columna_de_superficie(peg, usuarios, client):
    exp = registrar_peg(usuarios, peg, nombre="Guardabosque listado")
    tecnico.dictaminar(usuarios["dir_dpf"], exp, "factible", "Cumple")
    client.force_login(usuarios["dir_dpf"])
    for nombre in ("dictamen:candidatos", "dictamen:beneficiarios"):
        html = client.get(reverse(nombre) + f"?ejercicio={peg.pk}").content.decode()
        assert "Superficie" not in _texto(html) and " ha " not in _texto(html), nombre


def test_peg_la_guia_dice_que_la_visita_no_aplica():
    raiz = Path(__file__).resolve().parents[2]
    if not (raiz / "herramientas" / "casos_guia.py").exists():
        pytest.skip("Sin la carpeta herramientas en el contenedor")
    sys.path.insert(0, str(raiz / "herramientas"))
    import casos_guia

    assert casos_guia.que_hace("PEG", "visita").startswith("No aplica en PEG")
    assert "polígono levantado" in casos_guia.que_hace("PS", "visita")
