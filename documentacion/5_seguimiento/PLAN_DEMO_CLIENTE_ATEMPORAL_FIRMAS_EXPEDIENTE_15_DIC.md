# Plan de trabajo en paralelo (3 agentes · 3 computadoras) · W-79
**Demostración atemporal con cliente · Scripts específicos por programa · Firmas autógrafas en todos los papeles · Expediente Digital íntegro**

- **Rama vigente:** `mejoras-interfaz-procesos` (base verificada tras `git pull`: `ecd77dc`).
- **Objetivo general:** dejar los seis programas (`CC`, `MFS`, `PS`, `RHF`, `PSA`, `PEG`) listos para comprobar la funcionalidad completa en ejecución frente al cliente (PROBOSQUE) en cualquier fecha, sin adelantar el reloj desde consola, con scripts granulares específicos por programa, con firma autógrafa estampada en todos los documentos que requieren firma y con un Expediente Digital (árbol interno, portal, ZIP y pestaña «Documentos y acuses») que contenga **tanto los acuses como los documentos sustantivos** (contrato firmado, reportes mensuales de PEG, entregables de los demás programas, vales, verificaciones y anexos).
- **Garantía anti-colisión:** los **3 agentes** trabajan al mismo tiempo en **archivos 100 % disjuntos** y **ninguno crea migraciones Django** (`0` cambios en `models.py` ni `migrations/`). Los archivos compartidos de seguimiento (`BITACORA.md`, `AVANCE.md`, `herramientas/impacto/mapa.py`) se consolidan en la Fase 2 de integración; cada agente documenta su avance en su propia ficha dentro de `documentacion/5_seguimiento/plan_demo_cliente/`.
- **Producción intacta (`CARGAR_DEMO=0`):** ningún relajamiento temporal altera las Reglas de Operación ni el comportamiento de producción; todo vive acotado al modo de demostración/pruebas (`vigencia_pruebas_activa()` / `piloto_sin_fechas()`).

---

## 0. Decisiones y supuestos configurables a confirmar con Joshua / PROBOSQUE

| ID | Tema | Situación actual (auditada en `ecd77dc`) | Recomendación en este plan | Estado |
| --- | --- | --- | --- | --- |
| **D-170** | **PEG: 3 reportes mensuales por ministración** | `sistema/datos/ejecucion.json:361-366` configura `meses_por_ministracion = {"1": 1, "2": 2, "3": 2, "4": null}` (supuesto configurable `R-18`). | Cambiar el supuesto configurable a **3 reportes por ministración** (`{"1": 3, "2": 3, "3": 3, "4": 3}`, 4 × 3 = 12 meses), alineado con la demostración con cliente (*«PEG pasa al pago de la 1.ª ministración tras ingresar los 3 reportes mensuales»*). Mantener la nota de supuesto por confirmar con PROBOSQUE (`R-18`). | Propuesto (configurable en JSON) |
| **D-171** | **Modo atemporal en demostración** | Firmar PEG en diciembre 2026 deja 1 mes (`2026-12`) y bloquea M2–M4 y el cierre; en enero 2027 deja 0 meses y bloquea incluso M1 (`ejecucion/comprobaciones.py:75-83`, `reportes.py:93-157`). Además, sesiones ordinarias del Comité exigen 3–5 días hábiles y `fecha_hora` pasada; vales/cheques/faltantes caducan en bases persistentes; `convocatorias/models.py:200` lee `cierre_recepcion` en vez de `cierre_vigente()`. | Centralizar `modo_atemporal_activo()` en `nucleo/plazos.py` (encendido en demo cuando `vigencia_pruebas_activa()` o `piloto_sin_fechas()`, apagado en producción `CARGAR_DEMO=0` y en pruebas de calendario oficial). En modo atemporal: PEG expone los 12 periodos del ejercicio al firmar sin truncar por fecha de firma ni marcar `NO_ENTREGO` automático sin evaluación; Comité en demo permite convocar y cerrar sin esperar días/hora; `estado_publico()` usa `cierre_vigente()`; vale/cheque/faltantes no bloquean el flujo feliz por caducidad de reloj, y los flujos alternos de vencimiento se prueban con acciones dedicadas del escenario sin mover el reloj de consola. | Propuesto |
| **D-172** | **Firmas autógrafas en todos los documentos firmables** | 0 de 19 plantillas HTML→PDF en `sistema/` incrustan firma autógrafa (todas muestran líneas en blanco; `fo_pb_502.html`, `pdf_documento.html` e `informe_pdf.html` ni siquiera tienen bloque de firma). En `contrato/firma.py`, `Contrato.archivo` nunca se estampa al firmar. En `herramientas/generar_datos_prueba_programas.py`, los contratos firmados y soportes usan `pdf_simple()` sin rúbrica. | Crear `sistema/nucleo/firmas_graficas.py` + template tag `{% firma_autografa %}` (SVG determinista de trazo caligráfico por nombre + sello institucional SVG) y estamparlo en todos los documentos emitidos/firmados (16 plantillas + los 46 tipos de `Acuse`), conservando líneas en blanco solo en borradores informativos/formatos vacíos. Agregar `contrato.contratos.generar_contrato_firmado_pdf(contrato)` con firmas autógrafas de todas las partes (y bloque e.firma X.509 si aplica). Dotar de rúbrica a los PDFs de prueba de `herramientas/generar_datos_prueba_programas.py`. | Propuesto |
| **D-173** | **Expediente Digital, ZIP y pestaña «Documentos y acuses» completos** | `arbol_expediente()` omite `Contrato.archivo`, `Contrato.archivo_firmado`, `Adendum.archivo`, `ValePlanta.archivo`, `ValePlanta.carta_compromiso`, `VisitaCampo.minuta`, `Poligono.archivo`, `Incidencia.archivo`, `SolicitudPersona.archivo`, `Prorroga.archivo`, `Requerimiento.deposito_archivo`, `FO-PB-502`, `Declaratoria` y `RevisionSatelital`. La pestaña `pestanas/documentos.html` solo muestra `exp.acuses` y `exp.documentos` (omite reportes PEG, entregables, contrato firmado y verificaciones). Hay 7 errores de clasificación de carpeta y MFS-ETF etiqueta falsamente el contrato PSTF como «Contrato firmado». | Incorporar todos los documentos sustantivos faltantes a `arbol_expediente()` y al ZIP (respetando privacidad en `para_portal=True`), corregir las 7 clasificaciones y el bug de etiqueta de MFS-ETF, habilitar vistas de descarga faltantes (`portal:contrato_firmado`, `portal:vale_pdf`, `portal:solicitud_pdf`, `seguimiento:archivo_adendum`, `seguimiento:archivo_prorroga`, ficha PDF satelital) y alimentar `pestanas/documentos.html` desde el mismo catálogo unificado (mostrando tanto documentos sustantivos como acuses). | Propuesto |
| **Nota `Pago`** | Comprobante bancario SPEI / póliza de cheque | `pagos.Pago` no tiene `FileField` (solo guarda `referencia` y los `Acuse`s `pago_ministracion`, `emision_cheque`, `entrega_cheque`; en PEG el beneficiario sube `acuse_deposito` en `Comprobacion`). | **Fuera de este corte** para mantener **cero migraciones** en paralelo. Si Joshua pide adjuntar archivo bancario directo en `Pago`, se agenda como tarea separada tras integrar W-79. | Aplazado sin migración |

---

## 1. Arquitectura de orquestación para 3 agentes (cero traslapes)

```mermaid
flowchart LR
  S["Paso 0: git pull + reservar en AGENTS.md"] --> A1["Agente 1 · PC 1<br/>Atemporalidad demo +<br/>Scripts por programa"]
  S --> A2["Agente 2 · PC 2<br/>Firmas autógrafas SVG +<br/>Contrato firmado PDF +<br/>PDFs de prueba"]
  S --> A3["Agente 3 · PC 3<br/>Expediente Digital +<br/>Pestaña Documentos +<br/>ZIP y descargas portal"]
  A1 --> INT["Fase 2 · Integración (Orquestador / PC 1)<br/>1. Merge / rebase A2 -> A3 -> A1<br/>2. Conectar escenario con generar_contrato_firmado_pdf<br/>3. Regenerar datos_prueba y GUIA_DE_LOS_SCRIPTS<br/>4. Batería pruebas_afectadas + demo en vivo 6 programas<br/>5. Consolidar BITACORA, AVANCE, AGENTS y mapa.py"]
  A2 --> INT
  A3 --> INT
```

