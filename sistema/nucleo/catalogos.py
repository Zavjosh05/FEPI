"""Carga de catálogos y reglas desde archivos JSON (los usan los comandos y las pruebas)."""
import json
import unicodedata
from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Group
from django.contrib.gis.geos import GEOSGeometry, MultiPolygon
from django.core.management.base import CommandError
from django.db import transaction
from django.utils import timezone

from .models import (
    DiaInhabil, Ejercicio, Estado, Ministracion, Modalidad, MontoApoyo, Municipio, Plazo, Programa,
    Requisito, Tecnico, TipoPersona, TipoTecnico, TipoUnidad, Transicion, Unidad,
)


def leer_json(ruta):
    ruta = Path(ruta)
    if not ruta.exists():
        raise CommandError(f"No existe el archivo {ruta}")
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(texto.lower().replace(".", " ").replace(",", " ").split())


def datos_sistema():
    """``datos/sistema.json`` leído una sola vez por proceso, como los demás archivos de ``datos/`` (``datos_contrato``,
    ``datos_dictamen``…): se consulta cientos de veces por pantalla y por trámite (plazos, montos, ajustes de las reglas).
    Quien lo usa no lo modifica."""
    return _sistema(str(settings.DATOS_DIR / "sistema.json"))


@lru_cache(maxsize=2)
def _sistema(ruta):
    return leer_json(ruta)


def datos_formularios():
    """``datos/formularios_programas.json``: el texto se lee del disco una vez por proceso y se decodifica en cada
    llamada, así que cada quien recibe su propia copia y puede modificarla (``config_programa`` arma diccionarios a
    partir de ella). Se consulta miles de veces por trámite; leerlo del disco cada vez costaba ~6 ms en las pruebas, que
    leen el código desde la carpeta de Windows montada en Docker (U17)."""
    return json.loads(_texto_json(str(settings.DATOS_DIR / "formularios_programas.json")))


@lru_cache(maxsize=4)
def _texto_json(ruta):
    ruta = Path(ruta)
    if not ruta.exists():
        raise CommandError(f"No existe el archivo {ruta}")
    return ruta.read_text(encoding="utf-8")


# ----------------------------------------------------------------------------- municipios
def cargar_municipios(ruta=None):
    ruta = ruta or settings.DATOS_DIR / "municipios_edomex.geojson"
    capa = leer_json(ruta)
    n = 0
    for f in capa["features"]:
        geom = GEOSGeometry(json.dumps(f["geometry"]), srid=4326)
        if geom.geom_type == "Polygon":
            geom = MultiPolygon(geom, srid=4326)
        p = f["properties"]
        Municipio.objects.update_or_create(clave=p["clave"], defaults={"nombre": p["nombre"], "geom": geom})
        n += 1
    return n


def empatar_municipio(nombre, por_normal):
    """Busca el municipio de IDEFOR que corresponde a un nombre de la tabla de las ROP."""
    clave = normalizar(nombre)
    if clave in por_normal:
        return por_normal[clave]
    candidatos = [m for k, m in por_normal.items() if k.startswith(clave + " ")]
    if len(candidatos) == 1:
        return candidatos[0]
    return None


# ----------------------------------------------------------------------------- unidades
def cargar_unidades(catalogos, sistema):
    tipos = sistema.get("tipos_de_unidad", {})
    programas = {p.clave: p for p in Programa.objects.all()}
    for u in catalogos.get("unidades", []):
        conf = tipos.get(u["clave"], {})
        unidad, _ = Unidad.objects.update_or_create(
            clave=u["clave"],
            defaults={"nombre": u["nombre"], "tipo": conf.get("tipo", TipoUnidad.OTRA)},
        )
        if conf.get("programas"):
            unidad.programas.set([programas[c] for c in conf["programas"] if c in programas])
    for u in sistema.get("unidades_extra", []):
        Unidad.objects.update_or_create(clave=u["clave"], defaults={"nombre": u["nombre"], "tipo": u["tipo"]})


