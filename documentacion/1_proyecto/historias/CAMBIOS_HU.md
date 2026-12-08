# Cambios a las historias de usuario

Registro de los cambios que se han hecho a las historias de usuario (HU) de la propuesta después de su versión
original (12-13 de noviembre de 2026).

- **Originales:** quedan sin tocar en [`original/`](../propuesta/original/LEEME.md), para referencia.
- **Fuente de las historias:** `sistema/especificacion/modelo.json` del repositorio, que es la que usan el sistema y
  sus pruebas.
- **Cómo se actualiza esta carpeta:** cada vez que cambie una historia, se corre
  `herramientas/actualizar_propuesta.py` (el comando está en su encabezado). Actualiza:
  - `datos/modelo.json`;
  - `CONTEXTO.md`;
  - la hoja «Historias de usuario» de `docs/Matriz_funciones_historias_PROBOSQUE.xlsx`;
  - las páginas de historias del PDF de la propuesta (11 a 15 y 21 a 22), con el mismo estilo y la misma
    numeración. Las demás páginas se conservan tal cual.

## 8 de diciembre de 2026 · Ampliación operativa en Módulo 8 (rama `mejoras-operacion`)

**Motivo.** Ejecución y auditoría integral del plan de 28 mejoras de operación (`PLAN_MEJORAS_OPERACION.md`, `W-46`, `W-47`, `D-69` a `D-107`): entrada pública de convocatorias e histórico antes de iniciar sesión, administración de catálogos, usuarios y roles múltiples, trabajo en campo con interfaz móvil para técnicos y verificadores, expediente digital con descarga ZIP y plantilla PDF estándar, bloqueo y autorización de correcciones en etapas cerradas, programación ponderada de sesiones del Comité y seguimiento de obligaciones periódicas con tablero de monitoreo.

- **Módulo 8 (`M8 · Convocatorias públicas, operación en campo y control`):** se incorporan en `sistema/especificacion/modelo.json` las funciones `M8.1` a `M8.11` y sus 11 historias de usuario (`HU-8.1` a `HU-8.11`) con formato «Como [rol], quiero [acción], para [beneficio]» y criterio de trazabilidad en las historias de trámite interno y administración (`HU-8.3` a `HU-8.11`).
- **Propuesta actualizada sin alterar originales:** `herramientas/propuesta/actualizar_propuesta.py` conserva intactas las 26 páginas base y los originales en `propuesta/original/`, actualiza `CONTEXTO.md` y `Matriz_funciones_historias_PROBOSQUE.xlsx` e incorpora el anexo de Módulo 8 (páginas 27 a 29) en `Propuesta_solucion_modular_PROBOSQUE_2026.pdf`.
- **Ajustes operativos en M1–M6:** las 26 historias base conservan su redacción; el sistema añade validación y aviso de vigencia documental al registrar, bloqueo tras envío a Dirección con solicitud de corrección (`HU-8.9`), criterio automático de personas incumplidas y puntajes en dictamen, programación ponderada de sesiones del Comité (`HU-8.10`) y verificación satelital con plantillas institucionales uniformes (`HU-8.8`).

## 5 de diciembre de 2026 · Decisiones de negocio, integración sobre BD 3FN, visita de campo (HU-1.3) y revisión satelital preliminar (HU-4.2)

**Motivo.** Cierre de la sexta revisión, integración limpia de `cambios-en-procesos` sobre la base normalizada en 3FN de `main` (`integracion-procesos-3fn`, `D-57` a `D-61`), decisiones confirmadas el 5 de diciembre (`R-1`, `M-06`, `B-07`, `W-01`–`W-04`) y aprobación de los Cambios 1 y 2.

| Historia | Antes | Ahora |
| --- | --- | --- |
| HU-1.1, criterio nuevo (2 de 3, `X-02`) | — | El acuse de recepción solo se emite con la documentación obligatoria completa; si falta algún requisito, se envía por correo el aviso de documentación faltante con su fecha límite. |
| HU-1.3, criterio nuevo (3 de 4) | — | Existe el técnico asignado del catálogo y el resultado de la visita de campo. |

