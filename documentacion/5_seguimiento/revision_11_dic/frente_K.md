# Frente K · Coordinación

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md) · [Dependencias y decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02) · [Tablero único](../../../AGENTS.md#9-tablero) · [Guía de reanudación](../REVISION_UI_Y_PROCESOS_11_DIC.md#p04)

**Inicio autorizado en `mejoras-interfaz-procesos` (D-150, M-29).** Esta ficha registra avances técnicos. La reserva de archivos, los mensajes y la autorización de relevo se publican en la sección 9 de AGENTS.md. Una persona por ficha a la vez. Las revisiones originales son antecedentes.

**Ámbito.** Base, decisiones, documentos comunes y cierre. **Máquina 1 · Próximo turno.** Confirmar la misma base en las tres copias y abrir las reservas de U17, U49 y U14.b.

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

## Decisiones por registrar

Consultar las [decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02). Para cada decisión registrar fecha, responsable, alcance, fundamento y referencia del mensaje o bitácora. Un aplazamiento no equivale a una aprobación.

| Clave | Afecta | Última referencia |
| --- | --- | --- |
| A1 | U04 (consulta sin bloqueo técnico) | Pendiente |
| A2 | U05 (consulta sin bloqueo técnico) | Pendiente |
| A3 | U07 | Aprobada el 13-dic (D-152). Aplicada en U07 (P-129). |
| A4 | U08 | Aprobada el 13-dic (D-152). Aplicada en U08 (P-128). |
| A5 | U11 | Aprobada el 13-dic (D-152). Aplicada en U11 (P-130). |
| A6 | U30, U31, U33, U37 | Aprobada el 13-dic (D-152) como piloto. Aplicada en P-134 y P-141. |
| A7 | U38 | Pendiente. U38 aplazada con motivo en [U47](CIERRE_U47.md). |
| A8 | U39 y medición inicial de U01 | Pendiente. U39 aplazada con motivo en [U47](CIERRE_U47.md); solo hubo ensayo interno. |
| A9 | U25.b (retirar campos opcionales con fundamento) | Aprobada el 13-dic (D-152). Aplicada en D-151 y D-153. |
| A10 | U49.b · Excepciones, sustituciones y alcance por programa | Aprobada el 13-dic (D-152). Aplicada en P-127 y P-135 (una plaza por núcleo, 8.1.2 k). |
| A11 | U51 · Responsable, evidencia y límite mientras se coteja el folio externo | Aprobada el 13-dic (D-152). Aplicada en U51.b (P-131): coteja la Dirección antes de validar. |

<a id="integracion"></a>

## Primera tanda del 11 de diciembre

| Tarea | Commit local | Comprobación específica |
| --- | --- | --- |
| U01 | `05b4b25` | Rama y referencia interna verificadas contra el corte de la revisión |
| U02 | `577d297` | 18 recorridos de CC, PS y PEG en serie y en paralelo |
| U03 | `523ed2a` | 44 pruebas de bandeja, asignación, colas y dictamen |
| U04 | `7cc021f` | 52 pruebas de verificación y pagos. Se repitieron 6 con PDF real |
| U05 | `1fba000` | 65 pruebas más 2 recorridos de PEG |
| U06 | `dca30e0` | 93 pruebas de recepción y visita |
| U12 | `66b8084` | 10 pruebas del calendario contractual y entrega |

Las pruebas de las filas se solapan. El recuento de la batería integrada se registra por separado.

- 16:57 · Agente 2026-12-11 16:31 · Inicio de la integración sobre el código de `66b8084`. En `sistema/`, contenedor `probosque-pruebas-run-5488448643bc`. Antes de repetir, consultar `wsl docker ps --filter label=com.docker.compose.service=pruebas` y el tablero. A las 17:01 el contenedor usaba 1.63 GiB de 7.61 GiB y 566 % de CPU con diez procesos. Una comprobación adicional de navegador usaba 287 MiB en otra base.
- Comando de esta corrida en PowerShell, con un límite temporal de 900 segundos por prueba. Se conservan los umbrales de consultas y la configuración versionada.

~~~powershell
wsl docker compose --profile pruebas run --rm -e BD_NOMBRE=probosque_integrada_1112_1657 -e CAPTURAS=0 -e PYTHONDONTWRITEBYTECODE=1 -e PYTEST_ADDOPTS="--timeout=900 --tb=short -p no:cacheprovider --output=/tmp/fepi-revision-playwright" pruebas
~~~

**Cierre del 11-dic, 17:18 · Agente 2026-12-11 16:31.** Las siete tareas tienen verificación específica. Se libera el turno de pruebas. La implementación se conserva en `66b8084`, las dos pruebas de navegador en `daac7ed` y la corrección de la prueba de calendario en `37d98d2`. No se ha enviado ni integrado la rama.

| Verificación | Primer resultado | Seguimiento |
| --- | --- | --- |
| Sistema sin navegador | 991 de 992 en 686 s | Pasaron P-33 y volumen sin alterar sus límites de consultas. HU-4.3 todavía pedía 12 meses en el contrato de agosto. El fallo se reprodujo en serie. |
| HU-4.3 tras corregir la prueba | 1 de 1 en serie y 67 de 67 en paralelo | El catálogo anual conserva 12 meses, el contrato tiene 5 y el selector ofrece agosto. Se repitió el grupo afectado, sin volver a ejecutar las 992. |
| Chromium | 70 de 70 en 506 s | Incluye los dos recorridos nuevos de W-57, las seis guías y los recorridos de sprint. El comando global devolvió 1 por el fallo anterior. |
| Migraciones | Correctas | Coinciden con los modelos y se aplicaron desde cero. |
| Calculadora | 79 de 79 en 168 s | Chromium local, sin actualizar capturas, página ni resultados. |

Para repetir el grupo afectado desde `sistema/` con una base de prueba independiente:

~~~powershell
wsl docker compose --profile pruebas run --rm -e BD_NOMBRE=probosque_u12 -e CAPTURAS=0 -e PYTHONDONTWRITEBYTECODE=1 -e PYTEST_ADDOPTS="-p no:cacheprovider --output=/tmp/fepi-revision-playwright" pruebas pytest -p no:xdist -q --tb=short pruebas/test_hu_4_3.py::test_hu_4_3_la_evaluacion_es_por_periodo_y_cada_guardabosque_reporta_desde_el_mes_de_su_firma
wsl docker compose --profile pruebas run --rm -e BD_NOMBRE=probosque_u12 -e CAPTURAS=0 -e PYTHONDONTWRITEBYTECODE=1 -e PYTEST_ADDOPTS="-p no:cacheprovider --output=/tmp/fepi-revision-playwright" pruebas pytest -n 3 -q --tb=short pruebas/test_hu_4_3.py pruebas/test_hu_4_3_piloto_sin_fechas.py pruebas/test_hu_8_11.py pruebas/test_hu_4_1.py pruebas/test_nucleo_avisos_plazo.py pruebas/test_sprint_3_recorrido_ejecucion.py pruebas/test_sprint_3_recorrido_completo.py pruebas/test_hu_4_1_periodos.py
~~~

**Referencia histórica del 11-dic.** Había 41 tareas por hacer. Reservar en el tablero un turno para [U09](frente_R.md#u09) y otro para [U10](frente_V.md#u10). Comparten servicios de recepción. En un frente independiente se puede tomar [U13](frente_G.md#u13) para que al editar el reporte se acredite la versión nueva sin perder el acuse anterior. Quien tome U17 debe medir con el tiempo de espera ordinario. El éxito con 900 s no permite dar por resuelta la causa de las caídas de procesos. A1 a A8 continúan abiertas. No hay tareas de ejecución en segundo plano.

## Corte del 12 de diciembre · W-60

En `892d63b` hay 15 tareas completas, cinco entregas parciales y, con U49 a U51, 31 tareas sin implementar. El [plan de entregas](TRES_MAQUINAS.md) sustituye los turnos del 11 de diciembre. Reservar primero U17, U49 y U14.b en las máquinas 1, 2 y 3 respectivamente. U47 debe recoger la evidencia de los seis reenvíos, la prueba simultánea de PEG y las dos vías de registro anterior, además de los recorridos de cada puesto.

## Turnos compartidos

Reservar con cada responsable en el tablero los cambios de archivos comunes, migraciones y documentos. Q confirma la disponibilidad de la base de pruebas. Antes de integrar cotejar los ocho frentes con el [índice de hallazgos](../REVISION_UI_Y_PROCESOS_11_DIC.md#p20).

<a id="u01"></a>

## [U01 · Base común y evidencia inicial](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01)

**P0** · Requiere autorización de inicio · PX-12

Joshua define el inicio y la base. D-150 y M-28 confirman mejoras-interfaz-procesos. Mantener la rama autorizada y comprobar la revisión común antes de cada reparto.

**Reservas que conviene revisar.** Plan, AGENTS.md y seguimiento

**Cómo verificar.** Registrar rama, commit, responsables y turnos. Medir el uso antes del rediseño con el protocolo de prueba de uso. Si falta A8, distinguir el ensayo interno.

- 16:35 · Agente 2026-12-11 16:31 · U01 · Hecho. Base `359bd8c` de `mejoras-interfaz-procesos` (D-150). `git merge-base --is-ancestor 8c1eb9d HEAD` y `git diff --exit-code 8c1eb9d HEAD -- sistema` confirman que se conserva el código revisado. Turno de pruebas reservado en el tablero para Q, B, E, G y R. Siguiente paso U02.
- 16:35 · Agente 2026-12-11 16:31 · U01 · Ensayo interno previo al rediseño, sin participantes. En CC, «Tomar» visible a 1366 px, ausente a 1199, 1024, 768 y 390 px. Tras enviar a Dirección seguía 1 pendiente de recepción y se mostraban 0 sin asignar en destino. El registro mostró 81 campos y el expediente 12 pestañas. Véase ANTECEDENTES.md. A8 sigue pendiente para medir tiempos y errores con usuarios.

<a id="u39"></a>

## [U39 · Comparar el uso antes y después](../REVISION_UI_Y_PROCESOS_11_DIC.md#u39)

**P3** · Requiere [U21](../REVISION_UI_Y_PROCESOS_11_DIC.md#u21), [U22](../REVISION_UI_Y_PROCESOS_11_DIC.md#u22), [U26](../REVISION_UI_Y_PROCESOS_11_DIC.md#u26), [U30](../REVISION_UI_Y_PROCESOS_11_DIC.md#u30), [U32](../REVISION_UI_Y_PROCESOS_11_DIC.md#u32), [U33](../REVISION_UI_Y_PROCESOS_11_DIC.md#u33), [U35](../REVISION_UI_Y_PROCESOS_11_DIC.md#u35), [U36](../REVISION_UI_Y_PROCESOS_11_DIC.md#u36), [U37](../REVISION_UI_Y_PROCESOS_11_DIC.md#u37), A8 · PX-12

Repetir con folios equivalentes las tareas medidas al inicio. Recoger errores de interpretación, retrocesos, tiempo activo y ayuda por puesto. Distinguir una prueba interna de una con personal real.

**Reservas que conviene revisar.** Protocolo de prueba de uso y registros sin datos personales

**Cómo verificar.** Informar resultados por tarea, muestra y dispositivo. Si falta acceso, registrar la prueba externa pendiente y el ensayo interno por separado. Priorizar tropiezos que cambian el resultado.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

<a id="u47"></a>

## [U47 · Consolidar documentos y pendientes](../REVISION_UI_Y_PROCESOS_11_DIC.md#u47)

**Cierre** · Requiere [U17](../REVISION_UI_Y_PROCESOS_11_DIC.md#u17), [U26](../REVISION_UI_Y_PROCESOS_11_DIC.md#u26), [U37](../REVISION_UI_Y_PROCESOS_11_DIC.md#u37), [U38](../REVISION_UI_Y_PROCESOS_11_DIC.md#u38)\*, [U39](../REVISION_UI_Y_PROCESOS_11_DIC.md#u39)\*, [U40](../REVISION_UI_Y_PROCESOS_11_DIC.md#u40), [U41](../REVISION_UI_Y_PROCESOS_11_DIC.md#u41), [U42](../REVISION_UI_Y_PROCESOS_11_DIC.md#u42), [U43](../REVISION_UI_Y_PROCESOS_11_DIC.md#u43), [U44](../REVISION_UI_Y_PROCESOS_11_DIC.md#u44), [U45](../REVISION_UI_Y_PROCESOS_11_DIC.md#u45), [U46](../REVISION_UI_Y_PROCESOS_11_DIC.md#u46) · Integración

Reunir evidencias, preguntas abiertas y cobertura omitida por los atajos. Conservar A1 y A2 visibles si siguen pendientes. Sincronizar manual, matriz de actores, siete guías, CRUD, capturas y generador.

**Reservas que conviene revisar.** Manual, guías, capturas, AVANCE.md y BITACORA.md

**Cómo verificar.** Validar documentos y capturas en el corte integrado. Verificar MODO=validar y SIMULAR=1 en pruebas. Si cambió el modelo, regenerar persistencia. No certificar como aprobados los pendientes.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

- 09:02 (14-dic) · Agente 2026-12-14 09:02 (máquina 1, Joshua) · U47 · Reservada desde `2d67b2f`. Dependencias U17, U26, U37, U40 a U46 hechas; U38 (A7) y U39 (A8) se registran como aplazadas con su motivo. Orden: inventario de evidencias, preguntas abiertas y cobertura omitida; después manual, matriz de actores y CRUD. Guías de llenado y generador esperan la decisión sobre las variaciones sin commit.
- 09:14 (14-dic) · Agente 2026-12-14 09:02 (máquina 1, Joshua) · U47 · Hecho (W-66, MO-138). [Cierre documental](CIERRE_U47.md). Las variaciones de `6d59a74` se revisaron y quedaron como G-27. `MODO=validar` 7/7, `SIMULAR=1` 6/6 y 42/42 de las guías, el CRUD, los polígonos y el registro por pasos. U38 y U39 aplazadas con motivo. Siguiente: U48 sobre un mismo commit, con las capturas del manual.
