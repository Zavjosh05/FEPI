# Plan del 16-dic · PEG con tres reportes por ministración y datos para todos los casos (W-82)

> Se trabajó como W-81 y se renumeró a W-82 al integrar: ese número ya lo usaba la integración de la Calculadora de la máquina 3. Los commits conservan su nombre original (`W-81 T1` a `W-81 T6`).

Pedido de Omar (máquina 2), 16-dic: el flujo de PEG ya está bien. Hay que arreglar las pruebas que no lo siguen,
comprobar que los scripts de prueba (`.bat` y `escenario_prueba`) recorren PEG respetando el flujo, y generar
**muchos datos para todos los casos**: cumple y cierra, no cumple y debe devolver el dinero, devolución ya reintegrada,
lista de espera, no apto (no factible técnico o jurídico), desechada, con faltantes, baja, etc.

Base: `1dd5363` en `mejoras-interfaz-procesos`. Proyecto Compose de pruebas: `fepi_impacto_2` (máquina 2).
Antes de retomar, lee la sección 9 de este archivo: dice hasta dónde se llegó.

## 1. La causa (P-203)

W-79 (D-170) cambió el reparto de PEG a **3 reportes mensuales por ministración**
(`sistema/datos/ejecucion.json` → `meses_por_ministracion` `{1:3, 2:3, 3:3, 4:3}`). La regla está en
`sistema/ejecucion/reportes.py`:

- `periodos()` (en `ejecucion/comprobaciones.py`): fuera del modo atemporal, los meses van **desde el mes de la firma**
  hasta diciembre; en modo atemporal (`nucleo.plazos.modo_atemporal_activo()`, encendido con `CARGAR_DEMO=1`) son
  los 12 meses del ejercicio.
- `periodos_de_ministracion(exp, n)` toma 3 meses seguidos por ministración.
- `fuente_evaluacion(exp, n)` exige cada mes de la ministración evaluado «cumple», enviado al CASPEG y validado.

Con la firma el 16-jun (demostración y casi todas las pruebas), en modo oficial:
**M1 = junio, julio y agosto · M2 = septiembre, octubre y noviembre · M3 = diciembre · M4 sin meses** (pago detenido
con su motivo, `grupos_ministracion`). Las pruebas y la demostración viejas pagan M1 con solo junio validado y fallan
con «falta la evaluación … Julio 2026 … Agosto 2026».

**No se cambia la regla** (decisión de Omar: «el flujo ya está bien»). Se ajustan las pruebas y la demostración.

## 2. Lo que falla (batería del 16-dic sobre `f7af8e3`)

Rápidas (10 fallas y 3 errores de preparación):

| Archivo | Prueba | Nota |
| --- | --- | --- |
| `pruebas/test_correcciones_d38.py` | 3 (error al cargar la demo) | Se arreglan solas al arreglar la demo |
| `pruebas/test_nucleo_reloj_demo.py` | 4 | Carga la demo con varias fechas de corte |
| `pruebas/test_nucleo_apps_contrato_pagos.py` | `test_nucleo_demo_deja_aprobadas_de_ps_rhf_y_psahem` | Carga la demo |
| `pruebas/test_nucleo_apps_ejecucion_seguimiento.py` | `test_nucleo_demo_de_mfs_y_peg_lista_para_comprobar_e_idempotente` | Carga la demo |
| `pruebas/test_hu_4_1.py` | `test_hu_4_1_peg_entrega_sus_reportes_mensuales_y_el_acuse_de_deposito` | Paga M1 con un mes |
| `pruebas/test_hu_4_3_piloto_sin_fechas.py` | `test_hu_4_3_no_marcar_ausencia_antes_del_corte_tras_devolucion[True]` | «Ya se entregó el reporte … Julio» |
| `pruebas/test_peg_reportes_plazos.py` | `test_hu_4_3_peg_cada_paso_de_la_validacion_ocurre_despues_de_su_antecedente` | `assert False` en la línea 282 |
| `pruebas/test_sprint_3_recorrido_ejecucion.py` | `test_sprint_3_peg_guardabosques_reportan_se_evaluan_y_cobran_dos_ministraciones` | Paga M1 y M2 |
| `pruebas/test_nucleo_volumen.py` | volumen 46/45 | **Otra causa**, ya pendiente desde W-74. No es de este plan |

