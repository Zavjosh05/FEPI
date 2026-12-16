"""Sesiones del Comité (comunes a la aprobación y al seguimiento): creación, documentos y convocatoria.

La Secretaría Técnica expide la convocatoria con el orden del día, con la anticipación de las reglas
del programa (CC 9.4.2: 3 días hábiles las ordinarias, 24 horas las extraordinarias).
"""
import os
from datetime import datetime, time, timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from nucleo import dias_habiles
from nucleo.acuses import emitir_acuse
from nucleo.catalogos import leer_json
from nucleo.models import Consecutivo, Documento, TipoDocumento, TipoUnidad
from nucleo.trazabilidad import registra_usuario

from .comun import datos_dictamen, exigir_unidad
from .models import CaracterSesion, EstadoSesion, SesionComite


def _invitados(comite):
    """Invitados del Comité: listas o textos de las reglas (PEG trae permanentes en lista y especiales en un texto)."""
    invitados = []
    for clave in ("invitados_permanentes_solo_voz", "invitados_especiales_solo_voz"):
        valor = comite.get(clave)
        if isinstance(valor, list):
            invitados += valor
        elif valor:
            invitados.append(valor)
    return invitados


def integrantes_comite(ejercicio):
    """Integrantes del Comité del programa: de las reglas (``instancias.comite``; en PSAHEM
    ``instancias.comite_tecnico``, el Comité Técnico del FIPASAHEM) o de reglas/catalogos.json."""
    from django.conf import settings

    instancias = (ejercicio.datos or {}).get("instancias") or {}
    comite = instancias.get("comite") or instancias.get("comite_tecnico")
    if comite:
        return {
            "nombre": comite.get("nombre", ""), "fundamento": f"{comite.get('numeral', '')} (línea {comite.get('linea', '')})",
            "presidencia": comite.get("presidencia", ""), "secretaria_tecnica": comite.get("secretaria_tecnica", ""),
            "vocales": comite.get("vocales_con_voz_y_voto", []), "invitados": _invitados(comite),
            "composicion": comite.get("integracion", ""), "regla_sesiones": comite.get("sesiones", ""),
        }
    catalogo = leer_json(settings.REGLAS_DIR / "catalogos.json")
    clave = {"PSA": "PSAHEM"}.get(ejercicio.programa.clave, ejercicio.programa.clave)
    for c in catalogo.get("comites", []):
        if c.get("programa") == clave:
            return {"nombre": c["nombre"], "fundamento": f"líneas {c.get('lineas')}", "composicion": c.get("composicion", ""),
                    "presidencia": "", "secretaria_tecnica": "", "vocales": [], "invitados": []}
    return {"nombre": f"Comité del programa {ejercicio.programa.clave}", "vocales": [], "invitados": []}


MARCA_DEMOSTRATIVA = "Sesión demostrativa: no cumple la anticipación de las Reglas"


def demostracion_activa():
    """B-10 (S-3): la sesión inmediata solo existe con la demostración activa (``CARGAR_DEMO=1`` o
    ``"demostracion": true`` en ``datos/sistema.json``). ``settings.SESION_INMEDIATA_DEMO`` la fija en pruebas."""
    from django.conf import settings

    fijo = getattr(settings, "SESION_INMEDIATA_DEMO", None)
    if fijo is not None:
        return bool(fijo)
    if os.environ.get("CARGAR_DEMO", "0") == "1":
        return True
    return leer_json(settings.DATOS_DIR / "sistema.json").get("demostracion") is True


def integrantes_sesion(sesion):
    """B-10 · Integrantes que pueden quedar en la lista de asistencia, con su carácter y si votan (Presidencia y
    Vocales con voz y voto; la Secretaría Técnica y los invitados, con voz)."""
    datos = sesion.integrantes or {}
    lista = []
    if datos.get("presidencia"):
        lista.append({"clave": "presidencia", "caracter": "Presidencia", "nombre": datos["presidencia"], "voto": True})
    if datos.get("secretaria_tecnica"):
        lista.append({"clave": "secretaria_tecnica", "caracter": "Secretaría Técnica",
                      "nombre": datos["secretaria_tecnica"], "voto": False})
    for n, vocal in enumerate(datos.get("vocales") or [], 1):
        lista.append({"clave": f"vocal-{n}", "caracter": "Vocal", "nombre": str(vocal), "voto": True})
    for n, invitado in enumerate(datos.get("invitados") or [], 1):
        lista.append({"clave": f"invitado-{n}", "caracter": "Invitado (solo voz)", "nombre": str(invitado), "voto": False})
    return lista