### 1.1 Reglas de coordinación para no interferir con otros desarrolladores
1. **Antes de editar**, cada agente corre en PowerShell:
   - `git pull origin mejoras-interfaz-procesos`
   - `$base = git rev-parse HEAD`
   - `$env:FEPI_MAQUINA = "<1|2|3>"` (cada computadora usa su propio número para que Docker levante su proyecto Compose aislado `fepi_impacto_1`, `fepi_impacto_2` o `fepi_impacto_3`).
2. **Propiedad exclusiva estricta:** ningún agente modifica un archivo listado en otro agente. Si detecta un error fuera de su reserva, lo anota en su ficha `documentacion/5_seguimiento/plan_demo_cliente/AGENTE_N.md` y continúa.
3. **Sin conflictos en archivos globales:** durante la Fase 1 los 3 agentes **NO editan** `BITACORA.md`, `AVANCE.md` ni `herramientas/impacto/mapa.py`. Cada agente escribe su reporte en su ficha propia (`AGENTE_1.md`, `AGENTE_2.md`, `AGENTE_3.md`). Solo al subir su commit (o al cerrar en Fase 2) se consolidan los archivos globales.
4. **Cero migraciones:** al terminar cada agente verifica `makemigrations --check --dry-run` limpio.

### 1.2 Matriz de propiedad exclusiva de archivos (0 archivos compartidos)

| Área | Agente 1 · Computadora 1 | Agente 2 · Computadora 2 | Agente 3 · Computadora 3 |
| --- | --- | --- | --- |
| **Núcleo** | `sistema/nucleo/plazos.py`<br>`sistema/nucleo/demo_calendario.py`<br>`sistema/nucleo/escenario.py`<br>`sistema/nucleo/casos_inicio/*`<br>`sistema/nucleo/management/commands/escenario_prueba.py` | **NUEVOS:**<br>`sistema/nucleo/firmas_graficas.py`<br>`sistema/nucleo/templatetags/firmas_tags.py`<br>**EDITADOS:**<br>`sistema/nucleo/acuses.py`<br>`sistema/nucleo/templates/nucleo/acuse_pdf.html`<br>`sistema/nucleo/templates/nucleo/acuse_imprimir.html` | `sistema/nucleo/expediente_digital.py`<br>`sistema/nucleo/views.py` *(solo vistas `expediente_digital_*`, `formato_estandar_pdf`, `revision_satelital_pdf`)*<br>`sistema/nucleo/urls.py` *(solo ruta de ficha satelital si se añade)*<br>`sistema/nucleo/templates/nucleo/expediente_digital.html` |
| **Plantillas globales** | — | `sistema/plantillas/documentos/_base_pdf.html`<br>`sistema/plantillas/documentos/formato_estandar_pdf.html` | `sistema/plantillas/documentos/indice_expediente_pdf.html`<br>**NUEVA:** `sistema/plantillas/documentos/revision_satelital_pdf.html` |
| **Convocatorias** | `sistema/convocatorias/models.py` *(solo `estado_publico`)* | — | — |
| **Recepción** | `sistema/recepcion/servicios.py` *(solo plazo faltantes en modo atemporal)* | `sistema/recepcion/solicitud_pdf.py`<br>`sistema/recepcion/templates/recepcion/pdf/solicitud_generada.html`<br>`sistema/recepcion/templates/recepcion/pdf/fo_pb_502.html` | `sistema/recepcion/views.py` *(solo bloque pestaña `documentos`, L932-942)*<br>`sistema/recepcion/templates/recepcion/pestanas/documentos.html` |
| **Dictamen** | `sistema/dictamen/sesiones.py` *(solo anticipación en demo)*<br>`sistema/dictamen/aprobacion.py` *(solo regla horaria en demo)* | `sistema/dictamen/documentos.py`<br>`sistema/dictamen/templates/dictamen/pdf/_base.html`<br>`sistema/dictamen/templates/dictamen/sesiones/pdf_documento.html` | — |
| **Contrato** | `sistema/contrato/models/planta.py` *(solo vigencia demo)* | `sistema/contrato/contratos.py`<br>`sistema/contrato/firma.py`<br>`sistema/contrato/planta.py` *(solo `_contexto_pdf`)*<br>`sistema/contrato/templates/contrato/contratos/contrato_pdf.html`<br>`sistema/contrato/templates/contrato/planta/vale_pdf.html` | — |
| **Pagos** | `sistema/pagos/cheques.py` *(solo vigencia cobro en demo)* | `sistema/pagos/solicitudes.py` *(solo `emitir_oficio`)*<br>`sistema/pagos/pagos.py` *(solo `_generar_pdf_acuse_recepcion`)*<br>`sistema/pagos/templates/pagos/solicitudes/oficio_pdf.html` | — |
| **Ejecución** | `sistema/ejecucion/comprobaciones.py` *(solo `periodos` y ventana temporal)*<br>`sistema/ejecucion/reportes.py` *(solo `piloto_sin_fechas`, `periodos_de_ministracion`, `grupos_ministracion`, `situacion`, `_en_vigencia_contrato`)*<br>`sistema/datos/ejecucion.json` *(solo `meses_por_ministracion` y nota)* | `sistema/ejecucion/obligaciones.py` *(solo `_generar_pdf_reporte_estandar`)* | `sistema/ejecucion/satelital.py` *(solo helper de contexto para ficha PDF, si hace falta)* |
| **Portal y Seguimiento** | — | `sistema/seguimiento/cierre.py` *(solo `enviar_informe`)*<br>`sistema/seguimiento/templates/seguimiento/cierre/informe_pdf.html` | `sistema/portal/views.py`<br>`sistema/portal/urls.py`<br>`sistema/seguimiento/vistas/reasignacion.py` *(solo vistas `archivo_adendum` y `archivo_prorroga`)*<br>`sistema/seguimiento/urls.py` |
| **Scripts, herramientas y docs** | `sistema/scripts_prueba/**`<br>`documentacion/4_usuarios/GUIA_DE_LOS_SCRIPTS.md`<br>`documentacion/5_seguimiento/plan_demo_cliente/AGENTE_1.md` | `herramientas/generar_datos_prueba_programas.py` *(solo firmas en PDFs de prueba)*<br>`documentacion/5_seguimiento/plan_demo_cliente/AGENTE_2.md` | `documentacion/5_seguimiento/plan_demo_cliente/AGENTE_3.md` |
| **Pruebas** | **NUEVA:** `sistema/pruebas/test_demo_atemporal_y_scripts.py`<br>**AJUSTES:** `test_nucleo_escenario*.py`, `test_nucleo_calendario_c3.py`, `test_peg_pagos_cierre.py` *(solo lo afectado por `3/3/3/3`)* | **NUEVA:** `sistema/pruebas/test_firmas_autografas_pdf.py` | **NUEVA:** `sistema/pruebas/test_expediente_digital_completo.py`<br>**AJUSTES:** `test_hu_8_8.py`, `test_archivos_por_programa.py` |

### 1.3 Contratos explícitos entre agentes (desacoplamiento total)
1. **Contrato A2 → A1 (PDF de contrato firmado):**
   - El Agente 2 expone en `sistema/contrato/contratos.py`:
     ```python
     def generar_contrato_firmado_pdf(contrato, *, firmantes=None) -> ContentFile
     ```
     y en `sistema/contrato/firma.py:registrar_firma(...)` conserva la firma de parámetros actual (compatible 100 % con pruebas existentes). Si `archivo` es `None` cuando se activa generación demostrativa, o mediante un helper `generar_contrato_firmado_pdf`, genera el PDF completo con firmas autógrafas SVG de todas las partes (y sello e.firma si aplica).
   - El Agente 1 en `escenario.py:_firma()` usa `getattr(contratos, "generar_contrato_firmado_pdf", None)` con respaldo a `archivo_demo(...)`: así el Agente 1 pasa todas sus pruebas antes o después del Agente 2, y en cuanto se integran ambos, el escenario guarda automáticamente el contrato completo firmado con firmas autógrafas.
