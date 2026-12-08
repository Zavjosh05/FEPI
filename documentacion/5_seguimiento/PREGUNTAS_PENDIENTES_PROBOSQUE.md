# Preguntas pendientes para PROBOSQUE

**Sistema de programas de PROBOSQUE · rama `mejoras-operacion` · actualizado el 8 de diciembre de 2026**

Este documento junta **solo las preguntas que siguen abiertas**. De cada una dice:

- **Cómo se llega ahí:** en qué paso del trámite aparece, quién lo hace y en qué pantalla.
- **Por qué se pregunta:** qué dicen (o no dicen) las Reglas de Operación 2026 (ROP) y los formatos.
- **Qué hace hoy el sistema:** el supuesto con el que funciona mientras no haya respuesta.
- **Qué necesitamos:** la respuesta concreta que se espera.

Las preguntas van en el orden del trámite. El identificador entre paréntesis es el renglón de la bitácora
(`documentacion/5_seguimiento/BITACORA.md`) o del informe de auditoría donde está el detalle. Joshua es quien las lleva
al cliente (AGENTS.md).

| Parte | Qué trae | Preguntas |
| --- | --- | --- |
| A | Decisiones que el equipo tomó el 5 de diciembre en nombre del cliente y que PROBOSQUE debe confirmar | A-1 a A-10 |
| B | Dudas de las ROP que quedaron abiertas desde los sprints | B-1 a B-16 |
| C | Lo que se le pide al cliente que entregue | C-1 a C-3 |
| D | Preguntas derivadas del plan de mejoras de operación (`mejoras-operacion`, 8-dic-2026) | D-1 a D-8 |

---

## Parte A · Decisiones del 5 de diciembre para confirmar

Estas ya están construidas en el sistema. Si PROBOSQUE responde distinto, hay que cambiarlas.

### A-1 · El acuse de recepción solo se entrega con la documentación completa (R-1)

- **Cómo se llega ahí.** La Delegación (`del_amecameca`) registra la solicitud en «Registrar solicitud». Desde esta
  versión, el registro y la carga de documentos son un solo paso: los documentos se suben en el mismo formulario.
  Si falta un documento obligatorio, se marca «Faltante».
- **Por qué se pregunta.** Las ROP (por ejemplo, CC 8.1.1.2 fr. XIV) dicen que la Delegación «informará lo conducente
  conforme al acuse» y da **5 días hábiles desde la recepción** para entregar lo faltante, sin pasar del cierre de la
  Convocatoria; si no se completa, la solicitud «se tendrá por desechada». La lectura literal es que el acuse se
  entrega aunque falten documentos. El equipo pidió lo contrario: que el acuse salga solo con todo completo.
- **Qué hace hoy el sistema.** Registra la solicitud con folio en «Solicitud recibida», **no emite el acuse**, genera el
  «Aviso de documentación faltante» en PDF (con lo que falta y la fecha límite de 5 días hábiles) y lo manda por
  correo electrónico. La persona debe acudir a la Delegación con lo que falta. Al completar en plazo, el sistema emite
  el acuse de recepción. Si no completa, la Delegación la tiene por desechada.
- **Qué necesitamos.** Que PROBOSQUE confirme que el aviso por correo sustituye al acuse mientras falten documentos, o
  que diga si el acuse se debe dar desde el primer momento, como dice el texto.

### A-2 · Actas del núcleo agrario siempre obligatorias (M-06)

- **Cómo se llega ahí.** En el registro, cuando el tipo de persona es núcleo agrario (ejido o comunidad), en la lista
  de documentos de PS y RHF.
- **Por qué se pregunta.** El formato FO-PB-501-A (apartado IV, puntos 5 y 6) pide a «Ejidos y Comunidades» el acta de
  incorporación al programa y el acta de elección de los órganos de representación. En las reglas de PS y RHF esas
  actas aparecían ligadas a que se solicitara por representante legal.
- **Qué hace hoy el sistema.** Las pide **siempre** a los núcleos agrarios en CC, MFS, PS, RHF y PSAHEM.
- **Qué necesitamos.** Confirmar que las dos actas son obligatorias para todo núcleo agrario, haya o no representante
  legal.

### A-3 · e.firma opcional y sin consulta de revocación (A-06)

- **Cómo se llega ahí.** En el registro (para firmar el acuse) y en «Firmas» (para firmar el contrato), la Delegación
  puede adjuntar el certificado `.cer`, la llave `.key` y la contraseña.