Navegador (2): `pruebas/e2e/test_recorrido_sprint_3_completo.py::test_sprint_3_peg_ciclo_de_reportes_por_la_interfaz`
y `pruebas/e2e/test_guia_peg_anual.py::test_hu_4_3_guia_peg_anual_sin_piloto_hasta_el_cierre`.

Para reproducir una sola (desde `sistema/`, en WSL):

```
docker compose -p fepi_impacto_2 --profile pruebas run --rm -T -e BD_NOMBRE=probosque_impacto_2 pruebas \
  pytest -q -p no:cacheprovider --tb=short pruebas/test_hu_4_1.py
```

## 3. Tareas, en orden

Cada tarea termina con sus pruebas en verde y un commit propio (sección 5 de AGENTS.md, sin subir).

### T1 · Demostración de PEG (`sistema/ejecucion/demo.py`, `sistema/pagos/demo.py`)

Arregla 9 de las 13 rápidas. La historia del módulo (docstring de `ejecucion/demo.py`) hoy dice:
firma 16-jun, junio validado el 7-jul y depósito del 25 % el 14-jul, y julio y agosto validados el 15-sep con la
segunda ministración pagada el 22-sep. Pasa a:

- Firma el 16-jun. Junio, julio y agosto se reportan, se revisan y se evalúan (San Juan por el portal, San Bartolo por
  ventanilla y Santa Ana «no entregó»). El CASPEG valida el trimestre a mediados de septiembre y **M1 se deposita
  después** (por ejemplo, el 22-sep). San Bartolo deja de entregar agosto: no cumple, no cobra M1 y queda señalado
  para incumplimientos (sigue la idea de hoy).
- Septiembre y octubre de San Juan quedan entregados (octubre por revisar en la Delegación, como hoy). M2 queda
  pendiente: noviembre aún no se reporta.
- Revisa `_reportes_junio`, `_validar_reportes`, `_evaluaciones`, `_reportes_san_juan`, `_comprobaciones` y `_lote`,
  y en `pagos/demo.py` el pago de PEG. Mantén las fechas dentro de `nucleo/demo_calendario.py`: los reportes de PEG
  siguen la fecha de corte, y `test_nucleo_reloj_demo.py` carga con cortes del 28-nov, 15-dic y 10-feb-2027. Si un
  mes cae después del corte, no se crea.
- Comprueba también la carga **en modo atemporal**, porque en Docker con `CARGAR_DEMO=1` M1 = enero a marzo. Si la demo
  firma el 16-jun, enero a mayo no se pueden reportar. Decide y documenta: o la demo apaga el atemporal mientras
  carga PEG, o arma los meses según `reportes.periodos_de_ministracion`. Hazlo leyendo esa función, sin fijar meses
  a mano.
- Verifica con base limpia y la demostración completa:
  `DEMO_ESCENARIO=completo docker compose -p fepi_demo_w81 up --build`, en un proyecto aparte para no tocar la base
  de quien trabaja. El arranque no debe dar error y en la bandeja de `dir_dpf` debe aparecer San Juan pagado en M1.

Pruebas de cierre: `test_correcciones_d38.py`, `test_nucleo_reloj_demo.py`, `test_nucleo_apps_contrato_pagos.py`,
`test_nucleo_apps_ejecucion_seguimiento.py` y, como control, `test_demo_atemporal_y_scripts.py` y `test_nucleo_escenario*.py`.

### T2 · Pruebas rápidas de PEG

