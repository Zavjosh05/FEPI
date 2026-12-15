"""Días hábiles y vencimientos.

Reglas (documentadas en el README):
- Son inhábiles los sábados, los domingos y las fechas del catálogo DiaInhabil (editable en el admin).
- Un plazo en días hábiles empieza a contar el día hábil siguiente al del evento que lo dispara
  (recepción, notificación…): 5 días hábiles desde el lunes vencen el lunes siguiente.
- Un plazo en días naturales, meses o años se cuenta en calendario; si el último día es inhábil,
  el vencimiento pasa al siguiente día hábil.
"""
import calendar
import json
import threading
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.utils import timezone

UNIDADES_CALCULABLES = {"dias_habiles", "dias_naturales", "meses", "anios"}


def _como_fecha(valor):
    if isinstance(valor, datetime):
        if timezone.is_aware(valor):
            valor = timezone.localtime(valor)
        return valor.date()
    return valor


_memoria = threading.local()


@lru_cache(maxsize=2)
def _inhabiles_archivos_por_anio(directorio):
    """Carga todos los ``dias_inhabiles_*.json`` disponibles en ``directorio``, agrupados por año."""
    ruta = Path(directorio)
    if not ruta.exists():
        return {}
    por_anio = {}
    for archivo in sorted(ruta.glob("dias_inhabiles_*.json")):
        try:
            with open(archivo, encoding="utf-8") as f:
                datos = json.load(f)
        except (OSError, ValueError):
            continue
        for item in datos.get("dias", []):
            texto = item.get("fecha") if isinstance(item, dict) else None
            if not texto:
                continue
            try:
                fecha = date.fromisoformat(texto)
            except ValueError:
                continue
            por_anio.setdefault(fecha.year, set()).add(fecha)
    return {anio: frozenset(fechas) for anio, fechas in por_anio.items()}


def _inhabiles_de_archivos():
    return _inhabiles_archivos_por_anio(str(settings.DATOS_DIR))


@contextmanager
def inhabiles_en_memoria():
    """Dentro del bloque, los días inhábiles se leen de la base una sola vez (las listas largas calculan un vencimiento por
    renglón y consultaban el catálogo en cada uno). Al salir se vuelve a consultar la base."""
    from .models import DiaInhabil

    anterior = getattr(_memoria, "fechas", None)
    fechas = set(DiaInhabil.objects.values_list("fecha", flat=True))
    anios_bd = {f.year for f in fechas}
    for anio, del_archivo in _inhabiles_de_archivos().items():
        if anio not in anios_bd:
            fechas.update(del_archivo)
    _memoria.fechas = fechas
    try:
        yield
    finally:
        _memoria.fechas = anterior


def dias_inhabiles(desde=None, hasta=None):
    from .models import DiaInhabil

    desde = _como_fecha(desde) if desde is not None else None
    hasta = _como_fecha(hasta) if hasta is not None else None
    memoria = getattr(_memoria, "fechas", None)
    if memoria is not None:
        return {f for f in memoria if (desde is None or f >= desde) and (hasta is None or f <= hasta)}
    qs = DiaInhabil.objects.all()
    if desde:
        qs = qs.filter(fecha__gte=desde)
    if hasta:
        qs = qs.filter(fecha__lte=hasta)
    fechas = set(qs.values_list("fecha", flat=True))
    archivos = _inhabiles_de_archivos()
    if archivos:
        anios_candidatos = [
            anio for anio in archivos
            if (desde is None or anio >= desde.year) and (hasta is None or anio <= hasta.year)
        ]
        if anios_candidatos:
            anios_bd = {d.year for d in DiaInhabil.objects.dates("fecha", "year")}
            for anio in anios_candidatos:
                if anio not in anios_bd:
                    fechas.update(
                        f for f in archivos[anio]
                        if (desde is None or f >= desde) and (hasta is None or f <= hasta)
                    )
    return fechas


def es_habil(fecha, inhabiles=None):
    fecha = _como_fecha(fecha)
    if fecha.weekday() >= 5:
        return False
    if inhabiles is None:
        inhabiles = dias_inhabiles(fecha, fecha)
    return fecha not in inhabiles


def siguiente_habil(fecha, inhabiles=None, incluir_mismo_dia=True):
    fecha = _como_fecha(fecha)
    if inhabiles is None:
        inhabiles = dias_inhabiles(fecha, fecha + timedelta(days=60))
    if not incluir_mismo_dia:
        fecha += timedelta(days=1)
    while not es_habil(fecha, inhabiles):
        fecha += timedelta(days=1)
    return fecha


def sumar_dias_habiles(inicio, dias):
    """Fecha en que se cumplen ``dias`` días hábiles contados desde el día siguiente a ``inicio``."""
    inicio = _como_fecha(inicio)
    if dias < 0:
        raise ValueError("Los días deben ser positivos.")
    # Margen holgado para traer los inhábiles de una sola consulta.
    inhabiles = dias_inhabiles(inicio, inicio + timedelta(days=dias * 3 + 60))
    fecha = inicio
    contados = 0
    while contados < dias:
        fecha += timedelta(days=1)
        if es_habil(fecha, inhabiles):
            contados += 1
    return fecha


def dias_habiles_entre(inicio, fin, inhabiles=None):
    """Días hábiles después de ``inicio`` y hasta ``fin`` (inclusive). Negativo si fin < inicio."""
    inicio, fin = _como_fecha(inicio), _como_fecha(fin)
    signo = 1
    if fin < inicio:
        inicio, fin, signo = fin, inicio, -1
    if inhabiles is None:
        inhabiles = dias_inhabiles(inicio, fin)
    n = 0
    fecha = inicio
    while fecha < fin:
        fecha += timedelta(days=1)
        if es_habil(fecha, inhabiles):
            n += 1
    return n * signo


def sumar_meses(fecha, meses):
    fecha = _como_fecha(fecha)
    mes = fecha.month - 1 + meses
    anio = fecha.year + mes // 12
    mes = mes % 12 + 1
    dia = min(fecha.day, calendar.monthrange(anio, mes)[1])
    return date(anio, mes, dia)


def calcular_vencimiento(inicio, cantidad, unidad):
    """Vencimiento de un plazo (cantidad + unidad) que corre desde ``inicio``."""
    if cantidad is None or unidad not in UNIDADES_CALCULABLES:
        raise ValueError(f"El plazo «{cantidad} {unidad}» no se puede calcular como fecha.")
    if unidad == "dias_habiles":
        return sumar_dias_habiles(inicio, cantidad)
    inicio = _como_fecha(inicio)
    if unidad == "dias_naturales":
        fin = inicio + timedelta(days=cantidad)
    elif unidad == "meses":
        fin = sumar_meses(inicio, cantidad)
    else:
        fin = sumar_meses(inicio, 12 * cantidad)
    return siguiente_habil(fin)


def vencimiento_de_plazo(plazo, inicio):
    """Igual que calcular_vencimiento, con un objeto Plazo del ejercicio."""
    return calcular_vencimiento(inicio, plazo.cantidad, plazo.unidad)
