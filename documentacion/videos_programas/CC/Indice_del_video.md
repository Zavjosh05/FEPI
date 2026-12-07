# Video: el trámite completo de Capturando Carbono (CC) en la plataforma

> El MP4 (`Video_programa_CC.mp4`) no se versiona por su tamaño: va en esta carpeta (git lo ignora).
> `grabacion/` trae los scripts para volver a grabarlo.

Archivo: `Video_programa_CC.mp4` · 21 min 5 s · 1280×720 · 51 MB · sin audio: la explicación va en subtítulos dentro del
video. Grabado el 7-dic-2026 sobre la rama `integracion-procesos-3fn` (W-45). Las historias y sus criterios se toman de
`sistema/especificacion/modelo.json`; la unidad que opera cada historia, de `sistema/reglas/CC.json` (instancias y
mecánica operativa); los responsables de desarrollo, de los índices de los videos de los sprints.

Una sola solicitud de CC (`CC-2026-AME-0001`: Carlos Alberto Mendoza Soto, predio Paraje Los Pinos de Nexapa en San Pedro
Nexapa, Amecameca, 10 ha de reforestación de 2019) recorre todo el trámite por la interfaz, con un cambio de usuario en
cada relevo: registro en la ventanilla con el acuse firmado con e.firma; ubicación con el terreno declarado, la visita
técnica y el polígono levantado (9.5962 ha); envío y validación; dictámenes técnico y jurídico; sesión de aprobación del
Comité con su acta; publicación, página pública y notificación; modelo, elaboración, envío y firma del contrato; oficio,
cuenta y primera ministración (70 %, $13,434.68); aviso de término por el portal e Informe Final en ventanilla; revisión
satelital y verificación en campo; segunda ministración (30 %, $5,757.72); cierre del expediente, padrón publicado,
informe anual al Comité y su recepción; consulta pública del padrón y del expediente; bitácora y trazabilidad.

Cada historia tiene dos partes:

1. Una tarjeta con la historia, sus criterios de aceptación (los de otro programa o de un refrendo salen en gris con
   «no aplica en CC»), **la unidad que la opera** y **su responsable de desarrollo**.
2. La demostración en la plataforma, con subtítulos que dicen qué se ve, la fecha y la hora simuladas en cada relevo, y
   las hojas de los documentos que se suben y de los que genera el sistema (acuses, dictámenes, contrato, oficio).

| Minuto | Parte | Unidad que la opera | Responsable |
| --- | --- | --- | --- |
| 00:00 | Presentación | — | — |
| 00:11 | Las etapas del trámite y sus historias | — | — |
| 00:26 | HU-1.1 · Registro de la solicitud | Delegación Regional Forestal Amecameca (ventanilla) | Omar |
| 03:56 | HU-1.3 · Ubicación del predio | Delegación Regional Forestal Amecameca (personal técnico) | Omar |
| 05:19 | HU-1.2 · Revisión del expediente | Delegación Regional Forestal Amecameca | Omar |
| 06:01 | HU-1.4 · Validación del expediente | Dirección de Restauración y Fomento Forestal (área técnica de CC) | Omar |
| 06:36 | HU-2.1 · Dictamen técnico | Dirección de Restauración y Fomento Forestal (área técnica de CC) | Cin |
| 07:43 | HU-2.2 · Dictamen jurídico | Unidad Jurídica | Cin |
| 08:57 | HU-2.3 · Sesión de aprobación | Comité de Admisión y Seguimiento de CC (Secretaría Técnica) | Joshua |
| 10:00 | HU-3.1 · Publicación y notificaciones | Dirección de Restauración y Fomento Forestal (publica) y Delegación (notifica) | Joshua |
| 11:32 | HU-3.2 · Elaboración del contrato | Dirección de Restauración y Fomento Forestal, con el modelo validado por la Unidad Jurídica | Cin |
| 12:49 | HU-3.3 · Firma del contrato | Delegación Regional Forestal Amecameca | Omar |
| 13:47 | HU-5.1 · Solicitud de pago | Dirección de Restauración y Fomento Forestal, con el oficio y la cuenta de la Delegación | Omar |
| 14:49 | HU-5.2 · Pago de la ministración | Dirección de Administración, Finanzas y de Gestión Documental | Cin |
| 15:27 | HU-4.1 · Envío de comprobaciones | Persona beneficiaria (portal) y Delegación (ventanilla) | Omar |
| 16:40 | HU-4.2 · Verificación en campo | Delegación Regional Forestal Amecameca | Omar |
| 17:45 | Segunda ministración (30 %) · HU-5.1 y HU-5.2 | Dirección y Administración y Finanzas | Omar y Cin |
| 18:31 | HU-6.3 · Cierre del ejercicio | Dirección de Restauración y Fomento Forestal, con el informe al Comité | Joshua |
| 20:07 | Bitácora y trazabilidad del trámite | — | — |
| 20:30 | Historias que no aparecen en este trámite | — | — |
| 20:43 | Resumen | — | — |