- **HU-1.1 y HU-1.2 (`R-1`, decisión 5-dic y `X-02`):** al registrar una solicitud con requisitos obligatorios marcados como «Faltante», se asigna el folio único en estado «Solicitud recibida» **sin emitir acuse de recepción**, se genera el PDF «Aviso de documentación faltante» (plazo de 5 días hábiles topado al cierre de la Convocatoria) y se envía por correo electrónico (fuera de la transacción de registro, `transaction.on_commit`, `X-01`) dejando notificación y trazabilidad; al completar los requisitos dentro del plazo, el sistema emite automáticamente el acuse de recepción. Este comportamiento se incorpora como criterio 2 de `HU-1.1` en `sistema/especificacion/modelo.json` y se regenera la propuesta (`CONTEXTO.md`, matriz y PDF).
- **HU-1.3 (Cambio 1 aprobado):** se agrega el criterio «Existe el técnico asignado del catálogo y el resultado de la visita de campo» en `sistema/especificacion/modelo.json` y se actualiza la propuesta (`CONTEXTO.md`, matriz y PDF con `herramientas/propuesta/actualizar_propuesta.py`), manteniendo intactos los originales en `propuesta/original/`.
- **HU-4.2 (Cambio 2 aprobado):** se incorpora la revisión satelital preliminar de apoyo (CC, PS, RHF y PSAHEM) leyendo los rásters locales de la Calculadora forestal. Al ser una herramienta informativa de gabinete (no está en las ROP, nunca cambia el estado ni autoriza pagos), **no agrega criterio obligatorio** a HU-4.2 en `modelo.json`.

## 4 de diciembre de 2026 · Fusión de registro con revisión documental, formularios dinámicos, correcciones de auditoría y firma electrónica e.firma X.509 (rama `cambios-en-procesos`)

**Motivo.** Observaciones de revisión de procesos, cotejo contra los diagramas de flujo de los seis programas, formatos oficiales (`FO-PB-501-A v15`, `FO-PB-501-B v6`, `FO-PB-502` y `PEG`) y las cuatro rondas de la auditoría de cumplimiento de historias de usuario, registrados en `BITACORA.md` (`D-46` a `D-50`).

- **HU-1.1 y HU-1.2 (registro integrado con documentos obligatorios, `R-1`):** en ventanilla, al registrar una nueva solicitud se capturan los campos dinámicos del programa (`sistema/datos/formularios_programas.json`, incluyendo Comisariado completo con Presidente, Secretario y **Tesorero** más sus CURP en núcleos agrarios, segunda persona beneficiaria obligatoria, `FO-PB-502` completo salvo en PEG, texto literal oficial de la declaratoria con versión) y se exigen en el mismo acto todos los documentos obligatorios por programa, tipo de persona y modalidad con validación de extensiones, vigencia (3 meses) y dimensiones (`160×200 px` en `PEG-REQ-17`). Si falta cualquier documento obligatorio o se marca como faltante, el sistema bloquea el registro y **no genera folio ni acuse** (`R-1`). La convivencia de este criterio de ventanilla con la prevención de 5 días hábiles prevista en `ROP 8.1.1.2, fr. XIV` (`R-12`) queda registrada como decisión pendiente para el cliente; la subsanación de faltantes sigue operando en la validación de la Dirección (`HU-1.4`).
- **Firma electrónica local real (e.firma X.509 · RSA-SHA256) e impresión de acuses (`R-6`, HU-1.1 y HU-3.3):** el registro de solicitudes (acuse de recepción) y la firma del contrato (`HU-3.3`) admiten firma electrónica local real mediante certificado público X.509 (`.cer`/`.pem`), llave privada (`.key`/`.pem`) y contraseña (biblioteca `cryptography`, sin servicios externos), verificando vigencia, correspondencia matemática de llave y firmando la cadena original con **RSA-SHA256** (verificable con la llave pública del certificado, independiente de `SECRET_KEY`); la llave privada y la contraseña se procesan solo en memoria y nunca se almacenan (consulta en línea de revocación OCSP/CRL del SAT fuera de alcance local). Los acuses sin e.firma mantienen de forma explícita el **Sello de integridad del sistema PROBOSQUE (HMAC-SHA256, no es e.firma)**, además de vista de impresión (`/acuses/<folio>/imprimir/`) y verificación protegida por sesión o código no adivinable (`/acuses/verificar/<folio>/?codigo=...`).
- **HU-1.3 y HU-4.2 (polígonos, municipio, reglas geométricas y selector de técnicos):** los mapas destacan el municipio seleccionado, se rechazan polígonos fuera del municipio, inválidos, con fecha futura o fuera de reglas geométricas (`RHF ≥ 0.25 ha/polígono`, `PS máx. 2/5 polígonos`), se confirma que `CC`, `PS` y `PEG` no utilizan prestadores externos con RFN, y se exige técnico de la propia Delegación en verificación en campo.
- **HU-2.1, HU-2.2, HU-2.3 y HU-5.2 (PSAHEM FSC, puntajes, topes y quórum):** PSAHEM con certificación FSC admite hasta 450 ha y tarifas de \$3,600 / \$1,700 por ha; Comité ordena PSAHEM y PEG por puntaje acumulado (8.1.2) y exige presupuesto o confirmación expresa así como quórum, asistentes y votación en acta; dictamen técnico bloquea factibilidad ante fallas cartográficas y topa `superficie_factible_ha`; cotejo jurídico revisa titular, Guardabosque, segunda persona beneficiaria, Comisariado y representante legal.
- **HU-3.3, HU-3.4 y HU-5.1 (ocultamiento de archivos por programa/modalidad):** cada pantalla oculta archivos y secciones que no corresponden al programa o modalidad (MFS FSC sin contrato PSTF ni carta compromiso; PEG sin `FO-PB-502`, sin oficio de pago ni prestador RFN; PSAHEM sin comprobante de cuenta bancaria; CC/PS sin prestador RFN en portal). En PS y RHF se admite también la emisión del Vale de Salida de Planta tras el primer pago (`pagada → vale_entregado`, marcado como supuesto por confirmar con el cliente).

