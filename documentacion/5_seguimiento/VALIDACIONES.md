# Inventario de validaciones del sistema (Punto 8 · Paso 16)

Este documento reúne los campos de cada formulario oficial y operativo del sistema de programas 2026 de PROBOSQUE,
con su tipo, longitud máxima, formato normativo, obligatoriedad, condición de aplicación y fundamento en las Reglas de
Operación (ROP). El servidor aplica todas las validaciones; las del navegador son únicamente ayuda temprana.

## 1. Registro de solicitud (`FO-PB-501-A`, `FO-PB-501-B`, `FO-PB-502`, `SOLICITUD-PEG`)

| Sección | Campo | Tipo y longitud | Formato / regla | Obligatorio | Condición / Fundamento ROP |
| --- | --- | --- | --- | --- | --- |
| Programa | `ejercicio` | FK entero | Ejercicio activo con reglas cargadas y en periodo vigente | Sí | ROP 8.1.3 / D-47 |
| Programa | `tipo_persona` | FK entero | Seleccionable para el programa (en PEG no se elige `guardabosque`) | Sí | ROP 8.1.1.1 / `tipos_persona_seleccionables` |
| Programa | `modalidad` | FK entero | Modalidad vigente y seleccionable del ejercicio | Según programa | CC, PS, RHF, PSA, MFS |
| Programa | `es_refrendo` | Booleano | Solo en programas que admiten refrendo/ratificación (no en MFS) | No | ROP 8.1.1.1 / Paso 07 |
| Solicitante | `solicitante_nombre` | Texto (`max_length=250`) | Nombre completo o denominación | Sí | FO-PB-501 / FO-PB-502 |
| Solicitante | `curp` | Texto (18 caracteres) | Estructura RENAPO + dígito verificador (`nucleo/curp.py`, sexo `H`/`M`/`X`, 33 entidades incl. `NE`) | Según tipo persona | FO-PB-501 / FO-PB-502 / Paso 10 |
| Solicitante | `rfc` | Texto (12 o 13 caracteres) | `RE_RFC_FISICA` (13) o `RE_RFC_MORAL` (12) | Condicional | FO-PB-502 |
| Solicitante | `telefono` | Texto (`max_length=40`) | 10 dígitos numéricos cuando se captura | Sí en estricto | FO-PB-502 |
| Solicitante | `correo` | Correo (`max_length=120`) | `RE_CORREO` | Sí para avisos electrónicos | FO-PB-502 / R-1 |
| Solicitante | `grupos_prioritarios` | Lista de claves | Claves del catálogo del formato (`FO-PB-501-A`: 7; `FO-PB-501-B`: 8); «Ninguno» excluyente | Sí (al menos 1) | FO-PB-501-A I.4 / FO-PB-501-B I.4 / Paso 09 |
| Domicilio (502) | `dom_calle`, `dom_num_ext`, `dom_colonia`, `dom_localidad`, `dom_municipio` | Texto (`max_length=120`) | Sin vacíos en los obligatorios | Sí en estricto | FO-PB-502 |
| Domicilio (502) | `dom_num_int` | Texto (`max_length=30`) | **Opcional**; si va vacío el FO-PB-502 imprime `S/N` | No | DEC-2 / Paso 08 |
| Domicilio (502) | `dom_cp` | Texto (5 dígitos) | `^\d{5}$` | Sí en estricto | FO-PB-502 |
| Predio | `municipio` | FK entero | Debe pertenecer a la Delegación del usuario que registra | Sí | ROP 8.1.3 / Paso 04 |
| Predio | `nombre_predio` | Texto (`max_length=200`) | Denominación del predio | Sí | FO-PB-501 II |
| Predio | `localidad` | Texto (`max_length=160`) | Localidad o ejido | Sí | FO-PB-501 II |
| Predio | `superficie_solicitada_ha` | Decimal (hasta 4 decimales) | Mayor a 0; dentro de `[minima_ha, maxima_ha]` según programa/concepto/FSC (`CC` 1–200, `PS` 0.5/1–150, `RHF` ≥0.5, `PSA` 20–300/400/450, `MFS` ETF >7) | Si `usa_superficie` | ROP 7.2 / Paso 11 |
| Prestador RFN | `psf_*` | Texto / año entero | Libro, tipo, volumen, número, año; obligatorio en modalidades con RFN (MFS-ETF, RHF) | Condicional | FO-PB-501-B / ROP |
| Guardabosque | `beneficiaria_nombre`, `beneficiaria_curp` | Texto / CURP 18 | Mayor de edad, radicar en área de influencia; sexo/edad derivados de CURP | Obligatorio en PEG | ROP PEG 8.1.1.2 b) |
| Documentos | `doc_archivo_<CLAVE>` | Archivo digital | Extensión y firma de contenido (`nucleo/archivos.py`, D-68), tamaño > 0, vigencia regulada en comprobantes, dimensiones 160×200 JPG en foto PEG | Según casillas activas | FO-PB-501-A/B sec. IV / Paso 12 |
| Polígono | `poligono_predio_archivo` / `MFS-REQ-17` | `.geojson`, `.kml`, `.zip` (SHP) | Contenido válido, geometría válida sin autocruces, dentro del municipio/Delegación, superficie ≥ mínimo | Obligatorio MFS-ETF; opcional demás | DEC-4 / Paso 13 |
| e.firma | `firma_cer`, `firma_key`, `firma_contrasena` | X.509 `.cer`/`.key` | Los tres juntos si se adjunta uno; vigencia X.509, `KeyUsage`, AC de confianza y cotejo RFC/CURP | Opcional | D-51 / D-52 |