- **Por qué se pregunta.** Las ROP no piden firma electrónica. El sistema la ofrece como mejora y la valida localmente
  (vigencia, uso de la llave, Autoridad Certificadora de confianza y RFC o CURP del firmante), pero **no consulta en
  línea al SAT** si el certificado fue revocado.
- **Qué hace hoy el sistema.** La e.firma es opcional. Sin ella, el acuse lleva un sello de integridad del sistema
  que dice expresamente que no es e.firma; el contrato puede registrarse con firma autógrafa digitalizada.
- **Qué necesitamos.** Confirmar que la e.firma queda opcional y que es aceptable no consultar la revocación ante el
  SAT. Si se quiere, indicar qué Autoridades Certificadoras del SAT se configuran en producción.

### A-4 · Formato propio de la solicitud de Guardabosques (M-09)

- **Cómo se llega ahí.** En el registro, al elegir el Programa Estatal de Guardabosques (PEG).
- **Por qué se pregunta.** Las ROP publican los formatos FO-PB-501-A, FO-PB-501-B y FO-PB-502, pero **no el formato de
  solicitud de PEG**.
- **Qué hace hoy el sistema.** Usa un formato propio («SOLICITUD-PEG»): datos del núcleo agrario y su Comisariado,
  datos del Guardabosque con fotografía de 160 × 200 px y la declaratoria bajo protesta. El correo de contacto es
  obligatorio para poder mandar el aviso de faltantes.
- **Qué necesitamos.** El formato oficial de PEG, o la confirmación de que el formato propio sirve.

### A-5 · Formatos del polígono de MFS (B-04)

- **Cómo se llega ahí.** En el registro de Manejo Forestal Sustentable, requisito MFS-REQ-17 (polígono del estudio).
- **Por qué se pregunta.** El FO-PB-501-B (apartado IV, punto 8) pide el polígono «en formato shapefiles».
- **Qué hace hoy el sistema.** Acepta Shapefile en `.zip`, GeoJSON y KML.
- **Qué necesitamos.** Confirmar que se aceptan los tres o si solo debe aceptarse Shapefile.

### A-6 · El Vale de Planta ya no se entrega después del primer pago (B-07)

- **Cómo se llega ahí.** En PS y RHF, después de la firma del contrato, la Delegación entrega el Vale en «Vales».
- **Por qué se pregunta.** Las ROP de PS y RHF (derechos de la persona beneficiaria) permiten recibir el vale **antes de la firma**
  del contrato, con carta compromiso, una vez aprobado por el Comité y publicados los resultados. No dicen nada de
  entregarlo después de la primera ministración, y el sistema lo permitía.
- **Qué hace hoy el sistema.** El vale se emite antes de la firma (con carta compromiso) o con el contrato firmado,
  pero ya no desde «Ministración pagada».
- **Qué necesitamos.** Confirmar que no hay casos en que el vale se entregue después del primer pago.

### A-7 · A quién alcanza el cotejo con el Listado de Incumplidas (N-05)

- **Cómo se llega ahí.** La Unidad Jurídica (`juridica`), en «Elaborar dictamen jurídico».
- **Por qué se pregunta.** Las ROP piden no apoyar a quien está en el Listado de Personas Beneficiarias Incumplidas,
  pero no dicen si el cotejo alcanza solo al titular o también a quienes lo acompañan.
- **Qué hace hoy el sistema.** Coteja a todos: titular, Guardabosque, segunda persona beneficiaria, integrantes del
  Comisariado y representante legal. Si coincide la CURP, bloquea; si solo coincide el nombre, pide descartar la
  homonimia con justificación.
- **Qué necesitamos.** Confirmar que el cotejo es para todos, o decir a quiénes se limita.

### A-8 · Visita técnica de campo antes del dictamen (Cambio 1)

- **Cómo se llega ahí.** En la pestaña «Ubicación» del expediente, la Delegación sube el archivo del terreno
  declarado, asigna un técnico del catálogo (fecha y lugar de reunión) y registra el resultado de la visita con el
  polígono levantado. Después, la Dirección elabora el dictamen técnico.
- **Por qué se pregunta.** El comprobante del FO-PB-501-A trae «Lugar de reunión y fecha para visita técnica de campo»,
  pero las ROP no dicen en qué momento es obligatoria la visita, ni qué diferencia entre lo declarado y lo levantado
  se tolera. Además, en PS y RHF las ROP no piden un archivo separado del terreno.
