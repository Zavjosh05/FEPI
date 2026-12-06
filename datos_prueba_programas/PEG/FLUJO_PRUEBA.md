# Flujo de prueba completo — PEG (Programa Estatal de Guardabosques (PEG))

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
| `del_amecameca` | Ventanilla de la Delegación: registro, requisitos, notificaciones, firma y entregas |
| `dir_dpf` | Instancia Ejecutora: validación, dictamen técnico, publicación, contrato, solicitudes de pago y evaluación de reportes |
| `juridica` | Dictamen jurídico, modelos de contrato, cancelaciones y requerimientos |
| `comite` | Secretaría Técnica: sesiones del CASPEG y acuerdos |
| `finanzas` | Revisión y pago de ministraciones |

## Archivos de esta carpeta que se usan en el flujo

| Paso | Archivo |
| --- | --- |
| Registro | `documentos/<clave del requisito>_PEG.pdf` (lista completa en `GUIA_PRUEBA.md`) |
| Contrato de Adhesión firmado — Guardabosque y Comisariado | `documentos/contrato_firmado_PEG.pdf` |
| Credencial gratuita de Guardabosque entregada | `documentos/credencial_guardabosque_PEG.pdf` |
| Estado de cuenta bancaria a nombre del Guardabosque | `documentos/comprobante_cuenta_guardabosque_PEG.pdf` |
| Reporte mensual de actividades — Junio 2026 | `documentos/reporte_mensual_junio_PEG.pdf` |
| Acuse de recibo del depósito firmado por el Guardabosque | `documentos/acuse_deposito_ministracion_1_PEG.pdf` |
| e.firma de prueba | `../firma_electronica/` (ver `GUIA_PRUEBA.md`, sección 4) |

## Parte 1 · Solicitud nueva con los archivos de esta carpeta (recepción y dictamen)

| # | Quién | Dónde | Qué hacer | Estado esperado |
| --- | --- | --- | --- | --- |
| 1 | `del_amecameca` | Bandeja → **Registrar solicitud** | Captura los datos de `GUIA_PRUEBA.md` (sección 1) y adjunta todos los documentos obligatorios. Pulsa **Registrar solicitud y generar acuse** y anota el folio | Solicitud recibida, con acuse de recepción |
| 1-A | `del_amecameca` | Registro (variante R-1) | Repite el registro con otro predio marcando un documento obligatorio como **Faltante** con motivo | Solicitud recibida **sin acuse**; Aviso de documentación faltante en PDF enviado al correo (5 días hábiles) |
| 1-B | `del_amecameca` | Pestaña **Requisitos** de la solicitud 1-A | **Revisar** → **Entregado** con su archivo | El sistema emite el acuse de recepción |
| 2 | `del_amecameca` | Pestaña **Requisitos** | **Enviar expediente digital a la Dirección** | En revisión de la Dirección |
| 3 | `dir_dpf` | Pestaña **Validación** → **Abrir pantalla de validación** | Variante con faltantes: marca un requisito como **Faltante** con su observación y **Emitir aviso de faltantes** | Aviso de faltantes |
| 4 | `del_amecameca` | Pestaña **Validación** | **Registrar notificación a la persona solicitante**; en **Requisitos** marca lo faltante como entregado y **Reenviar a la Dirección con los faltantes** | En revisión de la Dirección |
| 5 | `dir_dpf` | Pantalla de validación | Sin faltantes: **Validar expediente** | Validado · en dictamen |
| 6 | `dir_dpf` | Pestaña **Dictámenes** → **Elaborar dictamen técnico** | Lista de verificación y puntaje 8.1.2; resultado **Factible** con su superficie. Abre el PDF `DT-…` | Validado · en dictamen (falta el jurídico) |
| 7 | `juridica` | Pestaña **Dictámenes** → **Elaborar dictamen jurídico** | Documentación legal válida, propiedad o legal posesión y cotejo con el Listado de Incumplidas; resultado **Procedente**. Abre el PDF `DJ-…` | Dictaminada |
| 8 | `comite` | Menú **Dictamen y Comité** → **Sesiones del Comité** | **Nueva sesión de aprobación** (con 5 días hábiles (1 día si es extraordinaria) de anticipación como mínimo), **Agregar documento**, **Enviar convocatoria** y **Generar propuesta** de listados | Dictaminada (en la propuesta de listados) |
| 9 | `comite` | La misma sesión, **después de su fecha y hora** | **Registrar acta con los listados aprobados** (quórum, asistentes y votación). Desde aquí sigue la parte 2 con tu folio o con los de la demostración | Aprobada (persona beneficiaria) |