def calcular_quorum(sesion, claves):
    """B-10 · Quórum calculado con la lista de asistencia: la mitad más uno de quienes votan, con la Presidencia y
    la Secretaría Técnica presentes y, si la regla de sesiones del programa lo pide, la Contraloría (CC 9.4.2,
    líneas 4802-4810). Devuelve None si las reglas no traen a los integrantes (PSAHEM: Reglamento Interno)."""
    integrantes = integrantes_sesion(sesion)
    con_voto = [x for x in integrantes if x["voto"]]
    if not con_voto:
        return None
    claves = set(claves)
    presentes = [x for x in integrantes if x["clave"] in claves]
    votan = sum(1 for x in presentes if x["voto"])
    minimo = len(con_voto) // 2 + 1
    faltan = [x["caracter"] for x in integrantes
              if x["clave"] in ("presidencia", "secretaria_tecnica") and x["clave"] not in claves]
    regla = ((sesion.integrantes or {}).get("regla_sesiones") or "").lower()
    if "contralor" in regla:
        contraloria = [x for x in integrantes if "contralor" in x["nombre"].lower()]
        if contraloria and not any(x["clave"] in claves for x in contraloria):
            faltan.append("la representación de la Contraloría")
    hay = votan >= minimo and not faltan
    texto = f"{votan} de {len(con_voto)} integrantes con voto (mínimo {minimo})"
    if faltan:
        texto += "; falta: " + ", ".join(faltan)
    return {"hay": hay, "votan": votan, "con_voto": len(con_voto), "minimo": minimo, "faltan": faltan,
            "presentes": presentes, "texto": texto}


@registra_usuario
def generar_documentos(usuario, sesion):
    """B-10 · El sistema genera el orden del día y el listado propuesto (o el de candidatas, si aún no hay propuesta)
    como documentos de la sesión."""
    from django.core.files.base import ContentFile
    from django.template.loader import render_to_string

    from nucleo.acuses import _pdf

    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    if sesion.convocatoria_enviada:
        raise ValidationError("La convocatoria ya se envió; los documentos ya no cambian.")
    filas = []
    if sesion.tipo == "aprobacion":
        from .aprobacion import candidatas

        resoluciones = list(sesion.resoluciones.select_related("expediente__solicitante", "expediente__predio"))
        if resoluciones:
            filas = [{"folio": r.expediente.folio, "persona": r.expediente.solicitante.nombre,
                      "predio": r.expediente.predio.nombre, "listado": r.get_resultado_display(), "orden": r.orden or "—"}
                     for r in resoluciones]
        else:
            filas = [{"folio": e.folio, "persona": e.solicitante.nombre, "predio": e.predio.nombre,
                      "listado": "Dictaminada", "orden": "—"} for e in candidatas(sesion)]
    creados = []
    for nombre, plantilla in (("Orden del día", "orden"), ("Listado propuesto", "listado")):
        if plantilla == "listado" and sesion.tipo != "aprobacion":
            continue
        html = render_to_string("dictamen/sesiones/pdf_documento.html",
                                {"sesion": sesion, "nombre": nombre, "tipo_doc": plantilla, "filas": filas,
                                 "marca": MARCA_DEMOSTRATIVA if sesion.demostrativa else ""})
        archivo = ContentFile(_pdf(html), name=f"{plantilla}_{sesion.numero}.pdf")
        sesion.documentos.filter(nombre=nombre).delete()
        creados.append(Documento.objects.create(
            sesion=sesion, tipo=TipoDocumento.SESION, nombre=nombre, archivo=archivo, registrado_por=usuario,
            unidad=getattr(usuario, "unidad", None)))
    return creados


def puede_preparar(usuario):
    """Crear, convocar y programar sesiones es de la Secretaría Técnica (la vista y la pantalla usan esta comprobación)."""
    return usuario.tipo_unidad == TipoUnidad.SECRETARIA_COMITE


