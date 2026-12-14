# Frente Q · Calidad

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md) · [Dependencias y decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02) · [Tablero único](../../../AGENTS.md#9-tablero) · [Guía de reanudación](../REVISION_UI_Y_PROCESOS_11_DIC.md#p04)

**Inicio autorizado en `mejoras-interfaz-procesos` (D-150, M-29).** Esta ficha registra avances técnicos. La reserva de archivos, los mensajes y la autorización de relevo se publican en la sección 9 de AGENTS.md. Una persona por ficha a la vez. Las revisiones originales son antecedentes.

**Ámbito.** Pruebas compartidas, entorno, Nginx y ejecución final. **Máquina 1 · Próximo turno.** U17. Medir volumen y P-33 con el límite ordinario, conservando la primera salida.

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

## Antes de lanzar una prueba larga

Reservar en AGENTS.md la base de pruebas y los ayudantes que se vayan a editar. Anotar hora, comando, versión y cómo ver el estado antes de esperar. Desde sistema/ revisar los contenedores con wsl docker compose --profile pruebas ps -a. Si hay una ejecución viva, no duplicarla. Distinguir el primer intento de las repeticiones. Ver el [protocolo de verificación](../REVISION_UI_Y_PROCESOS_11_DIC.md#p19) y los [controles de cobertura](../REVISION_UI_Y_PROCESOS_11_DIC.md#cobertura).

## Transiciones preparadas y carga

Revisar _flujo_operacion.py (152), test_recorrido_tropiezos_s2.py (61 y 73), fixtures_m3.py (179) y test_hu_5_1.py (175, 187 y 294). Distinguir la preparación inicial de un cambio de estado que el recorrido dice verificar. Mantener P-33, las pruebas de plegado y la ejecución con PDF_REAL=1 antes de entregar. Medir las guías de MFS, RHF y PSAHEM y ajustar PESADAS según los tiempos.

## Control transversal de registro · W-60

Replicar los [casos de U49 a U51](TRES_MAQUINAS.md#evidencia-del-registro-que-se-debe-convertir-en-pruebas). R escribe las pruebas de HU-1.1. Q valida el conjunto con datos independientes y dos transacciones reales. Un segundo POST no debe producir otra alta ante el mismo envío. Comprobar los efectos después de confirmar la transacción. Además del caso de PEG, verificar que otros predios o conceptos válidos sigan siendo posibles. En U41 a U46 comprobar la guía por navegador y la variante de continuidad de cada programa. U48 reúne ambos resultados.

<a id="u02"></a>

## [U02 · Quitar la carrera al guardar el contrato](../REVISION_UI_Y_PROCESOS_11_DIC.md#u02)

**P0** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · RU-21

Esperar el mensaje de guardado y comprobar el identificador de la versión creada antes de cambiar a Jurídica. Revisar el mismo patrón en las demás guías.

**Reservas que conviene revisar.** pruebas/e2e/test_guia_{cc,ps,peg}.py

**Cómo verificar.** HU-3.2. Jurídica abre esa versión. Repetir tres veces en serie y en paralelo incluyendo PS antes de PEG. Registrar cada intento sin pausas fijas ni reintentos ocultos.

- 16:35 · Agente 2026-12-11 16:31 · U02 · En curso en `mejoras-interfaz-procesos` desde `05b4b25`. RU-21 reprodujo la navegación al destino equivocado antes del relevo. Centralizar la espera en `_guia.py` para CC, PS y PEG. Los otros dos recorridos de HU-3.2 ya esperan el historial. Probar tres series y tres tandas paralelas.
- 16:37 · Agente 2026-12-11 16:31 · U02 · Por verificar. Se añadió `guardar_version_y_relevar`. En curso `pytest -n 3 --dist=loadfile` y `pytest -p no:xdist` sobre `pruebas/e2e/test_guia_{ps,peg,cc}.py` en ese orden, tres vueltas. Turno de la base predeterminada.
- 16:52 · Agente 2026-12-11 16:31 · U02 · Hecho en la base predeterminada. PS, PEG y CC en ese orden de argumentos. Paralelo 1, 2 y 3 con 3/3 cada vez (83, 101 y 100 s). Serie 1, 2 y 3 con 3/3 en cada una (178, 173 y 215 s). Sin pausas fijas ni reintentos. Playwright comprobó el relevo, número de versión y contenido. Queda la batería integrada.
- 17:02 · Agente 2026-12-11 16:31 · U02 · Control complementario de U03 y U04 en `66b8084`. Dos ensayos temporales de Chromium en `probosque_validar_ui` pasaron en 85 s con PDF real. Convertirlos en regresiones de navegador para la toma por unidad y la aclaración de la verificación. La batería rápida está en curso.
- 17:06 · Agente 2026-12-11 16:31 · U02 · Regresiones complementarias de U03 y U04 verificadas con `pytest -p no:xdist -q pruebas/e2e/test_recorrido_hu_8_5_y_8_7.py` en `probosque_u0304`, 2/2 en 107 s. Se prepara por servicios hasta cada relevo. En Chromium se toma por unidad y se aclara la lista en el formulario. Se lee el PDF con pypdfium2. El archivo se añadió antes de la fase de navegador de la batería general.

<a id="u17"></a>

## [U17 · Diagnosticar las caídas en paralelo](../REVISION_UI_Y_PROCESOS_11_DIC.md#u17)

**P1** · Requiere [U02](../REVISION_UI_Y_PROCESOS_11_DIC.md#u02) · RU-21

Medir duración, recursos y salida de P-33 y volumen en paralelo y en serie. Sustituir date.today() de _guia.py por el reloj local del sistema. Medir las guías nuevas y distribuir las más lentas mediante PESADAS.

**Reservas que conviene revisar.** pruebas/conftest.py, test_nucleo_volumen.py y P-33

**Cómo verificar.** Probar a ambos lados de la medianoche UTC y local. Registrar primera ejecución y repeticiones. Separar pruebas solo con evidencia de mayor fiabilidad. Conservar los límites de consultas.

**Estado · Hecho (máquina 1, Joshua, base `d68e068`, P-112).**

- 13:05 · Agente 2026-12-12 12:55 · En serie y solas: volumen 195 s, P-33 186 s y tablas largas 31 s; con 10 procesos pasan del límite de 300 s y el límite en modo «thread» tumba el proceso. cProfile: 106 s de 320 s en `leer_json` de `datos/formularios_programas.json` (12,638 lecturas; ~6 ms cada una porque el código se lee desde la carpeta de Windows montada; decodificar cuesta 0.26 ms).
- 13:40 · Cambios: `nucleo/catalogos.datos_formularios` guarda el texto por proceso y decodifica en cada llamada (copia propia, sin compartir objetos). `_guia.py` y los recorridos HU-5.2 y HU-5.3 usan `timezone.localdate()` en vez de `date.today()` (UTC en el contenedor). Prueba nueva `test_pruebas_reloj_local.py`. En serie: volumen 100 s, P-33 59 s, tablas 14 s; mismas consultas por página. 5/5.
- 13:45 · Batería completa en paralelo en segundo plano (rápidas `-n 10` y navegador `-n 4`, con `--durations`). Primera corrida: 1022/1023 rápidas en 8 min 14 s; volumen volvió a tumbar su proceso («node down») y P-33 tardó 227 s (59 s sola). Navegador 76/76 en 7 min; las guías de CC, PS y PEG, de 50 a 66 s, son las más lentas. Migraciones correctas. Un segundo perfil de volumen ya no muestra lecturas de disco relevantes: el resto es espera de la base (132 mil consultas), que con 10 procesos se triplica.
- 14:35 · `conftest.py`: las `PESADAS` tienen 900 s de límite (antes solo con PDF_REAL=1) y se agregan las guías de navegador (`e2e/test_guia_`) para que arranquen primero. No se separa ninguna prueba a serie: con el límite basta. Batería completa repetida en segundo plano.
- 14:50 · Segunda corrida completa: 1023/1023 rápidas en 8 min 04 s (volumen 316 s y P-33 221 s, ya dentro del límite), 76/76 de navegador en 6 min 40 s y migraciones correctas. Límites de consultas sin cambio. Ambos lados de la medianoche: `test_pruebas_reloj_local.py` comprueba con `reloj.en` que a las 19:30 de México el día UTC ya es el siguiente y que ninguna prueba usa `date.today()` ni `datetime.now()`.
- 16:10 · M-39 (aviso de la máquina 2, P-117) · `test_recorrido_sprint_2_completo.py` y `test_recorrido_hu_3_3.py` marcaban las casillas de verificación antes de que recargara la página rechazada: el bloque «verificación» ya está en el formulario desde el inicio, así que esperarlo no esperaba nada. Ahora el primer envío espera la navegación. Tres vueltas en paralelo (`-n 4`) junto con las guías de PS y CC: 6/6 cada una (94, 98 y 106 s). Las guías de CC, PS y PEG y la captura local ya esperaban un texto que solo aparece tras el envío.

<a id="u40"></a>

## [U40 · Declarar la codificación de la Calculadora](../REVISION_UI_Y_PROCESOS_11_DIC.md#u40)

**P3** · Requiere [U01](../REVISION_UI_Y_PROCESOS_11_DIC.md#u01) · RU-20

El HTML ya declara UTF-8 y se ve bien en el navegador. Verificar la cabecera de la página servida por Nginx y corregir solo donde corresponda. Mantener intactos los resultados forestales.

**Reservas que conviene revisar.** docker/nginx.conf y pruebas/test_nucleo_calculadora.py

**Cómo verificar.** Integración de M7. Comprobar cabecera y acentos a través de Nginx, sin modificar descargas ni contenido binario. Repetir las pruebas de la Calculadora si cambia su entrega.

- 10:27 (12-dic) · Agente 2026-12-12 04:15 · U40 · En curso en `mejoras-interfaz-procesos`, `221c85b`. RU-20. Antes, con un Nginx aparte y la configuración del repositorio, `/calculadora/` respondió `text/html` sin juego de caracteres y `test_nginx_declara_la_codificacion_de_la_calculadora` falló.
- 10:37 · Agente 2026-12-12 04:15 · U40 · Hecho. `charset utf-8;` solo en `/calculadora/`. Con Nginx la página y `index.html` responden `text/html; charset=utf-8`; JSON, PNG y TopoJSON conservan su tipo, y la huella de los cinco archivos comprobados coincide con `docs/calculadora/`. `test_nucleo_calculadora.py` 4/4. La prueba versionada revisa la configuración; la respuesta real se midió con un contenedor temporal. El Nginx levantado toma el cambio al recrearse. Las pruebas de la Calculadora no se corrieron porque su contenido no cambió.

<a id="u43"></a>

## [U43 · PS sin el adjunto opcional](../REVISION_UI_Y_PROCESOS_11_DIC.md#u43)

**Cierre** · Requiere [U02](../REVISION_UI_Y_PROCESOS_11_DIC.md#u02), [U07](../REVISION_UI_Y_PROCESOS_11_DIC.md#u07), [U19](../REVISION_UI_Y_PROCESOS_11_DIC.md#u19), [U32](../REVISION_UI_Y_PROCESOS_11_DIC.md#u32), [U33](../REVISION_UI_Y_PROCESOS_11_DIC.md#u33), [U36](../REVISION_UI_Y_PROCESOS_11_DIC.md#u36) · RU-22 · RU-25 · PX-03

Completar la base del predio después de registrar. Seguir el folio por visita, contrato, vale, surtido parcial, verificación, solicitud y cierre. Conservar el caso con polígono inicial.

**Reservas que conviene revisar.** pruebas/e2e/test_guia_ps.py

**Cómo verificar.** La cola muestra la visita una sola vez. Probar saldo y sobrevivencia, rechazo ante discrepancia sin resolver, soporte válido, pago y cierre. Verificar el cambio a Jurídica.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

- 14-dic · Agente 2026-12-14 04:40 (máquina 1, Joshua) · U43 sobre `627a039`, reserva `955d629`. `test_hu_1_3_guia_ps_sin_poligono_inicial_hasta_el_cierre` en `pruebas/e2e/test_guia_ps.py` registra por pantalla la guía de PS sin `poligono_predio_archivo`; la Delegación adjunta el terreno y publica la visita en la cola.
- Ajustes de la prueba, no del sistema: Jurídica ve la tarea como «Dictamen jurídico» con «Tomar»; el verificador entra a `/verificacion/` y no a la bandeja; en Amecameca la verificación es automática por turnos, así que el titular la reparte con «Auto» desde «Falta asignar».
- Hecho (P-148, MO-128). 1/1 en 79,75 s con `pytest -q -p no:xdist pruebas/e2e/test_guia_ps.py -k sin_poligono` y 4/4 en 134,02 s con `pytest -q pruebas/e2e/test_guia_ps.py pruebas/e2e/test_guia_rhf.py -n 4` (servicio de pruebas, `CAPTURAS=0`). Se comprueban la visita una sola vez en la cola, el relevo a Jurídica, el saldo del vale tras el surtido parcial, la ministración 2 detenida con el soporte «Falta» y sin envío mientras el acta está pendiente, la aclaración, ambos pagos y el cierre. El caso con polígono inicial sigue en `test_guia_ps_un_folio_del_registro_al_cierre`. Siguiente: U45.

<a id="u48"></a>

## [U48 · Validar la entrega integrada](../REVISION_UI_Y_PROCESOS_11_DIC.md#u48)

**Cierre** · Requiere [U47](../REVISION_UI_Y_PROCESOS_11_DIC.md#u47) · RU-21 · PX-12

Ejecutar la batería en un corte estable. Comparar primer intento y repeticiones. Confirmar pruebas por rol, seis folios navegados y PDF reales antes de entregar. Informar regresiones y tramos sin comprobar.

**Reservas que conviene revisar.** Batería completa, enlaces por rol y verificación de cierre

**Cómo verificar.** Entregar commit local de referencia, conteos, resultados por programa, riesgos y decisiones pendientes. Con fallos abiertos queda por verificar. La publicación requiere una instrucción de Joshua.

**Punto inicial · Pendiente.** Sin reserva ni cambios de implementación. Revisar las dependencias y abrir el primer registro de esta tarea. Mantener las entradas anteriores.

- 09:20 (14-dic) · Agente 2026-12-14 09:20 (máquina 1, Joshua) · U48 · Reservada sobre `087e4c5` (U47 hecha; U38 y U39 aplazadas con motivo). Orden: copia aislada del commit, `pruebas_afectadas.py --completa --maquina 1` como primer intento, después rápidas con `PDF_REAL=1` y navegador con `CAPTURAS=1` como repetición, y comparación de ambos. Estado en `sistema/.pytest_cache/impacto/maquina-1.json` de la copia; si se corta, `--reanudar`.
- 10:12 (14-dic) · Agente 2026-12-14 09:20 (máquina 1, Joshua) · U48 · **En pausa por indicación de Joshua.** Primer intento sobre `087e4c5` aprobado (09:17–09:49): selector 22/22, migraciones correctas, 1 283/1 283 rápidas en 685,22 s, 106/106 de navegador en 1 006,13 s y Calculadora 79/79 en 84,63 s, con el sitio de demostración levantado en paralelo. La repetición (rápidas con `PDF_REAL=1`, después navegador con `CAPTURAS=1` en `documentacion/capturas_u48/` de la copia) se detuvo a medias, sin resultado. **Para retomar:** la copia aislada sigue en `C:\Users\josh\Documents\GitHub\FEPI-u48` (worktree desacoplado en `087e4c5`, con uniones a `.venv` y `calculadora/datos/edomex`: quitarlas con `rmdir` antes de `git worktree remove --force`). Repetir desde las rápidas con `PDF_REAL=1` y `--junitxml`, después el navegador con capturas; comparar con el primer intento; reemplazar las capturas de los sprints que tengan el mismo nombre y regenerar los resúmenes como en W-43.
