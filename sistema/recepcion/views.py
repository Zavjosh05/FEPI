from datetime import date
import json
import re
import uuid
from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from nucleo import correo
from nucleo.etapas import riel_etapas
from nucleo.models import (
    Ejercicio, Estado, Expediente, MedioNotificacion, Municipio, Persona, Tecnico, TipoPersonaGeneral, TipoTecnico,
    TipoUnidad, expedientes_visibles,
)
from nucleo.pasos import pasos_expediente
from nucleo.views import _entregar_archivo

from . import continuidad, duplicados, formularios_dinamicos, geometria, servicios
from .pasos import estado_visita
from .forms import (
    AsignarTecnicoForm, PoligonoForm, ReasignarTecnicoForm, RegistroSolicitudForm, ResultadoVisitaForm,
    RevisionForm, TerrenoDeclaradoForm,
)
from .models import EstadoRevision, EstadoVisita, Poligono, ResultadoValidacion, VisitaCampo

PESTANAS = [
    ("solicitud", "Solicitud"), ("requisitos", "Requisitos"), ("ubicacion", "Ubicación"),
    ("validacion", "Validación"), ("documentos", "Documentos y acuses"), ("bitacora", "Bitácora"),
    ("trazabilidad", "Trazabilidad"),
]


def etapa_alcanzada(exp):
    """``orden`` del estado más avanzado del flujo principal por el que ha pasado el expediente (su historial y su
    estado actual). Los estados de flujos alternos y los finales no cuentan: una solicitud en lista de espera o
    cerrada con el ejercicio no abre por eso las etapas a las que no llegó."""
    ids = set(exp.history.values_list("estado_id", flat=True)) | {exp.estado_id}
    ordenes = Estado.objects.filter(pk__in=ids, flujo_alterno="", final=False).values_list("orden", flat=True)
    return max(ordenes, default=0)


def pestanas_bloqueadas(exp, pestanas_extra):
    """``{clave: estado}`` de las pestañas de módulos que aún no se abren: su ``desde`` es un estado del flujo al que el
    expediente no ha llegado (no tiene sentido ver pagos de una solicitud que ni siquiera se ha dictaminado)."""
    desde = {p["clave"]: p["desde"] for p in pestanas_extra if p.get("desde")}
    if not desde:
        return {}
    estados = {e.clave: e for e in Estado.objects.filter(clave__in=set(desde.values()))}
    alcanzada = etapa_alcanzada(exp)
    return {
        clave: estados[est] for clave, est in desde.items()
        if est in estados and estados[est].orden > alcanzada
    }


def _mensajes_error(error):
    return error.messages if hasattr(error, "messages") else [str(error)]


# U19 · Dónde va la visita: (texto, color, ayuda)
ESTADOS_VISITA = {
    "no_aplica": ("No aplica", "secondary", ""),
    "pendiente": ("Pendiente de programar", "warning", "Aún no se asigna a un técnico ni se publica en la cola."),
    "en_cola": ("En la cola de técnicos", "info", "Fecha y lugar propuestos; los confirma el técnico que la tome."),
    "asignada": ("Asignada", "primary", "El técnico levanta el polígono y cierra la visita."),
    "verificada": ("Verificada", "success", ""),
}


def _pk_entero(valor):
    """Convierte un parámetro de URL/POST a entero positivo o devuelve None sin lanzar ValueError (Paso 16)."""
    try:
        n = int(str(valor).strip())
        return n if n > 0 else None
    except (TypeError, ValueError):
        return None


def _expediente(request, folio):
    exp = expedientes_visibles(request.user).filter(folio=folio).first()
    if exp is None:
        raise Http404("No existe el expediente o no pertenece a su unidad.")
    return exp


