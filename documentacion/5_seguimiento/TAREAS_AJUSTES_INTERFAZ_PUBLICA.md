# Tareas · Ajustes de la interfaz pública (logo, convocatorias e histórico)

**Sistema de programas de PROBOSQUE 2026 · rama `mejoras-operacion` · 9 de diciembre de 2026 · bitácora `W-50`**

Este documento convierte seis peticiones del equipo en tareas listas para ejecutar. Cada tarea dice qué cambia, en qué
archivos, cómo se acepta y con qué prueba. **Todavía no se ha cambiado nada del código.** Las tareas se toman en el orden
de la tabla y siguen la forma de trabajo de `AGENTS.md`:

- registrar la tarea en el tablero;
- un commit por tarea, con sus pruebas en verde;
- un renglón en la bitácora y otro en `AVANCE.md`;
- el manual al día si cambia lo que ve la persona.

## 1. Resumen

| # | Petición | Pantalla | Tamaño |
| --- | --- | --- | --- |
| T-01 | El logo de PROBOSQUE lleva a la página principal | Barra superior (todas) | Chico |
| T-02 | Quitar el botón «Reglas de Operación» de la página principal | `/entrar/` | Chico |
| T-03 | El filtro de documentos se aplica al instante, sin brincar la página y con animación | Ficha de convocatoria, sección 4 | Mediano |
| T-04 | La Solicitud Única A y B visible en PDF, marcada como solo informativa | Ficha de convocatoria, sección 4 | Mediano |
| T-05 | Mostrar los criterios de priorización | Ficha de convocatoria | Mediano |
| T-06 | Columna de beneficiarias: título nuevo, gráfica centrada y con más contraste, encabezados centrados | `/historico/` | Chico |

## 2. Lo que se encontró al revisar

- **Página principal.** Después de `D-109`, la página que concentra los accesos públicos es **`/entrar/`**: convocatorias,
  las seis fichas, «¿Dónde entregar?», histórico, portal, resultados, padrón y Calculadora. El logo
  (`plantillas/base.html`, línea 16) apunta a `nucleo:inicio` (`/`). Sin sesión, esa dirección muestra la portada de
  convocatorias; con sesión, redirige a la bandeja.
- **El botón «Reglas de Operación».** Es la etiqueta `REGLAS DE OPERACIÓN · 2026 →` (`data-prueba="enlace-rop-barra"`) de
  la barra superior. Solo aparece en `/entrar/` y lleva a `/convocatorias/`, igual que el botón «Ver convocatorias →» de
  la misma página. `test_hu_8_1_entrar_enlaza_convocatorias_fichas_delegaciones_e_historico` exige que exista.
- **El filtro de documentos** (`convocatorias/templates/convocatorias/publicas/ficha.html`, líneas 46 a 77) es un
  formulario GET con `action="#documentos-entregar"`. Cada «Filtrar lista» recarga la página y la desplaza hasta el
  ancla: ese es el brinco. La vista calcula qué casillas aplican con
  `documentos_formato.evaluar_casillas_formato(programa, tipo_persona, con_representante_legal)`. Las que no aplican se
  muestran en gris con «No aplica: …»; no se ocultan.
- **Solicitud Única.** La sección 4 dice «Estructura oficial: FO-PB-501-A» (CC, PS, RHF y PSA) o «FO-PB-501-B» (MFS);
  PEG tiene su propia «Solicitud PEG». La persona no llena ese formato: la Delegación lo captura en el sistema al
  registrar (`documentos_generados_sistema` en `sistema/datos/formatos_documentos.json`). Hoy no hay forma de verlo antes
  de ir a la Delegación.
- **Criterios de priorización.** Cada `sistema/reglas/<CLAVE>.json` los trae en `criterios_seleccion`, con su numeral:
  CC 12, MFS 58 (52 con puntaje), PEG 12 (9 con puntaje), PS 11, PSA 21 (13 con puntaje) y RHF 18. La ficha pública no
  los muestra. En CC, PS y RHF no hay tabla de puntos: el desempate es la fecha de registro (nota de `reglas/CC.json`).
