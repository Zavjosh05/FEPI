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
| 5 | Generar los compuestos del estado, un año por corrida, en segundo plano con vigilante | Hecho en juego rápido (`datos/compuestos_rapidos/`, 16 años 2010–2025 completos: Landsat 2010–2016 y mosaico Sentinel-2 Q4 2017–2025). En método completo 10 m (`datos/compuestos/`): 2016 terminado; resto pausado | `calculadora/datos/compuestos_rapidos/` |
| 6 | Correr `serie` 2010–2025 desde los compuestos, regenerar la página y validar | Hecho (15-dic): `MAX_ANIOS = 16` (`uint16`), `--pares clave` (20 comparaciones + preliminar 2025–2026), corrida estatal 2010–2025 en `resultados/edomex_serie_2010_2025_rapida/` con `LEEME.md`, mejoras de interfaz Bloques A, B y C en `plantilla_mapa.html` y sitio publicado en `docs/calculadora/` y `docs/mapa_edomex.html`. Pendiente en iteración siguiente: sumar incendios dNBR 2019–2024 y destino de pérdidas a los años recientes | `calculadora/resultados/edomex_serie_2010_2025_rapida/`, `docs/calculadora/`, `docs/mapa_edomex.html` |
| 7 | README, CHANGELOG, bitácora (C-23 y C-25 → Hecho), AVANCE y tablero | Hecho (15-dic) | `calculadora/CHANGELOG.md`, `documentacion/5_seguimiento/{BITACORA,AVANCE}.md`, `AGENTS.md` |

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

**2026-12-15, ~15:40 (Joshua se fue; guardado antes de un posible corte).**

1. **Compuestos a 10 m (método completo, nov-dic, `datos/compuestos/`, float32 recortado a la zona forestal):**
   - Terminado: 2016 (Landsat, 37 min).
   - A medias, se retoman por bloques: 2024 (54 de 84), 2023 (~9 de 84), 2015 (Landsat).
   - Sin empezar: 2025, 2022–2017 (Sentinel-2) y 2014–2010 (Landsat).
   - Todas las cadenas están DETENIDAS a propósito; nada corre.
   - Para retomar (desde la raíz; cada cadena con años distintos):
     `bash calculadora/resultados/verificacion/c23_estado/cadena.sh A 2024 2025 2021 2019 2017`,
     `... cadena.sh B 2023 2022 2020 2018` y `... cadena.sh C 2015 2014 2013 2012 2011 2010`.
   - Medido: dos cadenas de Sentinel-2 en paralelo apenas suman 10–15 % (el límite son las lecturas a Earth Search). Landsat (Planetary Computer) no le quita velocidad a Sentinel-2. Sentinel-2 tarda ~1–2 h por año y Landsat ~40 min.
2. **Juego rápido (pedido de Joshua: la serie 2010–2025 en ~1 hora):**
   - Fuente nueva `calculadora/src/fuente_mosaico.py`: mosaicos trimestrales Q4 de Copernicus, sin nubes, del espejo anónimo `https://data.source.coop/tge-labs/sentinel-2-quarterly-cloudless-mosaics/{año}/Q4/{MGRS}_0_0/B04.tif` (y B08).
     - 2017–2025, 9 teselas; se lee el overview de 20 m (32 s por banda y tesela).
     - Es oct-dic y el primer cuartil, no la mediana de nov-dic: se armoniza contra `resultados/edomex_serie_2023_2025/bosque_por_anio.tif`.
   - Se elige con `--fuentes rapidas` y se guarda en `datos/compuestos_rapidos/` (ignorada por git).
   - Lo estaba construyendo una tarea delegada; si no hay commit «C-23 rápida», su código quedó SIN VERIFICAR en el árbol de trabajo: `fuente_mosaico.py`, `test_fuente_mosaico.py`, cambios en `fuente_landsat.py` y `prototipo_masa_forestal.py`. Ver su punto exacto abajo, si lo dejó.
   - Pasos que faltan:
     - armonización (kappa, acuerdo y hectáreas por año);
     - compuestos rápidos 2010–2025;
     - `serie --anios 2010 … 2025 --umbral-ndvi 0.51 --bloques --compuestos datos/compuestos_rapidos --fuentes rapidas --no-clasificar-destino`, sin incendios, en `resultados/edomex_serie_2010_2025_rapida/` con su `LEEME.md`;
     - regenerar la página;
     - después, los incendios 2019–2024 y el clasificador de los años recientes.
