"""Servicio de la interfaz móvil del técnico de campo (HU-8.6 · Paso 19)."""
import csv
from datetime import date
import io
import json
from pathlib import Path
import unicodedata

from django.contrib.gis.geos import LineString, MultiPolygon, Point, Polygon
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from nucleo import archivos, plazos, reglas
from nucleo.acuses import emitir_acuse
from nucleo.models import Documento, Evento, TipoDocumento
from nucleo.trazabilidad import registra_usuario

from . import exportar_poligono, formularios_dinamicos, geometria, servicios
from .models import EstadoVisita, MotivoCorreccion, ResultadoVisita, VisitaCampo

EXTENSIONES_FOTO = (".jpg", ".jpeg", ".png")
MAX_BYTES_FOTO = 5 * 1024 * 1024  # 5 MB por foto (almacenamiento limitado)
EXTENSIONES_PUNTOS = (".csv", ".txt")
EXTENSIONES_IMPORTAR = (".geojson", ".json", ".kml", ".zip") + EXTENSIONES_PUNTOS
MAX_BYTES_IMPORTAR = 5 * 1024 * 1024
TOLERANCIA_MUNICIPIO_GRADOS = 0.0004  # ~40 m: el límite municipal está simplificado


def _normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode("ascii")
    return texto.strip().lower().replace(" ", "_")


def vertices_de_geom(geom):
    """Vértices ``[{"lat", "lon"}]`` del anillo exterior de un polígono (sin repetir el vértice de cierre)."""
    if geom is None or geom.empty:
        raise ValidationError("El archivo no trae ningún polígono.")
    if geom.geom_type == "MultiPolygon":
        if len(geom) > 1:
            raise ValidationError(
                f"El archivo trae {len(geom)} polígonos; el levantamiento de la visita es de un solo polígono. "
                "Deje en el archivo solo el del predio."
            )
        geom = geom[0]
    if geom.geom_type != "Polygon":
        raise ValidationError("El archivo no trae un polígono.")
    anillo = list(geom.exterior_ring.coords)
    if len(anillo) > 1 and anillo[0] == anillo[-1]:
        anillo = anillo[:-1]
    return [{"lat": round(y, 7), "lon": round(x, 7)} for x, y, *_ in anillo]


def utm14_a_wgs84(este, norte):
    """Convierte UTM zona 14N (EPSG:32614) a grados decimales WGS84; devuelve ``(lat, lon)``."""
    punto = Point(float(este), float(norte), srid=32614)
    punto.transform(4326)
    return round(punto.y, 7), round(punto.x, 7)


def leer_puntos_csv(archivo):
    """Lee un CSV de vértices en grados decimales (latitud/longitud) o UTM 14N (este/norte).

    Admite separador «,», «;» o tabulador y encabezados como ``latitud_wgs84``, ``lat``, ``longitud``, ``lon``,
    ``este``/``utm_este``/``x`` y ``norte``/``utm_norte``/``y``. Sin encabezado, toma las dos primeras columnas como
    latitud y longitud (o este y norte si los valores son mayores a 180).
    """
    crudo = archivo.read()
    if isinstance(crudo, str):
        texto = crudo
    else:
        try:
            texto = crudo.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = crudo.decode("latin-1")
    lineas = [ln for ln in texto.splitlines() if ln.strip()]
    if not lineas:
        raise ValidationError("El archivo de puntos está vacío.")
    primera = lineas[0]
    separador = ";" if primera.count(";") > primera.count(",") else ("\t" if "\t" in primera and "," not in primera else ",")
    filas = list(csv.reader(io.StringIO("\n".join(lineas)), delimiter=separador))

    def es_numero(valor):
        try:
            float(str(valor).replace(" ", ""))
            return True
        except ValueError:
            return False

    encabezado = [_normalizar(c) for c in filas[0]]
    tiene_encabezado = not all(es_numero(c) for c in filas[0][:2])
    i_lat = i_lon = i_este = i_norte = None
    if tiene_encabezado:
        for i, nombre in enumerate(encabezado):
            if i_lat is None and nombre.startswith("lat"):
                i_lat = i
            elif i_lon is None and (nombre.startswith("lon") or nombre.startswith("lng")):
                i_lon = i
            elif i_este is None and nombre in ("este", "utm_este", "x", "e", "easting", "este_utm"):
                i_este = i
            elif i_norte is None and nombre in ("norte", "utm_norte", "y", "n", "northing", "norte_utm"):
                i_norte = i
        datos = filas[1:]
        if (i_lat is None or i_lon is None) and (i_este is None or i_norte is None):
            raise ValidationError(
                "No se encontraron las columnas de coordenadas. Use «latitud» y «longitud» (grados decimales) "
                "o «este» y «norte» (UTM 14N)."
            )
    else:
        datos = filas
    usar_utm = (i_lat is None or i_lon is None) and i_este is not None
    vertices = []
    for num, fila in enumerate(datos, start=2 if tiene_encabezado else 1):
        try:
            if tiene_encabezado and not usar_utm:
                a, b = fila[i_lat], fila[i_lon]
            elif tiene_encabezado:
                a, b = fila[i_este], fila[i_norte]
            else:
                a, b = fila[0], fila[1]
            a = float(str(a).replace(" ", ""))
            b = float(str(b).replace(" ", ""))
        except (IndexError, ValueError):
            raise ValidationError(f"Renglón {num} del archivo de puntos: la coordenada no es un número.")
        if usar_utm or (not tiene_encabezado and abs(a) > 180):
            lat, lon = utm14_a_wgs84(a, b)
        else:
            lat, lon = a, b
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValidationError(f"Renglón {num} del archivo de puntos: coordenada fuera de rango geográfico.")
        vertices.append({"lat": round(lat, 7), "lon": round(lon, 7)})
    if len(vertices) > 1 and vertices[0] == vertices[-1]:
        vertices = vertices[:-1]
    if len(vertices) < 3:
        raise ValidationError("El archivo de puntos debe traer al menos 3 vértices.")
    return vertices


