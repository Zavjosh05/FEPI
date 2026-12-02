# Planeación del sprint 3

**Proyecto:** Sistema de programas de PROBOSQUE y Calculadora forestal · **Sprint 3:** Ejecución y verificación (módulo M4),
seguimiento y cierre (módulo M6), uso del suelo (M7.4) y especies por municipio (M7.5) · **Equipo:** Joshua, Omar, Cin y
Angel · **Rama:** `main` (antes `prototipos`)

Este documento reparte entre los cuatro integrantes del equipo el trabajo que compone el sprint 3, tal como quedó
construido en la rama `main`. Sigue el mismo criterio de los sprints anteriores: carga proporcional, un bloque de trabajo con
sentido propio para cada quien y continuidad con el reparto del sprint 2
([PLANEACION_SPRINT_2.md](../../sprint_2/planeacion/PLANEACION_SPRINT_2.md)). El detalle de cada tarea, cómo se diseñó y
cómo se ejecutó está en [TAREAS_POR_PERSONA_SPRINT_3.md](TAREAS_POR_PERSONA_SPRINT_3.md).

[[SALTO]]

## 1. Objetivo del sprint

Que una solicitud con el primer pago hecho recorra de forma digital y verificable el resto del trámite, de la **comprobación
de actividades** al **cierre del ejercicio**, en los **seis programas** (se suman Manejo Forestal Sustentable y Guardabosques):

1. **Ejecución:** la persona beneficiaria (o su prestador) envía sus avisos, informes y reportes por el portal o en la
   Delegación; la Delegación verifica en campo y el resultado decide la segunda ministración; en Guardabosques, los reportes
   mensuales se revisan, se evalúan por periodo y el CASPEG valida antes de cada pago.
2. **Seguimiento:** el recurso liberado se reasigna en el orden de la lista de espera; las sustituciones, desistimientos,
   casos fortuitos y prórrogas tienen su propuesta y su acuerdo; las omisiones tienen plazo para subsanarse y, si no, se
   cancela el apoyo con su requerimiento de devolución y la inscripción en el Listado de Incumplidas.
3. **Cierre:** los resultados finales cuadran con verificaciones y pagos; se publica el padrón y se envía el informe anual al
   Comité.

Cada paso deja acuse, fecha y hora, bitácora e historial. La Calculadora forestal completa sus dos funciones pendientes: el
**uso del suelo** al que pasó el terreno donde se perdió bosque y las **especies** registradas en cada municipio.

**Por qué este alcance.** Es la última parte del trámite y la que cierra el ciclo del recurso:

- Sin la verificación no se puede pagar la segunda ministración: el sprint 2 dejó el pago listo y este sprint le da su
  soporte.
- Con MFS y Guardabosques, los seis programas recorren el mismo trámite con sus diferencias como datos (formalización
  propia, persona beneficiaria distinta de quien solicita, reportes mensuales).
- El seguimiento y el cierre son los que permiten aprovechar todo el presupuesto y cumplir con la Ley de Transparencia
  (padrón).

## 2. Alcance

| Historia | Título | Puntos | Criterios de aceptación (resumen) |
| --- | --- | ---: | --- |
| HU-4.1 | Envío de comprobaciones | 5 | Cada envío con su acuse, fecha y hora; la entrega en persona tiene el mismo registro; trazabilidad |
| HU-4.2 | Verificación en campo | 5 | Resultado con superficie verificada y ajuste, dentro del plazo; cada incidencia con su tipo y documento; trazabilidad |
| HU-4.3 | Evaluación de reportes | 3 | Evaluación por Guardabosque y por periodo; queda identificado quién no entregó; trazabilidad |
| HU-6.1 | Lista de espera y sustituciones | 5 | Cada propuesta indica el recurso liberado y sigue el orden de la lista de espera; sustituciones y desistimientos con acuse; trazabilidad |
| HU-6.2 | Incumplimientos y reintegros | 5 | Cada omisión con su plazo; apoyo cancelado con requerimiento (monto y cuenta); inscripción en el Listado de Incumplidas; trazabilidad |
| HU-6.3 | Cierre del ejercicio | 3 | Resultados finales que cuadran; padrón publicado; fecha y hora del informe al Comité; trazabilidad |
| HU-7.4 | Cambio de uso del suelo | 8 | Pérdida clasificada como agrícola, urbana u otra, con año y fuente; un año sin datos queda señalado |
| HU-7.5 | Especies por municipio | 5 | Lista de especies por municipio con el periodo del inventario; un municipio sin registros queda señalado |
| | **Total de historias** | **39** | 24 criterios |

