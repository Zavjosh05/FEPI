"""Carga idempotente de las convocatorias 2026 de los seis programas (HU-8.3 / HU-8.1)."""
from datetime import date
from decimal import Decimal
import json

from django.conf import settings

from nucleo.models import Ejercicio, Programa

from . import servicios
from .models import BloqueConvocatoria, Convocatoria, DocumentoConvocatoria, ProgramaHistorico, ResultadoEjercicio


def cargar_convocatorias_demo():
    """Carga nombres históricos y las 6 convocatorias 2026 desde ``datos/convocatorias_2026.json``.

    Devuelve 0 para no alterar el conteo de solicitudes de ``cargar_demo``.
    """
    ruta = settings.DATOS_DIR / "convocatorias_2026.json"
    if not ruta.exists():
        return 0
    with open(ruta, encoding="utf-8") as f:
        data = json.load(f)

    prefijo = data.get("prefijo_oficial", "")
    contacto_general = data.get("contacto_general", "")

    for nh in data.get("nombres_historicos", []):
        prog = Programa.objects.filter(clave=nh["programa"]).first()
        if prog is None:
            continue
        ProgramaHistorico.objects.get_or_create(
            programa=prog,
            nombre=nh["nombre"],
            defaults={"anios": nh.get("anios", ""), "nota": nh.get("nota", "")},
        )

    for item in data.get("convocatorias", []):
        prog = Programa.objects.filter(clave=item["programa"]).first()
        if prog is None:
            continue
        anio = int(item.get("anio", 2026))
        ej = Ejercicio.objects.filter(programa=prog, anio=anio).first()
        try:
            pre = servicios.prellenar_desde_reglas(prog, anio)
        except Exception:
            pre = {}

        conv, creada = Convocatoria.objects.get_or_create(
            programa=prog,
            anio=anio,
            defaults={
                "ejercicio": ej,
                "titulo": item.get("titulo") or pre.get("titulo") or f"Convocatoria {anio} · {prog.nombre}",
                "estado": item.get("estado", "publicada"),
                "abre_recepcion": bool(item.get("abre_recepcion", True)),
                "fecha_publicacion": date.fromisoformat(item["fecha_publicacion"]) if item.get("fecha_publicacion") else pre.get("fecha_publicacion"),
                "apertura_recepcion": date.fromisoformat(item["apertura_recepcion"]) if item.get("apertura_recepcion") else pre.get("apertura_recepcion"),
                "cierre_recepcion": date.fromisoformat(item["cierre_recepcion"]) if item.get("cierre_recepcion") else pre.get("cierre_recepcion"),
                "fechas_demostracion": bool(item.get("fechas_demostracion", False)),
                "resumen": pre.get("resumen", prog.descripcion),
                "quien_puede": pre.get("quien_puede", ""),
                "quien_no_puede": pre.get("quien_no_puede", ""),
                "que_apoya": pre.get("que_apoya", ""),
                "superficie_texto": pre.get("superficie_texto", ""),
                "obligaciones": pre.get("obligaciones", ""),
                "donde_entrega": item.get("donde_entrega", ""),
                "contacto": item.get("contacto") or contacto_general,
            },
        )
        if not creada and ej and conv.ejercicio_id is None:
            conv.ejercicio = ej
            conv.save(update_fields=["ejercicio"])

        if not conv.documentos.exists():
            for d in item.get("documentos", []):
                es_local = bool(d.get("ruta_local"))
                url = "" if es_local else (d.get("url") or (prefijo + d["ruta"] if d.get("ruta") else ""))
                DocumentoConvocatoria.objects.create(
                    convocatoria=conv,
                    tipo=d["tipo"],
                    titulo=d["titulo"],
                    url_oficial=url,
                    formato_archivo=d.get("formato", ""),
                    tamano_texto=d.get("tamano", ""),
                    orden=d.get("orden", 0),
                )
        else:
            # A-11: migrar formatos oficiales en instalaciones previas de DOCX externo a PDF local.
            for d in item.get("documentos", []):
                if not d.get("ruta_local"):
                    continue
                doc_ex = conv.documentos.filter(titulo=d["titulo"]).first()
                if doc_ex and (doc_ex.url_oficial.lower().endswith(".docx") or doc_ex.formato_archivo.upper() == "DOCX"):
                    doc_ex.url_oficial = ""
                    doc_ex.formato_archivo = d.get("formato", "PDF")
                    doc_ex.tamano_texto = d.get("tamano", "")
                    doc_ex.save(update_fields=["url_oficial", "formato_archivo", "tamano_texto"])
        if not conv.bloques.exists():
            for idx, faq in enumerate(item.get("faqs", []), start=1):
                BloqueConvocatoria.objects.create(
                    convocatoria=conv,
                    titulo=faq["titulo"],
                    contenido_md=faq["contenido_md"],
                    es_faq=True,
                    orden=idx,
                )

    cargar_historico_y_dummy()
    return 0


def cargar_historico_y_dummy():
    """Carga el histórico agregado 2016-2025 y el dummy de cierre 2026 (solo si 2026 no está cerrado aún)."""
    ruta = settings.DATOS_DIR / "historico_programas.json"
    if not ruta.exists():
        return
    with open(ruta, encoding="utf-8") as f:
        data = json.load(f)

    for item in data.get("historico", []):
        prog = Programa.objects.filter(clave=item["programa"]).first()
        if prog is None:
            continue
        anio = int(item["anio"])
        ResultadoEjercicio.objects.get_or_create(
            programa=prog,
            anio=anio,
            es_demostracion=False,
            defaults={
                "nombre_historico": item.get("nombre_historico", prog.nombre),
                "fuente": item.get("fuente", ""),
                "url_fuente": item.get("url_fuente", ""),
                "personas_beneficiarias": item.get("personas_beneficiarias"),
                "superficie_apoyada_ha": Decimal(str(item["superficie_apoyada_ha"])) if item.get("superficie_apoyada_ha") is not None else None,
                "monto_ejercido": Decimal(str(item["monto_ejercido"])) if item.get("monto_ejercido") is not None else None,
                "notas": item.get("notas", ""),
            },
        )

    for item in data.get("dummy_2026", []):
        prog = Programa.objects.filter(clave=item["programa"]).first()
        if prog is None:
            continue
        if ResultadoEjercicio.objects.filter(programa=prog, anio=2026, es_demostracion=False).exists():
            continue
        ResultadoEjercicio.objects.get_or_create(
            programa=prog,
            anio=2026,
            es_demostracion=True,
            defaults={
                "nombre_historico": prog.nombre,
                "fuente": "Datos de muestra: se reemplazan al cerrar el ejercicio 2026",
                "personas_solicitantes": item.get("personas_solicitantes"),
                "personas_beneficiarias": item.get("personas_beneficiarias"),
                "hombres": item.get("hombres"),
                "mujeres": item.get("mujeres"),
                "nucleos_agrarios": item.get("nucleos_agrarios"),
                "grupos_prioritarios": item.get("grupos_prioritarios"),
                "superficie_apoyada_ha": Decimal(str(item["superficie_apoyada_ha"])) if item.get("superficie_apoyada_ha") is not None else None,
                "monto_ejercido": Decimal(str(item["monto_ejercido"])) if item.get("monto_ejercido") is not None else None,
                "municipios_atendidos": item.get("municipios_atendidos"),
                "solicitudes_no_factibles": item.get("solicitudes_no_factibles"),
                "lista_espera": item.get("lista_espera"),
                "incumplidas": item.get("incumplidas"),
                "notas": "Datos de muestra para demostración; se eliminan automáticamente al cerrar el ejercicio 2026.",
            },
        )
