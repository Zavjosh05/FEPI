# Video: historias de usuario del sprint 2 en la plataforma

> El MP4 (`Video_sprint_2_historias_de_usuario.mp4`) no se versiona por su tamaño: va en esta carpeta (git lo ignora). Se volvió a grabar sobre `main` el 2-dic-2026 (W-41), con la interfaz actual y los documentos a la vista; la grabación original de la rama `sprint-2` sigue en `FEPI-sprint-2/Cosas_para_video/`. `grabacion/` trae los scripts para volver a grabarlo.

Archivo: `Video_sprint_2_historias_de_usuario.mp4` · 17 min 12 s · 1280×720 · 32 MB · sin audio: la explicación va en
subtítulos dentro del video. Grabado el 2-dic-2026 sobre `main` (el original, el 25-nov sobre la rama `sprint-2`), con la
demostración cargada ese mismo día (fecha de corte del día de la carga, D-32) y los casos de
`documentacion/3_sprints/sprint_2/datos_prueba/preparar_casos_ps.py`. Las historias y
sus criterios se toman de `sistema/especificacion/modelo.json`; los responsables, de
`entregas/sprint_2/planeacion/TAREAS_POR_PERSONA_SPRINT_2.md`.

El recorrido sigue la secuencia de prueba del sprint 2. Una solicitud de Plantaciones Sustentables (*Plantación Cumbres*)
va de la publicación al pago. Una de PSAHEM (*Rancho El Pedregal*) va de la revisión de Administración y Finanzas al cheque
entregado. Además se ven el contrato sin firma en plazo, el vale vencido, la baja y la reasignación con contrato, la
trazabilidad y la Calculadora. Cada historia tiene tres partes:

1. Una tarjeta con la historia, sus criterios de aceptación y su responsable.
2. La demostración en la plataforma.
3. Una tarjeta «Cómo se cumple» con la evidencia de cada criterio y el número de pruebas automáticas de la historia.

| Minuto | Parte | Responsable |
| --- | --- | --- |
| 00:00 | Presentación y los 7 módulos | — |
| 00:19 | El equipo y sus tareas | Joshua, Omar, Cin y Angel |
| 00:30 | HU-3.1 · Publicación y notificaciones (página pública sin sesión y búsqueda por folio) | Joshua |
| 02:10 | HU-3.2 · Elaboración del contrato (modelo validado por la Unidad Jurídica) | Cin |
| 03:46 | HU-3.3 · Firma del contrato (verificación de firmas y sello; Cañada Seca sin firma en plazo) | Omar |
| 05:31 | HU-3.4 · Entrega de planta (vivero, salidas parciales, vale vencido: RHF se repone y PS no) | Omar |
| 07:25 | HU-5.1 · Solicitud de pago (soportes y envío a Administración y Finanzas) | Omar |
| 09:12 | HU-5.2 · Pago de la ministración (pago en PS; aceptación y remisión a la Fiduciaria en PSAHEM) | Cin |
| 10:54 | HU-5.3 · Entrega de cheques (emisión, envío y entrega; cheques por cobrar) | Cin |
| 12:13 | Observación del profesor · Bajas y reasignaciones con contrato o pagos (HU-2.4) | Angel |
| 14:10 | Observación del profesor · Trazabilidad en M3 y M5 | Joshua |
| 14:52 | HU-7.2 · Balance entre dos años (Estado, Luvianos e histograma) | Angel |
| 15:39 | HU-7.3 · Pérdida por incendios (capa, tabla por año, 2025 sin publicar, Amatepec) | Angel |
| 16:37 | Cómo se comprobó | — |
| 16:49 | Lo que sigue (sprint 3) | — |

Los capítulos del MP4 tienen los mismos nombres y minutos. Se comprobaron con un fotograma un segundo después de cada inicio.

## Observaciones del profesor que se ven en el video

| Observación | Dónde |
| --- | --- |
| HU-2.4 «Reasignaciones e incidentes» extendida a la publicación, el contrato y los pagos. Con una ministración solicitada no hay baja, sino reintegro (Plantación El Cedro). La persona dada de baja ya no firma (Vereda Alta). La reasignación sigue el orden de la lista de espera, sin rebasar el recurso liberado, y se publica (Cañada Honda). Beneficiarios muestra las bajas | 11:06 |
| El recurso liberado por no firmar en plazo entra al recurso que el Comité reasigna (Cañada Seca) | 03:33 y 11:06 |
| Trazabilidad en la base de datos, criterio de las siete historias de M3 y M5: pestaña «Trazabilidad» con filtro por registro y Bitácora | 13:03, y en la tarjeta de cada historia |
| Vistas separadas de candidatos y beneficiarios: la de Beneficiarios sigue a la persona en todo el trámite | 11:06 |