# ----------------------------------------------------------------------------- HU-1.1 + HU-1.2 (fusionados)
def _contexto_registro(request, form, fuente_datos=None):
    """Arma el contexto dinámico del formulario de registro: secciones de formatos A/B/502/PEG,
    checklist de documentos obligatorios del programa, prestadores RFN y mapa del municipio."""
    fuente = fuente_datos if fuente_datos is not None else (request.POST if request.method == "POST" else request.GET)
    ej = form.ejercicio_actual
    cfg = formularios_dinamicos.config_programa(ej) if ej else {}
    tp = None
    tp_val = _pk_entero(fuente.get("tipo_persona"))
    if ej and tp_val:
        tp = ej.tipos_persona.filter(pk=tp_val).first()
    if ej and tp is None:
        tp = form.fields["tipo_persona"].queryset.first()
    mod = None
    mod_val = _pk_entero(fuente.get("modalidad"))
    if ej and mod_val:
        mod = ej.modalidades.filter(pk=mod_val, vigente=True, seleccionable=True).first()
    if ej and mod is None:
        mod = form.fields["modalidad"].queryset.first()
    marcado = ("on", "true", "1", True)
    refrendo_marcado = fuente.get("es_refrendo") in marcado
    folio_externo = refrendo_marcado and fuente.get("folio_externo") in marcado
    es_refrendo = refrendo_marcado and not folio_externo  # con folio externo se pide todo, como en una solicitud nueva
    con_rep = fuente.get("con_representante_legal") in ("on", "true", "1", True)
    campos_predio, secciones = ([], [])
    requisitos_items = []
    casillas_formato = []
    requisitos_adicionales_oblig = []
    requisitos_adicionales_opc = []
    nombre_formato_docs = cfg.get("formato", "FO-PB-501-A")
    titulo_formato_docs = ""
    documentos_generados_sistema = []
    if ej and tp:
        from convocatorias.documentos_formato import (
            claves_generadas_sistema,
            claves_sin_archivo_registro,
            evaluar_casillas_formato,
            texto_requisito_para_persona,
        )

        campos_predio, secciones = formularios_dinamicos.campos_dinamicos_para(ej, modalidad=mod, es_refrendo=es_refrendo)
        reqs_aplicables = list(servicios.requisitos_aplicables(ej, tp, mod))
        reqs_por_clave = {r.clave: r for r in reqs_aplicables}
        cl_prog = ej.programa.clave
        nombre_formato_docs, titulo_formato_docs, casillas_eval, documentos_generados_sistema = (
            evaluar_casillas_formato(
                cl_prog,
                tipo_persona=tp,
                con_representante_legal=con_rep,
                modalidad=mod,
                es_refrendo=es_refrendo or folio_externo,  # PEG: el escrito de ratificación se recibe en espera del cotejo
            )
        )
        claves_gen = claves_generadas_sistema(cl_prog)
        claves_sin_arch = claves_sin_archivo_registro(cl_prog)

        # En refrendo, la documentación legal vigente del registro anterior elegido se propone como «Obra en PROBOSQUE»
        docs_en_probosque = {}
        if es_refrendo:
            docs_en_probosque = continuidad.documentos_vigentes(
                continuidad.elegido(request.user, ej, fuente.get("folio_predio")))

        def _item_requisito(req, *, opcional_casilla=False):
            exts, desc_ext, _ = formularios_dinamicos.extensiones_para_requisito(ej, req)
            oblig = formularios_dinamicos.es_requisito_obligatorio_en_registro(
                ej, req, con_representante_legal=con_rep, es_refrendo=es_refrendo,
            )
            if opcional_casilla:
                oblig = False
            tiene_vig = formularios_dinamicos.requisito_tiene_vigencia(ej, req)
            permite_arch_siempre = formularios_dinamicos.permite_archivo_probosque_siempre(ej, req)
            prev_pb = docs_en_probosque.get(req.clave)
            en_arch_default = bool(prev_pb) and (f"doc_estado_{req.clave}" not in fuente)
            fecha_prev_default = prev_pb["fecha"].isoformat() if prev_pb else ""
            estado_default = "entregado" if prev_pb else ""
            estado_prev = fuente.get(f"doc_estado_{req.clave}", estado_default)
            if not oblig and estado_prev == "no_aplica":
                estado_prev = ""
            return {
                "req": req,
                "texto_persona": texto_requisito_para_persona(req, tp),
                "obligatorio": oblig,
                "tiene_vigencia": tiene_vig,
                "accept": ",".join(exts),
                "extensiones_texto": ", ".join(exts),
                "descripcion_ext": desc_ext,
                "permite_archivo_probosque": permite_arch_siempre or (es_refrendo and (req.aplica_en_refrendo is False or bool(prev_pb))),
                "permite_archivo_probosque_siempre": permite_arch_siempre,
                "doc_anterior_probosque": prev_pb,
                "estado_previo": estado_prev,
                "obs_previo": fuente.get(f"doc_obs_{req.clave}", ""),
                "en_archivo_previo": (
                    fuente.get(f"doc_archivo_pb_{req.clave}") in ("on", "true", "1")
                    if f"doc_estado_{req.clave}" in fuente
                    else en_arch_default
                ),
                "fecha_doc_previo": fuente.get(f"doc_fecha_{req.clave}", fecha_prev_default),
            }

        claves_en_casillas = set()
        for cas in casillas_eval:
            items_cas = []
            if cas["activa"]:
                for rk in cas["requisitos"]:
                    claves_en_casillas.add(rk)
                    req_obj = reqs_por_clave.get(rk)
                    if req_obj is None:
                        continue
                    it = _item_requisito(req_obj, opcional_casilla=cas["opcional"])
                    items_cas.append(it)
                    requisitos_items.append(it)
                # Subnumeración cuando una casilla agrupa varios requisitos (A-07, S-10: 3.1, 3.2, 7.1, 7.2, 7.3)
                if len(items_cas) > 1:
                    for idx_sub, it in enumerate(items_cas, start=1):
                        it["etiqueta_casilla"] = f"{cas['etiqueta']}.{idx_sub}"
                elif len(items_cas) == 1:
                    items_cas[0]["etiqueta_casilla"] = cas["etiqueta"]
            else:
                claves_en_casillas.update(cas["requisitos"])
            casillas_formato.append({
                **cas,
                "items": items_cas,
            })

        # Requisitos documentales del programa fuera de las casillas de la sección IV
        for req in reqs_aplicables:
            if (
                req.clave in claves_en_casillas
                or req.clave in claves_gen
                or req.clave in claves_sin_arch
                or not req.requiere_documento
            ):
                continue
            it = _item_requisito(req)
            requisitos_items.append(it)
            if it["obligatorio"]:
                requisitos_adicionales_oblig.append(it)
            else:
                requisitos_adicionales_opc.append(it)
    prestadores = []
    if ej and formularios_dinamicos.usa_rfn(ej):
        for t in Tecnico.objects.filter(activo=True, vigente=True, tipo=TipoTecnico.PRESTADOR, programas=ej.programa):
            prestadores.append({
                "pk": t.pk, "clave": t.clave, "nombre": t.nombre, "rfn": t.rfn,
                "rfn_libro": t.rfn_libro, "rfn_tipo": t.rfn_tipo, "rfn_volumen": t.rfn_volumen,
                "rfn_numero": t.rfn_numero, "rfn_anio": t.rfn_anio or "", "domicilio": t.domicilio,
                "telefono": t.telefono, "correo": t.correo, "registro_conafor": t.registro_conafor,
            })
    datos_din = formularios_dinamicos.extraer_datos_post(fuente, ej, modalidad=mod, es_refrendo=es_refrendo) if ej else {}
    rango_sup = {}
    if ej and cfg.get("usa_superficie"):
        from nucleo import reglas as nucleo_reglas
        conds = nucleo_reglas.condiciones_desde_datos(ej, datos_din)
        rango_sup = nucleo_reglas.rango_superficie(ej, mod, condiciones=conds)
        attrs_sup = form.fields["superficie_solicitada_ha"].widget.attrs
        attrs_sup["step"] = "0.0001"
        if rango_sup.get("minima_ha") is not None:
            attrs_sup["min"] = str(rango_sup["minima_ha"])
        if rango_sup.get("maxima_ha") is not None:
            attrs_sup["max"] = str(rango_sup["maxima_ha"])
    predio_vals = datos_din.get("predio_extra") or {}
    for c in campos_predio:
        c["valor"] = predio_vals.get(c["clave"], "")
        c["dependencia_activa"] = formularios_dinamicos.dependencia_activa(c, predio_vals, por_omision_si_falta=False)
    prog_vals = datos_din.get("programa_extra") or {}
    for sec in secciones:
        for c in sec["campos"]:
            c["valor"] = prog_vals.get(c["clave"], "")
            c["dependencia_activa"] = formularios_dinamicos.dependencia_activa(c, prog_vals, por_omision_si_falta=False)
    f502_ctx = datos_din.get("fo_pb_502") or {}
    cp_actual = (f502_ctx.get("dom_cp") or "").strip()
    col_actual = (f502_ctx.get("dom_colonia") or "").strip()
    info_cp = formularios_dinamicos.colonias_por_cp(cp_actual)
    colonias_cp_actual = info_cp["colonias"]
    colonia_es_otra = bool(
        (col_actual and col_actual not in colonias_cp_actual)
        or (len(cp_actual) == 5 and cp_actual.isdigit() and not colonias_cp_actual)
    )
    # La clave del envío nace con el formulario y solo se conserva por POST (cambio de perfil o corrección de un error).
    clave_envio = duplicados.clave_valida(request.POST.get("clave_envio")) or str(uuid.uuid4())
    return {
        "form": form,
        "clave_envio": clave_envio,
        "pasos_registro": [(1, "Programa y registro anterior"), (2, "Persona"),
                           (3, "Predio" if cfg.get("usa_superficie", True) else "Núcleo agrario"), (4, "Documentos"),
                           (5, "Revisar y registrar")],
        "campos_seccion_2": getattr(form, "campos_seccion_2", {}),
        "colonias_cp_actual": colonias_cp_actual, "municipio_cp_actual": info_cp.get("municipio") or "",
        "colonia_es_otra": colonia_es_otra,
        "cp_sin_catalogo": bool(len(cp_actual) == 5 and cp_actual.isdigit() and not colonias_cp_actual),
        "delegacion": request.user.unidad,
        "cfg_programa": cfg,
        "rango_superficie": rango_sup,
        "catalogos_fmt": formularios_dinamicos.catalogos_generales(),
        "grupos_prioritarios": formularios_dinamicos.grupos_prioritarios_para(ej) if ej else [],
        "calidades_juridicas": formularios_dinamicos.calidades_para_tipo_persona(tp) if tp else formularios_dinamicos.catalogos_generales().get("calidades_juridicas", []),
        "tipo_persona_actual": tp,
        "modalidad_actual": mod,
        "es_nucleo_agrario": bool(tp and tp.clave == "nucleo_agrario"),
        "es_juridica": bool(tp and tp.clave in ("juridica_colectiva", "institucion_educativa_o_osc", "dependencia_publica")),
        "es_refrendo_actual": refrendo_marcado,
        "folio_externo_actual": folio_externo,
        "con_rep_actual": con_rep,
        "campos_predio": campos_predio,
        "secciones_programa": secciones,
        "requisitos_registro": requisitos_items,
        "casillas_formato": casillas_formato,
        "requisitos_adicionales_oblig": requisitos_adicionales_oblig,
        "requisitos_adicionales_opc": requisitos_adicionales_opc,
        "nombre_formato_docs": nombre_formato_docs,
        "titulo_formato_docs": titulo_formato_docs,
        "documentos_generados_sistema": documentos_generados_sistema,
        "tiene_casilla_poligono_en_formato": any(c["activa"] and c.get("es_poligono") for c in casillas_formato),
        "usa_poligono_programa": bool(ej and ej.programa.usa_poligono),
        "tecnicos_visita_delegacion": (
            list(Tecnico.objects.filter(
                activo=True, tipo=TipoTecnico.DELEGACION, delegacion=request.user.unidad, programas=ej.programa,
            ).order_by("nombre"))
            if (ej and ej.programa.usa_poligono and request.user.unidad_id)
            else []
        ),
        "visita_tecnico_previo": fuente.get("visita_tecnico", ""),
        "visita_fecha_previo": fuente.get("visita_fecha", ""),
        "visita_lugar_previo": fuente.get("visita_lugar", ""),
        "prestadores_rfn": prestadores,
        "prestadores_rfn_json": json.dumps(prestadores, ensure_ascii=False),
        "datos_din": datos_din,
        "firma_firmante_nombre_previo": (
            fuente.get("firma_firmante_nombre")
            if "firma_firmante_nombre" in fuente
            else (request.user.get_full_name() or request.user.username)
        ),
        "firma_rfc_curp_previo": (
            fuente.get("firma_rfc_curp")
            if "firma_rfc_curp" in fuente
            else (request.user.rfc or request.user.curp)
        ),
    }


def _respuesta_errores_registro_ajax(form):
    """Devuelve los errores de validación del registro en JSON por campo ``{campo: [mensajes]}``
    para mostrarlos en el aviso flotante con enlaces y foco al primer error sin perder archivos (P-47, Paso 15)."""
    field_errors = {}
    field_labels = {}
    for nombre, errores in form.errors.items():
        if nombre == "__all__":
            continue
        field_errors[nombre] = list(errores)
        campo = form.fields.get(nombre)
        field_labels[nombre] = str(campo.label) if campo and campo.label else nombre
    non_field = []
    for msg in form.non_field_errors():
        m_req = re.match(r"^([A-Z]+-REQ-\d+):\s*(.+)$", str(msg))
        if m_req:
            clave_req = m_req.group(1)
            nombre_campo = f"doc_archivo_{clave_req}"
            field_errors.setdefault(nombre_campo, []).append(m_req.group(2))
            field_labels[nombre_campo] = f"Documento {clave_req}"
        else:
            non_field.append(str(msg))
    for nombre, mensajes in getattr(form, "errores_captura", {}).items():
        # el aviso ya lleva la etiqueta del campo: no se repite en «Falta completar»
        field_errors.setdefault(nombre, []).extend(
            "Falta completar este dato." if m.startswith("Falta completar") and "» o «" not in m else m for m in mensajes)
    return JsonResponse({
        "ok": False,
        "non_field_errors": non_field,
        "field_errors": field_errors,
        "field_labels": field_labels,
    }, status=422)


def _extraer_documentos_registro(request, ejercicio, tipo_persona, modalidad):
    """Construye el diccionario ``documentos_registro`` a partir de request.POST y request.FILES."""
    docs = {}
    for req in servicios.requisitos_aplicables(ejercicio, tipo_persona, modalidad):
        clave = req.clave
        estado = (request.POST.get(f"doc_estado_{clave}") or "").strip()
        archivo = request.FILES.get(f"doc_archivo_{clave}")
        en_archivo = request.POST.get(f"doc_archivo_pb_{clave}") in ("on", "true", "1")
        fecha_raw = (request.POST.get(f"doc_fecha_{clave}") or "").strip()
        fecha_doc = None
        if fecha_raw:
            try:
                fecha_doc = date.fromisoformat(fecha_raw)
            except ValueError:
                fecha_doc = None
        docs[clave] = {
            "estado": estado,
            "archivo": archivo,
            "en_archivo_probosque": en_archivo,
            "fecha_documento": fecha_doc,
            "observaciones": (request.POST.get(f"doc_obs_{clave}") or "").strip(),
        }
    return docs


