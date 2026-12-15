"""W-70 B2 y B3 · Cifras del cierre y vista interna de análisis por ejercicio, programa y fecha de corte.

Lo que se cuenta sale del historial, no del estado actual: una aprobación sigue contando aunque el expediente se cancele
después, y un incumplimiento documentado sigue contando aunque se regularice. Cada definición está escrita en ``DEFINICIONES``
y viaja con el CSV. Lo que no tiene medida se muestra como «Sin dato» y una tasa sin denominador como «No aplica».

Definiciones por validar con PROBOSQUE (W-70, B2): éxito por programa, unidad de la persona beneficiaria y fecha exigible
de un adeudo. Mientras tanto:

- **Solicitante único**: misma CURP (personas físicas) o mismo RFC (organizaciones); sin ninguna de las dos, cada folio es
  una identidad «sin resolver». En PEG cuenta la persona Guardabosque.
- **Aprobado**: resolución de beneficiaria en un acta de aprobación celebrada, o contrato firmado (entró por reasignación).
- **Incumplimiento documentado**: requerimiento de devolución o verificación con incumplimiento no aprobada por el Comité.
  Una negativa o un desistimiento por sí solos no lo son.
- **Adeudo**: requerimiento emitido y no depositado al corte; se exige el depósito total del requerimiento.
"""
import csv
import io
from collections import Counter, defaultdict
from datetime import datetime, time
from decimal import Decimal

from django.utils import timezone

from dictamen.models import EstadoSesion, ResolucionSesion, ResultadoListado, SesionComite, TipoSesion
from ejecucion.models import Verificacion
from nucleo import montos
from nucleo.models import Expediente

from . import cierre
from .models import CierreExpediente, EstadoRequerimiento, Requerimiento

CERO = Decimal("0")
SIN_DATO = "Sin dato"
NO_APLICA = "No aplica"
RECHAZADOS = ("no_factible", "desechada")

DEFINICIONES = {
    "recibidos": "Folios registrados en la ventanilla hasta el corte.",
    "solicitantes": "Personas u organizaciones distintas por CURP o RFC (en PEG, la persona Guardabosque).",
    "sin_resolver": "Folios sin CURP ni RFC: no se pueden unir con otros de la misma persona.",
    "aprobados": "Resolución de beneficiaria en un acta de aprobación celebrada, o contrato firmado.",
    "espera_historica": "Folios que algún acta celebrada dejó en lista de espera.",
    "espera_activa": "Folios que siguen en lista de espera al consultar.",
    "firmados": "Contratos firmados hasta el corte.",
    "pagados": "Folios con al menos una ministración pagada.",
    "incumplimientos": "Requerimiento de devolución o verificación con incumplimiento no aprobada por el Comité.",
    "saldo_exigible": "Suma de requerimientos emitidos sin depósito comprobado al corte (se exige el depósito total).",
    "tasa_aprobacion": "Aprobados entre folios recibidos.",
    "tasa_formalizacion": "Contratos firmados entre aprobados.",
    "tasa_cumplimiento": "Cerrados con resultados entre contratos evaluables (cerrados o con verificación).",
}


def fin_del_dia(fecha):
    """Último instante del día de corte en la hora del centro de México."""
    return timezone.make_aware(datetime.combine(fecha, time.max), timezone.get_default_timezone())


def identidad(exp):
    """Clave de la persona: CURP, RFC o ``None`` si no se puede resolver."""
    p = exp.beneficiaria if exp.ejercicio.programa.clave == "PEG" else exp.solicitante
    curp, rfc = (p.curp or "").strip().upper(), (p.rfc or "").strip().upper()
    if len(curp) == 18:
        return f"CURP:{curp}"
    if rfc:
        return f"RFC:{rfc}"
    return None


def sexo(exp):
    curp = (exp.beneficiaria.curp or "").strip().upper()
    return {"H": "Hombre", "M": "Mujer"}.get(curp[10:11], SIN_DATO) if len(curp) == 18 else "No aplica (organización)"