**Historias de usuario** (formato «Como [rol], quiero [acción], para [beneficio]»; redacción vigente de
`sistema/especificacion/modelo.json`):

| Historia | Redacción |
| --- | --- |
| HU-4.1 | Como persona beneficiaria, quiero enviar mis avisos, informes y reportes a la Delegación, para comprobar mis actividades dentro del plazo. |
| HU-4.2 | Como personal de la Delegación, quiero registrar el resultado de la verificación en campo y sus incidencias, para determinar el pago o el trámite que corresponde. |
| HU-4.3 | Como personal del área responsable del programa, quiero evaluar por periodo los reportes mensuales de cada Guardabosque, para que el CASPEG valide la evaluación antes de cada pago. |
| HU-6.1 | Como personal del área responsable del programa, quiero proponer al Comité la reasignación del recurso liberado, las sustituciones y la atención de los casos especiales, para aprovechar todo el presupuesto. |
| HU-6.2 | Como personal del área responsable del programa, quiero dar seguimiento a las omisiones, la suspensión, la cancelación y la devolución del recurso, para que los incumplimientos se corrijan o se sancionen. |
| HU-6.3 | Como personal del área responsable del programa, quiero integrar los resultados finales, el padrón y el informe anual del ejercicio, para cerrar el ejercicio y cumplir con la Ley de Transparencia. |
| HU-7.4 | Como integrante del equipo desarrollador, quiero clasificar el uso del suelo al que pasó el terreno donde se perdió masa forestal, para conocer las causas del cambio. |
| HU-7.5 | Como integrante del equipo desarrollador, quiero integrar las especies que registra el inventario forestal de CONAFOR en cada municipio, para conocer la composición del bosque. |

**Fuera del alcance:** la operación en un servidor real (HTTPS, respaldos programados, cuentas reales), la firma electrónica,
el cálculo de la biomasa y la integración con sistemas de PROBOSQUE que no se conocen; las dudas de las Reglas de Operación
que solo puede resolver el cliente quedan anotadas (sección 9).

### Diseño de la capa de persistencia

La base de datos completa (65 tablas propias en ocho áreas, consolidada en 3FN en la rama `nueva-bd`, decisión D-47) está programada desde el sprint 1; en este sprint no se crean tablas.
Las historias empiezan a usar las 17 de la columna «Desde el sprint 3» (portal de personas beneficiarias, ejecución y
verificación, seguimiento y cierre). El detalle (arquitectura, decisiones, diagrama entidad-relación de cada área,
diccionario de datos de cada tabla e historial) está en `documentacion/2_diseno/persistencia/Diseno_capa_de_persistencia.pdf`.

| Área | Se usan desde el sprint 1 (33 tablas) | Desde el sprint 2 (15) | Desde el sprint 3 (17) |
| --- | --- | --- | --- |
| 6. Portal de personas beneficiarias | — | — | AccesoExpediente, CodigoConsulta, CuentaExterna |
| 7. Ejecución y verificación (M4 · HU-4.1 a HU-4.3) | — | — | Comprobacion, EnvioEvaluacion, EvaluacionPeriodo, Incidencia, Verificacion |
| 8. Seguimiento y cierre (M6 · HU-6.1 a HU-6.3) | — | — | AvisoOmision, CierreEjercicio, CierreExpediente, CuentaReintegro, Propuesta, Prorroga, Requerimiento, Senalamiento, SolicitudPersona |

Las otras cinco áreas (núcleo, recepción, dictamen, contrato y pagos) siguen como en los sprints 1 y 2; el mapa completo
está en el documento de persistencia.

