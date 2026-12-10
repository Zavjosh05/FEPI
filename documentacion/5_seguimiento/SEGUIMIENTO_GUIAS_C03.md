# Seguimiento · Guías de un solo folio (C-03 y C-04 de `W-51`)

Traspaso para quien continúe. Rama `mejoras-operacion`. Pidió el responsable del proyecto: guías de prueba **detalladas**
que sigan **un mismo folio** desde el registro hasta el cierre, pantalla por pantalla y campo por campo, con un
recorrido automático que las siga al pie de la letra. Orden de prioridad: **CC, PEG, CRUD (revisar) y PS**. Se acepta un
**modo piloto** que se salte los filtros de fechas para poder recorrer todo el proceso.

## 1. Cómo está armado

| Pieza | Archivo | Qué hace |
| --- | --- | --- |
| Pasos de la guía | `herramientas/generar_datos_prueba_programas.py` → `operacion_de(clave, info)` | Lista de pasos `{id, quien, donde, campos, boton, resultado}`; cada campo se arma con `_c(clave, campo, valor, obligatorio, archivo, nota)`. Hoy solo devuelve pasos para `CC`; para los demás devuelve `None` y la guía conserva la «Parte 2 con expedientes de la demostración» |
| Tablas en el PDF | mismo archivo → `_html_operacion(op, ruta)`, llamado desde `html_guia` | Sustituye «Pasos 2 en adelante» y la Parte 2 cuando hay `operacion`. `{hoy}` y `{manana}` se muestran como «La fecha de hoy/mañana» |
| Datos para el recorrido | `datos_prueba_programas/<CLAVE>/datos_captura.json` → clave `"operacion"` | Los mismos pasos en JSON |
| Lectura de la guía en pruebas | `sistema/pruebas/e2e/_guia.py` | `captura(clave)`, `archivo(clave, ruta)`, `registrar(clave)` (registro con los valores y archivos de la guía), `paso(clave, id)` → `{clave_del_campo: valor}` |
| Montaje | `sistema/docker-compose.yml`, servicio `pruebas` | `../datos_prueba_programas:/datos_prueba_programas:ro` (si no está montado, la prueba se salta) |
| Recorrido de CC | `sistema/pruebas/e2e/test_guia_cc.py` | `cargar_demo()` + `registrar("CC")` + navegador por los 20 pasos con los valores de `paso(...)` |

Comandos (desde `sistema/`, dentro de WSL):

```bash
# Regenerar datos y guías
docker compose --profile pruebas run --rm --no-deps -v '<repo>':/repo -w /repo --entrypoint python pruebas herramientas/generar_datos_prueba_programas.py
# Recorrido de la guía de CC
docker compose --profile pruebas run --rm pruebas pytest -p no:xdist pruebas/e2e/test_guia_cc.py -q -x
# Comprobar que las seis guías registran su solicitud
docker compose --profile pruebas run --rm -v '<repo>':/repo -e MODO=validar pruebas python manage.py shell -c "import runpy; runpy.run_path('/repo/herramientas/revisar_formulario_registro.py', run_name='__main__')"
```

## 2. Estado al dejarlo

**CC.** El recorrido ya pasó, en corridas sucesivas, por: registro → asignación de visita → `/campo/` (CSV, confirmaciones,
cierre) → envío → validación → dictamen técnico → jurídico → Comité con sesión inmediata y acta → publicación →
notificación → modelo de contrato → contrato → firma → oficio y comprobante → ministración 1 → portal (dos envíos) →
verificación → solicitud de ministración 2. Lo último que falló fue una carrera de navegación al pasar al pago de la
ministración 2 (se agregó `expect_navigation` en `_solicitar`); faltaba confirmar el pago 2 y el cierre.

Correcciones de la guía que salieron del recorrido (ya en el generador):

- El técnico entra directo a `/campo/` y abre la visita con «Abrir visita y levantar polígono» de su tarjeta.
- Los requisitos **opcionales ya no se entregan** en el registro (antes se subía el contrato de usufructo de una persona
  propietaria y el jurídico precargaba «usufructo»). En el jurídico se elige «Escritura pública».
- Medio de notificación: «En persona, en la Delegación o en el predio».
- Modelo de contrato: la demostración ya trae la plantilla base de CC «BORRADOR»; se abre, se borra la línea de la marca
  con «Guardar versión nueva» y la Jurídica la valida. Solo si no existe se usa «Crear plantilla base».