- **Histórico** (`convocatorias/templates/convocatorias/publicas/historico.html`, líneas 48 a 92):
  - Las columnas «Beneficiarias» y «Gráfica» van juntas, y los encabezados se leen como «Beneficiarias Gráfica».
  - La barra (`progress` de 12 px; `bg-warning` en datos de muestra) queda pegada arriba a la izquierda, en naranja claro
    sobre gris claro.
  - Los encabezados están alineados unos a la izquierda y otros a la derecha.
  - La barra mide contra el programa con más beneficiarias (`views_historico.py`, línea 34).

## 3. Supuestos (Joshua los confirma o los cambia antes de empezar)

| # | Supuesto | Alternativa |
| --- | --- | --- |
| S-1 | «Página principal» es `/entrar/`. El logo lleva ahí a quien **no** tiene sesión; con sesión sigue llevando a su bandeja, que es su inicio de trabajo. | El logo lleva a `/entrar/` siempre: con sesión, `/entrar/` tendría que mostrar los accesos en lugar de redirigir. |
| S-2 | Se quita la etiqueta de la barra solo en `/entrar/`, que es donde aparece. Las Reglas de Operación siguen en cada ficha («Documentos oficiales»). | — |
| S-3 | En el filtro, los documentos que no aplican **se ocultan** con animación. Debajo queda la línea «N documentos no aplican a su perfil · Ver cuáles», que los muestra en gris con su razón, como hoy. | Dejarlos en gris y animar solo el cambio de estado. |
| S-4 | El PDF informativo se genera en el sistema a partir de la misma estructura que usa el registro: secciones y campos del formato, en blanco. No se publica el formato oficial escaneado, porque no lo tenemos (insumo `I-1` del plan). Se aplica a FO-PB-501-A y FO-PB-501-B. | Incluir también la Solicitud PEG y el FO-PB-502 (Registro de Información). |
| S-5 | Los criterios se muestran tal como los dicen las reglas, con su numeral y sus puntos cuando los hay. No se explica el cálculo interno de la programación ponderada de sesiones (`dictamen/programacion.py`). | — |
| S-6 | La columna «Gráfica» se llama **«Proporción de beneficiarias»** y lleva una nota: «comparada con el programa con más beneficiarias del periodo filtrado». | «Comparativo» o unir número y barra en una sola columna «Personas beneficiarias». |

## 4. Tareas

### T-01 · El logo lleva a la página principal

- **Cambio:** en `plantillas/base.html`, el enlace del logo (`navbar-brand`) apunta a `nucleo:entrar` cuando no hay
  sesión; con sesión, se queda en `nucleo:inicio` (S-1). El logo del portal de personas beneficiarias
  (`portal/templates/portal/base.html`) sigue llevando al inicio del portal.
- **Acepta:** sin sesión, desde `/convocatorias/CC/`, `/historico/` y `/convocatorias/`, un clic en el logo abre
  `/entrar/`. La Calculadora tiene su propia página y no cambia. Con sesión de `del_amecameca`, abre la bandeja.
- **Prueba:** `test_hu_8_1_el_logo_lleva_a_la_pagina_principal` (rápida). Revisa el `href` del logo con y sin sesión.

### T-02 · Quitar «Reglas de Operación» de la página principal

- **Cambio:**
  - Quitar de `plantillas/base.html` (líneas 85 y 86) la rama `{% else %}` que pinta `enlace-rop-barra`.
  - En `test_hu_8_1.py`, la prueba que exigía el enlace pasa a exigir que **no** esté.
  - Revisar que `probosque.css` no deje la clase `etiqueta-ejercicio` sin uso; si ya no se usa, borrar su regla.
- **Acepta:** `/entrar/` no muestra la etiqueta y la barra queda alineada en escritorio y en móvil (375 px). Las fichas
  siguen enlazando sus Reglas de Operación.
- **Prueba:** `test_hu_8_1_entrar_enlaza_convocatorias_fichas_delegaciones_e_historico`, ajustada. Revisar a ojo
  `/entrar/` en 1366 y 375 px.

