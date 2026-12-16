"""HU-1.1 · Continuidad de un registro anterior (U50, P-111, RU-35).

Al marcar «Es refrendo», la ventanilla busca el registro de años anteriores del mismo programa, confirma cuál es y
recupera sus datos en el formulario nuevo. El expediente anterior no cambia. Al guardar se vuelve a comprobar todo: que
el folio exista en un año anterior, que la persona, el predio y (en PEG) el Guardabosque sean los mismos, y que la regla
del programa lo permita (``antecedentes.evaluar_seguimiento``).

Encontrar un antecedente no acredita el derecho al apoyo; solo explica de dónde salen los datos.

Si el sistema no tiene ese año (U51), se capturan el folio y el año tal como los entrega la persona. Queda «Por
verificar» en ``datos_solicitud["antecedente"]`` y la solicitud se registra sin los beneficios del refrendo
(``es_refrendo`` en falso): se pide toda la documentación y no cuenta como refrendo en los dictámenes. La Dirección lo
coteja antes de validar el expediente (``resolver_antecedente``, A11): si todo coincide, la solicitud se reconoce como
refrendo; si no coincide, no hay historial o no hace falta, sigue como nueva. El acuse solo acredita la recepción.
"""
import re
from dataclasses import dataclass, field
from datetime import date

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from nucleo import archivos, plazos
from nucleo.models import (
    Documento, Evento, Expediente, TipoDocumento, TipoUnidad, expedientes_visibles, puede_ver_expediente,
)
from nucleo.trazabilidad import registra_usuario

from . import antecedentes, formularios_dinamicos, geometria
from .duplicados import normalizar_curp

MINIMO_BUSQUEDA = 4
MAXIMO_RESULTADOS = 20

_F502 = {
    "nombres": "Nombre(s)", "primer_apellido": "Primer apellido", "segundo_apellido": "Segundo apellido",
    "fecha_nacimiento": "Fecha de nacimiento", "sexo": "Sexo", "estado_civil": "Estado civil",
    "grado_estudios": "Grado de estudios", "tipo_identificacion": "Tipo de identificación",
    "folio_identificacion": "Clave o folio de identificación", "nacionalidad": "Nacionalidad",
    "entidad_nacimiento": "Entidad de nacimiento", "telefono_fijo": "Teléfono fijo",
    "telefono_celular": "Teléfono celular", "correo": "Correo electrónico", "red_social": "Red social",
    "dom_cp": "Código postal", "dom_colonia": "Colonia o localidad", "dom_calle": "Calle",
    "dom_num_ext": "Número exterior", "dom_num_int": "Número interior", "dom_entre_calle": "Entre calle",
    "dom_y_calle": "Y calle", "dom_referencia": "Referencia", "dom_localidad": "Localidad",
    "dom_municipio": "Municipio", "dom_entidad": "Entidad",
}
_CATALOGO_502 = {"sexo": "sexos", "estado_civil": "estados_civiles", "grado_estudios": "grados_estudio",
                 "tipo_identificacion": "tipos_identificacion", "entidad_nacimiento": "entidades_federativas"}
_CARGOS = {"presidente": "Presidente(a)", "secretario": "Secretario(a)", "tesorero": "Tesorero(a)"}
_PARTES_NOMBRE = {"nombre": "nombre(s)", "primer_apellido": "primer apellido", "segundo_apellido": "segundo apellido",
                  "curp": "CURP"}


# ----------------------------------------------------------------------------- buscar
def _anteriores(usuario, ejercicio):
    """Solicitudes de años anteriores del mismo programa que la cuenta puede ver."""
    visibles = expedientes_visibles(usuario).filter(
        ejercicio__programa=ejercicio.programa, ejercicio__anio__lt=ejercicio.anio)
    return Expediente.objects.filter(pk__in=visibles.values("pk"))


