# Frente V · Visita de campo

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md) · [Dependencias y decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02) · [Tablero único](../../../AGENTS.md#9-tablero) · [Guía de reanudación](../REVISION_UI_Y_PROCESOS_11_DIC.md#p04)

**Inicio autorizado en `mejoras-interfaz-procesos` (D-150, M-29).** Esta ficha registra avances técnicos. La reserva de archivos, los mensajes y la autorización de relevo se publican en la sección 9 de AGENTS.md. Una persona por ficha a la vez. Las revisiones originales son antecedentes.

**Ámbito.** Terreno, asignación y visita del técnico. **Máquina 2 · Próximo turno.** U42, cuando cierren U32 y U35. U07 y U19 están completas.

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

<a id="u07"></a>

## [U07 · Recuperar el terreno declarado](../REVISION_UI_Y_PROCESOS_11_DIC.md#u07)

**P0** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01), A3 · RU-25 · PX-02

PS sin polígono y la guía RHF modalidad dos quedan detenidas tras el acuse. Conservar subir_terreno. Ofrecer adjuntar la base faltante y unificar las condiciones de cita, asignación y cola.

**Reservas que conviene revisar.** recepcion/campo.py y pestanas/ubicacion.html

**Cómo verificar.** HU-1.3 y 8.6. Probar las tres entradas con y sin terreno. Recuperar un folio ya creado. Comprobar MFS-FSC, Bosques de Agua y Preservación de Reforestaciones como casos de riesgo.

- 12:55 (13-dic) · Agente 2026-12-13 12:05 (máquina 2, Omar) · U07 · Hecho en `mejoras-interfaz-procesos` (P-129). `problema_base_visita` unifica la cita del registro, la asignación y la cola. PS y RHF (Modalidad uno y dos, Bosques de Agua y Preservación) se programan sin archivo si el predio se puede localizar; MFS-ETF, MFS-FSC, CC y PSAHEM no. `subir_terreno` vuelve a tener pantalla y la visita abierta recibe el archivo. `permitir_sin_terreno` queda solo para ayudantes de prueba. Pruebas: `test_hu_1_3_sin_terreno.py`, con las tres entradas por servicio y la carga por la pantalla. Sigue U19.b.

<a id="u10"></a>

## [U10 · Distinguir la primera visita de la corrección](../REVISION_UI_Y_PROCESOS_11_DIC.md#u10)

**P0** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · RU-26 · PX-02

En MFS-ETF, el ZIP MFS-REQ-17 se vuelve polígono vigente y se exige motivo sin visita previa. Mantenerlo como base declarada. Solo la constancia del técnico fija el levantamiento oficial.

**Reservas que conviene revisar.** recepcion/servicios.py y recepcion/campo.py

**Cómo verificar.** HU-1.1, 1.3 y 8.6. Probar asignación y cola con el ZIP de la guía, importar en campo y emitir constancia. El motivo se exige para corregir un levantamiento ya verificado.

