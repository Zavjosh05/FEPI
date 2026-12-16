"""Motor dinámico de formularios, validaciones cruzadas y restricciones de archivos por programa.

Lee toda su configuración desde ``datos/formularios_programas.json`` (y ``reglas/<CLAVE>.json`` vía
``nucleo.reglas``), de modo que agregar un nuevo programa solo requiere declarar su bloque JSON
sin modificar el código de recepción.
"""
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from functools import lru_cache
import json
import re
import struct
import unicodedata
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

from nucleo import plazos, reglas
from nucleo.catalogos import datos_formularios

RE_CURP = re.compile(
    r"^[A-Z][AEIOUX][A-Z]{2}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])[HM]"
    r"(AS|BC|BS|CC|CS|CH|CL|CM|DF|DG|GT|GR|HG|JC|MC|MN|MS|NT|NL|OC|PL|QT|QR|SP|SL|SR|TC|TS|TL|VZ|YN|ZS|NE)"
    r"[B-DF-HJ-NP-TV-Z]{3}[A-Z\d]\d$"
)
RE_RFC_FISICA = re.compile(r"^[A-ZÑ&]{4}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])[A-Z\d]{3}$")
RE_RFC_MORAL = re.compile(r"^[A-ZÑ&]{3}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])[A-Z\d]{3}$")
RE_CP = re.compile(r"^\d{5}$")
RE_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CURP_ALFABETO = "0123456789ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"


def normalizar_texto(texto):
    s = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    return " ".join(s.upper().split())


def _solo_digitos(texto):
    return "".join(ch for ch in str(texto or "") if ch.isdigit())


def digito_verificador_curp(curp17):
    """Calcula el dígito verificador oficial (posición 18) según el algoritmo RENAPO."""
    curp17 = (curp17 or "").strip().upper()[:17]
    if len(curp17) != 17:
        return None
    suma = 0
    for i, ch in enumerate(curp17):
        idx = CURP_ALFABETO.find(ch)
        if idx < 0:
            return None
        suma += idx * (18 - i)
    return str((10 - (suma % 10)) % 10)


def dimensiones_jpeg(contenido):
    """Lee (ancho, alto) en píxeles desde los marcadores SOF de un flujo JPEG sin dependencias externas."""
    if not contenido or len(contenido) < 4 or contenido[:2] != b"\xff\xd8":
        return None
    i = 2
    n = len(contenido)
    marcadores_sof = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while i < n - 1:
        if contenido[i] != 0xFF:
            i += 1
            continue
        while i < n and contenido[i] == 0xFF:
            i += 1
        if i >= n:
            break
        marker = contenido[i]
        i += 1
        if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
            continue
        if i + 2 > n:
            break
        seg_len = struct.unpack(">H", contenido[i:i + 2])[0]
        if seg_len < 2 or i + seg_len > n:
            break
        if marker in marcadores_sof and seg_len >= 7:
            alto, ancho = struct.unpack(">HH", contenido[i + 3:i + 7])
            return (ancho, alto)
        i += seg_len
    return None


def catalogos_generales():
    return datos_formularios().get("catalogos_generales", {})


@lru_cache(maxsize=1)
def _asentamientos_edomex():
    ruta = settings.DATOS_DIR / "asentamientos_edomex.json"
    if not ruta.exists():
        return {}
    with open(ruta, encoding="utf-8") as f:
        return (json.load(f) or {}).get("codigos") or {}


def colonias_por_cp(cp):
    """Devuelve ``{cp, municipio, colonias}`` desde el catálogo local SEPOMEX (A-03, S-1)."""
    clave = (cp or "").strip()
    if not RE_CP.match(clave):
        return {"cp": clave, "municipio": "", "colonias": []}
    entrada = _asentamientos_edomex().get(clave)
    if not entrada:
        return {"cp": clave, "municipio": "", "colonias": []}
    return {
        "cp": clave,
        "municipio": entrada.get("municipio", ""),
        "colonias": list(entrada.get("colonias") or []),
    }


def clave_programa(ejercicio_o_clave):
    if isinstance(ejercicio_o_clave, str):
        return ejercicio_o_clave
    if hasattr(ejercicio_o_clave, "programa"):
        return ejercicio_o_clave.programa.clave
    if hasattr(ejercicio_o_clave, "clave"):
        return ejercicio_o_clave.clave
    return ""


def declaratoria_oficial(formato):
    """Devuelve {version, titulo, texto} literal del anexo oficial del formato."""
    decs = datos_formularios().get("declaratorias_oficiales", {})
    return dict(decs.get(formato) or decs.get("FO-PB-501-A") or {
        "version": formato, "titulo": "Declaratoria de no litigio ni condicionante", "texto": "",
    })


def config_programa(ejercicio_o_clave):
    """Configuración efectiva del programa (por_omision + bloque específico + declaratoria oficial literal)."""
    datos = datos_formularios()
    base = dict(datos.get("por_omision", {}))
    clave = clave_programa(ejercicio_o_clave)
    propio = datos.get("programas", {}).get(clave, {})
    base.update(propio)
    base["clave_programa"] = clave
    dec = declaratoria_oficial(base.get("formato", "FO-PB-501-A"))
    base["declaratoria_titulo"] = dec["titulo"]
    base["declaratoria_texto"] = dec["texto"]
    base["declaratoria_version"] = dec["version"]
    return base


def campos_seccion_2_para(ejercicio_o_clave, tipo_persona=None):
    """Configuración única de visibilidad, obligatoriedad y etiqueta de la sección 2 (A-01).

    Lee ``campos_seccion_2`` de ``datos/formularios_programas.json`` (por omisión, por tipo de persona
    y sobrescritura del programa) para que la plantilla y la validación del servidor usen la misma fuente.
    """
    datos = datos_formularios()
    base_s2 = (datos.get("por_omision") or {}).get("campos_seccion_2") or {}
    clave = clave_programa(ejercicio_o_clave)
    prog_s2 = ((datos.get("programas") or {}).get(clave) or {}).get("campos_seccion_2") or {}
    tp_clave = getattr(tipo_persona, "clave", tipo_persona) or ""

    res = {}
    for k, v in (base_s2.get("por_omision") or {}).items():
        res[k] = dict(v)
    if tp_clave:
        for k, v in ((base_s2.get("por_tipo_persona") or {}).get(tp_clave) or {}).items():
            res.setdefault(k, {}).update(v)
    for k, v in (prog_s2.get("por_omision") or {}).items():
        res.setdefault(k, {}).update(v)
    if tp_clave:
        for k, v in ((prog_s2.get("por_tipo_persona") or {}).get(tp_clave) or {}).items():
            res.setdefault(k, {}).update(v)
    return res


def grupos_prioritarios_para(ejercicio_o_clave):
    """Catálogo de grupos prioritarios exacto del formato del programa (FO-PB-501-A: 7; FO-PB-501-B: 8)."""
    cfg = config_programa(ejercicio_o_clave)
    clave_cat = cfg.get("catalogo_grupos", "grupos_prioritarios")
    cat = catalogos_generales()
    return list(cat.get(clave_cat) or cat.get("grupos_prioritarios") or [])


def config_visita_campo(ejercicio_o_clave):
    """Configuración de visita técnica de campo para el programa (HU-1.3, Cambio 1)."""
    cfg = config_programa(ejercicio_o_clave)
    visita = dict(cfg.get("visita_campo") or {})
    visita.setdefault("exigir_visita_verificada", "antes_de_dictamen")
    visita.setdefault("umbral_diferencia_superficie_pct", 10)
    visita["requisitos_terreno"] = list(cfg.get("requisitos_terreno") or [])
    visita["sin_terreno_previo"] = bool(cfg.get("visita_sin_terreno_previo", False))
    visita["admite_croquis_referencia"] = bool(cfg.get("admite_croquis_referencia", False))
    return visita


