# Plan de trabajo en paralelo (4 agentes)
**Archivos por programa · PEG 12 reportes/acuses/pagos · Vigencia de fechas · Scripts, `.bat` y guías**

> **Estado:** Solo planeación (sin cambios en código ni en Git). Elaborado sobre el corte `ecd5059` de `mejoras-interfaz-procesos`, tras auditar el código actual de `sistema/`, `herramientas/`, `datos_prueba_programas/` y el Tablero de `AGENTS.md` (sin conflictos activos con otros agentes).

---

## 0. Tres decisiones rápidas para confirmar antes de arrancar

Antes de que los 4 agentes escriban código, conviene confirmar estos tres puntos (se incluye una recomendación por omisión en cada uno):

| # | Punto a confirmar | Recomendación incluida en este plan |
| --- | --- | --- |
| **D1** | **PEG: 12 pagos mensuales vs «hasta en 4 ministraciones» (`PEG.json` 7.1.1 / 7.2.1).** Hoy el sistema divide los `$25,550.00` en 4 pagos de 25 % (`$6,387.50`). | Cambiar el supuesto configurable en `sistema/reglas/PEG.json`, `sistema/datos/sistema.json` y `sistema/datos/ejecucion.json` a **12 pagos mensuales (1 por reporte)** sumando `$25,550.00` exactos (11 pagos de `$2,129.17` + último de `$2,129.13`), documentándolo como supuesto operativo en bitácora (regla 6 de `AGENTS.md`). |
| **D2** | **Doble acuse y verificación de pago en PEG.** Existen dos acuses distintos por mes: (a) **acuse de recibido del reporte** (emitido al subir cada reporte, 12 en total) y (b) **verificación de envío y recepción del pago** (envío registrado por Finanzas + recepción confirmada con acuse de depósito por el Guardabosques en el portal o por Delegación en ventanilla, 12 en total). | Mostrar ambos en una **tabla unificada de 12 meses** en el portal y en el expediente: `Mes · Reporte · Acuse de reporte · Evaluación/CASPEG · Pago enviado (Finanzas) · Recepción verificada (Guardabosque/Delegación + acuse depósito)`. |
| **D3** | **Fechas vigentes en pruebas sin alterar las reglas oficiales.** El 20-dic-2026 cierran convocatorias (`convocatorias_2026.json`) y el 31-dic-2026 vencen `Ejercicio.fecha_fin`, `LIMITE_DE_PRUEBA` y `CORTE_MAXIMO`. Además, firmar PEG en diciembre deja hoy solo 1 mes (`2026-12`). | Mantener intactas las fechas oficiales en `reglas/*.json` para producción (`CARGAR_DEMO=0`), y centralizar un **modo de vigencia para pruebas** (`CARGAR_DEMO=1` / `PILOTO_SIN_FECHAS=1` + `escenario_prueba plazos`) que mantenga abiertas convocatorias, ejercicios, los 12 meses de PEG y todos los plazos de etapa sin bloquear pruebas en diciembre 2026 ni en 2027. |

---

## 1. Arquitectura de ejecución en paralelo (cero traslapes de archivos)

```mermaid
flowchart LR
  C["Contrato compartido (Paso 0 · 5 min)"] --> A1["Agente 1: Archivos y secciones por programa"]
  C --> A2["Agente 2: PEG 12 reportes, acuses y pagos (Backend + Migración)"]
  C --> A3["Agente 3: Portal Guardabosques + Vigencia de fechas global"]
  C --> A4a["Agente 4 (Fase 1): Preparación guías, casos y 12 acuses PDF"]
  A1 --> A4b["Agente 4 (Fase 2 · Cierre): escenario.py, .bat, regeneración de guías PDF y verificación"]
  A2 --> A4b
  A3 --> A4b
  A4a --> A4b
```