def buscar(usuario, ejercicio, texto, modalidad=None):
    """Coincidencias por folio, CURP, RFC, nombre de la persona o del predio, cada una con su propia evaluación."""
    texto = " ".join((texto or "").replace("\x00", "").split())
    if len(texto) < MINIMO_BUSQUEDA:
        raise ValidationError(f"Escriba al menos {MINIMO_BUSQUEDA} letras o números para buscar.")
    curp = normalizar_curp(texto)
    filtro = (
        Q(folio__icontains=texto) | Q(solicitante__curp__iexact=curp) | Q(persona_beneficiaria__curp__iexact=curp)
        | Q(solicitante__rfc__iexact=curp) | Q(solicitante__nombre__icontains=texto)
        | Q(persona_beneficiaria__nombre__icontains=texto) | Q(predio__nombre__icontains=texto)
    )
    encontrados = antecedentes.describir(_anteriores(usuario, ejercicio).filter(filtro)[:MAXIMO_RESULTADOS + 1])
    for ant in encontrados:
        ant["evaluacion"] = evaluar(ejercicio, ant, modalidad=modalidad)
        ant["se_puede_elegir"] = admite(ant["evaluacion"])
    return encontrados[:MAXIMO_RESULTADOS], len(encontrados) > MAXIMO_RESULTADOS


def elegido(usuario, ejercicio, folio):
    """El antecedente con ese folio exacto, o None si no existe, no es de un año anterior o la cuenta no lo ve."""
    folio = (folio or "").replace("\x00", "").strip()
    if not folio or ejercicio is None:
        return None
    return next(iter(antecedentes.describir(_anteriores(usuario, ejercicio).filter(folio__iexact=folio))), None)


def _fin_del_organo(datos):
    valor = ((datos or {}).get("predio_extra") or {}).get("vigencia_representacion_fin")
    try:
        return date.fromisoformat(str(valor)[:10]) if valor else None
    except ValueError:
        return None


def evaluar(ejercicio, antecedente, *, modalidad=None, superficie_ha=None, datos_nuevos=None, poligono=None):
    """Aplica la regla del programa a ese antecedente. ``datos_nuevos`` y ``poligono`` (al guardar) permiten ver si cambió
    el órgano o el terreno."""
    exp = antecedente["expediente"]
    previos = exp.datos_solicitud or {}
    fin = _fin_del_organo(datos_nuevos if datos_nuevos is not None else previos)
    presidente = lambda d: normalizar_curp(((d or {}).get("comisariado") or {}).get("presidente_curp"))  # noqa: E731
    antes, ahora = presidente(previos), presidente(datos_nuevos)
    return antecedentes.evaluar_seguimiento(
        ejercicio, [antecedente], modalidad=modalidad, superficie_ha=superficie_ha, poligono_geom=poligono,
        organo_vigente=fin is None or fin >= timezone.localdate() or plazos.modo_atemporal_activo(),
        organo_cambio=bool(antes and ahora and antes != ahora),
        curp=exp.solicitante.curp, nombre_solicitante=exp.solicitante.nombre,
    )


def admite(evaluacion):
    """La documentación vencida se vuelve a entregar: no impide el refrendo, solo impide reutilizarla."""
    return evaluacion["procede"] or evaluacion.get("causa") == "documentos"


def documentos_vigentes(antecedente):
    """``{clave del requisito: documento}`` de la documentación legal que sigue vigente, requisito por requisito."""
    if not antecedente:
        return {}
    regla = antecedentes.reglas_seguimiento_de(antecedente["expediente"].programa.clave)
    return antecedentes.documentos_en_probosque_vigentes([antecedente], max_anios=regla.get("vigencia_doc_legal_anios"))


# ----------------------------------------------------------------------------- recuperar
@dataclass
class Captura:
    """Lo que se recupera: ``valores`` por nombre de campo del formulario, agrupado para mostrarlo."""

    valores: dict = field(default_factory=dict)
    secciones: list = field(default_factory=list)  # [(título, [(campo, etiqueta, texto)])]
    avisos: list = field(default_factory=list)

    def seccion(self, titulo, campos):
        """``campos``: (nombre del campo, etiqueta, valor[, texto que se muestra])."""
        filas = []
        for nombre, etiqueta, valor, *texto in campos:
            if valor in (None, "", False, []):
                continue
            self.valores[nombre] = valor
            filas.append((nombre, etiqueta, str(texto[0] if texto else valor)))
        if filas:
            self.secciones.append((titulo, filas))
        return bool(filas)


