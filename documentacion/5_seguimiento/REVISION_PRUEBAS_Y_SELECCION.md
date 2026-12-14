# Revisión de pruebas y plan de selección por impacto

**14 de diciembre de 2026 · Agente 2026-12-14 05:14 (máquina 3, Joshua).** Reserva en `cfb632c` sobre `ddcad8e`. Revisión de las dos baterías de pytest. La selección automática queda como propuesta. Los comandos del apartado «Uso inmediato» funcionan con las herramientas del repositorio.

## Resultado de la revisión · P-153

**1 462 casos aprobados sin omisiones.** Se reforzaron pruebas en 14 archivos, sin eliminar casos ni modificar el código de operación. Los seis controles con defectos simulados detectaron el error previsto.

| Ejecución | Resultado | Tiempo de pytest |
| --- | ---: | ---: |
| Sistema, rápidas | 1 277/1 277 | 17 min 50 s |
| Sistema, tanda de navegador | 106/106 | 17 min 46 s |
| Calculadora | 79/79 | 1 min 46 s |

Las migraciones coinciden con los modelos y se aplican desde cero. En la Calculadora se usó el Chromium del entorno local tras detectar que el entorno aislado no encontraba el ejecutable. En la primera revisión de recuperación local, la espera del corte de red detectó que nunca se interrumpía la redirección. Tras corregir la simulación pasaron ambos casos en serie y dentro de la batería.

**Comprobaciones adicionales, ya incluidas en los totales.** Pasaron 205 rápidas de los once archivos de pruebas rápidas modificados en el sistema en 2 min 15 s y los dos recorridos de recuperación en 37 s. Las dos pruebas modificadas de la Calculadora pasaron tres veces consecutivas. Con `PDF_REAL=1` pasaron los cuatro casos de HU-8.8 y el de documentos generados heredados de HU-1.2.

**Cambios durante la ejecución.** Las rápidas se iniciaron antes de la actualización de MFS y CC en `513542e`. Se repitieron en otra base 116 casos afectados, incluidos los de HU-1.2 tras el último ajuste, HU-4.2, archivos, ejecución, permisos, portal, cheques y saldos. Pasaron los 116. Los archivos de navegador al iniciar esa tanda coinciden con los de su cierre, incluidas las guías de `3e29d17`. Se conserva U48 para la validación final sobre un único corte estable.

**Reproducción de la batería.** Desde `sistema/`, con una base temporal exclusiva de la máquina 3.

```powershell
wsl docker compose --profile pruebas run --rm -e BD_NOMBRE=probosque_revision_m3 -e CAPTURAS=0 -e PYTHONDONTWRITEBYTECODE=1 -e PYTEST_ADDOPTS="-p no:cacheprovider --output=/tmp/fepi-revision-playwright" pruebas
```

Para la Calculadora, desde la raíz del repositorio.

```powershell
.venv/Scripts/python.exe -B -m pytest calculadora/pruebas -q -p no:cacheprovider --tb=short -ra
```

## Qué se revisó

Se compararon los archivos y las funciones de prueba con la colección de pytest. Se buscaron nombres repetidos, cuerpos idénticos sin contar el texto descriptivo, pruebas sin una comprobación directa, excepciones demasiado amplias, condiciones que pasan con listas vacías, respuestas ambiguas, fechas variables y esperas fijas. Para los casos señalados se leyó también la operación, la plantilla o el código del navegador que ejercitan.

| Batería en la copia revisada | Archivos con pruebas | Funciones | Casos tras parametrizar |
| --- | ---: | ---: | ---: |
| Sistema | 167 | 1 089 | 1 277 rápidas y 106 en la tanda `navegador` |
| Calculadora | 6 | 79 | 79 |

La primera recopilación encontró 1 377 casos del sistema. Al incorporarse `513542e` se repitió la selección de navegador, que añadió cuatro casos de CC y dos de MFS. Los conteos incluyen la guía anual de PEG publicada en `3e29d17`. Para una entrega se vuelve a recopilar en el commit compartido.

- Las 37 historias de `sistema/especificacion/modelo.json` tienen al menos una función con su identificador. Otras 262 funciones tienen nombres transversales o de regresión. La coincidencia de nombres sirve para localizar pruebas. La cobertura de cada criterio se comprueba por separado.
- No se encontraron nombres ni cuerpos idénticos que justificaran eliminar un caso. Las seis funciones de plazos sin una aserción local delegan en el ayudante que comprueba los límites. La guía de PS delega en el recorrido compartido con RHF. Se conservan.
- Hay pruebas de servicio, vistas, navegador e integración que ejercitan la misma operación. Cada nivel detecta problemas diferentes, por ejemplo una transición indebida, una petición con datos incorrectos o un control que nunca se habilita.
- Los nueve guiones `test_zz_video*.py` de documentación son para grabación. No forman parte de las dos baterías. Se dejó desactivada la escritura de capturas.
- El montaje de datos de prueba condiciona las guías y las fuentes locales condicionan cuatro casos de la Calculadora. Con `PDF_REAL=1` se omite intencionalmente la prueba del PDF ligero. Registrar siempre las omisiones con su motivo.

