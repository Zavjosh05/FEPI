# Frente B · Bandeja

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md) · [Dependencias y decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02) · [Tablero único](../../../AGENTS.md#9-tablero) · [Guía de reanudación](../REVISION_UI_Y_PROCESOS_11_DIC.md#p04)

**Inicio autorizado en `mejoras-interfaz-procesos` (D-150, M-29).** Esta ficha registra avances técnicos. La reserva de archivos, los mensajes y la autorización de relevo se publican en la sección 9 de AGENTS.md. Una persona por ficha a la vez. Las revisiones originales son antecedentes.

**Ámbito.** Etapas, responsables, plazos, enlaces y permisos. **Máquina 3 · Próximo turno.** Continuar en [U26.b](frente_I.md#u26), luego U28.b y U35. En este frente, U29.a entrega el contrato a las máquinas 1 y 2. Queda el cruce con sus adaptadores. U30 depende además de A6.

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

## Prueba de navegación de U14

Mantener _sin_prohibidos para el barrido P-33. Añadir una prueba independiente por rol. Cada enlace interno de consulta ofrecido debe llevar al destino permitido, con respuesta final 200 y el contenido esperado. Revisar por separado acciones POST, adjuntos, fragmentos HTMX y rutas sin permiso. Una redirección al inicio de sesión no es un resultado válido para una cuenta autorizada.

<a id="u03"></a>

## [U03 · Asignar por etapa y unidad](../REVISION_UI_Y_PROCESOS_11_DIC.md#u03)

**P0** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · RU-30 · PX-01 · PX-03

En CC, tomar en recepción y enviar a Dirección. Usar expediente, etapa y unidad para mostrar responsable, avisos y contadores. Revisar estados que vuelven por defecto a recepción.

**Reservas que conviene revisar.** nucleo/{asignacion,views,avisos}.py

**Cómo verificar.** HU-8.5. Desaparece de mis pendientes al enviar. Dirección ve una validación sin asignar y puede tomarla. Probar devolución, reenvío y dictámenes técnico y jurídico simultáneos.

- 16:37 · Agente 2026-12-11 16:31 · U03 · En curso en `mejoras-interfaz-procesos`, `05b4b25`. RU-30. Reproducir con CC la toma, envío, devolución, reenvío y dictámenes. Reservados asignación, avisos, bandeja y HU-8.5. Base separada `probosque_u03`.
- 16:39 · Agente 2026-12-11 16:31 · U03 · Antes del cambio, `pytest -p no:xdist pruebas/test_hu_8_5.py -k 'relevo or independientes'` falló 2/2. Pendientes de recepción 1 tras envío y Jurídica vio `dictamen_tecnico`. Aplicar el mismo filtro en bandeja, carga y avisos.
- 16:42 · Agente 2026-12-11 16:31 · U03 · Hecho. `pytest -p no:xdist -q pruebas/test_hu_8_5.py pruebas/test_hu_8_5_cola.py pruebas/test_hu_2_1.py` en `probosque_u03`, 44/44 en 105 s. El cliente HTTP toma, filtra y cuenta. Los servicios preparan la visita y el dictamen, sin probar aquí la captura de campo por navegador. Queda la revisión integrada y de volumen.

<a id="u14"></a>

## [U14 · Ofrecer solo acciones permitidas](../REVISION_UI_Y_PROCESOS_11_DIC.md#u14)

**P1** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) para .a y [U03](../REVISION_UI_Y_PROCESOS_11_DIC.md#u03) para .b · RU-03 · RU-04 · PX-05

U14.a al salir de U01. Ocultar Nueva sesión, Elaborar e Incumplimientos donde los permisos actuales los impiden. U14.b tras U03. Unificar acceso a sesiones, acuerdos, cierre y folios en cada etapa.

**Reservas que conviene revisar.** nucleo/models.py y plantillas de sesiones, cierre y contrato

**Cómo verificar.** HU-8.4. Probar los enlaces ofrecidos con la misma cuenta en una prueba separada de P-33. Comprobar destino y acción, también la denegación directa. Sin ampliar permisos ni revelar folios.

- 10:27 (12-dic) · Agente 2026-12-12 04:15 · U14.a · En curso en `mejoras-interfaz-procesos`, `221c85b`. RU-04. Antes fallaron las tres pruebas: «Crear sesión» en la programación, «Elaborar» en los contratos y el enlace al catálogo de incumplidas en Finanzas se ofrecían a cuentas que reciben 403.
- 10:41 · Agente 2026-12-12 04:15 · U14.a · Hecho. Una sola comprobación por acción para la vista y la pantalla: `sesiones.puede_preparar`, `contratos.puede_elaborar` y `juridico.puede_consultar_catalogo`. Quien no puede ve quién lo hace o «Ver expediente». Permisos sin cambios. Se probó con Comité, DRFF, DPF, Jurídica, Finanzas y administración la pantalla y la denegación directa. `test_hu_8_4.py` en verde y 26/26 con el menú y los recorridos de navegador de HU-2.3, 3.2 y 3.3. Siguiente: U14.b (U03 hecha): permisos por etapa en sesiones, acuerdos, cierre y folios (RU-03).
- 18:05 · Agente 2026-12-12 17:35 (máquina 3, Joshua) · U14.b · Hecho (base `9aa9b4d`, P-119). Prueba nueva `test_hu_8_4_enlaces.py`: recorre, cuenta por cuenta, la bandeja, el menú y un nivel más, y abre cada enlace ofrecido. Antes encontró 11 enlaces a 404: detalle de sesiones (Comité con PSAHEM que ya avanzó; las dos Direcciones con sesiones de programas ajenos), cierre del ejercicio de PS para Finanzas y un acuse en la publicación para el Comité. Cambios: etiquetas `folio_expediente` y `folio_acuse` (`nucleo/templatetags/expedientes_tags.py`) en aprobación, acuerdos, panel de pendientes, cierre y publicación: el folio que la cuenta no abre queda como texto con quién lo atiende. La lista de sesiones de una Dirección muestra solo sus programas. Permisos sin cambios.
- 18:05 · Pruebas: 2/2 de U14.b (la rastreadora tarda ~35 s). Batería completa: 1120/1120 rápidas, 81/81 de navegador y migraciones correctas.
- Queda fuera, por decidir: que la Secretaría Técnica, Jurídica y la Fiduciaria consulten en solo lectura los expedientes de sus sesiones y acuerdos (RU-03 punto 2), y distinguir 403 de 404 en el expediente (punto 4, ruta de la máquina 2 y revelaría que el folio existe). Para U29: las comprobaciones de cada acción siguen en cada módulo (`puede_preparar`, `puede_elaborar`, `puede_consultar_catalogo` y ahora la visibilidad por folio).

<a id="u20"></a>

## [U20 · Mantener la acción y los filtros](../REVISION_UI_Y_PROCESOS_11_DIC.md#u20)

**P1** · Requiere [U03](../REVISION_UI_Y_PROCESOS_11_DIC.md#u03) · RU-31 · PX-01

«Tomar» se oculta bajo 1200 px. En escritorio se pierde la búsqueda. Mostrar la acción junto al folio en vista estrecha. Restaurar la lista, el orden y la página sin exponer datos personales.

**Reservas que conviene revisar.** nucleo/views.py y _tabla_bandeja.html

**Cómo verificar.** HU-8.5. Probar 390, 768, 1024, 1199 y 1366 px, teclado y táctil. Filtrar por programa y texto, tomar, volver y comprobar responsable y filtros.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.
- 18:20 · Agente 2026-12-12 18:10 (máquina 3, Joshua) · Reserva `24d90d7`. Primero probar el aviso M-38 con la guía de CC y PEG, y U20 con dos páginas y cambio de sesión (`pytest -q pruebas/test_hu_1_1_aviso_externo.py pruebas/test_hu_8_5_bandeja.py`). Pendientes la implementación y las cinco anchuras de navegador.
- M-38 · En la base faltaba la marca de antecedente en CC y PEG (dos fallos). Ya se añadió a la tabla y al encabezado. Ejecutar `pytest pruebas/test_hu_1_1_aviso_externo.py pruebas/test_hu_1_1_folio_externo.py`. Se incluye la primera ejecución de U20 en navegador para confirmar la ausencia de «Tomar» en pantalla estrecha.
- 18:23 · M-38 · Hecho (P-121, MO-99). 20/20 de aviso y folio externo. La prueba de U20 en navegador reprodujo la desaparición de «Tomar» al reducir el ancho. Siguiente paso en U20, conservar la vista al tomar y asignar. U51.b sigue pendiente de A11.
- 18:26 · U20 · Hecho (P-122, MO-100). Base `0541132`. 49/49 en 35.58 s, en el servicio `pruebas` con `pytest -q pruebas/test_hu_8_5*.py pruebas/e2e/test_recorrido_hu_8_5*.py pruebas/test_nucleo_transiciones_permisos.py pruebas/test_nucleo_interfaz_estilo.py -n 4`. En Chromium se probó a 390, 768, 1024, 1199 y 1366 px. Filtros y orden persistieron al tomar con pantalla táctil y con teclado. Con cliente Django se recuperó la página 2 y se comprobó el aislamiento de las sesiones. Batería al cerrar la tanda. Siguiente U29.
- 18:48 · U20 · Ampliación `3ba2ee3`. Batería sobre la tanda con U29.a, 1138/1139 rápidas, 82/82 de navegador y migraciones correctas. En Dirección con 276 solicitudes, 46 consultas en `/bandeja/` (máximo 45). Se guardaba en sesión incluso la vista inicial paginada. `nucleo/views.py` ahora recupera por nombre las pestañas que no llevan filtros ni orden personalizado. Se agregó una prueba en `pruebas/test_hu_8_5_bandeja.py`. Repetir en el servicio `pruebas` con `pytest -q pruebas/test_nucleo_volumen.py pruebas/test_hu_8_5_bandeja.py pruebas/test_hu_8_5.py pruebas/test_hu_8_5_cola.py pruebas/e2e/test_recorrido_hu_8_5_bandeja.py pruebas/e2e/test_recorrido_hu_8_5_y_8_7.py -n 3`. Sin cambios al umbral ni al generador.
- 18:51 · U20 · Corrección verificada (P-124, MO-102). 25/25 en 145.81 s, incluidas las dos de `test_nucleo_volumen.py` con límite 45 y las de bandeja con navegador. La prueba añadida conserva la página 2 tanto en «Por atender» como en «Todos los míos» sin escribir en sesión y comprueba que el acceso a «De mi unidad» requiere permiso. Se repitió el grupo afectado. El resto de la tanda está en U29.a.

<a id="u23"></a>

## [U23 · Dar el mismo significado a cada plazo](../REVISION_UI_Y_PROCESOS_11_DIC.md#u23)

**P1** · Requiere [U03](../REVISION_UI_Y_PROCESOS_11_DIC.md#u03) · RU-06 · PX-08

Separar vencidos del indicador de próximos cinco días. Mostrar fecha local, días hábiles o naturales según la regla y texto además de color. Reutilizar el cálculo en expediente, avisos y portal.

**Reservas que conviene revisar.** nucleo/views.py, _tabla_bandeja.html y _panel_por_vencer.html

**Cómo verificar.** HU-8.5 y 8.11. Probar vencido, hoy, próximo, en tiempo, sin fecha y cerrado. Incluir inhábiles y cambio de año. Comparar cifras y filas. Completar el cruce con PEG al integrar U05 y U22.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.
- 18:13 · Agente 2026-12-12 18:10 (máquina 3, Joshua) · U23 en curso. Base `3946046`, reserva `1428658`. Prueba inicial en WSL desde sistema con `docker compose --profile pruebas run --rm pruebas pytest pruebas/test_hu_8_5_plazos.py -q`. Comparar en CC el filtro con dos plazos de un folio y en PEG el cruce del 7 al 8 de julio con el portal. Falta implementar y probar el conjunto.
- U23 · Con la base fallaron las diez pruebas nuevas (faltaban el indicador y los dos contadores). Ya están el cálculo, los filtros y la presentación. Siguiente verificación desde sistema en el servicio de pruebas con `pytest -q pruebas/test_hu_8_5_plazos.py pruebas/test_nucleo_avisos_plazo.py pruebas/test_portal_u22.py`. Pendientes revisión del manual y batería.
- 18:17 · U23 · 64/64 en 32.82 s en cuatro procesos, incluidas HU-8.5, portal U22 y bordes de calendario. Se simplificó la carga de entregas y se añadió un caso de cierre. Repetir el cruce con el recorrido PEG de sprint 3 antes de publicar.
- 18:18 · U23 · Hecho (P-120, MO-98). 64/64 específicas y después 24/24 con cierre de expediente y recorrido PEG en navegador. Batería completa al cerrar la tanda. Un aviso por obligación, una fila de bandeja por folio. Las pruebas de CC y PEG preparan la firma con servicios. La de PEG en navegador recorre la entrega mensual. El criterio de cinco días hábiles se conserva. No se alteran sanciones ni fechas de las reglas.

<a id="u29"></a>

## [U29 · Calcular qué puede hacer cada persona](../REVISION_UI_Y_PROCESOS_11_DIC.md#u29)

**P2** · Requiere [U03](../REVISION_UI_Y_PROCESOS_11_DIC.md#u03), [U14](../REVISION_UI_Y_PROCESOS_11_DIC.md#u14) · RU-07 · RU-30 · RU-32 · PX-01 · PX-02 · PX-03

La primera respuesta de los módulos puede ocultar otra tarea válida. Acordar un resultado común con acción, motivo, actor, plazo, impedimento y destino autorizado. Representar trabajos simultáneos.

**Reservas que conviene revisar.** nucleo/pasos.py, nucleo/avisos.py y módulos de cada etapa

**Cómo verificar.** HU-8.5. Comparar tres puestos antes y después del envío y dos dictámenes paralelos. Cada propuesta conduce a un control permitido o explica la espera. Integrar U15, U16 y U19 al verificar cada programa.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.
- 18:29 · U29.a · Agente 2026-12-12 18:10 (máquina 3, Joshua) · Base `e90316b`, reserva `d548d02`. Prueba nueva `pruebas/test_hu_8_5_pasos.py` en servicio `pruebas` con `pytest -q pruebas/test_hu_8_5_pasos.py -n 2`. Comprobar el relevo de tres puestos, ambos órdenes de dictamen y dos módulos simultáneos. Pendientes el contrato, el encabezado y la batería completa.
- 18:31 · Las cuatro pruebas nuevas fallaron sobre la base por falta de permiso explícito y de lista de pasos. Ya están los cambios en `nucleo/{pasos,extensiones,templatetags/pasos_tags}.py`, `dictamen/registro.py`, `recepcion/templates/recepcion/expediente.html`, manual y `pruebas/test_hu_8_5_pasos.py`. Pasaron 52/52 en 62.36 s (`pytest -q pruebas/test_hu_8_5_pasos.py pruebas/test_nucleo_tropiezos_interfaz.py pruebas/test_hu_5_1.py pruebas/test_hu_8_4_enlaces.py pruebas/test_hu_8_5_plazos.py -n 4`). Siguiente comprobación desde `sistema` en WSL, `docker compose --profile pruebas run --rm -e CAPTURAS=0 -e PYTHONDONTWRITEBYTECODE=1 -e PYTEST_ADDOPTS="-p no:cacheprovider --output=/tmp/fepi-revision-playwright" pruebas`. Recoger la salida de rápidas, navegador y migraciones antes de cerrar la tanda.
- 18:31 · Batería en `probosque-pruebas-run-645b633b726d` (sesión local 88396, salida de consola). Si se interrumpe sin resultado, consultar `docker logs` mientras exista el contenedor. Si ya se retiró y falta evidencia, repetir el comando anterior.

### U29.a · Cómo conectar otro módulo

`nucleo.pasos.pasos_expediente(usuario, exp)` comprueba la visibilidad y reúne las propuestas de `SIGUIENTES_PASOS`. El orden de registro da prioridad al primer botón y se mantienen las demás acciones. Al final van las esperas, sin enlaces. Las cuentas exclusivas de campo siguen en su pantalla. El módulo comprueba la autorización específica y la pantalla de destino vuelve a validarla. Si el expediente no es visible, la lista queda vacía.

Cada función registrada devuelve `None`, un diccionario o una lista de diccionarios. Se conservan los pasos anteriores con `texto`, `url` y una `ayuda` opcional. Para un paso nuevo, seguir el ejemplo de `dictamen/registro.py` para el dictamen técnico pendiente de un expediente validado.

| Campo | Para la Dirección del programa | Para la Delegación que consulta |
| --- | --- | --- |
| `texto` | Elaborar el dictamen técnico | Elaborar el dictamen técnico |
| `actor` | `TipoUnidad.DIRECCION.label` | La misma Dirección |
| `permitido` y `url` | `True` y `reverse("dictamen:tecnico", args=[exp.folio])` | `False` y `None` |
| `ayuda` | El expediente está validado. Ambos dictámenes pueden elaborarse en paralelo. | El mismo motivo |
| `bloqueo` | Cadena vacía | Está pendiente el dictamen técnico. |
| `plazo` | Fecha calculada por `fecha_limite_dictamen(exp)[0]` o `None` | La misma fecha si existe |

El dictamen jurídico se entrega aparte, sin adoptar el plazo del técnico. Un dictamen ya emitido deja de proponerse. En el expediente se conservan el primer botón y los avisos de plazo de U23. En la integración por módulo comprobar que el control anunciado existe, que su enlace abre y que la cuenta que espera solo ve el motivo.

- **Máquina 1** · Adaptar pagos y ejecución con U15 (PEG sin oficio) y U16 (verificación de MFS). Revisar los cruces con el portal y U36.
- **Máquina 2** · Adaptar recepción y visita con U19. Al modificar `contexto_expediente`, entregar la lista ya calculada y coordinar con la 3 el retiro de la segunda consulta de `pasos_adicionales` cuando no hay botón. U19.b sigue dependiendo de A3.
- **Máquina 3** · Verificar los aportes al llegar y repetir el cruce de los seis programas. La acción principal de compatibilidad sigue siendo `siguiente_paso`. No cerrar U29 completa hasta integrar los adaptadores.

**Cierre de U29.a · P-123, MO-101.** En el contenedor de la tanda se verificaron 1138/1139 rápidas (535.82 s), 82/82 de navegador (440.23 s) y migraciones desde cero. El único fallo, de volumen en la bandeja, se sigue en U20. La verificación de los dos órdenes de dictamen usa servicios para cambiar las etapas y el cliente de Django para abrir y comprobar formularios. El caso de dos acciones para la misma cuenta usa dos módulos simulados. Siguiente tarea independiente en [frente I, U26.b](frente_I.md#u26).

- Agente 2026-12-13 23:23 (máquina 3, Joshua) · Base `9f1c51f`, reserva `83bac77`. Abrir `test_hu_8_5_tras_firma.py` y reproducir con `docker compose --profile pruebas run --rm pruebas pytest -q --tb=short pruebas/test_hu_8_5_tras_firma.py -n 4` en WSL, salida de consola. Comparar acciones y controles de los seis programas, entrega y filtros antes de cambiar `nucleo/tareas.py` y `nucleo/views.py`. Pendiente cruzar con la batería de U44.

- En la base fallaron 7/8 en 22,81 s. Los seis expedientes tenían controles pero la lista decía «En espera», y en PS al emitir el oficio faltaba el vale. Se incorporan las tareas de firma en bloque a los folios visibles y filtrados de la Delegación. Repetir `pytest -q --tb=short pruebas/test_hu_8_5_tras_firma.py -n 4` y comprobar también consultas y regresiones.

- 25/25 en 59,63 s tras la corrección, incluidas las siete que fallaron. Manual actualizado. Siguiente `pytest -q --tb=short pruebas/test_hu_8_5_tras_firma.py pruebas/test_nucleo_volumen.py -n 4` en WSL. Se añaden el vale antes del oficio, el coste de dos contratos y una sesión a 390 px con avisos plegados, emisión y regreso. Después, batería completa.

- 12/12 en 171,41 s (`probosque-pruebas-run-fd51dba77e40`). Incluye ambas pruebas de volumen con sus límites originales. Se excluyeron explícitamente los perfiles exclusivos de campo y verificación, como en `pasos_expediente`. Cruce final de U44 y U29 a U31 desde `sistema/` en WSL con `docker compose --profile pruebas run --rm -e CAPTURAS=0 -e PYTHONDONTWRITEBYTECODE=1 -e PYTEST_ADDOPTS="-p no:cacheprovider --output=/tmp/fepi-revision-playwright" pruebas`. Recoger rápidas, navegador y migraciones en consola. Repetir en serie cualquier fallo y conservar el primer resultado.

- Batería en `probosque-pruebas-run-4481571fa05f` desde las 23:43 del 13-dic. Si el contenedor ya no está y no hay resultado registrado, queda por verificar. El código de U44 ya está publicado en `9f1c51f`. Las cinco rutas del cruce (código, prueba, manual y ficha) siguen en la reserva `83bac77`.

### Cruce de los seis programas tras la firma · U29 a U31

La prueba `test_hu_8_5_tras_firma.py` abre el folio en «Todos», contrasta las acciones con sus controles y comprueba la misma fila en «Por atender», «Puedo actuar» y «Enviados por mí». El ejemplo de PEG usa la fecha de firma de junio con el piloto desactivado. Las pantallas de ejecución conservan el detalle mensual.

| Programa o puesto | Acción comprobada | Comprobación del relevo |
| --- | --- | --- |
| CC y MFS | La Delegación emite el oficio de solicitud de pago. | El botón abre Pagos en el folio que acaba de firmar. |
| PS | La Delegación puede entregar el vale y emitir el oficio. | A 390 px con los avisos plegados se emite el oficio y se vuelve a la lista. El vale sigue pendiente en la misma fila. |
| RHF | En modalidad dos, vale y oficio. En modalidad uno, sin vale. | Dar salida a la planta primero conserva el oficio. U44 comprueba la modalidad uno desde el registro hasta el cierre. |
| PSAHEM | La Delegación emite el oficio. | Una vez emitido, el folio queda en espera del otro puesto. |
| PEG | La Delegación recibe el comprobante de la cuenta. | El botón abre la carga del comprobante. La tarea de reporte se comprueba en `test_hu_8_5_pasos_pagos.py`. |
| Otras cuentas | Otra Delegación queda fuera del folio. Las cuentas exclusivas de campo, verificación y las de Dirección no reciben estas tareas de ventanilla. | La consulta utiliza los mismos filtros y permisos de la lista. |

La prueba rápida prepara el contrato con los servicios del sistema. El recorrido móvil empieza en el acceso con el contrato ya firmado. Para seguir todo el trámite de RHF por navegador, consultar [U44](frente_I.md#u44).

**Resultado de la tanda · 14-dic.** 1256/1257 rápidas en 663,13 s y 96/96 en navegador en 752,49 s. Migraciones desde cero y modelos correctos. El cruce y U44 pasaron. El único fallo se reprodujo en serie en `test_cambios_procesos.py:101` con el título del aviso en ventanilla que cambió en `4ceb1a6`. Ver el seguimiento separado en [U34](frente_I.md#u34).

<a id="u30"></a>

## [U30 · Convertir la bandeja en lista de tareas](../REVISION_UI_Y_PROCESOS_11_DIC.md#u30)

**P2** · Requiere [U20](../REVISION_UI_Y_PROCESOS_11_DIC.md#u20), [U23](../REVISION_UI_Y_PROCESOS_11_DIC.md#u23), [U29](../REVISION_UI_Y_PROCESOS_11_DIC.md#u29), A6 · RU-06 · RU-30 · RU-31 · PX-01

Agrupar en Puedo actuar, Falta asignar y En espera. Integrar avisos, acceso a tareas por lote y vistas de unidad, enviados y búsqueda. Ordenar por vencimiento sin duplicar folios.

**Reservas que conviene revisar.** nucleo/views.py y plantillas de bandeja

**Cómo verificar.** HU-8.5. Desde sesión nueva y avisos plegados, encontrar y completar la tarea sin URL directa. Comparar latencia y consultas con 36 y 276 solicitudes. Evitar una consulta por folio.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

<a id="u32"></a>

## [U32 · Confirmar la entrega entre puestos](../REVISION_UI_Y_PROCESOS_11_DIC.md#u32)

**P2** · Requiere [U30](../REVISION_UI_Y_PROCESOS_11_DIC.md#u30), [U31](../REVISION_UI_Y_PROCESOS_11_DIC.md#u31) · RU-24 · RU-27 · RU-30 · PX-03

Indicar acción guardada, comprobante, destino y plazo al entregar. Ofrecer Volver a resultados y Siguiente de mi lista. En Enviados por mí mostrar solo la información autorizada.

**Reservas que conviene revisar.** nucleo/avisos.py y plantillas de confirmación por módulo

**Cómo verificar.** HU-8.5. Entregar, devolver y reenviar. La cuenta anterior sale de pendientes y conserva su comprobante. El nuevo puesto encuentra el folio y la tarea. Verificar también un lote.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.
