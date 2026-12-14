# Mejoras al registro de solicitudes · 14-dic-2026

Observaciones de Joshua al probar la ventanilla en la demostración (rama `mejoras-interfaz-procesos`). Cada punto se
revisó en el código y en los seis programas. Este documento solo registra las mejoras: ninguna está implementada,
salvo la del correo de PEG ([ME-05](#me-05)), que está en curso. Bitácora: W-67 y P-155 a P-159.

**Criterio general (Joshua).** El registro no pide un dato que no venga en el formato oficial o en las reglas. Si el
sistema necesita un dato que el formato no trae, como el correo de PEG, se pide para su uso, «para comunicación», sin
atribuirlo a una persona o figura que el formato no menciona.

## Resumen

| Clave | Mejora | Dónde ocurre | Programas | Bitácora |
| --- | --- | --- | --- | --- |
| ME-01 | Refrendo marcado sin registro anterior: el registro deja avanzar | Paso 1 y resumen del paso 5 | CC, PS, RHF, PSAHEM y PEG (ratificación). MFS no admite refrendo | P-155 |
| ME-02 | Mapa del municipio en el registro de PEG, que no lleva polígono | Sección 4 (datos del núcleo y ubicación) | Solo PEG | P-156 |
| ME-03 | Dos incisos «h)» distintos en la misma sección de PEG | Sección 5 (criterios y persona cobeneficiaria) | Solo PEG; los demás programas no repiten incisos | P-157 |
| ME-04 | Documentos en «Entregado» sin archivo | Sección 6 (documentación) | Los seis programas | P-158 |
| ME-05 | Datos de contacto que no vienen en el formato | Sección 2 (datos generales) | PEG en curso (D-156); por decidir en los otros cinco | P-159 |

## ME-01 · Refrendo sin registro anterior {#me-01}

**Qué pasa.**

- Al marcar «Es refrendo» aparece el bloque «Registro anterior» (buscar, «Ver datos», «Usar estos datos») o la
  opción del folio anterior que el sistema no tiene.
- Si no se elige ni se captura nada, el registro por pasos deja seguir con «Siguiente».
- El resumen del último paso tampoco lo señala: `faltantes()` en `estaticos/js/registro_pasos.js` solo revisa los
  campos con asterisco y los documentos, y el bloque del registro anterior no tiene ninguno.
- El servidor sí lo detiene al registrar (`continuidad.exigir_antecedente`, código `folio_predio`). El error llega
  hasta el envío final, después de capturar todo.

**Programas.** Todos los que admiten refrendo usan el mismo bloque y el mismo código: CC, PS, RHF, PSAHEM y la
ratificación de PEG. MFS no muestra la casilla.

**Propuesta.**

- Con «Es refrendo» marcado, tratar como dato obligatorio del paso 1 «registro anterior elegido o folio anterior
  capturado».
- Que el resumen del paso 5 lo liste con un enlace al bloque y que el botón no prometa acuse mientras falte.
- Al desmarcar la casilla, el aviso desaparece.
- Prueba de navegador: marcar refrendo, avanzar sin elegir y ver el faltante; elegir el registro y ver que se va.

## ME-02 · Mapa en el registro de PEG {#me-02}

**Qué pasa.**

- La sección 4 muestra siempre «Verificación visual del municipio seleccionado» con el mapa
  (`#mapa-municipio-registro` en `registrar.html`), aunque PEG no lleva polígono, visita ni superficie.
- En PEG esa sección solo trae los datos del núcleo: clave del RAN y vigencia del Comisariado.

**Programas.**

- Solo PEG (`usa_poligono: false`).
- CC, MFS, PS, RHF y PSAHEM sí usan el mapa: el municipio se coteja después con el polígono del técnico.

**Propuesta.**

- Ocultar el mapa cuando el programa no usa polígono (`usa_poligono_programa`).
- Conservar el texto que confirma la Delegación que atiende el municipio, porque ese cotejo sigue aplicando.
- Que `mapa_registro.js` no falle si el contenedor no existe.
- Prueba: el registro de PEG no pinta el mapa y los otros cinco sí.

## ME-03 · Dos incisos «h)» en PEG {#me-03}

**Qué pasa.** En la misma sección aparecen dos casillas marcadas con «h)», y son cosas distintas:

- «8.1.2 h) Víctima u ofendida en delito con perspectiva de género (5 pts)»: criterio de priorización, suma puntos.
- «Se registra persona cobeneficiaria (8.1.6 h)»: derecho de la persona Guardabosque a designar quien reciba el
  apoyo si ella no puede. No suma puntos.

