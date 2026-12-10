"""Motor compartido para los 6 flujos completos por programa (dividido en _flujo_ventanilla y _flujo_operacion, W-51 P0-1).

Cada programa (CC, MFS, PS, RHF, PSA, PEG) tiene su propio archivo ``test_flujo_completo_<clave>.py`` que invoca
``ejecutar_flujo_programa(...)``; aquí solo se orquestan en orden las etapas de Parte A (ventanilla/validación)
y Parte B (visita/dictámenes/Comité/operación).
"""
from convocatorias import demo as conv_demo
from nucleo.models import Ejercicio, Municipio, Usuario
from recepcion import demo_antecedentes

from ._flujo_operacion import ejecutar_tramo_visita, ejecutar_tramos_operacion
from ._flujo_ventanilla import (
    _curp_con_dv,
    _elegir_opcion,
    _entrar_con_destino,
    _guardar_captura,
    _jpg_minimo,
    _shapefile_zip_bytes,
    ejecutar_tramo_validacion,
    ejecutar_tramos_ventanilla,
)

__all__ = [
    "_curp_con_dv",
    "_elegir_opcion",
    "_entrar_con_destino",
    "_guardar_captura",
    "_jpg_minimo",
    "_shapefile_zip_bytes",
    "ejecutar_flujo_programa",
]


def ejecutar_flujo_programa(page, live_server, entrar, tmp_path, spec):
    """Recorre los 15 tramos completos para el programa indicado en ``spec`` y devuelve el ``Expediente`` final."""
    clave = spec["clave"]
    conv_demo.cargar_convocatorias_demo()
    conv_demo.cargar_historico_y_dummy()
    demo_antecedentes.cargar_antecedentes_demo()

    ctx = {
        "clave": clave,
        "base": live_server.url,
        "ejercicio": Ejercicio.objects.get(programa__clave=clave, anio=2026),
        "muni": Municipio.objects.get(nombre=spec["municipio"]),
        "u_del": Usuario.objects.get(username=spec["usuario_ventanilla"]),
        "u_dir": Usuario.objects.get(username=spec["usuario_direccion"]),
        "u_tit": Usuario.objects.get(username=spec["usuario_titular"]),
        "u_jur": Usuario.objects.get(username="juridica"),
        "u_com": Usuario.objects.get(username="comite"),
    }
    ejecutar_tramos_ventanilla(page, entrar, tmp_path, spec, ctx)
    ejecutar_tramo_visita(page, spec, ctx)
    ejecutar_tramo_validacion(page, entrar, spec, ctx)
    return ejecutar_tramos_operacion(page, entrar, spec, ctx)