3. **Interfaz en GitHub:**
   - C-21 (ahora C-24), C-22 y lo de Angel (`6e9d9e3`) están en la rama `origin/calculadora-interfaz-15-dic`: `1637ed2` y `cfb0de3`, con 103/103 pruebas.
   - W-77 integra estos cambios en la copia local de `mejoras-interfaz-procesos`. El selector queda en C-24 y la serie de 16 años en MO-182.
4. **Juego rápido, punto exacto (15-dic, 15:35):**
   - En commit `8081811` («C-23 rápida»): `fuente_mosaico.py`, `FuenteLandsatRapida` + `registrar_rapida` en `fuente_landsat.py` y `--fuentes {estandar,rapidas}` en el motor (por defecto no cambia). 8 pruebas en `test_fuente_mosaico.py`; con las de compuestos y Landsat, 25 pasan y 1 se salta.
   - Armonización medida en todo el estado (`resultados/verificacion/c23_rapida/armonizar.py`, 113 s; muestra de 1 de cada 7 × 7 píxeles, 1,046,137 puntos de la zona forestal, contra `bosque_por_anio.tif`): `ndvi = 0.51 + 1.11 × (ndvi_mosaico − 0.565)`.
     - Umbral 0.565: kappa 0.829, 0.753 y 0.745 (2023, 2024, 2025; media 0.776); acuerdo 97.5, 96.1 y 95.9 %; hectáreas −0.8, −0.1 y +0.3 %.
     - Sin armonizar, el mosaico con 0.51 da +1.8 a +3.6 % de ha y kappa 0.69–0.81.
     - Pendiente RMA: 1.12 en 2024 (r 0.958) y 1.02 en 2023, con un compuesto parcial; se usa la media ponderada, 1.11.
   - Lectura del mosaico: 9 teselas × 2 bandas a 20 m en 31–41 s por año con 8 hilos. Con `CPL_VSIL_CURL_CACHE_SIZE=0` o HTTP/2, GDAL tarda más de un minuto por banda: no usarlos.
   - Corre ahora (registros en `resultados/verificacion/c23_rapida/`, tiempos en `tiempos.txt`; compuestos en `datos/compuestos_rapidos/`):
     - cadena `L 2016 … 2010`: Landsat, el estado entero de una vez por año;
     - cadenas `M1 2025 2023 2021 2019 2017` y `M2 2024 2022 2020 2018`: el mosaico.
   - Para retomar desde `calculadora/`: `bash resultados/verificacion/c23_rapida/cadena.sh <NOMBRE> <AÑOS…>`. Un año terminado se salta.
   - La cadena C del método completo (Landsat 2015…2010) se detuvo para dejarle la red al juego rápido. Está anotado en `c23_estado/tiempos.txt`.
   - Siguiente paso: `serie --anios 2010 … 2025 --umbral-ndvi 0.51 --bloques --compuestos datos/compuestos_rapidos --fuentes rapidas --no-clasificar-destino` con zona forestal y unidades, en `resultados/edomex_serie_2010_2025_rapida/`, con su `LEEME.md`.
5. **Cierre del juego rápido 2010–2025 e interfaz (15-dic, 17:10):**
   - Completados los 16 compuestos rápidos `2010–2025` en `datos/compuestos_rapidos/` (uno por vez en Landsat para evitar el pico de memoria ZSTD al correr dos años en paralelo).
   - Motor y generador actualizados a 16 años (`MAX_ANIOS = 16`, `uint16`, `--pares clave`, `fuentes_anios`), más sincronización del diff de `calculadora-interfaz-15-dic` (`cfb0de3`: `celdas` en `historico.py`, «Otras coberturas sin árboles», referencia oficial INEGI).
   - Corrida estatal `2010–2025` completada en 9m49s (84/84 bloques, RAM pico 1.4 GB): zona forestal 512,576 ha; bosque 432,065 ha (2010) → 450,500 ha (2025), tendencia +487.1 ha/año (+0.113 %/año) en total y −55 ha/año en núcleo forestal (Coníferas −111.0 ha/año, Mesófilo −16.6 ha/año, Selva baja +484.0 ha/año).
   - Publicado en `docs/calculadora/` (430 kB carga inicial, 21 comparaciones) y `docs/mapa_edomex.html` (17.8 MB) con las 8 mejoras de interfaz (Bloques A, B y C).
   - Pendiente opcional para el siguiente paso: añadir incendios dNBR (2019–2024) y clasificación de destino de pérdidas a los años recientes de la serie 2010–2025, y completar los compuestos a 10 m estándar si se requiere mayor resolución espacial.
