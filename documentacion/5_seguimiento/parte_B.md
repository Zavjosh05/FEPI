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
| B-03 | «Ubicación» sin captura manual del polígono ni del resultado de la visita | Pendiente | — |
| B-04 | Mapa y archivos en el perfil del técnico; mapa base dentro de la política de uso | Pendiente | — |
| B-05 | Cola de asignación para técnicos y demás actores | Pendiente | — |
| B-06 | Criterios que se confirman en la visita y redacción sin ambigüedad | Pendiente | — |
| B-07 | Criterios que se resuelven solos con la base de datos | Pendiente | — |
| B-08 | Dictamen técnico: sin hectáreas si no hay superficie; sin filas «No aplica» | Pendiente | — |
| B-09 | Dictamen jurídico: propiedad dentro de la tabla, por programa, con datos ya registrados | Pendiente | — |
| B-10 | Comité: campos explicados, asistentes en lista, votación predefinida y sesión inmediata | Pendiente | — |
| B-11 | Botón «Expediente» con el estilo de PROBOSQUE | Pendiente | — |
| B-12 | Tildes, ñ y avisos en las pantallas de B | Pendiente | — |

## Bitácora (Parte B)

| Id | Fecha | Tipo | Decisión o problema | Estado |
| --- | --- | --- | --- | --- |
| D-131 | 2026-12-10 | Diseño | B-01: en `/campo/` el levantamiento parte del terreno declarado («Usar el terreno declarado como base»), de un archivo importado (GeoJSON, KML, SHP `.zip` o CSV de puntos en grados decimales o UTM 14N, con las validaciones de `geometria.leer_archivo`) o de coordenadas escritas a mano. Nada se guarda hasta cerrar la visita. Los errores van junto al mapa y nombran el vértice (lados que se cruzan, vértices repetidos o fuera del municipio); los vértices capturados se conservan. Las capas del mapa salen de `campo/visita/<pk>/poligonos.json`, validado con la visita del técnico | Hecho |
| D-132 | 2026-12-10 | Diseño | B-02: si el expediente ya tiene polígono vigente, la visita pide «Motivo de la corrección» con opciones fijas (`MotivoCorreccion`: error de levantamiento, cambio de lindero, petición de la Dirección, otro con detalle). Se guarda en `VisitaCampo.motivo_correccion_tipo`/`motivo_correccion` (precargado si la corrección se pidió), pasa como `motivo_cambio` a `registrar_resultado_visita` sin cambiar el servicio y sale en la constancia («Corrección del polígono»). La constancia queda ligada en `VisitaCampo.constancia` | Hecho |
| P-87 | 2026-12-10 | Problema | En `datos_prueba_programas/*/02_visita_tecnica/puntos_visita_tecnica_*.csv` la columna `referencia_utm_14n` está desfasada unos 2.46 km en el norte (por ejemplo, V1 de Amecameca dice N 2116574.5 y GDAL da N 2114115.3). Las columnas en grados decimales están bien y son las que se importan. Corregir en el generador durante `C-05` | Propuesto (Cierre C-05) |

## Notas para el Cierre

- `B-03`: las vistas y rutas `resultado_visita` y `poligono` de `recepcion/views.py` y `recepcion/urls.py` (dueño A) dejan de usarse desde `pestanas/ubicacion.html` y se retiran en `C-01`.
- `B-01`: el CSV de puntos se importa por sus columnas `latitud_wgs84`/`longitud_wgs84`; la guía de llenado debe decir «Importar archivo» en el tramo de la visita (`C-03`). Corregir la referencia UTM del generador (`P-87`, `C-05`).
- Documentos compartidos (manual, guía de inicio, `sistema/README.md`, `especificacion/modelo.json`, propuesta, `CAMBIOS_HU.md`, guías de llenado y generador) quedan pendientes para `C-02`–`C-05`.