- **Máximo paralelismo:** los 4 agentes arrancan **al mismo tiempo** sobre archivos completamente disjuntos (cero colisiones de edición).
- **Un solo agente con migración:** únicamente el **Agente 2** genera migración Django (en `pagos/migrations/`), evitando conflictos de numeración de migraciones.
- **Fase 2 (cierre):** cuando Agentes 1, 2 y 3 terminen sus commits locales, el **Agente 4** actualiza `escenario.py`, `scripts_prueba/*.bat`, regenera los PDFs de las 6 guías de llenado + `GUIA_DE_LOS_SCRIPTS.pdf`, valida los 6 programas con `revisar_formulario_registro.py`, corre la batería completa y cierra `BITACORA.md`, `AVANCE.md` y `AGENTS.md`.

---

## 2. Contrato compartido (acordado antes de iniciar)

Para que **Agente 2**, **Agente 3** y **Agente 4** trabajen en paralelo desde el minuto 1 sin bloquearse, se fija esta interfaz en `sistema/pagos/`:

### Campos nuevos en `pagos.models.Pago` (creados por Agente 2)
- `periodo`: `CharField(max_length=7, blank=True, db_index=True)` — ej. `"2026-01"` … `"2026-12"` para PEG (vacío en los otros 5 programas).
- `reporte`: `ForeignKey("ejecucion.Comprobacion", null=True, blank=True, on_delete=SET_NULL, related_name="pagos_respaldados")` — liga 1-a-1 el pago con el reporte mensual.
- `recepcion_confirmada_en`: `DateTimeField(null=True, blank=True)` y `recepcion_confirmada_por`: `ForeignKey(Usuario, null=True, blank=True, related_name="+")`.
- `acuse_recepcion`: `ForeignKey("ejecucion.Comprobacion", null=True, blank=True, on_delete=SET_NULL, related_name="pagos_confirmados")` — liga 1-a-1 el `Comprobacion(tipo="acuse_deposito")` con el pago concreto.
- `recepcion_verificada_en`: `DateTimeField(null=True, blank=True)` y `recepcion_verificada_por`: `ForeignKey(Usuario, null=True, blank=True, related_name="+")`.
- `recepcion_estado`: propiedad/estado calculado (`"pendiente_envio"`, `"enviado"`, `"recibido_por_verificar"`, `"verificado"`, `"observado"`).

### Servicios nuevos en `sistema/pagos/pagos.py` (creados por Agente 2, consumidos por Agente 3 y Agente 4)
1. `confirmar_recepcion_pago(usuario, pago, archivo=None, fecha_recepcion=None, observaciones="", medio="portal")`: registra que el Guardabosques (portal) o la Delegación (ventanilla) recibió el depósito y crea/liga `Comprobacion(tipo="acuse_deposito")` con su `Acuse`.
2. `verificar_recepcion_pago(usuario, pago, resultado="revisado", observaciones="")`: Delegación o Finanzas verifica el acuse de recibo del pago (`10.1 fr. XV`) y lo marca como verificado (o devuelto/observado si falta firma).
3. `resumen_mensual_peg(expediente) -> list[dict]`: devuelve los 12 meses con `{numero, periodo, etiqueta, reporte, acuse_reporte, revision_reporte, evaluacion, validado_caspeg, solicitud_pago, pago, enviado, recepcion_estado, acuse_recepcion, puede_subir_reporte, puede_confirmar_recepcion}`.

---

## 3. Asignación detallada por agente

### Agente 1 · Archivos, carpetas, formatos y secciones filtrados por programa
**Objetivo:** que en el expediente, el expediente digital/ZIP, las pestañas, los PDFs y las convocatorias **solo** aparezcan los archivos, carpetas, formatos estándar y bloques que corresponden al programa del expediente, eliminando todo ruido de otros programas.

