"""HU-2.1 · Dictamen técnico, análisis cartográfico, plazo de dictaminación y listado preliminar."""
import json
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from nucleo import dias_habiles, reglas
from nucleo.models import Evento, Expediente, TipoUnidad
from nucleo.trazabilidad import registra_usuario
from recepcion import formularios_dinamicos, geometria, servicios as recepcion_servicios
from recepcion.models import Poligono, ResultadoVisita

from . import documentos
from .comun import completar_si_ya_hay_dos, datos_dictamen, exigir_acceso, exigir_programa, exigir_unidad, resultado_combinado
from .models import DictamenTecnico, ResultadoTecnico

RESPUESTAS = {"si": "Cumple", "no": "No cumple", "na": "No aplica a esta solicitud"}
AYUDA_NO_APLICA = "Úselo solo si el criterio no corresponde al perfil de esta solicitud; anote la razón."
TIPOS_AUTOMATICOS = ("superficie", "visita_verificada", "incumplidas", "cumplio_anteriores", "sin_otro_apoyo",
                     "refrendo_concluyo", "grupo_prioritario")
# B-07: estados de un expediente que recibió (o recibe) el apoyo
ESTADOS_CON_APOYO = {
    "aprobada", "publicada", "notificada", "contrato_elaborado", "contrato_en_delegacion", "contratada", "en_ejecucion",
    "ministracion_solicitada", "comprobacion_enviada", "planta_entregada", "vale_entregado", "cheque_emitido",
    "cheque_enviado", "cheque_entregado", "remitida_fiduciaria", "reporte_entregado", "reportes_evaluados",
    "prorroga_solicitada", "pagada", "verificada", "recurso_liberado", "concluida", "ejercicio_cerrado",
}
NOTA_SIN_CAPA = "Sin capa geográfica en el sistema: se revisa y marca a mano."


# ----------------------------------------------------------------------------- lista de verificación y puntaje
CLAVES_CRITERIOS_PEG = [
    ("a)", "peg_criterio_indigena", 5),
    ("b)", "peg_criterio_sin_otro_apoyo", 5),
    ("c)", "peg_criterio_zona_critica", 5),
    ("d)", "peg_criterio_cosecha_agua", 5),
    ("e)", "peg_criterio_anp", 4),
    ("f)", "peg_criterio_bosque_agua", 5),
    ("g)", "peg_criterio_mujer", 5),
    ("h)", "peg_criterio_victima_genero", 5),
    ("i)", "peg_criterio_joven", 3),
]


@lru_cache(maxsize=1)
def cargar_aplicabilidad():
    """Carga sistema/datos/aplicabilidad_criterios.json (interpretación del sistema; no toca reglas/)."""
    ruta = Path(settings.BASE_DIR) / "datos" / "aplicabilidad_criterios.json"
    if not ruta.exists():
        return {"programas": {}}
    return json.loads(ruta.read_text(encoding="utf-8"))


def _coincide_modalidad(clave_mod, patrones):
    if not patrones:
        return True
    if not clave_mod:
        return False
    for p in patrones:
        if p.endswith("*"):
            if clave_mod.startswith(p[:-1]):
                return True
        elif clave_mod == p:
            return True
    return False


def _coincide_concepto_regla(concepto, clave_mod):
    """Evalúa el campo ``concepto`` de reglas/MFS.json contra la modalidad del expediente."""
    if not concepto or concepto == "todos" or not clave_mod:
        return True
    partes = [p.strip() for p in concepto.replace(",", " y ").split(" y ") if p.strip()]
    patrones = ["etf_*" if p == "etf" else p for p in partes]
    return _coincide_modalidad(clave_mod, patrones)


def _condiciones_perfil(expediente, analisis=None):
    conds = set(reglas.condiciones(expediente)) if expediente is not None else set()
    if expediente is not None:
        if expediente.es_refrendo:
            conds.add("refrendo")
        if expediente.con_representante_legal:
            conds.add("representante_legal")
        sup_ha = None
        if analisis and analisis.get("superficie_ha") is not None:
            sup_ha = Decimal(str(analisis["superficie_ha"]))
        elif expediente.superficie_solicitada_ha is not None:
            sup_ha = Decimal(str(expediente.superficie_solicitada_ha))
        if sup_ha is not None and sup_ha >= Decimal("100"):
            conds.add("superficie_100_ha")
    return conds


def _aplica_a_perfil(regla, concepto_regla, expediente, modalidad, conds_perfil):
    """Devuelve True si el criterio aplica al perfil del expediente/modalidad (Paso 24 · Punto 21)."""
    if expediente is None and modalidad is None:
        return True
    clave_mod = modalidad.clave if modalidad is not None else (
        expediente.modalidad.clave if (expediente and expediente.modalidad_id) else ""
    )
    if not _coincide_concepto_regla(concepto_regla, clave_mod):
        return False
    if not regla:
        return True
    if regla.get("modalidades") and not _coincide_modalidad(clave_mod, regla["modalidades"]):
        return False
    if expediente is not None and regla.get("tipos_persona"):
        tp_clave = expediente.tipo_persona.clave if expediente.tipo_persona_id else ""
        if tp_clave not in regla["tipos_persona"]:
            return False
    if expediente is not None and regla.get("condiciones"):
        if not set(regla["condiciones"]).issubset(conds_perfil):
            return False
    return True


def _filtro_misma_persona_o_predio(expediente):
    from django.db.models import Q

    q = Q(predio_id=expediente.predio_id)
    for persona in (expediente.solicitante, expediente.persona_beneficiaria):
        if persona is None:
            continue
        if (persona.curp or "").strip():
            q |= Q(solicitante__curp__iexact=persona.curp.strip()) | Q(persona_beneficiaria__curp__iexact=persona.curp.strip())
        if (getattr(persona, "rfc", "") or "").strip():
            q |= Q(solicitante__rfc__iexact=persona.rfc.strip()) | Q(persona_beneficiaria__rfc__iexact=persona.rfc.strip())
    return q


