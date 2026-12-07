# Video: Restauración Hidrológico-Forestal (RHF), el trámite completo

> El MP4 (`Video_programa_RHF.mp4`) no se versiona por su tamaño: va en esta carpeta (git lo ignora).
> `grabacion/` trae los scripts para volver a grabarlo.

Archivo: `Video_programa_RHF.mp4`

- Duración: 27 min 25 s.
- Formato: 1280×720, 49 MB, sin audio. La explicación va en subtítulos dentro del video.
- Grabado el 7-dic-2026 sobre `integracion-procesos-3fn` (commit `933a119`).

Las historias y sus criterios se toman de `sistema/especificacion/modelo.json`. Los responsables de desarrollo vienen de los
índices de los videos de los sprints. Las unidades que operan cada historia salen de las Reglas de Operación de RHF
(numerales 9 y 10.1).

## El recorrido

Una sola solicitud, **RHF-2026-AME-0001**, recorre todo el trámite. La presenta la Comunidad Agraria Santiago Cuauhtenco:
núcleo agrario, predio «Microcuenca Barranca Honda» en Amecameca, 8 ha solicitadas en Restauración Forestal Integral,
Modalidad dos.

Los datos y archivos son los de `datos_prueba_programas/RHF/`. El registro se captura campo por campo en el orden de
`datos_captura.json`, como en `GUIA_DE_LLENADO_RHF.pdf`. Cada paso ocurre en su fecha del calendario del programa
(reloj simulado `nucleo.reloj`):

| Fecha (2026) | Paso |
| --- | --- |
| 2-mar | Registro con e.firma |
| 5-mar | Terreno declarado, visita técnica y polígono de 7.68 ha |
| 6 al 10-mar | Aviso de faltantes (RHF-REQ-15), notificación, reenvío y validación |
| 11 y 12-mar | Dictamen técnico y dictamen jurídico |
| 7 al 14-abr | Sesión de aprobación del Comité, con 3 días hábiles de anticipación |
| 15 y 16-abr | Publicación, consulta pública y notificación |
| 17 al 20-abr | Modelo de contrato validado por la Unidad Jurídica, contrato y envío |
| 22-abr | Firma del Comisariado |
| 23 y 24-abr | Vale de Planta y salida del vivero |
| 27 al 29-abr | Oficio, cuenta mancomunada, solicitud y pago del 70 % |
| 14 al 22-jul | Aviso de caso fortuito (incendio) en ventanilla, propuesta al Comité y acuerdo en sesión de seguimiento |
| 17 y 26-ago | Aviso de omisión y su subsanación |
| 29-sep | Aviso de término y consulta con folio y código |
| 6-oct | Revisión satelital y verificación en campo: 6.91 de 7.68 ha, ajuste del 90 %, con la incidencia |
| 7 y 8-oct | Segunda ministración ajustada |
| 25 al 30-nov | Cierre del expediente, padrón publicado e informe anual recibido por el Comité |

Al final se muestran la bitácora y la trazabilidad del expediente completo. Cada historia tiene tres partes:

1. Una tarjeta con la historia, sus criterios, la unidad que la opera en RHF y su responsable de desarrollo.
2. La demostración en la plataforma, con subtítulos que explican lo que se ve.
3. Una tarjeta «Cómo se cumple» con la evidencia de cada criterio. Los criterios que no ocurren con esta solicitud se
   señalan, por ejemplo la cancelación de HU-6.2 o la remisión a la Fiduciaria de HU-5.2.

Aparecen las 19 historias que aplican a RHF. No aplican:

- HU-4.3, reportes de Guardabosques: es solo de PEG.
- HU-5.3, cheques de la Fiduciaria: es solo de PSAHEM.
- HU-7.x: la Calculadora no es parte del trámite.

