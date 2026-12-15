"""Cálculo automático de estadísticas consolidadas al cerrar un ejercicio (HU-8.2 / HU-6.3, Paso 06)."""
from decimal import Decimal

from django.db import transaction

from nucleo.models import Expediente
from nucleo.trazabilidad import con_usuario

from .models import ResultadoEjercicio


def _contar_sexo_y_prioritarios(expedientes):
    hombres = mujeres = nucleos = prioritarios = 0
    for exp in expedientes:
        if exp.tipo_persona.clave == "nucleo_agrario" or exp.solicitante.tipo == "nucleo_agrario":
            nucleos += 1
        datos = exp.datos_solicitud or {}
        sexo = (datos.get("f502_sexo") or datos.get("sexo") or "").strip().lower()
        if sexo in ("h", "hombre", "masculino"):
            hombres += 1
        elif sexo in ("m", "mujer", "femenino"):
            mujeres += 1
        else:
            curp = (exp.beneficiaria.curp or "").strip().upper()
            if len(curp) >= 11:
                if curp[10] == "H":
                    hombres += 1
                elif curp[10] == "M":
                    mujeres += 1
        grupos = datos.get("grupos_prioritarios")
        if isinstance(grupos, list):
            if any(g and g != "ninguno" for g in grupos):
                prioritarios += 1
        else:
            gp = (datos.get("grupo_prioritario") or "").strip().lower()
            if gp and gp != "ninguno":
                prioritarios += 1
    return hombres, mujeres, nucleos, prioritarios


def _superficie_apoyada(exp):
    from ejecucion import verificacion
    from nucleo import montos

    v = verificacion.vigente(exp)
    if v is not None and v.superficie_verificada_ha is not None:
        return v.superficie_verificada_ha
    try:
        return montos.monto_aprobado(exp).superficie_ha or Decimal("0")
    except Exception:     # sin monto calculable no suma superficie
        return Decimal("0")


def actualizar_resultado_ejercicio_al_cierre(ejercicio, usuario=None, total_cierre=None):
    """Borra cualquier dummy del ejercicio y escribe el ``ResultadoEjercicio`` real en la misma transacción."""
    from seguimiento import cierre as cierre_srv

    exps_todos = list(
        Expediente.objects.filter(ejercicio=ejercicio)
        .select_related("estado", "tipo_persona", "solicitante", "persona_beneficiaria", "predio__municipio")
    )
    from seguimiento import analisis

    beneficiarias = [e for e in exps_todos if hasattr(e, "contrato") and getattr(e.contrato, "firmado_en", None)]
    no_factibles = sum(1 for e in exps_todos if e.estado.clave == "no_factible")
    lista_espera = sum(1 for e in exps_todos if e.estado.clave == "lista_espera")
    municipios = len({e.predio.municipio_id for e in beneficiarias if e.predio_id})
    # W-70 B2: personas, no folios (CURP o RFC; un folio sin identidad cuenta solo), y los incumplimientos documentados
    # aunque después se regularicen, en lugar del estado final, que puede ocultar una cancelación o un reintegro.
    indicadores = analisis.calcular(ejercicio)
    solicitantes = indicadores["demanda"]["solicitantes"] + indicadores["demanda"]["sin_resolver"]
    personas_beneficiarias = indicadores["demanda"]["beneficiarias"]
    incumplidas = indicadores["resultados"]["incumplimientos"]

    hombres, mujeres, nucleos, prioritarios = _contar_sexo_y_prioritarios(beneficiarias)
    # Superficie apoyada: la verificada en campo o, si aún no hay verificación, la autorizada; nunca la solicitada.
    sup_total = sum((_superficie_apoyada(e) for e in beneficiarias), Decimal("0"))

    if total_cierre is not None:
        monto_pagado = total_cierre.get("pagado", Decimal("0"))
        reintegros = total_cierre.get("reintegrado", Decimal("0"))
    else:
        monto_pagado = sum((cierre_srv.pagado(e) for e in beneficiarias), Decimal("0"))
        reintegros = sum((cierre_srv.reintegrado(e) for e in beneficiarias), Decimal("0"))

    with con_usuario(usuario), transaction.atomic():
        ResultadoEjercicio.objects.filter(
            programa=ejercicio.programa, anio=ejercicio.anio, es_demostracion=True,
        ).delete()
        res, _ = ResultadoEjercicio.objects.update_or_create(
            programa=ejercicio.programa,
            anio=ejercicio.anio,
            es_demostracion=False,
            defaults={
                "nombre_historico": ejercicio.programa.nombre,
                "fuente": f"Cierre oficial del ejercicio {ejercicio.anio} en el Sistema de programas de PROBOSQUE",
                "personas_solicitantes": solicitantes,
                "personas_beneficiarias": personas_beneficiarias,
                "hombres": hombres,
                "mujeres": mujeres,
                "nucleos_agrarios": nucleos,
                "grupos_prioritarios": prioritarios,
                "superficie_apoyada_ha": sup_total.quantize(Decimal("0.01")),
                "monto_ejercido": Decimal(str(monto_pagado)).quantize(Decimal("0.01")),
                "municipios_atendidos": municipios,
                "solicitudes_no_factibles": no_factibles,
                "lista_espera": lista_espera,
                "incumplidas": incumplidas,
                "reintegros_monto": Decimal(str(reintegros)).quantize(Decimal("0.01")),
                "notas": ("Estadísticas calculadas automáticamente al ejecutar el cierre del ejercicio. Personas distintas por CURP o "
                          "RFC; superficie verificada o, sin verificación, autorizada."),
            },
        )
    return res