Los capítulos del MP4 tienen los mismos nombres y minutos.

## Historias que no aparecen

Un trámite de CC sin incidentes recorre 15 de las 26 historias. Al final del video, una tarjeta dice por qué faltan las
demás: HU-2.4, HU-6.1 y HU-6.2 solo se dan con un incidente (desistimiento, baja, omisiones o cancelación); HU-3.4 es de
RHF y PS (CC no entrega planta); HU-4.3 es de Guardabosques; HU-5.3 es de PSAHEM (CC paga por transferencia), y HU-7.1 a
HU-7.5 son de la Calculadora forestal (en CC alimenta la revisión satelital).

## Notas

- **Datos y archivos.** Los del registro se capturan campo por campo desde `datos_prueba_programas/CC/datos_captura.json`,
  en el orden de `GUIA_DE_LLENADO_CC.pdf`, con los archivos de `01_registro/`. Los demás pasos usan los de
  `02_ubicacion/` (terreno declarado), `03_visita_tecnica/` (minuta y polígono que coincide), `04_firma/`,
  `05_oficio_y_cuenta/`, `06_comprobacion_en_ventanilla/` y `07_verificacion_en_campo/`. Solo el listado preliminar
  que se adjunta a la convocatoria del Comité es un documento de prueba generado en la corrida (`nucleo.demo.pdf_prueba`).
- **Fechas.** Cada paso ocurre en su fecha del calendario de la Convocatoria 2026 con el reloj simulado (`nucleo.reloj`):
  registro el 3-mar, visita el 5-mar, validación el 10-mar, dictámenes el 7 y 8-abr, sesión del Comité el 7-jul,
  publicación el 8-jul, firma el 10-jul, primera ministración el 14-jul, comprobaciones el 9 y 10-nov, verificación el
  12-nov, segunda ministración el 18-nov y cierre del 25 al 30-nov. Todos los plazos que mide el sistema salen «en plazo».
- **e.firma.** El par de prueba de `datos_prueba_programas/firma_electronica/` (y su AC) vale desde el 4-dic-2026: con el
  reloj en marzo, la firma del acuse se rechazaría por «certificado no vigente», y no existe la llave de la AC para emitir
  otro. Como en los demás videos de programa, la grabación genera un par con la misma identidad y contraseña (Laura
  Mendoza Ruiz, RFC `MERL820418AB1`, CURP `MERL820418MMCNDR03`) vigente desde enero de 2026, emitido por una AC de prueba de
  la grabación que se agrega a las AC de confianza solo en esa corrida (`settings.EFIRMA_AC_DIR`). No cambia el sistema
  ni los datos versionados. Para grabar con el par versionado habría que regenerarlo con vigencia desde el inicio del
  ejercicio (`herramientas/generar_datos_prueba_programas.py`, decide Joshua).
- **Revisión satelital.** Sale «No concluyente, requiere verificación en campo» con 0.0 ha de cobertura: el polígono de
  prueba es un cuadro sintético y los rásters de la Calculadora no dan cobertura arbórea ahí. Es informativa; decide la
  verificación en campo (100 % de la superficie, «cumple lo comprometido»).
- **Mapa.** Sin mapa base: el entorno de pruebas no configura servidor de teselas (`MAPA_TESELAS_URL` vacío).
- **Volver a grabarlo.** `grabacion/` tiene los dos scripts:
  1. `test_zz_video_programa_CC.py` hace el recorrido con Playwright.
     - Se copia a `sistema/pruebas/e2e/` solo mientras se graba, y se borra después.
     - Se corre desde `sistema/` (en Windows, dentro de `wsl -e bash -lc "…"`, con rutas `/mnt/…`), con su propia base y
       en la fila de grabaciones:

       ```
       flock /tmp/probosque_video.lock docker compose --profile pruebas run --rm -e BD_NOMBRE=probosque_video_cc -v ../datos_prueba_programas:/datos_prueba:ro -v <carpeta>:/video pruebas pytest -p no:xdist pruebas/e2e/test_zz_video_programa_CC.py -s
       ```

     - Escribe `segmento_00.webm` y `marcas_00.json` en `<carpeta>/salida/` y tarda unos 20 min (más si otras
       grabaciones corren a la vez).
     - Con `-e RAPIDO=1` recorre todo en unos 9 min sin grabar y deja una captura por cada elemento resaltado y por cada
       tarjeta, para revisar el recorrido. Con `-e HASTA=HU-2.3` (o cualquier historia) se corta al llegar a su tarjeta.
  2. `montar.py` convierte la grabación a MP4 con capítulos y escribe `indice.md` con la tabla de arriba. Se copia a
     `<carpeta>/` y se corre en el mismo contenedor: `sh -c 'pip install imageio-ffmpeg && python /video/montar.py'`.
