# Serie rápida del Estado de México en la zona «superficie forestal INEGI ampliada» (2010–2025)

Corrida del 16 de diciembre de 2026 (C-31). Es la misma serie rápida de
`calculadora/resultados/edomex_serie_2010_2025_rapida/` (mismas fuentes, misma malla, umbral 0.51, cadena
reiniciada en 2013 y 2017 y los 49 pares comparables), pero con una zona forestal más grande. Tardó 15 min 35 s
con 1.5 GB de RAM pico y no leyó nada de internet. Comando, desde `calculadora/`:

```bash
python src/prototipo_masa_forestal.py serie \
  --anios 2010 2011 2012 2013 2014 2015 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 \
  --pares comparables --reiniciar-cadena-en 2013 2017 \
  --aoi datos/edomex/estado_mexico.gpkg --umbral-ndvi 0.51 \
  --zona-forestal datos/edomex/usv_serie7_edomex.gpkg \
  --clases-forestales '^(B|S|M|VSA/|VSa/|VSh/|(PH|VW|VT|VHH|PI|PC)$)' \
  --unidades datos/edomex/municipios_edomex.gpkg --campo-unidad NOM_MUN \
  --fuentes rapidas --bloques --no-clasificar-destino \
  --compuestos datos/compuestos_rapidos --compuestos-extra datos/compuestos_rapidos_zona_ampliada \
  --recorte-compuesto zona \
  --salida resultados/edomex_serie_2010_2025_zona_ampliada
```

## Por qué

El profesor pidió que la superficie forestal del estado sea del orden de la de PROBOSQUE, 1,065,367 ha (2021).
La zona de siempre, la arbolada (`^(B|S|M|VSA/)`: bosques, selva baja, matorrales y vegetación secundaria
arbórea), mide 512,576 ha. La primera opción fue MapBiomas (C-30). Joshua pidió, como segunda opción, la zona de
INEGI ampliada.

## Qué claves suma

La expresión distingue mayúsculas: `VSA/` es la vegetación secundaria arbórea (ya estaba), `VSa/` la arbustiva y
`VSh/` la herbácea (nuevas).