6. **Correcciones posteriores y trabajo en curso (15-dic, ~20:40).** Si otra persona o herramienta retoma, empezar aquí.
   - **C-26 HECHO, commit `38a92aa`.**
     - La serie oficial a 10 m vuelve a 2023–2025: el par oficial gana y ninguna comparación mezcla métodos.
     - La serie rápida se reinicia en 2013 y en 2017 (`--reiniciar-cadena-en`); los pares que cruzan un reinicio se muestran «Cambio de fuente: no comparable».
     - Dos cifras de superficie: PROBOSQUE 1,065,367 ha y zona de la calculadora 512,576 ha.
     - Pruebas: 148 pasan y 2 se omiten.
     - Por verificar: el salto 2010→2011 (+13,632 ha, mismo sensor Landsat 7).
   - **C-27 EN CURSO: estimación de pérdida y ganancia por especie.**
     - Ya hecho, sin commit: los datos en `calculadora/src/especies_infys.py` (`reparto_por_tipo`, `especies_del_tipo`, `tipo_de_genero`, `GENEROS_POR_TIPO`; solo árboles vivos; el 15 % cae en «otro»), con sus pruebas en `calculadora/pruebas/test_hu_7_5_reparto_especies.py`. `especies.json` ya trae la clave `reparto`.
     - Falta: la tabla plegable «Estimación por especie (reparto del inventario)» bajo «Pérdida y ganancia por tipo de bosque», en `plantilla_mapa.html`.
       - Pérdida estimada = (incendio + otras del tipo) × proporción; ganancia estimada = ganancia del tipo × proporción.
       - Marcar «†» cuando se usa la proporción estatal.
       - Aviso de que es una estimación; descarga CSV.
       - Pruebas: la suma por tipo cuadra, el respaldo estatal se marca y el aviso aparece.
       - Regenerar la página con el comando del commit `38a92aa`.
       - Fila C-27 en BITACORA y CHANGELOG.
     - Ejemplo de control: Amecameca 2023→2024, coníferas −87 ha, repartidas en *Cupressus lusitanica* 57 % y *Pinus hartwegii* 42 %.
     - Si no hay commit «C-27», revisar `git diff` de esos archivos antes de seguir.
   - **C-28 EN CURSO: MapBiomas México, Colección 1, 2010–2025.**
     - Fase 1, datos (sin tocar la página):
       - descarga o lectura por ventana del estado, con máximo ~300 MB, en `calculadora/datos/edomex/mapbiomas/` (ignorada por git), con su `LEEME.md`;
       - licencia y cita;
       - agrupación de la leyenda en las clases de `historico.py`;
       - módulo `calculadora/src/fuente_mapbiomas.py` (resumen por municipio en celdas de 90 m con máscara común, transiciones, bosque por año) y `calculadora/pruebas/test_fuente_mapbiomas.py`;
       - comparación con la serie de la calculadora y el ruido anual contra el 6.2–8.3 % de Impact Observatory, en `calculadora/resultados/validacion_mapbiomas/`.
     - Fase 2, después de C-27 porque toca los mismos archivos: agregarlo a la vista «Histórico» y a la validación de la página, mostrándolo como fuente aparte (otra definición de bosque, 30 m).
     - No usar Google Earth Engine ni nada que pida cuenta; si la descarga pide cuenta, la crea Joshua.
     - Si no hay commit «C-28», buscar su punto exacto en `calculadora/datos/edomex/mapbiomas/LEEME.md`.
   - **Otros pendientes:**
     - Integrar o cerrar la rama `origin/calculadora-interfaz-15-dic`: su contenido ya entró a esta rama con `6e0ebf5`.
     - Incendios dNBR y destino para 2019–2022 en la serie rápida.
     - Compuestos a 10 m: siguen detenidos y se retoman con `cadena.sh`.
     - Pedir a PROBOSQUE la capa de su Inventario Forestal y de Suelos estatal 2022, para alinear la zona con su cifra de ~1.07 millones de ha.
   - **Reglas:**
     - Commits sin Co-Authored-By y sin mencionar herramientas.
     - Nunca subir `main` ni force-push.
     - `git add` solo con rutas propias: otras personas trabajan en el mismo árbol, en `sistema/`, `herramientas/` y `datos_prueba_programas/`.
     - Batería: `.venv/Scripts/python.exe -m pytest calculadora/pruebas -q -p no:cacheprovider`, desde la raíz.
