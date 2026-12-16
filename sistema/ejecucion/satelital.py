"""HU-4.2 (Cambio 2) · Revisión satelital preliminar antes de la verificación en campo.

Lee de solo lectura los rásters locales de la Calculadora forestal (Sentinel-2 L2A a 10 m, EPSG:32614)
usando únicamente GeoDjango GDAL y líneas de barrido (sin numpy ni servicios externos):
- ``edomex_serie_2023_2025/bosque_por_anio.tif`` (un bit por año: bit 0 = 2023, bit 1 = 2024, bit 2 = 2025)
- ``edomex_serie_2023_2025/cambio_2024_2025.tif`` y ``edomex_2025_2026_sepoct/cambio_2025_2026.tif``
  (0 sin bosque, 1 estable, 2 pérdida por incendio, 3 otra pérdida, 4 ganancia)
- ``edomex_serie_2023_2025/anio_perdida.tif`` (año de pérdida, p. ej. 2024 o 2025)

Es estrictamente un apoyo preliminar de gabinete:
- Solo aplica a CC, PS, RHF y PSAHEM (no MFS ni PEG).
- Nunca cambia el estado del expediente ni autoriza o bloquea pagos.
- Al registrar la verificación en campo (``ejecucion.verificacion``), liga la última revisión y anota
  si el campo confirmó o contradijo el resultado preliminar.
"""
import math
from pathlib import Path
import struct

from django.conf import settings
from django.contrib.gis.gdal import GDALRaster
from django.contrib.gis.geos import LineString
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from dictamen.comun import exigir_acceso, exigir_programa
from nucleo.models import Evento, TipoUnidad
from nucleo.trazabilidad import registra_usuario

from .comprobaciones import datos_ejecucion
from .models import ConfirmacionCampo, ResultadoSatelital, ResultadoVerificacion, RevisionSatelital


def config_satelital():
    return datos_ejecucion().get("revision_satelital") or {}


def aplica(expediente):
    return expediente.programa.clave in set(config_satelital().get("programas_aplicables") or [])


def directorio_rasters(base_dir=None):
    if base_dir is not None:
        return Path(base_dir)
    valor = getattr(settings, "CALCULADORA_RESULTADOS_DIR", None)
    return Path(valor) if valor else None


def rutas_rasters_disponibles(base_dir=None):
    """Devuelve ``{clave: Path}`` para los rásters configurados que existen en disco."""
    raiz = directorio_rasters(base_dir)
    if raiz is None or not raiz.exists() or not raiz.is_dir():
        return {}
    disponibles = {}
    for clave, rel in (config_satelital().get("corridas") or {}).items():
        ruta = raiz / rel
        if ruta.exists() and ruta.is_file():
            disponibles[clave] = ruta
    return disponibles


def disponible(base_dir=None):
    return bool(rutas_rasters_disponibles(base_dir))


def puede_revisar(usuario, expediente):
    """(True, "") si el usuario puede ejecutar la revisión satelital preliminar sobre el expediente."""
    if not aplica(expediente):
        return False, f"La revisión satelital preliminar no aplica a {expediente.programa.nombre}."
    if usuario.tipo_unidad not in (TipoUnidad.DELEGACION, TipoUnidad.DIRECCION):
        return False, "Solo la Delegación o la Dirección del programa pueden ejecutar la revisión satelital."
    try:
        exigir_acceso(usuario, expediente)
        if usuario.tipo_unidad == TipoUnidad.DIRECCION:
            exigir_programa(usuario, expediente)
    except PermissionDenied as e:
        return False, str(e)
    estados = set(config_satelital().get("estados_permitidos") or [])
    if expediente.estado.clave not in estados:
        return False, f"El expediente está «{expediente.estado}»: la revisión satelital se realiza durante la ejecución, antes de la verificación."
    if not expediente.poligonos.filter(vigente=True).exists():
        return False, "El expediente no tiene un polígono vigente registrado."
    return True, ""


# ----------------------------------------------------------------------------- lector GDAL por líneas de barrido (sin numpy)
def _intervalos_x(geom_inter):
    """Extrae intervalos (x_min, x_max) de la intersección de una línea horizontal con un polígono."""
    if geom_inter.empty:
        return []
    tipo = geom_inter.geom_type
    if tipo == "LineString":
        xs = [c[0] for c in geom_inter.coords]
        return [(min(xs), max(xs))] if len(xs) >= 2 else []
    if tipo in ("MultiLineString", "GeometryCollection"):
        res = []
        for sub in geom_inter:
            res.extend(_intervalos_x(sub))
        return res
    return []


