# Plan de trabajo en paralelo (4 agentes)
**Archivos por programa · PEG hasta 12 reportes mensuales y 4 ministraciones · Vigencias, scripts y guías**

> **Actualización del 15 de diciembre.** Se confirma D1 para Guardabosques. El calendario y la evaluación por ministración ya existen. El portal identifica la ministración de cada reporte. Se integraron los archivos por programa y la verificación de depósitos del equipo. Quedan por completar las acciones de confirmación directa en el portal, las vigencias y los scripts. El nombre histórico de la migración `pagos/0007_peg_12_pagos_recepcion.py` se conserva por compatibilidad. La cantidad de ministraciones se establece en las reglas.
>
> **Para actualizar una instalación existente**, aplicar las migraciones y cargar las reglas como hace el arranque con `PREPARAR_SITIO=1`. Si ya hubo depósitos con el reparto anterior, conciliarlos antes de continuar. Los pagos y acuses históricos se conservan.

---

## 0. Decisión de PEG y propuestas pendientes

[Reglas de Operación de PEG, 7.1.1 y 7.2.1](../../sistema/especificacion/ROP_PROBOSQUE_2026_texto.txt#L8492-L8504), [8.1.7 l](../../sistema/especificacion/ROP_PROBOSQUE_2026_texto.txt#L8812-L8817) y [convocatoria, base quinta VII](../../sistema/especificacion/ROP_PROBOSQUE_2026_texto.txt#L9534-L9538).

| # | Punto a confirmar | Recomendación incluida en este plan |
| --- | --- | --- |
| **D1 confirmada** | **Hasta 12 reportes mensuales y 4 ministraciones.** El apoyo anual de $25,550 por Guardabosque se entrega hasta en cuatro ministraciones, según disponibilidad y previa entrega de reportes. | Contar los meses desde la firma hasta diciembre. El sistema programa cuatro partes de $6,387.50 y agrupa los meses en 1, 2, 2 y el resto. Porcentajes y distribución son supuestos configurables sujetos a confirmación de PROBOSQUE. |
| **D2 parcial** | Acuse individual de cada reporte y comprobante separado por cada depósito. | Enlazar varios periodos con una ministración. Sumar importes por pago único y conservar las correcciones de cada reporte. |
| **D3** | **Fechas vigentes en pruebas sin alterar las reglas oficiales.** El 20-dic-2026 cierran convocatorias (`convocatorias_2026.json`) y el 31-dic-2026 vencen `Ejercicio.fecha_fin`, `LIMITE_DE_PRUEBA` y `CORTE_MAXIMO`. Además, firmar PEG en diciembre deja hoy solo 1 mes (`2026-12`). | Mantener intactas las fechas oficiales en `reglas/*.json` para producción (`CARGAR_DEMO=0`), y centralizar un **modo de vigencia para pruebas** (`CARGAR_DEMO=1` / `PILOTO_SIN_FECHAS=1` + `escenario_prueba plazos`) que mantenga abiertas convocatorias, ejercicios, el ciclo anual de PEG con firma en enero y todos los plazos de etapa sin bloquear pruebas en diciembre 2026 ni en 2027. |

---

## 1. Arquitectura de ejecución en paralelo (cero traslapes de archivos)

```mermaid
flowchart LR
  C["Contrato compartido (Paso 0 · 5 min)"] --> A1["Agente 1: Archivos y secciones por programa"]
  C --> A2["Agente 2: hasta 12 reportes, 4 ministraciones y sus acuses"]
  C --> A3["Agente 3: Portal Guardabosques + Vigencia de fechas global"]
  C --> A4a["Agente 4 (Fase 1): guías, casos y 4 comprobantes de depósito"]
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

### Relación entre periodos y pagos y campos propuestos para la recepción
- Conservar la clave mensual en la comprobación. Usar la ministración de la solicitud de pago como unidad de desembolso.
- Los campos individuales `periodo` y `reporte` solo se usan cuando hay un mes. Los acuses de solicitud y pago enumeran los periodos del grupo completo.
- Consultar los meses con `reportes.periodos_de_ministracion` y la relación inversa con `ministracion_de_periodo`. Una ministración puede requerir varios reportes validados. Los campos siguientes corresponden a la propuesta D2.
- `recepcion_confirmada_en`: `DateTimeField(null=True, blank=True)` y `recepcion_confirmada_por`: `ForeignKey(Usuario, null=True, blank=True, related_name="+")`.
- `acuse_recepcion`: `ForeignKey("ejecucion.Comprobacion", null=True, blank=True, on_delete=SET_NULL, related_name="pagos_confirmados")` — liga 1-a-1 el `Comprobacion(tipo="acuse_deposito")` con el pago concreto.
- `recepcion_verificada_en`: `DateTimeField(null=True, blank=True)` y `recepcion_verificada_por`: `ForeignKey(Usuario, null=True, blank=True, related_name="+")`.
- `recepcion_estado`: propiedad/estado calculado (`"pendiente_envio"`, `"enviado"`, `"recibido_por_verificar"`, `"verificado"`, `"observado"`).

### Servicios nuevos en `sistema/pagos/pagos.py` (creados por Agente 2, consumidos por Agente 3 y Agente 4)
1. `confirmar_recepcion_pago(usuario, pago, archivo=None, fecha_recepcion=None, observaciones="", medio="portal")`: registra que el Guardabosque (portal) o la Delegación (ventanilla) recibió el depósito y crea/liga `Comprobacion(tipo="acuse_deposito")` con su `Acuse`.
2. `verificar_recepcion_pago(usuario, pago, resultado="revisado", observaciones="")`: Delegación o Finanzas verifica el acuse de recibo del pago (`10.1 fr. XV`) y lo marca como verificado (o devuelto/observado si falta firma).
3. `resumen_mensual_peg(expediente)` devolverá los periodos desde la firma con el reporte vigente, su acuse, revisión, evaluación y acuerdo. Agrupar por ministración con su envío, recepción y comprobante una sola vez.

---

## 3. Asignación detallada por agente

### Agente 1 · Archivos, carpetas, formatos y secciones filtrados por programa
**Objetivo:** que en el expediente, el expediente digital/ZIP, las pestañas, los PDFs y las convocatorias **solo** aparezcan los archivos, carpetas, formatos estándar y bloques que corresponden al programa del expediente, eliminando todo ruido de otros programas.

#### Alcance de cambios (hallazgos exactos de la auditoría)
1. **Expediente digital, ZIP e Índice PDF** (`nucleo/expediente_digital.py`, `nucleo/views.py`, `expediente_digital.html`, `indice_expediente_pdf.html`):
   - Crear `etapas_para_programa(expediente)`: omitir `02_Visita_tecnica` en PEG (`not usa_poligono`), quitar «y Vale de Planta» de `06_Pagos_y_Planta` en programas sin vales (CC, MFS, PSA, PEG y RHF mod. 1) y adaptar el título de `07_Ejecucion_y_Verificacion` (reportes en PEG, entregable en MFS, verificación en CC/PS/RHF/PSA).
   - Agregar `"programas"` a cada entrada de `FORMATOS_ESTANDAR`: `FO-PB-520-B` solo `["CC"]`, `FO-PB-509-A` solo `["CC", "PSA"]`, `reporte` solo `["PEG"]`, `minuta` solo `["CC", "MFS", "PS", "RHF", "PSA"]`, constancias en todos; filtrar en la tarjeta de `expediente_digital.html` y devolver `404` en `formato_estandar_pdf` si el formato no aplica al programa.
   - **Incluir `expediente.comprobaciones` en `arbol_expediente()` y `exportar_expediente_zip()`** (tanto interno como `para_portal=True`) para que hasta 12 reportes mensuales y los acuses de depósito de PEG (y avisos/bitácoras de otros programas) aparezcan en su carpeta del expediente digital y en el ZIP descargable.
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

### Agente 2 · Guardabosques, reportes, ministraciones y verificación de depósitos
**Objetivo.** Mantener hasta 12 reportes y sus acuses, agrupados en cuatro ministraciones, y distinguir envío y recepción de cada depósito. Revisar también los menús por programa.

#### Alcance de cambios
1. **Conservar la configuración de cuatro ministraciones del ejercicio.**
   - Consultar `reglas/PEG.json`, `datos/ejecucion.json` y `nucleo/montos.py`. Verificar que la suma anual sea $25,550.00. Cada periodo pertenece a un solo grupo.
   - Probar enero (12 periodos), junio (7) y diciembre (1). Para probar el ciclo completo usar una firma de enero en demostración. Respetar la fecha de firma también en el piloto.
   - Mantener el acuse PDF de cada reporte. Una corrección reemplaza la versión vigente del mes y conserva el historial.
2. **Modelo `Pago` + migración + verificación de envío y recepción** (`sistema/pagos/models/{solicitudes.py,pagos.py}`, `sistema/pagos/migrations/`):
   - Agregar en D2 únicamente los campos de confirmación, comprobante y verificación de recepción por pago.
   - Implementar `confirmar_recepcion_pago(...)`, `verificar_recepcion_pago(...)` y `resumen_mensual_peg(...)` en `sistema/pagos/pagos.py`.
   - Corregir el bug detectado en `pagos/solicitudes.py:463` y `pagos/pagos.py:121,194,202` para que los acuses de PEG nombren a `expediente.beneficiaria` (el Guardabosque) además del núcleo agrario.
   - Antes de solicitar una ministración, comprobar todos sus periodos con `reportes.fuente_evaluacion`. Un periodo pendiente o una ministración sin meses cubiertos impiden el envío. Para firmas tardías confirmar con PROBOSQUE cómo distribuir el recurso si faltan grupos. Evitar duplicar reportes para desbloquear depósitos.
3. **Pantallas internas de Pagos, Ejecución y Cierre** (`sistema/pagos/vistas/`, `sistema/pagos/templates/`, `sistema/ejecucion/registro.py`, `sistema/ejecucion/vistas/reportes.py`, `sistema/seguimiento/cierre.py`):
   - En pestaña **Pagos** (`pagos/templates/pagos/solicitudes/_pestana.html` y `_en_ministracion.html`) y bandeja de Finanzas (`pagos/templates/pagos/pagos/lista.html`): mostrar para cada una de las cuatro ministraciones de PEG dos indicadores claros — **Envío** (fecha, referencia, monto, acuse de depósito de Finanzas) y **Recepción** (pendiente / confirmada por Guardabosque / verificada por Delegación con acuse descargable) — más el formulario para registrar/verificar el acuse de recepción en ventanilla o desde Finanzas/Delegación.
   - En `pagos/vistas/pagos.py` y `lista.html`: filtrar la tarjeta «Pagos solicitados a la Fiduciaria» para que solo la vean unidades que atienden PSA (o Finanzas/Fiduciaria/ST/Jurídica), y ocultar pagos directos a la Fiduciaria.
   - En `ejecucion/registro.py` y `ejecucion/vistas/reportes.py`: agregar `"aplica"` en los menús «Evaluación de reportes» (solo PEG) y «Monitoreo de reportes» (solo PEG/CC/PSA), y filtrar `monitoreo()` por los programas de la Dirección; ocultar bloque RFN en `_pestana.html` para modalidades FSC de MFS.
   - En el cierre, conciliar los meses exigibles con las ministraciones y los depósitos verificados. Mantener pendiente la decisión operativa para los grupos sin meses.

#### Archivos exclusivos del Agente 2
- `sistema/reglas/PEG.json` (consulta de las cuatro ministraciones y sus supuestos)
- `sistema/datos/{sistema.json,ejecucion.json,pagos.json}`
- `sistema/nucleo/montos.py`
- `sistema/pagos/models/{solicitudes.py,pagos.py}` + `sistema/pagos/migrations/**`
- `sistema/pagos/{solicitudes.py,pagos.py,formularios/**,vistas/**,urls.py,templates/pagos/**}`
- `sistema/ejecucion/{comprobaciones.py,obligaciones.py,reportes.py,registro.py,vistas/reportes.py,templates/ejecucion/comprobaciones/_pestana.html,templates/ejecucion/reportes/**}`
- `sistema/seguimiento/cierre.py`
- **Pruebas:** `test_hu_4_1*.py`, `test_hu_4_3*.py`, `test_hu_8_11.py`, `test_peg_pagos_cierre.py`, `test_peg_reportes_plazos.py`, `test_peg_continuidad.py`, `test_nucleo_mfs_peg.py`, + regenerar `sistema/docs/modelo_datos.md` (o entregar listo para que Agente 4 regenere persistencia).

---

### Agente 3 · Portal del Guardabosque y vigencias de prueba
**Objetivo.** Consultar hasta 12 reportes y sus acuses desde la firma, identificar las cuatro ministraciones y confirmar cada depósito. Probar las etapas de los seis programas con calendarios de demostración.

#### Alcance de cambios — Frente 3A (Portal del Guardabosques)
1. **Tabla unificada de hasta 12 meses en el portal** (`sistema/ejecucion/vistas/portal.py`, `sistema/ejecucion/urls_portal.py`, `sistema/ejecucion/templates/ejecucion/comprobaciones/_portal.html`, `sistema/portal/views.py`, `sistema/portal/templates/portal/expediente.html`):
   - Partir del calendario de entregas y enriquecerlo con `resumen_mensual_peg(expediente)` para los meses aplicables.
     - **Reporte mensual:** botón directo «Subir reporte» / «Corregir» / «Ver PDF» (soporta hasta 12 meses).
     - **Acuse del reporte** con enlace al PDF de su versión vigente.
     - **Estatus de revisión / CASPEG:** badge claro (`Pendiente`, `En revisión`, `Evaluado`, `Validado CASPEG`, `Devuelto`).
     - **Pago agrupado por ministración** con envío, fecha, monto, referencia, comprobante, confirmación de recepción y verificación. Mostrar una sola acción por depósito.
   - Nueva ruta en `ejecucion/urls_portal.py` (ej. `/portal/envios/<folio>/pago/<int:pago_id>/confirmar/`) que invoca `pagos.pagos.confirmar_recepcion_pago(...)` validando pertenencia del expediente y permitiendo adjuntar el acuse de recibo firmado (o generar confirmación con acuse).
   - Agregar en **«Lo que le toca»** (`_pendientes`) un aviso accionable cada vez que exista un pago enviado cuya recepción aún no ha sido confirmada por el Guardabosques.
   - En `portal/templates/portal/expediente.html`: mostrar el resumen real de las cuatro ministraciones (cuántos enviados, cuántos confirmados/verificados y monto acumulado) y ocultar campos irrelevantes para PEG (ej. «Predio» → «Núcleo agrario»).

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
- **Pruebas:** `test_portal.py`, `test_portal_u22.py`, `test_portal_pagos.py`, `test_portal_ps_peg.py`, `test_hu_1_1_cierre_convocatoria.py`, `test_nucleo_reloj_demo.py`, `test_hu_4_3_piloto_sin_fechas.py`, + nueva `sistema/pruebas/test_vigencia_pruebas_etapas.py` y `test_portal_peg_reportes_ministraciones.py`.

---

### Agente 4 · Scripts de llenado, `.bat`, Guías de llenado y Cierre de Integración
**Objetivo:** actualizar todo el ecosistema de pruebas demostrativas (`escenario.py`, `casos_inicio/`, `.bat`, generador de datos/guías y PDFs) para que refleje los archivos filtrados por programa, el flujo PEG de hasta 12 reportes con sus acuses y 4 ministraciones verificadas y las fechas vigentes, y ejecutar la verificación final integrada.

#### Fase 1 (en paralelo desde el inicio — sin esperar a Agentes 1–3)
- En `herramientas/generar_datos_prueba_programas.py`:
  - Condicionar `pruebas_negativas/foto_sin_coordenadas.jpg` a `info["usa_poligono"]` (deja de generarse en PEG).
  - Generar **4 acuses de depósito** (`acuse_deposito_ministracion_01_PEG.pdf` a `acuse_deposito_ministracion_04_PEG.pdf`), hasta 12 reportes mensuales con sus acuses independientes y una evidencia de informe al núcleo.
  - Actualizar `PARTICULARIDADES["PEG"]`, `FLUJO_DEMO["PEG"]`, `_operacion_peg()` y el Tramo 15 (expediente digital/formatos por programa) en `html_guia()`.
- En `herramientas/casos_guia.py`:
  - Agregar `"planta"` en `NO_APLICA` para `CC`, `MFS` y `PSA`; retirar `"cerrada"` de `NO_APLICA["PEG"]` y actualizar textos de `11_pago.bat` y `12_cierre.bat`.
- En `sistema/nucleo/casos_inicio/peg.py`:
  - Actualizar `_COMPLETO["cerrada"] = "ejercicio_cerrado"` y el docstring.
- En `documentacion/4_usuarios/GUIA_DE_LOS_SCRIPTS.md`:
  - Actualizar la nota de `01_cargar.bat` (ya cubre los 6 programas), la sección `3.6 PEG`, la tabla de etapas (`cerrada` aplica a PEG completando hasta 12 reportes con sus acuses y 4 ministraciones verificadas) y la nota de vigencias/convocatorias.

#### Fase 2 (en cuanto integren Agentes 1, 2 y 3)
1. **Actualizar `sistema/nucleo/escenario.py` y `sistema/scripts_prueba/*.bat`:**
   - Mantener `CUAL` en `1..4` para las ministraciones de PEG. El selector de periodo mensual se gestiona por separado.
   - En `_validar_reportes()` y `_ministrar()`, recorrer todos los meses del grupo, revisar cada reporte, evaluarlo y registrar la validación CASPEG. Después solicitar la ministración, registrar el depósito y comprobar su recepción una sola vez.
   - En `_cerrar()` conciliar todos los periodos exigibles, las cuatro ministraciones del caso anual y la evidencia del informe al núcleo.
   - Ampliar `abrir_plazos()` para extender dinámicamente `Convocatoria.cierre_recepcion`, `Ejercicio.fecha_fin` y todos los `Plazo` con fecha vencida en modo prueba (`punto.sh` lo hereda automáticamente).
   - Revisar y actualizar descripciones/mensajes de `01_cargar.bat` … `13_agregar.bat` (en especial `11_pago.bat` y `12_cierre.bat` para reflejar hasta 12 reportes con sus acuses y 4 ministraciones verificadas en PEG).
2. **Regenerar artefactos de datos y guías PDF:**
   - Correr `herramientas/generar_datos_prueba_programas.py` para regenerar `datos_prueba_programas/{CC,CC_PERSONA_MORAL,MFS,PS,RHF,PSA,PEG}/` (`GUIA_DE_LLENADO_<CLAVE>.pdf`, `datos_captura.json` y los 4 comprobantes de depósito de PEG).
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
2. **PEG.** Con firma en enero, 12 meses y cuatro grupos que cubren el año completo, sin omisiones ni duplicados. Cada reporte tiene su acuse y cada depósito tiene su comprobante. La suma de los cuatro pagos del caso anual debe ser $25,550. Con firma posterior, el calendario excluye los meses previos.
3. **Fechas vigentes:** con la fecha real del equipo (diciembre 2026 o 2027), los 6 programas se pueden registrar, dictaminar, aprobar en Comité, publicar, firmar, ejecutar (incluyendo el ciclo anual de PEG con firma en enero), pagar y cerrar sin bloqueos por fechas pasadas ni cierre del 20-dic / 31-dic, conservando los bloqueos reales cuando `CARGAR_DEMO=0`.
4. **Scripts, `.bat` y guías al día:** `01_cargar.bat` … `12_cierre.bat` recorren los 6 programas completos (incluido PEG hasta `ejercicio_cerrado` con hasta 12 reportes con sus acuses y 4 ministraciones verificadas), las 6 `GUIA_DE_LLENADO_*.pdf` + `GUIA_DE_LOS_SCRIPTS.pdf` están regeneradas, `revisar_formulario_registro.py` pasa 6/6 y la batería completa de pruebas (`pytest` + Playwright + `makemigrations --check`) pasa en verde.