#### Alcance de cambios (hallazgos exactos de la auditoría)
1. **Expediente digital, ZIP e Índice PDF** (`nucleo/expediente_digital.py`, `nucleo/views.py`, `expediente_digital.html`, `indice_expediente_pdf.html`):
   - Crear `etapas_para_programa(expediente)`: omitir `02_Visita_tecnica` en PEG (`not usa_poligono`), quitar «y Vale de Planta» de `06_Pagos_y_Planta` en programas sin vales (CC, MFS, PSA, PEG y RHF mod. 1) y adaptar el título de `07_Ejecucion_y_Verificacion` (reportes en PEG, entregable en MFS, verificación en CC/PS/RHF/PSA).
   - Agregar `"programas"` a cada entrada de `FORMATOS_ESTANDAR`: `FO-PB-520-B` solo `["CC"]`, `FO-PB-509-A` solo `["CC", "PSA"]`, `reporte` solo `["PEG"]`, `minuta` solo `["CC", "MFS", "PS", "RHF", "PSA"]`, constancias en todos; filtrar en la tarjeta de `expediente_digital.html` y devolver `404` en `formato_estandar_pdf` si el formato no aplica al programa.
   - **Incluir `expediente.comprobaciones` en `arbol_expediente()` y `exportar_expediente_zip()`** (tanto interno como `para_portal=True`) para que los 12 reportes mensuales y los acuses de depósito de PEG (y avisos/bitácoras de otros programas) aparezcan en su carpeta del expediente digital y en el ZIP descargable.
2. **Recepción y pestaña Solicitud / Documentos** (`recepcion/views.py`, `recepcion/templates/recepcion/**`):
   - En `fo_pb_502_pdf`, responder `404` si el programa no usa `FO-PB-502` (PEG).
   - En `pestanas/solicitud.html`, ocultar `Refrendo` en MFS (`not permite_refrendo`), ocultar `Con representante legal` en PEG (`not permite_representante_legal`) y mostrar etiqueta «Núcleo agrario» en lugar de «Predio» cuando `not usa_superficie` (PEG).
   - Quitar citas fijas de `CC 10.1 fr. III / IV / VI` en `_panel_envio.html` y plantillas de `dictamen/` cuando el expediente pertenece a otro programa.
3. **Pestañas Contrato, Seguimiento y Verificador** (`contrato/`, `seguimiento/`, `nucleo/`):
   - En `contrato/templates/contrato/planta/_pestana.html`: ocultar por completo la sección «Entrega de planta» en CC, MFS, PSA y PEG (programas sin Vale de Planta).
   - En `contrato/vistas/comun.py`: omitir `recoger_planta` para `RHF` modalidad `rfi_modalidad_uno`.
   - En `nucleo/templates/nucleo/_modulo_por_construir.html`: ocultar la tabla «Plazos de esta etapa» cuando `vencimientos` está vacío (evita «Sin plazos configurados» en 5 de los 6 programas en Pagos).
   - En `nucleo/templates/nucleo/verificacion_detalle.html`: ocultar «Sobrevivencia mínima: No aplica» cuando no aplica.
   - En `seguimiento/templates/seguimiento/reasignacion/{_pestana.html,_portal.html}`: ocultar los 4 campos de «Segunda persona beneficiaria» en PEG (donde no existe sustitución), y condicionar `fecha_hecho` / `firmas` a la configuración del programa.
   - En `seguimiento/templates/seguimiento/incumplimientos/_pestana.html`: no renderizar el encabezado vacío cuando no hay registros ni acciones.
   - En `seguimiento/templates/seguimiento/cierre/{detalle.html,_pestana.html}`: ocultar «Aprobado ajustado a lo verificado» cuando `not pago_proporcional` (MFS, PSA, PEG).
4. **Ficha pública de Convocatorias** (`convocatorias/views.py`, `ficha.html`):
   - En PEG, limitar perfiles a `nucleo_agrario` y ocultar el bloque «Tengo representante legal».
   - Ocultar en `ficha.html` las casillas de formato exclusivas de otros programas (`activa=False` por programa) para igualar lo que ya hace el PDF informativo, y permitir en MFS ver/filtrar modalidades FSC/Cadena/Mantenimiento.