2. **Contrato A2 → A3 (Plantillas PDF y `Contrato.archivo_firmado`):**
   - El Agente 2 mantiene las rutas y firmas de `solicitud_generada_pdf`, `fo_pb_502_pdf`, `contrato_pdf`, `firma_archivo` y `vale_pdf`.
   - `Contrato.archivo_firmado` siempre almacena el PDF/digitalizado del contrato firmado; `Documento(FORMALIZACION)` se reserva exclusivamente para documentos de formalización adicional (`contrato_servicios`, `carta_compromiso_psf`, `credencial_guardabosque`), nunca para el contrato de adhesión principal.
3. **Contrato A1 → A3 (Entregables completos en escenario):**
   - El Agente 1 garantiza que en el escenario de `CC` se suban tanto `aviso_termino` como `informe_final` (`FO-PB-509-A`), y que todos los entregables y verificaciones lleven archivo real, de modo que al correr la Fase 2 la verificación del Expediente Digital en los 6 programas encuentre todos los archivos poblados.

---

## 2. Agente 1 (Computadora 1) · Atemporalidad en modo demo + Scripts específicos por programa

**Objetivo:** eliminar cualquier necesidad de adelantar el reloj desde consola o pruebas para ejecutar y demostrar los 6 programas de principio a fin, y reemplazar el flujo genérico único por **scripts de doble clic específicos por programa** con paradas útiles para demostrar con el cliente (por ejemplo, PEG con sus 3 reportes listos para pagar la 1.ª ministración).

### 2.1 Tareas de atemporalidad (modo demostración / piloto)

| # | Hallazgo a resolver (archivo y línea) | Cambio concreto |
| --- | --- | --- |
| **A1.1** | **`modo_atemporal_activo()` centralizado** (`sistema/nucleo/plazos.py:47-78`) | Crear `modo_atemporal_activo()` que devuelve `True` cuando `vigencia_pruebas_activa()` o `piloto_sin_fechas()` estén encendidos (activo por omisión en Docker con `CARGAR_DEMO=1`, **apagado** en producción `CARGAR_DEMO=0` y en `pytest` salvo que la prueba lo encienda explícitamente). |
| **A1.2** | **PEG atemporal y 3 reportes por ministración** (`sistema/ejecucion/comprobaciones.py:75-94`, `sistema/ejecucion/reportes.py:88-229`, `sistema/datos/ejecucion.json:361-366`) | 1) Actualizar `meses_por_ministracion` en `datos/ejecucion.json` a `{"1": 3, "2": 3, "3": 3, "4": 3}` (supuesto configurable `D-170`/`R-18`: 3 reportes por cada una de las 4 ministraciones = 12 reportes anuales).<br>2) En `comprobaciones.periodos(exp)`: cuando `modo_atemporal_activo()` esté encendido y el contrato esté firmado, devolver **todos los periodos del ejercicio** (los 12 meses `2026-01`..`2026-12`) independientemente de en qué mes calendario o año (dic 2026, 2027+) se firmó el contrato. Con `modo_atemporal_activo() == False`, conservar intacto el filtro `p["fin"] >= firmado_en.date()` (las pruebas de firma tardía en modo oficial siguen pasando igual).<br>3) En `reportes.situacion(exp, p, hoy)` y `_en_vigencia_contrato()`: con `modo_atemporal_activo()` encendido, **no marcar `NO_ENTREGO` automáticamente** por fecha pasada (dejar `SIN_REPORTE` disponible para entregar en cualquier momento) y permitir reportar, revisar, evaluar y enviar al CASPEG los meses en orden sin esperar cierre del mes ni usar `reloj.en(...)`. |
| **A1.3** | **Comité sin esperas de días/horas en demo** (`sistema/dictamen/sesiones.py:166-170, 231-266`, `sistema/dictamen/aprobacion.py:282-285`) | Cuando `modo_atemporal_activo()` esté encendido, permitir convocar sesiones ordinarias/extraordinarias sin exigir 3–5 días hábiles de anticipación y permitir registrar el acta sin bloquear porque `ahora < sesion.fecha_hora` (manteniendo la marca de demostración y dejando intacto el bloqueo estricto en producción y pruebas con `modo_atemporal_activo() == False`). |
| **A1.4** | **Convocatorias públicas, Vale de Planta, Cheque PSAHEM y Faltantes ventanilla** (`sistema/convocatorias/models.py:200-211`, `sistema/contrato/models/planta.py:76-89`, `sistema/pagos/cheques.py:226-235`, `sistema/recepcion/servicios.py:1115-1186`) | 1) En `convocatorias/models.py:estado_publico()`: comparar contra `self.cierre_vigente()` (no `self.cierre_recepcion`), para que las convocatorias `fechas_demostracion=True` se muestren abiertas en el portal público de forma atemporal.<br>2) En `ValePlanta.vencido()`, `cheques.registrar_cobro()` y plazo de 5 días hábiles de faltantes en ventanilla: cuando `modo_atemporal_activo()` esté encendido, no bloquear la operación normal por caducidad accidental de reloj en bases persistentes (salvo que un caso de prueba explícito o un vencimiento forzado indique lo contrario). |
| **A1.5** | **Eliminar hacks de reloj en `escenario.py`** (`sistema/nucleo/escenario.py:1000-1008`) | Retirar la necesidad de `reloj.en(fecha_limite_periodo)` en `_validar_reportes()` cuando `modo_atemporal_activo()` está activo, y asegurar que `cargar_inicio` + `avanzar` hasta `cerrada` funcionen en los 6 programas (incluidos los 5 casos de PEG con 12 reportes y 4 ministraciones verificadas) corriendo en la fecha real de hoy (dic 2026 o 2027+) sin tocar `reloj.en`. |

### 2.2 Tareas de scripts específicos por programa (`escenario.py`, `escenario_prueba.py` y `sistema/scripts_prueba/<CLAVE>/`)

1. **Extender hitos granulares en `sistema/nucleo/escenario.py` y `escenario_prueba.py`** (conservando 100 % retrocompatibilidad con los 11 nombres actuales de `ETAPAS` `visita`..`cerrada`):
   - `vale_emitido`: emite el Vale de Planta sin surtirlo (PS y RHF donde aplique), dejando listo el vivero para probar en pantalla.
   - `m1_reportes` (PEG): sube, revisa en Delegación, evalúa en DPF y valida ante el CASPEG los **3 reportes de la ministración 1**, dejando el expediente listo para que el usuario/cliente solicite y pague la **1.ª ministración** a mano en pantalla.
   - `m1_pagada_sin_acuse` (PEG): paga la 1.ª ministración dejando el depósito **pendiente de confirmar en el portal del Guardabosque** (ideal para demostrar el portal en vivo).
   - `m1_remitida` (PSA): emite oficio, instrucción del Comité, solicitud, aceptación de Finanzas y remisión a la Fiduciaria, dejando listo para que el cliente entre con la cuenta `fiduciaria` a emitir y enviar el cheque.
   - `m2_reportes`, `m2_pagada`, `m3_reportes`, `m3_pagada`, `m4_reportes`, `m4_pagada` (PEG): avanzan bloque por bloque (cada uno con sus 3 reportes mensuales + validación CASPEG + pago + confirmación y verificación de acuse).
   - `comprobacion`: registra únicamente el entregable final del programa (en **CC**: tanto `aviso_termino` como `informe_final` FO-PB-509-A; en **MFS**: `bitacora_etf` / `solicitud_auditoria_fsc`; en **PS/RHF**: `aviso_termino`; en **PSA**: `informe_final` con comprobación de gastos; en **PEG**: `evidencia_informe_nucleo`), sin verificar ni cerrar todavía.
   - `verificada`: completa la verificación en campo (o revisión documental en MFS) sin pagar M2 ni cerrar, para demostrar el cálculo proporcional/monto ajustado y el cierre en pantalla.
   - `cierre_ejercicio` (opcional): ejecuta publicación del padrón y envío de informe anual al Comité para demostrar M6 completo.
   - En `casos_inicio/ps.py`: incluir o verificar cobertura explícita de un caso `mantenimiento_navidenas` (Concepto III sin recurso monetario) sin romper pruebas existentes (si los 5 casos actuales están fijos en pruebas de guías, documentar y permitir `cargar --extra` o un flag en el script de PS).

