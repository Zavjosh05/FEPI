# Matriz de pasos y actores del trámite (Paso 30 · Punto 15)

La matriz recoge los pasos de los seis programas de PROBOSQUE y las decisiones del 13 de diciembre
en `mejoras-interfaz-procesos`. Las condiciones operativas sujetas a confirmación se identifican en la bitácora.

### Cómo se reparten las tareas

| Momento | Quién actúa | Evidencia y siguiente paso |
| --- | --- | --- |
| Registro | Delegación | En el último paso se distingue el folio con acuse del folio con aviso de faltantes. |
| Cita de campo | Delegación y técnico | En PS y RHF se puede programar antes de recibir el terreno y adjuntarlo después. Ventanilla puede revisar los requisitos mientras el técnico atiende la visita. |
| Folio anterior externo | Dirección | Coteja folio, año, titular, predio y concepto con evidencia. Resuelve antes de validar. Si no se acredita el refrendo, la solicitud sigue como nueva. |
| Corrección | Delegación y Dirección que observó | Sustituir el documento incorrecto o aclarar el que ya acredita el requisito. La Dirección debe justificar la aceptación de una aclaración. |
| Dictámenes | Dirección y Unidad Jurídica | Cada unidad ve su tarea mientras espera el otro dictamen. Los puntos y las preferencias afectan la prioridad. |
| Padrón de PEG | CASPEG | Una persona por núcleo en el ejercicio, incluso al ajustar o reasignar. Para sustituir, comprobar la baja y el orden aplicable. |
| Entrega | Puesto que envía | Consultar la última entrega en «Enviados por mí» mientras se conserve acceso. La lista de origen permite continuar con el siguiente folio. |

---

## 1. Flujo vigente paso a paso