def calidades_para_tipo_persona(tipo_persona):
    """Opciones válidas de calidad jurídica (I.1) coherentes con el tipo de persona."""
    tp_clave = getattr(tipo_persona, "clave", tipo_persona) or ""
    cat = catalogos_generales()
    todas = cat.get("calidades_juridicas", [])
    permitidas = set(cat.get("calidades_por_tipo_persona", {}).get(tp_clave, []))
    if not permitidas:
        return list(todas)
    return [c for c in todas if c["clave"] in permitidas]


def usa_rfn(ejercicio_o_clave):
    return bool(config_programa(ejercicio_o_clave).get("usa_rfn", False))


def permite_prestador_externo(ejercicio_o_clave):
    return bool(config_programa(ejercicio_o_clave).get("permite_prestador_externo", False))


def rfn_es_obligatorio(ejercicio_o_clave, modalidad=None):
    cfg = config_programa(ejercicio_o_clave)
    clave_mod = getattr(modalidad, "clave", modalidad) or ""
    return clave_mod in set(cfg.get("rfn_obligatorio_modalidades", []))


def requisito_tiene_vigencia(ejercicio, requisito):
    """True si el requisito tiene vigencia regulada por ``vigencia_comprobantes`` (M-08)."""
    cfg = config_programa(ejercicio)
    clave = getattr(requisito, "clave", requisito)
    return clave in set(cfg.get("requisitos_con_vigencia", []))


def plazo_vigencia_comprobantes(ejercicio):
    """Devuelve (dias_maximos, descripcion) de ``vigencia_comprobantes`` de las reglas del programa."""
    if not hasattr(ejercicio, "plazo"):
        return None, ""
    p = ejercicio.plazo("vigencia_comprobantes")
    if p is None or not p.cantidad:
        return None, ""
    if p.unidad == "meses":
        return p.cantidad * 31, f"{p.cantidad} meses ({p.fundamento or 'ROP'})"
    if p.unidad in ("dias_naturales", "dias_habiles"):
        return p.cantidad, f"{p.cantidad} días naturales ({p.fundamento or 'ROP'})"
    return None, ""


def validar_vigencia_documento(ejercicio, requisito, fecha_documento, fecha_referencia=None):
    """Valida que un documento con vigencia (domicilio, no antecedentes, médico) no exceda el plazo de las ROP."""
    if not requisito_tiene_vigencia(ejercicio, requisito):
        return
    if fecha_documento is None:
        return
    fn = _parse_fecha(fecha_documento)
    if fn is None:
        raise ValidationError(f"{requisito.clave}: la fecha de expedición del documento no es válida.")
    # En demostración se conserva la fecha capturada y se valida el archivo, aunque el ejemplo haya caducado.
    if plazos.modo_atemporal_activo():
        return
    hoy = fecha_referencia or timezone.localdate()
    if fn > hoy:
        raise ValidationError(f"{requisito.clave}: la fecha de expedición ({fn:%d/%m/%Y}) no puede ser futura.")
    p = ejercicio.plazo("vigencia_comprobantes") if hasattr(ejercicio, "plazo") else None
    if p is None or not p.cantidad:
        return
    if p.unidad == "meses":
        # Restar N meses exactos (aprox. día seguro)
        mes_total = hoy.year * 12 + (hoy.month - 1) - p.cantidad
        anio_min, mes_min = divmod(mes_total, 12)
        mes_min += 1
        dia_min = min(hoy.day, [31, 29 if anio_min % 4 == 0 and (anio_min % 100 != 0 or anio_min % 400 == 0) else 28,
                                31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mes_min - 1])
        fecha_min = date(anio_min, mes_min, dia_min)
        if fn < fecha_min:
            raise ValidationError(
                f"{requisito.clave}: el documento expedido el {fn:%d/%m/%Y} excede la vigencia máxima de "
                f"{p.cantidad} meses (fecha mínima aceptada: {fecha_min:%d/%m/%Y})."
            )
    elif p.unidad in ("dias_naturales", "dias_habiles"):
        fecha_min = hoy - timedelta(days=p.cantidad)
        if fn < fecha_min:
            raise ValidationError(
                f"{requisito.clave}: el documento expedido el {fn:%d/%m/%Y} excede la vigencia máxima de "
                f"{p.cantidad} días naturales (fecha mínima aceptada: {fecha_min:%d/%m/%Y})."
            )


def extensiones_para_requisito(ejercicio, requisito):
    """Devuelve (lista_extensiones, descripcion, config_extra) permitidas para un requisito del programa."""
    cfg = config_programa(ejercicio)
    por_req = cfg.get("extensiones_por_requisito", {}).get(requisito.clave, {})
    exts = [e.lower() for e in (por_req.get("extensiones") or cfg.get("extensiones_permitidas") or [".pdf", ".jpg", ".jpeg", ".png"])]
    desc = por_req.get("descripcion") or ("Formatos permitidos: " + ", ".join(exts))
    return exts, desc, por_req


def validar_archivo_requisito(ejercicio, requisito, archivo, municipio=None, fecha_documento=None, fecha_referencia=None):
    """Valida extensión, tamaño, vigencia y (cuando aplica) integridad/medidas JPG o polígono del archivo."""
    if archivo is None or not getattr(archivo, "name", ""):
        raise ValidationError(f"{requisito.clave}: debe adjuntar un archivo.")
    exts, desc, extra = extensiones_para_requisito(ejercicio, requisito)
    ext = Path(archivo.name).suffix.lower()
    if ext not in exts:
        raise ValidationError(
            f"{requisito.clave}: el archivo «{archivo.name}» tiene extensión «{ext or 'sin extensión'}» no permitida "
            f"para {clave_programa(ejercicio)}. {desc}."
        )
    if getattr(archivo, "size", 1) == 0:
        raise ValidationError(f"{requisito.clave}: el archivo «{archivo.name}» está vacío.")
    from nucleo import archivos   # D-68: el contenido corresponde a la extensión (un PDF renombrado no pasa)

    archivos.exigir_formato(archivo, exts, requisito.clave)
    if extra.get("validar_imagen_jpg"):
        archivo.seek(0)
        contenido = archivo.read()
        archivo.seek(0)
        if not contenido.startswith(b"\xff\xd8\xff"):
            raise ValidationError(
                f"{requisito.clave}: la fotografía del Guardabosque debe ser una imagen JPG válida (cabecera JPEG)."
            )
        ancho_req = extra.get("ancho_px")
        alto_req = extra.get("alto_px")
        if ancho_req and alto_req:
            dims = dimensiones_jpeg(contenido)
            if dims is None:
                raise ValidationError(
                    f"{requisito.clave}: no se pudieron leer las dimensiones de la imagen JPG (requiere {ancho_req} × {alto_req} px)."
                )
            if dims != (ancho_req, alto_req):
                raise ValidationError(
                    f"{requisito.clave}: la fotografía mide {dims[0]} × {dims[1]} px y las ROP exigen exactamente "
                    f"{ancho_req} × {alto_req} píxeles."
                )
    if extra.get("validar_poligono"):
        from . import geometria
        geom, _ = geometria.leer_archivo(archivo)
        geometria.revisar_validez(geom)
        if municipio is not None:
            try:
                geometria.validar_ubicacion_delegacion(geom, municipio)
            except ValidationError as err:
                raise ValidationError([f"{requisito.clave}: {m}" for m in err.messages])
        archivo.seek(0)
    if fecha_documento is not None:
        validar_vigencia_documento(ejercicio, requisito, fecha_documento, fecha_referencia=fecha_referencia)


