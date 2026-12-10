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
| B-01 | El técnico usa el polígono que entrega la persona | Pendiente | — |
| B-02 | Corrección del polígono desde `/campo/` con su motivo | Pendiente | — |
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

## Notas para el Cierre

- `B-03`: las vistas y rutas `resultado_visita` y `poligono` de `recepcion/views.py` y `recepcion/urls.py` (dueño A) dejan de usarse desde `pestanas/ubicacion.html` y se retiran en `C-01`.
- Documentos compartidos (manual, guía de inicio, `sistema/README.md`, `especificacion/modelo.json`, propuesta, `CAMBIOS_HU.md`, guías de llenado y generador) quedan pendientes para `C-02`–`C-05`.