def _etiquetas(catalogo):
    return {c["clave"]: c["etiqueta"] for c in catalogo}


def _fecha(valor):
    """«2027-05-31» como «31/05/2027»; lo que no es fecha queda igual."""
    try:
        return f"{date.fromisoformat(str(valor)[:10]):%d/%m/%Y}"
    except ValueError:
        return valor


def captura_de(exp, ejercicio, *, modalidad=None, antecedente=None):
    """Datos reutilizables de ``exp`` para el formulario de ``ejercicio``.

    Quedan fuera los consentimientos, la firma, la cita, los documentos del ejercicio, las observaciones, los dictámenes
    y los pagos. ``modalidad`` es la que ya eligió la ventanilla; si no hay, se propone la anterior."""
    c, datos = Captura(), exp.datos_solicitud or {}
    cfg = formularios_dinamicos.config_programa(ejercicio)
    cat = formularios_dinamicos.catalogos_generales()
    titular, predio = exp.solicitante, exp.predio
    tipo = ejercicio.tipos_persona.filter(clave=exp.tipo_persona.clave, vigente=True).first()
    if modalidad is None and exp.modalidad_id:
        modalidad = ejercicio.modalidades.filter(
            clave=exp.modalidad.clave, vigente=True, seleccionable=True).first()
    c.seccion("Programa", [
        ("tipo_persona", "Tipo de persona", tipo.pk if tipo else "", tipo.nombre if tipo else ""),
        ("modalidad", "Modalidad", modalidad.pk if modalidad else "", modalidad.nombre if modalidad else ""),
        ("con_representante_legal", "Por medio de representante legal",
         "on" if exp.con_representante_legal and cfg.get("permite_representante_legal", True) else "", "Sí"),
    ])
    grupos = datos.get("grupos_prioritarios") or ([datos["grupo_prioritario"]] if datos.get("grupo_prioritario") else [])
    nombres_grupo = _etiquetas(formularios_dinamicos.grupos_prioritarios_para(ejercicio))
    grupos = [g for g in grupos if g in nombres_grupo]
    calidad = datos.get("calidad_juridica", "")
    c.seccion("Persona solicitante", [
        ("solicitante_nombre", "Nombre o razón social", titular.nombre),
        ("curp", "CURP", titular.curp), ("rfc", "RFC", titular.rfc),
        ("telefono", "Teléfono", titular.telefono), ("correo", "Correo electrónico", titular.correo),
        ("calidad_juridica", "Calidad jurídica", calidad, _etiquetas(cat.get("calidades_juridicas", [])).get(calidad, calidad)),
        ("calidad_juridica_otro", "Calidad jurídica (otro)", datos.get("calidad_juridica_otro")),
        ("grupos_prioritarios", "Grupos prioritarios", grupos, ", ".join(nombres_grupo[g] for g in grupos)),
        ("representante", "Representante", titular.representante),
        ("representante_curp", "CURP del representante", datos.get("representante_curp")),
    ])
    com = datos.get("comisariado") or {}
    c.seccion("Comisariado", [
        (f"com_{cargo}_{parte}", f"{cargo_txt}, {parte_txt}", com.get(f"{cargo}_{parte}"))
        for cargo, cargo_txt in _CARGOS.items() for parte, parte_txt in _PARTES_NOMBRE.items()
    ])
    segunda = datos.get("segunda_beneficiaria") or {}
    c.seccion("Segunda persona beneficiaria", [
        ("seg_ben_cargo", "Cargo en el Comisariado", segunda.get("cargo_comisariado")),
        *[(f"seg_ben_{parte}", txt.capitalize() if parte != "curp" else txt, segunda.get(parte))
          for parte, txt in _PARTES_NOMBRE.items()],
    ])
    if exp.persona_beneficiaria_id:
        ben = exp.persona_beneficiaria
        c.seccion("Persona beneficiaria", [
            ("beneficiaria_nombre", "Nombre", ben.nombre), ("beneficiaria_curp", "CURP", ben.curp),
            ("beneficiaria_telefono", "Teléfono", ben.telefono)])
    f502 = datos.get("fo_pb_502") or {}

    def _texto_502(clave):
        valor = f502.get(clave)
        if clave == "fecha_nacimiento":
            return _fecha(valor)
        return _etiquetas(cat.get(_CATALOGO_502.get(clave), [])).get(valor, valor)

    hay_502 = c.seccion("Registro de información y domicilio", [
        (f"f502_{clave}", etiqueta, f502.get(clave), _texto_502(clave)) for clave, etiqueta in _F502.items()])
    if not hay_502:
        c.avisos.append("El registro anterior no tiene los datos del Registro de Información ni el domicilio: captúrelos.")

    campos_predio, secciones = formularios_dinamicos.campos_dinamicos_para(ejercicio, modalidad=modalidad, es_refrendo=True)
    hoy = timezone.localdate()

    def _dinamicos(campos, valores):
        filas = []
        for campo in campos:
            valor = (valores or {}).get(campo["clave"])
            if campo.get("vence") and valor and str(valor)[:10] < hoy.isoformat():
                c.avisos.append(f"Venció el {_fecha(valor)}: {campo['etiqueta']}. "
                                "Captúrelo de nuevo.")
                continue
            texto = "Sí" if valor is True else dict(campo.get("opciones") or []).get(valor, valor)
            filas.append((f"din_{campo['clave']}", campo["etiqueta"], "on" if valor is True else valor,
                          _fecha(texto) if campo["tipo"] == "date" else texto))
        return filas

    c.seccion("Predio", [
        ("municipio", "Municipio", predio.municipio_id, predio.municipio.nombre),
        ("nombre_predio", "Nombre del predio", predio.nombre), ("localidad", "Localidad o paraje", predio.localidad),
        ("superficie_solicitada_ha", "Superficie solicitada (ha)",
         str(exp.superficie_solicitada_ha.normalize().__format__("f")) if exp.superficie_solicitada_ha else ""),
        *_dinamicos(campos_predio, datos.get("predio_extra")),
    ])
    c.seccion("Datos del programa", _dinamicos([x for s in secciones for x in s["campos"]], datos.get("programa_extra")))

    antecedente = antecedente or next(iter(antecedentes.describir(Expediente.objects.filter(pk=exp.pk))), None)
    vigentes = documentos_vigentes(antecedente)
    for doc in antecedente["docs_legales"]:
        if doc["requisito_clave"] not in vigentes:
            c.avisos.append(f"{doc['requisito_clave']}: el documento es del {doc['fecha']:%d/%m/%Y} y ya no está "
                            "vigente. Adjunte uno actualizado.")
    return c