def vertices_desde_archivo(archivo):
    """B-01 · Vértices de un archivo importado en /campo/: GeoJSON, KML, Shapefile .zip o CSV de puntos."""
    nombre = Path(getattr(archivo, "name", "") or "").name
    ext = Path(nombre).suffix.lower()
    if ext not in EXTENSIONES_IMPORTAR:
        raise ValidationError(
            "Formato no admitido. Use GeoJSON (.geojson/.json), KML (.kml), Shapefile en .zip o CSV de puntos (.csv)."
        )
    if getattr(archivo, "size", 0) and archivo.size > MAX_BYTES_IMPORTAR:
        raise ValidationError("El archivo excede el tamaño máximo de 5 MB.")
    if ext in EXTENSIONES_PUNTOS:
        return leer_puntos_csv(archivo)
    geom, _ = geometria.leer_archivo(archivo)
    return vertices_de_geom(geom)


def terreno_declarado_vertices(visita):
    """B-01 · Vértices del terreno declarado por la persona, para usarlos como base del levantamiento."""
    geom, doc = servicios.geometria_terreno_declarado(visita.expediente)
    if geom is None:
        if doc is None:
            raise ValidationError("La persona solicitante no entregó terreno declarado; capture los vértices en campo.")
        raise ValidationError(
            "El terreno declarado no es un archivo geográfico (GeoJSON, KML o Shapefile); consúltelo con «Ver archivo» "
            "y capture los vértices en campo."
        )
    return vertices_de_geom(geom), doc


def _limpiar_vertices(vertices):
    pts = []
    for v in vertices:
        if isinstance(v, dict):
            pts.append((float(v["lon"]), float(v["lat"])))
        else:
            pts.append((float(v[1]), float(v[0])))
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    return pts


