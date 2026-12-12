"""HU-2.2 · Dictamen jurídico: revisión de la documentación legal, acreditación de la propiedad o legal posesión del
predio y cotejo con el Listado de Personas Beneficiarias Incumplidas y con los predios con procedimiento o sanción.

El dictamen solo puede ser procedente si cada documento legal es válido, si se acredita la propiedad o legal posesión
del predio a nombre del titular, por la superficie que se apoya, vigente y sin conflicto (CC 8.1.1.2 fr. VII; 8.1.1.1
fr. VII), y si no hay coincidencias en los catálogos (8.1.1.1 fr. I, II, III y V). Al registrarlo se expide su documento
en PDF, adjunto al expediente (``documentos.emitir_juridico``).
"""
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from nucleo.models import Evento, TipoUnidad
from nucleo.trazabilidad import registra_usuario
from recepcion.models import EstadoRevision

from . import documentos
from .comun import completar_si_ya_hay_dos, datos_dictamen, exigir_acceso, exigir_unidad
from .models import DictamenJuridico, PersonaIncumplida, PredioSancionado, ResultadoJuridico

CONSULTAN_CATALOGO = (TipoUnidad.JURIDICA, TipoUnidad.DIRECCION, TipoUnidad.SECRETARIA_COMITE)


def puede_consultar_catalogo(usuario):
    """Quién abre el Listado de Personas Beneficiarias Incumplidas (la vista y los enlaces usan esta comprobación)."""
    return usuario.tipo_unidad in CONSULTAN_CATALOGO or usuario.is_superuser


def _normal(texto):
    texto = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return " ".join(texto.upper().split())


def _sujetos_a_cotejar(expediente):
    """M-13: toda persona que puede recibir el recurso o representar al titular (titular, persona beneficiaria
    en PEG, segunda persona beneficiaria, integrantes del comisariado y representante legal)."""
    sujetos = [{
        "rol": "Titular / persona solicitante",
        "rol_clave": "titular",
        "persona": expediente.solicitante,
        "nombre": expediente.solicitante.nombre,
        "curp": (expediente.solicitante.curp or "").strip().upper(),
        "rfc": (expediente.solicitante.rfc or "").strip().upper(),
    }]
    if expediente.persona_beneficiaria_id:
        ben = expediente.persona_beneficiaria
        sujetos.append({
            "rol": "Persona beneficiaria (Guardabosque)",
            "rol_clave": "beneficiaria",
            "persona": ben,
            "nombre": ben.nombre,
            "curp": (ben.curp or "").strip().upper(),
            "rfc": (ben.rfc or "").strip().upper(),
        })
    datos = expediente.datos_solicitud or {}
    seg = datos.get("segunda_beneficiaria") or {}
    seg_nom = " ".join(x for x in (seg.get("nombre", ""), seg.get("primer_apellido", ""), seg.get("segundo_apellido", "")) if x).strip()
    if seg_nom or seg.get("curp"):
        sujetos.append({
            "rol": "Segunda persona beneficiaria",
            "rol_clave": "segunda",
            "persona": None,
            "nombre": seg_nom,
            "curp": (seg.get("curp") or "").strip().upper(),
            "rfc": "",
        })
    com = datos.get("comisariado") or {}
    for etiq, pref in [("Presidente(a) del Comisariado", "presidente"), ("Secretario(a) del Comisariado", "secretario"),
                       ("Tesorero(a) del Comisariado", "tesorero")]:
        c_nom = " ".join(x for x in (com.get(f"{pref}_nombre", ""), com.get(f"{pref}_primer_apellido", ""),
                                     com.get(f"{pref}_segundo_apellido", "")) if x).strip()
        c_curp = (com.get(f"{pref}_curp") or "").strip().upper()
        if c_nom or c_curp:
            sujetos.append({"rol": etiq, "rol_clave": pref, "persona": None, "nombre": c_nom, "curp": c_curp, "rfc": ""})
    rep_nom = (expediente.solicitante.representante or "").strip()
    rep_curp = (datos.get("representante_curp") or "").strip().upper()
    if rep_nom or rep_curp:
        sujetos.append({"rol": "Representante legal", "rol_clave": "representante", "persona": None, "nombre": rep_nom, "curp": rep_curp, "rfc": ""})
    return sujetos