## Correcciones verificables

| Área | Qué podía pasar inadvertido | Qué se exige ahora |
| --- | --- | --- |
| Recepción en los seis programas | Cualquier excepción o la visita pendiente podían ocultar que se dejó de exigir un documento. | El rechazo identifica el requisito, conserva el estado y no emite acuse. Al entregarlo solo puede faltar la visita donde aplique. PEG rechaza el polígono por su regla. Se distinguen rol, transición y modalidad. |
| Instituciones, requisitos y dictamen jurídico | Una evaluación vacía podía satisfacer `all()` y la documentación omitida quedar fuera del filtro. | Presencia de las revisiones esperadas, requisitos generados, estado de la visita y aplicabilidad por clave. |
| Mapa, adjuntos y régimen de pago | Pasaban respuestas de error distintas, cualquier filtro de archivo de terreno y dos regímenes para el mismo predio. | Respuesta y motivo para la Dirección, conservación del polígono, formatos admitidos y régimen de dos ministraciones para el caso CC de 6 ha. |
| Firma y liberación | Se aceptaba el estado correcto aunque quedara una firma, un intervalo de días dependiente del reloj y un rechazo cuando ya se había liberado el recurso. | Se releen estado y contrato de MFS. Se verifica viernes, lunes y martes respecto del vencimiento. La Delegación intenta liberar antes que la Dirección con los mismos datos y solo se registra una liberación. |
| Cheques y portal | Una redirección cualquiera o un ZIP vacío con tipo correcto podían pasar. | Motivo del rechazo, ausencia de entrega o cobro, respuesta del portal, apertura del índice y carpeta de recepción. La pantalla y la descarga de otro folio devuelven 404. |
| Recuperación local | Las pausas fijas no demostraban la pérdida de la respuesta de salida. La pantalla de entrada podía borrar el borrador y ocultar el defecto. | Se comprueba que el dato existía. Se procesa el POST sin seguir la redirección, se corta la respuesta y se espera el fallo real. Se lee el almacenamiento en una página sin guiones antes de volver a la entrada y se comprueba el cierre de sesión. |
| Calculadora | El orden inverso también pasaba y una tarjeta inexistente contaba como oculta. | Se cotejan los dos sentidos numéricos y `aria-sort` sobre los mismos valores. La tarjeta aparece en la comparación, sigue en la página oculta en «Un año» y reaparece al comparar. |

### Controles con fallos simulados

Se alteró solo el resultado observado en procesos de prueba desechables. Las seis comprobaciones fallaron en el punto previsto. Esto comprueba que detectan esos defectos concretos. El resto de la batería se revisó mediante inventario, inspección de los casos señalados y ejecución normal.

| Caso | Fallo simulado | Comprobación que lo detectó |
| --- | --- | --- |
| HU-1.2, dos casos | Devolver una evaluación vacía en una condición sin archivo y en documentos generados heredados. | Falta la revisión de la condición o el conjunto exacto de pendientes. |
| Registro CC | Devolver una excepción de validación por un motivo distinto al de la modalidad no seleccionable. | El motivo no coincide. |
| HU-8.8 | Descargar cero bytes con la cabecera de ZIP correcta. | El contenido no se puede abrir como archivo ZIP. |
| HU-7.3 | Invertir las filas del navegador tras elegir la superficie quemada. | El orden de los valores no coincide con la cabecera. |
| HU-7.4 | Eliminar la tarjeta al elegir «Un año». | Falta el elemento que debía conservarse oculto. |

## Uso inmediato durante una tarea