def diagnosticar_vertices(vertices):
    """B-01 · Problemas de la lista de vértices que dicen qué vértice falla: repetidos y lados que se cruzan."""
    try:
        pts = _limpiar_vertices(vertices)
    except (KeyError, IndexError, TypeError, ValueError):
        return []
    problemas = []
    vistos = {}
    for i, p in enumerate(pts, start=1):
        clave = (round(p[0], 7), round(p[1], 7))
        if clave in vistos:
            problemas.append(f"El vértice V{i} repite las coordenadas del vértice V{vistos[clave]}; elimine uno de los dos.")
        else:
            vistos[clave] = i
    n = len(pts)
    if n >= 4 and not problemas:
        lados = [LineString(pts[i], pts[(i + 1) % n]) for i in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                if j == i + 1 or (i == 0 and j == n - 1):
                    continue  # lados contiguos: comparten un vértice
                if lados[i].intersects(lados[j]):
                    problemas.append(
                        f"Los lados V{i + 1}–V{(i + 1) % n + 1} y V{j + 1}–V{(j + 1) % n + 1} se cruzan; "
                        "revise el orden de los vértices."
                    )
    return problemas


def vertices_fuera_del_municipio(vertices, municipio):
    """B-01 · Vértices que quedan fuera del municipio del predio (con la tolerancia del límite simplificado)."""
    try:
        pts = _limpiar_vertices(vertices)
    except (KeyError, IndexError, TypeError, ValueError):
        return []
    fuera = []
    for i, (lon, lat) in enumerate(pts, start=1):
        punto = Point(lon, lat, srid=4326)
        if not municipio.geom.intersects(punto.buffer(TOLERANCIA_MUNICIPIO_GRADOS)):
            fuera.append(f"El vértice V{i} ({lat:.6f}, {lon:.6f}) queda fuera del municipio de {municipio.nombre}.")
    return fuera


def puede_programar_visita(usuario, exp):
    """B-03 · La Delegación del expediente asigna la visita (o pide la corrección del polígono) si el programa usa
    polígono y el expediente está en una etapa de polígono o tiene autorización de corrección de «Ubicación»."""
    from nucleo import correcciones as srv_corr
    from nucleo.models import EtapaCorreccion, TipoUnidad, puede_ver_expediente

    if usuario is None or not getattr(usuario, "is_authenticated", False):
        return False
    if getattr(usuario, "tipo_unidad", None) != TipoUnidad.DELEGACION or not exp.programa.usa_poligono:
        return False
    if not puede_ver_expediente(usuario, exp):
        return False
    if exp.estado.clave in servicios.ESTADOS_POLIGONO:
        return True
    return srv_corr.autorizacion_vigente(exp, EtapaCorreccion.UBICACION) is not None


def archivos_de_visita(visita):
    """B-04 · Documentos que generó el cierre de la visita: polígono (GeoJSON, KML, SHP) y fotos de evidencia."""
    docs = Documento.objects.filter(expediente=visita.expediente).order_by("id")
    return {
        "poligono": list(docs.filter(tipo=TipoDocumento.POLIGONO, datos__visita_id=visita.pk)),
        "fotos": list(docs.filter(datos__evidencia_visita=visita.pk)),
    }


@registra_usuario
def programar_visita(usuario, exp, *, tecnico, fecha, lugar, motivo_correccion_tipo="", motivo_correccion=""):
    """B-03 · Asigna la visita de campo desde «Ubicación». Si el expediente ya tiene un levantamiento verificado, la
    visita es una corrección: exige su motivo, que queda precargado para el técnico en /campo/ (B-02). U10: un polígono
    vigente sin visita (base declarada) no convierte la primera visita en corrección."""
    motivo_tipo = motivo_det = ""
    if servicios.levantamiento_verificado(exp) is not None:
        motivo_tipo, motivo_det = validar_motivo_correccion(motivo_correccion_tipo, motivo_correccion)
    with transaction.atomic():
        visita = servicios.asignar_tecnico(usuario, exp, tecnico, fecha, lugar)
        if motivo_tipo:
            visita.motivo_correccion_tipo = motivo_tipo
            visita.motivo_correccion = motivo_det
            visita._change_reason = "Corrección del polígono solicitada"
            visita.save(update_fields=["motivo_correccion_tipo", "motivo_correccion"])
            Evento.registrar(
                exp, usuario, "correccion_poligono_solicitada",
                f"Se pidió corregir el polígono ({texto_motivo(motivo_tipo, motivo_det)}); visita asignada a "
                f"{visita.tecnico.nombre} para el {visita.fecha_programada:%d/%m/%Y}.",
                datos={"visita": visita.pk, "motivo": motivo_tipo},
            )
    return visita


def requiere_motivo_correccion(visita):
    """B-02 · Si el expediente ya tiene un levantamiento verificado, la visita es una corrección y lleva motivo (U10)."""
    return servicios.levantamiento_verificado(visita.expediente) is not None


def texto_motivo(tipo, detalle):
    if not tipo:
        return ""
    etiqueta = "Otro" if tipo == MotivoCorreccion.OTRO else MotivoCorreccion(tipo).label
    detalle = (detalle or "").strip()
    return f"{etiqueta}: {detalle}" if detalle else etiqueta


def validar_motivo_correccion(tipo, detalle):
    """Devuelve ``(tipo, detalle)`` limpios o lanza ``ValidationError`` por campo (el error sale junto al campo)."""
    tipo = (tipo or "").strip()
    detalle = (detalle or "").strip()
    if tipo not in MotivoCorreccion.values:
        raise ValidationError({"motivo_correccion_tipo": "Elija el motivo de la corrección del polígono."})
    if tipo == MotivoCorreccion.OTRO and not detalle:
        raise ValidationError({"motivo_correccion": "Especifique el motivo de la corrección."})
    return tipo, detalle[:500]


def visitas_de_tecnico(usuario):
    """Visitas de campo asignadas exclusivamente a ``usuario`` (o todas si es administrador)."""
    qs = VisitaCampo.objects.select_related(
        "expediente__ejercicio__programa",
        "expediente__predio__municipio",
        "expediente__solicitante",
        "expediente__estado",
        "expediente__delegacion",
        "tecnico",
        "poligono",
        "documento_terreno",
    ).order_by("fecha_programada", "-id")
    if getattr(usuario, "es_administrador", False):
        return qs
    return qs.filter(tecnico__usuario=usuario)


def visitas_reasignadas_de(usuario):
    """B-04 · Visitas que fueron de ``usuario`` y se reasignaron a otro técnico (salen del historial).

    En /campo/ se muestran como «Reasignada» y sin enlace, en lugar de llevar a un 403 o 404 (P-86).
    """
    from nucleo.models import Tecnico

    mis_tecnicos = list(Tecnico.objects.filter(usuario=usuario).values_list("pk", flat=True))
    if not mis_tecnicos:
        return []
    ids = set(
        VisitaCampo.history.filter(tecnico_id__in=mis_tecnicos).values_list("id", flat=True).distinct()
    )
    return list(
        VisitaCampo.objects.filter(pk__in=ids)
        .exclude(tecnico_id__in=mis_tecnicos)
        .select_related("expediente__ejercicio__programa", "expediente__predio__municipio")
        .order_by("-asignada_en", "-id")
    )


def obtener_visita_tecnico(usuario, pk):
    visita = VisitaCampo.objects.select_related(
        "expediente__ejercicio__programa",
        "expediente__predio__municipio",
        "expediente__solicitante",
        "expediente__estado",
        "expediente__delegacion",
        "tecnico__usuario",
        "poligono",
        "documento_terreno",
    ).filter(pk=pk).first()
    if visita is None:
        raise PermissionDenied("No existe la visita o no tiene permiso para consultarla.")
    es_suyo = visita.tecnico and visita.tecnico.usuario_id == usuario.pk
    es_admin = getattr(usuario, "es_administrador", False)
    if not (es_suyo or es_admin):
        raise PermissionDenied("Esta visita técnica está asignada a otro técnico de campo.")
    return visita


def construir_poligono_desde_vertices(vertices):
    """Construye un MultiPolygon WGS84 a partir de una lista de vértices ``[{"lat": ..., "lon": ...}]`` o ``[[lat, lon]]``."""
    if not isinstance(vertices, list) or len(vertices) < 3:
        raise ValidationError("Capture al menos 3 vértices para cerrar el polígono del predio.")
    puntos = []
    for idx, v in enumerate(vertices, start=1):
        try:
            if isinstance(v, dict):
                lat = float(v["lat"])
                lon = float(v["lon"])
            else:
                lat = float(v[0])
                lon = float(v[1])
        except (KeyError, IndexError, TypeError, ValueError):
            raise ValidationError(f"Coordenada inválida en el vértice {idx}.")
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValidationError(f"Coordenada fuera de rango geográfico en el vértice {idx}.")
        puntos.append((lon, lat))
    if puntos[0] != puntos[-1]:
        puntos.append(puntos[0])
    try:
        poly = Polygon(puntos, srid=4326)
    except Exception as exc:
        raise ValidationError(f"No se pudo construir el polígono con los vértices capturados: {exc}")
    return MultiPolygon(poly, srid=4326)


@registra_usuario
def criterios_de_campo(exp):
    """B-06 · Criterios del expediente que se confirman en la visita (de ``aplicabilidad_criterios.json``)."""
    from dictamen.tecnico import criterios_confirmar_en_campo

    return criterios_confirmar_en_campo(exp)


def validar_confirmaciones(exp, confirmaciones, densidad_pct=None, edad_estimada_anios=None, tipo_cobertura=None):
    """B-06 · Cada criterio a confirmar lleva «Sí», «No» o «No se pudo verificar»; si se respondió «Sí» o «No», el dato
    medido que lo acompaña es obligatorio. Devuelve ``(confirmaciones, densidad, edad, tipo)`` limpios."""
    from decimal import Decimal, InvalidOperation

    from .models import RespuestaCampo, TipoCobertura

    criterios = criterios_de_campo(exp)
    if not criterios:
        return None
    confirmaciones = confirmaciones or {}
    errores = {}
    limpias = {}
    faltan = []
    datos_pedidos = set()
    for c in criterios:
        r = (confirmaciones.get(c["clave"]) or "").strip()
        if r not in RespuestaCampo.values:
            faltan.append(c["texto"])
            continue
        limpias[c["clave"]] = r
        if r in (RespuestaCampo.SI, RespuestaCampo.NO) and c.get("dato"):
            datos_pedidos.add(c["dato"])
    if faltan:
        errores["confirmaciones"] = ["Responda «Sí», «No» o «No se pudo verificar» en: " + " · ".join(faltan)]
    dens = None
    texto_dens = str(densidad_pct or "").strip().replace(",", ".")
    if texto_dens:
        try:
            dens = Decimal(texto_dens)
        except InvalidOperation:
            dens = None
        if dens is None or dens < 0 or dens > 100:
            errores["densidad_pct"] = ["Escriba la densidad o cobertura medida como un porcentaje de 0 a 100."]
            dens = None
    elif "densidad_pct" in datos_pedidos:
        errores["densidad_pct"] = ["Escriba la densidad o cobertura que midió (%)."]
    edad = None
    texto_edad = str(edad_estimada_anios or "").strip()
    if texto_edad:
        if not texto_edad.isdigit() or int(texto_edad) > 300:
            errores["edad_estimada_anios"] = ["Escriba la edad estimada en años completos."]
        else:
            edad = int(texto_edad)
    elif "edad_estimada_anios" in datos_pedidos:
        errores["edad_estimada_anios"] = ["Escriba la edad estimada de la plantación o reforestación (años)."]
    tipo = (tipo_cobertura or "").strip()
    if tipo and tipo not in TipoCobertura.values:
        errores["tipo_cobertura"] = ["Elija el tipo de cobertura de la lista."]
        tipo = ""
    elif not tipo and "tipo_cobertura" in datos_pedidos:
        errores["tipo_cobertura"] = ["Elija el tipo de cobertura que observó."]
    if errores:
        raise ValidationError(errores)
    return limpias, dens, edad, tipo


def cerrar_visita_campo(
    usuario,
    visita,
    *,
    fecha_realizada=None,
    resultado=ResultadoVisita.COINCIDE,
    geom=None,
    vertices_json=None,
    observaciones="",
    fotos=None,
    fotos_meta=None,
    motivo_correccion_tipo=None,
    motivo_correccion=None,
    confirmaciones=None,
    densidad_pct=None,
    edad_estimada_anios=None,
    tipo_cobertura=None,
):
    """Cierra la visita técnica desde la interfaz móvil `/campo/` (HU-8.6 · Paso 19).

    - Si ``resultado`` es verificado: valida geometría, municipio/Delegación y superficie mínima;
      registra ``Poligono.vigente``, guarda los 3 archivos generados (GeoJSON, KML, SHP .zip),
      adjunta las fotos de evidencia y emite la Constancia de visita técnica (PDF con tabla de
      coordenadas decimal + UTM 14N y registro de fotos).
    - Si ``resultado`` es «No verificado»: exige motivo en observaciones y registra fotos si hubo.
    """
    visita = obtener_visita_tecnico(usuario, visita.pk)
    exp = visita.expediente
    if visita.estado != EstadoVisita.ASIGNADA:
        raise ValidationError("Esta visita técnica ya fue cerrada anteriormente.")
    if resultado not in ResultadoVisita.values:
        raise ValidationError("Seleccione un resultado válido para la visita.")

    if isinstance(fecha_realizada, str) and fecha_realizada.strip():
        try:
            fecha_realizada = date.fromisoformat(fecha_realizada.strip())
        except ValueError:
            raise ValidationError("La fecha de realización no es válida.")
    fecha_realizada = fecha_realizada or timezone.localdate()

    # Validar fotos de evidencia antes de tocar la BD
    fotos_listas = []
    meta_lista = fotos_meta or []
    for idx, f in enumerate(fotos or []):
        if f is None or not getattr(f, "name", ""):
            continue
        if getattr(f, "size", 0) > MAX_BYTES_FOTO:
            raise ValidationError(f"La foto «{f.name}» excede el tamaño máximo de 5 MB.")
        archivos.exigir_formato(f, EXTENSIONES_FOTO, f"Evidencia fotográfica #{idx + 1}")
        meta = meta_lista[idx] if idx < len(meta_lista) and isinstance(meta_lista[idx], dict) else {}
        fotos_listas.append((f, meta))

    if resultado == ResultadoVisita.NO_VERIFICADO:
        with transaction.atomic():
            visita = servicios.registrar_resultado_visita(
                usuario, visita, fecha_realizada, resultado, observaciones=observaciones,
            )
            for idx, (f, meta) in enumerate(fotos_listas, start=1):
                f.seek(0)
                Documento.objects.create(
                    expediente=exp,
                    tipo=TipoDocumento.OTRO,
                    nombre=f"Evidencia visita #{visita.pk} ({idx}) · {f.name}",
                    archivo=f,
                    registrado_por=usuario,
                    unidad=usuario.unidad or exp.delegacion,
                    datos={
                        "evidencia_visita": visita.pk,
                        "descripcion": (meta.get("descripcion") or "").strip()[:300],
                        "lat": meta.get("lat"),
                        "lon": meta.get("lon"),
                        "tomada_en": meta.get("tomada_en") or timezone.now().isoformat(),
                    },
                )
        return {"visita": visita, "documentos_poligono": [], "fotos": len(fotos_listas), "constancia": None}

    # B-06: confirmaciones de campo (solo cuando la pantalla las envía; las llamadas internas sin ellas no las piden)
    datos_campo = None
    if confirmaciones is not None:
        datos_campo = validar_confirmaciones(exp, confirmaciones, densidad_pct, edad_estimada_anios, tipo_cobertura)

    # B-02: si ya hay polígono vigente, la visita es una corrección y lleva su motivo (precargado si se pidió)
    motivo_tipo = motivo_det = ""
    if requiere_motivo_correccion(visita):
        if motivo_correccion_tipo is None:
            motivo_correccion_tipo = visita.motivo_correccion_tipo
        if motivo_correccion is None:
            motivo_correccion = visita.motivo_correccion
        motivo_tipo, motivo_det = validar_motivo_correccion(motivo_correccion_tipo, motivo_correccion)

    # Construir y validar geometría (B-01: los errores dicen qué vértice falla)
    verts = None
    if geom is None and vertices_json:
        try:
            verts = json.loads(vertices_json) if isinstance(vertices_json, str) else vertices_json
        except (TypeError, ValueError):
            raise ValidationError("El formato de los vértices del polígono no es válido.")
        if isinstance(verts, list) and len(verts) >= 3:
            problemas = diagnosticar_vertices(verts)
            if problemas:
                raise ValidationError(problemas)
        geom = construir_poligono_desde_vertices(verts)
    if geom is None:
        raise ValidationError("Capture o cierre el polígono del predio en el mapa antes de concluir la visita.")

    geometria.revisar_validez(geom)
    try:
        geometria.validar_ubicacion_delegacion(geom, exp.predio.municipio)
    except ValidationError as exc:
        detalle = vertices_fuera_del_municipio(verts, exp.predio.municipio) if verts else []
        raise ValidationError(list(exc.messages) + detalle)
    sup_ha = geometria.superficie_ha(geom)

    # Validar superficie mínima del programa / concepto (Paso 11 + Paso 19)
    rango = reglas.rango_superficie(exp.ejercicio, exp.modalidad, condiciones=reglas.condiciones(exp))
    min_ha = rango.get("minima_ha")
    excl = bool(rango.get("minima_exclusiva"))
    if min_ha is not None and (sup_ha <= min_ha if excl else sup_ha < min_ha):
        num_txt = f" (ROP {rango['numeral']})" if rango.get("numeral") else ""
        op_txt = "mayor a" if excl else "de al menos"
        raise ValidationError(
            f"La superficie levantada en campo ({sup_ha} ha) es menor al mínimo permitido "
            f"({op_txt} {min_ha} ha{num_txt})."
        )

    # Generar los 3 formatos del polígono y la tabla de coordenadas
    props = {
        "folio": exp.folio,
        "predio": exp.predio.nombre,
        "municipio": exp.predio.municipio.nombre,
        "programa": exp.ejercicio.programa.clave,
        "superficie_ha": float(sup_ha),
        "tecnico": visita.tecnico.nombre,
        "fecha": fecha_realizada.isoformat(),
    }
    base_nom = f"{exp.folio}_campo"
    bytes_geojson = exportar_poligono.exportar_geojson(geom, props)
    bytes_kml = exportar_poligono.exportar_kml(geom, nombre=f"{exp.folio} · {exp.predio.nombre}")
    bytes_shp = exportar_poligono.exportar_shapefile_zip(geom, nombre_base=base_nom)
    coords = exportar_poligono.tabla_coordenadas(geom)

    with transaction.atomic():
        visita = servicios.registrar_resultado_visita(
            usuario,
            visita,
            fecha_realizada,
            resultado,
            geom=geom,
            origen="geojson",
            archivo_poligono=ContentFile(bytes_geojson, name=f"{base_nom}.geojson"),
            motivo_cambio=texto_motivo(motivo_tipo, motivo_det),
            observaciones=observaciones,
        )
        if motivo_tipo:
            visita.motivo_correccion_tipo = motivo_tipo
            visita.motivo_correccion = motivo_det
            visita._change_reason = "Motivo de la corrección del polígono"
            visita.save(update_fields=["motivo_correccion_tipo", "motivo_correccion"])
        # Guardar los tres archivos generados (GeoJSON, KML y SHP .zip) como documentos del expediente
        docs_pol = []
        for etiqueta, nom_arch, contenido, fmt in (
            ("Polígono levantado en campo (GeoJSON)", f"{base_nom}.geojson", bytes_geojson, "geojson"),
            ("Polígono levantado en campo (KML)", f"{base_nom}.kml", bytes_kml, "kml"),
            ("Polígono levantado en campo (Shapefile .zip)", f"{base_nom}_shp.zip", bytes_shp, "shp"),
        ):
            docs_pol.append(Documento.objects.create(
                expediente=exp,
                tipo=TipoDocumento.POLIGONO,
                nombre=etiqueta,
                archivo=ContentFile(contenido, name=nom_arch),
                registrado_por=usuario,
                unidad=usuario.unidad or exp.delegacion,
                datos={
                    "visita_id": visita.pk,
                    "formato": fmt,
                    "superficie_ha": float(sup_ha),
                    "vertices": len(coords),
                },
            ))

        # Guardar fotos de evidencia
        fotos_docs = []
        for idx, (f, meta) in enumerate(fotos_listas, start=1):
            f.seek(0)
            desc = (meta.get("descripcion") or f"Foto de campo #{idx}").strip()[:300]
            fotos_docs.append(Documento.objects.create(
                expediente=exp,
                tipo=TipoDocumento.OTRO,
                nombre=f"Evidencia fotográfica #{idx} · {desc[:60]}",
                archivo=f,
                registrado_por=usuario,
                unidad=usuario.unidad or exp.delegacion,
                datos={
                    "evidencia_visita": visita.pk,
                    "descripcion": desc,
                    "lat": meta.get("lat"),
                    "lon": meta.get("lon"),
                    "tomada_en": meta.get("tomada_en") or timezone.now().isoformat(),
                },
            ))

        # Emitir Constancia de visita técnica enriquecida con tabla de coordenadas (decimal + UTM 14N) y fotos
        detalle_coords = [
            {
                "clave": f"V{c['vertice']}",
                "texto": f"Lat {c['lat']}°, Lon {c['lon']}°",
                "estado": f"UTM 14N: E {c['utm_este']} / N {c['utm_norte']}",
            }
            for c in coords
        ]
        for idx, fd in enumerate(fotos_docs, start=1):
            d_meta = fd.datos or {}
            gps_txt = f" ({d_meta['lat']}, {d_meta['lon']})" if d_meta.get("lat") and d_meta.get("lon") else ""
            detalle_coords.append({
                "clave": f"FOTO-{idx}",
                "texto": d_meta.get("descripcion") or fd.nombre,
                "estado": f"Evidencia adjunta{gps_txt}",
            })
        if datos_campo:
            (visita.confirmaciones, visita.densidad_pct, visita.edad_estimada_anios,
             visita.tipo_cobertura) = datos_campo
            visita._change_reason = "Confirmaciones de campo (B-06)"
            visita.save(update_fields=["confirmaciones", "densidad_pct", "edad_estimada_anios", "tipo_cobertura"])
        renglones_const = [
            ("Folio de solicitud", exp.folio),
            ("Programa", str(exp.ejercicio)),
            ("Predio y municipio", f"{exp.predio.nombre} ({exp.predio.municipio.nombre})"),
            ("Técnico de campo", visita.tecnico.nombre),
            ("Fecha de la visita", f"{fecha_realizada:%d/%m/%Y}"),
            ("Lugar de reunión", visita.lugar_reunion),
            ("Resultado", visita.get_resultado_display()),
            ("Superficie levantada (UTM 14N)", f"{sup_ha} ha"),
            ("Superficie solicitada", f"{exp.superficie_solicitada_ha or '—'} ha"),
            ("Diferencia de superficie", f"{visita.diferencia_superficie_pct} %" if visita.diferencia_superficie_pct is not None else "—"),
            ("Archivos generados", "GeoJSON, KML y Shapefile (.zip UTM 14N)"),
            ("Evidencia fotográfica", f"{len(fotos_docs)} fotografía(s) adjunta(s)"),
        ]
        if motivo_tipo:
            renglones_const.append(("Corrección del polígono", texto_motivo(motivo_tipo, motivo_det)))
        if datos_campo:
            from .models import RespuestaCampo

            etiquetas = dict(RespuestaCampo.choices)
            for c in criterios_de_campo(exp):
                renglones_const.append((f"Confirmación: {c['texto']}", etiquetas.get(visita.confirmaciones.get(c["clave"]), "—")))
            if visita.densidad_pct is not None:
                renglones_const.append(("Densidad o cobertura medida", f"{visita.densidad_pct.normalize():f} %"))
            if visita.edad_estimada_anios is not None:
                renglones_const.append(("Edad estimada", f"{visita.edad_estimada_anios} años"))
            if visita.tipo_cobertura:
                renglones_const.append(("Tipo de cobertura", visita.get_tipo_cobertura_display()))
        if visita.observaciones:
            renglones_const.append(("Observaciones de campo", visita.observaciones))

        constancia = emitir_acuse(
            exp,
            "constancia_visita_campo",
            "Constancia de visita técnica de campo",
            usuario,
            renglones_const,
            destinatario=exp.solicitante.nombre,
            detalle=detalle_coords,
            encabezado_detalle=["Vértice / Evidencia", "Coordenadas WGS84 / Descripción", "UTM 14N / Estado"],
            nota=(
                "Documento generado automáticamente al concluir la visita técnica de campo con los vértices "
                "levantados, el polígono vigente en GeoJSON, KML y Shapefile (.zip) y la evidencia fotográfica."
            ),
        )
        visita.constancia = constancia
        visita.save(update_fields=["constancia"])
        Evento.registrar(
            exp,
            usuario,
            "constancia_visita_campo",
            f"Constancia de visita técnica {constancia.folio} generada con {len(coords)} vértices, "
            f"3 formatos de polígono y {len(fotos_docs)} foto(s) de evidencia.",
            acuse=constancia,
            datos={"constancia": constancia.folio, "vertices": len(coords), "fotos": len(fotos_docs)},
        )
    return {
        "visita": visita,
        "documentos_poligono": docs_pol,
        "fotos": fotos_docs,
        "coordenadas": coords,
        "constancia": constancia,
    }


# ----------------------------------------------------------------------------- B-05 · cola de visitas de campo
def tope_visitas(tecnico):
    """Visitas abiertas que puede tener el técnico a la vez (el suyo o el de ``asignacion.json``)."""
    from nucleo.asignacion import config_asignacion

    if tecnico.tope_visitas:
        return tecnico.tope_visitas
    tope = config_asignacion().get("tope_visitas_tecnico")
    return int(tope) if tope else None  # None: sin tope (decisión del 10-dic)


def visitas_abiertas(tecnico):
    return VisitaCampo.objects.filter(tecnico=tecnico, estado=EstadoVisita.ASIGNADA).count()


def tecnico_de(usuario):
    """Perfil técnico activo de la Delegación ligado a la cuenta, o None."""
    from nucleo.models import Tecnico, TipoTecnico

    return (Tecnico.objects.filter(usuario=usuario, activo=True, tipo=TipoTecnico.DELEGACION)
            .select_related("municipio_base", "delegacion").first())


def _centroide_utm(municipio):
    if municipio is None or municipio.geom is None:
        return None
    return municipio.geom.centroid.transform(geometria.SRID_TRABAJO, clone=True)


def distancia_km(municipio_a, municipio_b):
    """Distancia en km entre las cabeceras (centroides) de dos municipios, calculada en UTM 14N; None si falta uno."""
    a, b = _centroide_utm(municipio_a), _centroide_utm(municipio_b)
    if a is None or b is None:
        return None
    return round(a.distance(b) / 1000, 1)


@registra_usuario
def publicar_en_cola(usuario, exp, *, fecha, lugar, motivo_correccion_tipo="", motivo_correccion=""):
    """B-05 · La Delegación publica la visita en la cola de técnicos en lugar de elegir a una persona; propone fecha y
    lugar, que el técnico que la toma confirma o ajusta."""
    from nucleo.models import Estado, TipoUnidad, puede_ver_expediente

    if getattr(usuario, "tipo_unidad", None) != TipoUnidad.DELEGACION:
        raise PermissionDenied("Esta acción le corresponde a: Delegación Regional Forestal.")
    if not puede_ver_expediente(usuario, exp):
        raise PermissionDenied("El expediente no pertenece a su unidad.")
    if not exp.programa.usa_poligono:
        raise ValidationError(f"{exp.programa.nombre} no utiliza polígono ni visita técnica de campo.")
    if exp.estado.clave not in servicios.ESTADOS_POLIGONO:
        raise ValidationError(f"El expediente está «{exp.estado}»; no se puede asignar visita de campo.")
    if exp.visitas_campo.filter(estado=EstadoVisita.ASIGNADA).exists():
        raise ValidationError("El expediente ya tiene una visita de campo por realizar.")
    motivo_tipo = motivo_det = ""
    if servicios.levantamiento_verificado(exp) is not None:   # U10: solo se corrige un levantamiento verificado
        motivo_tipo, motivo_det = validar_motivo_correccion(motivo_correccion_tipo, motivo_correccion)
    doc_terreno = servicios.documento_terreno_de(exp)
    problema = servicios.problema_base_visita(exp)
    if problema:
        raise ValidationError(problema)
    if fecha is None:
        raise ValidationError({"fecha_programada": "Indique la fecha propuesta de la visita de campo."})
    if exp.fecha_recepcion and fecha < timezone.localtime(exp.fecha_recepcion).date() and not plazos.modo_atemporal_activo():
        raise ValidationError({
            "fecha_programada": (
                f"La fecha propuesta de la visita no puede ser anterior a la recepción de la solicitud "
                f"({timezone.localtime(exp.fecha_recepcion):%d/%m/%Y})."
            ),
        })
    if not (lugar or "").strip():
        raise ValidationError({"lugar_reunion": "Indique el lugar de reunión propuesto para la visita de campo."})
    with transaction.atomic():
        visita = VisitaCampo(
            expediente=exp, documento_terreno=doc_terreno, tecnico=None, en_cola=True, asignada_por=usuario,
            fecha_programada=fecha, lugar_reunion=lugar.strip(), estado=EstadoVisita.ASIGNADA,
            motivo_correccion_tipo=motivo_tipo, motivo_correccion=motivo_det,
        )
        visita._change_reason = "Visita publicada en la cola de técnicos"
        visita.save()
        if exp.estado.clave == "recibida" and Estado.objects.filter(clave="visita_programada").exists():
            exp.estado = Estado.objects.get(clave="visita_programada")
            exp.save(update_fields=["estado"])
        Evento.registrar(
            exp, usuario, "visita_en_cola",
            f"Visita de campo publicada en la cola de técnicos para el {fecha:%d/%m/%Y} (lugar propuesto: "
            f"{lugar.strip()})" + (f"; corrección del polígono: {texto_motivo(motivo_tipo, motivo_det)}." if motivo_tipo else "."),
            estado_destino=exp.estado,
            datos={"visita": visita.pk, "fecha_programada": fecha.isoformat(), "motivo": motivo_tipo},
        )
    return visita


def estado_cola(usuario):
    """Lo que el técnico ve de la cola: ``{"tecnico", "disponible", "abiertas", "tope", "visible", "motivo"}``."""
    tec = tecnico_de(usuario)
    if tec is None:
        return {"tecnico": None, "visible": False, "motivo": "Su cuenta no tiene perfil de técnico de la Delegación."}
    abiertas, tope = visitas_abiertas(tec), tope_visitas(tec)
    if not tec.disponible:
        motivo = "Marcó «No disponible»: la cola no se muestra."
    elif tope is not None and abiertas >= tope:
        motivo = f"Tiene {abiertas} visitas abiertas (tope {tope}): cierre alguna para ver la cola."
    else:
        motivo = ""
    return {"tecnico": tec, "disponible": tec.disponible, "abiertas": abiertas, "tope": tope,
            "visible": not motivo, "motivo": motivo}


def visitas_disponibles(usuario):
    """B-05 · Visitas en cola de la Delegación del técnico y de sus programas, ordenadas por cercanía (distancia
    entre la cabecera de su municipio base y la del predio) y, con la misma distancia, por fecha. Vacío si el
    técnico está «No disponible» o ya alcanzó su tope de visitas abiertas."""
    info = estado_cola(usuario)
    if not info["visible"]:
        return []
    tec = info["tecnico"]
    qs = (VisitaCampo.objects.filter(en_cola=True, tecnico__isnull=True, estado=EstadoVisita.ASIGNADA,
                                     expediente__delegacion_id=tec.delegacion_id,
                                     expediente__ejercicio__programa__in=tec.programas.all())
          .select_related("expediente__ejercicio__programa", "expediente__predio__municipio", "expediente__solicitante")
          .distinct())
    lista = list(qs)
    for v in lista:
        v.distancia_km = distancia_km(tec.municipio_base, v.expediente.predio.municipio)
    lejos = float("inf")
    lista.sort(key=lambda v: (v.distancia_km if v.distancia_km is not None else lejos, v.fecha_programada, v.pk))
    return lista


@registra_usuario
def tomar_visita(usuario, pk, *, fecha=None, lugar=None):
    """B-05 · El técnico toma una visita de la cola. ``select_for_update``: si dos la toman a la vez, solo una persona
    la gana y la otra recibe «Ya la tomó otra persona». Puede confirmar o ajustar la fecha y el lugar propuestos."""
    info = estado_cola(usuario)
    tec = info["tecnico"]
    if tec is None:
        raise PermissionDenied(info["motivo"])
    if not info["visible"]:
        raise ValidationError(info["motivo"])
    if isinstance(fecha, str):
        try:
            fecha = date.fromisoformat(fecha.strip()) if fecha.strip() else None
        except ValueError:
            raise ValidationError("La fecha de la visita no es válida.")
    with transaction.atomic():
        visita = VisitaCampo.objects.select_for_update().filter(pk=pk).first()
        if visita is None:
            raise ValidationError("La visita ya no está en la cola.")
        if visita.tecnico_id is not None or not visita.en_cola or visita.estado != EstadoVisita.ASIGNADA:
            raise ValidationError("Ya la tomó otra persona.")
        exp = visita.expediente
        if exp.delegacion_id != tec.delegacion_id or not tec.programas.filter(pk=exp.programa.pk).exists():
            raise PermissionDenied("Esta visita no es de su Delegación o de los programas que atiende.")
        if fecha is not None and fecha < timezone.localdate() and not plazos.modo_atemporal_activo():
            raise ValidationError("La fecha de la visita no puede ser anterior a hoy.")
        anterior = (visita.fecha_programada, visita.lugar_reunion)
        visita.tecnico = tec
        visita.en_cola = False
        visita.tomada_en = timezone.now()
        if fecha is not None:
            visita.fecha_programada = fecha
        if (lugar or "").strip():
            visita.lugar_reunion = lugar.strip()[:250]
        visita._change_reason = f"Visita tomada de la cola por {tec.nombre}"
        visita.save()
        ajuste = ""
        if (visita.fecha_programada, visita.lugar_reunion) != anterior:
            ajuste = f" Ajustó la cita al {visita.fecha_programada:%d/%m/%Y} en {visita.lugar_reunion}."
        Evento.registrar(
            exp, usuario, "visita_tomada",
            f"{tec.nombre} tomó la visita de campo de la cola.{ajuste}",
            datos={"visita": visita.pk, "tecnico": tec.clave, "fecha_programada": visita.fecha_programada.isoformat()},
        )
    return visita


@registra_usuario
def liberar_visita(usuario, pk, motivo=""):
    """B-05 · El técnico devuelve a la cola una visita que tomó y aún no realiza."""
    with transaction.atomic():
        visita = VisitaCampo.objects.select_for_update().filter(pk=pk).first()
        if visita is None:
            raise PermissionDenied("No existe la visita.")
        if not (visita.tecnico_id and visita.tecnico.usuario_id == usuario.pk):
            raise PermissionDenied("Solo quien tiene la visita puede liberarla.")
        if visita.estado != EstadoVisita.ASIGNADA:
            raise ValidationError("La visita ya se cerró; no se puede liberar.")
        nombre = visita.tecnico.nombre
        visita.tecnico = None
        visita.en_cola = True
        visita.tomada_en = None
        visita._change_reason = f"Visita liberada a la cola por {nombre}"
        visita.save()
        texto = (motivo or "").strip()[:300]
        Evento.registrar(
            visita.expediente, usuario, "visita_liberada",
            f"{nombre} devolvió la visita de campo a la cola" + (f": {texto}." if texto else "."),
            datos={"visita": visita.pk, "motivo": texto},
        )
    return visita


@registra_usuario
def cambiar_disponibilidad(usuario, disponible):
    """B-05 · El técnico marca «Disponible / No disponible» (queda en el historial del catálogo de técnicos)."""
    tec = tecnico_de(usuario)
    if tec is None:
        raise PermissionDenied("Su cuenta no tiene perfil de técnico de la Delegación.")
    tec.disponible = bool(disponible)
    tec._change_reason = "Disponible para visitas" if tec.disponible else "No disponible para visitas"
    tec.save(update_fields=["disponible"])
    return tec


def disponibilidad_tecnicos(delegacion):
    """B-05 · Para la bandeja de la titular: técnicos de la Delegación con disponibilidad, visitas abiertas y tope."""
    from nucleo.models import Tecnico, TipoTecnico

    filas = []
    for tec in (Tecnico.objects.filter(delegacion=delegacion, activo=True, tipo=TipoTecnico.DELEGACION)
                .select_related("municipio_base").order_by("nombre")):
        filas.append({"tecnico": tec, "disponible": tec.disponible, "abiertas": visitas_abiertas(tec),
                      "tope": tope_visitas(tec)})
    return filas
