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
| 1 | Subcomando `compuesto` y opción `--compuestos DIR` en `correr`/`serie` (Sentinel-2), con JSON de parámetros y lectura por ventana | Hecho (15-dic): revisado; al escribir un compuesto la lectura es estricta (`compuesto_indice(..., estricto=True)`), 3 intentos por bloque y, si sigue fallando, se detiene sin escribir el bloque (nunca con huecos); sin `--compuestos` no cambia. 8 pruebas en `test_compuestos.py` (nueva: fallas de lectura) | `calculadora/src/prototipo_masa_forestal.py`, `calculadora/pruebas/test_compuestos.py` |
| 2 | Módulo `fuente_landsat.py` (compuesto nov-dic Landsat 5/7/8, máscara QA_PIXEL, remuestreo a la malla de 10 m) y armonización con Sentinel-2 en el piloto | Hecho (15-dic): `ARMONIZACION` OLI 1.00/0.54, ETM+ 1.04/0.51, TM 1.134/0.468 (umbral Landsat que reproduce la máscara S2 con 0.51; acuerdo 92–96 %, kappa medio 0.59–0.60, ±5 % de ha por año); 11 pruebas (1 con red) | `calculadora/src/fuente_landsat.py`, `calculadora/pruebas/test_fuente_landsat.py`, informe `calculadora/resultados/verificacion/landsat_armonizacion/LEEME.md` (ignorada) |
| 3 | Verificar en el piloto: con caché vacío, con caché lleno y sin caché deben dar IDÉNTICO (`src/comparar_resultados.py`) | Hecho (15-dic): sin = lleno = vacío IDÉNTICO en las 8 salidas; NDVI bit a bit; dos compuestos generados aparte, iguales bit a bit. 9.8 MB por año (float32, zona de interés); con `compuesto --zona-forestal` 5.2 MB y también IDÉNTICO (umbral 0.50). Tamaños y tiempos del estado en el README («Compuestos anuales guardados») | `calculadora/resultados/verificacion/` |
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

2026-12-15, tarde: pasos 1 y 3 hechos y commiteados («C-23: compuestos Sentinel-2 guardados y verificados en el piloto»).
Revisión del código: correcto en clave, malla, ventanas, reanudación y nodata; se corrigió que un compuesto se guardara
con escenas omitidas por fallas de red (ahora lectura estricta, 3 intentos y, si persiste, se detiene sin escribir el
bloque). Piloto 2023→2024 (umbral auto, de una sola vez): sin caché = caché lleno = caché vacío IDÉNTICO
(`comparar_resultados.py`, 8 salidas); con `compuesto --zona-forestal` y umbral 0.50, IDÉNTICO. 9.8 MB por año en
float32 con la zona de interés, 5.2 MB con la zona forestal. Pruebas: `test_compuestos.py` 8; batería completa 115 + 2 del
navegador que fallaron con la máquina cargada y pasan solas. Hallazgo aparte: la lectura de bandas del clasificador
(`rasgos_en_puntos`, `fail_on_error` por defecto) se cortó por la red tres veces hoy, con y sin caché; se retoma con el
mismo comando (propuesta: reintentos ahí también).

**Decisión pendiente de Joshua antes del paso 5:** con float32 y toda la zona de interés el estado ocupa ~680 MB por año
de Sentinel-2 (~7.5 GB para 2010–2026), fuera del presupuesto. Sin pérdida y dentro del presupuesto: recorte a la zona
forestal (`compuesto --zona-forestal datos/edomex/usv_serie7_edomex.gpkg`): ~155 MB por año, ~1.7 GB en total; exige
umbral numérico (0.51) y regenerar si se amplía la zona. Alternativas con pérdida: int16 (~355 MB por año con la zona de
interés, ~80 MB con la zona forestal; cambia ~0.006 % de los píxeles de bosque). Comando de un año (desde `calculadora/`):
`python src/prototipo_masa_forestal.py compuesto --aoi datos/edomex/estado_mexico.gpkg --anio 2024 --compuestos
datos/compuestos` (+ `--zona-forestal datos/edomex/usv_serie7_edomex.gpkg` si se elige el recorte). Estimado: de 40 min a
2.5 h por año según la red. Siguiente: paso 5, con vigilante.
