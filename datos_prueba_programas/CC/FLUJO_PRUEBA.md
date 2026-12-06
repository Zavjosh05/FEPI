# Flujo de prueba completo — CC (Capturando Carbono)

Guía para recorrer el trámite de punta a punta en la interfaz, paso a paso, con el usuario de cada paso y el estado
que debe quedar. Complementa a [`GUIA_PRUEBA.md`](GUIA_PRUEBA.md), que trae los datos de captura, los documentos
del registro y las pruebas negativas del formulario.

## Antes de empezar

1. Levanta el sistema desde `sistema/` (en Windows, con `wsl` delante): `docker compose down -v` y luego
   `docker compose up --build`. Así la demostración se carga con la fecha de hoy y los expedientes de la parte 2
   quedan en el estado que dice esta guía.
2. Entra en **http://localhost:8080/entrar/**. Todos los usuarios usan la contraseña de demostración
   **`Probosque2026`** (solo para pruebas locales). Cambia de usuario con **Salir**.
3. Después de cada paso revisa el estado en la cabecera del expediente y compáralo con la columna «Estado esperado».
   Si no coincide, anota el paso, el usuario, el folio y el mensaje de la pantalla (sección «Qué anotar si algo falla»).

| Usuario | Para qué se usa en este programa |
| --- | --- |
| `del_amecameca` | Ventanilla de la Delegación: registro, requisitos, ubicación y visita de campo, notificaciones, firma y entregas |
| `dir_drff` | Instancia Ejecutora: validación, dictamen técnico, publicación, contrato, solicitudes de pago y verificación |
| `juridica` | Dictamen jurídico, modelos de contrato, cancelaciones y requerimientos |
| `comite` | Secretaría Técnica: sesiones del Comité del programa y acuerdos |
| `finanzas` | Revisión y pago de ministraciones |

## Archivos de esta carpeta que se usan en el flujo

| Paso | Archivo |
| --- | --- |
| Registro | `documentos/<clave del requisito>_CC.pdf` (lista completa en `GUIA_PRUEBA.md`) |
| Terreno declarado | `poligonos/terreno_declarado_amecameca.geojson` |
| Resultado de la visita: coincide | `poligonos/poligono_tecnico_coincide_amecameca.geojson` (4 % menos de superficie, dentro del umbral de 10 %) |
| Resultado de la visita: con diferencias | `poligonos/poligono_tecnico_con_diferencias_amecameca.geojson` (25 % menos, supera el umbral) |
| Minuta de la visita técnica | `documentos/minuta_visita_tecnica_CC.pdf` |
| Pruebas negativas del polígono | `poligonos/poligono_fuera_municipio_toluca.geojson`, `poligonos/poligono_invalido_autocruce.geojson` |
| Contrato de Adhesión firmado — Capturando Carbono | `documentos/contrato_firmado_CC.pdf` |
| Estado de cuenta con CLABE interbancaria — CC | `documentos/comprobante_cuenta_bancaria_CC.pdf` |
| FO-PB-520-B Propuesta de actividades CC | `documentos/propuesta_actividades_FO_PB_520_B.pdf` |
| FO-PB-509-A Informe Final de Actividades CC | `documentos/informe_final_FO_PB_509_A.pdf` |
| Minuta de verificación en campo — CC | `documentos/minuta_verificacion_campo_CC.pdf` |
| e.firma de prueba | `../firma_electronica/` (ver `GUIA_PRUEBA.md`, sección 4) |

## Parte 1 · Solicitud nueva con los archivos de esta carpeta (recepción y dictamen)