def permite_archivo_probosque_siempre(ejercicio, requisito):
    """True si la regla del requisito admite «Obra en PROBOSQUE» incluso fuera de refrendo (A-07, S-9)."""
    cfg = config_programa(ejercicio)
    clave = getattr(requisito, "clave", requisito)
    return clave in set(cfg.get("requisitos_permite_archivo_probosque", []))


def es_requisito_obligatorio_en_registro(ejercicio, requisito, *, con_representante_legal=False, es_refrendo=False):
    """Indica si el requisito es obligatorio para el perfil actual (si falta, queda marcado como faltante con plazo)."""
    cfg = config_programa(ejercicio)
    if es_refrendo and cfg.get("requisitos_obligatorios_refrendo"):
        # PEG 8.1.2 k: al ratificar se pide «únicamente» el escrito; lo demás obra en PROBOSQUE y se actualiza si cambió.
        return requisito.clave in cfg["requisitos_obligatorios_refrendo"]
    if requisito.clave in set(cfg.get("requisitos_obligatorios_registro", [])):
        return True
    if con_representante_legal and requisito.clave in set(cfg.get("requisitos_representante_legal", [])):
        return True
    if es_refrendo and requisito.aplica_en_refrendo is False:
        return False  # puede cumplirse con documentación vigente en archivo de PROBOSQUE
    if requisito.es_condicional:
        return False
    return True


def _resolver_limite_regla(campo, ejercicio):
    """Calcula dinámicamente el límite superior de años a partir del ejercicio y sus reglas (B-01)."""
    regla = campo.get("max_regla")
    if not regla or not hasattr(ejercicio, "anio"):
        return campo.get("max")
    anio = int(ejercicio.anio)
    if regla == "anio_menos_edad_minima":
        edad = (ejercicio.datos or {}).get("superficie", {}).get("edad_minima_anios", 4)
        return anio - int(edad)
    if regla == "anio_ejercicio":
        return anio
    if regla == "anio_ejercicio_mas_4":
        return anio + 4
    return campo.get("max")


def campos_dinamicos_para(ejercicio, modalidad=None, es_refrendo=False):
    """Devuelve (campos_predio, secciones_programa) filtrados para la modalidad y refrendo actuales."""
    cfg = config_programa(ejercicio)
    clave_mod = getattr(modalidad, "clave", modalidad) or ""
    rfn_oblig = rfn_es_obligatorio(ejercicio, modalidad)

    def _aplica(campo):
        if campo.get("solo_refrendo") and not es_refrendo:
            return False
        if campo.get("solo_modalidades_rfn") and not rfn_oblig:
            return False
        mods = campo.get("modalidades")
        if mods and clave_mod and clave_mod not in mods:
            return False
        return True

    campos_predio = []
    for c in cfg.get("campos_predio", []):
        if not _aplica(c):
            continue
        item = dict(c)
        lim = _resolver_limite_regla(item, ejercicio)
        if lim is not None:
            item["max"] = lim
        campos_predio.append(item)

    secciones = []
    for sec in cfg.get("secciones", []):
        campos = []
        for c in sec.get("campos", []):
            if not _aplica(c):
                continue
            item = dict(c)
            if item.get("obligatorio_si_rfn"):
                item["obligatorio"] = rfn_oblig
            lim = _resolver_limite_regla(item, ejercicio)
            if lim is not None:
                item["max"] = lim
            campos.append(item)
        if campos:
            secciones.append({**sec, "campos": campos})
    return campos_predio, secciones


def _parse_fecha(valor):
    if isinstance(valor, date):
        return valor
    texto = (valor or "").strip()
    if not texto:
        return None
    try:
        return date.fromisoformat(texto)
    except ValueError:
        return None


def _parse_decimal(valor):
    if valor in (None, ""):
        return None
    try:
        return Decimal(str(valor).strip())
    except InvalidOperation:
        return None


def _edad_desde_fecha_o_curp(curp="", fecha_nacimiento=None, fecha_referencia=None):
    hoy = fecha_referencia or timezone.localdate()
    fn = _parse_fecha(fecha_nacimiento)
    limpia = (curp or "").strip().upper()
    if fn is None and RE_CURP.match(limpia):
        yy, mm, dd = int(limpia[4:6]), int(limpia[6:8]), int(limpia[8:10])
        siglo = 2000 if limpia[16].isalpha() else 1900
        try:
            fn = date(siglo + yy, mm, dd)
        except ValueError:
            fn = None
    if fn is None:
        return None
    return hoy.year - fn.year - ((hoy.month, hoy.day) < (fn.month, fn.day))


def calcular_criterios_automaticos_peg(curp="", fecha_nacimiento=None, sexo="", fecha_referencia=None):
    """Calcula automáticamente los criterios g) mujer y i) joven 18-29 de PEG (M-10) sin casilla manual."""
    limpia = (curp or "").strip().upper()
    sexo_eff = (sexo or "").strip().upper()
    if not sexo_eff and RE_CURP.match(limpia):
        sexo_eff = limpia[10]
    edad = _edad_desde_fecha_o_curp(curp=limpia, fecha_nacimiento=fecha_nacimiento, fecha_referencia=fecha_referencia)
    return {
        "peg_criterio_mujer": sexo_eff == "M",
        "peg_criterio_joven": edad is not None and 18 <= edad <= 29,
        "edad_calculada": edad,
        "sexo_calculado": sexo_eff,
    }


def validar_curp(curp, *, fecha_nacimiento=None, sexo=None, entidad_nacimiento=None,
                 exigir_mayor_edad=False, fecha_referencia=None, validar_dv=True):
    """Valida formato de CURP, dígito verificador RENAPO, fecha, sexo, entidad y mayoría de edad (M-02)."""
    errores = []
    limpia = (curp or "").strip().upper()
    if not limpia:
        return errores
    if not RE_CURP.match(limpia):
        errores.append(f"La CURP «{limpia}» no tiene el formato oficial de 18 caracteres.")
        return errores
    if validar_dv:
        dv = digito_verificador_curp(limpia[:17])
        if dv is not None and limpia[17] != dv:
            errores.append(
                f"La CURP «{limpia}» tiene un dígito verificador inválido (posición 18: «{limpia[17]}», esperado «{dv}»)."
            )
    yy = int(limpia[4:6])
    mm = int(limpia[6:8])
    dd = int(limpia[8:10])
    sexo_curp = limpia[10]
    ent_curp = limpia[11:13]
    fn = _parse_fecha(fecha_nacimiento)
    if fn is not None:
        if (fn.year % 100) != yy or fn.month != mm or fn.day != dd:
            errores.append(
                f"La fecha de nacimiento ({fn:%d/%m/%Y}) no coincide con la fecha contenida en la CURP ({limpia[4:10]})."
            )
    if sexo and sexo.upper() in ("H", "M") and sexo.upper() != sexo_curp:
        errores.append(f"El sexo capturado ({sexo.upper()}) no coincide con el sexo en la CURP ({sexo_curp}).")
    if entidad_nacimiento:
        ent_limpia = entidad_nacimiento.strip().upper()
        mapa_ent = {normalizar_texto(e["etiqueta"]): e["clave"] for e in catalogos_generales().get("entidades_federativas", [])}
        claves_validas = {e["clave"] for e in catalogos_generales().get("entidades_federativas", [])}
        clave_ent = ent_limpia if ent_limpia in claves_validas else mapa_ent.get(normalizar_texto(entidad_nacimiento))
        if clave_ent and clave_ent != ent_curp:
            errores.append(
                f"La entidad de nacimiento ({entidad_nacimiento}) no coincide con la clave de entidad en la CURP ({ent_curp})."
            )
    if exigir_mayor_edad:
        edad = _edad_desde_fecha_o_curp(curp=limpia, fecha_nacimiento=fn, fecha_referencia=fecha_referencia)
        if edad is not None and edad < 18:
            errores.append(f"La persona Guardabosque debe ser mayor de edad (18 años o más; edad calculada: {edad} años).")
    return errores


