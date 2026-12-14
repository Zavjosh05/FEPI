# Frente G · Reportes y portal

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md) · [Dependencias y decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02) · [Tablero único](../../../AGENTS.md#9-tablero) · [Guía de reanudación](../REVISION_UI_Y_PROCESOS_11_DIC.md#p04)

**Inicio autorizado en `mejoras-interfaz-procesos` (D-150, M-29).** Esta ficha registra avances técnicos. La reserva de archivos, los mensajes y la autorización de relevo se publican en la sección 9 de AGENTS.md. Una persona por ficha a la vez. Las revisiones originales son antecedentes.

**Ámbito.** Calendario, reportes, acuses y CASPEG. **Máquina 1 · Próximo turno.** U22 y su cruce con U23 verificados. Preparar U46 cuando se cumplan sus dependencias.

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

## Contraste de fechas en U05

Alinear test_hu_8_11_periodos_desde_firma_y_quinto_dia_habil y test_hu_4_3_queda_identificado_quien_no_entrego_su_reporte en el mismo commit que la corrección. Revisar situacion, periodos_por_evaluar y enviar_evaluacion. Verificar los días 1, 2, 7 y 8 de julio, los devueltos y una configuración alternativa. La consulta A2 sigue abierta para el calendario definitivo y para rectificar evaluaciones anteriores.

<a id="u05"></a>

## [U05 · Usar una fecha de corte en PEG](../REVISION_UI_Y_PROCESOS_11_DIC.md#u05)

**P0** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · RU-23 · PX-08

Usar el calendario configurable D-105 en portal, monitoreo, revisión y envío al CASPEG. Sin piloto, no marcar ausencia si el plazo sigue abierto, tampoco en una devolución. A2 queda para confirmar el criterio y rectificar casos previos.

**Reservas que conviene revisar.** ejecucion/{obligaciones,reportes}.py y datos/ejecucion.json

**Cómo verificar.** HU-4.3 y 8.11. Ajustar ambas pruebas con el código en el mismo commit. Probar 1, 2, 7 y 8 de julio de 2026, otro límite configurado y el modo piloto por separado.

- 16:47 · Agente 2026-12-11 16:31 · U05 · En curso en `mejoras-interfaz-procesos` desde `523ed2a`. RU-23. Probar D-105 en portal, acuse, avisos, monitoreo y envío a CASPEG. Ajustar fechas de las pruebas y los datos de demostración sin cambiar los plazos de las reglas ni rectificar envíos previos. A2 pendiente.
- 16:48 · Agente 2026-12-11 16:31 · U05 · Antes, `pytest -p no:xdist pruebas/test_hu_4_3.py pruebas/test_hu_4_3_piloto_sin_fechas.py pruebas/test_hu_8_11.py -k "queda_identificado or corte or quinto_dia"` reprodujo cuatro fallos de fecha o devolución. La quinta prueba usaba una clave inexistente del monitor. Corregirla a `faltas_totales`.
- 16:52 · Agente 2026-12-11 16:31 · U05 · Primera regresión 63/65. Actualizar la fecha del pago de julio que había quedado antes de su solicitud y la evaluación de octubre que aún coincidía con el límite por el día inhábil de noviembre. Repetir las 65 y los recorridos de navegador.
- 16:56 · Agente 2026-12-11 16:31 · U05 · Hecho el control de fecha. `pytest -n 4 -q` para HU-4.1, 4.3, piloto, 8.11, avisos y recorridos completos y de ejecución del sprint 3, 65/65. `pytest -p no:xdist -q pruebas/e2e/test_recorrido_sprint_3_completo.py pruebas/e2e/test_recorrido_hu_4_3.py -k 'peg or hu_4_3'` 2/2. Verificado el envío real desde la interfaz. A2 sigue abierta para confirmar el supuesto y resolver antecedentes.

<a id="u12"></a>

## [U12 · Rechazar meses fuera del contrato](../REVISION_UI_Y_PROCESOS_11_DIC.md#u12)

**P0** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · RU-12 · RU-28 · PX-10

Con firma en junio, adjuntar mayo produjo acuse aunque Dirección no puede evaluarlo. Compartir periodos válidos entre captura, adjunto, ventanilla y evaluación, también en el servidor.

**Reservas que conviene revisar.** ejecucion/{comprobaciones,obligaciones,reportes}.py

**Cómo verificar.** HU-4.1, 4.3 y 8.11. Probar mes anterior, mes de firma, futuro, repetido y devuelto. El mes ajeno no deja registro ni acuse. Mantener aislado el modo piloto.

- 16:55 · Agente 2026-12-11 16:31 · U12 · En curso en `mejoras-interfaz-procesos` desde `dca30e0` con U05 en pruebas. RU-28. Reproducir el envío de mayo con contrato de junio en la base `probosque_u12`. Comparar el portal, ventanilla y el servicio de evaluación en modo normal y piloto.
- 16:57 · Agente 2026-12-11 16:31 · U12 · Antes de modificar el servicio, `pytest -p no:xdist pruebas/test_hu_4_1_periodos.py` falló 2/2. El POST del portal creó la comprobación de mayo con la firma del 16 de junio tanto en piloto como en modo ordinario. U05 verificada en `1fba000`.
- 16:58 · Agente 2026-12-11 16:31 · U12 · Hecho. `pytest -p no:xdist -q pruebas/test_hu_4_1_periodos.py pruebas/test_hu_4_3_piloto_sin_fechas.py pruebas/test_hu_8_11.py` 10/10. Se prepara la firma con servicios. El cliente HTTP prueba el portal y la ventanilla, no solo el selector. Mayo no crea reporte ni acuse, junio admite corrección tras devolución. Solo el piloto permite adelantar julio.
- 17:09 · Agente 2026-12-11 16:31 · U12 · Integración 991/992. El caso de firma en agosto de HU-4.3 todavía pedía doce meses en el selector de comprobaciones. Reproducir en serie en `daac7ed`, comprobar los doce meses del catálogo y los cinco meses del contrato en ambos servicios.
- 17:15 · Agente 2026-12-11 16:31 · U12 · Hecho el seguimiento. El caso de agosto falló también en serie antes del ajuste. Se comprobó el catálogo enero a diciembre, el contrato agosto a diciembre y la entrega de agosto al día 20. Pasó 1/1 en serie y 67/67 en paralelo con tres procesos en `probosque_u12` (HU-4.1, periodos, 4.3, piloto, 8.11, avisos y ambos recorridos del sprint 3 sin navegador). No cambió el código del sistema en esta repetición.

<a id="u13"></a>

## [U13 · Acreditar la versión entregada](../REVISION_UI_Y_PROCESOS_11_DIC.md#u13)

**P1** · Requiere [U05](../REVISION_UI_Y_PROCESOS_11_DIC.md#u05), [U12](../REVISION_UI_Y_PROCESOS_11_DIC.md#u12) · RU-29 · PX-10

Al editar el reporte de junio del 2 al 3 de julio cambió el archivo, pero el acuse conservó la huella anterior. Distinguir primera entrega y actualización. Calcular el plazo antes de emitir.

**Reservas que conviene revisar.** ejecucion/{obligaciones,comprobaciones}.py

**Cómo verificar.** HU-8.11 y 4.1. Para ambas versiones comparar PDF, fecha, plazo y huella. Preservar el acuse anterior, una obligación y su historial. Repetir tras devolución.

- 10:20 (12-dic) · Agente 2026-12-12 04:15 · U13 · En curso en `mejoras-interfaz-procesos`, `8c70d1d`. RU-29. U05 y U12 hechas. Causa: `capturar_o_actualizar_reporte` sustituye archivo, huella y plazo del envío sin revisar, pero el acuse solo se emite en `registrar_envio`. Siguiente paso: prueba que compare archivo, fecha, plazo y huella de cada versión con su acuse.
- 10:19 · Agente 2026-12-12 04:15 · U13 · Antes, `pytest -p no:xdist pruebas/test_hu_8_11.py` 4/6. Fallaron las dos pruebas nuevas: la actualización no emitió acuse, y una actualización simultánea reemplazó un reporte que la Delegación acababa de revisar.
- 10:25 · Agente 2026-12-12 04:15 · U13 · Hecho. Después 7/7 en `test_hu_8_11.py` y 80/80 con `-n 3` en HU-4.1, periodos, 4.3, piloto, 8.11, 8.8, portal y recorridos del sprint 3 sin navegador. Cada versión sin revisar emite su acuse con versión, fecha, huella, plazo y referencia a la primera entrega. El anterior no cambia. `enviada_en` conserva la primera entrega y `Comprobacion.versiones` sale del historial, sin cambio de esquema. El plazo se califica una sola vez, antes de emitir. El mismo registro cubre el Informe Final de CC y PSAHEM. Tramo omitido: el contrato se prepara con los ayudantes de M3 y no se abrió en navegador (U46). Pendiente para U22: mostrar los acuses por versión dentro de cada obligación. Supuesto: una actualización después del límite queda «fuera de plazo» y su acuse conserva que la primera fue en plazo (A2).

<a id="u22"></a>

## [U22 · Mostrar la obligación pendiente en el portal](../REVISION_UI_Y_PROCESOS_11_DIC.md#u22)

**P1** · Requiere [U13](../REVISION_UI_Y_PROCESOS_11_DIC.md#u13) · RU-12 · PX-08 · PX-10

Una entrada por obligación con Adjuntar o Llenar aquí. Mostrar periodo solo si aplica y solo meses disponibles. Retirar plazos resueltos y plegar el historial con acuses por versión.

**Reservas que conviene revisar.** portal/templates/portal/ y ejecucion/templates/ejecucion/

**Cómo verificar.** HU-4.1 y 8.11. Comparar reporte, depósito y evidencia. Distinguir recibido, en revisión, devuelto y aceptado. Abrir la corrección exacta. Mostrar cuándo se espera el próximo paso.

**Estado · U22.a y U22.b hechos (máquina 1, Joshua; P-116 y P-118). Solo queda el semáforo común con U23.**

- 15:10 · Agente 2026-12-12 14:30 · «Lo que le toca» arriba del expediente del portal: una entrada por obligación abierta (reporte mensual devuelto, vencido o por entregar; otros envíos devueltos) con fecha y botones «Llenar aquí» y «Adjuntar archivo», que abren el formulario con el tipo y el periodo ya elegidos. Si no hay nada, dice lo siguiente y desde cuándo. «Plazos» solo muestra los abiertos: con el contrato firmado se retiran los de recepción y firma, y el plazo general del reporte mensual lo sustituye el calendario (criterio mínimo; U23 define el general). Cada envío dice si está recibido y en revisión, devuelto o aceptado; las versiones anteriores y el historial de notificaciones y acuses van plegados. «Periodo que reporta» y «Fecha del hecho» solo aparecen para lo que los pide (`estaticos/js/portal_envio.js`), y el periodo solo ofrece meses iniciados y no aceptados, también al recibir el envío.
- 15:10 · Pruebas: `test_portal_u22.py` 5/5; relacionadas 111/111, con los recorridos de navegador de HU-4.1, CC, PS, PEG y sprint 3. `test_recorrido_hu_4_1.py` abre el historial plegado y comprueba la fecha según el tipo. Captura revisada con PEG (junio devuelto, julio y agosto pendientes).
- 15:40 · Batería completa en paralelo: 1058/1058 rápidas, 78/78 de navegador y migraciones correctas.
- Queda para U22.b: un solo formulario por obligación (hoy siguen «Mis envíos» y la captura del reporte por separado) y el semáforo común de PX-08 con U23.
- 17:20 · Agente 2026-12-12 16:20 · U22.b (base `4cf0dbe`, P-118). Un solo formulario por obligación: con calendario mensual (PEG), el reporte se llena o se adjunta en el formulario del calendario, que ya aceptaba el formato firmado sin resumen; «Adjuntar archivo» y «Corregir este envío» llevan ahí con el mes elegido. El formulario general ya no ofrece el reporte y queda como «Enviar otro documento» (acuse del depósito, evidencias). El servidor sigue aceptando el reporte por la vía general (pruebas y entregas anteriores). La guía de PEG (paso 14), sus datos y su PDF se regeneraron; el recorrido del sprint 3 entrega el reporte por el botón de «Lo que le toca».
- 17:20 · Pruebas: `test_portal_u22.py` 6/6 (nueva: adjuntar el formato basta sin resumen); relacionadas 102/102. Batería completa: 1118/1118 rápidas, 81/81 de navegador y migraciones correctas.
- Queda: el semáforo común de PX-08, que define U23 (máquina 3).

- 13-dic · Agente 2026-12-13 14:02 (máquina 1, Joshua) · El semáforo de U23 ya está en `6ac3760`. Probados `test_portal_u22.py` y `test_hu_8_5_plazos.py` junto con los pasos de PEG (U29, [ficha E](frente_E.md#u15)). La cuenta bancaria y el reporte se pueden atender al mismo tiempo. El envío considera los demás expedientes del periodo. Los pendientes de meses distintos se muestran por separado.

<a id="u46"></a>

## [U46 · PEG con y sin piloto](../REVISION_UI_Y_PROCESOS_11_DIC.md#u46)

**Cierre** · Requiere [U02](../REVISION_UI_Y_PROCESOS_11_DIC.md#u02), [U22](../REVISION_UI_Y_PROCESOS_11_DIC.md#u22), [U32](../REVISION_UI_Y_PROCESOS_11_DIC.md#u32), [U34](../REVISION_UI_Y_PROCESOS_11_DIC.md#u34) · RU-12 · RU-23 · RU-28 · RU-29 · RU-32 · PX-10

Preservar la guía piloto hasta la primera ministración (D-147). Con reloj controlado y piloto apagado, firmar en junio, devolver y corregir un reporte y enviarlo al CASPEG.

**Cruce con recepción.** En U46 probar un guardabosque ya registrado en el ejercicio, otro con nombre similar y una ratificación de año anterior. Distinguir a la persona designada, la cobeneficiaria y el órgano solicitante. Coordinar con R la [matriz de registro](../REVISION_UI_Y_PROCESOS_11_DIC.md#registro).

**Reservas que conviene revisar.** pruebas/e2e/test_guia_peg.py y prueba anual separada

**Cómo verificar.** La guía corta termina en el primer pago. El escenario anual sigue el mismo folio por cuatro ministraciones y cierre. Comparar versión, fecha y evaluación en cada relevo.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

- 14-dic · Agente 2026-12-14 04:40 (máquina 1, Joshua) · U46 sobre `64aed7d` y `513542e`, reserva `955d629`. Nuevo `pruebas/e2e/test_guia_peg_anual.py` con dos pruebas: el escenario anual sin piloto (`PILOTO_SIN_FECHAS=False`, `reloj.en`) y el cruce con la recepción. La guía piloto conserva su final en la ministración 1 y comparte el tramo hasta el comprobante (`hasta_el_comprobante`).
- Ajuste de la prueba: la evaluación y el envío al CASPEG van el día 12 del mes siguiente, porque el plazo de octubre se recorre al lunes 9 de noviembre y antes el botón está deshabilitado.
- Hecho (P-152, MO-133). Anual 1/1 en 313,65 s; cruce 1/1 en 33,86 s; 24/24 con las guías de CC, PS, RHF, PSAHEM, PEG y `test_recorrido_hu_1_1_pasos.py` en `-n 4`. Se comprueban los siete periodos (junio a diciembre) y su reparto por ministración, la devolución de junio con observaciones visibles en el portal y su segundo envío, la evaluación «cumple» y la validación del CASPEG por periodo, el soporte completo de cada ministración, las cuatro solicitudes pagadas con su fecha, el historial «Validada» y el cierre. Ratificación de un año anterior: cubierta por U49 (`test_recorrido_hu_1_1_continuidad.py`), no se repitió.