Los originales de la propuesta en `propuesta/original/` no se modifican.

## 25 de noviembre de 2026 · Observaciones del profesor al sprint 1 y trazabilidad en todas las historias

**Motivo.** Observaciones del profesor del 23 de noviembre al sprint 1, atendidas en las ramas `sprint-1` y
`sprint-2` (con la redacción de Omar) e integradas en la rama principal junto con el sprint 3.

| Historia | Antes | Ahora |
| --- | --- | --- |
| HU-1.4, historia | Como personal del área responsable del programa, quiero validar el expediente contra las reglas del programa y avisar los faltantes, para que la solicitud pase a dictamen o se corrija a tiempo. | Como personal del área responsable del programa, quiero validar el expediente contra las reglas del programa y avisar cada faltante con su observación, para que la solicitud pase a dictamen o se corrija a tiempo. |
| HU-1.4, criterio nuevo | — | Cada requisito señalado como faltante tiene la observación de la Dirección (qué falta o por qué no es válido) y el aviso de faltantes la incluye. |
| HU-2.1, historia | Como personal del área responsable del programa, quiero elaborar el dictamen técnico de cada solicitud y el listado preliminar, para proponer al Comité qué solicitudes apoyar. | Como personal del área responsable del programa, quiero elaborar el dictamen técnico de cada solicitud, expedido como documento, y el listado preliminar, para proponer al Comité qué solicitudes apoyar. |
| HU-2.1, criterio 1 | Cada solicitud tiene un dictamen técnico factible o no factible, con su motivo. | Cada solicitud tiene un dictamen técnico factible o no factible, con su motivo, expedido como documento PDF con folio y adjunto al expediente. |
| HU-2.2, historia | Como personal de la Unidad Jurídica, quiero dictaminar la documentación legal de cada solicitud y cotejar a su titular con el Listado de Personas Beneficiarias Incumplidas y su predio con los predios con procedimiento o sanción, para que solo se aprueben solicitudes procedentes. | Como personal de la Unidad Jurídica, quiero dictaminar la documentación legal de cada solicitud, revisar que se acredite la propiedad o legal posesión del predio y cotejar a su titular con el Listado de Personas Beneficiarias Incumplidas y su predio con los predios con procedimiento o sanción, para que solo se aprueben solicitudes procedentes. |
| HU-2.2, criterio 1 | Cada solicitud tiene un dictamen jurídico procedente o no procedente, con su motivo. | Cada solicitud tiene un dictamen jurídico procedente o no procedente, con su motivo, expedido como documento PDF con folio y adjunto al expediente. |
| HU-2.2, criterio nuevo | — | Una solicitud cuya propiedad o legal posesión del predio no se acredita (documento a nombre del titular, que ampare la superficie, vigente y sin conflicto) es no procedente. |
| HU-2.3, criterio nuevo | — | Las solicitudes candidatas (en dictamen, por aprobar y en lista de espera, en su orden) y las personas beneficiarias (con su monto y cómo entraron) se consultan en dos vistas separadas. |
| HU-2.4, título | Sesiones de seguimiento | Reasignaciones e incidentes |
| HU-2.4, historia | Como integrante del Comité, quiero tomar acuerdos en las sesiones de seguimiento y asignar cada uno al área que debe cumplirlo, para atender los casos que surgen durante el ejercicio. | Como integrante del Comité, quiero acordar en las sesiones de seguimiento la atención de cada incidente del ejercicio y la reasignación del recurso liberado a la lista de espera, para que el recurso llegue a otra solicitud factible y cada caso tenga un área que lo atienda. |
| HU-2.4, criterios | (1) Cada acuerdo indica a qué expedientes aplica y qué área debe cumplirlo. (2) En PSAHEM existe la instrucción de pago de cada ministración; en PEG, la validación de cada periodo de reportes. | (1) Cada incidente (desistimiento, cancelación, baja, sustitución, caso fortuito, suspensión o reintegro) tiene un acuerdo con su causa, los expedientes a los que aplica y el área que debe atenderlo. (2) En una reasignación o sustitución, la persona beneficiaria que sale queda dada de baja y entra la siguiente solicitud de la lista de espera, en su orden, sin rebasar el recurso liberado. |
| Las 21 historias de M1 a M6, criterio nuevo al final | — | Queda en la base de datos el registro de quién hizo cada acción, con la fecha y la hora y los valores anteriores y nuevos (trazabilidad). |