#### Archivos exclusivos del Agente 1
- `sistema/nucleo/expediente_digital.py`
- `sistema/nucleo/views.py` *(solo `expediente_digital_vista` y `formato_estandar_pdf`)*
- `sistema/nucleo/templates/nucleo/{expediente_digital.html,_modulo_por_construir.html,verificacion_detalle.html}`
- `sistema/plantillas/documentos/indice_expediente_pdf.html`
- `sistema/recepcion/{views.py,templates/recepcion/**}`
- `sistema/dictamen/templates/dictamen/{juridico/_resumen.html,juridico/dictaminar.html,tecnico/listado.html}`
- `sistema/contrato/{vistas/comun.py,templates/contrato/planta/_pestana.html}`
- `sistema/seguimiento/templates/seguimiento/{reasignacion/_pestana.html,reasignacion/_portal.html,incumplimientos/_pestana.html,cierre/detalle.html,cierre/_pestana.html}`
- `sistema/convocatorias/{views.py,templates/convocatorias/publicas/ficha.html}`
- **Pruebas:** actualizar `test_hu_8_8.py` y `test_hu_8_1.py` + crear `sistema/pruebas/test_archivos_por_programa.py` (matriz de los 6 programas verificando qué sí y qué no se muestra en expediente, expediente digital, formatos estándar y ZIP).

---

### Agente 2 · PEG Backend: 12 reportes, 12 acuses y 12 pagos (envío + recepción verificada)
**Objetivo:** soportar el ciclo completo 1-a-1 de Guardabosques (**12 reportes mensuales → 12 acuses de recibido → 12 pagos enviados → 12 recepciones verificadas**), más la limpieza de menús/tarjetas por programa dentro de `ejecucion/` y `pagos/`.

#### Alcance de cambios
1. **Reglas y configuración de 12 pagos mensuales** (`sistema/reglas/PEG.json`, `sistema/datos/{sistema.json,ejecucion.json,pagos.json}`, `sistema/nucleo/montos.py`):
   - Configurar PEG con **12 ministraciones mensuales** (`1..12`), sumando exacto `$25,550.00` (11 × `$2,129.17` + 12.ª × `$2,129.13`), y `meses_por_ministracion` 1-a-1 (`"1": 1` … `"12": 1`).
   - En `ejecucion/comprobaciones.py` y `ejecucion/obligaciones.py`: cuando `PILOTO_SIN_FECHAS=1` (o modo vigencia de pruebas), exponer siempre los **12 periodos del ejercicio (`2026-01` a `2026-12`)** aunque el contrato se haya firmado en diciembre, manteniendo el comportamiento estricto por fecha de firma solo fuera de modo piloto.
   - Asegurar que cada reporte mensual emitido genere y conserve su **acuse de recibido (`Acuse` PDF)** accesible de forma estable para los 12 meses.
2. **Modelo `Pago` + migración + verificación de envío y recepción** (`sistema/pagos/models/{solicitudes.py,pagos.py}`, `sistema/pagos/migrations/`):
   - Agregar los campos del contrato compartido en `Pago` (`periodo`, `reporte`, `recepcion_confirmada_en/por`, `acuse_recepcion`, `recepcion_verificada_en/por`) + `periodo` opcional en `SolicitudPago`.
   - Implementar `confirmar_recepcion_pago(...)`, `verificar_recepcion_pago(...)` y `resumen_mensual_peg(...)` en `sistema/pagos/pagos.py`.
   - Corregir el bug detectado en `pagos/solicitudes.py:463` y `pagos/pagos.py:121,194,202` para que los acuses de PEG nombren a `expediente.beneficiaria` (el Guardabosque) además del núcleo agrario.
   - En `pagos/solicitudes.py` y `ejecucion/reportes.py`: ligar `SolicitudPago(ministracion=k)` directamente al `k`-ésimo periodo/reporte validado por CASPEG; al solicitar y pagar cada mes, registrar el vínculo 1-a-1 con el reporte y su acuse.