| # | Quién | Dónde | Qué hacer | Estado esperado |
| --- | --- | --- | --- | --- |
| 1 | `del_amecameca` | Bandeja → **Registrar solicitud** | Captura los datos de `GUIA_PRUEBA.md` (sección 1) y adjunta todos los documentos obligatorios. Pulsa **Registrar solicitud y generar acuse** y anota el folio | Solicitud recibida, con acuse de recepción |
| 1-A | `del_amecameca` | Registro (variante R-1) | Repite el registro con otro predio marcando un documento obligatorio como **Faltante** con motivo | Solicitud recibida **sin acuse**; Aviso de documentación faltante en PDF enviado al correo (5 días hábiles) |
| 1-B | `del_amecameca` | Pestaña **Requisitos** de la solicitud 1-A | **Revisar** → **Entregado** con su archivo | El sistema emite el acuse de recepción |
| 2 | `del_amecameca` | Pestaña **Ubicación** → tarjeta «Archivo del terreno declarado» | Sube `poligonos/terreno_declarado_amecameca.geojson` (si el croquis del registro es PDF, este archivo hace que el mapa dibuje la capa «Terreno declarado») | Solicitud recibida (terreno declarado cargado) |
| 3 | `del_amecameca` | Pestaña **Ubicación** → «Asignar técnico» | Elige del catálogo: Ing. Carlos Alberto Morales Reyes (Delegación Amecameca — CC NO usa RFN). Fecha programada y lugar de reunión. La visita aparece en el panel «Visitas técnicas de campo por realizar» de la bandeja | Solicitud recibida (visita asignada) |
| 4 | `del_amecameca` | Pestaña **Ubicación** → resultado de la visita | Fecha real, minuta `documentos/minuta_visita_tecnica_CC.pdf`, resultado **Verificado: coincide** y polígono `poligonos/poligono_tecnico_coincide_amecameca.geojson` | Solicitud recibida; la tarjeta muestra traslape y diferencia de superficie (unos 4 %, umbral 10 %) |
| 5 | `del_amecameca` | Pestaña **Requisitos** | **Enviar expediente digital a la Dirección** | En revisión de la Dirección |
| 6 | `dir_drff` | Pestaña **Validación** → **Abrir pantalla de validación** | Variante con faltantes: marca un requisito como **Faltante** con su observación y **Emitir aviso de faltantes** | Aviso de faltantes |
| 7 | `del_amecameca` | Pestaña **Validación** | **Registrar notificación a la persona solicitante**; en **Requisitos** marca lo faltante como entregado y **Reenviar a la Dirección con los faltantes** | En revisión de la Dirección |
| 8 | `dir_drff` | Pantalla de validación | Sin faltantes: **Validar expediente** | Validado · en dictamen |
| 9 | `dir_drff` | Pestaña **Dictámenes** → **Elaborar dictamen técnico** | Lista de verificación; resultado **Factible** con su superficie (no mayor que la del polígono levantado). Abre el PDF `DT-…` | Validado · en dictamen (falta el jurídico) |
| 10 | `juridica` | Pestaña **Dictámenes** → **Elaborar dictamen jurídico** | Documentación legal válida, propiedad o legal posesión y cotejo con el Listado de Incumplidas; resultado **Procedente**. Abre el PDF `DJ-…` | Dictaminada |
| 11 | `comite` | Menú **Dictamen y Comité** → **Sesiones del Comité** | **Nueva sesión de aprobación** (con 3 días hábiles (24 horas si es extraordinaria) de anticipación como mínimo), **Agregar documento**, **Enviar convocatoria** y **Generar propuesta** de listados | Dictaminada (en la propuesta de listados) |
| 12 | `comite` | La misma sesión, **después de su fecha y hora** | **Registrar acta con los listados aprobados** (quórum, asistentes y votación). Desde aquí sigue la parte 2 con tu folio o con los de la demostración | Aprobada (persona beneficiaria) |

> **Por qué la parte 2 usa la demostración.** El acta solo se registra después de la sesión, y la convocatoria exige 3 días hábiles (24 horas si es extraordinaria) de anticipación; los plazos de firma y de pago también corren con la fecha real. Para no esperar, la parte 2 sigue el trámite con expedientes que la demostración deja en cada etapa. Si esperas a la fecha de la sesión, puedes seguir con tu propio folio en el mismo orden.