def cotejar(expediente):
    """Coincidencias de todos los sujetos (titular, beneficiaria, segunda beneficiaria, comisariado y representante)
    y del predio con los catálogos (M-13; automático; se muestra en pantalla)."""
    coincidencias = []
    activas = list(PersonaIncumplida.objects.filter(activa=True))
    vistos = set()
    for s in _sujetos_a_cotejar(expediente):
        s_nom = _normal(s["nombre"])
        s_curp = s["curp"]
        for p in activas:
            p_curp = (p.curp or "").strip().upper()
            curps_distintas = bool(s_curp and p_curp and s_curp != p_curp)
            criterio = None
            if s["persona"] is not None and p.persona_id == s["persona"].pk:
                criterio = "persona"
            elif s_curp and p_curp and p_curp == s_curp:
                criterio = "CURP"
            elif s["rfc"] and p.rfc and p.rfc.strip().upper() == s["rfc"]:
                criterio = "RFC"
            elif s_nom and _normal(p.nombre) == s_nom and not curps_distintas:
                # N-05: si hay CURP en ambos lados y no coinciden, manda la CURP (no es la misma persona).
                # Si solo coincide por nombre (falta alguna CURP), queda como aviso por posible homonimia.
                criterio = "nombre"
            if criterio and (p.pk, s["rol"]) not in vistos:
                vistos.add((p.pk, s["rol"]))
                es_bloqueante = criterio != "nombre"
                coincidencias.append({
                    "catalogo": "Listado de Personas Beneficiarias Incumplidas", "id": p.pk,
                    "clave": f"{p.pk}-{s['rol_clave']}", "nombre": p.nombre,
                    "coincide_por": criterio, "rol": s["rol"],
                    "bloqueante": es_bloqueante,
                    "nivel": "bloqueante" if es_bloqueante else "aviso",
                    "motivo": p.motivo, "fecha": p.fecha_inscripcion.isoformat(),
                    "fundamento": "8.1.1.1 inelegibles fr. I y II",
                })
    predio = expediente.predio
    for s in PredioSancionado.objects.filter(activo=True, reintegro_realizado=False).filter(
            Q(predio=predio) | Q(descripcion_predio__iexact=predio.folio)):
        coincidencias.append({
            "catalogo": "Predios con procedimiento o sanción", "id": s.pk, "nombre": s.descripcion_predio,
            "coincide_por": "predio", "bloqueante": True, "nivel": "bloqueante",
            "motivo": f"{s.get_tipo_display()}: {s.descripcion}", "fecha": s.fecha.isoformat(),
            "fundamento": "8.1.1.1 inelegibles fr. III y V",
        })
    return coincidencias


# ----------------------------------------------------------------------------- documentación legal
def documentos_legales(expediente):
    """Revisiones de los requisitos que son documento legal (los revisa la Unidad Jurídica; los que no aplican se
    listan como «no aplica», sin revisión)."""
    return list(expediente.revisiones.filter(requisito__es_documento_legal=True).select_related("requisito", "documento"))


def revisar_documentacion(expediente, documentacion=None, exigir_revision=False):
    """Revisión jurídica de cada documento legal: [{clave, texto, estado, valido, observacion}].

    ``documentacion``: {clave: {"valido": bool, "observacion": str}}. Sin ella, vale lo que la Dirección validó (los
    entregados y los que no aplican son válidos). Un documento no válido debe llevar su observación."""
    documentacion = documentacion or {}
    filas, sin_marcar, sin_observacion = [], [], []
    for r in documentos_legales(expediente):
        clave = r.requisito.clave
        estado = r.get_estado_display() + (" (archivo PROBOSQUE)" if r.en_archivo_probosque else "")
        if r.estado == EstadoRevision.NO_APLICA:
            filas.append({"clave": clave, "texto": r.requisito.titulo, "estado": estado, "valido": True, "aplica": False,
                          "observacion": ""})
            continue
        marca = documentacion.get(clave)
        if marca is None or marca.get("valido") is None:
            if exigir_revision:
                sin_marcar.append(clave)
            valido = r.estado == EstadoRevision.ENTREGADO
            observacion = ""
        else:
            valido = bool(marca["valido"])
            observacion = (marca.get("observacion") or "").strip()
        if not valido and not observacion and marca is not None:
            sin_observacion.append(clave)
        filas.append({"clave": clave, "texto": r.requisito.titulo, "estado": estado, "valido": valido, "aplica": True,
                      "observacion": observacion})
    if sin_marcar:
        raise ValidationError("Marque como válido o no válido cada documento legal: " + ", ".join(sin_marcar) + ".")
    if sin_observacion:
        raise ValidationError("Escriba por qué no es válido cada documento legal que marca así: " + ", ".join(sin_observacion) + ".")
    return filas


