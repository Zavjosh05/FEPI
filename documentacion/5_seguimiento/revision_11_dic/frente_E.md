# Frente E · Verificación y pagos

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md) · [Dependencias y decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02) · [Tablero único](../../../AGENTS.md#9-tablero) · [Guía de reanudación](../REVISION_UI_Y_PROCESOS_11_DIC.md#p04)

**Inicio autorizado en `mejoras-interfaz-procesos` (D-150, M-29).** Esta ficha registra avances técnicos. La reserva de archivos, los mensajes y la autorización de relevo se publican en la sección 9 de AGENTS.md. Una persona por ficha a la vez. Las revisiones originales son antecedentes.

**Ámbito.** Acta, soportes, ministraciones y cheque. **Máquina 1 · Próximo turno.** El aporte a U29 está en `f97a2df`. Tras U36, coordinar U32 y U34 con la máquina 3. Retomar [U45](#u45) cuando se integren U08, U19, U32 y U33.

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

<a id="u04"></a>

## [U04 · Conciliar el acta con el pago](../REVISION_UI_Y_PROCESOS_11_DIC.md#u04)

**P0** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · RU-22 · PX-07

Si un compromiso figura como incumplido y sigue sin resolver, conservar la nota, mostrar la discrepancia y evitar que se emita «Cumple» o se avale el pago por omisión. A1 define la consecuencia. No imponer sanciones.

**Reservas que conviene revisar.** ejecucion/{verificador_campo,verificacion}.py y pagos/solicitudes.py

**Cómo verificar.** HU-8.7, 4.2 y 5.1. Comparar lista, acta y soporte en CC, PS, RHF y PSAHEM, con y sin discrepancia. Mantener el ajuste proporcional válido. Aislar la instrucción del Comité.

- 16:41 · Agente 2026-12-11 16:31 · U04 · En curso en `mejoras-interfaz-procesos` desde `05b4b25`. RU-22. Reproducir con verificador asignado en CC, PS, RHF y PSA. Si hay discrepancia, conservar las observaciones y dejar la comprobación abierta para aclarar sin sancionar (A1).
- 16:43 · Agente 2026-12-11 16:31 · U04 · Antes del cambio, `pytest -p no:xdist pruebas/test_hu_8_7.py -k discrepancia` falló 4/4. Con un solo punto sin cumplir, los cuatro expedientes pasaron a verificada. Comprobar acta pendiente, aclaración y bloqueo de antecedentes contradictorios.
- 16:48 · Agente 2026-12-11 16:31 · U04 · Hecho el control técnico. 52/52 en `pytest -p no:xdist pruebas/test_hu_8_7.py pruebas/test_hu_4_2.py pruebas/test_hu_5_1.py` y luego 6/6 en HU-8.7 con `PDF_REAL=1` y comprobaciones adicionales. Los servicios preparan el expediente pagado. Se prueba el POST, la persistencia de evidencia y la fuente de pago independiente. A1 sigue abierta. Siguiente paso, revisión integrada.

<a id="u15"></a>

## [U15 · Retirar el oficio sugerido a PEG](../REVISION_UI_Y_PROCESOS_11_DIC.md#u15)

**P1** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · RU-32 · PX-02

La acción tras la firma conduce a una pestaña sin formulario. Consultar pide_oficio y los soportes reales. Indicar la cuenta, el reporte, la espera o la intervención del CASPEG según el puesto.

**Reservas que conviene revisar.** pagos/{registro,solicitudes}.py

**Cómo verificar.** HU-5.1. Probar contrato firmado con y sin comprobante. Abrir la acción sugerida y completar el control. Confirmar que el oficio se conserva donde sí corresponde.

- 11:18 (12-dic) · Agente 2026-12-12 04:15 · U15 · En curso en `mejoras-interfaz-procesos`, `e14b99d`. RU-32. Antes, la prueba nueva recibió «Emitir el oficio de solicitud de pago» en un PEG recién firmado, y «Solicitar la ministración 1» en la Dirección sin evaluación.
- 11:21 · Agente 2026-12-12 04:15 · U15 · Hecho. En PEG la Delegación ve la cuenta, luego el reporte con su plazo; la Dirección, evaluar, enviar al CASPEG o la espera; y la Secretaría Técnica, validar. Quien solo espera recibe un enlace de consulta que dice quién lo tiene. Se abrió cada pantalla sugerida y se comprobó el control de cuenta, entrega y envío. El oficio se conserva donde las reglas lo piden (CC y MFS en la prueba).
- 11:55 · Agente 2026-12-12 04:15 · U15 · Batería: 1020/1021 rápidas, 76/76 de navegador y migraciones correctas; volumen, en serie, 2/2. Tramo omitido: el contrato se prepara con los ayudantes de M3 y la validación del CASPEG con servicios; el recorrido por navegador queda para U46.

### U29 · Pagos y ejecución de la máquina 1

- 13-dic · Agente 2026-12-13 14:02 (máquina 1, Joshua) · Base `d0a3a02`, reserva `2afff14`. Comprobar las esperas y las acciones paralelas en PEG y el relevo de MFS y CC con `pytest -q pruebas/test_hu_8_5_pasos_pagos.py pruebas/test_hu_8_7.py::test_hu_8_7_mfs_no_llega_al_verificador_y_se_resuelve_en_la_direccion -n 3` en el contenedor `pruebas`. Pendientes adaptar los dos módulos y verificar U15, U16 y el cruce con U23.

- 14:07 · Sobre la base fallaron las cuatro comprobaciones. Faltaban el plazo, el responsable de la verificación y la coincidencia del envío de PEG con el piloto y los pendientes del grupo. Adaptados `pagos/registro.py`, `ejecucion/registro.py` y las pruebas HU-5.1 y HU-8.7. Siguiente comprobación en `pruebas` con `pytest -q pruebas/test_hu_8_5_pasos_pagos.py pruebas/test_hu_8_7.py pruebas/test_hu_5_1.py pruebas/test_hu_4_3.py pruebas/test_hu_4_3_piloto_sin_fechas.py pruebas/test_hu_8_5_pasos.py pruebas/test_hu_8_5_plazos.py pruebas/test_portal_u22.py -n 5`.

- 14:08 · 78/79 en 56.15 s, incluidos los cuatro casos que fallaban sobre la base. Un fallo al preparar el contrato de CC, firma anterior al envío en la misma hora. Repetir en serie `pytest -q pruebas/test_hu_5_1.py::test_hu_5_1_fuera_de_psahem_no_hay_hito_de_fiduciaria -p no:xdist` sin cambiar la validación.

- 14:09 · El caso de CC pasó en serie (1/1 en 7.60 s). Las acciones se comprobaron con el cliente de Django y los servicios de prueba. Los pendientes de otro expediente sí bloquean el envío conjunto de PEG. Antes del corte, solo el piloto adelanta los casos evaluados. En MFS la Dirección tiene el control de revisión y en CC le corresponde a la Delegación. Terminado el aporte de la máquina 1 a U29. Faltan el de recepción y el cruce de los seis programas. Batería al cerrar la tanda con U36.

<a id="u36"></a>

## [U36 · Explicar el saldo y cada ministración](../REVISION_UI_Y_PROCESOS_11_DIC.md#u36)

**P2** · Requiere [U04](../REVISION_UI_Y_PROCESOS_11_DIC.md#u04), [U15](../REVISION_UI_Y_PROCESOS_11_DIC.md#u15), [U29](../REVISION_UI_Y_PROCESOS_11_DIC.md#u29) · RU-22 · RU-32 · PX-02 · PX-03 · PX-07

Mostrar soportes pendientes y acción por ministración. En PS y RHF distinguir saldo del vale. En PSAHEM separar aceptación, remisión, emisión, envío y entrega del cheque.

**Reservas que conviene revisar.** Plantillas de pagos, verificación y contrato/planta.py

**Cómo verificar.** HU-3.4, 5.1 a 5.3. Verificar saldo tras entrega parcial y folio tras cada relevo. La solicitud enviada no puede verse pagada. Explicar la espera si falta instrucción del Comité.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

- 13-dic · Agente 2026-12-13 14:02 (máquina 1, Joshua) · U36 sobre `f97a2df`, reserva `a0b94d5`. Antes de implementar, probar salida parcial y reposición, instrucción ausente, pago con dos ministraciones y los estados de PSAHEM en `pruebas` con `pytest -q pruebas/test_hu_5_1_saldos.py -n 3`. Siguiente paso, separar importes y piezas, ajustar botones y probar los relevos en navegador.

- 14:14 · Las cinco pruebas nuevas fallaron sobre la base, que no tenía saldos ni etapa del cheque y permitía intentar un envío incompleto. Se añadieron el cálculo y las tarjetas en Pagos. El navegador comprueba el motivo antes de enviar y el cliente Django comprueba que tampoco se envía al omitir la interfaz. Ejecutar en `pruebas` con `pytest -q pruebas/test_hu_5_1_saldos.py pruebas/test_hu_5_1.py pruebas/test_hu_5_2.py pruebas/test_hu_5_3.py pruebas/test_hu_3_4.py pruebas/e2e/test_recorrido_hu_5_1.py pruebas/e2e/test_recorrido_sprint_2_completo.py pruebas/e2e/test_recorrido_hu_4_2.py -n 5`. Pendientes el resultado, manual y batería completa.

- 14:16 · 109/110 en 98.71 s. Pasaron los cinco casos de saldos, las pantallas y el recorrido de PSAHEM hasta la entrega. Un caso de HU-5.2 se detuvo al preparar datos, notificación anterior al envío. Repetir en serie `pytest -q pruebas/test_hu_5_2.py::test_hu_5_2_existe_la_fecha_de_remision_a_la_fiduciaria_en_psahem -p no:xdist` antes de revisar el reloj de las pruebas.

- 14:18 · 1/1 en 7.66 s al repetir HU-5.2 en serie. No se modificaron las validaciones de tiempo. Se agregó un caso de CC para verificar que el saldo restante use el importe ajustado a la superficie verificada. Verificación final desde `sistema` en WSL con `docker compose --profile pruebas run --rm -e CAPTURAS=0 -e PYTHONDONTWRITEBYTECODE=1 -e PYTEST_ADDOPTS="-p no:cacheprovider --output=/tmp/fepi-revision-playwright" pruebas`. Pendiente recoger rápidas, navegador y migraciones.

- Batería en `probosque-pruebas-run-b912887fa088`, sesión local 1950, salida de consola. En caso de corte, consultar `docker logs` mientras siga activo. Si faltan los resultados y ya se retiró, repetir el comando. Archivos nuevos `pagos/avance.py` y `pruebas/test_hu_5_1_saldos.py`. Los demás cambios están en las rutas de la reserva U36.

- 14:28 · Batería de la tanda, 1149/1149 rápidas en paralelo (522.12 s). Pasaron en esta misma corrida los dos casos de firma y notificación que habían fallado por separado durante la preparación. Una observación del reloj de WSL por 130 segundos no detectó retrocesos. La causa de esos fallos queda sin confirmar. Pendientes navegador y resultado de migraciones.

- 14:34 · U36 terminada (P-126, MO-104). Batería completa al primer intento, 1149/1149 rápidas, 82/82 en navegador y migraciones correctas desde cero. Navegador en 431.66 s. El cliente Django comprobó la salida parcial de PS y RHF, la reposición de RHF, el ajuste de CC, el envío sin instrucción rechazado por el servidor y el folio de PSAHEM hasta el cobro. En navegador, el recorrido de PSAHEM parte del contrato ya firmado, verifica el bloqueo sin instrucción, registra el acuerdo y continúa hasta la entrega del cheque. U45 conserva el recorrido completo desde recepción y el cierre. Ninguna modificación de modelos ni de las reglas de pago.

<a id="u45"></a>

## [U45 · PSAHEM hasta la entrega del cheque](../REVISION_UI_Y_PROCESOS_11_DIC.md#u45)

**Cierre** · Requiere [U04](../REVISION_UI_Y_PROCESOS_11_DIC.md#u04), [U08](../REVISION_UI_Y_PROCESOS_11_DIC.md#u08), [U14](../REVISION_UI_Y_PROCESOS_11_DIC.md#u14), [U19](../REVISION_UI_Y_PROCESOS_11_DIC.md#u19), [U32](../REVISION_UI_Y_PROCESOS_11_DIC.md#u32), [U33](../REVISION_UI_Y_PROCESOS_11_DIC.md#u33), [U36](../REVISION_UI_Y_PROCESOS_11_DIC.md#u36) · RU-01 · RU-03 · RU-22 · PX-03

Seguir un folio con instrucción del Comité, aceptación de Finanzas, remisión de Secretaría Técnica y emisión por la Fiduciaria. Probar por separado una instrucción ausente.

**Reservas que conviene revisar.** pruebas/e2e/test_guia_psa.py (nuevo)

**Cómo verificar.** Exigir soporte válido aun con instrucción. Verificar fechas, acuses y destino al emitir, enviar y entregar. Comprobar cierre y permisos cuando el expediente cambia de unidad.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

- 14-dic · Agente 2026-12-14 04:40 (máquina 1, Joshua) · U45 sobre `f2aca03`, reserva `955d629`. Nuevo `pruebas/e2e/test_guia_psa.py` con la guía de PSA (registro por pantalla). El tramo hasta la firma se separó de la guía de PS como `hasta_la_firma` (técnico por parámetro; acta con asistentes por escrito cuando el Comité no tiene integrantes configurados).
- Ajustes de la prueba, no del sistema: el ejercicio se rotula «Programa Año»; el envío y la entrega del cheque están en la sección de la ministración; el informe se titula «Informe Final de Actividades».
- Hecho (P-149, MO-129). 1/1 en 96,12 s con `pytest -q -p no:xdist pruebas/e2e/test_guia_psa.py` y 5/5 en 178,74 s con las guías de PS, RHF y PSAHEM en `-n 5` (servicio de pruebas, `CAPTURAS=0`). Se comprueban la instrucción ausente, la instrucción sin verificación en la ministración 2, la aceptación sin registrar pago, la remisión en plazo, emisión, envío y entrega con acuses y orden de fechas, que la Fiduciaria no entrega y otra Delegación no ve el folio, el plazo de cobro, ambos cheques y el cierre. Siguiente: U46.
