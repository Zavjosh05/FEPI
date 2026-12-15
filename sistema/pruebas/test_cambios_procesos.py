"""Pruebas integrales por historia de usuario (HU-1.1 a HU-5.2) de los cambios en procesos y correcciones de auditoría:

- A-01: registro con requisitos faltantes (plazo 5 días hábiles, acuse con faltantes, bloqueo en envío)
- A-02: segunda persona beneficiaria obligatoria en núcleos agrarios e integrante del Comisariado
- A-03: texto literal oficial de la declaratoria (FO-PB-501-A v15 y FO-PB-501-B v6) guardado con versión
- A-04: PSAHEM con certificación FSC (hasta 450 ha en Cuenca Alta, $3,600 / $1,700 por ha)
- A-05: puntaje de selección en PSAHEM y PEG ordenando Comité y lista de espera
- A-06 & M-16: sello de integridad del sistema (sin PIN/clave), verificación protegida con código
- M-01..M-11: FO-PB-502 completo, CURP con dígito verificador/entidad/nombre/CP/teléfono, calidad jurídica,
  grupos prioritarios 501-B, CURP de Comisariado, requisitos representante legal, refrendo, vigencia documentos
  y foto 160x200 px, PEG sin FO-PB-502 y vigencia del órgano, criterios automáticos g)/i), desgloses obligatorios
- M-12..M-18: dictamen técnico automático/tope, cotejo jurídico ampliado (Guardabosque/Comisariado/segunda),
  Comité con presupuesto/quórum/asistentes/votación, MFS FSC sin contrato PSTF, reglas geométricas RHF/PS,
  predio existente con cotejo CURP
- B-01..B-07: límites dinámicos por ejercicio, fecha polígono no futura, verificación M4 con técnico de delegación,
  ocultamiento de archivos/secciones en interfaz por programa.
"""
from datetime import date, timedelta
from decimal import Decimal
import json

import pytest
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from contrato import firma as serv_firma, planta as serv_planta
from contrato.models import TipoFirma
from dictamen import aprobacion, juridico, sesiones, tecnico as serv_tecnico
from dictamen.models import PersonaIncumplida, ResultadoJuridico, ResultadoListado, ResultadoTecnico, TipoSesion
from ejecucion import verificacion as serv_verif
from nucleo import firma_electronica, montos, reglas
from nucleo.demo import _jpg_demo, cuadro_en_municipio
from nucleo.models import Ejercicio, Expediente, Municipio, Tecnico, TipoTecnico
from recepcion import formularios_dinamicos, geometria, servicios
from recepcion.models import EstadoRevision

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db


@pytest.fixture
def rhf(catalogos):
    return Ejercicio.objects.get(programa__clave="RHF", anio=2026)


@pytest.fixture
def ps(catalogos):
    return Ejercicio.objects.get(programa__clave="PS", anio=2026)


def _curp_valida(base17):
    dv = formularios_dinamicos.digito_verificador_curp(base17)
    return base17[:17] + dv


def _jpg_con_dimensiones(ancho, alto):
    import struct
    sof = b"\xff\xc0\x00\x0b\x08" + struct.pack(">HH", alto, ancho) + b"\x01\x01\x11\x00"
    return b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00" + sof + b"\xff\xd9"


def _f502_completo(nombres="Persona", ap1="Prueba", ap2="", fecha="1985-04-15", sexo="H", entidad="MC"):
    return {
        "nombres": nombres, "primer_apellido": ap1, "segundo_apellido": ap2,
        "sin_segundo_apellido": not bool(ap2),
        "fecha_nacimiento": fecha, "sexo": sexo,
        "estado_civil": "soltero", "grado_estudios": "bachillerato",
        "entidad_nacimiento": entidad, "nacionalidad": "Mexicana",
        "tipo_identificacion": "INE", "folio_identificacion": "IDMEX85041501",
        "telefono_fijo": "", "sin_telefono_fijo": True, "telefono_celular": "5979781020",
        "correo": "persona.prueba@example.com", "red_social": "", "sin_red_social": True,
        "dom_calle": "Av. Hidalgo", "dom_num_ext": "12", "dom_num_int": "", "sin_num_int": True,
        "dom_entre_calle": "Morelos", "dom_y_calle": "Juárez", "dom_referencia": "Frente a la plaza",
        "dom_colonia": "Centro", "dom_localidad": "Amecameca", "dom_municipio": "Amecameca",
        "dom_entidad": "Estado de México", "dom_cp": "56900",
        "aviso_privacidad_aceptado": True,
    }


# ----------------------------------------------------------------------------- HU-1.1 y HU-1.2 (R-1 5-dic, W-04, A-02..A-03, M-01..M-11)
def test_hu_1_1_registro_con_faltantes_genera_aviso_correo_sin_acuse_y_emite_acuse_al_completar(
        cc, usuarios, pdf, client, contrasena, mailoutbox, django_capture_on_commit_callbacks):
    """R-1 (decisión 5-dic-2026) y W-04: registrar con requisitos obligatorios marcados «Faltante» genera folio
    en «Solicitud recibida», NO emite acuse de recepción, genera «Aviso de documentación faltante» (5 días hábiles),
    lo envía por correo con PDF adjunto dejando Notificacion(medio='correo'), mantiene bloqueado el envío a la
    Dirección y, al completar el requisito dentro del plazo, emite automáticamente el acuse de recepción."""
    from nucleo.models import MedioNotificacion, Notificacion

    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    client.login(username="del_amecameca", password=contrasena)
    html_reg = client.get(f"/recepcion/registrar/?programa={cc.pk}").content.decode()
    assert 'value="faltante"' in html_reg
    assert "Aviso de documentación faltante" in html_reg

    docs_incompletos = {}
    docs_completos = {}
    omitido = None
    for req in servicios.requisitos_aplicables(cc, tp, mod):
        if req.es_condicional:
            docs_incompletos[req.clave] = {"estado": EstadoRevision.NO_APLICA}
            docs_completos[req.clave] = {"estado": EstadoRevision.NO_APLICA}
        else:
            completo = {
                "estado": EstadoRevision.ENTREGADO,
                "archivo": pdf(f"{req.clave}.pdf") if req.requiere_documento else None,
                "fecha_documento": timezone.localdate() if req.clave == "CC-REQ-07" else None,
            }
            docs_completos[req.clave] = completo
            if omitido is None and req.requiere_documento:
                omitido = req.clave
                docs_incompletos[req.clave] = {"estado": EstadoRevision.FALTANTE, "observaciones": "Falta original legible"}
            else:
                docs_incompletos[req.clave] = {
                    "estado": EstadoRevision.ENTREGADO,
                    "archivo": pdf(f"{req.clave}_i.pdf") if req.requiere_documento else None,
                    "fecha_documento": timezone.localdate() if req.clave == "CC-REQ-07" else None,
                }

    mailoutbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        exp_inc = servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
            ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Predio Con Faltante",
            tipo_persona=tp, modalidad=mod, solicitante_nombre="Persona Prueba", solicitante_tipo="fisica",
            localidad="Amecameca", superficie_solicitada_ha=Decimal("5"),
            curp=_curp_valida("PEPR850415HMCRRN0"), correo="solicitante@example.com",
            datos_solicitud={"fo_pb_502": {"correo": "avisos502@example.com"}},
            documentos_registro=docs_incompletos, exigir_documentos=True,
        ))
    assert exp_inc.folio.startswith("CC-2026-")
    assert exp_inc.estado.clave == "recibida"
    assert not exp_inc.acuses.filter(tipo="recepcion").exists()
    aviso = exp_inc.acuses.get(tipo="aviso_faltantes_ventanilla")
    assert "Aviso de documentación faltante" in aviso.titulo
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == ["avisos502@example.com"]
    assert exp_inc.folio in mailoutbox[0].subject
    assert any(a[2] == "application/pdf" for a in mailoutbox[0].attachments)
    notif = Notificacion.objects.get(expediente=exp_inc, acuse_envio=aviso)
    assert notif.medio == MedioNotificacion.CORREO and notif.notificada is True
    # Envío a la Dirección sigue bloqueado mientras haya faltantes
    assert servicios.problemas_para_enviar(exp_inc)
    with pytest.raises(ValidationError):
        servicios.enviar_a_direccion(usuarios["del_amecameca"], exp_inc)
    # Al completar el requisito faltante dentro del plazo, se emite automáticamente el acuse de recepción
    rev_falt = exp_inc.revisiones.get(requisito__clave=omitido)
    servicios.revisar_requisito(
        usuarios["del_amecameca"], rev_falt, EstadoRevision.ENTREGADO,
        archivo=pdf("subsanado.pdf"), fecha_documento=timezone.localdate(),
    )
    assert exp_inc.acuses.filter(tipo="recepcion").exists()
    # Con Paso 17 (exigir_visita_verificada="antes_de_enviar"), tras completar requisitos solo resta la visita técnica
    from nucleo.demo import cuadro_en_municipio, visita_y_poligono

    visita_y_poligono(usuarios["del_amecameca"], exp_inc, cuadro_en_municipio(exp_inc.predio.municipio, 5.0))
    assert not servicios.problemas_para_enviar(exp_inc)

    # Con todos los documentos obligatorios entregados desde el inicio emite acuse de recepción directo
    exp = servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
        ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Predio Completo",
        tipo_persona=tp, modalidad=mod, solicitante_nombre="Persona Prueba", solicitante_tipo="fisica",
        localidad="Amecameca", superficie_solicitada_ha=Decimal("5"),
        curp=_curp_valida("PEPR850415HMCRRN0"), documentos_registro=docs_completos, exigir_documentos=True,
    ))
    assert exp.folio.startswith("CC-2026-")
    assert not exp.revisiones.filter(estado=EstadoRevision.FALTANTE).exists()
    assert exp.acuses.filter(tipo="recepcion").exists()
    assert not exp.acuses.filter(tipo="aviso_faltantes_ventanilla").exists()


