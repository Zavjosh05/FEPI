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
- `bosque_por_municipio.csv`: bosque de MapBiomas por municipio y año junto a la Calculadora.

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
- Ruido anual y transiciones por píxel: pendientes del ráster (ver el LEEME de los datos).
