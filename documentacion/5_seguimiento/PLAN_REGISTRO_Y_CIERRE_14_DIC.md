# Registro y cierre fiscal
> Plan de trabajo en dos partes  ·  14 de diciembre de 2026  ·  W-70

**Alcance.** Revisión del sistema de programas sobre `c2bc50f` en `mejoras-interfaz-procesos`, con revisión de PEG hasta `0d6d5aa`. Los cinco ajustes solicitados quedan en planificación. La corrección de Asignación en la bandeja se atiende por separado en P-177.
## Qué se puede aprovechar

**Padrón y estadísticas · parcial.** HU-6.3 reúne padrón, cifras económicas, CSV e informe. HU-8.2 publica resultados por ejercicio. Falta distinguir personas de folios, recuperar los incumplimientos al cierre y conciliar cuánto sigue pendiente.

**Solicitud A y B · parcial.** D-154 separó acuse y solicitud. D-155 y P-154 conservaron datos y documentos. Hoy cambia la clave del formato dentro de una plantilla común. T-04 muestra formatos informativos en blanco.

**Contrato · parcial.** El registro ya omite el archivo de PEG, pero puede acreditarlo sin evidencia. MFS todavía lo ofrece. Hay contratos válidos para demostrar la posesión del terreno.

**Lista de espera · transición existente.** HU-2.3 y HU-6.1 ya guardan la resolución del Comité. W-68 agrupa la espera dentro de Dictamen al dibujar las etapas.

**CURP · función existente.** A-02 y D-118 sugieren datos al salir del campo o pulsar el botón. U50 recupera antecedentes de refrendo. Son acciones diferentes.
## Reparto y prioridad

**Parte A · Registro.** A1 contratos y A2 CURP, después A3 documentos. Una persona coordina recepción y sus pruebas.

**Parte B · Operación y análisis.** B0 asignación, B1 espera y B2 cifras de cierre. B3 integra los indicadores. B2 puede avanzar mientras se revisa la bandeja.

**Cruce de tareas.** Se revisaron el plan del 11 de diciembre, los ajustes de registro y bandeja del 14 y las cuatro partes de W-69. Ninguna tarea pendiente identificada cubre por completo estos puntos. Conservar U48 para la integración.

---

# Parte A  /  Registro
> A1  ·  Prioridad alta  ·  Pedir cada documento en la etapa que le corresponde
## A1. Separar contratos y comprobantes de posesión

**MFS.** El contrato de servicios técnicos MFS-REQ-30 figura en 10.1.1 l), línea 8090. Retirarlo de la carga inicial y comprobar su exigibilidad al formalizar según modalidad y prestador. Conservar los datos del prestador y su registro cuando correspondan. Revisar la cobertura de ETF y FSC en `contrato/firma.py`.

**PEG.** PEG-REQ-14, 8.1.1.2 b), fracción VIII, línea 8559, remite a la etapa posterior a la aprobación. El archivo ya se omite al registrar. Diferenciar «Se solicitará al formalizar» de «Entregado» para que el sistema no lo acredite automáticamente ni lo cuente como faltante inicial.

**Qué se conserva.** El contrato de compraventa, usufructo, arrendamiento o comodato puede ser la prueba elegida de propiedad o posesión. Revisar las alternativas 10 y 11 de CC y PS según su regla. Pedir únicamente la evidencia aplicable al régimen seleccionado.

**Ejecución.** Clasificar por clave, programa y etapa en los catálogos. Alinear formulario, validación del servidor, lista de cotejo, acuse, solicitud y firma. Conservar adjuntos previos y su historial. Revisar expedientes anteriores antes de corregir marcas de entrega.

**Aceptación.** Se registra sin contrato futuro. El expediente llega a firma y ahí se exige cuando procede. Con una posesión que requiera contrato, omitirlo sí produce el aviso correspondiente. Probar las tres rutas también en los PDF.
## A2. Recuperar el llenado por CURP

**Prioridad alta · independiente de A1.** En `curp_sugerencias.js`, completar al escribir o pegar una CURP válida con dígito verificador. Mantener el botón, indicar el origen y permitir corregir. Conservar la captura manual al cambiar CURP y limpiar solo sugerencias propias obsoletas.

**Aceptación.** Probar fecha de nacimiento, sexo y entidad en cada bloque aplicable, incluidos representante y guardabosques. Repetir tras recarga parcial y error. Sin cruces entre personas, inferencia de nombre ni consultas externas. Ofrecer la recuperación autorizada de U50 por separado.

---

# Parte A  /  Solicitud en PDF
> A3  ·  Prioridad alta  ·  Después de A1 y A2
## Un formato por solicitud

