# Transiciones de uso del suelo con MapBiomas (C-33)

Matrices de cambio entre usos del suelo del Estado de México, 2010–2025, para el «antes / después» de uso del
suelo de la página. Fuente: MapBiomas México, Colección 1.1 (Landsat 30 m), licencia CC BY 4.0. Cita: «Proyecto
MapBiomas México – Colección 1.1 de la Serie Anual de Mapas de Cobertura y Uso del Suelo de México, consultado el
16-dic-2026 a través del enlace: https://plataforma.mapbiomas.org/». Origen de los recortes: ver
`calculadora/datos/edomex/mapbiomas/LEEME.md`.

## Cómo se generó

`python src/transiciones_mapbiomas.py` desde `calculadora/` (16-dic-2026; ~50 s: lectura 8 s, 120 matrices 30 s,
municipios 12 s; ~1 GB de RAM). Lee los 16 recortes `mapbiomas_AAAA.tif` a resolución nativa (0.000269°, ~30 m;
26.5 millones de píxeles dentro del estado), lleva cada código a un uso y suma el área de cada píxel en el
elipsoide WGS84 (fórmula exacta de la zona entre dos paralelos). Con la esfera autálica de `fuente_mapbiomas.py`
las áreas salían 0.30 % arriba de la plataforma; con el elipsoide cuadran.

## Usos (id: códigos de la leyenda)

| id | Uso | Códigos MapBiomas |
|---|---|---|
| 1 | Bosque | 88 templado, 89 tropical seco, 3 tropical húmedo, 5 manglar, 1 bosque sin nivel 2 |
| 2 | Matorral y otra vegetación | 66 matorral, 10 herbácea y arbustiva, 11 inundable, 9 plantación forestal |
| 3 | Pastizal | 15 pastizal cultivado e inducido, 45 sabana y pastizal natural |
| 4 | Agrícola | 19 cultivo anual, 36 cultivo perenne, 14 agropecuario |
| 5 | Urbano e infraestructura | 24 área urbana y construida |
| 6 | Agua | 33 río, lago y mar, 26 cuerpo de agua |
| 7 | Suelo desnudo, nieve y otros | 25 otras áreas no vegetadas, 22 no vegetado, 34 hielo y nieve permanente |
| 8 | Sin dato | 27 no observado (y cualquier código fuera de la leyenda) |

En el recorte solo aparecen 3, 9, 11, 15, 19, 24, 25, 33, 34, 36, 45, 88 y 89 (ningún nivel 1, ni 66 ni 27).
«Bosque» es el mismo de la validación (sin plantación). La plantación (~50 ha) y lo inundable (2,000–5,000 ha)
van con el matorral porque son muy pocos para un uso propio; el pastizal natural (≤ 110 ha) va con el pastizal.

## Archivos

- `transiciones_uso.json` (53 KB): `usos`, `anios`, `total_ha` (2,235,181.32), `area_ha[año]` (ha por uso, en
  orden de id), `transiciones["i_j"]` para los 120 pares i < j: matriz 8 × 8 en ha, fila = uso en i, columna =
  uso en j. Lleva también `capas` (ver abajo), la cita y los tiempos.
- `transiciones_uso.csv` (0.3 MB): lo mismo en formato largo (`par, uso_inicio, uso_fin, ha`, sin ceros).
- `transiciones_uso_municipios.json` (0.5 MB): matriz por municipio (`municipios_edomex.gpkg`, NOM_MUN) para los
  15 pares consecutivos y 2010 → 2025, aplanada por filas (`(uso_inicio − 1) × 8 + uso_fin − 1`). 31 ha del
  estado quedan fuera de los polígonos municipales.
- `cuadre_areas.csv`: ha por año y uso contra las estadísticas de la plataforma (estado). Diferencias de 0.000 a
  0.01 % (el bosque de 2010: 1,288,764.80 contra 1,288,763.89).
- `cuadre_transiciones_malla90.csv`: cada par de `../transiciones.csv` (malla de 90 m, superficie común) llevado a
  estos usos contra la matriz nativa. En las transiciones de más de 2,000 ha difieren menos de 3.3 % (muestreo
  de 1 de cada 9 píxeles); en 2024 → 2025, bosque → pastizal 9,865 contra 9,939 ha y bosque → agrícola 9,386
  contra 9,424 ha.

## Capas para el mapa

No hay imágenes nuevas: se reutilizan `../capas/mapbiomas_AAAA.png` (PNG gris de 8 bits en la malla de 90 m de
`../malla.json`, ya publicadas en `docs/calculadora/datos/mapbiomas/`). El navegador lleva cada valor a un uso con
`capas.uso_de_valor` (0 → fuera; 12–16 → 1 bosque; 2 y 4 → 2; 11 → 3; 5 → 4; 7 → 5; 1 → 6; 8 y 9 → 7; 10 → 8) y,
para un par i → j, pinta la capa de i como base y marca las celdas cuyo uso cambia (uso_i × 8 + uso_j da la capa
de transición). El valor 11 de la capa junta también 10 y 66; como no aparecen en el recorte, la conversión es
exacta (`capas.exacta`; la prueba lo comprueba con la capa de 2025). En el borde hay 670 celdas (543 ha) sin
dato en el recorte que la capa marca como «no observado». Los totales al dar clic se toman de
`transiciones`, no del conteo de celdas de la imagen.

La página los toma con `mapa_interactivo.py` (`uso_mapbiomas.json` y `uso_mapbiomas_municipios.json` en el sitio;
el archivo único lleva solo el primero). Pruebas: `calculadora/pruebas/test_c33_uso_suelo.py` y `test_c33_pagina.py`.