## 3. Trabajo del sprint (paquetes)

Además de las ocho historias hay trabajo que no es de una sola historia: las reglas de los dos programas nuevos, la base
técnica de M4 y M6 (con el portal de personas beneficiarias), el cierre técnico, la verificación final y la documentación.
Se estimó con la misma escala (1, 2, 3, 5, 8 puntos). Los identificadores continúan los del sprint 2 (T22 a T43).

| ID | Paquete de trabajo | Historia | Puntos | Responsable | Depende de |
| --- | --- | --- | ---: | --- | --- |
| T44 | Reglas de Manejo Forestal Sustentable extraídas de las ROP (`reglas/MFS.json`) | Base | 3 | Cin | — |
| T45 | Reglas de Guardabosques y su Convocatoria (`reglas/PEG.json`) | Base | 3 | Cin | — |
| T46 | Base de M4 y M6: MFS y Guardabosques de punta a punta, estados y transiciones, plazos y avisos, apps `ejecucion` y `seguimiento` y su demostración | Base | 8 | Joshua | T44, T45 |
| T47 | Portal de personas beneficiarias: cuenta creada al firmar, código de un solo uso, consulta con folio y código | Base | 3 | Omar | T46 |
| T48 | Envío de comprobaciones por el portal o en la Delegación | HU-4.1 | 5 | Omar | T47 |
| T49 | Verificación en campo, incidencias y segunda ministración proporcional | HU-4.2 | 5 | Omar | T48 |
| T50 | Evaluación por periodo de los reportes de Guardabosques y validación del CASPEG | HU-4.3 | 3 | Cin | T48 |
| T51 | Recurso liberado, propuestas de reasignación, sustituciones, desistimientos, caso fortuito y prórroga | HU-6.1 | 5 | Angel | T49 |
| T52 | Omisiones con plazo, señalamientos, suspensión, cancelación, requerimiento, reintegro y Listado de Incumplidas | HU-6.2 | 5 | Cin | T51 |
| T53 | Resultados finales, cierre del expediente, padrón público e informe anual al Comité | HU-6.3 | 3 | Joshua | T52 |
| T54 | Uso del suelo al que pasó el terreno perdido, como estimación con su exactitud | HU-7.4 | 8 | Angel | — |
| T55 | Especies por municipio según el INFyS 2015–2020 | HU-7.5 | 5 | Cin | T54 |
| T56 | Cierre técnico: modelo de datos con ejecución y seguimiento, README al día y textos de la interfaz sin la palabra «sprint» | Base | 2 | Joshua | T53 |
| T57 | Recorridos completos por servicios (seis programas, de la solicitud al padrón) y por la interfaz, con capturas | Integración | 3 | Angel | T53 |
| T58 | Tropiezos de interfaz de los recorridos (P-33 a P-38) y límite de tiempo por prueba | Integración | 2 | Omar | T57 |
| T59 | Verificación final: batería con PDF reales, Calculadora y sitio con una base nueva | Datos | 3 | Omar | T57 |
| T60 | Resumen del sprint 3 en PDF, con diagramas y capturas | Gestión | 2 | Joshua | T59 |
| T61 | Coordinación: revisión de cada entrega, tablero de avance, bitácora y entrega para revisión | Gestión | 2 | Joshua | todas |
| T62 | Integración de las observaciones del profesor a M4 y M6 (25-nov), en dos partes: **T62a** un solo registro de bajas y reasignaciones (HU-2.4 con HU-6.1 y HU-6.2) · **T62b** trazabilidad de M4 y M6 y demostración con la fecha de corte del día de la carga | Ajuste | 5 | Angel (3) y Joshua (2) | T51–T53 |
| | **Total** | | **75** | | |

Las 39 de las ocho historias salen de la sección 2; los otros 36 puntos son las reglas, la base y el portal, la integración,
la verificación, la gestión y el ajuste por las observaciones.

## 4. Reparto por persona