- 05:40 (12-dic) · Agente 2026-12-12 04:15 · U10 · En curso en `mejoras-interfaz-procesos`, `3b7e28f`. RU-26, D-72 y D-145. Causa: `registrar_solicitud` llama a `registrar_poligono` con el archivo de `validar_poligono` (MFS-REQ-17) y `campo.programar_visita`, `publicar_en_cola` y `requiere_motivo_correccion` toman cualquier polígono vigente como levantamiento ya hecho.
- 06:05 · Agente 2026-12-12 04:15 · U10 · Antes, `pytest -p no:xdist pruebas/test_hu_1_3_poligono_documentos.py -k "zip_del_registro or cola_y_expediente"` 0/2 con el ZIP de la guía: polígono vigente de 119.94 ha tras el registro y la cola pidió «Elija el motivo de la corrección». Siguiente paso: dejar el ZIP como terreno declarado y pedir motivo solo con levantamiento verificado.
- 06:25 · Agente 2026-12-12 04:15 · U10 · Cambios: `registrar_solicitud` ya no registra polígono con el archivo de `validar_poligono` (queda como terreno declarado por `requisitos_terreno`; si no figura ahí, se carga con `subir_terreno_declarado`); nuevo `servicios.levantamiento_verificado` (vigente con visita verificada); `programar_visita`, `publicar_en_cola`, `requiere_motivo_correccion` y el formulario de «Ubicación» piden motivo solo con levantamiento verificado; `registrar_resultado_visita` sustituye una base sin visita (expediente anterior) con motivo automático. La vista previa de la ruta directa de la Delegación sigue pidiendo motivo con cualquier anterior, como `registrar_poligono`. Después 135/135 con `-n 3` en `test_hu_1_1`, `1_2`, `1_3*`, `8_6*`, `cambios_procesos` y `nucleo_mfs_peg`. Siguiente paso: batería completa en `probosque_u10_bateria`.
- 07:40 · Agente 2026-12-12 04:15 · U10 · La batería se cortó con la sesión y su salida se perdió al reiniciarse WSL: sin resultado. Se repite completa en la misma base, salida en `~/fepi_u10_bateria.log` de WSL. Siguiente paso: revisar ese archivo, documentar y hacer el commit.
- 07:55 · Agente 2026-12-12 04:15 · U10 · Batería completa: 995/997 rápidas (P-33 y volumen, por caída del proceso de pruebas), 70/70 de navegador y migraciones correctas. Siguiente paso: repetir esas dos en serie con límite de 900 s en `probosque_u10_serie` (salida en `~/fepi_u10_serie.log`) y hacer el commit.
- 08:05 · Agente 2026-12-12 04:15 · U10 · Hecho. Batería completa: 995/997 rápidas, 70/70 de navegador y migraciones correctas desde cero. Las 2 restantes (P-33 y volumen) cayeron con el proceso de pruebas; repetidas en serie con límite de 900 s, 3/3 con las dos de volumen. La de consultas tardó 336 s, más que el límite ordinario de 300 s (dato para U17). Inventario de la demostración (solo lectura): MFS-2026-AME-0005 y 0006 traen polígono del ZIP sin visita; no se modificó esa base. Manual ajustado (punto 2 de Ubicación). Tramo omitido: las pruebas nuevas usan los servicios y el cliente de Django, y el expediente anterior se prepara con `registrar_poligono`; la importación en el mapa del técnico por navegador con el ZIP de MFS queda para U42.

<a id="u16"></a>

## [U16 · Enviar la revisión de MFS al área correcta](../REVISION_UI_Y_PROCESOS_11_DIC.md#u16)