2. **Estructura de carpetas en `sistema/scripts_prueba/`** (se conservan los `.bat` generales de la raíz para retrocompatibilidad y se crean 6 subcarpetas listas para doble clic sin pedir clave de programa):

   | Subcarpeta | Scripts específicos (en orden de ejecución real del programa) |
   | --- | --- |
   | **`scripts_prueba/PEG/`** | `01_cargar.bat`, `02_validacion.bat`, `03_dictamen.bat`, `04_comite_caspeg.bat`, `05_publicar.bat`, `06_notificar.bat`, `07_contrato.bat`, `08_firma_y_credencial.bat`, **`09_m1_tres_reportes_listos.bat`** *(deja listo para pagar M1 a mano)*, `10a_m1_pagar_para_portal.bat` *(deja acuse pendiente en portal)*, `10b_m1_acuse_verificado.bat`, `11_m2_reportes_y_pago.bat`, `12_m3_reportes_y_pago.bat`, `13_m4_reportes_y_pago.bat`, `14_informe_nucleo_y_cierre.bat` |
   | **`scripts_prueba/PS/`** | `01_cargar.bat`, `02_visita_poligono.bat`, `03_validacion.bat`, `04_dictamen.bat`, `05_comite.bat`, `06_publicar.bat`, `07_notificar.bat`, `08_contrato.bat`, `09_firma.bat`, `10a_vale_emitido.bat`, `10b_planta_surtida.bat`, `11_pago_m1.bat`, `12_aviso_y_verificacion.bat`, `13_pago_m2_y_cierre.bat` |
   | **`scripts_prueba/RHF/`** | `01_cargar.bat`, `02_visita_poligono.bat`, `03_validacion.bat`, `04_dictamen.bat`, `05_comite.bat`, `06_publicar.bat`, `07_notificar.bat`, `08_contrato.bat`, `09_firma.bat`, `10a_vale_emitido.bat`, `10b_planta_surtida.bat` *(omite Mod. 1)*, `11_pago_m1.bat`, `12_aviso_y_verificacion.bat`, `13_pago_m2_y_cierre.bat` |
   | **`scripts_prueba/PSA/`** | `01_cargar.bat`, `02_visita_poligono.bat`, `03_validacion.bat`, `04_dictamen.bat`, `05_comite.bat`, `06_publicar.bat`, `07_notificar.bat`, `08_contrato.bat`, `09_firma.bat`, `10a_m1_remitida_fiduciaria.bat`, `10b_m1_cheque_entregado.bat`, `11_informe_y_verificacion.bat`, `12_m2_cheque_y_cierre.bat` |
   | **`scripts_prueba/CC/`** | `01_cargar.bat`, `02_visita_poligono.bat`, `03_validacion.bat`, `04_dictamen.bat`, `05_comite.bat`, `06_publicar.bat`, `07_notificar.bat`, `08_contrato.bat`, `09_firma.bat`, `10_pago_m1.bat` *(100 % si ≤5 ha; 70 % si >5 ha)*, `11_aviso_informe_y_verificacion.bat` *(sube aviso + FO-PB-509-A + verifica)*, `12_pago_m2_y_cierre.bat` |
   | **`scripts_prueba/MFS/`** | `01_cargar.bat`, `02_visita_poligono.bat`, `03_validacion.bat`, `04_dictamen.bat`, `05_comite.bat`, `06_publicar.bat`, `07_notificar.bat`, `08_contrato.bat`, `09_firma_y_pstf.bat`, `10_pago_m1.bat` *(70 % ETF / 50 % FSC)*, `11_entregable_y_revision.bat` *(bitácora ETF / auditoría FSC + revisión)*, `12_pago_m2_y_cierre.bat` |

3. Actualizar `documentacion/4_usuarios/GUIA_DE_LOS_SCRIPTS.md` con las tablas por carpeta y los comandos de ejemplo (la regeneración del PDF queda en Fase 2).

### 2.3 Criterio de «Listo» y pruebas del Agente 1
- `sistema/pruebas/test_demo_atemporal_y_scripts.py` (nueva) en verde:
  - Con `VIGENCIA_PRUEBAS=True` y `PILOTO_SIN_FECHAS=True`, sin usar `reloj.en(...)` en el flujo de avance (tanto simulando hoy = 2026-12-16 como hoy = 2027-03-15):
    - PEG avanza a `m1_reportes` → exactamente 3 reportes validados por CASPEG y 0 pagos; luego `m1_pagada_sin_acuse` → pago 1 emitido y pendiente de confirmar en portal; luego `m2_pagada`, `m3_pagada`, `m4_pagada` y `cerrada` → 12 reportes, 4 pagos verificados, estado `ejercicio_cerrado`.
    - PS y RHF avanzan a `vale_emitido` (vale vigente sin surtir) y `planta` (vale surtido).
    - PSA avanza a `m1_remitida` (estado `remitida_fiduciaria`, sin cheque todavía) y luego a `pagada` (cheque entregado).
    - CC en `comprobacion` tiene tanto `aviso_termino` como `informe_final` (FO-PB-509-A) con archivo.
    - MFS avanza a `comprobacion`, `verificada` y `cerrada` con M1+M2 completas.
  - Con `VIGENCIA_PRUEBAS=False` y `PILOTO_SIN_FECHAS=False` (modo producción): las reglas oficiales de fechas, cierre de convocatoria oficial, anticipación del Comité y firmas tardías de PEG siguen bloqueando exactamente como exigen las ROP.
- Validación con selector:
  - `python herramientas/pruebas_afectadas.py --base $base --explicar`
  - `python herramientas/pruebas_afectadas.py --base $base`
  - `makemigrations --check --dry-run` limpio.

---

## 3. Agente 2 (Computadora 2) · Firmas autógrafas en todos los papeles que requieren firma

**Objetivo:** que ningún documento emitido o firmado por el sistema ni ningún PDF de prueba firmable salga con líneas de firma vacías; todos deben llevar una **firma autógrafa visual ficticia y realista** (trazo SVG determinista por persona/rol + sello institucional donde aplique), y el **contrato firmado** debe reflejar explícitamente todas las firmas de sus partes.

### 3.1 Motor central de firma autógrafa SVG
1. **`sistema/nucleo/firmas_graficas.py` (nuevo):**
   - `firma_autografa_svg(nombre, cargo="", *, semilla=None, ancho=180, alto=54, tinta="#14264f") -> SafeString`:
     - Genera un `<svg>` inline compacto y compatible con WeasyPrint (sin fuentes externas ni `<script>`), determinista a partir de `semilla or nombre` (usando `hashlib.sha256` → `random.Random`): combina iniciales estilizadas y 5–8 curvas Bézier cúbicas fluidas más un trazo inferior de rúbrica, con variación de inclinación y grosor de trazo (`stroke-linecap="round"`), de manera que **cada persona (beneficiario o servidor público) firme siempre de forma consistente y distinta a los demás**.
     - Si `nombre` está vacío, usa un rol descriptivo o devuelve vacío cuando `firmado=False`.
   - `sello_institucional_svg(unidad="PROBOSQUE", fecha=None, leyenda="ESTADO DE MÉXICO", color="#4a2c5a") -> SafeString`:
     - Sello circular institucional compacto en SVG con doble borde, nombre de la unidad y fecha, con ligera rotación determinista (inspirado en `nucleo/documentos_prueba.py:sello()`).
   - `bloque_firma(nombre, cargo, *, unidad="", firmado=True, fecha=None, con_sello=False) -> dict`: devuelve estructura lista para renderizar en `_base_pdf.html` / plantillas.