- Verificación: documento «Minuta de verificación en campo» con `06_verificacion_en_campo/minuta_verificacion_campo_CC.pdf`.

**CC terminada y subida** (commit `177cfc6`, `G-15`): `test_guia_cc.py` pasa del registro al cierre.

**Modo piloto hecho** (`D-146`): `ejecucion/reportes.py` → `piloto_sin_fechas()` (variable `PILOTO_SIN_FECHAS`; en
`web` sigue a `CARGAR_DEMO`, en `pruebas` apagado; `settings.PILOTO_SIN_FECHAS` en pruebas). Permite reportar un periodo
que no ha empezado (`comprobaciones.py`), verlo en «Periodos por evaluar» y enviar su evaluación antes de que termine;
con el periodo en curso solo se envían quienes ya reportaron. Prueba `test_hu_4_3_piloto_sin_fechas.py`.
PEG: la ministración 1 cubre **un** periodo (`datos/ejecucion.json` → `meses_por_ministracion` `{1:1, 2:2, 3:2, 4:resto}`);
la validación del CASPEG es un acuerdo `validacion_reportes` de una sesión de **seguimiento** (ver `_validar` en
`pruebas/test_hu_4_3.py`): revisar si la sesión inmediata aplica también a seguimiento.

## 3. Qué falta, en orden

1. **CC.** Correr `test_guia_cc.py` hasta verde; quitar el `print("CONFIRMACIONES…")` de diagnóstico; correr `MODO=validar`
   (6/6) y `pruebas/test_hu_8_6_importar_poligono.py` (el registro ya no entrega opcionales: revisar que nada dependa de
   eso, por ejemplo `pruebas/e2e/test_recorrido_hu_1_1_*`). Abrir el PDF de CC y revisar que las tablas se lean bien.
   Commit `W-51: guía de CC con un solo folio del registro al cierre (C-03, C-04)` con su renglón en `BITACORA.md`
   (siguiente `G-` libre) y en `AVANCE.md`; push a `origin/mejoras-operacion`; avisar que la guía de CC está lista.
2. ~~**Modo piloto de fechas (PEG).**~~ Hecho (`D-146`). Los reportes mensuales bloquean: `ejecucion/comprobaciones.py` (≈ línea 180, «No se
   puede reportar un periodo que todavía no empieza») y `ejecucion/reportes.py` (≈ línea 374, «… todavía no termina»).
   Propuesta: permitirlos cuando `demostracion_activa()` sea verdadero (como la sesión inmediata del Comité), con un
   aviso visible «Modo piloto» y su prueba (`test_hu_…_piloto`). Registrar la decisión en la bitácora (`D-` libre).
   Consultar con el responsable antes si se prefiere otra bandera (por ejemplo `PILOTO_SIN_FECHAS=1` en `.env`).
3. **PEG.** Agregar `operacion_de("PEG")` (sin visita de campo, sin superficie; dictamen técnico «Factible»; contrato o
   convenio según sus Reglas; reportes mensuales con el modo piloto) y `test_guia_peg.py` copiando la forma de CC.
4. **CRUD.** `datos_prueba_programas/CRUD_PROGRAMAS/GUIA_CRUD_PROGRAMAS.md` (PDF con `herramientas/md_a_pdf.py`):
   revisar contra las pantallas actuales; su recorrido ya pasa en la batería.
5. **PS.** `operacion_de("PS")` y `test_guia_ps.py`. Visita con `tec_amecameca` (Tlalmanalco) y CSV
   `puntos_visita_tecnica_tlalmanalco.csv`; ver en `test_recorrido_sprint_2_completo.py` los pasos propios de PS.
6. Por cada guía: regenerar, recorrido en verde, commit solo de los archivos propios (sin líneas de coautoría), push y
   aviso en el tablero de `AGENTS.md`.

Pendientes del Cierre que no son de esta tarea: C-01 (rutas sin uso `resultado_visita`, `poligono`, `subir_terreno`; un
solo `revisar_textos.py`) y C-02 (especificación `modelo.json`, propuesta, `CAMBIOS_HU.md`; consolidar y borrar
`parte_A.md` y `parte_B.md`).
