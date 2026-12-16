# Validación con MapBiomas México (C-28)

Contraste de la serie de bosque de la Calculadora con MapBiomas México, Colección 1.1 (Landsat 30 m,
mapas anuales de cobertura y uso del suelo), 2010–2025. Licencia CC BY 4.0. Cita: «Proyecto MapBiomas México –
Colección 1.1 de la Serie Anual de Mapas de Cobertura y Uso del Suelo de México, consultado el 16-dic-2026 a
través del enlace: https://plataforma.mapbiomas.org/».

Las hectáreas son las que publica la plataforma (estadísticas oficiales por territorio, no recalculadas). La
fuente y las URL están en `calculadora/datos/edomex/mapbiomas/LEEME.md` (carpeta ignorada por git). Se
regeneran sin red con `python src/fuente_mapbiomas.py estadisticas --solo-comparar` desde `calculadora/`.

## Archivos

- `bosque_por_anio.csv`: bosque del estado por año y por tipo (templado 88, tropical seco 89, tropical húmedo 3,
  manglar 5), árboles con plantación forestal (9) y las dos series de la Calculadora (`calculadora_rapida_ha`,
  serie rápida 2010–2025; `calculadora_oficial_ha`, serie oficial 2023–2025). La Calculadora mide solo dentro de
  la zona forestal INEGI Serie VII (512,577 ha); MapBiomas cubre todo el estado (2,235,181 ha).
- `vegetacion_natural_por_anio.csv`: cada clase de vegetación natural por separado (bosques, matorral 66, sabana
  y pastizal natural 45, inundable 11, plantación 9) y sus sumas acumuladas, de la más estricta a la más amplia.
  «Vegetación herbácea y arbustiva» (10, nivel 1) es la suma de matorral, sabana y pastizal natural e inundable,
  por eso `bosque_matorral_herbacea_ha` repite `bosque_matorral_ha`. El pastizal cultivado e inducido (15) va
  con el agropecuario y no se suma.
- `bosque_por_municipio.csv`: bosque de MapBiomas por municipio y año junto a la Calculadora y, desde C-30, su
  desglose por tipo y la superficie del municipio según la plataforma (`bosque_por_anio.csv` trae la del estado).
  La página de la Calculadora toma de aquí la tarjeta «Superficie forestal», la evolución, el balance «Según
  MapBiomas» y la capa del mapa (`mapa_interactivo.py --mapbiomas`).

Del ráster (`python src/fuente_mapbiomas.py resumen`), en la malla de 90 m de la página (UTM 14N, izq 330090,
arriba 2243380, 2357 × 2358; el píxel de 30 m más cercano al centro de cada celda, sin mezclar clases) y con la
superficie común: celdas observadas en los 16 años (2,233,213 ha de 2,233,756):

- `ruido_anual.csv`: % de celdas que cambian de clase agrupada (y de bosque / no bosque) de un año al siguiente.
- `transiciones.csv`: ha de clase a clase para cada par consecutivo y para 2010 → 2025; «Bosque» es el natural
  y la plantación va aparte.
- `resumen_municipios.csv`: ha por municipio, año y clase (clases del histórico, «Bosque» y tipos de bosque).
- `bosque_por_anio_malla90.csv` y `vegetacion_natural_malla90.csv`: lo mismo que las tablas de la API, pero desde
  el ráster; `bosque_zona_forestal_ha` es el bosque MapBiomas dentro de la zona forestal INEGI de la Calculadora.
- `cuadre_api.csv`: ha por municipio, año y clase de la API contra el ráster a resolución nativa (área de cada
  píxel en grados) y en la malla de 90 m.
- `capas/mapbiomas_AAAA.png`: una capa por año para la página. PNG gris de 8 bits en la malla de la página,
  ~0.55 MB por año (8.8 MB los 16). Valores (`malla.json`): 0 fuera del estado, 10 no observado, 1 agua,
  2 plantación forestal, 4 vegetación inundada, 5 cultivos, 7 zona construida, 8 suelo desnudo, 9 nieve y
  hielo, 11 pastizal y matorral, 12 bosque templado, 13 bosque tropical seco, 14 bosque tropical húmedo,
  15 manglar, 16 bosque sin nivel 2.