**Decisión propuesta.** Entregar la solicitud llena en el formato de su programa. El acuse permanece disponible por separado. No pedir al capturista elegir el formato ni generar un segundo documento vacío.

**Formato A   /   FO-PB-501-A**     CC, PS, RHF y PSA (PSAHEM).

**Formato B   /   FO-PB-501-B**     MFS.

**Solicitud propia   /   SOLICITUD-PEG**     PEG conserva su formato y sus participantes.
## Cómo producirlo

**1. Verificar la fuente.** Contrastar `datos/formatos_documentos.json` y `datos/formularios_programas.json` con los originales de `estaticos/formatos/2026/`. Documentar la correspondencia de cada campo, las firmas y los anexos. Usar la versión del ejercicio.

**2. Separar la presentación.** Mantener un conjunto común de datos en `recepcion/solicitud_pdf.py`. Sustituir la distribución genérica de `solicitud_generada.html` por plantillas específicas. Conservar folio, fecha, datos de refrendo, declaratoria, FO-PB-502 y lista de cotejo cuando apliquen.

**3. Unificar las descargas.** Usar la misma solicitud en la confirmación, el expediente y el paquete ZIP. Identificar el archivo por clave y folio. Mantener permisos y copias históricas. Si falta una correspondencia, mostrar el problema al responsable antes de emitir un formato equivocado.
## Prueba de aceptación

**Seis programas.** Ampliar `test_hu_1_1_acuse_y_solicitud.py` más allá de CC y PEG. Generar archivos reales con `PDF_REAL=1`. Comparar clave, campos y orden contra los originales, con textos largos, acentos, datos ausentes y folio anterior. Revisar visualmente firmas, cortes y anexos y abrir las tres vías de descarga.

**Coordinación.** M-75 confirma que W-69 ya integró PEG en `0d6d5aa`. Conservar los avisos de faltantes sin plazo en PEG (P-180). Probar que diferir el contrato no dispare una advertencia en ventanilla.

---

# Parte B  /  Bandejas y espera
> B0 y B1  ·  Prioridad alta  ·  Una misma bandeja para los programas
## B0. Asignación de responsables  /  P-177

**Diagnóstico.** La última columna de la bandeja operativa se oculta debajo de 1200 píxeles. Queda «Tomar» bajo el folio, pero la jefatura pierde los controles. En escritorio la primera asignación solo ofrece el reparto automático.

**Entrega independiente.** Dar acceso a asignación manual y automática y a reasignación con motivo en escritorio y móvil. Mostrar quién atiende y explicar cuándo la unidad únicamente consulta. Respetar los permisos y la etapa vigente en el servidor. Volver a la página con los filtros y las cuentas actualizados.

**Aceptación.** Verificar con personal y titular en pantalla estrecha y amplia. Comprobar responsable vigente, historial y cambios desde una segunda pestaña. Un expediente asignado debe salir de «Sin asignar». Mantener «Tomar» para la cola.
## B1. Lista de espera fuera de Dictamen

**Punto de partida.** Revisar `dictamen/aprobacion.py` y `datos/flujo_tramite.json`. Al aprobar la sesión, el acuerdo correspondiente cambia el estado de dictaminada a lista_espera. La propuesta provisional no modifica el estado. En `nucleo/etapas.py`, la espera se dibuja como alternativa de la etapa 2.

**Flujo propuesto.** Tras el acuerdo, mover el folio al grupo «En espera» con el texto «Lista de espera del Comité». Retirarlo del contador y filtro Dictamen. Mostrar posición cuando conste y la siguiente acción autorizada. Distinguir esta lista de las esperas por otra unidad. Conservar las seis etapas normales y la clave existente.

**Comprobación.** Comparar acuerdo, estado e historial de casos reales autorizados. Registrar divergencias antes de corregir datos. Reutilizar la misma clasificación en bandeja, expediente, consultas e informe. Al entrar por recurso liberado, respetar orden, monto y acuerdo. Contar la espera histórica y la vigente por separado.

**Aceptación.** Probar borrador, aprobación con y sin fondos, espera, reasignación y rechazo. Comprobar contadores, filtros, permisos, vista móvil e historial. Nunca volver a pedir dictamen por estar en lista. Cubrir HU-2.3, HU-2.4, HU-6.1 y HU-8.5.

---

# Parte B  /  Cierre del ejercicio
> B2  ·  Prioridad alta  ·  Acordar definiciones antes de construir gráficas
## Fuentes y límites actuales