2. **`sistema/nucleo/templatetags/firmas_tags.py` (nuevo):**
   - `{% load firmas_tags %}`
   - `{% firma_autografa nombre cargo %}` y `{% sello_probosque unidad fecha %}` para uso directo en cualquier plantilla HTML→PDF.
3. **`sistema/plantillas/documentos/_base_pdf.html`:**
   - Añadir reglas CSS limpias (`.firma-bloque`, `.firma-trazo svg`, `.firma-linea`, `.firma-nombre`, `.firma-cargo`, `.sello-svg`) para evitar desbordes o saltos de página partidos (`break-inside: avoid`).

### 3.2 Cobertura completa de los documentos del sistema (16 plantillas + 46 tipos de `Acuse`)

| # | Documento / Plantilla | Generador Python | Quién firma (firma autógrafa SVG a estampar) | Observaciones clave |
| --- | --- | --- | --- | --- |
| **A2.1** | **Todos los `Acuse` (46 tipos)**<br>`nucleo/templates/nucleo/acuse_pdf.html` + `acuse_imprimir.html` | `sistema/nucleo/acuses.py:emitir_acuse` | • **Emisor PROBOSQUE:** `acuse.emitido_por` + su unidad (+ sello institucional).<br>• **Contraparte** (en acuses bilaterales: `recepcion`, `aviso_faltantes_ventanilla`, `constancia_visita*`, `notificacion_*`, `firma_contrato`, `entrega_vale`, `salida_planta`, `entrega_cheque`, `comprobacion`, `acta_verificacion`, `solicitud_*`, `cierre_expediente`): nombre real de la persona beneficiaria / solicitante / representante.<br>• **En `acta_comite`:** bloque de firmas de Presidencia, Secretaría Técnica y vocalías presentes en el acta. | Mantiene intactos los cuadros de e.firma X.509 y sello HMAC-SHA256. Poner nombre y cargo reales bajo cada línea (no texto genérico vacío). |
| **A2.2** | **Solicitud Única generada y Declaratoria**<br>`recepcion/templates/recepcion/pdf/solicitud_generada.html` | `sistema/recepcion/solicitud_pdf.py` | Integrantes del Comisariado (si aplica), persona solicitante / representante legal / Guardabosque, y personal que recibió en Delegación (+ sello de recibido). | Solo si ya existe `expediente` registrado (siempre es así en `solicitud_generada_pdf`). **NO** firmar `solicitud_unica_informativa.html` (es ejemplar público en blanco). |
| **A2.3** | **FO-PB-502 (Registro de información)**<br>`recepcion/templates/recepcion/pdf/fo_pb_502.html` | `sistema/recepcion/solicitud_pdf.py` *(o tag en plantilla)* | **Agregar bloque de firma** (hoy inexistente): persona solicitante / representante y personal de Delegación que recibió. | Usar `{% firma_autografa %}` directo sobre `expediente.solicitante.nombre` y `expediente.registrado_por` para no tocar `recepcion/views.py` (propiedad de Agente 3). |
| **A2.4** | **Dictamen Técnico y Dictamen Jurídico**<br>`dictamen/templates/dictamen/pdf/_base.html` | `sistema/dictamen/documentos.py:emitir_tecnico`, `emitir_juridico` | Quien elabora (`elaboro`) y Vo. Bo. del Titular de la Dirección / Unidad Jurídica (+ sello institucional). | Conserva el sello HMAC-SHA256 existente. |
| **A2.5** | **Documentos de sesión del Comité (Orden del día y Listado propuesto)**<br>`dictamen/templates/dictamen/sesiones/pdf_documento.html` | *(Sin editar `sesiones.py`: usar `{% firma_autografa %}` en plantilla con `sesion`)* | **Agregar bloque de firma** (hoy inexistente): Secretaría Técnica del Comité (+ sello). | Evita tocar `dictamen/sesiones.py` (propiedad de Agente 1). |
| **A2.6** | **Contrato / Convenio + Ejemplar Firmado (CRÍTICO)**<br>`contrato/templates/contrato/contratos/contrato_pdf.html` | `sistema/contrato/contratos.py`, `sistema/contrato/firma.py` | 1) **Corregir bloques de partes** en `contrato_pdf.html`: incluir las 3 columnas de Comisariado (Presidencia, Secretaría, Tesorería + sello del núcleo agrario) cuando es núcleo agrario (`datos/contrato.json:49-55`), Guardabosque + núcleo agrario en PEG, y CONAFOR en PSAHEM fondos concurrentes.<br>2) **Elaborado (`firmado=False`):** lleva firma/visto de elaboración institucional o líneas listas para firma.<br>3) **Nuevo `generar_contrato_firmado_pdf(contrato, firmantes=None)` (`firmado=True`):** genera el PDF oficial del contrato firmado con **firmas autógrafas SVG de TODAS las partes**, fecha/hora de firma, sello institucional PROBOSQUE y —cuando se usó `TipoFirma.ELECTRONICA`— el **cuadro completo de e.firma X.509** (cadena original, serie de certificado y sello RSA-SHA256) estampado en el propio contrato.<br>4) En `contrato/firma.py:registrar_firma()`: conservar la compatibilidad de aceptar `archivo` subido; y si `archivo` es `None` (o se pide generar ejemplar firmado en modo demostración / desde `escenario.py`), generar y guardar automáticamente `generar_contrato_firmado_pdf(contrato)` en `Contrato.archivo_firmado` con su `huella_firma`. | Garantiza que el contrato firmado sea un documento real, completo y con firmas visibles, no 3 líneas de texto plano ni líneas en blanco. |
| **A2.7** | **Vale de Salida de Planta**<br>`contrato/templates/contrato/planta/vale_pdf.html` | `sistema/contrato/planta.py:_contexto_pdf` | Por PROBOSQUE (Delegación emisora + sello) y persona beneficiaria. | — |
| **A2.8** | **Oficio de solicitud de pago**<br>`pagos/templates/pagos/solicitudes/oficio_pdf.html` | `sistema/pagos/solicitudes.py:emitir_oficio` | Titular/personal de la Delegación emisora (+ sello) y recepción del área responsable. | — |
| **A2.9** | **Reporte mensual estándar y Acuse de depósito estándar (BUG DE CONTEXTO + FIRMAS)**<br>`plantillas/documentos/formato_estandar_pdf.html` | `sistema/ejecucion/obligaciones.py:_generar_pdf_reporte_estandar` (L147-170)<br>`sistema/pagos/pagos.py:_generar_pdf_acuse_recepcion` (L327-354) | 1) **Corregir bug existente:** ambos pasaban `titulo`/`folio` en vez de `titulo_doc`/`folio_solicitud` que espera `_base_pdf.html`.<br>2) Pasar `firmado=True` cuando el reporte/acuse ya se emitió por el beneficiario/Guardabosque (estampando firma autógrafa del Guardabosque, del Comisariado en reporte PEG si aplica, y del personal PROBOSQUE cuando ya está verificado).<br>3) Cuando `formato_estandar_pdf.html` se descarga como plantilla vacía desde Expediente Digital (`firmado=False`), conservar líneas en blanco. | Resuelve un defecto real de encabezado vacío + firma ausente en los PDFs generados desde el portal. |
| **A2.10** | **Informe anual de ejecución al Comité**<br>`seguimiento/templates/seguimiento/cierre/informe_pdf.html` | `sistema/seguimiento/cierre.py:enviar_informe` | **Agregar bloque de firma** (hoy inexistente): Titular de la Instancia Ejecutora / Dirección que emite el informe (+ sello). | — |