def formulario_recuperado(usuario, ejercicio, post):
    """``(datos del formulario ya llenos, antecedente, captura)`` al confirmar «Usar estos datos»."""
    antecedente = elegido(usuario, ejercicio, post.get("recuperar_folio"))
    if antecedente is None:
        raise ValidationError("No se encontró ese registro anterior. Busque de nuevo.")
    datos = post.copy()
    captura = captura_de(antecedente["expediente"], ejercicio, modalidad=_modalidad_elegida(ejercicio, post),
                         antecedente=antecedente)
    for nombre, valor in captura.valores.items():
        if isinstance(valor, list):
            datos.setlist(nombre, valor)
        else:
            datos[nombre] = valor
    if "f502_dom_colonia" in captura.valores:
        datos.pop("f502_dom_colonia_select", None)
    datos["folio_predio"] = antecedente["folio"]
    for nombre in ("folio_externo", "folio_externo_anio"):
        datos.pop(nombre, None)
    for clave in documentos_vigentes(antecedente):  # se proponen como «Obra en PROBOSQUE» (valores por omisión)
        for campo in ("doc_estado", "doc_archivo_pb", "doc_fecha"):
            datos.pop(f"{campo}_{clave}", None)
    return datos, antecedente, captura


def _modalidad_elegida(ejercicio, post):
    pk = str(post.get("modalidad") or "")
    return ejercicio.modalidades.filter(pk=pk, vigente=True, seleccionable=True).first() if pk.isdigit() else None


