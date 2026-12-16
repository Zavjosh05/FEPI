# Entrega Agente 3 — Plan W-79 (Sección 4)
## Expediente Digital íntegro, pestaña «Documentos y acuses», ZIP y descargas del portal

### Resumen de cambios implementados

1. **Corrección de los 7 bugs de clasificación y etiquetado (`sistema/nucleo/expediente_digital.py`)**:
   - `etiqueta_documento`: los documentos `TipoDocumento.FORMALIZACION` ya no se etiquetan erróneamente como «Contrato firmado»; distinguen `contrato_servicios` («Contrato de servicios técnicos (PSTF)»), `carta_compromiso` («Carta compromiso (PSTF)»), `credencial` («Credencial de Guardabosque») y respaldo «Documento de formalización».
   - Reclasificación de acuses en `_etapa_de_acuse`:
     - `alta_portal` → `05_Formalizacion_y_Contrato` (excluido del portal).
     - `remision_fiduciaria` y `notificacion_pago` → `06_Pagos_y_Planta`.
     - `notificacion_omision` y `notificacion_devolucion` → `08_Seguimiento_y_Cierre`.
     - `acta_verificacion` y `verificacion_por_aclarar` → `07_Ejecucion_y_Verificacion`.
     - `Acuse(tipo="comprobacion")` ruteado dinámicamente según `Comprobacion.tipo` (`acuse_deposito` → `06`, `caso_fortuito` → `08`, resto → `07`).
   - Deduplicación en ZIP de `Verificacion.archivo` cuando su huella SHA-256 coincide con `Acuse(tipo="acta_verificacion")`.
   - Etiqueta legible de reportes mensuales PEG (`Reporte mensual · YYYY-MM (Mes)`).

2. **Integración de todos los documentos sustantivos al árbol, Índice PDF y ZIP (`expediente_digital.py`, `indice_expediente_pdf.html`, `expediente_digital.html`)**:
   - Etapa `01`: `solicitud_pdf`, `fo_pb_502_pdf` (programas distintos de PEG) y `declaratoria_pdf` (`CC, PS, RHF, PEG`).
   - Etapa `02`: `minuta_visita` (`VisitaCampo.minuta`, interno) y `poligono_archivo` (`Poligono.archivo`, interno si no existe `Documento(POLIGONO)`).
   - Etapa `04`: `acta_comite` (`SesionComite.archivo_acta`, interno).
   - Etapa `05`: `contrato` (borrador PDF, interno), `contrato_firmado` (`Contrato.archivo_firmado`, interno + portal) y `adendum` (`Adendum.archivo`, interno + portal).
   - Etapa `06`: `vale` (PDF del Vale de Planta, interno + portal) y `carta_compromiso` (PDF carta compromiso de planta, interno + portal).
   - Etapa `07`: `comprobacion` (entregables y reportes mensuales PEG), `verificacion` (`Verificacion.archivo`, interno + portal), `incidencia` (`Incidencia.archivo`, interno) y `satelital_pdf` (ficha PDF de `RevisionSatelital`, interno).
   - Etapa `08`: `solicitud_persona` (`SolicitudPersona.archivo`, interno + portal), `prorroga` (`Prorroga.archivo`, interno) y `deposito_reintegro` (`RequerimientoReintegro.archivo_deposito`, interno).
   - Columna `Categoría` (`Documento` vs `Acuse`) en `expediente_digital.html` y `indice_expediente_pdf.html`.

3. **Unificación de la pestaña «Documentos y acuses» (`sistema/recepcion/views.py`, `sistema/recepcion/templates/recepcion/pestanas/documentos.html`)**:
   - Solo se editó el bloque `if pestana == "documentos":` en `recepcion/views.py`.
   - Se incorporó la barra superior con enlaces directos a **Ver expediente por etapas** y **Descargar ZIP**, y la tabla unificada `#tabla-documentos` que muestra todos los documentos sustantivos y entregables por etapa, separada de `#tabla-acuses` (acuses y constancias selladas).

4. **Nuevas rutas protegidas y ficha PDF satelital**:
   - `sistema/plantillas/documentos/revision_satelital_pdf.html` + `sistema/ejecucion/satelital.py` (`render_ficha_satelital_html`, `generar_ficha_satelital_pdf`).
   - `nucleo:revision_satelital_pdf` (`expediente/<folio>/digital/satelital/`), protegida con `@login_required` y `puede_ver_expediente`.
   - `seguimiento:archivo_adendum` y `seguimiento:archivo_prorroga`, protegidas con `expediente_visible`.
   - `portal:contrato_firmado`, `portal:adendum_archivo`, `portal:vale_pdf`, `portal:vale_carta`, `portal:solicitud_pdf` (soporta `?solo_declaratoria=1`), `portal:fo_pb_502_pdf`, `portal:verificacion_archivo` y `portal:solicitud_persona_archivo`, todas protegidas con `_expediente_permitido` (devuelven 404 para expedientes ajenos).

5. **Pruebas (`sistema/pruebas/test_expediente_digital_completo.py`)**:
   - Cobertura de la matriz de 6 programas (`CC, MFS, PS, RHF, PSA, PEG`), 7 correcciones de clasificación, pestaña unificada, rutas internas y aislamiento de seguridad en portal.

### Reglas verificadas
- **Cero migraciones Django** (ningún `models.py` ni `migrations/` modificado).
- **Alcance estricto**: únicamente archivos editables y nuevos autorizados para Agente 3, sin solapamiento con Agente 1 ni Agente 2.