# ----------------------------------------------------------------------------- propiedad o legal posesión
def tipos_documento_propiedad(expediente=None):
    tipos = datos_dictamen()["propiedad"]["tipos_documento"]
    if expediente is None:
        return tipos
    return [t for t in tipos if not t.get("personas") or expediente.tipo_persona.clave in t["personas"]]


def config_propiedad(expediente):
    """B-09 · Fundamento, requisitos de propiedad, no litigio y superficie del programa (``datos/dictamen.json``)."""
    prop = datos_dictamen()["propiedad"]
    cfg = dict((prop.get("programas") or {}).get(expediente.programa.clave) or {})
    cfg.setdefault("fundamento", prop.get("fundamento", ""))
    cfg.setdefault("requisitos", (prop.get("requisitos") or {}).get(expediente.programa.clave, []))
    cfg.setdefault("no_litigio", "")
    cfg.setdefault("pide_superficie", bool(expediente.programa.usa_poligono))
    cfg.setdefault("tipo_por_requisito", {})
    return cfg


def fila_propiedad(expediente, legales):
    """B-09 · Renglón de la tabla de documentos legales donde va la revisión de la propiedad: el primer requisito de
    propiedad del programa que aplica a la solicitud."""
    claves = config_propiedad(expediente)["requisitos"]
    aplican = [r for r in legales if r.estado != "no_aplica"]
    for grupo in (aplican, legales):
        # si ninguno aplica (p. ej. PEG-REQ-02 «cumplido si obra en archivos de PROBOSQUE»), la propiedad se revisa
        # igual en el renglón de su requisito
        for clave in claves:
            for r in grupo:
                if r.requisito.clave == clave:
                    return r
    return None


def tipo_documento_precargado(expediente, legales):
    """B-09 · Tipo de documento según el requisito de propiedad entregado en el registro (si lo dice)."""
    mapa = config_propiedad(expediente)["tipo_por_requisito"]
    validos = {t["clave"] for t in tipos_documento_propiedad(expediente)}
    for r in legales:
        if r.estado != "no_aplica" and (r.documento_id or r.en_archivo_probosque):
            tipo = mapa.get(r.requisito.clave)
            if tipo in validos:
                return tipo
    return ""


def superficie_a_acreditar(expediente):
    """Superficie del polígono vigente; si no hay polígono, la solicitada."""
    poligono = expediente.poligonos.filter(vigente=True).first()
    if poligono is not None:
        return poligono.superficie_ha
    return expediente.superficie_solicitada_ha


def _decimal(valor):
    if valor in (None, ""):
        return None
    try:
        return Decimal(str(valor))
    except InvalidOperation:
        raise ValidationError("La superficie que ampara el documento debe ser un número de hectáreas.")