**Funciones.** M1.4 (aviso de cada faltante con su observación), M2.1 y M2.2 (dictámenes expedidos como documento; M2.2
con la acreditación de la propiedad o legal posesión), M2.3 (vistas separadas de candidatos y de personas
beneficiarias) y M2.4 (reasignaciones e incidentes) dicen lo mismo que sus historias.

**Lo que siguió haciendo el sistema.** La instrucción de pago de PSAHEM y la validación de reportes de PEG dejan de ser
criterio de HU-2.4, pero siguen como acuerdos de seguimiento que dejan constancia, con sus pruebas.

**Cómo se concilió HU-2.4 con HU-6.1 y HU-6.2.** La baja y la reasignación tienen un solo registro en el sistema: lo
que acuerda el Comité directamente (HU-2.4) y lo que propone el área responsable (HU-6.1 y HU-6.2) usan el mismo recurso
liberado, en el orden de la lista de espera, y lo que una propuesta en trámite reasigna no se reasigna dos veces. La
«sustitución» de HU-2.4 (sale la persona beneficiaria y entra la siguiente de la lista de espera) es distinta de la
sustitución de HU-6.1 (la segunda persona beneficiaria continúa en lugar de la titular).

Puntos, roles y sprints, iguales (conviene volver a estimar HU-2.2 y HU-2.4). Se actualizaron `datos/modelo.json`,
`CONTEXTO.md`, la matriz y las páginas de historias del PDF de la propuesta. Con el criterio de trazabilidad, ocho
historias tienen cuatro criterios: en la matriz, que trae tres columnas de criterios, del tercero en adelante van juntos
en «Criterio 3»; en el PDF, las tablas de historias usan una letra un poco menor y se repartieron de otro modo en las
mismas páginas 12 a 15 (el PDF sigue con 26 páginas).

## 19 de noviembre de 2026 · HU-1.2, HU-1.3 y HU-2.2 dicen lo que ya hace su función

**Motivo.** Revisión de las historias contra su función y las pantallas (documento «Historias de usuario e
interfaces»). Tres historias decían menos que su función o mezclaban los dos catálogos del dictamen jurídico. El
sistema ya hacía lo que dicen ahora, así que el código no cambió.

