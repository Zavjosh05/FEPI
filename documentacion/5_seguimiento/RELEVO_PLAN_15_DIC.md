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
| 5. Integrar los Agentes 1 y 2 de la máquina 2 | En curso | Llegaron a `origin/mejoras-interfaz-procesos` (`5d47e47`, `888b755`, `4c16db8`). Fusión local con los documentos resueltos (se juntan los dos lados y se renumeran los números locales repetidos). Falta verificar la unión con pruebas |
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
