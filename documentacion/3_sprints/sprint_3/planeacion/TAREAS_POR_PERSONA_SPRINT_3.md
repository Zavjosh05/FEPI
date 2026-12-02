# Tareas por persona del sprint 3

Detalle de los paquetes de trabajo de la [Planeación del sprint 3](PLANEACION_SPRINT_3.md), agrupados por responsable.
Cada tarea dice qué se buscaba, **cómo se diseñó** (las decisiones y su porqué), **cómo se ejecutó** (qué se construyó y
dónde está), cómo se comprobó y el commit donde quedó en `main`. Los criterios de aceptación son los vigentes en
`sistema/especificacion/modelo.json`, con el criterio de trazabilidad que el profesor pidió el 23 de noviembre.

| Persona | Rol | Paquetes | Puntos |
| --- | --- | --- | ---: |
| Joshua | Coordinación, núcleo y cierre del ejercicio | T46 Base de M4 y M6 · T53 HU-6.3 · T56 Cierre técnico · T60 Resumen · T61 Coordinación · T62b Trazabilidad de M4 y M6 | 19 |
| Omar | Portal, comprobaciones y verificación; pruebas | T47 Portal · T48 HU-4.1 · T49 HU-4.2 · T58 Tropiezos · T59 Verificación final | 18 |
| Cin | Reglas, reportes de Guardabosques, incumplimientos y especies | T44 Reglas de MFS · T45 Reglas de Guardabosques · T50 HU-4.3 · T52 HU-6.2 · T55 HU-7.5 | 19 |
| Angel | Calculadora, lista de espera e integración | T51 HU-6.1 · T54 HU-7.4 · T57 Recorridos · T62a Bajas y reasignaciones | 19 |

**Convenciones que comparten todos** (las mismas de los sprints 1 y 2):

- Rutas relativas a `sistema/` salvo que se diga otra cosa.
- Pruebas con el identificador de la historia en el nombre; un commit por historia verificada.
- Requisitos, plazos y montos como datos, nunca en el código.
- Cada estado se cambia solo con `Expediente.cambiar_estado`, que valida contra la tabla de transiciones y escribe la
  bitácora; todo aviso sale por `nucleo.notificaciones` y todo plazo se pide a `nucleo.plazos.vencimiento`.
- **Nuevas en el sprint 3:**
  - Lo que la persona envía por el portal entra por el **mismo servicio** que la entrega en ventanilla, con el mismo acuse.
  - Los soportes de pago que dependen de la ejecución se enchufan a `pagos.solicitudes.FUENTES` (`entregable`,
    `verificacion_campo`, `evaluacion_reportes`), sin tocar M5.
  - Lo que el sistema detecta solo (omisión vencida, cheque sin cobrar, reporte no entregado) queda **señalado** y lo
    confirma una persona (P-08).
  - Cada prueba tiene un límite de cinco minutos.

[[SALTO]]

## Joshua — Coordinación, núcleo y cierre del ejercicio (19 puntos)

### T46 · Base de M4 y M6 (8 puntos)

**Qué se buscaba.** Que los seis programas recorran el trámite completo y que las historias de M4 y M6 se construyan sin
tocar el núcleo.

**Cómo se diseñó.**

- **Quién solicita y quién recibe.** En Guardabosques solicita el núcleo agrario y la persona beneficiaria es el
  Guardabosque: `Expediente.persona_beneficiaria` y la propiedad `beneficiaria`; el contrato es del Guardabosque y menciona
  al núcleo.
- **Estados de M4 y M6** como datos en `datos/flujo_tramite.json` (ejecución, comprobación, verificación, sustitución, caso
  fortuito, omisiones, suspensión, cancelación, devolución, cierre), con la unidad que hace cada paso.
- **Plazos con evento de arranque** (`datos/sistema.json` → `usos_de_plazo`): entrega de la comprobación desde la fecha
  límite de conclusión (R-04: es plazo de entrega, no de visita), interés de la segunda persona beneficiaria desde el
  fallecimiento, subsanar omisiones con el plazo que fija el área, reporte mensual al fin del mes en curso.
