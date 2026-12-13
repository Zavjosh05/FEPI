# Plan de trabajo de interfaz y procesos · PROBOSQUE 2026

**12 de diciembre de 2026 · W-60 · Plan actualizado para tres máquinas · W-61 · Cada máquina sube sus commits**

Este documento sustituye los órdenes de ejecución anteriores. [PDF actualizado](REVISION_UI_Y_PROCESOS_11_DIC.pdf) · [Revisiones originales de referencia](revision_11_dic/ANTECEDENTES.md) · [Notas sobre el plan](revision_11_dic/NOTAS_SOBRE_EL_PLAN.md) · [Tablero de coordinación](../../AGENTS.md#9-tablero).

**Accesos** · [Tres máquinas](revision_11_dic/TRES_MAQUINAS.md) · [Duplicados y refrendos](#alta) · [Flujo de registro](#registro) · [Decisiones](#p02) · [Frentes de trabajo](#p03) · [Cómo retomar](#p04) · [Orden de entrega](#lote) · [P0](#p05) · [P1](#p08) · [P2](#p11) · [P3](#p14) · [Cierre](#p15) · [Ejemplo de interfaz](#p17) · [Prueba de uso](#p18) · [Verificación](#p19) · [Cobertura de pruebas](#cobertura) · [Índice RU y PX](#p20)

<a id="p01"></a>

## 1. Interfaz y procesos

**Corte del 13 de diciembre** · Rama `mejoras-interfaz-procesos` · D-150 y D-152.

**31 tareas completas, 3 parciales y 17 pendientes.** Se conservan U01 a U51. U33 queda hecha como piloto: falta la prueba de uso con personal (A8).

### Qué cambió desde el corte anterior

| Estado | Tareas | Resultado |
| --- | --- | --- |
| Hecho antes · 15 | U01 a U06, U09, U10, U12, U13, U15, U16, U18, U27 y U40 | Documentos generados, primera visita de MFS, acuses por versión, permisos y recuperación local por cuenta. |
| Hecho · máquinas 1 y 3 · 6 | U14, U17, U20, U22, U23 y U36 | Pruebas en paralelo, portal, permisos por etapa, bandeja, plazos y saldos de planta y pagos. |
| Hecho · máquina 2 · 10 | U07, U08, U11, U19, U24, U25, U33, U49, U50 y U51 | Visita sin terreno previo, perfiles institucionales, devoluciones con respuesta, errores en un solo envío, registro por pasos y continuidad. |
| Parcial · 3 | U26, U28 y U29 | U26 y U28 tienen la entrega .a. U29 ya une núcleo, recepción, pagos y ejecución; falta el cruce de los seis programas (máquina 3). |
| Decisiones aplicadas | A3, A4, A5, A6, A9, A10 y A11 | Aprobadas por Joshua (D-152). Lo que dejan a PROBOSQUE va como supuesto configurable. |
| Siguen abiertas | A1, A2, A7 y A8 | Consecuencias de un incumplimiento, calendario de PEG, borradores y prueba con personal. |

### Por dónde empezar

| Máquina | Primera tarea | Siguiente trabajo independiente |
| --- | --- | --- |
| 1 · Coordinación y operación | Pagos y portal de [U28](#u28).b, [U32](#u32) y [U34](#u34), al definir los cambios comunes | [U43](#u43), [U45](#u45) y [U46](#u46) |
| 2 · Recepción y campo | [U41](#u41) y [U42](#u42) · Recorridos de CC y MFS, cuando cierren U21, U32, U34 y U35 | [U38](#u38) si se aprueba A7 |
| 3 · Bandeja e interfaz | Cierre de [U29](#u29), [U26](#u26).b, [U28](#u28).b y [U35](#u35) | [U21](#u21), ya con U11; [U30](#u30) y [U31](#u31) con A6 |

> **Antes de repartir**
>
> Las tres copias parten de lo último de GitHub en `mejoras-interfaz-procesos`. Consultar el [reparto](#p03), las [entregas](#lote) y los [casos de registro](#registro). Las fichas conservan la evidencia. Las reservas y los relevos se registran en el tablero único y se suben antes de editar.

<a id="p02"></a>

## 2. Decisiones y dependencias

**Preparación** · Las consultas abiertas afectan únicamente a las tareas indicadas.

Las tareas U indican dependencias verificadas. Las consultas A1 y A2 dejan avanzar las correcciones técnicas. En las demás, esperar la respuesta solo para la parte afectada. En U47, el asterisco permite registrar un aplazamiento explícito de U38 o U39 sin marcarlas como hechas.

| Clave | Pregunta que debe resolverse | Quién decide y alcance |
| --- | --- | --- |
| A1 | ¿Qué consecuencias tiene un incumplimiento y quién las determina? Mientras se resuelve, evitar que una contradicción se muestre como cumplimiento pleno o avale el pago. | PROBOSQUE · U04 avanza sin sanción automática. |
| A2 | Confirmar el calendario y la rectificación de envíos previos al CASPEG. Mientras tanto, aplicar el quinto día hábil ya configurable en D-105. Es un supuesto operativo (R-18). | PROBOSQUE · U05 y U13. Aclarar si una corrección tardía conserva la fecha original para el plazo. |
| A3 | ¿Se admite programar sin terreno previo? Se propone recuperar la carga posterior para PS y RHF. La medición oficial sigue reservada al técnico (D-72, D-145 y P-89). | Joshua y PROBOSQUE · U07. Mantener la ruta subir_terreno. **Aprobada el 13-dic (D-152).** |
| A4 | ¿Cómo acredita su representación una dependencia? ¿Qué requisitos generales corresponden a una institución educativa u organización? Usar cada numeral aplicable. | PROBOSQUE · U08. Verificar CC y PSAHEM por separado. **Aprobada el 13-dic (D-152).** |
| A5 | ¿Cuándo se exige otra copia y cuándo basta una aclaración? ¿Quién acepta la aclaración? Conservar la observación original. | PROBOSQUE · U11. Afecta sustitución y reenvío. **Aprobada el 13-dic (D-152).** |
| A6 | ¿Se aprueban la bandeja, el resumen y el registro por pasos? Validar las partes por separado. Agrupar pestañas solo si mejora la prueba de uso. | Joshua · U30, U31, U33 y U37. Anotar el alcance aprobado. **Aprobada el 13-dic (D-152).** |
| A7 | ¿Se almacenan borradores en servidor? Acordar titular, permisos, vigencia, anexos y eliminación antes de persistir datos. | Joshua y cliente · U38. Es opcional. |
| A8 | ¿Hay personal de PROBOSQUE disponible para comparar el uso actual y el propuesto? Preparar casos ficticios equivalentes. | Joshua y cliente · U01 y U39. Registrar si solo hubo ensayo interno. |
| A9 | ¿Qué campos opcionales se dejan de mostrar? PROBOSQUE confirma los que vienen de un formato oficial o de las ROP. Joshua decide los «datos adicionales del sistema». Ningún campo con uso o fundamento se retira sin esa decisión. | Joshua y PROBOSQUE · U25.b. El inventario y las clases A y B avanzan sin esperar. **Aprobada el 13-dic (D-152).** |
| A10 | ¿Qué estados permiten volver a solicitar, qué identifica a un núcleo y cómo se tramitan bajas o sustituciones? Para los demás programas, confirmar qué combinaciones de predio, persona y concepto se admiten. | Joshua y PROBOSQUE · U49.b. Avanzan el reenvío único y la prevención de dos altas activas del mismo guardabosque. **Aprobada el 13-dic (D-152).** |
| A11 | ¿Quién coteja el folio externo, con qué evidencia y hasta dónde avanza mientras se verifica? Tratar por separado los periodos sin digitalizar y los expedientes incompatibles. | Joshua y PROBOSQUE · U51. Avanzan la captura y la identificación del origen. **Aprobada el 13-dic (D-152).** |

> **Decisiones que se mantienen**
>
> U14 conserva los permisos actuales. Cualquier ampliación de lectura histórica exige aprobación aparte. PEG conserva la firma y su guía piloto termina en la primera ministración (G-16 y D-147).

<a id="p03"></a>

## 3. Trabajo en tres máquinas

**Una base y un responsable por archivo** · Cada equipo trabaja en una copia independiente de la misma rama. Los ocho frentes se agrupan por las rutas que comparten.

| Máquina y ficha | Tareas abiertas por frente | Archivos que controla |
| --- | --- | --- |
| 1 · [K](revision_11_dic/frente_K.md) y [Q](revision_11_dic/frente_Q.md) | U17, U39, U43, U47, U48 | Coordinación, pruebas comunes, Docker, integración y documentación general. |
| 1 · [E](revision_11_dic/frente_E.md) y [G](revision_11_dic/frente_G.md) | U22, U36, U45, U46 | Portal, ejecución, pagos y contrato de planta. |
| 2 · [R](revision_11_dic/frente_R.md) | U49 a U51, U08, U11, U24, U25.b, U33, U38, U41 | Registro, servicios de recepción, campos dinámicos y datos de formularios. |
| 2 · [V](revision_11_dic/frente_V.md) | U07, U19.b, U42 | Visita, carga del terreno, mapa y pantallas de campo. |
| 3 · [B](revision_11_dic/frente_B.md) | U14.b, U20, U23, U29, U30, U32 | Núcleo, asignación, avisos, pasos y bandeja. |
| 3 · [I](revision_11_dic/frente_I.md) | U21, U26.b, U28.b, U31, U34, U35, U37, U44 | Base, CSS común, expediente, validación, dictamen y menú. |

### Cómo evitar ediciones cruzadas

La copia de referencia es la rama en GitHub. Cada máquina hace y sube sus propios commits: `git pull --rebase` antes de reservar y antes de subir. Una reserva cuenta cuando está subida. Si no se puede confirmar una cesión, continuar solo en rutas ya reservadas.

Cada equipo actualiza sus propias fichas y pruebas. En bitácora, avance y tablero cada máquina agrega solo sus filas, en el commit de su tarea. Manual, modelos compartidos y migraciones tienen turno individual: reservar, terminar la entrega, subirla y liberar. Ver [rutas, excepciones y entrega por máquina](revision_11_dic/TRES_MAQUINAS.md).

> **Puntos de encuentro**
>
> La máquina 3 entrega U29 antes de que la 1 conecte pagos. La 2 entrega U11 antes de que la 3 haga U21. Para U32 y U34 cada dueño edita solo su módulo. La 3 verifica el conjunto al recibir las entregas. Las reservas caducan únicamente por liberación o relevo registrado.

<a id="p04"></a>

## 4. Pausar y retomar una tarea

**Continuidad** · El último estado útil se guarda mientras se trabaja, incluso si el turno acaba sin aviso.

### Antes de editar

Leer AGENTS.md, el siguiente paso y la última tabla de AVANCE. Revisar git status, git log --oneline -10 y el área. Confirmar rama, dependencias y reserva. Incluir máquina, revisión común y registro breve en la ficha del frente. El detalle adicional es opcional.

| Cuándo guardar | Qué dejar en la ficha de la tarea |
| --- | --- |
| Al reservar | Identidad fija, hora del centro de México, rama, HEAD, rutas propias y cambios previos ajenos. Indicar el primer paso que se va a probar. |
| Al reproducir | Datos ficticios, programa, rol, reloj, resultado esperado y observado. Guardar el comando y nombre exacto de la prueba que confirma el caso. |
| Tras cada cambio | Archivo y función, qué quedó hecho y qué falta. Anotar de inmediato el siguiente paso ejecutable, antes de comenzar otra parte. |
| Al lanzar una prueba | Comando, hora, contenedor o proceso, ubicación de evidencia y cómo comprobar si sigue activo. Al acabar, anotar resultado, duración y pruebas pendientes. |
| Al pausar o cerrar | Actualizar ficha y tablero. Identificar responsable, bloqueo, último commit verificado y rutas todavía sin commit. Al finalizar, añadir evidencia y commit al tablero. |

### Si el turno se corta sin aviso

Leer la última entrada y cotejar git status --short --branch, git diff -- rutas y git diff --cached -- rutas. Revisar también los archivos nuevos y la actividad de pruebas. Si hay un proceso vivo, recuperar el resultado antes de repetirlo. Una salida desconocida sigue por verificar.

El mismo responsable retoma el paso pendiente. Otro necesita traspaso explícito en el tablero. Si el autor no está, dejar mensaje a Joshua para asignar el relevo. No descartar, guardar aparte ni asumir la autoría de cambios sin identificar.

### Ejemplo de relevo en U06

«U06 · CC sin acuse tras completar CC-REQ-10 después de la cita. Revisar revisar_requisito y probar orden inverso. Falta probar plazo». Añadir responsable, hora, rutas, base, prueba y resultado. Guardar antes de esperar para poder continuar incluso si el turno se corta.

> **Cómo cerrar una entrega**
>
> Dividir por historia. Guardar el estado y el próximo paso al cambiar de archivo o de prueba. Al cerrar, registrar el tramo que cubre la prueba, lo que omite y quién verifica ese tramo. En un traspaso, añadir el detalle completo antes de ceder las rutas.

<a id="lote"></a>

## 5. Orden de entrega y dependencias

**Seguir por columna** · Cada celda es una cola. Se puede pasar a otra tarea libre en cuanto tenga sus dependencias cubiertas. No hay que esperar a que termine toda la fila.

| Etapa | Máquina 1 · K/Q/E/G | Máquina 2 · R/V | Máquina 3 · B/I |
| --- | --- | --- | --- |
| Arranque | U17 con el límite ordinario. Después U22. | U49.a reenvío, U49.b PEG. Adelantar el inventario U25.b. | U14.b, U20 y U23. Cerrar U14 para liberar U29. |
| Entregas de base | Acordar con la 3 los datos de U29 para el portal y los pagos. | U50 y U51. Retomar U07, U08 y U11 en cuanto lleguen A3, A4 y A5. | U29, U26.b, U28.b y U35 tras U14. Entregar a la 1 la interfaz de U29 probada. |
| Por dependencia | U36 con U29 integrado. Verificar U22 con los plazos de U23. | U19.b tras U07 y U10. U24 tras U08 y U18. Completar U25.b según A9. | U21 tras U11. Con A6, U30 tras U20, U23 y U29. U31 tras U29. |
| Integración visual | Portal y pagos de U32 y U34. | U33 tras U19, U24, U25, U49 a U51 y A6. Parte de registro de U32 y U34. | U32 tras U30 y U31. U34 tras U28, U31 y U33. U37 tras U31, U32, U34 y A6. |
| Piloto y recorridos | U39 con A8. U43, U45 y U46. | U38 con U33 y A7. U41 y U42. | U44 y comprobación por puesto. |
| Cierre | U47 reúne las entregas y U48 valida el mismo corte. | Entregar matriz de registro y evidencias. | Entregar matriz de permisos y evidencias. |

### Condiciones para avanzar

Las dependencias completas de cada ficha siguen vigentes. Priorizar una P0 desbloqueada al terminar la entrega actual. U38 y U39 pueden aplazarse con motivo explícito. U41 a U46 incluyen las variantes de [registro](#registro) que correspondan al programa.

> **Criterio para integrar**
>
> Una dependencia se libera cuando su commit, probado, está en GitHub y su autor anota el SHA en el tablero. Quien la usa actualiza su copia y corre las pruebas de cruce. Si falla la verificación, detener solo la cadena afectada, conservar la evidencia y mantener libres las demás máquinas.

<a id="p05"></a>

## 6. Preparación y riesgos inmediatos

**P0   /   U01 a U04** · Fijar la base, recuperar la estabilidad de las guías y evitar que la asignación o el acta comuniquen un resultado equivocado.

<a id="u01"></a>

### U01 · Base común y evidencia inicial

**P0** · [Frente K · Coordinación](revision_11_dic/frente_K.md#u01) · **Requiere** autorización de inicio

**Referencias** PX-12 · **Ámbito** `Plan, AGENTS.md y seguimiento`

Joshua define el inicio y la base. D-150 y M-28 confirman mejoras-interfaz-procesos. Mantener la rama autorizada y comprobar la revisión común antes de cada reparto.

**Aceptación.** Registrar rama, commit, responsables y turnos. Medir el uso antes del rediseño con el protocolo de prueba de uso. Si falta A8, distinguir el ensayo interno.

<a id="u02"></a>

### U02 · Quitar la carrera al guardar el contrato

**P0** · [Frente Q · Calidad](revision_11_dic/frente_Q.md#u02) · **Requiere** [U01](#u01)

**Referencias** RU-21 · **Ámbito** `pruebas/e2e/test_guia_{cc,ps,peg}.py`

Esperar el mensaje de guardado y comprobar el identificador de la versión creada antes de cambiar a Jurídica. Revisar el mismo patrón en las demás guías.

**Aceptación.** HU-3.2. Jurídica abre esa versión. Repetir tres veces en serie y en paralelo incluyendo PS antes de PEG. Registrar cada intento sin pausas fijas ni reintentos ocultos.

<a id="u03"></a>

### U03 · Asignar por etapa y unidad

**P0** · [Frente B · Bandeja](revision_11_dic/frente_B.md#u03) · **Requiere** [U01](#u01)

**Referencias** RU-30 · PX-01 · PX-03 · **Ámbito** `nucleo/{asignacion,views,avisos}.py`

En CC, tomar en recepción y enviar a Dirección. Usar expediente, etapa y unidad para mostrar responsable, avisos y contadores. Revisar estados que vuelven por defecto a recepción.

**Aceptación.** HU-8.5. Desaparece de mis pendientes al enviar. Dirección ve una validación sin asignar y puede tomarla. Probar devolución, reenvío y dictámenes técnico y jurídico simultáneos.

<a id="u04"></a>

### U04 · Conciliar el acta con el pago

**P0** · [Frente E · Verificación y pagos](revision_11_dic/frente_E.md#u04) · **Requiere** [U01](#u01)

**Referencias** RU-22 · PX-07 · **Ámbito** `ejecucion/{verificador_campo,verificacion}.py y pagos/solicitudes.py`

Si un compromiso figura como incumplido y sigue sin resolver, conservar la nota, mostrar la discrepancia y evitar que se emita «Cumple» o se avale el pago por omisión. A1 define la consecuencia. No imponer sanciones.

**Aceptación.** HU-8.7, 4.2 y 5.1. Comparar lista, acta y soporte en CC, PS, RHF y PSAHEM, con y sin discrepancia. Mantener el ajuste proporcional válido. Aislar la instrucción del Comité.

<a id="p06"></a>

## 7. Recepción, terreno y plazos

**P0   /   U05 a U08** · Proteger la entrega en plazo y resolver los expedientes que quedan detenidos desde la ventanilla.

<a id="u05"></a>

### U05 · Usar una fecha de corte en PEG

**P0** · [Frente G · Reportes y portal](revision_11_dic/frente_G.md#u05) · **Requiere** [U01](#u01)

**Referencias** RU-23 · PX-08 · **Ámbito** `ejecucion/{obligaciones,reportes}.py y datos/ejecucion.json`

Usar el calendario configurable D-105 en portal, monitoreo, revisión y envío al CASPEG. Sin piloto, no marcar ausencia si el plazo sigue abierto, tampoco en una devolución. A2 queda para confirmar el criterio y rectificar casos previos.

**Aceptación.** HU-4.3 y 8.11. Ajustar ambas pruebas con el código en el mismo commit. Probar 1, 2, 7 y 8 de julio de 2026, otro límite configurado y el modo piloto por separado.

<a id="u06"></a>

### U06 · Emitir un solo acuse al completar

**P0** · [Frente R · Recepción](revision_11_dic/frente_R.md#u06) · **Requiere** [U01](#u01)

**Referencias** RU-24 · PX-03 · **Ámbito** `recepcion/servicios.py y pruebas/test_hu_1_1.py`

En CC, registrar con CC-REQ-10 pendiente y programar visita antes de completar. Separar la verificación documental del estado de la visita para emitir el acuse y controlar el envío.

**Aceptación.** HU-1.1 a 1.3. Probar ambos órdenes de cita y entrega, guardado repetido, límite y día siguiente. Tras aviso de faltantes, impedir el envío sin acuse de recepción válido.

<a id="u07"></a>

### U07 · Recuperar el terreno declarado

**P0** · [Frente V · Visita de campo](revision_11_dic/frente_V.md#u07) · **Requiere** [U01](#u01), A3

**Referencias** RU-25 · PX-02 · **Ámbito** `recepcion/campo.py y pestanas/ubicacion.html`

PS sin polígono y la guía RHF modalidad dos quedan detenidas tras el acuse. Conservar subir_terreno. Ofrecer adjuntar la base faltante y unificar las condiciones de cita, asignación y cola.

**Aceptación.** HU-1.3 y 8.6. Probar las tres entradas con y sin terreno. Recuperar un folio ya creado. Comprobar MFS-FSC, Bosques de Agua y Preservación de Reforestaciones como casos de riesgo.

<a id="u08"></a>

### U08 · Completar requisitos institucionales

**P0** · [Frente R · Recepción](revision_11_dic/frente_R.md#u08) · **Requiere** [U01](#u01), A4

**Referencias** RU-01 · PX-04 · **Ámbito** `reglas/{CC,PSA}.json y datos/textos_requisitos_persona.json`

En diez cruces solo hay cero o un requisito. Identificar los generales por perfil y numeral. Detectar una configuración vacía antes de emitir acuse. Actualizar la ficha pública al cargar reglas.

**Aceptación.** HU-1.1 y 8.1. Contrastar los 92 cruces con la matriz esperada, convenio y representación incluidos. Probar dependencia e institución en CC y PSAHEM de la ficha al envío.

<a id="p07"></a>

## 8. Documentos y periodos válidos

**P0   /   U09 a U12** · Una revisión debe poder comprobar qué se recibió, qué cambió y desde cuándo existe una obligación.

<a id="u09"></a>

### U09 · Revisar los documentos generados

**P0** · [Frente R · Recepción](revision_11_dic/frente_R.md#u09) · **Requiere** [U06](#u06)

**Referencias** RU-02 · PX-02 · **Ámbito** `recepcion/{servicios,views}.py y nucleo/demo.py`

Contrastar los pendientes CC-REQ-02, 05 y 20 con lo realmente generado. Alinear recepción, envío y validación. Distinguir faltantes explícitos de condiciones sin archivo.

**Aceptación.** HU-1.2 y 1.4. Probar Los Ocotes y alta nueva hasta Dirección. Inventariar registros heredados. Si requieren corrección, ensayar reversión y repetición sin duplicados antes de aplicarla.

<a id="u10"></a>

### U10 · Distinguir la primera visita de la corrección

**P0** · [Frente V · Visita de campo](revision_11_dic/frente_V.md#u10) · **Requiere** [U01](#u01)

**Referencias** RU-26 · PX-02 · **Ámbito** `recepcion/servicios.py y recepcion/campo.py`

En MFS-ETF, el ZIP MFS-REQ-17 se vuelve polígono vigente y se exige motivo sin visita previa. Mantenerlo como base declarada. Solo la constancia del técnico fija el levantamiento oficial.

**Aceptación.** HU-1.1, 1.3 y 8.6. Probar asignación y cola con el ZIP de la guía, importar en campo y emitir constancia. El motivo se exige para corregir un levantamiento ya verificado.

<a id="u11"></a>

### U11 · Resolver una devolución con evidencia

**P0** · [Frente R · Recepción](revision_11_dic/frente_R.md#u11) · **Requiere** [U09](#u09), A5

**Referencias** RU-27 · PX-03 · PX-07 · **Ámbito** `recepcion/{forms,servicios}.py y _fila_requisito.html`

CC-REQ-13 se validó con el mismo plano declarado ilegible. Distinguir sustitución y aclaración. Presentar motivo, versión previa y respuesta a quien valida de nuevo.

**Aceptación.** HU-1.4. Enviar solo el estado «Entregado», la misma copia, una nueva y una aclaración autorizada. Comprobar que cada observación tenga resolución trazable antes del reenvío.

<a id="u12"></a>

### U12 · Rechazar meses fuera del contrato

**P0** · [Frente G · Reportes y portal](revision_11_dic/frente_G.md#u12) · **Requiere** [U01](#u01)

**Referencias** RU-12 · RU-28 · PX-10 · **Ámbito** `ejecucion/{comprobaciones,obligaciones,reportes}.py`

Con firma en junio, adjuntar mayo produjo acuse aunque Dirección no puede evaluarlo. Compartir periodos válidos entre captura, adjunto, ventanilla y evaluación, también en el servidor.

**Aceptación.** HU-4.1, 4.3 y 8.11. Probar mes anterior, mes de firma, futuro, repetido y devuelto. El mes ajeno no deja registro ni acuse. Mantener aislado el modo piloto.

<a id="p08"></a>

## 9. Evidencia y permisos

**P1   /   U13 a U16** · Conservar el comprobante correcto y retirar las tareas que la cuenta o el programa no pueden realizar.

<a id="u13"></a>

### U13 · Acreditar la versión entregada

**P1** · [Frente G · Reportes y portal](revision_11_dic/frente_G.md#u13) · **Requiere** [U05](#u05), [U12](#u12)

**Referencias** RU-29 · PX-10 · **Ámbito** `ejecucion/{obligaciones,comprobaciones}.py`

Al editar el reporte de junio del 2 al 3 de julio cambió el archivo, pero el acuse conservó la huella anterior. Distinguir primera entrega y actualización. Calcular el plazo antes de emitir.

**Aceptación.** HU-8.11 y 4.1. Para ambas versiones comparar PDF, fecha, plazo y huella. Preservar el acuse anterior, una obligación y su historial. Repetir tras devolución.

<a id="u14"></a>

### U14 · Ofrecer solo acciones permitidas

**P1** · [Frente B · Bandeja](revision_11_dic/frente_B.md#u14) · **Requiere** [U01](#u01) para .a y [U03](#u03) para .b

**Referencias** RU-03 · RU-04 · PX-05 · **Ámbito** `nucleo/models.py y plantillas de sesiones, cierre y contrato`

U14.a al salir de U01. Ocultar Nueva sesión, Elaborar e Incumplimientos donde los permisos actuales los impiden. U14.b tras U03. Unificar acceso a sesiones, acuerdos, cierre y folios en cada etapa.

**Aceptación.** HU-8.4. Probar los enlaces ofrecidos con la misma cuenta en una prueba separada de P-33. Comprobar destino y acción, también la denegación directa. Sin ampliar permisos ni revelar folios.

<a id="u15"></a>

### U15 · Retirar el oficio sugerido a PEG

**P1** · [Frente E · Verificación y pagos](revision_11_dic/frente_E.md#u15) · **Requiere** [U01](#u01)

**Referencias** RU-32 · PX-02 · **Ámbito** `pagos/{registro,solicitudes}.py`

La acción tras la firma conduce a una pestaña sin formulario. Consultar pide_oficio y los soportes reales. Indicar la cuenta, el reporte, la espera o la intervención del CASPEG según el puesto.

**Aceptación.** HU-5.1. Probar contrato firmado con y sin comprobante. Abrir la acción sugerida y completar el control. Confirmar que el oficio se conserva donde sí corresponde.

<a id="u16"></a>

### U16 · Enviar la revisión de MFS al área correcta

**P1** · [Frente V · Visita de campo](revision_11_dic/frente_V.md#u16) · **Requiere** [U03](#u03)

**Referencias** RU-32 · PX-01 · **Ámbito** `nucleo/asignacion.py y ejecucion/verificador_campo.py`

Una asignación manual por servicio colocó MFS en la lista del verificador sin permitirle registrar. Aplicar la configuración de ejecución al repartir y listar. Conservar la visita técnica inicial.

**Aceptación.** HU-8.5, 8.7 y 4.2. MFS se resuelve en Dirección mediante bitácora, solicitud o plan de auditoría. Comprobar la lista del verificador con un expediente que sí le corresponda.

<a id="p09"></a>

## 10. Pruebas y continuidad del trabajo

**P1   /   U17 a U20** · Aislar los fallos de ejecución y mantener el contexto de una tarea entre pantallas, dispositivos y personas.

<a id="u17"></a>

### U17 · Diagnosticar las caídas en paralelo

**P1** · [Frente Q · Calidad](revision_11_dic/frente_Q.md#u17) · **Requiere** [U02](#u02)

**Referencias** RU-21 · **Ámbito** `pruebas/conftest.py, test_nucleo_volumen.py y P-33`

Medir duración, recursos y salida de P-33 y volumen en paralelo y en serie. Sustituir date.today() de _guia.py por el reloj local del sistema. Medir las guías nuevas y distribuir las más lentas mediante PESADAS.

**Aceptación.** Probar a ambos lados de la medianoche UTC y local. Registrar primera ejecución y repeticiones. Separar pruebas solo con evidencia de mayor fiabilidad. Conservar los límites de consultas.

<a id="u18"></a>

### U18 · Borrar la captura local al salir

**P1** · [Frente R · Recepción](revision_11_dic/frente_R.md#u18) · **Requiere** [U01](#u01)

**Referencias** PX-04 · **Ámbito** `estaticos/js/conservar_formularios.js y salida de sesión`

Una captura fallida puede quedar cinco minutos en el equipo. Eliminar al salir el estado temporal de esa sesión y aislar al usuario siguiente. Excluir secretos y material de firma de la recuperación.

**Aceptación.** HU-1.1. Verificar que se recuperen datos y adjuntos tras un error en la misma sesión. Salir y entrar con otra cuenta en el mismo navegador. Comprobar también la caducidad.

<a id="u19"></a>

### U19 · Mostrar el estado real de la visita

**P1** · [Frente V · Visita de campo](revision_11_dic/frente_V.md#u19) · **Requiere** [U01](#u01) para .a y [U07](#u07), [U10](#u10) para .b

**Referencias** RU-07 · RU-16 · RU-19 · PX-02 · PX-06 · **Ámbito** `recepcion/pasos.py, registrar.html, ubicacion.html y campo_inicio.html`

U19.a tras U01. Nombrar Publicar o Asignar según el modo. Separar visitas abiertas y cerradas, identificar correcciones y motivo. U19.b tras U07 y U10. Distinguir pendiente, en cola, asignada y verificada.

**Aceptación.** HU-1.3 y 8.6. Una cita vacía queda pendiente hasta la publicación real. Comprobar aviso, fecha, responsable y orden por cita. En PEG no debe aparecer la visita.

<a id="u20"></a>

### U20 · Mantener la acción y los filtros

**P1** · [Frente B · Bandeja](revision_11_dic/frente_B.md#u20) · **Requiere** [U03](#u03)

**Referencias** RU-31 · PX-01 · **Ámbito** `nucleo/views.py y _tabla_bandeja.html`

«Tomar» se oculta bajo 1200 px. En escritorio se pierde la búsqueda. Mostrar la acción junto al folio en vista estrecha. Restaurar la lista, el orden y la página sin exponer datos personales.

**Aceptación.** HU-8.5. Probar 390, 768, 1024, 1199 y 1366 px, teclado y táctil. Filtrar por programa y texto, tomar, volver y comprobar responsable y filtros.

<a id="p10"></a>

## 11. Avisos, calendario y validación

**P1   /   U21 a U24** · La primera respuesta debe permitir corregir lo pendiente y distinguir una fecha abierta de una vencida.

<a id="u21"></a>

### U21 · Guiar la validación y el aviso

**P1** · [Frente I · Interfaz](revision_11_dic/frente_I.md#u21) · **Requiere** [U11](#u11)

**Referencias** RU-17 · RU-27 · PX-07 · **Ámbito** `recepcion/templates/recepcion/validar.html y validacion.html`

Mostrar cuántos faltantes se marcaron y por qué no se puede validar. Alternar Validar y Emitir aviso. Abrir la primera observación incompleta y destacar lo sustituido al volver.

**Aceptación.** HU-1.4. Probar cero, uno y varios faltantes, desmarcar y reenviar. Confirmar que el servidor impida decisiones incompatibles aunque el navegador omita el aviso.

<a id="u22"></a>

### U22 · Mostrar la obligación pendiente en el portal

**P1** · [Frente G · Reportes y portal](revision_11_dic/frente_G.md#u22) · **Requiere** [U13](#u13)

**Referencias** RU-12 · PX-08 · PX-10 · **Ámbito** `portal/templates/portal/ y ejecucion/templates/ejecucion/`

Una entrada por obligación con Adjuntar o Llenar aquí. Mostrar periodo solo si aplica y solo meses disponibles. Retirar plazos resueltos y plegar el historial con acuses por versión.

**Aceptación.** HU-4.1 y 8.11. Comparar reporte, depósito y evidencia. Distinguir recibido, en revisión, devuelto y aceptado. Abrir la corrección exacta. Mostrar cuándo se espera el próximo paso.

<a id="u23"></a>

### U23 · Dar el mismo significado a cada plazo

**P1** · [Frente B · Bandeja](revision_11_dic/frente_B.md#u23) · **Requiere** [U03](#u03)

**Referencias** RU-06 · PX-08 · **Ámbito** `nucleo/views.py, _tabla_bandeja.html y _panel_por_vencer.html`

Separar vencidos del indicador de próximos cinco días. Mostrar fecha local, días hábiles o naturales según la regla y texto además de color. Reutilizar el cálculo en expediente, avisos y portal.

**Aceptación.** HU-8.5 y 8.11. Probar vencido, hoy, próximo, en tiempo, sin fecha y cerrado. Incluir inhábiles y cambio de año. Comparar cifras y filas. Completar el cruce con PEG al integrar U05 y U22.

<a id="u24"></a>

### U24 · Devolver todos los errores aplicables

**P1** · [Frente R · Recepción](revision_11_dic/frente_R.md#u24) · **Requiere** [U08](#u08), [U18](#u18)

**Referencias** RU-05 · PX-04 · PX-07 · **Ámbito** `recepcion/{views,formularios_dinamicos}.py y registro_formulario.js`

Una vez definido el perfil, reunir errores base, dinámicos y documentales en orden de pantalla. Distinguir datos inválidos de faltantes admitidos con aviso. Validar al salir sin perder archivos.

**Aceptación.** HU-1.1. Combinar CURP, superficie, calidad «Otro» y documento inválido. Un solo envío muestra los errores pertinentes. Corregir uno conserva los demás campos y adjuntos.

<a id="p11"></a>

## 12. Formularios y menú por puesto

**P2   /   U25 a U28** · Ajustar al programa lo que la persona puede elegir, capturar y consultar. Evitar que una sugerencia sustituya un dato ya válido.

<a id="u25"></a>

### U25 · Adaptar la captura al perfil

**P2** · [Frente R · Recepción](revision_11_dic/frente_R.md#u25) · **Requiere** [U01](#u01) para .a y [U25](#u25).a para .b; A9 solo para retirar campos con fundamento

**Referencias** RU-08 · RU-09 · RU-10 · RU-11 · RU-33 · PX-04 · PX-07 · **Ámbito** `recepcion/forms.py, datos/formularios_programas.json, registrar.html y registro_formulario.js`

U25.a · En PEG preseleccionar las opciones únicas y quitar la cita del título. Llenar el municipio por CP solo si está vacío. Asociar etiquetas a los controles, también en FO-PB-502, segunda persona y Comisariado.

U25.b · [Revisar los campos opcionales](revision_11_dic/CAMPOS_OPCIONALES.md). Clasificar cada uno: condicional, opcional con uso, sin uso ni fundamento, o que debería ser obligatorio. Dejar de mostrar solo los que no tienen uso ni fundamento. Mostrar los condicionales solo cuando aplican y marcarlos obligatorios ahí. Ocultar sin borrar datos guardados. Los demás formularios se inventarían aquí y se ajustan en la tarea que ya toca esa pantalla.

**Aceptación.** HU-1.1. U25.a: cambiar de perfil con HTMX, preservar el municipio editado y comprobar teclado, lector y foco. Mantener D-148. U25.b: cada campo retirado o condicionado deja de aparecer donde no aplica, se exige donde aplica, el servidor lo ignora si llega sin aplicar y el acuse no muestra renglones vacíos. Las siete guías siguen validando. Al integrar U19 y U24, repetir los casos antes de U33.

<a id="u26"></a>

### U26 · Aclarar la convocatoria del Comité

**P2** · [Frente I · Interfaz](revision_11_dic/frente_I.md#u26) · **Requiere** [U01](#u01) para .a y [U14](#u14) para .b

**Referencias** RU-13 · RU-14 · PX-07 · **Ámbito** `dictamen/templates/dictamen/{sesiones,programacion}/`

U26.a tras U01. Activar recurso solo para sesión inmediata y exigir fecha cuando corresponda. U26.b tras U14. Filtrar por programa, tipo y estado. Identificar fecha pasada y acta pendiente sin dar la sesión por celebrada.

**Aceptación.** HU-2.3, 2.4 y 8.10. Cambiar tipo e inmediatez, comprobar campos y rechazo en servidor. Al guardar el acta debe desaparecer el aviso de esa sesión.

<a id="u27"></a>

### U27 · Hacer reconocibles el modelo y la firma

**P2** · [Frente I · Interfaz](revision_11_dic/frente_I.md#u27) · **Requiere** [U01](#u01)

**Referencias** RU-18 · PX-06 · PX-07 · **Ámbito** `contrato/templates/contrato/ y contrato/vistas/firma.py`

Identificar en borradores los marcadores que el sistema sustituirá. Proponer el nombre editable del titular o representante al elegir quién firma. Mantener la credencial de PEG.

**Aceptación.** HU-3.2 y 3.3. Cambiar firmante, revisar sustitución final y probar firma autógrafa y electrónica. Verificar que la sugerencia no altera los cotejos existentes.

<a id="u28"></a>

### U28 · Ordenar el menú por puesto y programa

**P2** · [Frente I · Interfaz](revision_11_dic/frente_I.md#u28) · **Requiere** [U01](#u01) para .a y [U14](#u14), [U15](#u15), [U27](#u27) para .b

**Referencias** RU-15 · PX-05 · **Ámbito** `plantillas/base.html y registros de pagos y contrato`

U28.a tras U01. Distinguir Solicitudes de pago y Revisión de pagos. Ocultar Vales donde no aplica. Mantener Firmas para quien registra o supervisa PEG. U28.b tras U14, U15 y U27. Separar Trabajo y Consultas.

**Aceptación.** HU-8.4. Contrastar roles múltiples, administración, DPF, Delegación y Finanzas. Probar menú desplegable con teclado y validar cada destino y su acción.

<a id="p12"></a>

## 13. Bandeja, expediente y entrega

**P2   /   U29 a U32** · Compartir la misma respuesta sobre qué sigue, mostrarla donde se toma la decisión y confirmar el relevo.

<a id="u29"></a>

### U29 · Calcular qué puede hacer cada persona

**P2** · [Frente B · Bandeja](revision_11_dic/frente_B.md#u29) · **Requiere** [U03](#u03), [U14](#u14)

**Referencias** RU-07 · RU-30 · RU-32 · PX-01 · PX-02 · PX-03 · **Ámbito** `nucleo/pasos.py, nucleo/avisos.py y módulos de cada etapa`

La primera respuesta de los módulos puede ocultar otra tarea válida. Acordar un resultado común con acción, motivo, actor, plazo, impedimento y destino autorizado. Representar trabajos simultáneos.

**Aceptación.** HU-8.5. Comparar tres puestos antes y después del envío y dos dictámenes paralelos. Cada propuesta conduce a un control permitido o explica la espera. Integrar U15, U16 y U19 al verificar cada programa.

<a id="u30"></a>

### U30 · Convertir la bandeja en lista de tareas

**P2** · [Frente B · Bandeja](revision_11_dic/frente_B.md#u30) · **Requiere** [U20](#u20), [U23](#u23), [U29](#u29), A6

**Referencias** RU-06 · RU-30 · RU-31 · PX-01 · **Ámbito** `nucleo/views.py y plantillas de bandeja`

Agrupar en Puedo actuar, Falta asignar y En espera. Integrar avisos, acceso a tareas por lote y vistas de unidad, enviados y búsqueda. Ordenar por vencimiento sin duplicar folios.

**Aceptación.** HU-8.5. Desde sesión nueva y avisos plegados, encontrar y completar la tarea sin URL directa. Comparar latencia y consultas con 36 y 276 solicitudes. Evitar una consulta por folio.

<a id="u31"></a>

### U31 · Mostrar la siguiente acción en el expediente

**P2** · [Frente I · Interfaz](revision_11_dic/frente_I.md#u31) · **Requiere** [U29](#u29), A6

**Referencias** RU-07 · RU-32 · PX-02 · **Ámbito** `recepcion/templates/recepcion/expediente.html`

Encabezar con tarea, causa, responsable, plazo y botón directo. Mantener las consultas disponibles. Si falta otra unidad, explicar la espera dentro del ámbito permitido. Mostrar tareas paralelas.

**Aceptación.** HU-8.5. Comparar resumen y bandeja por etapa. Probar visita, dictámenes, oficio, reporte y devolución. El botón abre el control correcto con el mismo folio.

<a id="u32"></a>

### U32 · Confirmar la entrega entre puestos

**P2** · [Frente B · Bandeja](revision_11_dic/frente_B.md#u32) · **Requiere** [U30](#u30), [U31](#u31)

**Referencias** RU-24 · RU-27 · RU-30 · PX-03 · **Ámbito** `nucleo/avisos.py y plantillas de confirmación por módulo`

Indicar acción guardada, comprobante, destino y plazo al entregar. Ofrecer Volver a resultados y Siguiente de mi lista. En Enviados por mí mostrar solo la información autorizada.

**Aceptación.** HU-8.5. Entregar, devolver y reenviar. La cuenta anterior sale de pendientes y conserva su comprobante. El nuevo puesto encuentra el folio y la tarea. Verificar también un lote.

<a id="p13"></a>

## 14. Registro y decisiones guiadas

**P2   /   U33 a U36** · Mostrar el efecto de una respuesta antes de guardar y conservar el fundamento de cada decisión.

<a id="u33"></a>

### U33 · Probar el registro en cinco pasos

**P2** · [Frente R · Recepción](revision_11_dic/frente_R.md#u33) · **Requiere** [U19](#u19), [U24](#u24), [U25](#u25), [U49](#u49), [U50](#u50), [U51](#u51), A6

**Referencias** RU-05 · RU-08 · RU-09 · RU-10 · RU-11 · PX-04 · **Ámbito** `recepcion/templates/recepcion/registrar.html y registro_formulario.js`

Ordenar perfil y búsqueda previa, persona, predio cuando aplica, documentos y revisión final. Integrar la precarga, el folio externo y el aviso de registro existente. Al cambiar perfil anticipar qué adjuntos dejan de aplicar. Firmar solo al enviar.

**Aceptación.** HU-1.1. Volver y avanzar conserva campos y archivos aplicables. Antes de enviar se distingue aviso de acuse. Validar las siete guías, incluida CC moral. El borrador persistente queda en U38.

<a id="u34"></a>

### U34 · Explicar las acciones en lenguaje de oficina

**P2** · [Frente I · Interfaz](revision_11_dic/frente_I.md#u34) · **Requiere** [U28](#u28), [U31](#u31), [U33](#u33)

**Referencias** RU-09 · PX-06 · **Ámbito** `Plantillas de registro, expediente, portal y contratos`

Poner la instrucción primero, con fundamento desplegable y glosario. Retirar marcas internas de la pantalla operativa sin perder el numeral, las advertencias necesarias ni la trazabilidad.

**Aceptación.** Revisar los textos por puesto con teclado y lector. Probar que el fundamento se puede consultar y sigue coincidiendo con la regla. Repetir el barrido P-33.

<a id="u35"></a>

### U35 · Distinguir elegibilidad y prioridad

**P2** · [Frente I · Interfaz](revision_11_dic/frente_I.md#u35) · **Requiere** [U14](#u14)

**Referencias** PX-07 · **Ámbito** `dictamen/tecnico.py y plantillas de dictamen técnico`

Contar criterios pendientes. Explicar el efecto de cada respuesta antes de guardar. Distinguir impedimentos, puntaje, preferencias e información según D-73. Mantener los motivos exigibles.

**Aceptación.** HU-2.1. Probar un «No» de elegibilidad, otro de preferencia, puntaje y «No aplica». Solo el impedimento correspondiente bloquea el resultado factible. Contrastar con el servidor.

<a id="u36"></a>

### U36 · Explicar el saldo y cada ministración

**P2** · [Frente E · Verificación y pagos](revision_11_dic/frente_E.md#u36) · **Requiere** [U04](#u04), [U15](#u15), [U29](#u29)

**Referencias** RU-22 · RU-32 · PX-02 · PX-03 · PX-07 · **Ámbito** `Plantillas de pagos, verificación y contrato/planta.py`

Mostrar soportes pendientes y acción por ministración. En PS y RHF distinguir saldo del vale. En PSAHEM separar aceptación, remisión, emisión, envío y entrega del cheque.

**Aceptación.** HU-3.4, 5.1 a 5.3. Verificar saldo tras entrega parcial y folio tras cada relevo. La solicitud enviada no puede verse pagada. Explicar la espera si falta instrucción del Comité.

<a id="p14"></a>

## 15. Piloto y ajustes condicionados

**P3   /   U37 a U40** · Medir el efecto antes de ampliar el rediseño. Los borradores persistentes y el acceso a participantes requieren decisiones independientes.

<a id="u37"></a>

### U37 · Probar el mapa antes de agrupar pestañas

**P3** · [Frente I · Interfaz](revision_11_dic/frente_I.md#u37) · **Requiere** [U31](#u31), [U32](#u32), [U34](#u34), A6

**Referencias** PX-09 · PX-11 · **Ámbito** `expediente.html, MATRIZ_PASOS_Y_ACTORES.md y flujo_tramite.json`

Enlazar etapas a la tarea permitida y mostrar requisitos futuros. Probar ayuda breve por puesto e inicio guiado opcional. Ensayar los seis grupos del ejemplo de interfaz solo si persiste la desorientación.

**Aceptación.** Comprobar que funcionen los enlaces anteriores, historial, teclado y teléfono. Comparar hallazgos con U01 y dejar documentado si se conserva la estructura o se aprueba agrupar.

<a id="u38"></a>

### U38 · Evaluar el borrador recuperable

**P3** · [Frente R · Recepción](revision_11_dic/frente_R.md#u38) · **Requiere** [U18](#u18), [U33](#u33), A7

**Referencias** PX-04 · **Ámbito** `Recepción y política de conservación. Diseño condicionado`

Solo con autorización, especificar quién retoma, vigencia, eliminación y acceso a anexos. No guardar credenciales de firma. Si se rechaza, conservar la captura por pasos y anotar el motivo.

**Aceptación.** HU-1.1. Si se aprueba, probar expirar, reanudar con permiso y rechazar otra cuenta. Mantener el borrador fuera del registro oficial. Separar cualquier migración y probar reversión.

<a id="u39"></a>

### U39 · Comparar el uso antes y después

**P3** · [Frente K · Coordinación](revision_11_dic/frente_K.md#u39) · **Requiere** [U21](#u21), [U22](#u22), [U26](#u26), [U30](#u30), [U32](#u32), [U33](#u33), [U35](#u35), [U36](#u36), [U37](#u37), A8

**Referencias** PX-12 · **Ámbito** `Protocolo de prueba de uso y registros sin datos personales`

Repetir con folios equivalentes las tareas medidas al inicio. Recoger errores de interpretación, retrocesos, tiempo activo y ayuda por puesto. Distinguir una prueba interna de una con personal real.

**Aceptación.** Informar resultados por tarea, muestra y dispositivo. Si falta acceso, registrar la prueba externa pendiente y el ensayo interno por separado. Priorizar tropiezos que cambian el resultado.

<a id="u40"></a>

### U40 · Declarar la codificación de la Calculadora

**P3** · [Frente Q · Calidad](revision_11_dic/frente_Q.md#u40) · **Requiere** [U01](#u01)

**Referencias** RU-20 · **Ámbito** `docker/nginx.conf y pruebas/test_nucleo_calculadora.py`

El HTML ya declara UTF-8 y se ve bien en el navegador. Verificar la cabecera de la página servida por Nginx y corregir solo donde corresponda. Mantener intactos los resultados forestales.

**Aceptación.** Integración de M7. Comprobar cabecera y acentos a través de Nginx, sin modificar descargas ni contenido binario. Repetir las pruebas de la Calculadora si cambia su entrega.

<a id="p15"></a>

## 16. Recorridos de CC, MFS, PS y RHF

**Cierre   /   U41 a U44** · Ejecutar cada recorrido cuando estén listos sus requisitos. Usar los controles visibles de cada puesto y conservar el folio.

<a id="u41"></a>

### U41 · CC del faltante al cierre

**Cierre** · [Frente R · Recepción](revision_11_dic/frente_R.md#u41) · **Requiere** [U02](#u02), [U21](#u21), [U32](#u32), [U34](#u34), [U35](#u35), [U36](#u36)

**Referencias** RU-01 · RU-02 · RU-22 · RU-24 · RU-27 · PX-03 · **Ámbito** `pruebas/e2e/test_guia_cc.py`

Desde ventanilla, alternar cita y entrega. Sustituir el plano observado y seguir el mismo folio por acta móvil, segunda solicitud y cierre. Añadir variantes independientes de persona moral e institucional.

**Aceptación.** Contar un acuse tras completar. Comprobar cambio de versión y que no se avale un resultado contradictorio. Comparar cierre en pantalla y estado persistido.

<a id="u42"></a>

### U42 · MFS con entregable en Dirección

**Cierre** · [Frente V · Visita de campo](revision_11_dic/frente_V.md#u42) · **Requiere** [U16](#u16), [U32](#u32), [U33](#u33), [U35](#u35), [U36](#u36)

**Referencias** RU-26 · RU-32 · PX-02 · **Ámbito** `pruebas/e2e/test_guia_mfs.py (nuevo)`

Usar el ZIP ETF, asignar la primera visita, importar el polígono y seguir el expediente por dictámenes y apoyos. Probar aparte FSC sin confundir revisión del entregable con visita de conclusión.

**Aceptación.** Un folio ETF llega al cierre. En ambas modalidades comprobar el entregable aplicable, registro por Dirección, segunda ministración y ausencia de una tarea improcedente de campo.

<a id="u43"></a>

### U43 · PS sin el adjunto opcional

**Cierre** · [Frente Q · Calidad](revision_11_dic/frente_Q.md#u43) · **Requiere** [U02](#u02), [U07](#u07), [U19](#u19), [U32](#u32), [U33](#u33), [U36](#u36)

**Referencias** RU-22 · RU-25 · PX-03 · **Ámbito** `pruebas/e2e/test_guia_ps.py`

Completar la base del predio después de registrar. Seguir el folio por visita, contrato, vale, surtido parcial, verificación, solicitud y cierre. Conservar el caso con polígono inicial.

**Aceptación.** La cola muestra la visita una sola vez. Probar saldo y sobrevivencia, rechazo ante discrepancia sin resolver, soporte válido, pago y cierre. Verificar el cambio a Jurídica.

<a id="u44"></a>

### U44 · RHF con y sin vale

**Cierre** · [Frente I · Interfaz](revision_11_dic/frente_I.md#u44) · **Requiere** [U07](#u07), [U19](#u19), [U32](#u32), [U33](#u33), [U36](#u36)

**Referencias** RU-22 · RU-25 · PX-03 · **Ámbito** `pruebas/e2e/test_guia_rhf.py (nuevo)`

Seguir la guía de modalidad dos desde el acuse y recuperar el terreno. Asignar, surtir y comprobar el apoyo. Comparar con modalidad uno, a la que no corresponde planta.

**Aceptación.** Un folio de modalidad dos llega al cierre con verificación y saldo correctos. En modalidad uno no se ofrece ni exige vale. Probar publicación en cola y asignación directa.

<a id="p16"></a>

## 17. PSAHEM, PEG y cierre integrado

**Cierre   /   U45 a U48** · Revisar los casos especiales y reunir la evidencia del mismo corte. U47 reúne los seis recorridos antes de U48.

<a id="u45"></a>

### U45 · PSAHEM hasta la entrega del cheque

**Cierre** · [Frente E · Verificación y pagos](revision_11_dic/frente_E.md#u45) · **Requiere** [U04](#u04), [U08](#u08), [U14](#u14), [U19](#u19), [U32](#u32), [U33](#u33), [U36](#u36)

**Referencias** RU-01 · RU-03 · RU-22 · PX-03 · **Ámbito** `pruebas/e2e/test_guia_psa.py (nuevo)`

Seguir un folio con instrucción del Comité, aceptación de Finanzas, remisión de Secretaría Técnica y emisión por la Fiduciaria. Probar por separado una instrucción ausente.

**Aceptación.** Exigir soporte válido aun con instrucción. Verificar fechas, acuses y destino al emitir, enviar y entregar. Comprobar cierre y permisos cuando el expediente cambia de unidad.

<a id="u46"></a>

### U46 · PEG con y sin piloto

**Cierre** · [Frente G · Reportes y portal](revision_11_dic/frente_G.md#u46) · **Requiere** [U02](#u02), [U22](#u22), [U32](#u32), [U34](#u34)

**Referencias** RU-12 · RU-23 · RU-28 · RU-29 · RU-32 · PX-10 · **Ámbito** `pruebas/e2e/test_guia_peg.py y prueba anual separada`

Preservar la guía piloto hasta la primera ministración (D-147). Con reloj controlado y piloto apagado, firmar en junio, devolver y corregir un reporte y enviarlo al CASPEG.

**Aceptación.** La guía corta termina en el primer pago. El escenario anual sigue el mismo folio por cuatro ministraciones y cierre. Comparar versión, fecha y evaluación en cada relevo.

<a id="u47"></a>

### U47 · Consolidar documentos y pendientes

**Cierre** · [Frente K · Coordinación](revision_11_dic/frente_K.md#u47) · **Requiere** [U17](#u17), [U26](#u26), [U37](#u37), [U38](#u38)\*, [U39](#u39)\*, [U40](#u40), [U41](#u41), [U42](#u42), [U43](#u43), [U44](#u44), [U45](#u45), [U46](#u46)

**Referencias** Integración · **Ámbito** `Manual, guías, capturas, AVANCE.md y BITACORA.md`

Reunir evidencias, preguntas abiertas y cobertura omitida por los atajos. Conservar A1 y A2 visibles si siguen pendientes. Sincronizar manual, matriz de actores, siete guías, CRUD, capturas y generador.

**Aceptación.** Validar documentos y capturas en el corte integrado. Verificar MODO=validar y SIMULAR=1 en pruebas. Si cambió el modelo, regenerar persistencia. No certificar como aprobados los pendientes.

<a id="u48"></a>

### U48 · Validar la entrega integrada

**Cierre** · [Frente Q · Calidad](revision_11_dic/frente_Q.md#u48) · **Requiere** [U47](#u47)

**Referencias** RU-21 · PX-12 · **Ámbito** `Batería completa, enlaces por rol y verificación de cierre`

Ejecutar la batería en un corte estable. Comparar primer intento y repeticiones. Confirmar pruebas por rol, seis folios navegados y PDF reales antes de entregar. Informar regresiones y tramos sin comprobar.

**Aceptación.** Entregar commit local de referencia, conteos, resultados por programa, riesgos y decisiones pendientes. Con fallos abiertos queda por verificar. La publicación requiere una instrucción de Joshua.

<a id="p17"></a>

## 18. Un folio, un siguiente paso claro

**Experiencia de uso** · Ejemplo propuesto para una solicitud con visita y un documento por completar.

**Con 81 campos visibles en el registro, 12 pestañas y 42 estados en seis etapas, el resumen debe responder cuatro preguntas. ¿Qué sigue? ¿Quién lo hace? ¿Cuándo vence? ¿Qué falta?**

> Delegación  /  Documentación completa
>
> **Falta programar la visita**
>
> El acuse ya está disponible. El terreno declarado está adjunto. Todavía no hay técnico asignado.
>
> **Programar visita** · Ver acuse

| Momento | Qué mostrar | Qué puede hacer |
| --- | --- | --- |
| Recepción incompleta | Falta el plano. Aviso emitido. Mostrar la fecha límite del caso. | Adjuntar el plano o consultar el aviso. |
| Después de completar | Acuse disponible. Visita pendiente. | Elegir técnico o publicar en la cola. |
| En cola | Fecha propuesta y responsable aún por confirmar. | Ver estado. El técnico puede tomar y confirmar la cita. |
| Visita verificada | Constancia disponible. Mostrar impedimentos pendientes, si los hay. | Enviar a Dirección cuando proceda. |
| Recibido en Dirección | Validación sin asignar. La Delegación conserva su comprobante. | Tomar y revisar. Si falta algo, emitir aviso. |
| Documento devuelto | La observación y las versiones se ven juntas. | Sustituir o aclarar según A5. Tras reenviar, ver qué cambió. |

### Qué cambia según el programa

PEG omite la visita y presenta sus reportes por mes. MFS separa la visita inicial de la revisión del entregable. PS y RHF muestran planta cuando aplica. PSAHEM identifica quién tiene el cheque. En CC el acta y los documentos deben coincidir con el soporte de pago.

> **Agrupación para probar en U37**
>
> Resumen, Documentos, Predio y visita, Dictamen y Comité, Contrato y pagos, Ejecución y seguimiento. Mantener Historial accesible y enlazar al paso activo desde la guía de cada puesto.

<a id="p18"></a>

## 19. Cómo saber si el cambio ayuda

**Prueba de uso** · Comparar tareas equivalentes antes de intervenir y después del piloto.

U01 registra la referencia y U39 repite la medición. Dar a cada participante el objetivo y datos ficticios, sin una secuencia de clics. Iniciar con sesión nueva y avisos plegados. Alternar el orden de los casos para reducir el efecto de haberlos practicado.

| Puesto | Consigna de prueba | Señal de éxito |
| --- | --- | --- |
| Ventanilla | Registrar con un faltante, recuperar la captura y completar dentro del plazo. | Distingue aviso y acuse. |
| Ventanilla · Continuidad | Recuperar un expediente, registrar un folio externo e intentar repetir una solicitud. | Identifica el origen y evita duplicar el trámite. |
| Técnico | Localizar una visita, distinguirla de una corrección y confirmar la cita. | Identifica la base y la visita correctas. |
| Dirección y Jurídica | Encontrar un expediente transferido y explicar qué dictamen falta. | Cada puesto actúa en su propia tarea. |
| Secretaría Técnica | Encontrar una sesión pasada y revisar el estado del acta. | Reconoce la acción pendiente y el lote. |
| Persona beneficiaria | Corregir el reporte que se devolvió y localizar el acuse actualizado. | Identifica periodo, versión y fecha. |
| Pagos y verificación | Explicar por qué una ministración está pendiente y quién puede resolverlo. | Distingue solicitud, autorización y pago. |

### Registro mínimo por intento

Anotar tarea, puesto, dispositivo, primer clic, resultado sin ayuda, retrocesos, errores y tiempo activo. Al terminar, preguntar qué quedó registrado y quién sigue. Separar del tiempo activo las esperas de otras áreas. No almacenar nombres ni datos de personas.

Repetir en escritorio y teléfono, incluir teclado y lector de pantalla y comprobar que la información siga disponible sin depender del color, del cursor ni de una notificación que desaparece. Informar cantidades y denominadores por tarea.

> **Meta propuesta para el piloto**
>
> Al menos cuatro de cada cinco intentos por tarea deberían terminar sin ayuda. Ninguna persona debería creer que envió, firmó o pagó algo que sigue pendiente. Si hay menos de cinco intentos, detallar los casos y conservar la limitación.

<a id="p19"></a>

## 20. Qué debe demostrar la entrega

**Verificación** · Referencia histórica del 11 de diciembre. Las cifras de esta tabla son anteriores a W-60.

| Ejecución anterior | Primer intento | Resultado y precaución |
| --- | --- | --- |
| Sin navegador | 975 de 977 en 558 s | Dos procesos cayeron en P-33 y volumen. Causa sin confirmar. |
| Con Chromium | 66 de 68 en 501 s | Fallaron PS y PEG al abrir Jurídica. En la primera revisión fallaron CC y PS. |
| Repetición en serie | 5 de 5 en 554 s | Cuatro afectadas más CC como control. Las 1,045 pasaron al menos una vez. |
| Migraciones y M7 | Migraciones correctas. Calculadora, 79 de 79. | Se comprobó migración desde cero. La Calculadora requirió Chromium disponible. |

Las 21 comprobaciones temporales observaron casos de riesgo. Los 92 cruces verificaron requisitos por modalidad y perfil. Ninguna de esas cifras representa recorridos completos adicionales. La referencia de 1,045 cambia al añadir pruebas.

**Corte del 12 de diciembre.** En la tanda anterior pasaron 1,020 de 1,021 rápidas de primera, 2 de 2 de volumen en serie y 76 de 76 de navegador, con migraciones correctas. U17 sigue abierto. En W-60 se ejecutaron 23 pruebas existentes y las comprobaciones de registro de la sección 23.

### Antes de cerrar una tarea

Para un error, guardar la prueba que falla por la causa prevista y la misma prueba al pasar tras el arreglo. Para un fallo intermitente, conservar la evidencia inicial y el protocolo de repetición. Usar la HU, comprobar usuario, hora local, valores, permisos y cambios de estado.

### Al cerrar un bloque y al integrar

En sistema/ desde WSL, Q reserva la base. Ejecutar la batería normal y conservar primera salida, omisiones y repeticiones. Antes de entregar, repetir con PDF real. Si hay cambios de modelos, comprobar migraciones y regenerar persistencia.

~~~sh
docker compose --profile pruebas run --rm pruebas
docker compose --profile pruebas run --rm -e PDF_REAL=1 pruebas
docker compose --profile pruebas run --rm pruebas python manage.py makemigrations --check --dry-run
~~~

> **Prueba de interfaz de principio a fin**
>
> En U41 a U46, entrar por las pantallas visibles y seguir un folio por programa. Probar cada rol participante con su propia cuenta. Sin estados forzados, vértices ocultos ni URL directas para saltar pasos. Conservar las pruebas rápidas y guías existentes.

<a id="cobertura"></a>

## 21. Detectar lo que una prueba se salta

**Calidad de las pruebas** · Registrar el tramo omitido, el riesgo y la prueba que sí lo recorre. Si falta, dejarlo pendiente de verificación.

En el corte revisado, 5 de 204 llamadas directas a page.goto en los recorridos apuntaban a la bandeja. El conteo mide cómo se abren las páginas. Para comprobar que se encuentra el trabajo, usar preferencias nuevas y localizar cada tarea desde el inicio del puesto.

| Control | Qué puede pasar inadvertido | Prueba o evidencia requerida |
| --- | --- | --- |
| [U04](#u04) · Acta | _flujo_operacion.py impone comprobacion_enviada y solo busca el folio. | Completar la lista móvil y comparar compromisos, notas, acta, resultado y soporte antes de solicitar el pago. |
| [U05](#u05) · Calendario | HU-4.3 exige «No entregó» el 1 de julio mientras HU-8.11 mantiene junio abierto el día 2. | En el mismo commit, alinear ambas pruebas. Con D-105 el día 7 sigue abierto y el 8 ya venció. Probar también un plazo distinto. |
| [U07](#u07) y [U10](#u10) · Mapa | permitir_sin_terreno y la escritura directa de vertices_json evitan los pasos visibles. | Programar desde la pantalla. Dibujar o importar en el mapa del técnico y verificar el polígono y la constancia. |
| [U11](#u11) y [U13](#u13) · Copias | Adjuntar siempre un archivo nuevo o comprobar solo el historial oculta una devolución sin resolver. | Probar el mismo documento, la sustitución y la aclaración. Contrastar fecha y huella de cada versión con su acuse. |
| [U14](#u14) y [U15](#u15) · Acceso | P-33 omite las respuestas distintas de 200. Ocultar el formulario del oficio de PEG deja la sugerencia visible. | Añadir una prueba de enlaces por cuenta. Verificar destino final, permiso y control. Probar aparte rutas restringidas y redirecciones legítimas. |
| [U49](#u49) a [U51](#u51) · Registro | Un folio único no impide duplicar una solicitud. Probar el buscador aislado no acredita la precarga. | Reenvío y concurrencia, recuperación visible, folio externo y cotejo posterior. Probar también el servidor sin JavaScript. |
| [U41](#u41) a [U46](#u46) · Relevos | _guia.py registra por cliente Django. Otros recorridos usan servicios para dictámenes o abren avisos al entrar. | Capturar los datos de la guía por navegador, dictaminar por pantalla y verificar la siguiente cuenta. Conservar las pruebas de plegado. |

> **Preparación de datos y rendimiento**
>
> Revisar los cambios de estado de _flujo_operacion.py, test_recorrido_tropiezos_s2.py, fixtures_m3.py y test_hu_5_1.py. Mantener los preparativos útiles y documentar sus límites. Medir U42, U44 y U45 para distribuir las guías pesadas sin ocultar fallos.

<a id="p20"></a>

## 22. Índice de las dos revisiones

**Trazabilidad** · Cada referencia remite a una tarea de esta edición. Los hallazgos relacionados pueden compartir solución.

| Origen | Tareas | Origen | Tareas |
| --- | --- | --- | --- |
| RU-01 | [U08](#u08), [U41](#u41), [U45](#u45) | RU-23 | [U05](#u05), [U46](#u46) |
| RU-02 | [U09](#u09), [U41](#u41) | RU-24 | [U06](#u06), [U32](#u32), [U41](#u41) |
| RU-03 | [U14](#u14), [U45](#u45) | RU-25 | [U07](#u07), [U43](#u43), [U44](#u44) |
| RU-04 | [U14](#u14) | RU-26 | [U10](#u10), [U42](#u42) |
| RU-05 | [U24](#u24), [U33](#u33) | RU-27 | [U11](#u11), [U21](#u21), [U32](#u32), [U41](#u41) |
| RU-06 | [U23](#u23), [U30](#u30) | RU-28 | [U12](#u12), [U46](#u46) |
| RU-07 | [U19](#u19), [U29](#u29), [U31](#u31) | RU-29 | [U13](#u13), [U46](#u46) |
| RU-08 | [U25](#u25), [U33](#u33) | RU-30 | [U03](#u03), [U29](#u29), [U30](#u30), [U32](#u32) |
| RU-09 | [U25](#u25), [U33](#u33), [U34](#u34) | RU-31 | [U20](#u20), [U30](#u30) |
| RU-10 | [U25](#u25), [U33](#u33) | RU-32 | [U15](#u15), [U16](#u16), [U29](#u29), [U31](#u31), [U36](#u36), [U42](#u42), [U46](#u46) |
| RU-11 | [U25](#u25), [U33](#u33) | PX-01 | [U03](#u03), [U16](#u16), [U20](#u20), [U29](#u29), [U30](#u30) |
| RU-12 | [U12](#u12), [U22](#u22), [U46](#u46) | PX-02 | [U07](#u07), [U09](#u09), [U10](#u10), [U15](#u15), [U19](#u19), [U29](#u29), [U31](#u31), [U36](#u36), [U42](#u42) |
| RU-13 | [U26](#u26) | PX-03 | [U03](#u03), [U06](#u06), [U11](#u11), [U29](#u29), [U32](#u32), [U36](#u36), [U41](#u41), [U43](#u43), [U44](#u44), [U45](#u45) |
| RU-14 | [U26](#u26) | PX-04 | [U08](#u08), [U18](#u18), [U24](#u24), [U25](#u25), [U33](#u33), [U38](#u38) |
| RU-15 | [U28](#u28) | PX-05 | [U14](#u14), [U28](#u28) |
| RU-16 | [U19](#u19) | PX-06 | [U19](#u19), [U27](#u27), [U34](#u34) |
| RU-17 | [U21](#u21) | PX-07 | [U04](#u04), [U11](#u11), [U21](#u21), [U24](#u24), [U25](#u25), [U26](#u26), [U27](#u27), [U35](#u35), [U36](#u36) |
| RU-18 | [U27](#u27) | PX-08 | [U05](#u05), [U22](#u22), [U23](#u23) |
| RU-19 | [U19](#u19) | PX-09 | [U37](#u37) |
| RU-20 | [U40](#u40) | PX-10 | [U12](#u12), [U13](#u13), [U22](#u22), [U46](#u46) |
| RU-21 | [U02](#u02), [U17](#u17), [U48](#u48) | PX-11 | [U37](#u37) |
| RU-22 | [U04](#u04), [U36](#u36), [U41](#u41), [U43](#u43), [U44](#u44), [U45](#u45) | PX-12 | [U01](#u01), [U39](#u39), [U48](#u48) |
| RU-33 | [U25](#u25), [U33](#u33) | RU-34 | [U49](#u49), [U46](#u46) |
| RU-35 | [U50](#u50), [U51](#u51), [U33](#u33) | | |

### Cómo registrar los hallazgos

RU identifica hallazgos y PX propuestas. U18 y U27 cubren dos observaciones sin número. RU-33 recoge la observación de la revisión del cliente sobre campos opcionales que no se necesitan (W-59). RU-34 y RU-35 corresponden a P-110 y P-111 (W-60). Al confirmar cada problema, enlazar su registro previo o tomar el siguiente P libre de toda la bitácora. Reutilizar P-89 para el terreno de PS.

> **Fuentes y vigencia**
>
> En revision_11_dic/, ANTECEDENTES.md conserva ambas revisiones, NOTAS_SOBRE_EL_PLAN.md documenta la lectura posterior y CAMPOS_OPCIONALES.md planea la revisión de RU-33. Este plan sustituye sus órdenes de ejecución. Las reservas y traspasos se publican en AGENTS.md, sección 9.

<a id="alta"></a>

## 23. Registro doble y refrendo

**Evidencia al 12 de diciembre · HU-1.1** · La máquina 2 toma estas tareas antes de [U33](#u33). La máquina 1 comprueba la integración de los seis programas.

En `892d63b`, dos envíos consecutivos de la misma guía por el cliente de Django produjeron dos folios y dos acuses en cada programa. En CC sin ejercicios anteriores, el registro rechazó un folio externo y admitió uno del mismo año. Son hallazgos reproducidos. Las correcciones siguen pendientes.

<a id="u49"></a>

### U49 · Evitar que un segundo envío abra otro expediente

**P0** · [Frente R · Recepción](revision_11_dic/frente_R.md#u49) · **Requiere** [U09](#u09), [U18](#u18) y [U25](#u25).a

**Referencias** RU-34 · P-110 · **Ámbito** `recepcion/{forms,views,servicios}.py, registrar.html y pruebas HU-1.1`

U49.a · Dar identidad al envío y devolver el resultado original ante un reintento. U49.b · Para una captura nueva en PEG, cotejar la CURP normalizada del guardabosque designado con solicitudes activas del ejercicio en todas las delegaciones. Evitar dos altas incluso simultáneas. Separar la selección por núcleo (8.1.2 k). A10 delimita excepciones y los otros programas.

**Aceptación.** HU-1.1. Repetir las seis guías y lanzar dos envíos simultáneos. Un expediente y un solo acuse o aviso, sin duplicar archivos, correos ni personas. En PEG probar otra sesión, otro núcleo, homónimos, sustitución y ratificación de otro año. Mostrar cómo retomar sin revelar expedientes ajenos.

<a id="u50"></a>

### U50 · Buscar el antecedente y recuperar la captura

**P1** · [Frente R · Recepción](revision_11_dic/frente_R.md#u50) · **Requiere** [U49](#u49).a y [U25](#u25).a

**Referencias** RU-35 · P-111 · **Ámbito** `recepcion/antecedentes.py, forms.py, views.py y registro_formulario.js`

Al elegir continuidad, buscar primero dentro del programa y únicamente en años previos. Usar folio o identidad y predio, con la CURP del guardabosque en PEG. Filtrar por permisos. Mostrar año y estado, resolver coincidencias y confirmar el origen antes de precargar todos los datos reutilizables. Comprobar de nuevo al guardar.

**Aceptación.** HU-1.1. Con cero, uno y varios resultados, verificar titular, predio, programa, año y modalidad. Editar sin perder archivos aplicables ni alterar el original. Comparar la captura completa y revisar documentos vigentes. Excluir firmas, credenciales, resoluciones y pagos. Un folio nuevo enlaza al anterior.

<a id="u51"></a>

### U51 · Capturar el folio previo cuando falta el historial

**P1** · [Frente R · Recepción](revision_11_dic/frente_R.md#u51) · **Requiere** [U50](#u50) para integrar. A11 para resolver el cotejo

**Referencias** RU-35 · P-111 · **Ámbito** `recepcion/{forms,servicios,views}.py y registrar.html`

Si falta el histórico, ofrecer «Capturar folio anterior» y año. Guardar procedencia externa y estado «Por verificar». Permitir completar manualmente los demás datos y conservar el folio original. No inventar expedientes previos ni dar por cumplidos requisitos. Un antecedente conocido e incompatible no admite esta vía.

**Aceptación.** HU-1.1. Probar instalación nueva e historial parcial, folio desconocido, año actual o futuro, otro programa, titular distinto y caída del servicio. Cotejar al importar el histórico, registrar quién resolvió y por qué. Comprobar el cambio a alta nueva y que un segundo envío no duplique el folio.

<a id="registro"></a>

## 24. Ventanilla con y sin historial

**Flujo propuesto** · Consultar antes de volver a capturar. Un antecedente encontrado explica el origen de los datos. Su existencia por sí sola no acredita el derecho al apoyo.

| Pantalla | Qué ve y hace la persona en ventanilla |
| --- | --- |
| 1 · Tipo de registro | Elegir programa, ejercicio, perfil y alta o continuidad según las reglas. Buscar por folio o datos mínimos de identidad y predio, aun si la persona no recuerda el folio. |
| 2 · Resultados | Mostrar coincidencias autorizadas con año, estado y predio o núcleo. Confirmar la identidad. Si hay varias, elegir de forma explícita. Ante error de consulta, permitir reintentar. |
| 3 · Recuperar datos | Mostrar el origen y una vista previa de todas las secciones aplicables. Confirmar antes de reemplazar datos escritos. Marcar lo que cambió, caducó o falta actualizar. |
| 3 · Sin historial | Si la instalación carece de ese periodo o tiene carga parcial, capturar un solo folio anterior y año. Conservar el texto, marcar «Por verificar» y permitir la captura manual. |
| 4 · Revisar y enviar | Revalidar identidad, permisos, requisitos, duplicados y antigüedad en servidor. Distinguir el folio nuevo de la referencia anterior. Si ya existe un registro activo, orientar a retomarlo. |

### Qué significa «continuidad» en cada programa

| Programa | Comprobación del antecedente y excepción |
| --- | --- |
| CC | Año inmediato anterior y actividades concluidas. Revisar vigencia y emitir nuevo dictamen jurídico (8.1.1.1 X, 8.1.1.2 X y 10.1 IV). |
| MFS | Sin refrendo general. Conservar la revisión del mismo concepto y el tratamiento del mantenimiento FSC (8.1.1.3 c). |
| PS | Mantenimiento en conceptos II y III. Verificar la plantación y antigüedad aplicable (7.2 y FO-PB-501-A). |
| RHF | Preservación o RFI modalidad 2. Comprobar antigüedad, superficie y PTRFI sin cambios (8.1.1.1 d). |
| PSAHEM | Año inmediato y mismo polígono. Distinguir fondos concurrentes (8.1.1.1 y FO-PB-501-A III a.2). |
| PEG | Ratificación, identidad del guardabosque y escrito del órgano vigente. Distinguir una sustitución (8.1.2 k, 9.4.3 b y 8.2). |

> **Procedencia y trazabilidad**
>
> Contrastar los numerales de `reglas/` y la configuración de `datos/formularios_programas.json`. Conservar el historial de la solicitud previa. Registrar referencia, origen, responsable y fecha de cada cotejo, con acceso restringido y sin datos personales en URL ni registros técnicos.