def vista_previa(usuario, ejercicio, post):
    """Antecedente y captura para confirmar, con lo que ya estaba escrito y se reemplazaría."""
    antecedente = elegido(usuario, ejercicio, post.get("folio_elegido"))
    if antecedente is None:
        raise ValidationError("No se encontró ese registro anterior. Busque de nuevo.")
    modalidad = _modalidad_elegida(ejercicio, post)
    captura = captura_de(antecedente["expediente"], ejercicio, modalidad=modalidad, antecedente=antecedente)
    solo_texto = {"tipo_persona", "modalidad", "municipio", "grupos_prioritarios", "con_representante_legal"}
    secciones = []
    for titulo, filas in captura.secciones:
        salida = []
        for nombre, etiqueta, texto in filas:
            escrito = (post.get(nombre) or "").strip() if nombre not in solo_texto else ""
            cambia = bool(escrito) and _plano(escrito) != _plano(captura.valores[nombre])
            salida.append({"etiqueta": etiqueta, "texto": texto, "reemplaza": escrito if cambia else ""})
        secciones.append((titulo, salida))
    return {"antecedente": antecedente, "secciones": secciones, "avisos": captura.avisos,
            "evaluacion": evaluar(ejercicio, antecedente, modalidad=modalidad)}


# ----------------------------------------------------------------------------- comprobar al guardar
def clave_nucleo(datos):
    valor = ((datos or {}).get("predio_extra") or {}).get("peg_clave_ran")
    return "".join(c for c in _plano(valor) if c.isalnum())


def _plano(texto):
    return formularios_dinamicos.normalizar_texto(str(texto or ""))


def _poligono_adjunto(archivo):
    """El terreno que se adjunta en el registro; si no se puede leer, lo señala la validación del archivo."""
    if archivo is None:
        return None
    try:
        return geometria.leer_archivo(archivo)[0]
    except ValidationError:
        return None
    finally:
        archivo.seek(0)


def exigir_antecedente(usuario, datos):
    """Comprueba en el servidor el antecedente de un refrendo capturado en ventanilla y lo devuelve.

    Los errores llevan ``code`` con el campo del formulario que los explica."""
    ejercicio = datos.ejercicio
    folio = ((datos.datos_solicitud or {}).get("predio_extra") or {}).get("folios_refrendo_anteriores", "").strip()
    ant = elegido(usuario, ejercicio, folio)
    if ant is None and not folio and datos.predio_existente is not None:
        ant = next(iter(antecedentes.describir(
            _anteriores(usuario, ejercicio).filter(predio=datos.predio_existente)[:1])), None)
    if ant is None:
        raise ValidationError(mensaje_sin_antecedente(ejercicio, folio), code="folio_predio")
    exp = ant["expediente"]
    titular = exp.solicitante

    def _distinto(nuevo, previo):
        return bool(_plano(nuevo) and _plano(previo) and _plano(nuevo) != _plano(previo))

    if datos.municipio.pk != exp.predio.municipio_id or _distinto(datos.nombre_predio, exp.predio.nombre):
        raise ValidationError(
            f"El predio no coincide con el de {exp.folio} ({exp.predio.nombre}, {exp.predio.municipio.nombre}). Si es "
            "otro predio, regístrelo como solicitud nueva.", code="nombre_predio")
    por_clave = [(normalizar_curp(datos.curp), normalizar_curp(titular.curp)),
                 (normalizar_curp(datos.rfc), normalizar_curp(titular.rfc))]
    claves = [(a, b) for a, b in por_clave if a and b]
    otra_persona = any(a != b for a, b in claves) if claves else _distinto(datos.solicitante_nombre, titular.nombre)
    if otra_persona:
        raise ValidationError(
            f"La persona solicitante no coincide con la titular de {exp.folio}. Un cambio de titular se registra como "
            "solicitud nueva.", code="solicitante_nombre")
    if ejercicio.programa.clave == "PEG":
        previo = clave_nucleo(exp.datos_solicitud)
        if previo and previo != clave_nucleo(datos.datos_solicitud):
            raise ValidationError("Revise la clave del núcleo agrario. Debe coincidir con la del antecedente.",
                                  code="din_peg_clave_ran")
    if exp.persona_beneficiaria_id:
        antes, ahora = normalizar_curp(exp.persona_beneficiaria.curp), normalizar_curp(datos.beneficiaria_curp)
        if antes and ahora and antes != ahora:
            raise ValidationError(
                f"La ratificación es de la misma persona Guardabosque de {exp.folio}. Si el núcleo agrario designa a "
                "otra persona, desmarque «Es refrendo» y registre una solicitud nueva.", code="beneficiaria_curp")
    ev = evaluar(ejercicio, ant, modalidad=datos.modalidad, superficie_ha=datos.superficie_solicitada_ha,
                 datos_nuevos=datos.datos_solicitud, poligono=_poligono_adjunto(datos.poligono_predio_archivo))
    if not admite(ev):
        raise ValidationError(f"{ev['motivo']} Puede registrarla como solicitud nueva.", code="folio_predio")
    return ant


