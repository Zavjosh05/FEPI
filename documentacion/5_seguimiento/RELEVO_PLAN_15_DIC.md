# Relevo del plan del 15-dic (Agentes 3 y 4) e integración con los Agentes 1 y 2

Ficha de reanudación del [plan del 15-dic](PLAN_ARCHIVOS_PEG_Y_VIGENCIAS_15_DIC.md). Rama de trabajo:
`mejoras-interfaz-procesos`. Máquina 1 (`FEPI_MAQUINA=1`, proyecto Compose `fepi_impacto_1`).

## Estado

| Paso | Estado | Detalle |
| --- | --- | --- |
| 1. Revisar lo que dejó la otra unidad de proceso (Agentes 3 y 4, sin commit) | Hecho | Agente 3 completo; Agente 4 con fase 1 y la parte de la fase 2 que no depende de los Agentes 1 y 2 |
| 2. Pruebas del cambio | Hecho | Selector por rutas: migraciones correctas; 1 422 rápidas pasan, 1 omitida (sin `herramientas` en el contenedor) y 1 `xfail` (D-159); 122/122 de navegador (`pruebas/e2e` completo) |
| 3. Commit del Agente 3 (P-190, P-191, D-168, MO-175) | Hecho | `aee68a1` (sus mensajes dicen D-163, P-185 y P-186: renumerados al integrar) |
| 4. Commit del Agente 4, primera entrega (G-35, MO-176) | Hecho | `b7f4b50` |
| 5. Integrar los Agentes 1 y 2 de la máquina 2 | Hecho | Partes 1 y 2 (`1134bb7`). Lo de Angel (cuatro ministraciones, D-166) se trajo por cherry-pick y `632936a` sin `6e9d9e3` (`aa2b92c`). Después, C1 y C2 de Omar (`6699d26`, `1ddcad6`, `57f1fd0`, `95be8af`; W-73) |
| 6. Plan de cuatro computadoras, Computadora 03 (C3.1 a C3.4) | Hecho | D-169 y G-36; tabla de folios en [C3_FOLIOS_ESCENARIO.md](C3_FOLIOS_ESCENARIO.md) |
| 7. Subir la rama | Hecho | Solo lo del sistema, desde una copia aparte sobre `origin` (W-74). La Calculadora local sigue sin subir (M-80) |

## Pendientes

1. `6e9d9e3` (HU-7.2, Angel) choca con los commits locales de la Calculadora (C-21 a C-23). Lo resuelve quien lleve la
   Calculadora; sin eso, la rama local no avanza rápido sobre `origin` (M-80).
2. `casos_inicio/peg.py`: `_COMPLETO["cerrada"]` sigue en `pagada`. Con la fecha real (firma en diciembre), PEG tiene un
   solo grupo de meses y no cierra hasta que PROBOSQUE decida el reparto de firmas tardías (C2.1). La prueba C3.2 cierra
   PEG con firma de junio y la vigencia de pruebas.
3. C4 regenera las guías y los datos de prueba con cuatro ministraciones (`generar_datos_prueba_programas.py`,
   `GUIA_DE_LOS_SCRIPTS`); los de G-35 (12 depósitos) quedaron sin subir en `b7f4b50` (M-82). También la persistencia de
   `pagos/0007`.

## Notas

- `VIGENCIA_PRUEBAS` queda apagada bajo pytest salvo que la prueba la encienda (`settings.VIGENCIA_PRUEBAS = True`);
  en Docker sigue a `CARGAR_DEMO` en `web` y `plazos`. En producción (`CARGAR_DEMO=0`) no cambia nada. Desde D-169 solo
  mueve las convocatorias marcadas «fecha de demostración».
- `sistema/datos/dias_inhabiles_2027.json` es un calendario de demostración: se reemplaza por el oficial de la Gaceta.
- No versionar los archivos sueltos de la raíz (`Comentarios profesor.mp4`, `Consulta_rapida_*.zip`, `debug.log`)
  ni el acceso directo `sistema/estaticos/*.lnk`.

## Punto exacto

Ver la fila MO-177 de [AVANCE](AVANCE.md) con el resultado de la batería del corte integrado.