def _auto_cumplio_anteriores(expediente):
    """B-07 · Cumplimiento en ejercicios anteriores (misma CURP, RFC o predio, cualquier programa)."""
    from recepcion.antecedentes import ESTADOS_CONCLUIDOS, ESTADOS_INCUMPLIMIENTO

    previos = list(
        type(expediente).objects.filter(ejercicio__anio__lt=expediente.ejercicio.anio)
        .filter(_filtro_misma_persona_o_predio(expediente))
        .select_related("estado", "ejercicio__programa").order_by("-ejercicio__anio", "-pk").distinct()
    )
    apoyados = [e for e in previos if e.estado.clave in (ESTADOS_CON_APOYO | ESTADOS_INCUMPLIMIENTO)]
    if not apoyados:
        return "na", "Sin antecedentes: no hay apoyos de ejercicios anteriores con la misma CURP, RFC o predio."
    malos = [e for e in apoyados if e.estado.clave in ESTADOS_INCUMPLIMIENTO]
    if malos:
        return "no", "Incumplimiento en ejercicios anteriores: " + ", ".join(f"{e.folio} ({e.estado})" for e in malos) + "."
    abiertos = [e for e in apoyados if e.estado.clave not in ESTADOS_CONCLUIDOS]
    if abiertos:
        return "no", "Apoyos anteriores aún sin concluir: " + ", ".join(f"{e.folio} ({e.estado})" for e in abiertos) + "."
    return "si", "Concluyó sus apoyos anteriores: " + ", ".join(f"{e.folio} ({e.ejercicio.anio})" for e in apoyados) + "."


def _auto_sin_otro_apoyo(expediente):
    """B-07 · Sin otra solicitud aprobada o en ejecución en otro programa del mismo año."""
    otros = list(
        type(expediente).objects.filter(ejercicio__anio=expediente.ejercicio.anio, estado__clave__in=ESTADOS_CON_APOYO)
        .exclude(pk=expediente.pk).exclude(ejercicio__programa_id=expediente.ejercicio.programa_id)
        .filter(_filtro_misma_persona_o_predio(expediente)).select_related("ejercicio__programa").distinct()
    )
    if otros:
        return "no", "Tiene otro apoyo de PROBOSQUE en el ejercicio: " + ", ".join(
            f"{e.folio} ({e.ejercicio.programa.clave})" for e in otros) + "."
    return "si", f"Sin otro apoyo aprobado o en ejecución de PROBOSQUE en {expediente.ejercicio.anio} (misma persona o predio)."


def _auto_refrendo_concluyo(expediente):
    """B-07 · El expediente anterior del refrendo concluyó sus actividades."""
    from recepcion.antecedentes import ESTADOS_CONCLUIDOS

    anterior = (
        type(expediente).objects.filter(ejercicio__programa_id=expediente.ejercicio.programa_id,
                                        ejercicio__anio__lt=expediente.ejercicio.anio)
        .filter(_filtro_misma_persona_o_predio(expediente)).exclude(pk=expediente.pk)
        .select_related("estado", "ejercicio").order_by("-ejercicio__anio", "-pk").first()
    )
    if anterior is None:
        # Sin registro en el sistema (años anteriores a su uso): queda a mano; el refrendo ya se revisó al registrarlo
        return "manual", ("Sin expediente del ejercicio anterior en el sistema (misma persona o predio): revise el "
                          "cumplimiento con el antecedente que obra en PROBOSQUE y márquelo a mano.")
    if anterior.estado.clave in ESTADOS_CONCLUIDOS:
        return "si", f"El expediente anterior {anterior.folio} ({anterior.ejercicio.anio}) concluyó: «{anterior.estado}»."
    return "no", f"El expediente anterior {anterior.folio} ({anterior.ejercicio.anio}) no concluyó: está «{anterior.estado}»."


def _auto_grupo_prioritario(expediente, campo_registro=""):
    """B-07 · Grupos prioritarios marcados en el registro de la solicitud."""
    from recepcion import formularios_dinamicos

    datos = expediente.datos_solicitud or {}
    if campo_registro:
        extra = datos.get("programa_extra") or {}
        valor = extra.get(campo_registro, datos.get(campo_registro))
        if valor in (True, "1", "si", "on", "true"):
            return "si", "Marcado en el registro de la solicitud."
        return "no", "No se marcó en el registro de la solicitud."
    marcados = [g for g in (datos.get("grupos_prioritarios") or []) if g and g != "ninguno"]
    if not marcados:
        return "no", "En el registro no se marcó ningún grupo prioritario."
    nombres = {g["clave"]: g.get("nombre") or g.get("etiqueta") or g.get("texto") or g["clave"]
               for g in formularios_dinamicos.grupos_prioritarios_para(expediente.ejercicio)}
    return "si", "Grupo marcado en el registro: " + "; ".join(nombres.get(g, g) for g in marcados) + "."


def _visita_confirmaciones(expediente):
    """B-06 · Última visita realizada del expediente (fuente de las confirmaciones de campo)."""
    from recepcion.models import EstadoVisita, VisitaCampo

    return (VisitaCampo.objects.filter(expediente=expediente, estado=EstadoVisita.REALIZADA)
            .select_related("tecnico").order_by("-fecha_realizada", "-pk").first())


def texto_dato_medido(visita, dato):
    if visita is None or not dato:
        return ""
    if dato == "densidad_pct" and visita.densidad_pct is not None:
        return f"densidad o cobertura medida: {visita.densidad_pct.normalize():f} %"
    if dato == "edad_estimada_anios" and visita.edad_estimada_anios is not None:
        return f"edad estimada: {visita.edad_estimada_anios} años"
    if dato == "tipo_cobertura" and visita.tipo_cobertura:
        return f"cobertura observada: {visita.get_tipo_cobertura_display().lower()}"
    return ""


def resolver_confirmacion_campo(item, visita):
    """B-06 · «Cumple» si el técnico respondió «Sí» en la visita. Con «No», «No se pudo verificar» o sin respuesta el
    criterio queda manual (decisión del 10-dic): la Dirección lo responde con lo que se vio en campo."""
    if visita is None:
        return "manual", ("No se ha confirmado en una visita de campo (el técnico lo confirma al cerrar la visita en "
                          "/campo/): respóndalo usted.")
    fecha = visita.fecha_realizada.strftime("%d/%m/%Y") if visita.fecha_realizada else "sin fecha"
    quien = visita.tecnico.nombre if visita.tecnico_id else "el técnico"
    medido = texto_dato_medido(visita, item.get("dato"))
    medido = f" ({medido})" if medido else ""
    resp = (visita.confirmaciones or {}).get(item["clave"])
    if resp == "si":
        return "si", f"Confirmado en la visita del {fecha} por {quien}{medido}."
    if resp == "no":
        return "manual", f"El técnico respondió «No» en la visita del {fecha} ({quien}){medido}: respóndalo usted."
    if resp == "no_verificado":
        return "manual", f"No se pudo verificar en la visita del {fecha} ({quien}): respóndalo usted."
    return "manual", f"No se confirmó en la visita del {fecha} ({quien}): respóndalo usted."