# ----------------------------------------------------------------------------- folio que el sistema no tiene (U51)
def folio_de_busqueda(folio):
    """El folio sin separadores, acentos ni minúsculas, para encontrarlo al digitalizar ese año."""
    return re.sub(r"[^A-Z0-9]", "", _plano(folio))


def errores_folio_externo(ejercicio, folio, anio, *, modalidad=None):
    """``{campo: mensaje}`` de lo que se puede revisar sin consultar los registros."""
    errores = {}
    clave = ejercicio.programa.clave
    regla = antecedentes.reglas_seguimiento_de(clave)
    if modalidad is not None and regla.get("modalidades") and modalidad.clave not in regla["modalidades"]:
        errores["modalidad"] = (f"En {clave} el refrendo no aplica a «{modalidad.nombre}» (ROP {regla['numeral']}). "
                                "Desmarque «Es refrendo» o elija otro concepto.")
    if len(folio_de_busqueda(folio)) < 3:
        errores["folio_predio"] = "Escriba el folio anterior como aparece en el documento que entrega la persona."
    if not anio:
        errores["folio_externo_anio"] = "Escriba el año del folio anterior."
    elif anio >= ejercicio.anio:
        errores["folio_externo_anio"] = f"El año del folio debe ser anterior a {ejercicio.anio}."
    elif regla.get("requiere_anio_inmediato") and anio != ejercicio.anio - 1:
        errores["folio_externo_anio"] = (
            f"En {clave} el refrendo es del año inmediato anterior ({ejercicio.anio - 1}) (ROP {regla['numeral']}).")
    elif ejercicio.anio - anio > regla.get("max_anios_previos", 100):
        errores["folio_externo_anio"] = (
            f"En {clave} el antecedente no puede tener más de {regla['max_anios_previos']} años (ROP {regla['numeral']}).")
    # Los folios que emite este sistema dicen su programa y su año: si no coinciden, es otro registro.
    propio = re.match(r"\s*([A-Z]+)-(\d{4})-[A-Z]{3}-\d+\s*$", folio.upper())
    if propio and "folio_predio" not in errores:
        if propio.group(1) != clave:
            errores["folio_predio"] = f"El folio es de otro programa ({propio.group(1)})."
        elif anio and int(propio.group(2)) != anio:
            errores["folio_predio"] = f"El folio es de {propio.group(2)} y el año capturado es {anio}."
    if not errores and anio in regla.get("anios_con_historial_completo", []):
        errores["folio_predio"] = (f"El historial de {anio} de este programa está completo en el sistema: busque el "
                                   "registro o captúrelo como solicitud nueva.")
    return errores