### Pruebas negativas del flujo

1. Intenta el dictamen técnico antes de registrar la visita verificada → el sistema lo impide («No se puede emitir el dictamen técnico sin una visita de campo verificada»).
2. Registra la visita como **Verificado con diferencias** con `poligonos/poligono_tecnico_con_diferencias_amecameca.geojson` → la diferencia de superficie (unos 25 %) supera el umbral de 10 % y el dictamen técnico lo señala en el análisis cartográfico.
3. Registra una visita como **No verificado** sin motivo → el sistema pide el motivo; con motivo, el dictamen técnico no puede ser factible.
4. Como resultado de la visita sube `poligonos/poligono_fuera_municipio_toluca.geojson` o `poligonos/poligono_invalido_autocruce.geojson` → se rechaza.
5. En «Asignar técnico» revisa que solo aparezca personal de la propia Delegación (este programa no admite prestadores con RFN).
6. Envía a la Dirección con un requisito sin revisar o faltante → el botón no se habilita.
7. En la validación, marca un faltante sin observación → el sistema pide la observación.
8. Dictamen jurídico procedente con un documento legal «No válido» → el sistema lo impide.
9. Registrar el acta sin marcar el quórum → el sistema lo impide.

## Parte 2 · Del Comité al cierre con expedientes de la demostración

Busca cada expediente por su predio en la bandeja del usuario indicado (los folios son los de una carga nueva).
Los pasos siguen el orden del trámite; cada uno usa el expediente que la demostración deja en esa etapa.

