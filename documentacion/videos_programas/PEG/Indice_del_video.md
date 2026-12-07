# Video: el Programa Estatal de Guardabosques (PEG) de la solicitud al cierre

> El MP4 (`Video_programa_PEG.mp4`) no se versiona por su tamaño: va en esta carpeta (git lo ignora).
> `grabacion/` trae los scripts para volver a grabarlo.

Archivo: `Video_programa_PEG.mp4` · 21 min 47 s · 1280×720 · 38 MB · sin audio: la explicación va en subtítulos dentro
del video. Grabado el 7-dic-2026 sobre la rama `integracion-procesos-3fn`. Las historias y sus criterios se toman de
`sistema/especificacion/modelo.json`; los responsables de desarrollo, de los índices de los videos de los sprints.

Una sola solicitud del PEG (Ejido San Juan Grande, Amecameca, folio PEG-2026-AME-0001, con su Guardabosque) recorre todo
su trámite. Se llena en pantalla con los datos y los archivos de `datos_prueba_programas/PEG/` (`datos_captura.json` y las
carpetas numeradas de `GUIA_DE_LLENADO_PEG.pdf`), en el orden de la guía: formato propio SOLICITUD-PEG, núcleo agrario
con su Comisariado, Guardabosque con fotografía JPG de 160 × 200 px y criterios de selección 8.1.2. El PEG no lleva
polígono. Cada paso ocurre en su fecha con el reloj simulado, del 20 de abril de 2026 al 11 de enero de 2027; la fecha de
cada paso va en los subtítulos.

Cada historia empieza con una tarjeta con su texto, sus criterios de aceptación, **la unidad que la opera** y **su
responsable de desarrollo**; sigue la demostración en la plataforma, con el cambio de usuario en cada relevo.

| Minuto | Parte | Unidad que la opera | Responsable |
| --- | --- | --- | --- |
| 00:00 | Presentación | — | — |
| 00:10 | Las historias de PEG en este video | — | — |
| 00:24 | HU-1.1 · Registro de la solicitud (20/04: núcleo agrario, Comisariado, Guardabosque con fotografía, criterios 8.1.2 y los requisitos PEG-REQ con su archivo; la e.firma de prueba se rechaza por vigencia y el acuse sale con el sello de integridad) | Delegación Regional Forestal Amecameca (ventanilla) | Omar |
| 04:10 | HU-1.2 · Revisión del expediente (requisitos revisados y envío del expediente digital a la Instancia Ejecutora) | Delegación Regional Forestal Amecameca | Omar |
| 05:03 | HU-1.4 · Validación del expediente (22/04, sin faltantes) | Dirección de Protección Forestal (Instancia Ejecutora del PEG) | Omar |
| 06:01 | HU-2.1 · Dictamen técnico (27/04: dictamen factible en PDF y listado preliminar) | Dirección de Protección Forestal | Cin |
| 07:20 | HU-2.2 · Dictamen jurídico (28/04: dictamen procedente en PDF) | Unidad Jurídica | Cin |
| 08:34 | HU-2.3 · Sesión de aprobación (sesión del CASPEG del 22/05: convocatoria, propuesta ordenada por puntaje, acta y beneficiarios) | CASPEG · Secretaría Técnica del Comité | Joshua |
| 10:17 | HU-3.1 · Publicación y notificaciones (25/05 publicación y página pública; 26/05 notificación de la Delegación) | Dirección de Protección Forestal (publica) y Delegación (notifica) | Joshua |
| 11:39 | HU-3.2 · Elaboración del contrato (modelo validado por la Unidad Jurídica, contrato elaborado y enviado) | Dirección de Protección Forestal, con el modelo validado por la Unidad Jurídica | Cin |
| 13:12 | HU-3.3 · Firma del contrato (01/06: contrato firmado, verificación, credencial CRED-PEG-2026-0001 y comprobante de cuenta) | Delegación Regional Forestal Amecameca | Omar |
| 14:46 | HU-4.1 · Envío de comprobaciones (01/07: primer acceso del Guardabosque al portal y reporte de junio) | Guardabosque por el portal, o la Delegación en ventanilla | Omar |
| 15:44 | HU-4.3 · Evaluación de reportes (revisión de la Delegación, evaluación de la Dirección enviada al CASPEG y acuerdo de validación del 08/07) | Delegación (revisa), Dirección de Protección Forestal (evalúa) y CASPEG (valida) | Cin |
| 17:18 | HU-5.1 · Solicitud de pago (09/07: ministración 1 con sus soportes) | Dirección de Protección Forestal | Omar |
| 18:14 | HU-5.2 · Pago de la ministración (10/07: aceptación y depósito DEP-PEG-2026-0001 de $6,387.50; 14/07 acuse del depósito en ventanilla) | Dirección de Administración, Finanzas y Gestión Documental | Cin |
| 19:46 | Julio a diciembre: el mismo ciclo (ministraciones 2 a 4, pagadas el 03/09/2026, 03/11/2026 y 03/01/2027) | — | — |
| 20:01 | HU-6.3 · Cierre del ejercicio (11/01/2027: resultados finales, cierre del expediente, padrón publicado, informe anual y bitácora) | Dirección de Protección Forestal; el informe anual lo recibe el CASPEG | Joshua |
| 21:25 | Resumen | — | — |

