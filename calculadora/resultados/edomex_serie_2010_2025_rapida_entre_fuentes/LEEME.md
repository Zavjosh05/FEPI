# Pares entre fuentes de la serie rápida 2010–2025 (C-38)

Balance de los **71 pares de años que cruzan un cambio de fuente** y que la serie rápida
(`../edomex_serie_2010_2025_rapida/`) no calculó (esa corrida solo trajo los 49 pares de `--pares comparables`).
Hay 120 pares posibles de 16 años; con estos quedan todos. Cada par trae `balance_<b>_<a>.csv` (mismo formato
que la serie), `corrida_<b>_<a>.json` (con `"comparable": false`, `"cambio_fuente"` y `"entre_fuentes": true`),
`cuadriculas/cambio_<b>_<a>.png` (misma reducción y mismo PNG que la página usa para un par calculado: cuadrícula
de 90 m, clase x 50 en gris) y la lista en `pares.json`. Se incluyen los 71 PNG (~17 MB en total con todo).

## Aviso: posibles irregularidades

La diferencia entre dos años de fuentes distintas **mezcla el cambio real del bosque con el del sensor**.
Los tramos son Landsat 7 (2010–2012), Landsat 7 + 8 (2013–2016) y el mosaico Sentinel-2 Q4 (2017–2025), y la
serie reinicia su cadena en 2013 y 2017. Magnitud típica del salto, con los reinicios ya conocidos:

| Par | Bosque base (ha) | Bosque actual (ha) | Cambio neto (ha) |
| --- | ---: | ---: | ---: |
| 2012 → 2013 (cambio de sensor) | 440,764 | 476,466 | +35,701 |
| 2016 → 2017 (cambio de sensor) | 469,058 | 457,386 | -11,672 |
| 2012 → 2025 | 440,764 | 459,947 | +19,183 |
| 2010 → 2025 | 432,065 | 459,947 | +27,882 |

Es decir, el salto de método es de decenas de miles de hectáreas (8 % en 2012 → 2013), mayor que cualquier
cambio anual real. La pérdida y la ganancia aquí son brutas y están infladas por el cambio de sensor (por
ejemplo, 2012 → 2025 da 17,176 ha de pérdida y 36,359 de ganancia). Úsese como orientación, no como cifra de bosque.

## Cómo se generó

`calculadora/src/pares_entre_fuentes.py` lee `bosque_por_anio.tif` de la serie (bit t = bosque del año t, ya dentro
de la zona forestal) y rasteriza los municipios con la misma función del motor (`CapasVector`). Pérdida = bosque en
el año base y no en el actual; ganancia = al revés (la regla de la comparación larga de la serie). No hay incendios
ni destino: `perdida_incendio_ha`, `ganancia_en_reforestacion_ha` y `bosque_afectado_por_fuego_ha` van en 0, igual
que en la serie rápida (la página los marca «sin dato»). Sin red.

Validación: para 2017_2025, 2013_2016, 2010_2012, 2012_2013 y 2010_2025 el balance sale IDÉNTICO al `balance_*.csv` de
la serie (125 municipios, diferencia máxima 0.0) y el PNG es idéntico byte por byte al de `docs/calculadora/datos/cuadriculas/`
(`calculadora/pruebas/test_c38_pares_entre_fuentes.py`).

```bash
python calculadora/src/pares_entre_fuentes.py \
  --serie calculadora/resultados/edomex_serie_2010_2025_rapida \
  --aoi calculadora/datos/edomex/estado_mexico.gpkg \
  --unidades calculadora/datos/edomex/municipios_edomex.gpkg --campo-unidad NOM_MUN \
  --salida calculadora/resultados/edomex_serie_2010_2025_rapida_entre_fuentes
```

Tiempo: unos 15 min (16 de diciembre de 2026), 1.3 GB de RAM pico.