def evaluar_criterio_automatico(tipo_auto, expediente, analisis, regla=None):
    """Evalúa un criterio automático con datos reales del expediente y devuelve ``(respuesta, evidencia)``."""
    regla = regla or {}
    if tipo_auto == "cumplio_anteriores":
        return _auto_cumplio_anteriores(expediente)
    if tipo_auto == "sin_otro_apoyo":
        return _auto_sin_otro_apoyo(expediente)
    if tipo_auto == "refrendo_concluyo":
        return _auto_refrendo_concluyo(expediente)
    if tipo_auto == "grupo_prioritario":
        return _auto_grupo_prioritario(expediente, regla.get("campo_registro", ""))
    if tipo_auto == "superficie":
        if not analisis.get("tiene_poligono"):
            return "no", "El expediente aún no tiene polígono vigente registrado."
        fallos = []
        if analisis.get("superficie_en_rango") is False:
            fallos.append(
                f"superficie ({analisis.get('superficie_ha', 0):.2f} ha) fuera del rango permitido"
            )
        if analisis.get("ubicacion_municipio") == "fuera":
            fallos.append(analisis.get("aviso_municipio") or "polígono fuera del municipio")
        fallos.extend(analisis.get("reglas_geometricas_errores") or [])
        if fallos:
            return "no", "Evaluación automática: " + "; ".join(fallos) + "."
        ev = (
            f"Polígono vigente de {analisis.get('superficie_ha', 0):.4f} ha dentro del rango y del municipio "
            f"{analisis.get('municipio', '')}"
        )
        if analisis.get("traslapes"):
            ev += f" (con {len(analisis['traslapes'])} traslape(s) detectado(s))"
        return "si", ev + "."
    if tipo_auto == "visita_verificada":
        if analisis.get("visita_verificada"):
            vi = analisis.get("visita_campo") or {}
            return (
                "si",
                f"Visita verificada por {vi.get('tecnico', 'técnico asignado')} "
                f"({vi.get('fecha_realizada', 'registrada')}).",
            )
        return "no", "No cuenta con visita técnica de campo verificada."
    if tipo_auto == "incumplidas":
        from . import juridico as srv_jur

        coinc = [c for c in srv_jur.cotejar(expediente) if c.get("bloqueante")]
        if coinc:
            det = "; ".join(f"{c['nombre']} ({c['coincide_por']}: {c['motivo']})" for c in coinc[:3])
            return "no", f"Coincidencia en catálogo de incumplidas/sanciones: {det}."
        return "si", "Sin coincidencias en el Listado de Personas Beneficiarias Incumplidas ni predios sancionados."
    return None, ""


def lista_verificacion(ejercicio, modalidad=None, expediente=None, analisis=None, resolver_campo=True):
    """Criterios del programa (de las reglas) filtrados dinámicamente según el perfil del expediente (Paso 24 · Punto 21).
    Sin expediente ni modalidad devuelve todos los criterios del programa; con perfil, filtra por modalidad,
    tipo de persona y condiciones, y resuelve automáticamente los criterios comprobables por el sistema."""
    datos = ejercicio.datos or {}
    items = []
    if modalidad is None and expediente is not None:
        modalidad = expediente.modalidad
    if expediente is not None and analisis is None:
        analisis = analisis_cartografico(expediente)
    conds = reglas.condiciones(expediente) if expediente is not None else ()
    conds_perfil = _condiciones_perfil(expediente, analisis)
    aplic_prog = cargar_aplicabilidad().get("programas", {}).get(ejercicio.programa.clave, {})

    visita_cache = []

    def _visita():
        if not visita_cache:
            visita_cache.append(_visita_confirmaciones(expediente))
        return visita_cache[0]

    def _enriquecer_auto(item, tipo_auto, regla=None):
        if (regla or {}).get("sin_capa"):
            item["sin_capa"] = True
            item["nota_sin_capa"] = NOTA_SIN_CAPA
        if not tipo_auto:
            return item
        item["automatico"] = True
        item["tipo_automatico"] = tipo_auto
        if expediente is not None and tipo_auto in TIPOS_AUTOMATICOS:
            resp_a, ev_a = evaluar_criterio_automatico(tipo_auto, expediente, analisis or {}, regla)
            if resp_a == "manual":
                item["nota_auto"] = ev_a
            if resp_a in ("si", "no", "na"):
                item["auto_resuelto"] = True
                item["auto_respuesta"] = resp_a
                item["auto_evidencia"] = ev_a
        return item

    sup = datos.get("superficie")
    if sup and sup.get("aplica") is not False:  # PEG no usa superficie (paga por persona)
        rango = reglas.rango_superficie(ejercicio, modalidad, condiciones=conds)
        item_sup = {
            "clave": "superficie",
            "grupo": "Superficie",
            "texto": rango["texto"]
                     + (f"; edad mínima {sup['edad_minima_anios']} años" if sup.get("edad_minima_anios") else ""),
            "numeral": rango["numeral"],
            "automatico": True,
        }
        items.append(_enriquecer_auto(item_sup, "superficie"))

    for i, c in enumerate(datos.get("criterios_elegibilidad_tecnica", []), 1):
        clave = f"elegibilidad-{i}"
        regla = aplic_prog.get(clave) or {}
        if not _aplica_a_perfil(regla, c.get("concepto"), expediente, modalidad, conds_perfil):
            continue
        # B-06: un criterio compuesto de las Reglas se parte en renglones («partir»); cada uno con su pregunta
        for parte in (regla.get("partir") or [None]):
            sub = {**regla, **(parte or {})}
            item = {
                "clave": clave + (parte.get("sufijo", "") if parte else ""),
                "grupo": "Criterios técnicos de elegibilidad",
                "texto": sub.get("pregunta") or c["texto"],
                "texto_reglas": c["texto"],
                "numeral": c.get("numeral", ""),
            }
            usa_visita = expediente is None or expediente.programa.usa_poligono
            if sub.get("confirmar_en_campo") and usa_visita:
                item.update(confirmar_en_campo=True, dato=sub.get("dato", ""), automatico=True,
                            tipo_automatico="confirmacion_campo")
                if expediente is not None and resolver_campo:
                    resp_c, ev_c = resolver_confirmacion_campo(item, _visita())
                    if resp_c == "si":
                        item.update(auto_resuelto=True, auto_respuesta=resp_c, auto_evidencia=ev_c)
                    else:
                        item["nota_auto"] = ev_c  # queda manual: la Dirección lo responde
                items.append(item)
            else:
                items.append(_enriquecer_auto(item, sub.get("automatico"), sub))

    for i, c in enumerate(datos.get("inelegibles", []), 1):
        clave = f"inelegible-{i}"
        regla = aplic_prog.get(clave) or {}
        if not _aplica_a_perfil(regla, c.get("concepto"), expediente, modalidad, conds_perfil):
            continue
        item = {
            "clave": clave,
            "grupo": "No está en los supuestos de inelegibilidad",
            "texto": c["texto"],
            "numeral": c.get("numeral", ""),
            "es_inelegible": True,
        }
        items.append(_enriquecer_auto(item, regla.get("automatico"), regla))

    for i, c in enumerate(datos.get("criterios_seleccion", []), 1):
        puntaje = c.get("puntaje")
        opciones = c.get("opciones") or []
        es_resumen = (puntaje is not None and not opciones and "máximo total" in (c.get("texto") or "").lower())
        if es_resumen:
            continue
        clave = f"priorizacion-{i}"
        regla = aplic_prog.get(clave) or {}
        if not _aplica_a_perfil(regla, c.get("concepto"), expediente, modalidad, conds_perfil):
            continue
        clas = _clasificacion_seleccion(regla, puntaje, opciones)
        max_num = None
        if isinstance(puntaje, dict):
            vals_d = [int(v) for v in puntaje.values() if v is not None]
            max_num = max(vals_d) if vals_d else None
        elif puntaje is not None:
            max_num = int(puntaje)
        item_sel = {
            "clave": clave,
            "grupo": "Criterios de priorización (para el orden del Comité)",
            "texto": c["texto"],
            "numeral": c.get("numeral", ""),
            "informativo": True,
            "puntaje": puntaje,
            "puntaje_maximo": max_num,
            "opciones": opciones,
            "clasificacion": clas,
        }
        if clas == "puntaje":
            item_sel["marcador_puntaje"] = marcador_puntaje_criterio(item_sel)
        if regla.get("automatico") in TIPOS_AUTOMATICOS or regla.get("sin_capa"):
            # B-07: preferencias que resuelve la base (no se capturan) y las que no tienen capa geográfica
            _enriquecer_auto(item_sel, regla.get("automatico") if regla.get("automatico") in TIPOS_AUTOMATICOS else None, regla)
        items.append(item_sel)
    return items


