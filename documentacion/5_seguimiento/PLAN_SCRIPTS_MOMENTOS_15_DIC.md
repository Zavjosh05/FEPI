# Plan del 15-dic · Scripts de prueba que respetan cada momento (W-78)

Pedido de Omar (máquina 2), 15-dic. Base: `1edce40` en `mejoras-interfaz-procesos`. Dos partes que se pueden trabajar a la
vez en dos máquinas. Objetivo: que cada `.bat` de `sistema/scripts_prueba/` deje **completo** lo de su etapa y **nada** de
las etapas siguientes, en los seis programas.

## 1. Lo que se reportó y lo que se encontró en el código

| # | Reporte | Causa probable (lectura del código en `1edce40`) | Parte |
| --- | --- | --- | --- |
| H-1 | Solicitudes que llegan a «Dictaminada» sin el dictamen lleno | `nucleo/escenario.py` (`_dictaminar` y `_cargar_una`) arma la lista con `dictamen.demo.verificacion_revisada(exp)`, que llama a `tecnico.lista_verificacion(ejercicio, modalidad)` **sin el expediente**: los criterios que dependen del perfil, de la visita o de la priorización no reciben respuesta ni `puntos_obtenidos`, y el puntaje queda vacío. El dictamen jurídico se emite con `documentacion=None`: la revisión de cada documento legal queda sin marcar. La superficie factible solo se toma del tope automático | 1 |
| H-2 | Al cargar «hasta la carga» o «hasta dictamen» aparecen datos de otras etapas | `avanzar` corre todas las etapas hasta `--hasta` y `_comite`/`_publicar` actúan sobre todo el programa; `cargar` (01b) deja las solicitudes ya dictaminadas con fechas de abril; `_registrar_caso` usa `demo.completar_requisitos`, que puede entregar más de lo que el registro pide. No hay una prueba que compruebe que, tras cada `.bat`, las tablas de etapas posteriores siguen vacías | 1 (01 a 07) y 2 (08 a 12) |
| H-3 | La notificación se puede saltar: se sigue sin registrar la fecha | `contrato/formularios/publicacion.py` · `EntregaForm.fecha_hora` es `required=False` y toma «ahora». El aviso de faltantes (`recepcion/views.py` · `notificar`) no pide fecha. `recepcion.servicios.enviar_a_direccion` permite el reenvío desde «faltantes» aunque el aviso no esté notificado | 1 |
| H-4 | PS: a algunos expedientes les faltan los documentos de la carpeta 07 (ejecución y verificación en campo) | `_cerrar` sale sin hacer nada cuando no hay primera ministración pagada: los casos sin recurso (plantaciones navideñas, `_sin_recurso`) nunca reciben entrega ni `formato_verificacion`. Cuando la entrega elegida es `aviso_termino` se registra sin archivo. Revisar además que la verificación quede en `07_Ejecucion_y_Verificacion` (`nucleo/expediente_digital.py`) | 2 |
| H-5 | PEG en cierre: unos expedientes sin nada y otros incompletos | `_cerrar_peg` devuelve `[]` sin avisar si la primera ministración no está pagada; si una ministración no tiene meses disponibles (firma reciente) se detiene a medias y solo avisa cuando la corrida avanzó algo. La evidencia de informe al núcleo y la conciliación no se intentan en esos casos | 2 |
| H-6 | Revisar los demás programas | CC, MFS, RHF y PSA usan el mismo `_cerrar`: comprobar entregable, verificación, ministraciones restantes y cierre de cada uno de sus cinco casos | 2 |

## 2. Regla común para las dos partes: la matriz de momentos

Cada parte agrega a su archivo de pruebas una tabla `MOMENTOS` con, por etapa, **qué debe existir** y **qué no debe
existir todavía** (por modelo: `RevisionRequisito`, `VisitaCampo`, `Validacion`, `AvisoFaltantes`, `Notificacion`,
`DictamenTecnico`, `DictamenJuridico`, `SesionComite`, `Publicacion`, `Contrato`, `ValePlanta`, `SolicitudPago`, `Pago`,
`Comprobacion`, `Verificacion`, documentos del expediente digital por carpeta). La prueba recorre los cinco casos de cada
programa con `cargar_inicio` y `avanzar --hasta` etapa por etapa y, después de cada una, revisa las dos columnas. Es la
prueba que hoy falta y la que evita que el problema regrese.

