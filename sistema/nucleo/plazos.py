"""Plazos con evento de arranque (R-03 y R-12): un solo servicio para todo el sistema.

Un **uso** es para qué quiere el sistema una fecha («faltantes_ventanilla», «firma_programada»…). En
``datos/sistema.json`` (``usos_de_plazo``) cada uso se resuelve **por programa** (``por_omision`` más lo
que cambie el programa) a:

- ``plazo``: clave del plazo en las reglas del ejercicio (``reglas/<CLAVE>.json``);
- ``evento``: qué lo arranca (``recepcion_solicitud``, ``aviso_direccion``, ``notificacion_persona``,
  ``publicacion_resultados``, ``entrega_vale``, ``entrega_cheque``, ``firma_contrato``…);
- opcionales: ``tipo_notificacion`` (para ``notificacion_persona``), ``tope`` (``{"plazo": clave}`` toma
  su ``fecha_fin``; ``{"fecha": "AAAA-MM-DD"}``; ``{"dato": campo, "solo_reasignadas": true}`` toma un
  campo extra del plazo; ``{"uso": clave}`` toma el vencimiento de otro uso, sin ``tope`` de uso a su vez), ``evento_reasignada`` (otro evento para las personas reasignadas desde la lista
  de espera), ``unidad`` (cuando las reglas no dicen si los días son hábiles), ``decision_propia`` y
  ``nota``.

Opcionales de M4 y M6 (S3-02d): ``evento: "plazo:<clave>"`` toma como evento la fecha límite de otro plazo de las
reglas (la entrega del informe corre desde la fecha límite de conclusión, R-04); ``vence_en_hito: true`` toma el
vencimiento del ``Hito`` del evento (``datos["vence"]``: el plazo que fija el área al avisar una omisión, HU-6.2);
``periodos: "<clave en Ejercicio.datos>"`` usa el límite de entrega del calendario de PEG (supuesto D-105).

``por_modalidad: {"<modalidad>": {...}}`` (HU-4.1) cambia la configuración para las modalidades nombradas: en RHF, la
Restauración Forestal Integral Modalidad uno concluye en octubre y su entrega de la verificación corre desde ahí (10.1 t,
líneas 3588 a 3592), no desde septiembre (R-19).

Los eventos se leen así: ``recepcion_solicitud`` del expediente; ``aviso_direccion`` y
``notificacion_persona`` de ``nucleo.Notificacion``; cualquier otro, del último ``Hito`` con esa clave
(lo registra el módulo que lo produce con ``registrar_hito``) o de una función de
``extensiones.EVENTOS_PLAZO``. Si el evento no ha ocurrido, el vencimiento es «sin fecha todavía».
"""
import os
import sys
from dataclasses import dataclass, field
from datetime import date, datetime

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils import timezone

from . import dias_habiles, extensiones
from .catalogos import datos_sistema
from .models import Hito

SIN_FECHA = "sin fecha todavía"
SIN_PLAZO = "sin plazo en las reglas"


def _en_pruebas():
    """Detecta ejecución bajo pytest o configuración explícita de pruebas."""
    return (
        bool(getattr(settings, "TESTING", False))
        or "pytest" in sys.modules
        or bool(os.environ.get("PYTEST_CURRENT_TEST"))
    )


def vigencia_pruebas_activa():
    """Modo de vigencia extendida para demostración y pruebas continuas (Frente 3B).

    Prioridad:
    1. ``settings.VIGENCIA_PRUEBAS`` si se fijó explícitamente en ``True`` o ``False``.
    2. Variable de entorno ``VIGENCIA_PRUEBAS`` (``1``/``true``/``si`` → ``True``; ``0``/``false``/``no`` → ``False``).
    3. Por omisión, sigue a ``CARGAR_DEMO`` (``1``/``true``/``si``), excepto bajo ``pytest``/``TESTING``
       donde permanece desactivado para que las pruebas unitarias validen los bloqueos reales por calendario.
    """
    fijo = getattr(settings, "VIGENCIA_PRUEBAS", None)
    if fijo is not None:
        return bool(fijo)
    env = os.environ.get("VIGENCIA_PRUEBAS")
    if env is not None and env.strip() != "":
        val = env.strip().lower()
        if val in ("1", "true", "si", "sí", "yes"):
            return True
        if val in ("0", "false", "no"):
            return False
    if _en_pruebas():
        return False
    return os.environ.get("CARGAR_DEMO", "0").strip().lower() in ("1", "true", "si", "sí", "yes")


def modo_atemporal_activo():
    """Modo atemporal para demostración y pruebas continuas (W-79, D-171).

    Sigue a ``vigencia_pruebas_activa()`` (encendido por omisión en Docker con ``CARGAR_DEMO=1``, apagado en
    producción ``CARGAR_DEMO=0`` y en pruebas de calendario oficial salvo que la prueba active ``VIGENCIA_PRUEBAS``).
    """
    return bool(vigencia_pruebas_activa())