def validar_rfc(rfc, *, curp="", es_fisica=True):
    """Valida formato de RFC y consistencia con los primeros 10 caracteres de la CURP en personas físicas."""
    errores = []
    limpio = (rfc or "").strip().upper()
    if not limpio:
        return errores
    patron = RE_RFC_FISICA if es_fisica else RE_RFC_MORAL
    if not patron.match(limpio):
        esperado = "13 caracteres (persona física)" if es_fisica else "12 caracteres (persona moral / núcleo agrario)"
        errores.append(f"El RFC «{limpio}» no tiene el formato oficial de {esperado}.")
        return errores
    curp_l = (curp or "").strip().upper()
    if es_fisica and len(curp_l) >= 10 and limpio[:10] != curp_l[:10]:
        errores.append(
            f"El RFC ({limpio[:10]}…) no coincide con los primeros 10 caracteres de la CURP ({curp_l[:10]}…)."
        )
    return errores


def _validar_telefono(valor, etiqueta):
    if not (valor or "").strip():
        return None
    digs = _solo_digitos(valor)
    if len(digs) != 10:
        return f"«{etiqueta}» debe tener exactamente 10 dígitos (capturado: {len(digs)})."
    return None


def dependencia_activa(campo_cfg, valores, *, por_omision_si_falta=False):
    """Evalúa ``depende_de: {campo, valor}`` para saber si un campo dependiente está activo (A-06)."""
    dep = campo_cfg.get("depende_de")
    if not dep:
        return True
    ctrl = dep.get("campo")
    esperado = dep.get("valor")
    if ctrl not in valores:
        return por_omision_si_falta
    actual = valores.get(ctrl)
    if isinstance(esperado, bool):
        return bool(actual) is esperado
    return str(actual or "").strip().lower() == str(esperado).strip().lower()


def extraer_datos_post(post_data, ejercicio, modalidad=None, es_refrendo=False):
    """Extrae todos los campos dinámicos y de los formatos FO-PB-501-A/B, FO-PB-502 y PEG desde request.POST."""
    cfg = config_programa(ejercicio)
    campos_predio, secciones = campos_dinamicos_para(ejercicio, modalidad=modalidad, es_refrendo=es_refrendo)
    g = lambda k: (post_data.get(k) or "").strip()
    b = lambda k: post_data.get(k) in ("on", "true", "1", True)

    comisariado = {
        "presidente_nombre": g("com_presidente_nombre"),
        "presidente_primer_apellido": g("com_presidente_primer_apellido"),
        "presidente_segundo_apellido": g("com_presidente_segundo_apellido"),
        "presidente_curp": g("com_presidente_curp").upper(),
        "secretario_nombre": g("com_secretario_nombre"),
        "secretario_primer_apellido": g("com_secretario_primer_apellido"),
        "secretario_segundo_apellido": g("com_secretario_segundo_apellido"),
        "secretario_curp": g("com_secretario_curp").upper(),
        "tesorero_nombre": g("com_tesorero_nombre"),
        "tesorero_primer_apellido": g("com_tesorero_primer_apellido"),
        "tesorero_segundo_apellido": g("com_tesorero_segundo_apellido"),
        "tesorero_curp": g("com_tesorero_curp").upper(),
    }
    seg_cargo = g("seg_ben_cargo")
    seg_nombre = g("seg_ben_nombre")
    seg_ap1 = g("seg_ben_primer_apellido")
    seg_ap2 = g("seg_ben_segundo_apellido")
    seg_curp = g("seg_ben_curp").upper()
    if seg_cargo in ("presidente", "secretario", "tesorero") and not seg_nombre:
        seg_nombre = comisariado.get(f"{seg_cargo}_nombre", "")
        seg_ap1 = comisariado.get(f"{seg_cargo}_primer_apellido", "")
        seg_ap2 = comisariado.get(f"{seg_cargo}_segundo_apellido", "")
        seg_curp = comisariado.get(f"{seg_cargo}_curp", "")
    segunda_beneficiaria = {
        "cargo_comisariado": seg_cargo,
        "nombre": seg_nombre,
        "primer_apellido": seg_ap1,
        "segundo_apellido": seg_ap2,
        "curp": seg_curp,
    }
    fo_pb_502 = {
        "primer_apellido": g("f502_primer_apellido"),
        "segundo_apellido": g("f502_segundo_apellido"),
        "nombres": g("f502_nombres"),
        "fecha_nacimiento": g("f502_fecha_nacimiento"),
        "sexo": g("f502_sexo").upper(),
        "estado_civil": g("f502_estado_civil"),
        "grado_estudios": g("f502_grado_estudios"),
        "tipo_identificacion": g("f502_tipo_identificacion"),
        "folio_identificacion": g("f502_folio_identificacion"),
        "nacionalidad": g("f502_nacionalidad"),
        "entidad_nacimiento": g("f502_entidad_nacimiento"),
        "telefono_fijo": g("f502_telefono_fijo"),
        "telefono_celular": g("f502_telefono_celular"),
        "correo": g("f502_correo") or g("correo"),
        "red_social": g("f502_red_social"),
        "dom_calle": g("f502_dom_calle"),
        "dom_num_ext": g("f502_dom_num_ext"),
        "dom_num_int": g("f502_dom_num_int"),
        "dom_entre_calle": g("f502_dom_entre_calle"),
        "dom_y_calle": g("f502_dom_y_calle"),
        "dom_referencia": g("f502_dom_referencia"),
        "dom_colonia": (
            g("f502_dom_colonia_select")
            if g("f502_dom_colonia_select") and g("f502_dom_colonia_select") != "__otra__"
            else g("f502_dom_colonia")
        ),
        "dom_localidad": g("f502_dom_localidad"),
        "dom_municipio": g("f502_dom_municipio"),
        "dom_entidad": g("f502_dom_entidad"),
        "dom_cp": g("f502_dom_cp"),
        "aviso_privacidad_aceptado": b("f502_aviso_privacidad"),
    }
    predio_extra = {}
    for c in campos_predio:
        k = f"din_{c['clave']}"
        predio_extra[c["clave"]] = b(k) if c["tipo"] == "boolean" else g(k)
    for c in campos_predio:
        if not dependencia_activa(c, predio_extra, por_omision_si_falta=False):
            predio_extra[c["clave"]] = False if c["tipo"] == "boolean" else ""

    programa_extra = {}
    for sec in secciones:
        for c in sec["campos"]:
            k = f"din_{c['clave']}"
            programa_extra[c["clave"]] = b(k) if c["tipo"] == "boolean" else g(k)
    for sec in secciones:
        for c in sec["campos"]:
            if not dependencia_activa(c, programa_extra, por_omision_si_falta=False):
                programa_extra[c["clave"]] = False if c["tipo"] == "boolean" else ""

    raw_grupos = post_data.getlist("grupos_prioritarios") if hasattr(post_data, "getlist") else post_data.get("grupos_prioritarios")
    if isinstance(raw_grupos, str):
        raw_grupos = [raw_grupos]
    grupos_lista = [str(x).strip() for x in (raw_grupos or []) if str(x).strip()]
    if not grupos_lista and g("grupo_prioritario"):
        grupos_lista = [g("grupo_prioritario")]
    if not grupos_lista and not b("_grupos_enviados"):
        grupos_lista = ["ninguno"]
    grupos_lista = list(dict.fromkeys(grupos_lista))

    calidad_val = g("calidad_juridica")
    datos_res = {
        "formato": cfg.get("formato", "FO-PB-501-A"),
        "calidad_juridica": calidad_val,
        "calidad_juridica_otro": g("calidad_juridica_otro") if calidad_val == "otro" else "",
        "grupos_prioritarios": grupos_lista,
        "grupo_prioritario": grupos_lista[0] if grupos_lista else "",
        "representante_curp": g("representante_curp").upper(),
        "declaratoria_aceptada": b("declaratoria_aceptada"),
        "declaratoria_version": cfg.get("declaratoria_version", ""),
        "declaratoria_texto": cfg.get("declaratoria_texto", "") if b("declaratoria_aceptada") else "",
        "comisariado": comisariado,
        "segunda_beneficiaria": segunda_beneficiaria,
        "fo_pb_502": fo_pb_502,
        "predio_extra": predio_extra,
        "programa_extra": programa_extra,
    }
    if clave_programa(ejercicio) == "PEG":
        auto = calcular_criterios_automaticos_peg(
            curp=g("beneficiaria_curp"),
            fecha_nacimiento=fo_pb_502.get("fecha_nacimiento"),
            sexo=fo_pb_502.get("sexo"),
        )
        programa_extra["peg_criterio_mujer"] = auto["peg_criterio_mujer"]
        programa_extra["peg_criterio_joven"] = auto["peg_criterio_joven"]
    return datos_res


