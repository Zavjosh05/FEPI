# Revisión de pruebas y plan de selección por impacto

**14 de diciembre de 2026 · Agente 2026-12-14 05:14 (máquina 3, Joshua).** Reserva en `cfb632c` sobre `ddcad8e`. Revisión de las dos baterías de pytest. La [selección automática](#uso-inmediato-durante-una-tarea) de W-65 está disponible para las tres máquinas.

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

El [selector](../../herramientas/pruebas_afectadas.py) se ejecuta desde la raíz con Python 3.11 o posterior. Usa Git, la biblioteca estándar y los entornos de pruebas que ya requiere el repositorio. En Windows invoca Docker mediante WSL. Para la Calculadora busca `.venv` y, si falta, usa el intérprete que ejecutó el comando.

```powershell
# Antes de editar, guardar la base original en la ficha. Usar el número de máquina asignado.
$base = git rev-parse HEAD
$env:FEPI_MAQUINA = "3"

# Ciclo normal durante la edición
python herramientas/pruebas_afectadas.py

# Ver qué se probaría y después cerrar la tarea con todos los cambios desde su inicio
python herramientas/pruebas_afectadas.py --base $base --explicar
python herramientas/pruebas_afectadas.py --base $base
```

| Opción | Efecto |
| --- | --- |
| Sin opciones o `--ejecutar` | Reúne cambios locales preparados, sin preparar y nuevos. Con una copia limpia indica cómo incluir los commits ya hechos. |
| `--base <SHA>` | Suma la diferencia entre ese commit y HEAD a los cambios locales. Recuperar siempre la base original de la ficha al reanudar. |
| `--rutas archivo1 archivo2` | Ciclo limitado a los archivos indicados, relativos a la raíz. Útil para aislar una operación mientras hay otros cambios en la copia. Usar `--base` para la validación final de la tarea. |
| `--solo-rutas` | Explica los archivos elegidos y sus dependencias sin arrancar Docker, Django ni el navegador. |
| `--explicar` | Además recopila casos reales, los agrupa por marcador y muestra comandos de pytest equivalentes. No ejecuta los casos ni reemplaza el registro de la última tanda. |
| `--maquina 1`, `2` o `3` | Separa el registro local, el proyecto de Docker Compose y su base. Tiene preferencia sobre `FEPI_MAQUINA`. Por omisión usa 1. |
| `--reanudar` | Repite el comando original con esta opción. Reutiliza tandas aprobadas si coinciden el corte, la selección y el entorno. La tanda interrumpida empieza de nuevo. |
| `--completa` | Ejecuta las pruebas del selector, migraciones, ambas tandas del sistema y la Calculadora. Reservar para integración, cambios transversales o dudas de cobertura. |

**Ejemplo de un ciclo corto** con dos archivos del sistema y uno de la Calculadora. En la comprobación inicial eligió 9 rápidas, 3 de la tanda de navegador y 2 de calibración. Al repetir con `--reanudar` se validó la colección y se reutilizaron las tres tandas.

```powershell
python herramientas/pruebas_afectadas.py --maquina 3 --rutas sistema/pruebas/e2e/test_recorrido_captura_local.py sistema/pruebas/test_hu_8_5_tras_firma.py calculadora/pruebas/test_calibracion_y_muestra.py
```

En el sistema, el selector utiliza un proyecto Docker Compose por máquina (`fepi_impacto_1`, `fepi_impacto_2` o `fepi_impacto_3`) y la imagen de pruebas del repositorio. Solo levanta la base de su proyecto y los contenedores de prueba. Al detener la demostración no se interrumpe este proyecto. Para detener su base después de la última tanda de la máquina 3, ejecutar desde `sistema/` el comando `wsl docker compose -p fepi_impacto_3 stop bd`. Se reutiliza su volumen en la siguiente ejecución.

El estado se guarda en `sistema/.pytest_cache/impacto/maquina-N.json`, sin versionar. Hay una última ejecución por número de máquina. Si se cambia el entorno externo o se sustituyen datos locales ignorados por Git, ejecutar de nuevo sin `--reanudar`. Guardar en la ficha la base, el comando y el primer resultado. Si una tanda se corta, comprobar que ya no esté activa antes de reiniciar con el mismo número. Para la entrega común se conserva [U48](revision_11_dic/frente_Q.md#u48).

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

## W-65 · Cómo se decide la selección

1. [Git y huellas](../../herramientas/impacto/cambios.py) consulta nombres de archivos separados por NUL. Conserva ambos lados de los renombres. Un archivo de código borrado en un producto amplía la comprobación a ese producto. Se ignoran los accesos directos locales de Windows sin seguimiento. Una base inválida detiene el proceso.
2. [El índice](../../herramientas/impacto/seleccion.py) lee Python sin importar la aplicación. Relaciona historias de los nombres de archivo y de las funciones, pruebas que importan directamente el módulo y ayudantes de pruebas que se importan entre sí. En una edición interna de funciones `test_*` ya existentes, si los ayudantes no cambiaron se ejecuta su archivo sin arrastrar a todos los importadores. Para una ruta explícita se incluyen los consumidores porque no se dispone del cambio concreto.
3. [El mapa](../../herramientas/impacto/mapa.py) cubre relaciones entre operaciones, plantillas, JavaScript y catálogos. La unidad de selección es el archivo de pruebas con todos sus parámetros. Las reglas declaradas requieren mantenimiento al añadir una operación o un consumidor dinámico. No se deducen automáticamente todas las llamadas en tiempo de ejecución. Si falta un grupo, se amplía al producto. Si se desconoce el producto o cambia el propio selector, se ejecutan ambos.
4. [Las tandas](../../herramientas/impacto/ejecucion.py) recopilan los casos mediante [pytest](../../herramientas/impacto/lote.py) y usan la marca efectiva `navegador`, incluidas las pruebas de concurrencia. Se comprueba la huella del conjunto exacto de identificadores aprobados frente al recopilado. Una omisión, un error o una recolección incompleta impiden certificar la tanda. Una selección vacía inesperada se intenta ampliar y si sigue incompleta se interrumpe.
5. Para reanudar se comprueban los commits, el contenido local, la selección, las versiones de los entornos de pytest y los comandos. Si cambia la copia durante una ejecución, volver a calcular la selección. Los archivos temporales no se comparten entre máquinas. Al modificar las reglas del selector se añaden casos en [test_selector.py](../../herramientas/impacto/test_selector.py).

```powershell
python -B -m unittest discover -s herramientas/impacto -t herramientas
```

### Verificación de la implementación

Se detectó una interrupción del servicio de base compartido durante la primera ejecución de las rápidas. Se separaron los proyectos Compose por máquina y se añadieron controles. La primera validación completa, en la máquina 3 sobre `b262601`, aprobó selector, migraciones y 1 277 rápidas, pero su tanda de navegador quedó sin certificar al cortarse la sesión mientras otra tarea modificaba los datos de prueba de la copia.

**Validación aprobada · 14-dic, 07:21 a 07:52.** Se repitió `python herramientas/pruebas_afectadas.py --maquina 1 --completa` en una copia aislada con `git worktree` sobre `f46a26f` (la rama compartida con los commits de esa mañana) más los archivos de W-65, sin cambios locales ajenos. Se enlazaron `.venv` y `calculadora/datos/edomex` para que no hubiera omisiones.

| Tanda | Resultado | Tiempo registrado |
| --- | ---: | ---: |
| Selector (`unittest`) | 22/22 | 4,9 s |
| Migraciones | Coinciden y se aplican desde cero | 67,9 s |
| Sistema, rápidas | 1 283/1 283 | 12 min 5 s |
| Sistema, navegador | 106/106 | 16 min 0 s |
| Calculadora | 79/79 | 1 min 24 s |

Selecciones en seco con `--rutas ... --solo-rutas`: la guía de PS arrastra sus cuatro consumidores (PS, RHF, PSAHEM y PEG anual); `pagos/cheques.py`, 48 archivos de pruebas; `ejecucion/reportes.py`, 45, incluidas las dos guías de PEG y los recorridos de HU-4.3.

### Casos que debe conservar el selector

| Entrada | Resultado esperado |
| --- | --- |
| Solo `test_recorrido_captura_local.py` | Dos casos de navegador, sin ejecutar pagos, mapas ni Calculadora. |
| Solo el cuerpo de una prueba en `test_hu_1_1_duplicados.py` | 37 rápidas y dos concurrentes. Si se modifica el ayudante compartido, añadir archivos consumidores. |
| `1c88cc5`, acciones tras la firma | Incluir las dos tandas de `test_hu_8_5_tras_firma.py` y los consumidores de las vistas y tareas del núcleo. |
| `df6c000`, convocatoria cerrada | Ampliar al sistema completo por el cambio a `pruebas/conftest.py`, aunque el cambio visible se concentre en recepción. |
| `513542e`, revisión del entregable de MFS y guías de CC | Incluir HU-4.2, formularios, adjuntos y guías de CC y MFS. Seguir las importaciones de sus pasos por las otras guías. |
| Se renombra una plantilla, se elimina un ayudante o se añade un archivo sin regla | Considerar ambas rutas y ampliar la selección cuando se pierde la relación. |
| Se modifica una regla junto con un texto de seguimiento | La documentación no cancela las pruebas de la regla. |
| Dos máquinas cambian dependencias mientras corre una tanda | Marcar la evidencia con la huella anterior y repetir los cruces que quedaron desactualizados antes de integrarlos. |
