# Frente I · Interfaz

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md) · [Dependencias y decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02) · [Tablero único](../../../AGENTS.md#9-tablero) · [Guía de reanudación](../REVISION_UI_Y_PROCESOS_11_DIC.md#p04)

**Inicio autorizado en `mejoras-interfaz-procesos` (D-150, M-29).** Esta ficha registra avances técnicos. La reserva de archivos, los mensajes y la autorización de relevo se publican en la sección 9 de AGENTS.md. Una persona por ficha a la vez. Las revisiones originales son antecedentes.

**Ámbito.** Validación, sesiones, contrato, menú y navegación. **Máquina 3 · Próximo turno.** Tomar U26.b, U28.b y U35 tras U14. Recibir U11 de la máquina 2 antes de U21.

## Antes de modificar un archivo

1. Revisar el tablero completo, el siguiente paso y la última tabla de AVANCE.md, git status y git log --oneline -10. Leer la documentación del área y sus decisiones en BITACORA.md.
2. Comprobar rama y base autorizadas, dependencias, pruebas que estén ejecutándose y cambios propios y ajenos. Para U01 verificar la autorización de Joshua. No cambiar de rama ni integrar por cuenta propia.
3. Reservar en AGENTS.md la tarea, este archivo y cada ruta exacta. Usar las rutas de la ficha como orientación. Las rutas técnicas se entienden desde sistema/ salvo documentación y herramientas. Si una ruta está ocupada, esperar o elegir otra tarea libre.
4. Completar la primera entrada antes de editar. Añadir otra tras cada cambio o prueba. Escribir el siguiente paso antes de empezarlo. Para trabajos de varias historias usar Uxx.a, Uxx.b y cerrar cada entrega por separado.

## Registro breve para cada hito

Seguir el [reparto para tres máquinas](TRES_MAQUINAS.md). En cada hito indicar máquina y revisión de la copia de referencia. Para las entregas .a y .b conservar resultados separados. Las reservas y los traspasos siguen en el tablero único.

~~~text
Fecha y hora / responsable / Uxx y subpaso / estado / rama y HEAD / rutas propias
Último resultado / prueba y comando / proceso si sigue activo / siguiente paso concreto
Al cerrar: fallo inicial y resultado final / tramo omitido y prueba que lo cubre / pendientes
~~~

Para cada error, conservar la prueba que falló antes del cambio y pasó después. Si se prepararon estados con update(), servicios o permitir_sin_terreno, anotar el tramo omitido y la prueba que sí lo verifica. Consultar la [matriz de cobertura](../REVISION_UI_Y_PROCESOS_11_DIC.md#cobertura).

## Detalle opcional durante el trabajo y necesario al traspasar

Usar Pendiente, En curso, En pausa, Bloqueada, Por verificar o Hecho. Si queda poco contexto, guardar el último avance en la ficha y el tablero antes de iniciar otro cambio. Actualizar el dato en cada hito aunque el turno parezca largo.

~~~text
Hora del centro de México / agente / Uxx y subpaso / estado
Rama y HEAD al iniciar / último commit verificado / dependencias y decisión citada
Rutas reservadas / archivos modificados y nuevos / cambios previos que no tocar
Último resultado comprobado / función o pantalla / evidencia sin datos personales
Prueba y comando exactos / reloj y cuenta ficticia / inicio / proceso o contenedor / salida
Fallos y pruebas pendientes / bloqueo y mensaje M-n si corresponde
Siguiente acción concreta y resultado esperado / fecha de actualización
~~~

En pausa, pasar el último punto y las rutas pendientes al tablero. Ante un corte abrupto, comparar el registro con git status --short --branch, git diff y git diff --cached limitados a las rutas reservadas. Revisar archivos nuevos y procesos vivos. Nunca limpiar cambios ajenos. Si cambia el responsable, exigir traspaso en el tablero. Un resultado desconocido queda por verificar.

Al terminar, anotar la prueba de la historia y su evidencia. Reservar la actualización de bitácora y avance. Después del commit local verificado, registrar su identificador en el tablero. No subir cambios sin instrucción de Joshua.

<a id="u21"></a>

## [U21 · Guiar la validación y el aviso](../REVISION_UI_Y_PROCESOS_11_DIC.md#u21)

**P1** · Requiere [U11](../REVISION_UI_Y_PROCESOS_11_DIC.md#u11) · RU-17 · RU-27 · PX-07

Mostrar cuántos faltantes se marcaron y por qué no se puede validar. Alternar Validar y Emitir aviso. Abrir la primera observación incompleta y destacar lo sustituido al volver.

**Reservas que conviene revisar.** recepcion/templates/recepcion/validar.html y validacion.html

**Cómo verificar.** HU-1.4. Probar cero, uno y varios faltantes, desmarcar y reenviar. Confirmar que el servidor impida decisiones incompatibles aunque el navegador omita el aviso.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.
- U44 · Hecho (P-144, MO-123). En `probosque-pruebas-run-a1878c61483d` pasaron 3/3 en 126,70 s al primer intento (dos RHF y una PS). Un folio por caso hasta «Ejercicio cerrado». Se comprobaron la recuperación del GeoJSON, la toma de la cita por el técnico y las dos salidas hasta agotar el vale de 4 800 piezas. En la uno se adjuntó el PTRFI, se asignó directamente y se llegó a ambos pagos sin vale. Ambas verificaciones acreditan ocho hectáreas, con dos pagos según sus reglas y saldo cero en pantalla. Pendiente la batería de la tanda, incluidos los cruces de CC y PEG con el ayudante de Jurídica.
- Base `805fba2` · 1/1 en 77,43 s (`probosque-pruebas-run-46f84df2b65c`). Se amplió la reserva en `2201f99` a `_guia.py`. Los recorridos abren el modelo de contrato desde la bandeja jurídica. Modalidad dos recupera el terreno y va a la cola. La uno usa el PTRFI y asignación directa. Comprobar ambos saldos y el cruce de PS con `pytest -q --tb=short pruebas/e2e/test_guia_rhf.py pruebas/e2e/test_guia_ps.py -n 3` en el mismo servicio. Después, batería completa.

- Agente 2026-12-13 23:23 (máquina 3, Joshua) · Relevo de `805fba2` en `589ad06`. El recorrido compartido en `test_guia_ps.py` ya se invoca desde `test_guia_rhf.py` para modalidad dos. Primero reproducirlo con `docker compose --profile pruebas run --rm pruebas pytest -q --tb=short -p no:xdist pruebas/e2e/test_guia_rhf.py` desde `sistema/` (WSL, CAPTURAS=0, salida en consola). Después comprobar recuperación de terreno, cola y asignación directa, modalidad uno y saldos. Ayuda de registro en `_pasos_registro.py`.

<a id="u26"></a>

## [U26 · Aclarar la convocatoria del Comité](../REVISION_UI_Y_PROCESOS_11_DIC.md#u26)

**P2** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) para .a y [U14](../REVISION_UI_Y_PROCESOS_11_DIC.md#u14) para .b · RU-13 · RU-14 · PX-07

U26.a tras U01. Activar recurso solo para sesión inmediata y exigir fecha cuando corresponda. U26.b tras U14. Filtrar por programa, tipo y estado. Identificar fecha pasada y acta pendiente sin dar la sesión por celebrada.

**Reservas que conviene revisar.** dictamen/templates/dictamen/{sesiones,programacion}/

**Cómo verificar.** HU-2.3, 2.4 y 8.10. Cambiar tipo e inmediatez, comprobar campos y rechazo en servidor. Al guardar el acta debe desaparecer el aviso de esa sesión.

- 10:27 (12-dic) · Agente 2026-12-12 04:15 · U26.a · En curso en `mejoras-interfaz-procesos`, `221c85b`. RU-13. Antes, el recurso estaba siempre activo, la fecha no llevaba asterisco y nada cambiaba al pasar a seguimiento (prueba del formulario y recorrido de navegador, 2 fallos).
- 10:41 · Agente 2026-12-12 04:15 · U26.a · Hecho. Sin sesión inmediata la fecha es obligatoria en pantalla y en servidor; con ella se deshabilita y se usa la del momento. El recurso solo se activa en la inmediata de aprobación, porque en seguimiento no se arman listados. Lo escrito se conserva al cambiar de opción. Las condiciones del servidor siguen igual (inmediata fuera de la demostración 403, recurso ignorado en seguimiento). Comprobado con teclado. Siguiente: U26.b espera U14.b.

<a id="u27"></a>

## [U27 · Hacer reconocibles el modelo y la firma](../REVISION_UI_Y_PROCESOS_11_DIC.md#u27)

**P2** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · RU-18 · PX-06 · PX-07

Identificar en borradores los marcadores que el sistema sustituirá. Proponer el nombre editable del titular o representante al elegir quién firma. Mantener la credencial de PEG.

**Reservas que conviene revisar.** contrato/templates/contrato/ y contrato/vistas/firma.py

**Cómo verificar.** HU-3.2 y 3.3. Cambiar firmante, revisar sustitución final y probar firma autógrafa y electrónica. Verificar que la sugerencia no altera los cotejos existentes.

- 10:27 (12-dic) · Agente 2026-12-12 04:15 · U27 · En curso en `mejoras-interfaz-procesos`, `221c85b`. RU-18. Antes, el nombre de quien firma quedaba vacío y los marcadores del modelo no se distinguían del texto (2 pruebas y 1 recorrido en rojo).
- 10:41 · Agente 2026-12-12 04:15 · U27 · Hecho. La pantalla propone el nombre de la persona beneficiaria o de su representante al elegir quién firma; lo corregido a mano se respeta. En PEG propone al Guardabosque y no al representante del núcleo. Los campos que sustituye el sistema salen resaltados con el dato que les toca y el contrato elaborado no conserva ninguno. Los cotejos de e.firma, los puntos de verificación y la credencial de PEG no cambiaron (`test_hu_3_2.py` y `test_hu_3_3.py` completos).

<a id="u28"></a>

## [U28 · Ordenar el menú por puesto y programa](../REVISION_UI_Y_PROCESOS_11_DIC.md#u28)

**P2** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) para .a y [U14](../REVISION_UI_Y_PROCESOS_11_DIC.md#u14), [U15](../REVISION_UI_Y_PROCESOS_11_DIC.md#u15), [U27](../REVISION_UI_Y_PROCESOS_11_DIC.md#u27) para .b · RU-15 · PX-05

U28.a tras U01. Distinguir Solicitudes de pago y Revisión de pagos. Ocultar Vales donde no aplica. Mantener Firmas para quien registra o supervisa PEG. U28.b tras U14, U15 y U27. Separar Trabajo y Consultas.

**Reservas que conviene revisar.** plantillas/base.html y registros de pagos y contrato

**Cómo verificar.** HU-8.4. Contrastar roles múltiples, administración, DPF, Delegación y Finanzas. Probar menú desplegable con teclado y validar cada destino y su acción.

- 10:27 (12-dic) · Agente 2026-12-12 04:15 · U28.a · En curso en `mejoras-interfaz-procesos`, `221c85b`. RU-15. Antes falló la prueba del menú: administración veía dos entradas «Pagos» y la DPF (solo PEG) veía «Vales».
- 10:37 · Agente 2026-12-12 04:15 · U28.a · Primera versión: «Solicitudes de pago» como enlace simple sacó el botón «Salir» de la ventana a 1366 px en las Direcciones (`test_menu_por_modulo.py`, 2 fallos). Se conserva el nombre corto «Pagos» cuando es el único enlace del grupo.
- 10:41 · Agente 2026-12-12 04:15 · U28.a · Hecho. «Solicitudes de pago» y «Revisión de pagos» donde hay más de un enlace; «Vales» se oculta a la Dirección cuyos programas no entregan planta (dato de `datos/contrato.json`); «Firmas» sigue en la DPF. Cada enlace de seis cuentas abre su pantalla. `test_menu_por_modulo.py` completo a 1366 px. Siguiente: U28.b espera U14.b y U15.

<a id="u31"></a>

## [U31 · Mostrar la siguiente acción en el expediente](../REVISION_UI_Y_PROCESOS_11_DIC.md#u31)

**P2** · Requiere [U29](../REVISION_UI_Y_PROCESOS_11_DIC.md#u29), A6 · RU-07 · RU-32 · PX-02

Encabezar con tarea, causa, responsable, plazo y botón directo. Mantener las consultas disponibles. Si falta otra unidad, explicar la espera dentro del ámbito permitido. Mostrar tareas paralelas.

**Reservas que conviene revisar.** recepcion/templates/recepcion/expediente.html

**Cómo verificar.** HU-8.5. Comparar resumen y bandeja por etapa. Probar visita, dictámenes, oficio, reporte y devolución. El botón abre el control correcto con el mismo folio.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

<a id="u34"></a>

## [U34 · Explicar las acciones en lenguaje de oficina](../REVISION_UI_Y_PROCESOS_11_DIC.md#u34)

**P2** · Requiere [U28](../REVISION_UI_Y_PROCESOS_11_DIC.md#u28), [U31](../REVISION_UI_Y_PROCESOS_11_DIC.md#u31), [U33](../REVISION_UI_Y_PROCESOS_11_DIC.md#u33) · RU-09 · PX-06

Poner la instrucción primero, con fundamento desplegable y glosario. Retirar marcas internas de la pantalla operativa sin perder el numeral, las advertencias necesarias ni la trazabilidad.

**Reservas que conviene revisar.** Plantillas de registro, expediente, portal y contratos

**Cómo verificar.** Revisar los textos por puesto con teclado y lector. Probar que el fundamento se puede consultar y sigue coincidiendo con la regla. Repetir el barrido P-33.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

- Agente 2026-12-13 23:23 (máquina 3, Joshua) · Retomo U34 en `1c88cc5`, reserva `d4bb873`. La tanda de U44 dio 1256/1257 rápidas y 96/96 de navegador. La única falla se repitió en serie en `test_cambios_procesos.py:101` (nombre del aviso de `4ceb1a6`). Se amplió el recorrido para verificar también el botón en ambas vistas y el documento generado. Ejecutar en el servicio de pruebas con `pytest -p no:xdist -q pruebas/e2e/test_recorrido_hu_1_1_pasos.py::test_hu_1_1_recorrido_distingue_aviso_de_acuse`. Ajustar la instrucción, el botón y el manual y repetir los dos casos.

- El recorrido ampliado falló en 32,91 s porque el botón anunciaba acuse con un faltante. Se ajustaron `registrar.html`, `registro_pasos.js` y manual. Verificar con `pytest -q --tb=short pruebas/test_cambios_procesos.py pruebas/e2e/test_recorrido_hu_1_1_pasos.py pruebas/test_cierre_tecnico_interfaz.py -n 4` en el servicio de pruebas. Se conserva la prueba del título del aviso, el correo y el PDF.

- 42/42 en 160,49 s, incluido el caso original de correo, PDF y emisión del acuse al completar. El recorrido de Chromium confirma ambos botones y registra la solicitud incompleta con un único aviso. Correr la batería final desde `sistema/` con `wsl docker compose --profile pruebas run --rm -e CAPTURAS=0 -e PYTHONDONTWRITEBYTECODE=1 -e PYTEST_ADDOPTS="-p no:cacheprovider --output=/tmp/fepi-revision-playwright" pruebas`. Conservar resultados de rápidas, navegador y migraciones. Si se interrumpe, el ajuste de U34 sigue en las cinco rutas de la reserva `d4bb873`.

- Pruebas finales en `probosque-pruebas-run-98d950411852` desde las 00:14 del 14-dic, con salida en consola. Ante un corte, comprobar si terminó antes de iniciar otra ejecución. No hay cambios de modelo ni de reglas.

**Cierre · 14-dic (P-146, MO-125).** Con los cambios de U44 (`9f1c51f`), el cruce posterior a la firma (`1c88cc5`) y la corrección de U34 pasaron 1257/1257 rápidas en 670,91 s y 96/96 de navegador en 673,57 s, con migraciones correctas desde cero. En ambas vistas el botón coincide con el resumen y, al guardar con un faltante, el expediente contiene un solo aviso y ningún acuse de recepción. Con JavaScript desactivado queda «Registrar solicitud». No se cambió la regla de emisión. Las comprobaciones automáticas no sustituyen la prueba de uso con personal y lector de pantalla (MO-121).

<a id="u35"></a>

## [U35 · Distinguir elegibilidad y prioridad](../REVISION_UI_Y_PROCESOS_11_DIC.md#u35)

**P2** · Requiere [U14](../REVISION_UI_Y_PROCESOS_11_DIC.md#u14) · PX-07

Contar criterios pendientes. Explicar el efecto de cada respuesta antes de guardar. Distinguir impedimentos, puntaje, preferencias e información según D-73. Mantener los motivos exigibles.

**Reservas que conviene revisar.** dictamen/tecnico.py y plantillas de dictamen técnico

**Cómo verificar.** HU-2.1. Probar un «No» de elegibilidad, otro de preferencia, puntaje y «No aplica». Solo el impedimento correspondiente bloquea el resultado factible. Contrastar con el servidor.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

<a id="u37"></a>

## [U37 · Probar el mapa antes de agrupar pestañas](../REVISION_UI_Y_PROCESOS_11_DIC.md#u37)

**P3** · Requiere [U31](../REVISION_UI_Y_PROCESOS_11_DIC.md#u31), [U32](../REVISION_UI_Y_PROCESOS_11_DIC.md#u32), [U34](../REVISION_UI_Y_PROCESOS_11_DIC.md#u34), A6 · PX-09 · PX-11

Enlazar etapas a la tarea permitida y mostrar requisitos futuros. Probar ayuda breve por puesto e inicio guiado opcional. Ensayar los seis grupos del ejemplo de interfaz solo si persiste la desorientación.

**Reservas que conviene revisar.** expediente.html, MATRIZ_PASOS_Y_ACTORES.md y flujo_tramite.json

**Cómo verificar.** Comprobar que funcionen los enlaces anteriores, historial, teclado y teléfono. Comparar hallazgos con U01 y dejar documentado si se conserva la estructura o se aprueba agrupar.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

<a id="u44"></a>

## [U44 · RHF con y sin vale](../REVISION_UI_Y_PROCESOS_11_DIC.md#u44)

**Cierre** · Requiere [U07](../REVISION_UI_Y_PROCESOS_11_DIC.md#u07), [U19](../REVISION_UI_Y_PROCESOS_11_DIC.md#u19), [U32](../REVISION_UI_Y_PROCESOS_11_DIC.md#u32), [U33](../REVISION_UI_Y_PROCESOS_11_DIC.md#u33), [U36](../REVISION_UI_Y_PROCESOS_11_DIC.md#u36) · RU-22 · RU-25 · PX-03

Seguir la guía de modalidad dos desde el acuse y recuperar el terreno. Asignar, surtir y comprobar el apoyo. Comparar con modalidad uno, a la que no corresponde planta.

**Reservas que conviene revisar.** pruebas/e2e/test_guia_rhf.py (nuevo)

**Cómo verificar.** Un folio de modalidad dos llega al cierre con verificación y saldo correctos. En modalidad uno no se ofrece ni exige vale. Probar publicación en cola y asignación directa.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.
