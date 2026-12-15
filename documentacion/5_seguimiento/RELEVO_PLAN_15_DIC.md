# Relevo del plan del 15-dic (Agentes 3 y 4) e integración con los Agentes 1 y 2

Ficha de reanudación del [plan del 15-dic](PLAN_ARCHIVOS_PEG_Y_VIGENCIAS_15_DIC.md). Rama de trabajo:
`mejoras-interfaz-procesos`. Máquina 1 (`FEPI_MAQUINA=1`, proyecto Compose `fepi_impacto_1`).

## Estado

| Paso | Estado | Detalle |
| --- | --- | --- |
| 1. Revisar lo que dejó la otra unidad de proceso (Agentes 3 y 4, sin commit) | Hecho | Agente 3 completo; Agente 4 con fase 1 y la parte de la fase 2 que no depende de los Agentes 1 y 2 |
| 2. Pruebas del cambio | Hecho | Selector por rutas: migraciones correctas; 1 422 rápidas pasan, 1 omitida (sin `herramientas` en el contenedor) y 1 `xfail` (D-159); 122/122 de navegador (`pruebas/e2e` completo) |
| 3. Commit del Agente 3 (P-187, P-188, D-165, MO-168) | Hecho | `aee68a1` (sus mensajes dicen D-163, P-185 y P-186: renumerados al integrar) |
| 4. Commit del Agente 4, primera entrega (G-35, MO-169) | Hecho | `b7f4b50` |
| 5. Integrar los Agentes 1 y 2 de la máquina 2 | En curso | Llegaron a `origin/mejoras-interfaz-procesos` (`5d47e47`, `888b755`, `4c16db8`). Fusión local con los documentos resueltos (se juntan los dos lados y se renumeran los números locales repetidos). Fusión commiteada en local (`Integra las partes 1 y 2…`), sin subir. Prueba cruzada de la unión: 169 pasan, 1 `xfail` (D-159) y **7 fallan** (ver «Punto exacto») |
| 6. Fase 2 tras la integración | Pendiente | Ver abajo |

## Lo que queda de la fase 2 cuando lleguen los Agentes 1 y 2

1. `sistema/nucleo/casos_inicio/peg.py`: `_COMPLETO["cerrada"] = "ejercicio_cerrado"` si, con el `Pago` de 12
   ministraciones del Agente 2, `avanzar --hasta cerrada --programa PEG` llega al cierre. Comprobar con
   `pruebas/test_nucleo_escenario_inicio.py`.
2. `sistema/nucleo/escenario.py` ya llama a `pagos.pagos.confirmar_recepcion_pago` y `verificar_recepcion_pago` si
   existen (y, si no, registra el `acuse_deposito` por `comprobaciones`). Confirmar las firmas reales del Agente 2.
3. El portal (`ejecucion/vistas/portal.py`, `_resumen_mensual_peg`) usa `pagos.pagos.resumen_mensual_peg` si existe;
   si no, arma los 12 meses él mismo. Confirmar que las claves que devuelve el Agente 2 coinciden con las del adaptador.
4. Regenerar datos y guías: `herramientas/generar_datos_prueba_programas.py` (seis programas),
   `herramientas/md_a_pdf.py documentacion/4_usuarios/GUIA_DE_LOS_SCRIPTS.md` y
   `herramientas/revisar_formulario_registro.py` con `MODO=validar` (6/6).
5. Persistencia por la migración de `pagos`: `sistema/docs/modelo_datos.md` y `documentacion/2_diseno/persistencia/`.
6. Batería completa sobre el corte integrado: `python herramientas/pruebas_afectadas.py --completa`.
7. Cerrar BITACORA, AVANCE y el tablero.

## Notas

- `VIGENCIA_PRUEBAS` queda apagada bajo pytest salvo que la prueba la encienda (`settings.VIGENCIA_PRUEBAS = True`);
  en Docker sigue a `CARGAR_DEMO` en `web` y `plazos`. En producción (`CARGAR_DEMO=0`) no cambia nada.
- `sistema/datos/dias_inhabiles_2027.json` es un calendario de demostración: se reemplaza por el oficial de la Gaceta.
- No versionar los archivos sueltos de la raíz (`Comentarios profesor.mp4`, `Consulta_rapida_*.zip`, `debug.log`)
  ni el acceso directo `sistema/estaticos/*.lnk`.

## Punto exacto (15-dic, corte por límite de uso)

Comando de la prueba cruzada (desde `sistema/`, en WSL): `docker compose -p fepi_impacto_1 --profile pruebas run --rm -T
-e BD_NOMBRE=probosque_impacto_1 pruebas python -m pytest -q -n 8 pruebas/test_portal_peg_12_reportes_pagos.py
pruebas/test_vigencia_pruebas_etapas.py pruebas/test_nucleo_escenario.py pruebas/test_nucleo_escenario_inicio.py
pruebas/test_peg_*.py pruebas/test_portal*.py pruebas/test_archivos_por_programa.py pruebas/test_hu_4_3*.py
pruebas/test_hu_5_2.py pruebas/test_nucleo_mfs_peg.py`.

Fallan 7 tras la unión (antes de la unión pasaban):

- `test_nucleo_escenario.py` (4) y `test_nucleo_escenario_inicio.py::...[PEG]`: con las 12 ministraciones de la parte 2,
  `avanzar --hasta pagada` deja PEG en `contratada` con el problema «Enero 2026: no entregó; lo atiende el seguimiento de
  incumplimientos». La 1.ª ministración ahora exige el reporte de enero (1-a-1) y `_validar_reportes(u, exp, n)` en
  `escenario.py` no lo sube porque el mes ya cuenta como incumplido. Revisar `_validar_reportes` con
  `reportes.periodos_de_ministracion(exp, n)` de la parte 2 y el modo `PILOTO_SIN_FECHAS`/`VIGENCIA_PRUEBAS`.
  Después, decidir `_COMPLETO["cerrada"]` de `casos_inicio/peg.py` (paso 1 de la fase 2).
- `test_portal_peg_12_reportes_pagos.py::test_hu_4_1_portal_peg_muestra_tablero_12_meses_y_etiqueta_nucleo_agrario` y
  `::test_hu_5_2_portal_peg_pago_enviado_alerta_y_confirmacion_de_recepcion`: el portal ya usa
  `pagos.pagos.resumen_mensual_peg` de la parte 2 y sus claves o textos no coinciden con lo que esperan las pruebas
  (paso 3 de la fase 2). Correr cada una con `--tb=long` para ver la diferencia.

Después: pasos 4 a 7 de la fase 2 y subir la rama (no está subida la fusión ni `aee68a1`/`b7f4b50`).