def test_hu_1_1_aviso_faltantes_falla_correo_conserva_aviso_y_peg_exige_correo(
        cc, peg, usuarios, pdf, monkeypatch, django_capture_on_commit_callbacks):
    """R-1: si falla el envío de correo, el aviso se conserva generado y pide entrega impresa; PEG exige correo."""
    from django.core.mail import EmailMessage
    from nucleo.models import MedioNotificacion, Notificacion

    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    docs = {}
    omitido = None
    for req in servicios.requisitos_aplicables(cc, tp, mod):
        if req.es_condicional:
            docs[req.clave] = {"estado": EstadoRevision.NO_APLICA}
        elif omitido is None and req.requiere_documento:
            omitido = req.clave
            docs[req.clave] = {"estado": EstadoRevision.FALTANTE, "observaciones": "Pendiente"}
        else:
            docs[req.clave] = {
                "estado": EstadoRevision.ENTREGADO,
                "archivo": pdf(f"{req.clave}.pdf") if req.requiere_documento else None,
                "fecha_documento": timezone.localdate() if req.clave == "CC-REQ-07" else None,
            }

    def _fallar(*args, **kwargs):
        raise OSError("SMTP no disponible")

    monkeypatch.setattr(EmailMessage, "send", _fallar)
    with django_capture_on_commit_callbacks(execute=True):
        exp = servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
            ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Predio Sin SMTP",
            tipo_persona=tp, modalidad=mod, solicitante_nombre="Persona Sin SMTP", solicitante_tipo="fisica",
            localidad="Amecameca", superficie_solicitada_ha=Decimal("5"),
            curp=_curp_valida("PEPR850415HMCRRN0"), correo="persona@example.com",
            documentos_registro=docs, exigir_documentos=True,
        ))
    assert not exp.acuses.filter(tipo="recepcion").exists()
    aviso = exp.acuses.get(tipo="aviso_faltantes_ventanilla")
    assert exp._correo_aviso_enviado is False
    notif = Notificacion.objects.get(expediente=exp, acuse_envio=aviso)
    assert notif.medio == MedioNotificacion.PERSONAL and notif.notificada is False
    assert "impreso" in notif.observaciones.lower()

    # PEG exige correo de contacto para envío de avisos
    tp_peg = peg.tipos_persona.get(clave="nucleo_agrario")
    errs = formularios_dinamicos.validar_datos_solicitud(
        peg, tp_peg, None, None,
        {
            "declaratoria_aceptada": True,
            "comisariado": {
                "presidente_nombre": "A", "presidente_primer_apellido": "B", "presidente_curp": _curp_valida("LOPE750110HMCLRN0"),
                "secretario_nombre": "C", "secretario_primer_apellido": "D", "secretario_curp": _curp_valida("MAHE800512MMCRDN0"),
                "tesorero_nombre": "E", "tesorero_primer_apellido": "F", "tesorero_curp": _curp_valida("ROGA780920HMCNDR0"),
            },
            "fo_pb_502": {"fecha_nacimiento": "1999-06-12", "sexo": "M", "dom_calle": "Principal 1", "dom_cp": "56900"},
            "predio_extra": {"vigencia_representacion_inicio": "2024-01-01", "vigencia_representacion_fin": "2027-12-31"},
        },
        beneficiaria_curp=_curp_valida("SARG990612MMCRDN0"), correo="", fecha_referencia=date(2026, 4, 1), estricto=True,
    )
    assert any("correo electrónico" in e.lower() for e in errs)


def test_hu_1_1_efirma_x509_acuse_valida_vigencia_llave_y_verifica_sin_secret_key(cc, usuarios, pdf, client, contrasena, tmp_path):
    """R-6, V-01 y V-02: firma electrónica real local con e.firma X.509 (.cer, .key y contraseña) en el acuse.
    Valida AC de confianza (rechaza autofirmado y sin KeyUsage), coteja RFC/CURP del servidor público emisor,
    verifica sin SECRET_KEY, muestra el emisor en la verificación y nunca guarda .key/clave."""
    ac_cert, ac_key, ac_bytes = firma_electronica.generar_ac_prueba()
    ac_dir = tmp_path / "ac_confianza"
    ac_dir.mkdir()
    (ac_dir / "ac_prueba.cer").write_bytes(ac_bytes)

    u_del = usuarios["del_amecameca"]
    cer_bytes, key_bytes, serie = firma_electronica.generar_efirma_prueba(
        u_del.get_full_name().upper(), rfc=u_del.rfc, curp=u_del.curp,
        contrasena="ClaveSecretaPrueba2026!", ac_cert=ac_cert, ac_key=ac_key,
    )
    cer_auto, key_auto, _ = firma_electronica.generar_efirma_prueba(
        u_del.get_full_name().upper(), rfc=u_del.rfc, curp=u_del.curp,
        contrasena="ClaveSecretaPrueba2026!", autofirmado=True,
    )
    cer_otra_p, key_otra_p, _ = firma_electronica.generar_efirma_prueba(
        "OTRO SERVIDOR PUBLICO", rfc="OTRO900101XX1", curp=_curp_valida("OTRO900101HMCRRN0"),
        contrasena="ClaveSecretaPrueba2026!", ac_cert=ac_cert, ac_key=ac_key,
    )
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")

    def _docs_ok(prefijo):
        docs = {}
        for req in servicios.requisitos_aplicables(cc, tp, mod):
            if req.es_condicional:
                docs[req.clave] = {"estado": EstadoRevision.NO_APLICA}
            else:
                docs[req.clave] = {
                    "estado": EstadoRevision.ENTREGADO,
                    "archivo": pdf(f"{prefijo}_{req.clave}.pdf") if req.requiere_documento else None,
                    "fecha_documento": timezone.localdate() if req.clave == "CC-REQ-07" else None,
                }
        return docs

    with override_settings(EFIRMA_AC_DIR=ac_dir):
        # V-01: certificado autofirmado -> rechazado
        with pytest.raises(ValidationError, match="autofirmado"):
            servicios.registrar_solicitud(u_del, servicios.DatosSolicitud(
                ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Predio Auto",
                tipo_persona=tp, modalidad=mod, solicitante_nombre="Persona Auto", solicitante_tipo="fisica",
                localidad="Amecameca", superficie_solicitada_ha=Decimal("5"),
                curp=_curp_valida("PEPR850415HMCRRN0"), documentos_registro=_docs_ok("a"), exigir_documentos=True,
                datos_firma={
                    "archivo_cer": SimpleUploadedFile("auto.cer", cer_auto),
                    "archivo_key": SimpleUploadedFile("auto.key", key_auto),
                    "contrasena_efirma": "ClaveSecretaPrueba2026!",
                },
            ))
        # V-02: certificado emitido por la AC pero de otra persona (RFC/CURP distinto al servidor público) -> rechazado
        with pytest.raises(ValidationError, match="no coincide con el servidor público"):
            servicios.registrar_solicitud(u_del, servicios.DatosSolicitud(
                ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Predio Ajeno",
                tipo_persona=tp, modalidad=mod, solicitante_nombre="Persona Ajeno", solicitante_tipo="fisica",
                localidad="Amecameca", superficie_solicitada_ha=Decimal("5"),
                curp=_curp_valida("PEPR850415HMCRRN0"), documentos_registro=_docs_ok("b"), exigir_documentos=True,
                datos_firma={
                    "archivo_cer": SimpleUploadedFile("otro.cer", cer_otra_p),
                    "archivo_key": SimpleUploadedFile("otro.key", key_otra_p),
                    "contrasena_efirma": "ClaveSecretaPrueba2026!",
                },
            ))
        # Certificado emitido por la AC de confianza y con el RFC/CURP del servidor público -> aceptado
        exp = servicios.registrar_solicitud(u_del, servicios.DatosSolicitud(
            ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Predio Con Efirma",
            tipo_persona=tp, modalidad=mod, solicitante_nombre="Persona Efirma", solicitante_tipo="fisica",
            localidad="Amecameca", superficie_solicitada_ha=Decimal("5"),
            curp=_curp_valida("PEPR850415HMCRRN0"), documentos_registro=_docs_ok("c"), exigir_documentos=True,
            datos_firma={
                "archivo_cer": SimpleUploadedFile("prueba.cer", cer_bytes),
                "archivo_key": SimpleUploadedFile("prueba.key", key_bytes),
                "contrasena_efirma": "ClaveSecretaPrueba2026!",
            },
        ))
        acuse = exp.acuses.get(tipo="recepcion")
        assert acuse.certificado_pem.startswith("-----BEGIN CERTIFICATE-----")
        assert acuse.certificado_serie == serie
        assert acuse.firmante_rfc_curp == u_del.rfc
        volcado = json.dumps(acuse.contenido, ensure_ascii=False) + acuse.certificado_pem + acuse.cadena_original + acuse.sello_digital
        assert "ClaveSecretaPrueba2026!" not in volcado
        assert "PRIVATE KEY" not in volcado
        # La verificación X.509 RSA-SHA256 es independiente de SECRET_KEY y comprueba la AC
        with override_settings(SECRET_KEY="clave-totalmente-diferente-para-prueba-x509"):
            ver = firma_electronica.verificar_sello_acuse(acuse)
            assert ver["valido"] is True and ver["es_efirma"] is True and ver["sello_coincide"] is True
            assert "AC DE PRUEBA PROBOSQUE EDOMEX" in ver["certificado"]["emisor"]
        # En la vista de verificación muestra la modalidad e.firma X.509 y la AC emisora
        client.login(username="del_amecameca", password=contrasena)
        html_ver = client.get(f"/acuses/verificar/{acuse.folio}/").content.decode()
        assert "Firma Electrónica (e.firma X.509)" in html_ver
        assert "AC DE PRUEBA PROBOSQUE EDOMEX" in html_ver
        assert serie in html_ver
        # Si se altera la cadena original, la verificación falla
        acuse.cadena_original = acuse.cadena_original + "ALTERADO"
        assert firma_electronica.verificar_sello_acuse(acuse)["valido"] is False