- **Panel «Por vencer»** en cada bandeja (`nucleo/avisos.py`): solo avisa, no cambia estados.

**Cómo se ejecutó.** Cinco partes, una por commit (S3-02a a S3-02e): MFS y Guardabosques de punta a punta, estados y
transiciones, cuentas del portal externo (con Omar, T47), plazos y avisos, y las apps `ejecucion` y `seguimiento` vacías pero
listas (pestañas «Ejecución» y «Seguimiento», `registro.py`, demostración de MFS y Guardabosques).

**Cómo se comprobó.** `test_nucleo_mfs_peg.py` (12), `test_nucleo_flujo_m4_m6.py` (7), `test_nucleo_apps_ejecucion_seguimiento.py`
(4) y `test_nucleo_avisos_plazo.py`.

**Commits:** `5a67840`, `bf3e900`, `9536ab9`, `93d55a3` y `99fe534`.

### T53 · Cierre del ejercicio (HU-6.3, 3 puntos)

**Historia.** Como personal del área responsable del programa, quiero integrar los resultados finales, el padrón y el
informe anual del ejercicio, para cerrar el ejercicio y cumplir con la Ley de Transparencia.

**Criterios de aceptación:**

1. Los resultados finales coinciden con las verificaciones y los pagos.
2. El padrón está publicado y actualizado.
3. Existe la fecha y la hora del envío del informe al Comité.
4. Queda en la base de datos el registro de quién hizo cada acción, con la fecha y la hora y los valores anteriores y nuevos
   (trazabilidad).

**Cómo se diseñó.**

- **Resultados finales** por programa y ejercicio, una fila por persona beneficiaria: aprobado, verificado, pagado,
  reintegrado, liberado y reasignado.
- **Comprobación**: señala pagado mayor que lo aprobado, verificado sin pago, pagado sin la verificación que la regla exige,
  cancelado sin requerimiento resuelto y otras diferencias, definidas como datos (`datos/seguimiento.json` → `cierre`). Una
  diferencia grave impide cerrar.
- **Padrón público** sin cuenta (`/padron/`), calculado en cada consulta para que refleje bajas y sustituciones; nunca
  publica CURP, RFC, domicilio, teléfono, correo ni cuenta. En Guardabosques muestra el núcleo agrario y no el nombre del
  Guardabosque (decisión propia por confirmar).
- **Informe anual** en PDF con acuse del envío y de la recepción por la Secretaría Técnica.

**Cómo se ejecutó.** `seguimiento/cierre.py`, `seguimiento/models/cierre.py` (`CierreExpediente`, `CierreEjercicio` —unifica la publicación del padrón y el informe anual, consolidación D-50—), `vistas/cierre.py`, `vistas/padron.py` y sus plantillas; pantalla «Cierre del ejercicio» y enlace al padrón en
la pantalla de entrada. No se agregaron transiciones.

**Cómo se comprobó.** 14 pruebas en `test_hu_6_3.py` y el recorrido `e2e/test_recorrido_hu_6_3.py` (capturas `hu_6_3_*`).

**Commit:** `f7e8687`.

### T56 · Cierre técnico (2 puntos)

Modelo de datos con ejecución y seguimiento (`docs/modelo_datos.md`, ocho áreas), README del sistema al día y revisión de
todas las pantallas con los datos de demostración y cada usuario: ninguna habla de «sprint» ni de identificadores de
historia. **Commit:** `b147b95`.

### T60 · Resumen del sprint (2 puntos) y T61 · Coordinación (2 puntos)

`documentacion/3_sprints/sprint_3/Resumen_sprint_3.pdf` (problemática, arquitectura, qué se trabajó, cobertura de
necesidades, Reglas de Operación, Calculadora, comprobación, forma de trabajo y estado final), con diagramas y anexo de
capturas. La coordinación revisó cada historia (commits, capturas y batería completa) antes de aceptarla y llevó el tablero
y la bitácora.

