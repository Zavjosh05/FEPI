# Revisión de datos de la Calculadora forestal (observaciones 27–33, revisión del 14-dic-2026)

Revisión de las cifras publicadas por la Calculadora. Los cambios que se aplicaron a partir de ella están en
la bitácora (C-22). Los scripts y tablas intermedias de la revisión no se versionan.

| Script | Qué hace |
|---|---|
| `a1.py` | Áreas del límite estatal, de los municipios y de la USV Serie VII en EPSG:32614, 6372 y 6933 |
| `c1.py` / `c2.py` | Cruce a 10 m de `bosque_por_anio.tif` × clave Serie VII × municipio (`cruce10m.npy`) y desglose del área sin bosque |
| `b2.py` / `b3.py` / `b4.py` | Cruce a 10 m del bosque NDVI con Impact Observatory 2023 y 2024, y con Hansen (treecover2000 y lossyear) por clave |
| `b1.py`, `d1.py`, `h1.py`, `h2.py` | Análisis de `historico.json` y de las cuadrículas `historico_YYYY.png` (totales, transiciones y parpadeo) |
| `b5.py` | Comparación de la página con los CSV de `resultados/` y de la suma municipal con el total estatal |

Tablas: `no_bosque_estado.csv`, `por_clave_estado.csv`, `no_bosque_municipios_2025.csv` (125 municipios,
ha y %) y `ndvi_vs_io.json`.

---

## A. Superficie estatal

| Medida | ha | Diferencia con INEGI |
|---|---|---|
| **INEGI / Data México (oficial)** | 2,235,180 (22,351.8 km²) | — |
| Límite local `estado_mexico.gpkg`, **geodésica** (pyproj Geod, WGS84) | 2,235,175.2 | −5 |
| Ídem, EPSG:6933 (área igual) | 2,235,175 | −5 |
| Ídem, **EPSG:32614 (UTM 14N, CRS de trabajo)** | 2,233,786.5 | **−1,394 (−0.062 %)** |
| Ídem, EPSG:6372 (Lambert **conforme**, no conserva áreas) | 2,222,685 | −12,495 (−0.56 %): no usar para áreas |
| Suma de los 125 municipios (UTM) | 2,233,759 | −1,421 |
| Píxeles de 10 m dentro de los municipios (= total del cálculo NDVI) | 2,233,759.33 | −1,421 |
| `uso_suelo_serie_vii.json`: suma de las 5 clases (página, vista «Uso de suelo») | 2,233,755.5 | −1,425 |
| `historico.json`: celdas de 90 m (TopoJSON rasterizado) | 2,233,762 | −1,418 |
| `historico.json`: «superficie comparable» (cambia por par) | 2,232,080 – 2,232,746 | −2,434 a −3,100 |

- **El límite está bien.** El área geodésica coincide con la oficial (22,351.75 km²). Los municipios
  cuadran con el estado: hay 31 ha del estado sin municipio y 3 ha de municipio fuera del estado.
- **Origen de la diferencia:** todas las hectáreas de la página se miden en UTM 14N. El factor de
  escala k0 = 0.9996 encoge las áreas entre 0.026 % y 0.080 % según el municipio (Luvianos 0.99974,
  Nezahualcóyotl 0.99920). El estado queda 1,390 a 1,425 ha abajo. No es un error del cálculo,
  pero la cifra no coincide con la oficial.
- La «superficie comparable» del histórico cambia según el par de años: excluye de 719 a 1,311 ha de
  nubes o sin dato por año y depende de los dos años elegidos. Por eso el mismo año muestra
  valores distintos (p. ej., árboles 2017: 620,674 ha en 2017→2018 y 620,614 en 2017→2023).
- **Las clases suman el total en todos los años y capas:**
  - NDVI: bosque + zona sin copa + 8 grupos no forestales = 2,233,759.33 en 2023, 2024 y 2025.
  - Histórico: las 8 clases + sin dato = 2,233,762 en cada año.
  - Serie VII: la suma por municipio es igual al total (diferencia de 0.2 ha por redondeo).
  - Zona forestal: 512,577.3 ha en vector (Serie VII) y 512,575.73 ha en ráster (NDVI); la diferencia
    de 1.6 ha viene de la rasterización.