### T-03 · Filtro de documentos al instante, sin brinco y con animación

- **Cambio:**
  1. **Vista** (`convocatorias/views.py`, `ficha_convocatoria`): calcular las casillas para las seis combinaciones
     (tres perfiles × con o sin representante legal) y mandar a la plantilla, por casilla, en qué combinaciones aplica y
     la razón cuando no. Así no hace falta ir al servidor en cada cambio. El cálculo sigue en `documentos_formato.py`:
     no se duplica la regla en JavaScript.
  2. **Plantilla:** cada `<li>` lleva `data-aplica="fisica-0 fisica-1 …"` y su razón. El formulario GET y su botón se
     quedan para quien no tiene JavaScript; con JavaScript, el botón se oculta.
  3. **JavaScript nuevo** `estaticos/js/ficha_filtro.js` (sin bibliotecas externas, regla 7 de `AGENTS.md`):
     - al cambiar «Soy:» o «Tengo representante legal», muestra u oculta las casillas al momento (S-3);
     - actualiza la línea «N documentos no aplican…»;
     - cambia la dirección con `history.replaceState` (`?perfil=…&rep=1`), sin recargar ni mover la página;
     - anuncia el resultado en una región `aria-live="polite"` («Se muestran 7 documentos para Persona física»).
  4. **CSS** en `probosque.css`: aparecer y desaparecer con altura y opacidad (`grid-template-rows` de `0fr` a `1fr`,
     unos 200 ms). Con `prefers-reduced-motion: reduce`, sin animación.
- **Acepta:**
  - Cambiar el perfil o la casilla actualiza la lista en menos de medio segundo, sin recargar (la posición de la página
    no cambia) y con animación.
  - Recargar la página conserva el perfil elegido.
  - Sin JavaScript, el botón «Filtrar lista» sigue funcionando.
  - Las razones de «No aplica» son las mismas que hoy.
- **Prueba:**
  - Rápida: la ficha trae los `data-aplica` correctos para CC, MFS y PEG.
  - Navegador (`e2e/test_recorrido_hu_8_1_filtro.py`): cambia a «Núcleo agrario» y comprueba que aparecen las casillas
    5 y 6, que no hubo navegación (`page.url` sin recarga y `scrollY` igual) y que, al marcar «Tengo representante
    legal», aparece la 8.

### T-04 · Solicitud Única A y B visible en PDF, solo informativa

- **Cambio:**
  1. Ruta pública nueva `convocatorias/<CLAVE>/solicitud-unica.pdf` (vista en `convocatorias/views.py`). Genera con
     WeasyPrint, como los acuses (`nucleo/acuses.py`), el formato del programa (FO-PB-501-A o FO-PB-501-B) en blanco,
     con sus secciones y campos tomados de `recepcion/formularios_dinamicos.py` y de la sección IV de
     `datos/formatos_documentos.json` (S-4).
  2. Marca de agua y leyenda en cada página: **«Solo informativo. Este formato no se llena ni se entrega: la Delegación
     Regional Forestal captura estos datos en el sistema al recibir su solicitud. Úselo para saber qué datos y
     documentos llevar.»**
  3. En la ficha, junto a «Estructura oficial: FO-PB-501-A…», un botón **«Ver la Solicitud Única (PDF informativo)»**
     que abre el PDF en otra pestaña, y debajo la misma leyenda en una línea.
  4. Plantilla nueva `convocatorias/templates/convocatorias/pdf/solicitud_unica_informativa.html` con la plantilla
     institucional de los demás documentos.
- **Acepta:**
  - CC, PS, RHF y PSA abren FO-PB-501-A; MFS abre FO-PB-501-B.
  - El PDF no trae datos personales ni folio y cada página dice «Solo informativo».
  - Responde sin sesión.
  - Para PEG no se muestra el botón, salvo que se decida otra cosa en S-4.
- **Prueba:** rápida, `test_hu_8_1_solicitud_unica_informativa_en_pdf`. La respuesta es `application/pdf` y empieza con
  `%PDF-`. Con `PDF_REAL=1`, el texto del PDF trae la leyenda y el nombre del formato correcto por programa.