def tasa(numerador, denominador):
    if not denominador:
        return {"numerador": numerador, "denominador": denominador, "texto": NO_APLICA, "valor": None}
    valor = Decimal(numerador) * 100 / Decimal(denominador)
    return {"numerador": numerador, "denominador": denominador, "valor": valor,
            "texto": f"{numerador}/{denominador} · {valor.quantize(Decimal('0.1'))} %"}


def _suma(valores):
    lista = [v for v in valores if v is not None]
    return sum(lista, CERO) if lista else None


def calcular(ejercicio, corte=None):
    """Indicadores del ejercicio al corte (fecha; por omisión, hoy). Devuelve un diccionario listo para la pantalla y el CSV."""
    corte = corte or timezone.localdate()
    limite = fin_del_dia(corte)
    exps = list(Expediente.objects.filter(ejercicio=ejercicio, fecha_recepcion__lte=limite)
                .select_related("ejercicio__programa", "estado", "tipo_persona", "solicitante", "persona_beneficiaria",
                                "predio__municipio", "delegacion", "modalidad", "contrato"))
    ids = [e.pk for e in exps]
    actas = ResolucionSesion.objects.filter(expediente_id__in=ids, sesion__tipo=TipoSesion.APROBACION,
                                            sesion__estado=EstadoSesion.CELEBRADA, sesion__fecha_hora__lte=limite)
    con_acta = set(actas.filter(resultado=ResultadoListado.BENEFICIARIA).values_list("expediente_id", flat=True))
    en_espera_acta = set(actas.filter(resultado=ResultadoListado.LISTA_ESPERA).values_list("expediente_id", flat=True))

    def firmado(e):
        c = getattr(e, "contrato", None) if hasattr(e, "contrato") else None   # sin contrato, hasattr da False
        return c is not None and c.firmado_en is not None and c.firmado_en <= limite

    firmados = {e.pk for e in exps if firmado(e)}
    aprobados = con_acta | firmados
    pagados = {e.pk for e in exps if e.pk in firmados and cierre.pagado(e) > 0}
    cierres = {c.expediente_id: c for c in CierreExpediente.objects.filter(expediente_id__in=ids, cerrado_en__lte=limite)}

    # Incumplimientos y adeudos al corte.
    reqs = list(Requerimiento.objects.filter(expediente_id__in=ids, preparado_en__lte=limite))
    verif_inc = set(Verificacion.objects.filter(expediente_id__in=ids, resultado="incumplimiento", registrada_en__lte=limite)
                    .exclude(datos__aprobada_por_comite=True).values_list("expediente_id", flat=True))
    incumplidos = {r.expediente_id for r in reqs if r.estado != EstadoRequerimiento.SIN_MONTO or r.monto_total} | verif_inc

    def situacion_req(r):
        if r.estado == EstadoRequerimiento.DEPOSITADO and r.comprobado_en and r.comprobado_en <= limite:
            return "depositado"
        if r.estado == EstadoRequerimiento.SIN_MONTO:
            return "sin_monto"
        if r.emitido_en and r.emitido_en <= limite:
            return "emitido"
        return "por_emitir"

    por_exp = {e.pk: e for e in exps}
    adeudo = {"por_emitir": 0, "emitido": 0, "depositado": 0, "sin_monto": 0}
    saldo, deudores, folios_deudores, por_emitir_monto = CERO, set(), set(), CERO
    for r in reqs:
        s = situacion_req(r)
        adeudo[s] += 1
        if s == "emitido" and r.monto_total > 0:
            saldo += r.monto_total
            folios_deudores.add(r.expediente_id)
            deudores.add(identidad(por_exp[r.expediente_id]) or f"folio:{r.expediente_id}")
        elif s == "por_emitir":
            por_emitir_monto += r.monto_total
    causas = Counter(r.motivo for r in reqs)
    for pk in verif_inc - {r.expediente_id for r in reqs}:
        causas["Verificación con incumplimiento"] += 1

    # Personas.
    identidades = [identidad(e) for e in exps]
    unicos = {i for i in identidades if i}
    beneficiarias = {identidad(e) or f"folio:{e.pk}" for e in exps if e.pk in firmados}
    por_tipo = Counter(e.tipo_persona.nombre for e in exps)

    # Etapas al consultar (la espera activa es el estado de hoy).
    situacion = Counter()
    for e in exps:
        clave = e.estado.clave
        if clave in RECHAZADOS:
            situacion["Rechazados"] += 1
        elif clave == "lista_espera":
            situacion["En lista de espera"] += 1
        elif e.pk in cierres:
            situacion["Cerrados"] += 1
        elif e.pk in firmados:
            situacion["Con contrato, abiertos"] += 1
        elif e.pk in aprobados:
            situacion["Aprobados sin firmar"] += 1
        else:
            situacion["En revisión o dictamen"] += 1

    # Recursos: lo aprobado, pagado y reintegrado de quienes firmaron (mismas reglas que los resultados finales).
    filas = [cierre.resultado_expediente(e) for e in exps if e.pk in firmados]
    recurso = cierre.dictamen_seguimiento.totales_recurso(ejercicio)
    sesion = (SesionComite.objects.filter(ejercicio=ejercicio, tipo=TipoSesion.APROBACION, estado=EstadoSesion.CELEBRADA,
                                          presupuesto__isnull=False).order_by("-fecha_hora").first())
    pagado = _suma(f["pagado"] for f in filas) or CERO
    reintegrado = _suma(f["reintegrado"] for f in filas) or CERO
    recursos = {
        "presupuesto": sesion.presupuesto if sesion else None,
        "aprobado": _suma(f["aprobado"] for f in filas) or CERO,
        "ajustado": _suma(f["ajustado"] for f in filas) or CERO,
        "pagado": pagado, "reintegrado": reintegrado,
        "liberado": recurso["liberado"], "reasignado": recurso["reasignado"],
    }
    recursos["disponible"] = (recursos["presupuesto"] - pagado + reintegrado) if recursos["presupuesto"] is not None else None

    # Superficie: solicitada (todos), autorizada (aprobados con monto) y verificada (verificación vigente).
    def autorizada(e):
        try:
            m = montos.monto_aprobado(e)
        except Exception:     # un folio sin monto calculable no detiene el análisis
            return None
        return getattr(m, "superficie_ha", None)

    superficie = {
        "solicitada": _suma(e.superficie_solicitada_ha for e in exps),
        "autorizada": _suma(autorizada(e) for e in exps if e.pk in aprobados),
        "verificada": _suma(f["verificado"]["superficie"] for f in filas),
    }

    evaluables = {pk for pk in firmados if pk in cierres or any(f["expediente"].pk == pk and f["verificado"]["resultado"]
                                                                  for f in filas)}
    con_resultados = {pk for pk, c in cierres.items() if c.tipo == "con_resultados" and pk not in incumplidos}

    desgloses = {}
    for nombre, clave in (("Delegación", lambda e: e.delegacion.nombre), ("Municipio", lambda e: e.predio.municipio.nombre),
                          ("Modalidad", lambda e: e.modalidad.nombre if e.modalidad else SIN_DATO),
                          ("Tipo de solicitante", lambda e: e.tipo_persona.nombre), ("Sexo", sexo)):
        grupos = defaultdict(lambda: {"recibidos": 0, "aprobados": 0, "firmados": 0})
        for e in exps:
            g = grupos[clave(e)]
            g["recibidos"] += 1
            g["aprobados"] += e.pk in aprobados
            g["firmados"] += e.pk in firmados
        desgloses[nombre] = sorted(grupos.items())

    nombres_cierre = cierre.datos_cierre()["cierre_expediente"]["tipos"]
    return {
        "ejercicio": ejercicio, "corte": corte,
        "demanda": {
            "recibidos": len(exps), "solicitantes": len(unicos), "sin_resolver": identidades.count(None),
            "altas": sum(1 for e in exps if not e.es_refrendo), "refrendos": sum(1 for e in exps if e.es_refrendo),
            "aprobados": len(aprobados), "espera_historica": len(en_espera_acta),
            "espera_activa": sum(1 for e in exps if e.estado.clave == "lista_espera"),
            "rechazados": sum(1 for e in exps if e.estado.clave in RECHAZADOS),
            "firmados": len(firmados), "pagados": len(pagados), "beneficiarias": len(beneficiarias),
            "por_tipo": sorted(por_tipo.items()), "situacion": sorted(situacion.items()),
        },
        "resultados": {
            "cierres": sorted((nombres_cierre.get(tipo, tipo), n) for tipo, n in Counter(c.tipo for c in cierres.values()).items()), "abiertos": len(firmados - set(cierres)),
            "incumplimientos": len(incumplidos), "causas": sorted(causas.items()),
        },
        "adeudos": {**adeudo, "saldo": saldo, "personas": len(deudores), "folios": len(folios_deudores),
                    "por_emitir_monto": por_emitir_monto},
        "recursos": recursos, "superficie": superficie,
        "tasas": {
            "aprobacion": tasa(len(aprobados), len(exps)),
            "formalizacion": tasa(len(firmados), len(aprobados)),
            "cumplimiento": tasa(len(con_resultados), len(evaluables)),
        },
        "desgloses": desgloses, "definiciones": DEFINICIONES,
    }