NOMBRES_EVENTO = {
    "recepcion_solicitud": "la recepción de la solicitud",
    "aprobacion_comite": "la aprobación del Comité",
    "aviso_direccion": "el aviso de faltantes de la Dirección",
    "notificacion_persona": "la notificación a la persona",
    "publicacion_resultados": "la publicación de resultados",
    "firma_contrato": "la firma del contrato",
    "entrega_vale": "la entrega del Vale de Salida de Planta",
    "entrega_cheque": "la entrega del cheque",
    "solicitud_pago_fiduciaria": "la solicitud de pago del área a la Secretaría Técnica",
    "conclusion_actividades": "la conclusión de las actividades",
    "siniestro": "el caso fortuito o siniestro",
    "fallecimiento_titular": "el fallecimiento de la persona titular",
    "aviso_omision": "el aviso de la omisión",
    "plazo:fecha_limite_conclusion_actividades": "la fecha límite de conclusión de las actividades",
    "plazo:fecha_limite_conclusion_actividades_septiembre": "la fecha límite de conclusión de las actividades",
    "plazo:fecha_limite_conclusion_actividades_octubre": "la fecha límite de conclusión de las actividades (octubre)",
    "conclusion_actividades": "el término de las actividades",
}


@dataclass(frozen=True)
class IndicadorFecha:
    clave: str
    texto: str
    color: str
    fecha: date | None

    @property
    def situacion(self):
        # «Hoy» sigue dentro del aviso de proximidad de la bitácora (P-08).
        if self.clave == "sin_fecha":
            return SIN_FECHA
        if self.clave in ("hoy", "por_vencer"):
            return "por vencer"
        return "vencido" if self.clave == "vencido" else "en plazo"


def indicador_fecha(fecha, *, hoy=None, unidad="dias_habiles", inhabiles=None):
    """U23. La ventana de aviso es de cinco hábiles. La distancia se expresa en la unidad del plazo."""
    if fecha is None:
        return IndicadorFecha("sin_fecha", "Sin fecha", "secondary", None)
    hoy = hoy or timezone.localdate()
    if fecha == hoy:
        return IndicadorFecha("hoy", "Vence hoy", "warning", fecha)

    habiles = dias_habiles.dias_habiles_entre(hoy, fecha, inhabiles)
    naturales = unidad in ("dias_naturales", "meses", "anios")
    dias = abs((fecha - hoy).days if naturales else habiles)
    if naturales:
        cantidad = "1 día natural" if dias == 1 else f"{dias} días naturales"
    else:
        cantidad = "1 día hábil" if dias == 1 else f"{dias} días hábiles"

    # Entre el viernes y el domingo no transcurre un día hábil, pero el viernes ya pasó.
    if fecha < hoy:
        texto = f"Venció hace {cantidad}" if dias else "Venció"
        return IndicadorFecha("vencido", texto, "danger", fecha)
    if habiles <= 5:
        texto = f"Vence en {cantidad}" if dias else "Por vencer"
        return IndicadorFecha("por_vencer", texto, "warning", fecha)
    return IndicadorFecha("en_tiempo", f"En tiempo · {cantidad}", "success", fecha)