@registra_usuario
def crear_sesion(usuario, ejercicio, tipo, fecha_hora, lugar, orden_del_dia, caracter=CaracterSesion.ORDINARIA,
                 presupuesto=None, capacidad=None, inmediata=False):
    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    if inmediata:
        from nucleo.plazos import modo_atemporal_activo

        if not demostracion_activa() and not modo_atemporal_activo():
            raise ValidationError("La sesión inmediata solo existe en la demostración.")
        fecha_hora = timezone.now()  # se celebra en este momento
    if not orden_del_dia.strip():
        raise ValidationError("La convocatoria debe llevar el orden del día.")
    if capacidad is not None and int(capacidad) <= 0:
        raise ValidationError("La capacidad de la sesión debe ser mayor a cero.")
    n = Consecutivo.siguiente(f"sesion-{ejercicio.programa.clave}-{ejercicio.anio}")
    numero = f"{'SO' if caracter == CaracterSesion.ORDINARIA else 'SE'}-{ejercicio.programa.clave}-{ejercicio.anio}-{n:02d}"
    return SesionComite.objects.create(
        ejercicio=ejercicio, tipo=tipo, caracter=caracter, numero=numero, fecha_hora=fecha_hora, lugar=lugar,
        orden_del_dia=orden_del_dia, integrantes=integrantes_comite(ejercicio), presupuesto=presupuesto,
        capacidad=capacidad, creada_por=usuario, demostrativa=bool(inmediata),
    )


@registra_usuario
def agregar_documento(usuario, sesion, archivo, nombre=""):
    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    if sesion.estado == EstadoSesion.CELEBRADA:
        raise ValidationError("La sesión ya tiene acta; no se agregan documentos.")
    from nucleo import archivos

    archivos.exigir_formato(archivo, archivos.DOCUMENTOS, "El documento de la sesión")   # D-68: antes no se revisaba
    return Documento.objects.create(
        sesion=sesion, tipo=TipoDocumento.SESION, nombre=nombre or archivo.name, archivo=archivo,
        registrado_por=usuario, unidad=getattr(usuario, "unidad", None),
    )


def _anticipacion(ejercicio, caracter):
    """Texto, número de días hábiles u horas para el formulario y la validación del envío."""
    plazo = ejercicio.plazo(datos_dictamen()["plazos"]["convocatoria_comite"])
    if plazo is None:
        return None, None, None
    cantidad, texto = plazo.cantidad, plazo.texto_plazo
    if caracter == CaracterSesion.EXTRAORDINARIA:
        horas = (plazo.datos or {}).get("cantidad_extraordinaria_horas")
        if horas is not None:
            return f"{horas} horas ({plazo.fundamento})", None, horas
        cantidad = (plazo.datos or {}).get("cantidad_extraordinaria_dias")
        if cantidad is None:
            return None, None, None
        texto = f"{cantidad} día{'s' if cantidad != 1 else ''} hábil{'es' if cantidad != 1 else ''}"
    return f"{texto} de anticipación ({plazo.fundamento})", cantidad, None


def avisos_convocatoria(ejercicio):
    programa = ejercicio.programa.clave
    avisos = {}
    for caracter in CaracterSesion.values:
        texto, dias, _ = _anticipacion(ejercicio, caracter)
        if texto is None:
            aviso = ("PSAHEM · Consulte el Reglamento Interno del Comité Técnico del FIPASAHEM "
                     "(ROP 9.4.2). Las reglas no especifican el plazo de convocatoria."
                     if programa == "PSA" else "Consulte el plazo con la Secretaría Técnica del Comité.")
        else:
            aviso = f"{programa} · Anticipación de la convocatoria · {texto}."
            if programa == "PEG" and caracter == CaracterSesion.EXTRAORDINARIA and dias is not None:
                aviso += " El sistema cuenta días hábiles como supuesto operativo."
        avisos[caracter] = aviso
    return avisos