def pide_superficie(expediente, analisis=None):
    """B-08 · La superficie factible solo se pide si el programa usa superficie y el expediente tiene polígono."""
    datos_sup = (expediente.ejercicio.datos or {}).get("superficie") or {}
    if not expediente.programa.usa_poligono or datos_sup.get("aplica") is False:
        return False
    analisis = analisis if analisis is not None else analisis_cartografico(expediente)
    return bool(analisis.get("tiene_poligono"))


def criterios_confirmar_en_campo(expediente):
    """B-06 · Criterios del expediente que el técnico confirma en la visita (sección 3 de /campo/)."""
    if not expediente.programa.usa_poligono:
        return []
    return [i for i in lista_verificacion(expediente.ejercicio, expediente.modalidad, expediente=expediente,
                                          analisis={}, resolver_campo=False)
            if i.get("confirmar_en_campo")]


def _formatear_lista_es(valores):
    vals = [str(v) for v in valores]
    if not vals:
        return ""
    if len(vals) == 1:
        return vals[0]
    return ", ".join(vals[:-1]) + " o " + vals[-1]


def marcador_puntaje_criterio(item):
    """Genera el texto placeholder con los valores de puntaje esperados por las ROP (Paso 25 · DEC-5)."""
    opciones = item.get("opciones") or []
    puntaje = item.get("puntaje")
    puntos_opc = sorted({int(o["puntos"]) for o in opciones if o.get("puntos") is not None})
    if puntos_opc:
        lista = sorted(set(puntos_opc) | {0})
        return f"{_formatear_lista_es(lista)} puntos"
    if isinstance(puntaje, dict):
        vals = sorted({int(v) for v in puntaje.values() if v is not None})
        if vals:
            return f"{_formatear_lista_es(vals)} puntos"
    if puntaje is not None:
        max_int = int(puntaje)
        return f"0 o {max_int} puntos"
    return "Puntos"


def _clasificacion_seleccion(regla, puntaje, opciones):
    clas = (regla or {}).get("clasificacion")
    if clas in ("puntaje", "preferencia", "informativo"):
        return clas
    if puntaje is not None or opciones:
        return "puntaje"
    return "informativo"


def separar_lista_verificacion(items):
    """Separa los criterios capturables (elegibilidad, inelegibilidad, puntaje y preferencia) de los criterios
    puramente informativos que pasan al desplegable «Consulta» (Paso 25 · DEC-5)."""
    captura = []
    consulta = []
    for it in items:
        if it.get("clasificacion") == "informativo":
            consulta.append(it)
        else:
            captura.append(it)
    return captura, consulta