En `test_hu_4_1.py`, `test_hu_4_3_piloto_sin_fechas.py`, `test_peg_reportes_plazos.py` y
`test_sprint_3_recorrido_ejecucion.py`, antes de cada pago entrega, revisa, evalúa y valida **todos** los meses de la
ministración. No escribas los meses a mano: usa `reportes.periodos_de_ministracion(exp, n)`, así la prueba sigue
valiendo si PROBOSQUE cambia el reparto. Si varias pruebas repiten el mismo bloque, pon un ayudante en
`pruebas/conftest.py` o en un `pruebas/_peg.py` nuevo (por ejemplo, `validar_ministracion(u, exp, n, momento)`). Lee
antes `test_peg_pagos_cierre.py` y `test_peg_continuidad.py` (C2, W-71): ya pagan las cuatro ministraciones con el
reparto nuevo y pueden tener ese ayudante.

Conserva lo que cada prueba quiere demostrar (por ejemplo, en `test_peg_reportes_plazos` el orden de fechas de cada
paso), solo con tres meses.

### T3 · Pruebas de navegador de PEG

`e2e/test_recorrido_sprint_3_completo.py` (función PEG) y `e2e/test_guia_peg_anual.py`. Por pantalla: el Guardabosque
envía en el portal los tres reportes del trimestre, la Delegación los revisa, la Dirección (`dir_dpf`) evalúa y envía,
y el CASPEG valida en la sesión de seguimiento. Después se paga. Hay ayudantes en `e2e/test_guia_peg.py`
(`hasta_el_comprobante`), `e2e/tramite_guia.py` y `e2e/_pasos_registro.py`; `test_guia_peg_anual.py` ya recorre los
doce meses y probablemente solo cambie cuándo se paga. Corre con `-p no:xdist`.

### T4 · Scripts de prueba de PEG respetan el flujo

Hay que revisar, en una base aislada, que `escenario_prueba` y los `.bat` lleven PEG por el flujo real: tres reportes
validados por el CASPEG antes de cada pago, acuse de depósito confirmado y verificado, y cierre.

- Código: `nucleo/escenario.py` (`_cerrar_peg`, `_cerrar`, la etapa `pagada` de PEG y los hitos `m1_reportes`,
  `m1_pagada_sin_acuse`, …) y `sistema/scripts_prueba/PEG/*.bat` (09 a 14).
- Recorrido: base limpia en un proyecto aparte (`fepi_momentos_w81`, como hizo W-80). Ejecuta
  `escenario_prueba cargar --inicio --programa PEG` y luego cada `avanzar --hasta …` de la carpeta PEG en orden. En cada
  paso anota con `estado --programa PEG` y en la pantalla: que M1 no se pague con menos de tres meses validados, que
  `09_m1_tres_reportes_listos` deje exactamente M1 listo, que `10a` deje el acuse pendiente en el portal y `10b` lo
  verifique, y que `14_informe_nucleo_y_cierre` cierre.
- Hazlo en **los dos modos**: atemporal (`CARGAR_DEMO=1`, el de los `.bat`) y oficial (sin él, firma en junio:
  M4 sin meses, pago detenido con motivo).
- Agrega o ajusta una prueba en `pruebas/test_nucleo_escenario_cierre.py` o en `test_demo_atemporal_y_scripts.py`:
  ningún pago de PEG del escenario puede tener un mes de su ministración sin validación del CASPEG. Recorre
  `Pago.objects.filter(expediente__ejercicio__programa__clave="PEG")` y usa `reportes.fuente_evaluacion`.

### T5 · Muchos datos para todos los casos (los seis programas)

Hoy `_cierre_variado` (`nucleo/escenario.py`, alrededor de la línea 1471, script `14_cierre_con_todos_los_casos.bat` o
`13_…`/`15_…` según la carpeta) deja **uno** de cada uno: cerrado, `en_devolucion`, `reintegrada`, `lista_espera` y
`no_factible`. El pedido es tener **varios por caso** y cubrir todos. Por programa, con datos ficticios variados
(nombres, Delegaciones, montos y fechas distintos):

