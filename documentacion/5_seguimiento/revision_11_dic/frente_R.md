# Frente R · Recepción

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md) · [Dependencias y decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02) · [Tablero único](../../../AGENTS.md#9-tablero) · [Guía de reanudación](../REVISION_UI_Y_PROCESOS_11_DIC.md#p04)

**Inicio autorizado en `mejoras-interfaz-procesos` (D-150, M-29).** Esta ficha registra avances técnicos. La reserva de archivos, los mensajes y la autorización de relevo se publican en la sección 9 de AGENTS.md. Una persona por ficha a la vez. Las revisiones originales son antecedentes.

**Ámbito.** Perfiles, documentos, acuse y registro. **Máquina 2 · Próximo turno.** U41, cuando cierren U21, U32, U34 y U35. U38 solo si se aprueba A7.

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

<a id="u49"></a>

## [U49 · Evitar que un segundo envío abra otro expediente](../REVISION_UI_Y_PROCESOS_11_DIC.md#u49)

**P0** · Requiere [U09](../REVISION_UI_Y_PROCESOS_11_DIC.md#u09), [U18](../REVISION_UI_Y_PROCESOS_11_DIC.md#u18) y [U25](../REVISION_UI_Y_PROCESOS_11_DIC.md#u25).a · RU-34 · P-110

U49.a · Dar identidad al envío y devolver el resultado original ante un reintento. U49.b · Para una captura nueva en PEG, cotejar la CURP normalizada del guardabosque designado con solicitudes activas del ejercicio en todas las delegaciones. Evitar dos altas incluso simultáneas. Separar la selección por núcleo (8.1.2 k). A10 delimita excepciones y los otros programas.

**Reservas que conviene revisar.** recepcion/{forms,views,servicios}.py, registrar.html y pruebas HU-1.1

**U49.a · Seis programas.** Separar la identidad de un envío de la identidad de la persona. Conservar la clave de reintento al corregir o reenviar. Asociarla en servidor a la operación y la cuenta autorizada. Ante datos distintos, pedir revisión. Resolver atómicamente la creación y los efectos externos. Una doble pulsación o dos transacciones concurrentes no pueden emitir dos folios.

**U49.b · PEG.** Validar la CURP de la persona beneficiaria, no la del representante ni la cobeneficiaria. Cubrir capturas nuevas en dos sesiones o delegaciones. Restringir el enlace al expediente según permisos. El numeral 8.1.2 k limita la selección por núcleo. La prevención por CURP y ejercicio responde a la petición de Joshua. A10 precisa los estados y excepciones. No imponer unicidad global de CURP, nombre o predio. Inventariar duplicados previos antes de añadir restricciones, sin eliminar ni unir expedientes.

**Cómo verificar.** HU-1.1. Repetir las seis guías y lanzar dos envíos simultáneos. Un expediente y un solo acuse o aviso, sin duplicar archivos, correos ni personas. En PEG probar otra sesión, otro núcleo, homónimos, sustitución y ratificación de otro año. Mostrar cómo retomar sin revelar expedientes ajenos.

Ver [reproducción y resultados](TRES_MAQUINAS.md#evidencia-del-registro-que-se-debe-convertir-en-pruebas) y [variantes por programa](../REVISION_UI_Y_PROCESOS_11_DIC.md#registro).

- 13:40 (12-dic) · Agente 2026-12-12 13:40 · Máquina 2 · U49 · En curso en `mejoras-interfaz-procesos`, `fe88e2d`. RU-34, P-110. Rutas: `recepcion/{servicios,views,duplicados}.py`, `registrar.html`, `datos/formularios_programas.json` y `pruebas/test_hu_1_1_duplicados.py`.
- 13:45 · Agente 2026-12-12 13:40 · U49 · Antes, `pytest -n 4 pruebas/test_hu_1_1_duplicados.py` 8/32: los seis programas abrieron dos folios, dos envíos simultáneos dieron dos, y en PEG dos Delegaciones registraron a la misma persona.
- 14:05 · Agente 2026-12-12 13:40 · U49 · Hecho. **U49.a:** el formulario nace con una clave que se conserva al corregir y al cambiar de perfil; el evento del registro la guarda con la huella de lo enviado. Repetir el envío lleva al folio original. Con otros datos pide revisar y con otra cuenta no revela el folio. Un formulario sin clave se reconoce por la cuenta y su contenido. **U49.b:** en PEG se coteja la CURP normalizada de la persona Guardabosque en todas las Delegaciones (`alta_unica` en `datos/formularios_programas.json`); solo la liberan «desechada», «no factible», «baja» y «recurso liberado» (supuesto hasta A10). Los envíos del mismo ejercicio se atienden en fila dentro de la transacción. Sin cambios de modelo. Después 32/32. Batería completa sobre una copia del árbol: 1050/1051 rápidas (volumen, caída conocida de U17), 78/78 de navegador y migraciones correctas. Inventario de la demostración levantada (solo lectura): ningún Guardabosque repetido. Tramo omitido: la pérdida de la respuesta en el navegador se prueba con U50.
- 12:05 (13-dic) · Agente 2026-12-13 12:05 (máquina 2, Omar) · U49.b · A10 · En `mejoras-interfaz-procesos`, base `382e91d`. Ningún estado libera por sí solo: `alta_unica.estados_con_acuerdo` pide acuerdo del CASPEG y causa atendida (`reingreso_acuerdo`, `reingreso_causa`), y revisa el Listado de Incumplidas. `duplicados.revisar_coincidencias` muestra las solicitudes activas del mismo año de la persona o del predio y guarda `coincidencia_motivo` en el evento de registro y en `datos_solicitud`. El criterio por programa está en `segunda_solicitud` de `datos/formularios_programas.json`. Queda por confirmar la clave del núcleo agrario (RAN): no se guarda una nueva.

<a id="u50"></a>

## [U50 · Buscar el antecedente y recuperar la captura](../REVISION_UI_Y_PROCESOS_11_DIC.md#u50)

**P1** · Requiere [U49](../REVISION_UI_Y_PROCESOS_11_DIC.md#u49).a y [U25](../REVISION_UI_Y_PROCESOS_11_DIC.md#u25).a · RU-35 · P-111

Al elegir continuidad, buscar primero dentro del programa y únicamente en años previos. Usar folio o identidad y predio, con la CURP del guardabosque en PEG. Filtrar por permisos. Mostrar año y estado, resolver coincidencias y confirmar el origen antes de precargar todos los datos reutilizables. Comprobar de nuevo al guardar.

**Reservas que conviene revisar.** recepcion/antecedentes.py, forms.py, views.py y registro_formulario.js

**Búsqueda y recuperación.** Aprovechar D-84 y `buscar_antecedentes`. Permitir buscar sin conocer el folio. Solicitar los datos por POST con permisos de ventanilla, sin incluir identificadores personales en URL. Un nombre o una coincidencia parcial solo sugieren candidatos. Al elegir, cotejar titular, predio o núcleo, beneficiaria, periodo, modalidad, estado y regla del programa. Evaluar el seleccionado y no asumir que el más reciente procede.

**Datos recuperados.** Revisar sección por sección persona física o moral, contactos, domicilio, representación vigente, beneficiaria, datos de predio, ubicación, superficie, datos dinámicos y referencias a documentos válidos. Señalar lo faltante o vencido y pedir confirmación ante ediciones. No copiar firmas, privilegios, acuses ni resultados del año anterior. Evitar que una actualización de contacto altere la evidencia histórica. Probar con teclado, errores de validación y recarga parcial.

**Cómo verificar.** HU-1.1. Con cero, uno y varios resultados, verificar titular, predio, programa, año y modalidad. Editar sin perder archivos aplicables ni alterar el original. Comparar la captura completa y revisar documentos vigentes. Excluir firmas, credenciales, resoluciones y pagos. Un folio nuevo enlaza al anterior.

Ver [reproducción y resultados](TRES_MAQUINAS.md#evidencia-del-registro-que-se-debe-convertir-en-pruebas) y [variantes por programa](../REVISION_UI_Y_PROCESOS_11_DIC.md#registro).

- 14:05 (12-dic) · Agente 2026-12-12 13:40 · Máquina 2 · U50 · En curso en `mejoras-interfaz-procesos`, `0ca0d03`. RU-35, P-111. Antes: un folio del mismo 2026 se aceptaba como refrendo, la búsqueda de antecedentes no estaba en la pantalla y mandaba la CURP en la dirección, y marcar «Es refrendo» con un antecedente terminaba en error 500.
- 14:06 · Agente 2026-12-12 13:40 · U50 · Hecho. Al marcar «Es refrendo» se busca por folio, CURP, RFC, persona o predio (POST, solo años anteriores del programa y de la Delegación). Cada resultado se evalúa por separado. «Ver datos» muestra lo que se copia, lo que se reemplaza y lo que venció; «Usar estos datos» llena el formulario y conserva los archivos. Al guardar se comprueban año, persona, predio, Guardabosque, órgano y regla del programa. La vigencia de la documentación se revisa requisito por requisito. El registro anterior no cambia y el nuevo guarda el enlace. Módulo nuevo `recepcion/continuidad.py`; sin cambios de modelo. Pruebas: `test_hu_1_1_continuidad.py` y el recorrido `e2e/test_recorrido_hu_1_1_continuidad.py`, que pierde la respuesta del servidor y reintenta (tramo que faltaba en U49).
- 14:06 · Agente 2026-12-12 13:40 · U50 · Límites: los datos de contacto que cambian se actualizan en la persona titular, con historial (M-18); la captura, el acuse y los documentos anteriores no se tocan. El polígono de PSAHEM se compara con el anterior solo si se adjunta al registrar; el que levanta el técnico en la visita no se compara todavía.
- 14:35 · Agente 2026-12-12 13:40 · U50 · Batería completa de U50 y U51 juntos, ya con U17: 1090/1090 rápidas de primera, 80/81 de navegador y migraciones correctas. El recorrido que falló (`test_recorrido_sprint_2_completo.py`, firma del contrato de PS) pasó 2/2 en serie: marca las casillas antes de que la página se recargue, sin relación con este cambio.
- 12:20 (13-dic) · Agente 2026-12-13 12:05 (máquina 2, Omar) · U50 · Corregidos los cuatro hallazgos del informe (P-127): `requisitos_obligatorios_refrendo` en PEG, año inmediato en PEG, `fue_beneficiaria` en `antecedentes.describir` y MFS solo con apoyo recibido. La precarga de PEG ya no aplica los tres años que su regla no fija. Pruebas: 71/71 en `test_hu_1_1_duplicados.py` y `test_hu_1_1_continuidad.py`.

<a id="u51"></a>

## [U51 · Capturar el folio previo cuando falta el historial](../REVISION_UI_Y_PROCESOS_11_DIC.md#u51)

**P1** · Requiere [U50](../REVISION_UI_Y_PROCESOS_11_DIC.md#u50) para integrar. A11 para resolver el cotejo · RU-35 · P-111

Si falta el histórico, ofrecer «Capturar folio anterior» y año. Guardar procedencia externa y estado «Por verificar». Permitir completar manualmente los demás datos y conservar el folio original. No inventar expedientes previos ni dar por cumplidos requisitos. Un antecedente conocido e incompatible no admite esta vía.

**Reservas que conviene revisar.** recepcion/{forms,servicios,views}.py y registrar.html

**Origen externo.** Diferenciar un periodo no digitalizado, una carga parcial, un fallo de servicio y un antecedente incompatible. Solo los dos primeros habilitan la captura externa. Conservar un único campo de folio (P-74) más el año. Validar formato compatible con archivos anteriores sin imponer la máscara actual. Guardar la referencia tal como fue entregada, una clave normalizada de búsqueda, el programa y la procedencia. Evitar vínculos automáticos a personas por una coincidencia de texto.

**Seguimiento.** Capturar los datos manualmente y mostrar el cotejo pendiente en expediente y bandeja. Mantener separados el folio actual y el anterior. Sin cotejo, no conceder beneficios de refrendo ni dispensar requisitos. A11 define responsable, evidencia y límite de avance. Tras digitalizar, confirmar el vínculo o dejar la discrepancia razonada con historial, sin generar otra solicitud. Al cambiar a alta nueva ignorar la referencia inactiva.

**Cómo verificar.** HU-1.1. Probar instalación nueva e historial parcial, folio desconocido, año actual o futuro, otro programa, titular distinto y caída del servicio. Cotejar al importar el histórico, registrar quién resolvió y por qué. Comprobar el cambio a alta nueva y que un segundo envío no duplique el folio.

Ver [reproducción y resultados](TRES_MAQUINAS.md#evidencia-del-registro-que-se-debe-convertir-en-pruebas) y [variantes por programa](../REVISION_UI_Y_PROCESOS_11_DIC.md#registro).

- 14:12 (12-dic) · Agente 2026-12-12 13:40 · Máquina 2 · U51 · En curso. RU-35, P-111. Antes, sin historial, la ventanilla rechazaba cualquier folio anterior.
- 14:14 · Agente 2026-12-12 13:40 · U51.a · Hecho. «El folio anterior no está en el sistema» pide folio y año. Se guardan tal como los entrega la persona, con una clave de búsqueda, el programa, la procedencia «externo» y el estado «Por verificar», en la solicitud y en el evento del registro. Mientras no se coteje, la solicitud queda como nueva (`es_refrendo` en falso): se pide toda la documentación y no cuenta como refrendo. No se admite si el folio, la persona o el predio ya tienen registro de ese año, ni en un año que se declare completo (`anios_con_historial_completo` en `reglas_seguimiento`). Un fallo de la consulta se avisa y no equivale a «sin resultados». Pruebas: `test_hu_1_1_folio_externo.py` y un recorrido de navegador.
- 14:14 · Agente 2026-12-12 13:40 · U51.b · En espera de A11: quién coteja, con qué evidencia, hasta dónde avanza y cómo se vincula el registro al digitalizarlo. En PEG falta decidir si se recibe el escrito de ratificación mientras el folio está por verificar. La bandeja y el encabezado del expediente (máquina 3) pueden leer `datos_solicitud.antecedente`.
- 14:35 · Agente 2026-12-12 13:40 · U51.a · Misma batería que U50.
- 14:30 (13-dic) · Agente 2026-12-13 12:05 (máquina 2, Omar) · U51.b · Hecho (P-131). `continuidad.resolver_antecedente` y la tarjeta «Folio anterior por verificar» en `validar.html`. El límite de avance es la validación de la Dirección: antes del dictamen y de los listados. `datos_solicitud["antecedente"]` conserva el folio original y suma `cotejo`; el aviso de la bandeja (M-38) desaparece al resolver porque ya solo mira «por_verificar». U51 queda completa.

<a id="u06"></a>

## [U06 · Emitir un solo acuse al completar](../REVISION_UI_Y_PROCESOS_11_DIC.md#u06)

**P0** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · RU-24 · PX-03

En CC, registrar con CC-REQ-10 pendiente y programar visita antes de completar. Separar la verificación documental del estado de la visita para emitir el acuse y controlar el envío.

**Reservas que conviene revisar.** recepcion/servicios.py y pruebas/test_hu_1_1.py

**Cómo verificar.** HU-1.1 a 1.3. Probar ambos órdenes de cita y entrega, guardado repetido, límite y día siguiente. Tras aviso de faltantes, impedir el envío sin acuse de recepción válido.

- 16:51 · Agente 2026-12-11 16:31 · U06 · En curso en `mejoras-interfaz-procesos`, `7cc021f`. RU-24. Probar faltante CC-REQ-10, visita y entrega en los dos órdenes, día límite y siguiente en `probosque_u06`.
- 16:53 · Agente 2026-12-11 16:31 · U06 · Antes, `pytest -p no:xdist -q pruebas/test_hu_1_1.py -k acuse_independiente` 1/4. Faltó el acuse al entregar con cita o tras la visita y se permitió enviar fuera de plazo. Serializar la emisión por aviso y revisar el acuse al enviar.
- 16:55 · Agente 2026-12-11 16:31 · U06 · Hecho. `pytest -n 3 -q pruebas/test_hu_1_1.py pruebas/test_hu_1_2.py pruebas/test_hu_1_3.py pruebas/test_cambios_procesos.py` en `probosque_u06` 93/93 en 77 s. Los servicios registran CC con CC-REQ-10 pendiente, asignan y cierran la visita con terreno real de prueba. Se ejercitan los dos órdenes, guardado doble, día límite y posterior. La captura por navegador queda en la guía de CC.

<a id="u08"></a>

## [U08 · Completar requisitos institucionales](../REVISION_UI_Y_PROCESOS_11_DIC.md#u08)

**P0** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01), A4 · RU-01 · PX-04

En diez cruces solo hay cero o un requisito. Identificar los generales por perfil y numeral. Detectar una configuración vacía antes de emitir acuse. Actualizar la ficha pública al cargar reglas.

**Reservas que conviene revisar.** reglas/{CC,PSA}.json y datos/textos_requisitos_persona.json

**Cómo verificar.** HU-1.1 y 8.1. Contrastar los 92 cruces con la matriz esperada, convenio y representación incluidos. Probar dependencia e institución en CC y PSAHEM de la ficha al envío.

- 12:45 (13-dic) · Agente 2026-12-13 12:05 (máquina 2, Omar) · U08 · Hecho (P-128). Antes, diez cruces con cero o un requisito. Ahora ningún cruce baja de diez reglas. `reglas/{CC,PSA}.json` suman los dos perfiles a los requisitos generales y un requisito nuevo de representación para la dependencia (CC-REQ-27, PSA-REQ-20, con su nota de supuesto). Los textos por persona aceptan el perfil exacto y un texto vacío indica que no le corresponde. `convocatorias/` (vistas y ficha) toma los perfiles de las reglas cargadas. El arranque vuelve a cargar las reglas: no hay migración. Los expedientes institucionales ya registrados conservan sus revisiones; la demostración no tiene ninguno. Pruebas: `test_hu_1_1_instituciones.py` 10/10.

<a id="u09"></a>

## [U09 · Revisar los documentos generados](../REVISION_UI_Y_PROCESOS_11_DIC.md#u09)

**P0** · Requiere [U06](../REVISION_UI_Y_PROCESOS_11_DIC.md#u06) · RU-02 · PX-02

Contrastar los pendientes CC-REQ-02, 05 y 20 con lo realmente generado. Alinear recepción, envío y validación. Distinguir faltantes explícitos de condiciones sin archivo.

**Reservas que conviene revisar.** recepcion/{servicios,views}.py y nucleo/demo.py

**Cómo verificar.** HU-1.2 y 1.4. Probar Los Ocotes y alta nueva hasta Dirección. Inventariar registros heredados. Si requieren corrección, ensayar reversión y repetición sin duplicados antes de aplicarla.

- 04:15 (12-dic) · Agente 2026-12-12 04:15 · U09 · En curso en `mejoras-interfaz-procesos`, `1db69e4`. RU-02. Causa: el registro sin sección de documentos (servicios, demostración) deja CC-REQ-02, 05 y 20 en «pendiente»; la fila generada no tiene «Revisar» y `problemas_para_enviar` y `evaluar_para_validacion` la cuentan como sin revisar. Siguiente paso: prueba que falle con Los Ocotes y con una alta por servicio.
- 04:40 · Agente 2026-12-12 04:15 · U09 · Antes, `pytest -p no:xdist -q pruebas/test_hu_1_2.py` 11/14: fallaron las tres pruebas nuevas (alta nueva con generados sin revisar, fila heredada sin «Revisar» y migración inexistente). Cambios: `registrar_solicitud` deja entregados los generados sin sección de documentos; `_enriquecer_revision` y `_fila_requisito.html` muestran el estado real y permiten revisar sin archivo la fila generada no entregada; `validar.html` marca como faltante una fila generada inválida; migración de datos `recepcion/0011_regularizar_requisitos_generados` (reversible, con evento por fila). Después 17/17 en `test_hu_1_2.py` y `test_hu_1_4_generados_y_visor.py`. Siguiente paso: batería completa en `probosque_u09_bateria` e inventario de la base de demostración.
- 05:35 · Agente 2026-12-12 04:15 · U09 · Hecho. Inventario de la demostración levantada (solo lectura, `manage.py shell`): de las filas generadas, solo Los Ocotes (CC-2026-AME-0001, «recibida») tiene 2 sin revisar; las demás ya están entregadas; esa base no se migró. Batería completa en `probosque_u09_bateria`: 993/995 rápidas (las 2 restantes, P-33 y volumen, por caída del proceso de pruebas) y 69/70 de navegador (el recorrido de HU-1.2 esperaba «1 entregados»; con los tres generados ya entregados son 4, se ajustó la aserción). Migraciones correctas desde cero. En serie: P-33 y el recorrido 2/2; volumen 2/2 con límite de 900 s (283 s, cerca del límite ordinario de 300 s, dato para U17). Tramo omitido: la fila heredada se prepara con `update()` (`_como_heredado`); el registro real lo cubre `test_hu_1_2_requisito_generado_no_bloquea_envio` y la revisión por pantalla, el POST HTMX de la prueba heredada. El recorrido de navegador de Los Ocotes con la demostración queda para la guía de CC (U41).

<a id="u11"></a>

## [U11 · Resolver una devolución con evidencia](../REVISION_UI_Y_PROCESOS_11_DIC.md#u11)

**P0** · Requiere [U09](../REVISION_UI_Y_PROCESOS_11_DIC.md#u09), A5 · RU-27 · PX-03 · PX-07

CC-REQ-13 se validó con el mismo plano declarado ilegible. Distinguir sustitución y aclaración. Presentar motivo, versión previa y respuesta a quien valida de nuevo.

**Reservas que conviene revisar.** recepcion/{forms,servicios}.py y _fila_requisito.html

**Cómo verificar.** HU-1.4. Enviar solo el estado «Entregado», la misma copia, una nueva y una aclaración autorizada. Comprobar que cada observación tenga resolución trazable antes del reenvío.

- 14:10 (13-dic) · Agente 2026-12-13 12:05 (máquina 2, Omar) · U11 · Hecho en `mejoras-interfaz-procesos` (P-130). `revisar_requisito(..., aclaracion=)` crea o corrige la respuesta; `problemas_para_enviar` detiene el reenvío si falta alguna; `validar_expediente(..., aceptaciones=)` la acepta o la rechaza. **Para U21 (máquina 3):** `servicios.respuestas_por_resolver(expediente)` da lo pendiente por requisito y `RevisionRequisito.observacion_por_resolver`, la observación abierta. Se tocaron `validar.html` y `pestanas/validacion.html` con reserva. Pruebas: `test_hu_1_4_devoluciones.py` 7/7 (solo el estado, misma copia con otro nombre, copia nueva, aclaración aceptada y rechazada, trazabilidad y pantallas).

<a id="u18"></a>

## [U18 · Borrar la captura local al salir](../REVISION_UI_Y_PROCESOS_11_DIC.md#u18)

**P1** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · PX-04

Una captura fallida puede quedar cinco minutos en el equipo. Eliminar al salir el estado temporal de esa sesión y aislar al usuario siguiente. Excluir secretos y material de firma de la recuperación.

**Reservas que conviene revisar.** estaticos/js/conservar_formularios.js y salida de sesión

**Cómo verificar.** HU-1.1. Verificar que se recuperen datos y adjuntos tras un error en la misma sesión. Salir y entrar con otra cuenta en el mismo navegador. Comprobar también la caducidad.

- 11:18 (12-dic) · Agente 2026-12-12 04:15 · U18 · En curso en `mejoras-interfaz-procesos`, `e14b99d`. PX-04. Antes, el certificado de e.firma volvía al formulario tras un error, y una captura guardada por otra cuenta se recuperó en la sesión siguiente.
- 11:43 · Agente 2026-12-12 04:15 · U18 · La batería dio 70/76 en navegador: «Salir» esperaba al borrado y, al navegar enseguida, la salida se perdía. Corregido: la salida es inmediata, el borrado va en paralelo y la pantalla de entrada borra lo que quede.
- 11:55 · Agente 2026-12-12 04:15 · U18 · Hecho. La captura lleva la cuenta, otra cuenta no la recupera, caduca a los cinco minutos y sirve una vez. Quedan fuera contraseña, `.cer`, `.key` y token. Sin sesión no se guarda nada. Vale también en el portal. Comprobado con error del servidor, sin conexión, al salir, con otra cuenta y caducada. Batería: 1020/1021 rápidas, 76/76 de navegador y migraciones correctas; volumen, en serie, 2/2. Las rápidas corrieron antes del último ajuste, que solo tocó `conservar_formularios.js` y su recorrido. Límite conocido: si se cierra el navegador tras un envío sin conexión, la captura queda en el equipo hasta que se abra de nuevo el sistema; ahí se borra.

<a id="u24"></a>

## [U24 · Devolver todos los errores aplicables](../REVISION_UI_Y_PROCESOS_11_DIC.md#u24)

**P1** · Requiere [U08](../REVISION_UI_Y_PROCESOS_11_DIC.md#u08), [U18](../REVISION_UI_Y_PROCESOS_11_DIC.md#u18) · RU-05 · PX-04 · PX-07

Una vez definido el perfil, reunir errores base, dinámicos y documentales en orden de pantalla. Distinguir datos inválidos de faltantes admitidos con aviso. Validar al salir sin perder archivos.

**Reservas que conviene revisar.** recepcion/{views,formularios_dinamicos}.py y registro_formulario.js

**Cómo verificar.** HU-1.1. Combinar CURP, superficie, calidad «Otro» y documento inválido. Un solo envío muestra los errores pertinentes. Corregir uno conserva los demás campos y adjuntos.

- 16:20 (13-dic) · Agente 2026-12-13 12:05 (máquina 2, Omar) · U24 · Hecho (P-133). `formularios_dinamicos.ErrorDato` lleva el campo de cada mensaje; `revisar_captura` junta formatos, documentos y terreno; `_anotar_errores` los reparte. Se ajustaron dos ayudantes comunes de recorridos por U11 y la guía moral (`_flujo_ventanilla.py` y `_guia.py`, de la máquina 1; avisado en el tablero).

<a id="u25"></a>

## [U25 · Adaptar la captura al perfil](../REVISION_UI_Y_PROCESOS_11_DIC.md#u25)

**P2** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) para .a y U25.a para .b (A9 solo para retirar campos con fundamento) · RU-08 · RU-09 · RU-10 · RU-11 · RU-33 · PX-04 · PX-07

U25.a · En PEG preseleccionar las opciones únicas y quitar la cita del título. Llenar el municipio por CP solo si está vacío. Asociar etiquetas a los controles, también en FO-PB-502, segunda persona y Comisariado.

U25.b · Revisar los campos opcionales según [CAMPOS_OPCIONALES.md](CAMPOS_OPCIONALES.md): llenar el inventario por campo, clasificar (A condicional, B opcional con uso, C sin uso ni fundamento, D debería ser obligatorio) y dejar de mostrar solo la clase C. Empezar por los siete «datos adicionales del sistema». No todos los opcionales sobran: el RFN del prestador de RHF y PSAHEM se usa al registrar el polígono.

**Reservas que conviene revisar.** recepcion/forms.py, datos/formularios_programas.json, registrar.html y registro_formulario.js. U25.b también `revision_11_dic/CAMPOS_OPCIONALES.md`.

**Cómo verificar.** HU-1.1. U25.a: cambiar de perfil con HTMX, preservar el municipio editado y comprobar teclado, lector y foco. Mantener D-148. U25.b: la lista de la sección 7 de CAMPOS_OPCIONALES.md por cada campo cambiado. Al integrar U19 y U24, repetir los casos antes de U33.

- 10:46 (12-dic) · Agente 2026-12-12 04:15 · U25.a · En curso en `mejoras-interfaz-procesos`, `6e4c879`. RU-08 a RU-11. Antes fallaron siete pruebas nuevas: opciones únicas de PEG, título de la sección 7, etiquetas en cuatro perfiles y municipio por código postal.
- 10:52 · Agente 2026-12-12 04:15 · U25.a · Hecho. Con una sola opción, tipo de persona y modalidad llegan elegidos, también al cambiar de programa por HTMX. El título de la sección 7 menciona la cita solo si el programa lleva visita. Se asociaron las 40 etiquetas sueltas (FO-PB-502, segunda persona, Comisariado y Guardabosque) y una prueba revisa todos los campos en CC, MFS y PEG. El código postal propone el municipio: llena el campo vacío o su propia propuesta anterior, y respeta lo escrito aunque cambie el perfil. El recorrido usa la etiqueta para llevar el foco y escribe con el teclado. D-148 sin cambios. No se probó con un lector de pantalla real.
- 11:13 · Agente 2026-12-12 04:15 · U25.a · Batería completa de la tanda: 1016/1017 rápidas, 74/74 de navegador y migraciones correctas; volumen, en serie, 2/2. Pendiente de decidir con PROBOSQUE: si la leyenda «supuesto sin anexo en Gaceta» de la declaratoria de PEG debe verse en ventanilla (RU-09). Siguiente: U25.b, según CAMPOS_OPCIONALES.md; revisar también M-31.
- 14:20 (12-dic) · Agente 2026-12-12 13:40 · Máquina 2 · U25.b · En curso en `mejoras-interfaz-procesos`, `1a37937`. RU-33. Antes, los datos que dependen de una respuesta se veían siempre, sin asterisco, y en PEG se podía marcar «Se registra persona cobeneficiaria» sin escribir su nombre.
- 14:40 · Agente 2026-12-12 13:40 · U25.b · Hecho. Inventario en [CAMPOS_OPCIONALES.md](CAMPOS_OPCIONALES.md). Se retiran la entidad certificadora FSC (MFS) y el Consejo de Vigilancia (PEG); si llegan en el envío no se guardan, y los expedientes anteriores los conservan. Seis condicionales aparecen y se exigen solo donde aplican (`ocultar_si_no_aplica` y `obligatorio_si_aplica` en `formularios_programas.json`). Dos lecturas iniciales cambiaron al revisar el formato oficial: las observaciones de PSAHEM sí están en el formato A, y el prestador con RFN de RHF y PSAHEM no se usa pero las ROP lo mencionan. Las siete guías validan y se regeneraron. Batería completa de primera: 1112/1112 rápidas, 81/81 de navegador y migraciones correctas. Pendiente: A9 para siete campos.
- 14:20 (13-dic) · Agente 2026-12-13 12:05 (máquina 2, Omar) · U25.b · A9 aplicada (D-153) a los siete campos. Control nuevo `prestador_ptrfi` (RHF) y `asesoria_tecnica` (PSAHEM), y regla `al_menos_uno` para RFN o CONAFOR. U25 queda completa.

<a id="u33"></a>

## [U33 · Probar el registro en cinco pasos](../REVISION_UI_Y_PROCESOS_11_DIC.md#u33)

**P2** · Requiere [U19](../REVISION_UI_Y_PROCESOS_11_DIC.md#u19), [U24](../REVISION_UI_Y_PROCESOS_11_DIC.md#u24), [U25](../REVISION_UI_Y_PROCESOS_11_DIC.md#u25), [U49](../REVISION_UI_Y_PROCESOS_11_DIC.md#u49), [U50](../REVISION_UI_Y_PROCESOS_11_DIC.md#u50), [U51](../REVISION_UI_Y_PROCESOS_11_DIC.md#u51), A6 · RU-05 · RU-08 · RU-09 · RU-10 · RU-11 · PX-04

Ordenar perfil y búsqueda previa, persona, predio cuando aplica, documentos y revisión final. Integrar la precarga, el folio externo y el aviso de registro existente. Al cambiar perfil anticipar qué adjuntos dejan de aplicar. Firmar solo al enviar.

**Reservas que conviene revisar.** recepcion/templates/recepcion/registrar.html y registro_formulario.js

**Cómo verificar.** HU-1.1. Volver y avanzar conserva campos y archivos aplicables. Antes de enviar se distingue aviso de acuse. Validar las siete guías, incluida CC moral. El borrador persistente queda en U38.

- 17:00 (13-dic) · Agente 2026-12-13 12:05 (máquina 2, Omar) · U33 · Piloto hecho (P-134). `estaticos/js/registro_pasos.js` muestra `[data-paso]` de `registrar.html`; `mensajes.js` avisa con `probosque:mostrar-campo` antes de llevar el foco. La preferencia `probosque.registro-vista` es «pasos» por omisión; los demás recorridos usan la vista completa desde `e2e/conftest.py`. Las siete guías se registran por pasos y guardan los mismos datos que el envío directo. Queda la prueba de uso de A8 y, aparte, U38. No se probó con un lector de pantalla real.

<a id="u38"></a>

## [U38 · Evaluar el borrador recuperable](../REVISION_UI_Y_PROCESOS_11_DIC.md#u38)

**P3** · Requiere [U18](../REVISION_UI_Y_PROCESOS_11_DIC.md#u18), [U33](../REVISION_UI_Y_PROCESOS_11_DIC.md#u33), A7 · PX-04

Solo con autorización, especificar quién retoma, vigencia, eliminación y acceso a anexos. No guardar credenciales de firma. Si se rechaza, conservar la captura por pasos y anotar el motivo.

**Reservas que conviene revisar.** Recepción y política de conservación. Diseño condicionado

**Cómo verificar.** HU-1.1. Si se aprueba, probar expirar, reanudar con permiso y rechazar otra cuenta. Mantener el borrador fuera del registro oficial. Separar cualquier migración y probar reversión.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

<a id="u41"></a>

## [U41 · CC del faltante al cierre](../REVISION_UI_Y_PROCESOS_11_DIC.md#u41)

**Cierre** · Requiere [U02](../REVISION_UI_Y_PROCESOS_11_DIC.md#u02), [U21](../REVISION_UI_Y_PROCESOS_11_DIC.md#u21), [U32](../REVISION_UI_Y_PROCESOS_11_DIC.md#u32), [U34](../REVISION_UI_Y_PROCESOS_11_DIC.md#u34), [U35](../REVISION_UI_Y_PROCESOS_11_DIC.md#u35), [U36](../REVISION_UI_Y_PROCESOS_11_DIC.md#u36) · RU-01 · RU-02 · RU-22 · RU-24 · RU-27 · PX-03

Desde ventanilla, alternar cita y entrega. Sustituir el plano observado y seguir el mismo folio por acta móvil, segunda solicitud y cierre. Añadir variantes independientes de persona moral e institucional.

**Reservas que conviene revisar.** pruebas/e2e/test_guia_cc.py

**Cómo verificar.** Contar un acuse tras completar. Comprobar cambio de versión y que no se avale un resultado contradictorio. Comparar cierre en pantalla y estado persistido.

- 14-dic · Agente 2026-12-14 04:38 (máquina 2, Omar) · U41 sobre `5702f39`. `test_guia_cc.py` conserva la guía tal como está escrita y agrega cuatro recorridos: del faltante al cierre, persona moral, institución educativa y dependencia pública.
- Hecho (P-151, MO-132). 5/5 en Chromium. Se cuentan los avisos y acuses en cada momento, se conserva la versión devuelta, el acta contradictoria no respalda el pago, y los importes en pantalla coinciden con la base.
- Tramo sin cubrir: los dos perfiles institucionales terminan en el primer pago. Ningún paso cambia el estado por servicios; en la guía base, la demostración se carga antes de empezar.
