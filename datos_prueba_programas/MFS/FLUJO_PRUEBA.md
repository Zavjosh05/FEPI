# Flujo de prueba completo — MFS (Manejo Forestal Sustentable)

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
| Registro | `documentos/<clave del requisito>_MFS.pdf` (lista completa en `GUIA_PRUEBA.md`) |
| Terreno declarado | `poligonos/terreno_declarado_amecameca.geojson` |
| Resultado de la visita: coincide | `poligonos/poligono_tecnico_coincide_amecameca.geojson` (4 % menos de superficie, dentro del umbral de 10 %) |
| Resultado de la visita: con diferencias | `poligonos/poligono_tecnico_con_diferencias_amecameca.geojson` (25 % menos, supera el umbral) |
| Minuta de la visita técnica | `documentos/minuta_visita_tecnica_MFS.pdf` |
| Pruebas negativas del polígono | `poligonos/poligono_fuera_municipio_toluca.geojson`, `poligonos/poligono_invalido_autocruce.geojson` |
| Contrato de Adhesión firmado — MFS | `documentos/contrato_adhesion_firmado_MFS.pdf` |
| Contrato de Prestación de Servicios Técnicos (RFN vigente) | `documentos/contrato_servicios_tecnicos_PSF_MFS.pdf` |
| Carta compromiso bajo protesta de decir verdad (RFN vigente) | `documentos/carta_compromiso_prestador_MFS.pdf` |
| Cuenta bancaria mancomunada del Núcleo Agrario | `documentos/comprobante_cuenta_mancomunada_MFS.pdf` |
| Copia de Bitácora para autorización del PMF (2ª ministración) | `documentos/bitacora_autorizacion_PMF_MFS.pdf` |
| Constancia de revisión de entregable MFS | `documentos/revision_entregable_MFS.pdf` |
| e.firma de prueba | `../firma_electronica/` (ver `GUIA_PRUEBA.md`, sección 4) |

## Parte 1 · Solicitud nueva con los archivos de esta carpeta (recepción y dictamen)

| # | Quién | Dónde | Qué hacer | Estado esperado |
| --- | --- | --- | --- | --- |
| 1 | `del_amecameca` | Bandeja → **Registrar solicitud** | Captura los datos de `GUIA_PRUEBA.md` (sección 1) y adjunta todos los documentos obligatorios. Pulsa **Registrar solicitud y generar acuse** y anota el folio | Solicitud recibida, con acuse de recepción |
| 1-A | `del_amecameca` | Registro (variante R-1) | Repite el registro con otro predio marcando un documento obligatorio como **Faltante** con motivo | Solicitud recibida **sin acuse**; Aviso de documentación faltante en PDF enviado al correo (5 días hábiles) |
| 1-B | `del_amecameca` | Pestaña **Requisitos** de la solicitud 1-A | **Revisar** → **Entregado** con su archivo | El sistema emite el acuse de recepción |
| 2 | `del_amecameca` | Pestaña **Ubicación** → tarjeta «Archivo del terreno declarado» | Sube `poligonos/terreno_declarado_amecameca.geojson` (si el croquis del registro es PDF, este archivo hace que el mapa dibuje la capa «Terreno declarado») | Solicitud recibida (terreno declarado cargado) |
| 3 | `del_amecameca` | Pestaña **Ubicación** → «Asignar técnico» | Elige del catálogo: Ing. Raúl Antonio Ortega Villalobos (RFN-L3-PF-V2-0145-2021) o técnico de Delegación. Fecha programada y lugar de reunión. La visita aparece en el panel «Visitas técnicas de campo por realizar» de la bandeja | Solicitud recibida (visita asignada) |
| 4 | `del_amecameca` | Pestaña **Ubicación** → resultado de la visita | Fecha real, minuta `documentos/minuta_visita_tecnica_MFS.pdf`, resultado **Verificado: coincide** y polígono `poligonos/poligono_tecnico_coincide_amecameca.geojson` | Solicitud recibida; la tarjeta muestra traslape y diferencia de superficie (unos 4 %, umbral 10 %) |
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
5. En «Asignar técnico» revisa que también aparezcan los prestadores con RFN vigente del programa (en CC, PS y PEG no aparecen).
6. Envía a la Dirección con un requisito sin revisar o faltante → el botón no se habilita.
7. En la validación, marca un faltante sin observación → el sistema pide la observación.
8. Dictamen jurídico procedente con un documento legal «No válido» → el sistema lo impide.
9. Registrar el acta sin marcar el quórum → el sistema lo impide.

