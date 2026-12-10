# Parte B · Visita de campo, dictámenes, Comité y asignación (W-51)

Archivo temporal de seguimiento de la **Parte B** (`TAREAS_REVISION_10_DIC.md`). Se consolida en `BITACORA.md` y
`AVANCE.md` durante el Cierre (`C-02`).

- **Identificadores reservados:** `D-131` a `D-146` y `P-86` a `P-95`.

## Supuestos confirmados (Paso 0 · P0-4)

| # | Supuesto | Decisión |
| --- | --- | --- |
| S-3 | Sesión inmediata solo con demostración activa, marcada en sesión/acta/PDF, nunca en producción | Adoptado según plan W-51 |
| S-4 | Cola de asignación por cercanía de centroides (`municipio_base`), disponibilidad y tope; verificadores, Dirección y Jurídica | Adoptado según plan W-51 |
| S-5 | Criterios confirmados en campo en `aplicabilidad_criterios.json`; «No» o falta de confirmación = «No cumple» automático | Adoptado según plan W-51 |
| S-6 | Criterios automáticos de BD (`cumplio_anteriores`, `sin_otro_apoyo`, `refrendo_concluyo`, `grupo_prioritario`); sin capas ANP/zonas urbanas | Adoptado según plan W-51 |

## Avance (Parte B)

| Tarea | Qué | Estado | Commit |
| --- | --- | --- | --- |
| B-01 | El técnico usa el polígono que entrega la persona | Hecho | ver git (HU-8.6) |
| B-02 | Corrección del polígono desde `/campo/` con su motivo | Hecho | ver git (HU-8.6) |
| B-03 | «Ubicación» sin captura manual del polígono ni del resultado de la visita | Hecho | ver git (HU-1.3) |
| B-04 | Mapa y archivos en el perfil del técnico; mapa base dentro de la política de uso | Hecho | ver git (HU-1.3) |
| B-05 | Cola de asignación para técnicos y demás actores | Hecho | ver git (HU-8.5) |
| B-06 | Criterios que se confirman en la visita y redacción sin ambigüedad | Hecho | ver git (HU-2.1) |
| B-07 | Criterios que se resuelven solos con la base de datos | Hecho | ver git (HU-2.1) |
| B-08 | Dictamen técnico: sin hectáreas si no hay superficie; sin filas «No aplica» | Hecho | ver git (HU-2.1) |
| B-09 | Dictamen jurídico: propiedad dentro de la tabla, por programa, con datos ya registrados | Hecho | ver git (HU-2.2) |
| B-10 | Comité: campos explicados, asistentes en lista, votación predefinida y sesión inmediata | Pendiente | — |
| B-11 | Botón «Expediente» con el estilo de PROBOSQUE | Pendiente | — |
| B-12 | Tildes, ñ y avisos en las pantallas de B | Pendiente | — |

## Bitácora (Parte B)