## 2. Otros módulos del sistema

| Módulo | Formularios / endpoints | Validaciones en servidor |
| --- | --- | --- |
| Recepción (`recepcion/`) | Revisión de requisito, validación Dirección, notificación, cambio de estado, visita técnica, polígono | Unidad y acceso al expediente, estados permitidos, motivo obligatorio en rechazos/cambios, vigencia de documentos, formato/contenido de archivos (`D-68`). |
| Dictamen (`dictamen/`) | Dictamen técnico, dictamen jurídico, sesión del Comité, acta, acuerdos, bajas y reasignaciones | Perfil del expediente, lista de verificación completa, techo presupuestal, fecha de acta ≥ fecha de sesión, motivo en ajustes manuales. |
| Contrato y Pagos (`contrato/`, `pagos/`) | Emisión/firma de contrato, solicitud y comprobación de ministraciones, vales de planta | Estados previos aprobados, e.firma local con cotejo RFC/CURP, montos y porcentajes de ministración exactos según ROP. |
| Ejecución y Seguimiento (`ejecucion/`, `seguimiento/`) | Verificación en campo, revisión satelital, reportes periódicos, sanciones/bajas, cierre del ejercicio | Superficie y sobrevivencia en rango, formatos de evidencia, transiciones de sanción/cancelación con motivo, cierre atómico con sustitución de dummy 2026. |
| Portal (`portal/`) | Consulta por folio y código, alta de cuenta, acceso a acuses | Sin enumeración ni datos personales en URL; acceso restringido exclusivamente a expedientes propios. |
| Administración (`nucleo/`, `convocatorias/`) | Usuarios, departamentos, roles, programas, convocatorias, documentos y bloques | Solo rol `administrador`; contraseñas con validadores Django; saneamiento XSS en Markdown de bloques; no eliminar programas con solicitudes; reglas cargadas antes de abrir recepción. |

## 3. Garantías transversales de robustez

- Ninguna ruta POST ni fragmento HTMX parcial debe devolver HTTP 500 ante cuerpos vacíos, identificadores no numéricos,
  textos largos (10 000 caracteres), fechas imposibles, decimales con coma, archivos vacíos/falsos ni cargas HTML/JS.
- Verificado automáticamente por `sistema/pruebas/test_nucleo_robustez_formularios.py`.