## Lectura (16-dic-2026)

| Año | MapBiomas bosque | Templado | Tropical seco | Calculadora rápida | Calculadora oficial |
|---|---|---|---|---|---|
| 2010 | 1,288,764 | 806,012 | 482,624 | 432,065 | |
| 2013 | 1,284,477 | 797,906 | 486,429 | 476,466 | |
| 2017 | 1,252,773 | 789,479 | 463,152 | 457,386 | |
| 2023 | 1,248,749 | 785,760 | 462,854 | 460,171 | 473,148 |
| 2025 | 1,281,495 | 800,004 | 481,351 | 459,947 | 466,058 |

- MapBiomas llama bosque a 57 % del estado, casi tres veces la Calculadora. Toda su vegetación natural suma
  1,285,866 ha en 2025: el bosque es el 99.7 %, el matorral es 0, la sabana y pastizal natural 9 ha, lo
  inundable 4,307 ha y la plantación 55 ha. Ninguna combinación baja a 1.07 millones: la cifra de PROBOSQUE
  queda entre el bosque templado solo (800,004 ha) y el bosque total (1,281,495 ha).
- El «bosque tropical seco» (481,351 ha) es cuatro veces la selva baja caducifolia de INEGI Serie VII en el estado (117,609 ha con
  su vegetación secundaria arbórea):
  probablemente incluye vegetación secundaria y otras coberturas leñosas que INEGI no cuenta como selva (por verificar con el ráster).
- Tendencia: −40,015 ha de 2010 a 2023 y +32,746 ha de 2023 a 2025. El salto de 2024 → 2025 (+23,025 ha)
  cae en el último año de la colección, donde el filtro temporal tiene menos años de apoyo; tratarlo con cautela.
- La referencia de otro proyecto del equipo (subtema `coverage_lclu`, probablemente la Colección 1.0) daba
  1,273,108 ha en 2016 y 1,283,430 en 2025, con templado 653,627 y tropical seco 625,517. La 1.1 da totales
  parecidos (1,267,639 y 1,281,495) pero reparte distinto templado y tropical seco.
- **Cuadre con la API.** Estado: el ráster nativo da +0.30 % en todas las clases (diferencia sistemática en la
  fórmula del área del píxel: aquí esfera autálica) y la malla de 90 m −0.09 % en bosque (muestreo de 1 de cada
  9 píxeles). Municipios con más de 1,000 ha de la clase: mediana 0.23 % y percentil 95 1.4 % en la malla de
  90 m; en bosque, 98 % de los casos bajo 2 %. Las diferencias grandes vienen de límites municipales distintos
  (MapBiomas usa los suyos; aquí `municipios_edomex.gpkg`): Cuautitlán −21 % en zona construida, Santo Tomás
  −3.2 % y Otzoloapan −2.6 % en bosque, y se ven igual a resolución nativa.
- **Ruido anual** (cambio de clase agrupada en la superficie común): 1.2–1.6 % casi todos los años, contra 6.2–
  8.3 % de Impact Observatory; picos en 2011 → 2012 (3.2 %, Landsat 7 con bandeo) y 2024 → 2025 (3.6 %, último
  año). Cambio de bosque / no bosque: 0.8–1.3 % (2.9 % en 2024 → 2025). MapBiomas aplica filtros temporales,
  por eso es mucho más estable.
- **Transiciones del bosque:** cada año pierde 8,500–21,000 ha y gana 5,600–24,000 ha, sobre todo hacia y desde
  cultivos y pastizal; 2010 → 2025 pierde 79,097 y gana 71,806 (neto −7,291), con pastizal y matorral como
  principal destino (41,282 ha). En 2024 → 2025 gana 43,892 ha: el salto del último año.