| # | Etapa | Quién | Expediente | Qué hacer | Estado esperado |
| --- | --- | --- | --- | --- | --- |
| 1 | Comité (consulta) | `comite` | Sesiones SO-CC-2026-01 y SO-CC-2026-02  | Menú «Dictamen y Comité» → «Sesiones del Comité»: revisa convocatoria, listados, acta y acuerdos de una sesión ya celebrada. | Sin cambio |
| 2 | Publicación | `dir_drff` | Predio Agua Blanca y Las Trojes (`CC-2026-TOL-0005 · CC-2026-VAL-0011`) | Menú «Publicación y contrato» → «Publicación»: abre la sesión, indica dónde se publica y pulsa «Publicar los listados». Después busca el folio en `/contrato/resultados/` sin sesión. | Resultados publicados · por notificar |
| 3 | Notificación | `del_amecameca` | Potrero Viejo (`CC-2026-AME-0012`) | Menú «Publicación y contrato» → «Notificaciones» → «Registrar notificación» (medio, fecha y hora). | Persona beneficiaria notificada |
| 4 | Modelo de contrato | `juridica` | Plantilla base de CC  | Menú «Publicación y contrato» → «Modelos»: abre la plantilla base de CC y pulsa «Registrar la revisión» para validarla (antes, `dir_drff` quita la marca «BORRADOR» con «Guardar versión nueva»). | Modelo validado |
| 5 | Contrato | `dir_drff` | Potrero Viejo (`CC-2026-AME-0012`) | Pestaña «Contrato» → «Elaborar el contrato» con el modelo validado y después «Enviar a la Delegación». | Contrato en la Delegación · por firmar |
| 6 | Firma | `del_amecameca` | Potrero Viejo (`CC-2026-AME-0012`) | Menú «Publicación y contrato» → «Firmas» → «Registrar la firma»: firma autógrafa digitalizada con `documentos/contrato_firmado_CC.pdf` y todos los puntos de verificación marcados. Descarga el acuse «Acceso al portal». | Contrato firmado · en ejecución |
| 7 | Oficio y cuenta | `del_amecameca` | Predio Santa Cruz (`CC-2026-AME-0016`) | Pestaña «Pagos»: «Emitir el oficio de solicitud de pago» y sube `documentos/comprobante_cuenta_bancaria_CC.pdf` como comprobante de la cuenta. | Contrato firmado · en ejecución (con oficio y cuenta) |
| 8 | Solicitud de pago | `dir_drff` | Predio Santa Cruz (`CC-2026-AME-0016`) | Pestaña «Pagos»: revisa la lista de soportes y pulsa «Enviar la solicitud a Administración y Finanzas». | Ministración solicitada |
| 9 | Pago | `finanzas` | Predio Las Palomas (`CC-2026-TOL-0014`) | Menú «Pagos» → «Pagos»: «Aceptar la solicitud» y «Registrar el pago» (transferencia, referencia, fecha e importe igual al solicitado). | Ministración pagada |
| 10 | Comprobación en ventanilla | `del_toluca` | Predio Las Palomas (`CC-2026-TOL-0014`) | Pestaña «Ejecución» → «Registrar una entrega recibida en ventanilla»: Informe Final con `documentos/informe_final_FO_PB_509_A.pdf`. Si el primer envío solo registra el inicio de actividades, registra la entrega otra vez. | Comprobación enviada · por verificar |
| 11 | Revisión satelital | `del_toluca` | Predio Las Palomas (`CC-2026-TOL-0014`) | Pestaña «Ejecución» → «Ejecutar revisión satelital». Sin los rásters de la Calculadora la tarjeta dice «Revisión satelital no disponible»: es lo esperado. | Sin cambio (la revisión nunca cambia el estado) |
| 12 | Verificación en campo | `del_toluca` | Predio Las Palomas (`CC-2026-TOL-0014`) | Pestaña «Ejecución» → «Verificación en campo»: documento `documentos/minuta_verificacion_campo_CC.pdf`, fecha, técnico de la Delegación y superficie verificada; «Registrar el resultado con su acuse». La tarjeta liga la última revisión satelital. | Verificada |
| 13 | Conclusión | `dir_drff` | Predio Las Palomas (`CC-2026-TOL-0014`) | Si ya no queda ministración por pagar, «Dar por concluidas las actividades»; si queda la segunda, solicítala (pago proporcional a lo verificado). | Actividades concluidas (o Ministración solicitada) |
| 14 | Cierre del expediente | `dir_drff` | Predio La Ciénega (`CC-2026-AME-0013`) | Pestaña «Seguimiento» → «Cerrar el expediente». | Ejercicio cerrado |
| 15 | Alterno A · faltantes | `del_valle` | Rancho El Capulín (`CC-2026-VAL-0004`) | Pestaña «Validación»: «Registrar notificación a la persona solicitante»; marca lo faltante como entregado en «Requisitos» y «Reenviar a la Dirección con los faltantes». | En revisión de la Dirección |
| 16 | Alterno B · no factible | `juridica` | Cerro de la Cruz (`CC-2026-VAL-0010`) | Consulta: la persona está en el Listado de Incumplidas (menú «Incumplidas») y el expediente quedó no factible. | No factible (sin cambio) |

## Parte 3 · Lo particular de este programa

- Formatos FO-PB-501-A (v15) y FO-PB-502 (v14); persona física en este caso.
- Usa polígono, visita técnica de campo y revisión satelital. No admite prestadores externos con RFN.
- Pago por transferencia: 100 % en una ministración hasta 5 ha; 70 y 30 % arriba de 5 ha.
- Sin Vale de Planta. Comprobación: aviso de término e Informe Final (FO-PB-509-A); verificación con minuta.

## Qué anotar si algo falla

- Programa, número de paso de esta guía, usuario y folio.
- El estado antes y después, y el mensaje exacto de la pantalla.
- Una captura de pantalla y, si aplica, el archivo de esta carpeta que usaste.
- Si el problema es de un plazo (vencido o por vencer), la fecha de carga de la demostración.

Con esos datos se puede repetir el paso y saber si el problema es del sistema, de los datos o de la guía.