- Etapas 01 a 07 (registro → notificación): `sistema/pruebas/test_nucleo_escenario_momentos.py` (Parte 1).
- Etapas 08 a 12 (contrato → cierre): `sistema/pruebas/test_nucleo_escenario_cierre.py` (Parte 2).
- Un caso que por su destino se detiene (no factible, lista de espera, faltantes) debe aparecer en «No avanzaron» o en
  «Estas no avanzan» con su motivo, nunca en silencio.
- Las fechas: lo que se registra en una etapa usa la fecha de esa etapa (`_paso` y `demo_calendario`), no la de hoy ni una
  posterior.

## 3. Parte 1 · Registro, dictamen, Comité y notificación (etapas 01 a 07)

**Archivos** (reservar en el tablero): `sistema/nucleo/escenario.py` **solo** `_registrar_caso`, `cargar_inicio`, `_visita`,
`_validar`, `_dictaminar`, `_cargar_una`, `_comite`, `_publicar`, `_notificar` y `avanzar`; `sistema/dictamen/demo.py`
(`verificacion_revisada`); `sistema/nucleo/demo.py` (`completar_requisitos`, solo si entrega de más);
`sistema/contrato/formularios/publicacion.py`, `sistema/contrato/vistas/publicacion.py`, su plantilla de notificaciones;
`sistema/recepcion/{views.py (notificar),servicios.py (enviar_a_direccion, registrar_notificacion)}` y la plantilla de la
pestaña de validación; `sistema/pruebas/test_nucleo_escenario_momentos.py` (nueva), `test_nucleo_escenario_inicio.py` y las
pruebas de notificación que cambien.

**Pasos, en este orden (lo más rápido primero):**

1. **P1.1 · Dictámenes llenos (H-1).** `verificacion_revisada(exp)` pasa a usar `lista_verificacion(..., expediente=exp)`,
   responde los criterios no automáticos, pone `puntos_obtenidos` en los de priorización con el máximo que permita
   `validar_puntos_criterio` (o el que diga el caso) y deja «No aplica» con su razón donde corresponda. El jurídico recibe
   `documentacion` con cada documento legal marcado. Con el destino `tecnico_no`/`juridico_no` se marca «no cumple» solo el
   criterio que explica el motivo. Comprobar en pantalla un dictamen de cada programa: lista completa, puntaje y PDF.
2. **P1.2 · Notificación obligatoria con fecha (H-3).** `EntregaForm.fecha_hora` obligatoria (prellenada con la hora
   actual en la pantalla, pero enviada por la persona); el aviso de faltantes pide fecha, hora y medio igual que el
   resultado. `enviar_a_direccion` rechaza el reenvío desde «faltantes» si el aviso vigente no está notificado. Confirmar
   que `elaborar_contrato` sigue exigiendo «notificada» y que la firma exige la cita notificada cuando la hay. El escenario
   pasa la fecha explícita de su etapa en `_notificar` y `_validar`. Pruebas de servicio y de vista para cada bloqueo.
3. **P1.3 · Momentos 01 a 07 (H-2).** Escribir la matriz de la sección 2 para `cargar`, `visita`, `validada`,
   `dictaminada`, `comite`, `publicada` y `notificada`, correrla en los seis programas y corregir lo que agregue datos
   adelantados (por ejemplo, requisitos de etapas posteriores en `completar_requisitos`, o una sesión creada cuando no hay
   dictaminadas). El caso con faltante debe quedar con el aviso **notificado** en 03 y validado y dictaminado en 04.
4. **P1.4 · Base en cero y prueba manual.** `docker compose down -v` y `up --build` con `DEMO_ESCENARIO=por_programa`;
   `01_cargar.bat` a `07_notificar.bat` con Enter (todos los programas) y revisar en pantalla un caso por programa.