def test_hu_1_1_declaratoria_literal_y_grupos_501b_y_limites_dinamicos(cc, mfs):
    """A-03, M-04, B-01: texto literal oficial de declaratoria, 8 grupos en FO-PB-501-B y límites desde ejercicio."""
    cfg_cc = formularios_dinamicos.config_programa(cc)
    cfg_mfs = formularios_dinamicos.config_programa(mfs)
    assert "derivado de autorizaciones de aprovechamiento forestal" in cfg_cc["declaratoria_texto"]
    assert "captura de carbono de otras dependencias" in cfg_cc["declaratoria_texto"]
    assert cfg_cc["declaratoria_texto"] == cfg_mfs["declaratoria_texto"]
    assert "Versión 15" in cfg_cc["declaratoria_version"]
    assert "Versión 6" in cfg_mfs["declaratoria_version"]
    # M-04: MFS tiene 8 grupos prioritarios exactos de FO-PB-501-B
    g_cc = formularios_dinamicos.grupos_prioritarios_para(cc)
    g_mfs = formularios_dinamicos.grupos_prioritarios_para(mfs)
    assert len(g_cc) == 7 and len(g_mfs) == 8
    claves_mfs = {g["clave"] for g in g_mfs}
    assert {"victimas_delito", "mujeres_cuidadoras_menores", "mujeres_privadas_libertad"} <= claves_mfs
    # B-01: max de anio_establecimiento en CC se calcula como ejercicio.anio - edad_minima_anios (2026 - 4 = 2022)
    _, secs = formularios_dinamicos.campos_dinamicos_para(cc, modalidad="reforestacion")
    campo_anio = next(c for s in secs for c in s["campos"] if c["clave"] == "anio_establecimiento")
    assert campo_anio["max"] == cc.anio - 4


def test_hu_1_1_nucleo_agrario_exige_comisariado_curps_y_segunda_del_comisariado(cc):
    """A-02, M-03, M-05: núcleo agrario exige Presidente/Secretario/Tesorero con CURP y segunda persona del Comisariado."""
    tp_nuc = cc.tipos_persona.get(clave="nucleo_agrario")
    mod = cc.modalidades.get(clave="reforestacion")
    c_pres = _curp_valida("LOPE750110HMCLRN0")
    c_sec = _curp_valida("MAHE800512MMCRDN0")
    c_tes = _curp_valida("ROGA780920HMCNDR0")
    datos_base = {
        "calidad_juridica": "propietario",  # incoherente con núcleo agrario (M-03)
        "grupo_prioritario": "ninguno",
        "declaratoria_aceptada": True,
        "comisariado": {
            "presidente_nombre": "Pedro", "presidente_primer_apellido": "López", "presidente_curp": c_pres,
            "secretario_nombre": "María", "secretario_primer_apellido": "Hernández", "secretario_curp": c_sec,
            "tesorero_nombre": "Juan", "tesorero_primer_apellido": "Rojas", "tesorero_curp": "",  # falta CURP (M-05)
        },
        "segunda_beneficiaria": {"nombre": "Ajeno", "primer_apellido": "Externo"},  # no es del comisariado (A-02)
        "fo_pb_502": _f502_completo("Pedro", "López", fecha="1975-01-10", sexo="H", entidad="MC"),
        "predio_extra": {"pmf_vigente": "no", "predio_certificado": "no"},
        "programa_extra": {"sup_reforestacion_ha": "10", "anio_establecimiento": "2020"},
    }
    errores = formularios_dinamicos.validar_datos_solicitud(
        cc, tp_nuc, mod, Decimal("10"), datos_base, localidad="Ejido Norte", estricto=True,
    )
    txt = " | ".join(errores)
    assert "calidad jurídica" in txt.lower()
    assert "curp del tesorero" in txt.lower()
    assert "segunda persona beneficiaria debe ser integrante del comisariado" in txt.lower()
    # Corregido: pasa sin errores
    datos_base["calidad_juridica"] = "nucleo_agrario"
    datos_base["comisariado"]["tesorero_curp"] = c_tes
    datos_base["segunda_beneficiaria"] = {"nombre": "María", "primer_apellido": "Hernández"}
    assert formularios_dinamicos.validar_datos_solicitud(
        cc, tp_nuc, mod, Decimal("10"), datos_base, localidad="Ejido Norte", estricto=True,
    ) == []


def test_hu_1_1_validacion_cruzada_curp_dv_entidad_nombre_cp_telefono_y_fo_pb_502(cc):
    """M-01 y M-02: dígito verificador CURP, entidad de nacimiento, nombre vs 502, CP Edomex y teléfono 10 dígitos."""
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    curp_ok = _curp_valida("PEPR850415HMCRRN0")
    curp_dv_mal = curp_ok[:17] + ("9" if curp_ok[17] != "9" else "8")
    f502 = _f502_completo("OtroNombre", "Apellido", fecha="1985-04-15", sexo="H", entidad="DF")
    f502["dom_cp"] = "06000"  # CDMX, fuera de 50000-57999
    f502["telefono_celular"] = "12345"  # no 10 dígitos
    datos = {
        "calidad_juridica": "propietario", "grupo_prioritario": "ninguno", "declaratoria_aceptada": True,
        "segunda_beneficiaria": {"nombre": "Ana", "primer_apellido": "Prueba"},
        "fo_pb_502": f502,
        "predio_extra": {"pmf_vigente": "no", "predio_certificado": "no"},
        "programa_extra": {"sup_reforestacion_ha": "5", "anio_establecimiento": "2020"},
    }
    errs = formularios_dinamicos.validar_datos_solicitud(
        cc, tp, mod, Decimal("5"), datos, curp=curp_dv_mal,
        solicitante_nombre="Persona Prueba", localidad="Amecameca", estricto=True,
    )
    txt = " | ".join(errs).lower()
    assert "dígito verificador" in txt
    assert "entidad de nacimiento" in txt
    assert "no coincide con el capturado en fo-pb-502" in txt
    assert "estado de méxico (50000 a 57999)" in txt
    assert "10 dígitos" in txt


def test_hu_1_1_peg_sin_fo_pb_502_vigencia_organo_foto_160x200_y_criterios_automaticos(peg, usuarios):
    """M-08, M-09, M-10: PEG no exige FO-PB-502, exige órgano vigente, foto exacta 160x200 y calcula g)/i) solos."""
    assert formularios_dinamicos.config_programa(peg)["requiere_fo_pb_502"] is False
    req_foto = peg.requisitos.get(clave="PEG-REQ-17")
    # Foto de medidas erróneas (100x100) rechazada; 160x200 aceptada
    with pytest.raises(ValidationError, match="160 × 200"):
        formularios_dinamicos.validar_archivo_requisito(peg, req_foto, SimpleUploadedFile("f.jpg", _jpg_con_dimensiones(100, 100)))
    formularios_dinamicos.validar_archivo_requisito(peg, req_foto, SimpleUploadedFile("f.jpg", _jpg_con_dimensiones(160, 200)))
    # Vigencia de documento (PEG-REQ-08, 90 días)
    req_pen = peg.requisitos.get(clave="PEG-REQ-08")
    with pytest.raises(ValidationError, match="90 días naturales"):
        formularios_dinamicos.validar_archivo_requisito(
            peg, req_pen, SimpleUploadedFile("p.pdf", b"%PDF-1.4\n%%EOF"),
            fecha_documento=date(2025, 1, 1), fecha_referencia=date(2026, 3, 1),
        )
    # Órgano vencido rechazado + cobeneficiaria CURP validada + criterios g)/i) calculados automáticamente
    tp_nuc = peg.tipos_persona.get(clave="nucleo_agrario")
    curp_joven_mujer = _curp_valida("SARG990612MMCRDN0")
    datos = {
        "declaratoria_aceptada": True,
        "comisariado": {
            "presidente_nombre": "A", "presidente_primer_apellido": "B", "presidente_curp": _curp_valida("LOPE750110HMCLRN0"),
            "secretario_nombre": "C", "secretario_primer_apellido": "D", "secretario_curp": _curp_valida("MAHE800512MMCRDN0"),
            "tesorero_nombre": "E", "tesorero_primer_apellido": "F", "tesorero_curp": _curp_valida("ROGA780920HMCNDR0"),
        },
        "fo_pb_502": {"fecha_nacimiento": "1999-06-12", "sexo": "M", "dom_calle": "Principal 1", "dom_cp": "56900"},
        "predio_extra": {"vigencia_representacion_inicio": "2022-01-01", "vigencia_representacion_fin": "2025-12-31"},
        "programa_extra": {"peg_cobeneficiaria_curp": "INVALIDA"},
    }
    errs = formularios_dinamicos.validar_datos_solicitud(
        peg, tp_nuc, None, None, datos, beneficiaria_curp=curp_joven_mujer,
        fecha_referencia=date(2026, 4, 1), estricto=True,
    )
    assert any("venció" in e for e in errs)
    assert any("INVALIDA" in e for e in errs)
    # Criterios automáticos g) mujer y i) joven (26 años en 2026) quedan True automáticamente
    assert datos["programa_extra"]["peg_criterio_mujer"] is True
    assert datos["programa_extra"]["peg_criterio_joven"] is True


def test_hu_1_1_rechaza_refrendo_en_mfs_representante_en_peg_y_coteja_curp_predio_existente(mfs, peg, cc, usuarios, nueva_solicitud):
    """M-07 y M-18: servidor rechaza refrendo en MFS, representante en PEG, y coteja CURP en predio existente."""
    with pytest.raises(ValidationError, match="no admite solicitudes de refrendo"):
        servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
            ejercicio=mfs, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="P",
            tipo_persona=mfs.tipos_persona.get(clave="fisica"),
            modalidad=mfs.modalidades.get(clave="etf_pmf_maderable_7_95"),
            solicitante_nombre="X", solicitante_tipo="fisica", es_refrendo=True,
        ))
    with pytest.raises(ValidationError, match="representante legal"):
        servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
            ejercicio=peg, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Ej",
            tipo_persona=peg.tipos_persona.get(clave="nucleo_agrario"),
            solicitante_nombre="Ejido", solicitante_tipo="nucleo_agrario",
            beneficiaria_nombre="Guardabosque", con_representante_legal=True,
        ))
    # M-18: predio existente con otra CURP rechazado; con misma CURP actualiza teléfono con historial
    primero = nueva_solicitud(curp=_curp_valida("PEPR850415HMCRRN0"))
    with pytest.raises(ValidationError, match="titularidad"):
        servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
            ejercicio=cc, municipio=primero.predio.municipio, nombre_predio="", tipo_persona=primero.tipo_persona,
            modalidad=primero.modalidad, solicitante_nombre="", solicitante_tipo="fisica",
            predio_existente=primero.predio, curp=_curp_valida("AUMT750210MMCGNR0"),
        ))
    segundo = servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
        ejercicio=cc, municipio=primero.predio.municipio, nombre_predio="", tipo_persona=primero.tipo_persona,
        modalidad=primero.modalidad, solicitante_nombre="", solicitante_tipo="fisica",
        predio_existente=primero.predio, curp=_curp_valida("PEPR850415HMCRRN0"), telefono="5979789999",
    ))
    primero.solicitante.refresh_from_db()
    assert segundo.predio_id == primero.predio_id and primero.solicitante.telefono == "5979789999"


