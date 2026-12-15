# Computadora 4 · Revisión del 15 de diciembre de 2026

Rama `mejoras-interfaz-procesos`. Inicio en `cccdcf8`, integración de las otras tres computadoras en
`364ccb0`. El corte de aplicación que se probó es [1161700](https://github.com/Zavjosh05/FEPI/commit/1161700d6d138192cbc69cdbbdd32036e9760ef1).
El último cambio de seguimiento documenta ese corte.

## Alcance

Por indicación de Joshua se hicieron pruebas dirigidas. La batería completa U48 queda pendiente.
Se usaron PostgreSQL con PostGIS, Django, WeasyPrint y Chromium en Windows, con bases temporales de prueba.
La demostración local estaba en `pagos/0006`. Se conservó sin cambios. Antes de probar el portal nuevo en
esa base se debe aplicar la migración `pagos/0007`.

| Comprobación | Evidencia y resultado |
| --- | --- |
| HU-2.2 y HU-2.3 | Seis PDF jurídicos generados con WeasyPrint y leídos con pypdf. El fundamento de refrendo solo aparece en CC y PSAHEM. Se comprobaron las convocatorias ordinarias y extraordinarias en cada programa. |
| Comité | El usuario `comite` cambió de programa y carácter. Se liberó el importe de una solicitud antes de incorporar El Mirador. La propuesta de $20,000 respetó el límite de $20,500. Se registró el acta tras simular la celebración. [Captura](../3_sprints/sprint_1/capturas/hu_2_3_05_ajuste_del_comite_con_constancia.png). |
| Guardabosques | Registro el 8 de junio y firma el 15. El Guardabosque entregó siete reportes y corrigió junio. `del_amecameca` revisó, `dir_dpf` evaluó, `comite` validó y `finanzas` pagó. Se adjuntaron los cuatro acuses, se verificaron las recepciones y se presentó el informe al núcleo. Último depósito el 18 de enero de 2027 y cierre el 19. |
| Modelo | Base temporal migrada desde cero. Se comparó el conjunto de nombres de columnas por tabla de `persistencia_datos.json` con `information_schema.columns` del esquema público. Las 79 tablas propias y 1 043 columnas coinciden. |
| Calculadora | Toluca, 2018 a 2022, en mapa, tabla y CSV. Se comprobaron coberturas, unidades y balance. El archivo único mostró incendios en móvil. Los totales municipales se contrastaron con el agregado del histórico. El origen de la diferencia cartográfica estatal de 1 424.50 ha queda por aclarar. |

## Seis programas en el corte integrado

La prueba de escenario repitió cada etapa el 15 de diciembre. La [tabla de folios](C3_FOLIOS_ESCENARIO.md)
generada volvió a coincidir con la publicada. De 330 repeticiones, 324 conservaron el estado y seis recibieron
la copia que faltaba y pasaron a validación, como prevé el escenario.

| Programa y folio de ejemplo | Resultado de cinco casos por programa |
| --- | --- |
| CC · CC-2026-AME-0001 | Cinco cierres con transferencia. |
| MFS · MFS-2026-AME-0001 | Cinco cierres con transferencia. |
| PEG · PEG-2026-AME-0001 | Cinco expedientes en «Pagada» con un solo grupo disponible por la firma en diciembre. |
| PS · PS-2026-AME-0001 | Cinco cierres. La entrega de planta sigue la modalidad. |
| PSAHEM · PSA-2026-TOL-0001 | Cinco cierres con cheques de la fiduciaria. |
| RHF · RHF-2026-TOL-0001 | Cinco cierres. El vale corresponde a la modalidad con planta. |

Los dos recorridos de MFS en Chromium registraron el folio ficticio `MFS-2026-AME-0001` en recorridos
independientes. La Dirección revisó el entregable en gabinete. Se comprobaron las siguientes cantidades del
escenario y el cierre del expediente.

| Modalidad | Entregable | Cálculo comprobado |
| --- | --- | --- |
| ETF maderable | Bitácora de autorización | $65,000 × 70 % y 30 % dieron $45,500 y $19,500. |
| Certificación grupal FSC | Solicitud de auditoría | El ejemplo suma $210,000, $350,000 y $40,000. Se pagaron dos partes de $300,000. |

En PSAHEM, el recorrido del folio ficticio `PSA-2026-VAL-0001` comprobó el bloqueo del primer pago sin
instrucción del Comité. Se verificaron la entrega de los cheques `CHQ-FIPASAHEM-0045` y `CHQ-FIPASAHEM-0046`,
el informe final y la minuta necesarios para el segundo pago, la suma contra el monto aprobado y el cierre.

## Fundamentos revisados

El [texto de las reglas](../../sistema/especificacion/ROP_PROBOSQUE_2026_texto.txt) identifica el nuevo
dictamen de refrendo en CC 10.1, fracción IV (línea 4862) y PSAHEM 10.1, fracción II (2255).
Para convocatorias, el numeral 9.4.2 corresponde a CC (4802), MFS (8004), PS (6110), RHF (3472) y
PEG (8938 a 8942). PSAHEM remite al Reglamento Interno (2199). El día de la extraordinaria de PEG se
cuenta como hábil por el supuesto operativo vigente.

## Reproducción y límites

El selector `python herramientas/pruebas_afectadas.py --base cccdcf8 --explicar` rechazó
`FEPI_MAQUINA=4` porque admite del 1 al 3. Se consultó el mapa en modo de lectura con
`--base 364ccb0 --solo-rutas` sin iniciar Compose. El HTML generado del modelo relacional activó la
selección completa. Se ejecutaron directamente solo los casos indicados abajo.

En `sistema/`, con la carpeta de prueba montada en `DATOS_PRUEBA_DIR` y el entorno de demostración de las
pruebas de navegador, se usó `python -m pytest -q` con las siguientes selecciones.

- Durante la preparación, 9 de 9 en `test_archivos_por_programa.py`, `test_hu_2_2.py` y `test_hu_2_3.py`
  con `-k "fundamento_de_refrendo_en_pdf or plazos_de_convocatoria_por_programa or refrendo_tambien or convocatoria_sin_anticipacion"`.
- El 15 de diciembre, el primer intento de `pruebas/e2e/test_guia_peg_anual.py::test_hu_4_3_guia_peg_anual_sin_piloto_hasta_el_cierre`
  falló en la preparación de catálogos por el contexto asíncrono de Playwright. Se habilitó la opción de Django
  para el proceso local de pruebas. En la repetición aislada faltó la casilla de sesión inmediata el 15 de junio
  simulado. Con `CARGAR_DEMO=1` pasó junto con `test_hu_2_3_recorrido_sesion_de_aprobacion` (2 de 2).
  La incidencia anterior del Comité en MO-177 queda cubierta por esa repetición.
- Desde la raíz se ejecutó `python -m pytest -q calculadora/pruebas/test_hu_7_historico.py -k "historico_cuadra_por_zona or historico_consulta_y_exportacion or mapa_historico_periodo_municipio_y_corte or mapa_incendios_movil_archivo_unico"`.
  Pasaron 4 de 4 con una advertencia de compatibilidad de pytest.

Pasaron las 11 comprobaciones del sistema seleccionadas para el corte integrado desde `sistema/` con el siguiente comando.
La variable `TABLA_C3` apuntó a un archivo temporal para comparar la evidencia sin sustituir la de C3.

```sh
python -m pytest -q \
  pruebas/test_archivos_por_programa.py::test_hu_2_2_fundamento_de_refrendo_en_pdf_por_programa \
  pruebas/test_archivos_por_programa.py::test_hu_2_3_plazos_de_convocatoria_por_programa_y_caracter \
  pruebas/test_nucleo_escenario_inicio.py::test_c3_4_seis_programas_de_la_carga_al_cierre_dos_veces \
  pruebas/e2e/test_guia_mfs.py pruebas/e2e/test_guia_psa.py
```

Se ejecutó además `python -m pytest -q pruebas/e2e/test_recorrido_portal_peg_depositos.py` con
`CAPTURAS=1` y un destino temporal. Pasó 1 de 1. El recorrido comprueba que se puede descargar el acuse,
corregirlo conservando la versión anterior y que desaparece la opción de reenviar al verificar la recepción.
Las [cuatro capturas del portal](../4_usuarios/capturas/peg_depositos/) corresponden a datos ficticios.

## Decisiones pendientes

- PROBOSQUE debe definir el reparto de pagos de PEG cuando faltan meses para formar grupos.
- En MFS falta resolver la diferencia entre los umbrales de 7 y 10 ha de ETF 5 y 6 y el reparto de la certificación
  grupal. Los ejemplos prueban la configuración vigente, sin modificar importes ni fijar criterios nuevos.
- Se mantiene pendiente la revisión de volumen de la bandeja de `dir_drff` indicada en MO-177. No se cambió el límite de consultas.
