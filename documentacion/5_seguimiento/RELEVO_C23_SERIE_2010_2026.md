# Relevo · C-23 · Serie del bosque 2010–2026 con compuestos NDVI anuales guardados

Documento para que cualquier persona o unidad de proceso retome la tarea si se interrumpe.
Leer primero `AGENTS.md` (secciones 1 a 9) y `calculadora/README.md`.

## Decisión (Joshua, 15-dic-2026)

- Serie anual del bosque de 2010 a 2026.
- Cada año se procesa **una sola vez** y se guarda solo su compuesto NDVI (excepción a la regla de no guardar
  cachés grandes). Presupuesto: ~100–200 MB por año del estado, ~3 GB en total como máximo. Había ~30 GB libres.
- Sentinel-2 (Earth Search, `sentinel-2-c1-l2a`) para 2016–2026; Landsat Collection 2 Level-2 desde el STAC de
  Planetary Computer (firmado con SAS, sin cuenta; no el bucket de AWS, que cobra la lectura) para 2010–2015.
- Contexto y opciones evaluadas: bitácora C-23. Revisión de datos previa: C-22 y
  [REVISION_DATOS_CALCULADORA_14_DIC.md](REVISION_DATOS_CALCULADORA_14_DIC.md).

## Estado (se actualiza en cada avance)

| Paso | Qué | Estado | Dónde |
|---|---|---|---|
| 1 | Subcomando `compuesto` y opción `--compuestos DIR` en `correr`/`serie` (Sentinel-2), con JSON de parámetros y lectura por ventana | En curso (tarea delegada) | `calculadora/src/prototipo_masa_forestal.py`, `calculadora/pruebas/test_compuestos.py` |
| 2 | Módulo `fuente_landsat.py` (compuesto nov-dic Landsat 5/7/8, máscara QA_PIXEL, remuestreo a la malla de 10 m) y armonización con Sentinel-2 en el piloto | En curso (tarea delegada) | `calculadora/src/fuente_landsat.py`, `calculadora/pruebas/test_fuente_landsat.py`, informe en `calculadora/resultados/verificacion/landsat_armonizacion/` (ignorada) |
| 3 | Verificar en el piloto: con caché vacío, con caché lleno y sin caché deben dar IDÉNTICO (`src/comparar_resultados.py`) | Pendiente | `calculadora/resultados/verificacion/` |
| 4 | Conectar Landsat al punto de fuentes por año del motor | Pendiente | |
| 5 | Generar los compuestos del estado, un año por corrida, en segundo plano con vigilante (aviso si el log pasa 15 min sin cambiar o aparece un Traceback; pedir que no se suspenda el equipo) | Pendiente | `calculadora/datos/compuestos/` (ignorada por git) |
| 6 | Correr `serie` 2010–2025 desde los compuestos, regenerar la página y validar contra Hansen y MapBiomas | Pendiente | |
| 7 | README, CHANGELOG, bitácora (C-23 → Hecho), AVANCE y tablero | Pendiente | |

## Cuidados

- 2026 nov-dic no está completo hasta enero de 2027; hoy solo existe el preliminar sep-oct.
- 2012 solo tiene Landsat 7 con bandeo SLC-off: marcarlo como de menor calidad.
- Landsat es de 30 m: su bosque debe usar el umbral armonizado, no 0.51, y mostrarse como serie aparte.
- No reescribir `calculadora/resultados/` versionados. Corridas nuevas en carpetas nuevas.
- No borrar archivos de control (`progreso_*`, `tiempo.txt`) mientras algo los espere.
- Commits locales sin subir; no tocar el trabajo ajeno sin commitear en `sistema/`, `herramientas/`,
  `datos_prueba_programas/`.

## Último punto exacto

2026-12-15 (corte por límite de uso): las dos tareas delegadas se detuvieron a medio camino y su trabajo se commiteó SIN VERIFICAR (commit «C-23 sin verificar»): `src/compuestos.py`, cambios en `src/prototipo_masa_forestal.py`, `src/fuente_landsat.py`, `pruebas/test_compuestos.py`, `pruebas/test_fuente_landsat.py`, `.gitignore` y CHANGELOG. No se sabe si las pruebas pasan ni si el piloto da IDÉNTICO. Siguiente: (1) leer el diff de ese commit; (2) correr `.venv/Scripts/python.exe -m pytest calculadora/pruebas -q -p no:cacheprovider` y `demo`; (3) seguir desde el paso 1 de la tabla (verificación en el piloto) y el paso 2 (armonización de Landsat en el piloto, informe en `resultados/verificacion/landsat_armonizacion/`). Revisar si quedó alguna corrida del piloto a medias en `calculadora/resultados/verificacion/` (log, `progreso_*`) antes de repetirla.