## Parte 2 · Del Comité al cierre con expedientes de la demostración

Busca cada expediente por su predio en la bandeja del usuario indicado (los folios son los de una carga nueva).
Los pasos siguen el orden del trámite; cada uno usa el expediente que la demostración deja en esa etapa.

| # | Etapa | Quién | Expediente | Qué hacer | Estado esperado |
| --- | --- | --- | --- | --- | --- |
| 1 | Registro (demostración) | `del_toluca` | Predio Agua Fría (`MFS-2026-TOL-0004`) | Pestañas «Requisitos» y «Ubicación»: compara con tu solicitud nueva (visita de campo y envío a la Dirección). | Solicitud recibida |
| 2 | Oficio y cuenta | `del_valle` | Predio El Mirador (`MFS-2026-VAL-0003`) | Pestaña «Pagos»: «Emitir el oficio de solicitud de pago» y sube `documentos/comprobante_cuenta_mancomunada_MFS.pdf`. | Contrato firmado · en ejecución (con oficio y cuenta) |
| 3 | Solicitud y pago | `dir_drff → finanzas` | Predio El Mirador (`MFS-2026-VAL-0003`) | `dir_drff` envía la solicitud a Administración y Finanzas; `finanzas` la acepta y registra el pago por transferencia. | Ministración pagada |
| 4 | Acceso del prestador | `del_amecameca` | Bosque Los Volcanes (ETF) (`MFS-2026-AME-0001`) | Pestaña «Ejecución» → «Dar acceso con su acuse» al prestador forestal (nombre, CURP y RFN del catálogo, por ejemplo RFN-L3-PF-V2-0145-2021). | Sin cambio (acuse con código de primer acceso) |
| 5 | Entregable ETF | `del_amecameca` | Bosque Los Volcanes (ETF) (`MFS-2026-AME-0001`) | Pestaña «Ejecución» → registra en ventanilla la Copia de la Bitácora con `documentos/bitacora_autorizacion_PMF_MFS.pdf` (o la envía el prestador por el portal). | Comprobación enviada · por verificar |
| 6 | Revisión del entregable | `dir_drff` | Bosque Los Volcanes (ETF) (`MFS-2026-AME-0001`) | Pestaña «Ejecución»: en MFS no hay visita ni revisión satelital; el área revisa el entregable y registra el resultado con `documentos/revision_entregable_MFS.pdf`. | Verificada |
| 7 | Segunda ministración | `dir_drff → finanzas` | Bosque Los Volcanes (ETF) (`MFS-2026-AME-0001`) | Solicita la segunda ministración (soporte: Bitácora) y págala; después «Dar por concluidas las actividades». | Actividades concluidas |
| 8 | Prórroga por causa externa | `dir_drff` | Aserradero La Cumbre (FSC) (`MFS-2026-TOL-0002`) | Pestaña «Seguimiento» → «Resolver la prórroga»: autorizada con plazo nuevo y adendum firmado (sube cualquier PDF de `documentos/`), o negada con motivo. | Actividades en ejecución |

## Parte 3 · Lo particular de este programa

- Formatos FO-PB-501-B (v6, con 8 grupos prioritarios) y FO-PB-502; núcleo agrario con Comisariado completo.
- El polígono del estudio es el Shapefile `.zip` de `MFS-REQ-17`; la visita puede hacerla personal de la Delegación o un prestador con RFN vigente.
- En la firma (solo ETF) se piden el contrato de servicios técnicos y la carta compromiso del prestador.
- No hay verificación en campo ni revisión satelital en la ejecución: el área revisa la Bitácora (ETF) o la solicitud o plan de auditoría (FSC).
- Único programa con prórroga por causa externa (adendum).

## Qué anotar si algo falla

- Programa, número de paso de esta guía, usuario y folio.
- El estado antes y después, y el mensaje exacto de la pantalla.
- Una captura de pantalla y, si aplica, el archivo de esta carpeta que usaste.
- Si el problema es de un plazo (vencido o por vencer), la fecha de carga de la demostración.

Con esos datos se puede repetir el paso y saber si el problema es del sistema, de los datos o de la guía.
