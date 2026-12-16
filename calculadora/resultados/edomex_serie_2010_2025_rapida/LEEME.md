# Serie rápida del Estado de México (2010–2025, 16 años)

Corrida estatal de 16 años (`2010` a `2025`). La primera versión se generó el 15 de diciembre de 2026
(C-23). Esta carpeta guarda la corrida del mismo día con la cadena **reiniciada en cada cambio de
fuente** (C-26), hecha con los compuestos guardados, sin leer nada de internet (15 min; la primera tardó
447 s con la máquina libre). El 16 de diciembre de 2026 (C-29) se volvió a correr igual, pero con todos los
pares comparables (`--pares comparables`, 49 comparaciones): 13 min 36 s y 1.5 GB de RAM pico. Las 22
comparaciones que ya estaban, la serie, la tendencia y los rásters salieron IDÉNTICOS
(`src/comparar_resultados.py` contra la carpeta anterior). Comando, desde la raíz del repositorio:

```bash
python calculadora/src/prototipo_masa_forestal.py serie \
  --anios 2010 2011 2012 2013 2014 2015 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 \
  --pares comparables --reiniciar-cadena-en 2013 2017 \
  --aoi calculadora/datos/edomex/estado_mexico.gpkg \
  --umbral-ndvi 0.51 \
  --zona-forestal calculadora/datos/edomex/usv_serie7_edomex.gpkg \
  --unidades calculadora/datos/edomex/municipios_edomex.gpkg --campo-unidad NOM_MUN \
  --fuentes rapidas --bloques --no-clasificar-destino \
  --compuestos calculadora/datos/compuestos_rapidos --recorte-compuesto zona \
  --salida calculadora/resultados/edomex_serie_2010_2025_rapida
```

## Fuentes armonizadas

- **2010–2016 (Landsat Collection 2 L2, 30 m remuestreado a 10 m):** mediana nov–dic armonizada a la escala NDVI de Sentinel-2 (`ETM+: 1.040 / 0.510`, `OLI: 1.000 / 0.540`, `TM: 1.134 / 0.468`). De 2010 a 2012 las escenas son de Landsat 7 ETM+ con *SLC-off* (en 2010, 16 de 17; la otra es de Landsat 5). Los metadatos marcan solo 2012 como de menor calidad. Desde 2013 se suman las escenas de Landsat 8 OLI: 15 de 31 en 2013 y 16 de 32 en 2016.
- **2017–2025 (Sentinel-2 Q4, 20 m → 10 m):** mosaico trimestral Q4 sin nubes de Copernicus, de octubre a diciembre, armonizado (`ndvi = 0.51 + 1.11 * (ndvi_mosaico - 0.565)`).
- **Pares calculados (`--pares comparables`, 49 comparaciones, C-29):** todo par de años del mismo tramo de fuente (2010–2012: 3; 2013–2016: 6; 2017–2025: 36; 45 en total), más los pares clave que cruzan un cambio de fuente (`2012_2013`, `2016_2017`, `2010_2016`, `2010_2025`), que van marcados como no comparables. Los demás pares entre tramos (por ejemplo 2011 → 2014) no se calculan: la página los rotula «Cambio de fuente: no comparable». Con `--pares todos` serían 120 comparaciones y ~310 MB de rásters, casi todas sin sentido. Hasta el 15 de diciembre la carpeta tenía solo los 22 pares de `--pares clave`.
- **Alcance:** esta corrida no clasifica el destino de las pérdidas ni calcula el dNBR de los incendios (`--no-clasificar-destino`, sin `--incendios`). La página dice «sin dato», no cero, en esas cifras. Para 2023–2025, la serie oficial a 10 m de `calculadora/resultados/edomex_serie_2023_2025/` trae incendios y destino. En la página gana en sus pares y años (C-26).

## Reinicio de la cadena (C-26)

Al encadenar, un píxel solo cambia de clase si cruza el umbral y además su NDVI se mueve 0.10 o más.
Con un sensor distinto, esa regla retiene el nivel del anterior. En la primera corrida, la cadena
arrancó en 432,065 ha con Landsat 7 en 2010. Por eso 2023 daba 450,500 ha encadenado y 469,379 ha sin
encadenar. Además, 2012 → 2013 sumaba +15,121 ha, un salto que venía del cambio de sensor.

Los años de reinicio salen de los sensores de cada compuesto (`fuentes_anios` y las escenas de
`datos/compuestos_rapidos/ndvi_AAAA.json`):

- **2013:** entra Landsat 8 OLI, que se suma a Landsat 7.
- **2017:** empieza el mosaico Q4 de Sentinel-2, otra fuente, con otra ventana y otra resolución.

En 2012 no se reinicia, porque la fuente es la misma: 2010–2012 son casi solo escenas de Landsat 7
SLC-off. En los años de reinicio el bosque es solo el umbral. Desde ahí la cadena sigue como siempre.

