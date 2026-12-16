# Plan W-79 · Reporte Agente 1 (Atemporalidad de demostración y scripts por programa)

- **Alcance ejecutado:** Sección 2 del plan `PLAN_DEMO_CLIENTE_ATEMPORAL_FIRMAS_EXPEDIENTE_15_DIC.md` (A1.1 a A1.5, hitos granulares en `escenario.py`/`escenario_prueba.py`, 80 scripts `.bat` en `sistema/scripts_prueba/{PEG,PS,RHF,PSA,CC,MFS}/`, `GUIA_DE_LOS_SCRIPTS.md` y pruebas).
- **Migraciones Django:** Ninguna (0 archivos de migración creados o modificados).
- **Producción intacta (`VIGENCIA_PRUEBAS=False`, `PILOTO_SIN_FECHAS=False`):** Todas las relajaciones temporales están protegidas detrás de `nucleo.plazos.modo_atemporal_activo()`.

## Cambios realizados

1. **A1.1 · Interruptor atemporal unificado y bloqueos temporales**
   - `sistema/nucleo/plazos.py`: se agregó `modo_atemporal_activo()` (`vigencia_pruebas_activa()` o `ejecucion.reportes.piloto_sin_fechas()`).
   - `sistema/dictamen/sesiones.py`: en modo atemporal `enviar_convocatoria()` permite `inmediata=True` y omite la anticipación mínima.
   - `sistema/dictamen/aprobacion.py`: en modo atemporal `registrar_acta()` omite el bloqueo `ahora < sesion.fecha_hora`.
   - `sistema/convocatorias/models.py`: `estado_publico()` usa `self.cierre_vigente` y mantiene abiertas las convocatorias de demostración (`fechas_demostracion=True`) en modo atemporal.
   - `sistema/contrato/models/planta.py`: `ValePlanta.vencido(hoy=None)` devuelve `False` en modo atemporal cuando `hoy is None` (sin alterar evaluaciones explícitas con fecha).
   - `sistema/pagos/cheques.py`: `registrar_cobro()` permite cobrar cheques fuera de ventana en modo atemporal.
   - `sistema/recepcion/servicios.py`: `revisar_requisito()` y `problemas_para_enviar()` omiten el vencimiento de 5 días hábiles de faltantes en ventanilla en modo atemporal.

2. **A1.2 · PEG 3/3/3/3 y reportes atemporales (`D-170`, `R-18`)**
   - `sistema/datos/ejecucion.json`: `meses_por_ministracion` actualizado a `{"1": 3, "2": 3, "3": 3, "4": 3}` junto con `supuesto_correspondencia`.
   - `sistema/ejecucion/comprobaciones.py`: `periodos()` devuelve los 12 meses del ejercicio cuando `modo_atemporal_activo()` está activo y el contrato está firmado (manteniendo el filtro `fin >= firmado_en` en producción); `periodo_iniciado()` respeta `modo_atemporal_activo()`.
   - `sistema/ejecucion/reportes.py`: `grupos_ministracion()`, `situacion()`, `_en_vigencia_contrato()`, `periodos_por_evaluar()` y `enviar_evaluacion()` actualizados para evitar cierres prematuros o `NO_ENTREGO` automáticos en modo atemporal y calcular dinámicamente la distribución por ministración.

3. **A1.3 · Hitos granulares y contrato A2→A1**
   - `sistema/nucleo/escenario.py` y `sistema/nucleo/management/commands/escenario_prueba.py`:
     - Se conservan las 11 `ETAPAS` canónicas intactas y se añaden `HITOS_GRANULARES` (`vale_emitido`, `m1_reportes`, `m1_pagada_sin_acuse`, `m1_remitida`, `m2_reportes`, `m2_pagada`, `m3_reportes`, `m3_pagada`, `m4_reportes`, `m4_pagada`, `comprobacion`, `verificada`, `cierre_ejercicio`) y `ETAPAS_ACEPTADAS`.
     - `_firma()` invoca `getattr(contratos, "generar_contrato_firmado_pdf", None)` con respaldo a `archivo_demo(...)`.
     - `_comprobacion()` en CC carga tanto `aviso_termino` como `informe_final` (`FO-PB-509-A`).
     - `_verificada()`, `_cerrar()`, `_vale_emitido()` y `_vencido_sin_reporte()` completados sin requerir mover el reloj en modo atemporal.

4. **A1.4 · Carpetas de scripts `.bat` por programa y guía**
   - Se crearon **80 scripts `.bat`** (con saltos de línea CRLF) distribuidos en:
     - `sistema/scripts_prueba/PEG/` (16 scripts)
     - `sistema/scripts_prueba/PS/` (14 scripts)
     - `sistema/scripts_prueba/RHF/` (13 scripts)
     - `sistema/scripts_prueba/PSA/` (13 scripts)
     - `sistema/scripts_prueba/CC/` (12 scripts)
     - `sistema/scripts_prueba/MFS/` (12 scripts)
   - `documentacion/4_usuarios/GUIA_DE_LOS_SCRIPTS.md`: se añadió la sección 4 documentando las 6 carpetas, los hitos granulares y el modo atemporal.

5. **A1.5 · Pruebas**
   - Nueva suite `sistema/pruebas/test_demo_atemporal_y_scripts.py`.
   - Ajustes en `sistema/pruebas/test_nucleo_escenario.py` y `sistema/pruebas/test_peg_pagos_cierre.py` acordes al reparto `3/3/3/3` y modo atemporal.

## Verificación
- Compilación sintáctica (`python3 -m py_compile`) sin errores en todos los archivos Python modificados y creados.
- Verificación de los 80 archivos `.bat` (existencia, CRLF y llamada a `..\_correr.bat`).
- *Nota de entorno:* En el entorno de generación no está instalado Docker/PostgreSQL/PostGIS; ejecutar localmente en Docker las pruebas de Django:
  - `python herramientas/pruebas_afectadas.py --base <sha_base> --explicar`
  - `python herramientas/pruebas_afectadas.py --base <sha_base>`
  - `docker compose exec web python manage.py makemigrations --check --dry-run`