### 3.3 PDFs de prueba con firma autógrafa (`herramientas/generar_datos_prueba_programas.py`)
- En `herramientas/generar_datos_prueba_programas.py`:
  - Actualizar `pdf_simple()` (o añadir `pdf_firmado(titulo, lineas, firmantes, con_sello=False)`) para reutilizar `sistema/nucleo/documentos_prueba.py` (`rubrica()`, `firmas()`, `sello()`) en todos los documentos de prueba que representan papeles firmados: los 6 `contrato_firmado_*.pdf`, contrato PSTF y carta compromiso MFS, propuesta `FO-PB-520-B`, informes finales `FO-PB-509-A`, avisos de término, minutas, bitácoras, acuses de depósito PEG (`soportes_peg`, L50-69) y evidencia de informe al núcleo agrario.
  - Actualizar `reporte_peg()` (L72-95, WeasyPrint) para incrustar `firma_autografa_svg` del Guardabosque y visto bueno del Comisariado en lugar de `<footer>Firma de prueba · {persona}</footer>`.
  - *(Nota: la regeneración masiva de los binarios de `datos_prueba_programas/` se ejecuta en Fase 2 tras unir A1+A2+A3 para evitar ruido de binarios en commits paralelos, aunque el Agente 2 valida en prueba que el generador produce PDFs con trazos gráficos.)*

### 3.4 Criterio de «Listo» y pruebas del Agente 2
- `sistema/pruebas/test_firmas_autografas_pdf.py` (nueva) en verde:
  - Comprueba determinismo de `firma_autografa_svg` (mismo nombre → mismo SVG; nombres distintos → trazos distintos; sin `<script>`).
  - Comprueba en HTML renderizado y con **`PDF_REAL=1`** (WeasyPrint real, tamaño > 0 y cabecera `%PDF`) que los 16 documentos emitidos/firmados (solicitud, declaratoria, FO-PB-502, DT, DJ, orden del día/listado, acta de Comité, resolución, notificación, contrato firmado autógrafo, contrato firmado con e.firma X.509, vale de planta, oficio de pago, reporte mensual estándar, acuse de depósito estándar, informe anual) contienen `<svg` de firma autógrafa y nombres de firmantes; y que `solicitud_unica_informativa.html` y los formatos estándar vacíos **NO** llevan firma estampada.
  - Comprueba los 2 fixes de contexto (`titulo_doc`/`folio_solicitud`) en reporte estándar y acuse de depósito.
  - Comprueba que `registrar_firma` con `generar_contrato_firmado_pdf` guarda en `Contrato.archivo_firmado` un PDF con firmas autógrafas (y sello X.509 en firma electrónica).
- Validación con selector (`pruebas_afectadas.py --base $base --explicar` y `--base $base`) + `makemigrations --check --dry-run` limpio.

---

## 4. Agente 3 (Computadora 3) · Expediente Digital íntegro, pestaña «Documentos y acuses» y ZIP completo

**Objetivo:** asegurar que **tanto el Expediente Digital / ZIP como la pestaña «Documentos y acuses» y el portal del beneficiario** contengan todos los archivos sustantivos además de los acuses —en particular el **contrato elaborado y el contrato firmado**, **todos los reportes mensuales de PEG**, **todos los entregables de los otros programas**, vales de planta, verificaciones, minutas, incidencias, prórrogas, adendums y comprobantes— clasificados en la carpeta correcta y sin etiquetas engañosas ni duplicados.

### 4.1 Documentos sustantivos a incorporar en `sistema/nucleo/expediente_digital.py` (`arbol_expediente` y `exportar_expediente_zip`)

| Etapa / Carpeta | Documentos nuevos a incluir (además de lo ya existente) | Interna (`para_portal=False`) | Portal (`para_portal=True`) | URL de descarga / fuente |
| --- | --- | --- | --- | --- |
| **01 · Recepción** | • `Solicitud_<PROG>.pdf` *(habilitar también en portal)*<br>• `FO-PB-502` PDF al vuelo *(CC, MFS, PS, RHF, PSA; no PEG)*<br>• `Declaratoria bajo protesta` PDF al vuelo *(CC, PS, RHF, PEG)* | Sí | Sí (`Solicitud`, `FO-PB-502`, `Declaratoria`) | Interna: `recepcion:solicitud_generada_pdf`, `recepcion:fo_pb_502_pdf`<br>Portal: nuevas rutas `portal:solicitud_pdf`, `portal:fo_pb_502_pdf` |
| **02 · Visita técnica y polígono** *(omitida en PEG)* | • `VisitaCampo.minuta` *(si tiene archivo)*<br>• `Poligono.archivo` *(si tiene archivo y no existe ya como `Documento(POLIGONO)`)* | Sí | No *(evidencia interna de campo)* | `recepcion:minuta_visita`, `recepcion:archivo_poligono` |
| **04 · Dictamen y Comité** | • `Acuse(acta_comite)` de la sesión que aprobó/resolvió el expediente *(enlazado desde `resolucion.sesion`)* | Sí | No *(contiene otros folios)* | `nucleo:acuse` |
| **05 · Resultados y Contrato** *(CRÍTICO)* | • **`Contrato.archivo`** («Contrato / Convenio elaborado»)<br>• **`Contrato.archivo_firmado`** («Contrato / Convenio firmado»)<br>• **`Adendum.archivo`** *(MFS, prórrogas formalizadas)* | Sí | Sí (`Contrato.archivo_firmado` y `Adendum.archivo`) | Interna: `contrato:contrato_pdf`, `contrato:firma_archivo`, nueva `seguimiento:archivo_adendum`<br>Portal: nuevas `portal:contrato_firmado`, `portal:adendum_archivo` |
| **06 · Pagos y Vale de Planta** | • **`ValePlanta.archivo`** (PS y RHF salvo Mod. 1)<br>• **`ValePlanta.carta_compromiso`** (vales anticipados) | Sí | Sí (`ValePlanta.archivo` y `carta_compromiso`) | Interna: `contrato:vale_pdf`, `contrato:vale_carta`<br>Portal: nuevas `portal:vale_pdf`, `portal:vale_carta` |
| **07 · Ejecución, reportes y verificación** *(CRÍTICO)* | • Mejorar etiquetas de **`Comprobacion.archivo`** (reportes mensuales de PEG con mes/año y ministración: ej. `Reporte mensual · 2026-03 (Marzo)`, informes finales CC/PSA, bitácora/auditoría MFS, avisos de término PS/RHF/CC, evidencia informe núcleo PEG) para distinguir inequívocamente el **archivo entregado** de su **acuse**.<br>• **`Verificacion.archivo`** *(ya entra en interna; exponer también resumen/acta verificada en portal cuando esté concluida)*<br>• **`Incidencia.archivo`** *(si tiene archivo)*<br>• **Ficha PDF de `RevisionSatelital`** al vuelo *(CC, PS, RHF, PSA cuando exista registro satelital)* | Sí | Sí (`Comprobacion.archivo`, `Verificacion.archivo`) | `ejecucion:archivo`, `ejecucion_portal:archivo`, `ejecucion:verificacion_archivo`, `ejecucion:incidencia_archivo`, nueva `nucleo:revision_satelital_pdf` |
| **08 · Seguimiento, incidencias y cierre** | • `SolicitudPersona.archivo` *(sustitución, desistimiento, fallecimiento)*<br>• `Prorroga.archivo` *(MFS)*<br>• `Requerimiento.deposito_archivo` *(comprobante de reintegro)* | Sí | Sí (`SolicitudPersona.archivo`) | `seguimiento:archivo_solicitud`, `seguimiento_portal:archivo`, nueva `seguimiento:archivo_prorroga`, `seguimiento:archivo_deposito` |

