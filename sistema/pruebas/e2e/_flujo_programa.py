"""Motor compartido para los 6 flujos completos por programa (Paso 31 · §6.2 y §6.4 de TAREA_AUDITORIA_MEJORAS.md).

Dividido en el Paso 0 (W-51) en ``_flujo_ventanilla.py`` (dueño A) y ``_flujo_operacion.py`` (dueño B).
``ejecutar_flujo_programa`` únicamente prepara el contexto y los llama en orden.
"""
from convocatorias import demo as conv_demo
from nucleo.models import Ejercicio, Municipio, Usuario
from recepcion import demo_antecedentes

from ._flujo_operacion import (
    ejecutar_tramo_visita_campo,
    ejecutar_tramos_dictamen_comite_y_cierre,
)
from ._flujo_ventanilla import (
    CAPTURAS_AUDITORIA_DIR,
    _curp_con_dv,
    _elegir_opcion,
    _entrar_con_destino,
    _guardar_captura,
    _jpg_minimo,
    _shapefile_zip_bytes,
    ejecutar_tramos_envio_y_validacion,
    ejecutar_tramos_registro_y_requisitos,
)

__all__ = [
    "CAPTURAS_AUDITORIA_DIR",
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
    base = live_server.url
    conv_demo.cargar_convocatorias_demo()
    conv_demo.cargar_historico_y_dummy()
    demo_antecedentes.cargar_antecedentes_demo()

    ejercicio = Ejercicio.objects.get(programa__clave=clave, anio=2026)
    muni = Municipio.objects.get(nombre=spec["municipio"])
    ctx = {
        "page": page,
        "live_server": live_server,
        "base": base,
        "entrar": entrar,
        "tmp_path": tmp_path,
        "spec": spec,
        "clave": clave,
        "ejercicio": ejercicio,
        "muni": muni,
        "u_del": Usuario.objects.get(username=spec["usuario_ventanilla"]),
        "u_dir": Usuario.objects.get(username=spec["usuario_direccion"]),
        "u_tit": Usuario.objects.get(username=spec["usuario_titular"]),
        "u_jur": Usuario.objects.get(username="juridica"),
        "u_com": Usuario.objects.get(username="comite"),
    }

    ejecutar_tramos_registro_y_requisitos(ctx)
    ejecutar_tramo_visita_campo(ctx)
    ejecutar_tramos_envio_y_validacion(ctx)
    return ejecutar_tramos_dictamen_comite_y_cierre(ctx)
