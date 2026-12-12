# Revisión de campos opcionales · U25.b · RU-33

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md#u25) · [Ficha de Recepción](frente_R.md#u25) · [Tablero](../../../AGENTS.md#9-tablero)

**11 de diciembre de 2026 · W-59 · Solo planificación.** Corte revisado: `mejoras-interfaz-procesos` en `4323d72`.
Las rutas técnicas parten de `sistema/`.

**Actualización del 12-dic · W-60.** La [máquina 2](TRES_MAQUINAS.md) conserva esta ficha. U25.a está terminada. Coordinar U25.b con [U49 a U51](../REVISION_UI_Y_PROCESOS_11_DIC.md#alta). La CURP del guardabosque designado identifica a quien se registra. El folio previo se obtiene de la selección o se pide una sola vez con el año si falta el historial. En un alta nueva no corresponde pedirlo. Comprobar estas variantes antes de ocultar campos.

## 1. La observación

En la revisión del sistema se señaló que hay datos marcados como opcionales que en realidad no se necesitan, y se
pidió que **lo que no se necesita no se muestre**. No todos los campos opcionales están en ese caso. Esta revisión
decide, campo por campo, cuáles se dejan de mostrar, cuáles se muestran solo cuando aplican y cuáles se conservan.

## 2. Qué hay hoy

| Dónde | Campos con `required=False` u `obligatorio: false` | Observación |
| --- | ---: | --- |
| Registro de ventanilla, formulario base (`recepcion/forms.py`) | 17 | Varios son **condicionales**: CURP o RFC según el tipo de persona, el folio anterior en un refrendo, el representante legal. Se validan aparte, pero la pantalla los presenta como opcionales. |
| Registro, bloque de cada programa (`datos/formularios_programas.json`) | 46 | CC 1 de 5 · MFS 11 de 12 · PS 12 de 13 · RHF 6 de 9 · PSAHEM 6 de 7 · PEG 10 de 10. |
| Marcados como «dato adicional del sistema» (sin base en el formato oficial) | 7 | MFS `fsc_entidad_certificadora`. RHF y PSAHEM: selector, nombre y RFN del prestador o asesor. |
| Otros formularios de Recepción (requisito, polígono, visita y reprogramación) | 17 | Archivo, fecha del documento, motivo de cambio, nueva fecha y lugar, responsable y RFN del levantamiento. |
| Formularios de otros módulos | 92 | Reasignación 17, aprobación 11, verificación 9, firma 8, incumplimientos 6, dictamen jurídico 6, planta 6, y menos de 5 en pagos, comprobaciones, sesiones, seguimiento, publicación, cierre, cheques y reportes. |

Primera búsqueda de uso, solo en código; falta revisar los usos genéricos que describe la sección 4:

| Campo | Programa | Uso encontrado | Lectura inicial |
| --- | --- | --- | --- |
| `fsc_entidad_certificadora` | MFS (FSC) | Ninguno fuera de la configuración. Solo se ve en la pestaña «Solicitud» si trae valor. | Candidato a dejar de mostrarse. |
| `psa_observaciones` | PSAHEM | Ninguno fuera de la configuración. | Candidato. Ya existen las observaciones de la ventanilla. |
| `registro_plantacion_folio` | CC | Ninguno fuera de la configuración. | Revisar si las ROP o el formato lo piden en plantación. |
| `prestador_selector`, `psf_nombre`, `psf_rfn` | RHF y PSAHEM | Tras U10, `recepcion/servicios.py` dejó de leer nombre y RFN para crear el polígono (M-31). `contrato/firma.py` sigue consultando `psf_rfn`. | Conservar el RFN donde corresponde. Rastrear por separado selector y nombre antes de decidir. |
| `psa_anio_convenio`, `psa_superficie_conafor_ha` | PSAHEM | Se validan, y solo aparecen con fondos concurrentes (`depende_de`). | Condicionales. Se conservan y se marcan obligatorios cuando aplican. |
| `ps_*_ha` (9 conceptos y 3 de mantenimiento) | PS | Suman la superficie total. Aparecen según la modalidad. | Opcionales con uso: se llenan los conceptos que apliquen. |
| `peg_criterio_*` | PEG | Suman puntos en `dictamen/tecnico.py`. | Opcionales con uso: no marcarlos es una respuesta válida. |
| `psf_*` de MFS | MFS con RFN | `obligatorio_si_rfn`. | Condicionales. Se muestran y se exigen solo en las modalidades con RFN. |

## 3. Cómo se clasifica cada campo

| Clase | Criterio | Qué se hace |
| --- | --- | --- |
| **A · Condicional** | Se exige en un caso concreto (tipo de persona, modalidad, refrendo, representante, fondos concurrentes, RFN). | Mostrarlo solo en ese caso y marcarlo **obligatorio** ahí, no «opcional». |
| **B · Opcional con uso** | Tiene fundamento o un uso real, y es legítimo no llenarlo (criterios de puntaje, conceptos de superficie, contacto adicional, observaciones). | Se conserva. La etiqueta dice para qué sirve y qué pasa si se deja vacío. |
| **C · Sin uso ni fundamento** | No lo piden las ROP ni el formato oficial, ningún proceso lo lee y PROBOSQUE no lo pidió. | **Dejar de mostrarlo** en la captura. |
| **D · Debería ser obligatorio** | Las ROP o un proceso lo necesitan, pero hoy es opcional. | No se oculta. Se anota para decidirlo con su numeral. |

**No todos los opcionales sobran.** Un campo **no pasa a la clase C** si cumple alguna de estas condiciones:
- Está en un formato oficial (FO-PB-501-A/B, FO-PB-502 o el formato PEG) o lo pide un numeral de las ROP.
- Lo lee algún proceso: dictamen, polígono, contrato, pagos, padrón, reportes, PDF o ZIP del expediente.
- Solo algunas personas lo tienen. En ese caso es clase B.

Esta revisión no busca hacer obligatorio lo que hoy es opcional: los casos D se deciden aparte.

## 4. Evidencia que se registra por campo

Una fila por campo en este archivo, en la tabla de la sección 7:

1. **Pantalla y condición.** Formulario, sección, programa, modalidad y tipo de persona en que aparece.
2. **Fundamento.** Numeral de las ROP con línea de `especificacion/ROP_PROBOSQUE_2026_texto.txt`, formato oficial,
   decisión de la bitácora, o «dato adicional del sistema».
3. **Uso.** Búsqueda de la clave en código y plantillas, más los usos genéricos:
   - `datos_solicitud.programa_extra` y `predio_extra` en la pestaña «Solicitud».
   - El acuse y los PDF del formato FO-PB.
   - El ZIP del expediente, el padrón, las exportaciones y `herramientas/inyectar_registros.py`.
4. **Llenado real.** Cuántas veces se llena en la demostración y en `datos_prueba_programas/`. Es un indicio, no una prueba.
5. **Clase y propuesta.** A, B, C o D, con lo que cambia en la pantalla.
6. **Decisión.** Quién la tomó (Joshua o PROBOSQUE, según A9) y su entrada en la bitácora.

## 5. Orden de trabajo

1. **Registro de ventanilla** (U25.b). Los 46 campos de los bloques por programa y los 17 del formulario base,
   empezando por los siete marcados como «dato adicional del sistema». Es lo que más se ve: 81 campos visibles.
2. **Otros formularios de Recepción**: polígono, visita y reprogramación, dentro de U25.b.
3. **Demás módulos**: el inventario se hace aquí, pero el cambio lo aplica la tarea que ya toca esa pantalla:
   - Comité: U26.
   - Firma y contrato: U27.
   - Dictamen: U35.
   - Pagos, verificación y planta: U36.
   - Portal: U22.
   Para reasignación, incumplimientos y cierre, que no tienen tarea propia, se abre la entrega U25.c si hay cambios.

## 6. Reglas del cambio

- **Ocultar, no borrar.** No se eliminan columnas ni valores ya guardados. Los expedientes anteriores siguen
  mostrando lo que tenían, en modo de consulta. Una migración solo se hace en una entrega aparte.
- **Que lo decida el servidor.** Un campo oculto no se valida ni se guarda aunque llegue en el envío. La condición
  de A vive en `formularios_programas.json` (`modalidades`, `depende_de`, `solo_modalidades_rfn`) o en `clean()`,
  no solo en el navegador.
- **Configuración antes que plantilla.** Preferir quitar el campo o condicionarlo en `formularios_programas.json`
  y no esconderlo con CSS.
- **Trazabilidad.** Cada campo que se quita o cambia de clase lleva su entrada D- en la bitácora. Si cambia una
  historia, actualizar `especificacion/modelo.json` y la propuesta (`actualizar_propuesta.py` y `CAMBIOS_HU.md`).
- **Mismo archivo que U25.a y U19.** `registrar.html` y `registro_formulario.js` se reservan por turnos.

## 7. Pruebas y aceptación (HU-1.1)

Por cada campo que cambia:
- [ ] No aparece en las combinaciones donde no aplica, incluido el cambio de perfil o modalidad con HTMX.
- [ ] Aparece y se exige donde aplica, si es clase A.
- [ ] Si llega en un envío alterado donde no aplica, se ignora y no queda en `datos_solicitud`.
- [ ] El acuse, la pestaña «Solicitud» y los PDF no muestran renglones vacíos ni etiquetas de campos retirados.
- [ ] Siguen funcionando las siete guías (`revisar_formulario_registro.py`, `MODO=validar`) e `inyectar_registros.py`
      con `SIMULAR=1`. Si cambia la captura, regenerar `datos_prueba_programas/` y `herramientas/formulario_registro.json`.
- [ ] Se compara el número de campos visibles por combinación de programa, modalidad y tipo de persona antes y
      después. La cifra de referencia sirve para U39.

**Inventario por campo.** Se llena al ejecutar U25.b:

| Campo | Pantalla y condición | Fundamento | Uso | Llenado | Clase | Propuesta | Decisión |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | |
