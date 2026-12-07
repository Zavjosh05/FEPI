"""Las pestañas de los módulos del expediente (Dictámenes, Contrato, Pagos, Ejecución y Seguimiento) se muestran
bloqueadas mientras la solicitud no llega a la etapa del flujo en que empiezan; las de Recepción siempre se abren."""
import re

import pytest

from nucleo.models import Estado
from recepcion.views import etapa_alcanzada

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403

MODULOS = {"dictamenes", "contrato", "pagos", "ejecucion", "seguimiento"}
RECEPCION = {"solicitud", "requisitos", "validacion", "documentos", "bitacora", "trazabilidad"}


def _pestanas(html):
    """(abiertas, bloqueadas): claves de las pestañas con enlace y de las que se muestran bloqueadas."""
    abiertas = set(re.findall(r'<a class="nav-link[^"]*" href="\?pestana=(\w+)"', html))
    bloqueadas = set(re.findall(r'data-pestana="(\w+)" data-prueba="pestana-bloqueada"', html))
    return abiertas, bloqueadas


def _ver(client, contrasena, usuario, exp, pestana=None):
    client.login(username=usuario, password=contrasena)
    url = f"/recepcion/expediente/{exp.folio}/" + (f"?pestana={pestana}" if pestana else "")
    respuesta = client.get(url)
    assert respuesta.status_code == 200
    return respuesta.content.decode()


def test_nucleo_solicitud_recibida_muestra_bloqueadas_las_pestanas_de_los_modulos(nueva_solicitud, client, contrasena):
    exp = nueva_solicitud()
    assert exp.estado.clave == "recibida"
    abiertas, bloqueadas = _pestanas(_ver(client, contrasena, "del_amecameca", exp))
    assert bloqueadas == MODULOS
    assert RECEPCION <= abiertas and not (abiertas & MODULOS)


def test_nucleo_pedir_una_pestana_bloqueada_muestra_la_solicitud_y_dice_cuando_se_abre(
        nueva_solicitud, client, contrasena):
    exp = nueva_solicitud()
    html = _ver(client, contrasena, "del_amecameca", exp, pestana="pagos")
    assert 'data-prueba="aviso-pestana-bloqueada"' in html
    assert "La pestaña «Pagos» se abre cuando la solicitud llegue a «" in html
    assert 'class="nav-link text-nowrap active" href="?pestana=solicitud"' in html
    assert 'data-prueba="pestana-bloqueada" title="Se abre cuando la solicitud llegue a «' in html


def test_nucleo_validada_abre_dictamenes_y_deja_bloqueado_lo_demas(validada, client, contrasena):
    exp = validada()
    assert exp.estado.clave == "validada"
    abiertas, bloqueadas = _pestanas(_ver(client, contrasena, "del_amecameca", exp))
    assert "dictamenes" in abiertas
    assert bloqueadas == {"contrato", "pagos", "ejecucion", "seguimiento"}
    html = _ver(client, contrasena, "del_amecameca", exp, pestana="dictamenes")
    assert 'data-prueba="aviso-pestana-bloqueada"' not in html


def test_nucleo_contratada_abre_todas_las_pestanas(contratadas, usuarios, client, contrasena):
    _, (exp,) = contratadas("PS")
    assert exp.estado.clave == "contratada"
    abiertas, bloqueadas = _pestanas(_ver(client, contrasena, delegado_de(usuarios, exp).username, exp))
    assert not bloqueadas and MODULOS <= abiertas


def test_nucleo_un_estado_alterno_conserva_las_etapas_ya_alcanzadas_y_uno_final_no_abre_nuevas(validada, nueva_solicitud):
    """Los estados alternos (faltantes, lista de espera…) y los finales (ejercicio cerrado) no cuentan como avance:
    cuenta el estado más avanzado del flujo principal por el que pasó el expediente."""
    exp = validada()
    orden_validada = Estado.objects.get(clave="validada").orden
    exp.estado = Estado.objects.get(clave="lista_espera")
    exp.save()
    assert etapa_alcanzada(exp) == orden_validada

    otra = nueva_solicitud(nombre="Predio cerrado con el ejercicio")
    otra.estado = Estado.objects.get(clave="ejercicio_cerrado")
    otra.save()
    assert etapa_alcanzada(otra) == Estado.objects.get(clave="recibida").orden


@pytest.mark.parametrize("clave, desde", [
    ("dictamenes", "validada"), ("contrato", "aprobada"), ("pagos", "contratada"),
    ("ejecucion", "contratada"), ("seguimiento", "aprobada"),
])
def test_nucleo_cada_modulo_declara_desde_que_estado_se_abre_su_pestana(catalogos, clave, desde):
    from nucleo.extensiones import PESTANAS_EXPEDIENTE

    registro = {p["clave"]: p for p in PESTANAS_EXPEDIENTE}
    assert registro[clave]["desde"] == desde
    estado = Estado.objects.filter(clave=desde).first()
    assert estado is not None and not estado.flujo_alterno and not estado.final