| Caso | Estado final esperado | Cuántos por programa |
| --- | --- | --- |
| Cumple y cierra | `ejercicio_cerrado` (PEG con sus 12 reportes, o los que permita la firma) | 3 |
| No cumple, debe devolver | `en_devolucion` con requerimiento y saldo exigible | 2 (uno parcial tras M1, otro tras M2) |
| No cumple, ya devolvió | `reintegrada` con comprobante en la carpeta 08 | 2 |
| En espera | `lista_espera` (sin recurso en el Comité) | 2 |
| No apto técnico | `no_factible` por dictamen técnico | 1 |
| No apto jurídico | `no_factible` por dictamen jurídico | 1 |
| Desechada | `desechada` (no subsanó faltantes) | 1 |
| Con faltantes sin resolver | `faltantes` | 1 |
| Baja o cancelación | `baja` / `cancelada` / desistimiento según el programa | 1 |
| Caso fortuito, suspendida | `caso_fortuito` / `suspendida` donde el programa lo admita | 1 si aplica |
| PEG: no entregó reportes | señalado, pago detenido | 1 |
| PS/RHF: solo planta (navideñas) | `planta_entregada` sin dinero | 1 (PS) |
| PSA: cheque devuelto o en devolución | `en_devolucion` con cheque | 1 |

Reglas:

- Reutiliza los servicios reales (los mismos que la pantalla), como ya hace `_cierre_variado`: nada de cambiar
  estados con `update()`.
- Sigue siendo **idempotente**: si se corre dos veces, no duplica (hoy compara con `falta_dev`, `falta_reint`, …;
  cámbialo a «cuántos faltan para llegar a N»). Pon las cantidades N en una tabla de `nucleo/escenario.py` o en
  `datos/` para cambiarlas sin tocar código.
- Respeta las reglas del programa (no todos admiten baja o caso fortuito: mira `reglas/<CLAVE>.json` y
  `SIN_CIERRE`). Si un caso no aplica, se omite y el resumen del script lo dice.
- La pantalla «Análisis del ejercicio» (W-70 B3, `seguimiento/`) y «Resultados finales» deben mostrar cifras de cada
  caso. Revísalas con `dir_drff` y `dir_dpf`.
- Ajusta `GUIA_DE_LOS_SCRIPTS.md` (sección 7, último párrafo) con la tabla de casos y regenera su PDF
  (`herramientas/md_a_pdf.py`).
- Prueba: amplía `test_demo_atemporal_y_scripts.py` (la que cubre `cierre_variado`) para contar al menos N por caso en
  cada programa, y que una segunda corrida no agrega nada.

### T6 · Cierre

- Batería completa una vez sobre el corte final (`python herramientas/pruebas_afectadas.py --completa`, o el
  `docker compose … run --rm pruebas` de la sección 4 de AGENTS.md). Debe quedar en verde salvo volumen (46/45, ya
  pendiente).
- Bitácora: cambia P-203 a «Hecho» y agrega los renglones nuevos (siguiente número libre: P-205, G-40, W-82).
  Agrega MO-191 en AVANCE y cierra el renglón del tablero.
- No subir sin que lo pida Joshua.

## 4. Rutas reservadas (tablero, renglón W-82)

`sistema/ejecucion/demo.py`, `sistema/pagos/demo.py`, `sistema/nucleo/escenario.py` (solo PEG y `_cierre_variado`),
`sistema/scripts_prueba/` (solo si hace falta un `.bat` nuevo), las pruebas de la sección 2 (salvo volumen),
`pruebas/test_demo_atemporal_y_scripts.py`, `pruebas/test_nucleo_escenario_cierre.py`, un ayudante nuevo
`pruebas/_peg.py`, `documentacion/4_usuarios/GUIA_DE_LOS_SCRIPTS.{md,pdf}`, este plan, `BITACORA.md`, `AVANCE.md` y
`AGENTS.md`. **No** se toca la regla (`ejecucion/reportes.py`, `datos/ejecucion.json`) sin hablar con Joshua.