def _muestrear_raster_en_poligono(ruta_tif, geom_wgs84):
    """Cuenta valores de píxel dentro de ``geom_wgs84`` leyendo únicamente las filas de su envolvente por scanlines.

    Devuelve ``{"conteos": {valor: n_pixeles}, "total_pixeles": n, "area_pixel_ha": float}``.
    """
    raster = GDALRaster(str(ruta_tif), write=False)
    srid = raster.srs.srid or 32614
    geom = geom_wgs84.transform(srid, clone=True) if geom_wgs84.srid != srid else geom_wgs84.clone()
    ox, pw, _, oy, _, ph = raster.geotransform
    # ph suele ser negativo (norte hacia arriba)
    area_pixel_ha = abs(pw * ph) / 10000.0

    minx, miny, maxx, maxy = geom.extent
    col_a = int(math.floor((minx - ox) / pw))
    col_b = int(math.ceil((maxx - ox) / pw))
    row_a = int(math.floor((maxy - oy) / ph)) if ph < 0 else int(math.floor((miny - oy) / ph))
    row_b = int(math.ceil((miny - oy) / ph)) if ph < 0 else int(math.ceil((maxy - oy) / ph))

    col_min = max(0, min(col_a, col_b))
    col_max = min(raster.width, max(col_a, col_b))
    row_min = max(0, min(row_a, row_b))
    row_max = min(raster.height, max(row_a, row_b))

    if col_min >= col_max or row_min >= row_max:
        return {"conteos": {}, "total_pixeles": 0, "area_pixel_ha": area_pixel_ha}

    banda = raster.bands[0]
    nodata = banda.nodata_value
    ancho = col_max - col_min
    x_izq = ox + col_min * pw - abs(pw)
    x_der = ox + col_max * pw + abs(pw)
    conteos = {}
    total = 0

    for fila in range(row_min, row_max):
        y_centro = oy + (fila + 0.5) * ph
        linea = LineString((x_izq, y_centro), (x_der, y_centro), srid=srid)
        inter = geom.intersection(linea)
        intervalos = _intervalos_x(inter)
        if not intervalos:
            continue
        mv = banda.data(offset=(col_min, fila), size=(ancho, 1), as_memoryview=True)
        fmt = mv.format.lstrip("<>=!@")
        valores = struct.unpack(f"<{ancho}{fmt}", mv.tobytes())
        vistos_fila = set()
        for xa, xb in intervalos:
            c0 = max(col_min, int(math.floor((xa - ox) / pw)))
            c1 = min(col_max - 1, int(math.floor((xb - ox) / pw)))
            for col in range(c0, c1 + 1):
                if col in vistos_fila:
                    continue
                xc = ox + (col + 0.5) * pw
                if xa <= xc <= xb:
                    vistos_fila.add(col)
                    val = int(valores[col - col_min])
                    if nodata is not None and val == int(nodata):
                        continue
                    conteos[val] = conteos.get(val, 0) + 1
                    total += 1
    return {"conteos": conteos, "total_pixeles": total, "area_pixel_ha": area_pixel_ha}


def _resumen_cambio(muestra):
    conteos = muestra["conteos"]
    px_ha = muestra["area_pixel_ha"]
    total = muestra["total_pixeles"]
    sin_bosque = conteos.get(0, 0) * px_ha
    estable = conteos.get(1, 0) * px_ha
    incendio = conteos.get(2, 0) * px_ha
    otra_perdida = conteos.get(3, 0) * px_ha
    ganancia = conteos.get(4, 0) * px_ha
    perdida = incendio + otra_perdida
    total_ha = total * px_ha
    perdida_pct = round(100.0 * perdida / total_ha, 2) if total_ha > 0 else 0.0
    return {
        "pixeles": total,
        "sin_bosque_ha": round(sin_bosque, 4),
        "estable_ha": round(estable, 4),
        "incendio_ha": round(incendio, 4),
        "otra_perdida_ha": round(otra_perdida, 4),
        "ganancia_ha": round(ganancia, 4),
        "perdida_total_ha": round(perdida, 4),
        "perdida_pct": perdida_pct,
    }