def validar_puntos_criterio(item, valor):
    """Valida el puntaje capturado para un criterio de selección (N-01 / PSAHEM 8.1.2).

    - Si el criterio tiene ``opciones`` con puntajes fijos, solo admite uno de esos valores (o 0).
    - Si solo declara ``puntaje`` máximo, solo admite enteros en ``[0, puntaje]``.
    - Rechaza valores no enteros, negativos o mayores al máximo con ``ValidationError``.
    """
    if valor is None or str(valor).strip() == "":
        return None
    texto_val = str(valor).strip()
    try:
        puntos = int(texto_val)
    except (ValueError, TypeError):
        raise ValidationError(
            f"El puntaje capturado en «{item.get('clave', 'criterio')}» ({texto_val}) debe ser un número entero."
        )
    maximo = item.get("puntaje")
    opciones = item.get("opciones") or []
    puntos_opciones = sorted({int(o["puntos"]) for o in opciones if o.get("puntos") is not None})
    if puntos_opciones:
        permitidos = set(puntos_opciones) | {0}
        if puntos not in permitidos:
            lista = ", ".join(str(x) for x in sorted(permitidos))
            raise ValidationError(
                f"El puntaje capturado en «{item.get('texto', item.get('clave'))[:80]}» ({puntos}) no es válido; "
                f"solo se permiten los valores de la tabla de las ROP: {lista}."
            )
    elif isinstance(maximo, dict):
        permitidos = {int(v) for v in maximo.values() if v is not None}
        if permitidos and puntos not in permitidos:
            lista = ", ".join(str(x) for x in sorted(permitidos))
            raise ValidationError(
                f"El puntaje capturado en «{item.get('texto', item.get('clave'))[:80]}» ({puntos}) no es válido; "
                f"solo se permiten los valores de la tabla de las ROP: {lista}."
            )
    elif maximo is not None:
        max_int = int(maximo)
        if puntos < 0 or puntos > max_int:
            raise ValidationError(
                f"El puntaje capturado en «{item.get('texto', item.get('clave'))[:80]}» ({puntos}) "
                f"debe estar entre 0 y {max_int} puntos (ROP 8.1.2)."
            )
    elif puntos < 0:
        raise ValidationError(
            f"El puntaje capturado en «{item.get('clave', 'criterio')}» ({puntos}) no puede ser negativo."
        )
    return puntos


def calcular_puntaje(expediente, verificacion_items=None):
    """Calcula el puntaje de selección de PSAHEM (8.1.2, 1-12) y PEG (8.1.2 a-i) para el orden del Comité (A-05)."""
    clave = expediente.programa.clave
    if clave not in set(datos_dictamen().get("priorizacion", {}).get("puntaje_programas", ["PSA", "PEG"])):
        return None
    detalle = []
    total = 0
    if clave == "PEG":
        from recepcion import formularios_dinamicos
        datos_sol = expediente.datos_solicitud or {}
        prog_extra = datos_sol.get("programa_extra") or {}
        f502 = datos_sol.get("fo_pb_502") or {}
        ben_curp = expediente.persona_beneficiaria.curp if expediente.persona_beneficiaria else ""
        auto = formularios_dinamicos.calcular_criterios_automaticos_peg(
            curp=ben_curp,
            fecha_nacimiento=f502.get("fecha_nacimiento"),
            sexo=f502.get("sexo"),
            fecha_referencia=timezone.localtime(expediente.fecha_recepcion).date(),
        )
        verif_por_idx = {i["clave"]: i for i in (verificacion_items or [])}
        criterios_regla = [
            c for c in (expediente.ejercicio.datos or {}).get("criterios_seleccion", [])
            if c.get("puntaje") is not None
        ]
        for idx, (inciso, campo_extra, pts_default) in enumerate(CLAVES_CRITERIOS_PEG, 1):
            pts_regla = criterios_regla[idx - 1].get("puntaje", pts_default) if idx <= len(criterios_regla) else pts_default
            if campo_extra in ("peg_criterio_mujer", "peg_criterio_joven"):
                cumple = bool(auto.get(campo_extra))
                origen = "automático (CURP/datos)"
            else:
                v_item = verif_por_idx.get(f"priorizacion-{idx}")
                if v_item and v_item.get("respuesta") in ("si", "no"):
                    cumple = v_item["respuesta"] == "si"
                    origen = "revisión técnica"
                else:
                    cumple = bool(prog_extra.get(campo_extra))
                    origen = "solicitud"
            ganados = int(pts_regla) if cumple else 0
            total += ganados
            detalle.append({"criterio": f"8.1.2 {inciso}", "cumple": cumple, "puntos": ganados, "maximo": int(pts_regla), "origen": origen})
        return {"total": total, "detalle": detalle}

    if clave == "PSA":
        conds = reglas.condiciones(expediente)
        es_fsc = "certificacion_FSC" in conds
        verif_lista = list(verificacion_items or [])
        if not verif_lista:
            verif_lista = lista_verificacion(expediente.ejercicio, expediente.modalidad, expediente=expediente)
        for item in verif_lista:
            if not item.get("clave", "").startswith("priorizacion-") or not item.get("puntaje"):
                continue
            opciones = item.get("opciones") or []
            pts_elegido = item.get("puntos_obtenidos")
            if pts_elegido is not None and str(pts_elegido).strip() != "":
                ganados = validar_puntos_criterio(item, pts_elegido)
                origen = "dictamen técnico"
            elif "certificado" in (item.get("texto") or "").lower() and "criterio 14" in (item.get("texto") or "").lower():
                ganados = 14 if es_fsc else 5
                origen = "automático (FSC)"
            elif item.get("respuesta") == "si":
                ganados = int(item["puntaje"])
                origen = "dictamen técnico"
            elif item.get("respuesta") == "no" and opciones:
                ganados = min(int(o.get("puntos", 0)) for o in opciones)
                origen = "dictamen técnico"
            else:
                ganados = 0
                origen = "sin calificar"
            total += ganados
            detalle.append({
                "criterio": item.get("texto", item["clave"])[:80],
                "puntos": ganados,
                "maximo": int(item["puntaje"]),
                "origen": origen,
            })
        return {"total": total, "detalle": detalle}

    if clave == "MFS":
        verif_lista = list(verificacion_items or [])
        if not verif_lista:
            verif_lista = lista_verificacion(expediente.ejercicio, expediente.modalidad, expediente=expediente)
        for item in verif_lista:
            if not item.get("clave", "").startswith("priorizacion-"):
                continue
            puntaje = item.get("puntaje")
            if not isinstance(puntaje, dict):
                continue
            max_pts = max(int(v) for v in puntaje.values() if v is not None)
            pts_elegido = item.get("puntos_obtenidos")
            if pts_elegido is not None and str(pts_elegido).strip() != "":
                ganados = validar_puntos_criterio(item, pts_elegido)
                origen = "dictamen técnico"
            elif item.get("respuesta") == "si":
                ganados = int(puntaje.get("si", max_pts))
                origen = "dictamen técnico"
            elif item.get("respuesta") == "no":
                ganados = int(puntaje.get("no", 0))
                origen = "dictamen técnico"
            else:
                ganados = 0
                origen = "sin calificar"
            total += ganados
            detalle.append({
                "criterio": item.get("texto", item["clave"])[:80],
                "puntos": ganados,
                "maximo": max_pts,
                "origen": origen,
            })
        return {"total": total, "detalle": detalle}
    return None