# ----------------------------------------------------------------------------- HU-1.3 (M-17, B-02, RFN y técnicos)
def test_hu_1_3_reglas_geometricas_rhf_ps_fecha_futura_y_rfn(rhf, ps, cc, usuarios):
    """M-17, B-02 y RFN: RHF >= 0.25 ha por polígono, PS max 2 polígonos <= 1 ha, sin fecha futura ni RFN en CC."""
    muni = Municipio.objects.get(nombre="Amecameca")
    # RHF: dos polígonos, uno de 0.10 ha (< 0.25 ha) debe rechazarse
    exp_rhf = servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
        ejercicio=rhf, municipio=muni, nombre_predio="Predio RHF Geom",
        tipo_persona=rhf.tipos_persona.get(clave="fisica"),
        modalidad=rhf.modalidades.get(clave="rfi_modalidad_uno"),
        solicitante_nombre="Persona RHF", solicitante_tipo="fisica", superficie_solicitada_ha=Decimal("1"),
    ))
    p1 = list(cuadro_en_municipio(muni, 0.8))[0]
    p2 = list(cuadro_en_municipio(muni, 0.1, (400, 0)))[0]
    with pytest.raises(ValidationError, match="0.25 ha"):
        servicios.registrar_poligono(usuarios["del_amecameca"], exp_rhf, MultiPolygon(p1, p2, srid=4326),
                                     "dibujo", "delegacion", "Técnico", timezone.localdate())
    # PS persona física <= 1 ha con 3 polígonos (> max 2) debe rechazarse
    exp_ps = servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
        ejercicio=ps, municipio=muni, nombre_predio="Predio PS Geom",
        tipo_persona=ps.tipos_persona.get(clave="fisica"),
        modalidad=ps.modalidades.get(clave="plantacion_forestal_comercial"),
        solicitante_nombre="Persona PS", solicitante_tipo="fisica", superficie_solicitada_ha=Decimal("0.9"),
    ))
    partes_ps = [list(cuadro_en_municipio(muni, 0.3, (i * 150, 0)))[0] for i in range(3)]
    with pytest.raises(ValidationError, match="máximo 2 polígonos"):
        servicios.registrar_poligono(usuarios["del_amecameca"], exp_ps, MultiPolygon(*partes_ps, srid=4326),
                                     "dibujo", "delegacion", "Técnico", timezone.localdate())
    # B-02: fecha futura rechazada
    exp_cc = servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
        ejercicio=cc, municipio=muni, nombre_predio="Predio CC Fecha",
        tipo_persona=cc.tipos_persona.get(clave="fisica"),
        modalidad=cc.modalidades.get(clave="reforestacion"),
        solicitante_nombre="Persona CC", solicitante_tipo="fisica", superficie_solicitada_ha=Decimal("5"),
    ))
    with pytest.raises(ValidationError, match="no puede ser futura"):
        servicios.registrar_poligono(usuarios["del_amecameca"], exp_cc, cuadro_en_municipio(muni, 5),
                                     "dibujo", "delegacion", "Técnico", timezone.localdate() + timedelta(days=2))
    # CC no admite prestadores externos con RFN
    with pytest.raises(ValidationError, match="no utiliza prestadores externos con RFN"):
        servicios.registrar_poligono(usuarios["del_amecameca"], exp_cc, cuadro_en_municipio(muni, 5),
                                     "dibujo", "prestador", "Externo", timezone.localdate())


# ----------------------------------------------------------------------------- HU-2.1, HU-2.2, HU-2.3 y HU-5.2 (A-04, A-05, M-12..M-14)
def test_hu_2_3_psahem_fsc_420_ha_monto_3600_y_orden_por_puntaje(psa, usuarios, pdf):
    """A-04 y A-05: PSAHEM Cuenca Alta con FSC acepta 420 ha, paga $3,600/ha y ordena Comité por puntaje."""
    muni = Municipio.objects.get(nombre="Amecameca")
    tp = psa.tipos_persona.get(clave="fisica")
    mod = psa.modalidades.get(clave="cuenca_alta")
    # 420 ha con FSC (PSA-REQ-17 entregado) -> aceptado en registro y monto = 420 * 3,600 = $1,512,000
    exp_fsc = registrar_validada(
        usuarios, psa, municipio="Amecameca", nombre="Predio FSC 420", solicitante="Titular FSC",
        modalidad="cuenca_alta", ha=420,
    )
    exp_fsc.datos_solicitud = {"predio_extra": {"predio_certificado": "si", "tipo_certificado": "FSC"}}
    exp_fsc.save(update_fields=["datos_solicitud"])
    req17 = exp_fsc.revisiones.get(requisito__clave="PSA-REQ-17")
    req17.estado = EstadoRevision.ENTREGADO
    req17.save(update_fields=["estado"])
    assert reglas.condiciones(exp_fsc) == ("certificacion_FSC",)
    m_fsc = montos.monto_aprobado(exp_fsc, Decimal("420"))
    assert m_fsc.monto_ha == Decimal("3600.00") and m_fsc.total == Decimal("1512000.00")
    # Segundo expediente PSAHEM sin FSC (50 ha, menor puntaje) registrado antes que exp_fsc
    exp_base = registrar_validada(
        usuarios, psa, municipio="Ozumba", nombre="Predio Base 50", solicitante="Titular Base",
        modalidad="cuenca_alta", ha=50,
    )
    assert montos.monto_aprobado(exp_base, Decimal("50")).monto_ha == Decimal("3500.00")
    # Dictaminar ambos (exp_fsc con mayor puntaje en criterios)
    serv_tecnico.dictaminar(usuarios["dir_drff"], exp_base, ResultadoTecnico.FACTIBLE, "Cumple.",
                            verificacion={"priorizacion-1": {"puntos_obtenidos": 3}})
    juridico.dictaminar(usuarios["juridica"], exp_base, ResultadoJuridico.PROCEDENTE, "Ok.", propiedad=propiedad_en_regla(exp_base))
    serv_tecnico.dictaminar(usuarios["dir_drff"], exp_fsc, ResultadoTecnico.FACTIBLE, "Cumple con FSC.",
                            verificacion={"priorizacion-1": {"puntos_obtenidos": 8}})
    juridico.dictaminar(usuarios["juridica"], exp_fsc, ResultadoJuridico.PROCEDENTE, "Ok.", propiedad=propiedad_en_regla(exp_fsc))
    assert serv_tecnico.puntaje_expediente(exp_fsc) > serv_tecnico.puntaje_expediente(exp_base)
    ses = sesiones.crear_sesion(usuarios["comite"], psa, TipoSesion.APROBACION,
                                timezone.now() + timedelta(days=10), "Sala", "Aprobación")
    aprobacion.proponer_listados(usuarios["comite"], ses, presupuesto=Decimal("1600000"))
    res_fsc = ses.resoluciones.get(expediente=exp_fsc)
    res_base = ses.resoluciones.get(expediente=exp_base)
    assert res_fsc.resultado == ResultadoListado.BENEFICIARIA and res_fsc.orden == 1
    assert res_fsc.monto == Decimal("1512000.00")
    assert res_base.resultado == ResultadoListado.LISTA_ESPERA


def test_hu_2_3_peg_ordena_por_puntaje_8_1_2_y_acta_registra_quorum(peg, usuarios):
    """A-05 y M-14: PEG ordena por puntaje acumulado 8.1.2 (con g/i automáticos) y acta registra quórum y votación."""
    e_bajo = registrar_validada(
        usuarios, peg, direccion="dir_dpf", municipio="Amecameca", nombre="Ejido Bajo", solicitante="Ejido Bajo",
        tipo="nucleo_agrario", modalidad="apoyo_monetario_guardabosque", ha=None,
        beneficiaria="Guardabosque Bajo", beneficiaria_curp=_curp_valida("HEPJ810514HMCRRN0"),
    )
    e_bajo.datos_solicitud = {"programa_extra": {"peg_criterio_indigena": False}}
    e_bajo.save(update_fields=["datos_solicitud"])

    e_alto = registrar_validada(
        usuarios, peg, direccion="dir_dpf", municipio="Ozumba", nombre="Ejido Alto", solicitante="Ejido Alto",
        tipo="nucleo_agrario", modalidad="apoyo_monetario_guardabosque", ha=None,
        beneficiaria="Guardabosque Alto", beneficiaria_curp=_curp_valida("SARG990612MMCRDN0"),
    )
    e_alto.datos_solicitud = {"programa_extra": {"peg_criterio_indigena": True, "peg_criterio_bosque_agua": True}}
    e_alto.save(update_fields=["datos_solicitud"])

    for e in (e_bajo, e_alto):
        serv_tecnico.dictaminar(usuarios["dir_dpf"], e, ResultadoTecnico.FACTIBLE, "Cumple.")
        juridico.dictaminar(usuarios["juridica"], e, ResultadoJuridico.PROCEDENTE, "Ok.", propiedad=propiedad_en_regla(e))
    # B-07: «sin otro apoyo» (8.1.2 b) se resuelve con la base para los dos; la diferencia son los criterios de la solicitud
    assert serv_tecnico.puntaje_expediente(e_alto) - serv_tecnico.puntaje_expediente(e_bajo) == 18
    ses = sesiones.crear_sesion(usuarios["comite"], peg, TipoSesion.APROBACION,
                                timezone.now() + timedelta(days=10), "Sala", "Aprobación PEG")
    sesiones.agregar_documento(usuarios["comite"], ses, documento_sesion("preliminar.pdf"), "Listado preliminar")
    sesiones.enviar_convocatoria(usuarios["comite"], ses)
    aprobacion.proponer_listados(usuarios["comite"], ses, presupuesto=Decimal("26000"))
    assert ses.resoluciones.get(expediente=e_alto).resultado == ResultadoListado.BENEFICIARIA
    assert ses.resoluciones.get(expediente=e_bajo).resultado == ResultadoListado.LISTA_ESPERA
    espera = ses.resoluciones.get(expediente=e_bajo)
    with pytest.raises(ValidationError, match=r"excede el presupuesto.*25,100.00"):
        aprobacion.ajustar(usuarios["comite"], espera, "beneficiaria", 2, "Ampliar la selección")
    assert aprobacion.balance(ses, ses.resoluciones.all())["saldo"] == Decimal("450.00")
    # M-14: sin quórum se rechaza; con quórum guarda asistentes y votación
    with pytest.raises(ValidationError, match="quórum"):
        aprobacion.registrar_acta(usuarios["comite"], ses, True, momento=ses.fecha_hora + timedelta(hours=1),
                                  quorum_verificado=False)
    acuse = aprobacion.registrar_acta(
        usuarios["comite"], ses, True, momento=ses.fecha_hora + timedelta(hours=1),
        asistentes="Presidencia, Secretaría Técnica y 4 Vocales", quorum_verificado=True, votacion="Unanimidad",
    )
    ses.refresh_from_db()
    assert ses.integrantes["acta_detalle"]["votacion"] == "Unanimidad"
    assert "Unanimidad" in str(acuse.contenido)