- **Qué hace hoy el sistema.**
    - Exige una visita «Verificado» antes del dictamen técnico; el envío a la Dirección no la exige.
    - Calcula el traslape y la diferencia de superficie, y la señala cuando pasa de **10 %**.
    - En PS y RHF acepta un croquis o polígono de referencia en la tarjeta del terreno declarado.
- **Qué necesitamos.**
    1. ¿La visita debe estar hecha antes del dictamen técnico, o puede ser después?
    2. ¿Qué diferencia de superficie se tolera (hoy, 10 %)?
    3. En PS y RHF, ¿qué documento del terreno entrega la persona?

### A-9 · Revisión satelital como apoyo (Cambio 2)

- **Cómo se llega ahí.** En la pestaña «Ejecución», antes de la verificación en campo (CC, PS, RHF y PSAHEM), la
  Delegación o la Dirección pulsan «Ejecutar revisión satelital».
- **Por qué se pregunta.** **No está en las ROP.** Es una herramienta de gabinete que usa los resultados de la
  Calculadora forestal (Sentinel-2 a 10 m, con un umbral provisional de vegetación) para dar un indicador preliminar.
- **Qué hace hoy el sistema.** Muestra «Probable cumplimiento», «Posible incumplimiento» o «No concluyente», con sus
  limitaciones (poco confiable en polígonos de menos de 0.5 ha y no ve planta joven). **Nunca cambia el estado,
  nunca autoriza pagos y no sustituye la visita.** Al registrar la verificación en campo, dice si el campo la
  confirmó o no.
- **Qué necesitamos.** Confirmar que PROBOSQUE quiere usarla como apoyo y, si es así, con qué umbrales por programa.

### A-10 · Cargos del apartado I.3 en sociedades (R-21)

- **Cómo se llega ahí.** En el registro, al capturar los datos de la persona solicitante con FO-PB-501-A o FO-PB-501-B.
- **Por qué se pregunta.** El apartado I.3 de los dos formatos tiene filas para persona solicitante o Presidente(a),
  Secretario(a), Tesorero(a) y segunda persona beneficiaria, sin decir a qué tipo de persona aplica cada fila.
- **Qué hace hoy el sistema.** Pide Presidencia, Secretaría y Tesorería, con CURP, solo a los **núcleos agrarios**. Las
  sociedades (personas jurídico colectivas) registran a su representante legal.
- **Qué necesitamos.** Saber si las sociedades también deben capturar esos tres cargos.

---

## Parte B · Dudas de las ROP abiertas desde los sprints

Las ROP no dicen estas cosas, o se contradicen. El sistema funciona con el supuesto indicado, que se ve en pantalla
y se cambia en los archivos de reglas sin tocar el código.

### Recepción y validación

**B-1 · Municipios que atiende cada Delegación (R-02).**

- *Cómo se llega ahí:* al elegir el municipio del predio en el registro, el sistema dice qué Delegación lo atiende y
  no deja registrar en otra.
- *Por qué:* la tabla sale de la Convocatoria (9 Delegaciones, 125 municipios), pero no se ha confirmado.
- *Qué hace hoy el sistema:* usa la tabla tal cual, marcada «por confirmar».
- *Qué necesitamos:* confirmar la tabla.

**B-2 · Días que da la Dirección para entregar faltantes (R-12).**

- *Cómo se llega ahí:* la Dirección (`dir_drff`) revisa el expediente enviado por la Delegación y pulsa «Emitir
  aviso de faltantes».
- *Por qué:* las ROP distinguen dos momentos. En ventanilla son 5 días hábiles desde la recepción (A-1). En la
  revisión de la Dirección (10.1 fr. V) no dan número de días.
- *Qué hace hoy el sistema:* da 5 días hábiles desde el aviso de la Dirección.
- *Qué necesitamos:* cuántos días se dan en la revisión de la Dirección.

**B-3 · Desde cuándo corren los 10 días de PEG (R-19).**

- *Cómo se llega ahí:* al registrar una solicitud de Guardabosques con faltantes.
- *Por qué:* PEG no da plazo para completar faltantes; solo dice que PROBOSQUE notifica en 10 días naturales, sin
  decir desde cuándo.
- *Qué hace hoy el sistema:* cuenta los 10 días desde la recepción, y el aviso dice «sin plazo en las reglas».
- *Qué necesitamos:* desde cuándo corren y si la persona tiene plazo para completar.