class ErrorDato(str):
    """Mensaje de validación que sabe a qué campo del formulario pertenece."""

    def __new__(cls, mensaje, campo=""):
        error = super().__new__(cls, mensaje)
        error.campo = campo
        return error


class Errores(list):
    """Lista de ``ErrorDato`` sin mensajes repetidos en el mismo campo."""

    def append(self, mensaje, campo=""):
        if not any(e == mensaje and e.campo in ("", campo) for e in self):
            super().append(ErrorDato(mensaje, campo or getattr(mensaje, "campo", "")))

    def extend(self, mensajes, campo=""):
        for m in mensajes:
            self.append(m, campo)


def validar_datos_solicitud(ejercicio, tipo_persona, modalidad, superficie_solicitada_ha, datos_solicitud, *,
                            es_refrendo=False, con_representante_legal=False, curp="", rfc="",
                            beneficiaria_curp="", solicitante_nombre="", localidad="", telefono="",
                            correo="", fecha_referencia=None, estricto=True, certificado_fsc_entregado=True):
    """Valida todos los campos de los formatos A/B/502/PEG y las consistencias cruzadas entre datos.

    Devuelve lista de errores (vacía si todo es válido y consistente). Cada uno dice en ``campo`` el dato del formulario
    que lo explica (U24).
    """
    errores = Errores()
    if not datos_solicitud:
        return errores
    cfg = config_programa(ejercicio)
    campos_predio, secciones = campos_dinamicos_para(ejercicio, modalidad=modalidad, es_refrendo=es_refrendo)
    tp_clave = getattr(tipo_persona, "clave", tipo_persona) or ""
    es_nucleo = tp_clave == "nucleo_agrario"
    es_fisica = tp_clave == "fisica"
    es_juridica = tp_clave in ("juridica_colectiva", "institucion_educativa_o_osc", "dependencia_publica")
    es_peg = clave_programa(ejercicio) == "PEG"
    hoy = fecha_referencia or timezone.localdate()

    # 0. Calidad jurídica (I.1) obligatoria y coherente con el tipo de persona (M-03)
    calidad = (datos_solicitud.get("calidad_juridica") or "").strip()
    calidades_validas = {c["clave"] for c in calidades_para_tipo_persona(tipo_persona)}
    if estricto and not es_peg:
        if not calidad:
            errores.append("Seleccione la calidad jurídica de la persona solicitante (apartado I.1).", campo="calidad_juridica")
        elif calidades_validas and calidad not in calidades_validas:
            etiquetas = ", ".join(c["etiqueta"] for c in calidades_para_tipo_persona(tipo_persona))
            errores.append(
                f"La calidad jurídica «{calidad}» no corresponde al tipo de persona elegido (permitidas: {etiquetas}).",
                campo="calidad_juridica",
            )
    elif calidad and calidades_validas and calidad not in calidades_validas:
        errores.append(f"La calidad jurídica «{calidad}» no es coherente con el tipo de persona elegido.", campo="calidad_juridica")
    if calidad == "otro" and not (datos_solicitud.get("calidad_juridica_otro") or "").strip():
        errores.append("Seleccionó «Otro» en calidad jurídica (I.1): especifique cuál.", campo="calidad_juridica_otro")

    # 0.b Localidad del predio obligatoria en formatos oficiales (M-01)
    if estricto and not (localidad or "").strip() and not es_peg:
        errores.append("Capture la localidad o paraje del predio (apartado II, Datos del predio).", campo="localidad")

    # 0.c Grupos prioritarios (lista múltiple; catálogo del formato A=7, B=8; «ninguno» excluyente; Paso 09)
    grupos_validos = {g["clave"] for g in grupos_prioritarios_para(ejercicio)}
    raw_gp = datos_solicitud.get("grupos_prioritarios")
    if raw_gp is None:
        gp_unico = (datos_solicitud.get("grupo_prioritario") or "").strip()
        grupos_sel = [gp_unico] if gp_unico else (["ninguno"] if not estricto else [])
    elif isinstance(raw_gp, str):
        grupos_sel = [raw_gp.strip()] if raw_gp.strip() else []
    else:
        grupos_sel = [str(x).strip() for x in raw_gp if str(x).strip()]
    if estricto and not es_peg and not grupos_sel:
        errores.append("Seleccione al menos una opción en grupos prioritarios (apartado I.4).", campo="grupos_prioritarios")
    if "ninguno" in grupos_sel and len(grupos_sel) > 1:
        errores.append("La opción «Ninguno» en grupos prioritarios es excluyente: no puede combinarse con otros grupos.", campo="grupos_prioritarios")
    for g_clave in grupos_sel:
        if grupos_validos and g_clave not in grupos_validos:
            errores.append(f"El grupo prioritario «{g_clave}» no pertenece al catálogo del formato {cfg.get('formato')}.", campo="grupos_prioritarios")

    # 1. Comisariado (Presidente, Secretario, Tesorero) + CURPs en Núcleos Agrarios (M-05)
    com = datos_solicitud.get("comisariado") or {}
    if es_nucleo and cfg.get("requiere_comisariado_en_nucleo", True):
        for cargo, pref in [("Presidente(a)", "presidente"), ("Secretario(a)", "secretario"), ("Tesorero(a)", "tesorero")]:
            if estricto:
                if not (com.get(f"{pref}_nombre") or "").strip() or not (com.get(f"{pref}_primer_apellido") or "").strip():
                    errores.append(
                        f"Núcleo agrario: capture el nombre y primer apellido del {cargo} del Comisariado "
                        f"(apartado I.3 de {cfg.get('formato', 'Solicitud Única')}).",
                        campo=f"com_{pref}_nombre",
                    )
                if not (com.get(f"{pref}_curp") or "").strip():
                    errores.append(f"Núcleo agrario: capture la CURP del {cargo} del Comisariado.", campo=f"com_{pref}_curp")
            if (com.get(f"{pref}_curp") or "").strip():
                errores.extend(validar_curp(com[f"{pref}_curp"]), campo=f"com_{pref}_curp")

    # CURP del representante legal (M-05)
    rep_curp = (datos_solicitud.get("representante_curp") or "").strip().upper()
    if estricto and (con_representante_legal or es_juridica) and not es_peg and not rep_curp:
        errores.append("Capture la CURP de la persona representante legal.", campo="representante_curp")
    if rep_curp:
        errores.extend(validar_curp(rep_curp), campo="representante_curp")

    # 2. Segunda persona beneficiaria en TODOS los tipos de persona de CC/PS/RHF/MFS/PSA (A-02)
    seg = datos_solicitud.get("segunda_beneficiaria") or {}
    if cfg.get("requiere_segunda_beneficiaria"):
        seg_nom = (seg.get("nombre") or "").strip()
        seg_ap1 = (seg.get("primer_apellido") or "").strip()
        seg_ap2 = (seg.get("segundo_apellido") or "").strip()
        seg_cargo = (seg.get("cargo_comisariado") or "").strip()
        if estricto and (not seg_nom or not seg_ap1):
            errores.append(
                f"Designe a la segunda persona beneficiaria (nombre y primer apellido, apartado I.3 de {cfg.get('formato')}).",
                campo="seg_ben_nombre",
            )
        if es_nucleo and seg_nom and seg_ap1:
            permite_suplente = bool(cfg.get("permite_suplente_segunda_beneficiaria"))
            nombres_com = set()
            for pref in ("presidente", "secretario", "tesorero"):
                n_c = normalizar_texto(f"{com.get(f'{pref}_nombre', '')} {com.get(f'{pref}_primer_apellido', '')}")
                if n_c:
                    nombres_com.add(n_c)
            nombre_seg_norm = normalizar_texto(f"{seg_nom} {seg_ap1}")
            es_suplente = permite_suplente and seg_cargo == "suplente"
            if not es_suplente and nombres_com and nombre_seg_norm not in nombres_com:
                extra_txt = " o marque que es suplente del Comisariado (MFS)" if permite_suplente else ""
                errores.append(
                    "En núcleos agrarios, la segunda persona beneficiaria debe ser integrante del Comisariado "
                    f"(Presidente, Secretario o Tesorero{extra_txt}, ROP 8.1.1.2 fr. III).",
                    campo="seg_ben_nombre",
                )
    if seg.get("curp"):
        errores.extend(validar_curp(seg["curp"]), campo="seg_ben_curp")

    # 3. FO-PB-502 completo (M-01) y consistencia cruzada CURP / RFC / nombre / entidad / CP / teléfonos (M-02)
    campos_s2 = campos_seccion_2_para(ejercicio, tipo_persona)
    f502 = datos_solicitud.get("fo_pb_502") or {}
    if es_peg:
        curp_objetivo, campo_curp = beneficiaria_curp, "beneficiaria_curp"
    elif es_fisica:
        curp_objetivo, campo_curp = curp, "curp"
    elif es_nucleo:
        curp_objetivo = (com.get("presidente_curp") or rep_curp or curp)
        campo_curp = "com_presidente_curp"
    else:
        curp_objetivo, campo_curp = (rep_curp or curp), "representante_curp"

    if estricto and cfg.get("requiere_fo_pb_502"):
        obligatorios_502 = [
            ("nombres", "Nombre(s) en FO-PB-502"),
            ("primer_apellido", "Primer apellido en FO-PB-502"),
            ("fecha_nacimiento", "Fecha de nacimiento en FO-PB-502"),
            ("sexo", "Sexo (H/M) en FO-PB-502"),
            ("estado_civil", "Estado civil en FO-PB-502"),
            ("grado_estudios", "Grado de estudios en FO-PB-502"),
            ("entidad_nacimiento", "Entidad de nacimiento en FO-PB-502"),
            ("nacionalidad", "Nacionalidad en FO-PB-502"),
            ("tipo_identificacion", "Tipo de identificación oficial en FO-PB-502"),
            ("folio_identificacion", "Clave o folio de la identificación oficial en FO-PB-502"),
            ("telefono_celular", "Teléfono celular en FO-PB-502"),
            ("correo", "Correo electrónico para notificaciones en FO-PB-502"),
            ("dom_calle", "Calle del domicilio en FO-PB-502"),
            ("dom_num_ext", "Número exterior del domicilio en FO-PB-502"),
            ("dom_entre_calle", "Entre qué calle se ubica el domicilio en FO-PB-502"),
            ("dom_y_calle", "Y qué calle se ubica el domicilio en FO-PB-502"),
            ("dom_referencia", "Otra referencia del domicilio en FO-PB-502"),
            ("dom_colonia", "Colonia del domicilio en FO-PB-502"),
            ("dom_localidad", "Localidad del domicilio en FO-PB-502"),
            ("dom_municipio", "Municipio del domicilio en FO-PB-502"),
            ("dom_entidad", "Entidad del domicilio en FO-PB-502"),
            ("dom_cp", "Código postal del domicilio en FO-PB-502"),
        ]
        for clave_f, etiqueta_f in obligatorios_502:
            if not (f502.get(clave_f) or "").strip():
                campo_f = "f502_dom_colonia_select" if clave_f == "dom_colonia" else f"f502_{clave_f}"
                errores.append(f"Falta completar: {etiqueta_f}.", campo=campo_f)
        # Segundo apellido, teléfono fijo, red social y número interior son opcionales (A-01 / DEC-2):
        # si van vacíos no requieren casilla «No tiene» y el FO-PB-502 imprime igual.
        num_int = (f502.get("dom_num_int") or "").strip()
        if num_int:
            if len(num_int) > 30:
                errores.append("El número interior del domicilio no debe exceder 30 caracteres.", campo="f502_dom_num_int")
            elif not re.match(r"^[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ\s\-\.#/]+$", num_int):
                errores.append("El número interior contiene caracteres no válidos.", campo="f502_dom_num_int")
        if not f502.get("aviso_privacidad_aceptado"):
            errores.append("Debe confirmar la aceptación del Aviso de Privacidad del formato FO-PB-502.", campo="f502_aviso_privacidad")
    elif estricto and es_peg:
        # En PEG no aplica FO-PB-502 (M-09), pero sí los datos básicos del Guardabosque y el correo obligatorio (A-01, R-1)
        for clave_f, etiqueta_f in [
            ("fecha_nacimiento", "Fecha de nacimiento del Guardabosque"),
            ("sexo", "Sexo (H/M) del Guardabosque"),
            ("dom_calle", "Domicilio del Guardabosque (calle)"),
            ("dom_cp", "Código postal del domicilio del Guardabosque"),
        ]:
            if not (f502.get(clave_f) or "").strip():
                errores.append(f"Falta completar: {etiqueta_f}.", campo=f"f502_{clave_f}")
    if estricto and campos_s2.get("correo", {}).get("obligatorio"):
        correo_oblig = (correo or f502.get("correo") or "").strip()
        if not correo_oblig:
            errores.append("Capture un correo electrónico de contacto para el envío de avisos.", campo="correo")
        elif not RE_CORREO.match(correo_oblig):
            errores.append("El correo electrónico de contacto no tiene un formato válido.", campo="correo")

    if correo and not RE_CORREO.match(correo.strip()):
        errores.append("El correo electrónico de contacto no tiene un formato válido.", campo="correo")

    if f502.get("correo") and not RE_CORREO.match(f502["correo"].strip()):
        errores.append("El correo electrónico en FO-PB-502 no tiene un formato válido.", campo="f502_correo")

    if f502.get("dom_cp"):
        cp_txt = f502["dom_cp"].strip()
        if not RE_CP.match(cp_txt):
            errores.append("El código postal del domicilio debe tener 5 dígitos.", campo="f502_dom_cp")
        else:
            ent_dom = normalizar_texto(f502.get("dom_entidad") or "Estado de México")
            if "MEXICO" in ent_dom and "CIUDAD" not in ent_dom:
                cp_num = int(cp_txt)
                if not (50000 <= cp_num <= 57999):
                    errores.append(
                        f"El código postal {cp_txt} no corresponde al rango del Estado de México (50000 a 57999).",
                        campo="f502_dom_cp",
                    )

    for tel_val, tel_et, tel_campo in [
        (telefono, "Teléfono de contacto", "telefono"),
        (f502.get("telefono_fijo"), "Teléfono fijo (FO-PB-502)", "f502_telefono_fijo"),
        (f502.get("telefono_celular"), "Teléfono celular (FO-PB-502)", "f502_telefono_celular"),
    ]:
        err_tel = _validar_telefono(tel_val, tel_et)
        if err_tel:
            errores.append(err_tel, campo=tel_campo)

    # Cotejo nombre de persona física contra FO-PB-502 (M-02)
    if es_fisica and solicitante_nombre and (f502.get("nombres") or "").strip() and (f502.get("primer_apellido") or "").strip():
        partes_502 = [f502.get("nombres", ""), f502.get("primer_apellido", ""), f502.get("segundo_apellido", "")]
        nom_502 = normalizar_texto(" ".join(p for p in partes_502 if p.strip()))
        nom_sol = normalizar_texto(solicitante_nombre)
        if nom_502 and nom_sol and set(nom_502.split()) != set(nom_sol.split()):
            errores.append(
                f"El nombre de la persona solicitante («{solicitante_nombre}») no coincide con el capturado en "
                f"FO-PB-502 («{' '.join(p for p in partes_502 if p.strip())}»).",
                campo="solicitante_nombre",
            )

    if curp_objetivo:
        errores.extend(validar_curp(
            curp_objetivo,
            fecha_nacimiento=f502.get("fecha_nacimiento"),
            sexo=f502.get("sexo"),
            entidad_nacimiento=f502.get("entidad_nacimiento"),
            exigir_mayor_edad=es_peg,
            fecha_referencia=hoy,
        ), campo=campo_curp)
    elif estricto and (
        campos_s2.get("curp", {}).get("obligatorio")
        or campos_s2.get("beneficiaria_curp", {}).get("obligatorio")
    ):
        etiqueta = "del Guardabosque" if es_peg else "de la persona solicitante"
        errores.append(f"Capture la CURP actualizada {etiqueta}.", campo=campo_curp)
    if rfc:
        errores.extend(validar_rfc(rfc, curp=curp if es_fisica else "", es_fisica=es_fisica), campo="rfc")

    # 4. Declaratoria oficial literal (A-03)
    if estricto and not datos_solicitud.get("declaratoria_aceptada"):
        errores.append(f"Debe confirmar la «{cfg.get('declaratoria_titulo', 'Declaratoria de no litigio')}».", campo="declaratoria_aceptada")

    # 5. Campos dinámicos del predio (Sección II) y vigencia del órgano en PEG (M-09)
    predio_extra = datos_solicitud.get("predio_extra") or {}
    if estricto:
        for c in campos_predio:
            if c.get("obligatorio") and not str(predio_extra.get(c["clave"], "")).strip():
                errores.append(f"Falta completar en datos del predio: «{c['etiqueta']}».", campo=f"din_{c['clave']}")
    if predio_extra.get("predio_certificado") == "si" and not (predio_extra.get("tipo_certificado") or "").strip():
        errores.append("Indicó que el predio está certificado: especifique el tipo de certificado.", campo="din_tipo_certificado")
    if predio_extra.get("otro_programa_apoyo") == "si" and not (predio_extra.get("otro_programa_donde") or "").strip():
        errores.append("Indicó que recibe otro apoyo federal/estatal/municipal: especifique en qué programa o dependencia.", campo="din_otro_programa_donde")
    if cfg.get("requiere_vigencia_organo"):
        ini = _parse_fecha(predio_extra.get("vigencia_representacion_inicio"))
        fin = _parse_fecha(predio_extra.get("vigencia_representacion_fin"))
        if ini and fin and fin < ini:
            errores.append("La fecha de término de vigencia del Órgano de Representación no puede ser anterior al inicio.", campo="din_vigencia_representacion_fin")
        if fin and fin < hoy and not plazos.modo_atemporal_activo():
            errores.append(
                f"La representación del Órgano del Comisariado venció el {fin:%d/%m/%Y} y debe estar vigente en la "
                f"fecha de recepción ({hoy:%d/%m/%Y}, ROP PEG 8.1.1.2).",
                campo="din_vigencia_representacion_fin",
            )

    # 6. Superficie solicitada contra rango (incluyendo FSC en PSAHEM, A-04) y desglose obligatorio (M-11)
    prog_extra = datos_solicitud.get("programa_extra") or {}
    clave_mod = getattr(modalidad, "clave", modalidad) or ""
    if cfg.get("usa_superficie"):
        sup = _parse_decimal(superficie_solicitada_ha)
        if estricto and (sup is None or sup <= 0):
            errores.append("Capture la superficie solicitada (ha) mayor a cero.", campo="superficie_solicitada_ha")
        if sup is not None and sup > 0:
            conds = reglas.condiciones_desde_datos(
                ejercicio, datos_solicitud, certificado_entregado=certificado_fsc_entregado,
            )
            rango = reglas.rango_superficie(ejercicio, modalidad, condiciones=conds)
            dentro = reglas.en_rango(rango, sup)
            if dentro is False:
                errores.append(
                    f"La superficie solicitada ({sup} ha) está fuera del rango permitido por las reglas del programa "
                    f"({rango['texto']}, {rango['numeral']}).",
                    campo="superficie_solicitada_ha",
                )
            # Consistencia con desglose de superficie (M-11)
            campos_suma = [c for sec in secciones for c in sec["campos"] if c.get("suma_superficie")]
            valores_suma = [_parse_decimal(prog_extra.get(c["clave"])) for c in campos_suma]
            campo_suma = f"din_{campos_suma[0]['clave']}" if campos_suma else "superficie_solicitada_ha"
            capturados = [v for v in valores_suma if v is not None]
            exige_suma = any(clave_mod in (sec.get("exigir_suma_desglose_en_modalidades") or []) for sec in secciones)
            if estricto and exige_suma and not capturados:
                errores.append("Capture el desglose de superficie por concepto/año correspondiente a la modalidad elegida.", campo=campo_suma)
            if capturados:
                total_desglose = sum(capturados, Decimal("0"))
                if abs(total_desglose - sup) > Decimal("0.01"):
                    errores.append(
                        f"La suma del desglose de superficie ({total_desglose} ha) no coincide con la superficie total "
                        f"solicitada ({sup} ha).",
                        campo=campo_suma,
                    )

    # 7. Campos dinámicos de Sección III (incluyendo RFN obligatorio en MFS ETF y límites dinámicos B-01)
    grupos_vistos = set()
    for sec in secciones:
        for c in sec["campos"]:
            if not dependencia_activa(c, prog_extra, por_omision_si_falta=True):
                continue
            val = prog_extra.get(c["clave"], "")
            if estricto and c.get("obligatorio") and not str(val).strip():
                errores.append(f"Falta completar: «{c['etiqueta']}».", campo=f"din_{c['clave']}")
            grupo = c.get("al_menos_uno")  # PSAHEM 7.1.2: el asesor externo acredita RFN o inscripción en la CONAFOR
            if estricto and grupo and grupo not in grupos_vistos:
                grupos_vistos.add(grupo)
                opciones = [x for x in sec["campos"] if x.get("al_menos_uno") == grupo]
                if not any(str(prog_extra.get(x["clave"], "")).strip() for x in opciones):
                    errores.append("Falta completar: " + " o ".join(f"«{x['etiqueta']}»" for x in opciones) + ".", campo=f"din_{c['clave']}")
            if c["tipo"] == "integer" and str(val).strip():
                try:
                    n = int(val)
                except ValueError:
                    errores.append(f"«{c['etiqueta']}» debe ser un número entero.", campo=f"din_{c['clave']}")
                else:
                    if c.get("min") is not None and n < c["min"]:
                        errores.append(f"«{c['etiqueta']}» no puede ser menor a {c['min']}.", campo=f"din_{c['clave']}")
                    if c.get("max") is not None and n > c["max"]:
                        errores.append(f"«{c['etiqueta']}» no puede ser mayor a {c['max']}.", campo=f"din_{c['clave']}")
    if prog_extra.get("psf_telefono"):
        err_t = _validar_telefono(prog_extra["psf_telefono"], "Teléfono del Prestador")
        if err_t:
            errores.append(err_t, campo="din_psf_telefono")

    # 8. Si PSAHEM indica fondos concurrentes, pedir año y superficie
    if prog_extra.get("psa_fondos_concurrentes") == "si":
        if not str(prog_extra.get("psa_anio_convenio", "")).strip():
            errores.append("Indicó fondos concurrentes PSA-CONAFOR: capture el año del convenio.", campo="din_psa_anio_convenio")
        if not str(prog_extra.get("psa_superficie_conafor_ha", "")).strip():
            errores.append("Indicó fondos concurrentes PSA-CONAFOR: capture la superficie en convenio (ha).", campo="din_psa_superficie_conafor_ha")

    # 9. En PEG: validar CURP de cobeneficiaria solo si está activa (A-06, M-02) y fijar criterios automáticos g) e i) (M-10)
    if es_peg:
        cobenef_activa = (
            bool(prog_extra.get("peg_registrar_cobeneficiaria"))
            if "peg_registrar_cobeneficiaria" in prog_extra
            else True
        )
        if not cobenef_activa:
            prog_extra["peg_cobeneficiaria_nombre"] = ""
            prog_extra["peg_cobeneficiaria_curp"] = ""
        else:
            if (estricto and prog_extra.get("peg_registrar_cobeneficiaria")
                    and not (prog_extra.get("peg_cobeneficiaria_nombre") or "").strip()):
                errores.append("Marcó que se registra una persona cobeneficiaria: escriba su nombre (ROP PEG 8.1.6 h).", campo="din_peg_cobeneficiaria_nombre")
            cob_curp = (prog_extra.get("peg_cobeneficiaria_curp") or "").strip().upper()
            if cob_curp:
                errores.extend(validar_curp(cob_curp), campo="din_peg_cobeneficiaria_curp")
        auto = calcular_criterios_automaticos_peg(
            curp=beneficiaria_curp, fecha_nacimiento=f502.get("fecha_nacimiento"),
            sexo=f502.get("sexo"), fecha_referencia=hoy,
        )
        prog_extra["peg_criterio_mujer"] = auto["peg_criterio_mujer"]
        prog_extra["peg_criterio_joven"] = auto["peg_criterio_joven"]

    return errores