3. **Pantallas internas de Pagos, Ejecución y Cierre** (`sistema/pagos/vistas/`, `sistema/pagos/templates/`, `sistema/ejecucion/registro.py`, `sistema/ejecucion/vistas/reportes.py`, `sistema/seguimiento/cierre.py`):
   - En pestaña **Pagos** (`pagos/templates/pagos/solicitudes/_pestana.html` y `_en_ministracion.html`) y bandeja de Finanzas (`pagos/templates/pagos/pagos/lista.html`): mostrar para cada uno de los 12 pagos de PEG dos indicadores claros — **Envío** (fecha, referencia, monto, acuse de depósito de Finanzas) y **Recepción** (pendiente / confirmada por Guardabosque / verificada por Delegación con acuse descargable) — más el formulario para registrar/verificar el acuse de recepción en ventanilla o desde Finanzas/Delegación.
   - En `pagos/vistas/pagos.py` y `lista.html`: filtrar la tarjeta «Pagos solicitados a la Fiduciaria» para que solo la vean unidades que atienden PSA (o Finanzas/Fiduciaria/ST/Jurídica), y ocultar pagos directos a la Fiduciaria.
   - En `ejecucion/registro.py` y `ejecucion/vistas/reportes.py`: agregar `"aplica"` en los menús «Evaluación de reportes» (solo PEG) y «Monitoreo de reportes» (solo PEG/CC/PSA), y filtrar `monitoreo()` por los programas de la Dirección; ocultar bloque RFN en `_pestana.html` para modalidades FSC de MFS.
   - En `seguimiento/cierre.py`: incluir en `comprobar_expediente()` y `puede_cerrar()` de PEG el conteo de los 12 reportes, 12 pagos enviados y estado de verificación de recepción de los 12 pagos.

#### Archivos exclusivos del Agente 2
- `sistema/reglas/PEG.json` *(solo ministraciones/supuesto 12 pagos)*
- `sistema/datos/{sistema.json,ejecucion.json,pagos.json}`
- `sistema/nucleo/montos.py`
- `sistema/pagos/models/{solicitudes.py,pagos.py}` + `sistema/pagos/migrations/**`
- `sistema/pagos/{solicitudes.py,pagos.py,formularios/**,vistas/**,urls.py,templates/pagos/**}`
- `sistema/ejecucion/{comprobaciones.py,obligaciones.py,reportes.py,registro.py,vistas/reportes.py,templates/ejecucion/comprobaciones/_pestana.html,templates/ejecucion/reportes/**}`
- `sistema/seguimiento/cierre.py`
- **Pruebas:** `test_hu_4_1*.py`, `test_hu_4_3*.py`, `test_hu_8_11.py`, `test_peg_pagos_cierre.py`, `test_peg_reportes_plazos.py`, `test_peg_continuidad.py`, `test_nucleo_mfs_peg.py`, + regenerar `sistema/docs/modelo_datos.md` (o entregar listo para que Agente 4 regenere persistencia).

---

### Agente 3 · Portal del Guardabosques (12 reportes/acuses/pagos) + Vigencia continua de fechas
**Objetivo:** (A) que el Guardabosques pueda subir y ver sus **12 reportes**, descargar sus **12 acuses de recibido**, ver el **envío de cada uno de sus 12 pagos** y **confirmar su recepción** directo en el portal; y (B) asegurar que **todas las fechas y plazos sigan vigentes** para probar los 6 programas en todas sus etapas sin bloqueos por calendario.

#### Alcance de cambios — Frente 3A (Portal del Guardabosques)
1. **Tabla unificada de 12 meses en el portal** (`sistema/ejecucion/vistas/portal.py`, `sistema/ejecucion/urls_portal.py`, `sistema/ejecucion/templates/ejecucion/comprobaciones/_portal.html`, `sistema/portal/views.py`, `sistema/portal/templates/portal/expediente.html`):
   - Consumir `pagos.pagos.resumen_mensual_peg(expediente)` para mostrar en una sola vista clara los **12 meses** (`Mes 1` a `Mes 12`) con:
     - **Reporte mensual:** botón directo «Subir reporte» / «Corregir» / «Ver PDF» (soporta los 12 meses completos).
     - **Acuse de recibido del reporte:** folio clicable + descarga PDF (los 12 acuses visibles sin tener que buscar en un `<details>` colapsado).
     - **Estatus de revisión / CASPEG:** badge claro (`Pendiente`, `En revisión`, `Evaluado`, `Validado CASPEG`, `Devuelto`).
     - **Pago correspondiente:** estado de **Envío** (`Pendiente`, `Enviado · fecha · monto · referencia · acuse de pago`) y estado de **Recepción** (`Por confirmar` con botón directo «Confirmar recepción y subir acuse» → `Confirmado` → `Verificado por Delegación/Finanzas`).
   - Nueva ruta en `ejecucion/urls_portal.py` (ej. `/portal/envios/<folio>/pago/<int:pago_id>/confirmar/`) que invoca `pagos.pagos.confirmar_recepcion_pago(...)` validando pertenencia del expediente y permitiendo adjuntar el acuse de recibo firmado (o generar confirmación con acuse).
   - Agregar en **«Lo que le toca»** (`_pendientes`) un aviso accionable cada vez que exista un pago enviado cuya recepción aún no ha sido confirmada por el Guardabosques.
   - En `portal/templates/portal/expediente.html`: mostrar el resumen real de los 12 pagos (cuántos enviados, cuántos confirmados/verificados y monto acumulado) y ocultar campos irrelevantes para PEG (ej. «Predio» → «Núcleo agrario»).