def _respuesta_registro(request, exp, es_ajax):
    """Avisa cómo quedó el registro (o que el envío era repetido) y lleva al expediente."""
    acuse = exp.acuses.filter(tipo="recepcion").first()
    if getattr(exp, "_envio_repetido", False):
        messages.info(request, f"Esta solicitud ya estaba registrada con el folio {exp.folio}: no se creó otra.")
    elif acuse is not None:
        tipo_sello = "firma electrónica e.firma" if acuse.certificado_pem else "sello de integridad"
        messages.success(
            request,
            f"Solicitud {exp.folio} registrada con documentación completa. Acuse {acuse.folio} "
            f"({tipo_sello} {acuse.certificado_serie}) emitido el {servicios.fmt_fecha_hora(acuse.fecha_hora)}.",
        )
    else:
        aviso = getattr(exp, "_aviso_faltantes", None) or exp.acuses.filter(tipo="aviso_faltantes_ventanilla").first()
        correo_ok = getattr(exp, "_correo_aviso_enviado", False)
        correo_dest = getattr(exp, "_correo_aviso_destino", "")
        plazo = servicios.texto_plazo_faltantes_ventanilla(exp)
        if correo_ok:
            messages.warning(
                request,
                f"Solicitud {exp.folio} registrada con requisitos faltantes (sin acuse de recepción). "
                f"Se generó el Aviso de documentación faltante {aviso.folio} ({plazo}) "
                f"y se envió por correo electrónico a {correo_dest}. El acuse de recepción se emitirá al completarlos.",
            )
        else:
            messages.warning(
                request,
                f"Solicitud {exp.folio} registrada con requisitos faltantes (sin acuse de recepción). "
                f"Se generó el Aviso de documentación faltante {aviso.folio} ({plazo}), "
                f"pero no fue posible enviarlo por correo ({getattr(exp, '_correo_aviso_error', '') or correo.SIN_CORREO}): "
                f"imprímalo y entréguelo en ventanilla.",
            )
    if es_ajax:
        return JsonResponse({
            "ok": True,
            "folio": exp.folio,
            "redirect_url": reverse("recepcion:expediente", args=[exp.folio]),
        })
    return redirect("recepcion:expediente", exp.folio)


def _datos_del_registro(request, form, clave_envio, huella_envio):
    """Lo capturado como ``DatosSolicitud``. Con el formulario incompleto usa lo que sí se pudo leer; None si ni siquiera se
    sabe el programa o el tipo de persona."""
    d = {nombre: "" for nombre in form.fields} | {"superficie_solicitada_ha": None, "folio_externo_anio": None,
                                                 "predio_existente": None} | form.cleaned_data
    if not (d["ejercicio"] and d["tipo_persona"]):
        return None
    for nombre in ("es_refrendo", "folio_externo", "con_representante_legal"):
        d[nombre] = bool(d[nombre])
    d["modalidad"], d["municipio"] = d["modalidad"] or None, d["municipio"] or None
    # U51: con un folio que el sistema no tiene se registra sin beneficios de refrendo hasta que se coteje.
    es_refrendo = d["es_refrendo"] and not d["folio_externo"]
    datos_din = formularios_dinamicos.extraer_datos_post(
        request.POST, d["ejercicio"], modalidad=d.get("modalidad"), es_refrendo=es_refrendo,
    )
    if es_refrendo and d.get("folio_predio"):
        datos_din.setdefault("predio_extra", {})["folios_refrendo_anteriores"] = d["folio_predio"]
    else:
        (datos_din.get("predio_extra") or {}).pop("folios_refrendo_anteriores", None)
    docs_reg = _extraer_documentos_registro(request, d["ejercicio"], d["tipo_persona"], d.get("modalidad"))
    datos_firma = {
        "firmante_nombre": (request.POST.get("firma_firmante_nombre") or str(request.user)).strip(),
        "firmante_rfc_curp": (request.POST.get("firma_rfc_curp") or "").strip(),
        "archivo_cer": request.FILES.get("firma_cer"),
        "archivo_key": request.FILES.get("firma_key"),
        "contrasena_efirma": request.POST.get("firma_contrasena") or "",
    }
    visita_tec_pk = _pk_entero(request.POST.get("visita_tecnico"))
    visita_tec = Tecnico.objects.filter(pk=visita_tec_pk, activo=True).first() if visita_tec_pk else None
    visita_fecha_raw = (request.POST.get("visita_fecha") or "").strip()
    visita_fecha = None
    if visita_fecha_raw:
        try:
            visita_fecha = date.fromisoformat(visita_fecha_raw)
        except ValueError:
            visita_fecha = None
    return servicios.DatosSolicitud(
        ejercicio=d["ejercicio"], municipio=d["municipio"], nombre_predio=d["nombre_predio"],
        tipo_persona=d["tipo_persona"], modalidad=d.get("modalidad"),
        solicitante_nombre=d["solicitante_nombre"], solicitante_tipo=form.tipo_general(d["tipo_persona"]),
        localidad=d["localidad"], superficie_solicitada_ha=d["superficie_solicitada_ha"], curp=d["curp"],
        rfc=d["rfc"], telefono=d["telefono"], correo=d["correo"], representante=d["representante"],
        con_representante_legal=d["con_representante_legal"], es_refrendo=es_refrendo,
        folio_externo=d["folio_predio"] if d["folio_externo"] else "", folio_externo_anio=d["folio_externo_anio"],
        predio_existente=d["predio_existente"], observaciones=d["observaciones"],
        beneficiaria_nombre=d.get("beneficiaria_nombre", ""), beneficiaria_curp=d.get("beneficiaria_curp", ""),
        beneficiaria_telefono=d.get("beneficiaria_telefono", ""),
        datos_solicitud=datos_din,
        documentos_registro=docs_reg,
        exigir_documentos=True,
        validar_formato_estricto=True,
        datos_firma=datos_firma,
        # sin municipio no hay contra qué ubicar el polígono
        poligono_predio_archivo=request.FILES.get("poligono_predio_archivo") if d["municipio"] else None,
        visita_tecnico=visita_tec,
        visita_fecha=visita_fecha,
        visita_lugar=(request.POST.get("visita_lugar") or "").strip(),
        clave_envio=clave_envio, huella_envio=huella_envio,
        reingreso_acuerdo=d["reingreso_acuerdo"], reingreso_causa=d["reingreso_causa"],
        coincidencia_motivo=d["coincidencia_motivo"],
    )


def _anotar_errores(form, errores, solo_nuevos=False):
    """Pone cada error en el campo que lo explica: los del formulario base o los de los formatos (``errores_captura``).

    Con ``solo_nuevos`` no repite un campo que el formulario base ya señaló."""
    form.errores_captura = getattr(form, "errores_captura", {})
    ya_senalados = set(form.errors) if solo_nuevos else set()
    for e in errores:
        campo = getattr(e, "code", None) or ""
        for m in _mensajes_error(e):
            if "municipio que atiende" in m:
                campo = "municipio"
            if campo in form.fields:
                if campo not in ya_senalados:
                    form.add_error(campo, m)
            elif re.match(r"(f502|com|seg_ben|din)_|calidad_juridica|grupos_prioritarios|representante_curp|declaratoria_aceptada"
                          r"|poligono_predio_archivo|visita_", campo):
                form.errores_captura.setdefault(campo, []).append(m)
            else:
                form.add_error(None, m)


@login_required
def registrar(request):
    if request.user.tipo_unidad != TipoUnidad.DELEGACION:
        raise PermissionDenied("Solo la Delegación registra solicitudes en ventanilla.")
    es_ajax = request.headers.get("X-Registro-Ajax") == "1"
    if request.method == "POST":
        form = RegistroSolicitudForm(request.POST, request.FILES, delegacion=request.user.unidad)
        # U49: antes de validar, un envío que ya se registró lleva a su expediente.
        clave_envio, huella_envio = duplicados.identidad_de_envio(request.POST, request.FILES, request.user)
        error_envio = None
        try:
            repetido = duplicados.expediente_del_envio(request.user, clave_envio, huella_envio)
        except ValidationError as e:
            repetido, error_envio = None, e
        if repetido is not None:
            repetido._envio_repetido = True
            return _respuesta_registro(request, repetido, es_ajax)
        if error_envio is not None:
            form.add_error(None, error_envio)
        elif form.is_valid():
            datos = _datos_del_registro(request, form, clave_envio, huella_envio)
            try:
                exp = servicios.registrar_solicitud(request.user, datos)
            except ValidationError as e:
                _anotar_errores(form, e.error_list)
            else:
                return _respuesta_registro(request, exp, es_ajax)
        else:
            # U24: aunque falten datos básicos, se señala también lo demás que ya se puede revisar.
            datos = _datos_del_registro(request, form, clave_envio, huella_envio)
            if datos is not None:
                _anotar_errores(form, servicios.revisar_captura(datos).errores, solo_nuevos=True)
        if es_ajax:
            return _respuesta_errores_registro_ajax(form)
        for err_gen in form.non_field_errors():
            messages.error(request, err_gen)
        for mensajes in getattr(form, "errores_captura", {}).values():  # sin JavaScript van en el aviso general
            for m in mensajes:
                messages.error(request, m)
    else:
        form = RegistroSolicitudForm(initial={"ejercicio": request.GET.get("ejercicio")}, delegacion=request.user.unidad)
    return render(request, "recepcion/registrar.html", _contexto_registro(request, form))