def validar_consistencia_expediente(expediente):
    """Revisión integral de consistencia de los datos capturados de un expediente (para HU-1.4 y pestaña Solicitud).

    Devuelve lista de dicts ``{"clave", "ok", "mensaje"}``.
    """
    hallazgos = []
    cfg = config_programa(expediente.ejercicio)
    datos = expediente.datos_solicitud or {}
    conds = reglas.condiciones(expediente)

    # 1. Consistencia de datos del formulario (si fueron capturados)
    if datos:
        errores_datos = validar_datos_solicitud(
            expediente.ejercicio, expediente.tipo_persona, expediente.modalidad,
            expediente.superficie_solicitada_ha, datos,
            es_refrendo=expediente.es_refrendo,
            con_representante_legal=expediente.con_representante_legal,
            curp=expediente.solicitante.curp,
            rfc=expediente.solicitante.rfc,
            beneficiaria_curp=expediente.persona_beneficiaria.curp if expediente.persona_beneficiaria else "",
            solicitante_nombre=expediente.solicitante.nombre,
            localidad=expediente.predio.localidad,
            telefono=expediente.solicitante.telefono,
            fecha_referencia=timezone.localtime(expediente.fecha_recepcion).date(),
            estricto=False,
            certificado_fsc_entregado="certificacion_FSC" in conds,
        )
        hallazgos.append({
            "clave": "datos_formato",
            "ok": not errores_datos,
            "mensaje": "Datos del formato consistentes (CURP, RFC, desgloses y campos del programa)."
            if not errores_datos else "; ".join(errores_datos),
        })
        if expediente.tipo_persona.clave == "nucleo_agrario":
            com = datos.get("comisariado") or {}
            completo = all(
                (com.get(f"{p}_nombre") or "").strip() and (com.get(f"{p}_primer_apellido") or "").strip()
                for p in ("presidente", "secretario", "tesorero")
            )
            hallazgos.append({
                "clave": "comisariado",
                "ok": completo,
                "mensaje": "Integrantes del Comisariado completos (Presidente, Secretario y Tesorero)."
                if completo else "Falta registrar Presidente(a), Secretario(a) o Tesorero(a) del Comisariado.",
            })

    # 2. Consistencia superficie solicitada vs rango (incluyendo FSC) y vs polígono vigente
    if cfg.get("usa_superficie") and expediente.superficie_solicitada_ha:
        rango = reglas.rango_superficie(expediente.ejercicio, expediente.modalidad, condiciones=conds)
        en_r = reglas.en_rango(rango, expediente.superficie_solicitada_ha)
        hallazgos.append({
            "clave": "superficie_rango",
            "ok": en_r is not False,
            "mensaje": f"Superficie solicitada ({expediente.superficie_solicitada_ha} ha) dentro de {rango['texto']}."
            if en_r is not False else f"Superficie solicitada ({expediente.superficie_solicitada_ha} ha) fuera de {rango['texto']}.",
        })

    if expediente.programa.usa_poligono:
        pol = expediente.poligonos.filter(vigente=True).first()
        if pol is not None:
            ok_mun = pol.ubicacion_municipio != "fuera"
            hallazgos.append({
                "clave": "poligono_municipio",
                "ok": ok_mun,
                "mensaje": f"Polígono vigente ({pol.superficie_ha} ha): {pol.get_ubicacion_municipio_display()}."
                if ok_mun else f"El polígono está fuera del municipio de {expediente.predio.municipio.nombre}.",
            })
            if expediente.superficie_solicitada_ha:
                dif = abs(Decimal(pol.superficie_ha) - Decimal(expediente.superficie_solicitada_ha))
                pct = (dif * 100 / max(Decimal(expediente.superficie_solicitada_ha), Decimal("0.0001")))
                coincide = pct <= Decimal("15")
                hallazgos.append({
                    "clave": "poligono_superficie",
                    "ok": coincide,
                    "mensaje": f"Superficie del polígono ({pol.superficie_ha} ha) acorde con la solicitada ({expediente.superficie_solicitada_ha} ha)."
                    if coincide else f"Diferencia de {pct:.1f} % entre superficie solicitada ({expediente.superficie_solicitada_ha} ha) y polígono ({pol.superficie_ha} ha).",
                })

    # 3. Extensiones de archivos entregados conformes al programa
    invalidos = []
    for rev in expediente.revisiones.select_related("requisito", "documento"):
        if rev.documento_id and rev.documento.archivo:
            exts, _, _ = extensiones_para_requisito(expediente.ejercicio, rev.requisito)
            ext = Path(rev.documento.archivo.name).suffix.lower()
            if ext not in exts:
                invalidos.append(f"{rev.requisito.clave} ({ext})")
    hallazgos.append({
        "clave": "extensiones_archivos",
        "ok": not invalidos,
        "mensaje": "Todos los archivos adjuntos cumplen los formatos permitidos para el programa."
        if not invalidos else "Archivos con extensión no permitida para el programa: " + ", ".join(invalidos),
    })
    return hallazgos