def _evaluar_resultado(expediente, cifras):
    """Aplica las reglas preliminares (supuesto configurable) de ``datos/ejecucion.json -> revision_satelital``."""
    cfg = config_satelital()
    clave = expediente.programa.clave
    reglas_prog = (cfg.get("reglas_programa") or {}).get(clave) or {}
    min_ha = float(cfg.get("superficie_minima_confiable_ha", 0.5))
    sup_ha = float(cifras.get("superficie_poligono_ha") or 0)
    pixeles = int(cifras.get("pixeles_medidos") or 0)

    if sup_ha < min_ha:
        return (
            ResultadoSatelital.NO_CONCLUYENTE,
            f"El polígono mide {sup_ha:.2f} ha (< {min_ha} ha): a 10 m de resolución satelital es poco confiable; "
            "se requiere verificación en campo.",
        )
    if pixeles == 0:
        return (
            ResultadoSatelital.NO_CONCLUYENTE,
            "No se encontraron píxeles medibles dentro del polígono (fuera de la máscara forestal o sin cobertura de "
            "los rásters cargados); se requiere verificación en campo.",
        )

    c_reciente = cifras.get("cambio_2025_2026") or cifras.get("cambio_2024_2025") or {}
    c_previo = cifras.get("cambio_2024_2025") or {}
    perdida_pct = max(float(c_reciente.get("perdida_pct") or 0), float(c_previo.get("perdida_pct") or 0))
    incendio_ha = float(c_reciente.get("incendio_ha") or 0) + float(c_previo.get("incendio_ha") or 0)
    perdida_max = float(reglas_prog.get("perdida_max_pct", 5.0))

    cobertura = cifras.get("cobertura_por_anio") or {}
    ultimo_anio = max(cobertura.keys()) if cobertura else None
    cobertura_ultimo_pct = float(cobertura[ultimo_anio]["pct"]) if ultimo_anio else None

    # Pérdida por incendio o pérdida mayor al umbral -> Posible incumplimiento en todos los programas
    if perdida_pct > perdida_max or incendio_ha > 0:
        detalle_inc = f" (incluye {incendio_ha:.2f} ha de pérdida por incendio)" if incendio_ha > 0 else ""
        return (
            ResultadoSatelital.POSIBLE_INCUMPLIMIENTO,
            f"Se detectó pérdida de cobertura arbórea de {perdida_pct:.2f} % del polígono (umbral {perdida_max:.1f} %)"
            f"{detalle_inc}; requiere confirmación en campo.",
        )

    if clave == "PSA":
        mod_clave = expediente.modalidad.clave if expediente.modalidad_id else ""
        es_baja = any(k in mod_clave.lower() for k in ("caducifolio", "semiarido", "tropical", "selva"))
        umbral_cob = float(reglas_prog.get("cobertura_min_baja_pct", 40.0) if es_baja else reglas_prog.get("cobertura_min_pct", 50.0))
        if cobertura_ultimo_pct is None:
            return (
                ResultadoSatelital.NO_CONCLUYENTE,
                "Sin serie de cobertura anual disponible para evaluar el umbral de PSAHEM; verificar en campo.",
            )
        if cobertura_ultimo_pct >= umbral_cob:
            return (
                ResultadoSatelital.PROBABLE_CUMPLIMIENTO,
                f"Cobertura arbórea de {cobertura_ultimo_pct:.1f} % en {ultimo_anio} (>= {umbral_cob:.0f} %) y pérdida "
                f"de {perdida_pct:.2f} % (< {perdida_max:.1f} %); requiere confirmación en campo.",
            )
        return (
            ResultadoSatelital.POSIBLE_INCUMPLIMIENTO,
            f"Cobertura arbórea de {cobertura_ultimo_pct:.1f} % en {ultimo_anio}, por debajo del mínimo de "
            f"{umbral_cob:.0f} % de PSAHEM; requiere confirmación en campo.",
        )

    if clave == "CC":
        umbral_cob = float(reglas_prog.get("cobertura_min_pct", 30.0))
        if cobertura_ultimo_pct is not None and cobertura_ultimo_pct >= umbral_cob:
            return (
                ResultadoSatelital.PROBABLE_CUMPLIMIENTO,
                f"Cobertura arbórea estable de {cobertura_ultimo_pct:.1f} % en {ultimo_anio} sin pérdida significativa "
                f"({perdida_pct:.2f} %); requiere confirmación en campo.",
            )
        return (
            ResultadoSatelital.NO_CONCLUYENTE,
            f"Cobertura arbórea medida de {cobertura_ultimo_pct if cobertura_ultimo_pct is not None else 0:.1f} % "
            "sin pérdida significativa; verificar densidad en campo.",
        )

    # PS y RHF: planta joven no se detecta a 10 m con NDVI 0.51 -> no concluyente salvo modalidades establecidas
    mod_clave = expediente.modalidad.clave if expediente.modalidad_id else ""
    establecidas = set(reglas_prog.get("modalidades_establecidas") or [])
    if mod_clave in establecidas:
        estable_gan = float(c_reciente.get("estable_ha") or 0) + float(c_reciente.get("ganancia_ha") or 0)
        if estable_gan > 0:
            return (
                ResultadoSatelital.PROBABLE_CUMPLIMIENTO,
                f"Modalidad establecida ({expediente.modalidad.nombre}): {estable_gan:.2f} ha estables o con ganancia "
                f"y pérdida de {perdida_pct:.2f} %; requiere confirmación en campo.",
            )
    return (
        ResultadoSatelital.NO_CONCLUYENTE,
        f"En {expediente.programa.nombre}, Sentinel-2 a 10 m (NDVI 0.51) no detecta planta joven recién establecida "
        f"(sin alertas de pérdida: {perdida_pct:.2f} %); requiere verificación en campo.",
    )