| # | Etapa / Paso | Actor responsable | Qué captura o genera el sistema | Fundamento ROP |
| --- | --- | --- | --- | --- |
| 1 | Consulta pública de convocatoria, requisitos y Delegación | Ciudadanía / persona solicitante (sin sesión) | Consulta convocatorias vigentes (`/`), ficha por programa (`/convocatorias/<clave>/`), histórico (`/historico/`), requisitos exactos del perfil y Delegación que corresponde al municipio (`HU-8.1`, `HU-8.2`). | Convocatoria 2026; ROP 8.1.1.2 |
| 2 | Registro de solicitud e integración documental en ventanilla | Operador de Delegación Regional Forestal (del municipio correspondiente) | Captura datos `FO-PB-501-A/B` / `FO-PB-502` / `SOLICITUD-PEG` (con sugerencias CURP, grupos prioritarios múltiples, superficie mínima/máxima, antecedentes 2023–2025, número interior opcional) + adjunta solo las casillas aplicables (incluido polígono opcional en CC/PS/RHF/PSA y obligatorio en MFS-ETF) + programa cita de visita técnica. Emite un solo folio (`Expediente.folio`) y acuse de recepción (o aviso de faltantes 5 días hábiles por correo si falta un documento); el acuse va separado del documento de solicitud del programa, que reúne todo lo capturado (`D-154`). No registra si la convocatoria no está abierta ese día, salvo PEG, de recepción permanente (`P-147`). | ROP 8.1.1.2, fr. XIV; 10.1 |
| 3 | Subsanación de faltantes de ventanilla (solo si aplica) | Operador de Delegación | Carga documentos faltantes dentro del plazo de 5 días hábiles; al completar se emite automáticamente el acuse de recepción con cita de visita (`R-1`). | ROP 8.1.1.2, fr. XIV |
| 4 | Visita técnica de campo y levantamiento del polígono | Técnico de campo (`tecnico_campo` en `/campo/visita/<pk>/`) | Captura vértices en mapa móvil o GPS (WGS84 + UTM 14N), fotos de evidencia y resultado. El sistema genera automáticamente GeoJSON, KML, Shapefile `.zip` (UTM 14N), fija `Poligono.vigente` y expide la «Constancia de visita técnica de campo» PDF (`HU-8.6`, Paso 17). *(PEG omite este paso.)* | ROP 10.1 fr. III; 8.1.7 |
| 5 | Envío del expediente digital a la Dirección | Operador de Delegación | Verifica requisitos completos y Constancia de visita técnica verificada (salvo PEG) y envía el expediente con acuse (`HU-1.2`). | ROP 10.1 |
| 6 | Validación documental de la Dirección | Dirección ejecutora (`DRFF`, `DPF`, `DGF`) | Revisa primero las respuestas. Si acepta una aclaración, justifica la decisión. Si falta algo, observa cada requisito y emite el aviso (`HU-1.4`, Paso 22). | ROP 8.1.1.2 fr. XIV; 10.1 |
| 7 | Dictamen técnico | Dirección ejecutora | Lista dinámica según perfil (`aplicabilidad_criterios.json`), criterios automáticos ya resueltos (superficie, visita, Incumplidas), puntaje con marcador esperado / preferencias (informativos en desplegable Consulta), motivo y sección «Fundamentación de la factibilidad». Expide PDF `DT-…` (`HU-2.1`, Pasos 24–26). | ROP glosario «Dictamen Técnico»; 8.1.1.1; 8.1.2 |
| 8 | Dictamen jurídico | Unidad Jurídica (`UJ`) | Revisa documentos legales, acreditación de propiedad/posesión y cotejo contra Listado de Incumplidas y predios sancionados (homonimia con justificación explícita). Expide PDF `DJ-…` con «Fundamentación de la procedencia» (`HU-2.2`, Paso 26). | ROP glosario «Dictamen Jurídico»; 8.1.1.1 |
| 9 | Programación y sesión de aprobación del Comité | Secretaría Técnica del Comité | Ejecuta cola ponderada (`HU-8.10`, Paso 27: 40 % prioridad ROP, 30 % urgencia/plazo, 15 % programa, 15 % tamaño; sin invertir jamás el orden ROP), convoca sesión con anticipación normativa, genera listados propuestos con sus expedientes programados, registra ajustes con motivo y levanta acta con autorización de publicación (`HU-2.3`); además del acta general, cada expediente recibe su acuse de resolución del Comité (`D-155`). | ROP 8.1.2; 9.4.2; 9.4.3 |
| 10 | Publicación de resultados, notificación y contrato | Secretaría Técnica, Unidad Jurídica y Delegación | Publica resultados (`HU-3.1`), notifica resultados y cita a firma (positivos obligatorios ROP), elabora contrato validado (`HU-3.2`), recaba firma autógrafa o e.firma X.509 (`HU-3.3`) y entrega Vale de Planta donde aplica (`HU-3.4`). | ROP 9.4.3 fr. III; 10.1 |
| 11 | Pagos / ministraciones y entrega de cheques | Dirección ejecutora y Administración y Finanzas | Solicita pago con soportes verificados (`HU-5.1`), registra pago (`HU-5.2`) y entrega cheques en PSAHEM con notificación obligatoria (`HU-5.3`). | ROP 7.2; PSAHEM 10.1 fr. X |
| 12 | Reportes periódicos y comprobaciones | Persona beneficiaria (portal) o Delegación | Consulta calendario desde la firma (`HU-8.11`, Paso 28), captura o actualiza reportes (PEG mensual límite 5.º día hábil del mes siguiente; CC/PSA informe final) generando PDF estándar o adjuntando formato firmado (`HU-4.1`). | ROP PEG 8.1.7 l; CC 7.2; PSA 8.1.7 fr. XVII |
| 13 | Revisión satelital preliminar y verificación en campo | Verificador de cumplimiento (`verificador` en `/verificacion/<folio>/`) y Delegación/Dirección | Revisión satelital orientativa (opcional, solo gabinete), lista de comprobación de compromisos (`FO-PB-520-B`/PTRFI), superficie y sobrevivencia con fotos; genera PDF «Acta de verificación en campo» (`HU-8.7`, `HU-4.2`) que alimenta el pago proporcional o incumplimientos. En MFS no hay verificación en campo: la Dirección revisa el entregable (ETF o certificado FSC) sin datos de visita (U16, `P-150`). | ROP 7.2; 10.1 |
| 14 | Evaluación y monitoreo de reportes (PEG) | Delegación, DPF y CASPEG | Tablero con semáforo (`/ejecucion/monitoreo/`), revisión con comentario solo al devolver/observar (`HU-4.3`), señalamientos automáticos como propuesta (1 mes → suspensión temporal; 3 meses seguidos → propuesta de cancelación) y validación del CASPEG. | ROP PEG 8.1.9.1 a; 8.1.8 i; 8.1.9.2 f |
| 15 | Incumplimientos, reasignaciones, expediente digital y cierre | Dirección, Jurídica, Finanzas, Comité | Atiende lista de espera/sustituciones (`HU-6.1`), omisiones/reintegros (`HU-6.2`), descarga expediente completo en ZIP con índice PDF (`HU-8.8`), cierra ejercicio sustituyendo dummy 2026 con cifras reales (`HU-6.3`, `HU-8.2`). | ROP 8.1.9; 10.2 |
| Transversal | Asignación, correcciones y administración | Titular de unidad / Administrador | Asignación manual o equitativa de carga (`HU-8.5`), autorización superior para reabrir etapas cerradas marcando pasos dependientes «por revisar» (`HU-8.9`), administración de usuarios/roles/programas/convocatorias (`HU-8.3`, `HU-8.4`). | Operación interna (`D-75`, `D-78`, `D-79`) |