#### Alcance de cambios — Frente 3B (Vigencia de fechas y plazos en todas las etapas)
1. **Convocatorias y ejercicios siempre vigentes en modo pruebas** (`sistema/datos/convocatorias_2026.json`, `sistema/convocatorias/models.py`, `sistema/nucleo/demo_calendario.py`, `sistema/nucleo/plazos.py`, `sistema/nucleo/dias_habiles.py`):
   - Crear bandera centralizada `vigencia_pruebas_activa()` (activa cuando `CARGAR_DEMO=1` o `VIGENCIA_PRUEBAS=1`, y desactivada en producción `CARGAR_DEMO=0` y en pruebas unitarias salvo que se habilite explícitamente).
   - Extender `cierre_recepcion` en `convocatorias_2026.json` y asegurar que, en modo demo/pruebas, `Convocatoria.cierre_vigente` y `Ejercicio.en_vigor` no cierren el 20-dic-2026 ni el 31-dic-2026 (manteniendo el tope vigente dinámico `>= hoy + 30 días` en modo pruebas, sin romper `test_hu_1_1_cierre_convocatoria.py` ni `test_nucleo_ejercicios.py`).
   - En `sistema/nucleo/demo_calendario.py`: evitar que `CORTE_MAXIMO = date(2026, 12, 31)` congele fechas en el pasado a partir de 2027, y agregar calendario de días inhábiles de respaldo (`dias_inhabiles_2027.json` o fallback seguro en `dias_habiles.py`).
2. **Desbloqueo de etapas sensibles al calendario en pruebas:**
   - **Bug de reloj WSL en `sistema/dictamen/seguimiento.py:392`:** corregir `if ahora < sesion.fecha_hora and not sesion.demostrativa:` (igual que `aprobacion.py:239`).
   - **`sistema/contrato/firma.py`:** en modo `vigencia_pruebas_activa()`, evitar que la tarea automática `revisar_firmas` del contenedor `plazos` marque expedientes de prueba como `sin_firma_en_plazo` o bloquee firmas durante pruebas continuas (respetando las pruebas unitarias de `test_hu_3_3.py` donde la bandera está apagada).
   - **`sistema/docker-compose.yml` y `sistema/docker/entrypoint.sh`:** propagar `PILOTO_SIN_FECHAS` y `VIGENCIA_PRUEBAS` de forma consistente; en `entrypoint.sh`, reaplicar `abrir_plazos()` después de `cargar_reglas` también cuando `CARGAR_DEMO=1` (incluido `DEMO_ESCENARIO=completo`), para que un reinicio de contenedor no vuelva a vencer `fecha_limite_conclusion_actividades`.

