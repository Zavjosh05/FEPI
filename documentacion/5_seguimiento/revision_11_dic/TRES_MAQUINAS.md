# Tres máquinas para el plan de interfaz y procesos

[Plan y orden de entrega](../REVISION_UI_Y_PROCESOS_11_DIC.md#lote) · [Tablero único](../../../AGENTS.md#9-tablero) · [Decisiones](../REVISION_UI_Y_PROCESOS_11_DIC.md#p02) · [Registro y refrendo](../REVISION_UI_Y_PROCESOS_11_DIC.md#alta)

**W-60 · 12 de diciembre de 2026.** El código comprobado es `892d63b`. Para arrancar, las tres máquinas deben tener el mismo commit que ya incluya W-60 y las reservas del turno. La rama autorizada es `mejoras-interfaz-procesos` (D-150 y M-28).

**W-61 · Ajuste del mismo día.** Las tres máquinas trabajan sobre la rama de GitHub: cada una hace y sube sus propios commits (`git pull --rebase` y `git push`). La copia de GitHub es la de referencia, también para el tablero. No se intercambian parches ni hay una máquina que integre por las demás. No se usa force-push, no se crean ramas nuevas y nada pasa a `main` sin indicación de Joshua.

## Preparar las tres copias

1. Cada máquina actualiza su copia con `git pull --ff-only` y comprueba `git status --short --branch`, `git log --oneline -10` y `git rev-parse HEAD`. El SHA completo debe coincidir con el de GitHub. Si hay cambios ajenos sin commit, se conservan y se aparta esa ruta.
2. Joshua asigna la persona de cada máquina. Se anota en la tabla siguiente y en la sección 9 de AGENTS.md con su nombre, además del «Agente AAAA-MM-DD HH:MM» de quien ejecuta.
3. **Reservar es subir.** Antes de editar, `git pull --rebase`, agregar la reserva al tablero (tarea, ficha y rutas exactas), hacer un commit solo con esa fila y subirlo. Si el push se rechaza, repetir `git pull --rebase` y revisar si otra máquina reservó las mismas rutas antes de continuar. Liberar, ampliar, relevar y dejar mensajes sigue el mismo camino. Sin conexión, seguir solo dentro de la reserva ya subida.
4. Una instalación local de Docker y una base de pruebas por máquina. Actualizar imágenes por la migración de datos `recepcion/0011` y el cambio de Nginx (M-32). Usar datos ficticios. No compartir volúmenes, capturas ni bases de demostración. Dentro de una máquina, ejecutar una batería por base y conservar el resultado de la primera corrida.
5. Cada equipo conserva evidencia en sus fichas. Para el primer turno, copiar al tablero las rutas concretas de la siguiente tabla que se vayan a usar.

| Máquina | Persona | Primer turno y archivos, desde `sistema/` | Qué debe entregar |
| --- | --- | --- | --- |
| 1 · [K](frente_K.md), [Q](frente_Q.md), [E](frente_E.md), [G](frente_G.md) | Joshua (12-dic) | [U17](frente_Q.md#u17) · `pruebas/test_nucleo_volumen.py`, `pruebas/test_cierre_tecnico_interfaz.py`, `pruebas/conftest.py` | Medición con el límite ordinario y comparación en serie. Si dura, continuar U22 en rutas del portal sin lanzar otra batería sobre esa base. |
| 2 · [R](frente_R.md), [V](frente_V.md) | Omar (12-dic) | [U49](frente_R.md#u49) · `recepcion/forms.py`, `recepcion/views.py`, `recepcion/servicios.py`, `recepcion/templates/recepcion/registrar.html`, `pruebas/test_hu_1_1_duplicados.py` (nuevo) | Prueba que detecta los dos folios, control de repetición y validación de PEG. Seguir con U50 y U51 en la misma copia. |
| 3 · [B](frente_B.md), [I](frente_I.md) | Joshua (12-dic, desde la copia de la máquina 1) | [U14.b](frente_B.md#u14) · `nucleo/models.py`, `pruebas/test_hu_8_4.py` y plantillas de acciones reservadas por nombre | Verificar los permisos por etapa y puesto. Entregar la lista de acciones para U26.b, U28.b, U29 y U35. |

## Propiedad de rutas y cruces

La tabla fija quién escribe cada archivo cuando una tarea cruza frentes. Las excepciones por nombre prevalecen sobre la carpeta. Cada equipo trabaja en una tarea por archivo a la vez. Una ruta nueva se reserva antes de usarla.

| Dueño | Rutas exclusivas | Límites y entregas |
| --- | --- | --- |
| 1 | `portal/`, `ejecucion/`, `pagos/`, `contrato/planta.py`, Docker, pruebas comunes, `pruebas/e2e/_*.py` | La 3 define el significado de los plazos en U23 y el contrato de U29. La 1 adapta portal y pagos, incluidos los fragmentos de U28, U32 y U34. |
| 2 | `recepcion/`, `datos/formularios_programas.json`, `estaticos/js/registro_formulario.js`, plantillas de campo `nucleo/templates/nucleo/campo_*.html`, [CAMPOS_OPCIONALES.md](CAMPOS_OPCIONALES.md) | Excepto las tres plantillas de la 3 indicadas abajo. U07, U19.b, U24, U25.b y U49 a U51 se turnan en registro. La 2 entrega a la 3 las condiciones de U11 y los textos de U34. |
| 3 | `nucleo/` salvo campo, `dictamen/`, `contrato/` salvo planta, `plantillas/base.html`, CSS común, `recepcion/templates/recepcion/{validar,expediente}.html` y `recepcion/templates/recepcion/pestanas/validacion.html` | U21 después de U11. Para U29 entregar ejemplo de acción, rol, permiso, destino, bloqueo y plazo. Cada propietario implementa el adaptador en su módulo. La 3 cierra U32 y U34 después de verificar los tres aportes. |
| Cualquiera, por turnos | Plan, PDF, manual, generadores, persistencia y migraciones | Reservar antes de editar, como cualquier ruta. Una sola migración a la vez: quien la reserva la genera sobre lo último de GitHub y prueba actualización, reversibilidad y arranque limpio. La 2 propone cambios de modelo en recepción, la 3 en núcleo. |
| Cada una, sus filas | Tablero (AGENTS.md), AVANCE y BITACORA | Cada máquina agrega solo sus propias filas en el mismo commit de su tarea. No se reserva el archivo completo. Si dos tomaron el mismo ID (P-, MO-, M-, W-), quien sube después renumera al siguiente libre. |
| Por programa | 1 · guías PS, PSA y PEG. 2 · CC y MFS. 3 · RHF | U41 a U46 trabajan en archivos de prueba distintos. Si hace falta cambiar una ayuda común, la 1 la entrega primero. Los demás esperan ese cambio o avanzan en casos independientes. |

## Entregar sin mezclar los archivos comunes

- **Trabajo en paralelo.** Cada máquina añade a su ficha responsable, base, diferencias, próxima acción y resultados. Los tres equipos programan, prueban y suben a la vez. Los archivos comunes siguen la tabla anterior: rutas por turno con reserva y documentos de seguimiento solo con filas propias.
- **Un commit por tarea, de quien la hizo.** Agregar solo las rutas reservadas, incluidos archivos nuevos, ficha y las filas de avance y bitácora de esa tarea (`git add <rutas>`, nunca `git add -A`). Revisar `git diff --cached --name-only` y `git diff --cached --check`. No incluir archivos locales, credenciales ni datos personales. El mensaje lleva el ID de la historia, como hasta ahora.
- **Subir.** `git pull --rebase` y luego `git push`. Si el rebase trajo cambios de otra máquina en las rutas o dependencias de la tarea, repetir sus pruebas antes de subir. Un conflicto en las filas de AVANCE, BITACORA o el tablero se resuelve conservando las filas de ambos. Un conflicto en código de otra máquina indica una reserva cruzada: detener el rebase (`git rebase --abort`), avisar en el tablero y acordar con su dueño. Nunca resolver sobre el trabajo ajeno ni usar force-push.
- **Dependencias.** Una dependencia se libera cuando su commit está en GitHub y su autor anota el SHA en el tablero. Quien la usa actualiza su copia y corre las pruebas de cruce. Si falla la verificación, detener solo la cadena afectada, conservar la evidencia y avisar al dueño.
- **Ruta crítica.** U33 espera U19, U24, U25, U49, U50 y U51, todas sobre `registrar.html` y `recepcion/servicios.py` de la máquina 2, así que su cola marca el ritmo del cierre. Si la 1 o la 3 quedan libres, pueden tomar, con reserva, pruebas que no tocan esas rutas: los recorridos U41 y U42 o la regresión de U49 en un archivo nuevo, que la 2 retoma después.
- **Cierre.** La máquina 1 coordina U47 y U48 sobre un mismo SHA de GitHub que las tres hayan anotado. Subir solo commits verificados. Nada pasa a `main` sin indicación de Joshua.
- **Interrupción.** Antes de esperar una prueba, dejar en la ficha y al pausar en el tablero la máquina, tarea, base, archivos nuevos o modificados, comando, contenedor, salida, último resultado y siguiente acción. El trabajo sin commit se queda en la máquina: no subir commits a medias. La reserva continúa hasta el relevo explícito. Un proceso sin salida queda por verificar. Si falta una decisión, congelar solo esa parte.

## Evidencia del registro que se debe convertir en pruebas

**Comprobación sobre `892d63b`.** Pasaron 23 pruebas de `test_hu_1_1_refrendo.py` y `test_nucleo_mfs_peg.py`. Esas pruebas cubren reglas y casos individuales. Las comprobaciones temporales adicionales se hicieron con pytest y el cliente Django en una base aislada, sin navegador. No se modificó el código ni se ejecutó una prueba concurrente en esta revisión.

| Caso | Cómo reproducir con datos ficticios | Resultado que debe exigir la nueva prueba |
| --- | --- | --- |
| P-110 · U49.a | Por separado para CC, MFS, PS, RHF, PSA y PEG, invocar dos veces `pruebas.e2e._guia.registrar(clave)`. Hoy cada envío crea un expediente y acuse. Ese ayudante exige que haya un alta nueva, por lo que la regresión deberá inspeccionar el segundo POST y contar filas. | Ante un reintento, un solo folio, un acuse o aviso y los mismos documentos. Probar doble clic, recarga y dos transacciones. Distinguir el reintento de una segunda captura independiente. |
| P-110 · U49.b | En PEG las dos solicitudes tienen el mismo ciclo, núcleo y CURP de la persona beneficiaria. La persona solicitante es el núcleo. La unicidad del folio en `nucleo/models.py` no detecta este caso. | Dos capturas independientes para el mismo guardabosque activo no llegan a dos altas. Verificar la identidad normalizada, incluso en distinta delegación. Evaluar por separado la selección limitada por núcleo (ROP 8.1.2 k). |
| P-111 · U50 y U51 | CC sin ejercicios previos. Registrar la guía, repetir el envío con `es_refrendo=on` y cambiar `folio_predio`. Un folio externo del año previo vuelve al formulario (200). El del año en curso crea un refrendo (302) y reutiliza el predio. | Rechazar el mismo ejercicio en formulario y servicio. Si falta el histórico ofrecer captura externa, sin dar por verificada la participación. Probar también con ejercicios cargados parcialmente. |

**Puntos del código.** `recepcion/forms.py` intenta el año previo y luego cualquier año del programa. `recepcion/servicios.py` condiciona el cotejo estricto a que exista un ejercicio anterior. `recepcion/antecedentes.py` ya busca por persona o predio. Reutilizar ese motor y verificar la correspondencia completa antes de mostrar o copiar un expediente. Conservar los datos del ejercicio anterior y la vigencia documental por requisito.
