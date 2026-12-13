"""Pruebas del Paso 20 (HU-8.7 · Punto 13): interfaz del verificador de cumplimiento y Acta de verificación PDF."""
from datetime import date
from decimal import Decimal
import json
import struct
import zlib

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from ejecucion import verificacion, verificador_campo
from ejecucion.registro import siguiente_paso as ejecucion_siguiente_paso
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
        with pytest.raises(ValidationError, match="comentario u observación"):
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
    assert "Faltan 0.6 ha en ladera norte" in str(acta.contenido)
    assert verificacion.fuente_verificacion(exp, 2)[0]


@pytest.mark.parametrize("clave", ["CC", "PS", "RHF", "PSA"])
def test_hu_8_7_discrepancia_pendiente_y_aclaracion(client, pagada, usuarios, clave):
    """HU-4.2 y HU-5.1. Se prueba la fuente de campo sin sustituir la instrucción del Comité."""
    from pagos import solicitudes

    if clave == "PSA":
        exp = _por_verificar(pagada, usuarios, clave, cuantas=2)[1]
        sede = "valle"
    else:
        exp = _por_verificar(pagada, usuarios, clave, "2026-11-12 10:00", date(2026, 11, 11))
        sede = "amecameca"
    ver = usuarios["ver_" + sede]
    srv_asig.asignar_manual(usuarios["tit_" + sede], exp, EtapaAsignacion.VERIFICACION, ver)
    url = reverse("nucleo:verificacion_detalle", args=[exp.folio])
    lista = verificador_campo.compromisos_del_expediente(exp)
    datos = {"fecha_visita": "2026-11-19", "superficie_verificada": str(lista["superficie_aprobada_ha"])}
    if clave in ("PS", "RHF"):
        datos["sobrevivencia"] = "90"
    for item in lista["items"]:
        datos["comp_estado_" + item["clave"]] = "cumplido"
    punto = lista["items"][-1]["clave"]
    datos["comp_estado_" + punto] = "no_cumplido"
    datos["comp_nota_" + punto] = "Actividad pendiente de atender"
    fuente = solicitudes.FUENTES["verificacion_campo"]
    with reloj.en("2026-11-20 10:00"):
        client.force_login(ver)
        pagina = client.post(url, {**datos, "fotos": _png_evidencia()}, follow=True)
        exp.refresh_from_db()
        assert exp.estado.clave == "comprobacion_enviada"
        assert verificacion.vigente(exp) is None
        assert b"Pendiente de aclaraci" in pagina.content
        assert b"Actividad pendiente de atender" in client.get(url).content
        pendiente = exp.acuses.get(tipo="verificacion_por_aclarar")
        assert "Actividad pendiente de atender" in str(pendiente.contenido)
        assert not fuente(exp, 2)[0] and "aclar" in fuente(exp, 2)[1]
        assert not exp.solicitudes_pago.filter(ministracion=2).exists()
        assert exp.documentos.filter(datos__acta=pendiente.folio).count() == 1
        with pytest.raises(ValidationError, match="acta pendiente"):
            verificacion.registrar_verificacion(ver, exp, verificacion.documentos(exp)[0][0], None)
        datos["aclaracion_de"] = pendiente.folio

        # Una lista incompleta no debe resolver por omisión el compromiso observado.
        del datos["comp_estado_" + punto]
        assert client.post(url, datos).status_code == 200
        assert verificacion.vigente(exp) is None
        datos["comp_estado_" + punto] = "cumplido"
        assert client.post(url, datos).status_code == 200
        assert verificacion.vigente(exp) is None
        datos["observaciones"] = "Se verificó la actividad pendiente en una segunda revisión."
        assert client.post(url, datos).status_code == 302
        exp.refresh_from_db()
        verif = verificacion.vigente(exp)
        assert verif.resultado == "cumple"
        assert fuente(exp, 2)[0]
        assert "Actividad pendiente de atender" not in str(exp.acuses.get(tipo="acta_verificacion").contenido)
        assert verif.datos["aclaracion_de"] == pendiente.folio
        # Un acta antigua contradictoria tampoco puede respaldar una ministración.
        verif.datos["lista_comprobacion"][-1]["estado"] = "no_cumplido"
        verif.save(update_fields=["datos"])
        assert not fuente(exp, 2)[0]