| Grupo | Claves | Zona (ha, malla de 10 m) | Pasa el umbral en 2025 (ha) | % |
| --- | --- | ---: | ---: | ---: |
| Zona arbolada (la de siempre) | B*, S*, M*, VSA/* | 512,575.7 | 459,947.3 | 89.7 |
| Vegetación secundaria arbustiva | VSa/* | 256,200.4 | 215,789.3 | 84.2 |
| Vegetación secundaria herbácea | VSh/* | 2,428.9 | 2,080.0 | 85.6 |
| Pastizal halófilo, pradera de alta montaña, tular, vegetación halófila hidrófila | PH, VW, VT, VHH | 15,896.6 | 2,375.0 | 14.9 |
| Pastizal inducido y cultivado (hipótesis) | PI, PC | 286,732.3 | 148,746.2 | 51.9 |
| **Total** | | **1,073,833.9** | **828,937.8** | **77.2** |

Quedan fuera la agricultura (T*, R*, HA), los asentamientos (AH), el agua (H2O), lo desprovisto de vegetación (DV,
ADV) y el palmar inducido (VPI). La zona mide 1,073,834 ha, un 0.8 % más que la cifra de PROBOSQUE. **Es una
hipótesis sin confirmar**: PROBOSQUE no publica qué claves suma. Contar el pastizal inducido como terreno
preferentemente forestal es lo que acerca la zona a su cifra. Sin PI ni PC, la zona mediría ~787 mil ha.

## Compuestos: solo lo que faltaba

Los compuestos de `datos/compuestos_rapidos/` (690 MB) guardan solo los píxeles de la zona arbolada. Para no
duplicarlos, `datos/compuestos_rapidos_zona_ampliada/` (785 MB, ignorada por git) guarda solo las claves nuevas
(`^(VSa/|VSh/|(PH|VW|VT|VHH|PI|PC)$)`). Se generó con `compuesto ... --clases-forestales` y esa expresión
(cadena en `resultados/verificacion/c31_zona_ampliada/cadena.sh`, ~1 h con Landsat; una pausa de la red detuvo
la de Landsat en 2016 y se relanzó). La corrida junta los dos con `--compuestos-extra`. Los dos deben tener los
mismos parámetros, la misma malla y las mismas escenas, o la corrida se detiene. El NDVI de cada píxel solo
depende de las escenas, así que el resultado es el mismo que con un solo compuesto de toda la zona.

## Comprobación: dentro de la zona arbolada da lo mismo

- **Por municipio y por año:** se sumaron las claves de la zona arbolada de `vegetacion_<a-1>_<a>.csv` y se
  compararon con `serie_2010_2025.csv` de la serie rápida. 2,000 filas (125 municipios × 16 años): **0
  diferencias** en la copa y en la zona (script `resultados/verificacion/c31_zona_ampliada/comparar_zona_vieja.py`).
- **Píxel por píxel:** en los 49,224,122 píxeles con bosque algún año en la serie actual, `bosque_por_anio.tif`
  es idéntico en la ampliada.
- **`--compuestos-extra` no cambia nada:** la zona arbolada 2017–2025 corrida con el complemento da las 36
  comparaciones IDÉNTICAS a la serie rápida (`src/comparar_resultados.py`: balance, ráster de cambio, vegetación
  y tipo).
- El encadenado no cambia nada en los bordes: la regla del 0.10 se aplica píxel por píxel, sin vecinos, y la
  malla y el umbral son los mismos.

## Resultados del estado (ha)

| Año | Fuente | Copa en la zona ampliada | En la zona arbolada | En lo agregado | Cambio neto |
| --- | --- | ---: | ---: | ---: | ---: |
| 2010 | Landsat 7 | 680,457.6 | 432,065.2 | 248,392.4 | — |
| 2011 | Landsat 7 | 729,870.3 | 445,697.1 | 284,173.2 | +49,412.7 |
| 2012 | Landsat 7 SLC-off | 731,801.0 | 440,764.5 | 291,036.5 | +1,930.7 |
| **2013** | Landsat 7 + 8 · reinicio | 861,456.6 | 476,465.9 | 384,990.8 | cambio de fuente |
| 2014 | Landsat 7 + 8 | 857,667.6 | 476,000.4 | 381,667.2 | −3,789.0 |
| 2015 | Landsat 7 + 8 | 851,054.8 | 473,540.1 | 377,514.7 | −6,612.8 |
| 2016 | Landsat 7 + 8 | 819,788.5 | 469,058.1 | 350,730.4 | −31,266.3 |
| **2017** | Sentinel-2 Q4 · reinicio | 797,398.9 | 457,386.1 | 340,012.8 | cambio de fuente |
| 2018 | Sentinel-2 Q4 | 841,431.9 | 465,010.8 | 376,421.1 | +44,033.0 |
| 2019 | Sentinel-2 Q4 | 841,739.2 | 464,997.5 | 376,741.7 | +307.3 |
| 2020 | Sentinel-2 Q4 | 815,444.7 | 460,032.1 | 355,412.6 | −26,294.6 |
| 2021 | Sentinel-2 Q4 | 831,438.2 | 462,667.3 | 368,770.9 | +15,993.5 |
| 2022 | Sentinel-2 Q4 | 809,154.9 | 456,477.5 | 352,677.4 | −22,283.2 |
| 2023 | Sentinel-2 Q4 | 828,235.3 | 460,171.4 | 368,063.9 | +19,080.4 |
| 2024 | Sentinel-2 Q4 | 830,779.8 | 460,128.1 | 370,651.7 | +2,544.5 |
| 2025 | Sentinel-2 Q4 | 828,937.8 | 459,947.3 | 368,990.5 | −1,842.0 |

Tendencia con un nivel por tramo: +693.1 ha/año (+0.102 %/año), contra −317.2 ha/año en la zona arbolada.

## Límites

- **Lo que pasa el umbral fuera de la zona arbolada no es solo arbolado.** El compuesto es de octubre a
  diciembre, al final de las lluvias. El 84 % del matorral secundario arbustivo y el 52 % del pastizal inducido
  pasan el NDVI de 0.51. Por eso lo agregado oscila mucho de un año a otro (−31,266 ha en 2016, +44,033 en 2018,
  ±20 mil en 2020–2023): sigue a la lluvia, no al bosque. Para hablar de bosque, usa la zona arbolada.
- **Los niveles solo se comparan dentro de un tramo** (2010–2012, 2013–2016, 2017–2025), igual que en la serie
  rápida. Los pares que cruzan un reinicio llevan `"comparable": false`.
- **Tipo de bosque:** las claves nuevas no tienen tipo de bosque y caen en «Otro» en `tipo_bosque_*.csv` y en la
  tendencia por tipo.
- **Sin incendios ni destino** (`--no-clasificar-destino`, sin `--incendios`).
- **La página solo trae cifras** de esta carpeta: la zona y la copa por año del Estado y de cada municipio y la
  pérdida, la ganancia y el neto de los 49 pares (`zona_ampliada.json`, 270 kB, se pide al elegir un municipio).
  No trae sus rásters. Las comparaciones, el modo «Un año» y la serie oficial a 10 m de 2023–2025 siguen en la
  zona arbolada.
- Los rásters (`*.tif`, 266 MB) no se versionan. Se rehacen con el comando de arriba en ~16 min, sin red, si
  están los dos juegos de compuestos.