**Qué existe.** `seguimiento/cierre.py` reúne contratos firmados, pagos, reintegros, diferencias y padrón. El envío del informe actualiza ResultadoEjercicio en `convocatorias/estadisticas.py`. Hay consultas públicas en `/padron/` y `/historico/`. Conservar las restricciones de PEG y los formatos oficiales.

**Qué corregir.** El total de solicitantes usa la longitud de la lista de expedientes. La superficie apoyada toma la solicitada. El estado final puede ocultar una cancelación o un reintegro. Contrastar CierreExpediente, historial, verificaciones y movimientos al corte. Si no existe una medida, indicarla como «Sin dato».
## Indicadores propuestos por ejercicio y programa

**Demanda.** Contar folios recibidos y solicitantes únicos con identidad acreditada. Separar personas físicas, organizaciones, ejidos y participantes de PEG. Informar identidades sin resolver. Distinguir altas, refrendos, pendientes, dictaminados, rechazados, espera histórica y activa, aprobaciones, firmas y pagos.

**Resultados.** Mostrar padrón a la fecha, altas, bajas y sustituciones. Distinguir cierre con resultados verificados, cierre por devolución, cierre sin recurso y expediente abierto. Identificar incumplimientos documentados por causa aunque después se regularicen. Una negativa o un desistimiento por sí solos no acreditan incumplimiento.

**Adeudos.** Separar requerimientos por emitir, emitidos pendientes, depositados y sin monto. Contar personas deudoras, folios y requerimientos vigentes sin duplicar movimientos. Sumar saldo exigible por requerimiento, descontando solo depósitos acreditados al corte. Hoy se exige depósito total. Mostrar vencidos solo si hay fecha comprobable. Separar pagos que el programa debe entregar.

**Recursos y territorio.** Presupuesto, aprobado, ajustado, pagado, liberado, reasignado, reintegrado y disponible. Superficies solicitada, autorizada y verificada según fuente y unidad. Mostrar por separado otras unidades, tiempos entre hitos y motivos de diferencia.

**Por validar con PROBOSQUE.** Definición de éxito por programa, unidad de la persona beneficiaria, fecha exigible y publicación de desgloses. En PEG, D-159 mantiene pendiente el monto de sustitución tras un pago. Mostrar la diferencia sin asumir un importe. Registrar cada acuerdo antes de convertirlo en regla.

---

# Parte B  /  Análisis y entrega
> B3  ·  Depende de B1 y B2  ·  Primero conciliar, después publicar
## Vista interna de análisis

**Entrada.** Desde Cierre, elegir ejercicio, programa y fecha de corte en hora del centro de México. Distinguir la consulta operativa del informe enviado y conservar su versión. Comparar ejercicios con la misma definición y excluir datos simulados del cálculo real.

**Lectura.** Mostrar solicitudes, personas, aprobaciones, cierres con resultados y adeudos en número y pesos. Abrir el desglose por etapa, delegación, municipio, modalidad y tipo de solicitante. Incluir sexo y prioridad cuando procedan. Advertir si un desglose se superpone. Permitir llegar al folio solo con autorización.

**Tasas.** Aprobación sobre folios recibidos, formalización sobre aprobados y cumplimiento sobre contratos evaluables. Mostrar numerador y denominador. Si el denominador es cero, indicar «No aplica». Exportar CSV con corte, filtros y definiciones. Publicar solo agregados autorizados y evitar la identificación de personas en grupos pequeños.
## Ejemplo de control con datos ficticios

**Diez folios de nueve solicitantes.** Dos rechazados, uno en espera, uno en revisión y seis aprobados. Cinco firmaron. De ellos, tres cerraron con resultados, uno reintegró y otro tiene un requerimiento emitido por $4,000. El sexto aprobado aún no firma.

**Resultado esperado.** Aprobación 6/10 y formalización 5/6. Si ambas devoluciones se originaron por incumplimiento, deben persistir dos antecedentes, una persona deudora y $4,000 pendientes. Tras depositar el total, el saldo es cero y se conservan ambos antecedentes y el corte anterior.
## Integración y reanudación

**Pruebas.** Ampliar HU-6.3 y HU-8.2 con dos ejercicios, cruces de programa, PEG, cero registros y saldos conciliados. Comparar pantalla, CSV, padrón e informe. Usar el escenario G-29 hasta cierre en una base de pruebas.

**Relevo.** Cada parte registra en su ficha máquina, SHA inicial, rutas, último caso aprobado y siguiente paso. Desde la raíz, usar `python herramientas/pruebas_afectadas.py --base $base --explicar` y ejecutar sin la opción explicativa. Para retomar, añadir `--reanudar`. Reservar la batería completa para U48. Coordinar cambios compartidos en el tablero y mantener fuera la Calculadora.