### Dictamen y Comité

**B-4 · Orden de prioridad en Capturando Carbono (R-06).**

- *Cómo se llega ahí:* la Secretaría Técnica (`comite`) pulsa «Generar propuesta» de listados en la sesión de
  aprobación.
- *Por qué:* CC habla de «puntaje más alto» pero no publica tabla de puntos.
- *Qué hace hoy el sistema:* propone reforestaciones primero, luego refrendos, y desempata por fecha y hora de
  registro. El Comité puede ajustarlo dejando constancia en el acta.
- *Qué necesitamos:* la tabla de puntaje de CC o la confirmación del orden.

**B-5 · Datos ilegibles o ambiguos de MFS (R-17).**

- *Cómo se llega ahí:* en el registro y el dictamen de Manejo Forestal Sustentable, al calcular el concepto y el
  monto.
- *Por qué:* en el texto de las ROP no se lee bien:
    - la superficie de los conceptos ETF 5 y 6 («mayores a 7 ha» o «a 10 ha»);
    - la matriz de ubicación por tipo de bosque;
    - las columnas del cuadro de montos FSC.
- *Qué hace hoy el sistema:* usa la lectura más probable, marcada como supuesto.
- *Qué necesitamos:* el original legible de esas tablas.

### Publicación, contrato y planta

**B-6 · Plazos que las ROP no dan en días (R-05).**

- *Cómo se llega ahí:* cuando la Dirección publica resultados, cuando Administración y Finanzas paga y cuando se pide
  un reintegro.
- *Por qué:* las ROP no dan plazo en días para publicar resultados, pagar ni reintegrar.
- *Qué hace hoy el sistema:* registra la fecha y hora, sin calcular vencimiento.
- *Qué necesitamos:* si hay plazos internos para esos tres pasos.

**B-7 · Formatos que no vienen en las ROP (R-07).**

- *Cómo se llega ahí:* al elaborar el contrato («Modelos»), al emitir el oficio de solicitud de pago y al recibir el
  Informe Final.
- *Por qué:* faltan los formatos FO-PB-509-A (Informe Final) y FO-PB-520-B (propuesta de actividades), el modelo del
  Contrato de Adhesión y el oficio de solicitud de pago.
- *Qué hace hoy el sistema:* el contrato sale de un modelo que valida la Unidad Jurídica, y el oficio lleva la marca
  «BORRADOR».
- *Qué necesitamos:* los formatos oficiales.

**B-8 · Vale de Planta de PS: días y reposición (R-13).**

- *Cómo se llega ahí:* la Delegación entrega el vale y el vivero (`vivero`) lo valida al surtir la planta.
- *Por qué:* PS dice que la planta se recoge en «30 días» sin decir si son hábiles, y no prevé reponer un vale
  vencido (RHF sí).
- *Qué hace hoy el sistema:* 30 días naturales y sin reposición en PS.
- *Qué necesitamos:* si son naturales o hábiles y si un vale vencido de PS se puede reponer.

**B-9 · Planta por hectárea de RHF (R-15).**

- *Cómo se llega ahí:* al entregar el vale, el sistema propone especie y cantidad según la superficie aprobada.
- *Por qué:* el cuadro de planta por hectárea sale desordenado en el texto y en el PDF de las ROP.
- *Qué hace hoy el sistema:* usa la lectura más probable.
- *Qué necesitamos:* el cuadro legible.

### Pagos

**B-10 · Quién solicita el pago a la Fiduciaria en PSAHEM (R-16).**

- *Cómo se llega ahí:* después de que Administración y Finanzas acepta la solicitud de pago de PSAHEM.
- *Por qué:* las ROP lo dicen en dos lugares de forma distinta. 10.1 fr. X y XIV dicen que remite la Secretaría
  Técnica del Comité Técnico; la historia HU-5.2 lo ponía en Administración y Finanzas.
- *Qué hace hoy el sistema:* remite la Secretaría Técnica (`comite`), con 5 días hábiles.
- *Qué necesitamos:* confirmar quién remite.

**B-11 · Segunda ministración de PSAHEM (D-18).**