def antecedente_externo(usuario, datos):
    """Comprueba el folio externo en el servidor y devuelve lo que se guarda en ``datos_solicitud["antecedente"]``."""
    ejercicio, anio = datos.ejercicio, datos.folio_externo_anio
    folio = " ".join((datos.folio_externo or "").replace("\x00", "").split())
    for campo, mensaje in errores_folio_externo(ejercicio, folio, anio, modalidad=datos.modalidad).items():
        raise ValidationError(mensaje, code=campo)
    if Expediente.objects.filter(folio__iexact=folio).exists():
        raise ValidationError("Ese folio sí está en el sistema. Desmarque «El folio anterior no está en el sistema» y "
                              "búsquelo.", code="folio_predio")
    # Una persona o un predio que ya tiene registro de ese año usa ese registro, aunque no proceda el refrendo.
    conocidos = [a["expediente"].pk for a in antecedentes.buscar_antecedentes(
        ejercicio.programa, curp=normalizar_curp(datos.beneficiaria_curp or datos.curp),
        nombre_predio=datos.nombre_predio, municipio=datos.municipio, anio_actual=ejercicio.anio) if a["anio"] == anio]
    if conocidos:
        visible = expedientes_visibles(usuario).filter(pk__in=conocidos).first()
        raise ValidationError(
            f"El sistema ya tiene un registro de {anio} de esta persona o predio"
            + (f": {visible.folio}. Búsquelo para continuar." if visible else " en otra Delegación. Pida a la Dirección "
               "responsable del programa que lo revise."), code="folio_predio")
    return {"origen": "externo", "estado": "por_verificar", "folio": folio, "folio_busqueda": folio_de_busqueda(folio),
            "anio": anio, "programa": ejercicio.programa.clave}


# A11 · El cotejo lo resuelve la Dirección que valida. Es un supuesto operativo: ningún numeral describe el procedimiento;
# el Manual General (Unidad Jurídica, función 19) faculta a Jurídica para cotejar archivos y datos.
RESULTADOS_COTEJO = {
    "coincide": "Coincide: se reconoce como refrendo",
    "no_coincide": "No coincide: sigue como solicitud nueva",
    "sin_historial": "Sin historial: sigue como solicitud nueva",
    "como_nueva": "Sin cotejar: se evalúa como solicitud nueva",
}
EVIDENCIAS_COTEJO = {
    "expediente_fisico": "Expediente físico", "expediente_digital": "Expediente digital", "padron": "Padrón de personas beneficiarias",
    "resolucion": "Resolución o acuerdo del Comité", "constancia": "Constancia oficial",
    "juridica": "Cotejo formal de la Unidad Jurídica",
}
PUNTOS_COTEJO = {
    "persona": "La persona o el núcleo agrario", "predio": "El predio", "concepto": "El concepto o la modalidad",
    "resultado": "Recibió el apoyo y concluyó sus compromisos", "vigencias": "Las vigencias de representación y documentos",
}


def antecedente_por_verificar(expediente):
    """Lo capturado del folio externo que aún no se coteja, o None."""
    ant = (expediente.datos_solicitud or {}).get("antecedente") or {}
    return ant if ant.get("origen") == "externo" and ant.get("estado") == "por_verificar" else None


def registro_digitalizado(expediente):
    """El expediente del sistema con ese folio, si ya se digitalizó el año, sin importar cómo se escribieron los separadores."""
    ant = (expediente.datos_solicitud or {}).get("antecedente") or {}
    if ant.get("origen") != "externo":
        return None
    previos = Expediente.objects.filter(
        ejercicio__programa=expediente.ejercicio.programa, ejercicio__anio=ant["anio"]).exclude(pk=expediente.pk)
    return next((e for e in previos.only("pk", "folio") if folio_de_busqueda(e.folio) == ant["folio_busqueda"]), None)