| Persona | Rol en el sprint | Paquetes | Puntos | % |
| --- | --- | --- | ---: | ---: |
| **Joshua** | Coordinación, núcleo y cierre del ejercicio | T46, T53, T56, T60, T61, T62b | 19 | 25 % |
| **Omar** | Portal, comprobaciones y verificación; pruebas | T47, T48, T49, T58, T59 | 18 | 24 % |
| **Cin** | Reglas, reportes de Guardabosques, incumplimientos y especies | T44, T45, T50, T52, T55 | 19 | 25 % |
| **Angel** | Calculadora, lista de espera e integración | T51, T54, T57, T62a | 19 | 25 % |
| | | | **75** | **100 %** |

**Criterio del reparto.**

- **Puntos parejos.** Cada persona tiene entre 18 y 19 puntos.
- **Continuidad con el sprint 2.** Cada quien sigue en el área donde ya era dueño de archivos:
  - Joshua conserva el núcleo (T46 extiende T25: estados, plazos, avisos) y el cierre, que reúne lo de todos (T53).
  - Omar conserva la ventanilla de la Delegación: la cuenta del portal nace al firmar (su HU-3.3), y la comprobación y la
    verificación son pasos de la Delegación.
  - Cin conserva las Reglas de Operación (MFS y Guardabosques) y el trabajo con las unidades que revisan: la evaluación de los
    reportes (Dirección de Protección Forestal y CASPEG) y los incumplimientos con la Unidad Jurídica y Administración y
    Finanzas, que ya conocía por los pagos.
  - Angel conserva la Calculadora (HU-7.4), la lista de espera y las reasignaciones (HU-2.4 pasa a HU-6.1) y las pruebas de
    todo junto.
- **El trabajo de integración va a quien no construyó la pieza:** Angel arma los recorridos completos y Omar corrige los
  tropiezos y hace la verificación final.
- **HU-7.5 a Cin:** Angel investigó el INFyS en el sprint 2 (T35); con HU-7.4 de 8 puntos, la integración de las especies
  pasó a Cin, que trabaja con extracción de datos de documentos.

## 5. Orden de trabajo y dependencias

```mermaid
flowchart TB
  T44[T44 Reglas MFS<br>Cin] --> T46
  T45[T45 Reglas PEG<br>Cin] --> T46[T46 Base M4 y M6<br>Joshua]
  T46 --> T47[T47 Portal<br>Omar] --> T48[T48 HU-4.1<br>Omar] --> T49[T49 HU-4.2<br>Omar]
  T48 --> T50[T50 HU-4.3<br>Cin]
  T49 --> T51[T51 HU-6.1<br>Angel] --> T52[T52 HU-6.2<br>Cin] --> T53[T53 HU-6.3<br>Joshua]
  T53 --> T56[T56 Cierre técnico<br>Joshua]
  T53 --> T57[T57 Recorridos<br>Angel] --> T58[T58 Tropiezos<br>Omar]
  T57 --> T59[T59 Verificación final<br>Omar] --> T60[T60 Resumen<br>Joshua]
  T54[T54 HU-7.4<br>Angel] --> T55[T55 HU-7.5<br>Cin]
```

**Ruta crítica:** T45 → T46 → T47 → T48 → T49 → T51 → T52 → T53 → T57 → T59 → T60. En paralelo:

- Las reglas de MFS y Guardabosques (T44 y T45) arrancan el primer día, cada una en su propia unidad de proceso.
- La Calculadora (T54 y T55) no depende del sistema.
- La evaluación de reportes (T50) corre junto a la verificación (T49): las dos cuelgan de la comprobación.

## 6. Calendario de referencia (3 días de trabajo)

| Día | Joshua | Omar | Cin | Angel |
| --- | --- | --- | --- | --- |
| 1 (16-nov) | Plan del sprint; T46 Base de M4 y M6 | T47 Portal de personas beneficiarias | T44 y T45 Reglas de MFS y Guardabosques | T54 HU-7.4 Uso del suelo |
| 2 (17-nov) | Revisión de cada historia | T48 HU-4.1; T49 HU-4.2 | T50 HU-4.3; T55 HU-7.5 | T51 HU-6.1 |
| 3 (18-nov) | T53 HU-6.3; T56 Cierre técnico; T60 Resumen | T58 Tropiezos; T59 Verificación final | T52 HU-6.2 | T57 Recorridos completos y capturas |

