"""Pruebas del Paso 20 (HU-8.7 · Punto 13): interfaz del verificador de cumplimiento y Acta de verificación PDF."""
from datetime import date
from decimal import Decimal
import json
import struct
import zlib

import pytest
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from ejecucion import verificacion, verificador_campo
from nucleo import asignacion as srv_asig, montos, reloj
from nucleo.models import EtapaAsignacion

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_4_2 import _por_verificar

pytestmark = pytest.mark.django_db


def _png_evidencia(nombre="verif.png"):
    def _chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00\x00\xff\x00\x00\x00\x00\xff\x00\xff\xff\x00")
    data = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")
    return SimpleUploadedFile(nombre, data, content_type="image/png")


def test_hu_8_7_verificador_solo_ve_sus_asignaciones(client, pagada, usuarios):
    """El verificador solo ve expedientes asignados a él en etapa verificación; otro verificador recibe 403."""
    exp = _por_verificar(pagada, usuarios, "CC", "2026-11-12 10:00", date(2026, 11, 11))
    tit = usuarios["tit_amecameca"]
    ver_ame = usuarios["ver_amecameca"]
    ver_valle = usuarios["ver_valle"]

    srv_asig.asignar_manual(tit, exp, EtapaAsignacion.VERIFICACION, ver_ame, unidad=exp.delegacion)

    client.force_login(ver_ame)
    r_ok = client.get(reverse("nucleo:verificacion_inicio"))
    assert r_ok.status_code == 200 and exp.folio in r_ok.content.decode()
    assert client.get(reverse("nucleo:verificacion_detalle", args=[exp.folio])).status_code == 200

    client.force_login(ver_valle)
    assert exp.folio not in client.get(reverse("nucleo:verificacion_inicio")).content.decode()
    assert client.get(reverse("nucleo:verificacion_detalle", args=[exp.folio])).status_code == 403
    with pytest.raises(PermissionDenied):
        verificador_campo.obtener_expediente_verificador(ver_valle, exp.folio)


def test_hu_8_7_acta_verificacion_alimenta_hu_4_2_y_pago_proporcional(client, pagada, usuarios):
    """Desde `/verificacion/<folio>/` el verificador evalúa los compromisos, registra 5.4 de 6 ha con fotos,
    genera el PDF «Acta de verificación en campo» y alimenta HU-4.2 (ajuste 90 % y pago proporcional)."""
    exp = _por_verificar(pagada, usuarios, "CC", "2026-11-12 10:00", date(2026, 11, 11))
    tit = usuarios["tit_amecameca"]
    ver_ame = usuarios["ver_amecameca"]
    srv_asig.asignar_manual(tit, exp, EtapaAsignacion.VERIFICACION, ver_ame, unidad=exp.delegacion)

    comp = verificador_campo.compromisos_del_expediente(exp)
    assert any(it["clave"] == "fo_pb_520_b" for it in comp["items"])

    with reloj.en("2026-11-20 13:00"):
        # Paso 22 (Punto 23): estado parcial/no_cumplido exige comentario obligatorio
        with pytest.raises(Exception, match="comentario u observación"):
            verificador_campo.registrar_verificacion_desde_campo(
                ver_ame, exp, fecha_visita=date(2026, 11, 18), superficie_verificada="5.4",
                lista_comprobacion=[
                    {"clave": "superficie_comprometida", "titulo": "Superficie", "estado": "parcial", "nota": ""},
                ],
            )
        res = verificador_campo.registrar_verificacion_desde_campo(
            ver_ame,
            exp,
            fecha_visita=date(2026, 11, 18),
            superficie_verificada="5.4",
            lista_comprobacion=[
                {
                    "clave": "superficie_comprometida", "titulo": "Superficie", "estado": "parcial",
                    "cantidad": "5.4 ha", "nota": "Faltan 0.6 ha en ladera norte",
                },
                {
                    "clave": "fo_pb_520_b", "titulo": "Actividades FO-PB-520-B", "estado": "cumplido",
                    "cantidad": "100 %", "nota": "Nota que debe limpiarse al aprobar",
                },
                {"clave": "vigilancia", "titulo": "Vigilancia", "estado": "cumplido", "cantidad": "Sí"},
            ],
            observaciones="Verificación en sitio con 90 % de superficie atendida.",
            fotos=[_png_evidencia("parcela_1.png")],
        )

    verif = res["verificacion"]
    acta = res["acta"]
    assert acta is not None and acta.tipo == "acta_verificacion"
    assert len(res["fotos"]) == 1
    assert verif.superficie_verificada_ha == Decimal("5.4")
    assert verif.ajuste_pct == Decimal("90.00")
    assert verif.datos["acta_acuse_folio"] == acta.folio
    assert len(verif.datos["lista_comprobacion"]) == 3
    por_clave = {it["clave"]: it for it in verif.datos["lista_comprobacion"]}
    assert por_clave["superficie_comprometida"]["nota"] == "Faltan 0.6 ha en ladera norte"
    assert por_clave["fo_pb_520_b"]["nota"] == ""

    exp.refresh_from_db()
    assert exp.estado.clave == "verificada"
    # Pago proporcional de HU-4.2 aplicado sobre el monto (5.4 ha × $2,000 - $8,400 = $2,400)
    m = montos.monto_si_aprobado(exp)
    assert m.ministraciones[-1].importe == Decimal("2400.00")
    assert "FO-PB-520-B" in json.dumps(acta.contenido, ensure_ascii=False)