@registra_usuario
def registrar_revision_satelital(usuario, expediente, *, base_dir=None, momento=None):
    """Ejecuta la revisión satelital preliminar sobre el polígono vigente y la guarda con historial.

    Nunca cambia el estado del expediente ni autoriza pagos.
    """
    ok, motivo_err = puede_revisar(usuario, expediente)
    if not ok:
        raise (PermissionDenied if "Solo la Delegación" in motivo_err or "pertenece" in motivo_err else ValidationError)(motivo_err)
    rutas = rutas_rasters_disponibles(base_dir)
    if not rutas:
        raise ValidationError(
            "Revisión satelital no disponible: no se encontraron los rásters de la Calculadora forestal en este entorno."
        )
    poligono = expediente.poligonos.filter(vigente=True).first()
    if poligono is None:
        raise ValidationError("El expediente no tiene polígono vigente para la revisión satelital.")

    cfg = config_satelital()
    anios = cfg.get("anios_bosque") or [2023, 2024, 2025]
    cifras = {
        "superficie_poligono_ha": round(float(poligono.superficie_ha), 4),
        "pixeles_medidos": 0,
        "cobertura_por_anio": {},
        "cambio_2024_2025": None,
        "cambio_2025_2026": None,
        "ultimo_anio_perdida": None,
    }
    corridas_usadas = []

    if "bosque_por_anio" in rutas:
        m = _muestrear_raster_en_poligono(rutas["bosque_por_anio"], poligono.geom)
        corridas_usadas.append(cfg["corridas"]["bosque_por_anio"])
        cifras["pixeles_medidos"] = max(cifras["pixeles_medidos"], m["total_pixeles"])
        total_px = m["total_pixeles"]
        px_ha = m["area_pixel_ha"]
        for bit, anio in enumerate(anios):
            mascara = 1 << bit
            px_bosque = sum(n for val, n in m["conteos"].items() if (val & mascara))
            cifras["cobertura_por_anio"][str(anio)] = {
                "ha": round(px_bosque * px_ha, 4),
                "pct": round(100.0 * px_bosque / total_px, 2) if total_px > 0 else 0.0,
            }

    for clave_c in ("cambio_2024_2025", "cambio_2025_2026"):
        if clave_c in rutas:
            m = _muestrear_raster_en_poligono(rutas[clave_c], poligono.geom)
            corridas_usadas.append(cfg["corridas"][clave_c])
            cifras["pixeles_medidos"] = max(cifras["pixeles_medidos"], m["total_pixeles"])
            cifras[clave_c] = _resumen_cambio(m)

    if "anio_perdida" in rutas:
        m = _muestrear_raster_en_poligono(rutas["anio_perdida"], poligono.geom)
        corridas_usadas.append(cfg["corridas"]["anio_perdida"])
        anios_p = [val for val, n in m["conteos"].items() if val >= 2000 and n > 0]
        cifras["ultimo_anio_perdida"] = max(anios_p) if anios_p else None

    resultado, motivo = _evaluar_resultado(expediente, cifras)
    ahora = momento or timezone.now()
    with transaction.atomic():
        rev = RevisionSatelital.objects.create(
            expediente=expediente,
            poligono=poligono,
            corridas=corridas_usadas,
            cifras=cifras,
            resultado=resultado,
            motivo=motivo,
            registrada_por=usuario,
            unidad=usuario.unidad,
            registrada_en=ahora,
        )
        Evento.registrar(
            expediente, usuario, "revision_satelital",
            f"Revisión satelital preliminar ({rev.get_resultado_display()}): {motivo}",
            datos={"revision_satelital": rev.pk, "resultado": resultado, "corridas": corridas_usadas},
        )
    return rev