def preferencias_cumplidas(expediente):
    """Cuenta cuántos criterios de priorización clasificados como «preferencia» cumple el expediente (Paso 25)."""
    dt = getattr(expediente, "dictamen_tecnico", None)
    if dt is None or not dt.verificacion:
        return 0
    return sum(
        1 for item in dt.verificacion
        if item.get("clasificacion") == "preferencia" and item.get("respuesta") == "si"
    )


def puntaje_expediente(expediente):
    """Puntaje de selección guardado en el dictamen técnico o calculado al vuelo para PSAHEM/PEG (A-05)."""
    dt = getattr(expediente, "dictamen_tecnico", None)
    if dt is not None:
        guardado = (dt.analisis or {}).get("puntaje")
        if isinstance(guardado, dict) and "total" in guardado:
            return int(guardado["total"])
    calc = calcular_puntaje(expediente, dt.verificacion if dt else None)
    return int(calc["total"]) if calc else 0


# ----------------------------------------------------------------------------- análisis cartográfico
def analisis_cartografico(expediente):
    """Polígono vigente, superficie (EPSG:32614), ubicación en el municipio, reglas geométricas y traslapes con otros
    expedientes del mismo ejercicio (consulta espacial en PostGIS)."""
    poligono = expediente.poligonos.filter(vigente=True).first()
    conds = reglas.condiciones(expediente)
    cfg_visita = formularios_dinamicos.config_visita_campo(expediente.ejercicio)
    visita = recepcion_servicios.visita_actual(expediente)
    visita_ver = recepcion_servicios.visita_verificada_vigente(expediente)
    umbral_diff = Decimal(str(cfg_visita.get("umbral_diferencia_superficie_pct", 10)))
    visita_info = None
    if visita is not None:
        supera_umbral = (
            visita.diferencia_superficie_pct is not None and visita.diferencia_superficie_pct > umbral_diff
        )
        visita_info = {
            "id": visita.pk,
            "estado": visita.estado,
            "estado_texto": visita.get_estado_display(),
            "resultado": visita.resultado,
            "resultado_texto": visita.get_resultado_display() if visita.resultado else "",
            "verificada": visita.verificada,
            "tecnico": visita.tecnico.nombre if visita.tecnico_id else "En cola de técnicos",
            "fecha_programada": visita.fecha_programada.isoformat() if visita.fecha_programada else "",
            "fecha_realizada": visita.fecha_realizada.isoformat() if visita.fecha_realizada else "",
            "traslape_declarado_pct": float(visita.traslape_declarado_pct) if visita.traslape_declarado_pct is not None else None,
            "diferencia_superficie_pct": float(visita.diferencia_superficie_pct) if visita.diferencia_superficie_pct is not None else None,
            "supera_umbral": supera_umbral,
            "umbral_pct": float(umbral_diff),
            "observaciones": visita.observaciones,
        }
    resultado = {
        "tiene_poligono": poligono is not None, "usa_poligono": expediente.programa.usa_poligono,
        "traslapes": [], "reglas_geometricas_errores": [], "condiciones": list(conds),
        "tiene_terreno_declarado": recepcion_servicios.documento_terreno_de(expediente) is not None,
        "visita_campo": visita_info,
        "visita_verificada": visita_ver is not None,
    }
    sup = reglas.rango_superficie(expediente.ejercicio, expediente.modalidad, condiciones=conds)
    if poligono is None:
        return resultado
    ubicacion, aviso = geometria.ubicacion_en_municipio(poligono.geom, expediente.predio.municipio)
    errores_geom = geometria.validar_reglas_geometricas(
        expediente.ejercicio, expediente.tipo_persona, poligono.geom, poligono.superficie_ha,
    )
    resultado.update({
        "poligono_id": poligono.pk, "superficie_ha": float(poligono.superficie_ha),
        "ubicacion_municipio": ubicacion, "aviso_municipio": aviso, "municipio": expediente.predio.municipio.nombre,
        "superficie_minima_ha": sup.get("minima_ha"), "superficie_maxima_ha": sup.get("maxima_ha"),
        "reglas_geometricas_errores": errores_geom,
    })
    dentro = reglas.en_rango(sup, poligono.superficie_ha)
    if dentro is not None:
        resultado["superficie_en_rango"] = dentro
    otros = (Poligono.objects.filter(vigente=True, expediente__ejercicio=expediente.ejercicio,
                                     geom__intersects=poligono.geom)
             .exclude(expediente=expediente).select_related("expediente__predio"))
    for otro in otros:
        interseccion = otro.geom.intersection(poligono.geom)
        ha = geometria.superficie_ha(interseccion) if not interseccion.empty else Decimal("0")
        if ha <= 0:
            continue
        resultado["traslapes"].append({
            "folio": otro.expediente.folio, "predio": otro.expediente.predio.nombre, "estado": str(otro.expediente.estado),
            "superficie_ha": float(ha), "porcentaje": round(100 * float(ha) / float(poligono.superficie_ha), 2),
        })
    return resultado


# ----------------------------------------------------------------------------- plazo de dictaminación
def plazo_dictamen(expediente):
    """Plazo de dictaminación de las reglas del programa (el primero que exista de datos/dictamen.json)."""
    for clave in datos_dictamen()["plazos"]["dictamen"]:
        plazo = expediente.ejercicio.plazo(clave)
        if plazo is not None:
            return plazo
    return None


def fecha_limite_dictamen(expediente):
    plazo = plazo_dictamen(expediente)
    if plazo is None:
        return None, None
    if plazo.es_calculable:
        return dias_habiles.vencimiento_de_plazo(plazo, expediente.fecha_recepcion), plazo
    if plazo.fecha_fin:
        return plazo.fecha_fin, plazo
    return None, plazo


