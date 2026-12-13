# Revisión de campos opcionales · U25.b · RU-33

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md#u25) · [Ficha de Recepción](frente_R.md#u25) · [Tablero](../../../AGENTS.md#9-tablero)

**11 de diciembre de 2026 · W-59 · Solo planificación.** Corte revisado: `mejoras-interfaz-procesos` en `4323d72`.
Las rutas técnicas parten de `sistema/`.

**Actualización del 12-dic · W-60.** La [máquina 2](TRES_MAQUINAS.md) conserva esta ficha. U25.a está terminada. Coordinar U25.b con [U49 a U51](../REVISION_UI_Y_PROCESOS_11_DIC.md#alta). La CURP del guardabosque designado identifica a quien se registra. El folio previo se obtiene de la selección o se pide una sola vez con el año si falta el historial. En un alta nueva no corresponde pedirlo. Comprobar estas variantes antes de ocultar campos.

**Resultado · 12-dic · U25.b (D-151).** Inventario completo en la [sección 7](#7-pruebas-y-aceptación-hu-11). Dos campos eran de clase C y
se dejaron de mostrar: la entidad certificadora FSC de MFS y el Consejo de Vigilancia de PEG. Seis campos condicionales
aparecen solo cuando aplican y ahí son obligatorios. Siete campos esperan A9 porque hoy nadie los usa, pero las ROP
mencionan el tema: el folio de registro de plantación (CC) y el prestador o asesor con RFN (RHF y PSAHEM).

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
- [x] No aparece en las combinaciones donde no aplica, incluido el cambio de perfil o modalidad con HTMX.
- [x] Aparece y se exige donde aplica, si es clase A.
- [x] Si llega en un envío alterado donde no aplica, se ignora y no queda en `datos_solicitud`.
- [x] El acuse, la pestaña «Solicitud» y los PDF no muestran renglones vacíos ni etiquetas de campos retirados.
- [x] Siguen funcionando las siete guías (`revisar_formulario_registro.py`, `MODO=validar`) e `inyectar_registros.py`
      con `SIMULAR=1`. Si cambia la captura, regenerar `datos_prueba_programas/` y `herramientas/formulario_registro.json`.
- [x] Se compara el número de campos visibles por combinación de programa, modalidad y tipo de persona antes y
      después. La cifra de referencia sirve para U39.

Comprobado el 12-dic. Las siete guías registran su solicitud. `inyectar_registros.py` registra CC y PS; en la base de
demostración usada, las dos personas de PEG ya estaban registradas y el control de P-113 las rechazó, como avisa ese script.

**Inventario por campo:**

| Campo | Pantalla y condición | Fundamento | Uso | Llenado | Clase | Propuesta | Decisión |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `modalidad` | Sección 1 · programas con modalidades | Formatos A y B, III | Superficie, montos, documentos y dictamen | Guías 7/7 | A | Ya se exige cuando el programa tiene modalidades | Ya aplicaba |
| `es_refrendo` | Sección 1 · programas con seguimiento | Glosario «Refrendo»; formato A, «Folios de Refrendo» | Documentos, dictamen y programación | Guías 0/7 | B | Casilla: no marcarla es una respuesta | Se conserva |
| `con_representante_legal` | Sección 1 · excepto PEG | Formatos A IV.8 y B IV.7 | Documentos y CURP del representante | Guías 0/7 | B | Casilla: no marcarla es una respuesta | Se conserva |
| `folio_predio` | Sección 1 · solo en refrendo | Formato A, «Folios de Refrendo / Mantenimiento» | Enlace con el registro anterior (U50) | Guías 0/7 | A | Se muestra y se exige solo en refrendo | Ya aplicaba |
| `folio_externo` | Sección 1 · solo en refrendo | RU-35 (U51) | Registro anterior que el sistema no tiene | Nuevo | B | Casilla | Se conserva |
| `folio_externo_anio` | Sección 1 · con folio externo | RU-35 (U51) | Comprobación del año | Nuevo | A | Se muestra y se exige solo con folio externo | Ya aplicaba |
| `nombre_predio` | Sección 4 · siempre | Formatos A y B, II | Todo el trámite | Guías 7/7 | A | Ya es obligatorio en todos los programas | Ya aplicaba |
| `localidad` | Sección 4 · siempre | Formatos A y B, II | Solicitud y oficios | Guías 7/7 | A | Ya se exige salvo en PEG | Ya aplicaba |
| `superficie_solicitada_ha` | Sección 4 · excepto PEG | Formatos A y B, II y III | Montos y dictamen | Guías 6/6 | A | Ya se exige donde hay superficie | Ya aplicaba |
| `solicitante_nombre` | Sección 2 · siempre | Formatos A y B, I.2 | Todo el trámite | Guías 7/7 | A | Ya es obligatorio | Ya aplicaba |
| `curp` | Sección 2 · persona física | Requisito CURP (formato A, IV.2) | Cotejos, incumplidas y antecedentes | Guías 2/2 | A | Ya se muestra y se exige solo a persona física | Ya aplicaba |
| `rfc` | Sección 2 · siempre | FO-PB-502; personas morales | Cotejo con la CURP y búsqueda de antecedentes | Guías 6/7 | B | Se conserva | Se conserva |
| `telefono` | Sección 2 · siempre | FO-PB-502 | Contacto y Delegación | Guías 7/7 | B | Se conserva | Se conserva |
| `correo` | Sección 2 · siempre | FO-PB-502; aviso de faltantes (R-1) | Envío del aviso | Guías 7/7 | A | Obligatorio en PEG; en los demás se exige el del FO-PB-502 | Ya aplicaba |
| `representante` | Sección 2 · con representante o persona moral | Formatos A IV.8 y B IV.7 | Contrato y firma | Guías 1/1 | A | Ya se muestra según el perfil | Ya aplicaba |
| `beneficiaria_nombre, beneficiaria_curp` | Sección 2 · PEG | PEG 8.1.1.2 b | Persona beneficiaria, dictamen y alta única (U49) | Guías 1/1 | A | Ya se exigen en PEG | Ya aplicaba |
| `beneficiaria_telefono` | Sección 2 · PEG | PEG 8.1.1.2 b | Contacto | Guías 1/1 | B | Se conserva | Se conserva |
| `observaciones` | Sección 4 · siempre | Formatos A y B, «Observaciones» | Expediente | Guías 0/7 | B | Se conserva | Se conserva |
| `CC · tipo_certificado` | Sección 4 · si el predio está certificado | Formato A, II «Tipo» | `nucleo/reglas.py` (montos FSC) | Guías 0/1 | A | **U25.b:** solo aparece si la respuesta es «Sí», con asterisco | Aplicado en U25.b (D-151) |
| `CC · registro_plantacion_folio` | Sección 5 · plantaciones de CC | Formato A, IV.10 pide el documento, no el folio | Ninguno fuera de la pestaña «Solicitud» | Guías 0/1 | B | Se conserva hasta A9: el registro de plantación sí tiene fundamento | Aplicado con A9 (D-153) |
| `MFS · predios_adicionales` | Sección 4 · MFS | Formato B, II «Nombre del Predio o predios» | Pestaña «Solicitud» | Guías 0/1 | B | Se conserva | Se conserva |
| `MFS · prestador_selector` | Sección 5 · estudios técnicos (ETF) | Ayuda de captura | Llena los datos del prestador | Guías 1/1 | B | Se conserva | Se conserva |
| `MFS · psf_nombre` | Sección 5 · estudios técnicos (ETF) | Formato B, III a | Contrato de servicios técnicos y cotejo del RFN | Guías 1/1 | A | Ya se muestra y se exige solo en ETF | Ya aplicaba |
| `MFS · psf_rfn_libro` | Sección 5 · estudios técnicos (ETF) | Formato B, III a | Contrato de servicios técnicos y cotejo del RFN | Guías 1/1 | A | Ya se muestra y se exige solo en ETF | Ya aplicaba |
| `MFS · psf_rfn_tipo` | Sección 5 · estudios técnicos (ETF) | Formato B, III a | Contrato de servicios técnicos y cotejo del RFN | Guías 1/1 | A | Ya se muestra y se exige solo en ETF | Ya aplicaba |
| `MFS · psf_rfn_volumen` | Sección 5 · estudios técnicos (ETF) | Formato B, III a | Contrato de servicios técnicos y cotejo del RFN | Guías 1/1 | A | Ya se muestra y se exige solo en ETF | Ya aplicaba |
| `MFS · psf_rfn_numero` | Sección 5 · estudios técnicos (ETF) | Formato B, III a | Contrato de servicios técnicos y cotejo del RFN | Guías 1/1 | A | Ya se muestra y se exige solo en ETF | Ya aplicaba |
| `MFS · psf_rfn_anio` | Sección 5 · estudios técnicos (ETF) | Formato B, III a | Contrato de servicios técnicos y cotejo del RFN | Guías 1/1 | A | Ya se muestra y se exige solo en ETF | Ya aplicaba |
| `MFS · psf_domicilio` | Sección 5 · estudios técnicos (ETF) | Formato B, III a | Contrato de servicios técnicos y cotejo del RFN | Guías 1/1 | A | Ya se muestra y se exige solo en ETF | Ya aplicaba |
| `MFS · psf_telefono` | Sección 5 · estudios técnicos (ETF) | Formato B, III a | Contrato de servicios técnicos y cotejo del RFN | Guías 1/1 | A | Ya se muestra y se exige solo en ETF | Ya aplicaba |
| `MFS · psf_correo` | Sección 5 · estudios técnicos (ETF) | Formato B, III a | Contrato de servicios técnicos y cotejo del RFN | Guías 1/1 | A | Ya se muestra y se exige solo en ETF | Ya aplicaba |
| `MFS · fsc_entidad_certificadora` | Sección 5 · conceptos FSC | Ninguno: el formato B no lo pide (dato adicional del sistema) | Ninguno | Guías 0/1 | C | **U25.b:** se deja de mostrar | Aplicado en U25.b (D-151) |
| `PS · tipo_certificado` | Sección 4 · si el predio está certificado | Formato A, II «Tipo» | `nucleo/reglas.py` (montos FSC) | Guías 0/1 | A | **U25.b:** solo aparece si la respuesta es «Sí», con asterisco | Aplicado en U25.b (D-151) |
| `PS · otro_programa_donde` | Sección 4 · si recibe otro apoyo | Formato A, III c «Donde» | Pestaña «Solicitud» | Guías 0/1 | A | **U25.b:** solo aparece si la respuesta es «Sí», con asterisco | Aplicado en U25.b (D-151) |
| `PS · ps_maderable_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 1/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `PS · ps_navideno_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `PS · ps_agave_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `PS · ps_celulosico_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `PS · ps_dendroenergeticos_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `PS · ps_follaje_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `PS · ps_biocombustible_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `PS · ps_agroforestal_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `PS · ps_otros_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `PS · ps_mant_2023_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `PS · ps_mant_2024_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `PS · ps_mant_2025_ha` | Sección 5 · según el concepto | Formato A, III c | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `RHF · tipo_certificado` | Sección 4 · si el predio está certificado | Formato A, II «Tipo» | `nucleo/reglas.py` (montos FSC) | Guías 0/1 | A | **U25.b:** solo aparece si la respuesta es «Sí», con asterisco | Aplicado en U25.b (D-151) |
| `RHF · rhf_preservacion_2023_ha` | Sección 5 · según el concepto | Formato A, III b.3 | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `RHF · rhf_preservacion_2024_ha` | Sección 5 · según el concepto | Formato A, III b.3 | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `RHF · rhf_preservacion_2025_ha` | Sección 5 · según el concepto | Formato A, III b.3 | Suma la superficie total | Guías 0/1 | B | Se llenan los que apliquen; la suma debe dar el total | Se conserva |
| `RHF · prestador_selector` | Sección 5 | No está en el formato A. RHF 8.1.1.2 i: el PTRFI «podrá ser elaborado» por un prestador con RFN | Llena nombre y RFN | Guías 0/1 | B | Sin uso, pero con mención en las ROP. Se conserva hasta A9 | Aplicado con A9 (D-153) |
| `RHF · psf_nombre` | Sección 5 | No está en el formato A. RHF 8.1.1.2 i: el PTRFI «podrá ser elaborado» por un prestador con RFN | Ninguno: el contrato solo pide el RFN en MFS | Guías 0/1 | B | Sin uso, pero con mención en las ROP. Se conserva hasta A9 | Aplicado con A9 (D-153) |
| `RHF · psf_rfn` | Sección 5 | No está en el formato A. RHF 8.1.1.2 i: el PTRFI «podrá ser elaborado» por un prestador con RFN | Ninguno: el contrato solo pide el RFN en MFS | Guías 0/1 | B | Sin uso, pero con mención en las ROP. Se conserva hasta A9 | Aplicado con A9 (D-153) |
| `PSA · tipo_certificado` | Sección 4 · si el predio está certificado | Formato A, II «Tipo» | `nucleo/reglas.py` (montos FSC) | Guías 0/1 | A | **U25.b:** solo aparece si la respuesta es «Sí», con asterisco | Aplicado en U25.b (D-151) |
| `PSA · psa_anio_convenio` | Sección 5 · con fondos concurrentes | Formato A, III a.2 | Regla de refrendo de PSAHEM | Guías 0/1 | A | **U25.b:** solo aparece con fondos concurrentes, con asterisco | Aplicado en U25.b (D-151) |
| `PSA · psa_superficie_conafor_ha` | Sección 5 · con fondos concurrentes | Formato A, III a.2 | Validación del registro | Guías 0/1 | A | **U25.b:** solo aparece con fondos concurrentes, con asterisco | Aplicado en U25.b (D-151) |
| `PSA · prestador_selector` | Sección 5 | No está en el formato A. PSAHEM 7.1.2: asesor técnico externo con RFN o registro CONAFOR | Llena nombre y RFN | Guías 0/1 | B | Sin uso, pero con mención en las ROP. Se conserva hasta A9 | Aplicado con A9 (D-153) |
| `PSA · psf_nombre` | Sección 5 | No está en el formato A. PSAHEM 7.1.2: asesor técnico externo con RFN o registro CONAFOR | Ninguno: el contrato solo pide el RFN en MFS | Guías 0/1 | B | Sin uso, pero con mención en las ROP. Se conserva hasta A9 | Aplicado con A9 (D-153) |
| `PSA · psf_rfn` | Sección 5 | No está en el formato A. PSAHEM 7.1.2: asesor técnico externo con RFN o registro CONAFOR | Ninguno: el contrato solo pide el RFN en MFS | Guías 0/1 | B | Sin uso, pero con mención en las ROP. Se conserva hasta A9 | Aplicado con A9 (D-153) |
| `PSA · psa_observaciones` | Sección 5 · PSAHEM | Formato A, III a.3 «Observaciones» | Pestaña «Solicitud» | Guías 0/1 | B | Se conserva. La primera lectura lo daba por candidato a retirarse, pero lo pide el formato oficial | Se conserva |
| `PEG · consejo_vigilancia_presidente` | Sección 4 · PEG | Ninguno: las ROP de PEG no mencionan al Consejo de Vigilancia | Ninguno fuera de la pestaña «Solicitud» | Guías 0/1 | C | **U25.b:** se deja de mostrar | Aplicado en U25.b (D-151) |
| `PEG · peg_criterio_indigena` | Sección 5 · PEG | PEG 8.1.2 a) | Puntaje en `dictamen/tecnico.py` | Guías 1/1 | B | Casilla: no marcarla es una respuesta | Se conserva |
| `PEG · peg_criterio_sin_otro_apoyo` | Sección 5 · PEG | PEG 8.1.2 b) | Puntaje en `dictamen/tecnico.py` | Guías 1/1 | B | Casilla: no marcarla es una respuesta | Se conserva |
| `PEG · peg_criterio_zona_critica` | Sección 5 · PEG | PEG 8.1.2 c) | Puntaje en `dictamen/tecnico.py` | Guías 0/1 | B | Casilla: no marcarla es una respuesta | Se conserva |
| `PEG · peg_criterio_cosecha_agua` | Sección 5 · PEG | PEG 8.1.2 d) | Puntaje en `dictamen/tecnico.py` | Guías 0/1 | B | Casilla: no marcarla es una respuesta | Se conserva |
| `PEG · peg_criterio_anp` | Sección 5 · PEG | PEG 8.1.2 e) | Puntaje en `dictamen/tecnico.py` | Guías 0/1 | B | Casilla: no marcarla es una respuesta | Se conserva |
| `PEG · peg_criterio_bosque_agua` | Sección 5 · PEG | PEG 8.1.2 f) | Puntaje en `dictamen/tecnico.py` | Guías 1/1 | B | Casilla: no marcarla es una respuesta | Se conserva |
| `PEG · peg_criterio_victima_genero` | Sección 5 · PEG | PEG 8.1.2 h) | Puntaje en `dictamen/tecnico.py` | Guías 0/1 | B | Casilla: no marcarla es una respuesta | Se conserva |
| `PEG · peg_registrar_cobeneficiaria` | Sección 5 · PEG | PEG 8.1.6 h | Habilita los dos campos siguientes | Guías 0/1 | B | Casilla | Se conserva |
| `PEG · peg_cobeneficiaria_nombre` | Sección 5 · si se registra cobeneficiaria | PEG 8.1.6 h | Pestaña «Solicitud» | Guías 0/1 | A | **U25.b:** se exige al marcar la casilla; antes se podía marcar y dejarlo vacío | Aplicado en U25.b (D-151) |
| `PEG · peg_cobeneficiaria_curp` | Sección 5 · si se registra cobeneficiaria | PEG 8.1.6 h (no menciona la CURP) | Se valida si se captura | Guías 0/1 | B | Se conserva como opcional | Se conserva |
| archivo, fecha_documento, observaciones (requisito) | Pestaña «Requisitos» | HU-1.2; vigencias de las reglas | Revisión y validación | En cada trámite | A | Se exigen según el estado y el requisito | Ya aplicaba |
| levantado_por, responsable, RFN, fecha y motivo (polígono) | Pestaña «Ubicación» | HU-1.3; MFS 8.1.7 c | Constancia y contrato | En cada trámite | A | El motivo se exige solo al corregir un levantamiento verificado (U10) | Ya aplicaba |
| nueva fecha, lugar y motivo (visita y reprogramación) | Pestaña «Ubicación» y `/campo/` | Formato A, «fecha para visita técnica» | Acuse y cola de técnicos | En cada trámite | A | Se revisan con U19.b, que espera A3 | U19.b |
| `CC · calidad_juridica_otro` (todos salvo PEG) | Sección 2 · si la calidad es «Otro» | Formatos A y B, I.1 «Otro» | Validación del registro | Guías 0/6 | A | **U25.b:** solo aparece al elegir «Otro», con asterisco | Aplicado en U25.b (D-151) |

### Campos visibles antes y después

Controles que se ven al abrir el formulario (datos, opciones, documentos, cita y firma), según el tipo de persona. Es el
promedio de las modalidades del programa.

| Programa | Persona física | Persona moral | Núcleo agrario | Institución u OSC | Dependencia |
| --- | --- | --- | --- | --- | --- |
| CC | 96 → 94 | 98 → 96 | 107 → 105 | 74.7 → 72.7 | 71.7 → 69.7 |
| MFS | 89 → 87.7 | 89.5 → 88.2 | 102.1 → 100.8 | | |
| PS | 90.3 → 87.3 | 91.7 → 88.7 | 100.7 → 97.7 | | |
| RHF | 93.5 → 91.5 | 93.5 → 91.5 | 102.5 → 100.5 | | |
| PSAHEM | 94 → 90 | 96 → 92 | 105 → 101 | 78 → 74 | 76 → 72 |
| PEG | | | 79 → 78 | | |

### Resuelto con A9 (13-dic, D-153)

CC deja de pedir el folio. RHF y PSAHEM muestran los datos del prestador o asesor solo cuando participa, y ahí los exigen.
En PSAHEM basta el RFN o la inscripción en la CONAFOR. Lo que sigue es el motivo por el que esperaron la decisión.

- **RHF y PSAHEM, prestador o asesor con RFN (6 campos).** El formato A no los pide y ningún proceso los lee: el contrato
  solo coteja el RFN en MFS. RHF 8.1.1.2 i dice que el PTRFI «podrá ser elaborado» por un prestador con RFN, y PSAHEM 7.1.2
  admite asesores externos. Si PROBOSQUE no los necesita en la ventanilla, se retiran igual que los otros dos.
- **CC, folio de registro de plantación.** El formato A pide el documento (IV.10), que ya se adjunta.
- **Otros módulos.** Los 92 campos opcionales fuera de Recepción se revisan en la tarea de cada pantalla (sección 5).