@dataclass
class Vencimiento:
    uso: str
    plazo: object  # nucleo.Plazo o None
    evento: str
    fecha_evento: datetime | date | None = None
    vencimiento: date | None = None
    tope: date | None = None
    topado: bool = False
    evento_despues_del_tope: bool = False
    decision_propia: bool = False
    nota: str = ""
    config: dict = field(default_factory=dict)

    @property
    def tiene_fecha(self):
        return self.vencimiento is not None

    @property
    def nombre(self):
        """Nombre legible del uso (P-19): el de ``datos/sistema.json`` o, si falta, la clave sin guiones bajos."""
        return self.config.get("nombre") or self.uso.replace("_", " ").capitalize()

    @property
    def nombre_evento(self):
        return NOMBRES_EVENTO.get(self.evento, self.evento.replace("_", " "))

    @property
    def texto_plazo(self):
        if self.config.get("vence_en_hito"):
            return "fecha que fija el área responsable"
        if self.plazo is None:
            return "—"
        if self.config.get("unidad") and self.plazo.cantidad is not None:
            from .models import UnidadPlazo
            return f"{self.plazo.cantidad} {dict(UnidadPlazo.choices).get(self.config['unidad'], self.config['unidad'])}"
        return self.plazo.texto_plazo

    @property
    def fundamento(self):
        return self.plazo.fundamento if self.plazo else ""

    @property
    def sin_plazo_en_reglas(self):
        """Las reglas no dan cantidad ni fecha para este plazo (PEG: completar faltantes, R-18)."""
        return self.plazo is None or (self.plazo.cantidad is None and not self.plazo.fecha_fin)

    @property
    def texto(self):
        """Frase para pantallas y acuses."""
        if self.config.get("vence_en_hito"):                 # P-37: la fecha la fija el área en el aviso, no las reglas
            if not self.tiene_fecha:
                return f"{SIN_FECHA} (la fija el área responsable en {self.nombre_evento})"
            return f"{self.vencimiento:%d/%m/%Y} (fijada por el área responsable en {self.nombre_evento})"
        if not self.tiene_fecha and self.sin_plazo_en_reglas:
            return f"{SIN_PLAZO}" + (f" ({self.fundamento})" if self.fundamento else "")
        if not self.tiene_fecha:
            return f"{SIN_FECHA} (corre desde {self.nombre_evento})"
        plazo = self.texto_plazo
        if self.plazo is not None and self.plazo.unidad == "otro" and self.plazo.cantidad is None:
            plazo = "plazo que describen las reglas,"   # P-41: no la etiqueta interna «otro (ver descripción)»
        texto = f"{self.vencimiento:%d/%m/%Y} ({plazo} desde {self.nombre_evento}"
        if self.topado:
            texto += f", sin pasar del {self.tope:%d/%m/%Y}"
        return texto + ")"

    def indicador(self, hoy=None, inhabiles=None):
        unidad = self.config.get("unidad") or getattr(self.plazo, "unidad", None)
        return indicador_fecha(self.vencimiento, hoy=hoy, unidad=unidad, inhabiles=inhabiles)

    def estado(self, hoy=None, inhabiles=None):
        """«sin fecha todavía», «sin plazo en las reglas», «en plazo», «por vencer» (5 días hábiles o menos) o
        «vencido»."""
        if not self.tiene_fecha:
            return SIN_PLAZO if self.sin_plazo_en_reglas else SIN_FECHA
        return self.indicador(hoy, inhabiles).situacion


# ----------------------------------------------------------------------------- configuración
def config_uso(programa_clave, uso, sistema=None):
    """Configuración del uso para el programa: ``por_omision`` con lo que cambie el programa encima."""
    usos = (sistema or datos_sistema()).get("usos_de_plazo", {})
    base = dict(usos.get("por_omision", {}).get(uso, {}))
    propio = usos.get(programa_clave, {}).get(uso)
    if propio is None and not base:
        conocidos = {u for k, v in usos.items() if isinstance(v, dict) for u in v}
        if uso not in conocidos:
            raise ImproperlyConfigured(f"El uso de plazo «{uso}» no está en datos/sistema.json (usos_de_plazo).")
        return None  # es de otro programa
    if propio is False:  # el programa no tiene ese plazo
        return None
    base.update(propio or {})
    return base


def usos_configurados(programa_clave, sistema=None):
    usos = (sistema or datos_sistema()).get("usos_de_plazo", {})
    claves = set(usos.get("por_omision", {})) | {k for k, v in usos.get(programa_clave, {}).items() if v is not False}
    return sorted(c for c in claves if config_uso(programa_clave, c, sistema) is not None)


# ----------------------------------------------------------------------------- eventos
def registrar_hito(expediente, clave, usuario=None, fecha_hora=None, referencia="", datos=None):
    """Registra un evento fechado del trámite (publicación, firma, entrega del Vale o del cheque…)."""
    return Hito.objects.create(expediente=expediente, clave=clave, fecha_hora=fecha_hora or timezone.now(),
                               usuario=usuario, referencia=referencia[:120], datos=datos or {})


def _ultima_notificacion(expediente, tipo, notificada=True):
    qs = expediente.notificaciones.filter(tipo=tipo)
    if notificada:
        qs = qs.filter(notificada_en__isnull=False).order_by("-notificada_en", "-id")
    else:
        qs = qs.order_by("-enviada_en", "-id")
    return qs.first()


def fecha_de_evento(expediente, evento, config=None):
    """Fecha y hora en que ocurrió el evento para el expediente, o None si aún no ocurre."""
    config = config or {}
    if evento in extensiones.EVENTOS_PLAZO:
        return extensiones.EVENTOS_PLAZO[evento](expediente, config)
    if evento == "recepcion_solicitud":
        return expediente.fecha_recepcion
    if evento.startswith("plazo:"):
        otro = expediente.ejercicio.plazo(evento.split(":", 1)[1])
        return otro.fecha_fin if otro else None
    if evento == "aviso_direccion":
        n = _ultima_notificacion(expediente, "faltantes", notificada=False)
        return n.enviada_en if n else None
    if evento == "notificacion_persona":
        n = _ultima_notificacion(expediente, config.get("tipo_notificacion", "resultados"))
        return n.notificada_en if n else None
    hito = expediente.hitos.filter(clave=evento).order_by("-fecha_hora", "-id").first()
    return hito.fecha_hora if hito else None


def es_reasignada(expediente):
    """Aprobada por reasignación desde la lista de espera (flujo alterno C)."""
    return expediente.eventos.filter(estado_origen__clave="lista_espera", estado_destino__clave="aprobada").exists()


def _fecha_tope(expediente, plazo, tope):
    if not tope:
        return None
    if tope.get("solo_reasignadas") and not es_reasignada(expediente):
        return None
    if "fecha" in tope:
        return date.fromisoformat(tope["fecha"])
    if "plazo" in tope:
        otro = expediente.ejercicio.plazo(tope["plazo"])
        return otro.fecha_fin if otro else None
    if "uso" in tope:
        otro = vencimiento(expediente, tope["uso"])
        return otro.vencimiento if otro is not None else None
    if "dato" in tope and plazo is not None:
        valor = plazo.datos.get(tope["dato"])
        return date.fromisoformat(valor) if valor else None
    return None


# ----------------------------------------------------------------------------- servicio
def vencimiento(expediente, uso, fecha_evento=None):
    """Vencimiento del plazo ``uso`` para el expediente (``Vencimiento``; None si el programa no lo tiene).

    ``fecha_evento`` sustituye la fecha del evento (por ejemplo, para mostrar «si se emite hoy»).
    """
    config = config_uso(expediente.programa.clave, uso)
    if config is None:
        return None
    if config.get("por_modalidad") and expediente.modalidad_id:  # solo entonces se consulta la modalidad
        propio = config["por_modalidad"].get(expediente.modalidad.clave)
        if propio:
            config = {**config, **propio}
    plazo = expediente.ejercicio.plazo(config["plazo"]) if config.get("plazo") else None
    evento = config.get("evento", "")
    if config.get("evento_reasignada") and es_reasignada(expediente):
        evento = config["evento_reasignada"]
    res = Vencimiento(uso=uso, plazo=plazo, evento=evento, decision_propia=bool(config.get("decision_propia")),
                      nota=config.get("nota", ""), config=config)
    res.fecha_evento = fecha_evento or fecha_de_evento(expediente, evento, config)
    res.tope = _fecha_tope(expediente, plazo, config.get("tope"))
    if res.fecha_evento is None:
        return res
    if config.get("vence_en_hito"):
        hito = expediente.hitos.filter(clave=evento).order_by("-fecha_hora", "-id").first()
        vence = (hito.datos or {}).get("vence") if hito else None
        res.vencimiento = date.fromisoformat(vence) if vence else None
        return res
    if config.get("periodos"):
        res.vencimiento = _fin_del_periodo(expediente, config["periodos"], res.fecha_evento)
        return res
    if plazo is not None and plazo.cantidad is not None:
        unidad = config.get("unidad") or plazo.unidad
        if unidad not in dias_habiles.UNIDADES_CALCULABLES:
            return res
        res.vencimiento = dias_habiles.calcular_vencimiento(res.fecha_evento, plazo.cantidad, unidad)
    elif plazo is not None and plazo.fecha_fin:
        res.vencimiento = plazo.fecha_fin
    else:
        return res
    if res.tope:
        inicio = dias_habiles._como_fecha(res.fecha_evento)
        if inicio > res.tope:
            # El evento ocurrió después de la fecha límite (fuera del calendario de la Convocatoria):
            # no se puede topar; se señala para que la unidad lo revise.
            res.evento_despues_del_tope = True
        elif res.vencimiento > res.tope:
            res.vencimiento, res.topado = res.tope, True
    return res


def _fin_del_periodo(expediente, clave, desde):
    """Primer plazo abierto desde la firma, incluidos los días de entrega del mes siguiente."""
    from ejecucion.obligaciones import fecha_limite_periodo

    firma = dias_habiles._como_fecha(desde)
    hoy = max(timezone.localdate(), firma)
    for p in (expediente.ejercicio.datos or {}).get(clave, []):
        if not isinstance(p, dict) or not p.get("fin") or date.fromisoformat(p["fin"]) < firma:
            continue
        limite = fecha_limite_periodo(p)
        if limite >= hoy:
            return limite
    return None


def vencimientos(expediente, usos=None):
    """Los usos pedidos (o todos los del programa) que el programa tiene, con su vencimiento."""
    configurados = usos_configurados(expediente.programa.clave)
    usos = configurados if usos is None else [u for u in usos if u in configurados]
    return {u: vencimiento(expediente, u) for u in usos}