def cargar_delegaciones(catalogos):
    """Delegaciones y municipios que atiende cada una. Falla si algún nombre no empata."""
    municipios = list(Municipio.objects.all())
    if not municipios:
        raise CommandError("Primero hay que cargar los municipios.")
    por_normal = {normalizar(m.nombre): m for m in municipios}
    asignados = {}
    errores = []
    nota = catalogos.get("fuente", {}).get("documento", "")
    with transaction.atomic():
        for d in catalogos["delegaciones"]:
            unidad, _ = Unidad.objects.update_or_create(
                clave=d["clave"],
                defaults={
                    "nombre": d["nombre"], "tipo": TipoUnidad.DELEGACION, "sede": d.get("sede") or "",
                    "domicilio": d.get("domicilio") or "", "telefono": d.get("telefono") or "",
                    "asignacion_confirmada": bool(d.get("confirmada_con_cliente")),
                    "fuente_asignacion": f"Convocatoria 2026, base cuarta (líneas {d.get('lineas')}); {nota[:150]}",
                },
            )
            for nombre in d["municipios"]:
                m = empatar_municipio(nombre, por_normal)
                if m is None:
                    errores.append(f"«{nombre}» ({d['nombre']}) no empata con ningún municipio de IDEFOR")
                    continue
                if m.pk in asignados and asignados[m.pk] != unidad.pk:
                    errores.append(f"«{m.nombre}» está asignado a dos Delegaciones")
                asignados[m.pk] = unidad.pk
                m.delegacion = unidad
                m.save(update_fields=["delegacion"])
        sin_asignar = [m.nombre for m in municipios if m.pk not in asignados]
        if sin_asignar:
            errores.append("Municipios sin Delegación: " + ", ".join(sin_asignar))
        if errores:
            raise CommandError("No se pudo cargar la asignación de municipios:\n- " + "\n- ".join(errores))
    return len(asignados)


# ----------------------------------------------------------------------------- flujo y calendario
def cargar_flujo(ruta=None):
    datos = leer_json(ruta or settings.DATOS_DIR / "flujo_tramite.json")
    for e in datos["estados"]:
        Estado.objects.update_or_create(clave=e["clave"], defaults={
            "nombre": e["nombre"], "descripcion": e.get("descripcion", ""),
            "tipo_unidad_bandeja": e.get("tipo_unidad_bandeja", ""), "flujo_alterno": e.get("flujo_alterno", ""),
            "visible_para": e.get("visible_para", ""),
            "final": e.get("final", False), "color": e.get("color", "secondary"), "orden": e.get("orden", 0),
        })
    estados = {e.clave: e for e in Estado.objects.all()}
    vigentes = []
    for t in datos["transiciones"]:
        # «programa»: uno; «programas»: lista (una transición por programa); ninguno: todos.
        claves = t.get("programas") or ([t["programa"]] if t.get("programa") else [None])
        for clave in claves:
            programa = Programa.objects.get(clave=clave) if clave else None
            transicion, _ = Transicion.objects.update_or_create(
                programa=programa, origen=estados[t["origen"]], destino=estados[t["destino"]],
                tipo_unidad=t["tipo_unidad"],
                defaults={"accion": t["accion"], "requiere_motivo": t.get("requiere_motivo", False)},
            )
            vigentes.append(transicion.pk)
    # Las transiciones que ya no están en el archivo dejan de estar permitidas.
    Transicion.objects.exclude(pk__in=vigentes).delete()


def cargar_dias_inhabiles(ruta=None):
    datos = leer_json(ruta or settings.DATOS_DIR / "dias_inhabiles_2026.json")
    for d in datos["dias"]:
        DiaInhabil.objects.update_or_create(
            fecha=d["fecha"], defaults={"descripcion": d["descripcion"], "fuente": datos.get("fuente", "")[:200]},
        )
    return len(datos["dias"])


def cargar_grupos():
    for clave, nombre in TipoUnidad.choices:
        Group.objects.get_or_create(name=nombre)


def cargar_programas(sistema):
    anio = sistema["ejercicio_vigente"]
    for p in sistema["programas"]:
        programa, _ = Programa.objects.update_or_create(
            clave=p["clave"], defaults={"nombre": p["nombre"], "usa_poligono": p.get("usa_poligono", True)},
        )
        Ejercicio.objects.get_or_create(programa=programa, anio=anio)


def cargar_tecnicos(ruta=None):
    """Carga el catálogo inicial de técnicos de Delegación y prestadores con RFN desde datos/tecnicos.json."""
    ruta = ruta or settings.DATOS_DIR / "tecnicos.json"
    if not Path(ruta).exists():
        return 0
    datos = leer_json(ruta)
    programas = {p.clave: p for p in Programa.objects.all()}
    unidades = {u.clave: u for u in Unidad.objects.filter(tipo=TipoUnidad.DELEGACION)}
    n = 0
    for t in datos.get("tecnicos_delegacion", []):
        tec, _ = Tecnico.objects.update_or_create(
            clave=t["clave"],
            defaults={
                "tipo": TipoTecnico.DELEGACION, "nombre": t["nombre"],
                "delegacion": unidades.get(t.get("delegacion")), "cargo": t.get("cargo", ""),
                "vigente": True, "activo": True,
            },
        )
        tec.programas.set([programas[c] for c in t.get("programas", []) if c in programas])
        n += 1
    for p in datos.get("prestadores_rfn", []):
        tec, _ = Tecnico.objects.update_or_create(
            clave=p["clave"],
            defaults={
                "tipo": TipoTecnico.PRESTADOR, "nombre": p["nombre"], "delegacion": None,
                "cargo": "Prestador / Asesor Técnico Forestal",
                "rfn": p.get("rfn", ""), "rfn_libro": p.get("rfn_libro", ""), "rfn_tipo": p.get("rfn_tipo", ""),
                "rfn_volumen": p.get("rfn_volumen", ""), "rfn_numero": p.get("rfn_numero", ""),
                "rfn_anio": p.get("rfn_anio"), "registro_conafor": p.get("registro_conafor", ""),
                "domicilio": p.get("domicilio", ""), "telefono": p.get("telefono", ""),
                "correo": p.get("correo", ""), "vigente": p.get("vigente", True), "activo": True,
            },
        )
        tec.programas.set([programas[c] for c in p.get("programas", []) if c in programas])
        n += 1
    return n