### T62b · Trazabilidad de M4 y M6 y demostración con la fecha de corte del día (2 puntos; parte de T62)

Historial (django-simple-history) en todos los modelos de `ejecucion`, `seguimiento` y `portal`, con el usuario siempre
registrado, y sus registros en la pestaña «Trazabilidad» del expediente (D-35). La demostración de M4 y M6 toma como «hoy»
el día en que se carga (D-37). **Commits:** `9f5fd39` y `c3b9d80`.

[[SALTO]]

## Omar — Portal, comprobaciones y verificación; pruebas (18 puntos)

### T47 · Portal de personas beneficiarias (3 puntos)

**Qué se buscaba.** Que la persona beneficiaria pueda enviar sus comprobaciones y consultar su expediente sin ir a la
Delegación (decisión S2-05).

**Cómo se diseñó.**

- **Alta al firmar:** al registrar la firma del contrato (HU-3.3) se crea la cuenta externa (usuario = CURP) con un código de
  primer acceso de un solo uso, impreso en un acuse que se entrega en persona (no hay correo ni SMS). Sin CURP válida (persona
  jurídico colectiva, núcleo agrario) solo hay consulta con folio y código.
- **Entrada separada** (`/portal/entrar/`): el personal no entra al portal ni la cuenta externa al sistema.
- **Qué ve:** solo sus expedientes; lo ajeno da 404 y `SoloPortalMiddleware` lo regresa a «Mis expedientes».

**Cómo se ejecutó.** App `portal` (`CuentaExterna`, `AccesoExpediente`, `CodigoConsulta`; `portal/cuentas.py`, vistas,
plantillas y middleware), enganchada a `extensiones.AL_FIRMAR`. **Pruebas:** `test_portal.py`. **Commit:** `9536ab9`.

### T48 · Envío de comprobaciones (HU-4.1, 5 puntos)

**Historia.** Como persona beneficiaria, quiero enviar mis avisos, informes y reportes a la Delegación, para comprobar mis
actividades dentro del plazo.

**Criterios de aceptación:**

1. Cada envío tiene su acuse con la fecha y la hora.
2. Una entrega en persona en la Delegación tiene el mismo registro.
3. Queda en la base de datos el registro de quién hizo cada acción, con la fecha y la hora y los valores anteriores y nuevos
   (trazabilidad).

**Cómo se diseñó.**

- **Qué se envía, por programa**, como datos con su numeral y línea (`datos/ejecucion.json`): aviso de término, Informe
  Final, caso fortuito, Bitácora o Plan de auditoría en MFS, reporte mensual y acuse de depósito en Guardabosques.
- **Un solo servicio para los dos medios** (`registrar_envio`): desde el portal la persona con cuenta; en ventanilla la
  Delegación, que anota quién entrega. Cada envío deja acuse, documento con huella SHA-256, bitácora, hito y la calificación
  del plazo. **Fuera de plazo se registra igual** y queda señalado.
- **MFS:** la Bitácora o el Plan de auditoría son el soporte de su segunda ministración (fuente `entregable`).

**Cómo se ejecutó.** `ejecucion/models/comprobaciones.py`, `ejecucion/comprobaciones.py`, vistas del personal y del portal,
pestaña «Ejecución», menú «Ejecución» y panel «Comprobaciones recibidas por el portal, por revisar».

**Cómo se comprobó.** 17 pruebas en `test_hu_4_1.py` y el recorrido `e2e/test_recorrido_hu_4_1.py` (capturas `hu_4_1_*`).

**Commit:** `9b3149c`.

### T49 · Verificación en campo (HU-4.2, 5 puntos)

**Historia.** Como personal de la Delegación, quiero registrar el resultado de la verificación en campo y sus incidencias,
para determinar el pago o el trámite que corresponde.

**Criterios de aceptación:**

1. Existe el resultado de la verificación con la superficie verificada y su ajuste, dentro del plazo del programa.
2. Cada incidencia tiene su tipo y el documento que la avala.
3. Queda en la base de datos el registro de quién hizo cada acción, con la fecha y la hora y los valores anteriores y nuevos
   (trazabilidad).

**Cómo se diseñó.**

- **Quién verifica y con qué documento**, por programa: la Delegación con el Informe Final, el formato o la minuta; en MFS el
  área responsable revisa el entregable; Guardabosques no tiene verificación en campo.
- **Resultado:** superficie verificada (no mayor que la aprobada), su ajuste y la sobrevivencia en PS y RHF; «incumplimiento»
  si el ajuste queda debajo del 70 % o hay una incidencia de incumplimiento.
- **Segunda ministración proporcional** donde las reglas dicen «la parte proporcional del porcentaje realizado» (CC, PS y
  RHF): superficie verificada por monto por hectárea menos lo ya pagado. PSAHEM no lo dice y paga el 30 % completo (duda).
- **Incidencias** con tipo y documento; el gancho `extensiones.AL_INCIDENCIA` se lo pasa a HU-6.2.

**Cómo se ejecutó.** `ejecucion/models/verificacion.py` (`Verificacion`, `Incidencia`), `ejecucion/verificacion.py`, la fuente
`verificacion_campo` de los soportes de pago y el ajuste del monto por `extensiones.AJUSTES_MONTO`.

**Cómo se comprobó.** 16 pruebas en `test_hu_4_2.py`, el recorrido `e2e/test_recorrido_hu_4_2.py` (capturas `hu_4_2_*`) y
`test_sprint_3_recorrido_ejecucion.py` (CC, PS, RHF, PSAHEM y MFS de la primera a la segunda ministración pagada).

**Commit:** `030688c`.

### T58 · Tropiezos de interfaz y pruebas que no se cuelgan (2 puntos)

Los recorridos completos encontraron un error y varios detalles (P-33 a P-38), corregidos dentro del sprint: el acuse de un
envío por el portal nombraba siempre a la persona beneficiaria aunque enviara el prestador; las once pestañas del expediente
no cabían en una pantalla de portátil; la tabla de plazos no mostraba la fecha fijada para subsanar; el padrón mezclaba la
hora real con el reloj simulado; y el prestador de servicios forestales no tenía acceso al portal (P-35). Además, después de
una corrida que se quedó detenida unas seis horas, cada prueba tiene un límite de cinco minutos.
**Commits:** `46ea534`, `d321cbe` y `d856dc3`.

### T59 · Verificación final (3 puntos)

Batería completa con todos los PDF reales (564 sin navegador y 40 recorridos; una omitida a propósito, la del documento
ligero), las 77 pruebas de la Calculadora y el sistema levantado sobre una base nueva, recorrido en el navegador.

[[SALTO]]

## Cin — Reglas, reportes de Guardabosques, incumplimientos y especies (19 puntos)

### T44 y T45 · Reglas de MFS y de Guardabosques (3 puntos cada una)

Extracción de las Reglas de Operación de Manejo Forestal Sustentable y de Guardabosques (con su Convocatoria) a
`reglas/MFS.json` y `reglas/PEG.json`, cada dato con su numeral y su línea del texto, como en los cuatro programas
anteriores. Lo que las reglas no dicen quedó anotado como supuesto o duda (por ejemplo, las 4 ministraciones del 25 % de
Guardabosques, R-18, y la prórroga de MFS, R-17). **Commits:** `1a192d4` y `eb0c4dd`.

### T50 · Evaluación de reportes (HU-4.3, 3 puntos)

**Historia.** Como personal del área responsable del programa, quiero evaluar por periodo los reportes mensuales de cada
Guardabosque, para que el CASPEG valide la evaluación antes de cada pago.

**Criterios de aceptación:**

