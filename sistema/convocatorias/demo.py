"""Carga idempotente de las convocatorias 2026 de los seis programas (HU-8.3 / HU-8.1)."""
from datetime import date
import json

from django.conf import settings

from nucleo.models import Ejercicio, Programa

from . import servicios
from .models import BloqueConvocatoria, Convocatoria, DocumentoConvocatoria, ProgramaHistorico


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
                url = d.get("url") or (prefijo + d["ruta"] if d.get("ruta") else "")
                DocumentoConvocatoria.objects.create(
                    convocatoria=conv,
                    tipo=d["tipo"],
                    titulo=d["titulo"],
                    url_oficial=url,
                    formato_archivo=d.get("formato", ""),
                    tamano_texto=d.get("tamano", ""),
                    orden=d.get("orden", 0),
                )
        if not conv.bloques.exists():
            for idx, faq in enumerate(item.get("faqs", []), start=1):
                BloqueConvocatoria.objects.create(
                    convocatoria=conv,
                    titulo=faq["titulo"],
                    contenido_md=faq["contenido_md"],
                    es_faq=True,
                    orden=idx,
                )
    return 0
