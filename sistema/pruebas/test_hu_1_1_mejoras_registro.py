"""Pruebas rápidas de las mejoras del formulario de registro (HU-1.1: ME-01 a ME-04)."""
from html.parser import HTMLParser

import pytest
from django.urls import reverse

from nucleo.models import Ejercicio, Expediente, Municipio

pytestmark = pytest.mark.django_db

PROGRAMAS = ("CC", "MFS", "PS", "RHF", "PSA", "PEG")


class _ParserFilasDocumentos(HTMLParser):
    """Extrae las filas <tr data-req-clave=...> con su select doc_estado_* y si incluyen aviso."""

    def __init__(self):
        super().__init__()
        self.filas = []
        self._fila = None
        self._en_select = False
        self._en_option = False
        self._opt_actual = None

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "tr" and d.get("data-req-clave"):
            self._fila = {
                "clave": d["data-req-clave"],
                "obligatorio": "req-obligatorio" in (d.get("class") or "").split(),
                "select_name": None,
                "options": [],
                "tiene_aviso": False,
            }
            return
        if self._fila is None:
            return
        if d.get("data-prueba") == "aviso-entregado-sin-archivo":
            self._fila["tiene_aviso"] = True
        if tag == "select" and (d.get("name") or "").startswith("doc_estado_"):
            self._fila["select_name"] = d["name"]
            self._en_select = True
        elif tag == "option" and self._en_select:
            self._en_option = True
            self._opt_actual = {
                "value": d.get("value", ""),
                "selected": "selected" in d,
                "texto": "",
            }

    def handle_data(self, data):
        if self._en_option and self._opt_actual is not None:
            self._opt_actual["texto"] += data

    def handle_endtag(self, tag):
        if tag == "option" and self._en_option:
            if self._opt_actual is not None:
                self._opt_actual["texto"] = self._opt_actual["texto"].strip()
                self._fila["options"].append(self._opt_actual)
            self._opt_actual = None
            self._en_option = False
        elif tag == "select" and self._en_select:
            self._en_select = False
        elif tag == "tr" and self._fila is not None:
            self.filas.append(self._fila)
            self._fila = None


class _BuscadorElemento(HTMLParser):
    """Localiza el primer elemento con data-prueba=<valor> y devuelve su lista de clases."""

    def __init__(self, prueba):
        super().__init__()
        self.prueba = prueba
        self.clases = None

    def handle_starttag(self, tag, attrs):
        if self.clases is not None:
            return
        d = dict(attrs)
        if d.get("data-prueba") == self.prueba:
            self.clases = (d.get("class") or "").split()


def _clases_de_elemento(html, prueba):
    parser = _BuscadorElemento(prueba)
    parser.feed(html)
    return parser.clases


def test_hu_1_1_me02_mapa_oculto_en_peg_y_visible_en_cinco_programas(client, usuarios, catalogos):
    """ME-02: en PEG no se muestra el mapa del municipio pero se conserva la verificación de Delegación;
    en los otros cinco programas sí aparece #mapa-municipio-registro."""
    client.force_login(usuarios["del_amecameca"])
    url_registro = reverse("recepcion:registrar")
    url_delegacion = reverse("recepcion:delegacion_municipio")

    for clave in PROGRAMAS:
        ej = Ejercicio.objects.get(programa__clave=clave, anio=2026)
        resp = client.get(url_registro, {"ejercicio": ej.pk})
        assert resp.status_code == 200
        html = resp.content.decode()
        if clave == "PEG":
            assert 'id="mapa-municipio-registro"' not in html
            assert f'hx-get="{url_delegacion}"' in html
            assert 'id="delegacion-municipio"' in html
            assert 'hx-target="#delegacion-municipio"' in html
        else:
            assert 'id="mapa-municipio-registro"' in html, f"{clave} debe mostrar el mapa del municipio"


def test_hu_1_1_me03_peg_diferencia_criterio_812_h_de_cobeneficiaria_816_h(client, usuarios, catalogos):
    """ME-03: PEG distingue explícitamente el criterio de priorización 8.1.2 h) de la persona cobeneficiaria 8.1.6 h."""
    client.force_login(usuarios["del_amecameca"])
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    resp = client.get(reverse("recepcion:registrar"), {"ejercicio": peg.pk})
    assert resp.status_code == 200
    html = resp.content.decode()

    assert "Criterio 8.1.2 h)" in html
    assert "Registrar una persona cobeneficiaria" in html
    assert "ROP 8.1.6, inciso h" in html
    assert "Persona cobeneficiaria (opcional · no suma puntos)" in html
    assert "Se registra persona cobeneficiaria (8.1.6 h)" not in html