## B. Masa forestal

**Coherencia interna (correcta):**
- La página (`anios/*.json`, `comparaciones/*.json`, `indice.json`) es idéntica a
  `serie_2023_2025.csv` y a `balance_*.csv`.
- La suma de los 125 municipios es igual al total estatal en todos los campos y periodos.
- Al contar el bit de bosque de `bosque_por_anio.tif` se obtienen exactamente 473,148.48,
  467,954.73 y 466,057.62 ha. Todo el bosque cae dentro de la zona forestal (512,575.73 ha).
- Balance cerrado: −5,193.75 − 1,897.11 = −7,090.86 (directo 2023→2025).

**Tres fuentes, tres definiciones (2023):**

| Fuente | Zona forestal INEGI | Todo el estado |
|---|---|---|
| NDVI nov-dic ≥ 0.51 (página) | **473,148 (92.3 % de la zona)** | 473,148 (no cuenta fuera de la zona, por diseño) |
| IO/Microsoft/Esri «Árboles» 2023 (10 m, completo) | 352,158 (68.7 %) | 509,228 |
| Hansen treecover2000 ≥ 30 % sin pérdida 2001–2023 | 362,130 (70.6 %) | 619,599 |

- **NDVI contra IO dentro de la zona:** 346,741 ha son bosque en ambos. **117,483 ha** que el NDVI cuenta
  como bosque, IO las clasifica como «Pastizal y matorral». En 82,432 ha de bosque NDVI, Hansen marca
  copa menor de 10 %.
- Esas 117,483 ha se concentran en tres grupos:
  - Selva baja: VSA/SBC 26,451 y SBC 11,786 ha.
  - Encino: VSA/BQ 18,850, BQ 16,511 y BQP 9,460 ha.
  - BPQ: 14,483 ha.
- En noviembre y diciembre, al terminar las lluvias, el matorral y el pastizal siguen verdes y rebasan
  NDVI 0.51. **El NDVI mide «verdor dentro de la zona INEGI», no copa arbórea.** Así se explica que el
  bosque NDVI casi llene la zona (92 %).
- **Fuera de la zona hay árboles que el NDVI no puede contar:** IO ve 157 mil ha y Hansen 257 mil.
  Están en VSa/ (72 mil ha según IO), agrícola (63 mil) y pecuario (20 mil).

**Tendencias:**

| Periodo | NDVI | IO, árboles en la zona | Hansen, pérdida en la zona |
|---|---|---|---|
| 2023→2024 | −5,194 ha (pérdidas brutas 10,147) | −5,914 | 1,890 ha |
| 2024→2025 | −1,897 ha | (no hay 2025) | 1,342 ha |
| 2017→2024 | — | −52,167 (−13 %, −7.5 mil/año) | 5,889 ha |

- La pérdida de IO es 9 veces la de Hansen: es ruido de clasificación (véase D).
- **La pérdida NDVI está dominada por la selva baja caducifolia:**
  - SBC (zona de 42,569 ha) pasa de 40,394 a 37,403 y a 35,103 ha (−7.4 % y −6.1 % al año).
  - Representa el **58 %** del neto 2023→24 (−2,992 de −5,194) y el **121 %** del de 2024→25
    (−2,299 de −1,897). Sin SBC, 2024→25 da +402 ha.
  - Sus «otras pérdidas» son de 3,154 y 2,654 ha. Hansen marca en SBC + VSA/SBC solo 19 ha (2024)
    y 5 ha (2025).
  - Es casi seguro un efecto de fenología: la caída de hojas en noviembre y diciembre varía con la
    lluvia de cada año. Afecta a Luvianos (−13.7 %), Otzoloapan (−18.9 %), Santo Tomás (−27.7 %)
    y Tlatlaya.
- **Vegetación semiárida (MC/MDR):** pasa de 1,139 a 3,297 y a 2,363 ha (+190 % y −28 %). Depende
  de la lluvia. Acolman pasa de 2.7 a 144 ha y su tendencia en `tendencias.json` es de +1,244.6 %/año.