### T-05 · Criterios de priorización en la convocatoria

- **Cambio:**
  1. En `ficha_convocatoria`, leer `criterios_seleccion` de las reglas del programa (`sistema/reglas/<CLAVE>.json`, el
     mismo archivo que carga `nucleo/catalogos.py`). No se copian a la convocatoria: las Reglas de Operación mandan (regla 6).
  2. Sección nueva en la ficha, **«¿Cómo se eligen las solicitudes?»**, entre «¿Qué tengo que entregar?» y «¿Qué debo
     respetar?». Las secciones siguientes se renumeran.
  3. Cada criterio va con su texto, su numeral (ROP …) y sus puntos si los tiene. En MFS (58 criterios) se agrupan por
     su apartado y se pliegan con `<details>`, para que la ficha no crezca de más.
  4. Al final, una línea con el desempate: en CC, PS y RHF, por fecha de registro, como dicen sus reglas (S-5).
  5. Si un programa no tiene reglas cargadas (convocatoria informativa, HU-8.3), la sección dice «Consulte las Reglas
     de Operación del programa».
- **Acepta:** las seis fichas muestran sus criterios con el numeral correcto; MFS, PEG y PSA, con sus puntos. El
  programa PRAI de la guía del CRUD no rompe la ficha.
- **Prueba:** rápida, `test_hu_8_1_la_ficha_muestra_los_criterios_de_priorizacion`. Compara contra `reglas/*.json` el
  número de criterios y un numeral por programa, y revisa el caso sin reglas.

### T-06 · Histórico: columna de beneficiarias y encabezados

- **Cambio** en `historico.html` y `probosque.css`:
  - El encabezado «Gráfica» pasa a ser **«Proporción de beneficiarias»** (S-6), con la nota en `title` y en texto bajo
    la tabla.
  - Todos los encabezados `<th>` van centrados (`text-center`, también en móvil). Los números siguen alineados a la
    derecha en sus celdas.
  - La barra queda centrada vertical y horizontalmente en su celda (ancho 85 %, `margin-inline:auto`,
    `vertical-align:middle`), con 14 px de alto y bordes redondeados.
  - Contraste de al menos 3:1 contra el fondo (WCAG 1.4.11):
    - datos reales: verde institucional `#2A6F4B`;
    - datos de muestra: ámbar oscuro `#9A5B00` con rayas, para que no dependa solo del color;
    - fondo de la barra: `#E3E6E1` con borde `#C9CEC6`.
  - El número de beneficiarias va como texto pequeño a la derecha de la barra; el `aria-label` ya lo trae.
  - De paso, el monto ejercido usa separador de miles (`$1,241,000.00` en lugar de `$1241000.00`) con el filtro
    `moneda` que ya usa el sistema.
- **Acepta:** a 1366 y 375 px, la barra se ve centrada en su columna y legible en datos reales y de muestra; los
  encabezados están centrados; ninguna celda se desborda.
- **Prueba:**
  - Rápida: `test_hu_8_1_historico_encabezados_y_barra`, que revisa el título nuevo, `text-center` en los `th` y el
    formato del monto.
  - Captura de control con `CAPTURAS=1` en el recorrido del histórico.

## 5. Al cerrar las seis tareas

1. Batería completa **de día** (`docker compose --profile pruebas run --rm pruebas`) y `makemigrations --check`. Estas
   tareas no cambian modelos.
2. Manual de usuario, sección de páginas públicas:
   - la ficha con su filtro, la Solicitud Única informativa y los criterios;
   - el histórico con el título nuevo.
3. Rehacer las capturas de la ficha y del histórico en `documentacion/4_usuarios/capturas/`.
4. Las guías de llenado por programa (`GUIA_DE_LLENADO_<CLAVE>.pdf`) no cambian. Los videos no se tocan.
5. Bitácora: `W-50` pasa a «Hecho», con un renglón `D-` por cada supuesto que Joshua confirme. `AVANCE.md`, tablero,
   commit y subida a la rama cuando Joshua lo pida.
