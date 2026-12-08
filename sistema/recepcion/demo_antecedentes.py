"""Datos de demostración de ejercicios cerrados 2023, 2024 y 2025 para pruebas de seguimiento (Paso 07)."""
from datetime import date, datetime
from decimal import Decimal

from django.core.files.base import ContentFile
from django.utils import timezone

from nucleo.demo import cuadro_en_municipio, pdf_prueba
from nucleo.models import (
    Documento, Ejercicio, Estado, Expediente, Municipio, Persona, Predio, Programa,
    TipoDocumento, TipoPersonaGeneral, Unidad, Usuario,
)
from recepcion.models import EstadoRevision, Poligono, RevisionRequisito


def _ej_cerrado(programa, anio):
    ej26 = Ejercicio.objects.filter(programa=programa, anio=2026).first()
    ej, _ = Ejercicio.objects.get_or_create(
        programa=programa,
        anio=anio,
        defaults={
            "vigente": False,
            "fuente": f"Ejercicio histórico cerrado {anio} (demostración de antecedentes)",
            "fecha_inicio": date(anio, 1, 20),
            "fecha_fin": date(anio, 12, 31),
        },
    )
    if ej26 and not ej.tipos_persona.exists():
        for tp in ej26.tipos_persona.all():
            ej.tipos_persona.get_or_create(clave=tp.clave, defaults={"nombre": tp.nombre, "orden": tp.orden})
        for mod in ej26.modalidades.all():
            ej.modalidades.get_or_create(clave=mod.clave, defaults={"nombre": mod.nombre, "orden": mod.orden})
        for req in ej26.requisitos.filter(es_documento_legal=True):
            ej.requisitos.get_or_create(
                clave=req.clave,
                defaults={"texto": req.texto, "es_documento_legal": True, "aplica_en_refrendo": False, "orden": req.orden},
            )
    return ej


def _crear_antecedente(
    *, clave_prog, anio, folio_unico, nombre_predio, municipio_nombre, delegacion_clave,
    solicitante_nombre, solicitante_tipo, curp, tipo_persona_clave, modalidad_clave,
    superficie_ha, estado_clave, fecha_doc_legal, usuario, con_poligono=False,
):
    if Expediente.objects.filter(predio__nombre=nombre_predio, ejercicio__programa__clave=clave_prog, ejercicio__anio=anio).exists():
        return None
    prog = Programa.objects.filter(clave=clave_prog).first()
    if prog is None:
        return None
    ej = _ej_cerrado(prog, anio)
    mun = Municipio.objects.filter(nombre=municipio_nombre).first()
    del_u = Unidad.objects.filter(clave=delegacion_clave).first()
    est = Estado.objects.filter(clave=estado_clave).first()
    tp = ej.tipos_persona.filter(clave=tipo_persona_clave).first() or ej.tipos_persona.first()
    mod = (
        (ej.modalidades.filter(clave=modalidad_clave).first() if modalidad_clave else None)
        or ej.modalidades.filter(seleccionable=True).first()
        or ej.modalidades.first()
    )
    if not (mun and del_u and est and tp):
        return None

    persona, _ = Persona.objects.get_or_create(
        curp=curp,
        defaults={"nombre": solicitante_nombre, "tipo": solicitante_tipo},
    )
    predio, _ = Predio.objects.get_or_create(
        nombre=nombre_predio, municipio=mun,
        defaults={"titular": persona, "superficie_declarada_ha": superficie_ha},
    )
    fecha_rec = timezone.make_aware(datetime(anio, 2, 15, 10, 0))
    exp = Expediente.objects.create(
        ejercicio=ej, predio=predio, solicitante=persona, tipo_persona=tp, modalidad=mod,
        superficie_solicitada_ha=superficie_ha, delegacion=del_u, estado=est,
        fecha_recepcion=fecha_rec, registrado_por=usuario,
        datos_solicitud={"fecha_documentacion_legal": fecha_doc_legal.isoformat(), "referencia_demo": folio_unico},
    )
    req_legal = ej.requisitos.filter(es_documento_legal=True).first()
    if req_legal:
        doc = Documento(
            expediente=exp, tipo=TipoDocumento.REQUISITO, requisito=req_legal,
            nombre=f"Documentación legal {anio} · {nombre_predio}.pdf",
            registrado_por=usuario, unidad=del_u,
            fecha_entrega=timezone.make_aware(datetime(fecha_doc_legal.year, fecha_doc_legal.month, fecha_doc_legal.day, 10, 0)),
        )
        doc.archivo.save(f"legal_{clave_prog}_{anio}_{exp.pk}.pdf", ContentFile(pdf_prueba(f"Propiedad {nombre_predio}")), save=False)
        doc.save()
        RevisionRequisito.objects.get_or_create(
            expediente=exp, requisito=req_legal,
            defaults={
                "estado": EstadoRevision.ENTREGADO, "documento": doc,
                "fecha_documento": fecha_doc_legal, "revisado_por": usuario,
            },
        )
    if con_poligono and prog.usa_poligono:
        geom = cuadro_en_municipio(mun, float(superficie_ha or 10))
        Poligono.objects.create(
            expediente=exp, geom=geom, superficie_ha=superficie_ha or Decimal("10"),
            levantado_por="delegacion", responsable="Brigada histórica", fecha_levantamiento=date(anio, 3, 1),
            origen="dibujo", vigente=True, ubicacion_municipio="dentro", registrado_por=usuario,
        )
    return exp