def cargar_catalogos():
    sistema = datos_sistema()
    catalogos = leer_json(settings.REGLAS_DIR / "catalogos.json")
    with transaction.atomic():
        cargar_grupos()
        cargar_programas(sistema)
        n_mun = cargar_municipios()
        cargar_unidades(catalogos, sistema)
        n_asig = cargar_delegaciones(catalogos)
        n_tec = cargar_tecnicos()
        cargar_flujo()
        n_dias = cargar_dias_inhabiles()
    return {"municipios": n_mun, "asignados": n_asig, "tecnicos": n_tec, "dias_inhabiles": n_dias}


# ----------------------------------------------------------------------------- reglas de un programa
def _numeral(d):
    return (d.get("numeral") or "")[:200]


def vigencia(datos):
    """(fecha de inicio, fecha de fin, si es supuesta) del bloque «vigencia» del archivo de reglas. Sin él: del 1 de enero
    al 31 de diciembre del ejercicio, marcadas como supuesto."""
    anio = int(datos["ejercicio"])
    bloque = datos.get("vigencia") or {}
    inicio, fin = bloque.get("inicio") or {}, bloque.get("fin") or {}
    fecha_inicio = date.fromisoformat(inicio["fecha"]) if inicio.get("fecha") else date(anio, 1, 1)
    fecha_fin = date.fromisoformat(fin["fecha"]) if fin.get("fecha") else date(anio, 12, 31)
    if fecha_fin < fecha_inicio:
        raise ValueError(f"La vigencia de {datos['clave']} {anio} termina antes de empezar.")
    supuesta = not inicio.get("fecha") or not fin.get("fecha") or bool(inicio.get("supuesto") or fin.get("supuesto"))
    return fecha_inicio, fecha_fin, supuesta