7. **16-dic-2026, ~7:30. C-28 a C-31 hechos.** Commits locales, sin subir:
   - **C-28 MapBiomas** (`db7dea3`, `b4c8617`):
     - estadísticas oficiales de la API, colección 1.1;
     - ráster recortado de 40 MB en `datos/edomex/mapbiomas/`, ignorado por git;
     - ruido anual de 1.2–1.6 % y transiciones.
   - **C-29 interfaz** (`94d323f`): pestañas, evolución en barras, 50 pares comparables, balance por año y antes y después por capas.
   - **C-30 MapBiomas en la página** (`6582e91`): superficie forestal de 1,281,495 ha en 2025.
   - **C-31 INEGI ampliada** (`379aec8`, `e1487b7`, `4046a02`):
     - zona de 1,073,834 ha: B, S, M, VSA/, VSa/, VSh/, PH, VW, VT, VHH, PI y PC;
     - compuestos del complemento en `datos/compuestos_rapidos_zona_ampliada/` (785 MB), unidos con `--compuestos-extra`;
     - serie en `resultados/edomex_serie_2010_2025_zona_ampliada/`.
   - **Pendientes:**
     - En la zona ampliada, la «copa» NDVI ≥ 0.51 de oct-dic incluye el 84 % del matorral VSa/ y el 52 % del pastizal inducido, que no son árboles. Hace falta un umbral o una temporada propia para esa zona.
     - Defecto sin corregir: si `--salida` es la misma carpeta que `--compuestos` y no se usa `--bloques`, el resultado sale en cero sin avisar.
   - **Batería:** 180 pasan y 2 se omiten.
8. **16-dic-2026, tarde. C-32 y C-33 hechos.** Commits locales, sin subir:
   - **C-32 copa separada** (`1a2c002`): en la zona INEGI ampliada, la copa se parte en «bosque con copa» (claves B, S, M, VSA/; igual a la serie de la zona arbolada) y «otra vegetación verde» (matorral y pastizal, no son árboles), tomadas de los `vegetacion_*.csv` sin volver a correr. 2025: 459,947 + 368,991 ha. Atiende el primer pendiente del punto 7 con la opción rápida; el umbral o la temporada propia para matorral y pastizal sigue sin hacerse.
   - **C-33 uso del suelo con MapBiomas** (`311fc01` datos, `5a3dee8` página):
     - `calculadora/src/transiciones_mapbiomas.py`: matrices 8×8 de usos agrupados para los 120 pares 2010–2025 a 30 m (área por píxel en el elipsoide; cuadra con la plataforma a < 0.01 %), salidas en `resultados/validacion_mapbiomas/uso_suelo/` (0.9 MB);
     - página, pestaña «Incendios y uso», plegable «Antes y después del uso del suelo · MapBiomas»: base = uso del año «Desde», deslizador por capas, cursor y clic; reutiliza las capas PNG de C-30 (malla de 90 m: ubica, no cuenta); por municipio solo pares consecutivos y 2010→2025.
   - **Batería:** 202 pasan y 2 se omiten.
   - **Pendiente que sigue:** el defecto de `--salida` = `--compuestos` sin `--bloques`.