- Coníferas, encino, mesófilo y otro dan un núcleo de 431,616 → 427,255 → 428,591 ha (−0.7 % y +0.3 %).

## C. Superficie que no es bosque (estado − bosque)

**Método (reproducible en `c1.py`/`c2.py`):** se rasteriza la Serie VII (clave) y los municipios en la
malla de 10 m de `bosque_por_anio.tif`. Con `np.bincount` se cuenta municipio × clave × bits de bosque,
por franjas de 1,024 filas (20 s). Cada clave se agrupa con las reglas del prototipo:
- Zona forestal: `^(B|S|M|VSA/)`, separada por bit en «con copa» y «sin copa».
- Agrícola `^(T|R|HA$)`, pecuario `^(PI|PC)$` y urbano `AH`.
- El «Otro uso» actual se separa en VSa/ y VSh/, H2O, PH/VW/VT/VHH/VPI y DV/ADV.

Para llevarlo a la página basta guardar los conteos por municipio y grupo (y por año en la zona) en
un JSON.

| Grupo (estado) | 2023 ha | % | 2025 ha | % |
|---|---|---|---|---|
| Zona forestal con copa (bosque NDVI) | 473,148 | 21.18 | 466,058 | 20.86 |
| Zona forestal sin copa (NDVI < 0.51) | 39,427 | 1.77 | 46,518 | 2.08 |
| Agrícola (TA, RA, RAS, RS, TAP, HA…) | 973,271 | 43.57 | 973,271 | 43.57 |
| Pecuario (pastizal inducido/cultivado) | 286,732 | 12.84 | 286,732 | 12.84 |
| **Vegetación secundaria arbustiva/herbácea (VSa/, VSh/) fuera de la zona** | **258,629** | **11.58** | 258,629 | 11.58 |
| Urbano (AH) | 153,499 | 6.87 | 153,499 | 6.87 |
| Cuerpos de agua (H2O) | 20,864 | 0.93 | 20,864 | 0.93 |
| Pastizal halófilo, pradera de alta montaña, tular, palmar, veg. halófila | 16,806 | 0.75 | 16,806 | 0.75 |
| Sin vegetación aparente / desprovisto (DV, ADV) | 11,379 | 0.51 | 11,379 | 0.51 |
| Sin clave Serie VII | 3 | 0.00 | 3 | 0.00 |
| **Total** | **2,233,759** | 100 | 2,233,759 | 100 |

- **No bosque 2025: 1,767,702 ha (79.1 %).**
- **VSa/ (258,629 ha) por tipo:** VSa/BQ 102,500; VSa/SBC 73,906; VSa/BPQ 22,716; VSa/BQP 20,117;
  VSa/BP 15,699; VSa/BJ 12,930; VSa/BA 4,989; VSa/MC 3,031; VSh/ 2,428.
  - IO ve árboles en 72 mil ha de esta superficie (28 %).
  - Hoy la página la esconde dentro de «Otro uso» (307,681 ha).
  - Es la «superficie remanente que no corresponde a bosque» más relevante: bosque degradado o en
    recuperación, que podría entrar a la zona si se quisiera contar.
- **Zona sin copa por clave (2025):**
  - MC 11,550 ha: solo 16 % de esa zona tiene NDVI ≥ 0.51.
  - SBC 4,400 (68 %), BQ 4,528, BP 4,198, BPQ 3,712, BC (bosque cultivado) 3,350 (72 %).
  - VSA/BQ 3,245 y VSA/SBC 3,066.
- Por municipio: `no_bosque_municipios_2025.csv`, con ha y % de cada grupo. Las filas suman el total
  municipal con diferencia menor de 1e-10. El mayor peso de VSa/ está en Zumpahuacán (62.5 %),
  Malinalco (43.2 %), Zacazonapan (43.0 %), Santo Tomás (38.9 %) y Sultepec (38.6 %).