| Minuto | Parte | Unidad que la opera | Responsable de desarrollo |
| --- | --- | --- | --- |
| 00:00 | Presentación | — | — |
| 00:11 | Lo que dicen las Reglas de Operación de RHF | — | — |
| 00:26 | Historias de usuario que aplican a RHF | — | — |
| 00:39 | El equipo | — | — |
| 00:45 | HU-1.1 · Registro de la solicitud | Delegación Regional Forestal Amecameca (ventanilla) | Omar |
| 04:18 | HU-1.3 · Ubicación del predio | Delegación Regional Forestal Amecameca (técnico de campo) | Omar |
| 05:37 | HU-1.2 · Revisión del expediente | Delegación Regional Forestal Amecameca | Omar |
| 06:24 | HU-1.4 · Validación del expediente | Dirección de Restauración y Fomento Forestal (área responsable) | Omar |
| 07:54 | HU-2.1 · Dictamen técnico | Dirección de Restauración y Fomento Forestal (área responsable) | Cin |
| 09:14 | HU-2.2 · Dictamen jurídico | Unidad Jurídica | Cin |
| 10:21 | HU-2.3 · Sesión de aprobación | Comité de Admisión y Seguimiento de RHF (Secretaría Técnica) | Joshua |
| 11:39 | HU-3.1 · Publicación y notificaciones | Dirección (publica) y Delegación (notifica) | Joshua |
| 12:51 | HU-3.2 · Elaboración del contrato | Dirección (elabora) y Unidad Jurídica (valida el modelo) | Cin |
| 14:16 | HU-3.3 · Firma del contrato | Delegación Regional Forestal Amecameca | Omar |
| 15:18 | HU-3.4 · Entrega de planta | Delegación (Vale de Planta) y Vivero de PROBOSQUE (salida) | Omar |
| 16:30 | HU-5.1 · Solicitud de pago | Dirección (con el oficio de la Delegación) | Omar |
| 17:40 | HU-5.2 · Pago de la ministración | Dirección de Administración y Finanzas | Cin |
| 18:26 | HU-4.1 · Envío de comprobaciones (aviso de caso fortuito) | Persona beneficiaria, por conducto de la Delegación (ventanilla) | Omar |
| 19:22 | HU-6.1 · Lista de espera y sustituciones (caso fortuito propuesto al Comité) | Dirección (propone) y Comité (acuerda) | Angel |
| 19:54 | HU-2.4 · Reasignaciones e incidentes (acuerdo en sesión de seguimiento) | Comité de Admisión y Seguimiento de RHF (Secretaría Técnica) | Angel |
| 21:17 | HU-6.2 · Incumplimientos y reintegros (omisión subsanada) | Dirección de Restauración y Fomento Forestal (área responsable) | Cin |
| 22:31 | HU-4.1 · Aviso de término y consulta con folio y código | Persona beneficiaria, por conducto de la Delegación (ventanilla) | Omar |
| 23:23 | HU-4.2 · Verificación en campo | Delegación Regional Forestal Amecameca | Omar |
| 24:36 | HU-5.1 y HU-5.2 · Segunda ministración ajustada | Dirección y Administración y Finanzas | Omar y Cin |
| 25:15 | HU-6.3 · Cierre del ejercicio | Dirección (cierra) y Comité (recibe el informe) | Joshua |
| 26:54 | La historia completa del expediente (bitácora y trazabilidad) | Todas las unidades | Joshua |
| 27:12 | Resumen | — | — |

Los capítulos del MP4 tienen los mismos nombres y minutos, salvo los añadidos entre paréntesis.

## Notas

- **PTRFI.** La guía marca RHF-REQ-23 (PTRFI actualizado) como «No aplica». En el video, la comunidad lo entrega en ese
  requisito con `complementarios/ptrfi_proyecto_tecnico_RHF.pdf`, para mostrar el proyecto técnico del programa. Los demás
  campos y archivos son los de la guía.
- **e.firma del registro.** El par común `datos_prueba_programas/firma_electronica/certificado_prueba_probosque.cer` se
  emitió el 04/12/2026. El 02/03/2026, día del registro con el reloj simulado, todavía no es vigente, y el sistema lo
  rechaza con razón («El certificado X.509 no está vigente»).
  - El guion emite, con los generadores de prueba del propio sistema (`nucleo.firma_electronica`), una AC de prueba y un par
    del mismo titular vigentes desde enero de 2026: Laura Mendoza Ruiz, `del_amecameca`, RFC `MERL820418AB1`.
  - Esa AC solo se instala en la configuración de la grabación (`EFIRMA_AC_DIR` temporal).
- **Núcleo agrario sin cuenta del portal.** Sin CURP no hay cuenta. La comunidad entrega sus avisos en la ventanilla
  (HU-4.1, mismo registro y acuse) y consulta su expediente con el folio y el código de consulta del acuse de la firma.
- **Firma del contrato.** Es autógrafa, con la verificación de Presidencia, Secretaría y Tesorería del Comisariado y el sello.
- **Documentos.** Los PDF que genera el sistema son los verdaderos (WeasyPrint). Los de la comunidad son los de prueba de la
  carpeta de RHF. El acta del incendio la genera `nucleo.documentos_prueba` con los datos del expediente.
- **Volver a grabarlo.** `grabacion/` tiene los dos scripts:
  1. `test_zz_video_programa_RHF.py` hace el recorrido con Playwright.
     - Se copia a `sistema/pruebas/e2e/` solo mientras se graba, y se borra después.
     - Se corre desde `sistema/`, dentro de WSL, en fila con las demás grabaciones:

       ```
       flock /tmp/probosque_video.lock docker compose --profile pruebas run --rm -e BD_NOMBRE=probosque_video_rhf -v ../datos_prueba_programas:/datos_prueba:ro -v <carpeta>:/video pruebas pytest -p no:xdist pruebas/e2e/test_zz_video_programa_RHF.py -s
       ```

     - Con `-e RAPIDO=1` las esperas se acortan y se guarda una captura de cada resaltado. Sirve para comprobar el recorrido
       en unos 7 minutos.
  2. `montar.py` convierte la grabación a MP4 con capítulos y escribe la tabla de este índice. Se corre así:

     ```
     docker compose --profile pruebas run --rm -v <carpeta>:/video pruebas sh -c 'pip install imageio-ffmpeg && python /video/montar.py'
     ```

     Antes hay que copiar `montar.py` a `<carpeta>`.
