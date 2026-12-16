"""Relaciones que no se deducen de los import de Python.

Cada valor es una lista de historias (por ejemplo 8.1 o 5.*) o de nombres de archivo sin test_ ni .py.
Las reglas de cada tabla se suman. Un cambio no clasificado amplía la selección a todo el producto.
"""

# Usar las historias para incluir sus recorridos y los archivos que comprueban más de una operación.
GUIAS = "guia_* flujo_completo_*"
ALTA = f"1.1 1.2 1.4 8.1 8.5 recorridos sprint_1_* recorrido_sprint_1_* {GUIAS} nucleo_volumen textos_parte_a"
VISITA = f"1.3 1.4 2.1 2.2 8.6 8.7 sprint_1_* recorrido_sprint_1_* {GUIAS}"
DICTAMEN = f"2.* 3.1 8.4 8.5 sprint_1_* recorrido_sprint_1_* {GUIAS}"
FIRMA = (f"3.* 6.1 8.5 cambios_procesos correcciones_d38 nucleo_plazos_bordes recorrido_captura_local "
         f"sprint_2_* recorrido_sprint_2_* {GUIAS}")
EJECUCION = f"4.* 5.1 6.3 8.7 portal* nucleo_flujo_m4_m6 nucleo_mfs_peg sprint_3_* recorrido_sprint_3_* {GUIAS}"
PAGOS = f"5.* 6.* 8.5 nucleo_flujo_m3_m5 nucleo_plazos_bordes sprint_2_* sprint_3_* recorrido_sprint_* {GUIAS}"
CHEQUES = ("5.* 6.2 6.3 hu_8_5_pasos_pagos nucleo_flujo_m3_m5 nucleo_plazos_bordes "
           "nucleo_reloj_demo guia_psa flujo_completo_psa sprint_2_* sprint_3_* recorrido_sprint_3_*")
BANDEJA = f"8.4 8.5 8.6 8.7 nucleo_volumen nucleo_transiciones_permisos bandeja_* recorrido_sprint_* {GUIAS}"
ADJUNTOS = (f"1.* 3.3 4.* 8.8 2.2 nucleo_pdf nucleo_validacion_archivos "
            f"recorrido_captura_local recorridos {GUIAS}")
PUBLICAS = "8.1 8.2 8.3 flujo_crud_programas hu_1_1_cierre_convocatoria nucleo_ejercicios nucleo_calculadora"
SATELITE = "4.2 cambios_procesos nucleo_calculadora"

# Componentes con varios archivos de servicios, vistas, formularios y plantillas.
APPS = {
    "recepcion": f"{ALTA} {VISITA} 2.2 8.8 nucleo_validacion_archivos",
    "dictamen": DICTAMEN,
    "contrato": FIRMA,
    "ejecucion": EJECUCION,
    "pagos": PAGOS,
    "seguimiento": f"6.* 2.4 5.* portal* nucleo_flujo_m4_m6 sprint_3_* recorrido_sprint_3_* {GUIAS}",
    "portal": f"portal* 4.* 6.1 8.8 recorrido_sprint_* {GUIAS}",
    "convocatorias": f"{PUBLICAS} 1.1 {GUIAS}",
}