- **Fuera de la zona, el uso no cambia entre años en el método NDVI:** es la Serie VII de 2021.
  Solo la zona forestal se mueve entre «con copa» y «sin copa». Los cambios de uso anuales solo
  vienen del histórico de IO y del destino estimado de las otras pérdidas.

## D. Uso del suelo entre años (histórico IO, `historico.json` / `historico.py`)

Totales estatales por año (ha; muestra de 90 m, verificada contra el ráster completo de 10 m de
2023: árboles en la zona 352,177 contra 352,158):

| Clase | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|
| Árboles | 620,674 | 559,687 | 528,311 | 534,565 | 514,963 | 516,437 | 509,228 | 495,671 |
| Pastizal y matorral | 643,696 | 678,717 | 701,441 | 699,541 | 712,271 | 717,628 | 724,366 | 740,500 |
| Cultivos | 529,903 | 552,770 | 550,951 | 533,101 | 536,798 | 499,528 | 497,763 | 486,902 |
| Zona construida | 408,955 | 414,149 | 426,687 | 443,242 | 445,708 | 474,730 | 482,818 | 491,037 |
| Agua | 22,107 | 21,702 | 19,740 | 16,908 | 17,578 | 18,349 | 13,111 | 13,336 |
| Nubes / sin dato | 719 | 755 | 831 | 947 | 754 | 1,119 | 1,311 | 777 |

Inconsistencias, su origen y la corrección propuesta:

1. **2017 es un año atípico.**
   - 2017→2018 cambia de clase el 8.33 % del estado (186 mil ha). Los demás pares, 6.2–6.9 %.
   - Árboles → pastizal: 68,902 ha (otros años 21–43 mil). Árboles: −61 mil ha (−9.8 %); en la
     zona forestal, −23.7 mil.
   - 48 mil ha son árbol solo en 2017 y nunca después.
   - **Origen:** calidad del producto de 2017. Hubo menos escenas: Sentinel-2B operó desde mediados
     de 2017. Hansen no registra pérdida comparable: 712 ha en la zona en 2018.
   - **Corrección:** en `historico.py` (`ANIOS`), empezar en 2018, o marcar 2017 como «baja confianza»
     en `historico.json` y en la tabla.
2. **El ruido de clasificación es del orden de la tendencia.**
   - Cada año cambia de clase el 6–7 % del estado (137–153 mil ha), contra pérdidas reales de
     0.6–2.8 mil ha (Hansen).
   - «Parpadeo» (clase A → otra → A en tres años seguidos): árboles 78 mil, cultivos 81 mil,
     construido 40 mil y pastizal 128 mil ha.
   - Construido → otra clase: 8.5–19 mil ha al año, aunque lo construido casi nunca vuelve atrás.
   - **Origen:** ambigüedad de las clases a 10 m. Árboles y pastizal/matorral se confunden en encino,
     SBC y VSa/; construido y cultivos, en asentamientos rurales dispersos. Esri lo advierte.
   - **Corrección:** en `historico.py` (`comparar`/`generar`), publicar los totales por año y una
     tendencia (regresión de los 7–8 años) además de los pares. Marcar en la tabla los cambios netos
     menores que el ruido medido (p. ej., menos del 2 % de la clase).
3. **«Zona construida» sobreestimada y creciente.**
   - Construido de IO: 409 → 491 mil ha (+20 %, +11.7 mil ha/año). INEGI AH: 153.5 mil.
   - Dentro de la tierra agrícola de INEGI, IO marca 226 mil (2017) → 289 mil ha (2024).
   - **Origen:** definición de IO (incluye asentamientos rurales, caminos y mosaicos). No es la
     «mancha urbana».
   - **Corrección:** solo aclarar en la página. No restar ni comparar con AH.
4. **Agua: 18.3 → 13.1 mil ha en 2022→2023 (−29 %).** Coincide con la sequía de 2023–2024 (presas del
   Cutzamala). Es probablemente físico, pero también coincide con el cambio de lote del producto (ver 5).
   Solo aclaración.