- *Cómo se llega ahí:* la Dirección solicita la segunda ministración después de la verificación en campo.
- *Por qué:* en CC, PS y RHF las ROP dicen «la parte proporcional del porcentaje realizado»; en PSAHEM no lo dicen.
- *Qué hace hoy el sistema:* paga el 30 % completo en PSAHEM y lo proporcional en CC, PS y RHF.
- *Qué necesitamos:* si en PSAHEM el 30 % también es proporcional a lo verificado.

**B-12 · Cheques de PSAHEM y Reglamento del Comité Técnico (R-14).**

- *Cómo se llega ahí:* la Fiduciaria emite el cheque y la Delegación lo entrega; el Comité Técnico sesiona para
  instruir el pago.
- *Por qué:* los 3 meses para cobrar el cheque no dicen desde cuándo corren, y la anticipación de las sesiones del
  Comité Técnico remite a un Reglamento Interno que no está en las ROP.
- *Qué hace hoy el sistema:* cuenta los 3 meses desde la entrega a la persona; no valida la anticipación de esas
  sesiones.
- *Qué necesitamos:* desde cuándo corre el cobro y el Reglamento Interno.

**B-13 · Ministraciones y reportes de Guardabosques (R-18 y D-19).**

- *Cómo se llega ahí:* la Dirección de Protección Forestal (`dir_dpf`) evalúa los reportes mensuales y solicita cada
  ministración.
- *Por qué:* las ROP dan $25,550 al año en 4 ministraciones, pero no dicen cuánto es cada una, ni el calendario de
  reportes, ni qué meses cubre cada pago.
- *Qué hace hoy el sistema:* 25 % cada una, 12 reportes mensuales, y cada ministración cubre 1, 2, 2 meses y el resto
  desde el mes de la firma. Todo marcado como supuesto en pantalla.
- *Qué necesitamos:* el reparto, el calendario y qué periodos cubre cada pago.

### Ejecución, seguimiento y cierre

**B-14 · Prórroga de MFS (R-17).**

- *Cómo se llega ahí:* en «Seguimiento», la Delegación registra la solicitud de prórroga por causa externa y el área
  la resuelve.
- *Por qué:* las ROP (10.1.1 n) solo dicen que el plazo «puede ampliarse a través del instrumento legal
  correspondiente», sin decir quién la pide, quién la autoriza ni por cuánto.
- *Qué hace hoy el sistema:* la pide la Delegación y la resuelve el área responsable con un adendum.
- *Qué necesitamos:* quién la pide, quién la autoriza y el límite.

**B-15 · Reasignación del recurso liberado y reintegros (D-20, D-21 y P-40).**

- *Cómo se llega ahí:* en «Seguimiento», el área propone al Comité reasignar a la lista de espera lo liberado por
  bajas, cancelaciones o reintegros; la Unidad Jurídica emite el requerimiento y Administración y Finanzas registra
  el depósito.
- *Por qué:* las ROP piden reasignar en orden de prelación, pero no dicen:
    - qué hacer si lo liberado no alcanza para la siguiente solicitud;
    - si los resultados publicados se vuelven a publicar con las reasignadas;
    - cuál es la cuenta real para reintegros (en PSAHEM aparece como de PROBOSQUE y como del Fideicomiso);
    - si el valor de la planta reintegrada vuelve a la bolsa que se reasigna (la planta se entregó en especie).
- *Qué hace hoy el sistema:* la reasignación se detiene en la primera solicitud a la que no le alcanza; no se vuelve
  a publicar; la cuenta se configura; la planta reintegrada sí suma al recurso liberado.
- *Qué necesitamos:* respuesta a cada uno de los cuatro puntos.

**B-16 · Padrón público (R-20).**

- *Cómo se llega ahí:* en «Cierre del ejercicio», el área pulsa «Publicar el padrón».
- *Por qué:* las ROP remiten a la Ley de Transparencia del Estado y a los Lineamientos de los padrones (Gaceta del
  28-nov-2025), que no están en el texto.
- *Qué hace hoy el sistema:* publica folio, persona, municipio, predio, modalidad, monto, situación y alta (nunca CURP,
  RFC, domicilio, teléfono, correo ni cuenta). En PEG muestra el núcleo agrario y no el nombre del Guardabosque.
- *Qué necesitamos:* las columnas que piden los Lineamientos y si el nombre del Guardabosque se publica.

---

## Parte C · Lo que se le pide al cliente