def test_hu_2_1_dictamen_tecnico_bloquea_fuera_rango_y_limita_superficie_factible(cc, usuarios):
    """M-12: análisis cartográfico fuera de rango impide factible y superficie_factible se topa al menor límite."""
    exp = registrar_validada(usuarios, cc, municipio="Amecameca", nombre="Predio Tope", solicitante="Persona Tope",
                             modalidad="reforestacion", ha=5)
    # Superficie factible pedida de 10 ha (> solicitada 5 ha): debe rechazarse
    with pytest.raises(ValidationError, match="supera el tope permitido"):
        serv_tecnico.dictaminar(usuarios["dir_drff"], exp, ResultadoTecnico.FACTIBLE, "Cumple.",
                                superficie_factible_ha=Decimal("10"))
    # Con polígono de 5 ha y solicitada 5 ha, superficie_factible_ha=None toma <= 5
    dt = serv_tecnico.dictaminar(usuarios["dir_drff"], exp, ResultadoTecnico.FACTIBLE, "Cumple.")
    assert dt.superficie_factible_ha <= Decimal("5")


def test_hu_2_2_cotejo_juridico_revisa_guardabosque_comisariado_y_segunda_beneficiaria(peg, usuarios):
    """M-13: el cotejo jurídico detecta incumplidos en Guardabosque, comisariado y segunda persona beneficiaria."""
    curp_gb = _curp_valida("RAML750410MMCLRN0")
    exp = registrar_validada(usuarios, peg, direccion="dir_dpf", municipio="Amecameca", nombre="Ejido Cotejo",
                             solicitante="Ejido Cotejo", tipo="nucleo_agrario",
                             modalidad="apoyo_monetario_guardabosque", ha=None,
                             beneficiaria="Guardabosque Cotejo", beneficiaria_curp=curp_gb)
    PersonaIncumplida.objects.create(nombre="Otro Nombre", curp=curp_gb, motivo="Incumplimiento previo",
                                     registrado_por=usuarios["juridica"])
    coincidencias = juridico.cotejar(exp)
    assert any("Guardabosque" in c.get("rol", "") for c in coincidencias)
    with pytest.raises(ValidationError):
        juridico.dictaminar(usuarios["juridica"], exp, ResultadoJuridico.PROCEDENTE, "No debería pasar",
                            propiedad=propiedad_en_regla(exp))


# ----------------------------------------------------------------------------- HU-3.3, HU-3.4, HU-4.2 y M-15/M-16/B-03/UI
def test_hu_3_3_mfs_fsc_oculta_contrato_pstf_y_etf_valida_rfn_vigente(en_delegacion, usuarios, pdf, client, contrasena):
    """M-15 y ocultamiento de archivos por modalidad: MFS FSC no pide ni muestra contrato PSTF; ETF valida RFN."""
    _, (exp_etf, exp_fsc) = en_delegacion("MFS", cuantas=2)
    assert exp_fsc.modalidad.clave.startswith("fsc_") and exp_etf.modalidad.clave.startswith("etf_")
    assert serv_firma.formalizacion_propia(exp_fsc)["elementos"] == []
    client.login(username="del_toluca", password=contrasena)
    html_fsc = client.get(f"/contrato/contratos/{exp_fsc.folio}/firmar/").content.decode()
    assert "contrato_servicios_tecnicos" not in html_fsc and "carta_compromiso_psf" not in html_fsc
    # MFS ETF sí exige contrato PSTF y rechaza un prestador inactivo/no vigente del catálogo
    assert len(serv_firma.formalizacion_propia(exp_etf)["elementos"]) == 2
    t_inactivo = Tecnico.objects.create(
        clave="PSF-VENC-01", nombre="Prestador Suspendido", tipo=TipoTecnico.PRESTADOR,
        rfn="RFN-SUSP-999", activo=True, vigente=False,
    )
    puntos = [p["clave"] for p in serv_firma.puntos_de_verificacion(exp_etf)]
    with pytest.raises(ValidationError, match="no se encuentra activo o vigente"):
        serv_firma.registrar_firma(
            usuarios["del_amecameca"], exp_etf, None, "persona", exp_etf.solicitante.nombre, pdf("c.pdf"), puntos,
            elementos={
                "contrato_servicios_tecnicos": {"archivo": pdf("pstf.pdf"), "dato": t_inactivo.rfn},
                "carta_compromiso_psf": {"archivo": pdf("carta.pdf"), "dato": ""},
            },
        )


def test_hu_3_4_contrato_efirma_y_rechaza_vale_tras_primera_ministracion_ps(en_delegacion, catalogo_planta, usuarios, pdf, tmp_path):
    """HU-3.3 / HU-3.4 / R-6 / V-01 / V-02 / B-07: firma electrónica e.firma X.509 en contrato y rechazo de
    emisión de Vale de Planta desde estado «pagada» (solo desde contratada o anticipado con carta compromiso)."""
    from pagos import pagos as serv_pagos, solicitudes as serv_sol
    from pagos.models import ResultadoRevision

    vivero, esp = catalogo_planta
    _, (exp,) = en_delegacion("PS", cuantas=1)
    del_u = usuarios["del_amecameca"] if exp.delegacion.clave == "AMECAMECA" else usuarios["del_toluca"]
    puntos = [p["clave"] for p in serv_firma.puntos_de_verificacion(exp)]
    # Garantizar RFC/CURP del solicitante y emitir certificado con AC de confianza
    if not exp.solicitante.rfc:
        exp.solicitante.rfc = "PSBE850415AB1"
        exp.solicitante.save(update_fields=["rfc"])
    ac_cert, ac_key, ac_bytes = firma_electronica.generar_ac_prueba()
    ac_dir = tmp_path / "ac_ps"
    ac_dir.mkdir()
    (ac_dir / "ac.cer").write_bytes(ac_bytes)
    cer_b, key_b, serie_c = firma_electronica.generar_efirma_prueba(
        exp.solicitante.nombre, rfc=exp.solicitante.rfc, curp=exp.solicitante.curp or _curp_valida("PSBE850415HMCRRN0"),
        contrasena="Probosque2026", ac_cert=ac_cert, ac_key=ac_key,
    )
    with override_settings(EFIRMA_AC_DIR=ac_dir):
        f = serv_firma.registrar_firma(
            del_u, exp, None, "persona", exp.solicitante.nombre, pdf("contrato.pdf"), puntos,
            tipo_firma=TipoFirma.ELECTRONICA,
            certificado_efirma=SimpleUploadedFile("prueba.cer", cer_b),
            llave_efirma=SimpleUploadedFile("prueba.key", key_b),
            contrasena_efirma="Probosque2026",
        )
        assert f.tipo_firma == TipoFirma.ELECTRONICA and f.certificado_serie == serie_c
        assert f.certificado_pem.startswith("-----BEGIN CERTIFICATE-----")
        with override_settings(SECRET_KEY="otra-clave-no-afecta-x509"):
            ver = firma_electronica.verificar_sello_contrato(f)
            assert ver["valido"] is True and ver["es_efirma"] is True
    serv_sol.adjuntar_comprobante(del_u, exp, pdf("cuenta.pdf"), "CLABE 012180001234567897 BBVA")
    serv_sol.emitir_oficio(del_u, exp)
    sol = serv_sol.enviar_solicitud(usuarios["dir_drff"], exp, 1)
    serv_pagos.revisar_solicitud(usuarios["finanzas"], sol, ResultadoRevision.ACEPTADA)
    serv_pagos.registrar_pago(usuarios["finanzas"], sol, "TRF-PS-001", timezone.localdate())
    exp.refresh_from_db()
    assert exp.estado.clave == "pagada"
    # B-07 (decisión 5-dic-2026): ya no se permite emitir Vale de Planta desde «pagada»
    with pytest.raises(ValidationError):
        serv_planta.emitir_vale(del_u, exp, vivero, [(esp["Pino patula"], 100)], motivo_ajuste="No permitido tras pago")


def test_hu_1_1_verificacion_acuse_protegida_sin_enumeracion_publica(nueva_solicitud, client, contrasena):
    """M-16 y A-06: sin sesión ni código da 404; con código muestra solo validez/fecha sin datos personales."""
    exp = nueva_solicitud()
    acuse = exp.acuses.get(tipo="recepcion")
    assert client.get(f"/acuses/verificar/{acuse.folio}/").status_code == 404
    codigo = firma_electronica.codigo_verificacion(acuse)
    r_pub = client.get(f"/acuses/verificar/{acuse.folio}/?codigo={codigo}")
    assert r_pub.status_code == 200
    html_pub = r_pub.content.decode()
    assert "Válido e íntegro" in html_pub
    assert acuse.cadena_original not in html_pub
    assert exp.folio not in html_pub
    # Con sesión de la Delegación muestra el detalle completo
    client.login(username="del_amecameca", password=contrasena)
    r_auth = client.get(f"/acuses/verificar/{acuse.folio}/")
    assert r_auth.status_code == 200 and acuse.cadena_original in r_auth.content.decode()


