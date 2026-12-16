"""P-206 · Cuando el sistema toma «ahora» (sin hora capturada en pantalla), un atraso de unos segundos en el reloj del equipo
no rechaza el paso por quedar «antes» del anterior. Una hora capturada que sí es anterior se sigue rechazando.

No usa el reloj simulado: sustituye ``timezone.now`` para que regrese unos segundos, como pasa con el reloj de WSL.
"""
from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from contrato import firma, publicacion
from nucleo.demo import archivo_demo

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de, elementos_propios

pytestmark = pytest.mark.django_db


@pytest.fixture
def reloj_atrasado(monkeypatch):
    """``reloj_atrasado(referencia)``: desde ahí, ``timezone.now()`` regresa 5 segundos antes de ``referencia``."""
    def _atrasar(referencia):
        monkeypatch.setattr(timezone, "now", lambda: referencia - timedelta(seconds=5))
    return _atrasar


def test_p206_la_notificacion_sin_hora_no_queda_antes_de_su_envio(aprobadas, usuarios, reloj_atrasado):
    sesion, exps = aprobadas("CC", cuantas=1)
    publicacion.publicar(usuarios["dir_drff"], sesion)
    n = exps[0].notificaciones.get()
    with pytest.raises(ValidationError, match="anterior a su envío"):      # capturada: la regla sigue
        publicacion.registrar_entrega(usuarios["del_amecameca"], n, "personal", fecha_hora=n.enviada_en - timedelta(hours=1))
    reloj_atrasado(n.enviada_en)
    publicacion.registrar_entrega(usuarios["del_amecameca"], n, "personal")
    n.refresh_from_db()
    assert n.notificada_en >= n.enviada_en


def test_p206_la_firma_sin_hora_no_queda_antes_del_envio_del_contrato(en_delegacion, usuarios, reloj_atrasado):
    _, (exp,) = en_delegacion("PS", cuantas=1)
    contrato = exp.contrato
    puntos = [p["clave"] for p in firma.puntos_de_verificacion(exp)]
    with pytest.raises(ValidationError, match="anterior al envío del contrato"):
        firma.registrar_firma(delegado_de(usuarios, exp), exp, contrato.enviado_en - timedelta(hours=1), "persona",
                              exp.beneficiaria.nombre, archivo_demo("firmado.pdf"), puntos, elementos_propios(exp))
    reloj_atrasado(contrato.enviado_en)
    firma.registrar_firma(delegado_de(usuarios, exp), exp, None, "persona", exp.beneficiaria.nombre,
                          archivo_demo("firmado.pdf"), puntos, elementos_propios(exp))
    contrato.refresh_from_db()
    assert contrato.firmado_en >= contrato.enviado_en


def test_p206_la_publicacion_sin_hora_no_queda_antes_del_acta(aprobadas, usuarios, reloj_atrasado):
    sesion, _ = aprobadas("CC", cuantas=1)
    reloj_atrasado(sesion.acta_fecha)
    pub = publicacion.publicar(usuarios["dir_drff"], sesion)
    assert pub.renglones.exists()