def test_hu_8_7_mfs_no_llega_al_verificador_y_se_resuelve_en_la_direccion(client, pagada, usuarios, monkeypatch):
    """RU-32: en MFS el área responsable revisa el entregable (``datos/ejecucion.json``, ``registra``): ni se asigna ni se
    lista como verificación en campo. CC, que sí lleva visita, sigue llegando al verificador."""
    from nucleo.models import Asignacion

    mfs = _por_verificar(pagada, usuarios, "MFS")
    cc = _por_verificar(pagada, usuarios, "CC", "2026-11-12 10:00", date(2026, 11, 11))
    cuentas = {e.pk: (usuarios["ver_amecameca"], usuarios["tit_amecameca"]) for e in (mfs, cc)
               if e.delegacion.clave == "AMECAMECA"}
    assert mfs.pk in cuentas and cc.pk in cuentas
    ver, tit = cuentas[mfs.pk]

    with pytest.raises(ValidationError, match="revisa la Dirección"):
        srv_asig.asignar_manual(tit, mfs, EtapaAsignacion.VERIFICACION, ver, unidad=mfs.delegacion)
    with pytest.raises(ValidationError, match="revisa la Dirección"):
        srv_asig.asignar_automatica_equitativa(tit, mfs, EtapaAsignacion.VERIFICACION, unidad=mfs.delegacion)
    srv_asig.asignar_manual(tit, cc, EtapaAsignacion.VERIFICACION, ver, unidad=cc.delegacion)

    # Una asignación anterior a este control tampoco lo pone en la lista, y el detalle dice quién lo atiende.
    Asignacion.objects.create(expediente=mfs, etapa=EtapaAsignacion.VERIFICACION, unidad=mfs.delegacion, responsable=ver,
                              asignada_por=tit, vigente=True)
    for usuario in (ver, tit, usuarios["admin"]):
        assert [e.pk for e in verificador_campo.expedientes_de_verificador(usuario)] == [cc.pk], usuario
    with pytest.raises(PermissionDenied, match="revisa la Dirección"):
        verificador_campo.obtener_expediente_verificador(ver, mfs.folio)
    assert srv_asig.etapa_de_expediente(mfs, tit) is None
    assert srv_asig.etapa_de_expediente(cc, tit) == EtapaAsignacion.VERIFICACION
    assert not srv_asig._asignaciones_abiertas(mfs.delegacion).filter(expediente=mfs).exists()

    # Tampoco en la cola de verificadores.
    cfg = dict(srv_asig.config_asignacion())
    cfg["por_tipo_unidad"] = {**cfg["por_tipo_unidad"], "delegacion": {"verificacion": "cola"}}
    monkeypatch.setattr(srv_asig, "config_asignacion", lambda: cfg)
    Asignacion.objects.all().delete()
    assert [e.pk for e in srv_asig.verificaciones_disponibles(ver)] == [cc.pk]
    with pytest.raises(ValidationError, match="no está disponible"):
        srv_asig.tomar_verificacion(ver, mfs)

    # La Dirección lo resuelve con su bitácora.
    with reloj.en("2026-11-13 10:00"):
        assert verificacion.puede_registrar(usuarios["dir_drff"], mfs)[0]
        paso = ejecucion_siguiente_paso(usuarios["dir_drff"], mfs)
    assert paso["texto"] == "Revisar el entregable y registrar el resultado"
    from nucleo.pasos import pasos_expediente

    with reloj.en("2026-11-13 10:00"):
        for exp, responsable, otra, accion in (
            (mfs, usuarios["dir_drff"], tit, "Revisar el entregable"),
            (cc, tit, usuarios["dir_drff"], "Registrar el resultado de la verificación"),
        ):
            lista = pasos_expediente(responsable, exp)
            propio = next(p for p in lista if p["texto"].startswith(accion))
            assert propio["permitido"] and propio["actor"] == responsable.unidad.get_tipo_display()
            client.force_login(responsable)
            assert 'id="form-verificacion"' in client.get(propio["url"]).content.decode()
            espera = next(p for p in pasos_expediente(otra, exp) if p["texto"].startswith(accion))
            assert espera["actor"] == propio["actor"] and espera["bloqueo"] and not espera["url"]
        assert pasos_expediente(ver, mfs) == []
