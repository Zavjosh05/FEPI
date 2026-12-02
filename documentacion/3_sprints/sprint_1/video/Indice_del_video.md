# Video: historias de usuario del sprint 1 en la plataforma

> El MP4 (`Video_sprint_1_historias_de_usuario.mp4`) no se versiona por su tamaño: va en esta carpeta (git lo ignora). Se volvió a grabar sobre `main` el 2-dic-2026 (W-41), con la interfaz actual y los documentos a la vista; la grabación original de la rama `sprint-1` sigue en `FEPI-sprint-1/Cosas_para_video/`. `grabacion/` trae los scripts para volver a grabarlo.

Archivo: `Video_sprint_1_historias_de_usuario.mp4` · 14 min 11 s · 1280×720 · 21 MB · sin audio: la explicación va en subtítulos
dentro del video. Grabado el 2-dic-2026 sobre `main` (el original, el 24-nov sobre la rama `sprint-1`), con las
observaciones del profesor del 23-nov ya atendidas. Las historias y sus criterios se toman de `sistema/especificacion/modelo.json`.

El video recorre la plataforma funcionando, con datos de demostración ficticios. Una solicitud nueva pasa del registro en
la ventanilla al acta del Comité, después vienen las reasignaciones e incidentes, y al final se muestra la Calculadora
forestal. Cada historia tiene tres partes:

1. Una tarjeta con la historia, sus criterios de aceptación y su responsable.
2. La demostración en la plataforma.
3. Una tarjeta «Cómo se cumple» con la evidencia de cada criterio.

| Minuto | Parte | Responsable |
| --- | --- | --- |
| 00:00 | Presentación y los 7 módulos | — |
| 00:21 | El equipo y sus tareas | Joshua, Omar, Cin y Angel |
| 00:34 | HU-1.1 · Registro de la solicitud (folio único y pestaña Trazabilidad) | Omar |
| 01:57 | HU-1.2 · Revisión del expediente (el envío a la Dirección va al final de HU-1.3) | Omar |
| 03:11 | HU-1.3 · Ubicación del predio | Omar |
| 04:52 | HU-1.4 · Validación del expediente (observación en cada faltante) | Omar |
| 06:20 | HU-2.1 · Dictamen técnico (expedido como PDF adjunto al expediente) | Cin |
| 08:02 | HU-2.2 · Dictamen jurídico (PDF y revisión de la propiedad) | Cin |
| 09:46 | HU-2.3 · Sesión de aprobación (vistas de candidatos y beneficiarios) | Joshua |
| 11:22 | HU-2.4 · Reasignaciones e incidentes | Angel |
| 12:42 | HU-7.1 · Masa forestal por año | Angel |
| 13:35 | Cómo se comprobó | — |
| 13:49 | Lo que sigue (sprints 2 y 3) | — |

## Observaciones del profesor (23-nov) que se ven en el video

| Observación | Dónde |
| --- | --- |
| Observación de la Dirección en cada faltante, incluida en el aviso | HU-1.4 |
| Dictámenes técnico y jurídico expedidos como documento PDF, adjuntos al expediente | HU-2.1 y HU-2.2 |
| Revisión de la propiedad o legal posesión del predio | HU-2.2, en pantalla y en captura |
| Vistas separadas de candidatos y beneficiarios | HU-2.3 |
| HU-2.4 como «Reasignaciones e incidentes»: desistimiento con su causa y reasignación en el orden de la lista de espera | HU-2.4 |
| Trazabilidad en la base de datos | HU-1.1 y HU-2.4, y en la tarjeta de cada historia |

## Notas

- **Sesión del Comité.** Para registrar el acta sin esperar los días de anticipación que piden las reglas, se adelanta
  la hora de la sesión. El video lo dice en pantalla.
- **Recurso de la sesión.** En la HU-2.3 se usa un recurso disponible de $1,000 a propósito, para que la solicitud del
  video quede en la lista de espera y se vea en la vista de candidatos.
- **Orden de la lista de espera.** En la HU-2.4, la reasignación toma a la primera de la lista (Potrero Viejo, de la
  demostración), que va antes que la solicitud del video: el sistema respeta el orden.
- **Capturas.** Lo que la versión del sprint 1 no puede demostrar en vivo se muestra con capturas del propio sistema:
  el refrendo, el plazo de Guardabosques, la propiedad no acreditada y el dictamen impedido por el Listado.
- **Documentos.** Los PDF son los verdaderos. En tarjetas, el video muestra las primeras hojas de los documentos de
  prueba que se suben y de los que el sistema genera con ellos (acuse de recepción, dictámenes técnico y jurídico, listado y acta del Comité). Los de prueba tienen apariencia real, datos
  inventados del expediente y la marca «DOCUMENTO DE PRUEBA - SIN VALIDEZ» (`sistema/nucleo/documentos_prueba.py`);
  las hojas se convierten a imagen con pypdfium2 (`sistema/pruebas/vista_documentos.py`).
- **Volver a grabarlo.** `grabacion/` tiene los dos scripts que lo producen:
  - `test_zz_video_sprint_1.py` hace el recorrido con Playwright. Se copia a `sistema/pruebas/e2e/` y se corre con el
    servicio de pruebas.
    Desde `sistema/` (en Windows, dentro de `wsl -e bash -lc "…"`; unos 17 min):

    ```
    docker compose --profile pruebas run --rm -v ../documentacion/3_sprints/sprint_1/datos_prueba:/datos_prueba/sprint_1 -v ../documentacion/3_sprints/sprint_1/capturas:/entregas/sprint_1/capturas -v ../docs:/docs -v <carpeta>:/video pruebas pytest -p no:xdist pruebas/e2e/test_zz_video_sprint_1.py -s
    ```

  - `montar.py` convierte la grabación a MP4 con capítulos.

## Documentos de esta carpeta (al 25-nov-2026)

Son las versiones vigentes de la rama `sprint-1` (las mismas que están en la raíz y en `entregas/interfaces/`):

| Archivo | Qué es |
| --- | --- |
| `Historias_de_usuario_e_interfaces.pdf` | Historias del sprint 1 con sus criterios y las interfaces que las cumplen (versión para el profesor) |
| `Historias_e_interfaces.pdf` | La versión completa del mismo documento |
| `Registro_de_cambios_observaciones_23_nov.pdf` | Qué se cambió por cada observación del profesor del 23-nov |
| `Registro_de_cambios_historias_e_interfaces.pdf` | Registro de cambios de las historias y las interfaces |

Se generan con `entregas/generar_historias_interfaces.py` (versiones `profesor`, `completa`, `observaciones` y `cambios`).
