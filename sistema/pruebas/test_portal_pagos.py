"""W-69, C10 y C11. El primer pago y los siguientes conservan la cuenta activada al firmar."""
from datetime import date

import pytest
from django.utils import timezone

from ejecucion import comprobaciones, verificacion
from nucleo import reloj
from pagos import pagos, solicitudes
from portal import cuentas

from .fixtures_m3 import aprobadas, delegado_de, direccion_de, en_delegacion, modelo_validado, notificadas  # noqa: F401
from .fixtures_m4 import CONTRASENA_PORTAL, CURPS
from .fixtures_m5 import validar_reportes
from .test_portal import _activar, firmado  # noqa: F401

pytestmark = pytest.mark.django_db


def _verificar_plantacion(exp, delegacion, pdf):
    with reloj.en("2026-09-28 10:00"):
        comprobaciones.registrar_envio(delegacion, exp, "aviso_termino", fecha_hecho=date(2026, 9, 25))
    with reloj.en("2026-10-15 10:00"):
        verificacion.registrar_verificacion(
            delegacion, exp, "formato_verificacion", pdf("verificacion.pdf"),
            fecha_visita=date(2026, 9, 30), superficie_verificada="3.6", sobrevivencia="80",
        )


@pytest.mark.parametrize("programa,firma,fechas_pago", [
    ("PS", "2026-08-03", ("2026-08-05", "2026-10-19")),
    ("PEG", "2026-06-16", ("2026-07-20", "2026-09-21", "2026-11-20", "2027-01-20")),
])
def test_hu_4_1_el_acceso_se_conserva_tras_cada_pago(
        programa, firma, fechas_pago, firmado, usuarios, client, pdf, settings, monkeypatch):
    from ejecucion import reportes

    settings.PILOTO_SIN_FECHAS = False
    with reloj.en(f"{firma} 10:00"):
        exp = firmado(programa, curp=CURPS.get(programa))
        if programa == "PEG":
            monkeypatch.setitem(reportes.config(exp), "meses_por_ministracion", {"1": 1, "2": 2, "3": 2, "4": None})
        acuse, codigo, _ = _activar(exp)
        curp = exp.beneficiaria.curp
        titular = cuentas.primer_acceso(curp, codigo, CONTRASENA_PORTAL)
        cuenta = titular.cuenta_externa
        activacion = cuenta.activada_en
        delegacion = delegado_de(usuarios, exp)
        if solicitudes.pide_oficio(exp.programa):
            solicitudes.emitir_oficio(delegacion, exp)
        solicitudes.adjuntar_comprobante(delegacion, exp, pdf("cuenta.pdf"))

    for numero, fecha in enumerate(fechas_pago, start=1):
        if programa == "PS" and numero == 2:
            _verificar_plantacion(exp, delegacion, pdf)
        with reloj.en(f"{fecha} 10:00"):
            if programa == "PEG":
                validar_reportes(usuarios, exp, ministracion=numero)
            sol = solicitudes.enviar_solicitud(direccion_de(usuarios, exp.ejercicio), exp, numero)
            pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")
            pagos.registrar_pago(usuarios["finanzas"], sol, f"PAGO-{numero}", timezone.localdate())
            exp.refresh_from_db()
            assert exp.solicitudes_pago.filter(estado="pagada").count() == numero

            # Cerrar la sesión en cada vuelta obliga a comprobar la contraseña después de cada pago.
            assert exp.acuses.get(tipo="alta_portal") == acuse
            cuenta.refresh_from_db()
            assert cuenta.activada_en == activacion and not cuenta.codigo_hash
            respuesta = client.post("/portal/primer-acceso/", {
                "curp": curp, "codigo": codigo, "contrasena": CONTRASENA_PORTAL, "confirmacion": CONTRASENA_PORTAL,
            })
            assert respuesta.status_code == 200 and "ya se usó" in respuesta.content.decode()
            entrada = client.post("/portal/entrar/", {"curp": curp, "contrasena": CONTRASENA_PORTAL})
            assert entrada.status_code == 302 and entrada.url == "/portal/"
            assert client.session["_auth_user_id"] == str(titular.pk)
            assert client.get(f"/portal/expediente/{exp.folio}/").status_code == 200
            client.post("/portal/salir/")
            assert "_auth_user_id" not in client.session