**P1** · Requiere [U03](../REVISION_UI_Y_PROCESOS_11_DIC.md#u03) · RU-32 · PX-01

Una asignación manual por servicio colocó MFS en la lista del verificador sin permitirle registrar. Aplicar la configuración de ejecución al repartir y listar. Conservar la visita técnica inicial.

**Reservas que conviene revisar.** nucleo/asignacion.py y ejecucion/verificador_campo.py

**Cómo verificar.** HU-8.5, 8.7 y 4.2. MFS se resuelve en Dirección mediante bitácora, solicitud o plan de auditoría. Comprobar la lista del verificador con un expediente que sí le corresponda.

- 11:18 (12-dic) · Agente 2026-12-12 04:15 · U16 · En curso en `mejoras-interfaz-procesos`, `e14b99d`. RU-32. Antes, `asignar_manual` aceptó un MFS en la etapa de verificación y quedó en la lista del verificador.
- 11:21 · Agente 2026-12-12 04:15 · U16 · Hecho. Reparto, cola, lista, detalle y etapa de la bandeja usan la configuración `registra` de `datos/ejecucion.json`. MFS no se asigna al verificador y, si ya lo estaba, no se lista; el detalle dice que lo revisa la Dirección. CC sigue llegando al verificador en la misma prueba, y la Dirección recibe «Revisar el entregable y registrar el resultado». La visita técnica inicial de MFS no cambió.
- 11:55 · Agente 2026-12-12 04:15 · U16 · Batería: 1020/1021 rápidas, 76/76 de navegador y migraciones correctas; volumen, en serie, 2/2. Las asignaciones antiguas de MFS en esa etapa se conservan en la base, sin efecto. Falta el recorrido por navegador (U42).

<a id="u19"></a>

## [U19 · Mostrar el estado real de la visita](../REVISION_UI_Y_PROCESOS_11_DIC.md#u19)

**P1** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) para .a y [U07](../REVISION_UI_Y_PROCESOS_11_DIC.md#u07), [U10](../REVISION_UI_Y_PROCESOS_11_DIC.md#u10) para .b · RU-07 · RU-16 · RU-19 · PX-02 · PX-06

U19.a tras U01. Nombrar Publicar o Asignar según el modo. Separar visitas abiertas y cerradas, identificar correcciones y motivo. U19.b tras U07 y U10. Distinguir pendiente, en cola, asignada y verificada.

**Reservas que conviene revisar.** recepcion/pasos.py, registrar.html, ubicacion.html y campo_inicio.html

**Cómo verificar.** HU-1.3 y 8.6. Una cita vacía queda pendiente hasta la publicación real. Comprobar aviso, fecha, responsable y orden por cita. En PEG no debe aparecer la visita.

- 10:46 (12-dic) · Agente 2026-12-12 04:15 · U19.a · En curso en `mejoras-interfaz-procesos`, `6e4c879`. RU-16 y RU-19. Antes fallaron las dos pruebas nuevas: una sola lista de visitas sin motivo de la corrección y el botón «Asignar visita de campo» también al publicar en la cola.
- 10:49 · Agente 2026-12-12 04:15 · U19.a · Hecho. `/campo/` separa «Por hacer» (cita más próxima arriba) y «Cerradas» (plegada), y la corrección dice su motivo. El botón de «Ubicación» dice «Publicar en la cola» o «Asignar visita de campo» según el modo. Los requisitos del terreno no cambiaron. Tramo omitido: en la prueba, la visita cerrada y la corrección se preparan directamente en la base; el cierre desde el mapa lo cubren los recorridos de HU-8.6.
- 11:13 · Agente 2026-12-12 04:15 · U19.a · Batería completa de la tanda: 1016/1017 rápidas, 74/74 de navegador y migraciones correctas; volumen, en serie, 2/2. Siguiente: U19.b espera U07 (decisión A3).
- 16:00 (13-dic) · Agente 2026-12-13 12:05 (máquina 2, Omar) · U19.b · Hecho (P-132). `recepcion.pasos.estado_visita` da la etapa (`no_aplica`, `pendiente`, `en_cola`, `asignada`, `verificada`) y `paso_visita`, la acción o la espera con el contrato de U29. U19 queda completa.

<a id="u42"></a>

## [U42 · MFS con entregable en Dirección](../REVISION_UI_Y_PROCESOS_11_DIC.md#u42)

**Cierre** · Requiere [U16](../REVISION_UI_Y_PROCESOS_11_DIC.md#u16), [U32](../REVISION_UI_Y_PROCESOS_11_DIC.md#u32), [U33](../REVISION_UI_Y_PROCESOS_11_DIC.md#u33), [U35](../REVISION_UI_Y_PROCESOS_11_DIC.md#u35), [U36](../REVISION_UI_Y_PROCESOS_11_DIC.md#u36) · RU-26 · RU-32 · PX-02

Usar el ZIP ETF, asignar la primera visita, importar el polígono y seguir el expediente por dictámenes y apoyos. Probar aparte FSC sin confundir revisión del entregable con visita de conclusión.

**Reservas que conviene revisar.** pruebas/e2e/test_guia_mfs.py (nuevo)

**Cómo verificar.** Un folio ETF llega al cierre. En ambas modalidades comprobar el entregable aplicable, registro por Dirección, segunda ministración y ausencia de una tarea improcedente de campo.

- 14-dic · Agente 2026-12-14 04:38 (máquina 2, Omar) · U42 sobre `5702f39`. `test_guia_mfs.py` (nuevo) sigue un folio ETF con el ZIP de la guía y otro FSC, del registro al cierre, con la cuenta de cada puesto.
- Antes falló en la revisión del entregable: la pantalla pedía fecha de visita y técnico. Se corrigió en `ejecucion/` (P-150).
- Hecho (MO-131). Se comprueban el entregable de cada modalidad, que la Delegación no puede registrar el resultado, que no llega al verificador ni abre otra visita, el registro por la Dirección, los dos pagos y el cierre. 1277/1277 rápidas de primera; de navegador, los recorridos que tocan el cambio (10/10) y, aparte, los cinco de CC. La batería completa de navegador queda para U48.
- Datos: el polígono de la guía mide 119.94 ha, por lo que la superficie factible no puede ser 120. Los archivos de FSC son de prueba, porque la guía de llenado solo cubre ETF.
