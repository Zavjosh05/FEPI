"""Pruebas integrales de los cambios en procesos, formatos A/B/502/PEG, fusión de registro con documentos,
limitación de archivos por programa, firma electrónica, impresión de acuses, validación de polígonos,
selector de técnicos, RFN por programa y flujo de entrega de planta (Miro 2026)."""
from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from contrato import firma as serv_firma
from contrato import planta as serv_planta
from contrato.models import Especie, TipoFirma, Vivero
from ejecucion import verificacion as serv_verif
from nucleo import firma_electronica
from nucleo.demo import _pdf_demo, cuadro_en_municipio
from nucleo.models import Ejercicio, Expediente, Municipio, Tecnico, TipoTecnico
from recepcion import formularios_dinamicos, servicios

from .fixtures_m3 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db


def _jpg_minimo(nombre="foto.jpg"):
    return SimpleUploadedFile(nombre, b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9",
                              content_type="image/jpeg")


def _pdf_archivo(nombre="doc.pdf"):
    return SimpleUploadedFile(nombre, _pdf_demo(nombre), content_type="application/pdf")


def _docs_completos(ejercicio, tp, mod, municipio=None, con_rep=False):
    docs = {}
    for req in servicios.requisitos_aplicables(ejercicio, tp, mod):
        oblig = formularios_dinamicos.es_requisito_obligatorio_en_registro(
            ejercicio, req, con_representante_legal=con_rep, es_refrendo=False,
        )
        if not oblig and req.es_condicional:
            docs[req.clave] = {"estado": "no_aplica"}
        elif not req.requiere_documento:
            docs[req.clave] = {"estado": "entregado"}
        elif req.clave == "PEG-REQ-17":
            docs[req.clave] = {"estado": "entregado", "archivo": _jpg_minimo("foto_guardabosque.jpg")}
        elif req.clave == "MFS-REQ-17" and municipio is not None:
            geom = cuadro_en_municipio(municipio, 100)
            docs[req.clave] = {
                "estado": "entregado",
                "archivo": SimpleUploadedFile("poligono_mfs.geojson", geom.geojson.encode(), content_type="application/geo+json"),
            }
        else:
            docs[req.clave] = {"estado": "entregado", "archivo": _pdf_archivo(f"{req.clave}.pdf")}
    return docs


def _datos_fo_502_base(nombres="Juan", ap1="Pérez", fecha="1985-04-15", sexo="H"):
    return {
        "nombres": nombres, "primer_apellido": ap1, "segundo_apellido": "López",
        "fecha_nacimiento": fecha, "sexo": sexo, "estado_civil": "casado",
        "grado_estudios": "bachillerato", "tipo_identificacion": "INE",
        "folio_identificacion": "IDMEX20260001", "nacionalidad": "Mexicana",
        "entidad_nacimiento": "Estado de México", "telefono_fijo": "5979780001",
        "telefono_celular": "5512345678", "red_social": "",
        "dom_calle": "Av. Morelos", "dom_num_ext": "12", "dom_num_int": "",
        "dom_entre_calle": "Hidalgo", "dom_y_calle": "Juárez", "dom_referencia": "Frente a plaza",
        "dom_colonia": "Centro", "dom_localidad": "Amecameca", "dom_municipio": "Amecameca",
        "dom_entidad": "Estado de México", "dom_cp": "56900", "aviso_privacidad_aceptado": True,
    }


def _comisariado_completo():
    return {
        "presidente_nombre": "Roberto", "presidente_primer_apellido": "Martínez", "presidente_segundo_apellido": "Cruz",
        "secretario_nombre": "Lucía", "secretario_primer_apellido": "Gómez", "secretario_segundo_apellido": "Nava",
        "tesorero_nombre": "Pedro", "tesorero_primer_apellido": "Sánchez", "tesorero_segundo_apellido": "Díaz",
    }


# ----------------------------------------------------------------------------- 1. Fusión registro + documentos
def test_registro_fusionado_bloquea_sin_documentos_y_no_genera_acuse(cc, usuarios):
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    antes_exp = Expediente.objects.count()
    datos = servicios.DatosSolicitud(
        ejercicio=cc, municipio=mun, nombre_predio="Predio Incompleto",
        tipo_persona=tp, modalidad=mod, solicitante_nombre="Juan Pérez López",
        solicitante_tipo="fisica", superficie_solicitada_ha=Decimal("10"),
        curp="PELJ850415HMCRLN09",
        datos_solicitud={
            "formato": "FO-PB-501-A", "declaratoria_aceptada": True,
            "segunda_beneficiaria": {"nombre": "Ana", "primer_apellido": "Pérez"},
            "fo_pb_502": _datos_fo_502_base(),
            "predio_extra": {"pmf_vigente": "no", "predio_certificado": "no", "otro_programa_apoyo": "no"},
            "programa_extra": {"sup_reforestacion_ha": "10", "anio_establecimiento": "2020"},
        },
        documentos_registro={}, exigir_documentos=True, validar_formato_estricto=True,
    )
    with pytest.raises(ValidationError, match="requisito obligatorio sin entregar"):
        servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
    assert Expediente.objects.count() == antes_exp