| Id | Fecha | Tipo | Decisión o problema | Estado |
| --- | --- | --- | --- | --- |
| D-131 | 2026-12-10 | Diseño | B-01: en `/campo/` el levantamiento parte del terreno declarado («Usar el terreno declarado como base»), de un archivo importado (GeoJSON, KML, SHP `.zip` o CSV de puntos en grados decimales o UTM 14N, con las validaciones de `geometria.leer_archivo`) o de coordenadas escritas a mano. Nada se guarda hasta cerrar la visita. Los errores van junto al mapa y nombran el vértice (lados que se cruzan, vértices repetidos o fuera del municipio); los vértices capturados se conservan. Las capas del mapa salen de `campo/visita/<pk>/poligonos.json`, validado con la visita del técnico | Hecho |
| D-132 | 2026-12-10 | Diseño | B-02: si el expediente ya tiene polígono vigente, la visita pide «Motivo de la corrección» con opciones fijas (`MotivoCorreccion`: error de levantamiento, cambio de lindero, petición de la Dirección, otro con detalle). Se guarda en `VisitaCampo.motivo_correccion_tipo`/`motivo_correccion` (precargado si la corrección se pidió), pasa como `motivo_cambio` a `registrar_resultado_visita` sin cambiar el servicio y sale en la constancia («Corrección del polígono»). La constancia queda ligada en `VisitaCampo.constancia` | Hecho |
| D-133 | 2026-12-10 | Diseño | B-03: «Ubicación» queda de consulta y asignación. Se quitan el registro del resultado de la visita y el registro o dibujo del polígono; el mapa no se edita. Muestra técnico y estado, constancia y archivos de la visita (con el visor), las visitas del expediente y, con polígono vigente, «Pedir corrección del polígono» con motivo fijo, que asigna una visita nueva con el motivo precargado (`nucleo:programar_visita`, `campo.programar_visita`; en una corrección no se exige de nuevo el terreno declarado). Los permisos salen de `nucleo/templatetags/operacion_tags.py` sin tocar `recepcion/views.py` | Hecho |
| D-134 | 2026-12-10 | Diseño | B-04: la visita cerrada en `/campo/` muestra el mapa de solo lectura con el polígono levantado y el terreno declarado, la tabla de coordenadas, las fotos, la constancia y los archivos GeoJSON y KML con el visor (el SHP `.zip` se descarga). Las visitas reasignadas salen en «Visitas reasignadas a otra persona» sin enlace. Los mapas de `/campo/` y de «Ubicación» avisan «Mapa base no disponible» si el servidor de teselas falla o no está configurado; `.env.ejemplo` explica la política de uso de OpenStreetMap | Hecho |
| D-135 | 2026-12-10 | Diseño | B-05 (S-4): la Delegación puede «Publicar en la cola de técnicos» en lugar de elegir técnico (`VisitaCampo.tecnico` nulo, `en_cola`, `tomada_en`); fecha y lugar son propuesta que el técnico confirma o ajusta al tomarla. `/campo/` muestra «Visitas disponibles» de su Delegación y programas, ordenadas por distancia entre centroides (UTM 14N) de su `Tecnico.municipio_base` y del municipio del predio y luego por fecha; «Tomar visita» con `select_for_update` («Ya la tomó otra persona»), «Devolver a la cola», «Disponible / No disponible» y tope de visitas abiertas (`Tecnico.tope_visitas` o `tope_visitas_tecnico` de `asignacion.json`). Cada toma y liberación queda en `Evento` e historial; la titular ve la disponibilidad en su bandeja; `tecnicos.json` trae el municipio base | Hecho |
| D-136 | 2026-12-10 | Diseño | B-05: con «cola» en la etapa `verificacion`, `/verificacion/` lista las verificaciones sin asignar de la Delegación (por distancia si el verificador tiene perfil técnico, si no por fecha) y «Tomar verificación» con bloqueo. Dirección y Jurídica ya toman de su bandeja ordenada por plazo; `tomar_de_cola` ahora bloquea el expediente para que solo una persona lo gane | Hecho |
| D-137 | 2026-12-10 | Diseño | B-06: `aplicabilidad_criterios.json` marca con `confirmar_en_campo`, `pregunta` y `dato` los criterios que solo se saben en campo (CC 8.1.1.1 tabla partido con `partir` en `elegibilidad-2a/2b/2c`: cobertura y origen, densidad mínima por zona y edad de 4 años o más; CC fr. I y III en reforestación; PSA cobertura arbolada y vegetación original; RHF cobertura o sobrevivencia; PS terreno a reconvertir). `/campo/` agrega «3. Confirmaciones de campo» (Sí / No / No se pudo verificar, con densidad %, edad y tipo de cobertura en `VisitaCampo`, migración `recepcion 0010`) que salen en la constancia. En el dictamen: «Sí» → Cumple con la fecha y el técnico de la visita; «No», «No se pudo verificar» o sin respuesta → No cumple y no puede ser factible (cambiarlo exige otra visita). El texto de las Reglas queda en el desplegable «Texto de las Reglas (numeral)»; «No aplica» pasa a «No aplica a esta solicitud» con ayuda. PEG no tiene visita: sus criterios siguen en el dictamen | Hecho |
| D-138 | 2026-12-10 | Diseño | B-07 (S-6): tipos automáticos con evidencia escrita: `cumplio_anteriores` (misma CURP, RFC o predio en años anteriores: Cumple si todos concluyeron, No cumple con incumplimiento o apoyo sin concluir, «Sin antecedentes» si no hay), `sin_otro_apoyo` (otro programa del mismo año aprobado o en ejecución), `refrendo_concluyo` (expediente anterior del mismo programa; si no está en el sistema queda a mano con nota) y `grupo_prioritario` (grupos del registro o `campo_registro`, como PEG a). Las preferencias que dependen de capas que el sistema no tiene (ANP, zonas urbanas, cuencas, Bosque de Agua) llevan `sin_capa` y la nota «Sin capa geográfica en el sistema» | Hecho |
| D-139 | 2026-12-10 | Diseño | B-08: «Superficie factible (ha)» solo se muestra y se guarda si el programa usa superficie y el expediente tiene polígono (`tecnico.pide_superficie`); en PEG no aparece ni en la pantalla, ni en el resumen, ni en el PDF, y el servidor la ignora. El desplegable «Consulta» de criterios informativos se conserva porque ya está filtrado por perfil | Hecho |
| D-140 | 2026-12-10 | Diseño | B-09 (P-71): la revisión de la propiedad va dentro del renglón del primer requisito de propiedad del programa en la tabla de documentos legales (si ninguno aplica, en el de su requisito, como PEG-REQ-02 «cumplido si obra en archivos de PROBOSQUE»). Solo pide tipo de documento (filtrado por tipo de persona y precargado del requisito entregado), «¿Está a nombre del titular?», superficie que ampara (con aviso; no en PEG), vigencia y fecha solo en constancia, usufructo o arrendamiento, y la casilla de conflicto junto a la declaratoria de no litigio. Se quitan número y «A nombre de» (el titular sale del expediente). `datos/dictamen.json` → `propiedad.programas` con fundamento (numeral y línea), requisitos, no litigio, superficie y precarga de los seis programas; el PDF cita el fundamento del programa. Los documentos «No aplica» salen de la tabla | Hecho |
| P-86 | 2026-12-10 | Problema | Causa del 404 del técnico (P-72): (1) al reasignarse la visita, el técnico anterior deja de ver el expediente (`expedientes_visibles` filtra por el técnico actual), así que `recepcion:poligonos_geojson` le respondía 404 y `/campo/visita/<pk>/` 403; (2) el servidor público de teselas puede rechazar peticiones (política de uso). Se resolvió con `campo/visita/<pk>/poligonos.json` validado por la visita, la lista de reasignadas sin enlace y el aviso de mapa base | Hecho |
| P-87 | 2026-12-10 | Problema | En `datos_prueba_programas/*/02_visita_tecnica/puntos_visita_tecnica_*.csv` la columna `referencia_utm_14n` está desfasada unos 2.46 km en el norte (por ejemplo, V1 de Amecameca dice N 2116574.5 y GDAL da N 2114115.3). Las columnas en grados decimales están bien y son las que se importan. Corregir en el generador durante `C-05` | Propuesto (Cierre C-05) |

