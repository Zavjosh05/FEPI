# Seguimiento · Guías de un solo folio (C-03 y C-04 de `W-51`)

Traspaso para quien continúe. Rama `mejoras-operacion`. Pidió el responsable del proyecto: guías de prueba **detalladas**
que sigan **un mismo folio** desde el registro hasta el cierre, pantalla por pantalla y campo por campo, con un
recorrido automático que las siga al pie de la letra. Orden de prioridad: **CC, PEG, CRUD (revisar) y PS**. Estado al 10-dic: CC, CRUD y PS hechos; PEG hasta la ministración 1, por decidir. Se acepta un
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

1. ~~**CC.**~~ Hecho y subido (`177cfc6`, `G-15`).
3. **PEG — hecho hasta la ministración 1** (`G-16`). `_operacion_peg(info)` en el generador y
   `sistema/pruebas/e2e/test_guia_peg.py` (modo piloto encendido con `settings.PILOTO_SIN_FECHAS = True`) pasan del
   registro al pago de la ministración 1: envío sin visita, dictámenes sin superficie, Comité inmediato, publicación,
   notificación, modelo de contrato, contrato, firma con credencial del Guardabosque, comprobante de la cuenta en la
   pestaña «Pagos» (PEG paga por depósito, sin oficio), primer reporte por el portal, revisión de la Delegación,
   evaluación y envío al CASPEG, validación en una sesión inmediata de seguimiento y ministración 1 pagada.
   **Pendiente de PEG:** la firma cae en diciembre de 2026 y `reportes.periodos(exp)` tiene un solo periodo, así que las
   ministraciones 2 a 4 (`meses_por_ministracion` `{1:1, 2:2, 3:2, 4:resto}`) no tienen periodos que evaluar y el
   expediente no llega al cierre. Decidir con el responsable si la guía de PEG termina en la ministración 1 (con el
   acuse de depósito `complementarios/acuse_deposito_ministracion_1_PEG.pdf`) o si el modo piloto debe abrir más
   periodos. Revisar también a ojo el PDF `datos_prueba_programas/PEG/GUIA_DE_LLENADO_PEG.pdf`.
4. ~~**CRUD.**~~ Revisada (`G-18`): coincide con las pantallas salvo el tramo 3 (el historial de cambios se guarda pero no
   se ve en ninguna pantalla); texto corregido y PDF regenerado.
5. ~~**PS.**~~ Hecho (`G-17`): `_operacion_ps(info)` en el generador y `sistema/pruebas/e2e/test_guia_ps.py` pasan del
   registro al cierre (Vale de Planta de 4,180 piezas, salida por especie en el vivero, ministraciones de 70 % y 30 %,
   verificación con superficie y sobrevivencia). Notas para quien siga:
   - El registro de PS sube el «Polígono del predio» (`terreno_declarado_tlalmanalco.geojson`): sin él la visita no se
     puede asignar y no hay dónde subirlo después (`P-89`, por decidir; no borrar `subir_terreno` en `C-01`).
   - El recorrido llama a `planta.cargar_catalogo()` porque `cargar_demo()` del núcleo no carga viveros ni especies
     (en `docker compose up` los carga `contrato/demo.py`).
6. Por cada guía: regenerar, recorrido en verde, commit solo de los archivos propios (sin líneas de coautoría), push y
   aviso en el tablero de `AGENTS.md`.

Pendientes del Cierre que no son de esta tarea: C-01 (rutas sin uso `resultado_visita` y `poligono`; `subir_terreno` espera a `P-89`; un
solo `revisar_textos.py`) y C-02 (especificación `modelo.json`, propuesta, `CAMBIOS_HU.md`; consolidar y borrar
`parte_A.md` y `parte_B.md`).