Cada día termina con las pruebas de lo construido en verde y su commit. Las observaciones del profesor (T62) se atendieron
el 25 de noviembre, ya con el sprint cerrado.

## 7. Forma de trabajo

- **Rama y commits:** un commit por historia verificada (`HU-4.1: …`), uno por cada parte de la base (`Base de ejecución y
  seguimiento (S3-02a)…`) y uno por cada ajuste. Desde el 30 de noviembre todo se trabaja en `main`.
- **Definición de terminado:** la misma de los sprints anteriores: cada criterio con al menos una prueba con el
  identificador en el nombre (`test_hu_4_1_…`), su recorrido de navegador con capturas, las pruebas rápidas de todo el sistema
  en verde, el README con sus decisiones y la revisión de la coordinación.
- **Reglas como datos:** ningún requisito, plazo ni monto se escribe en el código; salen de `reglas/<CLAVE>.json` y de
  `datos/ejecucion.json`, `datos/seguimiento.json` y `datos/sistema.json`, con numeral y línea de las Reglas de Operación.
- **Un módulo por historia:** `ejecucion/comprobaciones.py`, `verificacion.py` y `reportes.py`; `seguimiento/reasignacion.py`,
  `incumplimientos.py` y `cierre.py`, con sus vistas, formularios y plantillas. Cada app se conecta al núcleo con
  `registro.py` y `nucleo/extensiones.py`.
- **Lo que prepara el sistema lo confirma una persona:** los señalamientos (omisión vencida, cheque sin cobrar, reporte no
  entregado) proponen la acción; nada cambia de estado hasta el clic (P-08).
- **Pruebas que no se cuelgan:** cada prueba tiene un límite de cinco minutos y la batería un tope total.
- **Decisiones escritas:** toda propuesta, con su porqué y su estado, va a `documentacion/5_seguimiento/BITACORA.md`; el
  avance por tarea, a `documentacion/5_seguimiento/AVANCE.md`.

## 8. Riesgos y cómo se atienden

| Riesgo | Efecto | Cómo se atiende |
| --- | --- | --- |
| Las Reglas no dicen cuántos días hay para subsanar una omisión ni para reintegrar | El seguimiento no tendría plazo que vigilar | El área fija el plazo en cada aviso; el sistema lo vigila y avisa al vencer; el reintegro queda abierto hasta comprobar el depósito |
| Guardabosques: no publican qué meses cubre cada una de las 4 ministraciones | No se sabría qué reportes pide cada pago | Reparto configurable desde el mes de la firma (1, 2, 2 y el resto), dicho en pantalla; duda para el cliente |
| La segunda ministración proporcional no está en todas las reglas | Pagos distintos entre programas sin fundamento | Superficie verificada por monto por hectárea menos lo pagado donde la regla lo dice; PSAHEM paga el 30 % completo |
| Una prueba se quedó detenida unas seis horas | La batería no termina y no se sabe por qué | Límite de cinco minutos por prueba y tope a la batería: una prueba colgada falla con su traza |
| Interrupciones por límite de uso a mitad de una tarea | Trabajo perdido o rehecho | Tareas de una historia, commit en cuanto se verifica y notas de la tarea en curso para retomarla |
| Once pestañas del expediente ya no caben en una pantalla de portátil | La interfaz se vuelve difícil de usar | Pestañas que se acomodan en dos renglones (P-36) |

## 9. Dudas abiertas con el cliente al cerrar el sprint

- **Segunda ministración de PSAHEM:** sus reglas no dicen si se paga proporcional a lo verificado; hoy paga el 30 % completo.
- **Reportes de Guardabosques:** qué meses cubre cada ministración y qué día se entrega cada reporte.
- **Omisiones y reintegro:** cuántos días hay para subsanar; en PSAHEM, a qué cuenta se deposita el reintegro.
- **Lista de espera:** qué pasa cuando lo liberado no alcanza para la siguiente solicitud (hoy se detiene ahí).
- **Padrón:** las columnas exactas (las reglas remiten a la Ley de Transparencia y a unos Lineamientos que no están en el
  texto); en Guardabosques, si se publica el nombre de la persona.
