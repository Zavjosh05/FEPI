# Video: Manejo Forestal Sustentable (MFS), todo el trámite de una solicitud

> El MP4 (`Video_programa_MFS.mp4`) no se versiona por su tamaño: va en esta carpeta (git lo ignora).
> `grabacion/` trae los scripts para volver a grabarlo.

Archivo: `Video_programa_MFS.mp4` · 26 min 8 s · 1280×720 · 45 MB · sin audio: la explicación va en subtítulos dentro del
video. Grabado el 7-dic-2026 sobre `integracion-procesos-3fn` (W-45). Las historias y sus criterios se toman de
`sistema/especificacion/modelo.json`; los responsables de desarrollo, de los índices de los videos de los sprints 1, 2 y 3.

Una sola solicitud de MFS recorre por la interfaz todas las etapas que aplican al programa: el **Ejido San Antonio
Zoyatzingo** (Amecameca) pide el apoyo **ETF 3 · Programa de Manejo Forestal Maderable** para el predio **Ejido Bosque Los
Volcanes** (120 ha solicitadas, $65,000 en ministraciones de 70 % y 30 %). Todo se llena en pantalla con los datos y
archivos de `datos_prueba_programas/MFS/`, en el orden de su `GUIA_DE_LLENADO_MFS.pdf` / `datos_captura.json`:

- **Recepción:** registro FO-PB-501-B y FO-PB-502 con el Comisariado completo, el prestador del catálogo RFN, los 18
  requisitos (los archivos de `01_registro/`, con el Shapefile `.zip` de MFS-REQ-17) y la e.firma de la ventanilla;
  terreno declarado, visita técnica asignada al prestador y su resultado con la minuta y el polígono de
  `03_visita_tecnica/` (traslape 95.99 %, diferencia 4.01 %); envío a la Dirección.
- **Validación y dictamen:** validación sin faltantes, dictamen técnico «Factible» (la superficie factible queda en
  115.13 ha, la del polígono levantado: el sistema no deja dictaminar las 120 ha solicitadas) y dictamen jurídico
  «Procedente» con el cotejo con el Listado de Incumplidas.
- **Comité:** sesión de aprobación convocada con anticipación, convocatoria, propuesta de listados y acta.
- **Publicación y contrato:** publicación con consulta pública por folio, notificación al ejido, plantilla base del
  Contrato de Adhesión de MFS corregida por la Dirección y validada por la Unidad Jurídica, contrato elaborado y enviado,
  y firma con la formalización propia de MFS (contrato de servicios técnicos y carta compromiso de `complementarios/`).
- **Pagos:** oficio, comprobante de la cuenta mancomunada (`04_oficio_y_cuenta/`), solicitud y pago de la ministración 1.
- **Ejecución:** la Delegación da acceso al portal al prestador; él envía la Bitácora (`05_entregable_etf/`) y el área
  registra la revisión del entregable (`06_revision_del_entregable/`); en MFS no hay visita ni revisión satelital.
- **Cierre:** ministración 2, actividades concluidas, cierre del expediente, padrón publicado (consultado sin sesión),
  informe anual enviado al Comité y recibido en su sesión de seguimiento; al final, bitácora, trazabilidad y acuses.

Cada historia tiene una tarjeta con su texto, sus criterios de aceptación, **la unidad que la opera en MFS** y **su
responsable de desarrollo**, y otra tarjeta «Cómo se cumple en MFS» con la evidencia de cada criterio.

| Minuto | Parte | Unidad que la opera | Responsable de desarrollo |
| --- | --- | --- | --- |
| 00:00 | Presentación | — | — |
| 00:11 | Las etapas de MFS y sus historias | — | — |
| 00:27 | HU-1.1 · Registro de la solicitud | Delegación Regional Forestal Amecameca (ventanilla) | Omar |
| 03:44 | HU-1.3 · Ubicación del predio | Delegación Regional Forestal Amecameca, con el prestador de servicios forestales (RFN) | Omar |
| 05:36 | HU-1.2 · Revisión del expediente | Delegación Regional Forestal Amecameca | Omar |
| 06:34 | HU-1.4 · Validación del expediente | Dirección de Restauración y Fomento Forestal (Instancia Ejecutora de MFS) | Omar |
| 07:26 | HU-2.1 · Dictamen técnico | Dirección de Restauración y Fomento Forestal | Cin |
| 08:47 | HU-2.2 · Dictamen jurídico | Unidad Jurídica | Cin |
| 10:00 | HU-2.3 · Sesión de aprobación | Comité del programa (Secretaría Técnica) | Joshua |
| 11:40 | HU-3.1 · Publicación y notificaciones | Dirección de Restauración y Fomento Forestal (publica) y Delegación (notifica) | Joshua |
| 13:10 | HU-3.2 · Elaboración del contrato | Dirección de Restauración y Fomento Forestal, con la Unidad Jurídica (valida el modelo) | Cin |
| 14:56 | HU-3.3 · Firma del contrato | Delegación Regional Forestal Amecameca | Omar |
| 16:28 | HU-5.1 · Solicitud de pago | Delegación (oficio y cuenta) y Dirección de Restauración y Fomento Forestal (solicitud) | Omar |
| 18:05 | HU-5.2 · Pago de la ministración | Dirección de Administración, Finanzas y de Gestión Documental | Cin |
| 19:07 | HU-4.1 · Envío de comprobaciones | Prestador de servicios forestales en el portal (o la Delegación en ventanilla) | Omar |
| 20:41 | HU-4.2 · Verificación en campo | Dirección de Restauración y Fomento Forestal (en MFS revisa la Bitácora; no hay visita) | Omar |
| 21:41 | Segunda ministración (HU-5.1 y HU-5.2) y conclusión | Dirección y Administración y Finanzas | Omar y Cin |
| 22:51 | HU-6.3 · Cierre del ejercicio | Dirección de Restauración y Fomento Forestal y Secretaría Técnica del Comité | Joshua |
| 25:21 | Bitácora y trazabilidad del expediente | Todas las unidades | Joshua |
| 25:51 | Resumen del trámite | — | — |