def test_hu_1_1_me04_documentos_inician_sin_estatus_y_traen_aviso_en_seis_programas(client, usuarios, catalogos):
    """ME-04: en los seis programas las filas obligatorias inician sin estatus preseleccionado, no ofrecen
    «no_aplica», traen el aviso de entregado sin archivo, y el servidor rechaza estatus vacío en POST."""
    client.force_login(usuarios["del_amecameca"])
    url_registro = reverse("recepcion:registrar")
    clave_oblig_cc = None

    for clave in PROGRAMAS:
        ej = Ejercicio.objects.get(programa__clave=clave, anio=2026)
        resp = client.get(url_registro, {"ejercicio": ej.pk})
        assert resp.status_code == 200
        html = resp.content.decode()

        parser = _ParserFilasDocumentos()
        parser.feed(html)
        filas_oblig = [f for f in parser.filas if f["obligatorio"]]
        assert filas_oblig, f"{clave}: debe listar al menos un requisito obligatorio"
        if clave == "CC":
            clave_oblig_cc = filas_oblig[0]["clave"]

        for fila in parser.filas:
            assert not any(
                o["value"] == "no_aplica" for o in fila["options"]
            ), f"{clave} / {fila['clave']}: no debe ofrecer la opción no_aplica"

        for fila in filas_oblig:
            assert fila["select_name"] == f"doc_estado_{fila['clave']}"
            opc_vacia = [o for o in fila["options"] if o["value"] == ""]
            assert opc_vacia and opc_vacia[0]["selected"], (
                f"{clave} / {fila['clave']}: la opción vacía debe iniciar seleccionada"
            )
            opc_entregado = [o for o in fila["options"] if o["value"] == "entregado"]
            assert opc_entregado and not opc_entregado[0]["selected"], (
                f"{clave} / {fila['clave']}: 'entregado' no debe iniciar seleccionado"
            )
            assert fila["tiene_aviso"], (
                f"{clave} / {fila['clave']}: debe incluir data-prueba='aviso-entregado-sin-archivo'"
            )

    # Al enviar POST con doc_estado_<clave>="" en un requisito obligatorio, el servidor lo rechaza mencionando la clave
    ej_cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    tp_cc = ej_cc.tipos_persona.get(clave="fisica")
    mod_cc = ej_cc.modalidades.get(clave="reforestacion")
    mun = Municipio.objects.get(nombre="Amecameca")
    antes = Expediente.objects.count()

    resp_post = client.post(
        url_registro,
        {
            "ejercicio": ej_cc.pk,
            "tipo_persona": tp_cc.pk,
            "modalidad": mod_cc.pk,
            "municipio": mun.pk,
            f"doc_estado_{clave_oblig_cc}": "",
        },
    )
    assert resp_post.status_code == 200
    assert Expediente.objects.count() == antes
    mensajes = [str(m) for m in resp_post.context["messages"]]
    errores_form = [str(e) for e in resp_post.context["form"].non_field_errors()]
    assert any(clave_oblig_cc in m for m in mensajes + errores_form), (
        f"Se esperaba error mencionando {clave_oblig_cc}; obtenidos: {mensajes + errores_form}"
    )


def test_hu_1_1_me01_bloque_refrendo_incluye_aviso_pendiente(client, usuarios, catalogos):
    """ME-01: al activar refrendo sin folio anterior, el bloque muestra el aviso pendiente;
    con folio capturado, el aviso lleva la clase d-none."""
    client.force_login(usuarios["del_amecameca"])
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    url_campos = reverse("recepcion:campos_registro")

    resp_sin = client.post(url_campos, {"ejercicio": cc.pk, "es_refrendo": "on"})
    assert resp_sin.status_code == 200
    html_sin = resp_sin.content.decode()
    assert 'data-prueba="bloque-registro-anterior"' in html_sin
    clases_sin = _clases_de_elemento(html_sin, "aviso-refrendo-pendiente")
    assert clases_sin is not None
    assert "d-none" not in clases_sin

    resp_con = client.post(
        url_campos,
        {"ejercicio": cc.pk, "es_refrendo": "on", "folio_predio": "CC-2025-AME-0001"},
    )
    assert resp_con.status_code == 200
    html_con = resp_con.content.decode()
    assert 'data-prueba="bloque-registro-anterior"' in html_con
    clases_con = _clases_de_elemento(html_con, "aviso-refrendo-pendiente")
    assert clases_con is not None
    assert "d-none" in clases_con
