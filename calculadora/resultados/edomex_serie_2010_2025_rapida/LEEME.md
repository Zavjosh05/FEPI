# Serie rápida del Estado de México (2010–2025, 16 años)

Corrida estatal de 16 años (`2010` a `2025`) generada el 15 de diciembre de 2026 con el comando:

```bash
python calculadora/src/prototipo_masa_forestal.py serie \
  --anios 2010 2011 2012 2013 2014 2015 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 \
  --pares clave \
  --aoi calculadora/datos/edomex/estado_mexico.gpkg \
  --umbral-ndvi 0.51 \
  --zona-forestal calculadora/datos/edomex/usv_serie7_edomex.gpkg \
  --unidades calculadora/datos/edomex/municipios_edomex.gpkg --campo-unidad NOM_MUN \
  --fuentes rapidas --bloques --no-clasificar-destino \
  --compuestos calculadora/datos/compuestos_rapidos --recorte-compuesto zona \
  --salida calculadora/resultados/edomex_serie_2010_2025_rapida
```

## Fuentes armonizadas

- **2010–2016 (Landsat Collection 2 L2, 30 m remuestreado a 10 m):** mediana nov–dic armonizada a la escala NDVI de Sentinel-2 (`ETM+: 1.040 / 0.510`, `OLI: 1.000 / 0.540`, `TM: 1.134 / 0.468`). El año **2012** proviene exclusivamente de Landsat 7 ETM+ con *SLC-off* (menor calidad, señalado en metadatos e interfaz).
- **2017–2025 (Sentinel-2 Q4, 20 m → 10 m):** mosaico trimestral Q4 sin nubes de Copernicus armonizado (`ndvi = 0.51 + 1.11 * (ndvi_mosaico - 0.565)`). En el cruce `2023–2025` contra la serie de referencia a 10 m, la superficie estatal difiere menos de ±0.8 %.
- **Pares calculados (`--pares clave`, 20 comparaciones):** los 15 pares consecutivos de 1 año (`2010_2011` a `2024_2025`), el lapso completo (`2010_2025`) y los hitos de era (`2010_2016`, `2017_2025`, `2020_2025`, `2023_2025`).
- **Alcance:** esta corrida rápida no clasifica destino de pérdidas ni dNBR de incendios por polígono (`--no-clasificar-destino`, sin `--incendios`). Para el detalle de incendios y destino `2023–2025`, véase `calculadora/resultados/edomex_serie_2023_2025/`.

## Resumen estatal (zona forestal: 512,576 ha)

| Año | Sensor | Bosque (ha) | Cambio neto (ha) |
| --- | --- | ---: | ---: |
| 2010 | Landsat 5/7 (30 m) | 432,065.2 | — |
| 2011 | Landsat 5/7 (30 m) | 445,697.1 | +13,631.9 |
| 2012 | Landsat 7 SLC-off (30 m) | 440,764.5 | −4,932.6 |
| 2013 | Landsat 8 (30 m) | 455,885.2 | +15,120.7 |
| 2014 | Landsat 8 (30 m) | 456,015.4 | +130.2 |
| 2015 | Landsat 8 (30 m) | 454,445.5 | −1,569.9 |
| 2016 | Landsat 8 (30 m) | 451,124.2 | −3,321.3 |
| 2017 | Sentinel-2 Q4 (20 m) | 446,710.7 | −4,413.4 |
| 2018 | Sentinel-2 Q4 (20 m) | 454,593.2 | +7,882.5 |
| 2019 | Sentinel-2 Q4 (20 m) | 454,643.5 | +50.3 |
| 2020 | Sentinel-2 Q4 (20 m) | 449,690.1 | −4,953.4 |
| 2021 | Sentinel-2 Q4 (20 m) | 452,448.3 | +2,758.2 |
| 2022 | Sentinel-2 Q4 (20 m) | 446,413.0 | −6,035.3 |
| 2023 | Sentinel-2 Q4 (20 m) | 450,500.1 | +4,087.1 |
| 2024 | Sentinel-2 Q4 (20 m) | 450,555.9 | +55.8 |
| 2025 | Sentinel-2 Q4 (20 m) | 450,499.7 | −56.2 |

Tendencia lineal `2010–2025`: **+487.1 ha/año (+0.113 %/año)** en el total; por tipo de bosque: **Coníferas −111.0 ha/año**, **Mesófilo de montaña −16.6 ha/año**, Encino +54.0 ha/año, Semiáridas +58.4 ha/año, Selva baja caducifolia +484.0 ha/año.