def anticipacion_requerida(sesion):
    """(texto, fecha y hora límite para enviar la convocatoria) según el plazo de las reglas."""
    texto, cantidad, horas = _anticipacion(sesion.ejercicio, sesion.caracter)
    if texto is None:
        return None, None
    if horas is not None:
        return texto, sesion.fecha_hora - timedelta(hours=horas)
    # N días hábiles de anticipación: entre el día del envío y el de la sesión debe haber N días hábiles.
    fecha_sesion = timezone.localtime(sesion.fecha_hora).date()
    limite = fecha_sesion
    contados = 0
    while contados < cantidad:
        limite -= timedelta(days=1)
        if dias_habiles.es_habil(limite):
            contados += 1
    fin_del_dia = timezone.make_aware(datetime.combine(limite, time(23, 59, 59)))
    return texto, fin_del_dia


@registra_usuario
def enviar_convocatoria(usuario, sesion, momento=None):
    """Envía la convocatoria con orden del día y documentos; queda la fecha y hora del envío y su acuse.

    `momento` (solo servicios, pruebas y demostración; la interfaz no lo pasa) es la fecha de envío; por omisión, ahora."""
    exigir_unidad(usuario, TipoUnidad.SECRETARIA_COMITE)
    if sesion.convocatoria_enviada:
        raise ValidationError("La convocatoria ya se envió.")
    if not sesion.puntos:
        raise ValidationError("La convocatoria debe llevar el orden del día.")
    if not sesion.documentos.exists():
        raise ValidationError("Adjunte los documentos de la sesión antes de convocar.")
    ahora = momento or timezone.now()
    from nucleo.plazos import modo_atemporal_activo

    texto, limite = anticipacion_requerida(sesion)
    if limite is not None and ahora > limite and not sesion.demostrativa and not modo_atemporal_activo():
        raise ValidationError(f"La convocatoria debe enviarse con {texto}: a más tardar el "
                              f"{timezone.localtime(limite):%d/%m/%Y}. Cambie la fecha de la sesión o convoque a una extraordinaria.")
    integrantes = sesion.integrantes or {}
    destinatarios = [integrantes.get("presidencia", "")] + list(integrantes.get("vocales", [])) + list(integrantes.get("invitados", []))
    with transaction.atomic():
        acuse = emitir_acuse(
            None, "convocatoria_comite", f"Convocatoria a la {sesion.get_tipo_display().lower()} {sesion.numero}", usuario,
            [("Comité", integrantes.get("nombre", "")), ("Carácter", sesion.get_caracter_display()),
             ("Fecha y hora de la sesión", f"{timezone.localtime(sesion.fecha_hora):%d/%m/%Y %H:%M} h"),
             ("Lugar", sesion.lugar), ("Fecha y hora del envío", f"{timezone.localtime(ahora):%d/%m/%Y %H:%M:%S} h"),
             ("Anticipación requerida", texto or "Sin plazo en las reglas"),
             *([("Aviso", MARCA_DEMOSTRATIVA)] if sesion.demostrativa else []),
             ("Documentos", ", ".join(d.nombre for d in sesion.documentos.all()))],
            destinatario="Integrantes del Comité", referencia=f"Sesión {sesion.numero}",
            detalle=[{"clave": str(i), "texto": p, "estado": ""} for i, p in enumerate(sesion.puntos, 1)]
            + [{"clave": "Conv.", "texto": d, "estado": ""} for d in destinatarios if d],
            encabezado_detalle=["Punto", "Orden del día e integrantes convocados", ""],
        )
        sesion.convocatoria_enviada = ahora
        sesion.acuse_convocatoria = acuse
        sesion.estado = EstadoSesion.CONVOCADA
        sesion.save(update_fields=["convocatoria_enviada", "acuse_convocatoria", "estado"])
    return acuse


@registra_usuario
def preparar_inmediata(usuario, sesion, presupuesto=None):
    """B-10 (S-3) · Sesión inmediata de demostración: genera el orden del día y el listado, convoca en este momento y
    arma la propuesta de listados (sin tope si no se da el recurso). Queda lista para registrar el acta."""
    if not sesion.demostrativa:
        raise ValidationError("Solo la sesión inmediata de demostración se prepara de una vez.")
    if sesion.tipo == "aprobacion":
        from .aprobacion import proponer_listados

        proponer_listados(usuario, sesion, presupuesto)
    generar_documentos(usuario, sesion)
    enviar_convocatoria(usuario, sesion)
    sesion.refresh_from_db()
    return sesion