### 4.2 Corrección de los 7 bugs de clasificación, etiquetas y duplicados en `expediente_digital.py`
1. **Bug MFS-ETF (`etiqueta_documento`, L98-102):** dejar de etiquetar `Documento(FORMALIZACION)` con `"contrato"` en el nombre como «Contrato firmado». Mapear por clave/nombre: `contrato_servicios` → «Contrato de servicios técnicos (PSTF)», `carta_compromiso` → «Carta compromiso (PSTF)», `credencial` → «Credencial de Guardabosque». El rótulo «Contrato firmado» queda exclusivo para `Contrato.archivo_firmado`.
2. **`Acuse(tipo="alta_portal")`:** mover de `08_Seguimiento_y_Cierre` → `05_Formalizacion_y_Contrato` (se genera al formalizar el contrato).
3. **`Acuse(tipo="remision_fiduciaria")` (PSAHEM):** mover de `08_Seguimiento_y_Cierre` → `06_Pagos_y_Planta`.
4. **`Acuse(tipo="notificacion_pago")`, `notificacion_omision`, `notificacion_devolucion`:** evaluar sufijo antes de la regla general `"notificacion"` para que `notificacion_pago` vaya a `06_Pagos_y_Planta` y `notificacion_omision`/`notificacion_devolucion` a `08_Seguimiento_y_Cierre` (hoy todas caen en 05).
5. **`Acuse(tipo="acta_verificacion")` y `verificacion_por_aclarar`:** mover de `04_Dictamen_y_Comite` → `07_Ejecucion_y_Verificacion` (hoy caía en 04 por `"acta"`). Deduplicar en el ZIP si `Verificacion.archivo` tiene exactamente la misma huella/archivo que `Acuse(acta_verificacion)`.
6. **`Acuse(tipo="comprobacion")`:** mirar la `Comprobacion` enlazada (`acuse.comprobaciones` / `tipo`): si es `acuse_deposito` → `06_Pagos_y_Planta`; si es `caso_fortuito` → `08_Seguimiento_y_Cierre`; resto → `07_Ejecucion_y_Verificacion` (hoy todos caían en 07).
7. **ZIP e Índice PDF (`exportar_expediente_zip` + `indice_expediente_pdf.html`):** asegurar que cada clase nueva (`contrato`, `contrato_firmado`, `adendum`, `vale`, `carta_compromiso`, `minuta_visita`, `poligono_archivo`, `incidencia`, `solicitud_persona`, `prorroga`, `deposito_reintegro`, `fo_pb_502_pdf`, `declaratoria_pdf`, `satelital_pdf`) se empaquete con el formato de nombre explícito `NOMBREDOC-NUMSOLICITUD.ext` (`D-155`) y se refleje en `00_INDICE_EXPEDIENTE.pdf` con su categoría («Documento» vs «Acuse»).

### 4.3 Unificación de la pestaña «Documentos y acuses» (`sistema/recepcion/views.py` + `pestanas/documentos.html`)
- **Problema crítico actual:** `recepcion/views.py:932-942` y `pestanas/documentos.html` solo pasan `exp.acuses.all` y `exp.documentos.all`. Al abrir un expediente en vivo, el usuario **no ve ahí** el contrato firmado, ni los reportes mensuales de PEG, ni el informe final de CC/PSA, ni la bitácora/auditoría de MFS, ni el aviso de término/verificación de PS/RHF, ni el Vale de Planta.
- **Solución:**
  - En `recepcion/views.py` (bloque `pestana == "documentos"`): construir el contexto llamando a `expediente_digital.arbol_expediente(exp)` y separar de forma clara dos secciones/columnas sin quitar nada existente:
    1. **Documentos del expediente y entregables** (agrupados por etapa o con insignia de etapa: Solicitud/FO-PB-502/Declaratoria, requisitos, polígono/minuta, dictámenes DT/DJ, **contrato elaborado y contrato firmado**, vale de planta, oficio y estado de cuenta, **reportes mensuales PEG / entregables de ejecución**, verificación/incidencia/satelital, solicitudes/prórrogas/adendums/reintegro), todos con botón **Ver** (visor integrado) y **Descargar**.
    2. **Acuses y constancias emitidas** (conservando todos los `Acuse` actuales con su folio y botón Ver/Descargar).
  - Mantener en la cabecera el acceso directo a **Expediente digital completo** y **Descargar ZIP**.

### 4.4 Nuevas rutas de descarga protegidas (con control estricto de permisos)
- `sistema/portal/views.py` y `sistema/portal/urls.py`:
  - `portal:contrato_firmado`, `portal:adendum_archivo`, `portal:vale_pdf`, `portal:vale_carta`, `portal:solicitud_pdf`, `portal:fo_pb_502_pdf` — verificando siempre `_expediente_del_portal(request, folio)` (el beneficiario solo descarga sus propios documentos).
- `sistema/seguimiento/vistas/reasignacion.py` y `sistema/seguimiento/urls.py`:
  - `seguimiento:archivo_adendum` y `seguimiento:archivo_prorroga` — validando `puede_ver_expediente(request.user, exp)`.
- `sistema/nucleo/views.py` y `sistema/nucleo/urls.py`:
  - `nucleo:revision_satelital_pdf` — genera ficha PDF de la última `RevisionSatelital` del expediente usando `plantillas/documentos/revision_satelital_pdf.html`.

### 4.5 Criterio de «Listo» y pruebas del Agente 3
- `sistema/pruebas/test_expediente_digital_completo.py` (nueva) en verde:
  - Matriz en los **6 programas (`CC`, `MFS`, `PS`, `RHF`, `PSA`, `PEG`)** comprobando en `arbol_expediente(exp)`, en el **ZIP descargado** (`zipfile.ZipFile`), en **`pestanas/documentos.html`** (HTTP 200) y en el **portal** (`para_portal=True`):
    - En los 6 programas: aparecen tanto `Contrato.archivo` y `Contrato.archivo_firmado` como los acuses `envio_contrato` y `firma_contrato` en etapa 05.
    - En **PEG**: aparecen los PDFs de los reportes mensuales, los acuses de depósito (en etapa 06, junto con su acuse en etapa 06), la evidencia de informe al núcleo y la credencial de Guardabosque (sin carpeta 02 ni Vale).
    - En **PS y RHF** (salvo Mod. 1): aparecen `ValePlanta.archivo`, `aviso_termino` y `Verificacion.archivo` (sin duplicar `acta_verificacion` en etapa 04).
    - En **MFS**: aparecen el contrato PSTF con su etiqueta correcta (no «Contrato firmado»), el contrato firmado real, `bitacora_etf`/`solicitud_auditoria_fsc`, `Prorroga.archivo` y `Adendum.archivo` con descarga funcional.
    - En **CC y PSA**: aparecen `FO-PB-502`, `informe_final`, `Verificacion.archivo`, `remision_fiduciaria` en etapa 06 (PSA) y ficha satelital cuando existe `RevisionSatelital`.
  - Pruebas de seguridad: las nuevas rutas del portal rechazan expedientes ajenos (403/404) y no filtran `acta_comite`, `VisitaCampo.minuta` ni `Incidencia.archivo` al portal.
  - Pruebas de reclasificación: `alta_portal` (etapa 05), `remision_fiduciaria` (06), `notificacion_pago` (06), `notificacion_omision`/`notificacion_devolucion` (08), `acta_verificacion` (07), `Acuse(acuse_deposito)` (06), `Acuse(caso_fortuito)` (08).
- Validación con selector (`pruebas_afectadas.py --base $base --explicar` y `--base $base`) + `makemigrations --check --dry-run` limpio.

---

## 5. Prompts listos para orquestar (copiar y pegar en cada computadora)