def situacion_plazo(expediente, hoy=None):
    """Situación del plazo de dictaminación: en_plazo, por_vencer, vencido, cumplido o fuera_de_plazo."""
    hoy = hoy or timezone.localdate()
    limite, plazo = fecha_limite_dictamen(expediente)
    info = {"limite": limite, "plazo": plazo, "situacion": "sin_plazo", "dias_habiles_restantes": None}
    if limite is None:
        return info
    dictamen = getattr(expediente, "dictamen_tecnico", None)
    if dictamen is not None:
        info["situacion"] = "cumplido" if timezone.localtime(dictamen.fecha_hora).date() <= limite else "fuera_de_plazo"
        return info
    restantes = dias_habiles.dias_habiles_entre(hoy, limite)
    info["dias_habiles_restantes"] = restantes
    umbral = datos_dictamen()["plazos"].get("dictamen_por_vencer_dias_habiles", 5)
    info["situacion"] = "vencido" if hoy > limite else "por_vencer" if restantes <= umbral else "en_plazo"
    return info


TEXTO_SITUACION = {
    "sin_plazo": "Sin plazo en las reglas", "en_plazo": "En plazo", "por_vencer": "Por vencer",
    "vencido": "Plazo vencido sin dictamen", "cumplido": "Dictaminado en plazo", "fuera_de_plazo": "Dictaminado fuera de plazo",
}


# ----------------------------------------------------------------------------- dictamen
@registra_usuario
def dictaminar(usuario, expediente, resultado, motivo, verificacion=None, superficie_factible_ha=None,
               exigir_revision=False):
    """La Dirección (área responsable del programa) emite el dictamen técnico con su motivo y expide su documento en PDF,
    que queda adjunto al expediente (``documentos.emitir_tecnico``).

    Con `exigir_revision` (el dictamen llega de la pantalla) todo criterio revisable debe quedar marcado."""
    exigir_unidad(usuario, TipoUnidad.DIRECCION)
    exigir_acceso(usuario, expediente)
    exigir_programa(usuario, expediente)
    if expediente.estado.clave != "validada":
        raise ValidationError(f"El expediente está «{expediente.estado}»; solo se dictamina un expediente validado.")
    if hasattr(expediente, "dictamen_tecnico"):
        raise ValidationError("El expediente ya tiene dictamen técnico.")
    if resultado not in ResultadoTecnico.values:
        raise ValidationError("El resultado debe ser factible o no factible.")
    if not (motivo or "").strip():
        raise ValidationError("El dictamen técnico debe llevar su motivo.")
    verificacion = verificacion or {}
    analisis = analisis_cartografico(expediente)
    if not pide_superficie(expediente, analisis):
        superficie_factible_ha = None  # B-08: sin superficie en PEG o sin polígono
    # Cambio 1 (decisión 5-dic-2026): exigir visita técnica de campo verificada antes del dictamen (configurable)
    if expediente.programa.usa_poligono:
        cfg_visita = formularios_dinamicos.config_visita_campo(expediente.ejercicio)
        if cfg_visita.get("exigir_visita_verificada") in ("antes_de_dictamen", "antes_de_enviar"):
            if not analisis.get("visita_verificada"):
                raise ValidationError(
                    "No se puede emitir el dictamen técnico sin una visita de campo verificada "
                    "(técnico asignado del catálogo y resultado «Verificado»)."
                )
        visita_info = analisis.get("visita_campo") or {}
        if visita_info.get("resultado") == ResultadoVisita.NO_VERIFICADO and resultado == ResultadoTecnico.FACTIBLE:
            raise ValidationError(
                "La visita de campo quedó como «No verificado»; no puede emitirse un dictamen técnico factible."
            )
    items = []
    sin_razon_na = []
    for item in lista_verificacion(expediente.ejercicio, expediente.modalidad, expediente=expediente, analisis=analisis):
        respuesta = verificacion.get(item["clave"], {})
        resp_val = (respuesta.get("respuesta") or "").strip()
        nota_val = (respuesta.get("nota") or "").strip()
        if item.get("auto_resuelto"):
            # Un criterio automático fallido nunca puede marcarse «Cumple» manualmente;
            # si el automático cumplió y no se marcó manualmente, se toma la resolución automática con su evidencia.
            if item.get("auto_respuesta") == "no":
                resp_val = "no"
                if not nota_val:
                    nota_val = item.get("auto_evidencia") or "Evaluación automática fallida."
            elif not resp_val:
                resp_val = item.get("auto_respuesta", "si")
                if not nota_val:
                    nota_val = item.get("auto_evidencia", "")
        elif resp_val == "na" and not item.get("informativo") and not nota_val:
            sin_razon_na.append(item["clave"])
        elif resp_val == "si" and not item.get("informativo") and not item.get("auto_resuelto") and not analisis.get("traslapes"):
            # Paso 22 (Punto 23): al aprobar un criterio manual no se conservan comentarios innecesarios
            pass
        fila_item = {**item, "respuesta": resp_val, "nota": nota_val}
        if "puntos_obtenidos" in respuesta:
            pts_val = validar_puntos_criterio(item, respuesta["puntos_obtenidos"])
            if pts_val is not None:
                fila_item["puntos_obtenidos"] = pts_val
        items.append(fila_item)
    if sin_razon_na:
        raise ValidationError(
            "Indique brevemente la razón al marcar «No aplica» en: " + ", ".join(sin_razon_na) + "."
        )
    if exigir_revision:
        faltan = sum(
            1 for i in items
            if not i.get("informativo") and not i.get("auto_resuelto") and i["respuesta"] not in RESPUESTAS
        )
        if faltan:
            raise ValidationError(f"Falta marcar {faltan} criterio{'s' if faltan != 1 else ''} de la lista de verificación "
                                  "(cumple, no cumple o no aplica): revise todos antes de registrar el dictamen.")
    if resultado == ResultadoTecnico.FACTIBLE and any(i["respuesta"] == "no" and not i.get("informativo") for i in items):
        raise ValidationError("Hay criterios marcados como «no cumple» (incluyendo los criterios automáticos o de inelegibilidad): "
                              "el dictamen no puede ser factible.")
    if resultado == ResultadoTecnico.FACTIBLE and analisis.get("traslapes") and exigir_revision:
        nota_sup = next((i.get("nota", "") for i in items if i["clave"] == "superficie"), "")
        if not (nota_sup.strip() or "traslap" in motivo.lower()):
            raise ValidationError(
                "El análisis cartográfico detectó traslapes con otros expedientes: justifique explícitamente en el "
                "motivo o en la nota de superficie por qué se dictamina factible."
            )
    # M-12: tope de superficie factible = menor entre polígono, solicitada y máximo del programa (con FSC si aplica)
    if resultado == ResultadoTecnico.FACTIBLE and expediente.programa.usa_poligono:
        conds = reglas.condiciones(expediente)
        rango_prog = reglas.rango_superficie(expediente.ejercicio, expediente.modalidad, condiciones=conds)
        limites_sup = []
        if analisis.get("superficie_ha") is not None:
            limites_sup.append(Decimal(str(analisis["superficie_ha"])))
        if expediente.superficie_solicitada_ha is not None:
            limites_sup.append(Decimal(str(expediente.superficie_solicitada_ha)))
        if rango_prog.get("maxima_ha") is not None:
            limites_sup.append(Decimal(str(rango_prog["maxima_ha"])))
        tope_sup = min(limites_sup) if limites_sup else None
        if superficie_factible_ha is None and tope_sup is not None:
            superficie_factible_ha = tope_sup
        elif superficie_factible_ha is not None and tope_sup is not None and Decimal(str(superficie_factible_ha)) > tope_sup + Decimal("0.01"):
            raise ValidationError(
                f"La superficie factible ({superficie_factible_ha} ha) supera el tope permitido ({tope_sup} ha: "
                "el menor entre el polígono, la superficie solicitada y el máximo del programa)."
            )
    puntaje = calcular_puntaje(expediente, items)
    if puntaje is not None:
        analisis["puntaje"] = puntaje
    limite, plazo = fecha_limite_dictamen(expediente)
    ahora = timezone.now()
    dentro = None if limite is None else timezone.localtime(ahora).date() <= limite
    with transaction.atomic():
        dictamen = DictamenTecnico.objects.create(
            expediente=expediente, resultado=resultado, motivo=motivo.strip(), superficie_factible_ha=superficie_factible_ha,
            verificacion=items, analisis=analisis, fecha_limite=limite, dentro_de_plazo=dentro, usuario=usuario,
            fecha_hora=ahora,
        )
        documento = documentos.emitir_tecnico(dictamen, plazo)
        Evento.registrar(expediente, usuario, "dictamen_tecnico",
                         f"Dictamen técnico {dictamen.folio} {dictamen.get_resultado_display().lower()}: {dictamen.motivo}",
                         datos={"resultado": resultado, "dentro_de_plazo": dentro, "documento": documento.pk,
                                "folio": dictamen.folio})
        completar_si_ya_hay_dos(expediente, usuario)
    return dictamen


