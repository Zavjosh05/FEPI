# Registro de cambios

Los cambios importantes del proyecto se anotan aquí. El formato sigue
[Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones siguen
[Versionado Semántico](https://semver.org/lang/es/). Mientras sea prototipo, se queda en 0.x.

## Sin publicar

### Muestra de interfaz

- **C-44**. Con el polígono activo, el resumen, la evolución, los balances, los detalles del mapa,
  las tablas y los CSV usan la base de 1,073,834 ha en 2021 y la variación en hectáreas de la serie
  elegida. La evolución presenta una barra por año y distingue la base y los cambios de sensor.
- **C-43**. El interruptor del polígono elige la copa de la serie rápida, con el balance de cobertura
  estatal o municipal y su capa de cambio. Con la otra vegetación activa se utiliza el total de la zona.

- **C-42**. Dos interruptores contiguos. El polígono añade superficie de referencia y porcentaje cubierto al resumen y al CSV.
- **C-41**. Resumen municipal con mapa, polígono oficial, vegetación ampliada y CSV de la consulta.
  La muestra se genera en `muestra/` sin cambiar las páginas publicadas ni el método de cálculo.

### Corregido

- **`--salida` en la carpeta de los compuestos daba ceros sin avisar** (C-34): los índices guardados
  (`ndvi_<año>.tif`, lo de siempre sin `--bloques`) tienen el mismo nombre que el compuesto y lo pisaban mientras
  se leía. Ahora la corrida se rechaza antes de escribir nada si `--salida` es la carpeta de `--compuestos` o de
  `--compuestos-extra` y se guardan índices; con `--bloques` sin índices se permite y da idéntico.
- **Unión de la serie oficial y la rápida, reinicio de la cadena y fuente en el encabezado** (C-26, revisión
  del 15-dic-2026):
  - **La página había perdido las cifras oficiales de 2023–2025.** Con la serie rápida en todos los pares,
    2023 → 2024 daba 450,500 → 450,556 ha, 0 de incendio y destino «sin dato». `mapa_interactivo.py` ahora
    acepta dos carpetas de serie. En un mismo par gana el método oficial (Sentinel-2 10 m: 473,148 → 467,955 ha,
    con incendios y destino) y, entre iguales, la serie sobre la corrida directa (`gana`). En «Un año», 2023–2025
    salen de la oficial (`anios/AAAA.json` → `oficial`, `bosque_oficial_AAAA.png`). Una comparación sale siempre
    de una sola carpeta. La pérdida por incendio de la rápida es «sin dato», no 0.
  - **Regla de la evolución:** la serie rápida en toda la línea y los puntos oficiales aparte (rombos y columna
    «Oficial»). Unir la oficial donde existe inventaría +16,700 ha en 2022 → 2023 que son solo de método.
  - **Reinicio de la cadena** (`serie --reiniciar-cadena-en 2013 2017`): en esos años el bosque es solo el
    umbral, porque el encadenado desde Landsat 7 en 2010 dejaba el nivel bajo (2023: 450,500 ha contra
    469,379 sin encadenar). Las comparaciones que cruzan un reinicio llevan `"comparable": false` y la página
    dice «Cambio de fuente: no comparable». `anio_perdida.tif` no cuenta el cambio de fuente como pérdida. La
    tendencia usa una pendiente con un nivel propio por tramo (`tendencia(..., tramos)`): −317.2 ha/año, contra
    +487.1, que inflaban los saltos de sensor. `--pares clave` suma 2010_2012 y 2013_2016. La serie rápida se
    rehízo con los compuestos guardados: 2013 pasa de 455,885 a 476,466 ha, 2017 de 446,711 a 457,386 y 2023
    de 450,500 a 460,171 (tabla en su `LEEME.md`).
  - **Encabezado:** dice la fuente según los años: Landsat nov-dic (30 m), el mosaico Q4 de Sentinel-2 oct-dic
    (20 m) o Sentinel-2 nov-dic a 10 m (serie oficial).
  - **Dos cifras de superficie forestal**, juntas y cada una con su explicación, en «Cómo leer las cifras», en
    «Dónde» (Alcances) y junto a la superficie oficial del estado en el uso de suelo: la de PROBOSQUE (1,065,367 ha,
    47.1 % del territorio, 2021; fuente secundaria: revista Quivera, UAEMex) y la zona con cobertura arbórea que mide
    la calculadora (INEGI Serie VII: bosques, selvas, matorrales y vegetación secundaria arbórea). La de PROBOSQUE
    incluye la vegetación secundaria arbustiva y herbácea (258,629 ha), pastizales y terrenos perturbados o
    preferentemente forestales. Índice: `superficie_forestal`.
  - «Cómo leer las cifras» toma también la exactitud del destino de la serie oficial.
  - Pruebas: `pruebas/test_reinicio_cadena.py` (sin red) y `test_c26_dos_cifras_de_superficie_forestal`.

### Agregado

- **Polígono oficial INEGI Serie VII ampliado, filtros por municipio y limpieza de textos** (C-40).
  - Nueva capa `cuadriculas/zona_oficial_ampliada.png` (162 kB, 5 grupos) y resumen `zona_oficial_ampliada.json`
    (1,073,834 ha en el estado y su desglose municipal) con vista dedicada **«Polígono oficial (INEGI)»** y control
    de superposición **«Polígono oficial (1.07 M ha)»** sobre el mapa activo (disponibles en «Comparar años» y «Un
    año», tanto en el sitio como en el archivo único).
  - **Selección de capas dentro de cada municipio:** las vistas **«Tipo de bosque»**, **«Uso de suelo (Serie VII)»** y
    **«Polígono oficial (INEGI)»** ahora están disponibles en ambos modos, muestran una máscara de enfoque sobre el
    municipio elegido, informan la clase exacta bajo el cursor y permiten activar, desactivar o aislar («Solo»,
    «Todas», «Ninguna») cada tipo o uso tanto desde la leyenda como directamente desde el panel de detalle municipal.
  - **Textos para usuario final:** se quitaron las expresiones regulares visibles (`^(B|S|M|VSA/)`, etc.) y las notas
    internas de desarrollo en «Fuentes y método», y se renombró el cierre a **«Qué no cubre esta herramienta»**.
  - Prueba: `pruebas/test_c40_poligono_oficial_y_filtros_usv.py`.
- **Marcador «Incluir arbustos y otra vegetación» en la página** (C-39). Control interactivo en el encabezado fijo
  (`#incluir-otra-veg`, desactivado por omisión para conservar la vista de bosque con copa y la carga perezosa de
  `zona_ampliada.json`). Al activarlo (o abrir con `?ampliada=1`), suma la «otra vegetación verde» (matorral
  secundario `VSa/`, herbáceas `VSh/`, `PH/VW/VT/VHH` y pastizales `PI/PC` de la zona INEGI Serie VII ampliada,
  1,073,834 ha) a las cifras principales: actualiza el encabezado fijo (en 2025: 828,938 ha = 459,947 ha copa +
  368,991 ha arbustos y otra veg.), las tarjetas de cifras clave de «Comparar años» y «Un año» (con aviso explícito
  y conservando la pérdida por incendio medida solo en la zona arbolada), la tarjeta «Superficie forestal», el panel
  y tabla de evolución ampliada (con columna «Total ampliada»), el balance de zona ampliada, el detalle del municipio
  y la tabla de municipios; en el sitio publicado (`docs/calculadora/`) también cambia el mapa en vivo con 61
  cuadrículas PNG bajo demanda (`cuadriculas_ampliada/`, 16 anuales + 45 pares comparables, solo sitio para no inflar
  el archivo único) en Cobertura y cambio, Antes y después por capas, Un año y coropleta de Cambio neto por municipio.
  Prueba: `pruebas/test_c39_marcador_zona_ampliada.py`.
- **Pares entre fuentes en la página** (C-38). `mapa_interactivo.py` acepta la carpeta de `src/pares_entre_fuentes.py`
  (reconocida por `pares.json`): sus 71 pares solo llenan los que no tiene ninguna otra carpeta, con las fuentes de la
  serie rápida, su cuadrícula ya reducida y el cuadre del bosque por año contra la serie. La página muestra el balance,
  el mapa y el detalle de todo par con `comparable: false` con la insignia «Fuentes distintas» y el aviso de que parte
  de la pérdida o ganancia puede ser solo por el cambio de fuente; incendio y destino propio, «sin dato». Prueba:
  `pruebas/test_c38_entre_fuentes_pagina.py`.
- **«Uso a seguir» en el antes y después del uso del suelo** (C-37). Selector en el plegable de MapBiomas: Bosque (por
  omisión, las capas de C-33 sin cambios) o cualquier otro uso U. Con U, una capa por cada uso al que pasó U (pérdidas,
  tonos cálidos, % del área de U en el año inicial), una por cada uso del que llegó (ganancias, tonos fríos, % de lo que
  no era U), los otros cambios y sin cambio, con línea de balance (inicial → final, pierde, gana, neto). Cifras de las
  matrices a 30 m. Prueba: `pruebas/test_c37_uso_a_seguir.py`.
- **Encabezado con la superficie forestal** (C-36). El encabezado fijo muestra «Superficie forestal» (zona INEGI Serie VII
  ampliada, 1,073,834 ha, con ≈ PROBOSQUE en la línea pequeña) y «Bosque con copa medido» del año «Hasta» (o del año en «Un
  año»); con un municipio, las dos cifras son las del municipio. En la tarjeta «Superficie forestal» la cifra principal pasa
  a ser la INEGI ampliada y MapBiomas y PROBOSQUE quedan como contraste. Solo presentación. Prueba:
  `pruebas/test_c36_encabezado.py`.
- **Serie rápida con incendios en la página** (C-35, parte 2). `mapa_interactivo.py` acepta, además de la rápida
  principal y la oficial, series rápidas más cortas que solo aportan sus comparaciones (`unir_comparaciones`). Regla
  de unión (`gana`): la oficial gana; entre rápidas, la que midió los incendios (`incendios_medidos`); entre iguales, la
  serie sobre la corrida directa. `cuadre_complementaria` exige que el bosque base y actual de cada par y unidad sea el
  de ese año en la principal (±0.5 ha) o detiene la página. Un par sin polígonos de CONAFOR en una carpeta que sí midió
  incendios dice por qué. El índice trae `carpeta` por comparación (las pruebas la usan para leer sus CSV). En la
  página, el balance por año separa el incendio en el grupo «Periodo» de esas comparaciones y las barras de año (de la
  principal) lo dicen «sin dato»; ya no se da por hecho que una comparación rápida no separa el incendio. Pruebas:
  `pruebas/test_c35_incendios_rapida.py` (carpetas sintéticas, sin red, más verificación en vivo con
  `resultados/edomex_serie_2017_2023_incendios/`: 4,761 incendios CONAFOR 2017–2023, cuadre exacto de 0.00 ha
  contra la serie rápida principal, y página regenerada con las cinco carpetas).

- **Destino del bosque perdido según MapBiomas** (C-35, parte 1 de 2, pedido de Joshua el 16-dic-2026). En «Incendios y
  uso», la tarjeta «A qué uso pasó el terreno perdido» trae debajo del clasificador propio un bloque rotulado «Segunda
  fuente, aparte de la medición propia» con la fila «bosque» de la matriz de transición a 30 m de C-33 para el par
  elegido: bosque → agrícola, → pastizal, → urbano e infraestructura, → matorral y otra vegetación, → agua y → suelo
  desnudo, nieve y otros (y «sin dato» si lo hubiera), en ha y % del bosque perdido, del estado y, si hay matriz del par
  (pares consecutivos y 2010 → 2025), del municipio elegido. Aclara que es la pérdida de bosque de MapBiomas (su
  definición, ~1.28 millones de ha), no las «otras pérdidas» de la medición propia, y que no se restan entre sí; incluye
  lo quemado. Así los pares de la serie rápida, donde el clasificador propio dice «sin dato», tienen destino; en
  2023 → 2024, 2023 → 2025 y 2024 → 2025 siguen las cifras del clasificador propio y MapBiomas va debajo. Colores de las
  capas de C-33 (`--ut-1` a `--ut-4`; matorral, agua y suelo desnudo forman ahí «Bosque → otros usos»). Fuera de
  2010–2025 (el preliminar 2026) dice «sin dato». Carga perezosa: `uso_mapbiomas.json` (51 kB) se pide al abrir la
  pestaña y `uso_mapbiomas_municipios.json` solo con un municipio elegido en un par que lo tenga; el archivo único da el
  estado. Pruebas: `pruebas/test_c35_destino_mapbiomas.py`; ajustada la de carga inicial de `test_c33_pagina.py`. La
  parte 2 (pérdida por incendio de 2019–2022 con la serie rápida) va aparte.

- **Antes y después del uso del suelo con MapBiomas** (C-33, pedido de Joshua el 16-dic-2026), como el del bosque de C-29.
  - **Datos:** `src/transiciones_mapbiomas.py` lleva la leyenda de la colección 1.1 a 8 usos (bosque; matorral y otra
    vegetación; pastizal; agrícola; urbano e infraestructura; agua; suelo desnudo, nieve y otros; sin dato; mapeo en su
    `LEEME.md`) y calcula a resolución nativa, con el área de cada píxel de 30 m en el elipsoide WGS84, la matriz de
    transición de los 120 pares 2010–2025 del estado y la de cada municipio en los pares consecutivos y 2010 → 2025
    (`resultados/validacion_mapbiomas/uso_suelo/`, 0.9 MB, ~50 s). Cuadre: áreas por año y uso contra la plataforma, menos
    de 0.01 % (con la esfera autálica salían +0.30 %); contra `transiciones.csv` de la malla de 90 m, 3.2 % como máximo en
    las transiciones de más de 2,000 ha. 2024 → 2025: el bosque pierde 21,034 ha (9,865 a pastizal, 9,386 a agrícola) y
    gana 44,060.
  - **Página:** en «Incendios y uso», el plegable «Antes y después del uso del suelo · MapBiomas» con su propio mapa: base =
    uso del año «Desde», deslizador que agrega por capas bosque → agrícola, bosque → pastizal, bosque → urbano, bosque →
    otros usos, ganancia hacia bosque, otros cambios de uso y sin cambio, con las hectáreas y el % del uso inicial de cada
    capa siempre a la vista; cursor con el uso del punto en los dos años y el municipio; clic con el total de la capa en el
    estado y, si hay matriz del par, en el municipio; tabla 8 × 8; fuente (CC BY 4.0) y cautela por el ruido anual
    (1.2–1.6 %; 2024 → 2025 es un pico). Funciona con los 120 pares; fuera de 2010–2025 (p. ej. el preliminar 2026) lo dice.
    No hay imágenes nuevas: usa las capas anuales del C-30 (`uso_de_valor`); las hectáreas salen de las matrices. Solo en
    el sitio: el archivo único da las cantidades y la tabla del estado con un aviso. `uso_mapbiomas.json` (51 kB) y
    `uso_mapbiomas_municipios.json` (482 kB) se piden al abrir la sección.
  - Pruebas: `pruebas/test_c33_uso_suelo.py` (agrupación, matrices, cuadre, ráster sintético) y `pruebas/test_c33_pagina.py`.

- **Copa de la zona ampliada separada en dos partes** (C-32, opción rápida decidida por Joshua el 16-dic-2026, sin
  volver a correr nada). La «copa» de C-31 (828,938 ha en 2025) incluía el 84 % del matorral secundario y el 52 % del
  pastizal inducido, que no son árboles. Con los `vegetacion_<b>_<a>.csv` ya calculados, la página separa:
  - **Bosque con copa** = claves de la zona arbolada `^(B|S|M|VSA/)`: 432,065 ha (2010), 457,386 (2017) y 459,947 (2025).
  - **Otra vegetación verde (matorral secundario y pastizal; no son árboles)** = el complemento: 248,392, 340,013 y
    368,991 ha. La superficie de la zona (1,073,834 ha: 512,576 arbolada + 561,258 el resto) no cambia.
  - **Cuadre:** el bosque con copa coincide con la serie de la zona arbolada en cada año y municipio (0.02 ha) y en
    los 49 pares (base, actual, pérdida, ganancia y neto); las dos partes suman la copa de la zona ampliada.
  - **Página:** la tarjeta da dos renglones; la evolución, barras apiladas (abajo el bosque con copa con el color del
    tramo de fuente y arriba, atenuada y con borde punteado, la otra vegetación) con leyenda y tabla de las dos partes;
    el balance, el bloque de cada parte y el total. `zona_ampliada.json` trae la separación (y `indice.json`, la del Estado).
  - Pruebas: `pruebas/test_c32_copa_separada.py` (las de C-31 se ajustaron a los dos renglones).

- **Superficie forestal INEGI ampliada** (C-31, pedido de Joshua el 16-dic-2026 como segunda opción tras MapBiomas).
  El profesor pidió una superficie forestal del orden de la de PROBOSQUE (1,065,367 ha); la zona arbolada de siempre
  (`^(B|S|M|VSA/)`) mide 512,576 ha.
  - **Zona:** `CLASES_FORESTALES_AMPLIADA = ^(B|S|M|VSA/|VSa/|VSh/|(PH|VW|VT|VHH|PI|PC)$)`: toda la vegetación forestal
    de la Serie VII más el pastizal inducido y el cultivado, 1,073,834 ha (+0.8 %). Que PROBOSQUE cuente el pastizal
    inducido como terreno preferentemente forestal es una hipótesis sin confirmar.
  - **`--compuestos-extra`** (`serie` y `correr`) y `Compuesto.agregar_complemento`: un compuesto con los mismos
    parámetros, malla y escenas completa los píxeles que el principal no guarda. Así solo se generó lo que faltaba
    (`datos/compuestos_rapidos_zona_ampliada/`, 785 MB, ignorada por git) y no se tocaron los 690 MB de siempre.
  - **Serie** `resultados/edomex_serie_2010_2025_zona_ampliada/` (15 min 35 s, sin red): 680,458 ha en 2010, 797,399 en
    2017 y 828,938 en 2025. Dentro de la zona arbolada da IDÉNTICO a la serie rápida (0 diferencias en 2,000 filas
    municipio × año; `bosque_por_anio.tif` igual en los 49.2 millones de píxeles con bosque) y la zona arbolada con el
    complemento da las 36 comparaciones 2017–2025 IDÉNTICAS. Fuera de ella pasa el umbral el 84 % del matorral
    secundario y el 52 % del pastizal inducido: el compuesto es de octubre a diciembre, al final de las lluvias.
  - **Página:** cifra «INEGI ampliada (zona)» en la tarjeta «Superficie forestal» con lo que pasa el umbral del año y la
    explicación de las tres cifras; panel en Evolución; bloque «Zona INEGI ampliada» del balance del par (los 49 pares,
    solo cifras); claves, hipótesis y cautela en «Fuentes y método». La medición propia y la serie oficial a 10 m se
    rotulan «zona arbolada». Las comparaciones no cambian.
  - Pruebas: `pruebas/test_c31_zona_ampliada.py`.

- **Superficie forestal según MapBiomas en la página** (C-30, aprobado por Joshua el 16-dic-2026). El profesor
  pidió que la superficie forestal del estado fuera del orden de la de PROBOSQUE (~1 millón de ha); la medición
  propia (bosque con copa dentro de la zona forestal de INEGI, ~460 mil ha) mide otra cosa. Se toma primero el
  bosque de MapBiomas (clases 1 = 88 + 89 + 3 + 5, sin la plantación 9) con las cifras oficiales de la API:
  - **Tarjeta «Superficie forestal» del Resumen** (`#superficie-contraste`): bosque de MapBiomas del año («Un año»
    o el «Hasta» del par), del Estado o del municipio, con su % y su desglose por tipo (templado, tropical seco,
    tropical húmedo y manglar): 1,281,495 ha en 2025, el 57 % del estado. Siempre junto a la cifra de PROBOSQUE
    (1,065,367 ha, 2021) y a la medición propia, rotulada «Bosque con copa (Sentinel-2/Landsat, umbral NDVI)»,
    con una línea de por qué difieren, la fuente, la colección, la licencia y la cita.
  - **Evolución:** panel aparte con el bosque de MapBiomas 2010–2025 en barras apiladas por tipo, desde cero y
    con un solo eje y la referencia de PROBOSQUE; Estado o municipio, con dato al pasar el cursor y tabla.
  - **Balance «Según MapBiomas»** del par elegido, en un bloque aparte: en el Estado y en los pares de C-28
    (consecutivos y 2010 → 2025), pérdida y ganancia brutas de las transiciones del ráster y el neto; si no, la
    diferencia de superficie de la API. También en los pares que cruzan un cambio de fuente propio.
  - **Capa «MapBiomas: cobertura AAAA»** en el mapa (los dos modos): bosque por tipo y lo demás agrupado
    (pastizal y matorral, cultivos, zona construida, agua, otras, no observado), leyenda con las ha de cada tipo
    y la clase del punto en el cursor. Cada año se pide solo al verlo.
  - **Fuentes y método:** ruido anual (1.2–1.6 % contra 6.2–8.3 % de Impact Observatory), cuadre ráster–API
    (+0.3 % en el estado; Cuautitlán difiere por límites municipales distintos) y la cautela con 2024 → 2025
    (gana 43,892 ha de bosque, salto del último año de la colección).
  - Datos: `mapa_interactivo.py --mapbiomas` (por defecto `resultados/validacion_mapbiomas`) arma
    `indice.json → mapbiomas` (Estado, transiciones, ruido, cuadre, cita; ~12 kB), `mapbiomas.json` (municipios,
    ~70 kB, al elegir uno o ver la capa) y `mapbiomas/mapbiomas_AAAA.png`. `fuente_mapbiomas.py estadisticas`
    agrega a `bosque_por_municipio.csv` el desglose por tipo y la superficie del municipio, y a
    `bosque_por_anio.csv` la del estado (columnas nuevas al final; las anteriores, IDÉNTICAS).
  - **Peso:** las 16 capas (8.8 MB, ~11.7 MB en base64) van solo en el sitio; el archivo único las omite y lo
    dice en «Fuentes y método» (con ellas pasaría de 27.8 a ~39 MB). Archivo único 27.8 MB; sitio 274 archivos, 30.6 MB, y 574 kB al abrir (antes 539: el resumen estatal de MapBiomas en el índice y el código de la página).
  - Colores de los tres tipos de bosque (`--mb-*`) validados con el validador de paletas, todos los pares, en los
    dos temas; las demás clases son contexto en tonos apagados con su nombre en la leyenda y el cursor.
  - Pruebas: `pruebas/test_c30_mapbiomas_pagina.py` (7), la del archivo único sin las capas (`test_hu_7_1`) y la de `bosque_por_municipio.csv` en
    `test_fuente_mapbiomas.py`. Batería: 175 pasan y 2 se omiten.

- **Página de la Calculadora reorganizada y con gráficas nuevas** (C-29, aprobado por Joshua el 16-dic-2026):
  - **Pestañas** bajo una barra superior fija (título, modo, selector de años y municipio): Resumen, Mapa,
    Evolución, Municipios, Incendios y uso, Especies, y Fuentes y método. Al abrir solo se ve el Resumen: cifras
    clave, la gráfica del balance del periodo y la tarjeta «Superficie forestal» (cifra de PROBOSQUE y zona que mide
    la calculadora; `#superficie-contraste` queda libre para MapBiomas). La cascada, el histograma y los tipos de
    bosque van en un plegable. La pestaña va en la URL (`?pestana=`) y se maneja con flechas, Inicio y Fin. La lista
    de especies y la estimación por especie pasan a su pestaña. Sustituye a la barra fija de saltos de C-25.
  - **Evolución en barras desde cero**, una por año, con el color de su fuente (Landsat 7, Landsat 8, mosaico
    Sentinel-2), la serie oficial a 10 m en otra barra junto a la de su año, una línea punteada «cambio de fuente»,
    leyenda propia y dato de cada barra al pasar el cursor o con el foco. Igual en el detalle de cada municipio. La
    línea con puntos hacía ver como continua una serie que cambia de fuente; con barras desde cero el nivel no se
    exagera.
  - **Todos los pares del mismo tramo de fuente:** `serie --pares comparables` (`pares_comparables()`): 45 pares
    (3 + 6 + 36) más los clave que cruzan un tramo, 49 en total. La serie rápida se volvió a correr sin red (13 min
    36 s); las 22 comparaciones anteriores, la serie y los rásters salieron IDÉNTICOS. Un par entre tramos sin
    comparación (p. ej. 2011 → 2014) dice «Cambio de fuente: no comparable» y da el bosque de cada año. El detalle
    del municipio muestra solo los pares consecutivos, el activo y el preliminar, para no bajar ~50 archivos.
  - **Balance del periodo por año:** pérdida hacia abajo y ganancia hacia arriba de cada año del periodo y, al
    final, el grupo «Periodo» con la pérdida, la ganancia y el cambio neto del par (violeta), que es el del balance
    directo; los netos de los años suman lo mismo. En la serie rápida la pérdida son las otras pérdidas; en la
    oficial, el incendio y las otras van apiladas. Tabla equivalente y dato al pasar el cursor.
  - **Antes y después por capas:** la base es el bosque del año inicial y el deslizador descubre encima las capas de
    cambio del par (pérdida, ganancia y sin cambio), cada una con su botón y sus hectáreas del Estado o del
    municipio siempre a la vista. Al pasar el cursor, la clase del punto, el municipio y el tipo de bosque; con un
    clic, el total de la capa en el Estado y en el municipio del punto. Se lee de la misma cuadrícula de cambio.
  - Colores nuevos (`--ev-*`, `--bp-*`, `--cap-*`) validados con el validador de paletas en los dos temas.
  - Página: 50 comparaciones; archivo único 27.7 MB; sitio 257 archivos, 21.6 MB, y 539 kB al abrir (carga
    perezosa por par: cada comparación pide su JSON y su cuadrícula solo al elegirla).
  - Pruebas: `pruebas/test_c29_pagina.py` (6, navegador) y `test_pares_comparables_todo_par_del_mismo_tramo`.

- **MapBiomas México como fuente de contraste** (C-28, fase 1 de 2, solo datos): `src/fuente_mapbiomas.py`.
  - `estadisticas`: baja de la API pública de la plataforma (sin cuenta, `tenantId=mapbiomas`, 3 s entre
    peticiones) las ha oficiales de la Colección 1.1 por año y clase, 2010–2025, del estado y sus 125 municipios
    (`datos/edomex/mapbiomas/estadisticas/area_por_municipio.csv`, 0.34 MB, ignorado por git) y escribe
    `resultados/validacion_mapbiomas/` (bosque por año junto a las dos series de la Calculadora, vegetación
    natural por clase y en sumas acumuladas, bosque por municipio; 74 KB, con LEEME). Los códigos de nivel 1
    vienen como suma de sus hijos y no se suman dos veces.
  - Bosque MapBiomas en el estado: 1,288,764 ha (2010), 1,248,749 (2023), 1,281,495 (2025), el 57 % del estado
    y casi tres veces la Calculadora (460,171 / 459,947 ha en la serie rápida 2023 / 2025). Toda la vegetación
    natural suma 1,285,866 ha en 2025 (matorral 0, sabana y pastizal natural 9 ha, inundable 4,307, plantación
    55): ninguna combinación de clases baja a los ~1.07 millones de ha de PROBOSQUE.
  - Ráster: exportación de la plataforma autorizada por Joshua (sin cuenta, un solo trabajo 2010–2025, zip de
    67 MB). `descargar` lo recorta al límite estatal (uint8 DEFLATE, 40 MB los 16 años en
    `datos/edomex/mapbiomas/`, ignorado por git) y borra los originales. `agrupar` lleva la leyenda a las clases
    del histórico de Impact Observatory con el bosque natural aparte; `resumen` trabaja en la malla de 90 m de la
    página con la superficie observada en todos los años y escribe ruido anual, transiciones, ha por municipio,
    `cuadre_api.csv` y una capa PNG por año para la página (`capas/`, ~0.55 MB cada una).
  - Cuadre con la API: estado +0.30 % a resolución nativa (fórmula del área del píxel) y −0.09 % de bosque en la
    malla de 90 m; municipios: mediana 0.23 %, percentil 95 1.4 %; las diferencias mayores son de límites
    municipales (Cuautitlán, Santo Tomás, Otzoloapan).
  - Ruido anual: 1.2–1.6 % de las celdas cambian de clase casi todos los años (3.2 % en 2011 → 2012 y 3.6 % en
    2024 → 2025), contra 6.2–8.3 % de Impact Observatory.
  - Ocho pruebas sin red en `pruebas/test_fuente_mapbiomas.py`. `resultados/validacion_mapbiomas/` queda
    habilitada en `.gitignore` (11 MB, de ellos 8.8 MB de capas PNG).

- **Estimación de la pérdida y la ganancia por especie** (C-27, HU-7.5): debajo de «Pérdida y ganancia por
  tipo de bosque», en el balance del municipio y en el del Estado, una tabla plegable «Estimación por especie
  (reparto del inventario)». Pérdida estimada = (incendio + otras pérdidas del tipo) × proporción de la especie
  en el tipo; ganancia estimada = ganancia del tipo × proporción; neto. Ordenada por pérdida, a un decimal, con
  nombre común y descarga CSV.
  - La proporción sale de `especies_infys.reparto_por_tipo()` (clave `reparto` de `especies.json`): árboles vivos
    del INFyS 2015–2020, con el tipo de bosque asignado por género (`GENEROS_POR_TIPO`), porque el INFyS no trae
    la vegetación del conglomerado. Si el municipio no tiene árboles del tipo se usa la proporción estatal y la
    fila se marca con «†» y «(estatal)». Los árboles identificados solo a género salen como «solo género».
    Ejemplo: Amecameca 2023 → 2024, coníferas −279.8 ha → Cupressus lusitanica 57.0 % (−159.5 ha), Pinus
    hartwegii 41.9 % (−117.1 ha) y Pinus leiophylla 1.2 % (−3.2 ha).
  - Aviso arriba de la tabla: el satélite no distingue especies; se supone que todas las especies del tipo se
    pierden y ganan por igual; las de «Otro» (15.2 % de los árboles) no se reparten; es una estimación.
  - En el Estado, `especies.json` se pide solo al desplegar la tabla. Con un par «no comparable» la tabla explica
    por qué no se estima; sin desglose por tipo no aparece.
  - «Cómo leer las cifras» explica la regla de asignación por género. `mapa_interactivo.py` pasa la regla en
    `indice.json` (`inventario.reparto`).
  - Pruebas: `pruebas/test_hu_7_5_reparto_especies.py` (reparto sin red, suma por tipo igual a la pérdida del tipo
    en Amecameca y en el Estado, respaldo estatal, aviso, CSV y par no comparable en Chromium).
- **Serie rápida estatal de 16 años (2010–2025) y soporte `uint16`** (C-23):
  - `src/prototipo_masa_forestal.py` eleva `MAX_ANIOS = 16`, usa `uint16` en `bosque_por_anio.tif` y
    máscaras de bits cuando la serie supera 8 años (conserva `uint8` hasta 8 años), agrega `--pares clave`
    (consecutivos de 1 año + lapso completo + hitos de era) y registra `fuentes_anios` por año.
  - Corrida completa 2010–2025 armonizada (Landsat Collection 2 a 30 m en 2010–2016 con 2012 marcado
    como Landsat 7 SLC-off; mosaicos trimestrales Q4 de Sentinel-2 a 20 m en 2017–2025) en
    `resultados/edomex_serie_2010_2025_rapida/` y publicada en `docs/calculadora/` y `docs/mapa_edomex.html`.
- **Mejoras de interfaz para 16 años y uso institucional (Bloques A, B y C)** (C-25):
  - **Multi-sensor (Bloque A):** línea divisoria `Landsat · 30 m | Sentinel-2` (2016 | 2017) en las gráficas
    de evolución y variación anual, badges de sensor/resolución en controles y comparador, marcador de menor
    calidad en 2012, aviso automático al comparar entre eras, barras de variación anual clicables, tabla de
    evolución con encabezado fijo y leyenda agrupada por tramos de 3 años en «Año de pérdida» con filtros
    `Todos / Landsat / Sentinel-2`.
  - **Claridad analítica (Bloque B):** barra superior fija al hacer scroll con chip del municipio seleccionado
    y saltos rápidos, atajos de periodo dinámicos (*Último año*, *2023–2025*, *Era Sentinel-2*, *Era Landsat*,
    *Serie completa*), selector **«Todos los tipos / Núcleo forestal»** (excluye selva baja y zonas semiáridas),
    gráfica anual responsiva de Impact Observatory con banda de ruido, gráfica responsiva de incendios CONAFOR
    (`Últimos 15 años | Por década | 1970–2025`) y matriz visual de cobertura temporal en *Alcances*.
  - **Usabilidad e impresión (Bloque C):** descarga CSV (UTF-8 con BOM) en evolución, tabla municipal,
    incendios y especies INFyS; sincronización de estado en la URL; hoja `@media print`; botón visible de tema
    claro/oscuro; flechas de orden en CSS; botón limpiar búsqueda (`×`) y coincidencia sin acentos.
- **Compuestos anuales guardados** (C-23): subcomando `compuesto` y opción `--compuestos` de
  `correr`/`serie`; el NDVI de cada año se lee de internet una sola vez y se guarda sin pérdida
  (float32, `src/compuestos.py`), y las corridas dan idéntico que sin caché. Punto de conexión de
  otras fuentes por año (`registrar_fuente`). Ver «Compuestos anuales guardados» en el README.
  - Al escribir un compuesto la lectura no tolera fallas de red (`compuesto_indice(...,
    estricto=True)`): cada bloque se reintenta tres veces y, si sigue fallando, la corrida se
    detiene sin escribirlo y el compuesto se retoma con el mismo comando. Nunca se guarda con
    huecos. Sin `--compuestos` nada cambia (las escenas que fallan se siguen omitiendo).
  - Verificado en el piloto 2023→2024 (15-dic-2026): sin caché, con caché vacío, con caché lleno
    y con compuestos recortados a la zona forestal dan IDÉNTICO en todas las salidas; 9.8 MB por
    año en float32 (5.2 MB con el recorte). Estimado del estado: ~680 MB por año (~155 MB con el
    recorte a la zona forestal).
- **Superficie que no es bosque** (revisión del 14-dic-2026, observaciones 29 y 30):
  - La vista «Uso de suelo (Serie VII)» separa el antiguo «Otro uso» en vegetación secundaria
    (`VSa/` y `VSh/`, fuera de la zona forestal), cuerpos de agua, otra vegetación no forestal y
    sin vegetación aparente.
  - El detalle parte la zona forestal en con copa (bosque NDVI) y sin copa, en hectáreas y
    porcentaje, para el estado y cada municipio y para el año del selector.
  - Se cuenta con píxeles de 10 m (`grupo_uso`, `contar_uso`), así que cuadra con la serie.
- **Superficie del estado** (observación 28): el índice trae `superficie` con la oficial de INEGI
  (2,235,175 ha, límite estatal sobre el elipsoide) y la de la malla UTM (2,233,759 ha,
  −0.06 %). La página explica la diferencia. Nuevas opciones `--limite-estatal` y `--hansen`.
- **Cómo leer las cifras**, en «Alcances» (observación 27):
  - El bosque NDVI frente a Impact Observatory y Hansen GFC (`referencias` del índice).
  - La pérdida de temporada de la selva baja.
  - La «Zona construida» de Impact Observatory, que no es la mancha urbana de INEGI.
  - Las dos cifras de 2025.
  - La exactitud del destino.
- Histórico (observaciones 31 a 33):
  - `ruido`: el porcentaje del territorio que cambia de clase cada año. Con él se marcan con ≈
    los cambios netos que no se distinguen del ruido.
  - `baja_confianza` para 2017, con su aviso en la tabla.
  - Totales anuales `anual` y `superficie_comun`.

### Cambiado

- El histórico usa una sola superficie común: las celdas clasificadas en todos los años. Así un
  año vale lo mismo en todos los pares; antes la superficie comparable variaba hasta 650 ha
  según el par.
- `historico.py` lee por HTTP solo las ventanas de la malla de cada tesela (~15 MB por año en
  lugar de ~190 MB). Las cuadrículas salen idénticas.
- El resumen del panel histórico y la opción «Cobertura anual» toman sus años de los datos. El
  texto de los incendios también («desde 1970», «desde 2012»).
- `tendencias.json` deja el %/año en `null` cuando el primer año tiene menos de 50 ha de bosque
  (Acolman: +1,244 %/año). La página lo dice en lugar de dar el porcentaje.

- **Antes / después** permite comparar la cobertura forestal, el arbolado por zona INEGI,
  el uso del suelo y los incendios municipales. La división se puede arrastrar en el mapa.
  Cada lado se recorta por separado para que las transparencias no mezclen los dos años.
  El mapa y la tabla comparten periodo y selección municipal al pasar de uno a otra.

- Comparación y descarga CSV para el estado y los 125 municipios. Se incorporan las coberturas
  de Impact Observatory, Microsoft y Esri de 2017 a 2024, los conteos anuales estatales de CONAFOR
  de 1970 a 2025 y los municipales desde 2012. La calculadora separa el balance por tipo de bosque
  y clase de suelo de la serie NDVI. Los avisos del mapa distinguen la falta de polígonos
  del conteo de eventos. Ver `--historico` en el README.

- **Capas espaciales INEGI Serie VII (carga diferida)** en `mapa_interactivo.py` (`--zona-forestal`,
  con auto-detección de `usv_serie7_edomex.gpkg`) y `plantilla_mapa.html`:
  - Vista **«Tipo de bosque»** (`cuadriculas/tipo_bosque.png`, 6 tipos diferenciados por color con
    casillas interactivas en la leyenda).
  - Vista **«Uso de suelo (Serie VII)»** (`cuadriculas/uso_suelo_serie_vii.png` y
    `uso_suelo_serie_vii.json`, 5 usos con casillas interactivas y resumen estatal o por municipio).
- **Comparador visual «Antes / después»** en modo «Comparar años» con deslizador interactivo (`0–100 %`)
  y línea divisoria sobre el mapa entre la cobertura del año inicial y el año final.
- **Histograma de variación anual** dentro de «Evolución del bosque» (ganancia hacia arriba; pérdida por
  incendio y otras pérdidas hacia abajo por periodo consecutivo).
- **Aislamiento de incendios desde KPI:** clic sobre la tarjeta «Pérdida por incendio» para aislar en
  el mapa únicamente los píxeles perdidos por fuego (separados de la ganancia neta).
- **Pérdida y ganancia por tipo de bosque** en la tarjeta de balance (estatal y por municipio), con
  aclaración metodológica respecto a las especies del inventario INFyS 2015–2020.
- Opciones `--escenas-incendio-max` y `--solo-incendios-forestales`, lectura directa sin Dask en
  ventanas pequeñas y reintentos en `buscar_items` en `src/prototipo_masa_forestal.py`.
- Pruebas nuevas `pruebas/test_mejoras_revision.py` (7 pruebas de navegador) y compatibilidad dinámica
  de `conftest.py`, `test_hu_7_1`, `test_hu_7_2` y `test_hu_7_4` para series de distinta longitud.

### Cambiado

- **Un solo selector de años** (HU-7.2): «Desde → Hasta» (y «Año» en «Un año») gobierna a la vez las
  cifras, la tabla de municipios, la tabla histórica y el «Antes / después» del mapa; se quitaron los
  selectores «Antes»/«Después» del comparador y «Desde»/«Hasta» de la tabla histórica. La lista es la
  unión de los años de todas las fuentes (hoy 2012–2026; crece sola, el índice trae `historico_anios`).
  Las opciones ya no dicen «· sin datos» (confundían: «2025 · sin datos» significaba «sin par con
  2025»); en su lugar, cada capa, tarjeta o tabla sin el año elegido lo dice («Sin datos para 2019 en
  esta capa») y nunca muestra cero. Un par sin balance NDVI pasa el mapa al comparador y vuelve a la
  vista anterior al elegir un par con balance.
- **Modo «Un año» puro:** se retiraron tarjetas, columnas, avisos y vistas diferenciales (cambio y
  tendencia) del modo de un solo año para mostrar únicamente estado anual, composición por tipo de
  bosque, uso de suelo e inventario forestal.
- Ordenamiento de comparaciones en `mapa_interactivo.py` preparado para series de más años (lapso
  completo cerrado primero, luego periodos consecutivos, lapsos intermedios y preliminares al final).

### Corregido

- La calibración excluye los puntos sin interpretar y comprueba las etiquetas de bosque. El muestreo predeterminado usa el ráster de la serie anual. Las dos presentaciones del mapa incorporan el icono de la pestaña. El detalle y las verificaciones están en la [bitácora de FEPI](../documentacion/5_seguimiento/BITACORA.md#revisión-de-codex-del-1-de-diciembre-de-2026), W-32, W-34 y W-35.

## [0.11.0] - 2026-11-17

Sprint 3 de la Calculadora: especies por municipio (HU-7.5, necesidad CF-DEV-05 de las Tablas v12,
M7.5). Solo cambia la página; los resultados de `resultados/` son los mismos.

### Agregado

- **Especies registradas en el inventario** (HU-7.5): en el detalle de cada municipio, la lista de
  especies del INFyS 2015–2020 de CONAFOR (científico, común, familia, árboles; por número de
  árboles), lo identificado solo a género aparte y rotulado, el encabezado con la fuente, el periodo
  y el aviso de la malla de 5 km, la atribución y la nota de licencia por confirmar. Los municipios
  sin registros dicen «Sin registros en el inventario» y su tipo (conglomerado sin arbolado, 20; sin
  conglomerado, 50; con registros, 55 de 125).
- Vista «Inventario forestal» del mapa (en los dos modos) con leyenda y conteo; fuente añadida a
  «Alcances».
- `src/especies_infys.py`: agrega los CSV de `datos/edomex/infys/` por municipio (empata nombres sin
  acentos si hace falta y falla con mensaje claro). `mapa_interactivo.py` lo incorpora con `--infys`
  y publica `datos/especies.json` (~50 kB, se pide solo al consultarlo; también embebido en el
  archivo único) y `inventario` en el índice. Nunca salen registros por árbol ni coordenadas.
- Pruebas `pruebas/calculadora/test_hu_7_5_especies_por_municipio.py` (18) y capturas
  `entregas/sprint_3/capturas/hu_7_5_*.png`.

## [0.10.0] - 2026-11-17

Sprint 3 de la Calculadora: cambio de uso del suelo (HU-7.4, necesidad CF-DEV-04 de las Tablas v12,
M7.4). Solo cambia la página; los resultados de `resultados/` son los mismos.

### Agregado

- **A qué uso pasó el terreno perdido** (HU-7.4), tarjeta del modo "Comparar años" para el periodo
  y el Estado o municipio elegido: hectáreas y % de las otras pérdidas que pasaron a uso agrícola,
  pecuario, urbano, otro y sin dato (barras con sus cifras y tabla equivalente). Se presenta como
  **estimación** (decisión C-07): clasificación de imágenes Sentinel-2 del año final del periodo,
  entrenada con la Serie VII de INEGI (2021), con su exactitud global y kappa medidas con muestras
  reservadas (54.9 %, kappa 0.39 en 2023→2024; el periodo 2023→2025 muestra la de 2024 y la de
  2025). Aviso de que INEGI no ha publicado uso del suelo oficial posterior a 2021. Tabla de años y
  fuente: un año sin clasificación (el año base de cada periodo) o un periodo sin archivo dice
  «sin dato», nunca cero. La pérdida por incendio va aparte (su causa se conoce).
- Vista «Destino de la pérdida» del mapa: cuadrícula de 90 m (PNG, clase dominante de cada celda,
  armada de `destino_*.tif`), que se carga solo al consultarla. Colores agrícola, pecuario, urbano,
  otro y sin dato para tema claro y oscuro.
- Datos nuevos en `datos/destino/<periodo>.json` (~7 kB cada uno) y
  `datos/cuadriculas/destino_<periodo>.png`; `destino_estado` en el índice; también embebidos en el
  archivo único.
- Pruebas `pruebas/calculadora/test_hu_7_4_cambio_de_uso_del_suelo.py` (16) y capturas en
  `entregas/sprint_3/capturas/`.

### Cambiado

- La vista inicial también pide `destino/<periodo>.json` (la tarjeta está a la vista); se ajustó la
  lista esperada de `test_hu_7_1_carga_diferida`.

## [0.9.0] - 2026-11-14

Sprint 2 de la Calculadora: balance entre dos años con su histograma (HU-7.2, necesidad CF-DEV-02
de las Tablas v12, M7.2) y pérdida por incendios (HU-7.3, CF-DEV-03, M7.3).

### Agregado

- **Balance del periodo** (HU-7.2), tarjeta en el modo "Comparar años" que cambia con el par de
  años y con el municipio elegido (sin elegir, el Estado): una cascada del balance en hectáreas
  (pérdida por incendio y otras pérdidas hacia abajo, ganancia hacia arriba, cambio neto; parte de
  cero = bosque inicial, no de un eje truncado) y un histograma de los municipios según su cambio
  neto en %, en 12 intervalos fijos simétricos alrededor de 0 (el municipio elegido, resaltado, y
  cuántos ganan y cuántos pierden). Solo cuentan los municipios con 500 ha o más de bosque inicial
  (70 en 2023→2024); la página dice cuántos no entran. Texto alternativo y tabla equivalente en cada
  gráfica; aviso en el periodo preliminar. Mismos colores de pérdida por incendio, otras pérdidas y
  ganancia que el resto de la página. Funciona en el sitio y en el archivo único.
- **Pérdida por incendios** (HU-7.3): vista «Incendios» del mapa con un punto por incendio del
  periodo (centroide en la malla, área por hectáreas quemadas en bosque; clave, fecha, municipio,
  ubicación y hectáreas al pasar el cursor, enfocar o tocar), tarjeta «Incendios del periodo» con
  la pérdida por incendio por año y la tabla ordenable (fecha, municipio, reportadas, quemadas en
  bosque, sin copa al cierre; filtrable al municipio elegido). Los datos van en
  `datos/incendios/<periodo>.json` (se piden solo al consultar; embebidos en el archivo único) y
  `mapa_interactivo.py` los arma con `--incendios` (GeoPackage de CONAFOR; el municipio es el de
  más superficie del polígono). Los años sin capa de CONAFOR (2025 en adelante) se señalan en la
  capa, la tabla, las cifras, el balance y el detalle: «CONAFOR aún no publica los incendios de
  2025»; el periodo parcial lleva †, y el que no tiene ningún incendio publicado dice «sin dato»
  en vez de 0.
- Las pruebas de la Calculadora solo guardan capturas con `CAPTURAS=1` (`conftest.captura`).
- `pruebas/calculadora/test_hu_7_3_perdida_por_incendios.py` (15 pruebas) y capturas
  `entregas/sprint_2/capturas/hu_7_3_*.png`.
- `pruebas/calculadora/test_hu_7_2_balance_entre_dos_anios.py` (12 pruebas) y capturas en
  `entregas/sprint_2/capturas/hu_7_2_*.png` (claro, oscuro y móvil).

### Corregido

- Los totales de cada comparación se guardaban con un decimal y la página los volvía a redondear: el
  balance 2023 → 2024 mostraba 473,149 ha de bosque inicial y la evolución anual, 473,148. Ahora se
  guardan con dos decimales, como los de la serie, y una prueba comprueba que la cifra de cada año es
  la misma en el balance y en la evolución.

## [0.8.0] - 2026-11-13

Masa forestal por año (HU-7.1, necesidad CF-DEV-01 de las Tablas de necesidades v12, M7.1): la
página como sitio estático que carga sus datos al consultarlos, y la evolución del Estado a la
vista. Las Tablas v12 renumeraron la Calculadora a CF-DEV-01…05 (01 masa forestal por año, 02
balance entre dos años, 03 incendios, 04 cambio de uso del suelo, 05 especies); las entradas
anteriores de este registro usan la numeración vieja (ver «Identificadores» en el README).

### Agregado

- **`mapa_interactivo.py --sitio CARPETA`**: escribe la página sin datos (`index.html`) y los
  datos en archivos separados en `datos/`: `indice.json`, `municipios.topojson`, `anios/AAAA.json`,
  `tendencias.json`, `comparaciones/<id>.json` y `cuadriculas/*.png` (bosque de cada año, cambio de
  cada comparación y año de pérdida, ya no en base64). Sitio en `docs/calculadora/`, listo para
  GitHub Pages. Al abrir pide solo el índice, los municipios, la comparación inicial y su
  cuadrícula (~0.45 MB contra 2.7 MB del archivo único); lo demás, al consultarlo, con "Cargando…"
  y un mensaje con "Reintentar" si un archivo falla. Un cambio de vista se aplica solo cuando ya
  llegó lo que necesita.
- Municipios y contorno estatal como **TopoJSON** en EPSG:32614 (arcos compartidos, simplificados a
  45 m: ya no quedan huecos entre municipios), dibujados con `d3.geoIdentity` con la malla del
  índice para que coincidan con la cuadrícula. Dependencia nueva: `topojson` (PyPI) para
  escribirlo y `topojson` 3.0.2 de cdnjs para leerlo.
- **Evolución del bosque** del Estado año con año, arriba del mapa y siempre a la vista: gráfica
  con un punto y su cifra por año y la recta de tendencia, y tabla con bosque, % de la zona y cambio
  respecto del año anterior; «ver» abre ese año. El índice trae `evolucion_estatal`.
- **Pruebas** (`pruebas/calculadora/`, pytest + Playwright con Chromium sin interfaz) y
  `requirements-dev.txt`. Capturas en `entregas/sprint_1/capturas/`.

### Cambiado

- El archivo único (`--salida`, `--fragmento`) usa la misma plantilla, el mismo código y los mismos
  archivos de datos que el sitio, embebidos; sus cifras y cuadrículas son idénticas a las de 0.7.0.
  `--salida` y `--sitio` se pueden pedir juntos.
- La gráfica de la serie rotula todos los años (si son 8 o menos). Sin municipio elegido, el detalle
  ya no repite la gráfica del Estado (está en la evolución).

### Corregido

- Los totales estatales de la serie se guardaban con un decimal y la página los volvía a redondear:
  2023 aparecía como 473,149 ha cuando la suma es 473,148.48. Ahora se guardan con dos decimales y
  la página muestra 473,148, igual que los CSV y este registro. Es la única cifra que cambia
  respecto de 0.7.0.

## [0.7.0] - 2026-11-04

Serie anual y tendencia (CF-DEV-08), consulta de un año (CF-DEV-10), capa de pérdida por año
(CF-DEV-12) y documentación de alcances (CF-DEV-14).

### Agregado

- **Subcomando `serie --anios 2023 2024 2025 ...`** (mismas opciones que `correr`).
  - En cada bloque lee una sola vez el compuesto de cada año y encadena el bosque: el primer año es
    NDVI ≥ umbral dentro de la zona; en cada año siguiente un píxel solo cambia si cruza el umbral
    y su NDVI cambió al menos 0.10 respecto del año anterior (`mascaras_serie`).
  - Cada incendio cuenta en su periodo (1-nov a 31-oct) con el dNBR en paralelo de siempre.
  - Arma todas las comparaciones entre los años pedidos, cada una con las salidas de `correr`; la
    de años no consecutivos compara el bosque del primer año con el del último, así que la cifra
    de cada año es la misma en todas.
  - Un clasificador de destino por año, entrenado con el compuesto de ese año.
  - Salidas nuevas: `serie_<a0>_<aN>.csv` (por unidad, año y tipo de bosque, con el destino y el
    bosque sin encadenar), `tendencia_<a0>_<aN>.csv` (ha/año y %/año por mínimos cuadrados, y R²),
    `bosque_por_anio.tif` (bit *t* = bosque en el año *t*), `anio_perdida.tif` (año − 2000 de la
    última pérdida), `serie_<a0>_<aN>.json` e `incendios_dnbr_<a>_<b>.csv` de las comparaciones
    largas.
- **Página:** modo "Un año" (mapa del bosque de ese año por densidad, cifras, tabla por municipio
  y por tipo de bosque, destino de las otras pérdidas), capa "Año de pérdida", vista de tendencia
  por municipio, gráfica de la serie con su recta de tendencia en el detalle y sección "Alcances".
  Los colores nuevos son rampas ordinales de un solo tono validadas en los dos temas.
  `mapa_interactivo.py` acepta carpetas con varias comparaciones y `--validacion`.
- `demo` comprueba también la serie: de 3 y de 4 años, de una sola vez, por bloques, con incendios
  en paralelo e interrumpida y reanudada, contra una referencia escrita aparte; y que con dos años
  `mascaras_serie` es la regla de `correr`. Se probó que detecta cuatro fallas inyectadas.

### Cambiado

- `correr` usa el mismo motor que `serie` (es la serie de dos años). Sus salidas no cambian: en el
  piloto da IDÉNTICO a la corrida 0.6.0 en todos los archivos, y `serie --anios 2023 2024` da
  IDÉNTICO a `correr`. El avance guardado (`progreso_*`) tiene otro formato: una corrida 0.6.0
  interrumpida no se reanuda con 0.7.0.
- `incendios_dnbr.csv` trae la columna `periodo`. `bloques_*.csv` de una serie trae
  `escenas_<año>` en lugar de `escenas_base` y `escenas_actual`.
- `comparar_resultados.py` compara también `serie_*.csv`, `tendencia_*.csv`, `bosque_por_anio.tif`
  y `anio_perdida.tif`, y con `--periodo` filtra los incendios por su columna `periodo`.
- `validar_hansen.py`: por defecto usa la zona `^(B|S|M|VSA/)` y las comparaciones de un año de
  `resultados/edomex_serie_2023_2025`.
- Las comparaciones nov-dic de la página salen de la serie y ya no de corridas directas. Las
  corridas estatales de la zona anterior pasaron a `resultados/anteriores_0.5/`.

### Resultados (corridas estatales del 4-nov-2026, zona `^(B|S|M|VSA/)`)

- **Serie 2023 → 2025** (`resultados/edomex_serie_2023_2025/`, umbral 0.51, 1 h 59 min, 4.8 GB):
  bosque 473,148 → 467,955 → 466,058 ha; −3,545 ha/año (−0.75 %/año). Dentro de la zona anterior,
  2023 → 2024 da IDÉNTICO a la corrida de octubre; 2024 vale 453,450 ha en todas las comparaciones
  (antes 453,450 y 450,768), así que 2024 → 2025 pasa de +1,182 a +826 y 2023 → 2025 de −4,628 a
  −4,986.
- **Selva baja caducifolia:** pierde 7.8 % y 7.1 % al año en nov-dic, casi sin ganancia, y Hansen
  casi no lo ve (Luvianos: precisión 1 % y 0.1 %). Probable caída de hojas; pendiente de decidir.
- **Destino:** el clasificador acierta 54.9 % y 54.6 % (kappa 0.39) contra la Serie VII; pecuario
  es la clase más confundida.
- **Preliminar sep-oct 2025 → 2026** (`resultados/edomex_2025_2026_sepoct/`, umbral auto 0.51):
  458,667 → 454,334 ha (−4,332). Clasificador 52.3 % (kappa 0.35).
- **Hansen** (`resultados/validacion_hansen/`): precisión 6 % y 3 %, exhaustividad 31 % y 12 %
  (antes 7 % y 5 %, 31 % y 12 %). La muestra de 105 puntos sigue en
  `resultados/anteriores_0.5/validacion_hansen/`.

## [0.6.0] - 2026-11-03

Programa las decisiones de diseño del 3 de noviembre (CF-DEV-03, CF-DEV-04 y CF-DEV-07, opción A).

### Cambiado

- La zona forestal por defecto (`--clases-forestales`) pasa de `^(B|VSA/)` a `^(B|S|M|VSA/)`:
  agrega selva baja caducifolia (`SBC`) y matorrales (`MC`, `MDR`). En el Estado de México son
  512,577 ha en lugar de 484,695. Los balances estatales guardados son de la zona anterior y hay
  que volver a correrlos. Para repetir una corrida anterior: `--clases-forestales "^(B|VSA/)"`.
- `src/comparar_resultados.py` compara también los desgloses, el destino y su ráster cuando las
  dos carpetas los tienen; si solo una los tiene (corridas anteriores), los omite sin fallar.

### Agregado

- **Cruce con la Serie VII (CF-DEV-03):** la clave (`CLAVE`) se rasteriza por bloque y
  `vegetacion_<base>_<actual>.csv` da, por unidad y clave, la zona forestal, el bosque inicial, la
  pérdida por incendio, las otras pérdidas, la ganancia y el bosque final. Suma lo mismo que el
  balance.
- **Tipo de bosque (CF-DEV-04):** `tipo_bosque_<base>_<actual>.csv`, por unidad y tipo: coníferas
  (BA, BP, BPQ, BJ, BB, BG y sus VSA/), encino (BQ, BQP y sus VSA/), mesófilo de montaña (BM y
  VSA/BM), selva baja caducifolia (SBC, VSA/SBC), vegetación de zonas semiáridas (MC, MDR) y otro
  (BC, bosque cultivado, y lo que no encaje).
- **Uso al que pasó el terreno (CF-DEV-07, opción A):** cada píxel de "otra pérdida" se clasifica
  como agrícola, pecuario, urbano u otro.
  - Bosque aleatorio (scikit-learn, 200 árboles) con la mediana nov-dic del año actual de B03,
    B04, B08, B8A, B11, B12, NDVI, NBR, NDBI y MNDWI.
  - Etiquetas de las zonas no forestales de la Serie VII: `T*`, `R*` y `HA` agrícola; `PI` y `PC`
    pecuario; `AH` urbano; lo demás, otro. Muestras en una retícula de 250 m, como máximo 1,500
    por clase y región de 100 km.
  - Exactitud con las muestras de 1 de cada 5 celdas de 5 km, reservadas
    (`destino_exactitud_<base>_<actual>.csv`). Mide el acuerdo con la Serie VII, anterior a 2023.
  - Salidas `destino_perdidas_<base>_<actual>.csv` por unidad y `destino_<base>_<actual>.tif`
    (uint8). Se desactiva con `--no-clasificar-destino`; las clases de entrenamiento se cambian
    con `--clases-agricola`, `--clases-pecuario` y `--clases-urbano`.
  - Lee 6 bandas más del año actual, solo en los píxeles que necesita.
- La ganancia por programa (CF-DEV-05) queda pendiente: `ganancia_por_programa` marca el punto de
  conexión para cuando lleguen los polígonos de PROBOSQUE.
- `demo`: comprueba que el desglose por clave y tipo, el clasificador, la tabla de destino y su
  ráster salen idénticos por bloques, de una sola vez, con incendios en paralelo y en corridas
  interrumpidas y reanudadas.
- Página interactiva: desglose por tipo de bosque del periodo elegido, del estado (sin municipio
  elegido) y de cada municipio. Las corridas sin `tipo_bosque_*.csv` lo dicen.
- `requirements.txt`: scikit-learn 1.9.1.

### Verificado

- El piloto con `--clases-forestales "^(B|VSA/)"` da IDÉNTICO a `resultados/piloto_2023_2024`. Con
  la zona nueva también, porque el piloto no tiene claves `S*` ni `M*`. Por bloques y de una sola
  vez, todas las salidas nuevas dan IDÉNTICO.
- En Otzoloapan y Tequixquiac la zona nueva agrega 3,241 ha de zona forestal y 1,698 ha de bosque
  2023. La selva baja pierde 11 % en "otras pérdidas", probablemente por la caída de hojas.
- Exactitud del clasificador de destino: 67 % (kappa 0.40) en el piloto y 48 % (kappa 0.21) en
  Otzoloapan y Tequixquiac. No sube la RAM, pero los bloques tardan ~2.6 veces más.
- Los balances estatales todavía no se vuelven a correr con la zona nueva.

## [0.5.0] - 2026-11-03

### Agregado

- `src/validar_hansen.py`: compara la pérdida de bosque del prototipo con Hansen Global Forest
  Change v1.13 (CF-DEV-09). Lee por ventanas solo la parte del estado de `lossyear` y
  `treecover2000` (~100 MB de internet; recortes de 22 MB en `datos/edomex/hansen/`).
  - Lleva Hansen a la malla de 10 m por vecino más cercano.
  - Calcula, por municipio y para el estado: coincidencias, lo que solo marca cada fuente,
    precisión y exhaustividad (exactas y con 30 m de tolerancia) y la pérdida que Hansen pone un
    año antes o después.
  - Salidas en `resultados/validacion_hansen/`. Tarda ~2 min.
- `src/muestra_puntos.py`: muestra estratificada de puntos (7 estratos de cambio y Hansen) para
  fotointerpretar. Su CSV es compatible con `calibrar --puntos`; la columna `clase` sale vacía.
- README: sección de validación con los resultados.
  - 2023 → 2024: el prototipo marca 8,496 ha, Hansen 1,883 ha y coinciden 580 ha (precisión 7 %,
    exhaustividad 31 %). La pérdida por incendio coincide 40 % y las "otras pérdidas" solo 4 %.
  - 2024 → 2025: precisión 5 % y exhaustividad 12 %.
- README: sección "Decisiones de diseño".
  - La zona forestal se amplía a `^(B|S|M|VSA/)`, de 484,695 a 512,577 ha.
  - El uso al que pasó el terreno (CF-DEV-07) se resolverá con la opción A: clasificar con
    Sentinel-2, entrenando con las clases no forestales del INEGI.
  - La opción B, ESA WorldCover o Dynamic World, queda como nota.
  - Las dos decisiones están documentadas, pero todavía no programadas.

## [0.4.1] - 2026-10-22

### Cambiado

- Página interactiva: los botones de comparación se cambiaron por un selector de años **Desde →
  Hasta**. Las combinaciones sin corrida dicen "sin datos"; si eliges una, el otro año se ajusta
  al más cercano que sí tiene. 2026 aparece como "sep-oct (preliminar)" y solo se compara con 2025.

## [0.4.0] - 2026-10-22

### Agregado

- `src/mapa_cambio.py`: dibuja el mapa PNG de una corrida, con el ráster de cambio y el cambio
  neto por unidad. En zonas grandes, cada celda muestra la pérdida o ganancia si la hay. Los
  colores están validados para daltonismo.
- `resultados/edomex_2023_2024/mapa_cambio_2023_2024.png`: el mapa del estado.
- `matplotlib` en `requirements.txt` (solo para el mapa).
- `src/mapa_interactivo.py` y `src/plantilla_mapa.html`: página HTML interactiva de una o varias
  corridas. Ofrece zoom, capas que se prenden y apagan, cambio neto por municipio, búsqueda,
  detalle por periodo y tabla ordenable, con tema claro y oscuro. Queda en `docs/mapa_edomex.html`.
  - Selector "Comparar" para pasar de una comparación a otra: 2023 → 2024, 2024 → 2025,
    2023 → 2025 y el preliminar de 2026, que va aparte.
- `correr --ventana INICIO FIN` (MM-DD; por defecto 11-01 12-31): días del año de los compuestos.
  El periodo de incendios arranca en el inicio de la ventana.
- El dNBR de los incendios se lee en paralelo (`--hilos-incendios`, 6 por defecto). Las escenas
  de todos los incendios se buscan en una sola consulta al catálogo, y GDAL guarda en RAM (512 MB,
  nada en disco) los pedazos de imagen ya bajados. El resultado es idéntico: el piloto y los 3
  municipios dan igual que antes, y el demo lo comprueba. Con 72 incendios, la corrida bajó de
  9 min 51 s a 7 min 9 s, aun compartiendo la conexión con otra corrida.
- Límites de espera en las conexiones: GDAL corta si no conecta en 30 s o si deja de recibir
  datos por 60 s, y cada consulta al catálogo tiene un límite de 120 s. Antes, una conexión
  colgada podía dejar la corrida esperando para siempre; ahora falla con error y se reanuda con el
  mismo comando.
- `corrida_<base>_<actual>.json` en cada corrida: ventana, umbral, escenas, número de incendios y
  fecha.
- `resultados/edomex_2023_2025/`: balance 2023 → 2025 corrido directo, con umbral fijo 0.51.
- `resultados/edomex_2025_2026_sepoct/`: preliminar de 2026. Compara del 1 de septiembre al 20 de
  octubre de 2025 con lo mismo de 2026, las imágenes más recientes, con umbral automático. Es otra
  temporada, así que sus hectáreas no se comparan con las de los balances de noviembre-diciembre.
- `resultados/edomex_2024_2025/`: balance del estado 2024 → 2025, el más reciente posible. Usa
  imágenes de noviembre-diciembre de 2025 y el umbral fijo 0.51 del periodo anterior, para que
  los dos periodos se puedan comparar. Todavía no hay polígonos de incendios de 2025, así que esas
  pérdidas quedan en "otras pérdidas".

## [0.3.1] - 2026-10-15

### Agregado

- `resultados/edomex_2023_2024/`: balance, incendios, ráster de cambio, tiempos por bloque y
  `LEEME.md` de la primera corrida del estado completo. `.gitignore` ahora versiona esa carpeta,
  sin las bitácoras (`*.log`).

### Cambiado

- README: resultados de las pruebas de `--bloques` con datos reales (Sentinel-2 e IDEFOR).
  - El piloto da idéntico de una sola vez, por bloques y contra el piloto guardado.
  - Un cuadro en la esquina de 4 teselas da idéntico de las dos formas.
  - Tiempos y RAM medidos: piloto en 2 min 12 s con 1.2 GB; 3 municipios en 9 min 51 s con
    2.0 GB.
  - Nuevo estimado para el estado: ~2–2.5 h.
- README: primera corrida del estado completo (2023 → 2024), con su `LEEME.md` en
  `resultados/edomex_2023_2024/`.
  - Bosque: 459,262 → 453,450 ha (−1.3 %); 708 ha perdidas por incendio, 7,788 por otras causas
    (por verificar) y 2,684 ganadas.
  - Tardó ~2 h 08 min con 4.2 GB de RAM.
- README: el umbral automático cambia según la zona que se corre; se recomienda fijar uno numérico
  para comparar corridas.

## [0.3.0] - 2026-10-14

### Agregado

- `correr --bloques`: procesa la zona por bloques en memoria para cubrir todo el estado sin
  pasar de ~4 GB de RAM. Los resultados son los mismos que de una sola vez: no cambia el umbral
  NDVI, el margen 0.10, el dNBR 0.27 ni el periodo de incendios.
  - Bloques de 20.48 km (`--tam-bloque`, en píxeles, múltiplo de 1024), alineados a la malla
    interna de los COG de cada tesela Sentinel-2 para no releer datos. Se saltan los que no tocan
    la zona (84 de 144 para el estado).
  - Cada incendio se calcula una sola vez y da una sola fila aunque cruce bloques.
  - Con `--umbral-ndvi auto`, el histograma de Otsu se arma por bloques y es idéntico al de
    todos los valores juntos.
  - Reanudar: si la corrida se corta, el mismo comando sigue desde el último bloque. El avance
    vive en `<salida>/progreso_<base>_<actual>/` (KB, más los pedazos del ráster de cambio) y se
    borra al terminar. `--reiniciar` lo descarta.
- `--nubes-max` (60 por defecto) y `--escenas-max` (máximo de escenas menos nubladas por tesela en
  los compuestos anuales; sin tope por defecto), también en `calibrar`.
- `--guardar-indices` / `--no-guardar-indices` para los rásters de NDVI y dNBR.
- `bloques_<base>_<actual>.csv`: escenas, segundos y RAM pico de cada bloque.
- El modo `demo` comprueba que por bloques da exactamente lo mismo que de una sola vez.
- `src/comparar_resultados.py`: compara dos corridas (balance por unidad, incendios por clave y
  píxeles distintos del ráster de cambio).

### Cambiado

- Las escenas de cada año se buscan una sola vez para toda la zona; cada bloque usa las que se
  traslapan con él.
- Los rásters de NDVI y dNBR ya solo se guardan por defecto de una sola vez. Con `--bloques` hay
  que pedirlos.
- `cambio_<base>_<actual>.tif` se escribe en mosaicos de 512 px (antes en tiras); los valores no
  cambian.
- README: secciones "Uso", "Cobertura geográfica" (con los tiempos medidos) y "Pendientes".

## [0.2.0] - 2026-10-14

### Agregado

- `src/descargar_capas.py`: descarga del WFS de IDEFOR (CONAFOR) las capas del Estado de México:
  - el límite estatal;
  - los 125 municipios;
  - la Serie VII de INEGI recortada al estado;
  - los incendios 2019–2024 en una sola capa.

  Verifica que lleguen todos los polígonos y registra fecha y filtros en `descarga.json`.
- `requirements.txt` con las versiones probadas (Python 3.13 en Windows).
- `.gitignore`: ignora el venv, los datos descargados, las corridas nuevas en `resultados/` (salvo
  el piloto) y los auxiliares de QGIS y GDAL.
- `README.md`: instalación, datos, uso, cobertura geográfica, resultados del piloto, pendientes,
  y de dónde sale cada dato y si es de uso libre, con los créditos que hay que poner.
- `CHANGELOG.md`.

### Cambiado

- Estructura del repositorio: el contenido de `piloto_masa_forestal/` se repartió en `src/`,
  `datos/piloto/` y `resultados/piloto_2023_2024/`.
- `LEEME.txt` del piloto pasó a `resultados/piloto_2023_2024/LEEME.md`, con las rutas nuevas.
  También anota que en nov-dic 2023 no hubo incendios en la zona del piloto, así que usar solo la
  capa 2024 no dejó nada fuera.

### Corregido

- Las fechas de la capa de incendios 2020 vienen con hora y zona (`2020-04-03T12:00:00Z`).
  Mezcladas con las de otros años rompían la lectura de fechas del prototipo. Ahora se guardan
  como `AAAA-MM-DD` al descargar.

## [0.1.0] - prototipo y piloto

La fecha no quedó registrada; el proyecto se agregó al repositorio el 2026-10-14.

### Agregado

- `prototipo_masa_forestal.py`, con los subcomandos `demo`, `calibrar` y `correr`. El cálculo usa:
  - un balance de superficie arbórea con compuestos NDVI de Sentinel-2 de noviembre-diciembre;
  - la zona forestal de INEGI Serie VII;
  - un margen de cambio de NDVI de 0.10;
  - quemado por dNBR ≥ 0.27;
  - la recuperación esperada contra la observada.
- Piloto en Amecameca y Tlalmanalco, 2023 → 2024, con sus datos de entrada y resultados.