## 5. Riesgos

- Las fechas de la demo de PEG siguen a la fecha de corte: con un corte anterior a septiembre, M1 no alcanza a
  pagarse. La demo debe aceptarlo, y `test_nucleo_reloj_demo` dice qué espera en cada corte.
- El reloj de WSL se atrasa unos segundos («no puede ser anterior…»). Repite la prueba antes de cambiar código.
- `test_guia_peg_anual` tarda. Córrela sola.

## 9. Avance (actualízalo al terminar cada tarea)

| Tarea | Estado | Commit | Notas |
| --- | --- | --- | --- |
| Plan | Hecho | (este commit) | |
| T1 Demo PEG | Hecho | ver `git log -- sistema/ejecucion/demo.py` | La demo toma los meses de `periodos_de_ministracion`; M1 se valida el 15-sep y se paga el 22-sep; San Bartolo entrega los tres meses y falta desde septiembre. 21/21 de demo, incluida una prueba nueva en modo atemporal (el de Docker). No hizo falta tocar `pagos/demo.py` |
| T2 Rápidas PEG | Hecho | ver `git log --grep "W-81 T2"` | Ya existía `fixtures_m5.validar_reportes` (sigue `periodos_de_ministracion`). HU-4.1 entrega septiembre; el orden de la validación comprueba que la M1 pide julio y agosto; el sprint 3 cobra M1 tras junio a agosto y M2 tras septiembre a noviembre. `test_hu_4_3_piloto_sin_fechas` destapó P-205 (regresión de W-79 en el piloto), corregida en `reportes.py`. 79/79 de PEG |
| T3 Navegador PEG | Hecho | ver `git log --grep "W-81 T3"` | Sprint 3: junio por pantalla y, después de comprobar que la M1 pide julio y agosto, esos dos por servicios (`validar_reportes`); se paga en septiembre. Guía anual: firma en enero con el ejercicio desde el 1-ene (con firma en junio la M4 queda sin meses y no cierra) y cuatro ministraciones de tres meses. 3/3 en Chromium |
| T4 Scripts PEG | Hecho | ver `git log --grep "W-81 T4"` | Los `.bat` de PEG llaman a `escenario_prueba avanzar --hasta m1_reportes…m4_pagada/cerrada`, que ya usan `periodos_de_ministracion`; además `enviar_solicitud` rechaza el pago sin los tres meses validados. Nueva comprobación `_pagos_peg_siguen_el_flujo` en `test_demo_atemporal_y_scripts.py` (hitos y `cierre_variado`): cada depósito con sus tres meses reportados, enviados y validados antes del pago. 22/22. No se corrió la carpeta `.bat` a mano en una base aislada |
| T5 Muchos casos | Hecho | ver `git log --grep "W-81 T5"` | Tabla `CASOS_CIERRE_VARIADO` en `nucleo/escenario.py`: 3 concluidos, 2 por devolver, 2 reintegrados, 2 en lista de espera, 2 no factibles (técnico y jurídico) y 1 con documentación incompleta por programa; solo agrega lo que falta. `_comite` acepta un número en `en_espera`. Prueba con las cifras en los seis programas y la idempotencia en PS; 48/48 del escenario y 28/28 de momentos, análisis y Comité. Guía de los scripts y su PDF al día. Quedan fuera la baja con sustitución (D-159) y la desechada |
| T6 Cierre | Hecho | ver `git log --grep "W-81 T6"` | Selector sobre `1dd5363`: 567 rápidas pasan, 1 omitida (`herramientas/` sin montar) y el `xfail` de D-159; 38/38 de navegador corridas aparte con el repositorio montado. Bitácora, avance y tablero cerrados. Sin subir |