@login_required
@require_POST
def campos_registro(request):
    """Actualiza el formulario y la lista de requisitos al cambiar programa, tipo de persona, modalidad o refrendo."""
    if request.user.tipo_unidad != TipoUnidad.DELEGACION:
        raise PermissionDenied("Solo la Delegación registra solicitudes en ventanilla.")
    datos, recuperado = request.POST, None
    if request.POST.get("recuperar_folio"):  # U50: confirmó «Usar estos datos» en la vista previa del registro anterior
        try:
            datos, antecedente, captura = continuidad.formulario_recuperado(
                request.user, _ejercicio_del_registro(request), request.POST)
            recuperado = {"folio": antecedente["folio"], "anio": antecedente["anio"], "avisos": captura.avisos}
        except ValidationError as e:
            recuperado = {"error": " ".join(_mensajes_error(e))}
    form = RegistroSolicitudForm(initial=datos.dict(), delegacion=request.user.unidad)
    return render(request, "recepcion/registrar.html",
                  {**_contexto_registro(request, form, fuente_datos=datos), "antecedente_recuperado": recuperado})


def _ejercicio_del_registro(request):
    pk = _pk_entero(request.POST.get("ejercicio"))
    return Ejercicio.objects.select_related("programa").filter(pk=pk).first() if pk else None


@login_required
def colonias_por_cp_view(request):
    """Devuelve las colonias del catálogo local SEPOMEX para un código postal del Estado de México (A-03)."""
    cp = (request.GET.get("cp") or "").strip()
    return JsonResponse(formularios_dinamicos.colonias_por_cp(cp))


@login_required
def delegacion_de_municipio(request):
    """Fragmento HTMX: qué Delegación atiende el municipio elegido."""
    pk_m = _pk_entero(request.GET.get("municipio"))
    m = Municipio.objects.select_related("delegacion").filter(pk=pk_m).first() if pk_m else None
    return render(request, "recepcion/_delegacion_municipio.html", {"municipio": m, "delegacion": request.user.unidad})


@login_required
def buscar_delegacion_municipio(request):
    """Fragmento HTMX del buscador «¿El predio está en otro municipio?» (A-05, P-73, S-2).

    Muestra la Delegación correspondiente (con dirección, teléfono y horario) sin permitir registrar.
    """
    from django.utils.html import escape

    q = (request.GET.get("q") or "").strip()
    if len(q) < 2:
        return HttpResponse(
            '<div class="text-secondary">Escriba al menos 2 letras del nombre del municipio.</div>'
        )
    coincidencias = list(
        Municipio.objects.select_related("delegacion")
        .filter(nombre__icontains=q)
        .order_by("nombre")[:10]
    )
    if not coincidencias:
        return HttpResponse(
            f'<div class="text-secondary">No se encontraron municipios con «{escape(q)}».</div>'
        )
    partes = ['<div class="list-group list-group-flush">']
    for m in coincidencias:
        if m.delegacion_id and m.delegacion_id == request.user.unidad_id:
            partes.append(
                f'<div class="list-group-item px-2 py-2 bg-white">'
                f'<div class="fw-semibold text-success">{escape(m.nombre)} — {escape(m.delegacion.nombre)}</div>'
                f'<div>Este municipio sí pertenece a su Delegación: puede elegirlo directamente en la lista de arriba.</div>'
                f'</div>'
            )
        elif m.delegacion:
            dom = escape(m.delegacion.domicilio or m.delegacion.sede or "Consulte directorio PROBOSQUE")
            tel = escape(m.delegacion.telefono or "S/N")
            partes.append(
                f'<div class="list-group-item px-2 py-2 bg-white">'
                f'<div class="fw-semibold">{escape(m.nombre)} — {escape(m.delegacion.nombre)}</div>'
                f'<div><strong>Dirección:</strong> {dom}</div>'
                f'<div><strong>Teléfono:</strong> {tel} · <strong>Horario:</strong> lunes a viernes de 9:00 a 17:00 h.</div>'
                f'<div class="text-danger mt-1">No se puede registrar en {escape(request.user.unidad.nombre)}: '
                f'la persona solicitante debe acudir a esa Delegación.</div>'
                f'</div>'
            )
        else:
            partes.append(
                f'<div class="list-group-item px-2 py-2 bg-white">'
                f'<div class="fw-semibold">{escape(m.nombre)}</div>'
                f'<div class="text-danger">Sin Delegación asignada en el catálogo.</div>'
                f'</div>'
            )
    partes.append("</div>")
    return HttpResponse("".join(partes))


@login_required
@require_POST
def antecedentes_registro(request):
    """Fragmento HTMX: registros de años anteriores del programa que coinciden con la búsqueda (U50).

    Va por POST para que la CURP, el nombre o el folio no queden en la dirección ni en los registros del servidor."""
    if request.user.tipo_unidad != TipoUnidad.DELEGACION:
        raise PermissionDenied("Solo la Delegación registra solicitudes en ventanilla.")
    ej = _ejercicio_del_registro(request)
    ctx = {"ejercicio": ej, "antecedentes": [], "texto": (request.POST.get("buscar_antecedente") or "").strip()}
    if ej is not None:
        pk_mod = _pk_entero(request.POST.get("modalidad"))
        mod = ej.modalidades.filter(pk=pk_mod).first() if pk_mod else None
        try:
            ctx["antecedentes"], ctx["hay_mas"] = continuidad.buscar(request.user, ej, ctx["texto"], modalidad=mod)
        except ValidationError as e:
            ctx["error"] = " ".join(_mensajes_error(e))
    return render(request, "recepcion/_antecedentes.html", ctx)


@login_required
@require_POST
def antecedente_vista(request):
    """Fragmento HTMX: los datos que se recuperarían del registro anterior elegido, antes de confirmar (U50)."""
    if request.user.tipo_unidad != TipoUnidad.DELEGACION:
        raise PermissionDenied("Solo la Delegación registra solicitudes en ventanilla.")
    ej = _ejercicio_del_registro(request)
    try:
        if ej is None:
            raise ValidationError("Elija el programa antes de recuperar los datos.")
        ctx = continuidad.vista_previa(request.user, ej, request.POST)
    except ValidationError as e:
        ctx = {"error": " ".join(_mensajes_error(e))}
    return render(request, "recepcion/_antecedente_vista.html", ctx)


@login_required
@require_POST
def poligono_vista_previa_registro(request):
    """Valida el archivo de polígono elegido en Documentos y devuelve su GeoJSON, superficie y avisos (Paso 13)."""
    if request.user.tipo_unidad != TipoUnidad.DELEGACION:
        raise PermissionDenied("Solo la Delegación registra solicitudes en ventanilla.")
    archivo = request.FILES.get("archivo")
    if archivo is None:
        return JsonResponse({"ok": False, "errores": ["Elija un archivo de polígono (.geojson, .kml o .zip)."]}, status=400)
    from nucleo import archivos as nucleo_archivos, reglas as nucleo_reglas
    from nucleo.models import Ejercicio

    try:
        nucleo_archivos.exigir_formato(archivo, [".geojson", ".json", ".kml", ".zip"], "Polígono del predio")
        geom, origen = geometria.leer_archivo(archivo)
        geometria.revisar_validez(geom)
    except ValidationError as err:
        return JsonResponse({"ok": False, "errores": _mensajes_error(err)}, status=400)

    pk_mun = _pk_entero(request.POST.get("municipio"))
    mun = Municipio.objects.select_related("delegacion").filter(pk=pk_mun).first() if pk_mun else None
    ubicacion = ""
    aviso = ""
    if mun is not None:
        try:
            ubicacion, aviso = geometria.validar_ubicacion_delegacion(geom, mun)
        except ValidationError as err:
            return JsonResponse({"ok": False, "errores": _mensajes_error(err)}, status=400)

    sup_ha = geometria.superficie_ha(geom)
    pk_ej = _pk_entero(request.POST.get("ejercicio"))
    ej = Ejercicio.objects.select_related("programa").filter(pk=pk_ej).first() if pk_ej else None
    if ej is not None and ej.programa.usa_poligono:
        pk_mod = _pk_entero(request.POST.get("modalidad"))
        mod = ej.modalidades.filter(pk=pk_mod).first() if pk_mod else None
        rango = nucleo_reglas.rango_superficie(ej, mod)
        min_ha = rango.get("minima_ha")
        excl = bool(rango.get("minima_exclusiva"))
        if min_ha is not None and (sup_ha <= min_ha if excl else sup_ha < min_ha):
            num_txt = f" (ROP {rango['numeral']})" if rango.get("numeral") else ""
            op_txt = "mayor a" if excl else "de al menos"
            return JsonResponse({
                "ok": False,
                "errores": [
                    f"La superficie del polígono ({sup_ha} ha) es menor al mínimo permitido "
                    f"({op_txt} {min_ha} ha{num_txt})."
                ],
            }, status=400)

    return JsonResponse({
        "ok": True,
        "origen": origen,
        "superficie_ha": float(sup_ha),
        "ubicacion": ubicacion,
        "aviso": aviso,
        "geojson": {
            "type": "Feature",
            "properties": {"superficie_ha": float(sup_ha), "ubicacion": ubicacion},
            "geometry": json.loads(geom.geojson),
        },
    })


