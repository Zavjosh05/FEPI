# Plan W-79 · Reporte Agente 2 (Firmas autógrafas SVG y PDFs firmables)

- **Alcance ejecutado:** Sección 3 del plan `PLAN_DEMO_CLIENTE_ATEMPORAL_FIRMAS_EXPEDIENTE_15_DIC.md` (motor central `firmas_graficas.py`, `firmas_tags.py`, CSS en `_base_pdf.html`, cobertura A2.1 a A2.10, contrato firmado A2→A1, fixes de contexto en reporte estándar y acuse de depósito, firmas en `herramientas/generar_datos_prueba_programas.py` y suite `test_firmas_autografas_pdf.py`).
- **Migraciones Django:** Ninguna (0 archivos de migración creados o modificados).
- **Binarios `datos_prueba_programas/`:** Sin regenerar (reservado para Fase 2).

## Cambios realizados

1. **Motor central de firma autógrafa SVG y etiquetas de plantilla (3.1)**
   - `sistema/nucleo/firmas_graficas.py` (nuevo): `firma_autografa_svg()` (trazos Bézier cúbicos deterministas + rúbrica inferior, sin `<script>` ni fuentes externas, operable con o sin Django), `sello_institucional_svg()` (sello circular con rotación determinista) y `bloque_firma()`.
   - `sistema/nucleo/templatetags/firmas_tags.py` (nuevo): etiquetas `{% firma_autografa %}` y `{% sello_probosque %}`.
   - `sistema/plantillas/documentos/_base_pdf.html`: reglas CSS para `.firma-bloque`, `.firma-trazo`, `.firma-linea`, `.firma-nombre`, `.firma-cargo`, `.firma-unidad` y `.sello-svg` con `break-inside: avoid`.

2. **Cobertura completa de documentos del sistema (A2.1 a A2.10)**
   - **A2.1 (`nucleo/acuses.py`, `acuse_pdf.html`, `acuse_imprimir.html`):** firmas autógrafas y sello institucional del emisor PROBOSQUE, contraparte en acuses bilaterales y bloque de Presidencia, Secretaría Técnica y vocalías en `acta_comite`, conservando intactos los cuadros de e.firma X.509 y sello HMAC-SHA256.
   - **A2.2 (`recepcion/templates/recepcion/pdf/solicitud_generada.html`):** firmas del Comisariado (si aplica), persona solicitante / Guardabosque y personal receptor en Delegación con sello de recibido (`solicitud_unica_informativa.html` se conserva en blanco).
   - **A2.3 (`recepcion/templates/recepcion/pdf/fo_pb_502.html`):** bloque de firmas de solicitante y personal receptor de Delegación con sello (sin tocar `recepcion/views.py`).
   - **A2.4 (`dictamen/templates/dictamen/pdf/_base.html`):** firmas autógrafas de quien elabora y Vo. Bo. titular con sello institucional, conservando el sello HMAC-SHA256.
   - **A2.5 (`dictamen/templates/dictamen/sesiones/pdf_documento.html`):** bloque de firma de la Secretaría Técnica y sello del Comité (sin tocar `dictamen/sesiones.py`).
   - **A2.6 (`contrato/templates/contrato/contratos/contrato_pdf.html`, `contrato/contratos.py`, `contrato/firma.py`):**
     - Bloques de partes completos: Comisariado en 3 columnas (Presidencia, Secretaría, Tesorería) + sello del núcleo agrario, Guardabosque + núcleo en PEG, y CONAFOR en convenios de fondos concurrentes.
     - Nuevo `contrato.contratos.generar_contrato_firmado_pdf(contrato, *, firmantes=None, fecha_firma=None, efirma_bloque=None) -> ContentFile` que emite el ejemplar formalizado con firmas autógrafas SVG de todas las partes, sello PROBOSQUE y cuadro e.firma X.509 cuando corresponde.
     - `contrato.firma.registrar_firma()` mantiene compatibilidad total con `archivo` subido y genera automáticamente el ejemplar firmado mediante `generar_contrato_firmado_pdf()` cuando `archivo is None`.
   - **A2.7 (`contrato/templates/contrato/planta/vale_pdf.html`):** firmas autógrafas de PROBOSQUE (Delegación emisora + sello) y persona beneficiaria.
   - **A2.8 (`pagos/solicitudes.py`, `pagos/templates/pagos/solicitudes/oficio_pdf.html`):** firmas de Delegación emisora (+ sello) y recepción del área responsable.
   - **A2.9 (`ejecucion/obligaciones.py`, `pagos/pagos.py`, `plantillas/documentos/formato_estandar_pdf.html`):** corregido el bug de contexto (`titulo_doc`, `folio_solicitud`, `folio_documento`, `unidad_emisora`) y añadidas firmas autógrafas cuando `firmado=True`, conservando líneas en blanco cuando `firmado=False`.
   - **A2.10 (`seguimiento/templates/seguimiento/cierre/informe_pdf.html`):** agregado bloque de firma de Titular / Instancia Ejecutora con sello institucional.

3. **PDFs de prueba firmables y pruebas (3.3 y 3.4)**
   - `herramientas/generar_datos_prueba_programas.py`: añadido `pdf_firmado()` (reutilizando `nucleo/documentos_prueba.py`) para contratos, minutas, informes, avisos, propuestas, bitácoras y soportes PEG; actualizado `reporte_peg()` para incrustar `firma_autografa_svg` del Guardabosque y Vo. Bo. del Comisariado.
   - `sistema/pruebas/test_firmas_autografas_pdf.py`: nueva suite cubriendo determinismo, seguridad SVG, plantillas vacías vs firmadas, los documentos emitidos, fixes A2.9, `generar_contrato_firmado_pdf` y `generar_datos_prueba_programas.py`.

## Verificación
- Compilación sintáctica (`python3 -m py_compile`) sin errores en todos los archivos Python.
- Prueba real con `WeasyPrint 70.0` + `pypdf 7.2.0` en el entorno de generación validando `firma_autografa_svg`, `sello_institucional_svg`, `pdf_firmado` y `reporte_peg` (cabecera `%PDF`, tamaño > 0, sin `<script>`).
- *Nota de entorno:* Ejecutar localmente en Docker las pruebas con Django/PostGIS:
  - `docker compose exec -e PDF_REAL=1 web pytest sistema/pruebas/test_firmas_autografas_pdf.py`
  - `python herramientas/pruebas_afectadas.py --base <sha_base>`
  - `docker compose exec web python manage.py makemigrations --check --dry-run`