**Programas.** Se revisaron las etiquetas de los seis programas buscando la misma letra con numerales distintos.
Solo PEG repite el inciso. En los demás no hay coincidencias.

**Propuesta.** No juntarlos, porque son distintos. Diferenciarlos:

- Que el inciso no encabece la casilla de la persona cobeneficiaria: «Registrar una persona cobeneficiaria», con la
  ayuda «Derecho de la persona Guardabosque (ROP 8.1.6, inciso h): recibe el apoyo si ella no puede».
- Dejar los criterios con su numeral completo («Criterio 8.1.2 h)»), dentro del grupo de puntaje.
- Separar visualmente los dos grupos de la sección: criterios con puntos y persona cobeneficiaria, con títulos
  distintos.

## ME-04 · Documentos «Entregado» sin archivo {#me-04}

**Qué pasa.**

- En la sección 6, el estatus de cada documento empieza en «Entregado» (es la primera opción de la lista) aunque no
  se haya elegido archivo. Se puede dejar así y avanzar.
- El resumen del paso 5 sí lista «… sin archivo» y el servidor rechaza el registro («falta adjuntar el archivo
  digitalizado…»).
- Pero en el renglón no hay advertencia al momento, y el estatus inicial da a entender que el documento ya se
  entregó.

**Programas.** Los seis, porque comparten la tabla de documentos (las tres variantes del renglón en `registrar.html`).

**Propuesta.**

- Que el estatus empiece vacío, «— Elija —», para que se decida explícitamente: Entregado, Faltante o No aplica.
- Al elegir «Entregado» sin archivo, una advertencia en el mismo renglón: «Adjunte el archivo o márquelo como
  Faltante».
- Al elegir el archivo, la advertencia desaparece.
- Se excepciona lo que ya obra en PROBOSQUE, que no lleva archivo.
- Revisar lo mismo en la pestaña «Requisitos» del expediente, al reponer un faltante.
- Prueba de navegador por programa: elegir «Entregado» sin archivo muestra la advertencia y el resumen la cuenta.

## ME-05 · Datos de contacto que no vienen en el formato {#me-05}

**PEG (D-156, en curso).**

- PEG no tiene formato publicado y sus reglas (8.1.1.2) no piden correo, teléfono ni RFC del ejido.
- El correo se usa para enviar el aviso de documentación faltante (R-1).
- Decisión de Joshua (14-dic): sale de los datos generales del ejido y va entre el Comisariado y la persona
  Guardabosque como **«Correo para comunicación»**, obligatorio y sin decir de quién es.
- Siguen por decidir el **teléfono** y el **RFC** del ejido. El RFC sirve para comparar núcleos (una plaza por núcleo,
  A10).

**Los otros cinco programas (por decidir).**

- El Apartado I de FO-PB-501-A y FO-PB-501-B solo pide el tipo de persona, la denominación o razón social, el cargo
  y nombre de quienes firman (persona solicitante o Comisariado y segunda persona beneficiaria) y el grupo
  prioritario. No trae RFC, teléfono ni correo.
- El FO-PB-502 sí pide teléfono fijo, teléfono celular y correo de la persona solicitante o beneficiaria. Su aviso de
  privacidad dice que ese correo recibe las notificaciones.
- Aun así, la sección 2 del registro pide además RFC, teléfono y correo (opcionales). Se repiten con el FO-PB-502.
- La revisión de campos opcionales de U25.b
  ([CAMPOS_OPCIONALES.md](revision_11_dic/CAMPOS_OPCIONALES.md)) los conservó citando el FO-PB-502. Pero el RFC no
  aparece en ese formato, y el teléfono y el correo ya se capturan ahí.

**Propuesta, por decidir con Joshua.**

- Quitar el teléfono y el correo de la sección 2 donde se llena el FO-PB-502, y usar los de ese formato para
  notificar.
- Dejar el RFC solo donde haga falta para identificar a una persona moral, un núcleo o una dependencia, y decir para
  qué se pide.
- Un dato que el sistema necesite y el formato no traiga se nombra por su uso («para comunicación»).

## Siguiente paso

Implementar ME-01 a ME-04 después de cerrar U48 y de subir D-156. Son rutas del registro de la máquina 2: reservar en
el tablero antes de empezar. ME-05 en los otros cinco programas espera la decisión de Joshua.
