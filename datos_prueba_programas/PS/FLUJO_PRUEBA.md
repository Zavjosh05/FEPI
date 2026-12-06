# Flujo de prueba completo — PS (Plantaciones Sustentables)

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
| `del_amecameca` | Ventanilla de la Delegación: registro, requisitos, ubicación y visita de campo, notificaciones, firma, vale y entregas |
| `dir_drff` | Instancia Ejecutora: validación, dictamen técnico, publicación, contrato, solicitudes de pago y verificación |
| `juridica` | Dictamen jurídico, modelos de contrato, cancelaciones y requerimientos |
| `comite` | Secretaría Técnica: sesiones del Comité del programa y acuerdos |
| `finanzas` | Revisión y pago de ministraciones |
| `vivero` | Validación del Vale de Planta y salidas de planta |

## Archivos de esta carpeta que se usan en el flujo

| Paso | Archivo |
| --- | --- |
| Registro | `documentos/<clave del requisito>_PS.pdf` (lista completa en `GUIA_PRUEBA.md`) |
| Terreno declarado | `poligonos/terreno_declarado_tlalmanalco.geojson` |
| Resultado de la visita: coincide | `poligonos/poligono_tecnico_coincide_tlalmanalco.geojson` (4 % menos de superficie, dentro del umbral de 10 %) |
| Resultado de la visita: con diferencias | `poligonos/poligono_tecnico_con_diferencias_tlalmanalco.geojson` (25 % menos, supera el umbral) |
| Minuta de la visita técnica | `documentos/minuta_visita_tecnica_PS.pdf` |
| Pruebas negativas del polígono | `poligonos/poligono_fuera_municipio_toluca.geojson`, `poligonos/poligono_invalido_autocruce.geojson` |
| Contrato de Adhesión firmado — Plantaciones Sustentables | `documentos/contrato_firmado_PS.pdf` |
| Estado de cuenta bancario — PS | `documentos/comprobante_cuenta_bancaria_PS.pdf` |
| Carta compromiso para Vale de Planta anticipado (opcional) | `documentos/carta_compromiso_vale_planta_PS.pdf` |
| Formato de verificación en campo — PS (sobrevivencia y superficie) | `documentos/formato_verificacion_campo_PS.pdf` |
| e.firma de prueba | `../firma_electronica/` (ver `GUIA_PRUEBA.md`, sección 4) |

## Parte 1 · Solicitud nueva con los archivos de esta carpeta (recepción y dictamen)