1. Existe la evaluación por Guardabosque y por periodo.
2. Queda identificado quién no entregó su reporte.
3. Queda en la base de datos el registro de quién hizo cada acción, con la fecha y la hora y los valores anteriores y nuevos
   (trazabilidad).

**Cómo se diseñó.**

- **Quién hace qué:** la Delegación revisa cada reporte; la Dirección de Protección Forestal evalúa por Guardabosque y por
  periodo («cumple» o «no cumple» con motivo) y envía la evaluación al CASPEG, que la valida con un acuerdo de su sesión.
- **«No entregó» en automático:** un periodo terminado sin reporte queda señalado en la tabla por periodo (criterio 2).
- **Pago:** la ministración pide que cada periodo que cubre esté evaluado «cumple», enviado y validado. Qué meses cubre cada
  ministración no lo dicen las reglas: reparto configurable desde el mes de la firma (1, 2, 2 y el resto), dicho en pantalla.
- **No cambia el estado del expediente:** un Guardabosque tiene periodos en etapas distintas a la vez.

**Cómo se ejecutó.** `ejecucion/models/reportes.py` (`EvaluacionPeriodo`, `EnvioEvaluacion`; revisión de reportes integrada en `ejecucion.Comprobacion`, consolidación D-50),
`ejecucion/reportes.py`, menú «Evaluación de reportes» y la fuente `evaluacion_reportes` de los soportes de pago.

**Cómo se comprobó.** 15 pruebas en `test_hu_4_3.py` y el recorrido `e2e/test_recorrido_hu_4_3.py` (capturas `hu_4_3_*`).

**Commit:** `133dc4a`.

### T52 · Incumplimientos y reintegros (HU-6.2, 5 puntos)

**Historia.** Como personal del área responsable del programa, quiero dar seguimiento a las omisiones, la suspensión, la
cancelación y la devolución del recurso, para que los incumplimientos se corrijan o se sancionen.

**Criterios de aceptación:**

1. Cada omisión tiene su plazo para corregirse.
2. Un apoyo cancelado tiene su requerimiento de devolución con el monto y la cuenta para el depósito.
3. La persona con apoyo cancelado está en el Listado de Personas Beneficiarias Incumplidas.
4. Queda en la base de datos el registro de quién hizo cada acción, con la fecha y la hora y los valores anteriores y nuevos
   (trazabilidad).

**Cómo se diseñó.**

- **Omisiones con fecha límite obligatoria** que fija el área, porque las reglas no dan días; el sistema la vigila.
- **Lo que prepara el sistema y confirma una persona:** omisión vencida → propuesta de cancelación; cheque vencido sin
  cobrar → baja; reporte de Guardabosque no entregado → suspensión y, con tres, baja; faltantes vencidos → desecho.
- **Cancelación** (la cumple la Unidad Jurídica): inscripción en el Listado de Incumplidas, recurso liberado y requerimiento
  con el monto (lo ministrado, o lo ministrado de más según la verificación, más la planta no establecida) y la cuenta que
  registra Administración y Finanzas por programa. En PSAHEM la cuenta queda como duda.
- **Reintegro:** Administración y Finanzas registra el depósito y el importe vuelve como recurso liberado.

**Cómo se ejecutó.** `seguimiento/models/incumplimientos.py` (`AvisoOmision`, `Senalamiento`, `CuentaReintegro`,
`Requerimiento`), `seguimiento/incumplimientos.py` y la página «Incumplimientos y reintegros».

**Cómo se comprobó.** 14 pruebas en `test_hu_6_2.py` y el recorrido `e2e/test_recorrido_hu_6_2.py` (capturas `hu_6_2_*`).

**Commit:** `1e0c644`.

### T55 · Especies por municipio (HU-7.5, 5 puntos)

**Historia.** Como integrante del equipo desarrollador, quiero integrar las especies que registra el inventario forestal de
CONAFOR en cada municipio, para conocer la composición del bosque.

**Criterios de aceptación:**

1. Cada municipio tiene su lista de especies registradas, con el periodo del inventario.
2. Un municipio sin registros queda señalado.