# Rutas relativas a sistema/. El asterisco también cubre los subdirectorios de vistas y formularios.
RUTAS = {
    "recepcion/duplicados.py": f"{ALTA} nucleo_escenario",
    "recepcion/*antecedente*": ALTA,
    "recepcion/continuidad.py": ALTA,
    "recepcion/pasos.py": ALTA,
    "recepcion/*registrar.html": f"{ALTA} 1.3",
    "recepcion/*validar.html": f"1.4 2.* 8.5 recorridos {GUIAS}",
    "recepcion/campo.py": VISITA,
    "recepcion/*poligono*": VISITA,
    "recepcion/geometria.py": f"{VISITA} 1.1",
    "pagos/*cheques*": CHEQUES,
    "ejecucion/*verificacion*": f"{EJECUCION} cambios_procesos nucleo_validacion_archivos 8.4",
    "ejecucion/satelital.py": SATELITE,
    "ejecucion/*reportes*": "4.3 5.* 6.3 portal* guia_peg* flujo_completo_peg nucleo_mfs_peg",
    "dictamen/*juridico*": f"2.1 2.2 2.3 8.5 sprint_1_* recorrido_sprint_1_* {GUIAS}",
    "dictamen/*tecnico*": f"1.3 2.1 2.2 2.3 8.5 sprint_1_* recorrido_sprint_1_* {GUIAS}",
    "nucleo/curp.py": f"{ALTA} nucleo_curp 3.3",
    "nucleo/archivos.py": ADJUNTOS,
    "nucleo/documentos_prueba.py": f"{ADJUNTOS} nucleo_documentos_prueba",
    "nucleo/expediente_digital.py": "8.8 portal* 2.2 nucleo_pdf 8.4 expediente_digital_completo archivos_por_programa",
    "nucleo/firma_electronica.py": f"{FIRMA} 1.1 nucleo_pdf",
    "nucleo/firmas_graficas.py": "firmas_autografas_pdf nucleo_pdf 3.2 3.3",
    "nucleo/templatetags/firmas_tags.py": "firmas_autografas_pdf nucleo_pdf 3.2 3.3",
    "nucleo/escenario.py": f"nucleo_escenario* demo_atemporal_y_scripts nucleo_generador {GUIAS}",
    "nucleo/*peg_ministraciones.py": "nucleo_peg_ministraciones expediente_digital_completo firmas_autografas_pdf portal_peg_depositos",
    "scripts_prueba/peg_ministraciones.*": "nucleo_peg_ministraciones",
    "scripts_prueba/PEG/por_folio.bat": "nucleo_peg_ministraciones",
    "scripts_prueba/*": "demo_atemporal_y_scripts nucleo_escenario*",
    "nucleo/casos_inicio/*": f"nucleo_escenario* {GUIAS}",
    "nucleo/generador.py": "nucleo_generador nucleo_volumen nucleo_escenario",
    "nucleo/asignacion.py": BANDEJA,
    "nucleo/tareas.py": f"{BANDEJA} 3.3 3.4 5.*",
    "nucleo/pasos.py": BANDEJA,
    "nucleo/*bandeja*": BANDEJA,
    "nucleo/*campo_*": VISITA,
    "nucleo/*expediente_digital*": "8.8 portal* 2.2 nucleo_pdf",
    "nucleo/*entrar.html": f"{PUBLICAS} 8.4 menu_por_modulo",
    "nucleo/montos.py": f"nucleo_montos nucleo_moneda 2.* {PAGOS}",
    "nucleo/*acuse*.html": "nucleo_pdf 2.2 1.1 1.4 8.8",
    "datos/asentamientos_edomex.json": ALTA,
    "datos/textos_requisitos_persona.json": ALTA,
    "datos/formularios_programas.json": f"{ALTA} {VISITA}",
    "datos/formatos_documentos.json": f"{ADJUNTOS} {PUBLICAS}",
    "datos/convocatorias_*.json": f"{PUBLICAS} {ALTA}",
    "datos/historico_programas.json": PUBLICAS,
    "datos/tecnicos.json": f"{VISITA} 4.2",
    "datos/asignacion.json": BANDEJA,
    "datos/aplicabilidad_criterios.json": DICTAMEN,
    "estaticos/formatos/*": f"{PUBLICAS} {ADJUNTOS}",
    "estaticos/js/registro_*.js": f"{ALTA} 1.3",
    "estaticos/js/curp_sugerencias.js": f"{ALTA} nucleo_curp",
    "estaticos/js/mapa_registro.js": f"{VISITA} {ALTA}",
    "estaticos/js/mapa_poligono.js": VISITA,
    "estaticos/js/campo_mapa.js": VISITA,
    "estaticos/js/mapa_dictamen.js": DICTAMEN,
    "estaticos/js/criterios_dictamen.js": DICTAMEN,
    "estaticos/js/propiedad_juridico.js": DICTAMEN,
    "estaticos/js/acta_comite.js": DICTAMEN,
    "estaticos/js/ficha_filtro.js": PUBLICAS,
    "estaticos/js/cola_asignacion.js": BANDEJA,
    "estaticos/js/validacion.js": f"1.4 2.* recorridos {GUIAS}",
    "estaticos/js/portal_envio.js": f"portal* 4.* 6.1 {GUIAS}",
    "estaticos/js/conservar_formularios.js": f"{ADJUNTOS} recorrido_sprint_*",
    "estaticos/js/*archivos.js": ADJUNTOS,
}

CALCULADORA = {
    "calculadora/src/especies_infys.py": "7.5",
    "docs/calculadora/datos/especies*": "7.5",
    "docs/calculadora/datos/incendios/*": "7.3 7.4",
    "docs/calculadora/datos/destino/*": "7.4",
    "calculadora/src/muestra_puntos.py": "calibracion_y_muestra 7.1",
    "calculadora/src/validar_hansen.py": "calibracion_y_muestra 7.1",
}
