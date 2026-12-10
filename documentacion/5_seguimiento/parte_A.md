# Seguimiento · Parte A de la revisión del 10 de diciembre (`W-51`)

**Ventanilla, requisitos, validación, avisos y páginas públicas (`A-01` a `A-13`) · rama `mejoras-operacion`**
**Identificadores reservados:** decisiones `D-116` a `D-130`; problemas `P-76` a `P-85`.

> Archivo de trabajo exclusivo de la Parte A para evitar conflictos con la Parte B. Al cerrar (`C-02`), sus renglones
> se consolidan en `BITACORA.md` y `AVANCE.md`.

## Supuestos confirmados (Paso 0 · P0-4)

Joshua autorizó el 10-dic-2026 iniciar con el Paso 0 y ejecutar las tareas de la Parte A bajo las propuestas del plan
`TAREAS_REVISION_10_DIC.md` (`S-1`, `S-2`, `S-7`, `S-8`, `S-9`, `S-10`, `S-11`, `S-12`; `S-3` a `S-6` corresponden a
Parte B).

## Avance (Parte A)

| Tarea | Qué | Estado | Commit |
| --- | --- | --- | --- |
| P0 | Paso 0 común: dividir `_flujo_programa.py`, crear `parte_A.md`/`parte_B.md`, `herramientas/revisar_textos.py` y tablero | Hecho | `a0e0d10` |
| A-01 | Datos obligatorios y opcionales visibles en todo el registro (quitar casillas «No tiene…» y campos ajenos en núcleo agrario/PEG) | Hecho | `eb570b3` |
| A-02 | «Llenar con la CURP» explicado y para la persona correcta (`P-68`) | Hecho | `136d972` |
| A-03 | Colonia o localidad como lista desplegable por código postal (`asentamientos_edomex.json`) | Hecho | `3eb2e46` |
| A-04 | Folio del registro anterior solo si «Es refrendo» y sin duplicar en PEG (`P-74`) | Hecho | `714de47` |
| A-05 | Solo los municipios de la Delegación y buscador de otra Delegación (`P-73`) | Hecho | `dec2a29` |
| A-06 | Campos que dependen de otro (`depende_de`): se habilitan solo si aplica | Hecho | `bb6dc86` |
| A-07 | Casillas de documentos: PEG casilla 1 obligatoria con «Obra en PROBOSQUE», subnumeración, foto obligatoria y sin filas «No aplica» | Hecho | `26cf8e7` |
| A-08 | El texto de cada requisito según el tipo de persona (`textos_requisitos_persona.json`) | Hecho | `dbf7c58` |
| A-09 | Requisitos y validación: lo ya registrado/generado no se pide otra vez (`P-70`); visor de archivos con mapa base | Hecho | `4a6ebdc` |
| A-10 | Avisos de error: solo el flotante, foco en orden y sin barra de desplazamiento | Hecho | `385f062` |
| A-11 | Formatos oficiales en PDF en la ficha y en el histórico (`estaticos/formatos/2026/`) | Hecho | `1158b8a` |
| A-12 | Histórico: «Personas beneficiarias», «Solicitudes aprobadas» y superficie «No aplica» en PEG | Hecho | `ef4fa1b` |
| A-13 | Tildes y `ñ` en las pantallas de A (`test_textos_parte_a.py`) | Hecho | `f63d530` |

## Bitácora (Parte A · bloques `D-116`–`D-130` y `P-76`–`P-85`)