def test_registro_fusionado_limita_extensiones_por_programa(cc, usuarios):
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    docs = _docs_completos(cc, tp, mod)
    docs["CC-REQ-08"] = {"estado": "entregado", "archivo": SimpleUploadedFile("curp.txt", b"no valido")}
    datos = servicios.DatosSolicitud(
        ejercicio=cc, municipio=mun, nombre_predio="Predio Extension",
        tipo_persona=tp, modalidad=mod, solicitante_nombre="Juan Pérez López",
        solicitante_tipo="fisica", superficie_solicitada_ha=Decimal("10"),
        curp="PELJ850415HMCRLN09",
        datos_solicitud={
            "formato": "FO-PB-501-A", "declaratoria_aceptada": True,
            "segunda_beneficiaria": {"nombre": "Ana", "primer_apellido": "Pérez"},
            "fo_pb_502": _datos_fo_502_base(),
            "predio_extra": {"pmf_vigente": "no", "predio_certificado": "no", "otro_programa_apoyo": "no"},
            "programa_extra": {"sup_reforestacion_ha": "10", "anio_establecimiento": "2020"},
        },
        documentos_registro=docs, exigir_documentos=True, validar_formato_estricto=True,
    )
    with pytest.raises(ValidationError, match="no permitida"):
        servicios.registrar_solicitud(usuarios["del_amecameca"], datos)


# ----------------------------------------------------------------------------- 2. Formatos A, B, 502, PEG y Tesorero
def test_nucleo_agrario_exige_presidente_secretario_y_tesorero_en_todos_los_programas(cc, usuarios):
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = cc.tipos_persona.get(clave="nucleo_agrario")
    mod = cc.modalidades.get(clave="reforestacion")
    docs = _docs_completos(cc, tp, mod)
    com_sin_tesorero = _comisariado_completo()
    com_sin_tesorero["tesorero_nombre"] = ""
    datos = servicios.DatosSolicitud(
        ejercicio=cc, municipio=mun, nombre_predio="Ejido Sin Tesorero",
        tipo_persona=tp, modalidad=mod, solicitante_nombre="Ejido San Marcos",
        solicitante_tipo="nucleo_agrario", superficie_solicitada_ha=Decimal("15"),
        curp="MARR850415HMCRTN09",
        datos_solicitud={
            "formato": "FO-PB-501-A", "declaratoria_aceptada": True,
            "comisariado": com_sin_tesorero,
            "fo_pb_502": _datos_fo_502_base(nombres="Roberto", ap1="Martínez"),
            "predio_extra": {"pmf_vigente": "no", "predio_certificado": "no", "otro_programa_apoyo": "no"},
            "programa_extra": {"sup_reforestacion_ha": "15", "anio_establecimiento": "2019"},
        },
        documentos_registro=docs, exigir_documentos=True, validar_formato_estricto=True,
    )
    with pytest.raises(ValidationError, match="Tesorero"):
        servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
    # Con Tesorero completo sí registra y queda en el acuse
    datos.datos_solicitud["comisariado"] = _comisariado_completo()
    exp = servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
    assert "Tes. Pedro Sánchez" in exp.solicitante.representante
    assert servicios.problemas_para_enviar(exp) == []