# ----------------------------------------------------------------------------- listado preliminar
def listado_preliminar(ejercicio, expedientes):
    """Resultado técnico y jurídico de cada solicitud del ejercicio (validadas en adelante)."""
    filas = []
    qs = (expedientes.filter(ejercicio=ejercicio, estado__orden__gte=30).exclude(estado__clave="desechada")
          .select_related("predio__municipio", "solicitante", "estado", "delegacion", "dictamen_tecnico",
                          "dictamen_juridico").order_by("fecha_recepcion"))
    for exp in qs:
        tecnico = getattr(exp, "dictamen_tecnico", None)
        juridico = getattr(exp, "dictamen_juridico", None)
        resultado, texto = resultado_combinado(exp)
        fund_t = documentos.fundamentacion_tecnica(tecnico)["resumen_linea"] if tecnico else ""
        fund_j = documentos.fundamentacion_juridica(juridico)["resumen_linea"] if juridico else ""
        filas.append({
            "expediente": exp, "folio": exp.folio, "predio": exp.predio.nombre, "municipio": exp.predio.municipio.nombre,
            "solicitante": exp.solicitante.nombre, "delegacion": exp.delegacion.nombre,
            "superficie_ha": tecnico.superficie_factible_ha if tecnico else None,
            "tecnico": tecnico.get_resultado_display() if tecnico else "Pendiente",
            "motivo_tecnico": tecnico.motivo if tecnico else "",
            "fundamentacion_tecnica": fund_t,
            "juridico": juridico.get_resultado_display() if juridico else "Pendiente",
            "motivo_juridico": juridico.motivo if juridico else "",
            "fundamentacion_juridica": fund_j,
            "resultado": resultado, "resultado_texto": {"factible": "Factible", "no_factible": "No factible",
                                                        "pendiente": "Pendiente"}[resultado],
            "estado": exp.estado.nombre,
        })
    return filas


COLUMNAS_CSV = [("folio", "Folio"), ("predio", "Predio"), ("municipio", "Municipio"), ("solicitante", "Persona solicitante"),
                ("delegacion", "Delegación"), ("superficie_ha", "Superficie factible (ha)"),
                ("tecnico", "Dictamen técnico"), ("motivo_tecnico", "Motivo técnico"),
                ("fundamentacion_tecnica", "Fundamentación técnica"),
                ("juridico", "Dictamen jurídico"), ("motivo_juridico", "Motivo jurídico"),
                ("fundamentacion_juridica", "Fundamentación jurídica"),
                ("resultado_texto", "Resultado preliminar"), ("estado", "Estado")]


def listado_csv(filas):
    """CSV en UTF-8 con BOM (Excel lo abre con acentos)."""
    import csv
    import io

    salida = io.StringIO()
    salida.write("﻿")
    escritor = csv.writer(salida)
    escritor.writerow([t for _, t in COLUMNAS_CSV])
    for f in filas:
        escritor.writerow(["" if f[c] is None else f[c] for c, _ in COLUMNAS_CSV])
    return salida.getvalue()


# ----------------------------------------------------------------------------- revisión diaria
def revisar_plazos_dictamen(hoy):
    """Señala una vez en la bitácora los dictámenes vencidos o por vencer (servicio «plazos»)."""
    avisos = 0
    for exp in Expediente.objects.filter(estado__clave="validada", dictamen_tecnico__isnull=True):
        info = situacion_plazo(exp, hoy)
        if info["situacion"] not in {"vencido", "por_vencer"}:
            continue
        tipo = f"plazo_dictamen_{info['situacion']}"
        if exp.eventos.filter(tipo=tipo).exists():
            continue
        texto = ("Venció" if info["situacion"] == "vencido" else "Está por vencer") + \
            f" el plazo de dictaminación ({info['plazo'].texto_plazo}, {info['plazo'].fundamento}): límite {info['limite']:%d/%m/%Y}."
        Evento.registrar(exp, None, tipo, texto, datos={"fecha_limite": info["limite"].isoformat()})
        avisos += 1
    return avisos