**Cómo se diseñó y ejecutó.** Del Inventario Nacional Forestal y de Suelos 2015–2020 (10,391 árboles en 135 conglomerados de
una malla de 5 km; la investigación de los datos fue T35 del sprint 2): 55 de los 125 municipios tienen registros; los demás
dicen «sin registros en el inventario», no «sin especies», porque el muestreo no los tocó. Solo el 56 % de los registros llega
a especie. `calculadora/src/especies_infys.py` arma los datos y la página los muestra por municipio. La licencia de estos
datos está por confirmar con CONAFOR.

**Cómo se comprobó.** 18 pruebas en `calculadora/pruebas/test_hu_7_5_especies_por_municipio.py`.

**Commit:** `807186c`.

[[SALTO]]

## Angel — Calculadora, lista de espera e integración (19 puntos)

### T51 · Lista de espera y sustituciones (HU-6.1, 5 puntos)

**Historia.** Como personal del área responsable del programa, quiero proponer al Comité la reasignación del recurso
liberado, las sustituciones y la atención de los casos especiales, para aprovechar todo el presupuesto.

**Criterios de aceptación:**

1. Cada propuesta indica el recurso liberado y sigue el orden de la lista de espera.
2. Cada solicitud de sustitución o de desistimiento tiene su acuse con la fecha y la hora.
3. Queda en la base de datos el registro de quién hizo cada acción, con la fecha y la hora y los valores anteriores y nuevos
   (trazabilidad).

**Cómo se diseñó.**

- **Recurso liberado** registrado solo (contrato sin firma, baja, caso fortuito, ajuste de la verificación), cada uno con su
  origen y su acuse.
- **Propuesta de reasignación** que recorre la lista de espera en orden y se detiene en la primera a la que ya no le alcanza
  (decisión propia, configurable). La Secretaría Técnica la lleva al Comité y, al cumplirse el acuerdo, se ejecuta.
- **Sustitución, desistimiento, caso fortuito, sobrevivencia menor y prórroga de MFS** con su propuesta y su acuerdo;
  fallecimiento con los 30 días hábiles de la segunda persona beneficiaria (en Guardabosques, baja).

**Cómo se ejecutó.** `seguimiento/models/reasignacion.py` (`Propuesta`, `SolicitudPersona`, `Prorroga`),
`seguimiento/reasignacion.py`, página «Seguimiento» y pestaña «Seguimiento».

**Cómo se comprobó.** 19 pruebas en `test_hu_6_1.py` y el recorrido `e2e/test_recorrido_hu_6_1.py` (capturas `hu_6_1_*`).

**Commit:** `80c4b9d`.

### T54 · Cambio de uso del suelo (HU-7.4, 8 puntos)

**Historia.** Como integrante del equipo desarrollador, quiero clasificar el uso del suelo al que pasó el terreno donde se
perdió masa forestal, para conocer las causas del cambio.

**Criterios de aceptación:**

1. La pérdida está clasificada como agrícola, urbana u otra, con el año y la fuente de los datos.
2. Un año sin datos de uso del suelo queda señalado.

**Cómo se diseñó y ejecutó.** No hay uso del suelo oficial posterior a la Serie VII del INEGI, así que se estima: un bosque
aleatorio clasifica las imágenes Sentinel-2 del año, entrenado con las clases no forestales de esa serie (agrícola,
pecuario, urbano, otro). Su exactitud medida es de 55 % (kappa 0.39) y la página lo dice junto con el año y la fuente; es una
estimación, no un dato oficial. Un periodo sin clasificación dice «sin dato».

**Cómo se comprobó.** 16 pruebas en `calculadora/pruebas/test_hu_7_4_cambio_de_uso_del_suelo.py`.

**Commit:** `545b692`.

### T57 · Recorridos completos y capturas (3 puntos)