def test_peg_guardabosque_exige_tesorero_mayoria_edad_y_foto_jpg(catalogos, usuarios):
    from nucleo.catalogos import cargar_reglas_disponibles
    cargar_reglas_disponibles()
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = peg.tipos_persona.get(clave="nucleo_agrario")
    mod = peg.modalidades.first()
    docs = _docs_completos(peg, tp, mod)
    # Guardabosque menor de edad (2015) -> rechazado
    datos = servicios.DatosSolicitud(
        ejercicio=peg, municipio=mun, nombre_predio="Ejido San Juan PEG",
        tipo_persona=tp, modalidad=mod, solicitante_nombre="Ejido San Juan",
        solicitante_tipo="nucleo_agrario",
        beneficiaria_nombre="Margarito Sánchez Ruiz", beneficiaria_curp="SARM150510HMCNZR09",
        datos_solicitud={
            "formato": "SOLICITUD-PEG", "declaratoria_aceptada": True,
            "comisariado": _comisariado_completo(),
            "fo_pb_502": _datos_fo_502_base(nombres="Margarito", ap1="Sánchez", fecha="2015-05-10", sexo="H"),
            "predio_extra": {
                "vigencia_representacion_inicio": "2025-01-01",
                "vigencia_representacion_fin": "2028-01-01",
                "otro_programa_apoyo": "no",
            },
            "programa_extra": {"peg_criterio_indigena": True},
        },
        documentos_registro=docs, exigir_documentos=True, validar_formato_estricto=True,
    )
    with pytest.raises(ValidationError, match="mayor de edad"):
        servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
    # Foto falsa en PDF para PEG-REQ-17 -> rechazada
    datos.beneficiaria_curp = "SARM850415HMCNZR09"
    datos.datos_solicitud["fo_pb_502"]["fecha_nacimiento"] = "1985-04-15"
    docs_bad = dict(docs)
    docs_bad["PEG-REQ-17"] = {"estado": "entregado", "archivo": _pdf_archivo("foto.pdf")}
    datos.documentos_registro = docs_bad
    with pytest.raises(ValidationError, match="no permitida"):
        servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
    # Completo y válido -> registra y genera acuse firmado
    datos.documentos_registro = _docs_completos(peg, tp, mod)
    exp = servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
    assert exp.folio.startswith("PEG-2026-AME-")
    assert exp.datos_solicitud["comisariado"]["tesorero_nombre"] == "Pedro"


def test_mfs_formato_b_exige_prestador_rfn_y_valida_poligono_al_registrar(catalogos, usuarios):
    from nucleo.catalogos import cargar_reglas_disponibles
    cargar_reglas_disponibles()
    mfs = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = mfs.tipos_persona.get(clave="fisica")
    mod = mfs.modalidades.get(clave="etf_pmf_maderable_95_250")
    docs = _docs_completos(mfs, tp, mod, municipio=mun)
    datos = servicios.DatosSolicitud(
        ejercicio=mfs, municipio=mun, nombre_predio="Bosque MFS",
        tipo_persona=tp, modalidad=mod, solicitante_nombre="Juan Pérez López",
        solicitante_tipo="fisica", superficie_solicitada_ha=Decimal("120"),
        curp="PELJ850415HMCRLN09",
        datos_solicitud={
            "formato": "FO-PB-501-B", "declaratoria_aceptada": True,
            "segunda_beneficiaria": {"nombre": "Ana", "primer_apellido": "Pérez"},
            "fo_pb_502": _datos_fo_502_base(),
            "predio_extra": {},
            "programa_extra": {},  # sin prestador RFN -> debe fallar
        },
        documentos_registro=docs, exigir_documentos=True, validar_formato_estricto=True,
    )
    with pytest.raises(ValidationError, match="Prestador"):
        servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
    # Con datos completos del Prestador RFN (FO-PB-501-B) sí registra y carga el polígono automáticamente
    datos.datos_solicitud["programa_extra"] = {
        "psf_nombre": "Ing. Raúl Antonio Ortega Villalobos",
        "psf_rfn_libro": "3", "psf_rfn_tipo": "Persona Física", "psf_rfn_volumen": "II",
        "psf_rfn_numero": "0145", "psf_rfn_anio": "2021",
        "psf_domicilio": "Av. Hidalgo 214", "psf_telefono": "5979781234", "psf_correo": "raul@forestal.mx",
    }
    datos.documentos_registro = _docs_completos(mfs, tp, mod, municipio=mun)
    exp = servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
    assert exp.poligonos.filter(vigente=True).exists()