@login_required
def municipio_geojson(request, pk):
    """GeoJSON del municipio seleccionado para marcarlo en el mapa al registrar la solicitud."""
    m = get_object_or_404(Municipio.objects.select_related("delegacion"), pk=pk)
    corresponde = m.delegacion_id == request.user.unidad_id if request.user.tipo_unidad == TipoUnidad.DELEGACION else True
    return JsonResponse({
        "type": "Feature",
        "geometry": json.loads(m.geom.geojson),
        "properties": {
            "id": m.pk,
            "nombre": m.nombre,
            "delegacion": m.delegacion.nombre if m.delegacion else "Sin asignar",
            "corresponde": corresponde,
        },
    })


# ----------------------------------------------------------------------------- expediente
@login_required
def expediente(request, folio):
    return _pagina_expediente(request, _expediente(request, folio), request.GET.get("pestana", "solicitud"))


@login_required
def fo_pb_502_pdf(request, folio):
    """Genera el formato FO-PB-502 del expediente; si el número interior va vacío, imprime «S/N» (DEC-2, Paso 08)."""
    from django.http import HttpResponse
    from django.template.loader import render_to_string
    from django.utils import timezone
    from nucleo import acuses

    exp = _expediente(request, folio)
    if not formularios_dinamicos.config_programa(exp.ejercicio).get("requiere_fo_pb_502", True):
        # PEG no usa el Registro de Información FO-PB-502 (su Solicitud Única propia no lo pide).
        raise Http404(f"{exp.programa.nombre} no usa el formato FO-PB-502.")
    f502 = (exp.datos_solicitud or {}).get("fo_pb_502") or {}
    num_int = (f502.get("dom_num_int") or "").strip() or "S/N"
    html = render_to_string("recepcion/pdf/fo_pb_502.html", {
        "exp": exp,
        "f502": f502,
        "numero_interior": num_int,
        "fecha_local": timezone.localtime(exp.fecha_recepcion),
    })
    pdf_bytes = acuses._pdf(html)
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    disp = "attachment" if request.GET.get("descargar") else "inline"
    resp["Content-Disposition"] = f'{disp}; filename="FO-PB-502_{exp.folio}.pdf"'
    return resp


@login_required
def solicitud_generada_pdf(request, folio):
    """Genera el documento de Solicitud del programa (con todos los datos y checklist) o la Declaratoria (A-09)."""
    from django.http import HttpResponse
    from django.template.loader import render_to_string
    from nucleo import acuses

    from .solicitud_pdf import FormatoSolicitudNoDisponible, contexto_solicitud_pdf

    exp = _expediente(request, folio)
    solo_decl = request.GET.get("doc") == "declaratoria"
    try:
        ctx = contexto_solicitud_pdf(exp, solo_declaratoria=solo_decl)
    except FormatoSolicitudNoDisponible as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain; charset=utf-8")
    html = render_to_string("recepcion/pdf/solicitud_generada.html", ctx)
    pdf_bytes = acuses._pdf(html)
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    disp = "attachment" if request.GET.get("descargar") else "inline"
    prefijo = "Declaratoria" if solo_decl else f"Solicitud_{exp.ejercicio.programa.clave}"
    resp["Content-Disposition"] = f'{disp}; filename="{prefijo}-{exp.folio}.pdf"'
    return resp


def _info_documento_generado(exp, clave_requisito):
    """Devuelve ``(es_generado, url_pdf, nombre_pdf)`` para un requisito generado por el sistema (A-09)."""
    from convocatorias.documentos_formato import tipo_documento_generado

    tipo_gen = tipo_documento_generado(exp.ejercicio.programa.clave, clave_requisito)
    if not tipo_gen:
        return False, "", ""
    if tipo_gen == "FO-PB-502":
        return True, reverse("recepcion:fo_pb_502_pdf", args=[exp.folio]), f"FO-PB-502_{exp.folio}.pdf"
    if tipo_gen == "DECLARATORIA":
        return (
            True,
            reverse("recepcion:solicitud_generada_pdf", args=[exp.folio]) + "?doc=declaratoria",
            f"Declaratoria_{exp.folio}.pdf",
        )
    return True, reverse("recepcion:solicitud_generada_pdf", args=[exp.folio]), f"Solicitud_Unica_{exp.folio}.pdf"


def _enriquecer_revision(exp, rev, *, puede_editar=False, puede_autoriz=False):
    from convocatorias.documentos_formato import claves_sin_archivo_registro, texto_requisito_para_persona

    rev.texto_persona = texto_requisito_para_persona(rev.requisito, exp.tipo_persona)
    es_gen, url_gen, nom_gen = _info_documento_generado(exp, rev.requisito.clave)
    rev.es_generado_sistema = es_gen
    rev.url_generado = url_gen
    rev.nombre_generado = nom_gen
    sin_archivo_auto = rev.requisito.clave in claves_sin_archivo_registro(exp.ejercicio.programa.clave)
    ya_cubierto = rev.estado == EstadoRevision.ENTREGADO and (
        bool(rev.documento_id)
        or rev.en_archivo_probosque
        or not rev.requisito.requiere_documento
        or sin_archivo_auto
    )
    # U09 (RU-02): una fila generada se revisa solo mientras no esté entregada (expedientes anteriores o un faltante
    # explícito); entregada, el documento lo produce el sistema y no se corrige desde aquí.
    gen_entregado = es_gen and rev.estado == EstadoRevision.ENTREGADO
    # U11: mientras no se reenvíe, la respuesta a una observación de la Dirección se puede completar o corregir.
    rev.por_resolver = rev.observacion_por_resolver if exp.estado.clave == "faltantes" else None
    rev.respuesta = getattr(rev.por_resolver, "respuesta", None) if rev.por_resolver else None
    rev.puede_revisar_fila = bool(
        puede_editar and ((not gen_entregado and (not ya_cubierto or puede_autoriz)) or rev.por_resolver))
    return rev