**Probar primero la operación que se está modificando.** Antes de cerrar la tarea sumar sus consumidores, recorridos de interfaz y regresiones conocidas. Al integrar las tres máquinas, ejecutar la batería completa en un corte común según [U48](revision_11_dic/frente_Q.md#u48). Durante la transición se conservan los controles de cierre de [TRES_MAQUINAS.md](revision_11_dic/TRES_MAQUINAS.md). No se modifica el comando predeterminado de Docker.

1. Anotar en la ficha el commit de partida y la operación que puede cambiar. Ejecutar el caso que reproduce el problema antes del arreglo cuando sea posible.
2. En cada edición ejecutar el caso o archivo concreto. Si cambia un ayudante, añadir quienes lo importan. Si cambian pantallas, ejecutar también la interacción en Chromium.
3. Antes de publicar, revisar el conjunto de cambios desde la base y añadir los efectos indirectos de la tabla. Repetir la selección al actualizar la rama si cambió una dependencia. Una ruta sin clasificar obliga a ampliar la selección.
4. Registrar comandos, casos, omisiones, duración, entorno, primer resultado y repeticiones. Conservar el fallo inicial aunque al repetir en serie desaparezca.

### Ejemplos con pytest

PowerShell desde `sistema/`. Ejecutar en serie los comandos de cada ejemplo sobre una base de pruebas disponible. Si otra tanda usa la misma instalación, reservar otro nombre de base temporal con `-e BD_NOMBRE=probosque_revision_m3` antes de `pruebas` o esperar a que termine. Nada requiere reiniciar la demostración.

**Ajustar la recuperación local de formularios.** Para reproducir pérdida de conexión, salida y recuperación tras recargar, los dos casos del archivo son el ciclo corto. Si cambia el código común, añadir registro, firma y otras pantallas que conservan adjuntos.

```powershell
wsl docker compose --profile pruebas run --rm pruebas pytest -p no:xdist -q pruebas/e2e/test_recorrido_captura_local.py
```

**Ajustar un caso de duplicados.** Si solo se modifica el archivo de pruebas, estas dos tandas cubren sus 39 casos. Si cambia el alta, añadir el resto de los cruces de recepción de la tabla.

```powershell
wsl docker compose --profile pruebas run --rm pruebas pytest -q -m "not navegador" pruebas/test_hu_1_1_duplicados.py
wsl docker compose --profile pruebas run --rm pruebas pytest -p no:xdist -q -m navegador pruebas/test_hu_1_1_duplicados.py
```

**Ajustar el formulario de cobro.** El ciclo inicial incluye 17 pruebas directas, el cruce con saldos que está en otro archivo y dos recorridos de PSAHEM. Si cambia el servicio, incluir también plazos, conciliación y cierre.

```powershell
wsl docker compose --profile pruebas run --rm pruebas pytest -q pruebas/test_hu_5_3.py pruebas/test_hu_5_1_saldos.py::test_hu_5_3_folio_y_saldo_de_la_aceptacion_al_cobro
wsl docker compose --profile pruebas run --rm pruebas pytest -p no:xdist -q pruebas/e2e/test_recorrido_hu_5_3.py pruebas/e2e/test_guia_psa.py
```

**Cambiar el orden de incendios o el modo de un año.** Ejecutar el caso correspondiente desde la raíz con el entorno local de la Calculadora. Si se modifica la plantilla compartida, añadir las cinco historias del mapa.

```powershell
.venv/Scripts/python.exe -m pytest -q calculadora/pruebas/test_hu_7_3_perdida_por_incendios.py::test_hu_7_3_tabla_de_incendios_ordenable
.venv/Scripts/python.exe -m pytest -q calculadora/pruebas/test_hu_7_4_cambio_de_uso_del_suelo.py::test_hu_7_4_el_modo_un_anio_no_muestra_la_tarjeta
```

Añadir `--collect-only` a los comandos de pytest permite revisar los identificadores seleccionados antes de correrlos. Los conteos son evidencia del corte revisado. Se recalculan al cambiar la rama.

## Mapa inicial de dependencias

Las filas son acumulativas. Resolver la operación y sus consumidores antes de recortar por programa o historia. Los nombres de grupos orientan el primer inventario y no sustituyen la recopilación real.

| Cambio | Primera selección | Ampliación antes de cerrar |
| --- | --- | --- |
| Prueba aislada | Casos modificados y parámetros del archivo | Importadores directos e indirectos si expone ayudantes. Por ejemplo, RHF usa la guía de PS. PSA y PEG también reutilizan pasos de otras guías. |
| Alta, campos, refrendo o duplicados | HU-1.1, duplicados, continuidad, folio externo y datos obligatorios del perfil | Requisitos, avisos, visita, expedientes y guías de los programas afectados. Incluir reenvío y dos solicitudes simultáneas. Ante cambios al registro común, los seis programas. |
| Requisitos, polígono o visita | HU-1.2 a HU-1.4, documentos, validación de archivos y HU-8.6 | Dictámenes técnico y jurídico, bandeja, guía con y sin polígono, recorridos de sprint 1 y mapa si cambia la interacción. |
| Dictámenes, sesión o aprobación | HU-2.1 a HU-2.4 según la operación y roles | Recepción, acuerdos, publicación, contrato y recorrido de aprobación hasta el relevo. |
| Firma, liberación o planta | HU-3.1 a HU-3.4 afectadas, plazos, validaciones y documentos | `test_cambios_procesos.py`, correcciones, `test_hu_8_5_tras_firma.py`, pendientes, sustituciones y recorrido de sprint 2. |
| Pagos, cheques, ejecución, seguimiento o portal | HU-4, HU-5 o HU-6 correspondientes, saldos, roles y solicitud del portal | Trazabilidad, vencimientos, padrón, baja, cierre y guías por modalidad. Incluir el ejercicio anual de PEG si se tocan reportes o ministraciones. |
| Convocatorias, bandeja, permisos, expedientes y vistas públicas | HU-8 afectadas y pruebas de núcleo que leen el dato o presentan el enlace | Usuarios de cada acción, acceso permitido y denegado, destino del enlace y archivo descargado. Incluir registro si cambia la ventana de recepción. |
| Plantillas, fragmentos, JS o CSS | Vistas que renderizan o incluyen el recurso y recorridos que lo operan | Seguir inclusiones, herencia, HTMX y rutas de descarga. Si se comparte desde la base, ejecutar los recorridos de todos los consumidores y, ante duda, toda la batería del sistema. |
| Reglas, JSON, catálogos, formatos o guías | Validadores y operaciones que cargan el dato, programas y perfiles afectados | Carga de demostración, generación, validez de datos, pruebas parametrizadas y recorrido completo del programa. Incluir `pdf_real` o `PDF_REAL=1` en el subconjunto que revisa documentos. |
| Calculadora, fuentes, resultados o página generada | HU-7 correspondiente, calibración y muestra si cambia el cálculo | Todas las HU-7 ante cambios al motor o la plantilla compartida. Si cambia el consumo de rásteres o la integración con el sistema, añadir HU-4.2 y enlaces de la Calculadora. No regenerar resultados durante una prueba. |
| Modelos, migraciones, configuración, conftest común, Docker o selector | Batería completa del producto afectado | En el sistema, comprobar migraciones pendientes y aplicación desde cero. pytest usa `--no-migrations`. El servicio sin argumentos incluye la comprobación separada. |
| Documentación de seguimiento sin consumo por código | Revisar formato, enlaces y coherencia del plan | Si el archivo es una entrada de un generador o prueba, seguir sus consumidores. La especificación y los datos de prueba no se consideran solo documentación. |

## W-65 · Plan para automatizar la selección

Propuesta para tres máquinas. Todas usan la misma regla de selección y cada una guarda su propio último corte verificado. Quien hace el cambio mantiene también la relación con sus pruebas. La selección inicial se calcula sin ejecutar la aplicación, con Git, la biblioteca estándar de Python y pytest ya disponibles.

| Orden | Responsable propuesto | Tarea y dependencia | Criterio para pasar a la siguiente etapa |
| --- | --- | --- | --- |
| S1 | Máquina 1 | Construir un inventario de identificadores de pytest, marcas, historias, módulos, rutas y programas. Recopilar las dos baterías por separado. | La unión de las dos tandas del sistema coincide con la colección sin filtros. Cada parámetro aparece una vez. Las pruebas sin HU tienen dueño o una regla de ampliación. |
| S2a | Máquina 2 | Tras acordar el formato en S1, describir registro, reglas, catálogos, expedientes, dictamen y datos de prueba. | Un cambio en duplicados de PEG conserva las dos pruebas concurrentes. Un cambio de registro común alcanza los seis programas y el refrendo. |
| S2b | Máquina 3 | En paralelo con S2a, describir bandeja, firma, pagos, ejecución, portal, cierre y Calculadora. Mantener archivos distintos de S2a. | Un cambio en cheques encuentra saldos en HU-5.1, recorridos de PSAHEM y plazos. Un cambio en el mapa llega al navegador y a la lectura de datos. |
| S3 | Máquina 1 | Con S1 y los mapas de S2, crear el selector y sus pruebas. Integrar las dependencias automáticas con las declaradas. | Explica cada caso por ruta y cadena de dependencias. Maneja altas, borrados, renombres, archivos sin seguimiento, dependencias circulares y cambios combinados. |
| S4 | Las tres | Probar S3 en paralelo con la validación habitual y comparar con una ejecución completa del mismo contenido. | Verificar ejemplos históricos y al menos un cambio por familia del mapa. Ningún fallo reproducible de la completa debe quedar fuera de la selección. Ante una omisión ampliar la regla y agregar una regresión al selector. |
| S5 | Coordinación | Tras S4, habilitar el ciclo selectivo durante la implementación y documentarlo en la guía de trabajo. | Conservar un modo completo explícito, validación de integración y evidencia de qué quedó sin ejecutar. La activación es una tarea posterior. |

### Contrato propuesto del selector

1. Recibir como base el último commit validado para la tarea, incluso si ya se publicó parte del trabajo. Revisar desde la raíz `git diff --name-status -M <base> HEAD`, `git diff --cached --name-status -M`, `git diff --name-status -M` y `git ls-files --others --exclude-standard`. Leer en formato `-z` para respetar espacios y acentos. Unir rutas anteriores y nuevas. Incluir los archivos de las demás máquinas que cambiaron desde la base si alteran dependencias.
2. Mantener por grupo rutas de entrada, consumidores, historias y pruebas complementarias. Seguir importaciones de Python, incluidos ayudantes de pruebas, en sentido inverso y hasta que no aparezcan más consumidores. Para plantillas, JS, reglas, catálogos, rutas de Django y registros dinámicos añadir relaciones explícitas y sus pruebas. Conservar el mapa anterior para entender borrados y renombres.
3. Unir los identificadores de pytest, incluidos sus parámetros. Conservar todos los parámetros cuando no se pueda probar que corresponden a un solo programa. Separar por la marca real `navegador`. En este corte, dos pruebas de concurrencia de HU-1.1 usan esa marca para aislar la base y una de HU-8.5 usa Chromium fuera de `e2e/`. El nombre de la carpeta o un único filtro `-k` no bastan.
4. Mostrar antes de correr la base, rutas, explicación de cada inclusión o ampliación, grupos excluidos, comandos y total. Ofrecer `--explicar`, `--ejecutar` y `--completa`. Si no hay base válida, falta una regla, desaparece una prueba esperada o un cambio funcional selecciona cero casos, ampliar al producto afectado. Si ni siquiera se puede identificar el producto, ejecutar ambos. Un error de recopilación debe detener el cierre.
5. Ejecutar las rápidas, después navegador y los controles adicionales que correspondan. Evitar lanzar pytest sin identificadores por accidente al quedar vacía una tanda. Para una edición solo documental reconocida, registrar el motivo y las comprobaciones de documentos. Si cambia el volumen de consultas, bandeja, índices o generación masiva, incluir las pruebas de volumen.
6. Guardar localmente una ficha por máquina con base, HEAD, huella de archivos de trabajo y del mapa, versión del entorno, grupos, comandos, duraciones y resultados. Al reanudar, repetir la tanda interrumpida y las alcanzadas por cambios posteriores. Una prueba sin salida, omitida por falta de datos o interrumpida no cuenta como aprobada. No guardar contenido de formularios, archivos personales ni secretos.
7. Antes de integrar, ejecutar una vez por corte compartido el servicio completo y la Calculadora. Comparar contra las selecciones en el mismo contenido. Registrar pruebas elegidas frente al total, tiempo de selección más ejecución frente al tiempo completo, omisiones, repeticiones y fallos fuera de la selección. Usar el historial para ajustar las reglas, sin suprimir un caso por ser lento.

### Casos de aceptación para el piloto

| Entrada | Resultado esperado |
| --- | --- |
| Solo `test_recorrido_captura_local.py` | Dos casos de navegador, sin ejecutar pagos, mapas ni Calculadora. |
| `test_hu_1_1_duplicados.py` | 37 rápidas y dos concurrentes en el corte revisado. |
| `1c88cc5`, acciones tras la firma | Incluir las dos tandas de `test_hu_8_5_tras_firma.py` y los consumidores de las vistas y tareas del núcleo. |
| `df6c000`, convocatoria cerrada | Ampliar al sistema completo por el cambio a `pruebas/conftest.py`, aunque el cambio visible se concentre en recepción. |
| `513542e`, revisión del entregable de MFS y guías de CC | Incluir HU-4.2, formularios, adjuntos y guías de CC y MFS. Seguir las importaciones de sus pasos por las otras guías. |
| Se renombra una plantilla, se elimina un ayudante o se añade un archivo sin regla | Considerar ambas rutas, identificar importadores en el corte anterior y ampliar si se pierde la relación. |
| Se modifica una regla junto con un texto de seguimiento | La documentación no cancela las pruebas de la regla. |
| Dos máquinas cambian dependencias mientras corre una tanda | Marcar la evidencia con la huella anterior y repetir los cruces que quedaron desactualizados antes de integrarlos. |