#### Archivos exclusivos del Agente 3
- `sistema/portal/**`
- `sistema/ejecucion/{urls_portal.py,vistas/portal.py,templates/ejecucion/comprobaciones/_portal.html}`
- `sistema/datos/convocatorias_2026.json` (+ `sistema/datos/dias_inhabiles_2027.json` si se agrega)
- `sistema/nucleo/{plazos.py,dias_habiles.py,demo_calendario.py}`
- `sistema/convocatorias/models.py`
- `sistema/dictamen/seguimiento.py` *(solo guardia `not sesion.demostrativa`)*
- `sistema/contrato/firma.py` *(solo guardia `vigencia_pruebas_activa` en `revisar_firmas`)*
- `sistema/docker/{entrypoint.sh}` y `sistema/docker-compose.yml`
- **Pruebas:** `test_portal.py`, `test_portal_u22.py`, `test_portal_pagos.py`, `test_portal_ps_peg.py`, `test_hu_1_1_cierre_convocatoria.py`, `test_nucleo_reloj_demo.py`, `test_hu_4_3_piloto_sin_fechas.py`, + nueva `sistema/pruebas/test_vigencia_pruebas_etapas.py` y `test_portal_peg_12_reportes_pagos.py`.

---

### Agente 4 · Scripts de llenado, `.bat`, Guías de llenado y Cierre de Integración
**Objetivo:** actualizar todo el ecosistema de pruebas demostrativas (`escenario.py`, `casos_inicio/`, `.bat`, generador de datos/guías y PDFs) para que refleje los archivos filtrados por programa, el flujo PEG de 12 reportes/acuses/pagos verificados y las fechas vigentes, y ejecutar la verificación final integrada.

#### Fase 1 (en paralelo desde el inicio — sin esperar a Agentes 1–3)
- En `herramientas/generar_datos_prueba_programas.py`:
  - Condicionar `pruebas_negativas/foto_sin_coordenadas.jpg` a `info["usa_poligono"]` (deja de generarse en PEG).
  - Agregar generador de los **12 acuses de depósito** de PEG (`acuse_deposito_mes_01_PEG.pdf` … `acuse_deposito_mes_12_PEG.pdf`) en su carpeta numerada + clave `"acuses_deposito"` en `datos_captura.json` (paralelo a los 12 `reportes_mensuales`) + PDF de `evidencia_informe_nucleo`.
  - Actualizar `PARTICULARIDADES["PEG"]`, `FLUJO_DEMO["PEG"]`, `_operacion_peg()` y el Tramo 15 (expediente digital/formatos por programa) en `html_guia()`.
- En `herramientas/casos_guia.py`:
  - Agregar `"planta"` en `NO_APLICA` para `CC`, `MFS` y `PSA`; retirar `"cerrada"` de `NO_APLICA["PEG"]` y actualizar textos de `11_pago.bat` y `12_cierre.bat`.
- En `sistema/nucleo/casos_inicio/peg.py`:
  - Actualizar `_COMPLETO["cerrada"] = "ejercicio_cerrado"` y el docstring.
- En `documentacion/4_usuarios/GUIA_DE_LOS_SCRIPTS.md`:
  - Actualizar la nota de `01_cargar.bat` (ya cubre los 6 programas), la sección `3.6 PEG`, la tabla de etapas (`cerrada` aplica a PEG completando 12 reportes/acuses/pagos verificados) y la nota de vigencias/convocatorias.

#### Fase 2 (en cuanto integren Agentes 1, 2 y 3)
1. **Actualizar `sistema/nucleo/escenario.py` y `sistema/scripts_prueba/*.bat`:**
   - Ampliar `CUAL` a `1..12`.
   - Actualizar `_validar_reportes()` y `_ministrar()` para completar en PEG el ciclo 1-a-1 de cada mes (subir reporte → acuse → revisar → evaluar → validar CASPEG → solicitar pago → registrar envío → **confirmar y verificar recepción del pago con acuse de depósito**).
   - Habilitar `_cerrar()` en PEG para recorrer los meses restantes hasta el mes 12 y cerrar el ejercicio (`ejercicio_cerrado`).
   - Ampliar `abrir_plazos()` para extender dinámicamente `Convocatoria.cierre_recepcion`, `Ejercicio.fecha_fin` y todos los `Plazo` con fecha vencida en modo prueba (`punto.sh` lo hereda automáticamente).
   - Revisar y actualizar descripciones/mensajes de `01_cargar.bat` … `13_agregar.bat` (en especial `11_pago.bat` y `12_cierre.bat` para reflejar los 12 reportes/acuses/pagos verificados en PEG).