def test_validacion_cruzada_curp_fecha_sexo_y_desglose_superficie(cc, usuarios):
    mun = Municipio.objects.get(nombre="Amecameca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    docs = _docs_completos(cc, tp, mod)
    datos = servicios.DatosSolicitud(
        ejercicio=cc, municipio=mun, nombre_predio="Predio Inconsistente",
        tipo_persona=tp, modalidad=mod, solicitante_nombre="Juan Pérez López",
        solicitante_tipo="fisica", superficie_solicitada_ha=Decimal("10"),
        curp="PELJ850415HMCRLN09", rfc="XXXX850415ABC",  # RFC no coincide con CURP
        datos_solicitud={
            "formato": "FO-PB-501-A", "declaratoria_aceptada": True,
            "segunda_beneficiaria": {"nombre": "Ana", "primer_apellido": "Pérez"},
            "fo_pb_502": _datos_fo_502_base(fecha="1990-01-01", sexo="M"),  # fecha y sexo no coinciden con CURP
            "predio_extra": {"pmf_vigente": "no", "predio_certificado": "no", "otro_programa_apoyo": "no"},
            "programa_extra": {"sup_reforestacion_ha": "5", "anio_establecimiento": "2020"},  # 5 != 10
        },
        documentos_registro=docs, exigir_documentos=True, validar_formato_estricto=True,
    )
    with pytest.raises(ValidationError) as err:
        servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
    texto = " ".join(err.value.messages)
    assert "fecha de nacimiento" in texto and "sexo" in texto and "RFC" in texto and "desglose" in texto


# ----------------------------------------------------------------------------- 3. RFN, Técnicos, Mapa y Polígonos
def test_rfn_solo_en_programas_permitidos_y_selector_de_tecnicos(catalogos, usuarios):
    from nucleo.catalogos import cargar_reglas_disponibles
    cargar_reglas_disponibles()
    assert not formularios_dinamicos.usa_rfn("CC")
    assert not formularios_dinamicos.usa_rfn("PS")
    assert not formularios_dinamicos.usa_rfn("PEG")
    assert formularios_dinamicos.usa_rfn("MFS")
    assert formularios_dinamicos.usa_rfn("RHF")
    assert formularios_dinamicos.usa_rfn("PSA")
    # Ningún prestador del catálogo debe estar asignado a CC, PS o PEG
    prestadores_cc = Tecnico.objects.filter(tipo=TipoTecnico.PRESTADOR, programas__clave__in=["CC", "PS", "PEG"])
    assert not prestadores_cc.exists()
    assert Tecnico.objects.filter(tipo=TipoTecnico.DELEGACION, delegacion__clave="AMECAMECA", programas__clave="CC").exists()


def test_municipio_geojson_y_firma_electronica_verificable(client, nueva_solicitud, contrasena):
    exp = nueva_solicitud()
    acuse = exp.acuses.get(tipo="recepcion")
    res = firma_electronica.verificar_sello_acuse(acuse)
    assert res["valido"] and res["sello_coincide"] and res["huella_coincide"]
    client.login(username="del_amecameca", password=contrasena)
    r_geo = client.get(f"/recepcion/registrar/municipio/{exp.predio.municipio.pk}/geojson/")
    assert r_geo.status_code == 200 and r_geo.json()["properties"]["corresponde"] is True
    r_imp = client.get(f"/acuses/{acuse.folio}/imprimir/")
    assert r_imp.status_code == 200 and "Mandar a imprimir" in r_imp.content.decode()
    r_ver = client.get(f"/acuses/verificar/{acuse.folio}/")
    assert r_ver.status_code == 200 and "Auténtico y verificado" in r_ver.content.decode()


# ----------------------------------------------------------------------------- 4. M3 Firma electrónica y Vale tras pago
def test_contrato_firma_electronica_y_vale_tras_pago_ps(en_delegacion, catalogo_planta, usuarios, pdf):
    from django.utils import timezone
    from pagos import pagos as serv_pagos, solicitudes as serv_sol
    from pagos.models import ResultadoRevision

    vivero, esp = catalogo_planta
    especie = esp["Pino patula"]
    _, (exp,) = en_delegacion("PS", cuantas=1)
    del_u = usuarios["del_amecameca"] if exp.delegacion.clave == "AMECAMECA" else usuarios["del_toluca"]
    puntos = [p["clave"] for p in serv_firma.puntos_de_verificacion(exp)]
    cer = SimpleUploadedFile("prueba.cer", b"CERTIFICADO-EFIRMA-PRUEBA-2026")
    f = serv_firma.registrar_firma(
        del_u, exp, None, "persona", exp.solicitante.nombre, pdf("contrato.pdf"), puntos,
        tipo_firma=TipoFirma.ELECTRONICA, certificado_efirma=cer,
    )
    assert f.tipo_firma == TipoFirma.ELECTRONICA and f.certificado_serie.startswith("EFIRMA-")
    assert firma_electronica.verificar_sello_contrato(f)["valido"]
    # Verificar que el flujo permite emitir Vale de Planta también después de primera ministración (pagada -> vale_entregado, Miro PS paso 13→14)
    exp.refresh_from_db()
    assert exp.estado.clave == "contratada"
    serv_sol.adjuntar_comprobante(del_u, exp, pdf("cuenta.pdf"), "CLABE 012180001234567897 BBVA")
    serv_sol.emitir_oficio(del_u, exp)
    sol = serv_sol.enviar_solicitud(usuarios["dir_drff"], exp, 1)
    serv_pagos.revisar_solicitud(usuarios["finanzas"], sol, ResultadoRevision.ACEPTADA)
    serv_pagos.registrar_pago(usuarios["finanzas"], sol, "TRF-PS-001", timezone.localdate())
    exp.refresh_from_db()
    assert exp.estado.clave == "pagada"
    vale = serv_planta.emitir_vale(del_u, exp, vivero, [(especie, 100)], motivo_ajuste="Entrega posterior a 1a ministración")
    assert vale.folio.startswith("VP-PS-")
    exp.refresh_from_db()
    assert exp.estado.clave == "vale_entregado"
