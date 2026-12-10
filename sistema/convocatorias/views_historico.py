"""Página pública /historico/: histórico de programas, resultados y estadísticas (HU-8.2, Paso 06)."""
from django.shortcuts import render

from nucleo.models import Programa

from . import demo as conv_demo
from .models import Convocatoria, ResultadoEjercicio


def historico_publico(request):
    if not ResultadoEjercicio.objects.exists():
        conv_demo.cargar_convocatorias_demo()

    clave_prog = request.GET.get("programa", "").strip().upper()
    anio_raw = request.GET.get("anio", "").strip()

    qs = ResultadoEjercicio.objects.select_related("programa").order_by("-anio", "programa__clave")
    if clave_prog:
        qs = qs.filter(programa__clave=clave_prog)
    if anio_raw.isdigit():
        qs = qs.filter(anio=int(anio_raw))

    resultados = list(qs)
    hay_dummy = any(r.es_demostracion for r in resultados)

    # Enlazar documentos de la convocatoria del mismo programa y año cuando existan
    convs = {
        (c.programa_id, c.anio): list(c.documentos.all())
        for c in Convocatoria.objects.prefetch_related("documentos").all()
    }
    import json
    from django.conf import settings

    usa_superficie_por_prog = {}
    ruta_fmt = settings.DATOS_DIR / "formularios_programas.json"
    if ruta_fmt.exists():
        with open(ruta_fmt, encoding="utf-8") as f:
            progs_cfg = (json.load(f) or {}).get("programas") or {}
        for cl, cfg in progs_cfg.items():
            if "usa_superficie" in cfg:
                usa_superficie_por_prog[cl] = bool(cfg["usa_superficie"])

    filas = []
    for r in resultados:
        pct_aprobadas = None
        texto_aprobadas = ""
        if r.personas_solicitantes and r.personas_beneficiarias is not None:
            pct_aprobadas = min(100, int(round(100 * r.personas_beneficiarias / r.personas_solicitantes)))
            texto_aprobadas = f"{r.personas_beneficiarias} de {r.personas_solicitantes} ({pct_aprobadas} %)"
        usa_superficie = usa_superficie_por_prog.get(r.programa.clave, r.programa.usa_poligono)
        filas.append({
            "resultado": r,
            "documentos": convs.get((r.programa_id, r.anio), []),
            "pct_aprobadas": pct_aprobadas,
            "texto_aprobadas": texto_aprobadas,
            "usa_superficie": usa_superficie,
        })

    anios_disponibles = list(
        ResultadoEjercicio.objects.values_list("anio", flat=True).distinct().order_by("-anio")
    )
    return render(request, "convocatorias/publicas/historico.html", {
        "filas": filas,
        "hay_dummy": hay_dummy,
        "programas": Programa.objects.order_by("clave"),
        "anios": anios_disponibles,
        "filtros": {"programa": clave_prog, "anio": anio_raw},
    })