def _pagina_expediente(request, exp, pestana, form_poligono=None, errores_poligono=None):
    """Página del expediente en la pestaña pedida. ``form_poligono`` y ``errores_poligono`` vienen de un registro de
    polígono rechazado: la pestaña Ubicación se vuelve a pintar con lo capturado (incluido el dibujo) y el aviso junto
    al formulario, en lugar de redirigir y perderlo (P-48)."""
    if pestana == "ubicacion" and not exp.programa.usa_poligono:
        pestana = "solicitud"
    contexto = contexto_expediente(request, exp)
    from nucleo.extensiones import PESTANAS_EXPEDIENTE

    pestanas = [p for p in PESTANAS if p[0] != "ubicacion" or exp.programa.usa_poligono]
    extra = {p["clave"]: p for p in PESTANAS_EXPEDIENTE}
    # Las pestañas de otros módulos van antes de «Documentos y acuses».
    pestanas[-3:-3] = [(p["clave"], p["nombre"]) for p in PESTANAS_EXPEDIENTE]
    bloqueadas = pestanas_bloqueadas(exp, PESTANAS_EXPEDIENTE)
    if pestana not in {c for c, _ in pestanas}:
        pestana = "solicitud"
    if pestana in bloqueadas:
        nombre = dict(pestanas)[pestana]
        contexto["aviso_pestana_bloqueada"] = (
            f"La pestaña «{nombre}» se abre cuando la solicitud llegue a «{bloqueadas[pestana].nombre}»."
        )
        pestana = "solicitud"
    if pestana in extra:
        contexto["plantilla_pestana"] = extra[pestana]["plantilla"]
        contexto.update(extra[pestana]["contexto"](request, exp))
    contexto.update({
        "pestana": pestana, "pestanas": pestanas, "pestanas_bloqueadas": bloqueadas,
        "pestanas_vista": [
            {"clave": c, "nombre": n, "abre_en": bloqueadas[c].nombre if c in bloqueadas else ""} for c, n in pestanas
        ],
    })
    from nucleo import correcciones as srv_corr

    etapa_pestana = srv_corr.PESTANA_A_ETAPA.get(pestana)
    contexto["etapa_correccion_actual"] = etapa_pestana
    contexto["etapa_correccion_cerrada"] = bool(etapa_pestana and srv_corr.etapa_cerrada(exp, etapa_pestana))
    contexto["autorizacion_correccion_activa"] = (
        srv_corr.autorizacion_vigente(exp, etapa_pestana) if etapa_pestana else None
    )
    contexto["solicitud_correccion_pendiente"] = (
        srv_corr.solicitud_pendiente(exp, etapa_pestana) if etapa_pestana else None
    )
    contexto["pasos_por_revisar"] = srv_corr.pasos_por_revisar_de(exp)
    if pestana == "ubicacion":
        contexto["form_poligono"] = form_poligono or PoligonoForm(expediente=exp)
        contexto["errores_poligono"] = errores_poligono or []
        filas = [{"tipo": "poligono", "p": p, "fecha": p.registrado_en} for p in contexto["poligonos"]]
        filas += [dict(f, tipo="terreno") for f in servicios.historial_terreno_declarado(exp)]
        contexto["historial_poligonos"] = sorted(filas, key=lambda f: f["fecha"], reverse=True)
        contexto["permite_prestador_rfn"] = formularios_dinamicos.permite_prestador_externo(exp.ejercicio)
        doc_terreno = servicios.documento_terreno_de(exp)
        visita_act = servicios.visita_actual(exp)
        contexto["doc_terreno"] = doc_terreno
        contexto["problema_base_visita"] = servicios.problema_base_visita(exp)
        contexto["cfg_visita"] = formularios_dinamicos.config_visita_campo(exp.ejercicio)
        contexto["visita_actual"] = visita_act
        contexto["estado_visita"] = ESTADOS_VISITA[estado_visita(exp)[0]]
        contexto["visitas_campo"] = list(exp.visitas_campo.select_related("tecnico", "poligono", "asignada_por", "registrada_por"))
        contexto["form_terreno"] = TerrenoDeclaradoForm(auto_id="id_terreno_%s")
        contexto["form_asignar_visita"] = AsignarTecnicoForm(expediente=exp, auto_id="id_visita_%s")
        if visita_act and visita_act.estado == EstadoVisita.ASIGNADA:
            contexto["form_reasignar_visita"] = ReasignarTecnicoForm(expediente=exp, auto_id="id_reasig_%s")
            contexto["form_resultado_visita"] = ResultadoVisitaForm(auto_id="id_resvis_%s")
    if pestana == "documentos":
        from nucleo.expediente_digital import (
            arbol_expediente,
            nombre_archivo_documento,
            nombre_explicito_documento,
        )

        docs_lista = list(
            exp.documentos.select_related("registrado_por", "unidad", "requisito", "expediente__ejercicio__programa")
            .order_by("fecha_entrega", "id")
        )
        for doc in docs_lista:
            doc.nombre_explicito = nombre_explicito_documento(doc)
            doc.nombre_archivo_explicito = nombre_archivo_documento(doc)
        contexto["documentos_expediente"] = docs_lista

        arbol = arbol_expediente(exp, para_portal=False)
        docs_unificados = []
        etapa_por_acuse = {}
        for grupo in arbol:
            for elem in grupo["elementos"]:
                item = dict(elem)
                item["etapa_nombre"] = grupo["nombre"]
                item["etapa_carpeta"] = grupo["carpeta"]
                if item.get("categoria") == "Acuse":
                    etapa_por_acuse[item.get("id")] = grupo["nombre"]
                else:
                    docs_unificados.append(item)
        acuses_lista = list(exp.acuses.select_related("emitido_por", "unidad").order_by("fecha_hora", "id"))
        for ac in acuses_lista:
            ac.etapa_nombre = etapa_por_acuse.get(ac.pk, "")
        contexto["expediente_digital_etapas"] = arbol
        contexto["documentos_unificados"] = docs_unificados
        contexto["acuses_expediente"] = acuses_lista
    if pestana == "trazabilidad":
        from nucleo.trazabilidad import historial_expediente

        filas = historial_expediente(exp)
        registro = request.GET.get("registro", "")
        contexto["registros_traza"] = sorted({f["registro"] for f in filas})
        contexto["registro_traza"] = registro
        from django.core.paginator import Paginator

        elegidas = [f for f in filas if not registro or f["registro"] == registro]
        pagina = Paginator(elegidas, 25).get_page(request.GET.get("pagina"))
        contexto["traza"] = pagina
        contexto["traza_total"] = len(elegidas)
    from nucleo import tareas

    contexto.update(tareas.contexto_regreso(request, exp))
    entrega = (tareas.envios_propios(request.user).filter(expediente=exp)
               .select_related("acuse", "estado_destino").order_by("-fecha_hora", "-pk").first())
    if entrega:
        contexto.update(entrega=entrega, accion_entrega=tareas.ENTREGAS[entrega.tipo])
    return render(request, "recepcion/expediente.html", contexto)


def contexto_expediente(request, exp):
    usuario = request.user
    es_delegacion = usuario.tipo_unidad == TipoUnidad.DELEGACION
    es_direccion = usuario.tipo_unidad == TipoUnidad.DIRECCION
    from nucleo import correcciones as srv_corr
    from nucleo.models import EtapaCorreccion

    puede_req_normal = es_delegacion and exp.estado.clave in servicios.ESTADOS_EDITABLES_DELEGACION
    puede_req_autoriz = es_delegacion and srv_corr.autorizacion_vigente(exp, EtapaCorreccion.REQUISITOS) is not None
    puede_editar_req = puede_req_normal or puede_req_autoriz
    todas_revisiones = list(servicios.revisiones_de_recepcion(exp).select_related("requisito", "documento"))
    revisiones = [
        _enriquecer_revision(exp, rev, puede_editar=puede_editar_req, puede_autoriz=puede_req_autoriz)
        for rev in todas_revisiones
        if rev.estado != EstadoRevision.NO_APLICA
    ]
    puede_pol_normal = es_delegacion and exp.estado.clave in servicios.ESTADOS_POLIGONO and exp.programa.usa_poligono
    puede_pol_autoriz = (
        es_delegacion and exp.programa.usa_poligono
        and srv_corr.autorizacion_vigente(exp, EtapaCorreccion.UBICACION) is not None
    )
    pasos = pasos_expediente(usuario, exp)  # una sola consulta para el botón y las demás tareas (U29)
    return {
        "exp": exp,
        "revisiones": revisiones,
        "resumen": {e: sum(1 for r in todas_revisiones if r.estado == e) for e in EstadoRevision.values},
        "problemas_envio": servicios.problemas_para_enviar(exp),
        "puede_editar_requisitos": puede_editar_req,
        "puede_enviar": es_delegacion and exp.transiciones_posibles(usuario).filter(destino__clave="enviada_direccion").exists(),
        "puede_validar": es_direccion and exp.transiciones_posibles(usuario).filter(destino__clave="validada").exists(),
        "puede_poligono": puede_pol_normal or puede_pol_autoriz,
        "transiciones_motivo": [t for t in exp.transiciones_posibles(usuario) if t.requiere_motivo],
        "poligonos": list(exp.poligonos.select_related("registrado_por", "prestador")),
        # U10: la visita es corrección (con motivo) solo si hay un levantamiento verificado, no una base declarada.
        "levantamiento_verificado": servicios.levantamiento_verificado(exp) if exp.programa.usa_poligono else None,
        "validaciones": list(exp.validaciones.prefetch_related("faltantes__requisito",
                                                               "observaciones_requisitos__revision__requisito",
                                                               "observaciones_requisitos__respuesta__resuelta_por")),
        "aviso": servicios.aviso_vigente(exp) if exp.estado.clave == "faltantes" else None,
        "correo_para_avisar": correo.correo_de(exp) if correo.hay_servidor() else "",
        "medios_notificacion": MedioNotificacion.choices,
        "limite_recepcion": servicios.plazo_recepcion(exp),
        "vigencia_refrendo": servicios.vigencia_refrendo(exp) if exp.es_refrendo else None,
        "eventos": exp.eventos.select_related("usuario", "unidad", "acuse", "estado_origen", "estado_destino")
        .order_by("fecha_hora", "id"),     # cronológico; en un mismo instante, el orden en que se registraron (P-23)
        "es_delegacion": es_delegacion,
        "es_direccion": es_direccion,
        "siguiente_paso": pasos[0] if pasos and pasos[0]["permitido"] else None,
        "otros_pasos": pasos[1:] if pasos and pasos[0]["permitido"] else pasos,
        "riel_etapas": riel_etapas(exp.estado),
        "sin_poligono": exp.programa.usa_poligono and not any(p.vigente for p in exp.poligonos.all()),
        "consistencia_datos": formularios_dinamicos.validar_consistencia_expediente(exp),
        "cfg_programa": formularios_dinamicos.config_programa(exp.ejercicio),
        "claves_con_vigencia": set(formularios_dinamicos.config_programa(exp.ejercicio).get("requisitos_con_vigencia", [])),
    }


# ----------------------------------------------------------------------------- HU-1.2
@login_required
@require_POST
def revisar_requisito(request, folio, pk):
    exp = _expediente(request, folio)
    revision = get_object_or_404(servicios.revisiones_de_recepcion(exp).select_related("requisito"), pk=pk)
    form = RevisionForm(request.POST, request.FILES)
    error = None
    if form.is_valid():
        d = form.cleaned_data
        try:
            servicios.revisar_requisito(request.user, revision, d["estado"], archivo=d.get("archivo"),
                                        en_archivo_probosque=d["en_archivo_probosque"],
                                        fecha_documento=d.get("fecha_documento"), observaciones=d["observaciones"],
                                        aclaracion=d["aclaracion"])
        except (ValidationError, PermissionDenied) as e:
            error = " ".join(_mensajes_error(e))
        revision.refresh_from_db()
    else:
        error = "Revise los datos: " + "; ".join(f"{k}: {' '.join(v)}" for k, v in form.errors.items())
    contexto = contexto_expediente(request, exp)
    if error is None and revision.estado == EstadoRevision.NO_APLICA:
        from django.http import HttpResponse

        respuesta = HttpResponse("")
        respuesta["HX-Trigger"] = "requisitos-actualizados"
        return respuesta
    from nucleo import correcciones as srv_corr
    from nucleo.models import EtapaCorreccion

    puede_autoriz = (
        request.user.tipo_unidad == TipoUnidad.DELEGACION
        and srv_corr.autorizacion_vigente(exp, EtapaCorreccion.REQUISITOS) is not None
    )
    _enriquecer_revision(
        exp, revision, puede_editar=contexto["puede_editar_requisitos"], puede_autoriz=puede_autoriz,
    )
    contexto.update({"r": revision, "error_fila": error})
    respuesta = render(request, "recepcion/_fila_requisito.html", contexto)
    respuesta["HX-Trigger"] = "requisitos-actualizados"
    return respuesta


