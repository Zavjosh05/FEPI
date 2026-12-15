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
| 2 | Módulo `fuente_landsat.py` (compuesto nov-dic Landsat 5/7/8, máscara QA_PIXEL, remuestreo a la malla de 10 m) y armonización con Sentinel-2 en el piloto | Hecho (15-dic): `ARMONIZACION` OLI 1.00/0.54, ETM+ 1.04/0.51, TM 1.134/0.468 (umbral Landsat que reproduce la máscara S2 con 0.51; acuerdo 92–96 %, kappa medio 0.59–0.60, ±5 % de ha por año); 11 pruebas (1 con red) | `calculadora/src/fuente_landsat.py`, `calculadora/pruebas/test_fuente_landsat.py`, informe `calculadora/resultados/verificacion/landsat_armonizacion/LEEME.md` (ignorada) |
| 3 | Verificar en el piloto: con caché vacío, con caché lleno y sin caché deben dar IDÉNTICO (`src/comparar_resultados.py`) | Pendiente | `calculadora/resultados/verificacion/` |
| 4 | Conectar Landsat al punto de fuentes por año del motor | Hecho (15-dic): `FuenteLandsat` + `registrar` (2010–2016); NDVI ya en escala S2, el motor usa 0.51 en toda la serie. Piloto: compuesto 2014 por bloques IDÉNTICO a una sola vez; `serie 2014 2017` 16,674 → 16,667 ha | `resultados/verificacion/c23_landsat/`, `c23_serie_2014_2017/` |
| 5 | Generar los compuestos del estado, un año por corrida, en segundo plano con vigilante (aviso si el log pasa 15 min sin cambiar o aparece un Traceback; pedir que no se suspenda el equipo) | Pendiente | `calculadora/datos/compuestos/` (ignorada por git) |
| 6 | Correr `serie` 2010–2025 desde los compuestos, regenerar la página y validar contra Hansen y MapBiomas | Pendiente | |
| 7 | README, CHANGELOG, bitácora (C-23 → Hecho), AVANCE y tablero | Pendiente | |

## Cuidados

- 2026 nov-dic no está completo hasta enero de 2027; hoy solo existe el preliminar sep-oct.
- 2012 solo tiene Landsat 7 con bandeo SLC-off: marcarlo como de menor calidad.
- Landsat es de 30 m: la fuente convierte su NDVI a la escala de Sentinel-2 (`ARMONIZACION`), así que el motor usa 0.51 y el margen 0.10 en todos los años; en la página marcar 2010–2016 como Landsat (±5 % de ha por año en el piloto) y 2010–2012 como Landsat 7 SLC-off.
- Años Landsat: correr con `--no-clasificar-destino` si la comparación termina en un año Landsat (el clasificador lee bandas de Sentinel-2) y sin `--incendios` de esos años (el dNBR busca Sentinel-2).
- No reescribir `calculadora/resultados/` versionados. Corridas nuevas en carpetas nuevas.
- No borrar archivos de control (`progreso_*`, `tiempo.txt`) mientras algo los espere.
- Commits locales sin subir; no tocar el trabajo ajeno sin commitear en `sistema/`, `herramientas/`,
  `datos_prueba_programas/`.

## Último punto exacto

2026-12-15, tarde: pasos 2 y 4 hechos y commiteados («C-23: fuente Landsat 2010–2016 armonizada con Sentinel-2»).
`fuente_landsat.py` tiene la fuente del motor (`FuenteLandsat`, `registrar`), `ARMONIZACION` medida en el piloto
(tablas en `calculadora/resultados/verificacion/landsat_armonizacion/LEEME.md`) y `fallar_lectura=True` (una lectura
fallida detiene el bloque en vez de guardar un compuesto incompleto). Pruebas: `test_fuente_landsat.py` 10 + 1 con red
(`CALCULADORA_RED=1`); `test_compuestos.py` sigue pasando. Prueba real en el piloto: `compuesto --anio 2014` (6 escenas,
ETM+ 3 y OLI 3; 3 min 18 s; 1.6 MB) IDÉNTICO por bloques y de una sola vez; `serie --anios 2014 2017 --umbral-ndvi 0.51
--bloques --compuestos resultados/verificacion/c23_landsat --no-clasificar-destino`: bosque 16,674 ha (2014, Landsat) y
16,667 ha (2017, Sentinel-2; sin encadenar 16,540). Pendiente para quien integre: el motor sigue usando
`fail_on_error=False` en Sentinel-2 (un compuesto guardado con lecturas fallidas queda así para siempre; en la medición
del 15-dic hubo fallas de DNS que dejaron pedazos sin leer); el clasificador de destino y el dNBR no tienen versión
Landsat. Siguiente: paso 3 (si no lo cerró el otro frente) y paso 5 (compuestos del estado 2010–2016 con Landsat; ~3
min por año en el piloto).
