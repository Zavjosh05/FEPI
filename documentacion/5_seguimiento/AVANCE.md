# Avance de los prototipos

Tablero de trabajo. Dice qué está hecho, qué sigue y cómo retomar si el trabajo se interrumpe a la mitad.
El porqué de cada decisión está en [BITACORA.md](BITACORA.md).

## Siguiente paso

> **14-dic-2026.** [Plan](REVISION_UI_Y_PROCESOS_11_DIC.md) · [PDF](REVISION_UI_Y_PROCESOS_11_DIC.pdf) · [Tres máquinas](revision_11_dic/TRES_MAQUINAS.md).
> Rama `mejoras-interfaz-procesos` (D-150, M-28). Hay 48 de 51 tareas completas: U47 cerró la documentación ([cierre](revision_11_dic/CIERRE_U47.md)).
> U38 y U39 quedan aplazadas con su motivo (A7 y A8 sin respuesta); no cuentan como aprobadas.
> Siguiente. Máquina 1: U48, batería completa sobre un mismo commit de GitHub (`python herramientas/pruebas_afectadas.py --completa`), capturas del manual y resultados por programa.
> Al actualizar, `docker compose up --build`: hay una migración aditiva (`recepcion/0012`) y el arranque vuelve a cargar las reglas.
> A1 y A2 siguen pendientes de PROBOSQUE. U04 y U05 aplican los controles técnicos y mantienen los supuestos explícitos.
> Al cerrar cada corrección, [anotar qué cubre la prueba](REVISION_UI_Y_PROCESOS_11_DIC.md#cobertura).
> Consultar [dependencias y decisiones](REVISION_UI_Y_PROCESOS_11_DIC.md#p02) y las
> [ocho fichas por frente](REVISION_UI_Y_PROCESOS_11_DIC.md#p03). Reservar en [el tablero](../../AGENTS.md#9-tablero).

> **Regla general de ramas del 30-nov (W-29), con la excepción D-150 para el plan del 11-dic.** Las ramas `sprint-1` y `sprint-2` quedan congeladas con sus
> entregas. Las 26 historias están construidas y la documentación de los tres sprints está completa. La rama
> `integracion-procesos-3fn` (`D-57` a `D-61`) integra `cambios-en-procesos` limpiamente sobre `main` 3FN (`52628d7`,
> 65 → 68 tablas con 6 migraciones estrictamente aditivas), aplica las correcciones `W-01`–`W-04`, ejecuta las decisiones
> del 5-dic-2026 (`R-1` con aviso por correo y acuse al completar, `M-06`, `B-07`), implementa el **Cambio 1** (visita de
> campo `VisitaCampo` en HU-1.3) y el **Cambio 2** (revisión satelital preliminar `RevisionSatelital` en HU-4.2) y
> regenera `modelo_datos.md`/`.mmd`, `Diseno_capa_de_persistencia.pdf`, la propuesta, el manual y `datos_prueba_programas/`.
> Ya está unida: `main` e `integracion-procesos-3fn` apuntan al mismo commit en GitHub (`b2b9318`). El 6-dic-2026 se
> rehicieron las capturas de los tres sprints, las páginas de los PDF de dictamen y los resúmenes con el programa
> integrado (W-43). Pendiente: regrabar los videos de los sprints, alinear `prototipos` con `main` (autoriza
> Joshua) y revisar las pruebas intermitentes de P-44. El corte del recuadro del dictamen técnico quedó corregido (P-45).
> Cada programa de `datos_prueba_programas/` trae su guía de llenado en PDF y sus archivos en el orden de llenado (G-11).
> **8-dic-2026:** rama `mejoras-operacion` completa (Pasos 00 a 31, `W-46`, `W-47`, `D-108`), auditada y subida a `origin/mejoras-operacion`: 28/28 puntos en «Cumple», 12 hallazgos (`AU-01`–`AU-12`) resueltos, batería diurna **880 rápidas + 56 Playwright E2E + migraciones** 100 % en verde, 6 flujos completos por programa y documentación/persistencia/propuesta actualizadas ([AUDITORIA_MEJORAS_OPERACION.pdf](AUDITORIA_MEJORAS_OPERACION.pdf)). **Siguiente paso:** revisión de Joshua para autorizar la fusión de `mejoras-operacion` en `main` (y alineación de `prototipos`) y llevar la Parte D (`D-1`–`D-8`) de `PREGUNTAS_PENDIENTES_PROBOSQUE.pdf` al cliente.
> **8-dic-2026, tarde:** segunda auditoría, independiente, de `mejoras-operacion` (`W-49`): cuatro hallazgos más (`AU-13` a `AU-16`, `P-60` a `P-63`); se corrigieron las sugerencias de la CURP, se endurecieron los seis flujos por programa y se arregló el borde de error de la superficie. Batería final diurna **880 rápidas + 57 recorridos + migraciones (937/937)**. Siguen por decidir la fusión a `main`/`prototipos` y las preguntas de la Parte D a PROBOSQUE.
> **10-dic-2026:** Parte B de la revisión del 10-dic (`W-51`, `B-01` a `B-12`) hecha y subida a
> `origin/mejoras-operacion` (`311921e` a `88d10cd`; decisiones `D-131` a `D-145`, problemas `P-86` a `P-88`).
> Joshua confirmó o cambió los supuestos de B (`D-145`). La Parte A está hecha y las dos partes quedaron unidas
> (`W-52`); la batería completa sobre la unión pasó (975 + 65) y los datos de prueba están regenerados (`G-14`). Falta el resto del Cierre (`C-01` a `C-05`: quitar las rutas
> que quedaron sin uso, especificación, guías de llenado con un solo folio de principio a fin y sus recorridos
> automáticos, datos de prueba regenerados). Los renglones de la Parte B ya están en la bitácora y en este archivo.

## Cómo retomar un trabajo interrumpido

Para U01 a U48, seguir el [protocolo de reanudación](REVISION_UI_Y_PROCESOS_11_DIC.md#p04). La última entrada
de `revision_11_dic/frente_X.md` dice qué se hizo, qué pruebas siguen activas y cuál es el siguiente paso. Si no hubo
aviso de pausa, contrastar la entrada con el árbol de trabajo y el tablero. Un relevo necesita traspaso explícito.

1. `git status` y `git log --oneline -5` en la rama `main`: lo commiteado está verificado; lo que
   aparezca sin commitear es la tarea que quedó a medias.
2. Leer «Siguiente paso» y la tabla del sprint en curso: la tarea «En curso» es la que hay que terminar.
3. Identificar los cambios propios y comprobar si hay una ejecución activa antes de repetir las pruebas. Si algo
   falla, registrar el caso, la salida y el paso pendiente. Conservar el trabajo ajeno y el de autoría incierta
   según la sección 8 de `AGENTS.md`. Cada entrega es de una historia o menos.
4. Al cerrar un sprint se escribe su resumen en PDF (`python herramientas/generar_resumen.py N`, dentro de la imagen de
   Docker; el texto va en `sprint_N/resumen_contenido.html` y sus datos en `resumen_datos.json`).
5. Al terminar una tarea, en el mismo commit: marcarla aquí como «Hecho» con su commit, mover «Siguiente
   paso» y actualizar la bitácora si hubo una decisión.

Estados de una tarea: **Pendiente**, **En curso**, **Por verificar** (construida, falta revisarla y
commitearla), **Hecho**.

## Cómo correr las pruebas

Desde Windows, con Docker dentro de WSL:

```bash
wsl -e bash -lc "cd /mnt/c/Users/josh/Documents/GitHub/FEPI/sistema && docker compose --profile pruebas run --rm pruebas"
```

Ese comando corre todo en paralelo (unos 8 minutos con 688 pruebas: primero las rápidas con 10 procesos y luego los
recorridos de navegador con 4, mientras aparte se revisan las migraciones; W-40). Durante el trabajo se usan las formas
cortas, agregando al final:

| Para | Se agrega | Tarda |
| --- | --- | --- |
| Pruebas rápidas, sin navegador | `pytest -m "not navegador" -n 10 --maxschedchunk 2` | ~5 min |
| Con los PDF reales en todas (antes de cada entrega) | `-e PDF_REAL=1` antes de `pruebas` | ~18 min |
| En serie, para depurar | `-e PRUEBAS_N=0 -e PRUEBAS_N_NAVEGADOR=0` antes de `pruebas`, o `-n 0` | ~9 min |
| Una sola historia | `pytest pruebas/test_hu_2_3.py` | ~20 s |
| Guardar capturas | `-e CAPTURAS=1` antes de `pruebas` | — |

Si cambió el código, el sitio se levanta con `docker compose up --build`: sin `--build` corre la imagen
anterior. La Calculadora se prueba aparte, con el entorno de Python del repositorio:
`pytest calculadora/pruebas`.

## Sprint 1 · Recepción y dictamen (M1, M2; M7.1) — terminado, en revisión

| Tarea | Qué | Estado | Commit |
| --- | --- | --- | --- |
| HU-7.1 | Masa forestal por año: sitio por archivos y evolución anual | Hecho | `d8b71ff` |
| Base | Docker Compose, núcleo común, reglas de Capturando Carbono | Hecho | `6f6a11f` |
| HU-1.1 | Registro de la solicitud con acuse | Hecho | `6ee4927` |
| HU-1.2 | Revisión de requisitos y envío a la Dirección | Hecho | `2c92b2c` |
| HU-1.3 | Polígono del predio levantado en campo | Hecho | `15e7511` |
| HU-1.4 | Validación y aviso de faltantes | Hecho | `26bb9b7` |
| Base M2 | Estados nuevos, bandejas, sesiones del Comité | Hecho | `50269bf` |
| HU-2.1 | Dictamen técnico y listado preliminar | Hecho | `3417f37` |
| HU-2.2 | Dictamen jurídico y Listado de Incumplidas | Hecho | `160ae8b` |
| HU-2.3 | Sesión de aprobación con acta | Hecho | `40ac657` |
| HU-2.4 | Sesiones de seguimiento con acuerdos | Hecho | `a27e107` |
| Revisión | Diagrama del modelo de datos y prueba del recorrido completo | Hecho | `68dc445` |
| Revisión | Bitácora de decisiones y este tablero | Hecho | `9b4a013` |

Pruebas al cierre: 128 del sistema (121 antes de los ajustes; la última es el recorrido completo por la interfaz) y 15 de la Calculadora, todas en verde. Capturas en
`sprint_1/capturas/` (49).

### Ajustes tras la revisión del 14-nov

| Tarea | Qué (problema en la bitácora) | Estado | Commit |
| --- | --- | --- | --- |
| A-1 | Lista de verificación del dictamen técnico sin marcar por omisión (P-01) | Hecho | `045feb7` |
| A-2 | El acta no se registra antes de la fecha de la sesión (P-02) | Hecho | `045feb7` |
| A-3 | «Ajustado» solo en la fila que el Comité movió (P-04) | Hecho | `045feb7` |
| A-4 | Montos con separador de miles (P-05) | Hecho | `045feb7` |
| A-5 | Capturas solo cuando se piden (P-06) | Hecho | `045feb7` |
| A-6 | Pruebas rápidas separadas de las de navegador (P-07) | Hecho | `045feb7` |
| A-7 | Recorrido completo por la interfaz, con una sola solicitud y cambio de usuario en cada relevo (P-09) | Hecho | `450a5ac` |
| Resumen | Resumen en PDF del sprint 1 (`sprint_1/Resumen_sprint_1.pdf`) | Hecho | `0598b95` |


### Ajustes por las observaciones del profesor del 23-nov (D-31; en las ramas `sprint-1` y `sprint-2` es D-29)

| Tarea | Qué | Estado | Commit |
| --- | --- | --- | --- |
| O-1 | HU-1.4: observación de la Dirección en cada requisito faltante y en el aviso | Por verificar | sin commit |
| O-2 | HU-2.1 y HU-2.2: documento PDF de cada dictamen, adjunto al expediente | Por verificar | sin commit |
| O-3 | HU-2.2: revisión de la propiedad o legal posesión del predio | Por verificar | sin commit |
| O-4 | HU-2.4: «Reasignaciones e incidentes» (baja, reasignación en orden y sustitución) | Por verificar | sin commit |
| O-5 | Vistas de Candidatos y de Beneficiarios | Por verificar | sin commit |
| O-6 | Trazabilidad en la base de datos: criterio en las historias y pestaña «Trazabilidad» | Por verificar | sin commit |

Pruebas: 155 del sistema en verde (146 sin navegador y 9 recorridos por la interfaz). Capturas de los recorridos
regeneradas en `sprint_1/capturas/` (71) y de la interfaz en `interfaces/capturas/`.
En la rama `sprint-2` estas correcciones quedaron integradas con contrato y pagos (D-32, 24-nov), y en `prototipos` con
el sprint 3 (D-33 a D-36, 25-nov; tabla «Integración en prototipos»).

## Sprint 2 · Contrato y pagos (M3, M5; M7.2 y M7.3) — terminado el 16-nov

Orden de trabajo. Cada renglón es una tarea que se puede hacer, verificar y commitear por separado; las
que dicen «en paralelo» no tocan los mismos archivos.

| Tarea | Qué | Depende de | Estado | Commit |
| --- | --- | --- | --- | --- |
| S2-00 | Subir la rama `prototipos` con el sprint 1 al repositorio remoto | Indicación de Joshua | Hecho | 14-nov, 17 commits |
| S2-01a | Reglas de Plantaciones Sustentables desde las ROP (`reglas/PS.json`) | — (en paralelo) | Hecho | `c979a30` |
| S2-01b | Reglas de Restauración Hidrológico-Forestal (`reglas/RHF.json`) | — (en paralelo) | Hecho | `ef3e66d` |
| S2-01c | Reglas de PSAHEM (`reglas/PSA.json`) | — (en paralelo) | Hecho | `a8dad5c` |
| S2-02 | Base de M3 y M5: notificaciones en el núcleo, montos y ministraciones, evento que arranca cada plazo, estados nuevos | S2-01 | Hecho | `47cc5ee` a `2fa15a7` (7 commits) |
| S2-03 | HU-3.1 Publicación y notificaciones | S2-02 | Hecho | `4fbf940` |
| S2-04 | HU-3.2 Elaboración del contrato (modelo validado por Jurídico) | S2-02 | Hecho | `e9a1f2c` |
| S2-05 | HU-3.3 Firma del contrato | S2-04 | Hecho | `d877a63` |
| S2-06 | HU-3.4 Entrega de planta (PS y RHF) | S2-05 | Hecho | `d5698c8` |
| S2-07 | HU-5.1 Solicitud de pago | S2-05 | Hecho | `82d2ed8` |
| S2-08 | HU-5.2 Pago de la ministración | S2-07 | Hecho | `abc03e0` |
| S2-09 | HU-5.3 Entrega de cheques (PSAHEM) | S2-08 | Hecho | `1af1d0a` |
| S2-10 | HU-7.2 Histograma del balance entre dos años | — (en paralelo) | Hecho | `9254478` |
| S2-11 | HU-7.3 Pérdida por incendios: lo que falte contra sus criterios | S2-10 | Hecho | `5bfa706` |
| S2-12 | Investigación de los datos del INFyS para HU-7.5 | — (en paralelo) | Hecho | `5f899fb` |
| S2-13a | Cierre técnico: acortar la batería (P-20), menú por módulo (P-21), modelo de datos y README al día | S2-09 | Hecho | `88d9f93`, `f24d627`, `c94a5c9` |
| S2-13b | Tropiezos de interfaz del recorrido del sprint 2 (P-23 a P-31) | S2-14 | Hecho | `0871a66` |
| S2-13c | Pruebas en paralelo (W-17) | S2-13b | Hecho | `6753f8c` |
| S2-13 | Datos de prueba: generador con semilla y calendario simulado | S2-09 | Hecho | `f1addff`, `8e95e4c`, `d9bbf7d` |
| S2-14 | Recorrido completo del sprint 2 (servicios y navegador), batería completa y entrega | Todo lo anterior | Hecho | `62b5ae4` (servicios), `38e7e6a` (interfaz) |
| S2-15 | Resumen en PDF del sprint 2 (`sprint_2/Resumen_sprint_2.pdf`) | S2-14 | Hecho | `5849d57` |

Pruebas al cierre: 432 del sistema (corridas con todos los documentos PDF reales) y 43 de la Calculadora, todas en
verde. Sitio levantado con una base nueva y revisado en el navegador. Resumen: `sprint_2/Resumen_sprint_2.pdf`.

## Sprint 3 · Ejecución, seguimiento y cierre (M4, M6; M7.4 y M7.5) — iniciado el 16-nov

Joshua autorizó iniciarlo el 16-nov al cerrar el sprint 2. Cada renglón es una tarea que se hace, se verifica y se
registra por separado; las que dicen «en paralelo» no tocan los mismos archivos ni usan Docker.

| Tarea | Qué | Depende de | Estado | Commit |
| --- | --- | --- | --- | --- |
| S3-00 | Subir la rama `prototipos` con el sprint 2 al repositorio remoto | — | Hecho | 16-nov |
| S3-01a | Reglas de Manejo Forestal Sustentable desde las ROP (`reglas/MFS.json`) | — (en paralelo) | Hecho | `1a192d4` |
| S3-01b | Reglas de Guardabosques desde las ROP y su convocatoria (`reglas/PEG.json`) | — (en paralelo) | Hecho | `eb0c4dd` (con las pruebas ajustadas) |
| S3-02 | Base de M4 y M6: apps `ejecucion` y `seguimiento`, estados nuevos, cuentas del portal externo, plazos, y recepción a pagos funcionando con MFS y Guardabosques | S3-01 | Hecho | `5a67840` a `99fe534` (5 commits) |
| S3-03 | HU-4.1 Envío de comprobaciones, en el portal o en la Delegación | S3-02 | Hecho | `9b3149c` |
| S3-04 | HU-4.2 Verificación en campo y conexión con la segunda ministración | S3-03 | Hecho | `030688c` |
| S3-05 | HU-4.3 Evaluación de reportes de Guardabosques | S3-04 | Hecho | `133dc4a` (y `d856dc3`, límite de tiempo por prueba) |
| S3-06 | HU-6.1 Lista de espera y sustituciones | S3-05 | Hecho | `80c4b9d` |
| S3-07 | HU-6.2 Incumplimientos y reintegros | S3-06 | Hecho | `1e0c644` |
| S3-08 | HU-6.3 Cierre del ejercicio y padrón | S3-07 | Hecho | `f7e8687` |
| S3-09 | HU-7.4 Uso del suelo al que pasó el terreno perdido (Calculadora) | — (en paralelo) | Hecho | `545b692` |
| S3-10 | HU-7.5 Especies por municipio (Calculadora) | S3-09 | Hecho | `807186c` |
| S3-11 | Cierre técnico: recorrido de un programa completo, de la solicitud al padrón, por servicios (seis programas) y por la interfaz; tropiezos; textos de la interfaz sin la palabra «sprint»; modelo de datos y README | S3-08 | Hecho | `e68c3c2` a `b147b95` (5 commits) |
| S3-12 | Verificación final: batería con PDF reales, Calculadora, sitio con base nueva | S3-10, S3-11 | Hecho | batería con PDF reales 564 + 40 (1 omitida a propósito); Calculadora 77; base nueva y navegador |
| S3-13 | Resumen en PDF del sprint 3 (`sprint_3/Resumen_sprint_3.pdf`) | S3-12 | Hecho | 36 páginas, con diagramas y anexo de capturas |
| S3-14 | Entrega a Joshua para revisión (sin subir hasta que lo indique) | S3-13 | Hecho | entregado el 18-nov; sin subir |

## Integración en prototipos de las observaciones del profesor (25-nov-2026)

La rama `sprint-2` (cierre del sprint 2 + correcciones del sprint 1 por las observaciones del 23-nov + su adaptación a M3 y
M5) se unió a `prototipos`, que tiene el sprint 3. Decisiones en la bitácora (D-33 a D-36).

| Tarea | Qué | Estado | Commit |
| --- | --- | --- | --- |
| I-1 | Unir `sprint-2` a `prototipos` y resolver los conflictos (migración del núcleo renumerada; menú de siete grupos) | Hecho | `7bb499d` |
| I-2 | Conciliar HU-2.4 con HU-6.1 y HU-6.2: `MovimientoListado` como registro único de bajas, reasignaciones y recurso liberado | Hecho | `8712a39` |
| I-3 | Dictámenes como documento PDF también en el sprint 3 (sin el `acuse` de los dictámenes) | Hecho | `7bb499d` (el código del sprint 3 ya no lo usaba al unir; manual en `4451923`) |
| I-4 | Trazabilidad en M4 y M6 (historial, pestaña y una prueba por historia) | Hecho | `9f5fd39` |
| I-5 | Historias de M1 a M6 en `modelo.json` (redacción de las observaciones y criterio de trazabilidad) y en la propuesta | Hecho | `a0c0d78` |
| I-6 | Manual de usuario, README del sistema y modelo de datos | Hecho | `4451923` |
| I-7 | Batería completa (también con PDF reales) y Calculadora | Hecho | 614 rápidas + 40 de navegador; con PDF reales 613 + 40 (1 omitida a propósito); Calculadora 77 |

## Trabajo en main (desde el 30-nov-2026)

Desde la reorganización de carpetas todo se trabaja en `main` (W-29). Decisiones en la bitácora.

| Tarea | Qué | Estado | Commit |
| --- | --- | --- | --- |
| M-1 | Diseño completo de la capa de persistencia y base de datos programada desde el sprint 1 (D-39, D-40) | Hecho | `3560d92`, `f2ee79f` |
| M-2 | Inicio y fin de cada programa por ejercicio y ejercicios de años futuros (D-41) | Hecho | `2863f84` |
| M-3 | Reorganización de carpetas: `sistema`, `calculadora`, `docs`, `documentacion` y `herramientas` (W-29) | Hecho | `cf9bf76` |
| M-4 | Calculadora forestal enlazada desde la entrada y el pie de página del sistema (D-42, D-44) | Hecho | `bf0239a` |
| M-5 | Documentación del sprint 3 como la de los sprints 1 y 2: planeación, tareas por persona, datos y secuencia de prueba y video (D-43) | Hecho | este commit |
| M-6 | Revisión de inconsistencias: horas en UTC, panel de oficios, textos (P-41), generador de datos del sprint 1, estados de la bitácora y este tablero (D-44) | Hecho | este commit |
| M-7 | Correcciones al recorrer la secuencia del sprint 3: concluir con la segunda ministración pagada, sesiones anteriores a la propuesta o al informe, inscripción en el Listado tras el cierre, recurso liberado del ejercicio (D-45) | Hecho | este commit |
| M-8 | Rediseño visual «Bitácora Operativa» (Propuesta 4) en todo el sistema, portal y riel de seis etapas del expediente (D-46) | Hecho (verificado con la batería completa, W-38) | `b1f67f8` |
| M-9 | El inicio y el fin de cada programa se aplican: la ventanilla solo recibe solicitudes en el periodo y la entrada muestra el periodo de cada programa (D-47) | Hecho | `main` |
| M-10 | Modelo relacional interactivo de toda la base, en una sola página (W-37) | Hecho | `main` |
| M-12 | Interfaz ajustada a la propuesta 4 de la maqueta: barra, bandeja, expediente, portal y entrada (D-48) | Hecho | `main` |
| M-13 | Avisos de la bandeja plegables e interfaz revisada de 360 a 1920 px (D-49) | Hecho | `main` |
| M-11 | Documentación con la interfaz nueva: capturas de los tres sprints, manual, resúmenes y video del sprint 3 (W-38) | Hecho | `main` |
| M-14 | Consolidación y normalización 3FN de la base de datos: 78 → 65 tablas, bloques C1–C6 y N1, con su documentación (D-50) | Hecho | `0b4f7ae`, `4457cf6` (rama `nueva-bd`) |
| M-15 | Revisión e integración de la rama `nueva-bd` en `main` (W-39) | Hecho | `main` |
| M-16 | Batería de pruebas revisada y acortada: de ~12 min 20 s a ~7 min 40 s, con revisión aparte de las migraciones (W-40) | Hecho | `6bdd93b` |
| M-17 | Documentos de prueba con apariencia real y videos de los tres sprints regrabados en `main` mostrando los documentos que se suben y los que genera el sistema (W-41) | Hecho | `52628d7` |

## Rama `integracion-procesos-3fn` (integración de `cambios-en-procesos` sobre 3FN + decisiones del 5-dic-2026)

Cambios integrales de procesos, formularios dinámicos por programa, validación documental/cartográfica, firma electrónica e impresión de acuses (`D-52` a `D-56` y `D-51`, renumerados al integrar sobre `main` 3FN).

| Tarea | Qué | Estado | Commit |
| --- | --- | --- | --- |
| CP-1 | Fusión de registro y documentos obligatorios en ventanilla (HU-1.1 + HU-1.2), formularios dinámicos en JSON (`formularios_programas.json`), formatos oficiales (`FO-PB-501-A`, `FO-PB-501-B`, `FO-PB-502`, `PEG` con Tesorero obligatorio) y validación cruzada de datos (`D-52`) | Hecho | `07584c0` |
| CP-2 | Firma electrónica verificable en acuses, dictámenes y contratos; vista de impresión y verificación de acuses (`D-52`) | Hecho | `07584c0` |
| CP-3 | Contorno de municipio en mapas, validación estricta de polígonos, reglas de RFN por programa (sin RFN en CC/PS/PEG), selector de técnicos (`tecnicos.json`, `nucleo.Tecnico`) (`D-52`) | Hecho | `07584c0` |
| CP-4 | Batería de pruebas (`test_cambios_procesos.py` + 649 rápidas + 40 navegador) y carpeta `datos_prueba_programas/` para los 6 programas (`D-52`) | Hecho | `07584c0` |
| CP-5 | Correcciones integrales de la primera auditoría (`A-01` a `A-06`, `M-01` a `M-18`, `B-01` a `B-07`, `D-53`) y ocultamiento en interfaz de archivos/secciones no usados por cada programa | Hecho | `e2101b0` a `6271f86` |
| CP-6 | Pruebas por identificador de HU, datos de prueba por programa validados y documentación inicial (`D-53`) | Hecho | `1c2ff5d` |
| CP-7 | Correcciones de la segunda auditoría (`N-01` a `N-06` y `P-04`, `D-54`): puntajes PSAHEM, sello honesto, quórum, código en PDF, CURP prioritaria y límites PS en `reglas/PS.json` | Hecho | `a2faf75` a `115fd32` |
| CP-8 | Tercera auditoría (`T-01` y `T-03`, `D-55`): casilla explícita «Descarto la homonimia» con justificación por coincidencia y separación de rondas en `BITACORA.md` | Hecho | `7f4d729` |
| CP-9 | Cuarta auditoría (`R-1` y `R-6`, `D-56`): firma electrónica local real con e.firma X.509 RSA-SHA256 (`cryptography==44.0.2`), manual, guía y `datos_prueba_programas/` | Hecho | `cfa8dc5`, `61305f0` |
| CP-10 | Quinta auditoría (`V-01`, `V-02`, `V-03` y 6 capturas nuevas del Manual de Usuario, `D-51`): AC de confianza (`EFIRMA_AC_DIR`), `KeyUsage`, RFC/CURP en `Usuario` y cotejo de identidad del firmante | Hecho | `7903d35`, `42688a5` |
| CP-11 | Etapa 1: Integración limpia sobre `main` 3FN (`52628d7`, 65 → 66 tablas) con 4 migraciones aditivas, actualización desde respaldo y reversibilidad comprobadas (`D-57`) | Hecho | `5cd1492` |
| CP-12 | Etapa 2: Correcciones `W-01`–`W-04` y decisiones del 5-dic (`R-1` con aviso por correo y acuse al completar, `M-06`, `B-07`, `D-58`, `D-59`) | Hecho | `f07af78` |
| CP-13 | Etapa 3: Cambio 1 · Visita técnica de campo con técnico del catálogo (`VisitaCampo`, migración `recepcion 0005`, 67 tablas, `D-60`) | Hecho | `573808a` |
| CP-14 | Etapa 4: Cambio 2 · Revisión satelital preliminar con rásters locales GDAL (`RevisionSatelital`, migración `ejecucion 0008`, 68 tablas, `D-61`) | Hecho | `e17e5da` |
| CP-15 | Etapa 5: Historias (`modelo.json` y propuesta), documentación (`MANUAL_DE_USUARIO.md`, `GUIA_DE_INICIO.md`, `BITACORA.md`, `CAMBIOS_HU.md`, `sistema/README.md`), diseño de persistencia (`68` tablas, `Diseno_capa_de_persistencia.pdf`, `Modelo_relacional.html`), `datos_prueba_programas/` (`155/155`), 6 capturas y verificación completa BD.6 (717 rápidas + 41/41 Playwright E2E) | Hecho | `5a692ef` |
| CP-16 | Cierre séptima auditoría (`D-62`): `X-01` (`transaction.on_commit` para correo de aviso de faltantes), `X-02` (criterio R-1 en `HU-1.1` y propuesta regenerada), `X-03` (chequeo de seguridad `nucleo.W001`, guía producción y AC única en `ac_prueba/`), `X-04` (guía de puesta en marcha de visitas), `0-o` (actualización/reversibilidad de día sobre respaldo 3FN `52,485,29,14,521,4,45`) y `0-n` (corrida completa **de día**: **720/720** rápidas en paralelo sin fallas + **41/41** Playwright E2E) | Hecho | `27abf1c` |
| CP-17 | Cierre octava auditoría (`D-63`): `Y-01` (`EFIRMA_PERMITIR_AC_PRUEBA` silencia `nucleo.W001` en demo/pruebas y lo mantiene activo en producción con `CARGAR_DEMO=0`), `Y-02` (`transaction.on_commit(..., robust=True)` con manejo de error al guardar `Notificacion`) y verificación de `Y-03` (`test_nucleo_volumen.py` `2/2` aparte sin tocar código) | Hecho | este commit |
| CP-18 | Guía del flujo completo por programa (`FLUJO_PRUEBA.md` en cada carpeta de `datos_prueba_programas/`), terreno declarado, polígonos del técnico y minuta de la visita (`G-10`) | Hecho | `32e18ed` |
| CP-19 | Cierre de últimas correcciones de auditoría (`D-64`, `P-43`, `R-21`): `C-1`/`Z-02` mapa del registro con `htmx:afterSettle` + prueba Playwright `test_hu_1_1_el_mapa_del_registro_se_conserva_al_cambiar_de_programa`, `C-2`/`Z-01` `EFIRMA_PERMITIR_AC_PRUEBA=` vacía en `.env.ejemplo` verificada con `docker compose config`, y `C-3` supuesto `R-21` (cargos I.3 solo para núcleos agrarios) registrado como `Por decidir (cliente)` | Hecho (721/721 rápidas + 42/42 E2E) | `d87ae6a` |
| CP-20 | Informe de auditoría (revisiones 1 a 10 y revisión por módulo) y preguntas pendientes para PROBOSQUE versionados en la rama, no en `main` (`W-42`) | Hecho | este commit |
| CP-21 | Documentación visual con el programa integrado: imágenes de Docker reconstruidas y base local migrada, 223 capturas de los tres sprints, 6 páginas de los PDF de dictamen y los tres resúmenes regenerados; se retira la captura que ya no genera ninguna prueba (`W-43`, `P-44`, `P-45`) | Hecho (709/721 rápidas y 41/42 de navegador en paralelo; las fallidas pasan solas salvo las intermitentes de P-44) | este commit |
| CP-22 | El resultado y el sello del PDF de los dictámenes técnico y jurídico ya no se parten entre hojas, con su prueba por historia; páginas del dictamen técnico y `Resumen_sprint_1.pdf` rehechos (`P-45`) | Hecho (80 rápidas y 2 de navegador) | `c22f8db` |
| CP-23 | Guía de llenado en PDF por programa (`GUIA_DE_LLENADO_<programa>.pdf`) con el registro en el orden de la pantalla y archivos de `datos_prueba_programas/` en carpetas numeradas por paso; orden extraído del formulario real y guía comprobada registrando una solicitud por programa (`G-11`) | Hecho (6/6 programas registrados con acuse con los datos de su guía) | `e694562` |
| CP-24 | Nginx busca la dirección de `web` en cada petición: sin 502 después de `docker compose up --build` (`P-46`) | Hecho (3/3 en `test_nucleo_calculadora.py`; probado creando `web` de nuevo con otra dirección) | `913a120` |
| CP-25 | Registro de solicitudes conserva archivos adjuntos y datos ante errores de validación (envío AJAX con HTTP 422 JSON) y ante recargas HTMX de `/registrar/campos/`, más botón «×» para quitar un archivo puntual (`P-47`) | Hecho (21/21 en `test_hu_1_1.py` y `e2e/test_recorridos.py`) | `fa2fc7f` |
| CP-26 | Aviso inmediato si el archivo de un requisito (polígono del terreno y demás) no es del tipo solicitado (`D-65`) y nombre y RFC/CURP de quien debe firmar con e.firma en el registro, el contrato y el aviso de error (`D-66`) | Hecho (batería completa: rápidas y recorridos en verde, con las intermitentes de fecha repetidas solas) | `c4681cf` |
| CP-27 | Pestañas Dictámenes, Contrato, Pagos, Ejecución y Seguimiento del expediente bloqueadas hasta que la solicitud llega a su etapa del flujo (`D-67`) | Hecho (batería completa: recorridos 44/44; rápidas en verde salvo la intermitente P-44) | `5469ce3` |
| CP-28 | Ubicación: la carga nueva del terreno declarado es la vigente, «Registrar polígono» rechazado conserva el dibujo y avisa junto al formulario, el historial incluye el terreno declarado; avisos del sistema como notificaciones flotantes (`P-48`) | Hecho (batería completa: recorridos 45/45; rápidas 739/744 en paralelo y las 5 restantes en verde en serie) | `d32d946` |
| CP-29 | Formato de archivos validado en todo el sistema (extensión y contenido, en el servidor y al elegir el archivo) y datos y archivos conservados cuando un envío falla (`D-68`) | Hecho (batería completa: rápidas 772/774 y recorridos 44/46; lo que falló es intermitente de fecha o P-44, salvo un caso real ya corregido y repetido en verde) | `e71058a` |
| CP-30 | Un video por programa (CC, MFS, PS, RHF, PSA y PEG) con el trámite completo, la historia en pantalla y su responsable (`W-45`); seis tareas delegadas, una por programa | Hecho (6/6 videos grabados y revisados por cuadros; MP4 en `documentacion/videos_programas/<programa>/`, no versionados) | `9f3b72f`, `c96d462`, `814f0bb`, `409f24b`, `d9e13d4`, `fa20cff`, `2511773` |

## Rama `mejoras-operacion` (plan de 28 mejoras, desde el 8-dic-2026)

Plan completo en [PLAN_MEJORAS_OPERACION.md](PLAN_MEJORAS_OPERACION.md) (y su PDF): 31 pasos en 7 fases, cada uno con lo que ya
tiene el sistema, el fundamento en las ROP, los archivos, las pruebas y cuándo se da por terminado (`W-46`).

| Tarea | Qué | Estado | Commit |
| --- | --- | --- | --- |
| MO-00 | Plan de trabajo, insumos que faltan (I-1 a I-7) y decisiones por tomar (DEC-1 a DEC-9) | Hecho | este commit |
| MO-00b | Versión 2 del plan: decisiones del equipo aplicadas (`D-69` a `D-77`), Paso 27 reescrito como programación de sesiones, insumos cubiertos con formatos estándar | Hecho | este commit |
| MO-00c | Tarea de auditoría con el flujo de prueba nuevo por programa ([TAREA_AUDITORIA_MEJORAS.pdf](TAREA_AUDITORIA_MEJORAS.pdf), `W-47`) | Hecho | `03c3ffa` |
| MO-00d | Paso 00: preparación del tablero y Parte D de preguntas al cliente (`PREGUNTAS_PENDIENTES_PROBOSQUE.md`, `W-48`) | Hecho | `7aee20d` |
| MO-01 | Paso 01 (HU-8.4): Usuarios, departamentos, roles y permisos (CRUD) | Hecho | `15167a6` |
| MO-02 | Paso 02 (HU-8.3): Programas y convocatorias (CRUD escalable) | Hecho | `2aa1cf7` |
| MO-03 | Paso 03 (Punto 12): Un solo folio: el de solicitud | Hecho | `ad5ef13` |
| MO-04 | Paso 04 (Punto 6): Delegación que corresponde al municipio (cerrar lo que falta) | Hecho | `602f115` |
| MO-05 | Paso 05 (HU-8.1): Convocatorias vigentes, reglas y formatos antes de iniciar sesión | Hecho | `f80200f` |
| MO-06 | Paso 06 (HU-8.2): Histórico de programas, resultados y estadísticas (con dummy 2026) | Hecho | `9a93226` |
| MO-07 | Paso 07 (Punto 2): Datos y validaciones para seguimiento de años anteriores | Hecho | `5a8f600` |
| MO-08 | Paso 08 (Punto 5): Número interior opcional | Hecho | `eaff6ad` |
| MO-09 | Paso 09 (Punto 3): Varios grupos prioritarios a la vez | Hecho | `81e3070` |
| MO-10 | Paso 10 (Punto 11): Sugerencias a partir de la CURP | Hecho | `3a61a00` |
| MO-11 | Paso 11 (Punto 7): Superficie mínima por programa y concepto | Hecho | `2377f3f` |
| MO-12 | Paso 12 (Punto 4): Solo los documentos que hay que subir, con la estructura de los formatos A y B | Hecho | `21823a1` |
| MO-13 | Paso 13 (Punto 14): El polígono se sube en la sección de documentos | Hecho | `8c4c716` |
| MO-14 | Paso 14 (Punto 10): Visor de archivos | Hecho | `7c08491` |
| MO-15 | Paso 15 (Punto 9): Avisos flotantes que llevan al primer campo con error | Hecho | `d52f117` |
| MO-16 | Paso 16 (Punto 8): Revisión de todas las validaciones: nada truena | Hecho | `9781ef9` |
| MO-17 | Paso 17 (Punto 16): Flujo: registro → acuse → visita → constancia de visita | Hecho | `5f06915` |
| MO-18 | Paso 18 (HU-8.5): Asignación de expedientes y filtros | Hecho | `079d3e4` |
| MO-19 | Paso 19 (HU-8.6): Interfaz del técnico de campo (mapa, puntos, coordenadas, fotos) | Hecho | `8b65ac7` |
| MO-20 | Paso 20 (HU-8.7): Interfaz del verificador de cumplimiento | Hecho | `50ef0cc` |
| MO-21 | Paso 21 (HU-8.8): Expediente digital, documentos generados y formatos con encabezado | Hecho | `bef8885` |
| MO-22 | Paso 22 (Punto 23): Comentar solo lo que no se aprueba | Hecho | `9875bf6` |
| MO-23 | Paso 23 (HU-8.9): No modificar un paso anterior sin autorización del superior | Hecho | `0ced0e5` |
| MO-24 | Paso 24 (Punto 21): Dictamen técnico dinámico según el perfil del expediente | Hecho | `c151ade` |
| MO-25 | Paso 25 (Puntos 22, 26): Criterios de priorización: informativos, con puntaje o fuera | Hecho | `5dfdbd2` |
| MO-26 | Paso 26 (Punto 25): Por qué es o no factible en el dictamen | Hecho | `d6ce675` |
| MO-27 | Paso 27 (HU-8.10): Cola ponderada que asigna cada expediente a una sesión del Comité, con tiempo límite | Hecho | `1cff13d` |
| MO-28 | Paso 28 (HU-8.11): Reportes periódicos de la persona beneficiaria y su monitoreo | Hecho | `b98e837` |
| MO-29 | Paso 29 (Punto 20): Notificar solo cuando algo está mal | Hecho | `afa2e09` |
| MO-30 | Paso 30 (Punto 15): Quitar los pasos que quedaron redundantes | Hecho | `7091490` |
| MO-31 | Paso 31: Auditoría, batería completa, flujo de prueba por programa, documentación, commit y subida (`W-47`, `D-108`) | Hecho | `c7c7fc2`–`2c2a253` y commit de cierre |
| MO-32 | Segunda auditoría, independiente: CURP (`AU-13`), flujos por programa endurecidos (`AU-14`), borde de superficie (`AU-15`) y prueba intermitente vigilada (`AU-16`); batería final 937/937 (`W-49`, `P-60` a `P-63`) | Hecho | commit de la segunda auditoría |
| MO-33 | Guías de llenado de los seis programas actualizadas con la segunda auditoría (`G-12`) | Hecho | commit de las guías |
| MO-34 | Flujo de prueba del CRUD de programas y convocatorias (HU-8.3): guía en PDF, recorrido automático y correcciones `AU-17` a `AU-19` (`G-13`, `P-64` a `P-66`) | Hecho | commit del flujo del CRUD |
| MO-35 | Plan de tareas T-01 a T-06 de ajustes de la interfaz pública (`W-50`, `TAREAS_AJUSTES_INTERFAZ_PUBLICA.pdf`) | Hecho | `3fb4cc1` |
| MO-36 | Ajustes interfaz pública `W-50` · T-01: el logo de PROBOSQUE lleva a `/entrar/` sin sesión y a `/` con sesión (`D-110`) | Hecho | `a30d9c0` |
| MO-37 | Ajustes interfaz pública `W-50` · T-02: quitar etiqueta «Reglas de Operación» de la barra en `/entrar/` (`D-111`) | Hecho | `8a8e2e3` |
| MO-38 | Ajustes interfaz pública `W-50` · T-03: filtro instantáneo y animado de documentos en la ficha de convocatoria (`D-112`) | Hecho | `e651582` |
| MO-39 | Ajustes interfaz pública `W-50` · T-04: Solicitud Única A y B en PDF informativo desde la ficha (`D-113`) | Hecho | `eeff5f7` |
| MO-40 | Ajustes interfaz pública `W-50` · T-05: criterios de priorización desde reglas en la ficha de convocatoria (`D-114`) | Hecho | `9d7dccc` |
| MO-41 | Ajustes interfaz pública `W-50` · T-06: encabezados centrados, barra de proporción legible y formato de moneda en `/historico/` (`D-115`) | Hecho | `03f9851` |
| MO-42 | Cierre `W-50`: manual de usuario (sección 10), capturas públicas (`07_` y `08_`), batería completa (**949/949** tras repetir en serie las 14 afectadas por carga/orden) y migraciones limpias | Hecho | `5806ead`, `27b8c1e` |
| MO-43 | Plan de tareas de la revisión del 10-dic (`W-51`, `TAREAS_REVISION_10_DIC.pdf`): 33 anotaciones en Paso 0, Parte A (`A-01`–`A-13`), Parte B (`B-01`–`B-12`) y Cierre (`C-01`–`C-05`), con fallas `P-68`–`P-75`; falta confirmar `S-1`–`S-12` | Propuesto | este commit |
| MO-44 | Revisión 10-dic · Parte B (`W-51`): `B-01`–`B-02` polígono de la persona y corrección con motivo en `/campo/` (`D-131`, `D-132`) | Hecho | `311921e` |
| MO-45 | Revisión 10-dic · Parte B: `B-03`–`B-04` «Ubicación» de consulta y visita cerrada con mapa y archivos (`D-133`, `D-134`, `P-86`) | Hecho | `0514cf9` |
| MO-46 | Revisión 10-dic · Parte B: `B-05` cola de asignación para técnicos, verificadores, Dirección y Jurídica (`D-135`, `D-136`) | Hecho | `ecef1f0` |
| MO-47 | Revisión 10-dic · Parte B: `B-06`–`B-08` confirmaciones de campo, criterios automáticos con la base y dictamen sin hectáreas en PEG (`D-137` a `D-139`) | Hecho | `bd7d667` |
| MO-48 | Revisión 10-dic · Parte B: `B-09` revisión de la propiedad por programa dentro de la tabla legal (`D-140`) | Hecho | `4c68c66` |
| MO-49 | Revisión 10-dic · Parte B: `B-10` Comité con asistentes en lista, quórum calculado, votación fija y sesión inmediata de demostración (`D-141`, `D-142`) | Hecho | `90da25e` |
| MO-50 | Revisión 10-dic · Parte B: `B-11` botón «Expediente digital» y `B-12` tildes y avisos (`D-143`, `D-144`) | Hecho | `2a576f5`, `88d10cd` |
| MO-51 | Revisión 10-dic · Parte B: persistencia regenerada, decisiones de Joshua (`D-145`: cola sin tope, solo el técnico levanta el predio, criterios de campo manuales) y pruebas de bandeja deterministas (`P-88`) | Hecho | `906053a`, `3ef2937`, `25eccbb` |
| MO-52 | Revisión 10-dic: batería completa sobre la unión de A y B (975 rápidas + 65 navegador) y datos de prueba regenerados con el formulario de la Parte A, 6/6 en `MODO=validar` (`G-14`) | Hecho | commit de los datos |
| MO-53 | Revisión 10-dic: guía de CC con un solo folio del registro al cierre, tablas por pantalla y recorrido automático que la sigue (`G-15`, `C-03`/`C-04`); siguen PEG, CRUD y PS | Hecho (CC) | `test_guia_cc.py` 1/1, `MODO=validar` 6/6 |
| MO-54 | Revisión 10-dic: modo piloto sin fechas para los reportes mensuales de PEG (`D-146`) | Hecho | `test_hu_4_3_piloto_sin_fechas.py` + HU-4.1 y HU-4.3: 38/38 |
| MO-55 | Revisión 10-dic: guía de PEG con un solo folio hasta la ministración 1 en modo piloto (`G-16`); siguen CRUD y PS (`SEGUIMIENTO_GUIAS_C03.md`) | Hecho (hasta M1) | `test_guia_peg.py` + `test_recorrido_hu_4_3.py` 2/2; HU-4.1 y HU-4.3 38/38 |
| MO-56 | Revisión 10-dic: guía de PS con un solo folio del registro al cierre (`G-17`) y guía del CRUD revisada (`G-18`); la de PEG termina en la ministración 1 (`D-147`); por decidir el terreno declarado de PS (`P-89`) | Hecho | `test_guia_ps.py` 1/1, `test_guia_cc.py` 1/1, `MODO=validar` 6/6 |
| MO-57 | Revisión 10-dic (2): registro de PEG, paso 5 ordenado y cobeneficiaria oculta sin su casilla (`D-148`); «Ya obra en PROBOSQUE» explicado (`D-149`); guías regeneradas (`G-19`); falla intermitente del acta en las pruebas corregida (`P-90`) | Hecho | `test_recorrido_hu_1_1_dependientes.py`, `test_hu_1_1_*`, `test_cambios_procesos.py`, guía de PEG 3/3, `test_recorrido_hu_2_3.py` |
| MO-58 | Revisión 10-dic (3): guía de llenado de CC para persona moral con representante legal (`G-20`) | Hecho | `revisar_formulario_registro.py` `MODO=validar` (siete guías con acuse); PDF revisado página por página |
| MO-59 | Revisión 10-dic (4): script para registrar solicitudes de CC, PS y PEG del día en otra máquina (`G-21`) | Hecho | `SIMULAR=1` con el servicio de pruebas y con la imagen del sitio: 9 de 9 registradas con acuse y deshechas |
| MO-60 | Revisión 10-dic (5): las solicitudes del script quedan Dictaminadas, listas para la sesión del Comité (`G-22`) | Hecho | `SIMULAR=1` con las dos imágenes (8 de 8) y la cola de «Programación de sesiones» revisada |
| MO-61 | Plan único del 11-dic con ambas revisiones, 48 tareas, decisiones pendientes, ocho fichas de relevo y PDF (W-54) | Hecho el plan. Implementación pendiente | 32 hallazgos y 12 propuestas con tarea, dependencias sin ciclos y 20 páginas revisadas |
| MO-62 | Revisión del plan a partir de las notas posteriores (W-55). Lote temprano, criterios de prueba, reparto entre cuatro personas y relevo breve | Hecho el ajuste documental. Sin implementación | 48 tareas con los mismos identificadores, ocho fichas sincronizadas y 22 páginas revisadas |
| MO-63 | Base de trabajo del plan del 11-dic: rama `mejoras-interfaz-procesos` desde `9eb30cc` (`D-150`) | Hecho | Rama creada y publicada en `origin` |
| MO-64 | U01 · Inicio autorizado por Joshua sobre `359bd8c` de `mejoras-interfaz-procesos` (D-150, M-29). Fichas activas y referencia interna en el frente K (W-56) | Hecho | Sin diferencias en `sistema/` frente al corte `8c1eb9d`. A1 a A8 siguen abiertas |
| MO-65 | HU-8.5 · U03. La bandeja, el reparto y los avisos usan la asignación de la unidad y etapa que corresponde. Se conserva el responsable en devoluciones. Los estados sin etapa no se convierten en recepción (P-91) | Hecho | Se reprodujeron RU-30 y la confusión de dictámenes. Pasaron 44/44 pruebas de asignación, colas y HU-2.1 |
| MO-66 | HU-8.7 · U04. Un compromiso no cumplido deja acta y evidencia pendientes de aclaración, sin marcar cumplimiento ni autorizar la fuente de pago. Se exige revisar la lista y documentar la aclaración. Sin sanciones ni rectificaciones automáticas (A1) (P-92) | Hecho | RU-22 en CC, PS, RHF y PSAHEM. Pasaron 52/52 pruebas y 6/6 con PDF real. Conservado el ajuste proporcional válido |
| MO-67 | HU-3.2 · U02. PS, PEG y CC esperan el mensaje de éxito antes de cambiar a Jurídica. Comprueban el número correlativo, el texto y el estado de la versión en el mismo modelo (P-93) | Hecho | RU-21. Pasaron 18/18 recorridos, tres rondas en serie y tres en paralelo, sin reintentos |
| MO-68 | HU-1.1 · U06. Tras un aviso de ventanilla se emite un acuse único al completar a tiempo, aun con visita programada o realizada. Se bloquea el envío sin acuse válido (P-94) | Hecho | RU-24. Tres fallos iniciales en las cuatro secuencias de CC. Pasaron las 93 pruebas de recepción, visita y cambios de procesos |
| MO-69 | HU-4.3 · U05. El calendario D-105 rige el acuse y las vistas de entrega, monitoreo, avisos y evaluación PEG. La ausencia se determina después del último día hábil configurado. En piloto, los devueltos sin corregir y los ausentes quedan fuera del envío anticipado (P-95) | Hecho | RU-23. Pasaron 65/65 pruebas y 2/2 recorridos de navegador. Junio abierto el 1, 2 y 7 de julio y vencido el 8. Segundo corte configurable probado. Sin rectificar registros previos (A2) |
| MO-70 | HU-4.1 · U12. Los reportes PEG se aceptan desde el mes de firma tanto en el portal como en ventanilla, calendario y evaluación. El piloto permite adelantar meses contratados, sin admitir periodos anteriores (P-96) | Hecho | RU-28. Se reprodujo en los dos modos. Pasaron 10/10 pruebas de meses, duplicados y devoluciones |
| MO-71 | HU-8.5 y HU-8.7 · Conservar los controles de relevo entre unidades y de aclaración de observaciones en la interfaz y el PDF como recorridos de navegador (W-57) | Hecho | 2/2 en Chromium. Las pruebas comprueban los dos responsables y que el texto del PDF pendiente no respalde el pago |
| MO-72 | U12 · Ampliar la prueba de firma en agosto para separar catálogo, contrato y meses disponibles (P-96) | Hecho | La diferencia 5 frente a 12 se reprodujo en serie. Pasaron el caso aislado y 67/67 pruebas relacionadas, sin modificar la aplicación |
| MO-73 | Cierre de la primera tanda del plan del 11-dic en `mejoras-interfaz-procesos`. U01 a U06 y U12 verificadas, 7 de 48. [Evidencia y relevo](revision_11_dic/frente_K.md#integracion) (W-58) | Hecho | 991/992 rápidas con límite temporal de 900 s. Tras corregir una aserción de HU-4.3, 1/1 y 67/67 relacionadas. 70/70 de navegador, migraciones desde cero y 79/79 de la Calculadora. Sin subir |
| MO-74 | Plan de la revisión de campos opcionales (W-59, RU-33): U25 se divide en U25.a y U25.b, decisión A9 y [CAMPOS_OPCIONALES.md](revision_11_dic/CAMPOS_OPCIONALES.md) | Hecho el plan. Sin implementación | Conteo inicial: 17 campos base y 46 por programa en el registro, 7 «datos adicionales del sistema»; uso revisado en código |
| MO-75 | HU-1.2 · U09. Los documentos generados por el sistema ya no bloquean el envío ni la validación. Las filas heredadas se revisan sin archivo y una migración reversible regulariza las que siguen sin revisar (P-97) | Hecho | RU-02. Batería completa en `probosque_u09_bateria`: 993/995 rápidas (las 2 restantes, P-33 y volumen, por caída del proceso de pruebas) y 69/70 de navegador (el recorrido de HU-1.2 esperaba «1 entregados»; con los tres generados ya entregados son 4, se ajustó la aserción). Migraciones correctas desde cero. En serie: P-33 y el recorrido 2/2; volumen 2/2 con límite de 900 s (283 s, cerca del límite ordinario de 300 s, dato para U17). |
| MO-76 | HU-1.3 · U10. El ZIP de MFS-REQ-17 es base declarada y la primera visita se asigna o se publica sin motivo. Solo corregir un levantamiento verificado lo exige (P-98) | Hecho | RU-26. Batería completa: 995/997 rápidas, 70/70 de navegador y migraciones correctas desde cero. Las 2 restantes (P-33 y volumen) cayeron con el proceso de pruebas; repetidas en serie con límite de 900 s, 3/3 con las dos de volumen. La de consultas tardó 336 s, más que el límite ordinario de 300 s (dato para U17). |
| MO-77 | HU-8.11 · U13. Cada versión de un reporte tiene su acuse; el de la primera entrega se conserva (P-99) | Hecho | RU-29. 7/7 en HU-8.11 y 80/80 relacionadas. Batería completa al cerrar la tanda. |
| MO-78 | M7 · U40. Cabecera UTF-8 en la Calculadora (P-100) | Hecho | RU-20. 4/4 y respuesta real de Nginx con el contenido idéntico. |
| MO-79 | HU-8.4 · U14.a. Acciones ofrecidas según el permiso vigente (P-101). Falta U14.b | Hecho .a | RU-04. Seis cuentas, pantalla y denegación directa. |
| MO-80 | HU-8.4 · U28.a. Menú de pagos y vales según el puesto y el programa (P-102). Falta U28.b | Hecho .a | RU-15. Seis cuentas y barra a 1366 px. |
| MO-81 | HU-2.3 · U26.a. Fecha y recurso según el tipo de sesión (P-103). Falta U26.b | Hecho .a | RU-13. Formulario, servidor y recorrido de navegador. |
| MO-82 | HU-3.2 y 3.3 · U27. Nombre propuesto de quien firma y campos del modelo identificados (P-104) | Hecho | RU-18. Pruebas de 3.2 y 3.3 completas y recorrido de navegador. |
| MO-83 | HU-1.1 · U25.a. Registro adaptado al perfil (P-105). Falta U25.b | Hecho .a | RU-08 a RU-11. Batería completa de la tanda: 1016/1017 rápidas, 74/74 de navegador y migraciones correctas; volumen, en serie, 2/2. |
| MO-84 | HU-1.3 y 8.6 · U19.a. Visitas abiertas y cerradas, correcciones y botón según el modo (P-106). Falta U19.b | Hecho .a | RU-16 y RU-19. Batería completa de la tanda: 1016/1017 rápidas, 74/74 de navegador y migraciones correctas; volumen, en serie, 2/2. |
| MO-85 | HU-5.1 · U15. Siguiente paso de PEG según lo pendiente y el puesto (P-107) | Hecho | RU-32. Batería: 1020/1021 rápidas, 76/76 de navegador y migraciones correctas; volumen, en serie, 2/2. |
| MO-86 | HU-8.7 · U16. MFS deja de llegar al verificador de campo (P-108) | Hecho | RU-32. Batería: 1020/1021 rápidas, 76/76 de navegador y migraciones correctas; volumen, en serie, 2/2. |
| MO-87 | HU-1.1 · U18. Captura local ligada a la cuenta y borrada al salir (P-109) | Hecho | PX-04. Batería: 1020/1021 rápidas, 76/76 de navegador y migraciones correctas; volumen, en serie, 2/2. |
| MO-88 | W-60 · [Reparto para tres máquinas](revision_11_dic/TRES_MAQUINAS.md) y ampliación del [plan](REVISION_UI_Y_PROCESOS_11_DIC.md#alta) | Hecho el plan | 51 tareas, ocho fichas y PDF. 23 pruebas existentes en verde. La repetición de las seis guías y dos comprobaciones de CC confirman P-110 y P-111. |
| MO-89 | HU-1.1 · U49 · Prevenir envíos y registros dobles (P-110, P-113) | Hecho | Máquina 2. Un solo folio por envío en los seis programas y un alta activa por Guardabosque y ejercicio en PEG. A10 queda para excepciones. |
| MO-90 | HU-1.1 · U50 y U51 · Recuperar antecedentes y admitir folio externo por falta de historial (P-111) | Hecho U50 (P-114) y U51.a (P-115) | Máquina 2. Buscar, confirmar y precargar; folio externo «Por verificar» sin beneficios de refrendo. U51.b, el cotejo, espera A11. |
| MO-91 | W-61 · Ajuste de [TRES_MAQUINAS.md](revision_11_dic/TRES_MAQUINAS.md): cada máquina hace y sube sus commits; sin parches ni integrador único | Hecho el plan | Reservas subidas al tablero, filas propias en AVANCE y BITACORA, ruta crítica de la máquina 2 y columna de persona por asignar. Sin cambios en la aplicación. |
| MO-92 | Calidad · U17. Las caídas en paralelo eran la prueba de volumen pasando del límite de 300 s; el JSON de formularios se leía del disco miles de veces; las fechas de las pruebas usaban el día UTC (P-112) | Hecho | RU-21. Volumen 195 → 100 s y P-33 186 → 59 s solas. Batería: 1023/1023 rápidas, 76/76 de navegador y migraciones correctas, todo en paralelo (8 min 04 s y 6 min 40 s). |
| MO-93 | HU-4.1 y HU-8.11 · U22.a. El portal dice lo que le toca a la persona: una entrada por obligación con fecha, «Llenar aquí» y «Adjuntar archivo», corrección del mismo periodo, solo plazos abiertos, estado de cada envío e historial plegado (P-116). Falta U22.b | Hecho .a | RU-12, PX-10. `test_portal_u22.py` 5/5. Batería: 1058/1058 rápidas, 78/78 de navegador y migraciones correctas. |
| MO-94 | HU-1.1 · U25.b · Campos opcionales del registro (D-151) | Hecho | Máquina 2. Dos campos retirados y seis condicionales que aparecen y se exigen solo donde aplican. De 1 a 4 controles menos por formulario. Siete campos esperan A9. Con U25.a, U25 queda completa salvo esa decisión. |
| MO-95 | Calidad · M-39. Las pruebas de firma de los recorridos del sprint 2 y de HU-3.3 esperan la recarga tras el envío rechazado (P-117) | Hecho | Máquina 1. Tres vueltas en paralelo, 6/6 cada una. |
| MO-96 | HU-4.1 y HU-8.11 · U22.b. Un solo formulario por obligación en el portal: el reporte mensual se llena o se adjunta en su calendario y el formulario general queda para los demás documentos; guía de PEG regenerada (P-118) | Hecho .b | Máquina 1. `test_portal_u22.py` 6/6. Batería: 1118/1118 rápidas, 81/81 de navegador y migraciones correctas. U22 queda completa salvo el semáforo común de U23. |
| MO-97 | HU-8.4 · U14.b. Ningún enlace ofrecido lleva a «No existe el expediente»: el folio que la cuenta no puede abrir se muestra con quién lo atiende y cada Dirección ve solo las sesiones de sus programas (P-119) | Hecho | Máquina 3 (Joshua). RU-03. Rastreador por cuenta. Batería: 1120/1120 rápidas, 81/81 de navegador y migraciones correctas. U14 completa. |
| MO-98 | HU-8.5 y HU-8.11 · U23 · Plazos de bandeja, expediente y portal separados por vencimiento (P-120) | Hecho | Máquina 3. 64/64 específicas y después 24/24 con cierre de expediente y recorrido PEG en navegador. Batería completa al cerrar la tanda. |
| MO-99 | HU-1.1 · M-38 · Aviso de folio anterior por verificar (P-121) | Hecho | Máquina 3. 20/20 de folio externo y aviso, incluidas capturas de CC y PEG y solicitud sin antecedente. |
| MO-100 | HU-8.5 · U20 · Tomar desde móvil o escritorio y volver a la misma lista (P-122) | Hecho | Máquina 3. 49/49 de bandeja, plazos, estilo, permisos y navegador. Cinco anchos, toque, teclado y recuperación de la segunda página. Batería al cierre de la tanda. |
| MO-101 | HU-8.5 · U29.a · Acciones y esperas por puesto en el encabezado (P-123) | Hecho | Máquina 3. 52/52 específicas y de cruce, 82/82 de navegador y migraciones correctas. La batería rápida dio 1138/1139 por volumen en U20. Faltan los adaptadores de U15, U16 y U19 para cerrar U29. |
| MO-102 | HU-8.5 · U20 · Evitar escrituras al paginar la bandeja sin filtros (P-124) | Hecho | Máquina 3. La tanda había dado 46 consultas para un límite de 45. Tras el ajuste, 25/25 en 145.81 s, incluidas las dos de volumen con el mismo límite, paginación, permisos y los recorridos de bandeja. Se repitió el grupo afectado. |
| MO-103 | HU-8.5 · U29 de la máquina 1, con U15, U16 y el cruce U22 y U23 (P-125) | Hecho | Máquina 1. 78/79 de primera y 1/1 en serie (reloj de firma al preparar CC). Quedan el aporte de recepción y el cruce de los seis programas. |
| MO-104 | HU-5.1 · U36 · Saldos, soportes y estado de cada ministración hasta el cobro de PSAHEM (P-126) | Hecho | Máquina 1. Batería completa al primer intento, 1149/1149 rápidas, 82/82 en navegador y migraciones correctas desde cero. |
| MO-105 | HU-1.1 · A10 · Ratificación de PEG solo con el escrito, antecedentes con apoyo recibido y control de otra solicitud del mismo año (P-127) | Hecho | Máquina 2. 71/71 de duplicados y continuidad. Batería de la tanda al cierre. |
| MO-106 | HU-1.1 y HU-8.1 · U08 · Expediente completo para instituciones, organizaciones y dependencias en CC y PSAHEM (P-128) | Hecho | Máquina 2. 10/10 nuevas, incluidos los 92 cruces y el registro de los cuatro perfiles. Batería de la tanda al cierre. |
| MO-107 | HU-1.3 · U07 · Programar la visita sin terreno previo en PS y RHF y subirlo después desde «Ubicación» (P-129) | Hecho | Máquina 2. 30 casos nuevos: tres entradas en nueve programas y modalidades, recuperación del folio y permisos. Batería de la tanda al cierre. |
| MO-108 | HU-1.4 · U11 · Responder y resolver cada observación de la Dirección con documento nuevo o aclaración (P-130) | Hecho | Máquina 2. 7/7 nuevas. Migración aditiva `recepcion/0012`. Modelo de datos y persistencia regenerados (79 tablas). |
| MO-109 | HU-1.1 · U25.b, A9 · Prestador y asesor externo solo cuando participan; sin folio de plantación en CC (D-153) | Hecho | Máquina 2. `test_hu_1_1_campos_opcionales.py` completa. Cierra U25. |
| MO-110 | HU-1.1 · U51.b · Cotejo del folio anterior externo en la Dirección antes de validar (P-131) | Hecho | Máquina 2. 9 casos nuevos: los cuatro resultados, permisos, enlace al digitalizar, PEG y trazabilidad. Sin cambio de modelo. |
| MO-111 | HU-1.3 y HU-8.5 · U19.b y U29 en recepción · Estado real de la visita y tareas a la vez por puesto (P-132) | Hecho | Máquina 2. 5/5 nuevas y las de pasos de la máquina 3 en verde. |
| MO-112 | HU-1.1 · U24 · Un solo envío señala todos los errores en su campo (P-133) | Hecho | Máquina 2. 5/5 nuevas y 298/298 del registro. |
| MO-122 | HU-2.1 y HU-2.2 · Dictámenes por pantalla en los seis programas (P-143) | Hecho | Seis recorridos en Chromium. La sesión de Comité y la preparación de la verificación en este grupo siguen siendo auxiliares de prueba. |
| MO-121 | HU-1.1 · Instrucciones y glosario del trámite (U34) (P-142) | Hecho | Las siete guías se registraron con su acuse en la validación de formularios. Falta la revisión con usuarios de lector de pantalla. |
| MO-120 | HU-8.5 · Tareas, resumen, comprobante y regreso al listado (U29 a U32 y U37) (P-141) | Hecho | 48 pruebas de bandeja, roles, recepción y Comité. Casos de filtros, siguiente folio, cambio de usuario, acuse y visita en curso. |
| MO-119 | HU-2.1 · Separar elegibilidad y prioridad (U35) (P-140) | Hecho | Pantalla y recorrido de dictamen en Chromium, incluidos No cumple y No aplica. |
| MO-118 | HU-8.4 · Menú por puesto (U28.b) (P-139) | Hecho | Comité, Jurídica, Dirección, Delegación, Finanzas y Administración en pruebas por puesto. |
| MO-117 | HU-2.3 · Filtros de sesiones y actas pendientes (U26.b) (P-138) | Hecho | Filtro combinado por programa, tipo y estado, sin modificar la sesión. |
| MO-116 | HU-1.4 · Validación guiada (U21) (P-137) | Hecho | Recorrido de aviso, notificación y validación en Chromium. |
| MO-115 | HU-1.3 · Liberar las capas antes de retirar archivos temporales (P-136) | Hecho | Lectura de GeoJSON, KML y ZIP verificada en Windows junto con la liberación de las fuentes. |
| MO-114 | HU-2.3 · Una plaza por núcleo agrario en PEG (A10, M-50) (P-135) | Hecho | Dos casos de selección, ajuste, acta y espera y las pruebas de Comité en verde. |
| MO-113 | HU-1.1 · U33 · Registro en cinco pasos, piloto con vista completa opcional (P-134, G-23) | Hecho | Máquina 2. 11/11 recorridos de navegador: las siete guías, volver sin perder archivos, error en su paso, aviso o acuse y cambio de perfil. |
| MO-123 | HU-3.4 · U44 · RHF con y sin vale hasta el cierre por pantalla (P-144) | Hecho | Máquina 3. 3/3 en Chromium con PS en 126,70 s. Batería completa al cierre de la tanda. |
| MO-124 | HU-8.5 · Cruce de U29 a U31 tras la firma en los seis programas (P-145) | Hecho | Máquina 3. 7/8 fallaron antes. Después 25/25 de cruce y 12/12 incluyendo volumen y móvil. Tanda con U44, 1256/1257 rápidas, 96/96 de navegador y migraciones correctas. Fallo de texto en U34 reproducido en serie. |
| MO-125 | HU-1.1 · U34 · El botón de registro distingue el aviso de faltantes del acuse de recepción (P-146) | Hecho | Máquina 3. 42/42 del grupo afectado. Tanda final con U44 y el cruce de los seis programas, 1257/1257 rápidas y 96/96 en Chromium. Migraciones correctas desde cero. |
| MO-126 | HU-1.1 y HU-8.1 · La ventanilla respeta el cierre de la convocatoria y PEG sigue abierto (P-147) | Hecho | Máquina 2. 14/14 nuevas. El recorrido del CRUD se ajustó: una convocatoria archivada ya no recibe. |
| MO-127 | Escenario corto para probar el Comité y lo que sigue, y orden para avanzar las demás solicitudes (G-24) | Hecho | Máquina 2. 5/5 nuevas. Cargado en base limpia y avance completo simulado en el sitio. |
| MO-128 | HU-1.3 y HU-4.2 · U43 · PS sin el polígono inicial hasta el cierre, con aclaración del acta antes de la ministración 2 (P-148) | Hecho | Máquina 1. 1/1 en 79,75 s y 4/4 de las guías de PS y RHF en 134,02 s. Se conserva el caso con polígono inicial. |
| MO-129 | HU-5.2 y HU-5.3 · U45 · PSAHEM por pantalla hasta la entrega de los dos cheques y el cierre (P-149) | Hecho | Máquina 1. 1/1 en 96,12 s y 5/5 de las guías de PS, RHF y PSAHEM en 178,74 s. |
| MO-130 | Scripts de prueba y `GUIA_DE_LOS_SCRIPTS` separados por programa: base sin solicitudes precargadas (`DEMO_ESCENARIO=por_programa`), `escenario_prueba` con `cargar/estado --programa` e `inyectar_registros.py` en los seis programas (G-26) | Hecho | Máquina 2. `test_nucleo_escenario.py` 6/6, `inyectar_registros.py` `SIMULAR=1` 18/18 en los seis programas y PDF regenerado. |
| MO-131 | HU-4.2 · U42 · MFS de la ventanilla al cierre en ETF y FSC; la Dirección revisa el entregable sin datos de visita (P-150) | Hecho | Máquina 2. 1277/1277 rápidas de primera; de navegador, los recorridos que tocan el cambio (10/10) y, aparte, los cinco de CC. La batería completa de navegador queda para U48. |
| MO-132 | HU-1.1, 1.2, 1.4 y 8.7 · U41 · CC del faltante al cierre, persona moral e institucionales (P-151) | Hecho | Máquina 2. 5/5 en Chromium. |
| MO-133 | HU-4.3 y HU-1.1 · U46 · PEG anual sin piloto hasta el cierre y cruce con recepción (P-152) | Hecho | Máquina 1. Anual 1/1 en 313,65 s; 24/24 de las guías de CC, PS, RHF, PSAHEM, PEG y el registro por pantalla en 1 080,81 s con `-n 4`, mientras corría otra batería. |
| MO-134 | [Revisión de pruebas y plan por impacto](REVISION_PRUEBAS_Y_SELECCION.md) (P-153) | Hecho | Máquina 3. Pasaron 1 277 rápidas, 106 de la tanda de navegador, 79 de la Calculadora y migraciones desde cero. Se confirmaron 116 cruces tras la actualización de MFS, 5 con PDF real y 6 controles que detectaron defectos simulados. W-65 queda propuesto para automatizar la selección. |
| MO-135 | HU-1.1 · Acuse de recepción (cumplimiento documental) separado del documento de solicitud del programa (todos los datos del formulario y checklist de documentos) (D-154) | Hecho | Máquina 2. 14/14 pruebas relevantes en verde (`test_hu_1_1_acuse_y_solicitud.py`, `test_hu_1_4_generados_y_visor.py` y acuses de `test_hu_1_1.py`). |
| MO-136 | HU-2.3 y HU-8.8 · Acuse PDF individual de resolución del Comité por expediente y nombres explícitos `NOMBREDOC-NUMSOLICITUD` en expediente, descargas y ZIP (D-155) | Hecho | Máquina 2. 29/29 pruebas relevantes en verde (`test_hu_1_1_acuse_y_solicitud.py` 6/6, `test_hu_8_8.py` 4/4 y `test_hu_2_3.py` 19/19). |
| MO-137 | W-65 · Selector de pruebas por impacto (`herramientas/pruebas_afectadas.py`) e instrucciones para agentes | Hecho | Validación completa en copia aislada sobre `f46a26f`: selector 22/22, migraciones, 1 283/1 283 rápidas en 12 min 5 s, 106/106 de navegador en 16 min y 79/79 de la Calculadora en 1 min 24 s. |
| MO-138 | U47 · Cierre documental del plan del 11-dic y revisión de las variaciones de las guías (W-66, G-27) | Hecho | Máquina 1. `MODO=validar` 7/7, `SIMULAR=1` 6/6 y 42/42 pruebas que leen los datos de prueba en 563,80 s. U38 y U39 aplazadas con motivo. Sigue U48. |
| MO-140 | HU-1.1 y HU-1.2 · Mejoras al registro ME-01 a ME-04 (`W-67`, `P-155` a `P-158`): refrendo obligatorio en pasos y resumen, ocultar mapa en PEG conservando Delegación, diferenciar 8.1.2 h de cobeneficiaria 8.1.6 h en PEG y estatus documental inicial vacío con aviso al marcar «Entregado» sin archivo (registro y pestaña «Requisitos») | Hecho | Máquina 2 (commit local, sin subir por M-63). 35/35 pruebas rápidas y 23/23 recorridos de navegador en verde (`test_hu_1_1_mejoras_registro.py`, `test_recorrido_hu_1_1_mejoras_registro.py` y pruebas afectadas). ME-05 sigue pendiente de D-156 y decisión de Joshua. |
| MO-141 | HU-3.1 y HU-1.4 · D-157 · Correo al registrar una notificación, sin decir «enviado» cuando no salió, y recorrido de la guía de los scripts en los seis programas (P-165 a P-168) | Hecho | Máquina 2. Rápidas 1292/1296 de primera: una falla propia corregida y tres por el reloj de WSL, que pasan solas. Después, los grupos afectados: 95/95 y 93/94 (la otra, también el reloj). En un sitio aparte y base limpia: CC, MFS, PS, RHF y PSAHEM hasta el cierre y PEG hasta el primer pago, por pantalla y con los scripts, y tres correos recibidos en un buzón de prueba. No se repitió la batería de navegador. |
| MO-142 | HU-8.4 y HU-8.5 · W-68 · Bandeja por programa | Hecho | Máquina 1. Pestañas por programa más «Todos», riel de etapas, conteo por etapa que filtra, «Qué sigue» y orden por etapa con separadores (P-160 a P-164). Pruebas: 3 nuevas y 102 de bandeja, estilos, plazos, cola, portal y recorridos de navegador (incluye el flujo completo de PEG). |
| MO-143 | HU-5.1 y HU-8.5 · Modalidades sin ministraciones (Plantaciones Navideñas de PS, ROP PS 7.2) no piden ni emiten oficio de solicitud de pago en expediente, pestaña «Pagos» ni bandeja (P-168) | Hecho | Máquina 2 (subido). `test_hu_5_1.py` y `test_hu_8_5_tras_firma.py` 41/41 en verde (incluido control de 1 consulta SQL en `tras_firma` y recorrido móvil). |
| MO-144 | HU-4.1 · Cuenta del portal para ejidos y sociedades (D-158) y fechas límite abiertas en la base de prueba (G-28) | Hecho | Máquina 2. `test_portal.py` 17/17 y la prueba de fechas 1/1. Por pedido de Omar no se corrió más. |
| MO-145 | W-69 · [Plan de pruebas manuales de PS y PEG para cuatro agentes](PLAN_PRUEBAS_PS_PEG.pdf) | Hecho | Entrega documental de ocho páginas. Quedan por ejecutar los recorridos, la revisión de plazos y los 14 casos de acceso en cada programa. |
| MO-146 | W-69 · Parte 2 (Agente 2 · Plantaciones Sustentables): recorrido completo en 8 etapas, devolución/subsanación, vale por vencer y vencido sin reposición, secuencias de fechas inválidas, Navideñas, ajuste proporcional/cierre e [informe de evidencias](INFORME_PRUEBAS_PS_W69.md) (`P-175` a `P-174`) | Hecho | Máquina 2 (Omar). Pruebas mínimas y necesarias en `fepi_impacto_2`: 13/13 nuevas rápidas (`test_ps_plan_w69.py`), 150/150 regresión rápida (1 repetida por reloj WSL), 3/3 E2E Chromium (`test_recorrido_ps_w69.py` 2/2 y `test_recorrido_hu_3_4.py` 1/1) y 0 migraciones pendientes. Batería completa para integración conjunta. |
| MO-150 | Scripts de prueba por etapa con doble clic, adaptables a cambios hechos a mano y en paralelo por programa (G-30) | Hecho | Máquina 2. `test_nucleo_escenario.py` y un recorrido completo de los seis programas en una base aparte, con cambios a mano a medio camino |
| MO-151 | W-69 Parte 3 · [Guardabosques (PEG)](pruebas_ps_peg/AGENTE_3_PEG.md): faltantes sin plazo, mes enviado al CASPEG cerrado, selección por núcleo, cuatro ministraciones, baja y sustitución (P-180, P-181, D-159) | Hecho | Máquina 1. Borradores de la máquina 2 verificados y corregidos; 22 pruebas en verde y 1 pendiente de decisión |
| MO-147 | HU-4.1 · W-69, parte 4 · [Acuse y acceso al portal en PS y PEG](pruebas_ps_peg/AGENTE_4_PS_PEG.md) (P-170) | Hecho | Agente 4. Sobre `402dd9b`, verificación final acotada por indicación de Joshua. Pasaron 12 pruebas de aplicación y 2 de navegador. C14 documenta la falta de restablecimiento de contraseña. |
| MO-148 | HU-5.1 · [Número de cuenta del comprobante](../../sistema/README.md#número-de-cuenta-del-comprobante) (P-171) | Hecho | Agente 4. Lectura previa local, captura editable y consulta en Pagos. 4 pruebas de aplicación y 2 de navegador en Windows con PostGIS. Tras ajustar el reconocimiento de cuentas parcialmente ocultas, 5/5 específicas. Reconstruir la imagen por la dependencia pypdf. |
| MO-149 | HU-5.1 · [Comprobantes de cuenta de las guías](../../sistema/README.md#número-de-cuenta-del-comprobante) (G-31) | Hecho | Agente 4. Seis estados de cuenta ficticios con número de cuenta y CLABE por separado. Lectura correcta de 6/6 PDF y recorrido en Chromium con el archivo de la guía de PS, 1/1. |
| MO-152 | W-70 · [Plan en dos partes](PLAN_REGISTRO_Y_CIERRE_14_DIC.pdf) y [fuente](PLAN_REGISTRO_Y_CIERRE_14_DIC.md) | Hecho | Máquina 3, base `c2bc50f`. Diagnóstico con el selector por rutas de HU-8.2, HU-6.3, solicitud, bandeja y CURP, 36/36 rápidas y 4/4 en Chromium. Seis páginas cotejadas. Pendientes de implementación A1 a A3 y B1 a B3. B0 va por separado en P-177. |
| MO-153 | HU-8.5 · [Asignación en la bandeja](../../sistema/nucleo/templates/nucleo/_asignacion_bandeja.html) (P-177, B0 de W-70) | Hecho | Máquina 3. Dos regresiones fallaron sobre la versión previa. Primera corrección 18/19, luego 1/2 al aislar el reparto automático bloqueado por la validación manual. Tras separar formularios, 19/19. Con PEG integrado en `10a82fc`, selector por rutas de HU-8.5, cola, avisos y etapas 1 a 4 de PEG, 28/28 rápidas y 5/5 de navegador. La primera tanda final no se certificó por cambios en la copia compartida. Al repetir con `--reanudar`, 33/33 aprobadas y comprobación independiente de los archivos del sistema. Verificados 390 y 1366 px, historial, permisos y contadores. Pruebas acotadas a estas rutas. La batería completa de la vista común queda para integración. |
| MO-154 | Cinco casos por programa desde el registro que los `.bat` suben de etapa a la vez, y guías de llenado con esos casos (G-32): PS y PEG | Hecho | Máquina 2 (Omar). `test_nucleo_escenario_inicio.py` 4/4 (PS llega a «Ejercicio cerrado» y PEG a «Ministración pagada», etapa por etapa), `test_nucleo_escenario.py` 11/11 (una repetida sola por el reloj de WSL), generador, documentos de prueba y escenario 48/48, recorridos de navegador de las guías y flujos completos de PS y PEG 7/7 y selector 23/23 (el mapa ya clasifica `casos_inicio` y `casos_guia.py`). Sin migraciones. Siguen MFS y RHF, luego PSA y CC |
| MO-155 | W-70 · Contratos al formalizar, llenado por CURP, una solicitud por formato y lista de espera fuera de Dictamen (P-182) | Hecho | Máquina 1 retoma lo que dejó la máquina 3. 18/18 de registro con PDF reales y 67/68 de espera y bandeja (la falla es previa, de W-69 parte 2). B2 y B3 pendientes |
| MO-156 | Cinco casos desde el registro de CC y PSA (G-33) | Hecho | 12/12 en los seis programas. Guías de CC y PSA regeneradas. Selección afectada 399/399 (registro, espera, bandeja, expediente digital, HU-6.1, cinco casos y recorridos de CURP y bandeja) |
| MO-157 | W-70 B2 y B3 · Cifras del cierre por personas e historial y vista de análisis con corte, tasas y CSV (P-183) | Hecho | 2/2 nuevas y 93/93 relacionadas. Definiciones por validar con PROBOSQUE |
| MO-159 | Batería completa y pruebas de fechas adaptadas a W-69 parte 2 (P-184; el commit `3911d33` dice MO-158, que ya era de G-34) | Hecho | 1,486 + 34 corregidas (79/79 en sus archivos), 1 xfail declarado |
| MO-158 | G-34 · Contrato y [doce reportes de PEG](../../datos_prueba_programas/PEG/02_reporte_mensual_por_el_portal/) | Hecho | Máquina 3. Verificados contenido, mes, clave, archivos distintos y correspondencia con el índice y la guía en los 12 casos. Contrato en las páginas 3, 4 y 16. |
| MO-160 | Deshacer sesiones de demostración, autorización posterior de la publicación y PEG sin polígono en el dictamen técnico (D-160 a D-162) | Hecho | Nuevas 10/10 (+1 omitida en el contenedor, la guía se probó aparte); selección relacionada 419 + 91 tras el ajuste, sin fallas; migraciones al día |
| MO-161 | PEG · Verificar los dos dictámenes previos al Comité (R-23) | Hecho | Cotejo de las páginas 131 y 138 del PDF compilado con las reglas de PEG. Se conserva el flujo. |
| MO-162 | HU-7.2 · Comparar y descargar cambios de arbolado, tipo de bosque, uso de suelo e incendios (C-19) | Hecho | 7/7 pruebas específicas. Sitio y archivo único regenerados sin modificar las corridas existentes. |
| MO-163 | HU-7.2 · Comparación visual de las series históricas con corte móvil y enlace a la tabla y al CSV (C-20) | Hecho | 9/9 pruebas específicas. Se verificaron también las cuatro capas en el servidor local. |
| MO-164 | HU-3.2 · Datos de celebración, derechos, obligaciones y firmas por parte en los seis programas y el convenio de PSAHEM (D-163) | Hecho | 34/34 pruebas específicas. Se verificaron siete PDF reales. Los instrumentos enviados conservan su versión. |
| MO-165 | Plan del 15-dic, parte 1: archivos, carpetas, formatos y secciones filtrados por programa (D-164; pendiente P-185) | Hecho | Máquina 2, en copia aislada (la parte 2 trabajaba en la misma carpeta). Nuevas 19/19 en `test_archivos_por_programa.py` en tres corridas. Selector (`--base 0158026`, batería completa por la plantilla común): migraciones limpias; 1,394 rápidas pasan y 33 fallan; 118 de 122 de navegador pasan. De las fallas, 2 eran de la prueba nueva: firmaba con la hora real y ahora usa reloj fijo. Las otras son del orden de fechas («no puede ser anterior a…»). Repetidas sobre la base sin estos cambios, fallan igual y cambian de una corrida a otra. Sobre `5d47e47` (parte 2), 144 de 145 de las afectadas pasan; la que falla es de la misma clase. |
| MO-173 | HU-7.2 · Un solo selector de años para cifras, tablas y comparador del mapa (C-24) | Hecho | 94/94 pruebas de la Calculadora. Revisado en el servidor local. |
| MO-174 | Calculadora · Observaciones 27 a 33 del 14-dic: no bosque por clase, superficie oficial, histórico con máscara común y ruido anual, aclaraciones (C-22) | Hecho | 103/103 pruebas de la Calculadora. Revisado en el servidor local. |
| MO-175 | Plan del 15-dic · Agente 3: portal del Guardabosques con 12 meses y vigencia de fechas en pruebas (P-190, P-191, D-168) | Hecho | Máquina 1. 14/14 nuevas; selector por rutas: migraciones correctas, 1 422 rápidas, 1 omitida y 1 `xfail` (D-159); 122/122 de navegador |
| MO-176 | Plan del 15-dic · Agente 4, primera entrega: escenario, `.bat`, 12 acuses de depósito y guías (G-35) | Hecho | Máquina 1. Misma tanda que MO-175 (incluye `test_nucleo_escenario*.py`). Fase 2 pendiente de los Agentes 1 y 2 ([ficha](RELEVO_PLAN_15_DIC.md)) |
| MO-166 | HU-2.3 · Presupuesto, selección y filtro de factibles (P-187) | Hecho | 28/28 pruebas. Con $26,000 se rechazan dos apoyos de $25,550 y se conserva el remanente de $450. |
| MO-167 | HU-4.1 · Calendario y acuses de Guardabosques (D-165) | Hecho | 4/4 pruebas dirigidas de periodos, importes, validación previa y cierre. |
| MO-168 | HU-7.2 · Balance de áreas sin arbolado y referencia estatal (C-21) | Hecho | 7/7 pruebas de cobertura, mapa, uso de suelo y exportación. |
| MO-169 | HU-5.1 · Integración de reglas, solicitudes, acuses y cierre de PEG (D-166) | Hecho | 13/13 pruebas dirigidas. Ejercicio anual de prueba con 12 reportes, 4 pagos y 4 recepciones verificadas por $25,550 en total. |
| MO-170 | [La ultima revision de Fernanyahu](La%20ultima%20revision%20de%20Fernanyahu.pdf) · Diagnóstico y reparto para cuatro computadoras (W-71) | Hecho | 8 páginas revisadas visualmente, 16 tareas y enlaces a la evidencia del corte. Sin cambios de aplicación. |
| MO-171 | W-71, C1 · Portal del Guardabosque: depósitos por ministración, confirmar y descargar el acuse, corregir una recepción observada y permisos (D-167) | Hecho | Máquina 2, base `cccdcf8`, en copia aislada mientras C2 trabajaba en la misma carpeta. Nuevas 6/6 rápidas y 1/1 de navegador (confirmar, descargar, corregir y verificar); repetidas sobre `3120d76` (C2). Selector: 285/295 rápidas; las 9 fallas, repetidas en serie, dan lo mismo en la base. Son de orden de fechas y `test_sprint_3…peg` (aviso `recepcion_pago_pendiente`, D-166/C2). Navegador: 23/39; las 16 fallas son iguales en la base (P-188). Sin migraciones. |
| MO-172 | W-71 · Integración de C1 y C2 sobre `3120d76` y `8a89726`: «Pagada» en la tarjeta de pago (P-188) y acuse de depósitos en el recorrido de PEG (P-189) | Hecho | Selector `--base cccdcf8`, sin trabajo ajeno en la carpeta. Rápidas: 588 a 591 de 607 por corrida; repetidas en serie, las que siguen fallan solo por el orden de fechas y cambian de una corrida a otra. Excepción: `test_nucleo_escenario` con PEG (C3.2). Navegador: 44/48 (antes 23/39) y 4/5 en serie; la restante es de fechas. `test_sprint_3_recorrido_completo.py` 8/8. Sin migraciones. |
| MO-177 | W-71, Computadora 03 · Calendario y scripts de prueba (C3.1 a C3.4: D-169, G-36) e integración de C1 y C2 en la máquina 1 (W-73, P-192) | Hecho | Máquina 1, sobre `95be8af` con los cambios sin commit. Nuevas: 21/21 de `test_nucleo_calendario_c3.py` y 3 de escenario (C3.2, C3.3, C3.4), con todas las de escenario, reloj y cierre de convocatoria. Batería completa en Docker: migraciones correctas; 1 485 rápidas pasan, 1 omitida (sin `herramientas` en el contenedor), 1 `xfail` (D-159) y 1 falla; 122/123 de navegador. Las dos fallas no son de C3: `test_nucleo_volumen` (46 consultas en `/bandeja/` de `dir_drff` contra 45; ya fallaba antes de C3, no crece con las solicitudes) y `test_recorrido_hu_2_3` (tras «Ajustar» no aparece «Constancia» en la lista de beneficiarias; viene de `9531826`, HU-2.3). Las dos quedan para su responsable |
| MO-178 | W-71 C4.3 · Modelo de datos y persistencia (W-75) | Hecho | Comparación de nombres de columna por tabla con information_schema en una base migrada desde cero. 79 de 79 sin diferencias. Diseño PDF de 91 páginas y diagrama relacional regenerados. |
| MO-179 | W-71 C4.1 · Dictámenes y convocatoria por programa (P-185, P-193) | Hecho | 9 pruebas dirigidas de documentos y plazos, con seis PDF reales. Pasó el recorrido de aprobación y sustitución con presupuesto. Capturas renovadas. |
| MO-180 | W-71 C4.2 · Archivos de Guardabosques, guías y scripts (G-37) | Hecho | 17 archivos legibles, con 12 reportes, 4 acuses y 1 evidencia. En Chromium, contrato en junio, reporte devuelto y corregido, cuatro depósitos verificados, evidencia enviada y cierre el 19-ene-2027 tras el pago del 18. |
| MO-181 | W-71 C4.4 · [Integración de seis programas y Calculadora](C4_FERNANYAHU.md) (W-76) | Verificación parcial | En `1161700` pasaron 11 pruebas del sistema y 1 del portal, más 4 de la Calculadora. Incluyen 30 expedientes, seis PDF reales, ETF, FSC y los dos cheques de PSAHEM. No se repitió la batería completa U48 ni la medición de volumen de MO-177. |
| MO-182 | Calculadora · Serie rápida 2010–2025 (16 años, `uint16`, `--pares clave`, `fuentes_anios`) y mejoras de interfaz Bloques A, B y C publicadas en `docs/` (C-23, C-25) | Hecho | Máquina 1. 16 compuestos rápidos completos (`2010–2025`), corrida estatal en `resultados/edomex_serie_2010_2025_rapida/` (`LEEME.md`, CSV y JSON versionados; `.tif` ignorados en `.gitignore`), sitio publicado en `docs/calculadora/` (430 kB inicial, 21 comparaciones) y `docs/mapa_edomex.html` (17.8 MB). Batería `pytest calculadora/pruebas`: **132 passed, 7 skipped, 0 failed** (incluye `test_serie_16_anios.py` y 5 pruebas Playwright nuevas de Bloques A, B y C; móvil `375×812` con 0 px de desborde). Sin tocar `sistema/` |
| MO-183 | Integración local de la Calculadora y los programas del 15-dic (W-77) | Hecho | Máquina 3, base local `6e0ebf5` y remota `1edce40`. Calculadora completa con pytest, 132 aprobadas y 7 omitidas por red o capas ausentes. Se comprobaron los 133 archivos del índice y los 17 PDF de soporte de PEG. Selector dirigido por rutas de archivos, Comité, guía anual y portal de depósitos, 47/47 rápidas y 5/5 de navegador. El selector con `--base 6e0ebf5 --solo-rutas` incluye archivos locales ajenos al merge. La batería completa del sistema queda para U48. |
| MO-184 | [Plan de scripts por momento](PLAN_SCRIPTS_MOMENTOS_15_DIC.md) en dos partes (W-78) | Hecho | Base local reiniciada en la máquina 2 con `DEMO_ESCENARIO=por_programa`. Parte 1 en MO-186 y Parte 2 en MO-185 |
| MO-185 | W-78, Parte 2 · Etapas 08 a 12, PS carpeta 07 (navideñas, archivo en aviso y documento de verificación), cierre de PEG no silencioso y matriz de momentos 08 a 12 (`P-196`, `P-197`) | Hecho | Máquina 2 en `fepi_impacto_3` (base `89f19a8`, sin commitear por trabajo simultáneo de Parte 1 en `escenario.py` y `BITACORA.md`). Pruebas: 52/52 (`test_nucleo_escenario_cierre.py`, `test_nucleo_escenario.py`, `test_hu_8_8.py`, `test_archivos_por_programa.py`), 49/49 (`test_portal*.py`, `test_nucleo_pdf.py`), 25/25 (`test_nucleo_escenario_inicio.py` tras ajustar `test_c3_4` + `test_nucleo_escenario_momentos.py`), `makemigrations --check` limpio y P2.4 verificado en base limpia con PDFs reales en los seis programas (30 casos) |
| MO-186 | W-78, Parte 1 · Etapas 01 a 07: dictámenes con la priorización respondida, el caso con faltante alcanza a los demás al saltar etapas, notificación con fecha y hora obligatoria y reenvío solo con el aviso notificado (`P-194`, `P-195`) | Hecho | Máquina 2, base `89f19a8`. Selector en copia aislada con solo la Parte 1: migraciones correctas, 1504/1505 rápidas (falla `test_nucleo_volumen`, 46/45 consultas, ya pendiente antes) y 122/123 de navegador; la de la guía de CC esperaba reenviar sin notificar y se ajustó (repetida en verde junto con `test_hu_1_4_devoluciones.py`). A mano en base en cero: `01` a `07` con los 30 casos notificados, dictámenes sin criterios vacíos y la pantalla rechaza la entrega sin fecha |
| MO-187 | W-79 · [Plan para 3 agentes](PLAN_DEMO_CLIENTE_ATEMPORAL_FIRMAS_EXPEDIENTE_15_DIC.md): demostración atemporal, scripts por programa, firmas autógrafas en todos los PDFs y Expediente Digital íntegro (`D-170` a `D-173`) | Hecho | Solo planeación sobre `ecd77dc`, sin cambios de código ni migraciones. Tres frentes disjuntos listos para ejecutarse en paralelo en 3 computadoras (Agente 1: atemporalidad + `scripts_prueba/<CLAVE>/`; Agente 2: `firmas_graficas.py` + 16 plantillas + 46 acuses + contrato firmado + PDFs de prueba; Agente 3: `expediente_digital.py` + `pestanas/documentos.html` + ZIP + descargas portal/seguimiento). Implementación pendiente. |
| MO-188 | [Seguimiento en dos partes](PLAN_SCRIPTS_MOMENTOS_SEGUIMIENTO_15_DIC.md) de W-78: validación de los seis programas en una base aislada y hallazgos H-7 a H-10 (W-80, P-198 a P-201) | Hecho (plan) | Corrida aislada `fepi_momentos` sobre `ecd77dc`: momentos respetados en las 12 etapas. Quedan 2 casos de MFS detenidos (P-198), 48 avisos de pago sin fecha (P-199), 1 o 2 casos de PSAHEM sin remisión según la corrida (P-200) y 5 de PEG en la 1.ª ministración (P-201). Implementación pendiente de reserva y de las decisiones de P-199 y P-201 |
| MO-189 | W-79 · Implementación integrada de los 3 agentes (`D-170` a `D-173`, `G-38`): demostración atemporal, 87 scripts específicos por programa + `cierre_variado` con todos los casos del cierre, firmas autógrafas SVG en todos los PDFs y Expediente Digital/ZIP/pestaña unificada | Hecho | Integración sobre `7482b49` en `fepi_impacto_2`: 0 migraciones (`makemigrations --check` limpio); `test_firmas_autografas_pdf.py` + `test_expediente_digital_completo.py` 15/15 en verde con `PDF_REAL=1` (1 omitida por `herramientas/` fuera del contenedor); `test_demo_atemporal_y_scripts.py` 13/13 en verde (incluye `cierre_variado` en los 6 programas: 12 reportes PEG, `en_devolucion`, `reintegrada`, `lista_espera`, `no_factible`, `contrato_firmado` y `deposito_reintegro`); regresión PEG/escenario/contrato/portal/archivos 187/187 en verde; `GUIA_DE_LOS_SCRIPTS.pdf` y `datos_prueba_programas/` regenerados con firmas autógrafas. |
| MO-190 | W-81 · Integración de la Calculadora y W-79 | Hecho | Se conciliaron el tablero y la bitácora. `calculadora/` y `docs/` idénticos a `4a0c34d`, `sistema/` idéntico a `f7af8e3` antes del avance individual. Pruebas de demostración, firmas y expediente digital con `PDF_REAL=1`, 28/29 de primera. La restante pasó al montar también `/sistema` para el generador de datos. U48 sigue en pausa. |
| MO-191 | HU-5.2 · Avance individual de PEG y expediente digital (G-39) | Hecho | Base `e8192f7`, máquina 3. Con `PDF_REAL=1` pasaron 4/5 casos nuevos de primera. Se corrigió la ruta asumida por la prueba del ZIP porque PEG omite la visita técnica. Repetición de los 5, los 6 del portal y el generador de PDF, 12/12. Selector `--rutas` para los cuatro `test_nucleo_escenario*.py`, 47/47. Con MO-190 suman 87 casos distintos del sistema. Selector 24/24. Imagen web reconstruida, ayuda del comando y argumentos del menú de WSL verificados. Sin ejecutar U48 ni modificar la base de la demostración. |
| MO-192 | Revisión de W-79 con pruebas y recorrido de PS por la interfaz (`P-202` a `P-204`, `G-40`) | Hecho | Batería sobre `f7af8e3` en `fepi_impacto_2`: rápidas 1533/1547 con 2 omitidas y 1 `xfail` (13 de PEG por D-170 y volumen 46/45, P-203), navegador 121/123 (dos de PEG por D-170) y migraciones correctas. Ninguna falla viene del cambio de idioma. `test_nucleo_idioma.py` 2/2 y `MODO=validar` 7/7. Guías de llenado y `GUIA_DE_LOS_SCRIPTS.pdf` regenerados |
| MO-193 | W-82 · PEG con tres reportes por ministración en la demostración, las pruebas y los scripts, y varios casos de cada final del ejercicio (`P-203`, `P-205`, `G-41`) | Hecho | Sobre `1dd5363`, selección por impacto en `fepi_impacto_2`: 567/569 rápidas (1 omitida porque `herramientas/` no está montada y el `xfail` de D-159) y 38/38 de navegador. Sin migraciones. Sin subir |
| MO-194 | C-41 · Muestra de resumen y mapa forestal | Hecho | Máquina 3, base `718c449`. Con `python herramientas/pruebas_afectadas.py --maquina 3 --rutas calculadora/pruebas/test_c41_muestra.py` pasó 1/2 de primera. La pestaña Incendios estaba vacía en modo anual. Tras añadir una explicación y el paso a Comparar años pasaron 2/2. Se probaron ambos controles de mapa, Amecameca, el CSV y la vista móvil. Con `--base 718c449 --explicar` y `--base 718c449` se seleccionaron 250 de Calculadora. Pasaron 236, se omitieron 13 por datos locales o red y falló un texto anterior a la muestra, reproducido en serie (M-90). U48 en pausa. |
| MO-195 | C-42 · Interruptores de cobertura de la muestra | Hecho | Máquina 3 sobre `3ba2605`. Selector `--maquina 3 --rutas calculadora/pruebas/test_c41_muestra.py`, 2/2 en Chromium. Amecameca 2025, 67.6 % de copa y 71.3 % con vegetación ampliada. La capa por sí sola conserva el balance. Comprobación visual de 320 a 1440 px. Sin repetir la batería general de MO-194. |
| MO-196 | C-43 · Cobertura del polígono oficial | Hecho | Máquina 3 sobre `3c2926b`. Selector `--maquina 3 --rutas calculadora/pruebas/test_c41_muestra.py` 3/3 de primera. Estado, Amecameca, datos por año y por periodo, tabla, capas, CSV y móvil. Se verificaron las cuatro combinaciones en Chrome. Sin repetir la batería general de MO-194. |
| MO-197 | C-44 · Base forestal de 2021 y evolución anual | Hecho | Máquina 3 sobre `4a7d525`. Selector `--maquina 3 --rutas calculadora/pruebas/test_c41_muestra.py`, 5/5 de primera. La gráfica y los CSV se contrastaron con 125 municipios × 16 años × 2 series y sus totales estatales. Revisión visual de 320 a 1440 px, mapa, controles y tema oscuro. Con `--base 4a7d525 --explicar` se seleccionaron 253 casos de Calculadora. Con `--base 4a7d525` pasaron 238, se omitieron 13 y fallaron dos de la página original. M-90 sigue pendiente y `test_histograma_variacion_anual` registró un tiempo de espera al cargar la tipografía. La repetición aislada de la prueba de histograma pasó 1/1. U48 sigue en pausa. |