9. **16-dic-2026, 11:40. C-35 en curso en la rama `calculadora-incendios-2019-2022`** (sale de `mejoras-interfaz-procesos` en `4a0c34d`; plazo de Joshua: 17:00):
   - **Corrida:** `serie --anios 2017 2018 2019 2020 2021 2022 2023 --pares clave --fuentes rapidas --bloques --no-clasificar-destino --hilos-incendios 8 --incendios calculadora/datos/edomex/incendios_conafor_edomex.gpkg --compuestos calculadora/datos/compuestos_rapidos --recorte-compuesto zona` (resto como la serie rápida) a `calculadora/resultados/edomex_serie_2017_2023_incendios/` (`correr.log`, `tiempo.txt`; se reanuda con el mismo comando). En Windows hace falta `PYTHONIOENCODING=utf-8` (la flecha «→» del registro tumbaba la corrida con cp1252). Empieza en 2017 porque ahí se reinicia la cadena de la serie rápida: el bosque debe salir igual al de `edomex_serie_2010_2025_rapida` (comprobarlo). Incendios por periodo: 0, 227, 1,090, 1,509, 1,002 y 933 (no hay capa de 2017–2018).
   - **Página:** parte 1, destino de la pérdida de bosque según MapBiomas en los pares sin destino propio; parte 2, que la carpeta nueva gane sobre la rápida en sus pares para mostrar la pérdida por incendio.
   - **Si no alcanza:** dejar la corrida y su LEEME commiteados aunque la página no la use todavía.
   - **12:40, más tareas pedidas por Joshua en la misma rama (todo con plazo 15:45):**
     - C-36: el encabezado dice la superficie forestal de 1,073,834 ha (INEGI ampliada ≈ PROBOSQUE) y el bosque con copa medido; en la tarjeta, la cifra principal pasa a ser la INEGI ampliada.
     - C-37: selector «Uso a seguir» en el antes/después del uso del suelo (pérdidas y ganancias de cada uso, no solo del bosque).
     - C-38: pares que cruzan un cambio de fuente (71 de 120) con balance y puntos desde `bosque_por_anio.tif`, en `resultados/edomex_serie_2010_2025_rapida_entre_fuentes/`, con la insignia «Fuentes distintas».
     - Coordinación: varias tareas editan la plantilla a la vez; «regenerar + batería + commit» se hace con el candado `scratchpad/pagina.lock` (mkdir/rmdir). Al final, regenerar una vez más la página y correr la batería sobre el último commit.
   - **Cierre (16-dic-2026, ~14:50) — C-35, C-36, C-37 y C-38 terminados en `calculadora-incendios-2019-2022` (sin subir):**
     - `C-38` (página): commiteado en `91fa3fc` (235 pasan, 4 se omiten; ajustada `test_hu_7_2_balance_entre_dos_anios.py`).
     - `C-35` (corrida + página final): corrida `edomex_serie_2017_2023_incendios/` concluida (4,761 incendios, 84/84 bloques, RAM pico 2.6 GB, cuadre exacto 0.00 ha contra `edomex_serie_2010_2025_rapida` en los 125 municipios y 7 años; `LEEME.md` y `.gitignore` agregados). Página regenerada con las cinco carpetas (`docs/calculadora/`, 561 archivos, 738 kB de carga inicial; `docs/mapa_edomex.html`, 51.1 MB; 121 comparaciones).
     - Batería final: **237 pasan, 2 se omiten, 0 fallan** (incluyendo las pruebas en vivo de `test_c35_incendios_rapida.py` que antes se omitían; `test_hu_7_4_el_archivo_unico_trae_los_mismos_datos_embebidos` dio timeout único bajo carga y pasó solo en 3.2 s).
   - **C-39 (16-dic-2026, ~15:25) — Marcador «Incluir arbustos y otra vegetación» en `calculadora-incendios-2019-2022` (sin subir):**
     - Control `#incluir-otra-veg` en el encabezado fijo (desactivado por omisión, sincronizado con `?ampliada=1`): permite alternar entre bosque con copa (459,947 ha en 2025 en serie rápida; 466,058 ha oficial) y zona INEGI Serie VII ampliada con arbustos, vegetación secundaria y pastizal (828,938 ha en 2025) sobre `D.zona_ampliada` / `zona_ampliada.json` ya publicados, actualizando encabezado, cifras clave, aviso, tarjeta de superficie, evolución, balance, detalle municipal y tabla de municipios.
     - Página refrescada (`docs/calculadora/index.html`, `docs/calculadora/datos/cuadriculas_ampliada/` con 61 PNG —16 anuales y 45 pares comparables, 22.93 MB, solo sitio— y `docs/mapa_edomex.html`, 51.09 MB). Al activar el marcador, el mapa también cambia en vivo en Cobertura y cambio, Antes y después por capas, Un año y coropleta de Cambio neto. Pruebas nuevas en `calculadora/pruebas/test_c39_marcador_zona_ampliada.py`.
     - Verificación: 242 pasan, 2 omitidas en batería completa de cifras + 21/21 en `test_c39` y `test_hu_7_1` (y 40/41 con `test_c36`, `test_c32`, `test_c31` y `test_c29`) tras conectar las 61 cuadrículas ampliadas. Subido a `origin/calculadora-incendios-2019-2022` en `bb668fd`.
   - **C-40 (16-dic-2026, ~16:28) — Polígono oficial INEGI ampliado, filtros por municipio y limpieza de textos:**
     - Capa `cuadriculas/zona_oficial_ampliada.png` (162 kB, 5 grupos) + `zona_oficial_ampliada.json` (1,073,833.94 ha), vista «Polígono oficial (INEGI)» y superposición opcional «Polígono oficial (1.07 M ha)».
     - Selección/filtrado de capas de «Tipo de bosque», «Uso de suelo (Serie VII)» y «Polígono oficial (INEGI)» dentro de cada municipio (disponibles en «Comparar años» y «Un año», con máscara de enfoque, clase bajo el cursor y casillas/botones «Solo» sincronizados entre leyenda y detalle).
     - Limpieza de expresiones regulares y notas de desarrollo en «Fuentes y método» («Qué no cubre esta herramienta»). Verificado en Chromium (44/44 en `test_c40`, `test_c39`, `test_mejoras_revision`, `test_hu_7_1`, `test_c31`, `test_c36`).
