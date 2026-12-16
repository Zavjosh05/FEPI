# Serie rápida con incendios CONAFOR · Estado de México (2017–2023)

Corrida complementaria estatal de la serie rápida (`2017` a `2023`, 7 años, `--pares clave`) con medición de pérdida
por incendio (dNBR sobre los polígonos de CONAFOR, `datos/edomex/incendios_conafor_edomex.gpkg`), ejecutada el 16 de
diciembre de 2026:

```bash
PYTHONIOENCODING=utf-8 python calculadora/src/prototipo_masa_forestal.py serie \
  --anios 2017 2018 2019 2020 2021 2022 2023 --pares clave \
  --aoi calculadora/datos/edomex/estado_mexico.gpkg --umbral-ndvi 0.51 \
  --zona-forestal calculadora/datos/edomex/usv_serie7_edomex.gpkg \
  --unidades calculadora/datos/edomex/municipios_edomex.gpkg --campo-unidad NOM_MUN \
  --fuentes rapidas --bloques --no-clasificar-destino --hilos-incendios 8 \
  --incendios calculadora/datos/edomex/incendios_conafor_edomex.gpkg \
  --compuestos calculadora/datos/compuestos_rapidos --recorte-compuesto zona \
  --salida calculadora/resultados/edomex_serie_2017_2023_incendios
```

## Verificación de cuadre contra la serie rápida principal (`2010–2025`)

Empieza en 2017 porque ahí se reinicia la cadena de la serie rápida (`--reiniciar-cadena-en 2017`, cambio de Landsat a
mosaico Sentinel-2 Q4). El bosque anual de los 125 municipios y los totales estatales cuadran **al centavo**
(`diferencia máxima = 0.00 ha`) con `resultados/edomex_serie_2010_2025_rapida/serie_2010_2025.csv`.

## Resumen estatal (zona forestal: 512,576 ha; 4,761 incendios evaluados)

| Periodo | Incendios CONAFOR | Bosque inicial (ha) | Bosque final (ha) | Pérdida por incendio (ha) | Otras pérdidas (ha) | Ganancia (ha) | Cambio neto (ha) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2017 → 2018 | 0 *(sin capa)* | 457,386.1 | 465,010.8 | 0.0 *(sin dato)* | 1,896.0 | 9,520.8 | +7,624.7 |
| 2018 → 2019 | 227 | 465,010.8 | 464,997.5 | 49.9 | 3,960.0 | 3,996.6 | −13.3 |
| 2019 → 2020 | 1,090 | 464,997.5 | 460,032.1 | 143.8 | 6,405.9 | 1,584.2 | −4,965.4 |
| 2020 → 2021 | 1,509 | 460,032.1 | 462,667.3 | 238.3 | 2,371.6 | 5,245.1 | +2,635.2 |
| 2021 → 2022 | 1,002 | 462,667.3 | 456,477.5 | 263.0 | 7,777.7 | 1,851.0 | −6,189.8 |
| 2022 → 2023 | 933 | 456,477.5 | 460,171.4 | 645.2 | 2,199.4 | 6,538.5 | +3,693.9 |

- **Pares incluidos (`--pares clave`, 7 comparaciones):** los 6 consecutivos (`2017_2018` a `2022_2023`) y el lapso
  completo `2017_2023`.
- **Uso en la página (`mapa_interactivo.py`):** se pasa junto a `edomex_serie_2010_2025_rapida`, `edomex_serie_2023_2025`,
  `edomex_2025_2026_sepoct` y `edomex_serie_2010_2025_rapida_entre_fuentes`. En sus pares gana a la rápida principal
  porque separó la pérdida por incendio; `2017_2018` conserva aviso de «sin dato» porque la capa de CONAFOR empieza en
  2019.
- **Archivos versionados:** CSV, JSON y este `LEEME.md`; los GeoTIFF (`*.tif`), `correr.log`, `tiempo.txt` y
  `progreso_2017_2023/` se ignoran en `.gitignore`.