- **Por servicios** (`test_sprint_3_recorrido_completo.py`): una solicitud por programa de la solicitud al padrón (registro,
  dictámenes, Comité, publicación, contrato y firma con la cuenta del portal, planta donde aplica, ministraciones,
  comprobación, verificación, cierre, padrón e informe anual), Guardabosques con siete periodos de reportes y cuatro
  ministraciones, un incumplimiento hasta el reintegro y una reasignación hasta la firma.
- **Por la interfaz** (`e2e/test_recorrido_sprint_3_completo.py`, capturas `s3_11_*`): Capturando Carbono de la firma al
  padrón público con un cambio de usuario en cada relevo (incluida la persona en el portal) y el ciclo de reportes de
  Guardabosques.

**Commits:** `e68c3c2` y `980ba3c`.

### T62a · Un solo registro de bajas y reasignaciones (3 puntos; parte de T62)

Observación del profesor del 23 de noviembre: HU-2.4 (acuerdos del Comité) y HU-6.1/HU-6.2 (propuestas del área) registraban
bajas y reasignaciones en lugares distintos. Ahora todo sale, entra o se libera en `dictamen.MovimientoListado`, y el recurso
por reasignar es lo que salió o se liberó menos lo que entró (D-34). **Commit:** `8712a39`.

[[SALTO]]

## Resumen de entregables por persona

| Persona | Commits | Pruebas propias | Capturas |
| --- | --- | --- | --- |
| Joshua | `5a67840`, `bf3e900`, `93d55a3`, `99fe534`, `f7e8687`, `b147b95`, `9f5fd39`, `c3b9d80` | 23 de la base + 14 de HU-6.3 + avisos de plazo | `hu_6_3_*` |
| Omar | `9536ab9`, `9b3149c`, `030688c`, `46ea534`, `d321cbe`, `d856dc3` | portal + 17 de HU-4.1 + 16 de HU-4.2 + recorrido de ejecución | `hu_4_1_*`, `hu_4_2_*` |
| Cin | `1a192d4`, `eb0c4dd`, `133dc4a`, `1e0c644`, `807186c` | 15 de HU-4.3 + 14 de HU-6.2 + 18 de HU-7.5 | `hu_4_3_*`, `hu_6_2_*`, `hu_7_5_*` |
| Angel | `80c4b9d`, `545b692`, `e68c3c2`, `980ba3c`, `8712a39` | 19 de HU-6.1 + 16 de HU-7.4 + los recorridos completos | `hu_6_1_*`, `hu_7_4_*`, `s3_11_*` |

## Cómo se integró el trabajo de las cuatro personas

1. **El primer día:** Cin deja las reglas de MFS y Guardabosques (dos unidades de proceso en paralelo) y Angel arranca la
   Calculadora, que no depende del sistema.
2. **Base antes que historias:** Joshua termina la base de M4 y M6 y Omar el portal; con eso el resto avanza sin tocar el
   núcleo.
3. **Cada app, un solo punto de enganche:** `ejecucion` y `seguimiento` se conectan con su `registro.py` y los ganchos de
   `nucleo/extensiones.py` (`AL_INCIDENCIA`, `AL_REPORTE_INCUMPLIDO`, `AL_LIBERAR_RECURSO`, `AJUSTES_MONTO`, `SECCIONES_PORTAL`).
4. **De la comprobación al cierre, en cadena:** Omar recibe y verifica; Cin evalúa los reportes de Guardabosques y atiende los
   incumplimientos; Angel reasigna lo liberado; Joshua cierra con los resultados de todos.
5. **Prueba de todo junto:** Angel hace los recorridos completos; los tropiezos regresan a Omar, que además hace la
   verificación final con los PDF reales.
6. **Revisión antes de aceptar:** Joshua revisa cada historia, corre la batería completa y registra en la bitácora las
   decisiones y las dudas para el cliente.
7. **Observaciones del profesor:** Angel une el registro de bajas y reasignaciones y Joshua extiende la trazabilidad a M4 y M6
   (T62), con una sola integración y una sola corrida de la batería completa.