### Prompt · Computadora 1 (Agente 1 · Atemporalidad y scripts por programa)
> Lee `AGENTS.md` y `documentacion/5_seguimiento/PLAN_DEMO_CLIENTE_ATEMPORAL_FIRMAS_EXPEDIENTE_15_DIC.md` (secciones 0, 1 y 2).
> Eres el **Agente 1 (Computadora 1)** del plan `W-79`.
> 1. Ejecuta `git pull origin mejoras-interfaz-procesos`, guarda `$base = git rev-parse HEAD` y fija `$env:FEPI_MAQUINA = "1"`.
> 2. Implementa únicamente las tareas de la **sección 2** (A1.1 a A1.5, hitos granulares en `escenario.py`/`escenario_prueba.py`, carpetas `sistema/scripts_prueba/{CC,MFS,PS,RHF,PSA,PEG}/`, `GUIA_DE_LOS_SCRIPTS.md` y `test_demo_atemporal_y_scripts.py`).
> 3. **Respeta estrictamente la matriz de archivos exclusivos (sección 1.2):** no edites plantillas PDF, `firmas_graficas.py`, `expediente_digital.py`, `pestanas/documentos.html`, `portal/`, `BITACORA.md`, `AVANCE.md` ni `mapa.py`. No crees migraciones Django.
> 4. En `escenario.py:_firma()` usa `getattr(contratos, "generar_contrato_firmado_pdf", None)` con respaldo a `archivo_demo(...)` (Contrato A2→A1).
> 5. Valida con `python herramientas/pruebas_afectadas.py --base $base --explicar` y `--base $base`, verifica `makemigrations --check --dry-run` limpio, documenta tu resultado en `documentacion/5_seguimiento/plan_demo_cliente/AGENTE_1.md` y haz commit solo de tus archivos.

### Prompt · Computadora 2 (Agente 2 · Firmas autógrafas y PDFs firmables)
> Lee `AGENTS.md` y `documentacion/5_seguimiento/PLAN_DEMO_CLIENTE_ATEMPORAL_FIRMAS_EXPEDIENTE_15_DIC.md` (secciones 0, 1 y 3).
> Eres el **Agente 2 (Computadora 2)** del plan `W-79`.
> 1. Ejecuta `git pull origin mejoras-interfaz-procesos`, guarda `$base = git rev-parse HEAD` y fija `$env:FEPI_MAQUINA = "2"`.
> 2. Implementa únicamente las tareas de la **sección 3** (`nucleo/firmas_graficas.py`, `templatetags/firmas_tags.py`, A2.1 a A2.10 incluyendo `contrato.contratos.generar_contrato_firmado_pdf`, los 2 fixes de contexto en `pagos.py` y `obligaciones.py`, firmas en `herramientas/generar_datos_prueba_programas.py` y `test_firmas_autografas_pdf.py`).
> 3. **Respeta estrictamente la matriz de archivos exclusivos (sección 1.2):** no edites `plazos.py`, `escenario.py`, `scripts_prueba/`, `dictamen/sesiones.py`, `expediente_digital.py`, `recepcion/views.py`, `pestanas/documentos.html`, `portal/`, `BITACORA.md`, `AVANCE.md` ni `mapa.py`. No crees migraciones Django ni regeneres todavía los binarios de `datos_prueba_programas/`.
> 4. Valida con `python herramientas/pruebas_afectadas.py --base $base --explicar`, `--base $base` y una corrida con `PDF_REAL=1` de `test_firmas_autografas_pdf.py`, verifica `makemigrations --check --dry-run` limpio, documenta tu resultado en `documentacion/5_seguimiento/plan_demo_cliente/AGENTE_2.md` y haz commit solo de tus archivos.

### Prompt · Computadora 3 (Agente 3 · Expediente Digital, pestaña Documentos y ZIP)
> Lee `AGENTS.md` y `documentacion/5_seguimiento/PLAN_DEMO_CLIENTE_ATEMPORAL_FIRMAS_EXPEDIENTE_15_DIC.md` (secciones 0, 1 y 4).
> Eres el **Agente 3 (Computadora 3)** del plan `W-79`.
> 1. Ejecuta `git pull origin mejoras-interfaz-procesos`, guarda `$base = git rev-parse HEAD` y fija `$env:FEPI_MAQUINA = "3"`.
> 2. Implementa únicamente las tareas de la **sección 4** (`nucleo/expediente_digital.py`, vistas/plantilla de expediente digital y ficha satelital, `recepcion/views.py` bloque pestaña documentos + `pestanas/documentos.html`, nuevas descargas en `portal/` y `seguimiento/vistas/reasignacion.py`, y `test_expediente_digital_completo.py`).
> 3. **Respeta estrictamente la matriz de archivos exclusivos (sección 1.2):** no edites `plazos.py`, `escenario.py`, `scripts_prueba/`, plantillas PDF de firmas, `contrato/`, `pagos/`, `BITACORA.md`, `AVANCE.md` ni `mapa.py`. No crees migraciones Django.
> 4. Valida con `python herramientas/pruebas_afectadas.py --base $base --explicar` y `--base $base`, verifica `makemigrations --check --dry-run` limpio, documenta tu resultado en `documentacion/5_seguimiento/plan_demo_cliente/AGENTE_3.md` y haz commit solo de tus archivos.

---

## 6. Fase 2 · Integración, verificación en vivo con el cliente y cierre (Orquestador)

Cuando los 3 agentes hayan terminado sus commits (sin conflictos por diseño):

1. **Integración en orden limpio** (sobre `mejoras-interfaz-procesos`):
   - Integrar **Agente 2** → **Agente 3** → **Agente 1** (`git pull --rebase` o merge limpio).
   - Confirmar que el Contrato A2→A1 quedó activo: en `escenario.py:_firma()`, al avanzar a `firmada` el campo `Contrato.archivo_firmado` recibe el PDF completo con firmas autógrafas generado por `generar_contrato_firmado_pdf(contrato)` y aparece de inmediato en la etapa 05 del Expediente Digital, en la pestaña «Documentos y acuses» y en el portal.
2. **Regeneración de artefactos de prueba y guías:**
   - Regenerar `datos_prueba_programas/` con `herramientas/generar_datos_prueba_programas.py` (ahora todos los PDFs firmables de prueba llevan rúbrica autógrafa).
   - Regenerar `documentacion/4_usuarios/GUIA_DE_LOS_SCRIPTS.pdf` con `herramientas/md_a_pdf.py`.
   - Actualizar `herramientas/impacto/mapa.py` si las rutas nuevas (`nucleo/firmas_graficas.py`, `scripts_prueba/*`, `test_firmas_autografas_pdf.py`, `test_expediente_digital_completo.py`, `test_demo_atemporal_y_scripts.py`) necesitan regla explícita.
3. **Verificación automatizada integrada:**
   - Correr `python herramientas/pruebas_afectadas.py --base <sha_base_w79> --explicar` y `--base <sha_base_w79>`.
   - Correr con `-e PDF_REAL=1`: `test_firmas_autografas_pdf.py`, `test_expediente_digital_completo.py`, `test_demo_atemporal_y_scripts.py`, `test_nucleo_escenario_cierre.py` y `e2e/test_guia_*.py`.
   - Confirmar `makemigrations --check --dry-run` limpio.
4. **Ensayo de demostración en vivo (guión para el cliente):**
   - Levantar base limpia: `docker compose down -v` y `docker compose up --build` (con `DEMO_ESCENARIO=por_programa`, `CARGAR_DEMO=1`, `VIGENCIA_PRUEBAS=1`, `PILOTO_SIN_FECHAS=1`).
   - **PEG:** ejecutar `scripts_prueba/PEG/01_cargar.bat` … `09_m1_tres_reportes_listos.bat` (sin mover el reloj) → entrar como Dirección/Finanzas para pagar la 1.ª ministración en vivo → entrar al portal del Guardabosque a confirmar el depósito → correr `11` a `14` hasta `ejercicio_cerrado`.
   - **PS, RHF, PSA, CC, MFS:** probar los hitos clave (`vale_emitido`, `m1_remitida`, `aviso_informe_y_verificacion`, `entregable_y_revision`) hasta el cierre.
   - **Inspección visual de firmas y Expediente Digital:** abrir en pantalla la pestaña «Documentos y acuses», el Expediente Digital, el portal del beneficiario y el ZIP descargado de un caso cerrado por programa; comprobar que aparecen **todos los acuses + contrato elaborado + contrato firmado + reportes mensuales PEG / entregables de cada programa + vales + verificaciones**, y que cada documento emitido/firmado muestra su firma autógrafa legible.
5. **Cierre documental (un solo commit del integrador):**
   - Registrar en `BITACORA.md` las decisiones aplicadas (`D-170` a `D-173`) y los problemas corregidos (`P-198+`), actualizar `AVANCE.md` y marcar `W-79` como «Hecho» en `AGENTS.md`.