---

## 2. Pasos y capturas redundantes eliminados o fusionados

Todas las depuraciones se verificaron contra las ROP 2026 (ninguna regla exige los pasos retirados) y conservaron
íntegramente las columnas y registros históricos en la base de datos:

| # | Redundancia anterior | Acción tomada | Paso / Decisión | Datos históricos conservados |
| --- | --- | --- | --- | --- |
| 1 | Doble folio visible (`PRED-…` del predio y folio de solicitud) | Se retiró el folio del predio de pantallas, PDF, acuses y portal; solo se muestra el folio de solicitud (`Expediente.folio`) y «Folios anteriores». | Paso 03 (`DEC-1`, `D-80`) | Tabla `Predio` y relación entre ejercicios intactas en BD. |
| 2 | Revisión documental de la Delegación como pantalla separada posterior al alta | Integrada en el mismo acto del registro en ventanilla (`HU-1.1` + `HU-1.2`); la pestaña Requisitos se reduce a consultar y subsanar faltantes de ventanilla o de la Dirección (`HU-1.4`). | `D-58` / Paso 12 (`D-89`) | `RevisionRequisito` y su `HistoricalRecords` completos. |
| 3 | Carga de archivos de polígono/terreno del solicitante en la pestaña «Ubicación» | La sección «Documentos» admite la captura inicial. En PS y RHF, «Ubicación» permite adjuntar el terreno después del registro. Se conserva el historial. | Paso 13 (`DEC-4`, `D-90`) | `Documento(clave="terreno_declarado")` y `Poligono` previos intactos. |
| 4 | Levantamiento del polígono capturado manualmente en ventanilla | Trasladado al rol `tecnico_campo` en la vista móvil `/campo/visita/<pk>/`, con exportación automática de GeoJSON, KML y Shapefile `.zip`. | Paso 19 (`HU-8.6`, `D-96`) | `Poligono` y `VisitaCampo` previos intactos. |
| 5 | Minuta de visita como archivo libre obligatorio | Sustituida por la «Constancia de visita técnica de campo» generada automáticamente en PDF al verificar la visita; la minuta escaneada queda solo como adjunto opcional. | Pasos 17 y 19 (`D-94`, `D-96`) | Campo `VisitaCampo.minuta` preservado para expedientes históricos. |
| 6 | Comentarios obligatorios o visibles al aprobar requisitos, validaciones, reportes o verificaciones | Ocultos en interfaz y limpiados en el servidor cuando el resultado es aprobado/válido; solo aparecen y son obligatorios al rechazar o marcar faltante/parcial. | Paso 22 (`D-99`) | Comentarios anteriores preservados en `django-simple-history`. |
| 7 | Criterios informativos de priorización dentro de la tabla de captura del dictamen técnico | Retirados de la captura y mostrados en el desplegable «Consulta» con su numeral; solo se capturan criterios con `puntaje` o `preferencia` aplicables al perfil. | Pasos 24 y 25 (`DEC-5`, `D-101`, `D-102`) | `DictamenTecnico.verificacion` de dictámenes previos intacto. |
| 8 | Notificaciones formales y correos por avances positivos no exigidos por las ROP | Retirados mediante la política `datos/notificaciones.json`: solo se notifican anomalías y positivos obligatorios por ROP; los avances positivos se consultan en el portal y la bitácora. | Paso 29 (`DEC-3`, `D-106`) | `Notificacion` y `Evento` históricos sin alteración. |