- **Prórroga en MFS:** quién la pide y quién la autoriza.
- **Fin del programa:** las reglas no fijan cuándo termina cada programa en el año; se toma el 31 de diciembre (D-41).

## 10. Resultado al cierre

- **Historias:** las 8 construidas, 39 puntos; con las reglas, la base y los demás paquetes, 75 puntos. Con esto quedan las
  26 historias del proyecto.
- **Pruebas del sistema:** 564 sin navegador y 40 recorridos con el navegador al cierre del 18 de noviembre, corridas
  también con todos los PDF reales.
- **Pruebas de la Calculadora:** 77 en verde (16 de HU-7.4 y 18 de HU-7.5, más las de HU-7.1 a HU-7.3).
- **Capturas:** 75, en `documentacion/3_sprints/sprint_3/capturas/`.
- **Datos de prueba:** `documentacion/3_sprints/sprint_3/datos_prueba/`, con la secuencia de prueba paso a paso.
- **Resumen:** `documentacion/3_sprints/sprint_3/Resumen_sprint_3.pdf`.
- **Revisión:** los recorridos completos encontraron un error (el acuse de un envío por el portal nombraba siempre a la
  persona beneficiaria aunque enviara el prestador) y cinco detalles de interfaz (P-33 a P-38); todos se corrigieron dentro
  del sprint.

## 11. Ajustes posteriores al cierre

Después de entregar el sprint se atendieron las observaciones del profesor y varios pedidos de Joshua, todos en `main` y
registrados en `documentacion/5_seguimiento/BITACORA.md`:

| Cambio | Qué se hizo | Bitácora | Commit |
| --- | --- | --- | --- |
| Un solo registro de bajas y reasignaciones | HU-2.4 (acuerdos del Comité) y HU-6.1/HU-6.2 (propuestas del área) escriben en el mismo `MovimientoListado` | D-34 | `8712a39` |
| Trazabilidad de M4 y M6 | Historial en todos sus modelos y en la pestaña «Trazabilidad» | D-35 | `9f5fd39` |
| Demostración «fresca» | La fecha de corte es el día en que se carga la demostración, también en M4 y M6 | D-37 | `c3b9d80` |
| Detalles vistos al grabar el video del sprint 2 | Plantilla base sin «BORRADOR» al validarse, plazos de PSAHEM, fecha de firma de PS, título del aviso de lista de espera | D-38 | `a7b7e51` |
| Base de datos completa desde el sprint 1 y consolidación 3FN | Base completa programada desde el primer sprint y consolidada en 3FN de 78 a 65 tablas en `nueva-bd`, con documento de persistencia al día | D-39, D-40, D-47 | `3560d92`, `f2ee79f`, `0b4f7ae` |
| Inicio y fin de cada programa y años futuros | Fechas por ejercicio y `generar_ejercicio` para preparar un año nuevo | D-41 | `2863f84` |
| Calculadora desde el sistema | En `/calculadora/`, enlazada en la pantalla de entrada y el pie de cada página (D-44) | D-42 | `bf0239a` |
| Organización de carpetas | `sistema/`, `calculadora/`, `docs/`, `documentacion/` y `herramientas/`; todo en `main` | W-29 | `cf9bf76` |
| Documentación del sprint 3 | Esta planeación y las tareas por persona, datos y secuencia de prueba, y video de las 8 historias | D-43 | este commit |
| Revisión de inconsistencias | Horas en UTC, panel de oficios por emitir, textos de plazos y del padrón (P-41), generador de datos del sprint 1, tablero y bitácora | D-44 | este commit |
| Correcciones de la secuencia de prueba | Concluir con la segunda ministración pagada; sesiones anteriores a la propuesta o al informe; inscripción en el Listado tras el cierre; recurso liberado del ejercicio en el cierre | D-45 | este commit |