| # | Quién | Dónde | Qué hacer | Estado esperado |
| --- | --- | --- | --- | --- |
| 1 | `del_amecameca` | Bandeja → **Registrar solicitud** | Captura los datos de `GUIA_PRUEBA.md` (sección 1) y adjunta todos los documentos obligatorios. Pulsa **Registrar solicitud y generar acuse** y anota el folio | Solicitud recibida, con acuse de recepción |
| 1-A | `del_amecameca` | Registro (variante R-1) | Repite el registro con otro predio marcando un documento obligatorio como **Faltante** con motivo | Solicitud recibida **sin acuse**; Aviso de documentación faltante en PDF enviado al correo (5 días hábiles) |
| 1-B | `del_amecameca` | Pestaña **Requisitos** de la solicitud 1-A | **Revisar** → **Entregado** con su archivo | El sistema emite el acuse de recepción |
| 2 | `del_amecameca` | Pestaña **Ubicación** → tarjeta «Archivo del terreno declarado» | Sube `poligonos/terreno_declarado_tlalmanalco.geojson` (si el croquis del registro es PDF, este archivo hace que el mapa dibuje la capa «Terreno declarado») | Solicitud recibida (terreno declarado cargado) |
| 3 | `del_amecameca` | Pestaña **Ubicación** → «Asignar técnico» | Elige del catálogo: Ing. Patricia Hernández Gómez (Delegación Amecameca — PS NO usa RFN). Fecha programada y lugar de reunión. La visita aparece en el panel «Visitas técnicas de campo por realizar» de la bandeja | Solicitud recibida (visita asignada) |
| 4 | `del_amecameca` | Pestaña **Ubicación** → resultado de la visita | Fecha real, minuta `documentos/minuta_visita_tecnica_PS.pdf`, resultado **Verificado: coincide** y polígono `poligonos/poligono_tecnico_coincide_tlalmanalco.geojson` | Solicitud recibida; la tarjeta muestra traslape y diferencia de superficie (unos 4 %, umbral 10 %) |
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
2. Registra la visita como **Verificado con diferencias** con `poligonos/poligono_tecnico_con_diferencias_tlalmanalco.geojson` → la diferencia de superficie (unos 25 %) supera el umbral de 10 % y el dictamen técnico lo señala en el análisis cartográfico.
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
| 1 | Notificación y cita a firma | `del_toluca` | Rancho La Huerta (`PS-2026-TOL-0002`) | Menú «Publicación y contrato» → «Notificaciones» → «Registrar notificación»; la pantalla muestra el plazo de la cita a firma. | Persona beneficiaria notificada |
| 2 | Firma | `del_amecameca` | Plantación Los Pinos (`PS-2026-AME-0001`) | Menú «Publicación y contrato» → «Firmas» → «Registrar la firma» con `documentos/contrato_firmado_PS.pdf`. Al cargar la demostración queda a un día hábil de vencer: si ya venció, el sistema no la recibe (es lo esperado). | Contrato firmado · en ejecución |
| 3 | Sin firma en plazo | `dir_drff` | Cañada Seca (`PS-2026-VAL-0005`) | Pestaña «Contrato» → «Liberar el recurso» con motivo. | Recurso liberado |
| 4 | Vale de Planta | `del_amecameca` | Plantación Los Pinos (ya firmada) (`PS-2026-AME-0001`) | Menú «Publicación y contrato» → «Vales» → «Entregar el vale» (planta propuesta, vivero, fecha). Vigencia: 30 días naturales. | Vale de Planta entregado · por surtir |
| 5 | Salida de planta | `vivero` | Mirador de los Pinos (`PS-2026-AME-0003`) | Menú «Publicación y contrato» → «Planta»: «Validar el vale» con su folio y «Entregar planta» por lo que falta (sin pasar lo autorizado). | Planta entregada |
| 6 | Vale vencido (negativa) | `vivero` | Ladera Verde (`PS-2026-TOL-0004`) | Intenta «Validar el vale»: un vale vencido no es válido. En PS las reglas no prevén reposición. | Sin cambio |
| 7 | Pago | `finanzas` | Plantación El Cedro (`PS-2026-AME-0006`) | Menú «Pagos» → «Pagos»: acepta la solicitud y registra el pago (70 %). | Ministración pagada |
| 8 | Revisión satelital y verificación | `del_toluca` | Plantación La Mesa (`PS-2026-TOL-0007`) | Pestaña «Ejecución»: revisa la verificación con ajuste ya registrada (superficie y sobrevivencia) y ejecuta una revisión satelital para comparar. | Verificada (sin cambio) |
| 9 | Segunda ministración proporcional | `dir_drff` | Plantación La Mesa (`PS-2026-TOL-0007`) | Pestaña «Pagos»: solicita la segunda ministración; el importe es la superficie verificada por el monto por hectárea menos lo ya ministrado. | Ministración solicitada |

## Parte 3 · Lo particular de este programa

- Formatos FO-PB-501-A y FO-PB-502; no hay requisito de croquis: el terreno declarado se sube en la tarjeta de «Ubicación».
- Persona física: hasta 2 polígonos si es de hasta 1 ha; 5 en los demás casos. No admite prestadores externos con RFN.
- Vale de Planta con vigencia de 30 días naturales; sin reposición. La notificación incluye la cita a firma.
- Verificación con sobrevivencia; segunda ministración proporcional a lo verificado.

## Qué anotar si algo falla

- Programa, número de paso de esta guía, usuario y folio.
- El estado antes y después, y el mensaje exacto de la pantalla.
- Una captura de pantalla y, si aplica, el archivo de esta carpeta que usaste.
- Si el problema es de un plazo (vencido o por vencer), la fecha de carga de la demostración.

Con esos datos se puede repetir el paso y saber si el problema es del sistema, de los datos o de la guía.