Los capítulos del MP4 tienen los mismos nombres y minutos.

**No aplican a MFS** (se dice en la tarjeta de etapas): Vale de Planta (HU-3.4, PS y RHF), evaluación de reportes (HU-4.3,
Guardabosques) y cheques de la Fiduciaria (HU-5.3, PSAHEM). Las reasignaciones, sustituciones e incumplimientos (HU-2.4,
6.1 y 6.2) y la prórroga por causa externa con adendum (propia de MFS, se señala en la pestaña «Seguimiento») son caminos
alternos que esta solicitud no toma.

## Notas

- **Fechas.** Cada paso ocurre en su fecha con el reloj simulado (`nucleo.reloj`), siguiendo el calendario de la
  Convocatoria de MFS: registro el 9-mar-2026 (la recepción cierra el 27-mar), dictámenes en marzo, Comité el 10-abr,
  firma el 16-abr, Bitácora el 30-sep, segunda ministración el 7-oct y cierre del 25 al 30-nov. Una tarjeta «Avanza el
  calendario» anuncia cada salto y la fecha simulada se ve arriba a la derecha.
- **e.firma.** Los certificados de `datos_prueba_programas/firma_electronica/` se emitieron en diciembre de 2026 y no
  estarían vigentes en marzo. El guion vuelve a emitir el par de la ventanilla (Laura Mendoza Ruiz, mismo RFC, CURP y
  contraseña) y su AC de prueba con vigencia desde el 2-ene-2026, y apunta `EFIRMA_AC_DIR` a esa AC solo durante la
  grabación. El contrato se registra con firma autógrafa digitalizada del Presidente del Comisariado.
- **Prestador.** Su CURP en el portal es ficticia (el catálogo `datos/tecnicos.json` no la trae).
- **Base de datos.** Limpia, con solo los catálogos, las reglas y los usuarios de demostración (sin la demostración
  completa), en `BD_NOMBRE=probosque_video_mfs`.
- **Documentos.** Los PDF son los verdaderos. En tarjetas, el video muestra las primeras hojas de los archivos de prueba
  que se suben y de los que genera el sistema (acuses, dictámenes, acta, contrato, oficio, padrón e informe anual).
- **Problemas encontrados.** Ninguno del sistema: todos los pasos avanzaron por la interfaz sin rodeos.
- **Volver a grabarlo.** `grabacion/` tiene los dos scripts; el guion no se copia a `sistema/`: se corre desde su carpeta
  (que el contenedor ve en `/documentacion`) e importa las fixtures de `sistema/pruebas`.
  1. Desde `sistema/` (en Windows, dentro de `wsl -e bash -lc "…"`, con rutas `/mnt/…`):

     ```
     flock /tmp/probosque_video.lock docker compose --profile pruebas run --rm -e BD_NOMBRE=probosque_video_mfs -e RAPIDO=0 -v ../datos_prueba_programas:/datos_programas:ro -v <carpeta>:/video pruebas python -m pytest -p no:xdist -c /app/pytest.ini --rootdir /app /documentacion/videos_programas/MFS/grabacion/test_zz_video_programa_MFS.py -s -x
     ```

     Escribe `video_crudo.webm` y `marcas.json` en `<carpeta>/salida/` y tarda unos 27 min. Con `-e RAPIDO=1` recorre
     todo en unos 7 min sin grabar y deja una captura por cada elemento resaltado.
  2. `montar.py` convierte la grabación a MP4 con capítulos y la deja en esta carpeta:
     `docker compose --profile pruebas run --rm -v <carpeta>:/video pruebas sh -c 'pip install imageio-ffmpeg && python /documentacion/videos_programas/MFS/grabacion/montar.py'`.