def _texto(valor):
    if valor is None:
        return SIN_DATO
    if isinstance(valor, Decimal):
        return f"{valor.quantize(Decimal('0.01'))}"
    return str(valor)


def csv_analisis(datos, filtros=""):
    """CSV con el corte, los filtros, cada indicador y su definición."""
    salida = io.StringIO()
    w = csv.writer(salida)
    ej = datos["ejercicio"]
    w.writerow(["Programa", ej.programa.clave, "Ejercicio", ej.anio, "Corte", datos["corte"].isoformat(), "Filtros", filtros])
    w.writerow(["Sección", "Indicador", "Valor", "Definición"])
    d = datos["demanda"]
    for clave in ("recibidos", "solicitantes", "sin_resolver", "altas", "refrendos", "aprobados", "rechazados",
                  "espera_historica", "espera_activa", "firmados", "pagados", "beneficiarias"):
        w.writerow(["Demanda", clave, d[clave], DEFINICIONES.get(clave, "")])
    r = datos["resultados"]
    for nombre, n in r["cierres"]:
        w.writerow(["Resultados", nombre, n, ""])
    w.writerow(["Resultados", "abiertos", r["abiertos"], "Contrato firmado sin cierre."])
    w.writerow(["Resultados", "incumplimientos", r["incumplimientos"], DEFINICIONES["incumplimientos"]])
    a = datos["adeudos"]
    for clave in ("por_emitir", "emitido", "depositado", "sin_monto", "personas", "folios", "saldo", "por_emitir_monto"):
        w.writerow(["Adeudos", clave, _texto(a[clave]), DEFINICIONES["saldo_exigible"] if clave == "saldo" else ""])
    for clave, valor in datos["recursos"].items():
        w.writerow(["Recursos", clave, _texto(valor), ""])
    for clave, valor in datos["superficie"].items():
        w.writerow(["Superficie (ha)", clave, _texto(valor), ""])
    for clave, t in datos["tasas"].items():
        w.writerow(["Tasas", clave, t["texto"], DEFINICIONES[f"tasa_{clave}"]])
    for nombre, grupos in datos["desgloses"].items():
        for grupo, cuentas in grupos:
            w.writerow([f"Desglose · {nombre}", grupo, f"{cuentas['recibidos']} recibidos · {cuentas['aprobados']} aprobados "
                                                       f"· {cuentas['firmados']} firmados", ""])
    return "﻿" + salida.getvalue()