def test_hu_4_2_verificacion_rechaza_prestador_externo_y_tecnico_de_otra_delegacion(pagada, usuarios, pdf):
    """B-03: el servicio de verificación en campo (HU-4.2) rechaza prestadores externos y técnicos de otra Delegación."""
    from ejecucion import comprobaciones
    exp = pagada("CC")
    del_u = delegado_de(usuarios, exp)
    comprobaciones.registrar_envio(del_u, exp, "informe_final", archivo=pdf("inf.pdf"))
    exp.refresh_from_db()
    prestador = Tecnico.objects.filter(tipo=TipoTecnico.PRESTADOR).first()
    otra_del = Tecnico.objects.filter(tipo=TipoTecnico.DELEGACION).exclude(delegacion=exp.delegacion).first()
    assert prestador is not None and otra_del is not None
    with pytest.raises(ValidationError, match="no un prestador externo"):
        serv_verif.registrar_verificacion(
            del_u, exp, "minuta_verificacion", pdf("minuta.pdf"), timezone.localdate(),
            superficie_verificada=exp.superficie_solicitada_ha, tecnico=prestador,
        )
    with pytest.raises(ValidationError, match="otra Delegación"):
        serv_verif.registrar_verificacion(
            del_u, exp, "minuta_verificacion", pdf("minuta.pdf"), timezone.localdate(),
            superficie_verificada=exp.superficie_solicitada_ha, tecnico=otra_del,
        )


def test_hu_5_1_interfaz_oculta_archivos_y_secciones_que_el_programa_no_usa(contratadas, client, contrasena):
    """Verifica que si un programa no usa un archivo/sección, no se muestre en la interfaz (PEG sin oficio ni RFN,
    PSA sin comprobante de cuenta, CC sin prestador RFN en portal)."""
    _, (exp_peg,) = contratadas("PEG", cuantas=1)
    client.login(username="del_amecameca", password=contrasena)
    html_peg_pagos = client.get(f"/recepcion/expediente/{exp_peg.folio}/?pestana=pagos").content.decode()
    assert 'data-prueba="oficio-pago"' not in html_peg_pagos
    html_peg_ejec = client.get(f"/recepcion/expediente/{exp_peg.folio}/?pestana=ejecucion").content.decode()
    assert 'data-prueba="prestadores-portal"' not in html_peg_ejec
    # PSAHEM no usa comprobante de cuenta bancaria (paga por cheque de Fiduciaria)
    _, (exp_psa,) = contratadas("PSA", cuantas=1)
    user_psa = "del_amecameca" if exp_psa.delegacion.clave == "AMECAMECA" else "del_toluca"
    client.login(username=user_psa, password=contrasena)
    html_psa_pagos = client.get(f"/recepcion/expediente/{exp_psa.folio}/?pestana=pagos").content.decode()
    assert 'data-prueba="comprobante-cuenta"' not in html_psa_pagos
    # CC no muestra bloque de prestador RFN en la pestaña de ejecución
    _, (exp_cc,) = contratadas("CC", cuantas=1)
    user_cc = "del_amecameca" if exp_cc.delegacion.clave == "AMECAMECA" else "del_toluca"
    client.login(username=user_cc, password=contrasena)
    html_cc_ejec = client.get(f"/recepcion/expediente/{exp_cc.folio}/?pestana=ejecucion").content.decode()
    assert 'data-prueba="prestadores-portal"' not in html_cc_ejec


# ----------------------------------------------------------------------------- Segunda auditoría (N-01 a N-06)
def test_hu_2_1_psahem_rechaza_puntajes_fuera_de_rango_o_invalidos(psa, usuarios):
    """N-01: el dictamen técnico de PSAHEM rechaza puntajes negativos, mayores al máximo, no enteros o fuera de opciones."""
    exp = registrar_validada(
        usuarios, psa, municipio="Amecameca", nombre="Predio Puntaje Invalido", solicitante="Titular Puntaje",
        modalidad="cuenca_alta", ha=30,
    )
    # Criterio 1 tiene opciones con puntos 8, 5 y 3 (máximo 8): 999, -2, 7 y texto deben rechazarse
    for malo in (999, -2, 7, "abc"):
        with pytest.raises(ValidationError):
            serv_tecnico.dictaminar(
                usuarios["dir_drff"], exp, ResultadoTecnico.FACTIBLE, "Prueba",
                verificacion={"priorizacion-1": {"puntos_obtenidos": malo}},
            )
    # Un puntaje válido de la tabla (8) sí se acepta
    dt = serv_tecnico.dictaminar(
        usuarios["dir_drff"], exp, ResultadoTecnico.FACTIBLE, "Cumple con cobertura templada.",
        verificacion={"priorizacion-1": {"puntos_obtenidos": 8}},
    )
    assert dt.analisis["puntaje"]["total"] >= 8


def test_hu_3_3_efirma_contrato_rechaza_clave_incorrecta_vencido_y_par_desigual(en_delegacion, usuarios, pdf, client, contrasena, tmp_path):
    """R-6, V-01, V-02 y V-03 (HU-3.3): la firma electrónica del contrato valida AC de confianza (rechaza
    autofirmado, AC desconocida y sin KeyUsage de firma), coteja RFC/CURP del titular/representante/comisariado,
    rechaza clave errónea, vencido y par desigual, y muestra el aviso de procedimiento personal V-03."""
    assert "e.firma" in TipoFirma.ELECTRONICA.label.lower()
    _, (exp, exp2) = en_delegacion("CC", cuantas=2)
    del_u = delegado_de(usuarios, exp)
    if not exp.solicitante.rfc:
        exp.solicitante.rfc = "PEXX850415AB1"
        exp.solicitante.save(update_fields=["rfc"])
    rfc_tit = exp.solicitante.rfc
    curp_tit = exp.solicitante.curp or _curp_valida("PEXX850415HMCRRN0")

    # V-03: la pantalla de firma muestra explícitamente el procedimiento de e.firma personal e intransferible
    client.login(username=del_u.username, password=contrasena)
    html_firmar = client.get(f"/contrato/contratos/{exp.folio}/firmar/").content.decode()
    assert 'data-prueba="procedimiento-efirma-v03"' in html_firmar
    assert "personal e intransferible" in html_firmar.lower()

    ac_cert, ac_key, ac_bytes = firma_electronica.generar_ac_prueba()
    ac_otra_cert, ac_otra_key, _ = firma_electronica.generar_ac_prueba(nombre="AC DESCONOCIDA")
    ac_dir = tmp_path / "ac_contrato"
    ac_dir.mkdir()
    (ac_dir / "ac.cer").write_bytes(ac_bytes)

    puntos = [p["clave"] for p in serv_firma.puntos_de_verificacion(exp)]
    cer_ok, key_ok, _ = firma_electronica.generar_efirma_prueba(
        exp.solicitante.nombre, rfc=rfc_tit, curp=curp_tit, contrasena="ClaveCorrecta2026!",
        ac_cert=ac_cert, ac_key=ac_key,
    )
    _, key_otro, _ = firma_electronica.generar_efirma_prueba(
        "OTRA LLAVE", rfc=rfc_tit, curp=curp_tit, contrasena="ClaveCorrecta2026!", ac_cert=ac_cert, ac_key=ac_key,
    )
    cer_v, key_v, _ = firma_electronica.generar_efirma_prueba(
        exp.solicitante.nombre, rfc=rfc_tit, curp=curp_tit, dias_vigencia=30, vencido=True,
        contrasena="ClaveCorrecta2026!", ac_cert=ac_cert, ac_key=ac_key,
    )
    cer_auto, key_auto, _ = firma_electronica.generar_efirma_prueba(
        exp.solicitante.nombre, rfc=rfc_tit, curp=curp_tit, contrasena="ClaveCorrecta2026!", autofirmado=True,
    )
    cer_ac_des, key_ac_des, _ = firma_electronica.generar_efirma_prueba(
        exp.solicitante.nombre, rfc=rfc_tit, curp=curp_tit, contrasena="ClaveCorrecta2026!",
        ac_cert=ac_otra_cert, ac_key=ac_otra_key,
    )
    cer_sin_ku, key_sin_ku, _ = firma_electronica.generar_efirma_prueba(
        exp.solicitante.nombre, rfc=rfc_tit, curp=curp_tit, contrasena="ClaveCorrecta2026!",
        ac_cert=ac_cert, ac_key=ac_key, sin_uso_firma=True,
    )
    cer_ajeno, key_ajeno, _ = firma_electronica.generar_efirma_prueba(
        "TERCERO NO AUTORIZADO", rfc="AJEN900101ZZ9", curp=_curp_valida("AJEN900101HMCRRN0"),
        contrasena="ClaveCorrecta2026!", ac_cert=ac_cert, ac_key=ac_key,
    )

    with override_settings(EFIRMA_AC_DIR=ac_dir):
        # V-01: autofirmado -> rechazado
        with pytest.raises(ValidationError, match="autofirmado"):
            serv_firma.registrar_firma(
                del_u, exp, None, "persona", exp.solicitante.nombre, pdf("contrato.pdf"), puntos,
                tipo_firma=TipoFirma.ELECTRONICA,
                certificado_efirma=SimpleUploadedFile("auto.cer", cer_auto),
                llave_efirma=SimpleUploadedFile("auto.key", key_auto),
                contrasena_efirma="ClaveCorrecta2026!",
            )
        # V-01: emitido por AC desconocida -> rechazado
        with pytest.raises(ValidationError, match="Autoridad Certificadora"):
            serv_firma.registrar_firma(
                del_u, exp, None, "persona", exp.solicitante.nombre, pdf("contrato.pdf"), puntos,
                tipo_firma=TipoFirma.ELECTRONICA,
                certificado_efirma=SimpleUploadedFile("des.cer", cer_ac_des),
                llave_efirma=SimpleUploadedFile("des.key", key_ac_des),
                contrasena_efirma="ClaveCorrecta2026!",
            )
        # V-01: sin KeyUsage de firma digital / no repudio -> rechazado
        with pytest.raises(ValidationError, match="KeyUsage"):
            serv_firma.registrar_firma(
                del_u, exp, None, "persona", exp.solicitante.nombre, pdf("contrato.pdf"), puntos,
                tipo_firma=TipoFirma.ELECTRONICA,
                certificado_efirma=SimpleUploadedFile("noku.cer", cer_sin_ku),
                llave_efirma=SimpleUploadedFile("noku.key", key_sin_ku),
                contrasena_efirma="ClaveCorrecta2026!",
            )
        # V-02: certificado válido de la AC pero de otra persona -> rechazado
        with pytest.raises(ValidationError, match="no coincide con la persona beneficiaria"):
            serv_firma.registrar_firma(
                del_u, exp, None, "persona", exp.solicitante.nombre, pdf("contrato.pdf"), puntos,
                tipo_firma=TipoFirma.ELECTRONICA,
                certificado_efirma=SimpleUploadedFile("ajeno.cer", cer_ajeno),
                llave_efirma=SimpleUploadedFile("ajeno.key", key_ajeno),
                contrasena_efirma="ClaveCorrecta2026!",
            )
        # Contraseña incorrecta -> rechazada
        with pytest.raises(ValidationError, match="contraseña"):
            serv_firma.registrar_firma(
                del_u, exp, None, "persona", exp.solicitante.nombre, pdf("contrato.pdf"), puntos,
                tipo_firma=TipoFirma.ELECTRONICA,
                certificado_efirma=SimpleUploadedFile("ok.cer", cer_ok),
                llave_efirma=SimpleUploadedFile("ok.key", key_ok),
                contrasena_efirma="ClaveErronea!",
            )
        # Certificado vencido -> rechazado
        with pytest.raises(ValidationError, match="no está vigente"):
            serv_firma.registrar_firma(
                del_u, exp, None, "persona", exp.solicitante.nombre, pdf("contrato.pdf"), puntos,
                tipo_firma=TipoFirma.ELECTRONICA,
                certificado_efirma=SimpleUploadedFile("v.cer", cer_v),
                llave_efirma=SimpleUploadedFile("v.key", key_v),
                contrasena_efirma="ClaveCorrecta2026!",
            )
        # Par desigual (.cer de uno, .key de otro) -> rechazado
        with pytest.raises(ValidationError, match="corresponde"):
            serv_firma.registrar_firma(
                del_u, exp, None, "persona", exp.solicitante.nombre, pdf("contrato.pdf"), puntos,
                tipo_firma=TipoFirma.ELECTRONICA,
                certificado_efirma=SimpleUploadedFile("ok.cer", cer_ok),
                llave_efirma=SimpleUploadedFile("otro.key", key_otro),
                contrasena_efirma="ClaveCorrecta2026!",
            )
        # Par válido emitido por la AC de confianza con el RFC/CURP del beneficiario -> firma correctamente
        f = serv_firma.registrar_firma(
            del_u, exp, None, "persona", exp.solicitante.nombre, pdf("contrato.pdf"), puntos,
            tipo_firma=TipoFirma.ELECTRONICA,
            certificado_efirma=SimpleUploadedFile("ok.cer", cer_ok),
            llave_efirma=SimpleUploadedFile("ok.key", key_ok),
            contrasena_efirma="ClaveCorrecta2026!",
        )
        etiquetas_acuse = {k for k, _ in f.acuse.contenido["renglones"]}
        assert "Certificado e.firma (serie X.509)" in etiquetas_acuse
        assert "Autoridad Certificadora (AC) emisora" in etiquetas_acuse
        assert "Firma electrónica (RSA-SHA256)" in etiquetas_acuse
        volcado = json.dumps(f.acuse.contenido, ensure_ascii=False) + f.certificado_pem + f.cadena_original + f.sello_digital
        assert "ClaveCorrecta2026!" not in volcado
        assert "PRIVATE KEY" not in volcado
        with override_settings(SECRET_KEY="clave-distinta-verifica-contrato"):
            ver = firma_electronica.verificar_sello_contrato(f)
            assert ver["valido"] is True and "AC DE PRUEBA PROBOSQUE EDOMEX" in ver["certificado"]["emisor"]
        f.firma_cadena_original += "X"
        assert firma_electronica.verificar_sello_contrato(f)["valido"] is False