2. **Regenerar artefactos de datos y guías PDF:**
   - Correr `herramientas/generar_datos_prueba_programas.py` para regenerar `datos_prueba_programas/{CC,CC_PERSONA_MORAL,MFS,PS,RHF,PSA,PEG}/` (`GUIA_DE_LLENADO_<CLAVE>.pdf`, `datos_captura.json` y los 12 acuses de PEG).
   - Regenerar `documentacion/4_usuarios/GUIA_DE_LOS_SCRIPTS.pdf` (`herramientas/md_a_pdf.py`).
   - Validar los 6 programas con `herramientas/revisar_formulario_registro.py` (`MODO=validar`, 6/6 en verde).
3. **Persistencia, verificación completa y cierre documental:**
   - Comprobar `python manage.py makemigrations --check --dry-run` limpio y regenerar `sistema/docs/modelo_datos.md` + `documentacion/2_diseno/persistencia/` por la migración de `pagos` del Agente 2.
   - Actualizar `test_nucleo_escenario.py`, `test_nucleo_escenario_inicio.py`, `e2e/test_guia_peg.py` y `e2e/test_guia_peg_anual.py`.
   - Ejecutar `python herramientas/pruebas_afectadas.py --completa` sobre el corte integrado.
   - Registrar los cambios en `documentacion/5_seguimiento/BITACORA.md`, `documentacion/5_seguimiento/AVANCE.md` y liberar el Tablero de `AGENTS.md`.

#### Archivos exclusivos del Agente 4
- `sistema/nucleo/{escenario.py,casos_inicio/*.py,management/commands/escenario_prueba.py}`
- `sistema/scripts_prueba/**`
- `herramientas/{generar_datos_prueba_programas.py,casos_guia.py,variaciones_guias.py}`
- `datos_prueba_programas/**`
- `documentacion/4_usuarios/GUIA_DE_LOS_SCRIPTS.{md,pdf}`
- `sistema/pruebas/{test_nucleo_escenario.py,test_nucleo_escenario_inicio.py,e2e/test_guia_*.py}`
- Al cierre (Fase 2): `sistema/docs/modelo_datos.md`, `documentacion/2_diseno/persistencia/**`, `documentacion/5_seguimiento/{BITACORA.md,AVANCE.md}`, `AGENTS.md`.

---

## 4. Criterios de terminado (verificación antes de commit)

1. **Archivos por programa:** en cada uno de los 6 programas (`CC`, `MFS`, `PS`, `RHF`, `PSA`, `PEG`), el expediente, sus pestañas, el Expediente Digital, los Formatos Estándar, los menús y la ficha de convocatoria muestran **únicamente** lo que corresponde al programa (sin bloques vacíos, sin `FO-PB-520-B` fuera de CC, sin Vale de Planta fuera de PS/RHF, sin visita/polígono/segunda beneficiaria/FO-PB-502 en PEG).
2. **PEG 12 × 12 × 12:** el Guardabosques puede subir y consultar sus **12 reportes mensuales**, descargar sus **12 acuses de recibido**, ver el **envío** de cada uno de los **12 pagos** correspondientes y **confirmar/verificar su recepción** con acuse de depósito (visible tanto en el portal como en el expediente y descargable en el Expediente Digital / ZIP).
3. **Fechas vigentes:** con la fecha real del equipo (diciembre 2026 o 2027), los 6 programas se pueden registrar, dictaminar, aprobar en Comité, publicar, firmar, ejecutar (incluyendo los 12 meses de PEG), pagar y cerrar sin bloqueos por fechas pasadas ni cierre del 20-dic / 31-dic, conservando los bloqueos reales cuando `CARGAR_DEMO=0`.
4. **Scripts, `.bat` y guías al día:** `01_cargar.bat` … `12_cierre.bat` recorren los 6 programas completos (incluido PEG hasta `ejercicio_cerrado` con 12 reportes/acuses/pagos verificados), las 6 `GUIA_DE_LLENADO_*.pdf` + `GUIA_DE_LOS_SCRIPTS.pdf` están regeneradas, `revisar_formulario_registro.py` pasa 6/6 y la batería completa de pruebas (`pytest` + Playwright + `makemigrations --check`) pasa en verde.