| # | Qué se pide | Para qué |
| --- | --- | --- |
| C-1 | Datos reales anonimizados: padrón 2025, polígonos y formatos llenos (G-06) | Validar el sistema con la operación real |
| C-2 | Servidor para las demostraciones: de PROBOSQUE o un servidor privado virtual (T-12) | Mostrar el sistema fuera del equipo de desarrollo |
| C-3 | Los formatos y tablas de B-5, B-7 y B-9, y el Reglamento Interno del Comité Técnico (B-12) | Cambiar los supuestos por lo oficial |

---

## Parte D · Mejoras de operación (`mejoras-operacion`, 8 de diciembre de 2026)

Preguntas y supuestos configurables surgidos del plan de 28 mejoras (`W-46`, decisiones `D-69` a `D-77`). Los insumos I-1 a I-7 no estuvieron disponibles; el sistema opera con formatos estándar y supuestos editables que se pueden reemplazar sin cambiar el flujo cuando PROBOSQUE los entregue.

### D-1 · Folio único de solicitud y «conservar el folio» entre ejercicios (DEC-1, `D-69`)

- **Cómo se llega ahí.** En el registro y en todo el expediente (acuses, dictámenes, contratos y portal), cuando una persona o predio solicita apoyo en un ejercicio posterior o en otro programa.
- **Por qué se pregunta.** Las ROP (PSAHEM línea 1729, RHF 3019, CC 4408, PS 5640) señalan que quien ya solicitó otro programa «conservará el folio ya asignado al expediente existente», mientras que `FO-PB-501-A` pide «Folios de Refrendo / Mantenimiento (2023, 2024, 2025)».
- **Qué hace hoy el sistema.** Muestra un solo folio visible: el folio de solicitud. La liga entre solicitudes del mismo predio se guarda internamente (sin exponer `PRED-…`) y los folios de años anteriores se muestran como «Folios anteriores» donde el formato los pide.
- **Qué necesitamos.** Confirmar si «conservar el folio» significa reutilizar exactamente el mismo número de folio de solicitud o ligar las solicitudes internamente y listar los folios anteriores.

### D-2 · Formatos FO-PB-520-B y FO-PB-509-A de Capturando Carbono (Insumos I-1 e I-2)

- **Cómo se llega ahí.** En el seguimiento, verificación en campo y cierre de Capturando Carbono (expediente digital, verificador y portal de la persona beneficiaria).
- **Por qué se pregunta.** Las ROP mencionan `FO-PB-520-B` («Propuesta de actividades que permitan mantener o incrementar los almacenes de carbono», línea 4094) y `FO-PB-509-A` («Informe Final de Actividades», línea 4094), pero ninguno está publicado en la Gaceta ni en el sitio de PROBOSQUE.
- **Qué hace hoy el sistema.** Genera y captura ambos con un formato estándar que incluye la clave oficial y la leyenda «versión del sistema», con los campos exigidos por las ROP de CC (actividades comprometidas/realizadas, superficie, calendario, evidencias y firmas).
- **Qué necesitamos.** Los formatos oficiales `FO-PB-520-B` y `FO-PB-509-A` para sustituir las plantillas estándar.

### D-3 · Formato y calendario del reporte mensual del Guardabosque (Insumo I-3, PEG 8.1.7 l)

- **Cómo se llega ahí.** En el portal de personas beneficiarias y en el tablero de monitoreo mensual de PEG (`dir_dpf` y Delegación).
- **Por qué se pregunta.** Las ROP de PEG exigen reportes mensuales «en formato preestablecido» (8.1.7 l) y señalan suspensión temporal o cancelación por tres faltas continuas (8.1.9.1, línea 8838), pero no publican ni el formato ni la fecha límite de cada mes.
- **Qué hace hoy el sistema.** Usa un formulario estándar con las actividades de 8.1.7 g, h, j y m (recorridos, incendios, tala, plagas, cambio de uso de suelo) y un calendario supuesto configurable: un reporte por mes calendario desde el mes de la firma, con fecha límite al quinto día hábil del mes siguiente.
- **Qué necesitamos.** El formato oficial del reporte mensual y las fechas límite oficiales de entrega.

### D-4 · Formatos internos de visita técnica, Diagnóstico Técnico, verificación y entrega de planta (Insumo I-4)

- **Cómo se llega ahí.** Al cerrar una visita técnica de campo (técnico), una verificación de cumplimiento (verificador) o generar una minuta y constancias de validación/conclusión.
- **Por qué se pregunta.** Ninguno de estos formatos internos aparece en las ROP ni en el sitio público.
- **Qué hace hoy el sistema.** Emite formatos estándar institucionales con encabezado uniforme (Constancia de visita técnica, Acta de verificación en campo, Minuta, Constancia de validación y Constancia de conclusión).
- **Qué necesitamos.** Confirmar los formatos estándar o entregar los formatos internos vigentes de PROBOSQUE.