def test_hu_2_3_acta_exige_quorum_sin_premarcar_asistentes_y_votacion(cc, dictaminada, usuarios, client, contrasena):
    """N-03 (de M-14): la casilla de quórum inicia sin marcar; quórum, asistentes y votación son obligatorios."""
    from dictamen.formularios.aprobacion import ActaForm

    form_vacio = ActaForm()
    assert form_vacio.fields["quorum_verificado"].initial is False
    assert form_vacio.fields["sentido"].required is True  # B-10: votación con opciones fijas
    assert not ActaForm({"sentido": "unanimidad"}, integrantes=[{"clave": "presidencia", "caracter": "Presidencia",
                                                                  "nombre": "P", "voto": True}]).is_valid()

    dictaminada(nombre="Predio Quorum")
    s = sesiones.crear_sesion(
        usuarios["comite"], cc, TipoSesion.APROBACION, timezone.now() - timedelta(hours=2), "Sala", "Aprobación",
    )
    sesiones.agregar_documento(usuarios["comite"], s, documento_sesion("lista.pdf"), "Listado")
    sesiones.enviar_convocatoria(usuarios["comite"], s, momento=s.fecha_hora - timedelta(days=15))
    aprobacion.proponer_listados(usuarios["comite"], s, presupuesto=Decimal("50000"))

    # Sin quórum, sin asistentes o sin votación el servicio rechaza
    with pytest.raises(ValidationError, match="quórum"):
        aprobacion.registrar_acta(usuarios["comite"], s, True, asistentes="Presidencia", votacion="Unanimidad")
    with pytest.raises(ValidationError, match="asistentes"):
        aprobacion.registrar_acta(usuarios["comite"], s, True, quorum_verificado=True, asistentes="", votacion="Unanimidad")
    with pytest.raises(ValidationError, match="votación"):
        aprobacion.registrar_acta(usuarios["comite"], s, True, quorum_verificado=True, asistentes="Presidencia", votacion="")

    # Desde la vista, un POST sin quórum/asistentes/votación no registra el acta
    client.login(username="comite", password=contrasena)
    client.post(f"/dictamen/sesiones/{s.pk}/acta/", {"autoriza_publicacion": "on"})
    s.refresh_from_db()
    assert s.estado != "celebrada"


def test_hu_1_1_codigo_verificacion_impreso_en_pdf_y_derivado_del_sello(nueva_solicitud, monkeypatch):
    """N-04 (de M-16): el código de verificación se deriva del sello (antes del PDF) y se imprime en acuse_pdf.html."""
    from nucleo import acuses as serv_acuses

    html_capturado = {}
    orig_pdf = serv_acuses._pdf

    def _espia(html):
        html_capturado["html"] = html
        return orig_pdf(html)

    monkeypatch.setattr(serv_acuses, "_pdf", _espia)
    exp = nueva_solicitud()
    acuse = exp.acuses.get(tipo="recepcion")
    codigo = firma_electronica.codigo_verificacion(acuse)
    assert len(codigo) == 16
    assert codigo in html_capturado["html"]
    assert f"/acuses/verificar/{acuse.folio}/?codigo={codigo}" in html_capturado["html"]


def test_hu_2_2_cotejo_juridico_prioriza_curp_y_homonimo_por_nombre_es_aviso(cc, usuarios, client, contrasena):
    """N-05 y T-01: si hay CURP en ambos lados manda la CURP; solo nombre exige casilla explícita y justificación
    guardadas en DictamenJuridico.cotejo (sin heurística de palabras en el motivo)."""
    curp_incumplida = _curp_valida("PEPR850415HMCRRN0")
    curp_homonimo = _curp_valida("PEPR900101HMCRRN0")
    PersonaIncumplida.objects.create(
        nombre="Pedro Pérez Ruiz", curp=curp_incumplida, motivo="Adeudo previo", registrado_por=usuarios["juridica"],
    )
    # Caso 1: mismo nombre pero CURP distinta -> NO coincide (manda la CURP)
    exp_distinta = registrar_validada(
        usuarios, cc, municipio="Amecameca", nombre="Predio Homonimo CURP",
        solicitante="Pedro Pérez Ruiz", curp=curp_homonimo, modalidad="reforestacion", ha=5,
    )
    assert juridico.cotejar(exp_distinta) == []

    # Caso 2: incumplida SIN CURP, mismo nombre -> aviso (bloqueante=False)
    PersonaIncumplida.objects.create(
        nombre="María López Díaz", curp="", motivo="Registro histórico sin CURP", registrado_por=usuarios["juridica"],
    )
    exp_aviso = registrar_validada(
        usuarios, cc, municipio="Ozumba", nombre="Predio Homonimo Aviso",
        solicitante="Maria Lopez Diaz", curp=_curp_valida("LODM880310MMCLRN0"), modalidad="reforestacion", ha=5,
    )
    cotejo = juridico.cotejar(exp_aviso)
    assert len(cotejo) == 1 and cotejo[0]["coincide_por"] == "nombre" and cotejo[0]["bloqueante"] is False
    clave_aviso = cotejo[0]["clave"]

    # T-01: un motivo con palabras como «Documentación y CURP verificadas» NO basta sin casilla explícita
    with pytest.raises(ValidationError, match="Descarto la homonimia"):
        juridico.dictaminar(
            usuarios["juridica"], exp_aviso, ResultadoJuridico.PROCEDENTE,
            "Documentación y CURP verificadas.", propiedad=propiedad_en_regla(exp_aviso),
        )
    # Marcar la casilla sin justificación también se rechaza
    with pytest.raises(ValidationError, match="justificación"):
        juridico.dictaminar(
            usuarios["juridica"], exp_aviso, ResultadoJuridico.PROCEDENTE,
            "Documentación en orden.", propiedad=propiedad_en_regla(exp_aviso),
            descartes_homonimia={clave_aviso: {"descartada": True, "justificacion": ""}},
        )
    # Con casilla explícita y justificación, desde la pantalla (POST), procede y queda guardado en cotejo y PDF
    client.login(username="juridica", password=contrasena)
    html_get = client.get(f"/dictamen/juridico/{exp_aviso.folio}/").content.decode()
    assert f'name="descartar_{clave_aviso}"' in html_get and f'name="justif_{clave_aviso}"' in html_get
    post_datos = {
        "resultado": "procedente",
        "motivo": "Documentación legal y propiedad en regla.",
        "tipo_documento": "escritura",
        "numero_documento": "Escritura 123",
        "fecha_documento": "2018-01-10",
        "titular_documento": exp_aviso.solicitante.nombre,
        "titular_coincide": "si",
        "superficie_documento_ha": "5",
        "sin_conflicto": "si",
        f"descartar_{clave_aviso}": "on",
        f"justif_{clave_aviso}": "Se cotejó acta de nacimiento y domicilio: corresponde a persona distinta.",
    }
    for r in juridico.documentos_legales(exp_aviso):
        if r.estado != EstadoRevision.NO_APLICA:
            post_datos[f"doc_{r.requisito.clave}"] = "si"
    r_post = client.post(f"/dictamen/juridico/{exp_aviso.folio}/", post_datos)
    assert r_post.status_code == 302
    exp_aviso.refresh_from_db()
    dj = exp_aviso.dictamen_juridico
    assert dj.resultado == ResultadoJuridico.PROCEDENTE
    assert dj.cotejo[0]["homonimia_descartada"] is True
    assert "persona distinta" in dj.cotejo[0]["justificacion_descarte"]