Los capítulos del MP4 empiezan en los mismos minutos, con el título de cada parte (sin el detalle entre paréntesis).

## Historias cubiertas

14 historias de los módulos 1 a 6: HU-1.1, HU-1.2, HU-1.4, HU-2.1 a HU-2.3, HU-3.1 a HU-3.3, HU-4.1, HU-4.3, HU-5.1,
HU-5.2 y HU-6.3.

No aplican al PEG la ubicación del predio con polígono y visita (HU-1.3), la entrega de planta (HU-3.4), la verificación
en campo de superficie (HU-4.2) ni la entrega de cheques (HU-5.3: el PEG paga por depósito). Las sustituciones,
incumplimientos y reintegros (HU-2.4, HU-6.1 y HU-6.2) solo se atienden si hay un incidente; esta solicitud no tiene
ninguno. La Calculadora (HU-7.x) no es parte del trámite.

## Notas

- **Fechas.** El reloj simulado (`nucleo.reloj`) pone cada paso en su fecha, así que los plazos de las pantallas (firma
  en 10 días hábiles, convocatoria del CASPEG con anticipación, periodos de reporte) son los del calendario del programa.
  El contrato se firma el 1 de junio para que junio sea el primer periodo de reporte: el sistema no deja solicitar una
  ministración si falta el reporte de un mes que ya corría con el contrato firmado.
- **e.firma.** El par de prueba de `datos_prueba_programas/firma_electronica/` (y su AC) vale desde el 04/12/2026, así
  que con el reloj en abril el sistema lo rechaza: el video muestra el rechazo («El certificado X.509 no está vigente»),
  quita la e.firma (es opcional en el registro) y registra con el sello de integridad del sistema. No es un error del
  sistema; es la vigencia de los datos de prueba.
- **Lo que no se hace por la pantalla.** Los reportes, evaluaciones, validaciones del CASPEG, solicitudes y depósitos de
  julio a diciembre (ministraciones 2 a 4, de dos meses cada una salvo la última) se registran con los mismos servicios
  del sistema que usan los recorridos automáticos, en sus fechas; también las sesiones de seguimiento del CASPEG. La
  correspondencia de meses por ministración es un supuesto configurable (las Reglas de Operación no la dicen).
- **Documentos.** En tarjetas, el video muestra las primeras hojas de documentos de prueba que se suben (formato
  SOLICITUD-PEG, contrato firmado) y de los que genera el sistema (acuse de recepción, dictámenes, acta del CASPEG,
  contrato, evaluación enviada al CASPEG, acuses de pago, cierre, padrón e informe anual). Los PDF del sistema son los
  verdaderos (WeasyPrint).
- **Volver a grabarlo.** `grabacion/` tiene tres archivos y no hace falta copiarlos a `sistema/`:
  1. `test_zz_video_programa_PEG.py` hace el recorrido con Playwright; `conftest.py` le trae los fixtures de
     `sistema/pruebas`. Se corre desde `sistema/`, con su propia base y en fila con las demás grabaciones:

     ```
     flock /tmp/probosque_video.lock docker compose --profile pruebas run --rm -e BD_NOMBRE=probosque_video_peg -v ../datos_prueba_programas:/datos_prueba:ro -v <carpeta>:/video pruebas python -m pytest -c /app/pytest.ini --rootdir /app -p no:xdist -p no:cacheprovider /documentacion/videos_programas/PEG/grabacion/test_zz_video_programa_PEG.py -s -x
     ```

     - En Windows se corre dentro de `wsl -e bash -lc "…"`, con rutas `/mnt/…`.
     - Escribe `video_crudo.webm` y `marcas.json` en `<carpeta>/salida/`.
     - Con `-e RAPIDO=1` recorre todo sin grabar (unos 6 min) y deja una captura por cada elemento resaltado; con
       `-e HASTA=<historia>` (`HU-1.1`, …, `HU-5.2`, `resto`, `HU-6.3`) se detiene al terminar esa historia.
  2. `montar.py` convierte la grabación a MP4 con capítulos y escribe el borrador de este índice (`indice.md`):

     ```
     docker compose --profile pruebas run --rm -v <carpeta>:/video pruebas sh -c "pip install -q imageio-ffmpeg && python /documentacion/videos_programas/PEG/grabacion/montar.py"
     ```