## Notas para el Cierre

- `B-03`: las vistas y rutas `resultado_visita` y `poligono` de `recepcion/views.py` y `recepcion/urls.py` (dueño A) dejan de usarse desde `pestanas/ubicacion.html` y se retiran en `C-01`.
- `B-01`: el CSV de puntos se importa por sus columnas `latitud_wgs84`/`longitud_wgs84`; la guía de llenado debe decir «Importar archivo» en el tramo de la visita (`C-03`). Corregir la referencia UTM del generador (`P-87`, `C-05`).
- `B-03`: `pruebas/e2e/test_recorridos.py::test_hu_1_4_*` (Parte A) falló una vez en «Notificado a la persona solicitante» al correr todo el archivo y pasó al repetir; queda para revisar si se repite.
- Pendiente para la batería final: en la corrida de rápidas en paralelo tras B-05 fallaron, de forma distinta entre corridas, pruebas de HU-2.4, HU-3.2, HU-3.3, HU-6.1 y volumen; al repetirlas en serie quedó solo `test_hu_2_4_reasignacion_sigue_el_orden_de_la_lista_de_espera`. Revisar si dependen de un orden no determinista o de cambios de B.
- Documentos compartidos (manual, guía de inicio, `sistema/README.md`, `especificacion/modelo.json`, propuesta, `CAMBIOS_HU.md`, guías de llenado y generador) quedan pendientes para `C-02`–`C-05`.