def evaluar_propiedad(expediente, datos, hoy=None):
    """Evalúa la acreditación de la propiedad o legal posesión. Devuelve los campos de propiedad del dictamen jurídico.

    ``datos``: tipo_documento, titular_documento, titular_coincide, superficie_documento_ha, vigente_hasta,
    sin_conflicto y, opcionales, numero_documento, fecha_documento y observaciones."""
    cfg = config_propiedad(expediente)
    if not datos:
        raise ValidationError(f"Registre la revisión de la propiedad o legal posesión del predio ({cfg['fundamento']}).")
    hoy = hoy or timezone.localdate()
    tipos = {t["clave"]: t for t in datos_dictamen()["propiedad"]["tipos_documento"]}
    tipo = tipos.get(datos.get("tipo_documento"))
    if tipo is None:
        raise ValidationError("Elija el documento con el que se acredita la propiedad o legal posesión del predio.")
    # B-09: el nombre del titular sale del expediente
    datos = {**datos, "titular_documento": (datos.get("titular_documento") or "").strip() or expediente.solicitante.nombre}
    if not tipo.get("requiere_vigencia"):
        datos["vigente_hasta"] = None
    if datos.get("titular_coincide") is None or datos.get("sin_conflicto") is None:
        raise ValidationError("Indique si el documento está a nombre del titular y si hay evidencia de conflicto.")
    motivos = []
    if tipo.get("personas") and expediente.tipo_persona.clave not in tipo["personas"]:
        motivos.append(f"el documento ({tipo['nombre']}) no corresponde a {expediente.tipo_persona.nombre.lower()}")
    titular_coincide = bool(datos["titular_coincide"])
    if not titular_coincide:
        motivos.append("el documento no está a nombre del titular de la solicitud")
    superficie_doc = _decimal(datos.get("superficie_documento_ha"))
    superficie_predio = superficie_a_acreditar(expediente)
    if not cfg["pide_superficie"]:
        # B-09: en programas sin superficie (PEG) no se pide ni se compara
        superficie_doc = superficie_predio = None
        suficiente = True
    elif superficie_doc is None:
        suficiente = False
        motivos.append("el documento no indica la superficie del predio (integrar la constancia de superficie)")
    else:
        suficiente = superficie_predio is None or superficie_doc + Decimal("0.0001") >= Decimal(superficie_predio)
        if not suficiente:
            motivos.append(f"el documento ampara {superficie_doc} ha y el predio a apoyar tiene {superficie_predio} ha")
    vigente_hasta = datos.get("vigente_hasta")
    fecha_documento = datos.get("fecha_documento")
    vigente = True
    if tipo.get("requiere_vigencia"):
        if vigente_hasta is None:
            vigente = False
            motivos.append(f"{tipo['nombre'].split(' (')[0].lower()}: falta la fecha de vigencia")
        elif vigente_hasta < hoy:
            vigente = False
            motivos.append(f"el documento venció el {vigente_hasta:%d/%m/%Y}")
        maximo = tipo.get("vigencia_maxima_anios")
        if vigente and maximo and fecha_documento and vigente_hasta > date(fecha_documento.year + maximo, fecha_documento.month,
                                                                            min(fecha_documento.day, 28)):
            vigente = False
            motivos.append(f"el contrato excede el plazo máximo de {maximo} años")
    sin_conflicto = bool(datos["sin_conflicto"])
    if not sin_conflicto:
        motivos.append("hay evidencia de conflicto de propiedad, posesión o representación (8.1.1.1 fr. VII)")
    return {
        "tipo_documento": tipo["clave"], "nombre_documento": tipo["nombre"][:200],
        "numero_documento": (datos.get("numero_documento") or "").strip()[:120], "fecha_documento": fecha_documento,
        "titular_documento": datos["titular_documento"].strip()[:250], "titular_coincide": titular_coincide,
        "superficie_documento_ha": superficie_doc, "superficie_predio_ha": superficie_predio,
        "superficie_suficiente": suficiente, "vigente_hasta": vigente_hasta, "vigente": vigente,
        "sin_conflicto": sin_conflicto, "observaciones": (datos.get("observaciones") or "").strip(),
        "acreditada": not motivos, "motivos": motivos,
    }