| Año | Sensor | Bosque antes (ha) | Bosque ahora (ha) | Cambio neto ahora (ha) | Sin encadenar (ha) |
| --- | --- | ---: | ---: | ---: | ---: |
| 2010 | Landsat 7 (30 m) | 432,065.2 | 432,065.2 | — | 432,065.2 |
| 2011 | Landsat 7 (30 m) | 445,697.1 | 445,697.1 | +13,631.9 | 460,248.4 |
| 2012 | Landsat 7 SLC-off (30 m) | 440,764.5 | 440,764.5 | −4,932.6 | 451,825.5 |
| **2013** | Landsat 7 + 8 (30 m) · **reinicio** | 455,885.2 | 476,465.9 | cambio de fuente | 476,465.9 |
| 2014 | Landsat 7 + 8 (30 m) | 456,015.4 | 476,000.4 | −465.4 | 474,539.6 |
| 2015 | Landsat 7 + 8 (30 m) | 454,445.5 | 473,540.1 | −2,460.3 | 472,633.6 |
| 2016 | Landsat 7 + 8 (30 m) | 451,124.2 | 469,058.1 | −4,482.0 | 468,651.6 |
| **2017** | Sentinel-2 Q4 (20 m) · **reinicio** | 446,710.7 | 457,386.1 | cambio de fuente | 457,386.1 |
| 2018 | Sentinel-2 Q4 (20 m) | 454,593.2 | 465,010.8 | +7,624.7 | 470,325.8 |
| 2019 | Sentinel-2 Q4 (20 m) | 454,643.5 | 464,997.5 | −13.3 | 473,569.6 |
| 2020 | Sentinel-2 Q4 (20 m) | 449,690.1 | 460,032.1 | −4,965.4 | 462,415.2 |
| 2021 | Sentinel-2 Q4 (20 m) | 452,448.3 | 462,667.3 | +2,635.2 | 468,025.6 |
| 2022 | Sentinel-2 Q4 (20 m) | 446,413.0 | 456,477.5 | −6,189.8 | 461,269.9 |
| 2023 | Sentinel-2 Q4 (20 m) | 450,500.1 | 460,171.4 | +3,693.9 | 469,379.4 |
| 2024 | Sentinel-2 Q4 (20 m) | 450,555.9 | 460,128.0 | −43.4 | 467,629.3 |
| 2025 | Sentinel-2 Q4 (20 m) | 450,499.7 | 459,947.3 | −180.7 | 467,530.3 |

Zona forestal: 512,576 ha. Las cifras de 2010–2012 no cambian, porque el reinicio solo afecta desde 2013.

- **Comparaciones que cruzan un reinicio** (`2012_2013`, `2016_2017`, `2010_2016`, `2010_2025`): su
  `corrida_*.json` trae `"comparable": false` y `"cambio_fuente"`. La página las rotula «Cambio de
  fuente: no comparable» y no da su cambio neto. En la serie, esos años no tienen «cambio desde el
  año anterior». `anio_perdida.tif` no cuenta el cambio de fuente como pérdida.
- **Tendencia 2010–2025:** se calcula con una sola pendiente y un nivel propio para cada tramo
  (2010–2012, 2013–2016 y 2017–2025), así que el salto entre tramos no cuenta como tendencia. Da
  **−317.2 ha/año (−0.073 %/año)**, con R² de 0.03 dentro de los tramos: no hay una tendencia clara.
  Antes daba +487.1 ha/año, inflada por los saltos de sensor. Por tipo de bosque: selva baja
  caducifolia −211.1, encino −82.0, otro −32.5, semiáridas −29.4, coníferas +37.8 y mesófilo +0.2
  ha/año.

## Límites

- **El nivel solo es comparable dentro de un tramo.** 2013 (476,466 ha) y 2017 (457,386 ha) son el
  umbral de fuentes distintas. La diferencia entre tramos es de método, no de bosque.
- **Dentro de cada tramo sigue el arrastre del primer año.** Si el año de reinicio sale bajo, el
  tramo entero queda bajo. Por ejemplo, 2017 (457,386 ha) mide unas 13,000 ha menos que 2018 sin
  encadenar (470,326), y por eso 2023 da 460,171 ha encadenado contra 469,379 sin encadenar.
- **El salto 2010 → 2011 (+13,632 ha) sigue.** Es el mismo sensor (Landsat 7), así que no se reinicia.
  El compuesto de 2010 tiene unas 850 mil celdas menos con dato que el de 2011, y eso puede explicar
  parte del salto. Por verificar.
- **No sustituye a la serie oficial.** En 2023 la serie oficial a 10 m da 473,148 ha y esta,
  460,171 ha. La página usa la oficial en 2023 → 2024, 2024 → 2025, 2023 → 2025 y en esos años del
  modo «Un año». La evolución usa esta serie en toda la línea y muestra los puntos oficiales aparte:
  unir los dos métodos en 2022 → 2023 inventaría un cambio de unas +16,700 ha.
- Sin incendios ni destino: la pérdida por incendio de estos pares es «sin dato».