def confirmar_con_verificacion(verificacion_obj):
    """Liga la última revisión satelital preliminar del expediente al registrar la verificación en campo (HU-4.2)."""
    ultima = (
        RevisionSatelital.objects.filter(expediente=verificacion_obj.expediente, verificacion__isnull=True)
        .order_by("-registrada_en", "-id")
        .first()
    )
    if ultima is None:
        return None
    res_campo = verificacion_obj.resultado
    if ultima.resultado == ResultadoSatelital.NO_CONCLUYENTE:
        conf = ConfirmacionCampo.INFORMATIVA
        nota = f"La revisión satelital fue no concluyente; la verificación en campo determinó «{verificacion_obj.get_resultado_display()}»."
    elif (ultima.resultado == ResultadoSatelital.PROBABLE_CUMPLIMIENTO
          and res_campo in (ResultadoVerificacion.CUMPLE, ResultadoVerificacion.AJUSTE)):
        conf = ConfirmacionCampo.COINCIDE
        nota = f"Confirmada en campo ({verificacion_obj.get_resultado_display()})."
    elif (ultima.resultado == ResultadoSatelital.POSIBLE_INCUMPLIMIENTO
          and res_campo == ResultadoVerificacion.INCUMPLIMIENTO):
        conf = ConfirmacionCampo.COINCIDE
        nota = "Alerta satelital de posible incumplimiento confirmada en campo."
    else:
        conf = ConfirmacionCampo.DIFIERE
        nota = (
            f"El resultado preliminar satelital ({ultima.get_resultado_display()}) difiere de la verificación en "
            f"campo ({verificacion_obj.get_resultado_display()}); prevalece siempre la verificación en campo."
        )
    ultima.verificacion = verificacion_obj
    ultima.confirmacion = conf
    ultima.nota_confirmacion = nota[:300]
    ultima._change_reason = "Confirmación con verificación en campo"
    ultima.save(update_fields=["verificacion", "confirmacion", "nota_confirmacion"])
    return ultima


def _cifras_para_ficha(cifras):
    """Convierte el JSON ``cifras`` de ``RevisionSatelital`` en renglones legibles para la ficha PDF."""
    if not isinstance(cifras, dict) or not cifras:
        return []
    filas = []
    etiquetas = {
        "cobertura_2023_ha": "Cobertura arbórea 2023 (ha)",
        "cobertura_2024_ha": "Cobertura arbórea 2024 (ha)",
        "cobertura_2025_ha": "Cobertura arbórea 2025 (ha)",
        "estable_ha": "Superficie estable (ha)",
        "perdida_incendio_ha": "Pérdida por incendio (ha)",
        "otra_perdida_ha": "Otra pérdida de cobertura (ha)",
        "ganancia_ha": "Ganancia de cobertura (ha)",
        "ultimo_anio_perdida": "Último año de pérdida detectado",
        "pixeles_evaluados": "Píxeles evaluados (10 m)",
    }
    for k, v in cifras.items():
        if v is None or v == "":
            continue
        if isinstance(v, dict):
            resumen = ", ".join(f"{sk}: {sv}" for sk, sv in v.items() if sv not in (None, ""))
            if resumen:
                filas.append((etiquetas.get(k, k.replace("_", " ").capitalize()), resumen))
        else:
            filas.append((etiquetas.get(k, k.replace("_", " ").capitalize()), str(v)))
    return filas


def render_ficha_satelital_html(revision):
    """W-79 (4.4) · Renderiza el HTML de la ficha PDF de una ``RevisionSatelital``."""
    from django.template.loader import render_to_string

    exp = revision.expediente
    return render_to_string("documentos/revision_satelital_pdf.html", {
        "exp": exp,
        "revision": revision,
        "cifras_filas": _cifras_para_ficha(revision.cifras),
        "fecha_revision_local": timezone.localtime(revision.registrada_en),
        "titulo_doc": "Ficha de Revisión Satelital Preliminar",
        "folio_solicitud": exp.folio,
        "unidad_emisora": exp.delegacion.nombre if exp.delegacion_id else "PROBOSQUE",
        "fecha_local": timezone.localtime(timezone.now()),
        "pie_pagina": f"Revisión satelital · {exp.folio}",
    })


def generar_ficha_satelital_pdf(revision):
    """W-79 (4.4) · Genera el PDF al vuelo de la ficha de revisión satelital."""
    from nucleo.acuses import _pdf

    return _pdf(render_ficha_satelital_html(revision))