**Listo cuando:** la matriz 01 a 07 pasa en los seis programas, ningún dictamen del escenario tiene criterios sin
respuesta, y no hay forma (pantalla ni servicio) de pasar de la notificación sin fecha registrada.

## 4. Parte 2 · Contrato, firma, planta, pagos y cierre (etapas 08 a 12)

**Archivos** (reservar en el tablero): `sistema/nucleo/escenario.py` **solo** `_contrato`, `_firma`, `_planta`,
`_validar_reportes`, `_completar_soportes`, `_pago`, `_ministrar`, `_confirmar_y_verificar_recepcion_peg`, `_cerrar_peg` y
`_cerrar`; `sistema/nucleo/expediente_digital.py` (clasificación de la carpeta 07, solo si hace falta);
`sistema/pruebas/test_nucleo_escenario_cierre.py` (nueva) y `test_nucleo_escenario.py` si cambia `FINAL_ESPERADO`.
No tocar `ejecucion/`, `pagos/` ni `seguimiento/` salvo que una prueba demuestre un error del sistema (avisar en el tablero).

**Pasos, en este orden:**

1. **P2.1 · PS completo en la carpeta 07 (H-4).** En `_cerrar`, los casos sin recurso (navideñas) también reciben su entrega
   y su `formato_verificacion` y se cierran; la entrega elegida siempre lleva archivo cuando el tipo lo admite. Revisar
   los cinco casos de PS en el Expediente digital: carpeta 07 con entregable y verificación, carpeta 06 con vale y salida.
2. **P2.2 · PEG en cierre (H-5).** `_cerrar_peg` nunca regresa vacío en silencio: si la primera ministración no está pagada
   la paga (o dice por qué no); recorre los cuatro grupos con sus reportes, acuses de depósito confirmados y verificados,
   evidencia de informe al núcleo y conciliación (`pagos.conciliar_pagos_peg`), y cierra cuando `cierre.puede_cerrar` lo
   permite. Si un grupo no tiene meses por la fecha de firma, lo explica cada vez que se corre. Con la vigencia de
   pruebas activa (C3.2) los cinco casos de PEG deben llegar a «Ejercicio cerrado».
3. **P2.3 · Los demás programas (H-6).** Matriz de la sección 2 para `contrato`, `firmada`, `planta`, `pagada` y
   `cerrada` en CC, MFS, RHF, PSA y PS: en «pagada» no hay verificación ni cierre; en «planta» no hay pagos; cada cierre
   tiene entregable, verificación, ministraciones restantes y constancia de conclusión.
4. **P2.4 · Base en cero y prueba manual.** Igual que P1.4, de `08_contrato.bat` a `12_cierre.bat`, revisando el expediente
   digital de un caso por programa y los cinco de PS y PEG.

**Listo cuando:** la matriz 08 a 12 pasa en los seis programas y los cinco casos de PS y PEG cierran con todos sus
documentos.

## 5. Cómo se juntan

- Las dos partes editan funciones distintas de `nucleo/escenario.py`: cada una hace `git pull --rebase` antes de su commit y
  no mueve ni reordena las funciones de la otra. Si hace falta un ayudante común (por ejemplo, para la matriz), lo crea la
  Parte 1 en `sistema/pruebas/_momentos.py` y la Parte 2 lo importa.
- La Parte 2 puede empezar sin esperar a la 1: sus pruebas cargan con `cargar_inicio` y avanzan; si un dictamen o una
  notificación fallan por la Parte 1, se anota en el tablero y se sigue con el siguiente programa.
- Pruebas (sección 4 de `AGENTS.md`): `python herramientas/pruebas_afectadas.py --base $base --explicar` y
  `--base $base` al cerrar cada parte; la que termine segunda corre además `test_nucleo_escenario*.py` completos y las guías
  de navegador de los seis programas (`e2e/test_guia_*.py`).
- Documentar al cerrar: bitácora (P- por cada hallazgo corregido), `AVANCE.md`, `GUIA_DE_LOS_SCRIPTS.md` si cambia lo que
  dice cada `.bat`, y el manual si la notificación ahora pide fecha obligatoria.