| ID | Responsable | Decisión o hallazgo | Estado |
| --- | --- | --- | --- |
| D-116 | Agente 2026-12-10 01:47 | Paso 0 común de `W-51`: división de `pruebas/e2e/_flujo_programa.py` en `_flujo_ventanilla.py` (dueño A) y `_flujo_operacion.py` (dueño B) sin cambiar comportamiento, creación de `parte_A.md`/`parte_B.md`, registro de renglones separados en `AGENTS.md` y creación de `herramientas/revisar_textos.py`. | Hecho |
| D-117 | Agente 2026-12-10 01:47 | `A-01` (HU-1.1, supuesto `S-8`): fuente única `campos_seccion_2` en `datos/formularios_programas.json` para visibilidad, etiqueta, asterisco `*` y validación en servidor en los 6 programas y todos los tipos de persona; leyenda `* Dato obligatorio` al inicio del registro; ocultar `curp` y `representante` en PEG y núcleos agrarios, etiquetar `Nombre del ejido o comunidad *` y marcar `correo *` en PEG; eliminar las tres casillas «No tiene…» del FO-PB-502 manteniendo salida idéntica del PDF. | Hecho |
| D-118 | Agente 2026-12-10 01:47 | `A-02` (HU-1.1, `P-68`): mapa explícito CURP → campos destino por persona en `estaticos/js/curp_sugerencias.js` (solicitante FO-PB-502, Guardabosque PEG, representante en jurídicas); Comisariado, segunda persona beneficiaria y cobeneficiaria sin botón (solo validación y aviso de iniciales); botón renombrado a «Llenar con la CURP» con ayuda contextual y respuesta visible tras pulsarlo. | Hecho |
| D-119 | Agente 2026-12-10 01:47 | `A-03` (HU-1.1, supuesto `S-1`): catálogo local `datos/asentamientos_edomex.json` con 2 380 códigos postales del Estado de México (50000–57999, Correos de México/SEPOMEX), endpoint local `/recepcion/registrar/colonias/`, lista desplegable de colonias en FO-PB-502 y Guardabosque PEG con opción «Otra (escribir)» y conservación en errores de validación (`P-47`). | Hecho |
| D-120 | Agente 2026-12-10 01:47 | `A-04` (HU-1.1, `P-74`): el campo de folio del ejercicio anterior aparece únicamente cuando «Es refrendo» está marcado, se oculta y limpia al desmarcarlo y el servidor ignora el valor si no es refrendo; se eliminó el campo duplicado `folios_refrendo_anteriores` (incluido PEG), quedando un solo campo «Folio de la solicitud del ejercicio anterior *» validado contra expedientes del programa. | Hecho |
| D-121 | Agente 2026-12-10 01:47 | `A-05` (HU-1.1, `P-73`, supuesto `S-2`): `RegistroSolicitudForm` filtra el selector `municipio` únicamente a los de la Delegación de la ventanilla (sin sufijo «— DRF …»), rechaza en servidor cualquier municipio ajeno con error junto al campo indicando la DRF correspondiente y agrega debajo el enlace «¿El predio está en otro municipio?» con buscador informativo (dirección, teléfono y horario, sin permitir registrar). | Hecho |
| D-122 | Agente 2026-12-10 01:47 | `A-06` (HU-1.1): soporte genérico de `depende_de` en `datos/formularios_programas.json`, `formularios_dinamicos.py`, `registrar.html` y `registro_formulario.js` (campos inactivos se deshabilitan, se limpian, no se envían y el servidor los ignora); casilla «Se registra persona cobeneficiaria (8.1.6 h)» en PEG y dependencias en `calidad_juridica_otro`, `tipo_certificado`, `otro_programa_donde`, `psa_anio_convenio` y `psa_superficie_conafor_ha`. | Hecho |
| D-123 | Agente 2026-12-10 01:47 | `A-07` (HU-1.1, supuestos `S-9`, `S-10`, `S-11`): `PEG-REQ-02` (propiedad) obligatoria y con «Obra en PROBOSQUE» incluso fuera de refrendo; `PEG-REQ-17` (fotografía 160×200 JPG) obligatoria; `PEG-REQ-01` anunciado explícitamente en «Documentos que genera el sistema»; subnumeración `casilla.orden` (3.1, 3.2, 5.1, 5.2, 6.1, 6.2, 7.1, 7.2, 7.3) sin filas duplicadas; eliminación de filas grises «No aplica a este perfil» y de la opción «No aplica» en documentos opcionales. | Hecho |
| D-124 | Agente 2026-12-10 01:47 | `A-08` (HU-1.1, HU-8.1): creación de `datos/textos_requisitos_persona.json` con textos por tipo de persona (con numeral y línea de las ROP, sin tocar `reglas/*.json`) conectados al registro, pestaña «Requisitos», pantalla «Validar», ficha pública (`ficha_filtro.js`) y PDF informativo de la Solicitud Única; eliminación de definición duplicada de `solicitud_unica_informativa_pdf` en `convocatorias/views.py`. | Hecho |
| D-125 | Agente 2026-12-10 01:47 | `A-09` (HU-1.2, HU-1.4, `P-70`): `revisar_requisito` exime de archivo digitalizado las claves generadas por el sistema y sin archivo (`PEG-REQ-01`, etc.); nueva vista `solicitud_generada_pdf`; en «Requisitos» y «Validar» los documentos generados aparecen como «Generado por el sistema · Ver» sin botón «Revisar» ni campo de archivo, se ocultan los «No aplica» y los entregados no vuelven a pedir archivo; el visor modal (`visor_archivos.js`) abre documentos en Requisitos/Validar/Documentos, añade mapa base Leaflet desde `MAPA_TESELAS_URL` y ofrece «Descargar» para tipos no previsualizables. | Hecho |
| D-126 | Agente 2026-12-10 01:47 | `A-10` (transversal): eliminación del recuadro rojo superior del registro (`#errores-registro-contenedor` y `mostrarAlertaSuperior`); ordenamiento de errores en `mensajes.js` según posición real en el DOM de arriba abajo, resaltado del campo enfocado y botón «Siguiente error»; contención `overflow-x: hidden` y `.mensajes-cerrando` en `#mensajes` para evitar la barra de desplazamiento transitoria al cerrar el aviso. | Hecho |
| D-127 | Agente 2026-12-10 01:47 | `A-11` (HU-8.1, HU-8.2, supuesto `S-7`): conversión fiel sin modificaciones de los 4 formatos oficiales DOCX 2026 (`FO-PB-501-A.pdf` 2 pág., `FO-PB-501-B.pdf` 2 pág., `FO-PB-502.pdf` 3 pág., `Solicitud_PEG.pdf` 4 pág.) en `sistema/estaticos/formatos/2026/`; `convocatorias_2026.json` usa `ruta_local` y `formato: "PDF"` sin ningún enlace `.docx`; resolución estática en `DocumentoConvocatoria.enlace` sin migraciones; PDF informativo de T-04 intacto en sección 4. | Hecho |
| D-128 | Agente 2026-12-10 01:47 | `A-12` (HU-8.2, supuesto `S-12`): en `/historico/` se renombraron las columnas a «Personas beneficiarias» (un solo número) y «Solicitudes aprobadas» (barra `beneficiarias / solicitantes` con texto `«45 de 68 (66 %)»`), se agregaron íconos de ayuda `?` con explicación en los 7 encabezados y se muestra «No aplica» en superficie para programas con `usa_superficie: false` (PEG). | Hecho |
| D-129 | Agente 2026-12-10 01:47 | `A-13` (transversal): auditoría con `herramientas/revisar_textos.py --parte A` y revisión de atributos visibles (`placeholder`, `title`, `aria-label`), JS y JSON de Parte A sobre 21 pantallas sin hallazgos; se creó `sistema/pruebas/test_textos_parte_a.py` (ejecutable tanto con `herramientas/revisar_textos.py` como dentro del contenedor estándar de pruebas) y se mantuvo compatibilidad de `revisar_requisito` con `nucleo/demo.py:completar_requisitos` en PEG. | Hecho |
| P-76 | Agente 2026-12-10 01:47 | En `estaticos/js/archivos.js`, si un archivo entraba al `<input type="file">` justo antes de `htmx.onLoad(mejorar)`, `actualizar()` mostraba el archivo sin ejecutar `validar()`. Se añadió la llamada a `validar()` al inicializar campos que ya traen archivos y se sincronizó la espera en `e2e/test_recorridos.py`. Verificación final de Parte A en verde: 911/911 rápidas (910 en paralelo + `test_nucleo_volumen.py` en serie), 64/64 E2E (62 en paralelo + 4/4 `test_hu_1_1*` en serie; **975/975**) y migraciones limpias. | Hecho |

## Notas para el Cierre (`C-01` a `C-05`)

- **A-05 (`C-03`):** el Tramo 2 de las guías de llenado («Registro en una Delegación que no corresponde») cambia por el uso del buscador «¿El predio está en otro municipio?», ya que el selector solo muestra los municipios de la propia Delegación (`e2e/_flujo_ventanilla.py` ya quedó actualizado).
- **A-07 (`C-03`/`C-04`):** volver a extraer `herramientas/formulario_registro.json` (`MODO=extraer` de `revisar_formulario_registro.py`) y explicar `PEG-REQ-01` en la guía de PEG.
- **A-07 / Parte B (`nucleo/demo.py`):** cuando Parte B toque `nucleo/demo.py`, `completar_requisitos` puede consultar `formularios_dinamicos.es_requisito_obligatorio_en_registro` antes de marcar condicionales como `NO_APLICA` para alinear el cargador de demo con `PEG-REQ-02` y `PEG-REQ-17`.