@login_required
def panel_envio(request, folio):
    exp = _expediente(request, folio)
    return render(request, "recepcion/_panel_envio.html", contexto_expediente(request, exp))


@login_required
@require_POST
def enviar(request, folio):
    exp = _expediente(request, folio)
    try:
        acuse = servicios.enviar_a_direccion(request.user, exp)
    except (ValidationError, PermissionDenied) as e:
        for m in _mensajes_error(e):
            messages.error(request, m)
        return redirect(reverse("recepcion:expediente", args=[folio]) + "?pestana=requisitos")
    messages.success(request, f"Expediente enviado a la Dirección el {servicios.fmt_fecha_hora(acuse.fecha_hora)}. "
                              f"Acuse {acuse.folio}.")
    return redirect(reverse("recepcion:expediente", args=[folio]) + "?pestana=documentos")


@login_required
@require_POST
def cambiar_con_motivo(request, folio):
    """Transiciones que piden motivo (por ejemplo, tener por desechada la solicitud)."""
    exp = _expediente(request, folio)
    try:
        t = exp.cambiar_estado(request.POST.get("destino", ""), request.user, motivo=request.POST.get("motivo", ""))
    except (ValidationError, PermissionDenied) as e:
        for m in _mensajes_error(e):
            messages.error(request, m)
    except Exception:  # destino inexistente
        messages.error(request, "Acción no reconocida.")
    else:
        messages.success(request, f"{t.accion}: hecho.")
    return redirect(reverse("recepcion:expediente", args=[folio]) + "?pestana=bitacora")


# ----------------------------------------------------------------------------- HU-1.3
@login_required
@require_POST
def registrar_poligono(request, folio):
    # W-51 (decisión del 10-dic): solo el técnico levanta el predio, desde /campo/; esta ruta ya no registra nada
    raise PermissionDenied("El polígono del predio lo levanta el técnico de campo en su visita (/campo/).")
    exp = _expediente(request, folio)
    form = PoligonoForm(request.POST, request.FILES, expediente=exp)
    destino = reverse("recepcion:expediente", args=[folio]) + "?pestana=ubicacion"

    def rechazar(mensajes):
        # P-48: se vuelve a pintar la pestaña con lo capturado y el aviso junto al formulario (antes se redirigía,
        # el aviso quedaba arriba de la página y se perdía el polígono dibujado).
        if request.FILES.get("archivo"):
            mensajes = list(mensajes) + ["Vuelva a elegir el archivo del polígono: el navegador no lo conserva al recargar."]
        messages.error(request, "El polígono no se registró: revise lo que falta en el formulario «Registrar polígono».")
        return _pagina_expediente(request, exp, "ubicacion", form_poligono=form, errores_poligono=mensajes)

    if not form.is_valid():
        return rechazar(list(form.non_field_errors()))
    d = form.cleaned_data
    try:
        if d.get("archivo"):
            geom, origen = geometria.leer_archivo(d["archivo"])
        else:
            geom, origen = geometria.leer_geojson_texto(d["dibujo"]), "dibujo"
        prestador = None
        if d["levantado_por"] == "prestador":
            prestador, _ = Persona.objects.get_or_create(
                rfn=d["prestador_rfn"], tipo=TipoPersonaGeneral.PRESTADOR, defaults={"nombre": d["responsable"]})
        pol = servicios.registrar_poligono(
            request.user, exp, geom, origen, d["levantado_por"], d["responsable"], d["fecha_levantamiento"],
            prestador=prestador, archivo=d.get("archivo"), motivo_cambio=d.get("motivo_cambio", ""),
            tecnico=d.get("tecnico"),
        )
    except (ValidationError, PermissionDenied) as e:
        return rechazar(_mensajes_error(e))
    messages.success(request, f"Polígono registrado: {pol.superficie_ha} ha ({pol.get_tipo_cambio_display().lower()}).")
    if pol.aviso:
        messages.warning(request, pol.aviso)
    return redirect(destino)


@login_required
@require_POST
def vista_previa_poligono(request, folio):
    """HU-1.3: lee el archivo elegido y devuelve el polígono y lo que resultaría al registrarlo, sin guardarlo."""
    exp = _expediente(request, folio)
    archivo = request.FILES.get("archivo")
    if archivo is None:
        return JsonResponse({"error": "Elija un archivo GeoJSON, KML o Shapefile en .zip."}, status=400)
    try:
        geom, _ = geometria.leer_archivo(archivo)
        datos = servicios.vista_previa_poligono(request.user, exp, geom)
    except (ValidationError, PermissionDenied) as e:
        return JsonResponse({"error": " ".join(_mensajes_error(e))}, status=400)
    return JsonResponse({"geometria": json.loads(geom.geojson), **datos})


@login_required
def poligonos_geojson(request, folio):
    exp = _expediente(request, folio)
    elementos = []
    for p in exp.poligonos.all():
        elementos.append({
            "type": "Feature", "geometry": json.loads(p.geom.geojson),
            "properties": {"id": p.pk, "vigente": p.vigente, "superficie_ha": float(p.superficie_ha),
                           "registrado": p.registrado_en.isoformat(), "tipo_cambio": p.get_tipo_cambio_display()},
        })
    municipio = exp.predio.municipio
    geom_decl, doc_decl = servicios.geometria_terreno_declarado(exp)
    terreno_declarado = None
    if geom_decl is not None:
        terreno_declarado = {
            "type": "Feature",
            "geometry": json.loads(geom_decl.geojson),
            "properties": {
                "nombre": doc_decl.nombre if doc_decl else "Terreno declarado",
                "superficie_ha": float(geometria.superficie_ha(geom_decl)),
            },
        }
    return JsonResponse({
        "poligonos": {"type": "FeatureCollection", "features": elementos},
        "terreno_declarado": terreno_declarado,
        "municipio": {"type": "Feature", "geometry": json.loads(municipio.geom.geojson),
                      "properties": {"nombre": municipio.nombre}},
    })


@login_required
@require_POST
def subir_terreno(request, folio):
    """Carga el archivo de terreno declarado (croquis, plano o polígono) en la pestaña Ubicación (HU-1.3)."""
    exp = _expediente(request, folio)
    destino = reverse("recepcion:expediente", args=[folio]) + "?pestana=ubicacion"
    form = TerrenoDeclaradoForm(request.POST, request.FILES)
    if not form.is_valid():
        for errores in form.errors.values():
            for m in errores:
                messages.error(request, m)
        return redirect(destino)
    try:
        servicios.subir_terreno_declarado(
            request.user, exp, form.cleaned_data["archivo"], form.cleaned_data.get("descripcion", ""),
        )
    except (ValidationError, PermissionDenied) as e:
        for m in _mensajes_error(e):
            messages.error(request, m)
    else:
        messages.success(request, "Archivo del terreno declarado cargado. La visita lo usa como referencia; la medición oficial es la del técnico.")
    return redirect(destino)


@login_required
@require_POST
def asignar_visita(request, folio):
    """Asigna un técnico del catálogo para la visita de campo (HU-1.3, Cambio 1)."""
    exp = _expediente(request, folio)
    destino = reverse("recepcion:expediente", args=[folio]) + "?pestana=ubicacion"
    form = AsignarTecnicoForm(request.POST, expediente=exp)
    if not form.is_valid():
        for errores in form.errors.values():
            for m in errores:
                messages.error(request, m)
        return redirect(destino)
    d = form.cleaned_data
    try:
        visita = servicios.asignar_tecnico(request.user, exp, d["tecnico"], d["fecha_programada"], d["lugar_reunion"])
    except (ValidationError, PermissionDenied) as e:
        for m in _mensajes_error(e):
            messages.error(request, m)
    else:
        messages.success(
            request,
            f"Visita de campo asignada a {visita.tecnico.nombre} para el {visita.fecha_programada:%d/%m/%Y}.",
        )
    return redirect(destino)


@login_required
@require_POST
def reasignar_visita(request, folio, pk):
    """Reasigna el técnico de una visita de campo pendiente (HU-1.3, Cambio 1)."""
    exp = _expediente(request, folio)
    visita = get_object_or_404(VisitaCampo, pk=pk, expediente=exp)
    destino = reverse("recepcion:expediente", args=[folio]) + "?pestana=ubicacion"
    form = ReasignarTecnicoForm(request.POST, expediente=exp)
    if not form.is_valid():
        for errores in form.errors.values():
            for m in errores:
                messages.error(request, m)
        return redirect(destino)
    d = form.cleaned_data
    try:
        servicios.reasignar_tecnico(
            request.user, visita, d["tecnico"], d["motivo"],
            fecha_programada=d.get("fecha_programada"), lugar_reunion=d.get("lugar_reunion"),
        )
    except (ValidationError, PermissionDenied) as e:
        for m in _mensajes_error(e):
            messages.error(request, m)
    else:
        messages.success(request, f"Visita de campo reasignada a {d['tecnico'].nombre}.")
    return redirect(destino)


@login_required
@require_POST
def registrar_resultado_visita(request, folio, pk):
    """Registra el resultado de la visita de campo y el polígono levantado por el técnico (HU-1.3, Cambio 1)."""
    # W-51 (decisión del 10-dic): solo el técnico levanta el predio, desde /campo/; esta ruta ya no registra nada
    raise PermissionDenied("El polígono del predio lo levanta el técnico de campo en su visita (/campo/).")
    exp = _expediente(request, folio)
    visita = get_object_or_404(VisitaCampo, pk=pk, expediente=exp)
    destino = reverse("recepcion:expediente", args=[folio]) + "?pestana=ubicacion"
    form = ResultadoVisitaForm(request.POST, request.FILES)
    if not form.is_valid():
        for errores in form.errors.values():
            for m in errores:
                messages.error(request, m)
        return redirect(destino)
    d = form.cleaned_data
    geom, origen = None, "dibujo"
    try:
        if d.get("archivo_poligono"):
            geom, origen = geometria.leer_archivo(d["archivo_poligono"])
        elif d.get("dibujo"):
            geom, origen = geometria.leer_geojson_texto(d["dibujo"]), "dibujo"
        visita = servicios.registrar_resultado_visita(
            request.user, visita, d["fecha_realizada"], d["resultado"],
            geom=geom, origen=origen, archivo_poligono=d.get("archivo_poligono"),
            minuta=d.get("minuta"), motivo_cambio=d.get("motivo_cambio", ""),
            observaciones=d.get("observaciones", ""),
        )
    except (ValidationError, PermissionDenied) as e:
        for m in _mensajes_error(e):
            messages.error(request, m)
    else:
        messages.success(request, f"Resultado de la visita registrado: {visita.get_resultado_display()}.")
    return redirect(destino)


@login_required
def minuta_visita(request, folio, pk):
    exp = _expediente(request, folio)
    visita = get_object_or_404(VisitaCampo, pk=pk, expediente=exp)
    if not visita.minuta:
        raise Http404
    return _entregar_archivo(visita.minuta, Path(visita.minuta.name).name)


@login_required
def archivo_poligono(request, folio, pk):
    exp = _expediente(request, folio)
    pol = get_object_or_404(Poligono, pk=pk, expediente=exp)
    if not pol.archivo:
        raise Http404
    return _entregar_archivo(pol.archivo, Path(pol.archivo.name).name)


# ----------------------------------------------------------------------------- HU-1.4
@login_required
def validar(request, folio):
    exp = _expediente(request, folio)
    contexto = contexto_expediente(request, exp)
    if not contexto["puede_validar"]:
        messages.warning(request, f"El expediente está «{exp.estado}»; no hay validación pendiente para su unidad.")
        return redirect(reverse("recepcion:expediente", args=[folio]) + "?pestana=validacion")
    if request.method == "POST":
        accion = request.POST.get("accion")
        marcados = request.POST.getlist("faltante")
        evaluacion = servicios.evaluar_para_validacion(exp)
        automaticos = [e for e in evaluacion if not e.valida]
        notas = {e.revision.pk: request.POST.get(f"observacion_{e.revision.pk}", "") for e in evaluacion}
        contexto["notas"] = notas
        contexto["marcados"] = {int(m) for m in marcados if str(m).isdigit()}
        aceptaciones = {e.revision.pk: request.POST.get(f"aceptacion_{e.revision.pk}", "") for e in evaluacion}
        contexto["aceptaciones"] = aceptaciones
        if accion == "validar" and (marcados or automaticos):
            messages.error(request, "Hay requisitos faltantes o no válidos: emita el aviso de faltantes.")
        elif accion == "faltantes" and not (marcados or automaticos):
            messages.error(request, "Marque al menos un requisito faltante para emitir el aviso.")
        else:
            try:
                val = servicios.validar_expediente(request.user, exp, marcados, request.POST.get("observaciones", ""),
                                                   observaciones_requisitos=notas, aceptaciones=aceptaciones)
            except (ValidationError, PermissionDenied) as e:
                for m in _mensajes_error(e):
                    messages.error(request, m)
            else:
                if val.resultado == ResultadoValidacion.VALIDADO:
                    messages.success(request, f"Expediente validado. Constancia {val.acuse.folio}.")
                else:
                    limite = f"{val.fecha_limite:%d/%m/%Y}" if val.fecha_limite else "sin plazo en las reglas"
                    messages.success(request, f"Aviso de faltantes {val.acuse.folio} emitido con fecha límite "
                                              f"{limite}; se notifica por conducto de "
                                              f"{exp.delegacion.nombre}.")
                return redirect(reverse("recepcion:expediente", args=[folio]) + "?pestana=validacion")
    from convocatorias.documentos_formato import texto_requisito_para_persona

    contexto["evaluacion"] = servicios.evaluar_para_validacion(exp)
    notas, marcados = contexto.get("notas", {}), contexto.get("marcados", set())
    filas_val = []
    respuestas = servicios.respuestas_por_resolver(exp)
    for e in contexto["evaluacion"]:
        respuesta = respuestas.get(e.revision.pk)
        if e.revision.estado == EstadoRevision.NO_APLICA and respuesta is None:
            continue
        es_gen, url_gen, nom_gen = _info_documento_generado(exp, e.revision.requisito.clave)
        filas_val.append({
            "e": e,
            "nota": notas.get(e.revision.pk, ""),
            "marcado": e.revision.pk in marcados,
            "texto_persona": texto_requisito_para_persona(e.revision.requisito, exp.tipo_persona),
            "es_generado_sistema": es_gen,
            "url_generado": url_gen,
            "nombre_generado": nom_gen,
            "respuesta": respuesta,
            "aceptacion": contexto.get("aceptaciones", {}).get(e.revision.pk, ""),
        })
    filas_val.sort(key=lambda f: f["respuesta"] is None)  # lo que se devolvió, primero
    contexto["filas"] = filas_val
    ant = continuidad.antecedente_por_verificar(exp)
    if ant:
        contexto.update({
            "antecedente": ant, "registro_digitalizado": continuidad.registro_digitalizado(exp),
            "resultados_cotejo": continuidad.RESULTADOS_COTEJO.items(),
            "evidencias_cotejo": continuidad.EVIDENCIAS_COTEJO.items(), "puntos_cotejo": continuidad.PUNTOS_COTEJO.items(),
        })
    from django.utils import timezone
    from nucleo import plazos

    venc = plazos.vencimiento(exp, "faltantes_direccion", fecha_evento=timezone.now())
    contexto["plazo_faltantes"] = venc.plazo if venc else None
    if venc and venc.tiene_fecha:
        contexto["limite_si_hoy"] = venc.vencimiento
    return render(request, "recepcion/validar.html", contexto)


@login_required
@require_POST
def resolver_antecedente(request, folio):
    """La Dirección asienta el cotejo del folio anterior que el sistema no tenía (U51.b, A11)."""
    exp = _expediente(request, folio)
    try:
        continuidad.resolver_antecedente(
            request.user, exp, request.POST.get("resultado", ""), evidencia=request.POST.get("evidencia", ""),
            puntos=request.POST.getlist("puntos"), motivo=request.POST.get("motivo", ""), archivo=request.FILES.get("archivo"))
    except ValidationError as e:
        for m in _mensajes_error(e):
            messages.error(request, m)
    else:
        messages.success(request, "Folio anterior resuelto. Ya puede validar el expediente.")
    return redirect("recepcion:validar", folio)


def _fecha_hora_notificacion(texto):
    """Fecha y hora capturadas en la pantalla («AAAA-MM-DDTHH:MM», hora del centro de México); obligatorias (W-77)."""
    from django.utils import timezone
    from django.utils.dateparse import parse_datetime

    valor = parse_datetime((texto or "").strip())
    if valor is None:
        raise ValidationError("Escriba la fecha y la hora en que se notificó a la persona solicitante.")
    return timezone.make_aware(valor) if timezone.is_naive(valor) else valor


@login_required
@require_POST
def notificar(request, folio):
    exp = _expediente(request, folio)
    aviso = servicios.aviso_vigente(exp)
    try:
        if aviso is None:
            raise ValidationError("No hay aviso de faltantes por notificar.")
        medio = request.POST.get("medio") or ""
        manda_correo = request.POST.get("enviar") == "correo" or (
            medio == MedioNotificacion.CORREO and not (request.POST.get("fecha_hora") or "").strip())
        if manda_correo:
            medio = MedioNotificacion.CORREO
        fecha_hora = None
        if not manda_correo:    # W-77: lo que se registra a mano lleva su fecha y hora; el correo lleva la de su envío
            fecha_hora = _fecha_hora_notificacion(request.POST.get("fecha_hora"))
        acuse = servicios.registrar_notificacion(request.user, aviso, medio=medio, fecha_hora=fecha_hora,
                                                 enviar_correo=manda_correo)
    except (ValidationError, PermissionDenied) as e:
        for m in _mensajes_error(e):
            messages.error(request, m)
    else:
        aviso.notificacion.refresh_from_db()
        enviado = f"Correo enviado a {dict(acuse.contenido['renglones'])['Correo electrónico']}. " if manda_correo else ""
        messages.success(request, f"{enviado}Notificación registrada el "
                                  f"{servicios.fmt_fecha_hora(aviso.notificacion.notificada_en)}. Acuse {acuse.folio}.")
    return redirect(reverse("recepcion:expediente", args=[folio]) + "?pestana=validacion")
