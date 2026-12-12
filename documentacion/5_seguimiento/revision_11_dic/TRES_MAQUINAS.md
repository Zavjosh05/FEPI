# Tres máquinas para el plan de interfaz y procesos

[Plan y orden de entrega](../REVISION_UI_Y_PROCESOS_11_DIC.md#lote) · [Tablero único](../../../AGENTS.md#9-tablero) · [Decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02) · [Registro y refrendo](../REVISION_UI_Y_PROCESOS_11_DIC.md#alta)

**W-60 · 12 de diciembre de 2026.** El código comprobado es `892d63b`. Para arrancar, las tres máquinas deben tener el mismo commit que ya incluya W-60 y las reservas del turno. La rama autorizada es `mejoras-interfaz-procesos` (D-150 y M-28). El reparto no autoriza publicar, fusionar otras ramas ni crear nuevas ramas de trabajo.

## Preparar las tres copias

1. K comprueba `git status --short --branch`, `git log --oneline -10` y `git rev-parse HEAD`. Conserva la copia de referencia. Fija en la sección 9 de AGENTS.md la base, el turno y las tres reservas, cada una firmada por su responsable con tarea, ficha y rutas exactas. Una reserva se confirma antes de editar. Si hay cambios ajenos, se conservan y se aparta esa ruta.
2. Repartir el mismo corte por el medio autorizado por Joshua. Las máquinas 2 y 3 usan copias independientes. Comparar el SHA completo, no solo el nombre de rama. Un tablero copiado en otro equipo no refleja liberaciones posteriores. Las ampliaciones, los relevos y los mensajes se registran por turno en el tablero de referencia. Si se pierde acceso a él, seguir solo dentro de la reserva confirmada.
3. Una instalación local de Docker y una base de pruebas por máquina. Actualizar imágenes por la migración de datos `recepcion/0011` y el cambio de Nginx (M-32). Usar datos ficticios. No compartir volúmenes, capturas ni bases de demostración. Dentro de una máquina, ejecutar una batería por base y conservar el resultado de la primera corrida.
4. Cada equipo conserva evidencia en sus fichas. Para el primer turno, copiar al tablero las rutas concretas de la siguiente tabla que se vayan a usar.

| Máquina | Primer turno y archivos, desde `sistema/` | Qué debe entregar |
| --- | --- | --- |
| 1 · [K](frente_K.md), [Q](frente_Q.md), [E](frente_E.md), [G](frente_G.md) | [U17](frente_Q.md#u17) · `pruebas/test_nucleo_volumen.py`, `pruebas/test_cierre_tecnico_interfaz.py`, `pruebas/conftest.py` | Medición con el límite ordinario y comparación en serie. Si dura, continuar U22 en rutas del portal sin lanzar otra batería sobre esa base. |
| 2 · [R](frente_R.md), [V](frente_V.md) | [U49](frente_R.md#u49) · `recepcion/forms.py`, `recepcion/views.py`, `recepcion/servicios.py`, `recepcion/templates/recepcion/registrar.html`, `pruebas/test_hu_1_1_duplicados.py` (nuevo) | Prueba que detecta los dos folios, control de repetición y validación de PEG. Seguir con U50 y U51 en la misma copia. |
| 3 · [B](frente_B.md), [I](frente_I.md) | [U14.b](frente_B.md#u14) · `nucleo/models.py`, `pruebas/test_hu_8_4.py` y plantillas de acciones reservadas por nombre | Verificar los permisos por etapa y puesto. Entregar la lista de acciones para U26.b, U28.b, U29 y U35. |

## Propiedad de rutas y cruces

La tabla fija quién escribe cada archivo cuando una tarea cruza frentes. Las excepciones por nombre prevalecen sobre la carpeta. Cada equipo trabaja en una tarea por archivo a la vez. Una ruta nueva se reserva antes de usarla.

| Dueño | Rutas exclusivas | Límites y entregas |
| --- | --- | --- |
| 1 | `portal/`, `ejecucion/`, `pagos/`, `contrato/planta.py`, Docker, pruebas comunes, `pruebas/e2e/_*.py` | La 3 define el significado de los plazos en U23 y el contrato de U29. La 1 adapta portal y pagos, incluidos los fragmentos de U28, U32 y U34. |
| 2 | `recepcion/`, `datos/formularios_programas.json`, `estaticos/js/registro_formulario.js`, plantillas de campo `nucleo/templates/nucleo/campo_*.html`, [CAMPOS_OPCIONALES.md](CAMPOS_OPCIONALES.md) | Excepto las tres plantillas de la 3 indicadas abajo. U07, U19.b, U24, U25.b y U49 a U51 se turnan en registro. La 2 entrega a la 3 las condiciones de U11 y los textos de U34. |
| 3 | `nucleo/` salvo campo, `dictamen/`, `contrato/` salvo planta, `plantillas/base.html`, CSS común, `recepcion/templates/recepcion/{validar,expediente}.html` y `recepcion/templates/recepcion/pestanas/validacion.html` | U21 después de U11. Para U29 entregar ejemplo de acción, rol, permiso, destino, bloqueo y plazo. Cada propietario implementa el adaptador en su módulo. La 3 cierra U32 y U34 después de verificar los tres aportes. |
| 1 por turnos | Tablero de referencia, plan, PDF, AVANCE, BITACORA, manual, generadores y persistencia | Un solo turno para numeración y migraciones. La 2 propone cambios en recepción, la 3 en núcleo. Acordar primero las dependencias. Generar sobre la última base integrada y probar actualización, reversibilidad y arranque limpio. |
| Por programa | 1 · guías PS, PSA y PEG. 2 · CC y MFS. 3 · RHF | U41 a U46 trabajan en archivos de prueba distintos. Si hace falta cambiar una ayuda común, la 1 la entrega primero. Los demás esperan ese cambio o avanzan en casos independientes. |

## Entregar sin mezclar los archivos comunes

- **Trabajo en paralelo.** Cada máquina añade a su ficha responsable, base, diferencias, próxima acción y resultados. Los tres equipos pueden programar y probar a la vez. Los cambios a archivos comunes se hacen en serie en la copia de referencia, con la reserva correspondiente. Evitar tres versiones divergentes de AGENTS.md, AVANCE.md y BITACORA.md.
- **Un paquete por tarea.** En las copias 2 y 3, preparar solo las rutas reservadas, incluidos archivos nuevos y ficha. Revisar `git diff --cached --name-only` y `git diff --cached --check`. Entregar la diferencia binaria de esas rutas respecto de la base anotada, por ejemplo con `git diff --cached --binary --output=../U49a.patch` si el índice contiene únicamente esa entrega. No incluir archivos locales, credenciales ni datos personales. Mantener el original hasta confirmar la integración.
- **Un commit por tarea.** La 1 integra en orden de dependencias. Primero comprueba la lista de rutas, la base y `git apply --check` sobre la revisión vigente. Un solapamiento vuelve al dueño con el archivo y la prueba afectada. Cuando aplique limpiamente, repetir las pruebas de la tarea y sus cruces. El responsable incorpora las notas de avance y bitácora en su turno y se hace el commit verificado con rutas explícitas. No crear un segundo commit de la misma entrega en cada equipo.
- **Siguiente turno.** Anotar SHA y evidencia en el tablero. Para el siguiente lote partir de una copia limpia del corte aceptado, conservando cualquier trabajo local pendiente. U47 reúne todos los recorridos y U48 corre la batería completa sobre ese mismo corte. Nada se publica automáticamente.
- **Interrupción.** Antes de esperar una prueba, dejar en la ficha y al pausar en el tablero la máquina, tarea, base, archivos nuevos o modificados, comando, contenedor, salida, último resultado y siguiente acción. La reserva continúa hasta el relevo explícito. Un proceso sin salida queda por verificar. Si falta una decisión, congelar solo esa parte.

## Evidencia del registro que se debe convertir en pruebas

**Comprobación sobre `892d63b`.** Pasaron 23 pruebas de `test_hu_1_1_refrendo.py` y `test_nucleo_mfs_peg.py`. Esas pruebas cubren reglas y casos individuales. Las comprobaciones temporales adicionales se hicieron con pytest y el cliente Django en una base aislada, sin navegador. No se modificó el código ni se ejecutó una prueba concurrente en esta revisión.

| Caso | Cómo reproducir con datos ficticios | Resultado que debe exigir la nueva prueba |
| --- | --- | --- |
| P-110 · U49.a | Por separado para CC, MFS, PS, RHF, PSA y PEG, invocar dos veces `pruebas.e2e._guia.registrar(clave)`. Hoy cada envío crea un expediente y acuse. Ese ayudante exige que haya un alta nueva, por lo que la regresión deberá inspeccionar el segundo POST y contar filas. | Ante un reintento, un solo folio, un acuse o aviso y los mismos documentos. Probar doble clic, recarga y dos transacciones. Distinguir el reintento de una segunda captura independiente. |
| P-110 · U49.b | En PEG las dos solicitudes tienen el mismo ciclo, núcleo y CURP de la persona beneficiaria. La persona solicitante es el núcleo. La unicidad del folio en `nucleo/models.py` no detecta este caso. | Dos capturas independientes para el mismo guardabosque activo no llegan a dos altas. Verificar la identidad normalizada, incluso en distinta delegación. Evaluar por separado la selección limitada por núcleo (ROP 8.1.2 k). |
| P-111 · U50 y U51 | CC sin ejercicios previos. Registrar la guía, repetir el envío con `es_refrendo=on` y cambiar `folio_predio`. Un folio externo del año previo vuelve al formulario (200). El del año en curso crea un refrendo (302) y reutiliza el predio. | Rechazar el mismo ejercicio en formulario y servicio. Si falta el histórico ofrecer captura externa, sin dar por verificada la participación. Probar también con ejercicios cargados parcialmente. |

**Puntos del código.** `recepcion/forms.py` intenta el año previo y luego cualquier año del programa. `recepcion/servicios.py` condiciona el cotejo estricto a que exista un ejercicio anterior. `recepcion/antecedentes.py` ya busca por persona o predio. Reutilizar ese motor y verificar la correspondencia completa antes de mostrar o copiar un expediente. Conservar los datos del ejercicio anterior y la vigencia documental por requisito.