> **Por qué la parte 2 usa la demostración.** El acta solo se registra después de la sesión, y la convocatoria exige 5 días hábiles (1 día si es extraordinaria) de anticipación; los plazos de firma y de pago también corren con la fecha real. Para no esperar, la parte 2 sigue el trámite con expedientes que la demostración deja en cada etapa. Si esperas a la fecha de la sesión, puedes seguir con tu propio folio en el mismo orden.

### Pruebas negativas del flujo

1. Envía a la Dirección con un requisito sin revisar o faltante → el botón no se habilita.
2. En la validación, marca un faltante sin observación → el sistema pide la observación.
3. Dictamen jurídico procedente con un documento legal «No válido» → el sistema lo impide.
4. Registrar el acta sin marcar el quórum → el sistema lo impide.
5. Registra sin correo de contacto con un faltante → en PEG el correo es obligatorio para el aviso.

## Parte 2 · Del Comité al cierre con expedientes de la demostración

Busca cada expediente por su predio en la bandeja del usuario indicado (los folios son los de una carga nueva).
Los pasos siguen el orden del trámite; cada uno usa el expediente que la demostración deja en esa etapa.

| # | Etapa | Quién | Expediente | Qué hacer | Estado esperado |
| --- | --- | --- | --- | --- | --- |
| 1 | Registro (demostración) | `del_valle` | Ejido San Lorenzo (`PEG-2026-VAL-0004`) | Pestaña «Requisitos»: compara con tu solicitud nueva (PEG no tiene pestaña «Ubicación»). | Solicitud recibida |
| 2 | Solicitud de pago | `dir_dpf` | Ejido Santa Ana (`PEG-2026-TOL-0003`) | Pestaña «Pagos»: en PEG no hay oficio de la Delegación; la Dirección de Protección Forestal envía la solicitud a Administración y Finanzas. | Ministración solicitada |
| 3 | Pago por depósito | `finanzas` | Ejido Santa Ana (`PEG-2026-TOL-0003`) | Acepta la solicitud y registra el pago por depósito. | Ministración pagada |
| 4 | Reporte mensual por el portal | `Guardabosque` | Ejido San Juan (`PEG-2026-AME-0001`) | `/portal/entrar/` con la cuenta del Guardabosque de la demostración (ver «Datos de demostración» del manual): «Mis envíos a la Delegación» → reporte mensual con `documentos/reporte_mensual_junio_PEG.pdf`. | Reporte mensual entregado · por evaluar |
| 5 | Revisión del reporte | `del_amecameca` | Ejido San Juan (`PEG-2026-AME-0001`) | Menú «Ejecución y verificación» → «Evaluación de reportes» → «Registrar la revisión». | Sin cambio (revisado) |
| 6 | Evaluación y envío al CASPEG | `dir_dpf` | Ejidos San Juan, San Bartolo y Santa Ana  | Tabla por periodo: «Guardar la evaluación» (cumple o no cumple con motivo) y «Enviar la evaluación de <periodo> al CASPEG». | Reportes evaluados · por validar en el CASPEG |
| 7 | Validación del CASPEG | `comite` | Periodo evaluado  | Sesión de seguimiento → «Registrar acuerdo» de tipo «Validación de la evaluación de reportes mensuales (por periodo)». | Actividades en ejecución (la siguiente ministración ya se puede solicitar) |
| 8 | Cierre del ejercicio | `dir_dpf → comite` | PEG 2026  | Menú «Seguimiento y cierre» → «Cierre del ejercicio»: resultados finales, padrón (muestra el núcleo agrario, no el nombre del Guardabosque) e informe anual. | Padrón publicado e informe recibido |

## Parte 3 · Lo particular de este programa

- Formato propio SOLICITUD-PEG (sin FO-PB-502); el correo de contacto es obligatorio para el aviso de faltantes.
- Lo lleva la Dirección de Protección Forestal (`dir_dpf`) y lo aprueba el CASPEG.
- Sin polígono, sin visita técnica, sin revisión satelital y sin verificación en campo.
- Fotografía del Guardabosque en `.jpg` de 160 × 200 px; cuatro ministraciones del 25 % (supuesto) por depósito.
- La ejecución son reportes mensuales: revisión de la Delegación, evaluación de `dir_dpf` y validación del CASPEG.

## Qué anotar si algo falla

- Programa, número de paso de esta guía, usuario y folio.
- El estado antes y después, y el mensaje exacto de la pantalla.
- Una captura de pantalla y, si aplica, el archivo de esta carpeta que usaste.
- Si el problema es de un plazo (vencido o por vencer), la fecha de carga de la demostración.

Con esos datos se puede repetir el paso y saber si el problema es del sistema, de los datos o de la guía.
