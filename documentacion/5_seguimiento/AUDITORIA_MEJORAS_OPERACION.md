# Informe de auditoría · Mejoras de operación (Paso 31)

**Sistema de programas de PROBOSQUE · rama `mejoras-operacion` · 8 de diciembre de 2026 · bitácora `W-47`, `D-108`**

Este documento registra la ejecución completa de la tarea de auditoría definida en
[`TAREA_AUDITORIA_MEJORAS.md`](TAREA_AUDITORIA_MEJORAS.md) (Paso 31 de [`PLAN_MEJORAS_OPERACION.md`](PLAN_MEJORAS_OPERACION.md))
sobre los Pasos 00 a 30 (`7aee20d` a `7091490`), bajo las decisiones aprobadas `DEC-1` a `DEC-9` (`D-69` a `D-77`).
Los insumos `I-1` a `I-7` no fueron entregados por el cliente; en su lugar se auditaron los formatos estándar y supuestos
configurables previstos en la sección 3.2 del plan.

## Dictamen ejecutivo

- **Segunda auditoría (misma fecha, por la tarde):** verificación independiente con cuatro hallazgos más (`AU-13` a `AU-16`), corregidos o vigilados; batería final **937 / 937** en verde. Ver la [sección 8](#8-segunda-auditoría-independiente-8-dic-2026-tarde).
- **Cumplimiento funcional:** **28 / 28 puntos en estado «Cumple»**.
- **Hallazgos detectados y corregidos:** **12 hallazgos (`AU-01` a `AU-12`, bitácora `P-49` a `P-59`)** — 5 bloqueantes, 5 mayores y 2 menores —, **todos corregidos**, con prueba de regresión y en commits independientes (`c7c7fc2` a `5d4df25`). **0 hallazgos bloqueantes o mayores abiertos.**
- **Flujos completos por programa:** **6 / 6 programas (`CC`, `MFS`, `PS`, `RHF`, `PSA`, `PEG`)** con datos regenerados en `datos_prueba_programas/` (**210 archivos + 6 guías PDF** de 15 tramos), validados contra el formulario real (`MODO=validar` 6/6) y automatizados con Playwright (`6 / 6` en verde, **60 capturas** en `capturas_auditoria/`).
- **Batería de pruebas y migraciones:** ver sección 4 (resultados de corrida diurna con fecha y hora).
- **Documentación y persistencia:** actualizadas al cierre (`modelo_datos.md`/`.mmd` con 78 tablas en 9 áreas, `Diseno_capa_de_persistencia.pdf`, `Modelo_relacional.html`, `modelo.json` con Módulo 8 `HU-8.1`–`HU-8.11`, propuesta PDF de 29 páginas sin tocar `original/`, `CAMBIOS_HU.md`, `sistema/README.md`, `GUIA_DE_INICIO.md`, `MANUAL_DE_USUARIO.md`, `PREGUNTAS_PENDIENTES_PROBOSQUE.md`/`.pdf` y `datos_prueba_programas/README.md`).

---

## 1. Auditoría punto por punto (Puntos 1 a 28)

Cada punto se verificó ejecutando sus pruebas automatizadas, comprobando el comportamiento real en navegador (Playwright y vistas móviles/escritorio) y guardando evidencia en `documentacion/5_seguimiento/capturas_auditoria/`.

| Punto | Paso(s) | Qué se comprobó | Resultado | Pruebas automatizadas | Evidencia / capturas |
| --- | --- | --- | --- | --- | --- |
| 1 | 05, 06 | Convocatorias vigentes resaltadas sin sesión con requisitos, formatos y enlaces oficiales (`31/31` HTTP 206 tras `AU-03`); histórico secundario 2019–2026 con dummy 2026 marcado solo en estadísticas | **Cumple** | `test_hu_8_1.py`, `test_hu_8_2.py`, `verificar_enlaces_convocatorias.py` | `01_portada_convocatorias_publicas.png`, `01_ficha_convocatoria_*.png`, `01_historico_programas.png` |
| 2 | 07 | Seguimiento de años anteriores: procede y no procede por programa (refrendos CC/RHF/PSA, mantenimiento PS 3 años, no refrendo MFS / mantenimiento FSC, ratificación PEG) | **Cumple** | `test_hu_1_1.py` (`test_hu_1_1_refrendo_*`), `test_flujo_completo_*.py` (tramo 15) | `datos_prueba_programas/*/antecedentes/` y `test_flujo_completo_*.py` |
| 3 | 09 | Selección múltiple de grupos prioritarios, «Ninguno» excluyente y catálogo por formato (7 en FO-PB-501-A, 8 en FO-PB-501-B con casillas separadas) | **Cumple** | `test_hu_1_1.py` (`varios_grupos`, `ninguno_es_excluyente`, `grupos_del_formato_b`) | `test_flujo_completo_{cc,mfs}.py` (tramo 6) |
| 4 | 12 | Solo documentos por subir, numeración y casillas separadas de sección IV de FO-PB-501-A y 501-B activadas por perfil; documentos del sistema aparte (corregido `AU-12` en validación) | **Cumple** | `test_hu_1_1.py` (`documentos_formato_*`, `no_pide_lo_que_genera_el_sistema`, `casillas_separadas`), `test_hu_1_4.py` | `datos_prueba_programas/*/01_registro/` y `10_validacion_comentarios_*.png` |
| 5 | 08 | Número interior opcional; FO-PB-502 imprime «S/N» cuando se omite | **Cumple** | `test_hu_1_1.py` (`numero_interior_opcional`, `fo_pb_502_imprime_sn`) | `test_flujo_completo_*.py` (tramo 6) |
| 6 | 04 | Municipio de otra Delegación muestra leyenda con la Delegación que corresponde y bloquea el registro; polígono fuera de jurisdicción bloqueado | **Cumple** | `test_hu_1_1.py` (`municipio_de_otra_delegacion`, `poligono_fuera_de_la_delegacion`) | `02_delegacion_ajena_bloqueo_*.png` (6 programas) |
| 7 | 11 | Superficie bajo el mínimo del programa o fuera de rango del concepto (CC 1 ha, MFS ETF rango, PS Concepto I 1 ha, RHF 0.5 ha, PSA 20–400/450 ha) con error inmediato y bloqueo | **Cumple** | `test_hu_1_1.py` (`superficie_menor_al_minimo_*`), `test_flujo_completo_*.py` (tramo 3) | `test_flujo_completo_{cc,mfs,ps,rhf,psa}.py` |
| 8 | 16 | Ninguna ruta POST devuelve HTTP 500 con datos malformados (corregido `AU-04` en programación); validaciones de CURP, RFC, CP, teléfono, correo, fechas y decimales documentadas en `VALIDACIONES.md` | **Cumple** | `test_nucleo_robustez_formularios.py`, `test_hu_8_10.py` | `VALIDACIONES.md` y pruebas negativas (`texto_largo.txt`, `documento_vacio.pdf`, `pdf_falso.pdf`) |
| 9 | 15 | Aviso flotante con lista de errores, foco y marca en el primer campo inválido y apertura de su pestaña (corregido duplicado `.alert-danger` en `AU-07`) | **Cumple** | `test_nucleo_mensajes_flotantes.py`, `e2e/test_recorrido_tropiezos_s2.py` | `e2e/test_recorrido_hu_1_1_visor.py` y `test_recorridos.py` |
| 10 | 14 | Visor modal de PDF, imagen y polígono antes y después de enviar; 403 sin permiso y modal oculto en vistas públicas (`AU-08`) | **Cumple** | `e2e/test_recorrido_hu_1_1_visor.py`, `test_hu_3_1.py` | `e2e/test_recorrido_hu_1_1_visor.py` |
| 11 | 10 | Sugerencias de fecha de nacimiento, sexo y entidad desde CURP sin sobrescribir captura manual; alerta si no coinciden iniciales | **Cumple** | `test_nucleo_curp.py`, `test_flujo_completo_*.py` (tramo 5) | `test_flujo_completo_*.py` |
| 12 | 03 | Un solo folio visible en pantallas, PDF y portal (cero `PRED-` visibles); búsqueda por folio de solicitud y folios anteriores en formatos | **Cumple** | `test_hu_1_1.py` (`un_solo_folio_visible`), `test_hu_8_8.py` | `08_acuse_recepcion_*.png`, `15_expediente_digital_*.png` |
| 13 | 19, 20 | Interfaz móvil (375 px) para técnico (`/campo/`: solo sus visitas, mapa, puntos, coordenadas, fotos, GeoJSON/KML/SHP, Constancia PDF) y verificador (`/verificacion/`: solo sus verificaciones, evidencia, Acta PDF); permisos endurecidos en `AU-10` | **Cumple** | `test_hu_8_6.py`, `test_hu_8_7.py`, `test_nucleo_flujo_m3_m5.py`, `test_nucleo_flujo_m4_m6.py` | `09_campo_movil_*.png` (5 programas), `14_verificacion_movil_*.png` (4 programas) |
| 14 | 13 | Carga de polígono movida a «Documentos» del registro; «Ubicación» ya no pide archivos; shapefile obligatorio en MFS-ETF | **Cumple** | `test_hu_1_1.py` (`poligono_en_documentos`), `test_hu_1_3.py` (`ubicacion_sin_carga_de_archivos`) | `datos_prueba_programas/MFS/01_registro/` y `09_campo_movil_mfs.png` |
| 15 | 30 | Pasos redundantes depurados conforme a `MATRIZ_PASOS_Y_ACTORES.md`; riel de etapas y `siguiente_paso` alineados con `visita_programada`/`visita_realizada` (`AU-02`, `AU-09`) | **Cumple** | `test_nucleo_interfaz_estilo.py`, batería completa | `MATRIZ_PASOS_Y_ACTORES.md` |
| 16 | 17 | Flujo registro → aviso de faltantes (sin acuse) → entrega faltante → acuse con cita de visita → visita técnica → constancia; envío bloqueado sin constancia; PEG exento de visita | **Cumple** | `test_hu_1_3.py` (`flujo_registro_acuse_visita_constancia`), `test_hu_1_2.py` (`no_envia_sin_constancia`), `test_flujo_completo_*.py` | `07_aviso_faltantes_*.png`, `08_acuse_recepcion_*.png`, `09_campo_movil_*.png` |
| 17 | 21 | Ícono/vista «Expediente digital» por etapas (`/expediente/<folio>/digital/`), descarga ZIP con índice PDF, encabezado institucional estándar en todos los PDF generados y constancias nuevas | **Cumple** | `test_hu_8_8.py`, `test_nucleo_pdf.py` (con `PDF_REAL=1`) | `15_expediente_digital_*.png` (6 programas) |
| 18 | 18 | Asignación manual, automática equitativa (menor carga activa) y por cola; filtros operativos en bandeja y avisos dirigidos | **Cumple** | `test_hu_8_5.py` | `test_flujo_completo_*.py` (tramos 8–9) |
| 19 | 01, 02 | CRUD de programas y convocatorias (borrado sin solicitudes, archivo con solicitudes, prellenado desde reglas, bloques libres) y de usuarios/departamentos/roles múltiples (desactivación sin borrar historial); restringido a `admin` (403 a terceros) | **Cumple** | `test_hu_8_3.py`, `test_hu_8_4.py`, `test_menu_por_modulo.py` (tras `AU-06`) | `test_hu_8_3.py`, `test_hu_8_4.py` |
| 20 | 29 | Política de notificaciones: solo eventos negativos (faltantes, rechazo, devolución, vencimiento) y positivos obligatorios por ROP; silencio en trámites internos ordinarios | **Cumple** | `test_nucleo_notificaciones.py`, `test_flujo_completo_*.py` (tramo 14) | `test_nucleo_notificaciones.py` |
| 21 | 24 | Lista del dictamen técnico dinámica según perfil del expediente, criterios automáticos (incumplidas, cobertura, superficie), opciones cumple / no cumple / no aplica con razón obligatoria | **Cumple** | `test_hu_2_1.py` (`lista_segun_perfil_*`) | `12_dictamen_tecnico_*.png` (6 programas) |
| 22 y 26 | 25 | Tres tipos de criterio (`DEC-5`): puntaje con marcador del valor esperado (PSAHEM, PEG, MFS), preferencia (CC) e informativo fuera de captura | **Cumple** | `test_hu_2_1.py` (`criterio_con_puntaje_tiene_marcador`, `informativo_no_se_captura`) | `12_dictamen_tecnico_{psa,peg,cc,mfs}.png` |
| 23 | 22 | Comentario únicamente y de forma obligatoria al rechazar o marcar faltante/parcial; sin campo de comentario al aprobar (`AU-11` ajustó pruebas históricas) | **Cumple** | `test_hu_1_2.py` (`sin_comentario_al_aprobar`), `test_hu_1_4.py` (`comentario_obligatorio_al_rechazar`), `test_hu_4_2.py` | `10_validacion_comentarios_*.png` (6 programas) |
| 24 | 23 | Bloqueo de etapas cerradas tras envío a Dirección; solicitud justificada de corrección; solo el titular de la unidad responsable rechaza o autoriza (abre solo esa etapa) con trazabilidad | **Cumple** | `test_hu_8_9.py`, `test_flujo_completo_*.py` (tramo 11) | `test_flujo_completo_*.py` |
| 25 | 26 | Fundamentación estructurada de factibilidad y procedencia visible en pantalla, PDF de dictamen, listado preliminar y vista de Comité | **Cumple** | `test_hu_2_1.py` (`pdf_trae_fundamentacion`), `test_hu_2_2.py` | `12_dictamen_tecnico_*.png` |
| 27 | 27 | Cola ponderada de programación de sesiones del Comité: desglose de puntuación, capacidad por sesión, reparto parejo, alerta de vencimiento antes de sesión y respeto estricto al orden ROP dentro del mismo programa | **Cumple** | `test_hu_8_10.py` (corregido POST malformado en `AU-04` y N+1 en `AU-05`) | `13_programacion_comite_*.png` (6 programas) |
| 28 | 28 | Obligaciones periódicas y reportes en el portal (captura y corrección de devueltos con acuse), monitoreo con semáforo, señalamiento tras 1 mes sin reporte y propuesta de cancelación tras 3 meses seguidos en PEG | **Cumple** | `test_hu_8_11.py`, `test_hu_4_1.py`, `test_hu_4_3.py`, `test_flujo_completo_peg.py` | `14_monitoreo_reportes_peg.png` |

---

## 2. Revisiones transversales del sistema (Sección 4)

| # | Revisión | Resultado | Evidencia verificada |
| --- | --- | --- | --- |
| 1 | **Reglas de Operación (muestreo 3 datos × 6 programas)** | **Cumple** | Todo requisito, plazo, monto y superficie proviene de `sistema/reglas/<CLAVE>.json` con línea exacta en `ROP_PROBOSQUE_2026_texto.txt`: **CC** (`CC-REQ-01` l. 4255, recepción l. 776, \$2,000/ha l. 4078); **MFS** (`MFS-REQ-01` l. 6974, recepción l. 853, ETF >250 ha \$165,000 l. 6758); **PS** (`PS-REQ-01` l. 5488, recepción l. 823, Concepto I \$10,000/ha l. 5370); **RHF** (`RHF-REQ-01` l. 2864, recepción l. 823, Mod. 1 \$30,000/ha l. 2741); **PSA** (`PSA-REQ-01` l. 1575, recepción l. 776, Cuenca Alta \$3,500/ha l. 1352); **PEG** (`PEG-REQ-01` l. 8529, recepción l. 9512, \$25,550/año l. 8497). Todos los supuestos configurables están marcados en datos/interfaz y listados en `PREGUNTAS_PENDIENTES_PROBOSQUE.md`. |
| 2 | **Permisos y aislamiento por rol** | **Cumple** | Probados los 12 perfiles (operador, titular, técnico de campo, verificador, Dirección DRFF/DPF, Unidad Jurídica, Secretaría del Comité, Administración y Finanzas, vivero, fiduciaria, administrador y persona beneficiaria). Cada rol solo accede a lo suyo y recibe `403` en expedientes, acciones administrativas o descargas ajenas (`X-Accel-Redirect`). Hallazgo `AU-10` (`P-56`) cerró la fuga de visibilidad en `expedientes_visibles` para `verificador` y excluyó a roles exclusivos de campo de la bandeja general. |
| 3 | **Datos personales (PII)** | **Cumple** | Cero CURP, RFC, nombres o correos en URLs, archivos públicos (`convocatorias_2026.json`, `historico_programas.json`), mensajes de commit o estadísticas públicas. En `/contrato/resultados/` y `/padron/` solo se publican los campos autorizados por las ROP. Hallazgo `AU-08` (`P-55`) retiró el modal del visor de las páginas sin sesión. |
| 4 | **Trazabilidad** | **Cumple** | `django-simple-history` activo en modelos del trámite y nuevos modelos operativos (asignaciones, solicitudes de corrección, programación de sesiones, convocatorias y roles); toda acción guarda usuario, unidad, fecha/hora y valores anteriores/nuevos. |
| 5 | **Hora local** | **Cumple** | Base en UTC y despliegue en `America/Mexico_City` verificado por `test_nucleo_hora_local.py` (en verde). |
| 6 | **Documentos generados y paginación PDF** | **Cumple** | Todos los PDF del sistema (acuses, dictámenes técnico y jurídico, constancia de visita, acta de verificación, índice ZIP, formatos estándar) comparten el encabezado institucional uniforme y pasan `pruebas/paginas_pdf.py` (sin cortes de resultado ni sello entre hojas, P-45) verificados con `PDF_REAL=1`. |
| 7 | **Accesibilidad básica y vista móvil** | **Cumple** | Contraste institucional, etiquetas asociadas a controles, navegación por teclado, atributos ARIA en errores y diseño responsivo verificado en 375 px (`/`, `/convocatorias/`, `/campo/`, `/verificacion/`) y 1366 px (barra superior ajustada en `AU-06`). |
| 8 | **Migraciones y reversibilidad sobre base previa** | **Cumple** | Probado en vivo sobre la base de datos previa (`integracion-procesos-3fn` con datos de demostración): conteos **antes** = `52` expedientes, `485` acuses, `32` contratos, `14` pagos, `535` documentos, `45` polígonos → aplicadas las **10 migraciones aditivas** (`nucleo 0017–0021`, `convocatorias 0001–0002`, `recepcion 0006–0007`, `dictamen 0007`) → conteos **después** = `52, 485, 32, 14, 535, 45` → revertidas las 10 migraciones → conteos **al revertir** = `52, 485, 32, 14, 535, 45` → reaplicadas + `makemigrations --check --dry-run` = `No changes detected`. |
| 9 | **Volumen y consultas SQL** | **Cumple** | `test_nucleo_volumen.py` en verde (`2/2`) tras eliminar consultas N+1 en `/bandeja/`, `Usuario.roles_efectivos()` y `dictamen/programacion.py → en_riesgo_de_vencer()` (`AU-05` / `P-53`, reduciendo consultas de 111 a ≤ 45). |
| 10 | **Almacenamiento** | **Cumple** | Las fotografías de campo se comprimen al cargar; ningún archivo nuevo en `mejoras-operacion` supera 2 MB (salvo el PDF consolidado de diseño de persistencia generado ~2.0 MB); no se versionan MP4 ni rásters. |

---

## 3. Hallazgos de auditoría (`AU-01` a `AU-12`)

Todos los hallazgos fueron reproducidos, corregidos con prueba de regresión y registrados en `BITACORA.md` (`P-49` a `P-59`) en su propio commit antes del cierre de la auditoría.

| ID | Bitácora | Punto / paso | Severidad | Descripción y reproducción | Corrección y prueba | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| `AU-01` | `P-49` | Infraestructura / batería paralela | **Bloqueante** | Al crecer el esquema a 78 tablas (10 migraciones nuevas), la corrida en paralelo con `-n 10` agotaba `max_locks_per_transaction=64` en PostgreSQL (`OutOfMemory`). | Se configuró `max_locks_per_transaction=256` en `sistema/docker-compose.yml` y se verificó con `SHOW max_locks_per_transaction` y batería paralela en verde. | `c7c7fc2` |
| `AU-02` | `P-50` | Punto 15 / Paso 17 | **Mayor** | El riel de etapas (`nucleo/etapas.py`) no reconocía los estados nuevos `visita_programada` y `visita_realizada`. | Se añadieron ambos estados a `_MAPA_ESTADOS` en `sistema/nucleo/etapas.py` y se amplió `test_nucleo_interfaz_estilo.py` (4/4). | `ba6a16b` |
| `AU-03` | `P-51` | Punto 1 / Paso 05 | **Menor** | El portal de PROBOSQUE cierra conexiones `HEAD` (`RemoteDisconnected`), causando falsos negativos en `herramientas/verificar_enlaces_convocatorias.py`. | Se añadió respaldo `GET` parcial (`Range: bytes=0-63`); verificado **31/31 enlaces (14 únicos) → HTTP 206 OK**. | `00fe1be` |
| `AU-04` | `P-52` | Punto 8 / Paso 27 | **Bloqueante** | Las vistas POST `ejecutar_programacion` y `mover_programacion` devolvían HTTP 500 ante `ejercicio` o `sesion_destino` no numéricos. | Validación `.isdigit()` en `sistema/dictamen/vistas/programacion.py`; probado en `test_nucleo_robustez_formularios.py` y `test_hu_8_10.py` (6/6). | `904fef1` |
| `AU-05` | `P-53` | Puntos 21, 27 / Vol. y demo | **Bloqueante** | `cargar_demo` fallaba con el criterio automático de incumplidas (`Cerro de la Cruz`), el generador de polígonos usaba `intersects` en vez de `contains` y `/bandeja/` generaba N+1 (84–111 consultas en `dir_drff`/`comite`). | Ajustes en `dictamen/demo.py`, `nucleo/generador.py`, caché de `Usuario.roles_efectivos()`, precarga en lote en `nucleo/avisos.py`, `nucleo/views.py` y `dictamen/programacion.py`; `test_nucleo_volumen.py` + `test_hu_8_10.py` 6/6. | `bc3e224` |
| `AU-06` | `P-54` | Punto 19 / Pasos 01–02 | **Mayor** | La barra superior de `admin` desbordaba a 1366 px y `comite` veía indebidamente «Monitoreo de reportes» en su menú. | Se integró «Catálogos» en el desplegable «Administración» en `sistema/plantillas/base.html` y se retiró `SECRETARIA_COMITE` del menú en `ejecucion/registro.py`; `test_menu_por_modulo.py` en verde. | `33ca7d2` |
| `AU-07` | `P-57` | Puntos 9 y 10 / Pasos 14–15 | **Mayor** | `enlazarErroresServidor()` en `mensajes.js` inyectaba una segunda `.alert-danger` duplicada y `#visor-error` oculto exponía la clase global `.alert-danger` en todas las vistas autenticadas. | Se evitó duplicar la alerta en `sistema/estaticos/js/mensajes.js` y se usaron utilidades Bootstrap en `_visor_modal.html`; 8/8 E2E en verde. | `08f7909` |
| `AU-08` | `P-55` | Punto 10 / Privacidad | **Menor** | `_visor_modal.html` se renderizaba también en páginas públicas sin sesión con `title` de documento en su `<iframe>`. | Se condicionó a `{% if user.is_authenticated %}` y se ajustó el `title` del `<iframe>`; `test_hu_3_1.py` en verde. | `33ca7d2` |
| `AU-09` | `P-58` | Punto 16 / Paso 17 | **Mayor** | `recepcion/pasos.py → siguiente_paso` no contemplaba `visita_programada` ni `visita_realizada`, ocultando el botón de acción principal. | Se agregaron ambos estados en `sistema/recepcion/pasos.py`. | `7516ee3` |
| `AU-10` | `P-56` | Punto 13 / Permisos | **Bloqueante** | `expedientes_visibles()` no restringía a `es_solo_verificador` a sus asignaciones vigentes y `bandeja()` no excluía a técnicos/verificadores de la bandeja general. | Se restringió `expedientes_visibles` para `es_solo_verificador` a `asignaciones__responsable=usuario, asignaciones__vigente=True` y se excluyeron roles exclusivos de campo de `bandeja()`; 24/24 pruebas en verde. | `148c946` |
| `AU-11` | `P-58` | Puntos 5 y 23 / Regresión | **Mayor** | Pruebas históricas (`test_hu_4_2.py`, recorridos de sprint 1 y 2) seguían esperando la casilla eliminada `#id_f502_sin_numint` o aprobar `parcial` sin comentario obligatorio. | Se actualizaron las pruebas históricas al comportamiento vigente de los Pasos 04, 08, 17 y 22. | `7516ee3` |
| `AU-12` | `P-59` | Punto 4 / HU-1.4 | **Bloqueante** | `recepcion/servicios.py → evaluar_para_validacion()` no exceptuaba `claves_generadas_sistema` ni `claves_sin_archivo_registro`, marcando como faltantes los formatos generados por el sistema en `validar.html`. | Se alineó `evaluar_para_validacion()` con `problemas_para_enviar()`; verificado en `test_flujo_completo_*.py` y `test_hu_1_4.py`. | `5d4df25` |

---

## 4. Resultados de la batería de pruebas

Corrida final realizada de día (hora del centro de México, `America/Mexico_City`) el **8 de diciembre de 2026**:

| Corrida | Comando | Resultado observado |
| --- | --- | --- |
| Documentos con PDF reales (WeasyPrint) | `docker compose --profile pruebas run --rm -e PDF_REAL=1 pruebas pytest -n 4 pruebas/test_nucleo_pdf.py pruebas/test_hu_8_8.py pruebas/test_hu_8_6.py pruebas/test_hu_8_7.py pruebas/test_hu_2_1.py pruebas/test_hu_2_2.py pruebas/test_hu_1_1.py -q` | **91 passed, 1 skipped** en `55.43s` (`2026-12-08 13:37 CST`; 1 omitida por diseño en `test_nucleo_pdf.py:10`: con `PDF_REAL=1` todo es real) |
| Batería completa (rápidas en paralelo + recorridos Playwright E2E + migraciones desde cero) | `docker compose --profile pruebas run --rm pruebas` | **880 passed** en `5m57s` (rápidas) + **56 passed** en `3m41s` (Playwright E2E, incluidos los 6 flujos completos) + **Migraciones: coinciden con los modelos y se aplican desde cero** (`2026-12-08 13:38–13:48 CST`, **936 / 936 en verde**, 0 fallas) |
| Seis flujos completos por programa (15 tramos con capturas) | `docker compose --profile pruebas run --rm -e CAPTURAS_AUDITORIA=1 pruebas pytest -p no:xdist pruebas/e2e/test_flujo_completo_{cc,mfs,ps,rhf,psa,peg}.py -q` | **6 passed in 59.99s** (60 capturas en `capturas_auditoria/`) |
| Validación de `datos_prueba_programas/` contra formulario real | `MODO=validar` con `herramientas/revisar_formulario_registro.py` | **6 / 6 programas** registrados con acuse |
| Verificación de enlaces oficiales de convocatorias | `python herramientas/verificar_enlaces_convocatorias.py` | **31 / 31 enlaces (14 únicos) → HTTP 206 OK** |
| Migraciones pendientes | `python manage.py makemigrations --check --dry-run` | **No changes detected** |
| Calculadora forestal (`calculadora/pruebas`) | `.venv/Scripts/python.exe -m pytest calculadora/pruebas -q` | **No ejecutada en este equipo** (no existe `.venv` con `numpy`/`pandas` en el entorno local; ningún archivo de `calculadora/` ni `docs/` fue modificado en la rama `mejoras-operacion`). |

---

## 5. Estado de los seis flujos nuevos por programa (`datos_prueba_programas/`)

Se regeneró íntegramente `datos_prueba_programas/` con `herramientas/generar_datos_prueba_programas.py` (ampliado) partiendo del predio, municipio y Delegación de cada caso base y añadiendo `00_convocatoria/`, `01_registro/` (numerado por casilla de sección IV), `01_registro/faltante/`, `02_visita_tecnica/` (salvo PEG), `antecedentes/`, las 6 pruebas negativas nuevas en `pruebas_negativas/`, `datos_captura.json` y la guía en PDF de 15 tramos (`GUIA_DE_LLENADO_<CLAVE>.pdf`).

| Programa | Delegación / usuarios | Archivos en carpeta | Guía PDF | `MODO=validar` | Recorrido Playwright (15 tramos) | Particularidades comprobadas |
| --- | --- | --- | --- | --- | --- | --- |
| **CC** · Capturando Carbono | Amecameca (`del_amecameca`, `tec_amecameca`, `ver_amecameca`, `tit_amecameca`) | 38 + guía | `GUIA_DE_LLENADO_CC.pdf` | OK (acuse) | `test_flujo_completo_cc.py` — **OK** | Mínimo 1 ha (0.8 ha rechazada), 2 de 7 grupos FO-PB-501-A, casilla 4 faltante, visita móvil + constancia, preferencias CC, FO-PB-520-B/509-A estándar, verificación móvil, refrendo 2025 vs 2022/incumplida |
| **MFS** · Manejo Forestal Sustentable | Amecameca (`del_amecameca`, `tec_amecameca`, `tit_amecameca`) | 38 + guía | `GUIA_DE_LLENADO_MFS.pdf` | OK (acuse) | `test_flujo_completo_mfs.py` — **OK** | Rango ETF 3 (>95–250 ha; 90 ha rechazada), 2 de 8 grupos FO-PB-501-B (casillas separadas), shapefile obligatorio (casilla 8) faltante, sin refrendo (8.1.1.3 c) y caso FSC mantenimiento |
| **PS** · Plantaciones Sustentables | Amecameca (`del_amecameca`, `tec_amecameca`, `ver_amecameca`, `tit_amecameca`) | 36 + guía | `GUIA_DE_LLENADO_PS.pdf` | OK (acuse) | `test_flujo_completo_ps.py` — **OK** | Mínimo Concepto I 1 ha (0.7 ha rechazada), `poligono_1ha_tres_partes.geojson` (>2 polígonos en 1 ha), casilla 1 faltante, vale de planta + verificación móvil proporcional (90 %), mantenimiento 2024 vs 2022 |
| **RHF** · Restauración Hidrológico-Forestal | Amecameca (`del_amecameca`, `tec_amecameca`, `ver_amecameca`, `tit_amecameca`) | 38 + guía | `GUIA_DE_LLENADO_RHF.pdf` | OK (acuse) | `test_flujo_completo_rhf.py` — **OK** | Mínimo 0.5 ha (0.4 ha rechazada), `poligono_parte_02ha.geojson` (<0.25 ha/parte), casilla 5 faltante separada de casilla 6, cobertura >49 % en visita técnica, vale + verificación móvil, preservación 2024 vs cambio PTRFI |
| **PSA** · PSAHEM | Valle de Bravo (`del_valle`, `tec_valle`, `ver_valle`, `tit_valle`) | 34 + guía | `GUIA_DE_LLENADO_PSA.pdf` | OK (acuse) | `test_flujo_completo_psa.py` — **OK** | Mínimo 20 ha (15 ha rechazada), 420 ha rechazada sin FSC y aceptada con FSC (hasta 450 ha), casilla 6 faltante, criterios con puntaje y orden en Comité, verificación móvil + cheque Fiduciaria, refrendo mismo polígono vs distinto |
| **PEG** · Guardabosques | Amecameca (`del_amecameca`, `tit_amecameca`, `dir_dpf`) | 26 + guía | `GUIA_DE_LLENADO_PEG.pdf` | OK (acuse) | `test_flujo_completo_peg.py` — **OK** | Sin superficie, sin polígono ni visita técnica; órgano vencido bloqueado; criterios con puntaje + CASPEG; reportes mensuales en portal con devolución/corrección, señalamiento (1 mes) y propuesta de cancelación (3 meses); ratificación con órgano vigente vs cambio |

---

> **Nota de la segunda auditoría.** La columna «Particularidades comprobadas» junta lo que prueba el recorrido de navegador y lo que prueban las pruebas unitarias de cada historia. En particular, el máximo con FSC, las variantes de polígono, el órgano vencido de PEG y los reportes mensuales se prueban en `test_cambios_procesos.py`, `test_hu_1_3*.py`, `test_hu_8_11.py` y similares, no en `test_flujo_completo_*.py`. Ver la sección 8.

## 6. Muestra de evidencia visual (`capturas_auditoria/`)

Se conservan 60 capturas reales en `documentacion/5_seguimiento/capturas_auditoria/`. A continuación se muestra una selección representativa del recorrido integral:

![Portada pública de convocatorias vigentes sin iniciar sesión](capturas_auditoria/01_portada_convocatorias_publicas.png)

![Histórico público de programas y resultados 2019–2026](capturas_auditoria/01_historico_programas.png)

![Bloqueo por Delegación ajena al intentar registrar fuera de jurisdicción](capturas_auditoria/02_delegacion_ajena_bloqueo_cc.png)

![Interfaz móvil del técnico de campo en 375 px](capturas_auditoria/09_campo_movil_cc.png)

![Dictamen técnico dinámico por perfil con criterios y fundamentación](capturas_auditoria/12_dictamen_tecnico_psa.png)

![Programación ponderada de sesiones del Comité](capturas_auditoria/13_programacion_comite_cc.png)

![Monitoreo de reportes periódicos de Guardabosques con semáforo](capturas_auditoria/14_monitoreo_reportes_peg.png)

![Expediente digital estructurado por etapas y descarga ZIP](capturas_auditoria/15_expediente_digital_cc.png)

---

## 7. Documentación actualizada y pendientes de decisión

Se actualizaron en el cierre de la rama `mejoras-operacion`:
- Persistencia: `sistema/docs/modelo_datos.md` y `modelo_datos.mmd` (78 tablas en 9 áreas), `documentacion/2_diseno/persistencia/Diseno_capa_de_persistencia.pdf` y `Modelo_relacional.html` (85 tablas con intermedias, 269 llaves foráneas).
- Especificación y propuesta: `sistema/especificacion/modelo.json` (Módulo 8, `HU-8.1` a `HU-8.11`), `documentacion/1_proyecto/historias/CAMBIOS_HU.md` y `documentacion/1_proyecto/propuesta/` (`CONTEXTO.md`, `Matriz_funciones_historias_PROBOSQUE.xlsx` y `Propuesta_solucion_modular_PROBOSQUE_2026.pdf` con anexo M8 en páginas 27–29, sin modificar `original/`).
- Operación y pruebas: `sistema/README.md`, `documentacion/4_usuarios/GUIA_DE_INICIO.md`, `MANUAL_DE_USUARIO.md`, `datos_prueba_programas/README.md`, `documentacion/5_seguimiento/PREGUNTAS_PENDIENTES_PROBOSQUE.md`/`.pdf` (Parte D: `D-1` a `D-8`), `BITACORA.md`, `AVANCE.md` y `AGENTS.md`.

**Pendiente de decisión (Joshua / PROBOSQUE):**
1. Autorizar la fusión de `mejoras-operacion` hacia `main` y la alineación de `prototipos`.
2. Confirmar con PROBOSQUE las preguntas de la Parte D (`D-1` a `D-8`) en `PREGUNTAS_PENDIENTES_PROBOSQUE.pdf` y, en su caso, sustituir los formatos estándar por los oficiales cuando el cliente entregue los insumos `I-1` a `I-7`.

---

## 8. Segunda auditoría independiente (8-dic-2026, tarde)

A pedido del equipo, se volvió a auditar la rama sobre el cierre `D-108` (`6d8924a`), con la misma tarea
([`TAREA_AUDITORIA_MEJORAS.md`](TAREA_AUDITORIA_MEJORAS.md)) y sin dar por buenos los resultados anteriores. Bitácora
`W-49`.

### 8.1 Qué se revisó

- **Batería completa de día**, antes y después de las correcciones.
- **Los 28 puntos contra el código:** existen las pruebas citadas en la sección 1.
  - Los límites de superficie de `reglas/*.json` coinciden con las ROP: CC 1–200 ha; MFS 7 ha y rangos ETF; PS 0.5–150 ha (Concepto I 1 ha); RHF 0.5 ha y polígono de 0.25 ha; PSAHEM 20–400 ha, 450 con FSC y 300 en Cuenca Media/Baja; PEG sin superficie.
  - El catálogo tiene las 125 municipalidades repartidas en 9 Delegaciones (Toluca 24, Naucalpan 23, Texcoco 20, Tejupilco 7, Atlacomulco 10, Coatepec Harinas 11, Valle de Bravo 9, Amecameca 14 y Jilotepec 7).
  - Las convocatorias ficticias cierran el 20-dic-2026 (DEC-8).
  - La política de notificaciones sigue DEC-3.
- **Permisos del expediente digital:** vista, ZIP, hoja de identificación y formatos estándar exigen `puede_ver_expediente`; en el portal, solo el expediente propio.
- **Los seis flujos por programa:** sus datos en `datos_prueba_programas/` (incluido el archivo faltante de cada uno) y sus recorridos automáticos.

### 8.2 Hallazgos nuevos

| ID | Bitácora | Punto | Severidad | Qué pasaba | Corrección y prueba |
| --- | --- | --- | --- | --- | --- |
| `AU-13` | `P-60` | 11 | **Mayor** | El aviso de iniciales de la CURP nunca aparecía: `curp_sugerencias.js` leía `f502_nombre`, campo que no existe (es `f502_nombres`). «Usar sugerencia» dejaba vacía la entidad de nacimiento (ponía el nombre en una lista de claves). | El script compara con los campos reales (FO-PB-502, Comisariado y segunda persona beneficiaria), se actualiza al corregir el nombre y elige la entidad por su clave sin sobrescribir. Prueba nueva `e2e/test_recorrido_hu_1_1_curp.py`. |
| `AU-14` | `P-61` | Flujos (Paso 31) | **Mayor** | En `e2e/_flujo_programa.py` varios tramos con error no comprobaban nada: superficie bajo el mínimo, CURP errónea, archivo falso (nunca se subía) y el bloqueo del tramo 11, cuyo `try/except Exception` se tragaba el `AssertionError` y no podía fallar. | Comprobaciones reales: error de superficie (y 420 ha sin FSC en PSA), aviso de la CURP, PDF falso rechazado al entregar el faltante (sigue faltante, sin acuse) y `pytest.raises(ValidationError)` en el tramo 11. |
| `AU-15` | `P-62` | 7 y 9 | Menor | La superficie fuera de rango conservaba el mensaje, pero perdía el borde rojo al salir del campo: el manejador genérico de `change` le quitaba `is-invalid`. | `registro_formulario.js` vuelve a revisar la superficie en ese manejador. Cubierto por cinco flujos. |
| `AU-16` | `P-63` | — | Observación | `test_hu_1_1_avisa_si_el_archivo_del_requisito_no_es_el_solicitado` falló una vez en la batería paralela y pasó sola y en la corrida final. | Sin cambio de código (prueba que falla a ratos por carga); queda vigilada. |

### 8.3 Resultados

| Corrida | Resultado |
| --- | --- |
| Batería completa antes de corregir (16:53–17:03, hora del centro) | Recorridos: **55 passed, 1 failed** (`AU-16`); migraciones correctas. El resumen de las rápidas se perdió al recortar el registro y se repitió en la corrida final. |
| Prueba de `AU-16` sola | **1 passed** |
| Seis flujos y la prueba nueva de CURP, después de corregir | **7 passed** |
| **Batería completa final (17:08–17:18, hora del centro)** | **880 passed** (rápidas) + **57 passed** (recorridos de navegador) + **migraciones: coinciden con los modelos y se aplican desde cero** → **937 / 937** |

### 8.4 Qué no se volvió a correr

Esta vez no se volvieron a correr:

- la migración y la reversibilidad en vivo sobre la base de `integracion-procesos-3fn`;
- los documentos con `PDF_REAL=1`;
- el verificador de enlaces oficiales;
- las pruebas de la Calculadora.

Nada de eso cambió con estas correcciones: no hay modelos, PDF, enlaces ni archivos de `calculadora/` tocados. Sus
resultados son los de las secciones 2 y 4. Después de esta auditoría se actualizaron las seis guías de llenado en PDF
(`G-12`): sus tramos 3, 5, 8 y 11 dicen lo que ahora se comprueba y cada una tiene una sección «Comprobación automática
de este flujo».

### 8.5 Dictamen

Los 28 puntos siguen en «Cumple». `AU-13` hacía que el Punto 11 cumpliera solo a medias en el navegador; ya está
corregido. No quedan hallazgos bloqueantes ni mayores abiertos.

Pendiente de decisión (sin cambios): fusión de `mejoras-operacion` a `main` y alineación de `prototipos`; y las
preguntas de la Parte D a PROBOSQUE.