def test_hu_1_3_ps_limites_poligonos_leidos_desde_reglas_json(ps):
    """N-06: los límites de polígonos de PS salen de reglas/PS.json (sin números fijos en código)."""
    regla = ps.datos["superficie"]["poligonos_maximos"]
    assert isinstance(regla, dict) and regla["hasta_ha"] == 1 and regla["maximo_hasta"] == 2 and regla["maximo_mas_de"] == 5
    muni = Municipio.objects.get(nombre="Amecameca")
    partes_3 = [list(cuadro_en_municipio(muni, 0.3, (i * 150, 0)))[0] for i in range(3)]
    geom_3 = MultiPolygon(*partes_3, srid=4326)
    tp_fis = ps.tipos_persona.get(clave="fisica")
    tp_nuc = ps.tipos_persona.get(clave="nucleo_agrario")
    assert geometria.validar_reglas_geometricas(ps, tp_fis, geom_3, superficie_total_ha=Decimal("0.9"))
    assert geometria.validar_reglas_geometricas(ps, tp_nuc, geom_3, superficie_total_ha=Decimal("0.9")) == []
    # Al cambiar el límite en el JSON del ejercicio (ej. maximo_hasta=3), el código respeta el nuevo valor
    ps.datos["superficie"]["poligonos_maximos"] = {**regla, "maximo_hasta": 3}
    assert geometria.validar_reglas_geometricas(ps, tp_fis, geom_3, superficie_total_ha=Decimal("0.9")) == []


def test_hu_1_1_m06_actas_nucleo_siempre_obligatorias_en_cinco_programas(cc, mfs, ps, rhf, psa):
    """M-06 (decisión 5-dic-2026): las actas de elección y anuencia de núcleos agrarios son siempre obligatorias
    (no condicionales al representante legal) en los cinco programas: CC, MFS, PS, RHF y PSAHEM."""
    for ej, clave in [(ps, "PS-REQ-15"), (ps, "PS-REQ-16"), (rhf, "RHF-REQ-15")]:
        req = ej.requisitos.get(clave=clave)
        assert req.condicion == ""
        assert req.es_condicional is False
        assert formularios_dinamicos.es_requisito_obligatorio_en_registro(
            ej, req, con_representante_legal=False, es_refrendo=False,
        ) is True
        cfg = formularios_dinamicos.config_programa(ej)
        assert clave not in set(cfg.get("requisitos_representante_legal", []))


def test_hu_3_3_efirma_representante_legal_segunda_beneficiaria_y_sin_ac(en_delegacion, usuarios, pdf, tmp_path):
    """W-01, W-02 y W-03:
    - W-01: el representante legal cuya CURP se guardó en datos_solicitud['representante_curp'] puede firmar.
    - W-02: la segunda persona beneficiaria NO puede firmar antes de una sustitución aprobada por el Comité;
      una vez sustituida en expediente.persona_beneficiaria (HU-6.1), sí puede firmar.
    - W-03: sin EFIRMA_AC_DIR configurado (vacío por omisión), cargar_autoridades_confianza() devuelve [] y
      se rechaza cualquier certificado e.firma."""
    from nucleo.models import Persona, TipoPersonaGeneral

    _, (exp, exp2) = en_delegacion("CC", cuantas=2)
    del_u = usuarios["del_amecameca"] if exp.delegacion.clave == "AMECAMECA" else usuarios["del_toluca"]
    puntos = [p["clave"] for p in serv_firma.puntos_de_verificacion(exp)]
    curp_rep = _curp_valida("RELE820315HMCLRN0")
    curp_seg = _curp_valida("SEBE880720MMCRDN0")
    exp.con_representante_legal = True
    exp.datos_solicitud = {
        "representante_curp": curp_rep,
        "segunda_beneficiaria": {"nombre": "Segunda Beneficiaria", "curp": curp_seg},
    }
    exp.save(update_fields=["con_representante_legal", "datos_solicitud"])

    ac_cert, ac_key, ac_bytes = firma_electronica.generar_ac_prueba()
    ac_dir = tmp_path / "ac_w"
    ac_dir.mkdir()
    (ac_dir / "ac.cer").write_bytes(ac_bytes)
    cer_rep, key_rep, _ = firma_electronica.generar_efirma_prueba(
        "Representante Legal", rfc="RELE820315AB1", curp=curp_rep, contrasena="Clave2026!",
        ac_cert=ac_cert, ac_key=ac_key,
    )
    cer_seg, key_seg, _ = firma_electronica.generar_efirma_prueba(
        "Segunda Beneficiaria", rfc="SEBE880720CD2", curp=curp_seg, contrasena="Clave2026!",
        ac_cert=ac_cert, ac_key=ac_key,
    )

    # W-03: con EFIRMA_AC_DIR vacío/None -> lista vacía y certificado rechazado
    with override_settings(EFIRMA_AC_DIR=None):
        assert firma_electronica.cargar_autoridades_confianza() == []
        with pytest.raises(ValidationError, match="Autoridad Certificadora"):
            serv_firma.registrar_firma(
                del_u, exp, None, "representante", "Representante Legal", pdf("c.pdf"), puntos,
                tipo_firma=TipoFirma.ELECTRONICA,
                certificado_efirma=SimpleUploadedFile("r.cer", cer_rep),
                llave_efirma=SimpleUploadedFile("r.key", key_rep),
                contrasena_efirma="Clave2026!",
            )

    with override_settings(EFIRMA_AC_DIR=ac_dir):
        # W-02: segunda beneficiaria SIN sustitución aprobada -> rechazada
        with pytest.raises(ValidationError, match="no coincide con la persona beneficiaria"):
            serv_firma.registrar_firma(
                del_u, exp, None, "persona", "Segunda Beneficiaria", pdf("c.pdf"), puntos,
                tipo_firma=TipoFirma.ELECTRONICA,
                certificado_efirma=SimpleUploadedFile("s.cer", cer_seg),
                llave_efirma=SimpleUploadedFile("s.key", key_seg),
                contrasena_efirma="Clave2026!",
            )
        # W-01: representante legal con representante_curp -> firma exitosa
        f = serv_firma.registrar_firma(
            del_u, exp, None, "representante", "Representante Legal", pdf("c.pdf"), puntos,
            tipo_firma=TipoFirma.ELECTRONICA,
            certificado_efirma=SimpleUploadedFile("r.cer", cer_rep),
            llave_efirma=SimpleUploadedFile("r.key", key_rep),
            contrasena_efirma="Clave2026!",
        )
        assert f.firma_tipo == TipoFirma.ELECTRONICA
        assert firma_electronica.verificar_sello_contrato(f)["valido"] is True

        # W-02 parte 2: cuando la segunda beneficiaria YA fue sustituida (persona_beneficiaria), SÍ puede firmar
        del_u2 = usuarios["del_amecameca"] if exp2.delegacion.clave == "AMECAMECA" else usuarios["del_toluca"]
        exp2.persona_beneficiaria = Persona.objects.create(
            tipo=TipoPersonaGeneral.FISICA, nombre="Segunda Beneficiaria", curp=curp_seg,
        )
        exp2.save(update_fields=["persona_beneficiaria"])
        f2 = serv_firma.registrar_firma(
            del_u2, exp2, None, "persona", "Segunda Beneficiaria", pdf("c2.pdf"),
            [p["clave"] for p in serv_firma.puntos_de_verificacion(exp2)],
            tipo_firma=TipoFirma.ELECTRONICA,
            certificado_efirma=SimpleUploadedFile("s2.cer", cer_seg),
            llave_efirma=SimpleUploadedFile("s2.key", key_seg),
            contrasena_efirma="Clave2026!",
        )
        assert f2.firma_tipo == TipoFirma.ELECTRONICA and firma_electronica.verificar_sello_contrato(f2)["valido"] is True


def test_hu_3_3_aviso_arranque_si_ac_de_prueba_con_debug_false(tmp_path):
    """X-03 y Y-01: con DEBUG=False y EFIRMA_PERMITIR_AC_PRUEBA=False (producción), el chequeo de sistema
    nucleo.W001 avisa si EFIRMA_AC_DIR apunta a /srv/ac_prueba o contiene una AC de prueba; en demostración/pruebas
    (EFIRMA_PERMITIR_AC_PRUEBA=True), con DEBUG=True o con EFIRMA_AC_DIR vacío queda silenciado."""
    from django.test import override_settings
    from nucleo.apps import verificar_ac_efirma_produccion

    _, _, ac_bytes = firma_electronica.generar_ac_prueba()
    ac_dir = tmp_path / "ac_sat_simulada"
    ac_dir.mkdir()
    (ac_dir / "ac.cer").write_bytes(ac_bytes)

    with override_settings(DEBUG=False, EFIRMA_PERMITIR_AC_PRUEBA=False, EFIRMA_AC_DIR=None):
        assert firma_electronica.es_ac_de_prueba() is False
        assert verificar_ac_efirma_produccion(None) == []

    with override_settings(DEBUG=False, EFIRMA_PERMITIR_AC_PRUEBA=False, EFIRMA_AC_DIR="/srv/ac_prueba"):
        assert firma_electronica.es_ac_de_prueba() is True
        avisos = verificar_ac_efirma_produccion(None)
        assert len(avisos) == 1 and avisos[0].id == "nucleo.W001"

    with override_settings(DEBUG=False, EFIRMA_PERMITIR_AC_PRUEBA=False, EFIRMA_AC_DIR=ac_dir):
        assert firma_electronica.es_ac_de_prueba() is True
        avisos = verificar_ac_efirma_produccion(None)
        assert len(avisos) == 1 and avisos[0].id == "nucleo.W001"

    with override_settings(DEBUG=False, EFIRMA_PERMITIR_AC_PRUEBA=True, EFIRMA_AC_DIR="/srv/ac_prueba"):
        assert verificar_ac_efirma_produccion(None) == []

    with override_settings(DEBUG=True, EFIRMA_PERMITIR_AC_PRUEBA=False, EFIRMA_AC_DIR="/srv/ac_prueba"):
        assert verificar_ac_efirma_produccion(None) == []
