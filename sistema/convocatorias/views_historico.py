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
    filas = []
    max_benef = max((r.personas_beneficiarias or 0 for r in resultados), default=1) or 1
    for r in resultados:
        pct_barra = int(round(100 * (r.personas_beneficiarias or 0) / max_benef)) if r.personas_beneficiarias else 0
        filas.append({
            "resultado": r,
            "documentos": convs.get((r.programa_id, r.anio), []),
            "pct_barra": pct_barra,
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
