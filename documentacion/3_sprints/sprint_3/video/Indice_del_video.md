# Video: historias de usuario del sprint 3 en la plataforma

> El MP4 (`Video_sprint_3_historias_de_usuario.mp4`) no se versiona por su tamaño: va en esta carpeta (git lo ignora).
> `grabacion/` trae los scripts para volver a grabarlo.

Archivo: `Video_sprint_3_historias_de_usuario.mp4` · 10 min 58 s · 1280×720 · 21 MB · sin audio: la explicación va en
subtítulos dentro del video. Grabado el 2-dic-2026 sobre `main`, con la interfaz de la propuesta 4 (D-48) y los avisos plegables (D-49). Las historias y sus criterios se toman de
`sistema/especificacion/modelo.json`; los responsables, de
`documentacion/3_sprints/sprint_3/planeacion/TAREAS_POR_PERSONA_SPRINT_3.md`.

El recorrido sigue la secuencia de prueba del sprint 3 con los datos de los recorridos automáticos de cada historia
(`sistema/pruebas/e2e/test_recorrido_hu_4_1.py` … `6_3.py`). Se ven el envío de comprobaciones por el portal y en
ventanilla, la verificación en campo con su incidencia y la segunda ministración ajustada, y la evaluación de reportes de
Guardabosques con el CASPEG. Siguen el desistimiento y la reasignación a la lista de espera, la omisión vencida con su
cancelación y su requerimiento, y el cierre del ejercicio con su padrón y su informe anual. Al final, la trazabilidad y, en
la Calculadora, el destino de la pérdida y las especies. Cada historia tiene tres partes:

1. Una tarjeta con la historia, sus criterios de aceptación y su responsable.
2. La demostración en la plataforma.
3. Una tarjeta «Cómo se cumple» con la evidencia de cada criterio y el número de pruebas automáticas de la historia.

| Minuto | Parte | Responsable |
| --- | --- | --- |
| 00:00 | Presentación | — |
| 00:19 | El equipo y sus tareas | Joshua, Omar, Cin y Angel |
| 00:40 | HU-4.1 · Envío de comprobaciones (primer acceso al portal, aviso e Informe Final con acuse; entrega en ventanilla) | Omar |
| 02:02 | HU-4.2 · Verificación en campo (5.4 de 6 ha, helada con su acta, segunda ministración ajustada) | Omar |
| 03:13 | Trazabilidad en M4 y M6 (pestaña «Trazabilidad» con filtro por registro) | Joshua |
| 03:31 | HU-4.3 · Evaluación de reportes (revisión de la Delegación, evaluación por Guardabosque, «no entregó», validación del CASPEG) | Cin |
| 04:54 | HU-6.1 · Lista de espera y sustituciones (desistimiento con acuse, recurso liberado y reasignación en orden) | Angel |
| 06:23 | HU-6.2 · Incumplimientos y reintegros (omisión con plazo, señalamiento, cancelación, Listado de Incumplidas y requerimiento) | Cin |
| 08:00 | HU-6.3 · Cierre del ejercicio (resultados finales, padrón publicado e informe anual al Comité) | Joshua |
| 09:12 | HU-7.4 · Cambio de uso del suelo (destino de la pérdida 2024 → 2025, exactitud y año sin dato) | Angel |
| 09:42 | HU-7.5 · Especies por municipio (Luvianos con su lista; Acolman sin registros) | Cin |
| 10:16 | Cómo se comprobó | — |
| 10:28 | Estado final del proyecto | — |

Los capítulos del MP4 tienen los mismos nombres y minutos.

## Notas

- **Un segmento por historia.** Cada historia se graba con su propia base de datos limpia y los mismos datos de prueba
  que su recorrido automático (`pagada`, `notificadas`, `contratadas`…): esos fabricantes de datos no admiten repetir un
  programa en la misma base. `montar.py` une los nueve segmentos en orden.
- **Fechas.** Las de las pantallas son las del día de la grabación; los datos de cada historia se crean ese día con los
  servicios del sistema (los reportes de Guardabosques, en junio de 2026, con el reloj simulado).
- **Documentos.** Los PDF son los verdaderos. En tarjetas, el video muestra las primeras hojas de los documentos de
  prueba que se suben y de los que el sistema genera con ellos (acuses del Informe Final, de la verificación, de la evaluación al CASPEG y del desistimiento,
  requerimiento de devolución, padrón e informe anual). Los de prueba tienen apariencia real, datos
  inventados del expediente y la marca «DOCUMENTO DE PRUEBA - SIN VALIDEZ» (`sistema/nucleo/documentos_prueba.py`);
  las hojas se convierten a imagen con pypdfium2 (`sistema/pruebas/vista_documentos.py`).
- **Pruebas en las tarjetas.** El número es el de funciones de prueba por historia (sistema y Calculadora).
- **Volver a grabarlo.** `grabacion/` tiene los dos scripts:
  1. `test_zz_video_sprint_3.py` hace el recorrido con Playwright.
     - Se copia a `sistema/pruebas/e2e/` solo mientras se graba, y se borra después.
     - Se corre desde `sistema/` con:

       ```
       docker compose --profile pruebas run --rm -v ../docs:/docs -v ../calculadora/pruebas:/pruebas/calculadora -v <carpeta>:/video pruebas pytest -p no:xdist pruebas/e2e/test_zz_video_sprint_3.py -s
       ```

     - En Windows se corre dentro de `wsl -e bash -lc "…"`, con rutas `/mnt/c/…`.
     - Escribe `segmento_NN.webm` y `marcas_NN.json` en `<carpeta>/salida/` y tarda unos 11 min.
     - Con `-e RAPIDO=1` recorre todo en unos 3 min sin grabar y deja una captura por cada elemento resaltado, para revisar
       el recorrido.
     - Con `-k hu_6_3` (o el nombre de cualquier segmento) se graba solo ese segmento; los demás de `<carpeta>/salida/`
       se conservan y `montar.py` los vuelve a unir. Con `-e BD_NOMBRE=otra_base` puede correr junto a otra grabación.
  2. `montar.py` une los segmentos y los convierte a MP4 con capítulos. Se copia a `<carpeta>/` y se corre en el mismo
     contenedor: `sh -c 'pip install imageio-ffmpeg && python /video/montar.py'`.