| Historia | Antes | Ahora |
| --- | --- | --- |
| HU-1.2, criterio 1 | Cada requisito del programa, del tipo de persona y de la modalidad está revisado como entregado o faltante. | Cada requisito del programa, del tipo de persona y de la modalidad está revisado como entregado (con su archivo digitalizado), faltante o, si es condicional, no aplica. |
| HU-1.3, historia | Como personal de la Delegación, quiero registrar el polígono del predio levantado en campo, para conocer su ubicación y su superficie real al dictaminar y verificar. | Como personal de la Delegación, quiero registrar el polígono del predio levantado en campo por la Delegación o por el prestador de servicios forestales, para conocer su ubicación y su superficie real al dictaminar y verificar. |
| HU-2.2, historia | Como personal de la Unidad Jurídica, quiero dictaminar la documentación legal de cada solicitud y cotejar a su titular y su predio con el Listado de Personas Beneficiarias Incumplidas, para que solo se aprueben solicitudes procedentes. | Como personal de la Unidad Jurídica, quiero dictaminar la documentación legal de cada solicitud y cotejar a su titular con el Listado de Personas Beneficiarias Incumplidas y su predio con los predios con procedimiento o sanción, para que solo se aprueben solicitudes procedentes. |
| HU-2.2, criterio 2 | Una solicitud cuyo predio o titular está en el Listado de Personas Beneficiarias Incumplidas es no procedente. | Una solicitud cuyo titular está en el Listado de Personas Beneficiarias Incumplidas, o cuyo predio tiene un procedimiento o una sanción, es no procedente. |

Títulos, roles, puntos, sprints, funciones y número de criterios, iguales. Se actualizaron `datos/modelo.json`,
`CONTEXTO.md`, la matriz y las páginas de historias del PDF de la propuesta.

## 18 de noviembre de 2026 · La propuesta entra al repositorio

La carpeta de la propuesta se versiona como `propuesta/`. Cambios al incorporarla:

- El archivo de contexto se llama ahora `CONTEXTO.md`, con redacción neutra en tres frases.
- Las páginas 4 y 6 del PDF de la propuesta (y de su copia en `original/`) se rehicieron con una redacción neutral
  sobre cómo se desarrolla.
- El mapa de la Calculadora perdió una etiqueta `<meta>` sin efecto.

El contenido de las historias no cambió con esto. El detalle está en `original/LEEME.md`.

## 18 de noviembre de 2026 · Historias enfocadas en la acción

**Motivo.** Nota del profesor a la redacción de la HU-1.1: la historia debe enfocarse en su acción.

**Qué cambió en las 26 historias.**

- **Formato.** Pasó de «Como [rol], quiero [lo que desea], por lo que [lo que hace], para [la meta]» a «Como [rol],
  quiero [acción], para [beneficio]». La acción que antes quedaba escondida en «por lo que…» es ahora lo que el rol
  quiere hacer.
- **Ejemplo, HU-2.1.**
  - Antes: «quiero saber qué solicitudes son técnicamente factibles, por lo que elaboro el dictamen técnico y el
    listado preliminar, para proponer al Comité…».
  - Ahora: «quiero elaborar el dictamen técnico de cada solicitud y el listado preliminar, para proponer al
    Comité…».
- **Lo demás no cambió:** títulos, roles, puntos, sprints y funciones siguen igual. Los criterios de aceptación
  siguen igual salvo en la HU-1.1.

**HU-1.1 · Registro de la solicitud**, por indicación del profesor:

| | Antes | Ahora |
| --- | --- | --- |
| Historia | Como personal de la Delegación, quiero que cada solicitud quede asociada a su predio, por lo que registro la solicitud que entrega la persona solicitante, para iniciar el trámite. | Como personal de la Delegación, quiero registrar la solicitud con los datos generales de la persona solicitante, los datos del predio y los datos específicos del programa, para iniciar su trámite. |
| Criterios | (1) Existe una solicitud asociada al predio y se genera su acuse con la fecha y la hora de recepción. (2) El predio está en un municipio que atiende la Delegación. | Se genera un folio único para la solicitud. (único criterio) |

**Lo que siguió haciendo el sistema.** El acuse de recepción y la validación de que el municipio lo atiende la
Delegación dejan de ser criterios, pero el sistema los conserva como reglas del registro, con sus pruebas.

**Cambios en el sistema.**

- El formulario de registro nombra sus secciones como la historia:
  - Datos específicos del programa;
  - Datos del predio;
  - Datos generales de la persona solicitante.
- Una prueba nueva comprueba el folio único: `test_hu_1_1_genera_folio_unico`.

**Archivos de esta carpeta que se actualizaron:**

- `datos/modelo.json`;
- `CONTEXTO.md`, en el formato de historia, en las 26 líneas «Historia» y «Criterios» y en los lineamientos del
  profesor (sección 7);
- `docs/Matriz_funciones_historias_PROBOSQUE.xlsx`, en la hoja «Historias de usuario» (29 celdas);
- `docs/Propuesta_solucion_modular_PROBOSQUE_2026.pdf`, en las páginas 11 a 15 y 21 a 22.