## Notas

- **Fecha de corte.** La grabación quita el `DEMO_FECHA_CORTE=2026-11-19` que fijan las pruebas. Así la demostración toma
  el día de la grabación y los plazos se ven con el reloj real.
- **Grabado de nuevo el 25-nov-2026, con las correcciones de D-33** (D-38 en `main`), que salieron al grabar la primera
  versión:
  1. la plantilla base validada ya no lleva la etiqueta «BORRADOR – modelo por validar», y el video lo muestra al validarla;
  2. las solicitudes de PSAHEM por remitir quedan en plazo el día de la carga, sin ajustar ninguna fecha para el video;
  3. en PS la fecha programada de firma no pasa del vencimiento para liberar el recurso;
  4. el aviso a quien queda en lista de espera se titula «Resultados (lista de espera)».
- **Capturas.** La devolución de una solicitud con observaciones (HU-5.2) se muestra con la captura del sistema
  `entregas/sprint_2/capturas/hu_5_2_02_solicitud_devuelta_con_observaciones.png`. El criterio de MFS y PEG de HU-3.3 se
  cita de sus pruebas automáticas: las reglas de esos programas se cargan en el sprint 3. Todo lo demás está en vivo.
- **Documentos.** Los PDF son los verdaderos. En tarjetas, el video muestra las primeras hojas de los documentos de
  prueba que se suben y de los que el sistema genera con ellos (acuse de la publicación, avisos, contrato, acuse de la firma, vale de planta, oficio de pago y acuse del
  pago). Los de prueba tienen apariencia real, datos
  inventados del expediente y la marca «DOCUMENTO DE PRUEBA - SIN VALIDEZ» (`sistema/nucleo/documentos_prueba.py`);
  las hojas se convierten a imagen con pypdfium2 (`sistema/pruebas/vista_documentos.py`).
- **Pruebas en las tarjetas.** El número es el de funciones de prueba por historia. Con los casos parametrizados, pytest
  reporta más (la batería del sistema da 482: 451 sin navegador y 31 de navegador).
- **Volver a grabarlo.** `grabacion/` tiene los dos scripts:
  1. `test_zz_video_sprint_2.py` hace el recorrido con Playwright.
     - Se copia a `sistema/pruebas/e2e/` solo mientras se graba, y se borra después.
     - Se corre desde `sistema/` con:

       ```
       docker compose --profile pruebas run --rm -v ../documentacion/3_sprints/sprint_2/datos_prueba:/datos_prueba/sprint_2 -v ../documentacion/3_sprints/sprint_2/capturas:/entregas/sprint_2/capturas -v ../docs:/docs -v ../calculadora/pruebas:/pruebas/calculadora -v <carpeta>:/video pruebas pytest -p no:xdist pruebas/e2e/test_zz_video_sprint_2.py -s
       ```

     - En Windows se corre dentro de `wsl -e bash -lc "…"`, con rutas `/mnt/c/…`.
     - Escribe `video_crudo.webm` y `marcas.json` en `<carpeta>/salida/` y tarda unos 19 min.
     - Con `-e RAPIDO=1` recorre todo en unos 3 min sin grabar y deja una captura por cada elemento resaltado, para revisar
       el recorrido.
  2. `montar.py` convierte la grabación a MP4 con capítulos. Se copia a `<carpeta>/` y se corre en el mismo contenedor:
     `sh -c 'pip install imageio-ffmpeg && python /video/montar.py'`.
     - La grabación de Playwright se desfasa unos segundos.
     - Por eso, el script busca en el video cada tarjeta de historia y alinea con ella el inicio de su capítulo.

## Documentos de esta carpeta (al 25-nov-2026)

Son las versiones vigentes de la rama `sprint-2`:

| Archivo | Qué es | Origen |
| --- | --- | --- |
| `Resumen_sprint_2.pdf` | Resumen del sprint 2: problemática, arquitectura, módulos, pruebas, decisiones y capturas | `entregas/sprint_2/` |
| `TAREAS_POR_PERSONA_SPRINT_2.pdf` | Tareas de Joshua, Omar, Cin y Angel, con su diseño, ejecución, pruebas y commits | `entregas/sprint_2/planeacion/` |
| `SECUENCIA_DE_PRUEBA.pdf` | Secuencia para probar a mano el sprint 2 (escenarios A a G), que guía el recorrido del video | `datos_prueba/sprint_2/` |