### D-5 · Superficie mínima de Manejo Forestal Sustentable: 7 ha vs 10 ha (Paso 11)

- **Cómo se llega ahí.** Al registrar una solicitud de MFS (modalidades ETF) y en la ficha pública de la convocatoria.
- **Por qué se pregunta.** El numeral 7.2 de las ROP de MFS fija un mínimo de 7 ha (con rangos de modalidad ETF desde >7 ha), pero el numeral 8.1.1.2 fr. XI menciona 10 ha (`minima_ha_requisitos` en `reglas/MFS.json`).
- **Qué hace hoy el sistema.** Aplica el rango de la modalidad ETF elegida y documenta la diferencia.
- **Qué necesitamos.** Confirmar cuál mínimo prevalece (7 ha o 10 ha).

### D-6 · Cifras históricas consolidadas 2016–2025 (Insumo I-7)

- **Cómo se llega ahí.** En la página pública `/historico/` (cifras por año y programa).
- **Por qué se pregunta.** El sitio de PROBOSQUE publica listados en PDF (beneficiarias, no factibles, lista de espera, incumplidas), pero no publica tablas consolidadas de personas, hectáreas y montos por año.
- **Qué hace hoy el sistema.** Calcula agregados anónimos a partir de los listados públicos (sin copiar nombres de personas) y marca «sin dato publicado» donde el PDF no incluye la cifra.
- **Qué necesitamos.** Las cifras históricas oficiales consolidadas si PROBOSQUE desea sustituir los agregados calculados.

### D-7 · Autorización de correcciones en etapas cerradas y programación de sesiones del Comité (DEC-6, DEC-7, `D-74`, `D-75`)

- **Cómo se llega ahí.** Cuando un operador solicita corregir una etapa cerrada y cuando la Secretaría Técnica programa expedientes en sesiones del Comité con cola ponderada.
- **Por qué se pregunta.** Las ROP no definen un organigrama formal de autorizaciones internas ni una regla de reparto entre sesiones cuando hay varias sesiones abiertas.
- **Qué hace hoy el sistema.** La autorización recae en el titular de la unidad responsable de la etapa (`D-75`) con trazabilidad completa; la programación en sesiones usa pesos configurables que nunca invierten la prioridad fijada por las ROP dentro del mismo programa (`D-74`).
- **Qué necesitamos.** Confirmar si el titular de cada unidad es el responsable de autorizar correcciones y si los pesos por omisión de la cola de sesiones (40 % prioridad ROP, 30 % urgencia/plazo, 15 % importancia del programa, 15 % tamaño) reflejan la operación deseada.

### D-8 · Tabla de puntaje de prelación de Manejo Forestal Sustentable (Paso 25, `D-102`)

- **Cómo se llega ahí.** En el dictamen técnico de MFS y en la prelación de la sesión del Comité, cuando las solicitudes factibles superan el presupuesto disponible.
- **Por qué se pregunta.** Las ROP de MFS establecen criterios de selección y prioridad por tipo de aprovechamiento, superficie y certificación, pero no detallan una tabla numérica única de puntajes equivalente a las de PSAHEM y PEG.
- **Qué hace hoy el sistema.** Aplica el criterio automático de prelación configurado en `sistema/datos/dictamen.json` y permite al Comité confirmar o ajustar el orden dejando constancia en el acta.
- **Qué necesitamos.** Confirmar si existe una tabla oficial de puntaje para MFS o si se mantiene la prelación configurada.

---

## Cómo registrar las respuestas

1. Joshua lleva este documento a PROBOSQUE y anota cada respuesta.
2. Cada respuesta se registra en la bitácora: el renglón cambia de «Por decidir» o «Aceptado (confirmar con PROBOSQUE)»
   a «Hecho» o «Aceptado», con la fecha y quién respondió.
3. Si una respuesta cambia una regla, se corrige el archivo `sistema/reglas/<CLAVE>.json` o `sistema/datos/…` con su
   numeral y su prueba. Si cambia una historia, va en `modelo.json`, la propuesta y `CAMBIOS_HU.md` (AGENTS.md, regla 7).