def cargar_antecedentes_demo():
    """Carga ejercicios 2023-2025 con casos positivos y negativos de seguimiento para los seis programas."""
    usuario = Usuario.objects.filter(username="del_amecameca").first() or Usuario.objects.first()
    if usuario is None:
        return 0

    casos = [
        # CC 2025 concluida (procede) y CC 2025 incumplida / doc 2022 (no procede)
        dict(clave_prog="CC", anio=2025, folio_unico="ANT-CC-OK", nombre_predio="Antecedente CC Nexapa 2025",
             municipio_nombre="Amecameca", delegacion_clave="AMECAMECA", solicitante_nombre="Elena Morales Pérez",
             solicitante_tipo=TipoPersonaGeneral.FISICA, curp="MOPE850412MMCRLN01", tipo_persona_clave="fisica",
             modalidad_clave="reforestacion", superficie_ha=Decimal("10"), estado_clave="ejercicio_cerrado",
             fecha_doc_legal=date(2024, 5, 10)),
        dict(clave_prog="CC", anio=2025, folio_unico="ANT-CC-INC", nombre_predio="Antecedente CC Incumplido 2025",
             municipio_nombre="Amecameca", delegacion_clave="AMECAMECA", solicitante_nombre="Ramiro Ortiz Castro",
             solicitante_tipo=TipoPersonaGeneral.FISICA, curp="OICR780315HMCRTS02", tipo_persona_clave="fisica",
             modalidad_clave="reforestacion", superficie_ha=Decimal("8"), estado_clave="cancelada",
             fecha_doc_legal=date(2024, 6, 1)),
        dict(clave_prog="CC", anio=2025, folio_unico="ANT-CC-VIEJA", nombre_predio="Antecedente CC Doc 2022",
             municipio_nombre="Amecameca", delegacion_clave="AMECAMECA", solicitante_nombre="Silvia Herrera Díaz",
             solicitante_tipo=TipoPersonaGeneral.FISICA, curp="HEDS800220MMCRRD03", tipo_persona_clave="fisica",
             modalidad_clave="reforestacion", superficie_ha=Decimal("6"), estado_clave="ejercicio_cerrado",
             fecha_doc_legal=date(2022, 1, 10)),
        # PSA 2025 con polígono (procede con mismo polígono; no procede con polígono distinto)
        dict(clave_prog="PSA", anio=2025, folio_unico="ANT-PSA-OK", nombre_predio="Antecedente PSA Monte Alto 2025",
             municipio_nombre="Valle de Bravo", delegacion_clave="VALLE_DE_BRAVO", solicitante_nombre="Ejido Monte Alto Antecedente",
             solicitante_tipo=TipoPersonaGeneral.NUCLEO_AGRARIO, curp="MONA750101HMCALT04", tipo_persona_clave="nucleo_agrario",
             modalidad_clave=None, superficie_ha=Decimal("50"), estado_clave="ejercicio_cerrado",
             fecha_doc_legal=date(2024, 4, 15), con_poligono=True),
        # RHF 2024 (procede misma sup y PTRFI; no procede sup distinta)
        dict(clave_prog="RHF", anio=2024, folio_unico="ANT-RHF-OK", nombre_predio="Antecedente RHF Barranca 2024",
             municipio_nombre="Amecameca", delegacion_clave="AMECAMECA", solicitante_nombre="Comunidad Cuauhtenco 2024",
             solicitante_tipo=TipoPersonaGeneral.NUCLEO_AGRARIO, curp="CUAC700808HMCCHT05", tipo_persona_clave="nucleo_agrario",
             modalidad_clave=None, superficie_ha=Decimal("8"), estado_clave="ejercicio_cerrado",
             fecha_doc_legal=date(2024, 3, 20)),
        # PS 2024 (procede) y PS 2022 (no procede > 3 años)
        dict(clave_prog="PS", anio=2024, folio_unico="ANT-PS-2024", nombre_predio="Antecedente PS Pinos 2024",
             municipio_nombre="Tlalmanalco", delegacion_clave="AMECAMECA", solicitante_nombre="Arturo Flores Méndez",
             solicitante_tipo=TipoPersonaGeneral.FISICA, curp="FOMA820711HMCLRM06", tipo_persona_clave="fisica",
             modalidad_clave=None, superficie_ha=Decimal("4"), estado_clave="ejercicio_cerrado",
             fecha_doc_legal=date(2024, 2, 10)),
        dict(clave_prog="PS", anio=2022, folio_unico="ANT-PS-2022", nombre_predio="Antecedente PS Viejo 2022",
             municipio_nombre="Tlalmanalco", delegacion_clave="AMECAMECA", solicitante_nombre="Beatriz Gómez Tapia",
             solicitante_tipo=TipoPersonaGeneral.FISICA, curp="GOTB790909MMCMZT07", tipo_persona_clave="fisica",
             modalidad_clave=None, superficie_ha=Decimal("3"), estado_clave="ejercicio_cerrado",
             fecha_doc_legal=date(2022, 2, 10)),
        # MFS 2025 ETF (mismo concepto inelegible 8.1.1.3 c)
        dict(clave_prog="MFS", anio=2025, folio_unico="ANT-MFS-2025", nombre_predio="Antecedente MFS Volcanes 2025",
             municipio_nombre="Amecameca", delegacion_clave="AMECAMECA", solicitante_nombre="Ejido Volcanes Antecedente",
             solicitante_tipo=TipoPersonaGeneral.NUCLEO_AGRARIO, curp="VOLA720505HMCVLC08", tipo_persona_clave="nucleo_agrario",
             modalidad_clave="etf_pmf_95_250", superficie_ha=Decimal("120"), estado_clave="ejercicio_cerrado",
             fecha_doc_legal=date(2025, 2, 10)),
        # PEG 2025 (ratificación procede con órgano vigente, no procede si cambió)
        dict(clave_prog="PEG", anio=2025, folio_unico="ANT-PEG-2025", nombre_predio="Antecedente PEG San Juan 2025",
             municipio_nombre="Amecameca", delegacion_clave="AMECAMECA", solicitante_nombre="Ejido San Juan Antecedente",
             solicitante_tipo=TipoPersonaGeneral.NUCLEO_AGRARIO, curp="SJUJ760606HMCSJN09", tipo_persona_clave="nucleo_agrario",
             modalidad_clave=None, superficie_ha=None, estado_clave="ejercicio_cerrado",
             fecha_doc_legal=date(2025, 3, 15)),
    ]
    for c in casos:
        _crear_antecedente(usuario=usuario, **c)
    return 0