def cargar_reglas_programa(ruta, sistema=None):
    """Carga (o actualiza) las reglas de un programa-ejercicio desde ``reglas/<CLAVE>.json``."""
    sistema = sistema or datos_sistema()
    datos = leer_json(ruta)
    programa = Programa.objects.get(clave=datos["clave"])
    ajustes = sistema.get("ajustes_reglas", {}).get(programa.clave, {})
    no_seleccionables = set(ajustes.get("modalidades_no_seleccionables", []))
    sin_documento = set(ajustes.get("requisitos_sin_documento", []))
    with transaction.atomic():
        ejercicio, _ = Ejercicio.objects.select_for_update().get_or_create(programa=programa, anio=int(datos["ejercicio"]))
        fuente = datos.get("fuente", {})
        ejercicio.fuente = fuente.get("documento", "") if isinstance(fuente, dict) else str(fuente)
        ejercicio.generado_de = None
        ejercicio.archivo_reglas = Path(ruta).name
        ejercicio.datos = {k: v for k, v in datos.items() if k not in {
            "requisitos", "plazos", "tipos_persona", "modalidades", "montos", "ministraciones"}}
        ejercicio.reglas_cargadas = timezone.now()
        ejercicio.fecha_inicio, ejercicio.fecha_fin, ejercicio.vigencia_supuesta = vigencia(datos)
        ejercicio.save()

        tipos = {}
        for i, t in enumerate(datos.get("tipos_persona", [])):
            tipos[t["clave"]], _ = TipoPersona.objects.update_or_create(
                ejercicio=ejercicio, clave=t["clave"],
                defaults={"vigente": True, "nombre": t["nombre"], "fundamento": _numeral(t), "orden": i},
            )
        modalidades = {}
        for i, m in enumerate(datos.get("modalidades", [])):
            modalidades[m["clave"]], _ = Modalidad.objects.update_or_create(
                ejercicio=ejercicio, clave=m["clave"],
                defaults={"vigente": True, "nombre": m["nombre"], "descripcion": m.get("descripcion", ""), "fundamento": _numeral(m),
                          "seleccionable": m.get("seleccionable", m["clave"] not in no_seleccionables), "orden": i},
            )
        claves = []
        for i, r in enumerate(datos.get("requisitos", [])):
            req, _ = Requisito.objects.update_or_create(
                ejercicio=ejercicio, clave=r["clave"],
                defaults={
                    "vigente": True, "texto": r["texto"], "aplica_en_refrendo": r.get("aplica_en_refrendo"),
                    "requiere_documento": r.get("requiere_documento", r["clave"] not in sin_documento),
                    "es_documento_legal": bool(r.get("es_documento_legal")), "opcional": bool(r.get("opcional")),
                    "condicion": (r.get("condicion") or "")[:300], "nota_refrendo": (r.get("nota_refrendo") or "")[:300],
                    "formato": (r.get("formato") or "")[:80], "fundamento": _numeral(r),
                    "linea_rop": r.get("linea"), "orden": i,
                },
            )
            req.tipos_persona.set([tipos[c] for c in r.get("tipos_persona", []) if c in tipos])
            req.modalidades.set([modalidades[c] for c in r.get("modalidades", []) if c in modalidades])
            claves.append(r["clave"])
        # Los expedientes anteriores conservan sus referencias a las reglas retiradas.
        ejercicio.tipos_persona.exclude(clave__in=tipos).update(vigente=False)
        ejercicio.modalidades.exclude(clave__in=modalidades).update(vigente=False, seleccionable=False)
        ejercicio.requisitos.exclude(clave__in=claves).update(vigente=False)

        for p in datos.get("plazos", []):
            Plazo.objects.update_or_create(ejercicio=ejercicio, clave=p["clave"], defaults={
                "descripcion": p.get("descripcion", ""), "cantidad": p.get("cantidad"),
                "unidad": p.get("unidad") or "otro", "fecha_fin": p.get("fecha_fin"),
                "corre_desde": (p.get("corre_desde") or "")[:300], "responsable": (p.get("responsable") or "")[:200],
                "fundamento": _numeral(p), "linea_rop": p.get("linea"),
                "datos": {k: v for k, v in p.items() if k not in {
                    "clave", "descripcion", "cantidad", "unidad", "fecha_fin", "corre_desde", "responsable",
                    "numeral", "linea"}},
            })
        ejercicio.plazos.exclude(clave__in=[p["clave"] for p in datos.get("plazos", [])]).delete()
        ejercicio.montos.all().delete()
        # La modalidad del monto viene del archivo de reglas o, si no la trae, de ajustes_reglas
        # (prefijo del concepto -> modalidad); sin ninguna, el monto vale para todas.
        por_prefijo = ajustes.get("modalidad_de_montos", {})
        for m in datos.get("montos", []):
            clave_mod = m.get("modalidad") or next(
                (mod for prefijo, mod in por_prefijo.items() if m["concepto"].startswith(prefijo)), None)
            MontoApoyo.objects.create(
                ejercicio=ejercicio, concepto=m["concepto"],
                monto=Decimal(str(m["monto"])) if m.get("monto") is not None else None,
                unidad=(m.get("unidad") or "")[:120], fundamento=_numeral(m), modalidad=modalidades.get(clave_mod),
                datos={k: v for k, v in m.items() if k not in {"concepto", "monto", "unidad", "modalidad", "numeral"}},
            )
        ejercicio.ministraciones.all().delete()
        for m in datos.get("ministraciones", []):
            Ministracion.objects.create(
                ejercicio=ejercicio, numero=m["numero"], porcentaje=Decimal(str(m["porcentaje"])),
                regimen=m.get("regimen", ""), condicion=m.get("condicion", ""), fundamento=_numeral(m),
                supuesto=bool(m.get("supuesto")),
            )
    return ejercicio


def cargar_reglas_disponibles():
    """Carga los archivos reglas/<CLAVE>.json que existan. Devuelve (cargados, faltantes)."""
    sistema = datos_sistema()
    cargados, faltantes = [], []
    for p in sistema["programas"]:
        ruta = settings.REGLAS_DIR / p["archivo_reglas"]
        if ruta.exists():
            cargados.append(cargar_reglas_programa(ruta, sistema))
        else:
            faltantes.append(p["clave"])
        # Reglas de otros años del mismo programa: reglas/<CLAVE>_<AAAA>.json (cuando se publiquen las ROP de ese año).
        for otra in sorted(settings.REGLAS_DIR.glob(f"{p['clave']}_[0-9][0-9][0-9][0-9].json")):
            cargados.append(cargar_reglas_programa(otra, sistema))
    return cargados, faltantes