5. **Lotes distintos de IO en la misma serie.**
   - Fechas en S3: 2017–2022 publicados el 13-jul-2023 (bloques de 256 px), 2023 el 16-feb-2024 y
     2024 el 23-jun-2025 (bloques de 512 px). Un blog de Esri menciona una «versión 003» con mejor
     consistencia temporal; no se pudo confirmar qué versión trae cada archivo del bucket.
   - No se ve un salto atribuible solo al lote: 2022→23 cambia el 6.66 %, como los demás pares.
   - **Corrección:** `historico.py`, guardar `Last-Modified` y el ETag de cada tesela en
     `historico.json` y mostrarlos en la nota de la fuente. Revisar si existe 2025 (hoy da 404 para
     14Q_2025).
6. **El mismo año tiene cifras distintas según el par** (máscara común por par: hasta 650 ha de
   diferencia en el total comparable). **Corrección:** en `historico.py`, `generar()`, calcular una sola
   máscara válida en los 8 años (`np.logical_and.reduce` de `np.isin(mapas[a], CLASES)`) y pasarla a
   `comparar()`. Con eso cada año tiene un único valor y la superficie comparable es fija (≈2.23 M ha).
7. **Mezcla de fuentes en una misma tabla.**
   - La fila «Árboles en zona forestal» de IO (352 mil en 2023) aparece junto al bosque NDVI (473 mil).
   - «Árboles en todo el territorio» (509 mil) parece otra «masa forestal».
   - **Corrección:** en la plantilla, aclarar las definiciones y la diferencia esperada (tabla de B).
8. **Uso del suelo del método NDVI.**
   - El destino de las otras pérdidas sale de un clasificador con exactitud de 54.9 % y kappa de 0.39;
     el pecuario es la clase peor clasificada (43 %).
   - La preliminar de sep-oct 2025 da 458,667 ha para 2025, contra 466,058 de nov-dic.
   - **Corrección:** aclaraciones; ya hay textos parciales.

## Cambios propuestos

**Código y datos:**
1. `calculadora/src/mapa_interactivo.py`, resumen de la Serie VII (~l. 129 `CLASES_USO_SUELO`,
   ~l. 536 `clases_uso`, ~l. 555 `cruce.geometry.area`):
   - Separar «Otro uso» en VSa/VSh, agua, otra vegetación y sin vegetación.
   - Separar «Zona forestal» en «con copa (año)» y «sin copa», con el cruce de `bosque_por_anio.tif`
     (método de C).
   - Calcular las áreas de los polígonos en un CRS de área igual (EPSG:6933) o geodésicas.
2. Superficie estatal y municipal oficial (geodésica) en `indice.json`. Opcional: un factor UTM →
   geodésico por municipio (0.9992–0.9997) para corregir las ha de píxel al publicarlas.
3. `calculadora/src/historico.py`:
   - Máscara común de los 8 años (D6).
   - 2017 fuera o marcado (D1).
   - Totales por año y tendencia (D2).
   - Fecha y ETag de cada tesela (D5).
4. `calculadora/src/prototipo_masa_forestal.py` (decisión de Joshua):
   - Tratar SBC y MC/MDR aparte: umbral o ventana propios (sep-oct), o fuera de la tendencia estatal.
   - Publicar el «núcleo» sin ellos (431,616 → 428,591 ha).
5. `tendencias.json` / plantilla: no mostrar el %/año cuando la base es menor de 50 ha (Acolman
   +1,244 %/año).

**Solo aclaraciones en la página:**
- La masa forestal NDVI es verdor ≥ 0.51 dentro de la zona INEGI. Incluye arbustos y pastizal verdes
  en noviembre y diciembre; IO y Hansen dan unos 120 mil ha menos en la zona y cuentan árboles fuera
  de ella.
- Las hectáreas están en UTM 14N: el estado suma 2,233,759 ha contra 2,235,180 oficiales (−0.06 %).
- La pérdida de SBC es estacional y probablemente no es deforestación.
- Lo «construido» de IO no es la mancha urbana de INEGI.
- Los cambios del histórico menores que el ruido anual (6–7 % del estado) no son cambios reales.
- 2017 es de menor calidad.
