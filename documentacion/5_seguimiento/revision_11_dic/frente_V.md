# Frente V · Visita de campo

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md) · [Dependencias y decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02) · [Tablero único](../../../AGENTS.md#9-tablero) · [Guía de reanudación](../REVISION_UI_Y_PROCESOS_11_DIC.md#p04)

**Inicio autorizado en `mejoras-interfaz-procesos` (D-150, M-29).** Esta ficha registra avances técnicos. La reserva de archivos, los mensajes y la autorización de relevo se publican en la sección 9 de AGENTS.md. Una persona por ficha a la vez. Las revisiones originales son antecedentes.

**Ámbito.** Terreno, asignación y visita del técnico. **Primer paso.** Reproducir RHF modalidad dos y PS sin adjunto. Revisar P-89 antes de editar.

## Antes de modificar un archivo

1. Revisar el tablero completo, el siguiente paso y la última tabla de AVANCE.md, git status y git log --oneline -10. Leer la documentación del área y sus decisiones en BITACORA.md.
2. Comprobar rama y base autorizadas, dependencias, pruebas que estén ejecutándose y cambios propios y ajenos. Para U01 verificar la autorización de Joshua. No cambiar de rama ni integrar por cuenta propia.
3. Reservar en AGENTS.md la tarea, este archivo y cada ruta exacta. Usar las rutas de la ficha como orientación. Las rutas técnicas se entienden desde sistema/ salvo documentación y herramientas. Si una ruta está ocupada, esperar o elegir otra tarea libre.
4. Completar la primera entrada antes de editar. Añadir otra tras cada cambio o prueba. Escribir el siguiente paso antes de empezarlo. Para trabajos de varias historias usar Uxx.a, Uxx.b y cerrar cada entrega por separado.

## Registro breve para cada hito

En equipo pequeño, K con Q, B con I, R con V y E con G. Basta una entrada breve en la ficha del frente activo. Para el [lote temprano](../REVISION_UI_Y_PROCESOS_11_DIC.md#lote), registrar por separado el subpaso .a y el .b. La reserva y el traspaso siguen en el tablero.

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

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

<a id="u10"></a>

## [U10 · Distinguir la primera visita de la corrección](../REVISION_UI_Y_PROCESOS_11_DIC.md#u10)

**P0** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · RU-26 · PX-02

En MFS-ETF, el ZIP MFS-REQ-17 se vuelve polígono vigente y se exige motivo sin visita previa. Mantenerlo como base declarada. Solo la constancia del técnico fija el levantamiento oficial.

**Reservas que conviene revisar.** recepcion/servicios.py y recepcion/campo.py

**Cómo verificar.** HU-1.1, 1.3 y 8.6. Probar asignación y cola con el ZIP de la guía, importar en campo y emitir constancia. El motivo se exige para corregir un levantamiento ya verificado.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

<a id="u16"></a>

## [U16 · Enviar la revisión de MFS al área correcta](../REVISION_UI_Y_PROCESOS_11_DIC.md#u16)

**P1** · Requiere [U03](../REVISION_UI_Y_PROCESOS_11_DIC.md#u03) · RU-32 · PX-01

Una asignación manual por servicio colocó MFS en la lista del verificador sin permitirle registrar. Aplicar la configuración de ejecución al repartir y listar. Conservar la visita técnica inicial.

**Reservas que conviene revisar.** nucleo/asignacion.py y ejecucion/verificador_campo.py

**Cómo verificar.** HU-8.5, 8.7 y 4.2. MFS se resuelve en Dirección mediante bitácora, solicitud o plan de auditoría. Comprobar la lista del verificador con un expediente que sí le corresponda.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

<a id="u19"></a>

## [U19 · Mostrar el estado real de la visita](../REVISION_UI_Y_PROCESOS_11_DIC.md#u19)

**P1** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) para .a y [U07](../REVISION_UI_Y_PROCESOS_11_DIC.md#u07), [U10](../REVISION_UI_Y_PROCESOS_11_DIC.md#u10) para .b · RU-07 · RU-16 · RU-19 · PX-02 · PX-06

U19.a tras U01. Nombrar Publicar o Asignar según el modo. Separar visitas abiertas y cerradas, identificar correcciones y motivo. U19.b tras U07 y U10. Distinguir pendiente, en cola, asignada y verificada.

**Reservas que conviene revisar.** recepcion/pasos.py, registrar.html, ubicacion.html y campo_inicio.html

**Cómo verificar.** HU-1.3 y 8.6. Una cita vacía queda pendiente hasta la publicación real. Comprobar aviso, fecha, responsable y orden por cita. En PEG no debe aparecer la visita.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

<a id="u42"></a>

## [U42 · MFS con entregable en Dirección](../REVISION_UI_Y_PROCESOS_11_DIC.md#u42)

**Cierre** · Requiere [U16](../REVISION_UI_Y_PROCESOS_11_DIC.md#u16), [U32](../REVISION_UI_Y_PROCESOS_11_DIC.md#u32), [U33](../REVISION_UI_Y_PROCESOS_11_DIC.md#u33), [U35](../REVISION_UI_Y_PROCESOS_11_DIC.md#u35), [U36](../REVISION_UI_Y_PROCESOS_11_DIC.md#u36) · RU-26 · RU-32 · PX-02

Usar el ZIP ETF, asignar la primera visita, importar el polígono y seguir el expediente por dictámenes y apoyos. Probar aparte FSC sin confundir revisión del entregable con visita de conclusión.

**Reservas que conviene revisar.** pruebas/e2e/test_guia_mfs.py (nuevo)

**Cómo verificar.** Un folio ETF llega al cierre. En ambas modalidades comprobar el entregable aplicable, registro por Dirección, segunda ministración y ausencia de una tarea improcedente de campo.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.