# ----------------------------------------------------------------------------- dictamen
@registra_usuario
def dictaminar(usuario, expediente, resultado, motivo, propiedad=None, documentacion=None, exigir_revision=False,
               descartes_homonimia=None):
    """La Unidad Jurídica emite el dictamen jurídico y se expide su documento en PDF.

    No puede ser procedente si un documento legal no es válido, si no se acredita la propiedad o legal posesión del
    predio, o si existe una coincidencia bloqueante en los catálogos. Las coincidencias solo por nombre (posible
    homonimia, N-05 / T-01) exigen marcar explícitamente «Descarto la homonimia» y su justificación por cada
    coincidencia (``descartes_homonimia={clave: {"descartada": bool, "justificacion": str}}``), guardadas en
    ``DictamenJuridico.cotejo``. Con ``exigir_revision`` (el dictamen llega de la pantalla) cada documento legal debe
    quedar marcado."""
    exigir_unidad(usuario, TipoUnidad.JURIDICA)
    exigir_acceso(usuario, expediente)
    if expediente.estado.clave != "validada":
        raise ValidationError(f"El expediente está «{expediente.estado}»; solo se dictamina un expediente validado.")
    if hasattr(expediente, "dictamen_juridico"):
        raise ValidationError("El expediente ya tiene dictamen jurídico.")
    if resultado not in ResultadoJuridico.values:
        raise ValidationError("El resultado debe ser procedente o no procedente.")
    if not (motivo or "").strip():
        raise ValidationError("El dictamen jurídico debe llevar su motivo.")
    revision_documentos = revisar_documentacion(expediente, documentacion, exigir_revision)
    revision_propiedad = evaluar_propiedad(expediente, propiedad)
    coincidencias = cotejar(expediente)
    descartes = descartes_homonimia or {}
    for c in coincidencias:
        if not c.get("bloqueante", True):
            clave_c = c.get("clave") or str(c.get("id", ""))
            marca = descartes.get(clave_c) or descartes.get(str(c.get("id", ""))) or {}
            c["homonimia_descartada"] = bool(marca.get("descartada"))
            c["justificacion_descarte"] = (marca.get("justificacion") or "").strip()
    if resultado == ResultadoJuridico.PROCEDENTE:
        bloqueantes = [c for c in coincidencias if c.get("bloqueante", True)]
        if bloqueantes:
            nombres = "; ".join(f"{c['catalogo']}: {c['nombre']}" for c in bloqueantes)
            raise ValidationError(f"No puede ser procedente: el titular o el predio está en {nombres} "
                                  "(ROP CC 8.1.1.1, inelegibles).")
        avisos_nombre = [c for c in coincidencias if not c.get("bloqueante", True)]
        if avisos_nombre:
            sin_descartar = [
                f"{c['nombre']} ({c.get('rol', 'sujeto')})"
                for c in avisos_nombre if not c.get("homonimia_descartada")
            ]
            if sin_descartar:
                raise ValidationError(
                    "No puede ser procedente sin marcar la casilla «Descarto la homonimia» y justificar cada "
                    "coincidencia por nombre: " + "; ".join(sin_descartar) + "."
                )
            sin_justificacion = [
                f"{c['nombre']} ({c.get('rol', 'sujeto')})"
                for c in avisos_nombre if not c.get("justificacion_descarte")
            ]
            if sin_justificacion:
                raise ValidationError(
                    "No puede ser procedente sin escribir la justificación del descarte de homonimia para: "
                    + "; ".join(sin_justificacion) + "."
                )
        no_validos = [d["clave"] for d in revision_documentos if not d["valido"]]
        if no_validos:
            raise ValidationError("No puede ser procedente: hay documentos legales no válidos (" + ", ".join(no_validos) + ").")
        if not revision_propiedad["acreditada"]:
            raise ValidationError("No puede ser procedente: no se acredita la propiedad o legal posesión del predio ("
                                  + "; ".join(revision_propiedad["motivos"]) + ").")
    ahora = timezone.now()
    with transaction.atomic():
        dictamen = DictamenJuridico.objects.create(
            expediente=expediente, resultado=resultado, motivo=motivo.strip(),
            cotejo=coincidencias, documentacion=revision_documentos, usuario=usuario, fecha_hora=ahora,
            **{f"propiedad_{k}": v for k, v in revision_propiedad.items()},
        )
        documento = documentos.emitir_juridico(dictamen)
        Evento.registrar(expediente, usuario, "dictamen_juridico",
                         f"Dictamen jurídico {dictamen.folio} {dictamen.get_resultado_display().lower()}: {dictamen.motivo}",
                         datos={"resultado": resultado, "coincidencias": len(coincidencias), "documento": documento.pk,
                                "folio": dictamen.folio, "propiedad_acreditada": revision_propiedad["acreditada"]})
        completar_si_ya_hay_dos(expediente, usuario)
    return dictamen


@registra_usuario
def registrar_incumplida(usuario, **datos):
    exigir_unidad(usuario, TipoUnidad.JURIDICA)
    if not datos.get("nombre") or not datos.get("motivo"):
        raise ValidationError("Escriba el nombre y el motivo de la inscripción.")
    return PersonaIncumplida.objects.create(registrado_por=usuario, **datos)


@registra_usuario
def registrar_predio_sancionado(usuario, **datos):
    exigir_unidad(usuario, TipoUnidad.JURIDICA)
    if not datos.get("descripcion_predio") or not datos.get("descripcion"):
        raise ValidationError("Escriba el predio y la descripción del procedimiento o sanción.")
    return PredioSancionado.objects.create(registrado_por=usuario, **datos)


@registra_usuario
def dar_de_baja(usuario, registro, motivo):
    """Baja del Listado (no se borra: queda en su historial)."""
    exigir_unidad(usuario, TipoUnidad.JURIDICA)
    if not (motivo or "").strip():
        raise ValidationError("Indique el motivo de la baja.")
    if isinstance(registro, PersonaIncumplida):
        registro.activa = False
    else:
        registro.activo = False
    registro._change_reason = motivo[:100]
    registro.save()
    return registro