@registra_usuario
def resolver_antecedente(usuario, expediente, resultado, *, evidencia="", puntos=(), motivo="", archivo=None):
    """La Dirección del programa asienta el resultado del cotejo. Queda una sola vez, con evidencia, usuario y fecha."""
    ant = antecedente_por_verificar(expediente)
    if ant is None:
        raise ValidationError("Este expediente no tiene un folio anterior por verificar.")
    if usuario.tipo_unidad != TipoUnidad.DIRECCION or not puede_ver_expediente(usuario, expediente):
        raise PermissionDenied("El cotejo del folio anterior le corresponde a la Dirección responsable del programa.")
    if expediente.estado.clave != "enviada_direccion":
        raise ValidationError(f"El expediente está «{expediente.estado}»; el folio anterior se coteja al revisarlo en la Dirección.")
    motivo = " ".join((motivo or "").split())
    if resultado not in RESULTADOS_COTEJO:
        raise ValidationError("Elija el resultado del cotejo.")
    if not motivo:
        raise ValidationError("Escriba el motivo del resultado.")
    if resultado in ("coincide", "no_coincide") and evidencia not in EVIDENCIAS_COTEJO:
        raise ValidationError("Elija el documento con el que se cotejó.")
    if resultado == "coincide":
        faltan = [t for k, t in PUNTOS_COTEJO.items() if k not in puntos]
        if faltan:
            raise ValidationError("Para reconocer el refrendo debe coincidir todo. Falta confirmar: " + "; ".join(faltan) + ".")
    if archivo is not None:
        archivos.exigir_formato(archivo, [".pdf", ".jpg", ".jpeg", ".png"], "La evidencia del cotejo")
    ahora = timezone.now()
    with transaction.atomic():
        doc = None
        if archivo is not None:
            doc = Documento.objects.create(
                expediente=expediente, tipo=TipoDocumento.OTRO, clave="cotejo_antecedente",
                nombre=f"Evidencia del cotejo · {archivo.name}", archivo=archivo, registrado_por=usuario, unidad=usuario.unidad)
        digital = registro_digitalizado(expediente)
        cotejo = {
            "resultado": RESULTADOS_COTEJO[resultado].split(":")[0], "motivo": motivo,
            "evidencia": EVIDENCIAS_COTEJO.get(evidencia, "Sin documento de cotejo"),
            "puntos": [k for k in PUNTOS_COTEJO if k in puntos], "usuario": str(usuario),
            "fecha": f"{timezone.localtime(ahora):%d/%m/%Y %H:%M}", "documento": doc.pk if doc else None,
            "vinculado": digital.folio if digital else "",
        }
        antes = expediente.es_refrendo
        expediente.datos_solicitud = {
            **expediente.datos_solicitud, "antecedente": {**ant, "estado": resultado, "cotejo": cotejo}}
        expediente.es_refrendo = resultado == "coincide"
        expediente._change_reason = f"Cotejo del folio anterior: {cotejo['resultado']}"
        expediente.save(update_fields=["datos_solicitud", "es_refrendo"])
        Evento.registrar(
            expediente, usuario, "cotejo_antecedente",
            f"Folio anterior {ant['folio']} ({ant['anio']}) cotejado: {RESULTADOS_COTEJO[resultado]}. {motivo}",
            datos={"antes": {"estado": "por_verificar", "es_refrendo": antes},
                   "despues": {"estado": resultado, "es_refrendo": expediente.es_refrendo}, **cotejo})
    return expediente


def texto_antecedente(expediente):
    """El renglón «Refrendo» del acuse y de la solicitud: distingue el folio externo, que aún no se verifica."""
    ant = (expediente.datos_solicitud or {}).get("antecedente") or {}
    if ant.get("origen") == "externo" and ant.get("estado") != "por_verificar":
        return (f"{'Sí' if expediente.es_refrendo else 'No'}, folio anterior {ant['folio']} ({ant['anio']}): "
                f"{ant['cotejo']['resultado'].lower()}")
    if ant.get("origen") == "externo":
        return (f"Declarado, folio anterior {ant['folio']} ({ant['anio']}), por verificar. Se registra sin los beneficios "
                "del refrendo.")
    return "Sí" if expediente.es_refrendo else "No"


def mensaje_sin_antecedente(ejercicio, folio):
    return (f"No se encontró en su Delegación una solicitud de {ejercicio.programa.nombre} anterior a {ejercicio.anio} "
            f"con el folio «{folio or 'sin folio'}». Si es de un año sin digitalizar, marque «El folio anterior no está en "
            "el sistema».")
