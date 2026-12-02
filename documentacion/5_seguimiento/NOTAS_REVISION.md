# Notas de revisión de FEPI

**Responsable de la revisión:** Codex · **Fecha:** 1 de diciembre de 2026 · **Rama:** `main`

## Qué cubre el proyecto

El sistema de programas sigue el expediente de seis apoyos de PROBOSQUE desde la recepción hasta el cierre. La calculadora estima la superficie con cobertura arbórea en hectáreas. La serie anual y la comparación preliminar de otra temporada tienen alcances distintos. El umbral de vegetación sigue pendiente de calibración con puntos de referencia interpretados.

## Diseño del sistema

Conservaría la organización por etapas del trámite. El expediente reúne el folio, los documentos y los acuses, y cada unidad ve las acciones que le corresponden. Django y PostGIS permiten mantener la relación entre el predio, el trámite y su geometría. Separar las reglas por programa y ejercicio facilita revisar qué requisitos y plazos se aplican.

La pantalla de cierre comunica tres estados en una sola fila por programa: cuántos expedientes se cerraron, si se publicó el padrón y si se envió el informe. En la bandeja de la Delegación hay una ambigüedad concreta. En la captura, «Por atender» marca cero mientras hay un reporte por vencer y un oficio pendiente. El contador describe los expedientes asignados por estado. Una etiqueta como «Expedientes en mi etapa» distinguiría ese conteo de los avisos. La prioridad de esta mejora dependerá de cómo interprete la pantalla el personal de ventanilla.

[Captura de la bandeja de la Delegación](../3_sprints/sprint_3/capturas/s3_11_11_bandeja_de_la_delegacion_con_el_aviso_por_vencer.png) · [Captura del cierre del ejercicio](../3_sprints/sprint_3/capturas/hu_6_3_01_cierre_del_ejercicio_por_programa.png)

## Seguimiento

La [bitácora del proyecto](BITACORA.md#revisión-de-codex-del-1-de-diciembre-de-2026) contiene los hallazgos, sus decisiones, responsables y resultados de verificación. Codex firma allí cada intervención. Una tarea interrumpida o con pruebas pendientes continúa abierta. Para publicaciones en GitHub, la identificación de Codex queda en la bitácora y se omite la línea de coautoría en el commit.
